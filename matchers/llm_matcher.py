#!/usr/bin/env python3
"""LLM product matching — optimizado con paralelización y prompt compacto.

Usage:
    python3 matchers/llm_matcher.py                    # auto: free -> paid
    python3 matchers/llm_matcher.py --mode only-free
    python3 matchers/llm_matcher.py --mode only-paid

Environment:
    OPENAI_API_KEY, OPENAI_API_BASE (default: openrouter)
    LLM_MATCHER_MODE (auto | only-free | only-paid)
"""

import os, sys, time, uuid, json, logging, datetime, argparse, re, threading
import psycopg2, psycopg2.extras
from concurrent.futures import ThreadPoolExecutor, as_completed
from openai import OpenAI, APIError, RateLimitError, APITimeoutError

DB_DSN = "host=localhost dbname=misaevision user=misae password=misae"
BATCH_SIZE = 1000
N_WORKERS = 3
TABLE = "product_matchings"
CHECKPOINT = "matchers/llm_matcher_checkpoint.json"
FAILED_BATCHES = "matchers/llm_matcher_failed.json"
MAX_RETRIES = 5
TOKENS_PER_PROD_ESTIMATE = 65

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
    ("Coca-Cola Zero 2L", "Cola"),
    ("Cola Hacendado 1.5L", "Cola"),
    ("Yogur Natural Danone 4x125g", "Yogur natural"),
    ("Yogur de Fresa Hacendado 4x100g", "Yogur de fresa"),
    ("Arroz Redondo SOS 1kg", "Arroz redondo"),
    ("Arroz Basmati Hacendado 500g", "Arroz basmati"),
    ("Pan de Molde Integral Sin Corteza 400g", "Pan de molde integral"),
    ("Atun Claro en Aceite de Oliva 3 latas 80g", "Atun en aceite"),
    ("Atun Claro al Natural Hacendado 2 latas 100g", "Atun al natural"),
    ("Macarrones Garofalo 500g", "Pasta"),
    ("Espaguetis Garofalo 500g", "Pasta"),
    ("Galletas Maria Hacendado 400g", "Galletas"),
    ("Galletas Digestive Hacendado 300g", "Galletas"),
    ("Cerveza Heineken 33cl", "Cerveza"),
    ("Cerveza Sin Alcohol Heineken 33cl", "Cerveza sin alcohol"),
    ("Cafe Soluble Descafeinado Nescafe 100g", "Cafe soluble"),
    ("Cafe en Grano Arabica Hacendado 500g", "Cafe en grano"),
    ("Lentejas Hacendado 500g", "Lentejas"),
    ("Garbanzos Hacendado 500g", "Garbanzos"),
    ("Mantequilla sin sal Hacendado 250g", "Mantequilla"),
    ("Margarina vegetal Flora 500g", "Margarina"),
]

SYSTEM_PROMPT = """Asigna a cada producto un grupo canonico de 1-4 palabras.

REGLAS:
1. Fusionar variantes menores: sin lactosa, ecologico, con calcio, zero, light, descafeinado -> grupo base
2. Separar por diferencias fundamentales: entera|semidesnatada|desnatada, sabores, aceite|natural, soluble|grano, integral|blanco, con/sin alcohol
3. Fusionar por marca equivalente: Coca-Cola/Cola blanca -> Cola, Nutella/crema de cacao blanca -> Crema de cacao
4. Fusionar por categoria: Macarrones+Espaguetis -> Pasta, Maria+Digestive -> Galletas
5. NO fusionar legumbres distintas: Lentejas, Garbanzos, Judias son separados

EJEMPLOS:
{examples}

Productos:
{batch}

Responde SOLO un JSON array [[indice, "grupo"], ...].
Sin explicaciones ni formato adicional."""


class ModelRouter:
    def __init__(self, mode: str):
        self.mode = mode
        self.free_idx = 0
        self.consecutive_fails = 0
        self.successful_model = None
        self._lock = threading.Lock()

    def get_active_models(self) -> list[str]:
        with self._lock:
            if self.mode == "only-paid":
                return [PAID_MODEL]
            elif self.mode == "only-free":
                return FREE_MODELS[self.free_idx:]
            else:
                if self.successful_model:
                    return [self.successful_model] + FREE_MODELS + [PAID_MODEL]
                return FREE_MODELS + [PAID_MODEL]

    def report_success(self, model: str):
        with self._lock:
            self.consecutive_fails = 0
            self.successful_model = model
            if model in FREE_MODELS:
                self.free_idx = FREE_MODELS.index(model)

    def report_failure(self, model: str):
        with self._lock:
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
        extra = f" | {brand}" if brand else ""
        lines.append(f"{i}: {name}{extra}")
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
                text, pt, ct = call_model(client, model, prompt)
                parsed = validate_response(text, len(products))

                coverage = len(parsed) / len(products)
                if coverage < 0.9:
                    logging.warning(f"Batch {batch_num}: {model} solo {len(parsed)}/{len(products)} ({coverage:.0%}) {pt}+{ct}tok")
                    continue

                result = {}
                for idx, group in parsed:
                    result[products[idx]["id"]] = group

                router.report_success(model)
                logging.info(f"Batch {batch_num}: {model} -> {len(result)}/{len(products)} ({pt}+{ct}tok, intento {attempt+1})")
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
    logging.info(f"Mode: {mode}, Batch: {BATCH_SIZE}, Workers: {N_WORKERS}")
    logging.info(f"Log: {logpath}")

    client = OpenAI(
        base_url=os.environ.get("OPENAI_API_BASE", "https://openrouter.ai/api/v1"),
        api_key=os.environ.get("OPENAI_API_KEY"),
        max_retries=0,
    )

    all_products = load_products()
    total = len(all_products)
    logging.info(f"Total productos: {total}")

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

    worker_conns = [psycopg2.connect(DB_DSN) for _ in range(N_WORKERS)]
    for conn in worker_conns:
        create_table(conn)

    router = ModelRouter(mode)
    all_results = dict(existing.get("results", {})) if existing else {}
    start_time = time.time()
    lock = threading.Lock()
    failed_count = 0

    def worker(conn, batch, batch_idx):
        result = process_batch(client, router, batch, batch_idx)
        write_batch(conn, result)
        return batch_idx, result

    with ThreadPoolExecutor(max_workers=N_WORKERS) as pool:
        fut_to_batch = {}
        for idx, batch in enumerate(batches):
            wid = idx % N_WORKERS
            fut = pool.submit(worker, worker_conns[wid], batch, idx)
            fut_to_batch[fut] = idx

        for future in as_completed(fut_to_batch):
            batch_idx = fut_to_batch[future]
            try:
                bidx, result = future.result()
            except Exception as e:
                logging.error(f"Batch {batch_idx} worker CRASH: {e}")
                result = {}

            with lock:
                all_results.update(result)
                if not result:
                    failed_count += 1

                completed = len(all_results)
                pct = completed / total * 100
                elapsed = time.time() - start_time
                rate = completed / elapsed * 60 if elapsed > 0 else 0
                eta = (total - completed) / rate * 60 if rate > 0 else 0

            groups = len(set(all_results.values()))

            logging.info(
                f"[{batch_idx+1}/{len(batches)}] +{len(result)} -> "
                f"{completed}/{total} ({pct:.1f}%) "
                f"{rate:.0f} prod/min, ETA: {eta:.0f} min, "
                f"grupos: {groups}"
            )

            if (batch_idx + 1) % 5 == 0:
                with lock:
                    save_checkpoint({
                        "results": all_results,
                        "group_stats": groups,
                        "timestamp": datetime.datetime.now().isoformat(),
                    })

    for conn in worker_conns:
        conn.close()

    save_checkpoint({
        "results": all_results,
        "group_stats": len(set(all_results.values())),
        "timestamp": datetime.datetime.now().isoformat(),
    })

    elapsed = time.time() - start_time
    groups = len(set(all_results.values()))
    logging.info(f"=== COMPLETADO en {elapsed/60:.1f} minutos ===")
    logging.info(f"{len(all_results)} productos en {groups} grupos unicos")

    if failed_count:
        logging.warning(f"{failed_count} batches fallaron. Revisa {FAILED_BATCHES}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["auto", "only-free", "only-paid"],
                        default=os.environ.get("LLM_MATCHER_MODE", "auto"))
    args = parser.parse_args()
    run(args.mode)
