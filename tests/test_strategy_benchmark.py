#!/usr/bin/env python3
"""
Strategibenchmark: hq.search() vs resolve_question_with_feedback().

Sammenligner fire søkestrategier head-to-head for å vurdere om
resolve_question_with_feedback() (grafbasert) gir bedre resultater enn
hq.search() (flat tekstsøk) — og om det er verdt token-kostnaden.

Strategier:
  A) Grep-only      — hq.search(text=kw) for hvert nøkkelord, union
  B) Smart Grep     — hq.search() med paragrafnummer + synonymer + seksjonfilter
  C) Ranked          — resolve_question_ranked() med keywords
  D) Full Feedback   — resolve_question_with_feedback() med keywords

Måler:
  - Recall: andel gold-docs funnet
  - Precision@5: andel gold-docs i topp 5
  - Precision@10: andel gold-docs i topp 10
  - Best Rank: posisjon til beste gold-doc
  - Resultatstørrelse: antall returnerte dokumenter
  - Estimert token-kostnad per strategi

Bruker de 10 eksisterende gold-standard casene + 5 nye caser designet for
å teste edge-cases der strategiene typisk divergerer.

Usage:
    python tests/test_strategy_benchmark.py
    python tests/test_strategy_benchmark.py --case 0 -v
    python tests/test_strategy_benchmark.py --summary
    python tests/test_strategy_benchmark.py --token-analysis
"""

from __future__ import annotations

import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from byggsok.hypergraph_query import HypergraphQuery, LEGAL_SYNONYMS

# Import existing gold-standard cases
from test_methodology_comparison import COMPARISON_CASES


# ── Nye caser designet for å teste strategi-forskjeller ──
STRATEGY_CASES = [
    # ── 10. Midlertidig brukstillatelse — tester paragrafbasert søk ──
    {
        "question": "Kan vi flytte inn før bygget er helt ferdig?",
        "sections": ["lov:pbl§21-10"],
        "themes": [],
        "keywords": ["midlertidig", "brukstillatelse", "ferdigattest", "flytte inn"],
        "gold_docs": [
            "dok:data:kdd-2025-25-359-4",   # Om midlertidig brukstillatelse for eldre bygg
            "dok:data:kdd-2022-22-3756-2",  # Om status på bolig — §21-10
            "dok:data:kdd-2025-25-584-3",   # Om ferdigstillelse etter konkurs
        ],
        "description": "Hverdagsspråk → midlertidig brukstillatelse (§21-10)",
    },

    # ── 11. Tilbygg og avstandskrav — tester kombinasjon av temaer ──
    {
        "question": "Hvor nær tomtegrensa kan jeg bygge et tilbygg?",
        "sections": ["lov:pbl§29-4"],
        "themes": ["avstand-hovedregel"],
        "keywords": ["tilbygg", "tomtegrense", "avstand", "avstandskrav"],
        "gold_docs": [
            "dok:data:kdd-2014-14-1799-1",  # Høyde og avstandsbestemmelser
            "dok:data:kdd-2016-16-4200-2",  # §29-4 andre ledd
            "dok:data:kdd-2018-18-4565-2",  # Bod, forstøtningsmur — §29-4
        ],
        "description": "Avstandskrav for tilbygg — direkte paragraftreff",
    },

    # ── 12. Ansvarsrett — formelt fagspråk ──
    {
        "question": "Kan kommunen trekke tilbake ansvarsretten til et foretak?",
        "sections": ["lov:pbl§23-3", "lov:sak10§12-1"],
        "themes": ["ansvarsrett"],
        "keywords": ["ansvarsrett", "tilbaketrekking", "foretak", "tilbakekall"],
        "gold_docs": [
            "dok:data:kdd-2016-16-5523-2",  # Sentral godkjenning
            "dok:data:kdd-2023-23-3661-3",  # Selvbygger SAK10 §6-8
        ],
        "description": "Fagspråk — ansvarsrett og tilbaketrekking",
    },

    # ── 13. Kulturminne + rivning — tverrgående tema ──
    {
        "question": "Kan kommunen nekte riving av et gammelt hus på grunn av kulturminnevern?",
        "sections": ["lov:pbl§31-1", "lov:pbl§20-1"],
        "themes": ["eksisterende-byggverk"],
        "keywords": ["riving", "kulturminne", "vern", "nekte", "gammelt"],
        "gold_docs": [
            "dok:data:kdd-2023-23-4274-3",  # Underbygging og bruksendring §31-2
        ],
        "description": "Kulturminnevern + riving — tverrgående",
    },

    # ── 14. Nabovarsel — prosedyrespørsmål ──
    {
        "question": "Hva gjør jeg hvis naboen protesterer på byggesøknaden min?",
        "sections": ["lov:pbl§21-3"],
        "themes": ["nabovarsling"],
        "keywords": ["nabovarsel", "protest", "klage", "nabo", "nabomerknader"],
        "gold_docs": [
            "dok:data:kdd-2022-22-675-2",   # Om nabovarsel når mottaker er død
            "dok:data:kdd-2022-22-7494-2",  # Om kommunen kan kreve varsel til andelseiere
            "dok:data:kdd-2020-20-5393",    # Om nabovarsel i sameier
        ],
        "description": "Nabovarsel og nabomerknader — prosedyre",
    },
]

ALL_CASES = COMPARISON_CASES + STRATEGY_CASES


def _expand_keywords(keywords: list[str]) -> list[str]:
    """Expand keywords with legal synonyms (mirrors HypergraphQuery logic)."""
    expanded = set(keywords)
    for kw in keywords:
        kw_lower = kw.lower()
        if kw_lower in LEGAL_SYNONYMS:
            expanded.update(LEGAL_SYNONYMS[kw_lower])
    return list(expanded)


def _extract_section_numbers(sections: list[str]) -> list[str]:
    """Extract paragraph numbers from section IDs for text search.

    E.g., 'lov:pbl§29-4' → ['§ 29-4', '§29-4', '29-4']
    """
    numbers = []
    for sid in sections:
        m = re.search(r"§(\d+[a-z]?-\d+[a-z]?)", sid)
        if m:
            num = m.group(1)
            numbers.extend([f"§ {num}", f"§{num}", num])
    return numbers


# ── Strategi A: Enkel grep ──
def strategy_grep(hg: HypergraphQuery, case: dict) -> list[dict]:
    """Simple keyword grep: hq.search(text=kw) per keyword, union results."""
    results = []
    seen = set()
    for kw in case["keywords"]:
        for doc in hg.search(text=kw):
            if doc["id"] not in seen:
                seen.add(doc["id"])
                results.append(doc)
    return results


# ── Strategi B: Smart grep med synonymer, paragrafnummer og seksjon-filtre ──
def strategy_smart_grep(hg: HypergraphQuery, case: dict) -> list[dict]:
    """Smart grep: expanded keywords + paragraph numbers + section filters.

    Combines multiple search strategies:
    1. Text search on expanded keywords (with synonyms)
    2. Text search on paragraph numbers (§29-4, etc.)
    3. Section-filtered search for each classified section
    4. Score and rank results by hit count
    """
    doc_scores: dict[str, dict] = {}  # id → {doc, score, hits}

    def _add_doc(doc: dict, score: int, source: str):
        did = doc["id"]
        if did not in doc_scores:
            doc_scores[did] = {"doc": doc, "score": 0, "hits": set(), "sources": set()}
        doc_scores[did]["score"] += score
        doc_scores[did]["sources"].add(source)

    # 1. Expanded keyword search
    expanded = _expand_keywords(case["keywords"])
    for kw in expanded:
        for doc in hg.search(text=kw):
            # Label hit is worth more
            label = doc.get("label", "").lower()
            score = 3 if kw.lower() in label else 1
            _add_doc(doc, score, f"kw:{kw}")

    # 2. Paragraph number search
    para_nums = _extract_section_numbers(case["sections"])
    for pnum in para_nums:
        for doc in hg.search(text=pnum):
            _add_doc(doc, 2, f"para:{pnum}")

    # 3. Section-filtered search (documents linked to these sections)
    for section_id in case["sections"]:
        # Extract just the section part for search
        m = re.search(r"§(\d+[a-z]?-\d+[a-z]?)", section_id)
        if m:
            for doc in hg.search(section=m.group(1)):
                _add_doc(doc, 4, f"sec:{section_id}")

    # 4. Theme-filtered search
    for theme in (case.get("themes") or []):
        for doc in hg.search(theme=theme):
            _add_doc(doc, 3, f"tema:{theme}")

    # Sort by score descending
    ranked = sorted(doc_scores.values(), key=lambda x: x["score"], reverse=True)

    # Return top results with score
    results = []
    for item in ranked[:20]:
        doc = dict(item["doc"])
        doc["relevance_score"] = item["score"]
        doc["search_sources"] = sorted(item["sources"])
        results.append(doc)

    return results


# ── Strategi C: Klassifisering + ranking ──
def strategy_ranked(hg: HypergraphQuery, case: dict) -> list[dict]:
    """Classification + graph-based ranking (resolve_question_ranked)."""
    return hg.resolve_question_ranked(
        case["sections"],
        case["themes"] or None,
        keywords=case["keywords"],
        limit=20,
    )


# ── Strategi D: Full feedback-loop ──
def strategy_feedback(hg: HypergraphQuery, case: dict) -> list[dict]:
    """Full feedback loop (resolve_question_with_feedback)."""
    return hg.resolve_question_with_feedback(
        case["sections"],
        case["themes"] or None,
        keywords=case["keywords"],
        limit=20,
    )


def evaluate(results: list[dict], gold_ids: set[str]) -> dict:
    """Evaluate results against gold standard.

    Returns precision@5, precision@10, recall, best_rank, and size metrics.
    """
    result_ids = [r["id"] for r in results]
    result_set = set(result_ids)

    found = gold_ids & result_set
    missed = gold_ids - result_set

    top5_ids = set(result_ids[:5])
    top10_ids = set(result_ids[:10])

    precision_5 = len(gold_ids & top5_ids) / min(5, len(result_ids)) if result_ids else 0
    precision_10 = len(gold_ids & top10_ids) / min(10, len(result_ids)) if result_ids else 0
    recall = len(found) / len(gold_ids) if gold_ids else 1.0

    best_rank = None
    for i, rid in enumerate(result_ids):
        if rid in gold_ids:
            best_rank = i + 1
            break

    # Estimate token cost (rough: metadata ~100 tokens/doc, content ~2000 tokens/doc)
    token_est = 0
    for r in results:
        if r.get("full_content"):
            token_est += len(r["full_content"]) // 4
        elif r.get("text_snippet"):
            token_est += len(r["text_snippet"]) // 4
        elif r.get("relevant_passages"):
            token_est += len(r["relevant_passages"]) // 4
        else:
            token_est += 100  # metadata only

    return {
        "total_results": len(results),
        "gold_found": len(found),
        "gold_total": len(gold_ids),
        "recall": recall,
        "precision_5": precision_5,
        "precision_10": precision_10,
        "best_rank": best_rank,
        "found": sorted(found),
        "missed": sorted(missed),
        "token_estimate": token_est,
    }


STRATEGIES = [
    ("A:Grep", strategy_grep),
    ("B:SmartGrep", strategy_smart_grep),
    ("C:Ranked", strategy_ranked),
    ("D:Feedback", strategy_feedback),
]


def run_benchmark(
    case_idx: int | None = None,
    verbose: bool = False,
    summary_only: bool = False,
    token_analysis: bool = False,
):
    """Run the full strategy benchmark."""
    hg = HypergraphQuery()

    if case_idx is not None:
        cases = [ALL_CASES[case_idx]]
        indices = [case_idx]
    else:
        cases = ALL_CASES
        indices = list(range(len(ALL_CASES)))

    # Aggregated stats per strategy
    totals = {
        name: {
            "recall_sum": 0, "prec5_sum": 0, "prec10_sum": 0,
            "rank_sum": 0, "rank_count": 0, "size_sum": 0,
            "token_sum": 0, "time_sum": 0.0,
            "wins_recall": 0, "wins_prec5": 0,
        }
        for name, _ in STRATEGIES
    }

    if not summary_only:
        print(f"\n{'=' * 82}")
        print(f"  STRATEGIBENCHMARK: Grep vs SmartGrep vs Ranked vs Feedback")
        print(f"  {len(cases)} testcaser")
        print(f"{'=' * 82}")

    per_case_results = []

    for case, idx in zip(cases, indices):
        gold_ids = set(case["gold_docs"])

        # Verify gold docs exist
        existing_gold = {gid for gid in gold_ids if hg.node(gid)}
        gold_ids = existing_gold

        if not gold_ids:
            if not summary_only:
                print(f"\n  Case {idx}: HOPPET OVER (ingen gold-docs funnet i grafen)")
            continue

        case_evals = {}
        case_times = {}

        for name, func in STRATEGIES:
            t0 = time.perf_counter()
            results = func(hg, case)
            elapsed = time.perf_counter() - t0
            ev = evaluate(results, gold_ids)
            case_evals[name] = ev
            case_times[name] = elapsed

            t = totals[name]
            t["recall_sum"] += ev["recall"]
            t["prec5_sum"] += ev["precision_5"]
            t["prec10_sum"] += ev["precision_10"]
            t["size_sum"] += ev["total_results"]
            t["token_sum"] += ev["token_estimate"]
            t["time_sum"] += elapsed
            if ev["best_rank"]:
                t["rank_sum"] += ev["best_rank"]
                t["rank_count"] += 1

        per_case_results.append((idx, case, case_evals, case_times))

        # Determine winners
        best_recall = max(ev["recall"] for ev in case_evals.values())
        best_prec5 = max(ev["precision_5"] for ev in case_evals.values())
        for name in case_evals:
            if case_evals[name]["recall"] == best_recall:
                totals[name]["wins_recall"] += 1
            if case_evals[name]["precision_5"] == best_prec5:
                totals[name]["wins_prec5"] += 1

        if not summary_only:
            print(f"\n  {'─' * 78}")
            print(f"  Case {idx}: {case['question'][:68]}")
            print(f"  {case['description']}")
            print(f"  Gold: {len(gold_ids)} docs | Sections: {case['sections']}")
            print(f"  {'─' * 78}")

            header = (f"  {'Strategi':<14} {'#Res':>5} {'Recall':>7} {'P@5':>5} "
                       f"{'P@10':>5} {'Rank':>5} {'~Tok':>6} {'Tid':>6}")
            print(header)
            print(f"  {'-' * 60}")

            for name, _ in STRATEGIES:
                ev = case_evals[name]
                rank_str = str(ev["best_rank"]) if ev["best_rank"] else "-"
                time_str = f"{case_times[name]*1000:.0f}ms"
                marker = ""
                if ev["recall"] == best_recall and ev["recall"] > 0:
                    marker = " ★"
                print(f"  {name:<14} {ev['total_results']:>5} "
                      f"{ev['recall']:>6.0%} {ev['precision_5']:>5.0%} "
                      f"{ev['precision_10']:>5.0%} {rank_str:>5} "
                      f"{ev['token_estimate']:>5} {time_str:>6}{marker}")

            if verbose:
                print()
                for name, _ in STRATEGIES:
                    ev = case_evals[name]
                    if ev["missed"]:
                        missed_short = [m.split(":")[-1] for m in ev["missed"]]
                        print(f"    {name} mangler: {missed_short}")

    # ── Summary ──
    n = len(per_case_results)
    if n == 0:
        print("\n  Ingen gyldige caser å evaluere.")
        return

    print(f"\n{'=' * 82}")
    print(f"  OPPSUMMERING ({n} testcaser)")
    print(f"{'=' * 82}")

    header = (f"  {'Strategi':<14} {'Recall':>7} {'P@5':>5} {'P@10':>6} "
              f"{'Rank':>6} {'#Res':>5} {'~Tok':>7} {'Tid':>7} "
              f"{'Wins':>5}")
    print(header)
    print(f"  {'-' * 72}")

    for name, _ in STRATEGIES:
        t = totals[name]
        avg_recall = t["recall_sum"] / n
        avg_prec5 = t["prec5_sum"] / n
        avg_prec10 = t["prec10_sum"] / n
        avg_rank = t["rank_sum"] / t["rank_count"] if t["rank_count"] else float("inf")
        avg_size = t["size_sum"] / n
        avg_tokens = t["token_sum"] / n
        avg_time = t["time_sum"] / n * 1000

        rank_str = f"{avg_rank:.1f}" if avg_rank < float("inf") else "-"
        print(f"  {name:<14} {avg_recall:>6.0%} {avg_prec5:>5.0%} {avg_prec10:>5.0%} "
              f"{rank_str:>6} {avg_size:>5.0f} {avg_tokens:>6.0f} {avg_time:>5.0f}ms "
              f"{t['wins_recall']:>5}")

    print(f"\n  Recall  = andel gold-docs funnet (høyere er bedre)")
    print(f"  P@5     = andel gold-docs i topp 5 (høyere er bedre)")
    print(f"  P@10    = andel gold-docs i topp 10 (høyere er bedre)")
    print(f"  Rank    = gjennomsnittlig posisjon til beste gold-doc (lavere er bedre)")
    print(f"  #Res    = gjennomsnittlig antall resultater")
    print(f"  ~Tok    = estimert token-kostnad (tegn/4)")
    print(f"  Wins    = antall caser med best recall")

    # ── Token analysis ──
    if token_analysis:
        print(f"\n{'=' * 82}")
        print(f"  TOKEN-ANALYSE: Kostnad vs kvalitet")
        print(f"{'=' * 82}")

        for name, _ in STRATEGIES:
            t = totals[name]
            avg_recall = t["recall_sum"] / n
            avg_tokens = t["token_sum"] / n
            efficiency = avg_recall / (avg_tokens / 1000) if avg_tokens > 0 else 0
            print(f"\n  {name}:")
            print(f"    Snitt recall: {avg_recall:.0%}")
            print(f"    Snitt tokens: {avg_tokens:.0f}")
            print(f"    Recall per 1k tokens: {efficiency:.2f}")
            print(f"    Total tid: {t['time_sum']*1000:.0f}ms over {n} caser")

    # ── Head-to-head ──
    print(f"\n{'=' * 82}")
    print(f"  HEAD-TO-HEAD: SmartGrep (B) vs Feedback (D)")
    print(f"{'=' * 82}")

    b_better = 0
    d_better = 0
    tied = 0

    for idx, case, case_evals, _ in per_case_results:
        b_recall = case_evals["B:SmartGrep"]["recall"]
        d_recall = case_evals["D:Feedback"]["recall"]

        if b_recall > d_recall:
            b_better += 1
            marker = "B vinner"
        elif d_recall > b_recall:
            d_better += 1
            marker = "D vinner"
        else:
            tied += 1
            marker = "uavgjort"

        b_prec = case_evals["B:SmartGrep"]["precision_5"]
        d_prec = case_evals["D:Feedback"]["precision_5"]
        print(f"  Case {idx:>2}: B={b_recall:.0%}/{b_prec:.0%}  "
              f"D={d_recall:.0%}/{d_prec:.0%}  → {marker}")

    print(f"\n  SmartGrep vinner: {b_better} | Feedback vinner: {d_better} | Uavgjort: {tied}")

    recommendation = ""
    b_total = totals["B:SmartGrep"]
    d_total = totals["D:Feedback"]
    b_avg_recall = b_total["recall_sum"] / n
    d_avg_recall = d_total["recall_sum"] / n
    b_avg_tok = b_total["token_sum"] / n
    d_avg_tok = d_total["token_sum"] / n

    if b_avg_recall >= d_avg_recall and b_avg_tok < d_avg_tok:
        recommendation = "SmartGrep (B) anbefales: like god eller bedre recall, lavere token-kostnad"
    elif d_avg_recall > b_avg_recall * 1.1:
        recommendation = f"Feedback (D) anbefales: {(d_avg_recall-b_avg_recall)*100:.0f}pp bedre recall (verdt token-kostnaden)"
    elif b_better > d_better:
        recommendation = "SmartGrep (B) anbefales: vinner flere caser"
    elif d_better > b_better:
        recommendation = "Feedback (D) anbefales: vinner flere caser"
    else:
        recommendation = "Uavgjort — vurder token-kostnad og kompleksitet"

    print(f"\n  → {recommendation}")
    print(f"{'=' * 82}\n")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Strategibenchmark: search vs graph-ranking")
    parser.add_argument("--case", type=int, help="Kjør kun denne casen (0-basert)")
    parser.add_argument("--verbose", "-v", action="store_true", help="Vis detaljer om manglende docs")
    parser.add_argument("--summary", action="store_true", help="Vis kun oppsummering")
    parser.add_argument("--token-analysis", action="store_true", help="Vis token-effektivitetsanalyse")
    args = parser.parse_args()

    run_benchmark(
        case_idx=args.case,
        verbose=args.verbose,
        summary_only=args.summary,
        token_analysis=args.token_analysis,
    )


if __name__ == "__main__":
    main()
