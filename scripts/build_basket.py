#!/usr/bin/env python3
"""Monthly basket benchmark: price the same standard basket at every chain.

For each item we define a reference quantity (1 l, 1 kg, 12 eggs, 0.5 kg...)
and pick the cheapest matching product per store **normalized to that
reference** using `unit_price` (EUR/kg, EUR/l or EUR/ud). That makes package
sizes comparable (300 g vs 350 g no longer matter).

The result is stored in `basket_runs.payload` and served by /api/basket.
Run daily after the scrapers (cheap: ~20 indexed queries).
"""
import datetime
import json
import os
import statistics
import unicodedata

import psycopg2

DSN = os.environ.get(
    "MISAE_DB_DSN",
    "host=localhost dbname=misaevision user=misae password=misae",
)

# code, label, unit, reference qty, max cost for that qty, likes, not-likes
ITEMS = [
    ("leche_entera", "Leche entera", "l", 1.0, 3.0,
     ["leche entera", "llet sencera"],
     ["condensada", "evaporada", "polvo", "batido", "sabor", "chocolate"]),
    ("leche_semi", "Leche semidesnatada", "l", 1.0, 3.0,
     ["leche semidesnatada", "llet semidesnatada"],
     ["condensada", "evaporada", "polvo", "batido", "sabor", "chocolate"]),
    ("huevos", "Huevos frescos", "ud.", 12, 5.0,
     ["huevos", "ous"], ["codorniz", "chocolate", "kinder", "pascua"]),
    ("pan_molde", "Pan de molde", "kg", 0.5, 5.0,
     ["pan de molde", "pa de motlle"], []),
    ("arroz", "Arroz", "kg", 1.0, 5.0,
     ["arroz", "arros"],
     ["leche", "bebida", "postre", "galleta", "tortita", "chocolate"]),
    ("pasta", "Macarrones", "kg", 0.5, 3.0,
     ["macarrones", "macarrons"], ["salsa", "fresca"]),
    ("aceite_oliva", "Aceite de oliva", "l", 1.0, 15.0,
     ["aceite de oliva", "oli d oliva"],
     ["girasol", "orujo", "salmorejo", "mayonesa", "salsa", "vinagre",
      "aliño", "conserva", "aceituna"]),
    ("atun", "Atún en conserva", "kg", 0.5, 15.0,
     ["atún", "tonyina"], ["fresco", "ensalada"]),
    ("tomate_frito", "Tomate frito", "kg", 0.4, 3.0,
     ["tomate frito", "tomaquet fregit"], []),
    ("pollo", "Pollo", "kg", 1.0, 10.0,
     ["pollo", "pollastre"],
     ["asado", "empanado", "nugget", "alita", "burger", "salchicha",
      "relleno", "carlote", "carcasa", "higado", "hígado", "corazon",
      "corazón", "aletas", "muslo", "contramuslo", "delicia"]),
    ("merluza", "Merluza", "kg", 1.0, 20.0,
     ["merluza", "lluç"],
     ["empanada", "gratinada", "palito", "surimi", "cabeza", "espina",
      "cola", "raspa", "hueso", "varita"]),
    ("platano", "Plátano", "kg", 1.0, 4.0,
     ["plátano", "platan"],
     ["chocolate", "galleta", "batido", "chips", "macho", "deshidratado"]),
    ("manzana", "Manzana", "kg", 1.0, 4.0,
     ["manzana", "poma"], ["sidra", "zumo", "compota", "tarta"]),
    ("tomate", "Tomate fresco", "kg", 1.0, 5.0,
     ["tomate", "tomaquet"],
     ["frito", "triturado", "conserva", "ketchup", "salsa", "pelado",
      "entero", "seco", "deshidratado", "troceado", "tamizado", "bote",
      "lata", "rallado"]),
    ("patata", "Patata", "kg", 1.0, 4.0,
     ["patata", "patates"], ["chip", "bolsa", "frita", "puré", "congelada"]),
    ("cebolla", "Cebolla", "kg", 1.0, 3.0,
     ["cebolla", "ceba"], ["frita", "polvo", "salsa", "encurtido"]),
    ("yogur", "Yogur natural", "kg", 0.5, 5.0,
     ["yogur", "iogurt"],
     ["bebible", "griego", "para beber", "liquido", "líquido", "batido",
      "sabor", "sabores", "azucarado", "fruta", "frutas"]),
    ("queso", "Queso", "kg", 0.25, 8.0,
     ["queso", "formatge"], ["rallado", "lonchas"]),
    ("galletas", "Galletas", "kg", 0.4, 5.0,
     ["galletas", "galetes"], ["saladas", "helado", "tarta"]),
    ("cafe", "Café molido", "kg", 0.25, 8.0,
     ["café", "cafe"],
     ["cápsula", "capsula", "pod", "bebida", "helado", "flan", "postre",
      "batido", "tarta", "yogur", "leche", "cappuccino", "expresso liquido"]),
]


LATEST = """
SELECT DISTINCT ON (product_id) product_id, price, unit_price
FROM prices
ORDER BY product_id,
         (promotion_end IS NOT NULL AND promotion_end < CURRENT_DATE),
         captured_at DESC
"""


DERIVED_PREFIXES = (
    "salsa ", "crema de ", "crema ", "sopa ", "pure ", "puré ", "tarrito",
    "potito", "postre ", "flan ", "pizza ", "croqueta", "empanadilla",
    "tarta ", "gazpacho", "salmorejo", "batido ", "helado ", "yogur ",
)
DERIVED_SEPARATORS = (" con ", " sabor a ", " aroma ", " relleno de ",
                      " bañado ", " rebozado ", " y ")
# Palabras que delatan un producto preparado o para bebes, esté donde esté.
DERIVED_ANYWHERE = (
    "tarrito", "potito", "hero baby", "a partir de", "infantil", "caldo",
    "sopa", "pure", "puré", "gazpacho", "salmorejo", "salsa", "crema de",
    "postre", "flan", "pizza", "croqueta", "empanadilla", "tarta", "varita",
)


def is_derived(name, likes):
    """True when the item word is only an ingredient of a prepared product.

    "Crema de calabacín con queso", "Yogur con sabor a plátano" or "Tarrito de
    hortalizas con merluza" are not the product we want to price.
    """
    n = " ".join(unicodedata.normalize("NFKD", name or "")
                 .encode("ascii", "ignore").decode().lower().split())
    pos = -1
    for key in likes:
        key_n = " ".join(unicodedata.normalize("NFKD", key)
                         .encode("ascii", "ignore").decode().lower().split())
        pos = n.find(key_n)
        if pos >= 0:
            break
    if pos < 0:
        return True
    if any(bad in n for bad in DERIVED_ANYWHERE):
        return True
    for sep in DERIVED_SEPARATORS:
        i = n.find(sep)
        if i >= 0 and pos > i:
            return True
    return n.startswith(DERIVED_PREFIXES)


def norm(s):
    return f"%{s.lower()}%"


def main():
    conn = psycopg2.connect(DSN)
    cur = conn.cursor()

    items_payload = []
    # store -> code -> best row
    per_store = {}

    for code, label, unit, ref, max_cost, likes, not_likes in ITEMS:
        where = ["p.is_food", "p.unit = %s", "l.unit_price > 0",
                 "(l.unit_price * %s) <= %s"]
        params = [unit, ref, max_cost]
        like_sql = " OR ".join(
            "immutable_unaccent(lower(p.name)) LIKE %s" for _ in likes)
        where.append(f"({like_sql})")
        params += [norm(k) for k in likes]
        for bad in not_likes:
            where.append("immutable_unaccent(lower(p.name)) NOT LIKE %s")
            params.append(norm(bad))
        # sanity on the normalized price (EUR/kg, EUR/l, EUR/ud)
        if unit in ("kg", "l"):
            where.append("l.unit_price BETWEEN 0.1 AND 100")
        else:
            where.append("l.unit_price BETWEEN 0.01 AND 20")

        cur.execute(f"""
            WITH latest AS ({LATEST})
            SELECT p.supermarket, p.id::text, p.name, p.unit, l.price,
                   l.unit_price, round((l.unit_price * %s)::numeric, 2) AS cost
            FROM products p JOIN latest l ON l.product_id = p.id
            WHERE {' AND '.join(where)}
            ORDER BY cost ASC
        """, [ref] + params)
        # Per store: all candidates ordered by cost.
        by_store = {}
        for sm, pid, name, u, price, unit_price, cost in cur.fetchall():
            if is_derived(name, likes):
                continue
            by_store.setdefault(sm, []).append({
                "product_id": pid, "product_name": name,
                "package_price": float(price),
                "unit_price": float(unit_price),
                "unit": u, "cost": float(cost)})

        # Reject implausible cheapest options (store data errors: a 2.5 kg
        # cheese for 1.15 EUR, a roast chicken at 0.80 EUR/kg). The floor is
        # relative to the median of each chain's best option, so a chain that
        # is genuinely cheap is kept. Rejected items fall back to the median
        # (imputed), never to a nonsense price.
        firsts = [cands[0]["cost"] for cands in by_store.values() if cands]
        median = statistics.median(firsts) if firsts else None
        floor = max(0.30 * median, 0.005) if median else 0

        best = {}
        for sm, cands in by_store.items():
            chosen = next((c for c in cands if c["cost"] >= floor), None)
            if chosen:
                best[sm] = chosen
        if not best:  # everything looked like an outlier: keep raw cheapest
            best = {sm: cands[0] for sm, cands in by_store.items() if cands}

        for sm, row in best.items():
            per_store.setdefault(sm, {})[code] = row

        items_payload.append({"code": code, "label": label, "unit": unit,
                              "reference": ref, "stores": len(best)})

    total_items = len(ITEMS)
    codes = [i[0] for i in ITEMS]
    eligible = {sm: rows for sm, rows in per_store.items()
                if len(rows) / total_items >= 0.85}
    # Common basket: items available in at least 80% of the ranked chains.
    # Missing items are imputed at the median of the chains that do have them,
    # so a chain cannot look cheap just because it lacks products.
    counts = {c: sum(1 for rows in eligible.values() if c in rows) for c in codes}
    common = [c for c in codes
              if eligible and counts[c] / len(eligible) >= 0.8]
    medians = {}
    for c in common:
        vals = sorted(rows[c]["cost"] for rows in eligible.values() if c in rows)
        medians[c] = vals[len(vals) // 2] if vals else 0.0

    stores_payload = []
    for sm, rows in per_store.items():
        coverage = len(rows) / total_items
        total = round(sum(r["cost"] for r in rows.values()), 2)
        comparable = round(sum(rows[c]["cost"] if c in rows else medians[c]
                               for c in common), 2)
        imputed = len([c for c in common if c not in rows])
        stores_payload.append({
            "store": sm,
            "coverage": round(coverage * 100, 1),
            "items_count": len(rows),
            "total": total,
            "comparable_total": comparable,
            "imputed": imputed,
            "ranked": sm in eligible,
            "missing": [c for c in codes if c not in rows],
            "items": [{"code": code, **rows[code]} for code in codes if code in rows],
        })
    stores_payload.sort(key=lambda s: (not s["ranked"], s["comparable_total"]))

    payload = {
        "month": datetime.date.today().strftime("%Y-%m"),
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "total_items": total_items,
        "common_items": common,
        "common_count": len(common),
        "items": items_payload,
        "stores": stores_payload,
    }

    if stores_payload:
        payload["winner"] = stores_payload[0]["store"]

    cur.execute("INSERT INTO basket_runs (payload) VALUES (%s)", (json.dumps(payload),))
    # keep the last 15 runs
    cur.execute("""DELETE FROM basket_runs WHERE id NOT IN (
        SELECT id FROM basket_runs ORDER BY created_at DESC LIMIT 15)""")
    conn.commit()
    conn.close()

    print(f"compra del mes: {len(stores_payload)} cadenas, ganador "
          f"{payload.get('winner')} ({stores_payload[0]['comparable_total']}€)"
          if stores_payload else "sin datos")


if __name__ == "__main__":
    main()
