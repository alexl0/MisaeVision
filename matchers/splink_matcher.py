"""Splink-based product matcher.

Uses probabilistic record linkage (Fellegi-Sunter model) to find equivalent
products across supermarkets. Unsupervised — no training data needed.
"""
import uuid
import pandas as pd
import splink.comparison_library as cl
from splink import Linker, SettingsCreator, block_on, DuckDBAPI

from .normalize import make_match_text
from .data import load_products, write_matchings

METHOD = "splink"


def prepare_df(products: list[dict]) -> pd.DataFrame:
    rows = []
    for p in products:
        match_name = make_match_text(p["name"], p["brand"], p.get("category_name"))
        first_word = match_name.split()[0] if match_name else ""

        unit_price = p.get("unit_price")
        if unit_price is not None and unit_price != 0:
            try:
                unit_price = float(unit_price)
            except (TypeError, ValueError):
                unit_price = None

        rows.append({
            "unique_id": p["id"],
            "name": match_name,
            "name_raw": p["name"],
            "brand": (p["brand"] or "").lower().strip(),
            "category_name": (p.get("category_name") or "").lower().strip(),
            "supermarket": (p["supermarket"] or "").lower().strip(),
            "unit": (p.get("unit") or "").lower().strip(),
            "unit_price": unit_price,
            "first_word": first_word,
        })
    df = pd.DataFrame(rows)
    print(f"  Loaded {len(df)} products, {df['supermarket'].nunique()} supermarkets")
    return df


def run_matcher(products: list[dict]) -> dict[str, list[tuple[str, float]]]:
    df = prepare_df(products)

    settings = SettingsCreator(
        link_type="dedupe_only",
        comparisons=[
            cl.JaroWinklerAtThresholds("name", [0.95, 0.88, 0.75])
            .configure(term_frequency_adjustments=True),
            cl.JaroWinklerAtThresholds("brand", [0.95, 0.8])
            .configure(term_frequency_adjustments=True),
            cl.JaroWinklerAtThresholds("category_name", [0.9, 0.7])
            .configure(term_frequency_adjustments=True),
            cl.ExactMatch("unit"),
        ],
        blocking_rules_to_generate_predictions=[
            block_on("brand"),
            block_on("first_word"),
            block_on("supermarket", "category_name"),
        ],
        retain_intermediate_calculation_columns=False,
        retain_matching_columns=False,
        max_iterations=30,
        em_convergence=0.001,
    )

    linker = Linker(
        df,
        settings,
        db_api=DuckDBAPI(),
        input_table_aliases=["products"],
    )

    print("  Estimating parameters...")
    linker.training.estimate_probability_two_random_records_match(
        [block_on("first_word")], recall=0.7
    )
    linker.training.estimate_u_using_random_sampling(max_pairs=1e6)
    linker.training.estimate_parameters_using_expectation_maximisation(
        block_on("brand")
    )
    linker.training.estimate_parameters_using_expectation_maximisation(
        block_on("first_word")
    )

    print("  Predicting matches...")
    pairs = linker.inference.predict(threshold_match_probability=0.5)

    print(f"  Clustering at threshold 0.5...")
    clusters = linker.clustering.cluster_pairwise_predictions_at_threshold(
        pairs, threshold_match_probability=0.5
    )

    cluster_df = clusters.as_pandas_dataframe()
    if len(cluster_df) == 0:
        print("  WARNING: no clusters found! Trying lower threshold...")
        pairs2 = linker.inference.predict(threshold_match_probability=0.3)
        clusters2 = linker.clustering.cluster_pairwise_predictions_at_threshold(
            pairs2, threshold_match_probability=0.3
        )
        cluster_df = clusters2.as_pandas_dataframe()

    print(f"  Got {len(cluster_df)} clustered records")

    groups: dict[str, list[tuple[str, float]]] = {}
    for _, row in cluster_df.iterrows():
        gid = row.get("cluster_id") or str(uuid.uuid4())
        pid = row.get("unique_id") or row.get("id")
        prob = float(row.get("match_probability", 0.5))
        if gid not in groups:
            groups[str(gid)] = []
        groups[str(gid)].append((str(pid), prob))

    unmatched = set(p["id"] for p in products)
    for g in groups.values():
        for pid, _ in g:
            unmatched.discard(pid)

    if unmatched:
        print(f"  {len(unmatched)} products unmatched (no cluster)")
        for pid in unmatched:
            gid = str(uuid.uuid4())
            groups[gid] = [(pid, 0.0)]

    return groups


def run():
    print(f"\n=== Splink Matcher ({METHOD}) ===")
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
