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
def search(q: str = Query(min_length=1), supermarket: str = None, limit: int = 20):
    conn = db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    like = f"%{q}%"
    if supermarket:
        cur.execute(
            """SELECT DISTINCT ON (p.id) p.id, p.name, p.brand, p.category_name, p.unit, p.thumbnail_url,
                      p.supermarket, p.source, pr.price, pr.unit_price, s.chain
               FROM products p
               LEFT JOIN prices pr ON pr.product_id = p.id
               LEFT JOIN stores s ON pr.store_id = s.id
               WHERE p.name ILIKE %s AND p.supermarket = %s
               ORDER BY p.id, pr.captured_at DESC
               LIMIT %s""",
            (like, supermarket, limit),
        )
    else:
        cur.execute(
            """SELECT DISTINCT ON (p.id) p.id, p.name, p.brand, p.category_name, p.unit, p.thumbnail_url,
                      p.supermarket, p.source, pr.price, pr.unit_price, s.chain
               FROM products p
               LEFT JOIN prices pr ON pr.product_id = p.id
               LEFT JOIN stores s ON pr.store_id = s.id
               WHERE p.name ILIKE %s
               ORDER BY p.id, pr.captured_at DESC
               LIMIT %s""",
            (like, limit),
        )
    results = cur.fetchall()
    conn.close()
    return {"query": q, "results": results, "count": len(results)}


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