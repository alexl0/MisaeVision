#!/usr/bin/env python3
"""Daily data-quality report -> logs/quality/YYYY-MM-DD.{json,md}

No alerts: it just leaves a file to review (and for the agent to read).
"""
import datetime
import json
import os
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "logs" / "quality"
DSN = os.environ.get(
    "MISAE_DB_DSN",
    "host=localhost dbname=misaevision user=misae password=misae",
)


def main():
    conn = psycopg2.connect(DSN)
    cur = conn.cursor()
    q = {}
    cur.execute("SELECT COUNT(*) FROM products")
    q["products"] = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM prices")
    q["prices"] = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM prices WHERE captured_at >= CURRENT_DATE")
    q["prices_today"] = cur.fetchone()[0]
    cur.execute("""SELECT COUNT(*) FROM products WHERE unit IS NOT NULL AND unit <> ''""")
    q["with_unit"] = cur.fetchone()[0]
    cur.execute("""SELECT COUNT(*) FROM prices pr JOIN products p ON p.id = pr.product_id
                   WHERE pr.unit_price IS NOT NULL AND (p.unit IS NULL OR p.unit = '')""")
    q["unit_price_without_unit"] = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM prices WHERE price <= 0")
    q["non_positive_price"] = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM prices WHERE unit_price IS NOT NULL AND unit_price <= 0")
    q["non_positive_unit_price"] = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM products WHERE is_food = false")
    q["non_food"] = cur.fetchone()[0]
    cur.execute("""
        WITH last AS (
            SELECT p.id, max(pr.last_seen_at) AS seen
            FROM products p LEFT JOIN prices pr ON pr.product_id = p.id
            GROUP BY 1
        )
        SELECT count(*) FROM last WHERE seen < NOW() - INTERVAL '120 days'
    """)
    q["stale_120d"] = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM product_offers")
    q["offers"] = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM product_offers WHERE is_food")
    q["offers_food"] = cur.fetchone()[0]

    cur.execute("""
        SELECT p.supermarket, COUNT(*) AS total,
               COUNT(*) FILTER (WHERE lp.last_seen_at >= NOW() - INTERVAL '30 days') AS fresh
        FROM products p
        LEFT JOIN LATERAL (
            SELECT max(last_seen_at) AS last_seen_at FROM prices WHERE product_id = p.id
        ) lp ON true
        GROUP BY 1 ORDER BY 2 DESC
    """)
    chains = []
    total = fresh = 0
    for sm, n, f in cur.fetchall():
        total += n
        fresh += f
        chains.append({"chain": sm, "products": n, "fresh": f,
                       "fresh_pct": round(100.0 * f / n, 1) if n else 0})
    q["chains"] = chains
    q["fresh_pct"] = round(100.0 * fresh / total, 1) if total else 0

    conn.close()

    OUT.mkdir(parents=True, exist_ok=True)
    day = datetime.date.today().isoformat()
    payload = {"date": day, "generated_at": datetime.datetime.now().isoformat(),
               "metrics": q}
    (OUT / f"{day}.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False))

    md = [f"# Calidad de datos · {day}", "",
          f"- Productos: **{q['products']:,}** · precios: **{q['prices']:,}** "
          f"(hoy: {q['prices_today']:,})",
          f"- Con unidad: {100.0 * q['with_unit'] / max(1, q['products']):.1f} %",
          f"- `unit_price` sin unidad: **{q['unit_price_without_unit']}**",
          f"- Precios ≤ 0: {q['non_positive_price']} · €/unidad ≤ 0: {q['non_positive_unit_price']}",
          f"- Comida / no comida: {q['products'] - q['non_food']:,} / {q['non_food']:,}",
          f"- Ofertas: **{q['offers']:,}** ({q['offers_food']:,} de alimentación)",
          f"- Frescura (<30 días): **{q['fresh_pct']} %**",
          f"- Descatalogados (>120 días sin verse, ocultos en la app): **{q['stale_120d']:,}**", "",
          "| Cadena | Productos | Frescos | % |", "|---|---:|---:|---:|"]
    for c in chains:
        md.append(f"| {c['chain']} | {c['products']:,} | {c['fresh']:,} | {c['fresh_pct']} % |")
    (OUT / f"{day}.md").write_text("\n".join(md) + "\n")

    print(f"informe: {OUT / (day + '.md')}")
    print(f"productos {q['products']:,} · ofertas {q['offers']:,} · frescura {q['fresh_pct']} %")


if __name__ == "__main__":
    main()
