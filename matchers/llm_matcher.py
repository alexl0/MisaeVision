"""LLM-based product matching — full pipeline.
Phases:
  1. Normalize all products to canonical group names (batches of 100, concurrent)
  2. Merge similar group names via LLM
  3. Write to matchings_product_matcher
"""
import json, os, uuid, sys, time
import psycopg2, psycopg2.extras
from concurrent.futures import ThreadPoolExecutor, as_completed
from openai import OpenAI

DB_DSN = "host=localhost dbname=misaevision user=misae password=misae"
BATCH_SIZE = 100
MERGE_BATCH_SIZE = 200
MODEL = "meta-llama/llama-3.3-70b-instruct:free"
CHECKPOINT = "matchers/llm_results.json"
MERGE_CHECKPOINT = "matchers/llm_merges.json"
MAX_WORKERS = 5

SYSTEM_PROMPT = """Eres un sistema de agrupación de productos de supermercado.
Asigna cada producto a un grupo genérico. El grupo debe representar productos que un comprador consideraría intercambiables para decidir cuál comprar según el precio.

REGLAS:

1. DIFERENTES MARCAS del mismo producto → MISMO grupo.
   Ej: "Coca-Cola Zero 2L" y "Cola Hacendado 1.5L" → "cola"

2. La categoría desambigua: "Cola" en Bebidas ≠ "Cola" en Limpieza.

3. VARIANTES MENORES NO crean grupo propio. Asignalas al grupo principal:
   - "leche semidesnatada sin lactosa" → grupo "leche semidesnatada" (sin lactosa no es un grupo separado)
   - "leche entera ecologica" → grupo "leche entera" (ecologica no es grupo separado)
   - "margarina con sal" → grupo "margarina"
   - "yogur natural desnatado" → grupo "yogur natural"
   - "cafe soluble descafeinado" → grupo "cafe soluble"
   - "cola zero / light / sin cafeina" → grupo "cola"

4. SOLO separar cuando la diferencia es FUNDAMENTAL:
   GRUPOS SEPARADOS:
   - "leche entera" | "leche semidesnatada" | "leche desnatada" (diferente perfil nutricional)
   - "yogur natural" | "yogur de fresa" | "yogur de limon" (sabores diferentes)
   - "arroz redondo" | "arroz basmati" | "arroz vaporizado" (tipos diferentes)
   - "pan de molde integral" | "pan de molde blanco"
   
   FUSIONADOS (mismo grupo):
   - "leche semidesnatada sin lactosa" + "leche semidesnatada" → "leche semidesnatada"
   - "leche entera ecologica" + "leche entera" → "leche entera"
   - "leche desnatada con calcio" + "leche desnatada" → "leche desnatada"
   - "margarina vegetal" + "margarina" → "margarina"
   - "yogur natural azucarado" + "yogur natural" → "yogur natural"

5. La marca ayuda a identificar el producto: Nutella → crema de cacao, Cola Cao → cacao soluble.

6. DISTINTOS FORMATOS/TAMAÑOS → MISMO grupo (2L vs lata 33cl).

7. Nombre del grupo: español, minusculas, 1-4 palabras, descriptivo.
   Bien: "margarina", "leche entera", "cafe soluble", "cola", "pan de molde integral"
   Mal: "margarina vegetal sin sal Hacendado 500g" (demasiado especifico)
   Mal: "alimento" (demasiado generico)

Devuelve SOLO JSON array: [{"id": "uuid", "group": "nombre del grupo"}, ...]"""


# ── helpers ──────────────────────────────────────────────────────────

def get_connection():
    return psycopg2.connect(DB_DSN)


def group_id(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"matchings/{name}"))


def load_products() -> list[dict]:
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("""
        SELECT id::text, name, brand, category_name, supermarket, unit
        FROM products
        WHERE supermarket IS NOT NULL
        ORDER BY supermarket, name
    """)
    rows = cur.fetchall()
    conn.close()
    return rows


def save_checkpoint(results: list[dict], path: str = CHECKPOINT):
    with open(path, "w") as f:
        json.dump(results, f, ensure_ascii=False)
    print(f"  checkpoint: {len(results)} productos guardados en {path}")


def load_checkpoint(path: str = CHECKPOINT) -> list[dict] | None:
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return None


# ── Phase 1: product normalization ──────────────────────────────────

def format_product(p: dict) -> str:
    parts = [f"ID: {p['id']}"]
    parts.append(f"  Producto: {p['name']}")
    if p.get("brand"): parts.append(f"  Marca: {p['brand']}")
    if p.get("category_name"): parts.append(f"  Categoria: {p['category_name']}")
    parts.append(f"  Supermercado: {p['supermarket']}")
    if p.get("unit"): parts.append(f"  Unidad: {p['unit']}")
    return "\n".join(parts)


def build_prompt(products: list[dict]) -> str:
    lines = ["Asigna cada producto a un grupo generico:\n"]
    for p in products:
        lines.append(format_product(p))
        lines.append("")
    lines.append("\nDevuelve SOLO el JSON array.")
    return "\n".join(lines)


def parse_response(text: str) -> list[dict]:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1]
        text = text.rsplit("```", 1)[0]
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
        text = text.rsplit("```", 1)[0]
    text = text.strip()
    return json.loads(text)


def process_batch(client: OpenAI, products: list[dict]) -> list[dict]:
    prompt = build_prompt(products)
    for attempt in range(3):
        try:
            r = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.05,
                max_tokens=4096,
            )
            text = r.choices[0].message.content
            return parse_response(text)
        except Exception as e:
            print(f"  error (attempt {attempt+1}): {e}")
            time.sleep(2 ** attempt)
    raise RuntimeError(f"Fallo tras 3 intentos para batch de {len(products)} productos")


def phase1_run():
    print("=== FASE 1: Normalizacion de productos ===")
    all_products = load_products()
    print(f"Total productos: {len(all_products)}")

    existing = load_checkpoint()
    done_ids = {r["id"] for r in existing} if existing else set()
    if existing:
        print(f"Checkpoint existente: {len(existing)} productos ya procesados")

    remaining = [p for p in all_products if p["id"] not in done_ids]
    print(f"Pendientes: {len(remaining)}")

    if not remaining:
        print("Todos los productos ya estan procesados")
        return existing

    batches = [remaining[i:i+BATCH_SIZE] for i in range(0, len(remaining), BATCH_SIZE)]
    print(f"Batches: {len(batches)} (tamano {BATCH_SIZE}, workers {MAX_WORKERS})")

    client = OpenAI(
        base_url=os.environ.get("OPENAI_API_BASE", "https://openrouter.ai/api/v1"),
        api_key=os.environ.get("OPENAI_API_KEY"),
    )

    all_results = existing or []
    completed = len(all_results)

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        fut_map = {pool.submit(process_batch, client, b): i for i, b in enumerate(batches)}
        try:
            for f in as_completed(fut_map):
                idx = fut_map[f]
                result = f.result()
                all_results.extend(result)
                completed += len(result)
                pct = completed / len(all_products) * 100
                print(f"  [{idx+1}/{len(batches)}] +{len(result)} → {completed}/{len(all_products)} ({pct:.1f}%)")
                if (idx + 1) % 10 == 0:
                    save_checkpoint(all_results)
        except KeyboardInterrupt:
            print("\nInterrumpido guardando checkpoint...")
            save_checkpoint(all_results)
            sys.exit(1)

    save_checkpoint(all_results)
    print(f"Fase 1 completada: {len(all_results)} productos agrupados")
    return all_results


# ── Phase 2: merge similar group names ──────────────────────────────

MERGE_PROMPT = """Eres un sistema de fusion de grupos de productos de supermercado.

Recibes una lista de nombres de grupos. Tu tarea es fusionar grupos que representan el MISMO producto pero con variantes menores en el nombre.

REGLAS:
1. Fusiona variantes menores DENTRO del grupo principal:
   - "leche semidesnatada sin lactosa" DEBE fusionarse con "leche semidesnatada"
   - "leche entera ecologica" DEBE fusionarse con "leche entera"
   - "margarina con sal" DEBE fusionarse con "margarina"
   - "yogur natural desnatado" DEBE fusionarse con "yogur natural"
   - "cola zero" DEBE fusionarse con "cola"
   
2. NO fusionar grupos que son fundamentalmente diferentes:
   - "leche entera" NO fusionar con "leche semidesnatada"
   - "chocolate con leche" NO fusionar con "leche entera"
   - "yogur de fresa" NO fusionar con "yogur natural"
   - "arroz redondo" NO fusionar con "arroz basmati"

3. El grupo destino debe ser el nombre mas comun y descriptivo.

4. Para cada grupo que deba fusionarse, indica "from" (nombre original) e "into" (nombre canonico donde se fusiona).
   Si un grupo no debe fusionarse, NO lo incluyas.

Devuelve SOLO JSON array: [{"from": "nombre original", "into": "nombre canonico"}, ...]"""


def build_merge_prompt(groups: list[str]) -> str:
    lines = ["Fusiona los grupos que sean equivalentes. Cada grupo aparece con un indice:\n"]
    for i, g in enumerate(groups):
        lines.append(f"{i}: {g}")
    lines.append("\nDevuelve SOLO el JSON array con from (nombre original) y into (nombre canonico).")
    return "\n".join(lines)


def phase2_merge(results: list[dict]) -> dict[str, str]:
    print("\n=== FASE 2: Fusion de grupos similares ===")
    unique_groups = sorted(set(r["group"] for r in results))
    print(f"Grupos unicos: {len(unique_groups)}")

    existing_merges = load_checkpoint(MERGE_CHECKPOINT)
    merge_map: dict[str, str] = {}
    if existing_merges:
        for m in existing_merges:
            merge_map[m["from"]] = m["into"]
        done = set(merge_map.keys())
        print(f"Checkpoint existente: {len(merge_map)} merges")

    client = OpenAI(
        base_url=os.environ.get("OPENAI_API_BASE", "https://openrouter.ai/api/v1"),
        api_key=os.environ.get("OPENAI_API_KEY"),
    )

    remaining = [g for g in unique_groups if g not in done]
    if remaining:
        merge_batches = [remaining[i:i+MERGE_BATCH_SIZE] for i in range(0, len(remaining), MERGE_BATCH_SIZE)]
        print(f"Batches de merge: {len(merge_batches)}")

        all_merges = existing_merges or []
        for i, batch in enumerate(merge_batches):
            prompt = build_merge_prompt(batch)
            for attempt in range(3):
                try:
                    r = client.chat.completions.create(
                        model=MODEL,
                        messages=[
                            {"role": "system", "content": MERGE_PROMPT},
                            {"role": "user", "content": prompt},
                        ],
                        temperature=0.05,
                        max_tokens=4096,
                    )
                    text = r.choices[0].message.content
                    merges = parse_response(text)
                    for m in merges:
                        merge_map[m["from"]] = m["into"]
                        all_merges.append(m)
                    print(f"  [{i+1}/{len(merge_batches)}] {len(merges)} merges en este batch")
                    time.sleep(0.5)
                    break
                except Exception as e:
                    print(f"  error merge batch {i} (attempt {attempt+1}): {e}")
                    time.sleep(2 ** attempt)

        save_checkpoint(all_merges, MERGE_CHECKPOINT)

    # Build final mapping: follow merge chains
    final_map = {}
    for g in unique_groups:
        target = g
        visited = set()
        while target in merge_map and target not in visited:
            visited.add(target)
            target = merge_map[target]
        final_map[g] = target

    merged_count = sum(1 for k, v in final_map.items() if k != v)
    final_unique = len(set(final_map.values()))
    print(f"Fusionados: {merged_count} grupos → {final_unique} grupos finales")
    return final_map


# ── Phase 3: write to matchings table ───────────────────────────────

def phase3_write(results: list[dict], merge_map: dict[str, str]):
    print("\n=== FASE 3: Escritura en matchings_product_matcher ===")
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("TRUNCATE matchings_product_matcher")
    print("TRUNCATE matchings_product_matcher OK")

    # Group products by final group name
    final_groups: dict[str, list[str]] = {}
    for r in results:
        final_name = merge_map.get(r["group"], r["group"])
        final_groups.setdefault(final_name, []).append(r["id"])

    inserted = 0
    for g_name, prod_ids in final_groups.items():
        g_uuid = group_id(g_name)
        for pid in prod_ids:
            cur.execute(
                "INSERT INTO matchings_product_matcher (group_id, product_id, confidence, matched_at) "
                "VALUES (%s::uuid, %s::uuid, 1.0, now()) "
                "ON CONFLICT (product_id) DO UPDATE SET group_id = EXCLUDED.group_id, "
                "confidence = 1.0, matched_at = now()",
                (g_uuid, pid),
            )
            inserted += 1
            if inserted % 10000 == 0:
                conn.commit()
                print(f"  insertados {inserted}...")

    conn.commit()
    conn.close()
    print(f"Fase 3 completada: {inserted} productos en {len(final_groups)} grupos")


# ── main ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    start = time.time()

    phase1_results = phase1_run()

    merge_map = phase2_merge(phase1_results)

    phase3_write(phase1_results, merge_map)

    elapsed = time.time() - start
    print(f"\n=== COMPLETADO en {elapsed/60:.1f} minutos ===")
