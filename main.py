#!/usr/bin/env python3
"""FastAPI backend for MisaeVision"""
from fastapi import FastAPI, Query, Body
from typing import Any
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import psycopg2, psycopg2.extras, os

DB_DSN = "host=localhost dbname=misaevision user=misae password=misae"
STATIC_DIR = os.path.join(os.path.dirname(__file__), "frontend", "static")

app = FastAPI(title="MisaeVision API", version="0.1")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

if os.path.isdir(STATIC_DIR):
    app.mount("/api/static", StaticFiles(directory=STATIC_DIR), name="static")


def db():
    return psycopg2.connect(DB_DSN)


@app.get("/api/search")
def search(
    q: str = Query(default="", min_length=0),
    supermarkets: str = None,
    brand: str = None,
    category_id: str = None,
    category_name: str = None,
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
        words = [w for w in q.split() if w]
        for word in words:
            like = f"%{word}%"
            conditions.append(
                "(unaccent(p.name) ILIKE unaccent(%s) OR unaccent(p.brand) ILIKE unaccent(%s) OR unaccent(p.supermarket) ILIKE unaccent(%s))"
            )
            params.extend([like, like, like])

    if supermarkets:
        supers = [s.strip() for s in supermarkets.split(",") if s.strip()]
        if supers:
            placeholders = ", ".join("%s" for _ in supers)
            conditions.append(f"p.supermarket IN ({placeholders})")
            params.extend(supers)

    if brand:
        conditions.append("p.brand ILIKE %s")
        params.append(f"%{brand}%")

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
        conditions.append("p.category_name ILIKE %s")
        params.append(category_name)

    if not conditions:
        conn.close()
        return {"query": q, "results": [], "total": 0, "limit": limit, "offset": offset}

    where = " AND ".join(conditions)
    dir = "ASC" if order == "asc" else "DESC"

    sort_col = sort_by
    if sort_by == "supermarket":
        sort_col = "p.supermarket"
    elif sort_by == "name":
        sort_col = "p.name"
    elif sort_by == "unit_price":
        sort_col = "NULLIF(lp.unit_price, 0)"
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
    WITH lp AS (
        SELECT DISTINCT ON (pr.product_id) pr.product_id, pr.price, pr.old_price, pr.unit_price, pr.unit_price_source, s.chain
        FROM prices pr
        JOIN stores s ON pr.store_id = s.id
        ORDER BY pr.product_id, pr.captured_at DESC
    )
    SELECT p.id, p.name, p.brand, p.category_name, p.category_id, p.unit, p.thumbnail_url, p.source_url,
           p.supermarket, p.source, lp.price, lp.old_price, lp.unit_price, lp.unit_price_source, lp.chain
    FROM products p
    LEFT JOIN lp ON lp.product_id = p.id
    WHERE {where}
    ORDER BY {sort_col} {dir} {nulls}
    LIMIT %s OFFSET %s
    """
    params.append(str(limit))
    params.append(str(offset))

    cur.execute(query, params)
    results = cur.fetchall()
    conn.close()
    return {"query": q, "results": results, "total": total_count, "limit": limit, "offset": offset}


@app.get("/api/brands")
def list_brands(q: str = Query(min_length=1), supermarket: str = None):
    conn = db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    params = [f"%{q}%"]
    sql = "SELECT DISTINCT brand FROM products WHERE brand IS NOT NULL AND brand != '' AND brand ILIKE %s"
    if supermarket:
        sql += " AND supermarket = %s"
        params.append(supermarket)
    sql += " ORDER BY brand LIMIT 20"
    cur.execute(sql, params)
    results = [r["brand"] for r in cur.fetchall()]
    conn.close()
    return {"brands": results}


@app.get("/api/products/{product_id}")
def product_detail(product_id: str):
    conn = db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("SELECT * FROM products WHERE id::text = %s OR external_id = %s", (product_id, product_id))
        p = cur.fetchone()
        if not p:
            return {"error": "not found"}
        cur.execute(
            """SELECT pr.price, pr.old_price, pr.unit_price, pr.unit_price_source, pr.is_promotion, pr.promotion_details, pr.captured_at, pr.source, s.chain
               FROM prices pr JOIN stores s ON pr.store_id = s.id
               WHERE pr.product_id = %s ORDER BY pr.captured_at DESC""",
            (p["id"],),
        )
        prices = cur.fetchall()
        p["chain"] = prices[0]["chain"] if prices else p.get("supermarket")
        # Get matching products
        matches = []
        for match_table in ["matchings_product_matcher", "matchings_splink", "matchings"]:
            conf_col = "NULL::float8 AS confidence" if match_table == "matchings" else "m.confidence"
            cur.execute(f"""
                SELECT p.id, p.name, p.unit, p.thumbnail_url, p.supermarket, p.brand,
                       lp.price, lp.chain, lp.unit_price, lp.unit_price_source,
                       {conf_col}
                FROM {match_table} m
                JOIN products p ON p.id = m.product_id
                LEFT JOIN LATERAL (
                    SELECT pr.price, pr.unit_price, pr.unit_price_source, s.chain
                    FROM prices pr
                    JOIN stores s ON pr.store_id = s.id
                    WHERE pr.product_id = p.id
                    ORDER BY pr.captured_at DESC
                    LIMIT 1
                ) lp ON true
                WHERE m.group_id = (SELECT group_id FROM {match_table} WHERE product_id = %s)
                AND p.id != %s
                ORDER BY lp.unit_price ASC NULLS LAST
                LIMIT 10
            """, (p["id"], p["id"]))
            matches = cur.fetchall()
            if matches:
                break

        if not matches:
            cur.execute("""
                SELECT p.id, p.name, p.unit, p.thumbnail_url, p.supermarket, p.brand,
                       lp.price, lp.chain, lp.unit_price, lp.unit_price_source,
                       NULL as confidence
                FROM product_matchings pm
                JOIN products p ON p.id = pm.product_id
                LEFT JOIN LATERAL (
                    SELECT pr.price, pr.unit_price, pr.unit_price_source, s.chain
                    FROM prices pr
                    JOIN stores s ON pr.store_id = s.id
                    WHERE pr.product_id = p.id
                    ORDER BY pr.captured_at DESC
                    LIMIT 1
                ) lp ON true
                WHERE pm.group_name = (SELECT group_name FROM product_matchings WHERE product_id = %s)
                AND p.id != %s
                ORDER BY lp.unit_price ASC NULLS LAST
                LIMIT 10
            """, (p["id"], p["id"]))
            matches = cur.fetchall()
        return {"product": p, "prices": prices, "matches": matches}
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


@app.get("/api/stats")
def get_stats():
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

        return {"total": total, "by_store": by_store}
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

        cur.execute("""
            WITH g AS (
                SELECT group_id FROM matchings WHERE product_id = %s
            )
            SELECT p.id, p.name, p.unit, p.thumbnail_url, p.supermarket, p.brand,
                   lp.price, lp.unit_price, lp.unit_price_source, s.chain
            FROM g
            JOIN matchings m ON m.group_id = g.group_id
            JOIN products p ON p.id = m.product_id
            LEFT JOIN LATERAL (
                SELECT pr.price, pr.unit_price, pr.unit_price_source, s.chain
                FROM prices pr
                JOIN stores s ON pr.store_id = s.id
                WHERE pr.product_id = p.id
                ORDER BY pr.captured_at DESC LIMIT 1
            ) lp ON true
            LEFT JOIN stores s ON s.chain = p.supermarket
            WHERE lp.price IS NOT NULL
            ORDER BY lp.price ASC
        """, (pid,))
        alternatives = cur.fetchall()

        if not alternatives:
            cur.execute("""
                SELECT p.id, p.name, p.unit, p.thumbnail_url, p.supermarket, p.brand,
                       lp.price, lp.unit_price, lp.unit_price_source, s.chain
                FROM product_matchings pm
                JOIN products p ON p.id = pm.product_id
                LEFT JOIN LATERAL (
                    SELECT pr.price, pr.unit_price, pr.unit_price_source, s.chain
                    FROM prices pr
                    JOIN stores s ON pr.store_id = s.id
                    WHERE pr.product_id = p.id
                    ORDER BY pr.captured_at DESC LIMIT 1
                ) lp ON true
                LEFT JOIN stores s ON s.chain = p.supermarket
                WHERE pm.group_name = (SELECT group_name FROM product_matchings WHERE product_id = %s)
                AND lp.price IS NOT NULL
                ORDER BY lp.price ASC
            """, (pid,))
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
            "saving_per_item": round(float(best["price"]) - float(item.get("price", 0)), 2) if item.get("price") else 0,
        })

    conn.close()
    return {"results": result, "total_by_store": total_by_store}


MATCHING_TABLES = {
    "product_matcher": "matchings_product_matcher",
    "splink": "matchings_splink",
    "legacy": "matchings",
}


@app.get("/api/matchings")
def list_matchings(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=50, ge=1, le=200),
    method: str = Query(default="product_matcher", pattern="^(product_matcher|splink|legacy|llm)$"),
    sort_by: str = Query(default="group_size", pattern="^(group_size|avg_confidence)$"),
    min_confidence: float = Query(default=0.0, ge=0.0, le=1.0),
    q: str = Query(default=""),
):
    conn = db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        if method == "llm":
            q_filter = ""
            q_params = []
            if q:
                q_filter = "AND pm.group_name IN (SELECT pm2.group_name FROM product_matchings pm2 JOIN products p2 ON p2.id = pm2.product_id WHERE p2.name ILIKE %s)"
                q_params = [f"%{q}%"]

            order = "COUNT(*) DESC" if sort_by == "group_size" else "1"
            params = q_params + [(page - 1) * per_page, per_page]

            cur.execute(f"""
                SELECT pm.group_name as group_id,
                       COUNT(*) as product_count,
                       MIN(p.name) as sample_name,
                       1.0 as avg_confidence,
                       1.0 as min_conf,
                       MIN(p.supermarket) as supermarket
                FROM product_matchings pm
                JOIN products p ON p.id = pm.product_id
                WHERE 1=1 {q_filter}
                GROUP BY pm.group_name
                ORDER BY {order}
                OFFSET %s LIMIT %s
            """, params)
            groups = cur.fetchall()

            for g in groups:
                cur.execute("""
                    SELECT p.id, p.name, p.unit, p.thumbnail_url, p.supermarket, p.brand,
                           lp.price, lp.unit_price,
                           NULL as confidence
                    FROM product_matchings pm
                    JOIN products p ON p.id = pm.product_id
                    LEFT JOIN LATERAL (
                        SELECT pr.price, pr.unit_price
                        FROM prices pr
                        WHERE pr.product_id = p.id
                        ORDER BY pr.captured_at DESC LIMIT 1
                    ) lp ON true
                    WHERE pm.group_name = %s
                    ORDER BY p.name
                """, (g["group_id"],))
                g["products"] = cur.fetchall()

            count_params = q_params
            cur.execute("""
                SELECT COUNT(*) FROM (
                    SELECT pm.group_name FROM product_matchings pm
                    JOIN products p ON p.id = pm.product_id
                    WHERE 1=1 {}
                    GROUP BY pm.group_name
                ) t
            """.format(q_filter))
            total = cur.fetchone()["count"]
            return {"groups": groups, "total": total, "page": page, "per_page": per_page}

        table = MATCHING_TABLES[method]
        has_conf = method != "legacy"

        group_filter = f"HAVING AVG(COALESCE(m.confidence, 0)) >= {min_confidence}" if has_conf and min_confidence > 0 else ""
        order = "AVG(COALESCE(m.confidence, 0)) DESC" if sort_by == "avg_confidence" else "COUNT(*) DESC"
        q_filter = ""
        q_params = []
        if q:
            q_filter = "AND m.group_id IN (SELECT m2.group_id FROM {} m2 JOIN products p2 ON p2.id = m2.product_id WHERE p2.name ILIKE %s)".format(table)
            q_params = [f"%{q}%"]

        params = q_params + [(page - 1) * per_page, per_page]

        cur.execute(f"""
            SELECT m.group_id,
                   COUNT(*) as product_count,
                   MIN(p.name) as sample_name,
                   {'AVG(COALESCE(m.confidence, 0))' if has_conf else '0'} as avg_confidence,
                   {'MIN(m.confidence)' if has_conf else '0'} as min_conf,
                   MIN(p.supermarket) as supermarket
            FROM {table} m
            JOIN products p ON p.id = m.product_id
            WHERE 1=1 {q_filter}
            GROUP BY m.group_id
            {group_filter}
            ORDER BY {order}
            OFFSET %s LIMIT %s
        """, params)
        groups = cur.fetchall()

        for g in groups:
            cur.execute(f"""
                SELECT p.id, p.name, p.unit, p.thumbnail_url, p.supermarket, p.brand,
                       lp.price, lp.unit_price,
                       {'m.confidence' if has_conf else 'NULL'} as confidence
                FROM {table} m
                JOIN products p ON p.id = m.product_id
                LEFT JOIN LATERAL (
                    SELECT pr.price, pr.unit_price
                    FROM prices pr
                    WHERE pr.product_id = p.id
                    ORDER BY pr.captured_at DESC LIMIT 1
                ) lp ON true
                WHERE m.group_id = %s
                ORDER BY {'m.confidence DESC NULLS LAST' if has_conf else 'p.name'}
            """, (g["group_id"],))
            g["products"] = cur.fetchall()

        count_params = q_params
        cur.execute(f"""
            SELECT COUNT(*) FROM (
                SELECT m.group_id FROM {table} m
                JOIN products p ON p.id = m.product_id
                WHERE 1=1 {q_filter}
                GROUP BY m.group_id
                {group_filter}
            ) t
        """, count_params)
        total = cur.fetchone()["count"]
        return {"groups": groups, "total": total, "page": page, "per_page": per_page}
    finally:
        conn.close()


@app.get("/api/matchings/stats")
def matchings_stats():
    conn = db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        stats = {}
        for name, table in MATCHING_TABLES.items():
            has_conf = name != "legacy"
            cur.execute(f"""
                SELECT COUNT(DISTINCT group_id) as total_groups,
                       COUNT(*) as total_products,
                       COUNT(DISTINCT group_id) FILTER (WHERE cnt > 1) as multi_groups,
                       COALESCE(AVG(cnt), 0) as avg_group_size
                FROM (SELECT group_id, COUNT(*) as cnt FROM {table} GROUP BY group_id) t
            """)
            r = cur.fetchone()
            stats[name] = {
                "total_groups": r["total_groups"],
                "total_products": r["total_products"],
                "multi_groups": r["multi_groups"],
                "avg_group_size": round(float(r["avg_group_size"]), 1),
            }
            if has_conf:
                cur.execute(f"SELECT AVG(confidence) as avg_conf FROM {table} WHERE confidence IS NOT NULL")
                r2 = cur.fetchone()
                stats[name]["avg_confidence"] = round(float(r2["avg_conf"]), 3) if r2["avg_conf"] else 0

        cur.execute("""
            SELECT COUNT(DISTINCT group_name) as total_groups,
                   (SELECT COUNT(*) FROM product_matchings) as total_products,
                   COUNT(DISTINCT group_name) FILTER (WHERE cnt > 1) as multi_groups,
                   COALESCE(AVG(cnt), 0) as avg_group_size
            FROM (SELECT group_name, COUNT(*) as cnt FROM product_matchings GROUP BY group_name) t
        """)
        r = cur.fetchone()
        stats["llm"] = {
            "total_groups": r["total_groups"],
            "total_products": r["total_products"],
            "multi_groups": r["multi_groups"],
            "avg_group_size": round(float(r["avg_group_size"]), 1),
            "avg_confidence": 1.0,
        }
        return stats
    finally:
        conn.close()


@app.get("/api/health")
def health():
    return {"status": "ok"}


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