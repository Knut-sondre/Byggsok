#!/usr/bin/env python3
"""
Deep classification tests: finding tolkningsuttalelser through indirect questions.

These tests verify that the classification pipeline can find specific
tolkningsuttalelser via questions that do NOT match the document's title
or summary, but instead target the deeper legal analysis buried within.

Each test case defines:
  - question: An indirect question targeting the hidden legal issue
  - target_doc: The specific tolkningsuttalelse that SHOULD be found
  - classification: The section IDs the LLM should classify to
  - explanation: Why this is a good deep-link test

Usage:
    python tests/test_deep_classification.py --show
    python tests/test_deep_classification.py --validate CASE_INDEX CLASSIFICATION_JSON

Example workflow for Claude Code:
    1. Read the question
    2. Classify to section IDs (using classification_context)
    3. Resolve sections and check if target_doc appears in the results
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from byggsok.classifier import classification_context, parse_classification
from byggsok.hypergraph_query import HypergraphQuery


DEEP_CASES = [
    # ── Case 0: Strandsone + teknisk installasjon på eksisterende bygg ──
    #
    # Tolkningsuttalelse: 23/5591-2
    # Tittel: "§ 29-4 – Om høydebegrensningene gjelder for oppføring av
    #          solcelleanlegg på flatt tak"
    #
    # Tittelen handler om HØYDEBEGRENSNINGER for solcelleanlegg.
    # Men uttalelsen inneholder en viktig avklaring om at:
    #   - §1-8 (strandsoneforbudet) gjelder for tekniske installasjoner
    #     på eksisterende bygg
    #   - Installasjon på flerbolig er alltid søknadspliktig (ikke innenfor
    #     én bruksenhet → SAK10 §4-1 bokstav e nr. 4 gjelder ikke)
    #   - Fasadeendring (§20-1 bokstav c) kan utløses av tak-installasjoner
    #
    # Spørsmålet nevner IKKE solceller, høyde eller §29-4.
    {
        "question": (
            "Gjelder byggeforbudet i 100-metersbeltet langs sjøen også for "
            "montering av tekniske installasjoner på taket av en eksisterende "
            "boligblokk?"
        ),
        "target_doc": "23_5591-2",
        "target_doc_label": (
            "§ 29-4 – Om høydebegrensningene gjelder for oppføring av "
            "solcelleanlegg på flatt tak"
        ),
        "classification": [
            "lov:pbl§1-8",      # Strandsoneforbudet — hovedtema i spørsmålet
            "lov:pbl§20-1",     # Søknadsplikt for installasjoner/fasadeendring
            "lov:sak10§4-1",    # Unntak for enkle installasjoner
        ],
        "also_acceptable": [
            "lov:pbl§20-2",     # Søknadspliktige tiltak
            "lov:pbl§31-2",     # Krav til eksisterende byggverk
            "lov:pbl§29-4",     # Høyde (men dette er det OPPLAGTE, ikke poenget)
        ],
        "why_indirect": (
            "Tittelen sier 'høydebegrensninger for solcelleanlegg'. "
            "Spørsmålet handler om strandsone + teknisk installasjon + "
            "flerbolig. Koblingen er at uttalelsen avklarer at §1-8 "
            "(strandsone) gjelder for alle tiltak etter §1-6, inkludert "
            "bygningstekniske installasjoner på eksisterende bygg."
        ),
        "key_paragraph_in_doc": (
            "«Bestemmelsen sier at alle tiltak etter pbl. § 1-6 første ledd, "
            "foruten fasadeendringer, ikke kan oppføres nærmere sjøen enn "
            "100 meter fra strandlinjen. Tiltak etter pbl. § 1-6 første ledd "
            "vil blant annet omfatte bygningstekniske installasjoner.»"
        ),
    },

    # ── Case 1: Forskriftshjemmel og legalitetsprinsippet ──
    #
    # Tolkningsuttalelse: 14/6631-7
    # Tittel: "§ 32-8 - Departementets svar på anmodning om omgjøring av
    #          Fylkesmannens opphevelse av vedtak om ileggelse av
    #          overtredelsesgebyr"
    #
    # Tittelen høres ut som en ren prosessuell klagesak om gebyr.
    # Men den dype juridiske vurderingen handler om:
    #   - Legalitetsprinsippet: Kan departementet fastsette EGNE
    #     handlingsnormer i SAK10 §16-1 som selvstendig hjemmel?
    #   - EMK artikkel 7 (lex certa / klarhetskravet)
    #   - Forskrifts gyldighet vs. lovhjemmel
    #   - Paralleller til strafferettslige sanksjoner
    #
    # Spørsmålet nevner IKKE omgjøring, fylkesmann, Oslo eller gebyr.
    {
        "question": (
            "Er byggesaksforskriftens regler om overtredelsesgebyr en "
            "selvstendig hjemmel for sanksjoner, eller må kommunen alltid "
            "vise til en spesifikk handlingsnorm i selve loven?"
        ),
        "target_doc": "14_6631-7",
        "target_doc_label": (
            "§ 32-8 - Departementets svar på anmodning om omgjøring av "
            "Fylkesmannens opphevelse av vedtak om ileggelse av "
            "overtredelsesgebyr"
        ),
        "classification": [
            "lov:pbl§32-8",     # Overtredelsesgebyr
            "lov:sak10§16-1",   # Forskriftens gebyrnormer
        ],
        "also_acceptable": [
            "lov:sak10§16-2",   # Utmåling
            "lov:pbl§32-1",     # Ulovlighetsoppfølging generelt
        ],
        "why_indirect": (
            "Tittelen er en prosessuell klagesak ('omgjøring av Fylkesmannens "
            "opphevelse'). Spørsmålet gjelder det prinsipielle: "
            "forskriftshjemmelens gyldighet og legalitetsprinsippet. "
            "Man ville aldri finne denne uttalelsen via keyword-søk på "
            "'selvstendig hjemmel' eller 'legalitetsprinsippet' — den "
            "dukker bare opp via §32-8 + SAK10 §16-1."
        ),
        "key_paragraph_in_doc": (
            "«Departementet er dermed av den oppfatning at Fylkesmannen går "
            "for langt i sin tolkning når det legges til grunn at "
            "departementet ikke har hjemmel til å vedta "
            "forskriftsbestemmelsen i SAK § 16-1, utover den delen som "
            "gjelder gebyrets størrelse.»"
        ),
    },

    # ── Case 2: Vindkraft, energilov og kommunalt dispensasjonsskjønn ──
    #
    # Tolkningsuttalelse: 21/790-3
    # Tittel: "§ 19-2 - Dispensasjonsbehandling av vindkraftsaker"
    #
    # Tittelen virker spesifikk for vindkraft.
    # Men det dype juridiske spørsmålet er mye bredere:
    #   - To-sporet behandlingssystem (energilov + plan- og bygningslov)
    #   - Unntak fra reguleringsplikt (§12-1 tredje ledd)
    #   - Unntak fra byggesaksbehandling (§20-6, SAK10 §4-3)
    #   - Forholdet mellom konsesjon og arealplan (§6-4)
    #   - Prinsippet om at dispensasjonsvilkårene ALLTID er oppfylt for
    #     konsesjonsgitte tiltak → kommunen trenger saklig grunn for å nekte
    #
    # Spørsmålet nevner IKKE vindkraft.
    {
        "question": (
            "Kan kommunen nekte dispensasjon fra arealplan for et tiltak "
            "som allerede har fått statlig konsesjon etter sektorlovgivning?"
        ),
        "target_doc": "21_790-3",
        "target_doc_label": (
            "§ 19-2 - Dispensasjonsbehandling av vindkraftsaker"
        ),
        "classification": [
            "lov:pbl§19-2",     # Dispensasjonsvedtaket
            "lov:pbl§19-1",     # Søknad om dispensasjon
            "lov:pbl§1-6",      # Tiltak (§1-6 andre ledd: ikke i strid med plan)
        ],
        "also_acceptable": [
            "lov:pbl§6-4",      # Statlig reguleringsplan
            "lov:pbl§20-6",     # Unntak for tiltak etter andre lover
            "lov:pbl§12-1",     # Reguleringsplan (unntak for energi)
            "lov:pbl§1-3",      # Tiltak unntatt fra loven
            "lov:sak10§4-3",    # Unntak fra byggesaksbehandling
        ],
        "why_indirect": (
            "Tittelen sier 'vindkraftsaker'. Spørsmålet handler generelt "
            "om forholdet mellom statlig konsesjon og kommunalt "
            "dispensasjonsskjønn. Uttalelsen er den eneste som avklarer "
            "at dispensasjonsvilkårene i §19-2 alltid anses oppfylt for "
            "konsesjonsgitte tiltak — et prinsipp som gjelder langt videre "
            "enn vindkraft."
        ),
        "key_paragraph_in_doc": (
            "«Det foreligger således en begrunnelse for at de materielle "
            "vilkårene for å gi dispensasjon alltid vil være tilstede for "
            "tiltak det er gitt konsesjon for etter energiloven. Og det er "
            "dermed opp til kommunens skjønn (diskresjonære skjønn) om "
            "dispensasjon skal innvilges. Kommunen må med andre ord ha en "
            "saklig grunn for ikke å dispensere.»"
        ),
    },
]


def verify_deep_case(
    hg: HypergraphQuery,
    case: dict,
    classified_ids: list[str],
) -> dict:
    """Check if a deep classification finds the target document."""
    results = hg.resolve_sections(classified_ids)

    # Collect all document IDs from the resolved sections
    found_doc_ids: set[str] = set()
    for section in results:
        for doc in section.get("documents", []):
            # Normalize document IDs for matching
            doc_id = doc.get("id", "")
            found_doc_ids.add(doc_id)
            # Also add short forms
            for suffix in [doc_id.split(":")[-1], doc_id.replace("dok:data:kdd-", "")]:
                found_doc_ids.add(suffix)

    target = case["target_doc"]
    # Check various ID formats
    found = any(
        target in did or target.replace("_", "-") in did or did.endswith(target)
        for did in found_doc_ids
    )

    return {
        "question": case["question"],
        "target_doc": target,
        "target_doc_label": case["target_doc_label"],
        "classified_to": classified_ids,
        "sections_resolved": len(results),
        "total_docs_in_sections": len(found_doc_ids),
        "target_found": found,
        "why_indirect": case["why_indirect"],
        "key_quote": case["key_paragraph_in_doc"],
    }


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Deep classification tests")
    parser.add_argument("--show", action="store_true", help="Show all test cases")
    parser.add_argument(
        "--validate", nargs=2, metavar=("CASE", "JSON"),
        help="Validate a classification: --validate 0 '[\"lov:pbl§1-8\", ...]'",
    )
    parser.add_argument(
        "--verify-links", action="store_true",
        help="Verify that target docs exist in the hypergraph sections",
    )
    args = parser.parse_args()

    if args.show:
        for i, case in enumerate(DEEP_CASES):
            print(f"\n{'=' * 70}")
            print(f"  CASE {i}: {case['target_doc_label'][:60]}...")
            print(f"{'=' * 70}")
            print(f"\n  Spørsmål (indirekte):")
            print(f"    «{case['question']}»")
            print(f"\n  Mål-dokument: {case['target_doc']}")
            print(f"  Forventet klassifisering: {case['classification']}")
            if case.get("also_acceptable"):
                print(f"  Også akseptabelt: {case['also_acceptable']}")
            print(f"\n  Hvorfor indirekte:")
            print(f"    {case['why_indirect']}")
            print(f"\n  Nøkkelsitat fra dokumentet:")
            print(f"    {case['key_paragraph_in_doc'][:200]}...")
        print()
        return

    if args.validate:
        idx = int(args.validate[0])
        classified = parse_classification(args.validate[1])
        case = DEEP_CASES[idx]
        hg = HypergraphQuery()
        result = verify_deep_case(hg, case, classified)

        status = "FUNNET" if result["target_found"] else "IKKE FUNNET"
        print(f"\n{'=' * 70}")
        print(f"  [{status}] Case {idx}")
        print(f"{'=' * 70}")
        print(f"  Spørsmål: {result['question']}")
        print(f"  Klassifisert til: {result['classified_to']}")
        print(f"  Paragrafer oppløst: {result['sections_resolved']}")
        print(f"  Dokumenter i treff: {result['total_docs_in_sections']}")
        print(f"  Mål-dokument ({result['target_doc']}): {status}")
        if not result["target_found"]:
            print(f"\n  Hvorfor dette er vanskelig:")
            print(f"    {result['why_indirect']}")
        print()
        return

    if args.verify_links:
        hg = HypergraphQuery()
        print("\nVerifiserer at mål-dokumenter finnes via forventede paragrafer...\n")
        for i, case in enumerate(DEEP_CASES):
            classified = parse_classification(json.dumps(case["classification"]))
            result = verify_deep_case(hg, case, classified)
            status = "OK" if result["target_found"] else "MANGLER"
            print(f"  [{status}] Case {i}: {case['target_doc']}")
            print(f"           via {classified} → {result['total_docs_in_sections']} docs")
            if not result["target_found"]:
                # Try with also_acceptable
                all_ids = classified + parse_classification(
                    json.dumps(case.get("also_acceptable", []))
                )
                result2 = verify_deep_case(hg, case, all_ids)
                if result2["target_found"]:
                    print(f"           FUNNET med utvidede paragrafer: {all_ids}")
                else:
                    print(f"           Ikke funnet selv med: {all_ids}")
        print()
        return

    # Default: show usage
    print("Bruk --show, --validate eller --verify-links")
    print("Se --help for detaljer.")


if __name__ == "__main__":
    main()
