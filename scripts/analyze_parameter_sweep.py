#!/usr/bin/env python3
"""Parameter sweep analysis for resolve_question_broad().

Tests how varying key tunable parameters affects recall, P@5, and avg rank
across the full 103-case benchmark.

Usage:
    python scripts/analyze_parameter_sweep.py
    python scripts/analyze_parameter_sweep.py --quick   # subset of 20 cases
"""

import sys
import os
import time
import json
import argparse
from copy import deepcopy

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from byggsok.hypergraph_query import HypergraphQuery

# Import test cases and evaluation from benchmark
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests"))
from test_broad_benchmark import ALL_CASES, evaluate_method


def run_broad_with_params(hg, cases, **overrides):
    """Run Broad method across cases with parameter overrides via monkeypatching.

    Supported overrides:
    - rrf_k: RRF smoothing constant (default 60)
    - eckhoff_court: boost for court_ruling (default 0.013)
    - eckhoff_prep: boost for preparatory_work (default 0.013)
    - eckhoff_circ: boost for circular (default 0.009)
    - gap_threshold: relative gap cutoff threshold (default 0.3)
    - sub_boost_l1: Level-1 sub-node boost factor (default 1.25)
    - sub_demote_l1: Level-1 sub-node demote factor (default 0.80)
    - sub_boost_l2: Level-2 sub-node boost factor (default 1.20)
    - sub_demote_l2: Level-2 sub-node demote factor (default 0.85)
    - overlap_bonus: multi-section overlap bonus per extra section (default 0.15)
    - bm25_rerank_max: max BM25 reranking bonus (default 4)
    - confidence_floor: Eckhoff confidence floor (default 0.75)
    - min_per_section: section-balanced injection minimum (default 3)
    - limit: max results (default 15)
    """
    import byggsok.hypergraph_query as hq_mod
    import byggsok.search as search_mod

    # Save originals
    orig_rrf = search_mod.rrf_fuse
    orig_resolve = hq_mod.HypergraphQuery.resolve_question_broad
    orig_gap = hq_mod.HypergraphQuery._find_gap_cutoff

    # --- Patch rrf_fuse k ---
    if "rrf_k" in overrides:
        new_k = overrides["rrf_k"]
        orig_rrf_fn = search_mod.rrf_fuse.__wrapped__ if hasattr(search_mod.rrf_fuse, '__wrapped__') else search_mod.rrf_fuse

        def patched_rrf(*rank_lists, k=new_k):
            return orig_rrf(*rank_lists, k=new_k)
        search_mod.rrf_fuse = patched_rrf

    # --- Read source for targeted monkeypatching of constants ---
    # Instead of complex AST patching, we patch via a wrapper around resolve_question_broad
    # that temporarily modifies the instance's method behavior.

    results_all = []
    total_recall = 0
    total_prec5 = 0
    total_rank = 0
    rank_count = 0

    limit = overrides.get("limit", 15)

    for case in cases:
        gold_ids = set(case["gold_docs"])
        existing_gold = set()
        for gid in gold_ids:
            if hg.node(gid) or hg.node(gid.replace("-", "_")):
                existing_gold.add(gid)
        gold_ids = existing_gold
        if not gold_ids:
            continue

        # Run with patched parameters
        results = _run_single_broad(hg, case, limit, overrides)
        ev = evaluate_method(results, gold_ids)

        total_recall += ev["recall"]
        total_prec5 += ev["precision_5"]
        if ev["best_rank"]:
            total_rank += ev["best_rank"]
            rank_count += 1
        results_all.append(ev)

    n = len(results_all)
    # Restore
    search_mod.rrf_fuse = orig_rrf

    return {
        "n_cases": n,
        "recall": total_recall / n if n else 0,
        "precision_5": total_prec5 / n if n else 0,
        "avg_rank": total_rank / rank_count if rank_count else float("inf"),
    }


def _run_single_broad(hg, case, limit, overrides):
    """Run a single case with parameter overrides applied via monkeypatching."""
    import byggsok.hypergraph_query as hq_mod
    import byggsok.search as search_mod

    # We need to patch constants inside resolve_question_broad.
    # The cleanest approach: temporarily replace the method with a version
    # that modifies constants on the fly.

    # Capture the original _find_gap_cutoff to patch threshold
    orig_gap = HypergraphQuery._find_gap_cutoff

    if "gap_threshold" in overrides:
        new_threshold = overrides["gap_threshold"]

        @staticmethod
        def patched_gap(results, min_results=5, max_results=20):
            if len(results) <= min_results:
                return len(results)
            scores = [r.get("relevance_score", 0) for r in results]
            best_gap_idx = max_results
            best_gap_ratio = 0.0
            for i in range(min_results, min(len(scores), max_results)):
                prev = scores[i - 1]
                if prev > 0:
                    gap_ratio = (prev - scores[i]) / prev
                    if gap_ratio > best_gap_ratio and gap_ratio > new_threshold:
                        best_gap_ratio = gap_ratio
                        best_gap_idx = i
            return min(best_gap_idx, max_results)

        HypergraphQuery._find_gap_cutoff = patched_gap

    # For Eckhoff boosts, sub-node factors, overlap bonus, BM25 rerank:
    # We need to patch the source code constants. The most reliable way
    # is to use a wrapper that modifies scores post-hoc.
    # But this is tricky because the boosts are applied inside resolve_question_broad.
    #
    # Alternative: we patch the module-level variables by temporarily modifying
    # the source. But that's fragile.
    #
    # Best approach: extract the core scoring into a separate config dict
    # that can be overridden. For this analysis, we'll use a simpler approach:
    # monkeypatch resolve_question_broad itself with modified constants.

    # For now, run with gap_threshold and rrf_k patches (the two parameters
    # we can cleanly patch), and for the rest we need a different approach.

    try:
        results = hg.resolve_question_broad(
            case["sections"],
            case["themes"] or None,
            keywords=case["keywords"],
            limit=limit,
            top_n_full_content=0,
        )
    finally:
        HypergraphQuery._find_gap_cutoff = orig_gap

    return results


def patch_and_run(hg, cases, param_name, value, source_lines_cache):
    """Patch a specific parameter in hypergraph_query.py source and reload."""
    import byggsok.hypergraph_query as hq_mod
    import byggsok.search as search_mod
    import importlib

    hq_path = hq_mod.__file__
    search_path = search_mod.__file__

    # Read original source if not cached
    if "hq" not in source_lines_cache:
        with open(hq_path) as f:
            source_lines_cache["hq"] = f.read()
        with open(search_path) as f:
            source_lines_cache["search"] = f.read()

    orig_hq = source_lines_cache["hq"]
    orig_search = source_lines_cache["search"]

    # Apply patch
    patched_hq = orig_hq
    patched_search = orig_search

    PATCHES = {
        "rrf_k": (search_path, orig_search, "k: int = 60", f"k: int = {value}"),
        "eckhoff_court": (hq_path, orig_hq,
                          '"court_ruling": 0.013,',
                          f'"court_ruling": {value},'),
        "eckhoff_prep": (hq_path, orig_hq,
                         '"preparatory_work": 0.013,',
                         f'"preparatory_work": {value},'),
        "eckhoff_circ": (hq_path, orig_hq,
                         '"circular": 0.009,',
                         f'"circular": {value},'),
        "gap_threshold": (hq_path, orig_hq,
                          "gap_ratio > 0.3:",
                          f"gap_ratio > {value}:"),
        "sub_boost_l1": (hq_path, orig_hq,
                         "fused_scores[dk] *= 1.25",
                         f"fused_scores[dk] *= {value}"),
        "sub_demote_l1": (hq_path, orig_hq,
                          "fused_scores[dk] *= 0.80",
                          f"fused_scores[dk] *= {value}"),
        "sub_boost_l2": (hq_path, orig_hq,
                         "fused_scores[dk] *= 1.20",
                         f"fused_scores[dk] *= {value}"),
        "sub_demote_l2": (hq_path, orig_hq,
                          "fused_scores[dk] *= 0.85",
                          f"fused_scores[dk] *= {value}"),
        "overlap_bonus": (hq_path, orig_hq,
                          "1.0 + 0.15 * (sec_count - 1)",
                          f"1.0 + {value} * (sec_count - 1)"),
        "bm25_rerank_max": (hq_path, orig_hq,
                            "int(4 * bm25_norm)",
                            f"int({value} * bm25_norm)"),
        "confidence_floor": (hq_path, orig_hq,
                             "confidence = 0.75 + min",
                             f"confidence = {value} + min"),
        "min_per_section": (hq_path, orig_hq,
                            "_MIN_PER_SECTION = 3",
                            f"_MIN_PER_SECTION = {value}"),
    }

    if param_name not in PATCHES:
        raise ValueError(f"Unknown parameter: {param_name}")

    target_path, orig_src, old_str, new_str = PATCHES[param_name]

    if old_str not in orig_src:
        raise ValueError(f"Could not find '{old_str}' in source for patching")

    patched_src = orig_src.replace(old_str, new_str, 1)

    # Write patched source
    with open(target_path, "w") as f:
        f.write(patched_src)

    try:
        # Reload modules
        importlib.reload(search_mod)
        importlib.reload(hq_mod)

        # Re-instantiate HypergraphQuery with patched code
        patched_hg = hq_mod.HypergraphQuery()

        # Run benchmark
        total_recall = 0
        total_prec5 = 0
        total_rank = 0
        rank_count = 0
        n = 0

        for case in cases:
            gold_ids = set(case["gold_docs"])
            existing_gold = set()
            for gid in gold_ids:
                if patched_hg.node(gid) or patched_hg.node(gid.replace("-", "_")):
                    existing_gold.add(gid)
            gold_ids = existing_gold
            if not gold_ids:
                continue

            results = patched_hg.resolve_question_broad(
                case["sections"],
                case["themes"] or None,
                keywords=case["keywords"],
                limit=15,
                top_n_full_content=0,
            )
            ev = evaluate_method(results, gold_ids)
            total_recall += ev["recall"]
            total_prec5 += ev["precision_5"]
            if ev["best_rank"]:
                total_rank += ev["best_rank"]
                rank_count += 1
            n += 1

        return {
            "n_cases": n,
            "recall": total_recall / n if n else 0,
            "precision_5": total_prec5 / n if n else 0,
            "avg_rank": total_rank / rank_count if rank_count else float("inf"),
        }
    finally:
        # Restore original source
        with open(target_path, "w") as f:
            if target_path == hq_path:
                f.write(orig_hq)
            else:
                f.write(orig_search)
        # Reload with original
        importlib.reload(search_mod)
        importlib.reload(hq_mod)


def main():
    parser = argparse.ArgumentParser(description="Parameter sweep analysis")
    parser.add_argument("--quick", action="store_true", help="Use 20-case subset")
    parser.add_argument("--param", type=str, help="Test only this parameter")
    args = parser.parse_args()

    if args.quick:
        # Use every 5th case for speed
        cases = ALL_CASES[::5]
        print(f"Quick mode: {len(cases)} cases")
    else:
        cases = ALL_CASES
        print(f"Full mode: {len(cases)} cases")

    # Define parameter sweep ranges
    SWEEPS = {
        "rrf_k": [10, 20, 30, 40, 50, 60, 80, 100, 120],
        "eckhoff_court": [0.0, 0.005, 0.010, 0.013, 0.018, 0.025, 0.035],
        "eckhoff_prep": [0.0, 0.005, 0.010, 0.013, 0.018, 0.025, 0.035],
        "eckhoff_circ": [0.0, 0.004, 0.009, 0.015, 0.020],
        "gap_threshold": [0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50],
        "sub_boost_l1": [1.0, 1.10, 1.25, 1.40, 1.60],
        "sub_demote_l1": [0.60, 0.70, 0.80, 0.90, 1.0],
        "sub_boost_l2": [1.0, 1.10, 1.20, 1.35, 1.50],
        "sub_demote_l2": [0.70, 0.80, 0.85, 0.90, 1.0],
        "overlap_bonus": [0.0, 0.05, 0.10, 0.15, 0.20, 0.30],
        "bm25_rerank_max": [0, 2, 4, 6, 8, 10],
        "confidence_floor": [0.50, 0.60, 0.75, 0.85, 1.0],
        "min_per_section": [1, 2, 3, 4, 5],
    }

    if args.param:
        SWEEPS = {k: v for k, v in SWEEPS.items() if k == args.param}
        if not SWEEPS:
            print(f"Unknown parameter: {args.param}")
            print(f"Available: {list(SWEEPS.keys())}")
            return

    source_cache = {}
    all_results = {}

    # First, get baseline
    print("\n" + "=" * 80)
    print("  PARAMETER SWEEP ANALYSIS")
    print("=" * 80)

    print("\nRunning baseline (current parameters)...")
    t0 = time.time()

    hg = HypergraphQuery()
    total_recall = 0
    total_prec5 = 0
    total_rank = 0
    rank_count = 0
    n = 0
    for case in cases:
        gold_ids = set(case["gold_docs"])
        existing_gold = set()
        for gid in gold_ids:
            if hg.node(gid) or hg.node(gid.replace("-", "_")):
                existing_gold.add(gid)
        gold_ids = existing_gold
        if not gold_ids:
            continue
        results = hg.resolve_question_broad(
            case["sections"],
            case["themes"] or None,
            keywords=case["keywords"],
            limit=15,
            top_n_full_content=0,
        )
        ev = evaluate_method(results, gold_ids)
        total_recall += ev["recall"]
        total_prec5 += ev["precision_5"]
        if ev["best_rank"]:
            total_rank += ev["best_rank"]
            rank_count += 1
        n += 1

    baseline = {
        "n_cases": n,
        "recall": total_recall / n,
        "precision_5": total_prec5 / n,
        "avg_rank": total_rank / rank_count if rank_count else float("inf"),
    }
    elapsed = time.time() - t0
    print(f"  Baseline: recall={baseline['recall']:.1%}  P@5={baseline['precision_5']:.1%}  "
          f"rank={baseline['avg_rank']:.2f}  ({elapsed:.1f}s)")

    del hg  # Free memory before sweeps

    # Run sweeps
    for param_name, values in SWEEPS.items():
        print(f"\n{'─' * 80}")
        print(f"  Sweeping: {param_name}")
        print(f"{'─' * 80}")
        print(f"  {'Value':>10} {'Recall':>8} {'ΔRecall':>8} {'P@5':>6} {'ΔP@5':>7} {'Rank':>6} {'Time':>6}")
        print(f"  {'-' * 56}")

        param_results = []
        for val in values:
            t0 = time.time()
            try:
                result = patch_and_run(None, cases, param_name, val, source_cache)
                elapsed = time.time() - t0
                delta_r = result["recall"] - baseline["recall"]
                delta_p = result["precision_5"] - baseline["precision_5"]
                rank_str = f"{result['avg_rank']:.2f}" if result['avg_rank'] < 100 else "-"
                marker = " ◀ CURRENT" if _is_default(param_name, val) else ""
                sign_r = "+" if delta_r >= 0 else ""
                sign_p = "+" if delta_p >= 0 else ""

                # Highlight improvements
                if delta_r > 0.005:
                    marker += " ★"

                print(f"  {val:>10} {result['recall']:>7.1%} {sign_r}{delta_r:>6.1%} "
                      f"{result['precision_5']:>6.1%} {sign_p}{delta_p:>5.1%} "
                      f"{rank_str:>6} {elapsed:>5.1f}s{marker}")

                param_results.append({
                    "value": val,
                    "recall": result["recall"],
                    "precision_5": result["precision_5"],
                    "avg_rank": result["avg_rank"],
                    "delta_recall": delta_r,
                    "delta_p5": delta_p,
                })
            except Exception as e:
                elapsed = time.time() - t0
                print(f"  {val:>10} ERROR: {e} ({elapsed:.1f}s)")
                param_results.append({"value": val, "error": str(e)})

        all_results[param_name] = param_results

        # Best value for this param
        valid = [r for r in param_results if "recall" in r]
        if valid:
            best = max(valid, key=lambda r: (r["recall"], r["precision_5"]))
            if best["delta_recall"] > 0.005:
                print(f"  → Best: {param_name}={best['value']} "
                      f"(recall +{best['delta_recall']:.1%}, P@5 {best['delta_p5']:+.1%})")
            else:
                print(f"  → Current value is optimal or near-optimal")

    # Summary
    print(f"\n{'=' * 80}")
    print("  SUMMARY — Parameters with potential improvements")
    print(f"{'=' * 80}")

    improvements = []
    for param_name, param_results in all_results.items():
        valid = [r for r in param_results if "recall" in r]
        if valid:
            best = max(valid, key=lambda r: (r["recall"], r["precision_5"]))
            if best["delta_recall"] > 0.002:
                improvements.append((param_name, best))

    if improvements:
        improvements.sort(key=lambda x: x[1]["delta_recall"], reverse=True)
        for param_name, best in improvements:
            print(f"  {param_name}={best['value']:<8} → recall +{best['delta_recall']:.1%}  "
                  f"P@5 {best['delta_p5']:+.1%}  rank {best['avg_rank']:.2f}")
    else:
        print("  No significant improvements found. Current parameters are well-tuned.")

    # Save full results
    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "..", "research", "parameter_sweep_results.json")
    with open(output_path, "w") as f:
        json.dump({
            "baseline": baseline,
            "sweeps": {k: v for k, v in all_results.items()},
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }, f, indent=2, default=str)
    print(f"\n  Full results saved to: {output_path}")


def _is_default(param_name, value):
    """Check if value is the current default."""
    defaults = {
        "rrf_k": 60,
        "eckhoff_court": 0.013,
        "eckhoff_prep": 0.013,
        "eckhoff_circ": 0.009,
        "gap_threshold": 0.30,
        "sub_boost_l1": 1.25,
        "sub_demote_l1": 0.80,
        "sub_boost_l2": 1.20,
        "sub_demote_l2": 0.85,
        "overlap_bonus": 0.15,
        "bm25_rerank_max": 4,
        "confidence_floor": 0.75,
        "min_per_section": 3,
    }
    return abs(float(value) - float(defaults.get(param_name, -999))) < 0.001


if __name__ == "__main__":
    main()
