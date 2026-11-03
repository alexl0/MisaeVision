#!/usr/bin/env python3
"""One-time migration: collapse redundant price history + add `last_seen_at`.

Model (Option A):
  - `prices` keeps ONE row per *actual change* (per product+store).
  - `captured_at` = first time that price was observed.
  - `last_seen_at` = last time that same price was still observed.

The migration:
  1. Builds `prices_new` from `prices`, keeping only change points and
     computing first_seen/last_seen per run.
  2. Verifies that the *current* price of every product+store is unchanged.
  3. With `--apply`, swaps `prices_new` in as `prices` and recreates indexes/FKs.

Usage:
  # dry-run (builds + verifies, then rolls back)
  MISAE_DB_DSN="...misaevision_dev..." python3 migrate.py

  # apply for real
  MISAE_DB_DSN="...misaevision_dev..." python3 migrate.py --apply

Always `pg_dump` before `--apply` on production.
"""
import argparse
import os
import sys
import time

import psycopg2

DEFAULT_DSN = "host=localhost dbname=misaevision user=misae password=misae"

CREATE_SQL = """
CREATE TABLE prices_new (
    id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id        uuid NOT NULL,
    store_id          uuid NOT NULL,
    price             numeric(12,2) NOT NULL,
    old_price         numeric(12,2),
    unit_price        numeric(12,4),
    old_unit_price    numeric(12,4),
    unit_price_source varchar(20),
    currency          varchar(3) NOT NULL DEFAULT 'EUR',
    is_promotion      boolean DEFAULT false,
    promotion_details text,
    promotion_start   date,
    promotion_end     date,
    source            varchar(50) NOT NULL,
    source_trust      numeric(2,1) NOT NULL DEFAULT 0.8,
    captured_at       timestamp without time zone NOT NULL,
    created_at        timestamp without time zone DEFAULT now(),
    last_seen_at      timestamp without time zone NOT NULL DEFAULT now()
)
"""

COLLAPSE_SQL = """
INSERT INTO prices_new (
    id, product_id, store_id, price, old_price, unit_price, old_unit_price,
    unit_price_source, currency, is_promotion, promotion_details,
    promotion_start, promotion_end, source, source_trust,
    captured_at, created_at, last_seen_at
)
WITH base AS (
    SELECT pr.*,
           CASE WHEN pr.price             IS DISTINCT FROM LAG(pr.price)             OVER w
                 OR pr.old_price         IS DISTINCT FROM LAG(pr.old_price)         OVER w
                 OR pr.unit_price        IS DISTINCT FROM LAG(pr.unit_price)        OVER w
                 OR pr.old_unit_price    IS DISTINCT FROM LAG(pr.old_unit_price)    OVER w
                 OR pr.is_promotion      IS DISTINCT FROM LAG(pr.is_promotion)      OVER w
                 OR pr.promotion_start   IS DISTINCT FROM LAG(pr.promotion_start)   OVER w
                 OR pr.promotion_end     IS DISTINCT FROM LAG(pr.promotion_end)     OVER w
                THEN 1 ELSE 0 END AS chg
    FROM prices pr
    WINDOW w AS (
        PARTITION BY pr.product_id, pr.store_id
        ORDER BY pr.captured_at, pr.id
    )
),
marked AS (
    SELECT base.*,
           SUM(chg) OVER (
               PARTITION BY product_id, store_id
               ORDER BY captured_at, id
               ROWS UNBOUNDED PRECEDING
           ) AS grp
    FROM base
),
bounds AS (
    SELECT marked.*,
           MIN(captured_at) OVER (PARTITION BY product_id, store_id, grp) AS first_seen,
           MAX(captured_at) OVER (PARTITION BY product_id, store_id, grp) AS last_seen,
           ROW_NUMBER() OVER (
               PARTITION BY product_id, store_id, grp
               ORDER BY captured_at, id
           ) AS rn
    FROM marked
)
SELECT id, product_id, store_id, price, old_price, unit_price, old_unit_price,
       unit_price_source, currency, is_promotion, promotion_details,
       promotion_start, promotion_end, source, source_trust,
       first_seen, created_at, last_seen
FROM bounds
WHERE rn = 1
"""

VERIFY_CURRENT_SQL = """
WITH old_cur AS (
    SELECT DISTINCT ON (product_id, store_id)
           product_id, store_id, price, old_price, unit_price, is_promotion,
           promotion_start, promotion_end
    FROM prices
    ORDER BY product_id, store_id, captured_at DESC, id DESC
),
new_cur AS (
    SELECT DISTINCT ON (product_id, store_id)
           product_id, store_id, price, old_price, unit_price, is_promotion,
           promotion_start, promotion_end
    FROM prices_new
    ORDER BY product_id, store_id, captured_at DESC, id DESC
)
SELECT COUNT(*) AS mismatches
FROM old_cur o
FULL JOIN new_cur n USING (product_id, store_id)
WHERE o.product_id IS NULL OR n.product_id IS NULL
   OR o.price           IS DISTINCT FROM n.price
   OR o.old_price       IS DISTINCT FROM n.old_price
   OR o.unit_price      IS DISTINCT FROM n.unit_price
   OR o.is_promotion    IS DISTINCT FROM n.is_promotion
   OR o.promotion_start IS DISTINCT FROM n.promotion_start
   OR o.promotion_end   IS DISTINCT FROM n.promotion_end
"""

SWAP_SQL = [
    "DROP TABLE prices",
    "ALTER TABLE prices_new RENAME TO prices",
    "ALTER TABLE prices ADD CONSTRAINT prices_product_id_fkey "
    "FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE NOT VALID",
    "ALTER TABLE prices VALIDATE CONSTRAINT prices_product_id_fkey",
    "ALTER TABLE prices ADD CONSTRAINT prices_store_id_fkey "
    "FOREIGN KEY (store_id) REFERENCES stores(id) NOT VALID",
    "ALTER TABLE prices VALIDATE CONSTRAINT prices_store_id_fkey",
    "CREATE INDEX idx_prices_product_store ON prices(product_id, store_id)",
    "CREATE INDEX idx_prices_captured_at ON prices(captured_at)",
    "CREATE INDEX idx_prices_last_seen ON prices(last_seen_at)",
    """
CREATE OR REPLACE FUNCTION prices_change_only() RETURNS trigger AS $$
DECLARE
    prev RECORD;
    v_unit VARCHAR(20);
BEGIN
    IF NEW.unit_price IS NOT NULL THEN
        SELECT unit INTO v_unit FROM products WHERE id = NEW.product_id;
        IF v_unit IS NULL OR v_unit = '' THEN
            NEW.unit_price := NULL;
            NEW.unit_price_source := 'none';
        END IF;
    END IF;

    SELECT id, price, old_price, unit_price, old_unit_price, is_promotion,
           promotion_start, promotion_end
      INTO prev
      FROM prices
     WHERE product_id = NEW.product_id AND store_id = NEW.store_id
     ORDER BY captured_at DESC, id DESC
     LIMIT 1;

    IF FOUND
       AND NEW.price           IS NOT DISTINCT FROM prev.price
       AND NEW.old_price       IS NOT DISTINCT FROM prev.old_price
       AND NEW.unit_price      IS NOT DISTINCT FROM prev.unit_price
       AND NEW.old_unit_price  IS NOT DISTINCT FROM prev.old_unit_price
       AND NEW.is_promotion    IS NOT DISTINCT FROM prev.is_promotion
       AND NEW.promotion_start IS NOT DISTINCT FROM prev.promotion_start
       AND NEW.promotion_end   IS NOT DISTINCT FROM prev.promotion_end
    THEN
        UPDATE prices SET last_seen_at = GREATEST(last_seen_at, NEW.captured_at)
         WHERE id = prev.id;
        RETURN NULL;
    END IF;

    NEW.last_seen_at := NEW.captured_at;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_prices_change_only
BEFORE INSERT ON prices
FOR EACH ROW EXECUTE FUNCTION prices_change_only();
""",
]


def scalar(cur, sql, params=None):
    cur.execute(sql, params)
    return cur.fetchone()[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="Swap tables (otherwise dry-run + rollback)")
    ap.add_argument("--dsn", default=os.environ.get("MISAE_DB_DSN", DEFAULT_DSN))
    args = ap.parse_args()

    conn = psycopg2.connect(args.dsn)
    conn.autocommit = False
    cur = conn.cursor()
    cur.execute("SET work_mem = '512MB'")
    cur.execute("SET maintenance_work_mem = '1GB'")

    dbname = scalar(cur, "SELECT current_database()")
    before = scalar(cur, "SELECT COUNT(*) FROM prices")
    products = scalar(cur, "SELECT COUNT(*) FROM products")
    print(f"DB: {dbname}")
    print(f"  prices before       : {before:,}")
    print(f"  products            : {products:,}")
    print(f"  mode                : {'APPLY' if args.apply else 'DRY-RUN'}")

    if before == 0:
        print("No rows to migrate.")
        return

    print("→ creating prices_new ...")
    cur.execute("DROP TABLE IF EXISTS prices_new")
    cur.execute(CREATE_SQL)

    print("→ collapsing consecutive identical prices ...")
    t0 = time.time()
    cur.execute(COLLAPSE_SQL)
    after = cur.rowcount
    print(f"  inserted change-points: {after:,} ({time.time() - t0:.1f}s)")

    print("→ verifying current price per product+store is unchanged ...")
    mismatches = scalar(cur, VERIFY_CURRENT_SQL)
    print(f"  mismatches: {mismatches}")

    if mismatches:
        print("✗ Verification failed. Rolling back.")
        conn.rollback()
        sys.exit(1)

    reduction = 100.0 * (1 - after / before) if before else 0
    print(f"  reduction: {before - after:,} rows ({reduction:.1f}%)")

    if args.apply:
        print("→ swapping tables ...")
        for sql in SWAP_SQL:
            cur.execute(sql)
        conn.commit()
        print(f"✓ APPLIED on {dbname}: {before:,} → {after:,} rows")
    else:
        conn.rollback()
        print("✓ DRY-RUN ok (rolled back). Re-run with --apply to make it permanent.")


if __name__ == "__main__":
    main()
