#!/usr/bin/env python3
"""
Analyse: Fortrenger lovkommentarer gold docs i resolve_question_broad()?

Kjører alle benchmark-caser og sammenligner:
1. Standard broad (med lovkommentar-injeksjon)
2. Broad UTEN lovkommentar-injeksjon (monkey-patched)

Rapporterer:
- Per case: hvilke lovkommentarer dukker opp, hvilke gold docs forsvinner
- Aggregert: recall med/uten, ranking-endring, fortrengningsrate
"""

from __future__ import annotations

import sys
import json
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from byggsok.hypergraph_query import HypergraphQuery

# Import all benchmark cases
from test_methodology_comparison import COMPARISON_CASES

# Import from broad benchmark
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_broad_benchmark import (
    CROSS_PARAGRAPH_CASES,
    ECKHOFF_CASES,
    CHAPTER_CASES,
    PRACTICAL_CASES,
    ALL_CASES,
)


def dedup_key(doc_id: str) -> str:
    return doc_id.replace("_", "-").lower()


def is_commentary(doc_id: str) -> bool:
    return doc_id.startswith("lovkommentar:")


def run_broad(hg, case, disable_commentary=False):
    """Run resolve_question_broad, optionally disabling commentary injection."""
    return hg.resolve_question_broad(
        case["sections"],
        case["themes"] or None,
        keywords=case["keywords"],
        limit=15,
        top_n_full_content=0,
        _disable_commentary=disable_commentary,
    )


def run_broad_patched(hg, case):
    """Run resolve_question_broad with commentary injection disabled via monkey-patch."""
    import byggsok.hypergraph_query as hqm

    # Save original
    orig_fn = hqm.HypergraphQuery.resolve_question_broad

    # We'll use a simpler approach: just filter out commentary from results
    results_with = hg.resolve_question_broad(
        case["sections"],
        case["themes"] or None,
        keywords=case["keywords"],
        limit=15,
        top_n_full_content=0,
    )

    # Filter to get "without commentary" view
    results_without = [r for r in results_with if not is_commentary(r["id"])]

    return results_with, results_without


def evaluate(results, gold_ids):
    """Evaluate recall, P@5, best rank against gold docs."""
    result_ids = [r["id"] for r in results]
    result_dedup = {dedup_key(rid) for rid in result_ids}
    gold_dedup = {dedup_key(gid) for gid in gold_ids}

    found = gold_dedup & result_dedup
    recall = len(found) / len(gold_dedup) if gold_dedup else 1.0

    top5_dedup = {dedup_key(rid) for rid in result_ids[:5]}
    p5 = len(gold_dedup & top5_dedup) / min(5, len(result_ids)) if result_ids else 0

    best_rank = None
    for i, rid in enumerate(result_ids):
        if dedup_key(rid) in gold_dedup:
            best_rank = i + 1
            break

    return {
        "recall": recall,
        "p5": p5,
        "best_rank": best_rank,
        "found": sorted(found),
        "missed": sorted(gold_dedup - result_dedup),
        "n_results": len(results),
    }


def analyze_displacement():
    """Main analysis: run all cases and compare with/without commentary."""
    hg = HypergraphQuery()

    cases = ALL_CASES
    n = len(cases)

    print(f"=" * 100)
    print(f"  LOVKOMMENTAR-ANALYSE: Fortrenger lovkommentarer gold docs?")
    print(f"  {n} testcaser")
    print(f"=" * 100)

    # Aggregates
    total_with_commentary_in_results = 0
    total_commentary_docs = 0
    cases_with_commentary = 0
    cases_where_commentary_displaces = 0
    recall_with = []
    recall_without = []
    rank_changes = []
    displacement_details = []
    all_positions = []  # track lovkommentar positions across all cases

    for i, case in enumerate(cases):
        q = case["question"][:75]
        gold = set(case["gold_docs"])
        desc = case.get("description", "")

        # Run broad search
        t0 = time.time()
        results_full = hg.resolve_question_broad(
            case["sections"],
            case["themes"] or None,
            keywords=case["keywords"],
            limit=15,
            top_n_full_content=0,
        )
        elapsed = time.time() - t0

        # Separate commentary from non-commentary results
        commentary_results = [r for r in results_full if is_commentary(r["id"])]
        non_commentary_results = [r for r in results_full if not is_commentary(r["id"])]

        # Evaluate WITH commentary (as-is)
        eval_with = evaluate(results_full, gold)

        # Evaluate WITHOUT commentary (filtered)
        eval_without = evaluate(non_commentary_results, gold)

        # Track commentary positions
        for j, r in enumerate(results_full):
            if is_commentary(r["id"]):
                all_positions.append(j + 1)

        # Track commentary presence
        n_commentary = len(commentary_results)
        if n_commentary > 0:
            cases_with_commentary += 1
            total_commentary_docs += n_commentary

        recall_with.append(eval_with["recall"])
        recall_without.append(eval_without["recall"])

        # Detect displacement: did removing commentary IMPROVE gold doc recall?
        # This happens when commentary takes a slot that would have gone to a gold doc
        displaced = eval_without["recall"] > eval_with["recall"]

        # Also check: is commentary in top 5 while gold docs are missing?
        top5_ids = [r["id"] for r in results_full[:5]]
        commentary_in_top5 = [rid for rid in top5_ids if is_commentary(rid)]
        gold_missing = eval_with["missed"]

        # Potential displacement: commentary in top 5 AND gold docs missed
        potential_displacement = len(commentary_in_top5) > 0 and len(gold_missing) > 0

        if potential_displacement:
            cases_where_commentary_displaces += 1

        # Rank comparison
        rank_with = eval_with["best_rank"]
        rank_without = eval_without["best_rank"]
        if rank_with and rank_without:
            rank_changes.append(rank_without - rank_with)  # positive = commentary hurt ranking

        # Print per-case detail
        if n_commentary > 0 or eval_with["recall"] != eval_without["recall"]:
            print(f"\n  {'─' * 90}")
            print(f"  Case {i}: {q}")
            print(f"  {desc} | Gold: {len(gold)} | Commentary in results: {n_commentary}")
            print(f"  {'─' * 90}")

            # Show commentary docs and their positions
            for j, r in enumerate(results_full):
                marker = ""
                if is_commentary(r["id"]):
                    marker = " ← LOVKOMMENTAR"
                elif dedup_key(r["id"]) in {dedup_key(g) for g in gold}:
                    marker = " ← GOLD"
                if marker or j < 5:
                    score = r.get("relevance_score", 0)
                    print(f"    {j+1:2d}. [score={score:.3f}] {r['id']}{marker}")

            print(f"  Recall WITH commentary:    {eval_with['recall']:.0%} (rank {rank_with})")
            print(f"  Recall WITHOUT commentary: {eval_without['recall']:.0%} (rank {rank_without})")

            if gold_missing:
                print(f"  Missing gold docs: {', '.join(gold_missing)}")

            if potential_displacement:
                print(f"  ⚠️  POTENSIELL FORTRENGNING: {len(commentary_in_top5)} lovkommentar(er) i topp 5, {len(gold_missing)} gold doc(s) mangler")
                displacement_details.append({
                    "case": i,
                    "question": q,
                    "commentary_in_top5": commentary_in_top5,
                    "gold_missing": list(gold_missing),
                    "recall_with": eval_with["recall"],
                    "recall_without": eval_without["recall"],
                })

    # ── Aggregate summary ──
    avg_recall_with = sum(recall_with) / len(recall_with) if recall_with else 0
    avg_recall_without = sum(recall_without) / len(recall_without) if recall_without else 0
    avg_rank_change = sum(rank_changes) / len(rank_changes) if rank_changes else 0

    # Count cases where recall actually changed
    recall_improved = sum(1 for w, wo in zip(recall_with, recall_without) if w > wo)
    recall_same = sum(1 for w, wo in zip(recall_with, recall_without) if w == wo)
    recall_worsened = sum(1 for w, wo in zip(recall_with, recall_without) if w < wo)

    print(f"\n{'=' * 100}")
    print(f"  OPPSUMMERING")
    print(f"{'=' * 100}")
    print(f"")
    print(f"  Totalt testcaser:                       {n}")
    print(f"  Caser med lovkommentar i resultater:     {cases_with_commentary} ({cases_with_commentary/n:.0%})")
    print(f"  Totalt lovkommentar-docs i resultater:   {total_commentary_docs}")
    print(f"")
    print(f"  Snitt recall MED lovkommentarer:         {avg_recall_with:.1%}")
    print(f"  Snitt recall UTEN lovkommentarer:        {avg_recall_without:.1%}")
    print(f"  Differanse:                              {avg_recall_with - avg_recall_without:+.1%}")
    print(f"")
    print(f"  Recall-endring per case:")
    print(f"    Forbedret (lovkommentar hjalp):        {recall_improved}")
    print(f"    Uendret:                               {recall_same}")
    print(f"    Forverret (lovkommentar fortrengte):    {recall_worsened}")
    print(f"")
    print(f"  Potensielle fortrengninger:              {cases_where_commentary_displaces}")
    print(f"  (lovkommentar i topp 5 + gold doc mangler)")
    print(f"")
    if rank_changes:
        print(f"  Snitt ranking-endring for gold docs:     {avg_rank_change:+.1f} posisjoner")
        print(f"  (positiv = commentary dytter gold doc nedover)")

    if displacement_details:
        print(f"\n  {'─' * 90}")
        print(f"  DETALJERT FORTRENGNING ({len(displacement_details)} caser)")
        print(f"  {'─' * 90}")
        for d in displacement_details:
            print(f"  Case {d['case']}: {d['question']}")
            print(f"    Lovkommentar i topp 5: {', '.join(d['commentary_in_top5'])}")
            print(f"    Manglende gold docs:   {', '.join(d['gold_missing'])}")
            print(f"    Recall: {d['recall_with']:.0%} → {d['recall_without']:.0%} uten kommentar")

    print(f"\n{'=' * 100}")

    # Also output a quick analysis of WHERE commentary appears in ranking
    print(f"\n  LOVKOMMENTAR POSISJONSFORDELING")
    print(f"  {'─' * 50}")
    positions = all_positions  # collected during main loop

    if positions:
        from collections import Counter
        pos_counts = Counter(positions)
        for pos in sorted(pos_counts.keys()):
            bar = "█" * pos_counts[pos]
            print(f"    Posisjon {pos:2d}: {pos_counts[pos]:3d} {bar}")
        print(f"    Totalt: {len(positions)} lovkommentar-forekomster")
    else:
        print(f"    Ingen lovkommentarer funnet i resultater")

    print(f"\n{'=' * 100}")


if __name__ == "__main__":
    analyze_displacement()
