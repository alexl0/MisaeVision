"""Product name normalization for grocery matching"""
import re
from unidecode import unidecode

STOP_WORDS = {
    "producto", "producto alcampo", "producto economico",
    "pack", "paquete", "bolsa", "botella", "brik", "lata", "tarro",
    "oferta", "oh", "nuevo", "ecologico", "bio", "eco",
    "categoria", "primera", "extra", "seleccion", "seleqtia",
    "calentar", "listo", "facil", "sirve",
    "de", "con", "sin", "para", "por", "del", "sus", "las", "los",
}

UNIT_MAP = {
    "kg": "kg", "kilo": "kg", "kilos": "kg", "kilogramo": "kg",
    "g": "g", "gramo": "g", "gramos": "g", "gr": "g", "grs": "g", "grs.": "g",
    "l": "l", "litro": "l", "litros": "l", "ml": "ml",
    "ud": "ud", "uds": "ud", "unidad": "ud", "unidades": "ud",
}

QTY_RE = re.compile(r"""
    (\d+[\.,]?\d*)\s*
    (kg|kilo|kilos|kilogramo|g|gramo|gramos|gr|grs\.?|l|litro|litros|ml|
     ud|uds|unidad|unidades|pack\s*\d+|unidad\s*\d+)
""", re.IGNORECASE | re.VERBOSE)

SIZE_PACK_RE = re.compile(r"pack\s*(?:de\s*)?(\d+)\s*(?:uds?\.?|unidades?)?", re.IGNORECASE)


def normalize_name(name: str) -> str:
    """Clean and normalize a product name for matching."""
    name = unidecode(name)
    name = name.lower().strip()
    name = re.sub(r"[^\w\s]", " ", name)
    name = re.sub(r"\s+", " ", name)
    tokens = name.split()
    tokens = [t for t in tokens if t not in STOP_WORDS and len(t) > 1]
    return " ".join(tokens)


SKIP_FIRST_WORDS = {
    "producto", "pack", "lote", "caja", "bolsa", "kit",
}

def extract_core_type(name: str) -> str | None:
    """Extract the core product type from name, skipping brand/noise words.

    'SOS Arroz redondo 1 kg' → 'arroz'
    'LECHE ENTERA 1 LITRO' → 'leche'
    'PRODUCTO ALCAMPO Arroz integral' → 'arroz'
    """
    name_clean = normalize_name(name)
    tokens = name_clean.split()
    if not tokens:
        return None
    for t in tokens:
        if t not in SKIP_FIRST_WORDS:
            return t
    return tokens[0]


def extract_variety_type(name: str) -> list[str]:
    """Extract the product type keywords from a name.

    Returns [core_type, *varieties]
    'Arroz redondo Hacendado 1kg' → ['arroz', 'redondo']
    'Leche entera desnatada 1l' → ['leche', 'entera']
    """
    from unidecode import unidecode as _unidecode
    raw = _unidecode(name.lower())
    raw = re.sub(r"[^\w\s]", " ", raw)
    tokens = raw.split()

    # Remove trailing/leading noise and quantity tokens
    quantity_words = {"kg", "kilo", "kilos", "g", "gramo", "gramos", "gr", "grs",
                      "l", "litro", "litros", "ml", "pack", "bolsa", "caja"}
    meaningful = [t for t in tokens
                  if t not in quantity_words and t not in STOP_WORDS and len(t) > 1]

    return meaningful[:3] if meaningful else []


def extract_quantity(name: str) -> tuple[float | None, str | None]:
    """Extract quantity and unit from product name."""
    m = QTY_RE.search(name)
    if m:
        val_str = m.group(1).replace(",", ".")
        try:
            val = float(val_str)
        except ValueError:
            val = None
        unit_raw = m.group(2).lower().rstrip(".")
        unit = UNIT_MAP.get(unit_raw, unit_raw)
        return val, unit
    return None, None


def extract_pack_count(name: str) -> int | None:
    """Extract pack count (pack de 2, pack 4 uds, etc.)."""
    m = SIZE_PACK_RE.search(name.lower())
    if m:
        return int(m.group(1))
    return None


def make_match_text(name: str, brand: str | None, category: str | None = None) -> str:
    """Build normalized matching text from product fields."""
    parts = []
    if brand:
        parts.append(brand.lower().strip())
    normalized = normalize_name(name)
    if normalized:
        parts.append(normalized)
    if category:
        cat_norm = normalize_name(category)
        if cat_norm:
            parts.append(cat_norm)
    return " ".join(parts)
