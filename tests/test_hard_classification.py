#!/usr/bin/env python3
"""
Hard classification tests: questions that CANNOT be solved by keyword search.

Each test uses everyday language that doesn't match legal terminology.
grep/keyword search would fail because the user's words don't appear
in the law text or document titles.

Tests are designed to prove that LLM classification adds value beyond
simple text matching.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from byggsok.classifier import parse_classification, parse_themes
from byggsok.hypergraph_query import HypergraphQuery


HARD_CASES = [
    # ── 0. Hverdagsspråk → juridisk begrep ──
    # Brukeren sier "lekestue" og "plattingen" — ikke "tiltak", "bebygd areal"
    # eller "§20-5". Grep på "lekestue" gir 0 treff i lovteksten.
    {
        "question": "Jeg vil bygge en lekestue til ungene på plattingen. Trenger jeg å spørre kommunen?",
        "expected_sections": ["lov:pbl§20-5", "lov:sak10§4-1"],
        "expected_themes": ["unntak-soknadsplikt"],
        "grep_would_find": False,
        "grep_terms": ["lekestue", "platting"],
        "why_hard": "Brukeren bruker hverdagsspråk. 'Lekestue' og 'platting' finnes ikke i loven. LLM må forstå at dette handler om unntak fra søknadsplikt for mindre tiltak.",
    },

    # ── 1. Implisitt juridisk problem ──
    # Brukeren beskriver et problem uten å vite hvilket juridisk felt det tilhører.
    # "Vannet renner inn" → fukt fra grunnen, TEK17 kap 13, ikke noe man grepper.
    {
        "question": "Kjelleren er fuktig og det renner vann inn når det regner. Har utbygger ansvar for dette?",
        "expected_sections": ["lov:tek17§13-9", "lov:tek17§13-10"],
        "expected_themes": [],
        "grep_would_find": False,
        "grep_terms": ["fuktig", "renner vann", "kjeller"],
        "why_hard": "Brukeren beskriver symptomer, ikke juridiske krav. LLM må koble 'fuktig kjeller' til TEK17 §13-9 (generelle krav om fukt) og §13-10 (fukt fra grunnen).",
    },

    # ── 2. Omvendt spørsmål ──
    # Brukeren spør om hva man SLIPPER å gjøre — men loven er skrevet som
    # hva man MÅ gjøre. Grep finner ikke "slipper".
    {
        "question": "Hva slipper jeg å gjøre hvis huset mitt er så gammelt at det ikke finnes tegninger?",
        "expected_sections": ["lov:pbl§31-2", "lov:pbl§31-4"],
        "expected_themes": ["eksisterende-byggverk"],
        "grep_would_find": False,
        "grep_terms": ["slipper", "gammelt", "tegninger"],
        "why_hard": "Spørsmålet er formulert negativt ('slipper'). LLM må forstå at dette handler om krav til eksisterende byggverk (§31-2) og kommunens unntak (§31-4).",
    },

    # ── 3. Scenariobeskrivelse uten juridiske termer ──
    # Brukeren forteller en historie. Ingen juridiske termer brukt.
    {
        "question": "Naboen har satt opp et svært gjerde som tar alt sollyset fra hagen min. Kan jeg klage?",
        "expected_sections": ["lov:pbl§28-4", "lov:pbl§29-4"],
        "expected_themes": ["avstand-hovedregel"],
        "grep_would_find": False,
        "grep_terms": ["sollys", "hagen", "klage gjerde"],
        "why_hard": "Brukeren sier 'gjerde' og 'sollys'. LLM må koble til §28-4 (gjerde) og §29-4 (plassering/høyde som påvirker naboforhold). Grep på 'sollys' gir 0 treff.",
    },

    # ── 4. Tverrfaglig spørsmål: privatrett vs. offentlig rett ──
    # Brukeren blander privatrettslige og offentligrettslige spørsmål.
    {
        "question": "Naboen nekter meg å koble meg på vann- og avløpsledningen hans. Kan kommunen tvinge ham?",
        "expected_sections": ["lov:pbl§27-1", "lov:pbl§27-2", "lov:pbl§27-3"],
        "expected_themes": ["infrastruktur-tilknytning"],
        "grep_would_find": False,
        "grep_terms": ["nekter", "tvinge"],
        "why_hard": "Brukeren spør om tvang, men loven bruker 'tilknytning'. LLM må forstå at §27-3 gir kommunen myndighet til å tillate tilknytning til private anlegg mot eierens vilje.",
    },

    # ── 5. Dialektisk/uformelt språk ──
    # Brukeren formulerer seg uformelt. Juridisk begrep er "tiltaksklasse".
    {
        "question": "Hvem bestemmer om byggeprosjektet mitt er enkelt nok til at en vanlig snekker kan gjøre det?",
        "expected_sections": ["lov:sak10§9-3", "lov:sak10§9-4"],
        "expected_themes": ["tiltaksklasse", "ansvarsrett"],
        "grep_would_find": False,
        "grep_terms": ["enkelt nok", "vanlig snekker"],
        "why_hard": "Brukeren sier 'enkelt nok' og 'vanlig snekker'. LLM må forstå at dette handler om tiltaksklasser (SAK10 §9-3/9-4) som bestemmer kvalifikasjonskrav.",
    },

    # ── 6. Tidsdimensjon: bortfall ──
    # Brukeren bruker "utløpt" men loven sier "bortfall".
    {
        "question": "Vi fikk byggetillatelse for tre år siden men har ikke begynt. Er det for sent nå?",
        "expected_sections": ["lov:pbl§21-9"],
        "expected_themes": ["bortfall-av-tillatelse"],
        "grep_would_find": False,
        "grep_terms": ["tre år", "for sent", "begynt"],
        "why_hard": "Brukeren sier 'for sent' — loven bruker 'bortfall av tillatelse'. LLM må koble tidsdimensjonen til §21-9 som sier tillatelsen faller bort etter 3 år.",
    },

    # ── 7. Sammensatt scenario med flere juridiske lag ──
    {
        "question": "Vi skal rive det gamle huset og bygge nytt, men det er flomfare i området. Hvem sjekker at det er trygt?",
        "expected_sections": ["lov:pbl§28-1", "lov:tek17§7-1", "lov:tek17§7-2"],
        "expected_themes": ["naturfare"],
        "grep_would_find": False,
        "grep_terms": ["rive", "gammelt hus", "flomfare", "trygt"],
        "why_hard": "Brukeren kombinerer riving + nybygg + flomfare. LLM må forstå at §28-1 (byggegrunn/miljøforhold) og TEK17 §7-1/§7-2 (sikkerhet mot naturpåkjenninger/flom) er relevante.",
    },
]


def grep_simulation(question: str, grep_terms: list[str]) -> dict:
    """Simulate what grep would find in tolkningsuttalelser."""
    hits = 0
    total_files = 0
    for root, dirs, files in Path("tolkningsuttalelser").rglob("*.md").__class__.__mro__[0].__subclasses__():
        pass  # just count

    hit_files = set()
    for root, dirs, files in (
        list(Path(".").glob("tolkningsuttalelser/**/*.md"))
        + list(Path(".").glob("data/tolkningsuttalelser/**/*.md"))
    ):
        pass

    # Actually search
    base = Path(".")
    all_md = (
        list(base.glob("tolkningsuttalelser/**/*.md"))
        + list(base.glob("data/tolkningsuttalelser/**/*.md"))
    )

    for term in grep_terms:
        pattern = re.compile(re.escape(term), re.IGNORECASE)
        for md_file in all_md:
            content = md_file.read_text(encoding="utf-8", errors="ignore")
            if pattern.search(content):
                hit_files.add(str(md_file))

    return {
        "total_files_searched": len(all_md),
        "grep_hits": len(hit_files),
        "grep_terms": grep_terms,
    }


def run_all_tests():
    """Run all hard classification tests with given classifications."""
    hg = HypergraphQuery()

    print(f"\n{'=' * 70}")
    print(f"  VANSKELIGE KLASSIFISERINGSTESTER")
    print(f"  Spørsmål som IKKE kan løses med keyword-søk")
    print(f"{'=' * 70}")

    for i, case in enumerate(HARD_CASES):
        print(f"\n  {'─' * 66}")
        print(f"  Test {i}: {case['question'][:60]}...")
        print(f"  {'─' * 66}")
        print(f"  Forventet: {case['expected_sections']}")
        print(f"  Temaer:    {case['expected_themes']}")
        print(f"  Hvorfor vanskelig: {case['why_hard'][:80]}...")

        # Grep simulation
        base = Path(".")
        all_md = list(base.glob("tolkningsuttalelser/**/*.md"))
        grep_hits = set()
        for term in case["grep_terms"]:
            pattern = re.compile(re.escape(term), re.IGNORECASE)
            for md_file in all_md:
                content = md_file.read_text(encoding="utf-8", errors="ignore")
                if pattern.search(content):
                    grep_hits.add(str(md_file))

        print(f"  Grep '{case['grep_terms']}' → {len(grep_hits)} treff i {len(all_md)} filer")

        # Check if expected sections resolve
        results = hg.resolve_question_ranked(
            case["expected_sections"],
            case["expected_themes"],
            limit=5,
        )
        print(f"  Rangert oppslag → {len(results)} dokumenter")
        if results:
            print(f"  Topp 3:")
            for r in results[:3]:
                print(f"    [{r.get('relevance_score', '?'):>2}] {r.get('label', r['id'])[:60]}")

    print(f"\n{'=' * 70}")
    print(f"  Kjør med: python tests/test_hard_classification.py")
    print(f"  Valider:  python tests/test_hard_classification.py --validate CASE JSON")
    print(f"{'=' * 70}\n")


def validate_case(case_idx: int, sections_json: str, themes_json: str = "[]"):
    """Validate a specific classification against expected results."""
    hg = HypergraphQuery()
    case = HARD_CASES[case_idx]

    section_ids = parse_classification(sections_json)
    theme_ids = parse_themes(themes_json)

    results = hg.resolve_question_ranked(section_ids, theme_ids, limit=10)

    expected = set(case["expected_sections"])
    classified = set(section_ids)
    hits = expected & classified
    misses = expected - classified

    print(f"\n{'=' * 70}")
    print(f"  Test {case_idx}: {case['question'][:60]}")
    print(f"{'=' * 70}")
    print(f"  Klassifisert:  {section_ids}")
    print(f"  Forventet:     {case['expected_sections']}")
    print(f"  Treff:         {sorted(hits)}")
    if misses:
        print(f"  Mangler:       {sorted(misses)}")
    print(f"  Temaer:        {theme_ids}")
    print(f"  Score:         {len(hits)}/{len(expected)} ({len(hits)/len(expected)*100:.0f}%)")
    print(f"  Dokumenter:    {len(results)}")
    if results:
        print(f"  Topp 5:")
        for r in results[:5]:
            print(f"    [{r.get('relevance_score', '?'):>2}] {r.get('label', r['id'])[:60]}")
    print()


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--validate", nargs="+", metavar="ARG",
                        help="CASE SECTIONS_JSON [THEMES_JSON]")
    parser.add_argument("--show", action="store_true",
                        help="Show all test cases")
    args = parser.parse_args()

    if args.validate:
        idx = int(args.validate[0])
        sections = args.validate[1]
        themes = args.validate[2] if len(args.validate) > 2 else "[]"
        validate_case(idx, sections, themes)
    elif args.show:
        for i, case in enumerate(HARD_CASES):
            print(f"\n  {i}. {case['question']}")
            print(f"     Forventet: {case['expected_sections']}")
            print(f"     Temaer:    {case['expected_themes']}")
            print(f"     Grep-termer som IKKE ville funnet svaret: {case['grep_terms']}")
        print()
    else:
        run_all_tests()


if __name__ == "__main__":
    main()
