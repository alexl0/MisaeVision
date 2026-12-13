#!/usr/bin/env python3
"""FastAPI backend for MisaeVision"""
from fastapi import FastAPI, Query, Body, HTTPException, Request, Response
from typing import Any
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import psycopg2, psycopg2.extras, os, hashlib, secrets, time, threading, json
from psycopg2 import pool as pgpool
from collections import defaultdict, deque

DB_DSN = os.environ.get(
    "MISAE_DB_DSN",
    "host=localhost dbname=misaevision user=misae password=misae",
)
STATIC_DIR = os.path.join(os.path.dirname(__file__), "frontend", "static")

# Latest price, preferring rows whose promotion window has not expired:
# among valid rows the most recent wins; if every row is expired, the most
# recent expired row is used (better than showing nothing). `promotion_end`
# is a DATE, so the end day itself is still valid.
CURRENT_PRICE_ORDER = (
    "(pr.promotion_end IS NOT NULL AND pr.promotion_end < CURRENT_DATE), "
    "pr.captured_at DESC"
)

# Normalized text expression backed by the pg_trgm index
# (idx_products_name_norm_trgm). Use NORM.format("column") in SQL.
NORM = "immutable_unaccent(lower({}))"

app = FastAPI(title="MisaeVision API", version="0.1")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

if os.path.isdir(STATIC_DIR):
    app.mount("/api/static", StaticFiles(directory=STATIC_DIR), name="static")


# ── Connection pool ───────────────────────────────────────────────────────
# One connection per request was fine for low traffic, but opening/closing a
# TCP+auth connection per query caps throughput and can exhaust PostgreSQL's
# max_connections under bursts. The wrapper returns the connection to the pool
# on close() so every existing `conn.close()` keeps working.
_pool = None
try:
    _pool = pgpool.ThreadedConnectionPool(2, 30, DB_DSN)
except Exception as e:  # DB down at startup: fall back to direct connections
    print(f"WARN: no se pudo crear el pool ({e}); usando conexiones directas")


class _PooledConn:
    def __init__(self, conn):
        self._conn = conn

    def __getattr__(self, item):
        return getattr(self._conn, item)

    def close(self):
        conn, self._conn = self._conn, None
        if conn is None:
            return
        try:
            _pool.putconn(conn, close=bool(conn.closed))
        except Exception:
            try:
                conn.close()
            except Exception:
                pass


def db():
    if _pool is None:
        return psycopg2.connect(DB_DSN)
    try:
        return _PooledConn(_pool.getconn())
    except pgpool.PoolError:
        return psycopg2.connect(DB_DSN)


_stats_cache = {"ts": 0.0, "data": None, "json": b""}


@app.get("/api/search")
def search(
    q: str = Query(default="", min_length=0),
    supermarkets: str = None,
    brand: str = None,
    category_id: str = None,
    category_name: str = None,
    group: str = None,
    sort_by: str = Query(default="unit_price", pattern="^(price|unit_price|name|supermarket)$"),
    order: str = Query(default="asc", pattern="^(asc|desc)$"),
    limit: int = 20,
    offset: int = 0,
):
    conn = db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    conditions = []
    params = []
    if q:
        import re
        normalized = re.sub(r'[-/\\_()+.,;:!?"\'«»]+', ' ', q)
        words = [w for w in normalized.split() if w]
        for word in words:
            like = f"%{word.lower()}%"
            # Normalized expression so the pg_trgm GIN index on
            # immutable_unaccent(lower(name)) is used (unaccent ILIKE was a
            # full scan: ~90 ms vs ~13 ms per word).
            conditions.append(
                f"({NORM.format('p.name')} LIKE {NORM.format('%s')} "
                f"OR {NORM.format('p.brand')} LIKE {NORM.format('%s')} "
                f"OR {NORM.format('p.supermarket')} LIKE {NORM.format('%s')})"
            )
            params.extend([like, like, like])

    if supermarkets:
        supers = [s.strip() for s in supermarkets.split(",") if s.strip()]
        if supers:
            placeholders = ", ".join("%s" for _ in supers)
            conditions.append(f"p.supermarket IN ({placeholders})")
            params.extend(supers)

    if brand:
        conditions.append(f"{NORM.format('p.brand')} LIKE {NORM.format('%s')}")
        params.append(f"%{brand.lower()}%")

    def is_uuid(s):
        try:
            import uuid
            uuid.UUID(s)
            return True
        except (ValueError, AttributeError):
            return False

    if category_id:
        if is_uuid(category_id):
            conditions.append("""p.category_id IN (
                WITH RECURSIVE descs AS (
                    SELECT id FROM categories WHERE id = %s::uuid
                    UNION ALL
                    SELECT c.id FROM categories c JOIN descs d ON c.parent_id = d.id
                )
                SELECT id FROM descs
            )""")
            params.append(category_id)
        else:
            conditions.append("p.category_name = %s")
            params.append(category_id)

    if category_name:
        conditions.append(f"{NORM.format('p.category_name')} LIKE {NORM.format('%s')}")
        params.append(category_name.lower())

    group_param = None
    if group:
        group_param = f"%{group}%"
        conditions.append("""
            EXISTS (
                SELECT 1 FROM product_matchings pm
                WHERE pm.product_id = p.id AND pm.group_name ILIKE %s
            )
        """)
        params.append(group_param)

    if not conditions:
        conn.close()
        return {"query": q, "results": [], "total": 0, "limit": limit, "offset": offset}

    # A product we have never seen a price for is useless in results (Lidl
    # creates a few from flyer links before the price is read). Products not
    # seen for 4 months are discontinued: hide them instead of showing a
    # frozen price.
    conditions.append("""EXISTS (SELECT 1 FROM prices prx
                          WHERE prx.product_id = p.id
                            AND prx.last_seen_at >= NOW() - INTERVAL '120 days')""")

    where = " AND ".join(conditions)
    dir = "ASC" if order == "asc" else "DESC"

    sort_col = sort_by
    order_params = []
    if sort_by == "supermarket":
        sort_col = "p.supermarket"
    elif sort_by == "name":
        sort_col = "p.name"
    elif sort_by == "unit_price":
        prefix = ""
        if q:
            # Relevance: products whose name starts with the query go first,
            # then the usual food/unit/price ordering (a juice with milk no
            # longer leads "leche").
            prefix = ("CASE WHEN immutable_unaccent(lower(p.name)) "
                      "LIKE immutable_unaccent(lower(%s)) || '%%' THEN 0 ELSE 1 END,")
            order_params.append(q)
        sort_col = prefix + """
                CASE WHEN p.is_food = false THEN 2
                     WHEN p.unit IN ('ud.', 'cápsulas', 'lavado', 'm') THEN 1
                     ELSE 0 END,
                CASE WHEN lp.last_seen_at < NOW() - INTERVAL '60 days' THEN 1 ELSE 0 END,
            NULLIF(lp.unit_price, 0)
        """
        nulls = "NULLS LAST"
    elif sort_by == "price":
        sort_col = "NULLIF(lp.price, 0)"
        nulls = "NULLS LAST"
    else:
        nulls = ""

    count_params = params[:]
    cur.execute(f"SELECT COUNT(*) FROM products p WHERE {where}", count_params)
    total_count = cur.fetchone()["count"]

    query = f"""
    SELECT p.id, p.name, p.brand, p.category_name, p.category_id, p.unit, p.thumbnail_url, p.source_url,
           p.supermarket, p.source, p.is_food, lp.price, lp.old_price, lp.unit_price, lp.unit_price_source, lp.chain,
           lp.is_promotion AND (lp.promotion_end IS NULL OR lp.promotion_end >= CURRENT_DATE) AS is_promotion,
           lp.promotion_start, lp.promotion_end, lp.last_seen_at,
           (SELECT group_name FROM product_matchings pm WHERE pm.product_id = p.id LIMIT 1) as match_group
    FROM products p
    LEFT JOIN LATERAL (
        SELECT pr.price, pr.old_price, pr.unit_price, pr.unit_price_source, s.chain,
               pr.promotion_start, pr.promotion_end, pr.is_promotion, pr.last_seen_at
        FROM prices pr JOIN stores s ON s.id = pr.store_id
        WHERE pr.product_id = p.id
        ORDER BY {CURRENT_PRICE_ORDER}
        LIMIT 1
    ) lp ON true
    WHERE {where}
    ORDER BY {sort_col} {dir} {nulls}, p.id
    LIMIT %s OFFSET %s
    """
    params.extend(order_params)
    params.append(str(limit))
    params.append(str(offset))

    cur.execute(query, params)
    results = cur.fetchall()
    conn.close()
    return {"query": q, "results": results, "total": total_count, "limit": limit, "offset": offset}


@app.get("/api/brands")
def list_brands(q: str = Query(default=""), supermarket: str = None):
    conn = db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    params = []
    sql = "SELECT DISTINCT brand FROM products WHERE brand IS NOT NULL AND brand != ''"
    if q:
        params.append(f"%{q}%")
        sql += " AND brand ILIKE %s"
    if supermarket:
        params.append(supermarket)
        sql += " AND supermarket = %s"
    sql += " ORDER BY brand"
    if q:
        sql += " LIMIT 20"
    cur.execute(sql, params)
    results = [r["brand"] for r in cur.fetchall()]
    conn.close()
    return {"brands": results}


@app.get("/api/products/{product_id}")
def product_detail(
    product_id: str,
    matches_offset: int = Query(default=0, ge=0),
    matches_limit: int = Query(default=20, ge=1, le=200),
    matches_q: str = Query(default=""),
    matches_supermarkets: str = Query(default=""),
    matches_group: str = Query(default=""),
    matches_sort_by: str = Query(default="unit_price", pattern="^(unit_price|price|name|supermarket)$"),
    matches_order: str = Query(default="asc", pattern="^(asc|desc)$"),
):
    conn = db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("SELECT * FROM products WHERE id::text = %s OR external_id = %s", (product_id, product_id))
        p = cur.fetchone()
        if not p:
            return {"error": "not found"}
        cur.execute(
            """SELECT pr.price, pr.old_price, pr.unit_price, pr.unit_price_source,
                      pr.is_promotion AND (pr.promotion_end IS NULL OR pr.promotion_end >= CURRENT_DATE) AS is_promotion,
                      pr.promotion_details, pr.promotion_start, pr.promotion_end,
                      pr.captured_at, pr.last_seen_at, pr.source, s.chain
               FROM prices pr JOIN stores s ON pr.store_id = s.id
               WHERE pr.product_id = %s ORDER BY pr.captured_at DESC""",
            (p["id"],),
        )
        prices = cur.fetchall()
        p["chain"] = prices[0]["chain"] if prices else p.get("supermarket")

        # Current price: latest row whose promotion is still valid (falls back
        # to the latest row if every observation is expired).
        cur.execute(
            f"""SELECT pr.price, pr.old_price, pr.unit_price, pr.unit_price_source,
                       pr.is_promotion AND (pr.promotion_end IS NULL OR pr.promotion_end >= CURRENT_DATE) AS is_promotion,
                       pr.promotion_start, pr.promotion_end, pr.captured_at,
                       pr.last_seen_at, s.chain
                FROM prices pr JOIN stores s ON pr.store_id = s.id
                WHERE pr.product_id = %s
                ORDER BY {CURRENT_PRICE_ORDER} LIMIT 1""",
            (p["id"],),
        )
        current = cur.fetchone()

        # Historial de 90 días: precio habitual (mediana) y mínimo. Sirve para
        # saber si hoy es buen momento (pescado, carne, fruta cambian mucho).
        cur.execute("""
            SELECT count(*) AS n,
                   min(price) AS min_price,
                   percentile_cont(0.5) WITHIN GROUP (ORDER BY price) AS median_price,
                   max(price) AS max_price,
                   (max(captured_at)::date - min(captured_at)::date) AS span_days
            FROM prices
            WHERE product_id = %s AND price > 0
              AND captured_at >= NOW() - INTERVAL '90 days'
        """, (p["id"],))
        st = cur.fetchone()
        history = None
        if st and st["n"] and st["n"] >= 3 and (st["span_days"] or 0) >= 14:
            history = {
                "n": st["n"],
                "min": round(float(st["min_price"]), 4),
                "median": round(float(st["median_price"]), 4),
                "max": round(float(st["max_price"]), 4),
                "span_days": st["span_days"],
            }

        # Build matches query with filters
        match_conditions = [
            "pm.group_name = (SELECT group_name FROM product_matchings WHERE product_id = %s)",
            "p.id != %s",
        ]
        match_params = [p["id"], p["id"]]

        if matches_q:
            match_conditions.append("p.name ILIKE '%%' || %s || '%%'")
            match_params.append(matches_q)

        if matches_supermarkets:
            sup_list = [s.strip() for s in matches_supermarkets.split(",") if s.strip()]
            if sup_list:
                placeholders = ",".join(["%s"] * len(sup_list))
                match_conditions.append(f"p.supermarket IN ({placeholders})")
                match_params.extend(sup_list)

        if matches_group:
            match_conditions.append("pm.group_name ILIKE '%%' || %s || '%%'")
            match_params.append(matches_group)

        match_where = " AND ".join(match_conditions)

        match_dir = "ASC" if matches_order == "asc" else "DESC"
        match_nulls = ""
        if matches_sort_by == "unit_price":
            match_sort = """
            CASE WHEN p.unit IN ('ud.', 'cápsulas', 'lavado', 'm') THEN 1 ELSE 0 END,
                NULLIF(lp.unit_price, 0)
            """
            match_nulls = "NULLS LAST"
        elif matches_sort_by == "price":
            match_sort = "NULLIF(lp.price, 0)"
            match_nulls = "NULLS LAST"
        elif matches_sort_by == "supermarket":
            match_sort = "p.supermarket"
        else:
            match_sort = "p.name"

        # Get total count
        cur.execute(f"""
            SELECT COUNT(*) FROM product_matchings pm
            JOIN products p ON p.id = pm.product_id
            LEFT JOIN LATERAL (
                SELECT pr.price, pr.unit_price FROM prices pr
                WHERE pr.product_id = p.id ORDER BY {CURRENT_PRICE_ORDER} LIMIT 1
            ) lp ON true
            WHERE {match_where}
        """, match_params)
        match_total = cur.fetchone()["count"]

        # Get paginated matches
        cur.execute(f"""
            SELECT p.id, p.name, p.unit, p.thumbnail_url, p.supermarket, p.brand,
                   lp.price, lp.chain, lp.unit_price, lp.unit_price_source
            FROM product_matchings pm
            JOIN products p ON p.id = pm.product_id
            LEFT JOIN LATERAL (
                SELECT pr.price, pr.unit_price, pr.unit_price_source, s.chain
                FROM prices pr
                JOIN stores s ON pr.store_id = s.id
                WHERE pr.product_id = p.id
                ORDER BY {CURRENT_PRICE_ORDER}
                LIMIT 1
            ) lp ON true
            WHERE {match_where}
            ORDER BY {match_sort} {match_dir} {match_nulls}
            LIMIT %s OFFSET %s
        """, match_params + [matches_limit, matches_offset])
        matches = cur.fetchall()

        return {"product": p, "prices": prices, "current": current,
                "history": history,
                "matches": matches, "match_total": match_total}
    finally:
        conn.close()


def _get_category_trees(conn, cur, supermarket=None):
    """Get hierarchical category trees from the categories table.
    Returns list of root nodes with nested children.
    Falls back to flat list from products.category_name if categories table empty.
    """
    sup_where = ""
    sup_params = []
    if supermarket:
        sup_where = "AND c.supermarket = %s"
        sup_params = [supermarket, supermarket]

    cur.execute(f"""
        WITH RECURSIVE cat_tree AS (
            SELECT c.id, c.name, c.parent_id, c.supermarket
            FROM categories c
            WHERE 1=1 {sup_where}
        ),
        descendants AS (
            SELECT c.id AS ancestor_id, c.id AS descendant_id, 1 AS depth
            FROM categories c
            WHERE 1=1 {sup_where}
            UNION ALL
            SELECT d.ancestor_id, c.id AS descendant_id, d.depth + 1
            FROM descendants d
            JOIN categories c ON c.parent_id = d.descendant_id AND c.id != d.ancestor_id
            WHERE d.depth < 50
        ),
        prod_counts AS (
            SELECT d.ancestor_id, COUNT(p.id) AS product_count
            FROM descendants d
            LEFT JOIN products p ON p.category_id = d.descendant_id
            GROUP BY d.ancestor_id
        )
        SELECT c.id, c.name, c.parent_id, c.supermarket, COALESCE(pc.product_count, 0) as product_count
        FROM cat_tree c
        LEFT JOIN prod_counts pc ON pc.ancestor_id = c.id
        ORDER BY c.name
    """, sup_params)
    rows = cur.fetchall()
    if rows and any(r["product_count"] > 0 for r in rows):
        by_id = {}
        children_of = {}
        for r in rows:
            c = {"id": r["id"], "name": r["name"], "supermarket": r["supermarket"],
                 "product_count": r["product_count"], "children": []}
            by_id[r["id"]] = c
            pid = r["parent_id"]
            if pid:
                children_of.setdefault(pid, []).append(c)
            else:
                children_of.setdefault(None, []).append(c)
        for pid, kids in children_of.items():
            if pid is not None and pid in by_id:
                by_id[pid]["children"] = kids
            elif pid is not None and pid not in by_id:
                children_of.setdefault(None, []).extend(kids)
        return sorted(children_of.get(None, []), key=lambda c: c["name"])
    # Fallback: flat list from products.category_name
    name_where = ""
    name_params = []
    if supermarket:
        name_where = "WHERE p.supermarket = %s AND p.category_name IS NOT NULL AND p.category_name != ''"
        name_params.append(supermarket)
    else:
        name_where = "WHERE p.category_name IS NOT NULL AND p.category_name != ''"
    cur.execute(f"""
        SELECT p.category_name as name, COUNT(*) as product_count
        FROM products p
        {name_where}
        GROUP BY p.category_name
        ORDER BY p.category_name
    """, name_params)
    return [{"id": r["name"], "name": r["name"], "supermarket": supermarket,
             "product_count": r["product_count"], "children": []}
            for r in cur.fetchall()]


@app.get("/api/categories")
def list_categories(supermarket: str = None):
    conn = db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    tree = _get_category_trees(conn, cur, supermarket)
    conn.close()
    return {"categories": tree}


@app.get("/api/supermarkets")
def list_supermarkets():
    conn = db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("""SELECT supermarket, COUNT(*) as product_count
        FROM products WHERE supermarket IS NOT NULL
        GROUP BY supermarket ORDER BY supermarket""")
    rows = cur.fetchall()
    conn.close()
    return {"supermarkets": [{"name": r["supermarket"], "count": r["product_count"]} for r in rows]}


_stats_lock = threading.Lock()


@app.on_event("startup")
def _warm_stats():
    """Precompute /api/stats in the background so the first visitor after a
    restart doesn't wait ~4 s."""
    def _go():
        try:
            _compute_stats()
        except Exception as e:
            print(f"WARN: no se pudo precalcular stats: {e}")
    threading.Thread(target=_go, daemon=True).start()


def _compute_stats():
    conn = db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        total = {}
        cur.execute("SELECT COUNT(*) FROM products")
        total["products"] = cur.fetchone()["count"]
        cur.execute("SELECT COUNT(*) FROM prices")
        total["prices"] = cur.fetchone()["count"]
        cur.execute("""SELECT COUNT(*) FROM products
            WHERE thumbnail_url IS NOT NULL AND thumbnail_url != ''""")
        total["with_image"] = cur.fetchone()["count"]
        cur.execute("""SELECT COUNT(*) FROM products
            WHERE source_url IS NOT NULL AND source_url != ''""")
        total["with_url"] = cur.fetchone()["count"]
        cur.execute("""SELECT COUNT(*) FROM products
            WHERE brand IS NOT NULL AND brand != ''""")
        total["with_brand"] = cur.fetchone()["count"]
        cur.execute("""SELECT COUNT(*) FROM products
            WHERE unit IS NOT NULL""")
        total["with_unit"] = cur.fetchone()["count"]
        cur.execute("""SELECT COUNT(*) FROM prices
            WHERE unit_price IS NOT NULL AND unit_price > 0
            AND unit_price_source = 'web'""")
        total["unit_price_web"] = cur.fetchone()["count"]
        cur.execute("""SELECT COUNT(*) FROM prices
            WHERE unit_price IS NOT NULL AND unit_price > 0
            AND unit_price_source = 'calculated'""")
        total["unit_price_calculated"] = cur.fetchone()["count"]

        by_store = []
        cur.execute("""SELECT DISTINCT supermarket FROM products
            WHERE supermarket IS NOT NULL ORDER BY supermarket""")
        supermarkets = [r["supermarket"] for r in cur.fetchall()]
        for s in supermarkets:
            info = {"name": s}
            cur.execute("SELECT COUNT(*) FROM products WHERE supermarket = %s", (s,))
            info["products"] = cur.fetchone()["count"]
            cur.execute("""SELECT COUNT(*) FROM prices p
                JOIN products pr ON p.product_id = pr.id
                WHERE pr.supermarket = %s""", (s,))
            info["prices"] = cur.fetchone()["count"]
            cur.execute("""SELECT COUNT(*) FROM products WHERE supermarket = %s
                AND thumbnail_url IS NOT NULL AND thumbnail_url != ''""", (s,))
            info["with_image"] = cur.fetchone()["count"]
            cur.execute("""SELECT COUNT(*) FROM products WHERE supermarket = %s
                AND unit IS NOT NULL""", (s,))
            info["with_unit"] = cur.fetchone()["count"]
            cur.execute("""SELECT COUNT(*) FROM products WHERE supermarket = %s
                AND brand IS NOT NULL AND brand != ''""", (s,))
            info["with_brand"] = cur.fetchone()["count"]
            cur.execute("""SELECT COUNT(*) FROM prices p
                JOIN products pr ON p.product_id = pr.id
                WHERE pr.supermarket = %s AND p.unit_price IS NOT NULL AND p.unit_price > 0
                AND p.unit_price_source = 'web'""", (s,))
            info["unit_price_web"] = cur.fetchone()["count"]
            cur.execute("""SELECT COUNT(*) FROM prices p
                JOIN products pr ON p.product_id = pr.id
                WHERE pr.supermarket = %s AND p.unit_price IS NOT NULL AND p.unit_price > 0
                AND p.unit_price_source = 'calculated'""", (s,))
            info["unit_price_calculated"] = cur.fetchone()["count"]

            info["categories"] = _get_category_trees(conn, cur, supermarket=s)

            by_store.append(info)

        result = {"total": total, "by_store": by_store}
        _stats_cache["ts"] = time.time()
        _stats_cache["data"] = result
        # Pre-serialize: the payload is ~1 MB and encoding it per request cost
        # ~85 ms (and serialized on the GIL). Cache the bytes instead.
        _stats_cache["json"] = json.dumps(result, ensure_ascii=False,
                                          default=str).encode()
        return result
    finally:
        conn.close()


@app.get("/api/stats")
def get_stats():
    """Cached stats with stale-while-revalidate: one request refreshes, the
    rest keep serving the previous snapshot instead of stampeding the DB."""
    now = time.time()
    data = _stats_cache["data"]
    if data is not None and (now - _stats_cache["ts"]) < 600:
        return Response(_stats_cache["json"], media_type="application/json",
                        headers={"Cache-Control": "public, max-age=60"})
    if data is not None:
        # Stale: return it now and refresh once in the background.
        if _stats_lock.acquire(blocking=False):
            def _bg():
                try:
                    _compute_stats()
                finally:
                    _stats_lock.release()
            threading.Thread(target=_bg, daemon=True).start()
        return Response(_stats_cache["json"], media_type="application/json",
                        headers={"Cache-Control": "public, max-age=60"})
    with _stats_lock:
        if _stats_cache["data"] is not None:
            return Response(_stats_cache["json"], media_type="application/json")
        _compute_stats()
        return Response(_stats_cache["json"], media_type="application/json")


@app.get("/api/offers")
def list_offers(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    supermarket: str = None,
    category: str = None,
    food: bool = True,
    min_discount: float = Query(default=0.08, ge=0, le=1),
    diverse: bool = True,
):
    conn = db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        where = ["discount >= %s"]
        params = [min_discount]
        if supermarket:
            where.append("supermarket = %s")
            params.append(supermarket)
        if category:
            where.append("category_name ILIKE %s")
            params.append(f"%{category}%")
        if food:
            where.append("is_food = true")
        w = " AND ".join(where)
        cur.execute(f"SELECT COUNT(*) FROM product_offers WHERE {w}", params)
        total = cur.fetchone()["count"]
        if diverse:
            # Interleave categories/supermarkets so the top is not four copies
            # of the same Advent calendar: every category's best offer goes
            # first, then its second best, and so on.
            cur.execute(f"""
                WITH ranked AS (
                    SELECT o.*,
                           row_number() OVER (
                               PARTITION BY o.supermarket, o.category_name
                               ORDER BY o.discount DESC, o.saving_eur DESC
                           ) AS cat_rank
                    FROM product_offers o
                    WHERE {w}
                )
                SELECT product_id AS id, name, brand, supermarket, category_name,
                       thumbnail_url, source_url, price, old_price, unit, unit_price,
                       is_food, discount, old_discount, hist_discount, reference_price,
                       reference_kind, saving_eur, median_price, n_obs, span_days,
                       promotion_end
                FROM ranked
                ORDER BY cat_rank ASC, discount DESC, saving_eur DESC
                LIMIT %s OFFSET %s
            """, params + [limit, offset])
        else:
            cur.execute(f"""
                SELECT product_id AS id, name, brand, supermarket, category_name,
                       thumbnail_url, source_url, price, old_price, unit, unit_price,
                       is_food, discount, old_discount, hist_discount, reference_price,
                       reference_kind, saving_eur, median_price, n_obs, span_days,
                       promotion_end
                FROM product_offers WHERE {w}
                ORDER BY discount DESC, saving_eur DESC
                LIMIT %s OFFSET %s
            """, params + [limit, offset])
        return {"offers": cur.fetchall(), "total": total,
                "limit": limit, "offset": offset}
    finally:
        conn.close()


@app.get("/api/basket")
def get_basket(kind: str = Query(default="household", pattern="^(household|basic)$")):
    conn = db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("SELECT payload, created_at FROM basket_runs WHERE kind = %s "
                    "ORDER BY created_at DESC LIMIT 1", (kind,))
        row = cur.fetchone()
        if not row:
            return {"kind": kind, "stores": [], "items": [], "total_items": 0}
        payload = row["payload"]
        payload["created_at"] = row["created_at"].isoformat()
        return payload
    finally:
        conn.close()


@app.get("/api/products-batch")
def products_batch(ids: str = Query(default="")):
    """Latest price for a list of ids (used by the local watchlist)."""
    import uuid as _uuid
    pids = []
    for raw in (ids or "").split(","):
        raw = raw.strip()
        try:
            pids.append(str(_uuid.UUID(raw)))
        except (ValueError, AttributeError):
            continue
    if not pids:
        return {"products": []}
    conn = db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(f"""
            SELECT p.id, p.name, p.brand, p.unit, p.supermarket, p.thumbnail_url,
                   p.source_url, p.is_food, lp.price, lp.unit_price, lp.old_price,
                   lp.is_promotion AND (lp.promotion_end IS NULL OR lp.promotion_end >= CURRENT_DATE) AS is_promotion,
                   lp.promotion_end
            FROM products p
            LEFT JOIN LATERAL (
                SELECT pr.price, pr.unit_price, pr.old_price, pr.is_promotion, pr.promotion_end
                FROM prices pr WHERE pr.product_id = p.id
                ORDER BY {CURRENT_PRICE_ORDER} LIMIT 1
            ) lp ON true
            WHERE p.id = ANY(%s::uuid[])
        """, (pids,))
        return {"products": cur.fetchall()}
    finally:
        conn.close()


@app.post("/api/cart/optimize")
def cart_optimize(items: list[dict] = Body(...)):
    conn = db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    result = []
    total_by_store = {}

    for item in items:
        pid = item.get("id")
        qty = item.get("quantity", 1)

        cur.execute(f"""
            SELECT p.id, p.name, p.unit, p.thumbnail_url, p.supermarket, p.brand,
                   lp.price, lp.unit_price, lp.unit_price_source, s.chain
            FROM product_matchings pm
            JOIN products p ON p.id = pm.product_id
            LEFT JOIN LATERAL (
                SELECT pr.price, pr.unit_price, pr.unit_price_source, s.chain
                FROM prices pr
                JOIN stores s ON pr.store_id = s.id
                WHERE pr.product_id = p.id
                ORDER BY {CURRENT_PRICE_ORDER} LIMIT 1
            ) lp ON true
            LEFT JOIN stores s ON s.chain = p.supermarket
            WHERE pm.group_name = (SELECT group_name FROM product_matchings WHERE product_id = %s)
            AND p.id != %s
            AND lp.price IS NOT NULL
            ORDER BY lp.price ASC
        """, (pid, pid))
        alternatives = cur.fetchall()

        if not alternatives:
            result.append({"original_id": pid, "name": item.get("name"), "alternatives": [], "best": None})
            continue

        best = alternatives[0]
        store = best["chain"] or best["supermarket"]
        total = float(best["price"]) * qty
        total_by_store[store] = total_by_store.get(store, 0) + total

        result.append({
            "original_id": pid,
            "name": item.get("name"),
            "quantity": qty,
            "alternatives": alternatives,
            "best": {
                "id": best["id"],
                "name": best["name"],
                "price": float(best["price"]),
                "unit_price": float(best["unit_price"]) if best["unit_price"] else None,
                "unit": best["unit"],
                "supermarket": store,
                "thumbnail_url": best["thumbnail_url"],
            },
            "saving_per_item": round(float(item.get("price", 0)) - float(best["price"]), 2) if item.get("price") else 0,
        })

    conn.close()
    return {"results": result, "total_by_store": total_by_store}


@app.get("/api/matchings")
def list_matchings(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=50, ge=1, le=200),
    q: str = Query(default=""),
    search_by: str = Query(default="group", pattern="^(product|group)$"),
):
    conn = db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        q = q.strip() if q else ""
        params = [(page - 1) * per_page, per_page]

        q_where = ""
        q_count_params = []
        if q:
            if search_by == "group":
                q_where = """
                    AND pm.group_name ILIKE '%%' || %s || '%%'
                """
                q_count_params = [q]
            else:
                q_where = """
                    AND pm.group_name IN (
                        SELECT pm2.group_name FROM product_matchings pm2
                        JOIN products p2 ON p2.id = pm2.product_id
                        WHERE p2.name ILIKE '%%' || %s || '%%'
                    )
                """
                q_count_params = [q]

        cur.execute(f"""
            SELECT pm.group_name,
                   COUNT(*) as product_count,
                   array_to_string(array_agg(DISTINCT p.supermarket ORDER BY p.supermarket), ', ') as supermarkets
            FROM product_matchings pm
            JOIN products p ON p.id = pm.product_id
            WHERE 1=1 {q_where}
            GROUP BY pm.group_name
            ORDER BY COUNT(*) DESC
            OFFSET %s LIMIT %s
        """, q_count_params + params)
        groups = cur.fetchall()

        for g in groups:
            cur.execute(f"""
                SELECT p.id, p.name, p.unit, p.thumbnail_url, p.supermarket, p.brand,
                       lp.price, lp.unit_price
                FROM product_matchings pm
                JOIN products p ON p.id = pm.product_id
                LEFT JOIN LATERAL (
                    SELECT pr.price, pr.unit_price
                    FROM prices pr
                    WHERE pr.product_id = p.id
                    ORDER BY {CURRENT_PRICE_ORDER} LIMIT 1
                ) lp ON true
                WHERE pm.group_name = %s
                ORDER BY p.name
            """, (g["group_name"],))
            g["products"] = cur.fetchall()

        cur.execute(f"""
            SELECT COUNT(*) FROM (
                SELECT pm.group_name FROM product_matchings pm
                JOIN products p ON p.id = pm.product_id
                WHERE 1=1 {q_where}
                GROUP BY pm.group_name
            ) t
        """, q_count_params if q else None)
        total = cur.fetchone()["count"]
        return {"groups": groups, "total": total, "page": page, "per_page": per_page}
    finally:
        conn.close()


@app.get("/api/matchings/suggest")
def matchings_suggest(q: str = Query(default="", min_length=1), limit: int = Query(default=10, ge=1, le=50)):
    conn = db()
    conn.set_session(readonly=True)
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("""
            SELECT group_name, COUNT(*) as product_count
            FROM product_matchings
            WHERE group_name ILIKE '%%' || %s || '%%'
            GROUP BY group_name
            ORDER BY COUNT(*) DESC
            LIMIT %s
        """, (q.strip(), limit))
        groups = [dict(r) for r in cur.fetchall()]
        return {"groups": groups}
    finally:
        conn.close()


@app.get("/api/matchings/stats")
def matchings_stats():
    conn = db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("""
            SELECT COUNT(DISTINCT group_name) as total_groups,
                   (SELECT COUNT(*) FROM product_matchings) as total_products,
                   COUNT(DISTINCT group_name) FILTER (WHERE cnt > 1) as multi_groups,
                   COALESCE(AVG(cnt), 0) as avg_group_size
            FROM (SELECT group_name, COUNT(*) as cnt FROM product_matchings GROUP BY group_name) t
        """)
        r = cur.fetchone()
        return {
            "total_groups": r["total_groups"],
            "total_products": r["total_products"],
            "multi_groups": r["multi_groups"],
            "avg_group_size": round(float(r["avg_group_size"]), 1),
        }
    finally:
        conn.close()


_group_tree_cache = None

@app.get("/api/groups/tree")
def groups_tree():
    global _group_tree_cache
    if _group_tree_cache is None:
        from group_tree import get_group_tree
        _group_tree_cache = get_group_tree()
    return {"tree": _group_tree_cache}


@app.get("/api/health")
def health():
    return {"status": "ok"}


# ── Shared shopping lists (capability token, no accounts) ────────────────

_list_creations = defaultdict(deque)  # client ip -> creation timestamps


def _client_ip(request: Request) -> str:
    # Behind Cloudflare Tunnel the real IP is in this header.
    return (request.headers.get("cf-connecting-ip")
            or (request.client.host if request.client else "unknown"))


def _rate_limit_create(request: Request):
    """Max 10 lists per IP per hour (in-memory; resets on restart)."""
    ip = _client_ip(request)
    now = time.time()
    q = _list_creations[ip]
    while q and now - q[0] > 3600:
        q.popleft()
    if len(q) >= 10:
        raise HTTPException(status_code=429, detail="Demasiadas listas creadas; inténtalo más tarde")
    q.append(now)


def _hash_token(token: str) -> bytes:
    return hashlib.sha256(token.encode("utf-8")).digest()


def _touch_list(cur, list_id):
    cur.execute(
        "UPDATE lists SET updated_at=NOW(), expires_at=NOW() + INTERVAL '90 days' WHERE id=%s",
        (list_id,))


@app.post("/api/lists")
def create_list(request: Request, body: dict = Body(...)):
    _rate_limit_create(request)
    name = (body.get("name") or "Mi lista")[:120]
    items = body.get("items") or []
    token = secrets.token_urlsafe(24)
    conn = db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        # opportunistic cleanup of expired lists
        cur.execute("DELETE FROM lists WHERE expires_at < NOW()")
        cur.execute("INSERT INTO lists (token_hash, name) VALUES (%s, %s) RETURNING id",
                    (_hash_token(token), name))
        list_id = cur.fetchone()["id"]
        for it in items:
            pid = it.get("product_id")
            qty = int(it.get("quantity") or 1)
            if pid and qty > 0:
                cur.execute(
                    """INSERT INTO list_items (list_id, product_id, quantity)
                       VALUES (%s, %s, %s)
                       ON CONFLICT (list_id, product_id)
                       DO UPDATE SET quantity=EXCLUDED.quantity, updated_at=NOW()""",
                    (list_id, pid, qty))
        conn.commit()
        return {"token": token, "name": name}
    finally:
        conn.close()


@app.get("/api/lists/{token}")
def get_list(token: str):
    conn = db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("SELECT id, name, expires_at FROM lists WHERE token_hash=%s AND expires_at > NOW()",
                    (_hash_token(token),))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Lista no encontrada")
        cur.execute(
            f"""SELECT li.product_id AS id, li.quantity, li.checked, li.added_by,
                      li.updated_at, p.name, p.brand, p.unit, p.thumbnail_url,
                      p.supermarket, p.source_url,
                      lp.price, lp.unit_price, lp.chain
               FROM list_items li
               JOIN products p ON p.id = li.product_id
               LEFT JOIN LATERAL (
                   SELECT pr.price, pr.unit_price, s.chain
                   FROM prices pr JOIN stores s ON s.id = pr.store_id
                   WHERE pr.product_id = p.id
                   ORDER BY {CURRENT_PRICE_ORDER} LIMIT 1
               ) lp ON true
               WHERE li.list_id = %s
               ORDER BY li.updated_at""",
            (row["id"],))
        return {"name": row["name"], "items": cur.fetchall(), "expires_at": row["expires_at"]}
    finally:
        conn.close()


@app.post("/api/lists/{token}/items")
def upsert_list_item(token: str, body: dict = Body(...)):
    pid = body.get("product_id")
    qty = int(body.get("quantity") or 1)
    checked = bool(body.get("checked"))
    added_by = (body.get("added_by") or None)
    if not pid or qty <= 0:
        raise HTTPException(status_code=400, detail="product_id/quantity inválidos")
    conn = db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM lists WHERE token_hash=%s AND expires_at > NOW()",
                    (_hash_token(token),))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Lista no encontrada")
        cur.execute(
            """INSERT INTO list_items (list_id, product_id, quantity, checked, added_by, updated_at)
               VALUES (%s, %s, %s, %s, %s, NOW())
               ON CONFLICT (list_id, product_id) DO UPDATE
                 SET quantity=EXCLUDED.quantity, checked=EXCLUDED.checked,
                     added_by=EXCLUDED.added_by, updated_at=NOW()""",
            (row[0], pid, qty, checked, added_by))
        _touch_list(cur, row[0])
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.delete("/api/lists/{token}/items/{product_id}")
def delete_list_item(token: str, product_id: str):
    conn = db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM lists WHERE token_hash=%s AND expires_at > NOW()",
                    (_hash_token(token),))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Lista no encontrada")
        cur.execute("DELETE FROM list_items WHERE list_id=%s AND product_id=%s",
                    (row[0], product_id))
        _touch_list(cur, row[0])
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.patch("/api/lists/{token}")
def rename_list(token: str, body: dict = Body(...)):
    name = (body.get("name") or "").strip()[:120]
    if not name:
        raise HTTPException(status_code=400, detail="Nombre inválido")
    conn = db()
    try:
        cur = conn.cursor()
        cur.execute(
            "UPDATE lists SET name=%s, updated_at=NOW(), expires_at=NOW() + INTERVAL '90 days' "
            "WHERE token_hash=%s AND expires_at > NOW()",
            (name, _hash_token(token)))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Lista no encontrada")
        conn.commit()
        return {"ok": True, "name": name}
    finally:
        conn.close()


@app.delete("/api/lists/{token}")
def delete_list(token: str):
    conn = db()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM lists WHERE token_hash=%s AND expires_at > NOW()",
                    (_hash_token(token),))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Lista no encontrada")
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


if os.path.isdir(STATIC_DIR):
    @app.get("/{path:path}")
    def serve_frontend(path: str):
        from fastapi.responses import FileResponse
        index = os.path.join(STATIC_DIR, "index.html")
        if path and os.path.isfile(os.path.join(STATIC_DIR, path)):
            return FileResponse(os.path.join(STATIC_DIR, path))
        return FileResponse(index)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)