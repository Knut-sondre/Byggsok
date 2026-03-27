#!/usr/bin/env python3
"""Targeted analysis of sub_boost/sub_demote impact on gold doc recall.

Shows exactly which gold docs are found/lost for each parameter setting,
so we can make informed decisions about tuning.
"""

import sys
import os
import importlib
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests"))

from byggsok.hypergraph_query import HypergraphQuery
from test_broad_benchmark import ALL_CASES, evaluate_method


def run_with_patched_params(cases, param_patches):
    """Run all cases with patched parameters, tracking per-case gold doc hits."""
    import byggsok.hypergraph_query as hq_mod
    import byggsok.search as search_mod

    hq_path = hq_mod.__file__

    # Read original source
    with open(hq_path) as f:
        orig_source = f.read()

    # Apply all patches
    patched = orig_source
    for old_str, new_str in param_patches:
        if old_str not in patched:
            print(f"  WARNING: patch target not found: {old_str}")
            return None
        patched = patched.replace(old_str, new_str, 1)

    # Write patched source and reload
    with open(hq_path, "w") as f:
        f.write(patched)

    try:
        importlib.reload(hq_mod)
        hg = hq_mod.HypergraphQuery()

        case_results = []
        total_recall = 0
        total_p5 = 0
        total_rank = 0
        rank_count = 0
        n = 0

        for case in cases:
            gold_ids = set(case["gold_docs"])
            existing_gold = set()
            for gid in gold_ids:
                if hg.node(gid) or hg.node(gid.replace("-", "_")):
                    existing_gold.add(gid)
            if not existing_gold:
                continue

            results = hg.resolve_question_broad(
                case["sections"],
                case["themes"] or None,
                keywords=case["keywords"],
                limit=15,
                top_n_full_content=0,
            )

            result_ids = set()
            for r in results:
                rid = r["id"]
                result_ids.add(rid)
                result_ids.add(rid.replace("_", "-"))
                result_ids.add(rid.replace("-", "_"))

            found = set()
            missed = set()
            for gid in existing_gold:
                variants = {gid, gid.replace("-", "_"), gid.replace("_", "-")}
                if variants & result_ids:
                    found.add(gid)
                else:
                    missed.add(gid)

            ev = evaluate_method(results, existing_gold)
            total_recall += ev["recall"]
            total_p5 += ev["precision_5"]
            if ev["best_rank"]:
                total_rank += ev["best_rank"]
                rank_count += 1
            n += 1

            case_results.append({
                "case_id": case.get("id", "?"),
                "question": case["question"][:80],
                "found": sorted(found),
                "missed": sorted(missed),
                "recall": ev["recall"],
            })

        return {
            "n": n,
            "recall": total_recall / n if n else 0,
            "p5": total_p5 / n if n else 0,
            "avg_rank": total_rank / rank_count if rank_count else float("inf"),
            "cases": case_results,
        }
    finally:
        # Restore original source
        with open(hq_path, "w") as f:
            f.write(orig_source)
        importlib.reload(hq_mod)


def compare_results(baseline, variant, label):
    """Compare two runs and show which gold docs changed."""
    print(f"\n{'='*80}")
    print(f"  {label}")
    print(f"  Recall: {baseline['recall']:.4f} → {variant['recall']:.4f} "
          f"(Δ {variant['recall'] - baseline['recall']:+.4f})")
    print(f"  P@5:    {baseline['p5']:.4f} → {variant['p5']:.4f} "
          f"(Δ {variant['p5'] - baseline['p5']:+.4f})")
    print(f"  AvgRnk: {baseline['avg_rank']:.3f} → {variant['avg_rank']:.3f} "
          f"(Δ {variant['avg_rank'] - baseline['avg_rank']:+.3f})")
    print(f"{'='*80}")

    # Find cases where gold docs changed
    base_by_id = {c["case_id"]: c for c in baseline["cases"]}
    var_by_id = {c["case_id"]: c for c in variant["cases"]}

    gained = []
    lost = []

    for cid in base_by_id:
        if cid not in var_by_id:
            continue
        base_found = set(base_by_id[cid]["found"])
        var_found = set(var_by_id[cid]["found"])
        base_missed = set(base_by_id[cid]["missed"])
        var_missed = set(var_by_id[cid]["missed"])

        newly_found = var_found - base_found
        newly_lost = base_found - var_found

        if newly_found:
            gained.append((cid, base_by_id[cid]["question"], newly_found))
        if newly_lost:
            lost.append((cid, base_by_id[cid]["question"], newly_lost))

    if gained:
        print(f"\n  ✅ GAINED gold docs ({sum(len(g[2]) for g in gained)} total):")
        for cid, q, docs in gained:
            print(f"    Case {cid}: {q}")
            for d in sorted(docs):
                print(f"      + {d}")

    if lost:
        print(f"\n  ❌ LOST gold docs ({sum(len(l[2]) for l in lost)} total):")
        for cid, q, docs in lost:
            print(f"    Case {cid}: {q}")
            for d in sorted(docs):
                print(f"      - {d}")

    if not gained and not lost:
        print("\n  → No change in gold doc hits")

    return {"gained": gained, "lost": lost}


def main():
    print("Running sub_boost/sub_demote impact analysis...")
    print("=" * 80)

    cases = ALL_CASES

    # Run baseline first
    print("\n📊 Running BASELINE (current defaults)...")
    baseline = run_with_patched_params(cases, [])
    print(f"  Baseline: recall={baseline['recall']:.4f}, P@5={baseline['p5']:.4f}, "
          f"avg_rank={baseline['avg_rank']:.3f}, n={baseline['n']}")

    # Define parameter variations to test
    # Current defaults: sub_boost_l1=1.25, sub_demote_l1=0.80,
    #                   sub_boost_l2=1.20, sub_demote_l2=0.85
    experiments = [
        # Lower sub_boost_l1
        ("sub_boost_l1=1.10 (lower boost)", [
            ("fused_scores[dk] *= 1.25", "fused_scores[dk] *= 1.10"),
        ]),
        ("sub_boost_l1=1.0 (no boost)", [
            ("fused_scores[dk] *= 1.25", "fused_scores[dk] *= 1.0"),
        ]),
        # Lower sub_demote_l1 (more aggressive demotion)
        ("sub_demote_l1=0.70 (more demote)", [
            ("fused_scores[dk] *= 0.80", "fused_scores[dk] *= 0.70"),
        ]),
        ("sub_demote_l1=0.60 (aggressive demote)", [
            ("fused_scores[dk] *= 0.80", "fused_scores[dk] *= 0.60"),
        ]),
        # Higher sub_demote_l1 (less demotion)
        ("sub_demote_l1=0.90 (less demote)", [
            ("fused_scores[dk] *= 0.80", "fused_scores[dk] *= 0.90"),
        ]),
        ("sub_demote_l1=1.0 (no demote)", [
            ("fused_scores[dk] *= 0.80", "fused_scores[dk] *= 1.00"),
        ]),
        # Lower sub_boost_l2
        ("sub_boost_l2=1.0 (no L2 boost)", [
            ("fused_scores[dk] *= 1.20", "fused_scores[dk] *= 1.0"),
        ]),
        # Lower sub_demote_l2
        ("sub_demote_l2=0.70 (more L2 demote)", [
            ("fused_scores[dk] *= 0.85", "fused_scores[dk] *= 0.70"),
        ]),
        ("sub_demote_l2=1.0 (no L2 demote)", [
            ("fused_scores[dk] *= 0.85", "fused_scores[dk] *= 1.00"),
        ]),
        # Combined: lower both boost and demote
        ("COMBINED: boost_l1=1.10, demote_l1=0.70", [
            ("fused_scores[dk] *= 1.25", "fused_scores[dk] *= 1.10"),
            ("fused_scores[dk] *= 0.80", "fused_scores[dk] *= 0.70"),
        ]),
        ("COMBINED: no boost, no demote (all disabled)", [
            ("fused_scores[dk] *= 1.25", "fused_scores[dk] *= 1.0"),
            ("fused_scores[dk] *= 0.80", "fused_scores[dk] *= 1.00"),
            ("fused_scores[dk] *= 1.20", "fused_scores[dk] *= 1.0"),
            ("fused_scores[dk] *= 0.85", "fused_scores[dk] *= 1.00"),
        ]),
    ]

    all_results = {}

    for label, patches in experiments:
        print(f"\n📊 Running: {label}...")
        result = run_with_patched_params(cases, patches)
        if result is None:
            print("  SKIPPED (patch failed)")
            continue
        diff = compare_results(baseline, result, label)
        all_results[label] = {
            "recall": result["recall"],
            "p5": result["p5"],
            "avg_rank": result["avg_rank"],
            "n_gained": sum(len(g[2]) for g in diff["gained"]),
            "n_lost": sum(len(l[2]) for l in diff["lost"]),
        }

    # Summary table
    print("\n" + "=" * 80)
    print("SUMMARY TABLE")
    print("=" * 80)
    print(f"{'Setting':<45} {'Recall':>8} {'ΔRecall':>8} {'P@5':>8} {'ΔP@5':>8} {'Gained':>7} {'Lost':>6}")
    print("-" * 80)
    print(f"{'BASELINE (current)':<45} {baseline['recall']:>8.4f} {'':>8} {baseline['p5']:>8.4f} {'':>8} {'':>7} {'':>6}")

    for label, data in all_results.items():
        dr = data["recall"] - baseline["recall"]
        dp = data["p5"] - baseline["p5"]
        print(f"{label:<45} {data['recall']:>8.4f} {dr:>+8.4f} {data['p5']:>8.4f} {dp:>+8.4f} {data['n_gained']:>7} {data['n_lost']:>6}")


if __name__ == "__main__":
    main()
