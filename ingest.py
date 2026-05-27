#!/usr/bin/env python3
"""MisaeVision data ingest: mariodi84 RapidAPI → PostgreSQL"""

import os
import sys
import time
import requests
import psycopg2
from datetime import datetime, timezone

RAPIDAPI_KEY = os.environ.get("RAPIDAPI_KEY")
if not RAPIDAPI_KEY:
    print("ERROR: Set RAPIDAPI_KEY environment variable")
    sys.exit(1)

DB_DSN = "host=localhost dbname=misaevision user=misae password=misae"
MIN_INTERVAL = 180  # 20 req/hr = 1 per 3 min

HEADERS = {
    "x-rapidapi-key": RAPIDAPI_KEY,
    "x-rapidapi-host": "spain-supermarket-prices.p.rapidapi.com",
}

SUPERMARKETS = ["mercadona", "carrefour", "alcampo", "dia", "condis"]
MAX_LIMIT = 500


class Ingest:
    def __init__(self):
        self.conn = psycopg2.connect(DB_DSN)
        self.last_request = 0.0
        self.req_count = 0

    def _api(self, path, params=None):
        elapsed = time.time() - self.last_request
        if elapsed < MIN_INTERVAL:
            time.sleep(MIN_INTERVAL - elapsed)
        resp = requests.get(f"https://spain-supermarket-prices.p.rapidapi.com{path}", headers=HEADERS, params=params)
        self.last_request = time.time()
        self.req_count += 1
        print(f"[{self.req_count}] GET {path} -> {resp.status_code}")
        resp.raise_for_status()
        return resp.json()

    def _store_id(self, name):
        with self.conn.cursor() as cur:
            cur.execute("SELECT id FROM stores WHERE chain = %s", (name,))
            row = cur.fetchone()
            return row[0] if row else None

    def ingest_stores(self):
        data = self._api("/supermarkets")
        with self.conn.cursor() as cur:
            for s in data:
                cur.execute(
                    "INSERT INTO stores (name, chain, country, source_priority) VALUES (%s, %s, 'ES', 5) ON CONFLICT DO NOTHING",
                    (s["supermarket"], s["supermarket"]),
                )
        self.conn.commit()
        print(f"  Stores: {len(data)}")

    def ingest_categories(self, supermarket):
        data = self._api("/categories", {"supermarket": supermarket})
        with self.conn.cursor() as cur:
            for cat in data:
                cur.execute(
                    "INSERT INTO categories (name, supermarket) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                    (cat["name"], supermarket),
                )
        self.conn.commit()
        print(f"  Categories for {supermarket}: {len(data)}")

    def ingest_products(self, supermarket):
        store_id = self._store_id(supermarket)
        offset = 0
        total_inserted = 0
        while True:
            data = self._api("/products", {
                "supermarket": supermarket,
                "limit": MAX_LIMIT,
                "offset": offset,
            })
            items = data.get("items", [])
            if not items:
                break
            with self.conn.cursor() as cur:
                for p in items:
                    cur.execute(
                        """INSERT INTO products (external_id, name, category_name, unit, thumbnail_url, source, source_trust, supermarket)
                           VALUES (%s, %s, %s, %s, %s, 'rapidapi', 0.9, %s)
                           ON CONFLICT (source, external_id) DO UPDATE
                           SET name = EXCLUDED.name, category_name = EXCLUDED.category_name, unit = EXCLUDED.unit, thumbnail_url = EXCLUDED.thumbnail_url""",
                        (p["id"], p["name"], p.get("category_name"), p.get("unit_size"), p.get("thumbnail_url"), supermarket),
                    )
            self.conn.commit()
            total_inserted += len(items)
            offset += MAX_LIMIT
            total = data.get("total", 0)
            if offset >= total:
                break
        print(f"  Products for {supermarket}: {total_inserted}")

    def run_seed(self):
        print("=== Seeding stores ===")
        self.ingest_stores()
        print("\n=== Seeding categories & products ===")
        for s in SUPERMARKETS:
            print(f"\n--- {s} ---")
            self.ingest_categories(s)
            self.ingest_products(s)
        self.conn.close()
        print(f"\nDone. Total requests: {self.req_count}")


if __name__ == "__main__":
    Ingest().run_seed()