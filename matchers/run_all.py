"""Run both matchers and compare results."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from matchers import splink_matcher
from matchers import product_matcher


def compare_results():
    """Compare stats from both matchers."""
    import psycopg2
    conn = psycopg2.connect(
        "host=localhost dbname=misaevision user=misae password=misae"
    )
    cur = conn.cursor()

    print("\n=== COMPARISON ===")

    for method in ["splink", "product_matcher"]:
        table = f"matchings_{method}"
        cur.execute(f"SELECT COUNT(DISTINCT group_id) FROM {table}")
        groups = cur.fetchone()[0]
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        total = cur.fetchone()[0]
        cur.execute(f"SELECT COUNT(*) FROM {table} WHERE confidence > 0")
        matched = cur.fetchone()[0]
        cur.execute(f"""
            SELECT COUNT(*) FROM (
                SELECT group_id FROM {table}
                GROUP BY group_id HAVING COUNT(*) > 1
            ) t
        """)
        multi = cur.fetchone()[0]
        cur.execute(f"""
            SELECT COUNT(*) FROM (
                SELECT group_id FROM {table}
                GROUP BY group_id HAVING COUNT(*) = 1
            ) t
        """)
        solo = cur.fetchone()[0]
        print(f"\n  {method}:")
        print(f"    {total} products in {groups} groups")
        print(f"    {matched} matched (confidence > 0)")
        print(f"    {multi} multi-product groups")
        print(f"    {solo} singleton groups")

        # Cross-supermarket matches
        cur.execute(f"""
            SELECT COUNT(*) FROM (
                SELECT m.group_id
                FROM {table} m
                JOIN products p ON p.id = m.product_id
                GROUP BY m.group_id
                HAVING COUNT(DISTINCT p.supermarket) > 1
            ) t
        """)
        cross = cur.fetchone()[0]
        print(f"    {cross} cross-supermarket groups")

    # Show some example groups from each
    for method in ["splink", "product_matcher"]:
        table = f"matchings_{method}"
        print(f"\n  {method} — sample cross-supermarket groups:")
        cur.execute(f"""
            SELECT m.group_id, COUNT(*) as cnt, 
                   COUNT(DISTINCT p.supermarket) as supers,
                   STRING_AGG(DISTINCT p.supermarket, ', ') as sup_list,
                   MIN(p.name) as sample
            FROM {table} m
            JOIN products p ON p.id = m.product_id
            GROUP BY m.group_id
            HAVING COUNT(DISTINCT p.supermarket) > 1
            ORDER BY COUNT(*) DESC
            LIMIT 5
        """)
        for row in cur.fetchall():
            print(f"      group {row[0][:8]}...: {row[1]} prods, {row[2]} supers [{row[3]}]: {row[4][:60]}")

    conn.close()


if __name__ == "__main__":
    import time
    t0 = time.time()

    # Splink
    t1 = time.time()
    splink_matcher.run()
    print(f"  Splink took {time.time() - t1:.1f}s")

    # Product matcher
    t2 = time.time()
    product_matcher.run()
    print(f"  Product matcher took {time.time() - t2:.1f}s")

    print(f"\nTotal: {time.time() - t0:.1f}s")

    compare_results()
