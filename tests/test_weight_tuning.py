#!/usr/bin/env python3
"""
Weight tuning: test coupling_weight and IDF combinations.

Usage:
    python tests/test_weight_tuning.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from byggsok.hypergraph_query import HypergraphQuery

from test_methodology_comparison import COMPARISON_CASES
from test_broad_benchmark import CROSS_PARAGRAPH_CASES, evaluate_method

ALL_CASES = COMPARISON_CASES + CROSS_PARAGRAPH_CASES


def run_config(hg: HypergraphQuery, coupling_weight: int, use_idf: bool) -> dict:
    """Run all cases with given config, return aggregate metrics."""
    recall_sum = 0.0
    prec_sum = 0.0
    rank_sum = 0
    rank_count = 0
    case_count = 0
    per_case = []

    for i, case in enumerate(ALL_CASES):
        gold_ids = set(case["gold_docs"])
        existing_gold = set()
        for gid in gold_ids:
            if hg.node(gid) or hg.node(gid.replace("-", "_")):
                existing_gold.add(gid)
        gold_ids = existing_gold
        if not gold_ids:
            continue

        case_count += 1
        results = hg.resolve_question_broad(
            case["sections"],
            case["themes"] or None,
            keywords=case["keywords"],
            limit=15,
            top_n_full_content=0,
            coupling_weight=coupling_weight,
            use_idf=use_idf,
        )
        ev = evaluate_method(results, gold_ids)
        recall_sum += ev["recall"]
        prec_sum += ev["precision_5"]
        if ev["best_rank"]:
            rank_sum += ev["best_rank"]
            rank_count += 1

        per_case.append({
            "case": i,
            "desc": case["description"][:40],
            "recall": ev["recall"],
            "p5": ev["precision_5"],
            "rank": ev["best_rank"],
            "missed": ev["missed"],
        })

    n = case_count
    return {
        "coupling": coupling_weight,
        "idf": use_idf,
        "recall": recall_sum / n if n else 0,
        "p5": prec_sum / n if n else 0,
        "rank": rank_sum / rank_count if rank_count else float("inf"),
        "cases": n,
        "per_case": per_case,
    }


def main():
    hg = HypergraphQuery()

    # Grid: coupling × IDF
    configs = [
        (0, False),   # baseline (no changes)
        (0, True),    # IDF only
        (2, False),   # coupling=2 only
        (2, True),    # coupling=2 + IDF
        (4, False),   # coupling=4 only
        (4, True),    # coupling=4 + IDF
        (6, False),   # coupling=6 only
        (6, True),    # coupling=6 + IDF
    ]

    print(f"\n{'=' * 70}")
    print(f"  WEIGHT TUNING: {len(configs)} configs × {len(ALL_CASES)} cases")
    print(f"{'=' * 70}")
    print(f"\n  {'Config':<20} {'Recall':>8} {'P@5':>6} {'Rank':>6} {'ms':>6}")
    print(f"  {'-' * 50}")

    best = None
    all_results = []

    for cw, idf in configs:
        label = f"c={cw},idf={'Y' if idf else 'N'}"
        t0 = time.time()
        result = run_config(hg, coupling_weight=cw, use_idf=idf)
        elapsed_ms = (time.time() - t0) * 1000
        all_results.append(result)

        rank_str = f"{result['rank']:.1f}" if result["rank"] < float("inf") else "-"
        print(f"  {label:<20} {result['recall']:>7.0%} {result['p5']:>6.0%} "
              f"{rank_str:>6} {elapsed_ms:>5.0f}")

        if best is None or (
            result["recall"] > best["recall"]
            or (result["recall"] == best["recall"] and result["p5"] > best["p5"])
            or (result["recall"] == best["recall"] and result["p5"] == best["p5"]
                and result["rank"] < best["rank"])
        ):
            best = result

    print(f"\n  BEST: coupling={best['coupling']}, idf={best['idf']}, "
          f"recall={best['recall']:.0%}, P@5={best['p5']:.0%}, rank={best['rank']:.1f}")

    # Show per-case detail for best and second-best
    for result in [best]:
        label = f"c={result['coupling']},idf={'Y' if result['idf'] else 'N'}"
        print(f"\n  Per-case detail ({label}):")
        print(f"  {'Case':>4} {'Recall':>7} {'P@5':>5} {'Rank':>5}  Description")
        print(f"  {'-' * 65}")
        for pc in result["per_case"]:
            rank_str = str(pc["rank"]) if pc["rank"] else "-"
            print(f"  {pc['case']:>4} {pc['recall']:>6.0%} {pc['p5']:>5.0%} "
                  f"{rank_str:>5}  {pc['desc']}")
            if pc["missed"]:
                for m in pc["missed"]:
                    print(f"         MANGLER: {m}")

    print(f"\n{'=' * 70}\n")


if __name__ == "__main__":
    main()
