#!/usr/bin/env python3
"""
Testcases for verifying LLM classification of building law questions.

These test cases define expected section mappings for common questions.
Each case has:
  - question: A natural-language building law question
  - expected: Section IDs that MUST be in the classification
  - acceptable: Section IDs that are also reasonable (but not required)

Usage:
    python tests/test_classification.py

    # Or to validate a specific classification:
    python tests/test_classification.py --validate '["lov:pbl§20-5", "lov:sak10§4-1"]' --case 0
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from byggsok.classifier import classification_context, parse_classification
from byggsok.hypergraph_query import HypergraphQuery

TEST_CASES = [
    {
        "question": "Kan jeg bygge garasje uten å søke?",
        "expected": ["lov:pbl§20-5", "lov:sak10§4-1"],
        "acceptable": ["lov:pbl§20-1", "lov:pbl§20-4", "lov:pbl§29-4"],
        "description": "Klassisk unntak-fra-søknadsplikt-spørsmål",
    },
    {
        "question": "Hvor nær nabogrensa kan jeg bygge?",
        "expected": ["lov:pbl§29-4"],
        "acceptable": ["lov:tek17§6-3", "lov:pbl§20-5", "lov:sak10§4-1"],
        "description": "Avstandskrav til nabogrense",
    },
    {
        "question": "Trenger jeg dispensasjon for å bygge i strandsonen?",
        "expected": ["lov:pbl§1-8", "lov:pbl§19-1"],
        "acceptable": ["lov:pbl§19-2", "lov:pbl§19-4", "lov:pbl§20-1"],
        "description": "Strandsone + dispensasjon (sammensatt spørsmål)",
    },
    {
        "question": "Hva er kravene til brannklasser for en boligblokk?",
        "expected": ["lov:tek17§11-3"],
        "acceptable": ["lov:tek17§11-2", "lov:tek17§11-1", "lov:tek17§11-4"],
        "description": "Brannklasser i TEK17",
    },
    {
        "question": "Naboen har bygget ulovlig — hva kan kommunen gjøre?",
        "expected": ["lov:pbl§32-1"],
        "acceptable": [
            "lov:pbl§32-3", "lov:pbl§32-5", "lov:pbl§32-8",
            "lov:pbl§32-2", "lov:pbl§32-4",
        ],
        "description": "Ulovlighetsoppfølging",
    },
    {
        "question": "Kan jeg gjøre om kontor til bolig uten å søke?",
        "expected": ["lov:sak10§2-1", "lov:pbl§20-1"],
        "acceptable": ["lov:pbl§20-2", "lov:pbl§20-5"],
        "description": "Bruksendring — alltid søknadspliktig",
    },
    {
        "question": "Hvilke krav gjelder for universell utforming av inngangsparti?",
        "expected": ["lov:tek17§12-4", "lov:tek17§12-1"],
        "acceptable": ["lov:pbl§29-3", "lov:tek17§8-6"],
        "description": "UU-krav i TEK17",
    },
    {
        "question": "Hvor lenge er en byggetillatelse gyldig?",
        "expected": ["lov:pbl§21-9"],
        "acceptable": ["lov:pbl§21-7", "lov:sak10§7-1"],
        "description": "Bortfall av tillatelse — én tydelig paragraf",
    },
    {
        "question": "Hva er kravene til energieffektivitet i nybygg?",
        "expected": ["lov:tek17§14-2"],
        "acceptable": ["lov:tek17§14-1", "lov:tek17§14-3", "lov:tek17§14-4"],
        "description": "Energikrav i TEK17",
    },
    {
        "question": "Kan jeg sette opp en bod på 15 kvm uten å søke?",
        "expected": ["lov:pbl§20-5", "lov:sak10§4-1"],
        "acceptable": ["lov:pbl§29-4", "lov:pbl§20-1"],
        "description": "Konkret areal + søknadsplikt",
    },
    {
        "question": "Garasje i strandsonen uten å søke",
        "expected": ["lov:pbl§1-8", "lov:pbl§20-5", "lov:sak10§4-1"],
        "acceptable": ["lov:pbl§19-1", "lov:pbl§19-2", "lov:pbl§29-4"],
        "description": "Sammensatt: strandsone + unntak søknadsplikt",
    },
    {
        "question": "Hva er forskjellen på rammetillatelse og igangsettingstillatelse?",
        "expected": ["lov:sak10§6-4", "lov:pbl§21-4"],
        "acceptable": ["lov:pbl§21-2", "lov:sak10§7-1"],
        "description": "Saksbehandlingstrinn",
    },
    {
        "question": "Hvilke tiltak krever uavhengig kontroll?",
        "expected": ["lov:sak10§14-2"],
        "acceptable": [
            "lov:sak10§14-1", "lov:sak10§14-3",
            "lov:pbl§24-1", "lov:pbl§24-2",
        ],
        "description": "Obligatorisk kontroll i SAK10",
    },
    {
        "question": "Kan kommunen kreve tilknytning til kommunalt vann og avløp?",
        "expected": ["lov:pbl§27-1", "lov:pbl§27-2"],
        "acceptable": ["lov:pbl§27-3"],
        "description": "Infrastruktur-tilknytning",
    },
    {
        "question": "Hva er kravene for å dele en tomt (fradeling)?",
        "expected": ["lov:pbl§26-1"],
        "acceptable": ["lov:pbl§20-1"],
        "description": "Opprettelse og endring av eiendom",
    },
]


def validate_classification(
    classified_ids: list[str],
    test_case: dict,
) -> dict:
    """Check a classification against expected results."""
    expected = set(test_case["expected"])
    acceptable = set(test_case.get("acceptable", []))
    all_valid = expected | acceptable
    classified = set(classified_ids)

    hits = expected & classified
    misses = expected - classified
    bonus = (classified & acceptable) - expected
    spurious = classified - all_valid

    score = len(hits) / len(expected) if expected else 1.0

    return {
        "question": test_case["question"],
        "description": test_case["description"],
        "classified": classified_ids,
        "expected_hits": sorted(hits),
        "expected_misses": sorted(misses),
        "acceptable_bonus": sorted(bonus),
        "spurious": sorted(spurious),
        "score": score,
        "pass": score >= 0.5,  # At least half of expected must match
    }


def run_report(results: list[dict]) -> None:
    """Print a summary report."""
    print("\n" + "=" * 70)
    print("  KLASSIFISERINGSTEST — RESULTATRAPPORT")
    print("=" * 70)

    total_score = 0
    passed = 0

    for i, r in enumerate(results):
        status = "PASS" if r["pass"] else "FAIL"
        print(f"\n  [{status}] {i+1}. {r['question']}")
        print(f"         {r['description']}")
        print(f"         Klassifisert:  {r['classified']}")

        if r["expected_misses"]:
            print(f"         Mangler:       {r['expected_misses']}")
        if r["acceptable_bonus"]:
            print(f"         Bonus:         {r['acceptable_bonus']}")
        if r["spurious"]:
            print(f"         Uventet:       {r['spurious']}")

        print(f"         Score:         {r['score']:.0%}")
        total_score += r["score"]
        if r["pass"]:
            passed += 1

    avg = total_score / len(results) if results else 0
    print(f"\n{'=' * 70}")
    print(f"  Totalt: {passed}/{len(results)} bestått, snitt-score {avg:.0%}")
    print(f"{'=' * 70}\n")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Test klassifisering")
    parser.add_argument(
        "--validate",
        help='JSON-array med klassifiserte IDer, f.eks. \'["lov:pbl§20-5"]\'',
    )
    parser.add_argument(
        "--case", type=int,
        help="Testcase-indeks (0-basert) å validere mot",
    )
    parser.add_argument(
        "--show-context", action="store_true",
        help="Vis paragraf-konteksten som LLM-en skal bruke",
    )
    parser.add_argument(
        "--show-cases", action="store_true",
        help="Vis alle testcases med forventede paragrafer",
    )
    args = parser.parse_args()

    if args.show_context:
        context, valid_ids = classification_context()
        print(context)
        print(f"\n--- {len(valid_ids)} gyldige paragraf-IDer ---")
        return

    if args.show_cases:
        print("\nTestcases for klassifisering:\n")
        for i, tc in enumerate(TEST_CASES):
            print(f"  {i:2d}. {tc['question']}")
            print(f"      Forventet:  {tc['expected']}")
            if tc.get("acceptable"):
                print(f"      Akseptabelt: {tc['acceptable']}")
            print()
        return

    if args.validate is not None:
        classified = parse_classification(args.validate)
        if args.case is not None:
            tc = TEST_CASES[args.case]
            result = validate_classification(classified, tc)
            run_report([result])
        else:
            print(f"Parsed: {classified}")
            print("Bruk --case N for å validere mot en testcase")
        return

    # Default: show all cases and verify they resolve in hypergraph
    hg = HypergraphQuery()
    print("\nVerifiserer at alle forventede paragrafer finnes i hypergrafen...\n")

    all_ok = True
    for i, tc in enumerate(TEST_CASES):
        all_ids = tc["expected"] + tc.get("acceptable", [])
        for sid in all_ids:
            result = hg.lookup_section(sid)
            if not result:
                print(f"  FEIL: {sid} (case {i}) finnes ikke i hypergrafen!")
                all_ok = False

    if all_ok:
        print("  Alle paragrafer validert OK.\n")

    print("Testcases klare for evaluering.")
    print("Bruk --show-cases for å se alle, --show-context for paragraf-listen.\n")


if __name__ == "__main__":
    main()
