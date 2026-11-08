#!/usr/bin/env python3
"""Refresh the `product_offers` materialized view (called after scrapes)."""
import os
import sys

import psycopg2

DSN = os.environ.get(
    "MISAE_DB_DSN",
    "host=localhost dbname=misaevision user=misae password=misae",
)


def main():
    conn = psycopg2.connect(DSN)
    conn.autocommit = True
    cur = conn.cursor()
    try:
        cur.execute("REFRESH MATERIALIZED VIEW CONCURRENTLY product_offers")
    except Exception as e:
        print(f"refresh concurrente falló ({str(e)[:80]}); refresco normal")
        conn.rollback()
        cur.execute("REFRESH MATERIALIZED VIEW product_offers")
    cur.execute("SELECT COUNT(*) FROM product_offers")
    print(f"ofertas: {cur.fetchone()[0]}")
    conn.close()


if __name__ == "__main__":
    main()
