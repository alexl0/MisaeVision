#!/usr/bin/env python3
"""Monthly/weekly basket benchmarks: price the same basket at every chain.

Two baskets:
  * household — a family of 4 for a month (~40 products + cleaning).
  * basic     — one person, one healthy week (fresh + pantry basics).

For each item we define the unit (kg/l/ud.), a maximum plausible unit price and
the quantity a household actually buys. Per chain we pick the cheapest matching
product **normalised to that unit** using `unit_price`, so package sizes do not
matter (300 g vs 350 g, 6x25 g vs 25 g).

Data hygiene (learned from real errors):
  * derived products are rejected ("Crema de calabacín con queso" is not cheese,
    "Yogur con sabor a plátano" is not natural yoghurt);
  * anything below 0.30x the median of the other chains is discarded as a store
    data error (a 2.5 kg cheese for 1.15 EUR);
  * a chain needs >=85% of the basket to be ranked; missing items are imputed
    with the median so nobody wins by not selling things.

Results go to `basket_runs` (one row per kind) and are served by /api/basket.
"""
import datetime
import json
import os
import re
import statistics
import unicodedata

import psycopg2

DSN = os.environ.get(
    "MISAE_DB_DSN",
    "host=localhost dbname=misaevision user=misae password=misae",
)

LATEST = """
SELECT DISTINCT ON (product_id) product_id, price, unit_price, last_seen_at
FROM prices
ORDER BY product_id,
         (promotion_end IS NOT NULL AND promotion_end < CURRENT_DATE),
         captured_at DESC
"""

DERIVED_PREFIXES = (
    "salsa ", "crema de ", "crema ", "sopa ", "pure ", "puré ", "tarrito",
    "potito", "postre ", "flan ", "pizza ", "croqueta", "empanadilla",
    "tarta ", "gazpacho", "salmorejo", "batido ", "helado ",
)
DERIVED_SEPARATORS = (" con ", " sabor a ", " sabor ", " aroma ",
                      " relleno de ", " bañado ", " rebozado ", " y ")
DERIVED_ANYWHERE = (
    "tarrito", "potito", "hero baby", "a partir de", "infantil", "caldo",
    "sopa", "pure", "puré", "gazpacho", "salmorejo", "salsa", "crema de",
    "postre", "flan", "pizza", "croqueta", "empanadilla", "tarta", "varita",
    "hummus", "fideos", "bapao", "palomitas", "pastel", "rosquilla",
    "magdalena", "bizcocho", "napolitana", "pisto", "hummus",
)

# item = dict(code, label, unit, max_cost, qty, likes, bad=[], food=True)
HOUSEHOLD = [
    # Lácteos y huevos
    dict(code="leche_entera", label="Leche entera", unit="l", max_cost=3.0, qty=20,
         likes=["leche entera", "llet sencera"],
         bad=["condensada", "evaporada", "polvo", "batido", "sabor", "chocolate",
              "sin lactosa", "desnatada", "semidesnatada", "cafe"]),
    dict(code="leche_semi", label="Leche semidesnatada", unit="l", max_cost=3.0, qty=20,
         likes=["leche semidesnatada", "llet semidesnatada"],
         bad=["condensada", "evaporada", "polvo", "batido", "sabor", "chocolate",
              "sin lactosa", "entera"]),
    dict(code="yogur", label="Yogur natural", unit="kg", max_cost=5.0, qty=3,
         likes=["yogur", "iogurt"],
         bad=["bebible", "griego", "para beber", "liquido", "líquido", "batido",
              "sabor", "sabores", "azucarado", "fruta", "frutas", "bolitas",
              "crujiente", "desnatado"]),
    dict(code="queso", label="Queso curado", unit="kg", max_cost=25.0, qty=1,
         likes=["queso curado", "queso semicurado", "queso manchego",
                "queso tierno", "formatge"],
         bad=["rallado", "lonchas", "crema", "salsa", "fresco", "untar",
              "patatas", "fritas", "snack", "chips", "nacho"]),
    dict(code="mantequilla", label="Mantequilla", unit="kg", max_cost=15.0, qty=0.5,
         likes=["mantequilla", "mantega"],
         bad=["margarina", "light", "gofre", "galleta", "bizcocho", "masa",
              "hojaldre", "tarta", "helado", "caracola", "cruasan", "croissant",
              "napolitana", "bollo", "ensaimada"]),
    dict(code="huevos", label="Huevos frescos", unit="ud.", max_cost=0.6, qty=30,
         units={"ud.": 1.0, "docena": 12.0},
         likes=["huevos", "ous"], bad=["codorniz", "chocolate", "kinder", "pascua"]),
    # Despensa
    dict(code="pan_molde", label="Pan de molde", unit="kg", max_cost=5.0, qty=2,
         likes=["pan de molde", "pa de motlle"], bad=["tostado"]),
    dict(code="arroz", label="Arroz", unit="kg", max_cost=5.0, qty=3,
         likes=["arroz", "arros"],
         bad=["leche", "bebida", "postre", "galleta", "tortita", "chocolate"]),
    dict(code="pasta", label="Macarrones", unit="kg", max_cost=3.5, qty=3,
         likes=["macarrones", "espagueti", "espaguetis", "penne", "tallarines"],
         bad=["salsa", "fresca", "fresco"]),
    dict(code="harina", label="Harina de trigo", unit="kg", max_cost=3.0, qty=2,
         likes=["harina de trigo", "harina"], bad=["maiz", "integral", "reposteria"]),
    dict(code="azucar", label="Azúcar", unit="kg", max_cost=3.0, qty=2,
         likes=["azucar", "sucre"], bad=["glass", "moreno", "vainilla"]),
    dict(code="aceite_oliva", label="Aceite de oliva", unit="l", max_cost=15.0, qty=3,
         likes=["aceite de oliva", "oli d oliva"],
         bad=["girasol", "orujo", "salmorejo", "mayonesa", "salsa", "vinagre",
              "aliño", "conserva", "aceituna"]),
    dict(code="aceite_girasol", label="Aceite de girasol", unit="l", max_cost=5.0, qty=3,
         likes=["aceite de girasol", "oli de gira-sol"],
         bad=["oliva", "mezcla", "orujo"]),
    dict(code="atun", label="Atún en conserva", unit="kg", max_cost=18.0, qty=1.5,
         likes=["atún", "atun", "tonyina"],
         bad=["fresco", "ensalada", "empanado", "empanada", "croqueta",
              "entero"]),
    dict(code="tomate_frito", label="Tomate frito", unit="kg", max_cost=4.0, qty=2,
         likes=["tomate frito", "tomaquet fregit"], bad=[]),
    dict(code="lentejas", label="Lentejas", unit="kg", max_cost=5.0, qty=1.5,
         likes=["lentejas", "llenties"],
         bad=["germinado", "cocida", "cocido", "verdura", "lata", "ensalada",
              "con"]),
    dict(code="garbanzos", label="Garbanzos", unit="kg", max_cost=5.0, qty=1,
         likes=["garbanzos", "cigrons"],
         bad=["germinado", "cocida", "cocido", "verdura", "lata", "ensalada",
              "con"]),
    dict(code="cafe", label="Café", unit="kg", max_cost=30.0, qty=1,
         likes=["cafe molido", "cafe natural", "cafe en grano", "cafe soluble"],
         bad=["capsula", "capsulas", "pod", "bebida", "helado", "flan", "postre",
              "batido", "tarta", "yogur", "leche", "cappuccino"]),
    dict(code="cacao", label="Cacao soluble", unit="kg", max_cost=15.0, qty=1,
         likes=["cacao soluble", "cacao en polvo", "colacao", "nesquik"],
         bad=["chocolate", "bombon", "galleta", "crema"]),
    dict(code="galletas", label="Galletas", unit="kg", max_cost=6.0, qty=1.5,
         likes=["galletas", "galetes"], bad=["saladas", "helado", "tarta"]),
    dict(code="mermelada", label="Mermelada", unit="kg", max_cost=8.0, qty=1,
         likes=["mermelada", "confitura"], bad=["fresa sin azucar"]),
    # Frescos
    dict(code="pollo", label="Pollo", unit="kg", max_cost=10.0, qty=4, min_ratio=0.5,
         likes=["pollo", "pollastre"],
         bad=["asado", "empanado", "nugget", "alita", "burger", "salchicha",
              "relleno", "carlote", "carcasa", "higado", "hígado", "corazon",
              "corazón", "aletas", "muslo", "contramuslo", "delicia",
              "kebab", "pizza", "empanada", "san jacobo", "nugget",
              "hamburguesa", "espinazo", "higado", "aletas", "asada"]),
    dict(code="ternera", label="Filete de ternera", unit="kg", max_cost=30.0, qty=2, min_ratio=0.5,
         likes=["filete de ternera", "entrecot de ternera", "entrecot de buey",
                "solomillo de ternera", "chuleton", "ternera", "vacuno"],
         bad=["picada", "burger", "albondiga", "empanado", "guisar", "morcillo",
              "falda", "aguja", "cocido", "hueso", "pasta", "arroz", "guiso",
              "estofado", "salteado", "salsa", "pollo", "cerdo", "adobado",
              "callos", "trozos", "hamburguesa", "espinazo", "morros",
              "carne picada", "bocata", "bocadillo", "sandwich", "guisada",
              "burguer"]),
    dict(code="cerdo", label="Lomo de cerdo", unit="kg", max_cost=15.0, qty=2, min_ratio=0.5,
         likes=["lomo de cerdo", "solomillo de cerdo", "chuleta de cerdo"],
         bad=["picada", "burger", "salchicha", "bacon", "panceta", "adobado",
              "cabeza", "hueso", "pasta", "arroz"]),
    dict(code="merluza", label="Merluza", unit="kg", max_cost=20.0, qty=2, min_ratio=0.5,
         likes=["merluza", "lluç"],
         bad=["empanada", "empanado", "gratinada", "palito", "palitos",
              "surimi", "cabeza", "espina", "cola", "raspa", "hueso", "varita",
              "trocitos", "croqueta", "huevo"]),
    dict(code="salmon", label="Salmón", unit="kg", max_cost=30.0, qty=1, min_ratio=0.5,
         likes=["salmon", "salmó"],
         bad=["ahumado", "empanado", "gratinado", "salsa", "pate", "paté",
              "croqueta", "tarrito", "burger", "hamburguesa"]),
    # Fruta y verdura
    dict(code="manzana", label="Manzana", unit="kg", max_cost=4.0, qty=4,
         likes=["manzana", "poma"],
         bad=["sidra", "zumo", "compota", "tarta", "deshidratada", "yogur"]),
    dict(code="platano", label="Plátano", unit="kg", max_cost=4.0, qty=4,
         likes=["platano"],
         bad=["chocolate", "galleta", "batido", "chips", "macho", "yogur"]),
    dict(code="naranja", label="Naranja", unit="kg", max_cost=4.0, qty=4,
         likes=["naranja", "taronja"],
         bad=["zumo", "refresco", "chocolate", "mandarina", "gelatina",
              "postre", "flan", "helado", "mermelada", "yogur", "batido"]),
    dict(code="tomate", label="Tomate fresco", unit="kg", max_cost=5.0, qty=3,
         likes=["tomate", "tomaquet"],
         bad=["frito", "triturado", "conserva", "ketchup", "salsa", "pelado",
              "entero", "seco", "deshidratado", "troceado", "tamizado", "bote",
              "lata", "rallado", "cherry"]),
    dict(code="cebolla", label="Cebolla", unit="kg", max_cost=3.0, qty=3,
         likes=["cebolla", "ceba"], bad=["frita", "polvo", "salsa", "encurtido"]),
    dict(code="patata", label="Patata", unit="kg", max_cost=4.0, qty=8,
         likes=["patata", "patates"], bad=["chip", "bolsa", "frita", "puré", "puré", "congelada"]),
    dict(code="zanahoria", label="Zanahoria", unit="kg", max_cost=3.0, qty=2,
         likes=["zanahoria", "pastanaga"], bad=["baby", "rallada", "congelada"]),
    dict(code="lechuga", label="Lechuga", unit="ud.", max_cost=3.0, qty=4,
         likes=["lechuga", "enciam", "ensalada verde"], bad=["bolsa", "iceberg mini"]),
    dict(code="pimiento", label="Pimiento", unit="kg", max_cost=5.0, qty=1.5,
         likes=["pimiento", "pebrot"],
         bad=["pimenton", "molido", "asado", "conserva", "pisto"]),
    # Bebidas
    dict(code="agua", label="Agua mineral", unit="l", max_cost=1.5, qty=20,
         likes=["agua mineral", "agua natural"], bad=["sabor", "limon", "zumo"]),
    dict(code="zumo", label="Zumo", unit="l", max_cost=4.0, qty=6,
         likes=["zumo", "suc"],
         bad=["leche", "batido", "refresco", "energetica", "refrescante",
              "refresc", "gaseosa"]),
    # Droguería (no es comida)
    dict(code="detergente", label="Detergente", unit="l", max_cost=8.0, qty=3,
         likes=["detergente liquido", "detergente"], food=False,
         bad=["lavavajillas", "suavizante", "pastillas", "capsulas", "lejia"]),
    dict(code="lavavajillas", label="Lavavajillas", unit="l", max_cost=6.0, qty=2,
         likes=["lavavajillas liquido", "detergente lavavajillas"], food=False,
         bad=["pastillas", "capsulas", "abrillantador", "sal "]),
    dict(code="papel_higienico", label="Papel higiénico", unit="ud.", max_cost=1.2, qty=24,
         likes=["papel higienico"], food=False,
         bad=["cocina", "servilletas", "panuelos", "humedo"]),
    dict(code="gel_ducha", label="Gel de ducha", unit="l", max_cost=8.0, qty=2,
         likes=["gel de ducha", "gel ducha", "gel de baño"], food=False,
         bad=["jabon de manos", "champu", "espuma"]),
    dict(code="limpiador", label="Limpiador multiusos", unit="l", max_cost=6.0, qty=2,
         likes=["limpiador multiusos", "limpiasuelos", "limpiador"], food=False,
         bad=["wc", "horno", "cristales", "desatascador", "friegasuelos"]),
]

BASIC = [
    dict(code="leche_semi", label="Leche semidesnatada", unit="l", max_cost=3.0, qty=2,
         likes=["leche semidesnatada", "llet semidesnatada"],
         bad=["condensada", "evaporada", "polvo", "batido", "sabor", "chocolate",
              "sin lactosa", "entera"]),
    dict(code="huevos", label="Huevos frescos", unit="ud.", max_cost=0.6, qty=6,
         units={"ud.": 1.0, "docena": 12.0},
         likes=["huevos", "ous"], bad=["codorniz", "chocolate", "kinder", "pascua"]),
    dict(code="pan_molde", label="Pan de molde", unit="kg", max_cost=5.0, qty=0.5,
         likes=["pan de molde", "pa de motlle"], bad=["tostado"]),
    dict(code="arroz", label="Arroz", unit="kg", max_cost=5.0, qty=0.5,
         likes=["arroz", "arros"],
         bad=["leche", "bebida", "postre", "galleta", "tortita", "chocolate"]),
    dict(code="lentejas", label="Lentejas", unit="kg", max_cost=5.0, qty=0.5,
         likes=["lentejas", "llenties"],
         bad=["germinado", "cocida", "cocido", "verdura", "lata", "ensalada",
              "con"]),
    dict(code="aceite_oliva", label="Aceite de oliva", unit="l", max_cost=15.0, qty=0.25,
         likes=["aceite de oliva", "oli d oliva"],
         bad=["girasol", "orujo", "salmorejo", "mayonesa", "salsa", "vinagre",
              "aliño", "conserva", "aceituna"]),
    dict(code="pollo", label="Pollo", unit="kg", max_cost=10.0, qty=0.5,
         likes=["pollo", "pollastre"],
         bad=["asado", "empanado", "nugget", "alita", "burger", "salchicha",
              "relleno", "carlote", "carcasa", "higado", "hígado", "corazon",
              "corazón", "aletas", "muslo", "contramuslo", "delicia",
              "kebab", "pizza", "empanada", "san jacobo", "nugget",
              "hamburguesa", "espinazo", "higado", "aletas", "asada"]),
    dict(code="ternera", label="Filete de ternera", unit="kg", max_cost=30.0, qty=0.3,
         min_ratio=0.5,
         likes=["filete de ternera", "entrecot de ternera", "entrecot de buey",
                "solomillo de ternera", "chuleton", "ternera", "vacuno"],
         bad=["picada", "burger", "burguer", "albondiga", "empanado", "guisar",
              "morcillo", "falda", "aguja", "cocido", "hueso", "pasta", "arroz",
              "guiso", "estofado", "salteado", "salsa", "pollo", "cerdo",
              "adobado", "callos", "trozos", "hamburguesa", "espinazo", "morros",
              "carne picada", "bocata", "bocadillo", "sandwich", "guisada"]),
    dict(code="merluza", label="Merluza", unit="kg", max_cost=20.0, qty=0.3,
         likes=["merluza", "lluç"],
         bad=["empanada", "empanado", "gratinada", "palito", "palitos",
              "surimi", "cabeza", "espina", "cola", "raspa", "hueso", "varita",
              "trocitos", "croqueta", "huevo"]),
    dict(code="lechuga", label="Lechuga", unit="ud.", max_cost=3.0, qty=1,
         likes=["lechuga", "enciam", "ensalada verde"], bad=["bolsa", "iceberg mini"]),
    dict(code="tomate", label="Tomate fresco", unit="kg", max_cost=5.0, qty=0.5,
         likes=["tomate", "tomaquet"],
         bad=["frito", "triturado", "conserva", "ketchup", "salsa", "pelado",
              "entero", "seco", "deshidratado", "troceado", "tamizado", "bote",
              "lata", "rallado", "cherry"]),
    dict(code="cebolla", label="Cebolla", unit="kg", max_cost=3.0, qty=0.5,
         likes=["cebolla", "ceba"], bad=["frita", "polvo", "salsa", "encurtido"]),
    dict(code="zanahoria", label="Zanahoria", unit="kg", max_cost=3.0, qty=0.5,
         likes=["zanahoria", "pastanaga"], bad=["baby", "rallada", "congelada"]),
    dict(code="manzana", label="Manzana", unit="kg", max_cost=4.0, qty=0.5,
         likes=["manzana", "poma"],
         bad=["sidra", "zumo", "compota", "tarta", "deshidratada", "yogur"]),
    dict(code="platano", label="Plátano", unit="kg", max_cost=4.0, qty=0.5,
         likes=["platano"],
         bad=["chocolate", "galleta", "batido", "chips", "macho", "yogur"]),
    dict(code="yogur", label="Yogur natural", unit="kg", max_cost=5.0, qty=0.5,
         likes=["yogur", "iogurt"],
         bad=["bebible", "griego", "para beber", "liquido", "líquido", "batido",
              "sabor", "sabores", "azucarado", "fruta", "frutas", "bolitas",
              "crujiente", "desnatado"]),
    dict(code="queso_fresco", label="Queso fresco", unit="kg", max_cost=10.0, qty=0.25,
         likes=["queso fresco", "queso burgos", "requeson"],
         bad=["rallado", "lonchas", "crema", "salsa", "batido"]),
]

BASKETS = {
    "household": {
        "title": "Compra del mes",
        "audience": "familia de 4 personas · un mes",
        "items": HOUSEHOLD,
    },
    "basic": {
        "title": "Cesta básica",
        "audience": "1 persona · una semana sana",
        "items": BASIC,
    },
}


def _norm_text(s):
    return " ".join(unicodedata.normalize("NFKD", s or "")
                    .encode("ascii", "ignore").decode().lower().split())


def is_derived(name, likes):
    """True when the item word is only an ingredient of a prepared product."""
    n = _norm_text(name)
    pos = -1
    for key in likes:
        pos = n.find(_norm_text(key))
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


def word_re(value):
    """Regex con límites de palabra sobre el nombre normalizado (sin acentos)."""
    return r"\m(?:" + re.escape(_norm_text(value)) + r")s?\M"


def build_one(conn, cur, kind, cfg):
    items_payload = []
    per_store = {}

    for item in cfg["items"]:
        code = item["code"]
        unit = item["unit"]
        likes = item["likes"]
        max_cost = item["max_cost"]
        qty = item["qty"]
        food = item.get("food", True)

        units = item.get("units") or {unit: 1.0}
        where = [f"p.unit IN ({','.join(['%s'] * len(units))})", "l.unit_price > 0"]
        params = list(units.keys())
        if food:
            where.append("p.is_food")
        where.append("immutable_unaccent(lower(p.name)) ~ %s")
        params.append("|".join(word_re(k) for k in likes))
        for bad in item.get("bad", []):
            where.append("immutable_unaccent(lower(p.name)) !~ %s")
            params.append(word_re(bad))

        cur.execute(f"""
            WITH latest AS ({LATEST})
            SELECT p.supermarket, p.id::text, p.name, p.unit, l.price, l.unit_price
            FROM products p JOIN latest l ON l.product_id = p.id
            WHERE l.last_seen_at >= NOW() - INTERVAL '45 days'
              AND {' AND '.join(where)}
            ORDER BY l.unit_price ASC
        """, params)

        by_store = {}
        for sm, pid, name, u, price, unit_price in cur.fetchall():
            if is_derived(name, likes):
                continue
            factor = units.get(u, 1.0)
            unit_price = float(unit_price) / factor
            if unit_price > max_cost:
                continue
            by_store.setdefault(sm, []).append({
                "product_id": pid, "product_name": name,
                "package_price": float(price),
                "unit_price": float(unit_price),
                "unit": u,
            })

        firsts = [c[0]["unit_price"] for c in by_store.values() if c]
        median = statistics.median(firsts) if firsts else None
        floor = item.get("min_ratio", 0.30) * median if median else 0

        best = {}
        for sm, cands in by_store.items():
            chosen = next((c for c in cands if c["unit_price"] >= floor), None)
            if chosen:
                best[sm] = chosen
        if not best:
            best = {sm: cands[0] for sm, cands in by_store.items() if cands}

        for sm, row in best.items():
            row = dict(row)
            row["cost"] = round(row["unit_price"] * qty, 2)
            row["qty"] = qty
            per_store.setdefault(sm, {})[code] = row

        items_payload.append({
            "code": code, "label": item["label"], "unit": unit,
            "qty": qty, "stores": len(best),
            "food": food,
        })

    total_items = len(cfg["items"])
    codes = [i["code"] for i in cfg["items"]]
    eligible = {sm: rows for sm, rows in per_store.items()
                if len(rows) / total_items >= 0.85}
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
        "kind": kind,
        "title": cfg["title"],
        "audience": cfg["audience"],
        "month": datetime.date.today().strftime("%Y-%m"),
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "total_items": total_items,
        "common_items": common,
        "common_count": len(common),
        "items": items_payload,
        "stores": stores_payload,
    }
    if eligible:
        # Para proclamar ganador pedimos >=90% de la cesta (con 85-90% el total
        # depende demasiado de la imputacion de la mediana).
        solid = [s for s in stores_payload
                 if s["ranked"] and s["coverage"] >= 90.0] or [
                 s for s in stores_payload if s["ranked"]]
        payload["winner"] = min(solid, key=lambda s: s["comparable_total"])["store"]
    # El ganador va primero; despues el resto por total comparable.
    win = payload.get("winner")
    stores_payload.sort(key=lambda s: (s["store"] != win, not s["ranked"],
                                       s["comparable_total"]))
    payload["stores"] = stores_payload
    return payload


def main():
    conn = psycopg2.connect(DSN)
    cur = conn.cursor()

    for kind, cfg in BASKETS.items():
        payload = build_one(conn, cur, kind, cfg)
        cur.execute("INSERT INTO basket_runs (kind, payload) VALUES (%s, %s)",
                    (kind, json.dumps(payload)))
        cur.execute("""DELETE FROM basket_runs WHERE kind = %s AND id NOT IN (
            SELECT id FROM basket_runs WHERE kind = %s
            ORDER BY created_at DESC LIMIT 15)""", (kind, kind))
        conn.commit()
        ranked = [s for s in payload["stores"] if s["ranked"]]
        if ranked:
            print(f"{kind}: {len(ranked)} cadenas, ganador {payload.get('winner')} "
                  f"({ranked[0]['comparable_total']} €, {payload['common_count']} productos)")
        else:
            print(f"{kind}: sin datos suficientes")

    conn.close()


if __name__ == "__main__":
    main()
