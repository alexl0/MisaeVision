#!/usr/bin/env python3
"""FastAPI backend for MisaeVision"""
from fastapi import FastAPI, Query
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
    q: str = Query(min_length=1),
    supermarket: str = None,
    brand: str = None,
    sort_by: str = Query(default="name", pattern="^(price|unit_price|name|supermarket)$"),
    order: str = Query(default="asc", pattern="^(asc|desc)$"),
    limit: int = 20,
):
    conn = db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    conditions = ["p.name ILIKE %s"]
    params = [f"%{q}%"]

    if supermarket:
        conditions.append("p.supermarket = %s")
        params.append(supermarket)

    if brand:
        conditions.append("p.brand ILIKE %s")
        params.append(f"%{brand}%")

    where = " AND ".join(conditions)
    dir = "ASC" if order == "asc" else "DESC"
    nulls = "NULLS LAST" if sort_by in ("price", "unit_price") else ""

    sort_col = sort_by
    if sort_by == "supermarket":
        sort_col = "p.supermarket"
    elif sort_by == "name":
        sort_col = "p.name"
    elif sort_by == "unit_price":
        sort_col = "lp.unit_price"
    elif sort_by == "price":
        sort_col = "lp.price"

    query = f"""
    WITH lp AS (
        SELECT DISTINCT ON (pr.product_id) pr.product_id, pr.price, pr.unit_price, s.chain
        FROM prices pr
        JOIN stores s ON pr.store_id = s.id
        ORDER BY pr.product_id, pr.captured_at DESC
    )
    SELECT p.id, p.name, p.brand, p.category_name, p.unit, p.thumbnail_url,
           p.supermarket, p.source, lp.price, lp.unit_price, lp.chain
    FROM products p
    LEFT JOIN lp ON lp.product_id = p.id
    WHERE {where}
    ORDER BY {sort_col} {dir} {nulls}
    LIMIT %s
    """
    params.append(str(limit))

    cur.execute(query, params)
    results = cur.fetchall()
    conn.close()
    return {"query": q, "results": results, "count": len(results)}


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
            """SELECT pr.price, pr.unit_price, pr.is_promotion, pr.captured_at, pr.source, s.chain
               FROM prices pr JOIN stores s ON pr.store_id = s.id
               WHERE pr.product_id = %s ORDER BY pr.captured_at DESC""",
            (p["id"],),
        )
        prices = cur.fetchall()
        return {"product": p, "prices": prices}
    finally:
        conn.close()


@app.get("/api/supermarkets")
def list_supermarkets():
    conn = db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT DISTINCT supermarket FROM products WHERE supermarket IS NOT NULL ORDER BY supermarket")
    results = cur.fetchall()
    conn.close()
    return {"supermarkets": [r["supermarket"] for r in results]}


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