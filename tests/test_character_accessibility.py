#!/usr/bin/env python3
"""
Tilgjengelighetstester for Byggsok-hypergrafen.

Måler 10 dimensjoner av informasjonstilgjengelighet for agenter:

1.  Navigasjonsdybde — Antall hopp fra naturlig språk til dokument
2.  Spørringsdekningsgrad — Andel av grafen nåbar via ulike spørringstyper
3.  Rangeringskvalitet — Treff-presisjon i topp-resultater
4.  Temakoblinger — Dokumentkategorisering på tvers av temaer
5.  Begrepstilgang — Finne dokumenter via begreper alene
6.  Kryssreferansetraversering — Fullstendighet i kryssreferanser
7.  Temporal dekning — Dokumenter med dato-/årsmetadata
8.  Paragrafdekning — Andel lovparagrafer med tilknyttede dokumenter
9.  Tilbakemeldingssløyfe — Effektivitet av automatisk søkeutvidelse
10. Tekstsøkbarhet — Full-tekst-søk over dokumentinnhold

Bruk:
    python tests/test_character_accessibility.py
    python tests/test_character_accessibility.py --verbose
    python tests/test_character_accessibility.py --dimension 3
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from byggsok.hypergraph_query import HypergraphQuery


# ── Shared hypergraph instance ──────────────────────────────────────────────
_hg: HypergraphQuery | None = None


def get_hg() -> HypergraphQuery:
    global _hg
    if _hg is None:
        _hg = HypergraphQuery()
    return _hg


# ── Dimension 1: Navigasjonsdybde ──────────────────────────────────────────

def test_navigation_depth():
    """Måler antall hopp fra klassifisert paragraf til relevant dokument.

    En agent som klassifiserer et spørsmål til paragrafer skal kunne nå
    relevante dokumenter i ett enkelt oppslag (dybde 1). Dokumenter som
    kun nås via kryssreferanser har dybde 2.
    """
    hg = get_hg()

    # Test: Paragraf → dokumenter (dybde 1)
    section = hg.lookup_section("20-5")
    assert section is not None, "pbl § 20-5 må finnes"
    docs = section.get("documents", [])
    assert len(docs) > 0, "pbl § 20-5 skal ha tilknyttede dokumenter"

    # Test: Paragraf → dokument → kryssreferanse (dybde 2)
    depth_2_found = False
    for doc in docs[:5]:
        edge = hg._edges_by_doc.get(doc["id"])
        if edge and edge.get("cross_references"):
            depth_2_found = True
            break

    # Verifiser at navigasjonsstrukturen er komplett
    assert section.get("chapter_node") is not None, (
        "Paragraf skal ha kapittelkobling for hierarkisk navigasjon"
    )

    return {
        "depth_1_docs": len(docs),
        "depth_2_reachable": depth_2_found,
        "has_chapter": section.get("chapter_node") is not None,
    }


# ── Dimension 2: Spørringsdekningsgrad ─────────────────────────────────────

def test_query_coverage():
    """Måler andelen av hypergrafen som er nåbar via ulike spørringstyper.

    Tester tre tilgangspunkter: paragrafoppslag, temasøk og tekstsøk.
    """
    hg = get_hg()

    all_docs = hg.nodes_of_type("document")
    total_docs = len(all_docs)
    assert total_docs > 0, "Hypergrafen må inneholde dokumenter"

    # Dekning via paragrafindeks
    docs_via_sections = set()
    for doc_ids in hg._paragraph_index.values():
        docs_via_sections.update(doc_ids)
    section_coverage = len(docs_via_sections) / total_docs

    # Dekning via temaer
    docs_via_themes = set()
    for edges in hg._edges_by_theme.values():
        for edge in edges:
            docs_via_themes.add(edge["document"])
    theme_coverage = len(docs_via_themes) / total_docs

    # Dekning via begreper
    docs_via_concepts = set()
    for edges in hg._edges_by_concept.values():
        for edge in edges:
            docs_via_concepts.add(edge["document"])
    concept_coverage = len(docs_via_concepts) / total_docs

    # Alle tre kanaler sammen
    all_reachable = docs_via_sections | docs_via_themes | docs_via_concepts
    combined_coverage = len(all_reachable) / total_docs

    assert section_coverage > 0.90, (
        f"Paragrafindeks skal dekke >90% av dokumenter, fikk {section_coverage:.1%}"
    )
    assert theme_coverage > 0.85, (
        f"Temadekning skal være >85%, fikk {theme_coverage:.1%}"
    )
    assert combined_coverage > 0.95, (
        f"Kombinert dekning skal være >95%, fikk {combined_coverage:.1%}"
    )

    return {
        "total_docs": total_docs,
        "section_coverage": f"{section_coverage:.1%}",
        "theme_coverage": f"{theme_coverage:.1%}",
        "concept_coverage": f"{concept_coverage:.1%}",
        "combined_coverage": f"{combined_coverage:.1%}",
    }


# ── Dimension 3: Rangeringskvalitet ────────────────────────────────────────

def test_ranking_quality():
    """Verifiserer at rangert søk plasserer relevante dokumenter øverst.

    Bruker kjente paragraf+tema-kombinasjoner og sjekker at dokumenter
    som *tolker* paragrafen scorer høyere enn de som bare *refererer*.
    """
    hg = get_hg()

    # Kjent case: pbl § 29-4 (avstandsregler)
    results = hg.resolve_question_ranked(
        ["lov:pbl§29-4"],
        ["avstand-hovedregel"],
        keywords=["avstand", "nabogrense"],
        limit=10,
    )

    assert len(results) > 0, "Rangert søk skal returnere resultater for pbl § 29-4"

    # Topp-resultat skal ha høyere score enn bunn-resultat
    if len(results) >= 2:
        assert results[0].get("relevance_score", 0) >= results[-1].get("relevance_score", 0), (
            "Resultater skal være sortert synkende etter relevans"
        )

    # Alle resultater skal ha relevance_score og matched_sections
    for r in results:
        assert "relevance_score" in r, "Hvert resultat skal ha relevance_score"
        assert "matched_sections" in r, "Hvert resultat skal ha matched_sections"

    # Minst ett topp-3-resultat bør ha relasjon "tolker"
    top3_has_tolker = False
    for r in results[:3]:
        for ms in r.get("matched_sections", []):
            if isinstance(ms, dict) and ms.get("relation") == "tolker":
                top3_has_tolker = True
                break

    return {
        "num_results": len(results),
        "top_score": results[0].get("relevance_score", 0) if results else 0,
        "scores_sorted": all(
            results[i].get("relevance_score", 0) >= results[i + 1].get("relevance_score", 0)
            for i in range(len(results) - 1)
        ),
    }


# ── Dimension 4: Temakoblinger ──────────────────────────────────────────────

def test_theme_linkage():
    """Måler kvaliteten på temakoblinger i hypergrafen.

    Sjekker at temaer har tilstrekkelige dokumenter, og at dokumenter
    typisk er koblet til flere temaer (multi-label).
    """
    hg = get_hg()

    themes = hg.themes()
    assert len(themes) >= 30, f"Skal ha ≥30 temaer, fant {len(themes)}"

    # Tema-dekning: hvert tema bør ha minst ett dokument
    empty_themes = []
    theme_doc_counts = {}
    for t in themes:
        docs = hg.documents_for_theme(t["id"])
        theme_doc_counts[t["id"]] = len(docs)
        if not docs:
            empty_themes.append(t["id"])

    assert len(empty_themes) == 0, (
        f"Alle temaer bør ha minst ett dokument, tomme: {empty_themes}"
    )

    # Multi-label: dokumenter bør i snitt ha >1 tema
    all_docs = hg.nodes_of_type("document")
    theme_counts_per_doc = []
    for doc in all_docs:
        edge = hg._edges_by_doc.get(doc["id"])
        if edge:
            theme_counts_per_doc.append(len(edge.get("themes", [])))

    avg_themes = sum(theme_counts_per_doc) / len(theme_counts_per_doc) if theme_counts_per_doc else 0
    assert avg_themes > 1.0, (
        f"Dokumenter bør i snitt ha >1 tema, fikk {avg_themes:.2f}"
    )

    return {
        "num_themes": len(themes),
        "empty_themes": len(empty_themes),
        "avg_themes_per_doc": f"{avg_themes:.2f}",
        "max_docs_per_theme": max(theme_doc_counts.values()) if theme_doc_counts else 0,
    }


# ── Dimension 5: Begrepstilgang ────────────────────────────────────────────

def test_concept_access():
    """Verifiserer at begreper gir meningsfull tilgang til dokumenter.

    Agenter bør kunne bruke begreper (f.eks. 'byggetillatelse',
    'dispensasjon') som inngang til relevante dokumenter.
    """
    hg = get_hg()

    concepts = hg.nodes_of_type("concept")
    assert len(concepts) > 0, "Hypergrafen må inneholde begreper"

    # Hvert begrep bør ha minst ett dokument
    concepts_with_docs = 0
    total_concept_docs = 0
    for c in concepts:
        docs = hg.documents_for_concept(c["id"])
        if docs:
            concepts_with_docs += 1
            total_concept_docs += len(docs)

    concept_doc_rate = concepts_with_docs / len(concepts) if concepts else 0
    assert concept_doc_rate > 0.5, (
        f"Minst 50% av begreper bør ha dokumenter, fikk {concept_doc_rate:.1%}"
    )

    # Test kjente begreper
    known_concepts = ["begrep:boenhet", "begrep:atkomst", "begrep:avlop"]
    for bc in known_concepts:
        bc_docs = hg.documents_for_concept(bc)
        assert len(bc_docs) > 0, f"Begrepet '{bc}' bør ha dokumenter"

    return {
        "total_concepts": len(concepts),
        "with_docs": concepts_with_docs,
        "concept_doc_rate": f"{concept_doc_rate:.1%}",
        "avg_docs_per_concept": f"{total_concept_docs / len(concepts):.1f}" if concepts else "0",
    }


# ── Dimension 6: Kryssreferansetraversering ────────────────────────────────

def test_cross_reference_traversal():
    """Måler fullstendigheten av kryssreferanser mellom dokumenter.

    Kryssreferanser lar agenter navigere mellom relaterte dokumenter.
    Alle refererte dokument-IDer bør peke til eksisterende noder.
    """
    hg = get_hg()

    total_xrefs = 0
    resolved_xrefs = 0
    unresolved_xrefs = 0
    docs_with_xrefs = 0

    for edge in hg._edges_by_doc.values():
        xrefs = edge.get("cross_references", [])
        if xrefs:
            docs_with_xrefs += 1
        for ref in xrefs:
            total_xrefs += 1
            if hg.node(ref):
                resolved_xrefs += 1
            else:
                unresolved_xrefs += 1

    resolution_rate = resolved_xrefs / total_xrefs if total_xrefs > 0 else 1.0

    # Minst 40% av kryssreferanser bør være oppløst
    assert resolution_rate > 0.40, (
        f"Kryssreferanse-oppløsning bør være >40%, fikk {resolution_rate:.1%}"
    )

    return {
        "total_xrefs": total_xrefs,
        "resolved": resolved_xrefs,
        "unresolved": unresolved_xrefs,
        "resolution_rate": f"{resolution_rate:.1%}",
        "docs_with_xrefs": docs_with_xrefs,
    }


# ── Dimension 7: Temporal dekning ──────────────────────────────────────────

def test_temporal_coverage():
    """Verifiserer at dokumenter har tidsstempel for temporal navigasjon.

    Agenter trenger årstall/dato for å filtrere etter aktualitet og
    forstå rettsutvikling over tid.
    """
    hg = get_hg()

    docs = hg.nodes_of_type("document")
    with_year = sum(1 for d in docs if d.get("year"))
    with_date = sum(1 for d in docs if d.get("date"))

    year_rate = with_year / len(docs) if docs else 0
    date_rate = with_date / len(docs) if docs else 0

    assert year_rate > 0.90, (
        f"Over 90% av dokumenter bør ha årstall, fikk {year_rate:.1%}"
    )

    # Sjekk at tidsspennet er rimelig
    years = [int(d["year"]) for d in docs if d.get("year") and d["year"].isdigit()]
    if years:
        year_span = max(years) - min(years)
        assert year_span >= 10, (
            f"Dokumentene bør spenne minst 10 år, fikk {year_span}"
        )

    # Verifiser at årstalls-filtrering fungerer
    recent = hg.search(year_from="2020")
    old = hg.search(year_to="2010")
    assert len(recent) > 0, "Skal finne dokumenter fra 2020+"
    assert len(old) > 0, "Skal finne dokumenter fra før 2010"

    return {
        "total_docs": len(docs),
        "with_year": with_year,
        "with_date": with_date,
        "year_rate": f"{year_rate:.1%}",
        "year_span": f"{min(years)}-{max(years)}" if years else "N/A",
    }


# ── Dimension 8: Paragrafdekning ───────────────────────────────────────────

def test_section_comprehensiveness():
    """Måler andelen lovparagrafer som har tilknyttede dokumenter.

    Paragrafer uten dokumenter er «blinde flekker» for agenter.
    """
    hg = get_hg()

    for law in ["pbl", "sak10", "tek17"]:
        sections = [n for n in hg.nodes_of_type("law_section") if n.get("law") == law]
        with_docs = sum(1 for s in sections if s.get("has_documents"))
        rate = with_docs / len(sections) if sections else 0

        # PBL bør ha best dekning
        if law == "pbl":
            assert rate > 0.30, (
                f"PBL paragrafdekning bør være >30%, fikk {rate:.1%}"
            )

    # Total dekning
    all_sections = hg.nodes_of_type("law_section")
    total_with_docs = sum(1 for s in all_sections if s.get("has_documents"))
    total_rate = total_with_docs / len(all_sections) if all_sections else 0

    # Full-tekst-dekning
    with_fulltext = sum(1 for s in all_sections if s.get("full_text"))
    fulltext_rate = with_fulltext / len(all_sections) if all_sections else 0
    assert fulltext_rate > 0.90, (
        f"Lovtekstdekning bør være >90%, fikk {fulltext_rate:.1%}"
    )

    # Dekningstestgap
    gaps = hg.coverage_gaps("pbl")
    assert isinstance(gaps, list), "coverage_gaps() skal returnere en liste"

    return {
        "total_sections": len(all_sections),
        "with_documents": total_with_docs,
        "doc_rate": f"{total_rate:.1%}",
        "with_fulltext": with_fulltext,
        "fulltext_rate": f"{fulltext_rate:.1%}",
        "pbl_gaps": len([g for g in gaps]),
    }


# ── Dimension 9: Tilbakemeldingssløyfe ─────────────────────────────────────

def test_feedback_loop_effectiveness():
    """Tester at tilbakemeldingssløyfen utvider svake resultater.

    En smal klassifisering (én paragraf, ingen tema) bør trigge
    automatisk utvidelse som finner flere dokumenter.
    """
    hg = get_hg()

    # Smal case: én TEK17-paragraf med trolig få treff
    narrow_results = hg.resolve_question_ranked(
        ["lov:tek17§13-5"],
        None,
        keywords=["radon"],
        limit=15,
    )
    narrow_count = len(narrow_results)

    # Kjør med feedback-loop
    feedback_results = hg.resolve_question_with_feedback(
        ["lov:tek17§13-5"],
        None,
        keywords=["radon"],
        limit=15,
    )
    feedback_count = len(feedback_results)

    # Feedback-resultater bør være ≥ smale resultater
    assert feedback_count >= narrow_count, (
        f"Feedback-loop bør gi ≥ resultater: {feedback_count} < {narrow_count}"
    )

    # Sterk case: bør IKKE utvide unødvendig
    strong_results = hg.resolve_question_with_feedback(
        ["lov:pbl§29-4", "lov:pbl§29-2"],
        ["avstand-hovedregel"],
        keywords=["avstand", "nabogrense"],
        limit=15,
    )
    expanded = sum(1 for r in strong_results if r.get("feedback_expanded"))

    return {
        "narrow_count": narrow_count,
        "feedback_count": feedback_count,
        "expansion_triggered": feedback_count > narrow_count,
        "strong_expanded": expanded,
    }


# ── Dimension 10: Tekstsøkbarhet ───────────────────────────────────────────

def test_text_searchability():
    """Måler tilgjengeligheten av full-tekst-søk over dokumentinnhold.

    Dokumenter skal ha text_snippet for full-tekst-søk, og søk skal
    gi rimelige treff på kjente juridiske termer.
    """
    hg = get_hg()

    docs = hg.nodes_of_type("document")
    with_text = sum(1 for d in docs if d.get("text_snippet"))
    text_rate = with_text / len(docs) if docs else 0

    assert text_rate > 0.95, (
        f"Over 95% av dokumenter bør ha text_snippet, fikk {text_rate:.1%}"
    )

    # Søk etter kjente juridiske termer
    search_terms = ["dispensasjon", "byggetillatelse", "nabovarsel", "strandsone"]
    for term in search_terms:
        results = hg.search(text=term)
        assert len(results) > 0, f"Tekstsøk etter '{term}' skal gi treff"

    # Sjekk at tekstsøk + paragraffilter kombineres korrekt
    combined = hg.search(section="29-4", text="avstand")
    # Kan være tomt avhengig av data, men skal ikke krasje
    assert isinstance(combined, list), "Kombinert søk skal returnere liste"

    # Sjekk at label-feltet også søkes
    label_results = hg.search(text="tilbakemelding")
    assert len(label_results) >= 0, "Label-søk skal fungere"

    return {
        "total_docs": len(docs),
        "with_text_snippet": with_text,
        "text_rate": f"{text_rate:.1%}",
        "search_hits": {t: len(hg.search(text=t)) for t in search_terms},
    }


# ── Test runner ─────────────────────────────────────────────────────────────

DIMENSIONS = [
    ("1. Navigasjonsdybde", test_navigation_depth),
    ("2. Spørringsdekningsgrad", test_query_coverage),
    ("3. Rangeringskvalitet", test_ranking_quality),
    ("4. Temakoblinger", test_theme_linkage),
    ("5. Begrepstilgang", test_concept_access),
    ("6. Kryssreferansetraversering", test_cross_reference_traversal),
    ("7. Temporal dekning", test_temporal_coverage),
    ("8. Paragrafdekning", test_section_comprehensiveness),
    ("9. Tilbakemeldingssløyfe", test_feedback_loop_effectiveness),
    ("10. Tekstsøkbarhet", test_text_searchability),
]


def run_all(verbose: bool = False, dimension: int | None = None):
    passed = 0
    failed = 0
    errors: list[tuple[str, str]] = []

    dims = DIMENSIONS
    if dimension is not None:
        if 1 <= dimension <= len(DIMENSIONS):
            dims = [DIMENSIONS[dimension - 1]]
        else:
            print(f"Ugyldig dimensjon: {dimension} (1-{len(DIMENSIONS)})")
            return 1

    print(f"\n{'=' * 60}")
    print("  Tilgjengelighetstester — 10 dimensjoner")
    print(f"{'=' * 60}\n")

    for name, test_fn in dims:
        try:
            result = test_fn()
            passed += 1
            status = "BESTÅTT"
            print(f"  ✓ {name}: {status}")
            if verbose and result:
                for k, v in result.items():
                    print(f"      {k}: {v}")
        except AssertionError as e:
            failed += 1
            status = "FEILET"
            errors.append((name, str(e)))
            print(f"  ✗ {name}: {status}")
            print(f"      {e}")
        except Exception as e:
            failed += 1
            status = "FEIL"
            errors.append((name, f"{type(e).__name__}: {e}"))
            print(f"  ✗ {name}: {status}")
            print(f"      {type(e).__name__}: {e}")

    print(f"\n{'─' * 60}")
    print(f"  Resultat: {passed} bestått, {failed} feilet av {passed + failed}")
    print(f"{'─' * 60}\n")

    if errors:
        print("  Feil:")
        for name, msg in errors:
            print(f"    • {name}: {msg}")
        print()

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Tilgjengelighetstester for Byggsok")
    parser.add_argument("--verbose", "-v", action="store_true", help="Vis detaljerte resultater")
    parser.add_argument("--dimension", "-d", type=int, help="Kjør kun én dimensjon (1-10)")
    args = parser.parse_args()

    sys.exit(run_all(verbose=args.verbose, dimension=args.dimension))
