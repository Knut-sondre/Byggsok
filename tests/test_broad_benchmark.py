#!/usr/bin/env python3
"""
Benchmark: resolve_question_broad() vs existing strategies.

Compares five search methods across 15 test cases:
  A. Grep-only      — hq.search(text=kw) per keyword, union
  B. SmartGrep       — per-keyword union with synonym expansion
  C. Ranked          — resolve_question_ranked with keywords
  D. Feedback        — resolve_question_with_feedback
  E. Broad           — resolve_question_broad (new)

Metrics: recall, P@5, best rank, total results, estimated tokens.

Usage:
    python tests/test_broad_benchmark.py
    python tests/test_broad_benchmark.py -v
    python tests/test_broad_benchmark.py --case 0
"""

from __future__ import annotations

import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from byggsok.hypergraph_query import HypergraphQuery, _expand_keywords

# Import existing 10 cases
from test_methodology_comparison import COMPARISON_CASES


# ── 5 new cross-paragraph cases ──
# These test scenarios where relevant documents are linked to different
# paragraphs than classification predicts.
CROSS_PARAGRAPH_CASES = [
    # ── 10. Anleggsvei i friluftsområde (motiverende case) ──
    {
        "question": "Kan vi lage midlertidig anleggsvei i friluftsområde for VA-prosjekt?",
        "sections": ["lov:pbl§20-1", "lov:pbl§30-5", "lov:sak10§4-2"],
        "themes": ["midlertidig-tiltak"],
        "keywords": ["midlertidig", "anleggsvei", "tiltak", "friluftsområde"],
        "gold_docs": [
            "dok:data:kdd-2018-18-1556-2",   # Knuseverk — grundig om §30-5
            "dok:data:kdd-2024-24-2555",      # Varige synlige spor — kritisk
            "dok:data:kdd-2011-11-1161-2",    # Reguleringsplanens virkning
            "dok:data:sak10-id2960743",       # SAK10 §4-2 a konstruksjoner
        ],
        "description": "Anleggsvei — cross-paragraph, §30-5 prinsipp",
    },

    # ── 11. Midlertidig tiltak med varige spor ──
    {
        "question": "Kan et midlertidig tiltak som etterlater varige spor i terrenget anses som midlertidig?",
        "sections": ["lov:pbl§20-1", "lov:pbl§30-5"],
        "themes": ["midlertidig-tiltak"],
        "keywords": ["midlertidig", "varige", "spor", "terreng"],
        "gold_docs": [
            "dok:data:kdd-2024-24-2555",      # Eksplisitt om varige synlige spor
            "dok:data:kdd-2018-18-1556-2",     # Knuseverk — midlertidig definisjon
            "dok:data:kdd-2014-14-1269-3",     # Om midlertidig bygning
        ],
        "description": "Varige spor — nøkkelprinsipp fra KDD 24/2555",
    },

    # ── 12. Tiltak på anleggstomt ──
    {
        "question": "Trenger jeg søknad for brakker og utstyr på byggeplassen mens arbeidet pågår?",
        "sections": ["lov:sak10§4-1", "lov:sak10§4-2"],
        "themes": ["unntak-soknadsplikt"],
        "keywords": ["brakke", "byggeplass", "anlegg", "søknad"],
        "gold_docs": [
            "dok:data:sak10-id2960743",       # SAK10 §4-2 a konstruksjoner
            "dok:data:kdd-2022-22-5989-2",    # Kontorvogn — §4-2 varighet
        ],
        "description": "Tiltak på anleggstomt — SAK10 §4-2 cross-ref",
    },

    # ── 13. Sesongbaserte midlertidige tiltak ──
    {
        "question": "Vi setter opp uteservering hver sommer. Er dette midlertidig selv om det gjentas?",
        "sections": ["lov:pbl§20-1", "lov:pbl§20-5", "lov:pbl§30-5"],
        "themes": ["midlertidig-tiltak"],
        "keywords": ["uteservering", "sesong", "midlertidig", "gjentagende"],
        "gold_docs": [
            "dok:data:kdd-2022-22-6745-2",    # Sesongbaserte tiltak
            "dok:data:kdd-2018-18-1556-2",     # Knuseverk — midlertidig
        ],
        "description": "Sesongbaserte tiltak — gjentagende midlertidighet",
    },

    # ── 14. Nabovarsel og klage ──
    {
        "question": "Naboen har bygget uten at vi fikk nabovarsel. Hva kan vi gjøre?",
        "sections": ["lov:pbl§21-3", "lov:pbl§32-1"],
        "themes": ["nabovarsel", "ulovlighetsoppfoelging"],
        "keywords": ["nabovarsel", "klage", "ulovlig", "bygget"],
        "gold_docs": [
            "dok:data:kdd-2022-22-675-2",     # Om nabovarsel når mottaker er død
            "dok:data:kdd-2022-22-7494-2",    # Nabovarsel i borettslag
            "dok:data:kdd-2020-20-5393",      # Nabovarsel i sameier
        ],
        "description": "Nabovarsel + ulovlighet — tverrfaglig",
    },
]

# ── 5 Eckhoff multi-source cases ──
# These test scenarios where the gold standard includes sources from
# multiple Eckhoff levels (lovtekst + rettspraksis + tolkningsuttalelse etc).
ECKHOFF_CASES = [
    # ── 15. Strandsone dispensasjon — krever HR + forarbeid + KDD ──
    {
        "question": "Kan kommunen gi dispensasjon fra byggeforbud i strandsonen?",
        "sections": ["lov:pbl§1-8", "lov:pbl§19-2"],
        "themes": ["dispensasjon", "strandsone"],
        "keywords": ["dispensasjon", "strandsone", "byggeforbud", "100-meter"],
        "gold_docs": [
            "data:hr-2020-1869-a",                      # HR: strandsone LNF-formål
            "data:ot-prp-32-2007-2008-dispensasjon",     # Forarbeid: disp-bestemmelsene
            "dok:data:kdd-2016-eldre-planer-strandsonen", # KDD: byggeforbud strandsone
        ],
        "description": "Eckhoff: strandsone-dispensasjon (HR + forarbeid + KDD)",
    },

    # ── 16. Avstandskrav — krever rettspraksis + sivilombudet + KDD ──
    {
        "question": "Kan kommunen dispensere fra 4-meterskravet til nabogrense?",
        "sections": ["lov:pbl§29-4", "lov:pbl§19-2"],
        "themes": ["avstand-hovedregel", "dispensasjon"],
        "keywords": ["avstand", "nabogrense", "4 meter", "dispensasjon"],
        "gold_docs": [
            "dok:data:somb-2009-1336",              # Somb: dispensasjon avstand nabogrense
            "dok:data:kdd-2020-20-281-2",           # KDD: avstandskrav
            "dok:data:kdd-2024-24-2387",            # KDD: måling avstand nabogrense
            "data:h-8-15-avstandskrav",             # Rundskriv: §29-4 plassering, høyde, avstand
        ],
        "description": "Eckhoff: avstandskrav (sivilombudet + KDD + rundskriv)",
    },

    # ── 17. Søknadsplikt — krever KDD + SAK10-veiledning ──
    {
        "question": "Er det søknadsplikt for å bygge en bod under 15 m² i egen hage?",
        "sections": ["lov:pbl§20-5", "lov:sak10§4-1"],
        "themes": ["unntak-soknadsplikt"],
        "keywords": ["søknadsplikt", "bod", "15 m²", "frittliggende"],
        "gold_docs": [
            "dok:data:kdd-2017-17-1339-2",          # KDD: unntak søknadsplikt
            "dok:data:kdd-2020-20-6033-2",          # KDD: tilbygg frittliggende
            "dok:data:sak10-id2960743",             # SAK10 veiledning
            "data:prop-99-l-2013-2014",             # Forarbeid: forenklinger §20-5
        ],
        "description": "Eckhoff: søknadsplikt bod (KDD + SAK10 + forarbeid)",
    },

    # ── 18. Ulovlighetsoppfølging — krever sivilombudet + KDD ──
    {
        "question": "Kommunen har oppdaget ulovlig byggetiltak men gjør ingenting. Hva sier loven?",
        "sections": ["lov:pbl§32-1", "lov:pbl§32-3"],
        "themes": ["ulovlighetsoppfoelging"],
        "keywords": ["ulovlig", "oppfølging", "pålegg", "kommunen"],
        "gold_docs": [
            "dok:data:kdd-2018-18-3286-2",          # KDD: omgjøre ulovlighetsavgjørelse
            "dok:data:somb-2020-2911",              # Somb: manglende oppfølging
            "dok:data:kdd-2022-22-2641-4",          # KDD: ulovlighetsoppfølging foretak
            "data:h-03-01-ulovlighetsoppfoelging",  # Rundskriv: reaksjoner mot ulovligheter
        ],
        "description": "Eckhoff: ulovlighetsoppfølging (KDD + sivilombudet + rundskriv)",
    },

    # ── 19. Bruksendring — krever HR + KDD ──
    {
        "question": "Er det bruksendring å gjøre om kontor til bolig i en bygård?",
        "sections": ["lov:pbl§20-1", "lov:pbl§31-2"],
        "themes": ["bruksendring"],
        "keywords": ["bruksendring", "kontor", "bolig", "søknadsplikt"],
        "gold_docs": [
            "data:hr-2010-412-a",                   # HR: Vangen Eiendom bruksendring
            "dok:data:kdd-2022-22-4570-2",          # KDD: bruksendring i boenhet
            "dok:data:kdd-2022-22-1943-2",          # KDD: bruksendring eldre bygning
            "data:rt-1983-1067",                    # Rt: definisjon og grenser for bruksendring
        ],
        "description": "Eckhoff: bruksendring kontor→bolig (HR + Rt + KDD)",
    },
]

ALL_CASES = COMPARISON_CASES + CROSS_PARAGRAPH_CASES + ECKHOFF_CASES


# ── Search methods ──

def method_grep_only(hg: HypergraphQuery, case: dict) -> list[dict]:
    """Pure grep: hq.search(text=kw) per keyword, union."""
    results = []
    seen = set()
    for kw in case["keywords"]:
        for doc in hg.search(text=kw):
            if doc["id"] not in seen:
                seen.add(doc["id"])
                results.append(doc)
    return results


def method_smart_grep(hg: HypergraphQuery, case: dict) -> list[dict]:
    """SmartGrep: per-keyword union with synonym expansion + dedup."""
    results = []
    seen = set()
    expanded = _expand_keywords(case["keywords"])
    for kw in expanded:
        for doc in hg.search(text=kw):
            dk = doc["id"].replace("_", "-")
            if dk not in seen:
                seen.add(dk)
                results.append(doc)
    return results


def method_ranked(hg: HypergraphQuery, case: dict) -> list[dict]:
    """Classification + keyword supplement via resolve_question_ranked."""
    return hg.resolve_question_ranked(
        case["sections"],
        case["themes"] or None,
        keywords=case["keywords"],
        limit=20,
    )


def method_feedback(hg: HypergraphQuery, case: dict) -> list[dict]:
    """Feedback loop via resolve_question_with_feedback."""
    return hg.resolve_question_with_feedback(
        case["sections"],
        case["themes"] or None,
        keywords=case["keywords"],
        limit=15,
        top_n_full_content=0,  # Skip enrichment for speed
    )


def method_broad(hg: HypergraphQuery, case: dict) -> list[dict]:
    """Broad search via resolve_question_broad."""
    return hg.resolve_question_broad(
        case["sections"],
        case["themes"] or None,
        keywords=case["keywords"],
        limit=15,
        top_n_full_content=0,  # Skip enrichment for speed
    )


# ── Evaluation ──

def evaluate_method(results: list[dict], gold_ids: set[str]) -> dict:
    """Evaluate a method's results against gold standard."""
    result_ids = [r["id"] for r in results]
    result_set = set(result_ids)

    # Also check dedup-key variants
    result_dedup = {rid.replace("_", "-") for rid in result_ids}
    gold_dedup = {gid.replace("_", "-") for gid in gold_ids}

    found = gold_dedup & result_dedup
    missed = gold_dedup - result_dedup

    # Precision@5
    top5_dedup = {rid.replace("_", "-") for rid in result_ids[:5]}
    precision_5 = len(gold_dedup & top5_dedup) / min(5, len(result_ids)) if result_ids else 0

    # Recall
    recall = len(found) / len(gold_dedup) if gold_dedup else 1.0

    # Best rank (1-based)
    best_rank = None
    for i, rid in enumerate(result_ids):
        if rid.replace("_", "-") in gold_dedup:
            best_rank = i + 1
            break

    # Estimated tokens
    est_tokens = sum(
        len(r.get("full_content", r.get("text_snippet", r.get("label", ""))))
        for r in results
    ) // 4

    return {
        "total_results": len(results),
        "gold_found": len(found),
        "gold_total": len(gold_dedup),
        "recall": recall,
        "precision_5": precision_5,
        "best_rank": best_rank,
        "found": sorted(found),
        "missed": sorted(missed),
        "est_tokens": est_tokens,
    }


def run_benchmark(case_idx: int | None = None, verbose: bool = False):
    """Run the full benchmark."""
    hg = HypergraphQuery()

    cases = [ALL_CASES[case_idx]] if case_idx is not None else ALL_CASES
    start_idx = case_idx if case_idx is not None else 0

    methods = [
        ("A:Grep", method_grep_only),
        ("B:SmartGrep", method_smart_grep),
        ("C:Ranked", method_ranked),
        ("D:Feedback", method_feedback),
        ("E:Broad", method_broad),
    ]

    totals = {
        name: {"recall_sum": 0, "prec_sum": 0, "rank_sum": 0, "rank_count": 0,
               "results_sum": 0, "tokens_sum": 0}
        for name, _ in methods
    }

    print(f"\n{'=' * 90}")
    print(f"  BROAD BENCHMARK: 5 metoder × {len(cases)} testcaser")
    print(f"{'=' * 90}")

    for i, case in enumerate(cases):
        idx = start_idx + i
        gold_ids = set(case["gold_docs"])

        # Verify gold docs exist
        existing_gold = set()
        for gid in gold_ids:
            if hg.node(gid) or hg.node(gid.replace("-", "_")):
                existing_gold.add(gid)
        gold_ids = existing_gold

        if not gold_ids:
            print(f"\n  Case {idx}: HOPPET OVER — ingen gold docs funnet")
            continue

        print(f"\n  {'─' * 86}")
        print(f"  Case {idx}: {case['question'][:70]}")
        print(f"  {case['description']} | Gold: {len(gold_ids)}")
        print(f"  {'─' * 86}")

        header = f"  {'Metode':<14} {'#Res':>5} {'Recall':>7} {'P@5':>5} {'Rank':>5} {'~Tok':>6} {'ms':>5}"
        print(header)
        print(f"  {'-' * 52}")

        for name, method_fn in methods:
            t0 = time.time()
            results = method_fn(hg, case)
            elapsed_ms = (time.time() - t0) * 1000

            ev = evaluate_method(results, gold_ids)

            totals[name]["recall_sum"] += ev["recall"]
            totals[name]["prec_sum"] += ev["precision_5"]
            totals[name]["results_sum"] += ev["total_results"]
            totals[name]["tokens_sum"] += ev["est_tokens"]
            if ev["best_rank"]:
                totals[name]["rank_sum"] += ev["best_rank"]
                totals[name]["rank_count"] += 1

            rank_str = str(ev["best_rank"]) if ev["best_rank"] else "-"
            print(f"  {name:<14} {ev['total_results']:>5} "
                  f"{ev['recall']:>6.0%} {ev['precision_5']:>5.0%} "
                  f"{rank_str:>5} {ev['est_tokens']:>5}k {elapsed_ms:>5.0f}")

            if verbose and ev["missed"]:
                for m in ev["missed"]:
                    print(f"    MANGLER: {m}")

    # ── Summary ──
    n = len(cases)
    print(f"\n{'=' * 90}")
    print(f"  OPPSUMMERING ({n} testcaser)")
    print(f"{'=' * 90}")
    print(f"  {'Metode':<14} {'Recall':>8} {'P@5':>6} {'Rank':>6} "
          f"{'Snitt #':>8} {'Snitt tok':>10}")
    print(f"  {'-' * 60}")

    for name, _ in methods:
        t = totals[name]
        avg_recall = t["recall_sum"] / n if n else 0
        avg_prec = t["prec_sum"] / n if n else 0
        avg_rank = t["rank_sum"] / t["rank_count"] if t["rank_count"] else float("inf")
        avg_results = t["results_sum"] / n if n else 0
        avg_tokens = t["tokens_sum"] / n if n else 0
        rank_str = f"{avg_rank:.1f}" if avg_rank < float("inf") else "-"
        print(f"  {name:<14} {avg_recall:>7.0%} {avg_prec:>6.0%} {rank_str:>6} "
              f"{avg_results:>7.1f} {avg_tokens:>9.0f}k")

    # ── Head-to-head: Broad vs Feedback ──
    print(f"\n  HEAD-TO-HEAD: Broad vs Feedback")
    print(f"  {'-' * 40}")
    tb = totals["E:Broad"]
    tf = totals["D:Feedback"]
    br = tb["recall_sum"] / n if n else 0
    fr = tf["recall_sum"] / n if n else 0
    delta = br - fr
    winner = "Broad" if delta > 0 else ("Feedback" if delta < 0 else "Uavgjort")
    print(f"  Recall: Broad {br:.0%} vs Feedback {fr:.0%} → {winner} (+{abs(delta):.1%})")
    print(f"\n{'=' * 90}\n")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Broad benchmark")
    parser.add_argument("--case", type=int, help="Kjør kun denne casen (0-basert)")
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args()

    run_benchmark(case_idx=args.case, verbose=args.verbose)


if __name__ == "__main__":
    main()
