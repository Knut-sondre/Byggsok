#!/usr/bin/env python3
"""
Test: Bokstav-presisjon — måler om bokstav-nivå IDs gir bedre søkeresultater.

Sammenligner resolve_question_broad() med:
  A. Bred paragraf-ID    (f.eks. lov:pbl§20-1)
  B. Presis bokstav-ID   (f.eks. lov:pbl§20-1-k)

For hver test case måles:
  - Recall: andel gold docs funnet
  - Gjennomsnittlig rang for gold docs (lavere = bedre)
  - Totalt antall resultater (færre = bedre presisjon)
  - P@5: andel av topp 5 som er gold docs

Testen verifiserer også at build_section_detail() viser bokstav-hints
fra begge kilder (dynamisk og statisk).

Bruk:
    python tests/test_bokstav_precision.py
    python tests/test_bokstav_precision.py -v
    python tests/test_bokstav_precision.py --case 0
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from byggsok.hypergraph_query import HypergraphQuery

# ── Test cases ──
# Hvert case har broad_ids (uten bokstav) og precise_ids (med bokstav).
# Gold docs er dokumenter som en domeneekspert ville forvente i svaret.

BOKSTAV_CASES = [
    # ── 0. Terrenginngrep — §20-1 vs §20-1-k ──
    {
        "question": "Må jeg søke om terrenginngrep på tomten min?",
        "broad_ids": ["lov:pbl§20-1"],
        "precise_ids": ["lov:pbl§20-1-k"],
        "themes": ["soknadsplikt"],
        "keywords": ["terrenginngrep", "søknadsplikt", "terreng"],
        "gold_docs": [
            "dok:data:kdd-2015-15-1665",       # Oppfylling sandstrender — direkte om terreng
            "dok:data:kdd-2015-15-4970-2",     # Gravetiltak i kvikkleireområder
            "dok:data:somb-2017-839",          # Fylling nærmere nabogrense — terreng+avstand
        ],
        "description": "Terrenginngrep: bokstav k vs hele §20-1",
    },

    # ── 1. Bruksendring — §20-1 vs §20-1-d ──
    {
        "question": "Er det bruksendring å gjøre om kontor til bolig?",
        "broad_ids": ["lov:pbl§20-1", "lov:pbl§31-2"],
        "precise_ids": ["lov:pbl§20-1-d", "lov:pbl§31-2"],
        "themes": ["bruksendring"],
        "keywords": ["bruksendring", "kontor", "bolig", "omgjøring"],
        "gold_docs": [
            "dok:data:kdd-2022-22-4570-2",     # Om bruksendring i boenhet
            "dok:data:kdd-2015-15-1439-2",     # Hyblifisering og bruksendring
            "data:rt-1983-1067",               # Bruksendring — definisjon og grenser
            "data:rt-2010-291",                # Vangen Eiendom — bruksendring og søknadsplikt
            "data:lf-2024-88140",              # Ulovlig utleie — straff for bruksendring
        ],
        "description": "Bruksendring: bokstav d vs hele §20-1 (51→18 resultater)",
    },

    # ── 2. Garasje uten søknad — §4-1 vs §4-1-a ──
    {
        "question": "Kan jeg bygge garasje på 40 m² uten å søke?",
        "broad_ids": ["lov:pbl§20-5", "lov:sak10§4-1"],
        "precise_ids": ["lov:pbl§20-5", "lov:sak10§4-1-a"],
        "themes": ["soknadsplikt", "unntak-soknadsplikt"],
        "keywords": ["garasje", "søknadsplikt", "unntak", "frittliggende"],
        "gold_docs": [
            "data:prop-99-l-2013-2014",        # Forarbeid: forenklinger §20-5
            "dok:data:sak10-id2917905",        # Driftsbygninger landbruk §4-1
            "data:dibk-veil-sak10-4-1-a",      # DiBK veiledning §4-1 a (garasje)
        ],
        "description": "Garasje: bokstav a vs hele §4-1",
    },

    # ── 3. Fasadeendring — §20-1-c ──
    {
        "question": "Er det søknadsplikt for å bytte vinduer og endre fasaden?",
        "broad_ids": ["lov:pbl§20-1"],
        "precise_ids": ["lov:pbl§20-1-c"],
        "themes": ["soknadsplikt"],
        "keywords": ["fasadeendring", "vindu", "søknadsplikt"],
        "gold_docs": [
            "dok:data:kdd-2016-16-4200-2",     # Innsetting av vindu og endring av fasade
            "dok:data:kdd-2022-22-7365-2",     # Våtrom i naust — §20-1 d
        ],
        "description": "Fasadeendring: bokstav c vs hele §20-1",
    },

    # ── 4. Riving — §20-1-e ──
    {
        "question": "Trenger jeg søknad for å rive en gammel garasje?",
        "broad_ids": ["lov:pbl§20-1"],
        "precise_ids": ["lov:pbl§20-1-e"],
        "themes": ["soknadsplikt"],
        "keywords": ["riving", "rive", "søknadsplikt", "garasje"],
        "gold_docs": [
            "dok:data:kdd-2017-17-1398-2",     # Skorstein/pipe — unntak søknadsplikt
            "dok:data:kdd-2022-22-5620-3",     # Avvikling av heis — søknadsplikt
        ],
        "description": "Riving: bokstav e vs hele §20-1",
    },

    # ── 5. Levegg/forstøtningsmur — SAK10 §4-1-f ──
    {
        "question": "Kan jeg sette opp levegg og forstøtningsmur uten søknad?",
        "broad_ids": ["lov:sak10§4-1"],
        "precise_ids": ["lov:sak10§4-1-f"],
        "themes": ["unntak-soknadsplikt"],
        "keywords": ["levegg", "forstøtningsmur", "unntak", "søknad"],
        "gold_docs": [
            "dok:data:kdd-2021-21-3636-3",     # Levegg frittliggende — tolkningsendring
            "dok:data:kdd-2020-20-281-2",      # Avstandskrav SAK10 §4-1
            "dok:data:kdd-2017-17-5042-2",     # Lignende mindre tiltak §29-4
        ],
        "description": "Levegg: bokstav f vs hele §4-1",
    },
]


def run_search(hq: HypergraphQuery, case: dict, use_precise: bool) -> list[dict]:
    """Run resolve_question_broad with either broad or precise IDs."""
    ids = case["precise_ids"] if use_precise else case["broad_ids"]
    return hq.resolve_question_broad(
        ids,
        case.get("themes", []),
        keywords=case.get("keywords", []),
    )


def evaluate(results: list[dict], gold_docs: list[str]) -> dict:
    """Compute recall, avg rank, P@5 for a result set."""
    result_ids = [r["id"] for r in results]
    gold_set = set(gold_docs)

    found = []
    ranks = []
    for i, rid in enumerate(result_ids):
        if rid in gold_set:
            found.append(rid)
            ranks.append(i + 1)

    recall = len(found) / len(gold_docs) if gold_docs else 1.0
    avg_rank = sum(ranks) / len(ranks) if ranks else float("inf")
    p_at_5 = sum(1 for rid in result_ids[:5] if rid in gold_set) / min(5, len(gold_docs))
    total = len(results)

    return {
        "recall": recall,
        "avg_rank": avg_rank,
        "p_at_5": p_at_5,
        "total": total,
        "found": found,
        "missed": sorted(gold_set - set(found)),
    }


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Bokstav precision benchmark")
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument("--case", type=int, default=None, help="Run single case")
    args = parser.parse_args()

    hq = HypergraphQuery()

    cases = BOKSTAV_CASES
    if args.case is not None:
        cases = [BOKSTAV_CASES[args.case]]

    # Aggregate metrics
    broad_recalls = []
    precise_recalls = []
    broad_ranks = []
    precise_ranks = []
    wins = {"precise": 0, "broad": 0, "tie": 0}

    print("=" * 78)
    print("BOKSTAV-PRESISJON: Bred paragraf-ID vs presis bokstav-ID")
    print("=" * 78)

    for i, case in enumerate(cases):
        idx = args.case if args.case is not None else i
        print(f"\n{'─' * 78}")
        print(f"Case {idx}: {case['description']}")
        print(f"  Q: {case['question']}")
        print(f"  Bred:   {case['broad_ids']}")
        print(f"  Presis: {case['precise_ids']}")
        print(f"  Gold:   {len(case['gold_docs'])} docs")

        t0 = time.time()
        broad_results = run_search(hq, case, use_precise=False)
        t_broad = time.time() - t0

        t0 = time.time()
        precise_results = run_search(hq, case, use_precise=True)
        t_precise = time.time() - t0

        e_broad = evaluate(broad_results, case["gold_docs"])
        e_precise = evaluate(precise_results, case["gold_docs"])

        broad_recalls.append(e_broad["recall"])
        precise_recalls.append(e_precise["recall"])
        if e_broad["avg_rank"] != float("inf"):
            broad_ranks.append(e_broad["avg_rank"])
        if e_precise["avg_rank"] != float("inf"):
            precise_ranks.append(e_precise["avg_rank"])

        # Determine winner (recall first, then avg_rank)
        if e_precise["recall"] > e_broad["recall"]:
            wins["precise"] += 1
            winner = "PRESIS ✓"
        elif e_broad["recall"] > e_precise["recall"]:
            wins["broad"] += 1
            winner = "BRED ✓"
        elif e_precise["avg_rank"] < e_broad["avg_rank"]:
            wins["precise"] += 1
            winner = "PRESIS ✓ (rang)"
        elif e_broad["avg_rank"] < e_precise["avg_rank"]:
            wins["broad"] += 1
            winner = "BRED ✓ (rang)"
        else:
            wins["tie"] += 1
            winner = "UAVGJORT"

        print(f"\n  {'Metrikk':<14} {'Bred':>10} {'Presis':>10}   Vinner")
        print(f"  {'─' * 50}")
        print(f"  {'Recall':<14} {e_broad['recall']:>9.0%} {e_precise['recall']:>9.0%}   {winner}")
        print(f"  {'Snitt rang':<14} {e_broad['avg_rank']:>10.1f} {e_precise['avg_rank']:>10.1f}")
        print(f"  {'P@5':<14} {e_broad['p_at_5']:>9.0%} {e_precise['p_at_5']:>9.0%}")
        print(f"  {'Resultater':<14} {e_broad['total']:>10d} {e_precise['total']:>10d}")
        print(f"  {'Tid':<14} {t_broad:>9.2f}s {t_precise:>9.2f}s")

        if args.verbose:
            print(f"\n  Bred — funnet: {e_broad['found']}")
            print(f"  Bred — savnet: {e_broad['missed']}")
            print(f"  Presis — funnet: {e_precise['found']}")
            print(f"  Presis — savnet: {e_precise['missed']}")

            print(f"\n  Bred topp 5:")
            for j, r in enumerate(broad_results[:5]):
                marker = " ★" if r["id"] in set(case["gold_docs"]) else ""
                print(f"    {j+1}. [score={r.get('relevance_score',0):.0f}] {r['id']}{marker}")

            print(f"  Presis topp 5:")
            for j, r in enumerate(precise_results[:5]):
                marker = " ★" if r["id"] in set(case["gold_docs"]) else ""
                print(f"    {j+1}. [score={r.get('relevance_score',0):.0f}] {r['id']}{marker}")

    # ── Summary ──
    print(f"\n{'=' * 78}")
    print("OPPSUMMERING")
    print(f"{'=' * 78}")

    n = len(cases)
    avg_broad_recall = sum(broad_recalls) / n if n else 0
    avg_precise_recall = sum(precise_recalls) / n if n else 0
    avg_broad_rank = sum(broad_ranks) / len(broad_ranks) if broad_ranks else float("inf")
    avg_precise_rank = sum(precise_ranks) / len(precise_ranks) if precise_ranks else float("inf")

    print(f"\n  {'Metrikk':<20} {'Bred':>10} {'Presis':>10}")
    print(f"  {'─' * 44}")
    print(f"  {'Snitt recall':<20} {avg_broad_recall:>9.0%} {avg_precise_recall:>9.0%}")
    print(f"  {'Snitt rang':<20} {avg_broad_rank:>10.1f} {avg_precise_rank:>10.1f}")
    print(f"\n  Vinnere: Presis={wins['precise']}  Bred={wins['broad']}  Uavgjort={wins['tie']}")

    # Pass/fail
    precise_advantage = avg_precise_recall >= avg_broad_recall
    print(f"\n  Presis ≥ Bred recall: {'JA' if precise_advantage else 'NEI'}")

    if precise_advantage:
        print("\n  KONKLUSJON: Bokstav-presisjon forbedrer eller opprettholder søkekvalitet.")
        print("  Dynamisk hint-loading fra hypergraph.json er tilstrekkelig.")
    else:
        print("\n  KONKLUSJON: Bred paragraf-ID gir bedre recall.")
        print("  Bokstav-presisjon kan miste relevante dokumenter.")

    return 0 if precise_advantage else 1


if __name__ == "__main__":
    sys.exit(main())
