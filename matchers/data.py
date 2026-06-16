"""Load product data from PostgreSQL for matching"""
import psycopg2
import psycopg2.extras
from typing import Any

DB_DSN = "host=localhost dbname=misaevision user=misae password=misae"


def get_connection():
    return psycopg2.connect(DB_DSN)


def load_products() -> list[dict[str, Any]]:
    """Load all products with their latest price info."""
    conn = get_connection()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("""
            SELECT p.id::text, p.name, p.brand, p.category_name, p.supermarket,
                   p.unit, p.external_id, p.source,
                   lp.price, lp.unit_price, lp.unit_price_source,
                   lp.captured_at
            FROM products p
            LEFT JOIN LATERAL (
                SELECT pr.price, pr.unit_price, pr.unit_price_source, pr.captured_at
                FROM prices pr
                WHERE pr.product_id = p.id
                ORDER BY pr.captured_at DESC
                LIMIT 1
            ) lp ON true
            ORDER BY p.supermarket, p.name
        """)
        rows = cur.fetchall()
        for r in rows:
            for k in ("id", "price", "unit_price"):
                if isinstance(r.get(k), float) and r[k] != r[k]:
                    r[k] = None
        return rows
    finally:
        conn.close()


def clear_matchings(method: str):
    """Clear matchings for a given method."""
    table = f"matchings_{method}"
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(f"TRUNCATE {table}")
        conn.commit()
    finally:
        conn.close()


def write_matchings(method: str, groups: dict[str, list[tuple[str, float]]]):
    table = f"matchings_{method}"
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(f"TRUNCATE {table}")
        for group_id, products in groups.items():
            for prod_id, confidence in products:
                cur.execute(
                    f"INSERT INTO {table} (group_id, product_id, confidence) "
                    "VALUES (%s::uuid, %s::uuid, %s) "
                    "ON CONFLICT (product_id) DO UPDATE SET group_id = EXCLUDED.group_id, "
                    "confidence = EXCLUDED.confidence, matched_at = now()",
                    (group_id, prod_id, confidence),
                )
        conn.commit()
        print(f"  -> {sum(len(v) for v in groups.values())} products in {len(groups)} groups written to {table}")
    finally:
        conn.close()
