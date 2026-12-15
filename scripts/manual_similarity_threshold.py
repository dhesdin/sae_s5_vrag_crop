"""Measure the similarity scores of valid and invalid queries, to know whether a threshold could reject a meaningless query.

Sends every query of scripts/similarity_queries.json to the running API (POST /requests/, the same path as the interface),
then prints the statistics per category and a threshold table. The index must be complete (all images indexed), and the
backend started without threshold (VCROP_MIN_SIMILARITY=-1), otherwise the meaningless queries return no score to measure.

    VCROP_MIN_SIMILARITY=-1 docker compose up -d                 # backend without threshold
    python scripts/manual_similarity_threshold.py                # API on localhost:8000
    python scripts/manual_similarity_threshold.py --out raw.json # also save the raw results
"""

import argparse
import json
import statistics
from pathlib import Path

import httpx

QUERIES_PATH = Path(__file__).with_name("similarity_queries.json")
API_URL = "http://localhost:8000/requests/"
K = 5  # same k as the interface


def search(client: httpx.Client, query: str) -> list[dict]:
    """Results of the API for one query: [{rank, image, distance, similarity, matched}]."""
    response = client.post(API_URL, json={"query": query, "k": K})
    response.raise_for_status()
    return response.json()


def measure(client: httpx.Client, query: str, expected: list[str] | None) -> dict:
    """Best score, 5th score and gap of one query; for a valid query, whether an expected image is ranked 1 or in the top k."""
    results = search(client, query)
    if not results:
        raise SystemExit(f"no result for {query!r}: the backend applies a threshold, restart it with VCROP_MIN_SIMILARITY=-1 to measure")
    scores = [r["similarity"] for r in results]
    images = [r["image"] for r in results]
    row = {
        "query": query,
        "best": max(scores),
        "last": min(scores),
        "gap": max(scores) - min(scores),
        "top1_image": images[0],
        "top1_matched": results[0]["matched"],
    }
    if expected is not None:
        row["hit1"] = images[0] in expected
        row["hitk"] = any(image in expected for image in images)
    return row


def describe(values: list[float]) -> str:
    """min / Q1 / median / mean / Q3 / max on one line."""
    q1, median, q3 = statistics.quantiles(values, n=4, method="inclusive")
    return f"{min(values):.3f} | {q1:.3f} | {median:.3f} | {statistics.mean(values):.3f} | {q3:.3f} | {max(values):.3f}"


def print_stats(title: str, rows_by_category: dict[str, list[dict]], key: str) -> None:
    print(f"\n### {title}\n")
    print("| Catégorie | n | min | Q1 | médiane | moyenne | Q3 | max |")
    print("|---|---|---|---|---|---|---|---|")
    for category, rows in rows_by_category.items():
        print(f"| {category} | {len(rows)} | {describe([r[key] for r in rows])} |")


def print_percentiles(title: str, rows_by_category: dict[str, list[dict]], key: str) -> None:
    """P5 / P10 / P50 / P90 / P95: the low ones matter for the valid queries, the high ones for the invalid queries."""
    print(f"\n### Percentiles : {title}\n")
    print("| Catégorie | n | P5 | P10 | P50 | P90 | P95 |")
    print("|---|---|---|---|---|---|---|")
    for category, rows in rows_by_category.items():
        p = statistics.quantiles([r[key] for r in rows], n=100, method="inclusive")
        print(f"| {category} | {len(rows)} | {p[4]:.3f} | {p[9]:.3f} | {p[49]:.3f} | {p[89]:.3f} | {p[94]:.3f} |")


def print_thresholds(valid: list[dict], invalid: list[dict], key: str, thresholds: list[float]) -> None:
    """For each threshold: share of valid queries kept (score >= t) and of invalid queries rejected (score < t)."""
    print(f"\n### Seuil sur `{key}`\n")
    print("| Seuil | valides gardées | non valides rejetées | J (Youden) |")
    print("|---|---|---|---|")
    best = None
    for t in thresholds:
        kept = sum(r[key] >= t for r in valid) / len(valid)
        rejected = sum(r[key] < t for r in invalid) / len(invalid)
        youden = kept + rejected - 1  # 1 = perfect separation, 0 = no better than chance
        if best is None or youden > best[1]:
            best = (t, youden, kept, rejected)
        print(f"| {t:.2f} | {kept:.0%} | {rejected:.0%} | {youden:.2f} |")
    t, youden, kept, rejected = best
    print(f"\nMeilleure séparation : seuil {t:.2f}, {kept:.0%} des valides gardées, {rejected:.0%} des non valides rejetées (J = {youden:.2f})")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, help="file where the raw results are written (JSON)")
    args = parser.parse_args()

    queries = json.loads(QUERIES_PATH.read_text(encoding="utf-8"))
    with httpx.Client(timeout=30) as client:
        valid = {cat: [measure(client, q, expected) for q, expected in items] for cat, items in queries["valid"].items()}
        invalid = {cat: [measure(client, q, None) for q in items] for cat, items in queries["invalid"].items()}

    all_valid = [r for rows in valid.values() for r in rows]
    all_invalid = [r for rows in invalid.values() for r in rows]

    print(f"## {len(all_valid)} requêtes valides, {len(all_invalid)} non valides, k = {K}")
    print_stats("Meilleur score (similarité)", {**valid, **invalid, "TOUTES VALIDES": all_valid, "TOUTES NON VALIDES": all_invalid}, "best")
    print_stats("Écart entre le n° 1 et le n° 5", {"TOUTES VALIDES": all_valid, "TOUTES NON VALIDES": all_invalid}, "gap")
    print_percentiles("meilleur score", {"TOUTES VALIDES": all_valid, "TOUTES NON VALIDES": all_invalid, **invalid}, "best")
    print_percentiles("écart n° 1 / n° 5", {"TOUTES VALIDES": all_valid, "TOUTES NON VALIDES": all_invalid}, "gap")

    print("\n### Requêtes valides : image attendue trouvée\n")
    print("| Catégorie | rang 1 | top 5 |")
    print("|---|---|---|")
    for category, rows in {**valid, "TOUTES": all_valid}.items():
        print(f"| {category} | {sum(r['hit1'] for r in rows)}/{len(rows)} | {sum(r['hitk'] for r in rows)}/{len(rows)} |")

    print_thresholds(all_valid, all_invalid, "best", [round(0.40 + 0.02 * i, 2) for i in range(21)])
    print_thresholds(all_valid, all_invalid, "gap", [round(0.00 + 0.01 * i, 2) for i in range(16)])

    if args.out:
        args.out.write_text(json.dumps({"valid": valid, "invalid": invalid}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nRésultats bruts : {args.out}")


if __name__ == "__main__":
    main()
