#!/usr/bin/env python3
"""Fetch latest prices per product. Uses /prices/latest endpoint."""
import os, sys, time, requests, psycopg2
from datetime import datetime

RAPIDAPI_KEY = os.environ["RAPIDAPI_KEY"]
DB_DSN = "host=localhost dbname=misaevision user=misae password=misae"
MIN_INTERVAL = 180
HEADERS = {"x-rapidapi-key": RAPIDAPI_KEY, "x-rapidapi-host": "spain-supermarket-prices.p.rapidapi.com"}


class PriceFetcher:
    def __init__(self):
        self.conn = psycopg2.connect(DB_DSN)
        self.last_request = 0.0
        self.req_count = 0
        self.price_count = 0
        self.skip_count = 0
        self.err_count = 0
        self.start = time.time()

    def _api(self, path):
        e = time.time() - self.last_request
        if e < MIN_INTERVAL:
            time.sleep(MIN_INTERVAL - e)
        r = requests.get(f"https://spain-supermarket-prices.p.rapidapi.com{path}", headers=HEADERS)
        self.last_request = time.time()
        self.req_count += 1
        if r.status_code == 429:
            time.sleep(300); return self._api(path)
        r.raise_for_status(); return r.json()

    def run(self):
        with self.conn.cursor() as c:
            c.execute("SELECT id, external_id FROM products WHERE source='rapidapi' AND external_id IS NOT NULL ORDER BY external_id")
            products = c.fetchall()
        total = len(products)
        print(f"Products: {total} | ~{total} req | ~{total*MIN_INTERVAL/3600:.1f}h")

        for i, (pid, eid) in enumerate(products):
            pct = (i+1)/total*100
            e = time.time() - self.start
            eta = (total-i)*MIN_INTERVAL/3600
            rate = self.price_count/(e/3600) if e > 60 else 0
            print(f"[{i+1}/{total}] ({pct:.0f}%) prices:{self.price_count} skip:{self.skip_count} err:{self.err_count} rate:{rate:.0f}/hr ETA:{eta:.1f}h", end="")
            try:
                data = self._api(f"/products/{eid}/prices/latest")
                inserted = 0
                with self.conn.cursor() as c:
                    for item in data:
                        store_id = item.get("store_id")
                        price = item.get("price")
                        if not store_id or price is None:
                            self.skip_count += 1; continue
                        c.execute(
                            """INSERT INTO prices (product_id, store_id, price, unit_price, currency, source, source_trust, captured_at)
                               VALUES ((SELECT id FROM products WHERE external_id=%s), (SELECT id FROM stores WHERE chain=%s),
                                       %s, %s, 'EUR', 'rapidapi', 0.9, %s)
                               ON CONFLICT DO NOTHING""",
                            (eid.split("_")[0], price, item.get("unit_price"), datetime.now().isoformat())
                        )
                        # Need store_id from stores table - quick fix
                        c.execute(
                            "INSERT INTO prices (product_id, store_id, price, unit_price, currency, source, source_trust, captured_at) "
                            "SELECT %s, s.id, %s, %s, 'EUR', 'rapidapi', 0.9, %s FROM stores s WHERE s.chain=%s "
                            "AND s.name=%s ON CONFLICT DO NOTHING",
                            (pid, price, item.get("unit_price"), datetime.now().isoformat(),
                             eid.split("_")[0], store_id)
                        )
                        inserted += c.rowcount
                self.price_count += inserted
                print(f" +{inserted}prices")
            except Exception as ex:
                self.err_count += 1
                print(f" ERROR {ex}")

        self.conn.commit(); self.conn.close()
        print(f"\nDone. Prices:{self.price_count} Skip:{self.skip_count} Err:{self.err_count} Time:{(time.time()-self.start)/3600:.1f}h Req:{self.req_count}")

if __name__ == "__main__":
    PriceFetcher().run()