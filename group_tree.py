import psycopg2
import psycopg2.extras

DB = "host=localhost dbname=misaevision user=misae password=misae"

CATEGORIES = [
    (["leche", "yogur", "queso", "mantequilla", "kéfir", "nata", "flan",
      "natillas", "huevo", "huevos", "bífidus", "cuajada", "crema de cacao",
      "margarina", "leche condensada", "leche evaporada"], "Lácteos y huevos"),
    (["jamón", "chorizo", "pollo", "pechuga", "lomo", "salchichón", "fuet",
      "longaniza", "pavo", "hamburguesa", "filete", "ternera", "costilla",
      "cerdo", "salchicha", "butifarra", "lacón", "cecina"], "Carnes y embutidos"),
    (["merluza", "salmón", "atún", "bonito", "mejillón", "calamar",
      "langostino", "almeja", "lubina", "mero", "dorada", "pescado",
      "sardina", "boquerón", "anchoa"], "Pescados y mariscos"),
    (["agua de colonia"], "Higiene / Cuidado corporal"),
    (["zumo", "néctar", "batido de", "batido chocolate", "batido cacao"], "Bebidas / Zumos y batidos"),
    (["agua mineral", "agua con gas", "agua sin gas", "agua"], "Bebidas / Agua"),
    (["bebida isotónica", "bebida energética", "bebida"], "Bebidas / Refrescos y energéticas"),
    (["cola", "refresco", "gaseosa", "tónica"], "Bebidas / Refrescos y energéticas"),
    (["vino tinto", "vino blanco", "vino rosado", "vino espumoso",
      "vino", "cava", "txakoli"], "Bebidas alcohólicas / Vino"),
    (["cerveza"], "Bebidas alcohólicas / Cerveza"),
    (["whisky", "ginebra", "gin", "ron", "vodka", "licor", "brandy"], "Bebidas alcohólicas / Licores"),
    (["café", "infusión", "cacao soluble", "cafe en capsula",
      "cafe molido", "cafe soluble", "cafe en grano"], "Café e infusiones"),
    (["galletas", "pastas", "magdalena", "croissant", "berlina",
      "bizcocho", "tarta", "bombón", "bombones", "chocolate con leche",
      "chocolate negro", "chocolate blanco", "barrita de chocolate",
      "gominolas", "golosinas", "caramelo", "chicle", "chocolatina",
      "chocolate a la taza", "barquillos", "grajeas de chocolate",
      "barritas de cereales"], "Dulces y snacks"),
    (["patatas fritas", "aperitivo", "nachos", "pipas", "crackers",
      "picos", "snack"], "Aperitivos salados"),
    (["pan", "pan de molde", "pan integral", "pan tostado", "chapata",
      "pan rallado", "bollería"], "Panadería"),
    (["pasta", "fideos", "espagueti", "macarrón"], "Pasta y arroz"),
    (["arroz"], "Arroz y legumbres"),
    (["lentejas", "garbanzo", "garbanzos", "alubia", "judía", "guisante",
      "guisantes"], "Legumbres"),
    (["aceite de oliva", "aceite", "vinagre"], "Aceites y vinagres"),
    (["tomate frito", "tomate triturado", "salsa", "mayonesa", "ketchup",
      "mostaza", "salmorejo", "gazpacho"], "Salsas y conservas"),
    (["conserva", "aceitunas", "aceituna", "espárrago", "pimiento",
      "melocotón en almíbar", "menestra", "callos", "fabada",
      "corazones de alcachofa"], "Conservas y encurtidos"),
    (["mermelada", "miel"], "Mermeladas y miel"),
    (["cereales", "copos de avena", "barritas de cereales"], "Cereales de desayuno"),
    (["helado"], "Helados"),
    (["pizza", "empanada", "empanadilla", "nuggets", "hamburguesa",
      "hamburguesa vegetal"], "Platos preparados"),
    (["verduras", "acelgas", "brócoli", "ensalada", "aguacate",
      "naranja", "ajo"], "Frutas y verduras"),
    (["patatas congeladas", "congelado"], "Congelados"),
    (["potito", "biberón", "chupete", "toallitas bebé", "pañal",
      "pañales", "leche de crecimiento", "leche de continuación",
      "alimento infantil"], "Bebé"),
    (["alimento gato", "alimento perro", "comida para gato",
      "comida para perro", "snack para perro", "snack para gato",
      "juguete perro"], "Mascotas"),
    (["barrita de proteína", "colágeno", "vitaminas",
      "complemento alimenticio", "suplemento"], "Deporte y suplementos"),
    (["bebida de avena", "bebida de soja", "bebida de almendra",
      "bebida láctea", "leche fermentada"], "Bebidas / Leches vegetales y fermentadas"),
    (["óptica", "gafas", "lentillas", "líquido lentillas"], "Salud y óptica"),
    (["smartphone", "móvil", "teléfono", "auriculares", "cargador",
      "smartwatch", "reloj inteligente", "bombilla", "pilas"], "Electrónica"),
    (["juguete", "peluche", "lego", "cuaderno", "libro", "poster",
      "carpeta", "pintura", "rotulador", "folio", "pegamento"], "Ocio y papelería"),
    (["maleta", "mochila", "neceser", "almohada", "cojín", "colchón",
      "muebles jardín", "tumbona", "sartén", "cafetera", "taza",
      "microondas", "lavadora", "frigorífico", "televisión"], "Hogar"),
    (["edulcorante", "azúcar"], "Alimentación / Azúcar y edulcorantes"),
    (["champú", "acondicionador", "mascarilla capilar", "laca",
      "gel fijador", "espuma cabello", "tinte", "coloración",
      "cepillos de pelo", "cepillo de pelo"], "Higiene / Cuidado del cabello"),
    (["dentífrico", "cepillo dental", "enjuague bucal", "colutorio",
      "hilo dental"], "Higiene / Cuidado bucal"),
    (["jabón de manos", "gel de ducha", "gel de baño", "esponja",
      "bastoncillos", "desodorante", "colonia", "perfume",
      "eau de parfum", "fragancia", "body milk", "loción corporal",
      "crema corporal", "leche corporal", "aceite corporal"], "Higiene / Cuidado corporal"),
    (["crema facial", "sérum facial", "contorno de ojos", "limpiador facial",
      "agua micelar", "crema hidratante", "crema antiarrugas",
      "mascarilla facial", "protector solar", "crema solar",
      "after sun", "fluido solar"], "Higiene / Cuidado facial"),
    (["maquillaje", "base de maquillaje", "corrector", "polvos compactos",
      "colorete", "iluminador", "sombra de ojos", "lápiz de ojos",
      "lápiz de cejas", "eyeliner", "delineador", "máscara de pestañas",
      "barra de labios", "labial", "brillo de labios", "perfilador labios",
      "laca de uñas", "esmalte de uñas", "quitaesmalte"], "Higiene / Maquillaje"),
    (["maquinilla de afeitar", "cuchilla", "gel de afeitar",
      "espuma de afeitar", "after shave", "depilatorio"], "Higiene / Afeitado y depilación"),
    (["detergente", "suavizante", "lejía", "lavavajillas",
      "limpiador multiusos", "limpiador wc", "fregasuelos",
      "limpiador desinfectante", "quitamanchas", "limpiahogar",
      "limpiador antical", "desinfectante", "antipolillas",
      "insecticida", "ambientador"], "Limpieza del hogar"),
    (["papel higiénico", "papel de cocina", "papel cocina",
      "servilletas", "pañuelos de papel", "bolsa de basura",
      "bolsa basura", "film transparente", "papel aluminio",
      "bolsa de congelación"], "Limpieza / Papel y bolsas"),
    (["fregona", "bayeta", "estropajo", "guantes de limpieza",
      "esponja", "colgador wc"], "Limpieza / Utensilios"),
    (["compresa", "protegeslip", "tampones", "protectores diarios",
      "preservativos"], "Higiene / Protección femenina e íntima"),
    (["paté", "hummus", "guacamole"], "Alimentación / Patés y cremas para untar"),
    (["gelatina", "pudin"], "Alimentación / Postres"),
    (["palmera", "berlina", "bombón", "bombones"], "Dulces y snacks"),

    # Common uncategorized patterns from _Otros
    (["frutos secos", "almendra", "nueces", "avellanas", "cacahuete",
      "pipas de girasol"], "Frutos secos y snacks saludables"),
    (["masa de hojaldre", "masa quebrada", "masa de empanada",
      "pasta brisa", "láminas de hojaldre"], "Alimentación / Masas"),
    (["caldo de carne", "caldo de verduras", "caldo de pollo",
      "caldo"], "Alimentación / Caldos y sopas"),
    (["kombucha"], "Bebidas / Refrescos y energéticas"),
    (["sidra"], "Bebidas alcohólicas / Cerveza"),
    (["cocktail", "cóctel"], "Bebidas alcohólicas / Licores"),
    (["mejillones en escabeche", "berberechos", "almejas en conserva",
      "navajas"], "Conservas y encurtidos"),
    (["maíz dulce", "maiz dulce", "maíz cocido"], "Conservas y encurtidos"),
    (["paleta ibérica", "lomo ibérico", "jamón ibérico"], "Carnes y embutidos"),
    (["ensaladilla", "ensalada de pasta", "ensalada de arroz"], "Platos preparados"),
    (["croquetas"], "Platos preparados"),

    (["crema de manos", "crema corporal", "crema hidratante",
      "crema depilatoria", "crema facial", "crema solar",
      "crema antiarrugas", "crema reafirmante",
      "crema contorno", "crema nutritiva",
      "crema de noche", "crema de día",
      "crema reparadora", "crema calmante",
      "crema para manos"], "Higiene / Cuidado corporal"),
    (["xampú", "xampu"], "Higiene / Cuidado del cabello"),
    (["gel de bany", "gel de baño", "gel de ducha"], "Higiene / Cuidado corporal"),
    (["discos desmaquillantes", "algodón desmaquillante",
      "toallitas desmaquillantes"], "Higiene / Maquillaje"),
    (["perfilador ojos", "perfilador de ojos", "perfilador labios",
      "perfilador de labios", "delineador"], "Higiene / Maquillaje"),
    (["cepillo de dientes", "cepillo interdental"], "Higiene / Cuidado bucal"),
    (["póster", "poster", "llibreta", "cuaderno"], "Ocio y papelería"),
    (["batería coche", "bateria coche", "desatascador",
      "plantillas calzado", "ambientador coche"], "Hogar"),
    (["barrita proteica", "barrita de proteína"], "Deporte y suplementos"),
    (["maquinilla de afeitar", "cuchilla de afeitar"], "Higiene / Afeitado y depilación"),
    (["biberón", "chupete", "toallitas bebé"], "Bebé"),
]

def build_tree(groups):
    """Build a hierarchical tree from flat group list and CATEGORIES rules."""
    tree = {}
    for name, cnt in groups:
        matched = False
        for keywords, path in CATEGORIES:
            for kw in keywords:
                if kw in name.lower():
                    parts = path.split(" / ")
                    node = tree
                    for p in parts:
                        if p not in node:
                            node[p] = {"_groups": []}
                        node = node[p]
                    node["_groups"].append({"name": name, "count": cnt})
                    matched = True
                    break
            if matched:
                break
        if not matched:
            if "_Otros" not in tree:
                tree["_Otros"] = {"_groups": []}
            tree["_Otros"]["_groups"].append({"name": name, "count": cnt})

    return _tree_to_output(tree, "")

def _tree_to_output(node, path_prefix):
    result = []
    for key in sorted(node.keys()):
        if key == "_groups":
            continue
        child = node[key]
        groups = child.get("_groups", [])
        subgroups = _tree_to_output(child, f"{path_prefix}/{key}" if path_prefix else key)
        total = sum(g["count"] for g in groups)
        for s in subgroups:
            total += s.get("total", 0) + sum(gg["count"] for gg in s.get("groups", []))
        entry = {
            "name": key,
            "total": total,
            "count": len(groups),
        }
        if groups:
            entry["groups"] = sorted([
                {**g, "path": f"{path_prefix}/{key}" if path_prefix else key}
                for g in groups
            ], key=lambda x: -x["count"])
        if subgroups:
            entry["children"] = subgroups
        result.append(entry)
    return sorted(result, key=lambda x: -x["total"])

def get_group_tree():
    conn = psycopg2.connect(DB)
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("""
            SELECT group_name, COUNT(*) as cnt
            FROM product_matchings
            GROUP BY group_name
            ORDER BY cnt DESC
        """)
        groups = [(r["group_name"], r["cnt"]) for r in cur.fetchall()]
        return build_tree(groups)
    finally:
        conn.close()
