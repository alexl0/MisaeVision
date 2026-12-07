#!/usr/bin/env python3
"""Mark products as food / non-food (`products.is_food`).

Non-food unit prices (EUR/kg of a phone or a lipstick) are meaningless and
should not lead the "order by EUR/kg". Classification is keyword based, on the
product name + category, with specific phrases to avoid false positives
("crema de cacahuete" is food, "crema facial" is not).

Usage:
  python3 scripts/classify_food.py            # dry-run, samples
  python3 scripts/classify_food.py --apply
"""
import argparse
import os
import re
import unicodedata

import psycopg2

DSN = os.environ.get(
    "MISAE_DB_DSN",
    "host=localhost dbname=misaevision user=misae password=misae",
)

NON_FOOD = [
    # electrónica / electrodomésticos
    "movil", "smartphone", "iphone", "tablet", "portatil", "ordenador",
    "television", "televisor", "auricular", "auriculares", "altavoz", "consola",
    "videojuego", "camara de fotos", "camara digital", "impresora", "monitor",
    "teclado", "raton", "disco duro", "memoria usb", "pendrive", "cargador",
    "bateria externa", "powerbank", "pilas", "bombilla", "lampara", "flexo",
    "ventilador", "calefactor", "radiador", "aspirador", "aspiradora",
    "freidora de aire", "airfryer", "cafetera", "tostadora", "batidora",
    "licuadora", "microondas", "lavadora", "nevera", "frigorifico", "congelador",
    "secador", "rizador", "plancha de pelo", "afeitadora electrica",
    "depiladora", "maquina de coser", "termometro",
    # hogar / menaje
    "mueble", "silla", "mesa", "sofa", "armario", "colchon", "almohada",
    "sabana", "funda nordica", "edredon", "manta", "alfombra", "cortina",
    "estanteria", "espejo", "perchero", "zapatero", "vajilla", "platos",
    "vasos", "copas", "cubiertos", "cuchillo", "tenedor", "cuchara", "sarten",
    "olla", "cacerola", "bandeja de horno", "tupper", "fiambrera",
    "organizador", "cubo de basura", "papelera", "escoba", "fregona",
    "tazon", "mug", "batidor", "funda", "cojin", "almohadilla", "gancho",
    "tornillo", "destornillador", "martillo", "cinta aislante", "enchufe",
    "regleta", "alargador", "cable", "adaptador", "soporte", "esponja",
    "cepillo", "peine", "coletero", "pinza", "goma del pelo",
    "recogedor", "estropajo", "bayeta", "guantes de limpieza", "pinzas de ropa",
    "perchas", "tabla de planchar", "tendedero", "bolsa de basura",
    "bolsas de basura", "film transparente", "papel de aluminio",
    "papel de horno", "servilletas", "papel de cocina", "papel higienico",
    "panuelos", "toallitas", "compresas", "tampones", "salvaslip", "panal",
    "panales", "bastoncillos", "algodon hidrofilo", "discos desmaquillantes",
    # textil / calzado
    "camiseta", "camisa", "pantalon", "vaquero", "vestido", "falda", "jersey",
    "sudadera", "abrigo", "chaqueta", "calcetines", "medias", "ropa interior",
    "sujetador", "bragas", "calzoncillos", "boxer", "pijama", "zapatos",
    "zapatillas", "botas", "sandalias", "chanclas", "cinturon", "bolso",
    "mochila", "bufanda", "guantes", "gorro", "gorra", "sombrero", "traje de bano",
    # juguetes / ocio
    "juguete", "muneca", "lego", "puzzle", "peluche", "coche teledirigido",
    "patinete", "bicicleta", "balon", "pelota", "piscina", "flotador",
    "cometa", "plastilina",
    # papelería
    "libro", "cuaderno", "boligrafo", "lapiz", "rotulador", "folio",
    "papel de carta", "sobres", "agenda", "pegamento", "tijeras", "regla",
    "calculadora",
    # cosmética / higiene
    "maquillaje", "labial", "pintalabios", "mascara de pestanas",
    "sombra de ojos", "delineador", "colorete", "polvos compactos",
    "base de maquillaje", "corrector", "esmalte de unas", "quitaesmalte",
    "tinte de pelo", "champu", "acondicionador", "mascarilla capilar",
    "gel de ducha", "jabon de manos", "jabon corporal", "desodorante",
    "crema facial", "crema corporal", "crema de manos", "crema hidratante", "serum",
    "crema antiarrugas", "crema solar", "protector solar", "aftersun",
    "espuma de afeitar", "gel de afeitar", "after shave", "cuchilla de afeitar",
    "maquinilla de afeitar", "cepillo de dientes", "pasta de dientes",
    "dentifrico", "enjuague bucal", "hilo dental", "perfume", "colonia",
    "agua de colonia", "serum facial", "contorno de ojos", "limpiador facial",
    "desmaquillante", "locion corporal", "aceite corporal", "exfoliante corporal",
    "depilatoria", "cera depilatoria", "bandas depilatorias", "polvos de talco", "talco",
    "leche corporal", "mascarilla facial", "gel limpiador", "sales de bano",
    "bomba de bano", "locion facial", "tonico facial", "agua micelar",
    "parche de ojos", "papel de regalo", "velas", "incienso", "mechero",
    # limpieza
    "detergente", "suavizante", "lejia", "limpiador", "limpiacristales",
    "friegasuelos", "limpiasuelos", "quitagrasas", "desatascador",
    "ambientador", "insecticida", "matamoscas", "raticida", "antipolillas",
    "antihumedad", "lavavajillas", "abrillantador", "quitamanchas",
    "blanqueador", "oxigeno activo", "perborato", "jabon en polvo",
    # mascotas
    "pienso", "alimento para perro", "alimento para gato", "comida para perro",
    "comida para gato", "snacks para perro", "snacks para gato",
    "arena para gato", "lata para perro", "lata para gato",
    "latas para perro", "latas para gato", "mascota",
    # bebé (no comida)
    "biberon", "chupete", "tetina", "sacaleches", "cuna", "carrito de bebe",
    "trona", "banera bebe",
    # parafarmacia
    "paracetamol", "ibuprofeno", "aspirina", "analgesico", "antiinflamatorio",
    "preservativos", "lubricante", "test de embarazo", "mascarilla quirurgica",
    "tiritas", "apositos", "vendas", "agua oxigenada", "suero fisiologico",
]


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return f" {s.strip()} "


PATTERN = re.compile(r"\b(" + "|".join(
    re.escape(p) for p in sorted(NON_FOOD, key=len, reverse=True)) + r")\b")

# Pet products are not human food. Detect them by category (most reliable:
# "Gatos", "Snacks perros", "Mascotas"...) and by brand, so a "Snack gato
# Catisfactions" does not show up in the food offers.
PET_CATEGORY = re.compile(
    r"\b(perros?|gatos?|cachorros?|gatitos?|perritos?|mascotas?|felino|canino|"
    r"animales|aves|pajaros|peces|roedores)\b")
PET_NAME = re.compile(r"\b(perros?|gatos?|cachorros?|gatitos?|perritos?)\b")
# Wine/toy names that contain "gato" or "perro" (Gato Negro, Perro Verde, games).
NOT_PET = re.compile(
    r"\b(vino|vinos|vi blanc|verdejo|chardonnay|tempranillo|cerveza|tinto|"
    r"rosado|cava|juego|juguete|playmobil|puzzle|ludilo|cartas|queso)\b")
PET_BRAND = re.compile(
    r"\b(catisfactions|frolic|pedigree|whiskas|friskies|purina|sheba|felix|"
    r"ultima|advance|royal canin|hill s|gosbi|libra|ownat|dibaq|brekkies|"
    r"dog Chow|cat chow|perfect fit|one pro plan)\b")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--show", type=int, default=15)
    args = ap.parse_args()

    conn = psycopg2.connect(DSN)
    cur = conn.cursor()
    cur.execute("SELECT id::text, name, category_name FROM products")
    rows = cur.fetchall()
    non_food, samples = 0, []
    updates = []
    for pid, name, cat in rows:
        cat_text = norm(cat or "")
        name_text = norm(name or "")
        text = f"{name_text} {cat_text}"
        pet = (PET_CATEGORY.search(cat_text) or PET_BRAND.search(name_text)
               or (PET_NAME.search(name_text) and not NOT_PET.search(name_text)))
        if PATTERN.search(text) or pet:
            non_food += 1
            updates.append(pid)
            if len(samples) < args.show:
                samples.append((name, cat))
    print(f"productos: {len(rows)} | no-comida: {non_food} "
          f"({100.0 * non_food / max(1, len(rows)):.1f} %)")
    for name, cat in samples:
        print(f"  - {name[:60]}  [{str(cat)[:32]}]")

    if args.apply:
        cur.execute("UPDATE products SET is_food = true")
        for i in range(0, len(updates), 1000):
            chunk = updates[i:i + 1000]
            cur.execute("UPDATE products SET is_food = false WHERE id = ANY(%s::uuid[])",
                        (chunk,))
        conn.commit()
        cur.execute("SELECT is_food, COUNT(*) FROM products GROUP BY 1")
        print("resultado:", cur.fetchall())
    else:
        print("dry-run: usa --apply para escribir")
    conn.close()


if __name__ == "__main__":
    main()
