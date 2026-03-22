#!/usr/bin/env python3
"""
Analyse v2: Fortrenger lovkommentarer gold docs ved limit=15?

Strategi: Kjør med limit=25 for å se hele bildet, deretter simuler:
- "Med commentary": topp 15 av fulle resultater (som inkluderer lovkommentarer)
- "Uten commentary": topp 15 av resultater ETTER fjerning av lovkommentarer

Dette viser om gold docs som ellers ville vært i topp 15 blir
skjøvet ut av lovkommentarer.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path
from collections import Counter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from byggsok.hypergraph_query import HypergraphQuery
from test_methodology_comparison import COMPARISON_CASES
from test_broad_benchmark import (
    CROSS_PARAGRAPH_CASES, ECKHOFF_CASES,
    CHAPTER_CASES, PRACTICAL_CASES, ALL_CASES,
)


def dk(doc_id: str) -> str:
    return doc_id.replace("_", "-").lower()


def is_commentary(doc_id: str) -> bool:
    return doc_id.startswith("lovkommentar:")


def eval_recall(result_ids, gold_ids):
    rd = {dk(r) for r in result_ids}
    gd = {dk(g) for g in gold_ids}
    found = gd & rd
    return len(found) / len(gd) if gd else 1.0, found, gd - rd


def main():
    hg = HypergraphQuery()
    cases = ALL_CASES
    n = len(cases)

    print("=" * 100)
    print(f"  LOVKOMMENTAR FORTRENGNINGSANALYSE v2 — {n} caser")
    print(f"  Kjører med limit=25, simulerer med/uten commentary ved limit=15")
    print("=" * 100)

    # Aggregates
    recalls_with = []
    recalls_without = []
    p5_with = []
    p5_without = []
    cases_displaced = []
    total_commentary = 0
    cases_with_comm = 0
    commentary_positions = []

    for i, case in enumerate(cases):
        gold = set(case["gold_docs"])
        q = case["question"][:75]
        desc = case.get("description", "")

        # Run with high limit to see full picture
        results_all = hg.resolve_question_broad(
            case["sections"],
            case["themes"] or None,
            keywords=case["keywords"],
            limit=25,
            top_n_full_content=0,
        )

        # Simulate "with commentary, limit=15"
        top15_with = results_all[:15]
        ids_with = [r["id"] for r in top15_with]

        # Simulate "without commentary, limit=15"
        non_comm = [r for r in results_all if not is_commentary(r["id"])]
        top15_without = non_comm[:15]
        ids_without = [r["id"] for r in top15_without]

        # Commentary in top 15
        comm_in_15 = [r for r in top15_with if is_commentary(r["id"])]
        n_comm = len(comm_in_15)
        if n_comm > 0:
            cases_with_comm += 1
            total_commentary += n_comm
            for j, r in enumerate(top15_with):
                if is_commentary(r["id"]):
                    commentary_positions.append(j + 1)

        # Evaluate both
        recall_w, found_w, missed_w = eval_recall(ids_with, gold)
        recall_wo, found_wo, missed_wo = eval_recall(ids_without, gold)

        # P@5
        top5w = {dk(r) for r in ids_with[:5]}
        top5wo = {dk(r) for r in ids_without[:5]}
        gd = {dk(g) for g in gold}
        p5w = len(gd & top5w) / min(5, len(ids_with)) if ids_with else 0
        p5wo = len(gd & top5wo) / min(5, len(ids_without)) if ids_without else 0

        recalls_with.append(recall_w)
        recalls_without.append(recall_wo)
        p5_with.append(p5w)
        p5_without.append(p5wo)

        # Detect actual displacement
        displaced_docs = missed_w - missed_wo  # docs found without comm but not with
        gained_docs = found_w - found_wo  # docs found with comm but not without

        if displaced_docs or (n_comm > 0 and recall_w < recall_wo):
            cases_displaced.append({
                "case": i,
                "question": q,
                "desc": desc,
                "n_commentary": n_comm,
                "recall_with": recall_w,
                "recall_without": recall_wo,
                "displaced": sorted(displaced_docs),
                "n_gold": len(gold),
            })

        # Print cases with displacement or commentary
        if n_comm > 0:
            delta_r = recall_wo - recall_w
            flag = "⚠️ FORTRENGT" if delta_r > 0 else "OK"
            if delta_r > 0 or n_comm >= 2:
                print(f"\n  {'─' * 90}")
                print(f"  Case {i}: {q}")
                print(f"  {desc} | Gold: {len(gold)} | Commentary: {n_comm} | {flag}")
                print(f"  {'─' * 90}")
                for j, r in enumerate(top15_with[:8]):
                    marker = ""
                    if is_commentary(r["id"]):
                        marker = " ← LOVKOMMENTAR"
                    elif dk(r["id"]) in gd:
                        marker = " ← GOLD"
                    score = r.get("relevance_score", 0)
                    print(f"    {j+1:2d}. [score={score:.3f}] {r['id']}{marker}")
                if len(top15_with) > 8:
                    # show any gold/commentary beyond pos 8
                    for j, r in enumerate(top15_with[8:], 9):
                        if is_commentary(r["id"]) or dk(r["id"]) in gd:
                            score = r.get("relevance_score", 0)
                            marker = " ← LOVKOMMENTAR" if is_commentary(r["id"]) else " ← GOLD"
                            print(f"    {j:2d}. [score={score:.3f}] {r['id']}{marker}")

                print(f"  Recall med:  {recall_w:.0%}  |  Recall uten: {recall_wo:.0%}  |  Δ = {recall_wo - recall_w:+.0%}")
                if displaced_docs:
                    print(f"  Fortrengte gold docs: {', '.join(sorted(displaced_docs))}")
                if missed_w:
                    print(f"  Mangler (begge): {', '.join(sorted(missed_w & missed_wo))}")

    # ── Summary ──
    avg_recall_w = sum(recalls_with) / n
    avg_recall_wo = sum(recalls_without) / n
    avg_p5_w = sum(p5_with) / n
    avg_p5_wo = sum(p5_without) / n

    recall_better_without = sum(1 for w, wo in zip(recalls_with, recalls_without) if wo > w)
    recall_same = sum(1 for w, wo in zip(recalls_with, recalls_without) if wo == w)
    recall_better_with = sum(1 for w, wo in zip(recalls_with, recalls_without) if wo < w)

    p5_better_without = sum(1 for w, wo in zip(p5_with, p5_without) if wo > w)
    p5_same = sum(1 for w, wo in zip(p5_with, p5_without) if wo == w)
    p5_better_with = sum(1 for w, wo in zip(p5_with, p5_without) if wo < w)

    print(f"\n{'=' * 100}")
    print(f"  OPPSUMMERING — {n} caser")
    print(f"{'=' * 100}")
    print(f"")
    print(f"  Caser med lovkommentar i topp 15:       {cases_with_comm} ({cases_with_comm/n:.0%})")
    print(f"  Totalt lovkommentar-forekomster:         {total_commentary}")
    print(f"  Snitt lovkommentarer per treff-case:     {total_commentary/max(cases_with_comm,1):.1f}")
    print(f"")
    print(f"  ┌──────────────────────────────────────────────────────┐")
    print(f"  │  Metrikk           MED komm.   UTEN komm.   Δ       │")
    print(f"  ├──────────────────────────────────────────────────────┤")
    print(f"  │  Recall@15         {avg_recall_w:6.1%}      {avg_recall_wo:6.1%}     {avg_recall_wo-avg_recall_w:+.1%}   │")
    print(f"  │  Precision@5       {avg_p5_w:6.1%}      {avg_p5_wo:6.1%}     {avg_p5_wo-avg_p5_w:+.1%}   │")
    print(f"  └──────────────────────────────────────────────────────┘")
    print(f"")
    print(f"  Recall per case:")
    print(f"    Bedre UTEN commentary:   {recall_better_without:3d} caser")
    print(f"    Uendret:                 {recall_same:3d} caser")
    print(f"    Bedre MED commentary:    {recall_better_with:3d} caser")
    print(f"")
    print(f"  Precision@5 per case:")
    print(f"    Bedre UTEN commentary:   {p5_better_without:3d} caser")
    print(f"    Uendret:                 {p5_same:3d} caser")
    print(f"    Bedre MED commentary:    {p5_better_with:3d} caser")

    if cases_displaced:
        print(f"\n  {'─' * 90}")
        print(f"  CASER MED FAKTISK FORTRENGNING ({len(cases_displaced)} stk)")
        print(f"  {'─' * 90}")
        for d in cases_displaced:
            print(f"  Case {d['case']}: {d['question']}")
            print(f"    {d['n_commentary']} lovkommentar(er), gold: {d['n_gold']}")
            print(f"    Recall: {d['recall_with']:.0%} → {d['recall_without']:.0%} uten commentary")
            if d["displaced"]:
                print(f"    Fortrengte docs: {', '.join(d['displaced'])}")

    # Position distribution
    print(f"\n  LOVKOMMENTAR POSISJONSFORDELING (i topp 15)")
    print(f"  {'─' * 50}")
    if commentary_positions:
        pc = Counter(commentary_positions)
        for pos in sorted(pc.keys()):
            print(f"    Pos {pos:2d}: {pc[pos]:3d} {'█' * pc[pos]}")
    else:
        print(f"    Ingen lovkommentarer funnet")

    # Per-section analysis: which lovkommentarer appear most?
    print(f"\n  HYPPIGSTE LOVKOMMENTARER")
    print(f"  {'─' * 50}")
    comm_ids = []
    for i, case in enumerate(cases):
        results = hg.resolve_question_broad(
            case["sections"],
            case["themes"] or None,
            keywords=case["keywords"],
            limit=15,
            top_n_full_content=0,
        )
        for r in results:
            if is_commentary(r["id"]):
                comm_ids.append(r["id"])
    cc = Counter(comm_ids)
    for cid, count in cc.most_common(15):
        print(f"    {count:3d}x  {cid}")

    print(f"\n{'=' * 100}")


if __name__ == "__main__":
    main()
