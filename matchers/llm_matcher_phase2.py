#!/usr/bin/env python3
"""LLM product matching phase 2 — merge overly specific groups into broader canonical groups.

Usage:
    python3 matchers/llm_matcher_phase2.py [--max-size N]

    --max-size N   Only process groups with <= N products (default: 5, 0 = all)

Environment:
    OPENAI_API_KEY, OPENAI_API_BASE (default: openrouter)

Reads distinct group_name from product_matchings table, sends them in
batches to DeepSeek V4 Flash to merge overly specific groups into
broader canonical groups, and updates the table via UPDATE.
Checkpoint every 10 batches. Resume on restart.
Final checkpoint saved at end with all merge rules for supervision.
"""

import os, sys, time, json, logging, datetime, re, argparse
import psycopg2, psycopg2.extras
from openai import OpenAI, APIError, RateLimitError, APITimeoutError

DB_DSN = "host=localhost dbname=misaevision user=misae password=misae"
BATCH_SIZE = 200
MODEL = "deepseek/deepseek-v4-flash"
TABLE = "product_matchings"
CHECKPOINT = "matchers/llm_phase2_checkpoint.json"
FAILED_BATCHES = "matchers/llm_phase2_failed.json"
MAX_RETRIES = 3

COST_PER_M_INPUT = 0.09
COST_PER_M_OUTPUT = 0.18

MERGE_PROMPT = """Asigna a cada grupo un nombre CANONICO mas amplio. Fusiona variantes.

REGLAS (MUY IMPORTANTE):
1. Fusiona SIEMPRE variantes con calificativos menores: "sin lactosa" -> fusionar con base, "con calcio" -> fusionar con base, "ecologico" -> fusionar con base, "bio" -> fusionar con base, "light" -> fusionar con base, "zero" -> fusionar con base, "0%" -> fusionar con base
2. Fusiona variantes ortograficas: "Aceite oliva" y "Aceite de oliva" -> "Aceite de oliva"
3. Fusiona variantes de tipo: "arroz 3 delicias" y "arroz tres delicias" -> "Arroz 3 delicias"
4. Fusiona por categoria amplia: "macarrones" y "espaguetis" -> "Pasta"
5. NO SEPARAR por marca, formato, envase, peso
6. SEPARAR SOLO diferencias fundamentales: entera/semidesnatada/desnatada, soluble/grano, fresa/natural/integral/blanco, con alcohol/sin alcohol
7. Los nombres deben ser de 1-4 palabras, en espanol, en minusculas excepto primera letra
8. Mantener el grupo mas comun como canonico. Si "Leche desnatada" (166 prods) y "Leche desnatada sin lactosa" (8 prods), usar "Leche desnatada". Usa el numero de productos como guia.

EJEMPLOS:
  0: Leche semidesnatada sin lactosa (12 prods) | ejemplo: Hacendado Leche semidesnatada sin lactosa 1L -> Leche semidesnatada
  1: Aceite de oliva virgen extra (45 prods) | ejemplo: Carbonell Aceite de oliva virgen extra 1L -> Aceite de oliva virgen extra
  2: Leche desnatada calcio (4 prods) | ejemplo: Central Lechera Leche desnatada con calcio 1L -> Leche desnatada
  3: Chocolate con leche almendras (3 prods) | ejemplo: Nestle Chocolate con leche y almendras -> Chocolate con leche
  4: Aceite motor sintetico (2 prods) | ejemplo: Repsol Aceite motor sintetico 5W30 -> Aceite motor

Formato de entrada (cada linea):
indice: group_name (N prods) | ejemplo: sample_product_name

Formato de salida: JSON array [[indice, "nuevo grupo"], ...]
Sin explicaciones ni formato adicional."""


def setup_logging():
    ts = datetime.datetime.now().strftime("%Y-%m-%d-%H%M%S")
    logdir = os.path.join("logs", ts)
    os.makedirs(logdir, exist_ok=True)
    logpath = os.path.join(logdir, "llm_matcher_phase2.log")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(logpath, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )
    return logpath


def load_groups(conn, max_size: int = 0) -> list[dict]:
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    having = ""
    params = []
    if max_size > 0:
        having = "HAVING COUNT(*) <= %s"
        params = [max_size]
    cur.execute(f"""
        SELECT pm.group_name, MIN(p.name) AS sample_name, COUNT(*) AS product_count
        FROM {TABLE} pm
        JOIN products p ON p.id = pm.product_id
        GROUP BY pm.group_name
        {having}
        ORDER BY pm.group_name
    """, params)
    return cur.fetchall()


def save_checkpoint(data: dict):
    with open(CHECKPOINT, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_checkpoint() -> dict | None:
    if os.path.exists(CHECKPOINT) and os.path.getsize(CHECKPOINT) > 0:
        with open(CHECKPOINT) as f:
            return json.load(f)
    return None


def save_failed(batch_num: int, groups: list, model: str, error: str):
    failed = []
    if os.path.exists(FAILED_BATCHES):
        with open(FAILED_BATCHES) as f:
            failed = json.load(f)
    failed.append({
        "batch": batch_num,
        "model": model,
        "error": error,
        "groups": [g["group_name"] for g in groups],
        "timestamp": datetime.datetime.now().isoformat(),
    })
    with open(FAILED_BATCHES, "w") as f:
        json.dump(failed, f, ensure_ascii=False, indent=2)


def build_batch_prompt(groups: list[dict]) -> str:
    lines = []
    for i, g in enumerate(groups):
        name = g["group_name"]
        sample = g.get("sample_name", "")
        count = g.get("product_count", 0)
        lines.append(f"{i}: {name} ({count} prods) | ejemplo: {sample}")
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


def call_model(client: OpenAI, model: str, prompt: str, timeout: int = 300) -> tuple[str, int, int]:
    r = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.05,
        timeout=timeout,
    )
    text = r.choices[0].message.content
    usage = getattr(r, "usage", None)
    prompt_tokens = usage.prompt_tokens if usage else 0
    completion_tokens = usage.completion_tokens if usage else 0
    return text, prompt_tokens, completion_tokens


def process_batch(
    client: OpenAI,
    groups: list[dict],
    batch_num: int,
) -> tuple[dict[str, str], int, int]:
    batch_input = build_batch_prompt(groups)
    prompt = MERGE_PROMPT + "\n\nGrupos:\n" + batch_input

    total_pt = 0
    total_ct = 0

    for attempt in range(MAX_RETRIES):
        try:
            text, pt, ct = call_model(client, MODEL, prompt)
            total_pt += pt
            total_ct += ct
            parsed = validate_response(text, len(groups))

            coverage = len(parsed) / len(groups)
            if coverage < 0.9:
                logging.warning(
                    f"Batch {batch_num}: solo {len(parsed)}/{len(groups)} "
                    f"({coverage:.0%}) {pt}+{ct}tok"
                )
                continue

            result = {}
            for idx, new_group in parsed:
                old_group = groups[idx]["group_name"]
                if new_group != old_group:
                    result[old_group] = new_group

            changed = len(result)
            logging.info(
                f"Batch {batch_num}: {changed} cambiados, {len(groups) - changed} sin cambio "
                f"({pt}+{ct}tok, intento {attempt+1})"
            )
            return result, total_pt, total_ct

        except (RateLimitError, APITimeoutError):
            logging.warning(f"Batch {batch_num}: RATE-LIMITED")
            time.sleep(10)
            continue
        except APIError as e:
            logging.warning(f"Batch {batch_num}: API-ERROR {e.status_code}: {e.message[:100]}")
            time.sleep(2)
            continue
        except Exception as e:
            logging.warning(f"Batch {batch_num}: ERROR: {e}")
            continue

    save_failed(batch_num, groups, MODEL, f"fallo tras {MAX_RETRIES} intentos")
    logging.error(f"Batch {batch_num}: TODOS los intentos fallaron. Guardado en failed_batches.")
    return {}, total_pt, total_ct


def update_batch(conn, changes: dict[str, str]) -> int:
    if not changes:
        return 0
    cur = conn.cursor()
    total_affected = 0
    for old_group, new_group in changes.items():
        sql = f"UPDATE {TABLE} SET group_name = %s WHERE group_name = %s"
        logging.debug(f"SQL: {cur.mogrify(sql, (new_group, old_group)).decode()}")
        cur.execute(sql, (new_group, old_group))
        total_affected += cur.rowcount
    conn.commit()
    return total_affected


def count_groups(conn) -> int:
    cur = conn.cursor()
    cur.execute(f"SELECT COUNT(DISTINCT group_name) FROM {TABLE}")
    return cur.fetchone()[0]


def run():
    parser = argparse.ArgumentParser(description="Phase 2 — LLM group merging")
    parser.add_argument("--max-size", type=int, default=5,
                        help="Only process groups with <= N products (0 = all, default: 5)")
    args = parser.parse_args()

    logpath = setup_logging()
    logging.info("=== LLM Product Matcher Phase 2 — Group Merging ===")
    logging.info(f"Model: {MODEL}, Batch size: {BATCH_SIZE}, Max retries: {MAX_RETRIES}")
    logging.info(f"Max group size: {'all' if args.max_size == 0 else args.max_size}")
    logging.info(f"Log: {logpath}")

    client = OpenAI(
        base_url=os.environ.get("OPENAI_API_BASE", "https://openrouter.ai/api/v1"),
        api_key=os.environ.get("OPENAI_API_KEY"),
        max_retries=0,
    )

    conn = psycopg2.connect(DB_DSN)
    all_groups = load_groups(conn, args.max_size)
    total_groups = len(all_groups)
    logging.info(f"Total grupos a procesar: {total_groups}")

    existing = load_checkpoint()
    all_processed = set(existing.get("processed", [])) if existing else set()
    all_changes = dict(existing.get("merged", {})) if existing else {}

    if existing:
        logging.info(f"Checkpoint recuperado: {len(all_changes)} reglas, {len(all_processed)} grupos procesados")

    remaining = [g for g in all_groups if g["group_name"] not in all_processed]
    logging.info(f"Grupos pendientes: {len(remaining)}")

    if not remaining:
        logging.info("Todos los grupos ya estan procesados")
        final_groups = count_groups(conn)
        logging.info(f"Grupos actuales en DB: {final_groups}")
        conn.close()
        return

    batches = [remaining[i:i + BATCH_SIZE] for i in range(0, len(remaining), BATCH_SIZE)]
    logging.info(f"Batches: {len(batches)}")

    start_time = time.time()
    total_prompt_tokens = 0
    total_completion_tokens = 0
    failed_count = 0

    for idx, batch in enumerate(batches):
        batch_num = idx + 1
        batch_group_names = [g["group_name"] for g in batch]

        changes, pt, ct = process_batch(client, batch, batch_num)
        total_prompt_tokens += pt
        total_completion_tokens += ct

        if changes:
            affected = update_batch(conn, changes)
            all_changes.update(changes)
            # Log sample merge rules for visibility
            sample_items = list(changes.items())[:3]
            sample_log = "; ".join(f'"{o}" → "{n}"' for o, n in sample_items)
            more = len(changes) - len(sample_items)
            logging.info(f"  -> {len(changes)} reglas, {affected} filas afectadas: {sample_log}{f' (+{more} más)' if more > 0 else ''}")
        else:
            failed_count += 1

        all_processed.update(batch_group_names)

        elapsed = time.time() - start_time
        rate = (idx + 1) / (elapsed / 60) if elapsed > 0 else 0

        first_g = batch_group_names[0] if batch_group_names else "?"
        last_g = batch_group_names[-1] if batch_group_names else "?"
        logging.info(
            f"[{batch_num}/{len(batches)}] +{len(changes)} reglas -> "
            f"{rate:.1f} batches/min | {first_g} … {last_g}"
        )

        if batch_num % 5 == 0:
            groups_now = count_groups(conn)
            save_checkpoint({
                "merged": all_changes,
                "processed": sorted(all_processed),
                "timestamp": datetime.datetime.now().isoformat(),
            })
            reduction_pct = (total_groups - groups_now) / total_groups * 100
            logging.info(
                f"  CHECKPOINT: {groups_now} grupos (-{reduction_pct:.1f}%)"
            )

    final_groups = count_groups(conn)
    elapsed = time.time() - start_time
    reduction_pct = (total_groups - final_groups) / total_groups * 100

    cost = (total_prompt_tokens / 1_000_000 * COST_PER_M_INPUT +
            total_completion_tokens / 1_000_000 * COST_PER_M_OUTPUT)

    save_checkpoint({
        "merged": all_changes,
        "processed": sorted(all_processed),
        "timestamp": datetime.datetime.now().isoformat(),
    })

    conn.close()

    logging.info(f"=== COMPLETADO en {elapsed/60:.1f} minutos ===")
    logging.info(f"Grupos BEFORE: {total_groups}")
    logging.info(f"Grupos AFTER:  {final_groups}")
    logging.info(f"Reduccion:     {reduction_pct:.1f}%")
    logging.info(f"Reglas merge:  {len(all_changes)}")
    logging.info(f"Tokens prompt: {total_prompt_tokens}")
    logging.info(f"Tokens output: {total_completion_tokens}")
    logging.info(f"Coste est.:    ${cost:.4f}")

    if failed_count:
        logging.warning(f"{failed_count} batches fallaron. Revisa {FAILED_BATCHES}")

    print(f"\n{'=' * 50}")
    print(f"  Grupos BEFORE:  {total_groups}")
    print(f"  Grupos AFTER:   {final_groups}")
    print(f"  Reduccion:      {reduction_pct:.1f}%")
    print(f"  Coste estimado: ${cost:.4f}")
    print(f"  Tiempo:         {elapsed:.0f}s ({elapsed/60:.1f} min)")
    print(f"{'=' * 50}")


if __name__ == "__main__":
    run()
