#!/usr/bin/env python3
"""LLM product matching — multi-model with fallback.

Usage:
    python3 matchers/llm_matcher.py                    # auto: free -> paid
    python3 matchers/llm_matcher.py --mode only-free   # solo modelos gratis
    python3 matchers/llm_matcher.py --mode only-paid   # solo DeepSeek Flash (pago)

Environment:
    OPENAI_API_KEY, OPENAI_API_BASE  (default: openrouter)
    LLM_MATCHER_MODE  (auto | only-free | only-paid)
"""

import os, sys, time, uuid, json, logging, datetime, argparse, re
import psycopg2, psycopg2.extras
from concurrent.futures import ThreadPoolExecutor, as_completed
from openai import OpenAI, APIError, RateLimitError, APITimeoutError

DB_DSN = "host=localhost dbname=misaevision user=misae password=misae"
BATCH_SIZE = 500
TABLE = "product_matchings"
CHECKPOINT = "matchers/llm_matcher_checkpoint.json"
FAILED_BATCHES = "matchers/llm_matcher_failed.json"
MAX_RETRIES = 5

FREE_MODELS = [
    "qwen/qwen3-next-80b-a3b-instruct:free",
    "meta-llama/llama-3.3-70b-instruct:free",
    "nvidia/nemotron-3-nano-30b-a3b:free",
    "cognitivecomputations/dolphin-mistral-24b-venice-edition:free",
]
PAID_MODEL = "deepseek/deepseek-v4-flash"

EXAMPLES = [
    ("Leche Semidesnatada Hacendado 1L", "Leche semidesnatada"),
    ("Leche Entera Alimerka 1L", "Leche entera"),
    ("Leche Desnatada Calcio Mercadona 1L", "Leche desnatada"),
    ("Leche Semidesnatada Sin Lactosa Hacendado 1L", "Leche semidesnatada"),
    ("Leche Entera Ecologica Alimerka 1L", "Leche entera"),
    ("Coca-Cola Zero 2L", "Cola"),
    ("Cola Hacendado 1.5L", "Cola"),
    ("Fanta Naranja 2L", "Naranja"),
    ("Agua Mineral Font Vella 1.5L", "Agua mineral"),
    ("Yogur Natural Danone 4x125g", "Yogur natural"),
    ("Yogur Natural Desnatado Danone 4x125g", "Yogur natural"),
    ("Yogur de Fresa Hacendado 4x100g", "Yogur de fresa"),
    ("Yogur de Limon Hacendado 4x100g", "Yogur de limon"),
    ("Arroz Redondo SOS 1kg", "Arroz redondo"),
    ("Arroz Basmati Hacendado 500g", "Arroz basmati"),
    ("Arroz Vaporizado SOS 1kg", "Arroz vaporizado"),
    ("Pan de Molde Integral Bimbo 600g", "Pan de molde integral"),
    ("Pan de Molde Blanco Bimbo 600g", "Pan de molde blanco"),
    ("Pan de Molde Integral Sin Corteza 400g", "Pan de molde integral"),
    ("Aceite Oliva Virgen Extra Carbonell 1L", "Aceite de oliva"),
    ("Aceite de Girasol Hacendado 1L", "Aceite de girasol"),
    ("Cafe Soluble Nescafe 200g", "Cafe soluble"),
    ("Cafe en Grano Arabica Hacendado 500g", "Cafe en grano"),
    ("Cafe Descafeinado Soluble Nescafe 100g", "Cafe soluble"),
    ("Atun Claro en Aceite de Oliva 3 latas 80g", "Atun en aceite"),
    ("Atun Claro al Natural Hacendado 2 latas 100g", "Atun al natural"),
    ("Tomate Frito Hacendado 400g", "Tomate frito"),
    ("Tomate Natural Triturado Hacendado 500g", "Tomate triturado"),
    ("Macarrones Garofalo 500g", "Pasta"),
    ("Espaguetis Garofalo 500g", "Pasta"),
    ("Galletas Maria Hacendado 400g", "Galletas"),
    ("Galletas Digestive Hacendado 300g", "Galletas"),
    ("Mantequilla sin sal Hacendado 250g", "Mantequilla"),
    ("Margarina vegetal Flora 500g", "Margarina"),
    ("Huevos XL Hacendado 12 uds", "Huevos"),
    ("Huevos Camperos 6 uds", "Huevos"),
    ("Queso Crema Philadelphia 200g", "Queso crema"),
    ("Queso Fresco Burgos Hacendado 250g", "Queso fresco"),
    ("Cerveza Heineken 33cl", "Cerveza"),
    ("Cerveza Sin Alcohol Heineken 33cl", "Cerveza sin alcohol"),
    ("Chorizo Iberico Hacendado 200g", "Chorizo"),
    ("Salchichon Iberico Hacendado 200g", "Salchichon"),
    ("Lentejas Hacendado 500g", "Lentejas"),
    ("Garbanzos Hacendado 500g", "Garbanzos"),
    ("Judias Blancas Hacendado 500g", "Judias"),
    ("Pechuga de Pollo Entera 500g", "Pechuga de pollo"),
    ("Pechuga de Pavo Entera 500g", "Pechuga de pavo"),
    ("Solomillo de Cerdo 400g", "Solomillo de cerdo"),
    ("Lomo de Cerdo Adobado 400g", "Lomo adobado"),
    ("Papel Higienico Bosque Verde 12 rollos", "Papel higienico"),
    ("Papel de Cocina Bosque Verde 3 rollos", "Papel de cocina"),
    ("Detergente Lavadora Liquido Colom 30 lavados", "Detergente lavadora"),
    ("Suavizante Tenuеl 30 lavados", "Suavizante"),
    ("Lavavajillas Manual Fairy 500ml", "Lavavajillas"),
    ("Champu Deliplus Cabello Normal 400ml", "Champu"),
    ("Gel de Cuerpo Deliplus 500ml", "Gel de ducha"),
    ("Cacao Soluble Cola Cao 400g", "Cacao soluble"),
    ("Crema de Cacao Nutella 400g", "Crema de cacao"),
    ("Leche Condensada Hacendado 200g", "Leche condensada"),
    ("Natillas Chocolate Hacendado 4x100g", "Natillas"),
    ("Flan de Huevo Hacendado 4x100g", "Flan"),
]

SYSTEM_PROMPT = """Eres un sistema de clasificacion de productos de supermercado.
Asigna a cada producto un NOMBRE DE GRUPO generico de 1-4 palabras.

REGLAS ESTRICTAS:

1. VARIANTES MENORES SIEMPRE se fusionan con el grupo principal:
   - "sin lactosa" -> fusionar (ej: leche semidesnatada SIN LACTOSA -> leche semidesnatada)
   - "ecologico" / "bio" -> fusionar
   - "con calcio" / "con fibra" / "con proteinas" -> fusionar
   - "zero" / "light" / "bajo en grasa" / 0% -> fusionar
   - "descafeinado" -> fusionar con cafe normal

2. SEPARAR por diferencias FUNDAMENTALES:
   - Leche entera | Leche semidesnatada | Leche desnatada (SEPARADOS)
   - Yogur natural | Yogur de fresa | Yogur de limon (SEPARADOS por sabor)
   - Pan integral | Pan blanco (SEPARADOS)
   - Arroz redondo | Arroz basmati | Arroz vaporizado (SEPARADOS)
   - Atun en aceite | Atun al natural (SEPARADOS)
   - Cafe soluble | Cafe en grano (SEPARADOS)
   - Cerveza | Cerveza sin alcohol (SEPARADOS)

3. Fusionar por MARCA:
   - "Coca-Cola" y "Hacendado Cola" -> "Cola"
   - "Nutella" y "Hacendado crema de cacao" -> "Crema de cacao"
   - "Cola Cao" y "Hacendado cacao soluble" -> "Cacao soluble"
   - "Philadelphia" y "Hacendado queso crema" -> "Queso crema"

4. Fusionar por CATEGORIA:
   - "Macarrones" y "Espaguetis" -> "Pasta"
   - "Galletas Maria" y "Galletas Digestive" -> "Galletas"
   - "Lentejas" y "Garbanzos" SON DISTINTOS (legumbres diferentes)

5. FORMATO del nombre:
   - Primera letra MAYUSCULA, acentos correctos
   - Nombres propios: "Coca-Cola", "Nutella", "Philadelphia"
   - Minimo 1 palabra, maximo 4
   - Descriptivo, no copiar el nombre del producto

EJEMPLOS:
{examples}

Productos a clasificar:
{batch}

Responde SOLO con un JSON array de [indice, "nombre_grupo"].
Nada mas, ni antes ni despues.

Formato exacto: [[0, "leche entera"], [1, "leche semidesnatada"], ...]"""


class LLMError(Exception):
    pass


class ModelRouter:
    def __init__(self, mode: str):
        self.mode = mode
        self.free_idx = 0
        self.consecutive_fails = 0
        self.successful_model = None

    def get_active_models(self) -> list[str]:
        if self.mode == "only-paid":
            return [PAID_MODEL]
        elif self.mode == "only-free":
            return FREE_MODELS[self.free_idx:]
        else:
            if self.successful_model:
                return [self.successful_model] + FREE_MODELS + [PAID_MODEL]
            return FREE_MODELS + [PAID_MODEL]

    def report_success(self, model: str):
        self.consecutive_fails = 0
        if model.startswith("openrouter/") or model == PAID_MODEL:
            self.successful_model = model
        elif model in FREE_MODELS:
            self.successful_model = model
            self.free_idx = FREE_MODELS.index(model)

    def report_failure(self, model: str):
        self.consecutive_fails += 1
        if self.consecutive_fails >= len(FREE_MODELS) * 2 and self.mode == "only-free":
            raise RuntimeError("Todos los modelos gratis fallaron repetidamente")


def setup_logging():
    ts = datetime.datetime.now().strftime("%Y-%m-%d-%H%M%S")
    logdir = os.path.join("logs", ts)
    os.makedirs(logdir, exist_ok=True)
    logpath = os.path.join(logdir, "llm_matcher.log")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(logpath, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )
    return logpath


def create_table(conn):
    cur = conn.cursor()
    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS {TABLE} (
            product_id UUID PRIMARY KEY REFERENCES products(id) ON DELETE CASCADE,
            group_name TEXT NOT NULL
        )
    """)
    conn.commit()


def load_products():
    conn = psycopg2.connect(DB_DSN)
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("""
        SELECT id::text, name, brand, category_name, supermarket
        FROM products
        WHERE supermarket IS NOT NULL
        ORDER BY supermarket, name
    """)
    rows = cur.fetchall()
    conn.close()
    return rows


def save_checkpoint(data: dict):
    with open(CHECKPOINT, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_checkpoint() -> dict | None:
    if os.path.exists(CHECKPOINT) and os.path.getsize(CHECKPOINT) > 0:
        with open(CHECKPOINT) as f:
            return json.load(f)
    return None


def save_failed(batch_num: int, products: list, model: str, error: str):
    failed = []
    if os.path.exists(FAILED_BATCHES):
        with open(FAILED_BATCHES) as f:
            failed = json.load(f)
    failed.append({
        "batch": batch_num,
        "model": model,
        "error": error,
        "product_ids": [p["id"] for p in products],
        "product_names": [p["name"] for p in products],
        "timestamp": datetime.datetime.now().isoformat(),
    })
    with open(FAILED_BATCHES, "w") as f:
        json.dump(failed, f, ensure_ascii=False, indent=2)


def build_batch_prompt(products: list[dict]) -> str:
    lines = []
    for i, p in enumerate(products):
        name = p["name"]
        brand = p.get("brand") or ""
        cat = p.get("category_name") or ""
        sup = p.get("supermarket") or ""
        extra = f" | {brand}" if brand else ""
        extra += f" | {cat}" if cat else ""
        lines.append(f"Producto {i}: {name}{extra}")
    return "\n".join(lines)


def validate_response(text: str, expected_count: int) -> list[tuple[int, str]]:
    results = []
    seen_indices = set()

    text = text.strip()
    m = re.search(r'```(?:json)?\s*([\s\S]*?)```', text)
    if m:
        text = m.group(1).strip()

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        # Try to find JSON array in brackets
        m = re.search(r'\[[\s\S]*?\]', text)
        if m:
            try:
                parsed = json.loads(m.group(0))
            except (json.JSONDecodeError, IndexError):
                return []
        else:
            return []

    if not isinstance(parsed, list):
        return []

    for item in parsed:
        if not isinstance(item, (list, tuple)) or len(item) < 2:
            continue
        try:
            idx = int(item[0])
            group = str(item[1]).strip()
        except (ValueError, TypeError):
            continue
        if not group or idx in seen_indices or idx < 0 or idx >= expected_count:
            continue
        seen_indices.add(idx)
        results.append((idx, group))

    return results


def call_model(client: OpenAI, model: str, prompt: str, timeout: int = 300) -> str:
    r = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.05,
        timeout=timeout,
    )
    return r.choices[0].message.content


def process_batch(
    client: OpenAI,
    router: ModelRouter,
    products: list[dict],
    batch_num: int,
) -> dict[str, str]:
    batch_input = build_batch_prompt(products)
    examples_str = "\n".join(f"  Producto: {p} -> {g}" for p, g in EXAMPLES)
    prompt = SYSTEM_PROMPT.replace("{examples}", examples_str).replace("{batch}", batch_input)

    for attempt in range(MAX_RETRIES):
        models_to_try = router.get_active_models()

        last_model = ""
        for model in models_to_try:
            last_model = model
            try:
                text = call_model(client, model, prompt)
                parsed = validate_response(text, len(products))

                coverage = len(parsed) / len(products)
                if coverage < 0.9:
                    logging.warning(f"Batch {batch_num}: {model} solo {len(parsed)}/{len(products)} ({coverage:.0%})")
                    continue

                result = {}
                for idx, group in parsed:
                    result[products[idx]["id"]] = group

                router.report_success(model)
                logging.info(f"Batch {batch_num}: {model} -> {len(result)}/{len(products)} (intento {attempt+1})")
                return result

            except (RateLimitError, APITimeoutError):
                logging.warning(f"Batch {batch_num}: {model} RATE-LIMITED")
                time.sleep(10)
                continue
            except APIError as e:
                logging.warning(f"Batch {batch_num}: {model} API-ERROR {e.status_code}: {e.message[:100]}")
                time.sleep(2)
                continue
            except Exception as e:
                logging.warning(f"Batch {batch_num}: {model} ERROR: {e}")
                continue

        if last_model:
            router.report_failure(last_model)
        time.sleep(2 ** attempt)

    save_failed(batch_num, products, "all-models", f"fallo tras {MAX_RETRIES} intentos")
    logging.error(f"Batch {batch_num}: TODOS los modelos fallaron. Guardado en failed_batches.")
    return {}


def write_batch(conn, results: dict):
    if not results:
        return
    cur = conn.cursor()
    rows = [(pid, gname) for pid, gname in results.items()]
    cur.executemany(
        f"INSERT INTO {TABLE} (product_id, group_name) VALUES (%s::uuid, %s) "
        f"ON CONFLICT (product_id) DO UPDATE SET group_name = EXCLUDED.group_name",
        rows,
    )
    conn.commit()


def run(mode: str):
    logpath = setup_logging()
    logging.info(f"=== LLM Product Matcher ===")
    logging.info(f"Mode: {mode}, Batch: {BATCH_SIZE}")
    logging.info(f"Log: {logpath}")

    client = OpenAI(
        base_url=os.environ.get("OPENAI_API_BASE", "https://openrouter.ai/api/v1"),
        api_key=os.environ.get("OPENAI_API_KEY"),
        max_retries=0,
    )

    all_products = load_products()
    logging.info(f"Total productos: {len(all_products)}")

    existing = load_checkpoint()
    done_ids = set(existing.get("results", {}).keys()) if existing else set()
    if existing:
        logging.info(f"Checkpoint: {len(done_ids)} productos ya procesados")
        logging.info(f"Grupos unicos: {existing.get('group_stats', 0)}")

    remaining = [p for p in all_products if p["id"] not in done_ids]
    logging.info(f"Pendientes: {len(remaining)}")

    if not remaining:
        logging.info("Todos los productos ya estan procesados")
        return

    batches = [remaining[i:i+BATCH_SIZE] for i in range(0, len(remaining), BATCH_SIZE)]
    logging.info(f"Batches: {len(batches)}")

    conn = psycopg2.connect(DB_DSN)
    create_table(conn)

    router = ModelRouter(mode)
    all_results = dict(existing.get("results", {})) if existing else {}
    completed = len(all_results)
    start_time = time.time()
    failed_batches_logged = 0

    for batch_idx, batch in enumerate(batches):
        result = process_batch(client, router, batch, batch_idx)
        all_results.update(result)
        write_batch(conn, result)

        if not result:
            failed_batches_logged += 1

        completed = len(all_results)
        pct = completed / len(all_products) * 100
        elapsed = time.time() - start_time
        rate = completed / elapsed * 60 if elapsed > 0 else 0
        eta = (len(all_products) - completed) / rate * 60 if rate > 0 else 0
        groups = len(set(all_results.values()))

        logging.info(
            f"[{batch_idx+1}/{len(batches)}] +{len(result)} -> "
            f"{completed}/{len(all_products)} ({pct:.1f}%) "
            f"{rate:.0f} prod/min, ETA: {eta:.0f} min, "
            f"grupos: {groups}"
        )

        if (batch_idx + 1) % 5 == 0:
            save_checkpoint({
                "results": all_results,
                "group_stats": len(set(all_results.values())),
                "timestamp": datetime.datetime.now().isoformat(),
            })

    save_checkpoint({
        "results": all_results,
        "group_stats": len(set(all_results.values())),
        "timestamp": datetime.datetime.now().isoformat(),
    })
    conn.close()

    elapsed = time.time() - start_time
    groups = len(set(all_results.values()))
    logging.info(f"=== COMPLETADO en {elapsed/60:.1f} minutos ===")
    logging.info(f"{completed} productos en {groups} grupos unicos")

    if failed_batches_logged:
        logging.warning(f"{failed_batches_logged} batches fallaron. Revisa {FAILED_BATCHES}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["auto", "only-free", "only-paid"],
                        default=os.environ.get("LLM_MATCHER_MODE", "auto"))
    args = parser.parse_args()
    run(args.mode)
