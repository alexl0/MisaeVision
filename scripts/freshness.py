#!/usr/bin/env python3
"""Per-chain data freshness report (last_seen_at).

Usage:
  python3 scripts/freshness.py                 # prod
  MISAE_DB_DSN=... python3 scripts/freshness.py --days 30
"""
import argparse
import os

import psycopg2

DSN = os.environ.get(
    "MISAE_DB_DSN",
    "host=localhost dbname=misaevision user=misae password=misae",
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--stale", type=int, default=15, help="Muestras de productos viejos")
    args = ap.parse_args()

    conn = psycopg2.connect(DSN)
    cur = conn.cursor()
    cur.execute("""
        SELECT p.supermarket,
               COUNT(*) AS total,
               COUNT(*) FILTER (WHERE lp.last_seen_at >= NOW() - (%s || ' days')::interval) AS fresh,
               COUNT(*) FILTER (WHERE lp.last_seen_at IS NULL) AS never
        FROM products p
        LEFT JOIN LATERAL (
            SELECT max(last_seen_at) AS last_seen_at FROM prices WHERE product_id = p.id
        ) lp ON true
        GROUP BY 1 ORDER BY 2 DESC
    """, (str(args.days),))
    rows = cur.fetchall()

    print(f"{'cadena':14} {'productos':>9} {'frescos':>8} {'%':>6} {'sin precio':>10}")
    total = fresh = 0
    for sm, n, f, never in rows:
        total += n
        fresh += f
        print(f"{sm:14} {n:9d} {f:8d} {100.0 * f / n if n else 0:5.1f}% {never:10d}")
    print(f"{'TOTAL':14} {total:9d} {fresh:8d} {100.0 * fresh / total if total else 0:5.1f}%")

    if args.stale:
        print(f"\nEjemplos con last_seen_at > {args.days} días:")
        cur.execute("""
            SELECT p.supermarket, left(p.name, 52), lp.last_seen_at::date
            FROM products p
            JOIN LATERAL (SELECT max(last_seen_at) AS last_seen_at
                          FROM prices WHERE product_id = p.id) lp ON true
            WHERE lp.last_seen_at < NOW() - (%s || ' days')::interval
            ORDER BY lp.last_seen_at ASC LIMIT %s
        """, (str(args.days), args.stale))
        for sm, name, seen in cur.fetchall():
            print(f"  {sm:10} {name:52} {seen}")
    conn.close()


if __name__ == "__main__":
    main()
