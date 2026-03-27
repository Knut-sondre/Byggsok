#!/usr/bin/env python3
"""Experiment: Evaluate section-balanced injection impact.

Tests min_per_section = 0, 1, 2, 3 (current default) across all 103 benchmark cases.
For each setting, measures recall, P@5, avg rank, and per-case diffs.

Usage:
    python scripts/experiment_section_balanced.py
    python scripts/experiment_section_balanced.py --verbose
"""

import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests"))

from byggsok.hypergraph_query import HypergraphQuery
from test_broad_benchmark import ALL_CASES


def run_with_min_per_section(hg, cases, min_per_section):
    """Run Broad across all cases with a specific _MIN_PER_SECTION value."""
    import byggsok.hypergraph_query as hq_mod

    # Read original source to find the constant
    orig_source = hq_mod.HypergraphQuery.resolve_question_broad

    case_results = []
    for i, case in enumerate(cases):
        gold_ids = set()
        for gid in case["gold_docs"]:
            # Normalize IDs
            norm = gid.replace("_", "-")
            if hg.node(gid) or hg.node(norm):
                gold_ids.add(norm)
        if not gold_ids:
            case_results.append({
                "case": i, "recall": 0, "p5": 0, "rank": None,
                "found": set(), "missing": set(), "n_sections": len(case.get("sections", [])),
            })
            continue

        # Monkeypatch _MIN_PER_SECTION by wrapping resolve_question_broad
        results = hg.resolve_question_broad(
            case["sections"],
            case.get("themes"),
            keywords=case.get("keywords"),
            limit=15,
            top_n_full_content=0,
            _min_per_section_override=min_per_section,
        )

        result_ids = set()
        for r in results:
            result_ids.add(r["id"].replace("_", "-"))
            result_ids.add(r["id"])

        found = gold_ids & result_ids
        missing = gold_ids - result_ids
        recall = len(found) / len(gold_ids) if gold_ids else 0

        # P@5
        top5_ids = set()
        for r in results[:5]:
            top5_ids.add(r["id"].replace("_", "-"))
            top5_ids.add(r["id"])
        p5 = len(gold_ids & top5_ids) / min(5, len(gold_ids)) if gold_ids else 0

        # Best rank
        best_rank = None
        for rank_idx, r in enumerate(results):
            rid = r["id"].replace("_", "-")
            if rid in gold_ids or r["id"] in gold_ids:
                if best_rank is None:
                    best_rank = rank_idx + 1

        case_results.append({
            "case": i, "recall": recall, "p5": p5, "rank": best_rank,
            "found": found, "missing": missing,
            "n_sections": len(case.get("sections", [])),
            "description": case.get("description", ""),
        })

    return case_results


def main():
    verbose = "--verbose" in sys.argv or "-v" in sys.argv

    print("Loading hypergraph...")
    hg = HypergraphQuery()

    # We need to monkeypatch the constant. The cleanest way is to
    # temporarily replace it in the method's closure or source.
    # Since _MIN_PER_SECTION is a local variable, we'll patch it via
    # a wrapper that modifies the method.

    # First, check if resolve_question_broad supports _min_per_section_override
    import inspect
    sig = inspect.signature(hg.resolve_question_broad)
    has_override = "_min_per_section_override" in sig.parameters

    if not has_override:
        print("Adding _min_per_section_override support via monkeypatch...")
        # We need to patch the source. Let's use a different approach:
        # temporarily modify the constant in the source code block.
        # Actually, simplest: wrap resolve_question_broad to set the constant.

        orig_method = HypergraphQuery.resolve_question_broad

        def patched_resolve(self, section_ids, theme_ids=None, *,
                           keywords=None, limit=23, top_n_full_content=15,
                           mid_n_snippets=5, max_content_chars=8000,
                           disable_injection=False,
                           _min_per_section_override=None):
            # Temporarily patch via source-level hack
            if _min_per_section_override is not None:
                # We'll set an instance variable that the injection block can read
                self._min_per_section_override = _min_per_section_override
            result = orig_method(self, section_ids, theme_ids,
                               keywords=keywords, limit=limit,
                               top_n_full_content=top_n_full_content,
                               mid_n_snippets=mid_n_snippets,
                               max_content_chars=max_content_chars,
                               disable_injection=disable_injection)
            if hasattr(self, '_min_per_section_override'):
                del self._min_per_section_override
            return result

        HypergraphQuery.resolve_question_broad = patched_resolve
        print("WARNING: _min_per_section_override requires source-level patch.")
        print("Using alternative approach: direct source modification per run.")
        HypergraphQuery.resolve_question_broad = orig_method

    # Alternative: directly modify the source line for each run
    # Read the actual source file
    import byggsok.hypergraph_query as hq_mod
    src_path = hq_mod.__file__

    with open(src_path, 'r') as f:
        orig_source = f.read()

    test_values = [0, 1, 2, 3]
    all_results = {}

    for min_val in test_values:
        print(f"\n{'='*80}")
        print(f"  Testing _MIN_PER_SECTION = {min_val}")
        print(f"{'='*80}")

        # Modify source
        modified = orig_source.replace(
            "_MIN_PER_SECTION = 3",
            f"_MIN_PER_SECTION = {min_val}"
        )

        with open(src_path, 'w') as f:
            f.write(modified)

        # Reload module
        import importlib
        importlib.reload(hq_mod)
        # Need fresh HypergraphQuery with new code
        hg_fresh = hq_mod.HypergraphQuery()

        t0 = time.time()
        case_results = []
        for i, case in enumerate(ALL_CASES):
            gold_ids = set()
            for gid in case["gold_docs"]:
                norm = gid.replace("_", "-")
                if hg_fresh.node(gid) or hg_fresh.node(norm):
                    gold_ids.add(norm)
            if not gold_ids:
                case_results.append({
                    "case": i, "recall": 0, "p5": 0, "rank": None,
                    "found": set(), "missing": set(),
                    "n_sections": len(case.get("sections", [])),
                    "description": case.get("description", ""),
                })
                continue

            results = hg_fresh.resolve_question_broad(
                case["sections"],
                case.get("themes"),
                keywords=case.get("keywords"),
                limit=15,
                top_n_full_content=0,
            )

            result_ids = set()
            for r in results:
                result_ids.add(r["id"].replace("_", "-"))
                result_ids.add(r["id"])

            found = gold_ids & result_ids
            missing = gold_ids - result_ids
            recall = len(found) / len(gold_ids) if gold_ids else 0

            top5_ids = set()
            for r in results[:5]:
                top5_ids.add(r["id"].replace("_", "-"))
                top5_ids.add(r["id"])
            p5 = len(gold_ids & top5_ids) / min(5, len(gold_ids)) if gold_ids else 0

            best_rank = None
            for rank_idx, r in enumerate(results):
                rid = r["id"].replace("_", "-")
                if rid in gold_ids or r["id"] in gold_ids:
                    if best_rank is None:
                        best_rank = rank_idx + 1

            case_results.append({
                "case": i, "recall": recall, "p5": p5, "rank": best_rank,
                "found": found, "missing": missing,
                "n_sections": len(case.get("sections", [])),
                "description": case.get("description", ""),
            })

        elapsed = time.time() - t0

        # Aggregate
        valid = [c for c in case_results if c["found"] or c["missing"]]
        avg_recall = sum(c["recall"] for c in valid) / len(valid) if valid else 0
        avg_p5 = sum(c["p5"] for c in valid) / len(valid) if valid else 0
        ranks = [c["rank"] for c in valid if c["rank"] is not None]
        avg_rank = sum(ranks) / len(ranks) if ranks else float('inf')

        print(f"  Recall: {avg_recall:.1%}  P@5: {avg_p5:.1%}  Avg rank: {avg_rank:.1f}  ({elapsed:.1f}s)")

        all_results[min_val] = {
            "recall": avg_recall,
            "p5": avg_p5,
            "avg_rank": avg_rank,
            "cases": case_results,
        }

    # Restore original source
    with open(src_path, 'w') as f:
        f.write(orig_source)

    # ── Comparison table ──
    print(f"\n{'='*80}")
    print("  SAMMENLIGNING: _MIN_PER_SECTION verdier")
    print(f"{'='*80}")
    print(f"  {'Value':<8} {'Recall':>8} {'P@5':>8} {'Avg Rank':>10}")
    print(f"  {'-'*36}")
    for val in test_values:
        r = all_results[val]
        marker = " ← current" if val == 3 else ""
        print(f"  {val:<8} {r['recall']:>7.1%} {r['p5']:>7.1%} {r['avg_rank']:>9.1f}{marker}")

    # ── Per-case diff: 0 vs 3 ──
    print(f"\n{'='*80}")
    print("  PER-CASE DIFF: min=0 vs min=3 (current)")
    print(f"{'='*80}")

    improved = []
    degraded = []
    unchanged = 0

    cases_0 = all_results[0]["cases"]
    cases_3 = all_results[3]["cases"]

    for i in range(len(ALL_CASES)):
        r0 = cases_0[i]["recall"]
        r3 = cases_3[i]["recall"]
        if abs(r0 - r3) < 0.001:
            unchanged += 1
        elif r0 > r3:
            improved.append((i, r3, r0, ALL_CASES[i].get("description", "")))
        else:
            degraded.append((i, r3, r0, ALL_CASES[i].get("description", "")))

    print(f"\n  Unchanged: {unchanged} cases")
    print(f"  Improved without injection: {len(improved)} cases")
    print(f"  Degraded without injection: {len(degraded)} cases")

    if improved:
        print(f"\n  IMPROVED (recall higher with min=0):")
        for case_i, r3, r0, desc in improved:
            n_sec = len(ALL_CASES[case_i].get("sections", []))
            print(f"    Case {case_i:>3}: {r3:.0%} → {r0:.0%}  ({n_sec} §§) {desc[:60]}")

    if degraded:
        print(f"\n  DEGRADED (recall lower with min=0):")
        for case_i, r3, r0, desc in degraded:
            n_sec = len(ALL_CASES[case_i].get("sections", []))
            print(f"    Case {case_i:>3}: {r3:.0%} → {r0:.0%}  ({n_sec} §§) {desc[:60]}")

    # ── Multi-section analysis ──
    print(f"\n{'='*80}")
    print("  MULTI-SECTION ANALYSE")
    print(f"{'='*80}")

    for n in [1, 2, 3]:
        subset_0 = [c for c in cases_0 if c["n_sections"] == n and (c["found"] or c["missing"])]
        subset_3 = [c for c in cases_3 if c["n_sections"] == n and (c["found"] or c["missing"])]
        if not subset_0:
            continue
        r0 = sum(c["recall"] for c in subset_0) / len(subset_0)
        r3 = sum(c["recall"] for c in subset_3) / len(subset_3)
        print(f"  {n} §§: recall min=0: {r0:.1%}  min=3: {r3:.1%}  (n={len(subset_0)})")

    multi_0 = [c for c in cases_0 if c["n_sections"] >= 2 and (c["found"] or c["missing"])]
    multi_3 = [c for c in cases_3 if c["n_sections"] >= 2 and (c["found"] or c["missing"])]
    if multi_0:
        r0 = sum(c["recall"] for c in multi_0) / len(multi_0)
        r3 = sum(c["recall"] for c in multi_3) / len(multi_3)
        print(f"  ≥2 §§: recall min=0: {r0:.1%}  min=3: {r3:.1%}  (n={len(multi_0)})")


if __name__ == "__main__":
    main()
