"""Custom product matcher inspired by Zarenk/product-matcher.

Layered approach for groceries:
1. Blocking (brand + first_word + category)
2. Title normalization + fuzzy matching (token_set_ratio)
3. Weighted composite scoring (brand, title, category, unit)
4. Hierarchical clustering → groups
"""
import uuid
import logging
from collections import defaultdict
import re
from rapidfuzz import fuzz
from .normalize import normalize_name, extract_core_type, extract_variety_type
from .data import load_products, write_matchings

METHOD = "product_matcher"

# Match weight configuration (inspired by product-matcher's approach)
WEIGHTS = {
    "brand": 0.30,
    "title": 0.35,
    "category": 0.15,
    "unit": 0.10,
    "price": 0.10,
}

AUTO_MATCH = 0.80
REVIEW_THRESHOLD = 0.55

# Category domains that should never match
CATEGORY_EXCLUSIONS = [
    ("lacteos", "solares"), ("lacteos", "proteccion solar"),
    ("leche", "solares"), ("leche", "proteccion"),
    ("bebida", "solares"),
]


def compute_title_similarity(a: str, b: str) -> float:
    """Strict name similarity.
    
    Uses token_sort_ratio (order matters slightly) rather than token_set_ratio
    which was too lenient with extra tokens.
    """
    return fuzz.token_sort_ratio(a, b) / 100.0


def compute_brand_score(brand_a: str, brand_b: str) -> float:
    if not brand_a or not brand_b:
        return 0.3
    a, b = brand_a.lower().strip(), brand_b.lower().strip()
    if a == b:
        return 1.0
    return fuzz.token_sort_ratio(a, b) / 100.0 * 0.8


def compute_category_score(cat_a: str, cat_b: str) -> float:
    if not cat_a or not cat_b:
        return 0.3
    a, b = cat_a.lower().strip(), cat_b.lower().strip()
    if a == b:
        return 1.0
    overlap = fuzz.token_set_ratio(a, b) / 100.0
    return overlap * 0.6


def _categories_conflict(cat_a: str, cat_b: str) -> bool:
    """Check if categories suggest totally different products."""
    if not cat_a or not cat_b:
        return False
    ca, cb = cat_a.lower(), cat_b.lower()
    for excl_a, excl_b in CATEGORY_EXCLUSIONS:
        if (excl_a in ca and excl_b in cb) or (excl_a in cb and excl_b in ca):
            return True
    return False


def compute_unit_score(unit_a: str, unit_b: str) -> float:
    if not unit_a or not unit_b:
        return 0.3
    return 1.0 if unit_a == unit_b else 0.0


def compute_price_score(price_a: float | None, price_b: float | None) -> float:
    if price_a is None or price_b is None or price_a == 0 or price_b == 0:
        return 0.5
    ratio = max(price_a, price_b) / min(price_a, price_b)
    if ratio <= 1.1:
        return 1.0
    if ratio <= 1.3:
        return 0.8
    if ratio <= 1.5:
        return 0.5
    if ratio <= 2.0:
        return 0.2
    return 0.0


def compute_composite_score(
    p1: dict,
    p2: dict,
    weights: dict[str, float] | None = None,
) -> float:
    w = weights or WEIGHTS

    title_sim = compute_title_similarity(
        p1.get("_match_name", ""),
        p2.get("_match_name", ""),
    )

    # Hard reject: categories conflict (milk vs sunscreen)
    if _categories_conflict(
        p1.get("category_name", ""),
        p2.get("category_name", ""),
    ):
        return title_sim * 0.15  # Let very similar names still show, heavily penalized

        # Penalty: different core types or varieties should not match
    core_a = p1.get("_core_type", "")
    core_b = p2.get("_core_type", "")
    variety_a = p1.get("_varieties", "")
    variety_b = p2.get("_varieties", "")

    core_bonus = 0.0
    if core_a and core_b:
        if core_a == core_b:
            core_bonus = 0.10
            # Penalize if same core but different varieties (entera ≠ desnatada)
            if variety_a and variety_b:
                var_set_a = set(variety_a.split())
                var_set_b = set(variety_b.split())
                overlap = len(var_set_a & var_set_b) / max(len(var_set_a | var_set_b), 1)
                if overlap < 0.5:
                    return max(0.2, title_sim * 0.3)  # Heavy penalty
            elif variety_a or variety_b:
                return max(0.35, title_sim * 0.55)
        else:
            return max(0.1, title_sim * 0.2)  # Different core type → poor match

    scores = {
        "brand": compute_brand_score(p1.get("brand", ""), p2.get("brand", "")),
        "title": title_sim,
        "category": compute_category_score(
            p1.get("category_name", ""),
            p2.get("category_name", ""),
        ),
        "unit": compute_unit_score(
            p1.get("unit", ""),
            p2.get("unit", ""),
        ),
        "price": compute_price_score(
            p1.get("unit_price"), p2.get("unit_price"),
        ),
    }
    total = sum(w[k] * scores[k] for k in w)
    return total


def _cat_is_subset(cat: str, of: str) -> bool:
    if not cat or not of:
        return False
    cat_parts = set(cat.lower().replace("/", " ").split())
    of_parts = set(of.lower().replace("/", " ").split())
    return bool(cat_parts & of_parts)


def build_indices(
    products: list[dict],
) -> tuple[dict, dict, dict, dict]:
    """Build lookup indices for fast blocking."""
    by_brand_core: dict[str, list[dict]] = {}
    by_core: dict[str, list[dict]] = {}
    by_category: dict[str, list[dict]] = {}
    by_variety: dict[str, list[dict]] = {}

    for p in products:
        brand = (p.get("brand") or "").lower().strip()
        core = p.get("_core_type", "")
        cat = p.get("_category_lower", "")
        var = p.get("_varieties", "")

        if brand and core:
            key = f"{brand}::{core}"
            by_brand_core.setdefault(key, []).append(p)
        if core:
            by_core.setdefault(core, []).append(p)
        if cat:
            by_category.setdefault(cat, []).append(p)
        if var:
            by_variety.setdefault(var, []).append(p)

    return by_brand_core, by_core, by_category, by_variety


def find_candidates(
    product: dict,
    indices: tuple[dict, dict, dict, dict],
    max_candidates: int = 50,
) -> list[dict]:
    """Fast blocking using pre-built indices."""
    by_brand_core, by_core, by_category, by_variety = indices
    brand = (product.get("brand") or "").lower().strip()
    core = product.get("_core_type", "")
    category = product.get("_category_lower", "")
    variety = product.get("_varieties", "")
    supermarket = product.get("_supermarket", "")
    pid = product["id"]

    candidates = []
    seen_ids = {pid}

    def add_candidates(candidate_list: list[dict], limit: int):
        for p in candidate_list:
            if p["id"] not in seen_ids:
                candidates.append(p)
                seen_ids.add(p["id"])
                if len(candidates) >= limit:
                    return True
        return False

    # Level 1: same brand + same core type
    if brand and core:
        key = f"{brand}::{core}"
        lst = by_brand_core.get(key, [])
        add_candidates(lst, max_candidates)
        if len(candidates) >= max_candidates:
            return candidates

    # Level 2: same core_type + different supermarket
    if core and len(candidates) < max_candidates:
        lst = [p for p in by_core.get(core, [])
               if p.get("_supermarket", "") != supermarket and p["id"] not in seen_ids]
        if add_candidates(lst, max_candidates):
            return candidates

    # Level 3: same category
    if category and len(candidates) < max_candidates:
        lst = by_category.get(category, [])
        if add_candidates(lst, max_candidates):
            return candidates

    # Level 4: same variety
    if variety and len(candidates) < max_candidates:
        lst = by_variety.get(variety, [])
        add_candidates(lst, max_candidates)

    return candidates


def prepare_products(products: list[dict]) -> list[dict]:
    for p in products:
        p["_match_name"] = normalize_name(
            f"{p.get('brand', '')} {p.get('name', '')} {p.get('category_name', '')}"
        )
        core = extract_core_type(p.get("name", "")) or ""
        varieties = extract_variety_type(p.get("name", ""))
        p["_core_type"] = core
        p["_varieties"] = " ".join(v for v in varieties if v != core) if len(varieties) > 1 else ""
        p["_category_lower"] = (p.get("category_name") or "").lower().strip()
        p["_supermarket"] = (p.get("supermarket") or "").lower().strip()
    return products


def run_matcher(products: list[dict]) -> dict[str, list[tuple[str, float]]]:
    products = prepare_products(products)
    print(f"  Prepared {len(products)} products")

    # Build indices for fast blocking
    indices = build_indices(products)
    print(f"  Built indices: brand+core={len(indices[0])}, core={len(indices[1])}, cat={len(indices[2])}, var={len(indices[3])}")

    # Build similarity graph: {product_id: [(candidate_id, score), ...]}
    graph: dict[str, list[tuple[str, float]]] = {}

    total = len(products)
    for i, p in enumerate(products):
        if i % 5000 == 0:
            print(f"    Processing {i}/{total}...")
        candidates = find_candidates(p, indices)
        scores = []
        for c in candidates:
            score = compute_composite_score(p, c)
            if score >= REVIEW_THRESHOLD:
                scores.append((c["id"], score))
        scores.sort(key=lambda x: -x[1])
        graph[p["id"]] = scores

    # Hierarchical clustering: products with high mutual similarity
    groups: dict[str, list[tuple[str, float]]] = {}
    assigned: set[str] = set()

    for p in products:
        if p["id"] in assigned:
            continue
        pid = p["id"]
        edges = graph.get(pid, [])
        if not edges or edges[0][1] < AUTO_MATCH:
            gid = str(uuid.uuid4())
            groups[gid] = [(pid, 0.0)]
            assigned.add(pid)
            continue

        # Form a group from all connected products above threshold
        gid = str(uuid.uuid4())
        group_members = {pid: 0.5}
        assigned.add(pid)

        for cid, score in edges:
            if score >= AUTO_MATCH and cid not in assigned:
                group_members[cid] = score
                assigned.add(cid)
            # Also add 2nd-degree connections (cautiously)
            for cid2, score2 in graph.get(cid, []):
                if score2 >= AUTO_MATCH and cid2 not in assigned and cid2 != pid:
                    group_members[cid2] = score2 * 0.7
                    assigned.add(cid2)

        groups[gid] = [(mid, group_members[mid]) for mid in group_members]

    # Remaining unassigned as singletons
    for p in products:
        if p["id"] not in assigned:
            gid = str(uuid.uuid4())
            groups[gid] = [(p["id"], 0.0)]
            assigned.add(p["id"])

    return groups


def run():
    print(f"\n=== Product Matcher ({METHOD}) ===")
    products = load_products()
    groups = run_matcher(products)

    write_matchings(METHOD, groups)

    matched = sum(1 for g in groups.values() for _ in g if any(c > 0 for _, c in g))
    solo = sum(1 for g in groups.values() if len(g) == 1)
    multi = sum(1 for g in groups.values() if len(g) > 1)
    print(f"  Total: {len(groups)} groups | {matched} matched | {solo} singletons | {multi} multi-product groups")
    return groups


if __name__ == "__main__":
    run()
