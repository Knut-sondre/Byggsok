#!/usr/bin/env python3
"""
Methodology comparison: Classification+Keywords vs Pure Grep vs Classification-only.

Measures three things for each test case:
  1. PRECISION — How many of the returned docs are actually relevant?
  2. RECALL    — How many of the known-relevant docs were found?
  3. RANK      — Where does the most relevant doc appear in the results?

Each case has a set of "gold standard" document IDs that are known to be
relevant, plus the question, expected sections, themes, and keywords.

Usage:
    python tests/test_methodology_comparison.py
    python tests/test_methodology_comparison.py --case 0
    python tests/test_methodology_comparison.py --verbose
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from byggsok.classifier import parse_classification, parse_themes
from byggsok.hypergraph_query import HypergraphQuery


# ── Gold-standard test cases ──
# Each case has known-relevant documents verified manually.
# gold_docs: documents that SHOULD appear for a good answer.
# keywords: terms a user would grep for.
COMPARISON_CASES = [
    # ── 0. Enkel: bortfall av tillatelse ──
    {
        "question": "Vi fikk byggetillatelse for tre år siden men har ikke begynt. Er det for sent?",
        "sections": ["lov:pbl§21-9"],
        "themes": ["bortfall-av-tillatelse"],
        "keywords": ["bortfall", "tillatelse", "tre år"],
        "gold_docs": [
            "dok:data:kdd-2011-11-1426-3",   # Om bortfall og ferdigattest
            "dok:data:kdd-2015-15-3974-2",   # Om bortfall og omgjøring
            "dok:data:kdd-2017-17-4707-2",   # Bortfall pga ikke igangsatt
            "data:hr-2025-1840-a",           # HR: Sande-saken — bortfall ved svak fremdrift
            "data:lb-2010-40764",            # LG: bortfall — manglende underretning
            "data:lg-2020-29681",            # LG: bortfall — suspensjon av frist
        ],
        "description": "Bortfall av tillatelse — direkte match",
    },

    # ── 1. Vanskelig: lekestue på platting ──
    {
        "question": "Jeg vil bygge en lekestue til ungene på plattingen. Trenger jeg å spørre kommunen?",
        "sections": ["lov:pbl§20-5", "lov:sak10§4-1"],
        "themes": ["unntak-soknadsplikt"],
        "keywords": ["lekestue", "platting", "bygge", "søknadsplikt"],
        "gold_docs": [
            "dok:data:kdd-2014-14-1518-7",   # Unnta mindre tiltak fra søknadsplikt
            "data:prop-99-l-2013-2014",      # Forarbeid: forenklinger i byggesaksdelen (§20-5)
        ],
        "description": "Hverdagsspråk → juridisk: unntak fra søknadsplikt",
    },

    # ── 2. Tverrfaglig: VA-tilknytning ──
    {
        "question": "Naboen nekter meg å koble meg på vann- og avløpsledningen hans. Kan kommunen tvinge ham?",
        "sections": ["lov:pbl§27-1", "lov:pbl§27-2", "lov:pbl§27-3"],
        "themes": ["infrastruktur-tilknytning"],
        "keywords": ["vann", "avløp", "tilknytning", "nekte"],
        "gold_docs": [
            "dok:data:somb-2014-3195",       # Krav om privatrettslig sikret VA-tilknytning
            "dok:data:kdd-2022-22-1011-3",   # Bygningsmyndighetenes adgang §21-4/27-1/27-2
            "dok:data:kdd-2023-23-2429-2",   # Krav til VA ved fradeling
            "dok:data:kdd-2018-18-2389-2",   # Vannforsyning og slokkevann
            "data:h-01-06-opparbeidelse",    # Rundskriv: opparbeidingsreglene §67/§27
        ],
        "description": "Privatrett vs offentlig rett — VA-tilknytning",
    },

    # ── 3. Implisitt: fuktig kjeller ──
    {
        "question": "Kjelleren er fuktig og det renner vann inn når det regner. Har utbygger ansvar for dette?",
        "sections": ["lov:tek17§13-9", "lov:tek17§13-10"],
        "themes": [],
        "keywords": ["fuktig", "vann", "kjeller", "fukt"],
        "gold_docs": [
            "dok:data:kdd-2017-17-4308-2",   # Ansvarsrett for prosjektering
        ],
        "description": "Symptombeskrivelse → TEK17 fukt-krav",
    },

    # ── 4. Sammensatt: strandsone + dispensasjon ──
    {
        "question": "Trenger jeg dispensasjon for å bygge i strandsonen?",
        "sections": ["lov:pbl§1-8", "lov:pbl§19-1", "lov:pbl§19-2"],
        "themes": ["strandsone", "dispensasjon"],
        "keywords": ["dispensasjon", "strandsone", "bygge"],
        "gold_docs": [
            "dok:data:somb-2018-4012",       # Manglende dispensasjonssøknad strandsone
            "dok:data:somb-2011-2256",       # Dispensasjon uten dispensasjonssøknad
            "dok:data:somb-2014-3266",       # Gulen kommunes strandsone-praksis
            "data:hr-2020-1869-a",           # HR: strandsone LNF-formål
            "data:ot-prp-32-2007-2008-dispensasjon",  # Forarbeid: dispensasjonsreglene
            "dok:data:kdd-2024-24-3279",     # KDD: dispensasjon 100-metersbeltet VA-anlegg
            "data:lb-2024-8424",             # LG: brygge Bærum — dispensasjon nedbygget strandsone
        ],
        "description": "Strandsone + dispensasjon — sammensatt spørsmål",
    },

    # ── 5. Uformelt: snekker/tiltaksklasse ──
    {
        "question": "Hvem bestemmer om byggeprosjektet mitt er enkelt nok til at en vanlig snekker kan gjøre det?",
        "sections": ["lov:sak10§9-3", "lov:sak10§9-4"],
        "themes": ["tiltaksklasse", "ansvarsrett"],
        "keywords": ["snekker", "kvalifikasjon", "klasse", "tiltaksklasse"],
        "gold_docs": [
            "dok:data:kdd-2023-23-3661-3",   # Selvbygger SAK10 §6-8
            "dok:data:kdd-2016-16-5523-2",   # Sentral godkjenning
        ],
        "description": "Dialektisk → tiltaksklasse/ansvarsrett",
    },

    # ── 6. Negasjon: gammelt hus uten tegninger ──
    {
        "question": "Hva slipper jeg å gjøre hvis huset mitt er så gammelt at det ikke finnes tegninger?",
        "sections": ["lov:pbl§31-2", "lov:pbl§31-4"],
        "themes": ["eksisterende-byggverk"],
        "keywords": ["gammelt", "tegninger", "eksisterende", "unntak"],
        "gold_docs": [
            "dok:data:kdd-2023-23-4274-3",   # Underbygging og bruksendring §31-2
            "dok:data:kdd-2023-23-2527",     # Relevansvurdering krav §31-2
            "data:lb-2020-19894",            # LG: hovedombygging vs. rehabilitering §31-2
            "data:ot-prp-45-2007-2008",      # Forarbeid: §31-2/§31-4 eksisterende byggverk
        ],
        "description": "Omvendt spørsmål — hva slipper man (KDD + LG + forarbeid)",
    },

    # ── 7. Flom + riving (sammensatt) ──
    {
        "question": "Vi skal rive det gamle huset og bygge nytt, men det er flomfare i området. Hvem sjekker at det er trygt?",
        "sections": ["lov:pbl§28-1", "lov:tek17§7-1", "lov:tek17§7-2"],
        "themes": ["naturfare"],
        "keywords": ["flom", "rive", "sikkerhet", "naturfare"],
        "gold_docs": [
            "dok:data:kdd-2014-14-1637",     # Utbygging i fareområde
            "dok:data:kdd-2016-16-5325-2",   # Krav til grunnundersøkelser
            "dok:data:kdd-2015-15-3058-22",  # Dokumentasjonskrav §28-1
            "data:h-5-18-samfunnssikkerhet", # Rundskriv: samfunnssikkerhet i planlegging
        ],
        "description": "Sammensatt: riving + flomfare + sikkerhet",
    },

    # ── 8. Gjerde og nabo ──
    {
        "question": "Naboen har satt opp et svært gjerde som tar alt sollyset fra hagen min. Kan jeg klage?",
        "sections": ["lov:pbl§28-4", "lov:pbl§29-4"],
        "themes": ["avstand-hovedregel"],
        "keywords": ["gjerde", "nabo", "høyde", "avstand"],
        "gold_docs": [
            "data:h-8-15-avstandskrav",              # Rundskriv: §29-4 plassering, høyde, avstand
            "dok:data:kdd-2019-19-6163-2",           # §29-4 avstandskrav tilbygg
            "dok:data:kdd-2024-24-2387",             # §29-4 måling avstand nabogrense
            "dok:data:kdd-2020-20-281-2",            # §29-4 avstandskrav
        ],
        "description": "Scenariobeskrivelse → avstandskrav",
    },

    # ── 9. Bruksendring kontor→bolig ──
    {
        "question": "Kan jeg gjøre om kontor til bolig uten å søke?",
        "sections": ["lov:sak10§2-1", "lov:pbl§20-1"],
        "themes": ["bruksendring", "soknadsplikt"],
        "keywords": ["bruksendring", "kontor", "bolig", "søknadsplikt"],
        "gold_docs": [
            "dok:data:sak10-id2990009",      # Søknadsplikt institusjonshjem
            "dok:data:kdd-2012-12-1270-3",   # Bruksendring bu/uthus
            "dok:data:kdd-2015-15-1439-2",   # Hyblifisering og bruksendring
            "dok:data:kdd-2022-22-4570-2",   # Bruksendring i boenhet
            "data:rt-2010-291",              # Rt: Vangen Eiendom — bruksendring og søknadsplikt
        ],
        "description": "Bruksendring — alltid søknadspliktig",
    },
]


def method_grep_only(hg: HypergraphQuery, case: dict) -> list[dict]:
    """Pure grep: search text_snippet + label for all keywords."""
    results = []
    seen = set()
    for kw in case["keywords"]:
        for doc in hg.search(text=kw):
            if doc["id"] not in seen:
                seen.add(doc["id"])
                results.append(doc)
    return results


def method_classification_only(hg: HypergraphQuery, case: dict) -> list[dict]:
    """Classification only: resolve_question_ranked without keywords."""
    return hg.resolve_question_ranked(
        case["sections"],
        case["themes"] or None,
        limit=20,
    )


def method_combined(hg: HypergraphQuery, case: dict) -> list[dict]:
    """Combined: classification + keyword supplement."""
    return hg.resolve_question_ranked(
        case["sections"],
        case["themes"] or None,
        keywords=case["keywords"],
        limit=20,
    )


def evaluate_method(results: list[dict], gold_ids: set[str]) -> dict:
    """Evaluate a method's results against gold standard."""
    result_ids = [r["id"] for r in results]
    result_set = set(result_ids)

    found = gold_ids & result_set
    missed = gold_ids - result_set

    # Precision: what fraction of top-5 are gold?
    top5_ids = set(result_ids[:5])
    precision_5 = len(gold_ids & top5_ids) / min(5, len(result_ids)) if result_ids else 0

    # Recall: what fraction of gold docs were found (in any position)?
    recall = len(found) / len(gold_ids) if gold_ids else 1.0

    # Best rank of any gold doc (1-based, lower is better)
    best_rank = None
    for i, rid in enumerate(result_ids):
        if rid in gold_ids:
            best_rank = i + 1
            break

    return {
        "total_results": len(results),
        "gold_found": len(found),
        "gold_total": len(gold_ids),
        "recall": recall,
        "precision_5": precision_5,
        "best_rank": best_rank,
        "found": sorted(found),
        "missed": sorted(missed),
    }


def run_comparison(case_idx: int | None = None, verbose: bool = False):
    """Run the comparison for all or one specific case."""
    hg = HypergraphQuery()

    cases = [COMPARISON_CASES[case_idx]] if case_idx is not None else COMPARISON_CASES
    start_idx = case_idx if case_idx is not None else 0

    # Aggregated scores per method
    totals = {
        "grep": {"recall_sum": 0, "prec_sum": 0, "rank_sum": 0, "rank_count": 0},
        "class": {"recall_sum": 0, "prec_sum": 0, "rank_sum": 0, "rank_count": 0},
        "combined": {"recall_sum": 0, "prec_sum": 0, "rank_sum": 0, "rank_count": 0},
    }

    print(f"\n{'=' * 78}")
    print(f"  METODE-SAMMENLIGNING: Grep vs Klassifisering vs Kombinert")
    print(f"{'=' * 78}")

    for i, case in enumerate(cases):
        idx = start_idx + i
        gold_ids = set(case["gold_docs"])

        # Verify gold docs exist
        existing_gold = set()
        for gid in gold_ids:
            if hg.node(gid):
                existing_gold.add(gid)
        gold_ids = existing_gold

        r_grep = method_grep_only(hg, case)
        r_class = method_classification_only(hg, case)
        r_combined = method_combined(hg, case)

        e_grep = evaluate_method(r_grep, gold_ids)
        e_class = evaluate_method(r_class, gold_ids)
        e_combined = evaluate_method(r_combined, gold_ids)

        # Accumulate
        for key, ev in [("grep", e_grep), ("class", e_class), ("combined", e_combined)]:
            totals[key]["recall_sum"] += ev["recall"]
            totals[key]["prec_sum"] += ev["precision_5"]
            if ev["best_rank"]:
                totals[key]["rank_sum"] += ev["best_rank"]
                totals[key]["rank_count"] += 1

        print(f"\n  {'─' * 74}")
        print(f"  Case {idx}: {case['question'][:65]}")
        print(f"  {case['description']}")
        print(f"  Gold docs: {len(gold_ids)} | Sections: {case['sections']}")
        print(f"  {'─' * 74}")

        header = f"  {'Metode':<15} {'#Res':>5} {'Recall':>7} {'P@5':>5} {'Rank':>5}"
        print(header)
        print(f"  {'-' * 40}")

        for label, ev in [("Grep", e_grep), ("Klassifisering", e_class), ("Kombinert", e_combined)]:
            rank_str = str(ev["best_rank"]) if ev["best_rank"] else "-"
            print(f"  {label:<15} {ev['total_results']:>5} "
                  f"{ev['recall']:>6.0%} {ev['precision_5']:>5.0%} {rank_str:>5}")

        if verbose:
            print()
            for label, ev in [("Grep", e_grep), ("Klassifisering", e_class), ("Kombinert", e_combined)]:
                if ev["missed"]:
                    print(f"    {label} mangler: {ev['missed']}")
                if ev["found"]:
                    print(f"    {label} fant:    {ev['found']}")

    # ── Summary ──
    n = len(cases)
    print(f"\n{'=' * 78}")
    print(f"  OPPSUMMERING ({n} testcaser)")
    print(f"{'=' * 78}")
    print(f"  {'Metode':<15} {'Snitt Recall':>13} {'Snitt P@5':>11} {'Snitt Rank':>12}")
    print(f"  {'-' * 55}")

    for label, key in [("Grep", "grep"), ("Klassifisering", "class"), ("Kombinert", "combined")]:
        t = totals[key]
        avg_recall = t["recall_sum"] / n if n else 0
        avg_prec = t["prec_sum"] / n if n else 0
        avg_rank = t["rank_sum"] / t["rank_count"] if t["rank_count"] else float("inf")
        rank_str = f"{avg_rank:.1f}" if avg_rank < float("inf") else "-"
        print(f"  {label:<15} {avg_recall:>12.0%} {avg_prec:>10.0%} {rank_str:>12}")

    print(f"\n  Recall = andel av gold-docs funnet (høyere er bedre)")
    print(f"  P@5    = andel gold-docs i topp 5 resultater (høyere er bedre)")
    print(f"  Rank   = posisjon til beste gold-doc (lavere er bedre)")
    print(f"{'=' * 78}\n")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Sammenlign søkemetoder")
    parser.add_argument("--case", type=int, help="Kjør kun denne casen (0-basert)")
    parser.add_argument("--verbose", "-v", action="store_true", help="Vis detaljer")
    args = parser.parse_args()

    run_comparison(case_idx=args.case, verbose=args.verbose)


if __name__ == "__main__":
    main()
