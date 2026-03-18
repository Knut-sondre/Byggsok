#!/usr/bin/env python3
"""
Benchmark: Bokstav-presisjon — tre strategier for paragraf-ID oppslag.

Sammenligner resolve_question_broad() med:
  A. Bred paragraf-ID       (f.eks. lov:pbl§20-1)
  B. Presis bokstav-ID      (f.eks. lov:pbl§20-1-k) — uten parent-fallback
  C. Presis + parent-fallback (bokstav-ID, men resolve_question_broad
     ekspanderer automatisk til parent)

Strategi C tester parent-expansion i resolve_question_broad() som
automatisk legger til parent-paragrafen når en bokstav-ID er valgt.
For å isolere effekten kjøres B med parent-expansion midlertidig
deaktivert.

For hver test case måles:
  - Recall: andel gold docs funnet
  - Gjennomsnittlig rang for gold docs (lavere = bedre)
  - P@5: andel av topp 5 som er gold docs
  - Totalt antall resultater

Bruk:
    python tests/test_bokstav_precision.py
    python tests/test_bokstav_precision.py -v
    python tests/test_bokstav_precision.py --case 0
"""

from __future__ import annotations

import sys
import time
from pathlib import Path
from unittest.mock import patch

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


def run_search(hq: HypergraphQuery, case: dict, mode: str) -> list[dict]:
    """Run resolve_question_broad with different ID strategies.

    mode: 'broad' | 'precise_no_parent' | 'precise_with_parent'
    """
    if mode == "broad":
        ids = case["broad_ids"]
    else:
        ids = case["precise_ids"]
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


def _pick_winner(evals: dict[str, dict]) -> str:
    """Pick winner among modes by recall, then avg_rank."""
    best_recall = max(e["recall"] for e in evals.values())
    candidates = [m for m, e in evals.items() if e["recall"] == best_recall]
    if len(candidates) == 1:
        return candidates[0]
    # Tiebreak by avg_rank
    best_rank = min(evals[m]["avg_rank"] for m in candidates)
    for m in candidates:
        if evals[m]["avg_rank"] == best_rank:
            return m
    return candidates[0]


LABELS = {
    "broad": "Bred",
    "no_parent": "Presis",
    "with_parent": "Presis+Parent",
}


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Bokstav precision benchmark (3-way)")
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument("--case", type=int, default=None, help="Run single case")
    args = parser.parse_args()

    hq = HypergraphQuery()

    cases = BOKSTAV_CASES
    if args.case is not None:
        cases = [BOKSTAV_CASES[args.case]]

    # Aggregate metrics per mode
    all_recalls: dict[str, list[float]] = {"broad": [], "no_parent": [], "with_parent": []}
    all_ranks: dict[str, list[float]] = {"broad": [], "no_parent": [], "with_parent": []}
    wins: dict[str, int] = {"broad": 0, "no_parent": 0, "with_parent": 0}

    print("=" * 85)
    print("BOKSTAV-PRESISJON: Bred vs Presis vs Presis+Parent-fallback")
    print("=" * 85)

    for i, case in enumerate(cases):
        idx = args.case if args.case is not None else i
        print(f"\n{'─' * 85}")
        print(f"Case {idx}: {case['description']}")
        print(f"  Q: {case['question']}")
        print(f"  Bred:   {case['broad_ids']}")
        print(f"  Presis: {case['precise_ids']}")
        print(f"  Gold:   {len(case['gold_docs'])} docs")

        # A. Bred — use parent IDs directly
        t0 = time.time()
        broad_results = run_search(hq, case, "broad")
        t_broad = time.time() - t0

        # B. Presis uten parent-fallback — monkey-patch to skip parent expansion
        def _no_parent_expand(section_ids):
            """Return section_ids unchanged — skip parent expansion."""
            return list(section_ids)

        t0 = time.time()
        # Temporarily disable parent expansion by patching _expand_with_hierarchy
        # to not add parents. We do this by running with precise IDs but
        # removing parents from expanded_ids after the call.
        # Simpler approach: just remove parent IDs from the result set comparison
        # Actually, we need to prevent parent expansion in the method itself.
        # Use a flag approach via monkey-patching.
        original_method = hq.resolve_question_broad

        def patched_broad(section_ids, theme_ids, keywords=None, **kwargs):
            """Wrap resolve_question_broad to strip parent expansion."""
            import byggsok.hypergraph_query as hq_mod
            # Save and replace the parent expansion section by temporarily
            # marking sub-nodes as having no parent
            saved_parents = {}
            for sid in section_ids:
                node = hq._nodes_by_id.get(sid, {})
                if "parent" in node:
                    saved_parents[sid] = node["parent"]
                    node["parent"] = None
            try:
                return original_method(section_ids, theme_ids, keywords=keywords, **kwargs)
            finally:
                for sid, parent_val in saved_parents.items():
                    hq._nodes_by_id[sid]["parent"] = parent_val

        no_parent_results = patched_broad(
            case["precise_ids"],
            case.get("themes", []),
            keywords=case.get("keywords", []),
        )
        t_no_parent = time.time() - t0

        # C. Presis med parent-fallback — normal call med precise IDs
        t0 = time.time()
        with_parent_results = run_search(hq, case, "precise_with_parent")
        t_with_parent = time.time() - t0

        evals = {
            "broad": evaluate(broad_results, case["gold_docs"]),
            "no_parent": evaluate(no_parent_results, case["gold_docs"]),
            "with_parent": evaluate(with_parent_results, case["gold_docs"]),
        }

        for mode, e in evals.items():
            all_recalls[mode].append(e["recall"])
            if e["avg_rank"] != float("inf"):
                all_ranks[mode].append(e["avg_rank"])

        winner = _pick_winner(evals)
        wins[winner] += 1

        # Print table
        times = {"broad": t_broad, "no_parent": t_no_parent, "with_parent": t_with_parent}
        modes = ["broad", "no_parent", "with_parent"]

        print(f"\n  {'Metrikk':<14}", end="")
        for m in modes:
            print(f" {LABELS[m]:>14}", end="")
        print("   Vinner")
        print(f"  {'─' * 62}")

        print(f"  {'Recall':<14}", end="")
        for m in modes:
            print(f" {evals[m]['recall']:>13.0%}", end="")
        print(f"   {LABELS[winner]} ✓")

        print(f"  {'Snitt rang':<14}", end="")
        for m in modes:
            r = evals[m]["avg_rank"]
            print(f" {r:>13.1f}" if r != float("inf") else f" {'∞':>13}", end="")
        print()

        print(f"  {'P@5':<14}", end="")
        for m in modes:
            print(f" {evals[m]['p_at_5']:>13.0%}", end="")
        print()

        print(f"  {'Resultater':<14}", end="")
        for m in modes:
            print(f" {evals[m]['total']:>13d}", end="")
        print()

        print(f"  {'Tid':<14}", end="")
        for m in modes:
            print(f" {times[m]:>12.2f}s", end="")
        print()

        if args.verbose:
            for m in modes:
                e = evals[m]
                print(f"\n  {LABELS[m]}:")
                print(f"    Funnet: {e['found']}")
                print(f"    Savnet: {e['missed']}")

            results_map = {
                "broad": broad_results,
                "no_parent": no_parent_results,
                "with_parent": with_parent_results,
            }
            gold_set = set(case["gold_docs"])
            for m in modes:
                print(f"\n  {LABELS[m]} topp 5:")
                for j, r in enumerate(results_map[m][:5]):
                    marker = " ★" if r["id"] in gold_set else ""
                    print(f"    {j+1}. [score={r.get('relevance_score',0):.0f}] {r['id']}{marker}")

    # ── Summary ──
    print(f"\n{'=' * 85}")
    print("OPPSUMMERING")
    print(f"{'=' * 85}")

    n = len(cases)
    modes = ["broad", "no_parent", "with_parent"]

    print(f"\n  {'Metrikk':<20}", end="")
    for m in modes:
        print(f" {LABELS[m]:>14}", end="")
    print()
    print(f"  {'─' * 64}")

    print(f"  {'Snitt recall':<20}", end="")
    for m in modes:
        avg = sum(all_recalls[m]) / n if n else 0
        print(f" {avg:>13.0%}", end="")
    print()

    print(f"  {'Snitt rang':<20}", end="")
    for m in modes:
        ranks = all_ranks[m]
        avg = sum(ranks) / len(ranks) if ranks else float("inf")
        print(f" {avg:>13.1f}" if avg != float("inf") else f" {'∞':>13}", end="")
    print()

    print(f"\n  Vinnere:", end="")
    for m in modes:
        print(f"  {LABELS[m]}={wins[m]}", end="")
    print()

    # Determine overall best
    avg_recalls = {m: sum(all_recalls[m]) / n for m in modes}
    best_mode = max(avg_recalls, key=lambda m: avg_recalls[m])

    print(f"\n  Beste strategi: {LABELS[best_mode]} ({avg_recalls[best_mode]:.0%} recall)")

    if best_mode == "with_parent":
        print("\n  KONKLUSJON: Presis+Parent er best — bokstav-presisjon med")
        print("  automatisk parent-fallback gir høy presisjon OG full recall.")
        print("  Parent-expansion i resolve_question_broad() bør beholdes.")
    elif best_mode == "no_parent":
        print("\n  KONKLUSJON: Ren presis er best — parent-fallback tilfører støy.")
    else:
        print("\n  KONKLUSJON: Bred paragraf-ID er fortsatt best.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
