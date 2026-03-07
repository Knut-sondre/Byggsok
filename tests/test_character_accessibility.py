#!/usr/bin/env python3
"""
Tilgjengelighetstester for informasjon i hypergrafen.

Tester hvor lett/vanskelig det er for en agent å finne og bruke
informasjonen i databasen. Rangerer informasjon etter tilgjengelighet
på flere dimensjoner:

1. Paragraf-dekning: Paragrafer uten dokumenter (usynlige hull)
2. Dokument-tilgjengelighet: Hvor mange veier fører til hvert dokument?
3. Tekst-søkbarhet: Har dokumenter nok tekst for keyword-søk?
4. Tema-dekning: Dokumenter/paragrafer uten tema-tags
5. Begreps-dekning: Dokumenter uten begreps-koblinger
6. Kryssreferanse-oppløsning: Uløste referanser (blindveier)
7. Spesialtegn-håndtering: § æøå – i søk og oppslag
8. Relasjonstype-tilgang: Informasjon kun tilgjengelig via svake relasjoner
9. Isolerte noder: Noder uten noen kanter
10. Dybde-tilgjengelighet: Informasjon som krever flere hopp

Bruk:
    python tests/test_character_accessibility.py
    python tests/test_character_accessibility.py --verbose
    python tests/test_character_accessibility.py --dimension NAVN
    python tests/test_character_accessibility.py --report

Dimensjoner: dekning, soekbarhet, tema, begrep, kryssref,
             spesialtegn, relasjoner, isolerte, dybde
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from byggsok.hypergraph_query import HypergraphQuery


# ──────────────────────────────────────────────────────────────
#  Hjelpefunksjoner
# ──────────────────────────────────────────────────────────────

def _trunc(text: str, maxlen: int = 70) -> str:
    return text[:maxlen] + "…" if len(text) > maxlen else text


def _score_label(score: float) -> str:
    """Menneskelesbar tilgjengelighetsvurdering."""
    if score >= 0.8:
        return "GOD"
    elif score >= 0.5:
        return "MIDDELS"
    elif score >= 0.2:
        return "SVAK"
    else:
        return "KRITISK"


# ──────────────────────────────────────────────────────────────
#  Dimensjon 1: Paragraf-dekning
# ──────────────────────────────────────────────────────────────

def test_section_coverage(hg: HypergraphQuery, verbose: bool = False) -> dict:
    """Finner paragrafer uten dokumenter — agenten kan ikke svare om disse."""
    results = {"dimension": "dekning", "label": "Paragraf-dekning"}

    laws = ["pbl", "sak10", "tek17"]
    total_sections = 0
    sections_without_docs = []
    sections_with_few_docs = []  # 1-2 dokumenter

    for law in laws:
        sections = hg.sections_for_law(law)
        for sec in sections:
            total_sections += 1
            sec_id = sec["id"]
            doc_count = len(hg._paragraph_index.get(sec_id, []))

            if doc_count == 0:
                sections_without_docs.append({
                    "id": sec_id,
                    "label": sec.get("label", sec.get("title", "?")),
                    "law": law,
                    "has_full_text": bool(sec.get("full_text")),
                })
            elif doc_count <= 2:
                sections_with_few_docs.append({
                    "id": sec_id,
                    "label": sec.get("label", sec.get("title", "?")),
                    "law": law,
                    "doc_count": doc_count,
                })

    coverage_score = 1.0 - (len(sections_without_docs) / max(total_sections, 1))

    results["total_sections"] = total_sections
    results["without_docs"] = len(sections_without_docs)
    results["with_few_docs"] = len(sections_with_few_docs)
    results["coverage_score"] = round(coverage_score, 3)
    results["assessment"] = _score_label(coverage_score)

    # Mest kritiske: paragrafer uten dokumenter OG uten fulltext
    blind_spots = [s for s in sections_without_docs if not s["has_full_text"]]
    results["blind_spots"] = len(blind_spots)

    if verbose:
        results["sections_without_docs"] = sections_without_docs
        results["sections_with_few_docs"] = sections_with_few_docs[:20]
        results["blind_spots_detail"] = blind_spots

    return results


# ──────────────────────────────────────────────────────────────
#  Dimensjon 2: Dokument-tilgjengelighet (antall inngangsveier)
# ──────────────────────────────────────────────────────────────

def test_document_reachability(hg: HypergraphQuery, verbose: bool = False) -> dict:
    """Måler hvor mange veier som fører til hvert dokument.

    Et dokument med mange inngangsveier (flere paragrafer, temaer, begreper)
    er lett å finne. Et dokument med bare én vei er sårbart.
    """
    results = {"dimension": "soekbarhet", "label": "Dokument-tilgjengelighet"}

    doc_paths: dict[str, dict] = {}

    for doc_node in hg.nodes_of_type("document"):
        doc_id = doc_node["id"]
        edge = hg._edges_by_doc.get(doc_id, {})

        sections = edge.get("sections", [])
        themes = edge.get("themes", [])
        concepts = edge.get("concepts", [])
        xrefs = edge.get("cross_references", [])

        path_count = len(sections) + len(themes) + len(concepts) + len(xrefs)
        has_snippet = bool(doc_node.get("text_snippet", "").strip())
        has_label = bool(doc_node.get("label", "").strip())

        doc_paths[doc_id] = {
            "id": doc_id,
            "label": _trunc(doc_node.get("label", "?")),
            "sections": len(sections),
            "themes": len(themes),
            "concepts": len(concepts),
            "cross_refs": len(xrefs),
            "total_paths": path_count,
            "has_snippet": has_snippet,
            "has_label": has_label,
            "searchable_text_len": len(
                (doc_node.get("label", "") + " " + doc_node.get("text_snippet", "")).strip()
            ),
        }

    total_docs = len(doc_paths)

    # Kategorisere
    single_path = [d for d in doc_paths.values() if d["total_paths"] <= 1]
    few_paths = [d for d in doc_paths.values() if 2 <= d["total_paths"] <= 3]
    well_connected = [d for d in doc_paths.values() if d["total_paths"] >= 5]

    avg_paths = sum(d["total_paths"] for d in doc_paths.values()) / max(total_docs, 1)

    results["total_documents"] = total_docs
    results["single_path_docs"] = len(single_path)
    results["few_paths_docs"] = len(few_paths)
    results["well_connected_docs"] = len(well_connected)
    results["avg_paths_per_doc"] = round(avg_paths, 2)
    results["reachability_score"] = round(1.0 - (len(single_path) / max(total_docs, 1)), 3)
    results["assessment"] = _score_label(results["reachability_score"])

    if verbose:
        results["least_reachable"] = sorted(single_path, key=lambda d: d["total_paths"])[:20]

    return results


# ──────────────────────────────────────────────────────────────
#  Dimensjon 3: Tekst-søkbarhet
# ──────────────────────────────────────────────────────────────

def test_text_searchability(hg: HypergraphQuery, verbose: bool = False) -> dict:
    """Tester om dokumenter har nok tekst til at keyword-søk fungerer."""
    results = {"dimension": "soekbarhet_tekst", "label": "Tekst-søkbarhet"}

    docs_no_snippet = []
    docs_short_snippet = []
    docs_no_label = []
    snippet_lengths = []

    for doc_node in hg.nodes_of_type("document"):
        label = doc_node.get("label", "")
        snippet = doc_node.get("text_snippet", "")
        total_text = (label + " " + snippet).strip()

        snippet_lengths.append(len(total_text))

        if not snippet.strip():
            docs_no_snippet.append({
                "id": doc_node["id"],
                "label": _trunc(label) if label else "(ingen label)",
                "source": doc_node.get("source", "?"),
            })
        elif len(snippet) < 50:
            docs_short_snippet.append({
                "id": doc_node["id"],
                "label": _trunc(label),
                "snippet_len": len(snippet),
            })

        if not label.strip():
            docs_no_label.append(doc_node["id"])

    total = len(snippet_lengths)
    searchable = sum(1 for l in snippet_lengths if l >= 50)

    results["total_documents"] = total
    results["no_snippet"] = len(docs_no_snippet)
    results["short_snippet"] = len(docs_short_snippet)
    results["no_label"] = len(docs_no_label)
    results["avg_text_length"] = round(sum(snippet_lengths) / max(total, 1), 1)
    results["median_text_length"] = sorted(snippet_lengths)[total // 2] if total else 0
    results["searchability_score"] = round(searchable / max(total, 1), 3)
    results["assessment"] = _score_label(results["searchability_score"])

    if verbose:
        results["docs_no_snippet"] = docs_no_snippet[:20]
        results["docs_short_snippet"] = docs_short_snippet[:20]

    return results


# ──────────────────────────────────────────────────────────────
#  Dimensjon 4: Tema-dekning
# ──────────────────────────────────────────────────────────────

def test_theme_coverage(hg: HypergraphQuery, verbose: bool = False) -> dict:
    """Tester hvilke dokumenter og paragrafer som mangler tema-tags."""
    results = {"dimension": "tema", "label": "Tema-dekning"}

    # Dokumenter uten tema
    docs_no_theme = []
    total_docs = 0
    for doc_node in hg.nodes_of_type("document"):
        total_docs += 1
        edge = hg._edges_by_doc.get(doc_node["id"], {})
        if not edge.get("themes"):
            docs_no_theme.append({
                "id": doc_node["id"],
                "label": _trunc(doc_node.get("label", "?")),
                "source": doc_node.get("source", "?"),
            })

    # Paragrafer uten tema (verken edge-basert eller detected)
    sections_no_theme = []
    total_sections = 0
    for sec_node in hg.nodes_of_type("law_section"):
        total_sections += 1
        sec_id = sec_node["id"]

        # Sjekk detected_themes på noden
        has_detected = bool(sec_node.get("detected_themes"))

        # Sjekk tema via edges
        edges = hg._edges_by_section.get(sec_id, [])
        has_edge_theme = any(e.get("themes") for e in edges)

        if not has_detected and not has_edge_theme:
            sections_no_theme.append({
                "id": sec_id,
                "label": sec_node.get("label", sec_node.get("title", "?")),
            })

    # Tema-distribusjon
    theme_dist = hg.theme_distribution()
    underused_themes = {k: v for k, v in theme_dist.items() if v <= 3}

    doc_coverage = 1.0 - (len(docs_no_theme) / max(total_docs, 1))
    sec_coverage = 1.0 - (len(sections_no_theme) / max(total_sections, 1))

    results["total_documents"] = total_docs
    results["docs_without_theme"] = len(docs_no_theme)
    results["total_sections"] = total_sections
    results["sections_without_theme"] = len(sections_no_theme)
    results["total_themes"] = len(theme_dist)
    results["underused_themes"] = len(underused_themes)
    results["doc_theme_score"] = round(doc_coverage, 3)
    results["section_theme_score"] = round(sec_coverage, 3)
    results["combined_score"] = round((doc_coverage + sec_coverage) / 2, 3)
    results["assessment"] = _score_label(results["combined_score"])

    if verbose:
        results["docs_no_theme_detail"] = docs_no_theme[:20]
        results["sections_no_theme_detail"] = sections_no_theme[:20]
        results["underused_themes_detail"] = underused_themes
        results["theme_distribution"] = theme_dist

    return results


# ──────────────────────────────────────────────────────────────
#  Dimensjon 5: Begreps-dekning
# ──────────────────────────────────────────────────────────────

def test_concept_coverage(hg: HypergraphQuery, verbose: bool = False) -> dict:
    """Tester begreps-dekning — dokumenter uten noen konsept-koblinger."""
    results = {"dimension": "begrep", "label": "Begreps-dekning"}

    docs_no_concept = []
    total_docs = 0

    for doc_node in hg.nodes_of_type("document"):
        total_docs += 1
        edge = hg._edges_by_doc.get(doc_node["id"], {})
        if not edge.get("concepts"):
            docs_no_concept.append({
                "id": doc_node["id"],
                "label": _trunc(doc_node.get("label", "?")),
                "source": doc_node.get("source", "?"),
            })

    # Begreps-distribusjon
    concept_counts: Counter = Counter()
    for concept_id, edges in hg._edges_by_concept.items():
        node = hg.node(concept_id)
        label = node["label"] if node else concept_id
        concept_counts[label] = len(edges)

    orphan_concepts = [c for c, count in concept_counts.items() if count <= 1]

    coverage = 1.0 - (len(docs_no_concept) / max(total_docs, 1))

    results["total_documents"] = total_docs
    results["docs_without_concepts"] = len(docs_no_concept)
    results["total_concepts"] = len(concept_counts)
    results["orphan_concepts"] = len(orphan_concepts)
    results["concept_score"] = round(coverage, 3)
    results["assessment"] = _score_label(coverage)

    if verbose:
        results["docs_no_concept_detail"] = docs_no_concept[:20]
        results["orphan_concepts_detail"] = orphan_concepts
        results["top_concepts"] = dict(concept_counts.most_common(15))

    return results


# ──────────────────────────────────────────────────────────────
#  Dimensjon 6: Kryssreferanse-oppløsning
# ──────────────────────────────────────────────────────────────

def test_cross_reference_resolution(hg: HypergraphQuery, verbose: bool = False) -> dict:
    """Tester hvor mange kryssreferanser som er uløste (blindveier)."""
    results = {"dimension": "kryssref", "label": "Kryssreferanse-oppløsning"}

    total_refs = 0
    resolved_refs = 0
    unresolved_refs = 0
    unresolved_list = []

    for edge in hg._raw.get("hyperedges", []):
        xrefs = edge.get("cross_references", [])
        for xr in xrefs:
            total_refs += 1
            if xr.startswith("dok:") and xr in hg._nodes_by_id:
                resolved_refs += 1
            else:
                unresolved_refs += 1
                if len(unresolved_list) < 50:
                    unresolved_list.append({
                        "ref": xr,
                        "from_doc": edge.get("document", "?"),
                    })

    resolution_rate = resolved_refs / max(total_refs, 1)

    results["total_cross_refs"] = total_refs
    results["resolved"] = resolved_refs
    results["unresolved"] = unresolved_refs
    results["resolution_rate"] = round(resolution_rate, 3)
    results["assessment"] = _score_label(resolution_rate)

    if verbose:
        results["unresolved_detail"] = unresolved_list

    return results


# ──────────────────────────────────────────────────────────────
#  Dimensjon 7: Spesialtegn-håndtering
# ──────────────────────────────────────────────────────────────

def test_special_character_handling(hg: HypergraphQuery, verbose: bool = False) -> dict:
    """Tester at spesialtegn (§, æøå, –) ikke hindrer oppslag og søk."""
    results = {"dimension": "spesialtegn", "label": "Spesialtegn-håndtering"}

    tests_passed = 0
    tests_failed = 0
    failures = []

    # Test 1: § i paragraf-oppslag
    section_tests = [
        ("29-4", "lov:pbl§29-4"),
        ("pbl§29-4", "lov:pbl§29-4"),
        ("sak10§4-1", "lov:sak10§4-1"),
        ("tek17§6-4", "lov:tek17§6-4"),
    ]
    for input_id, expected_id in section_tests:
        resolved = hg._resolve_section_id(input_id)
        if resolved == expected_id:
            tests_passed += 1
        else:
            tests_failed += 1
            failures.append(f"§-oppslag: '{input_id}' → '{resolved}' (forventet '{expected_id}')")

    # Test 2: Oppslag med § i node-id
    node = hg.node("lov:pbl§29-4")
    if node:
        tests_passed += 1
    else:
        tests_failed += 1
        failures.append("Direkte node-oppslag med § feilet: lov:pbl§29-4")

    # Test 3: Søk med norske tegn
    norwegian_searches = [
        ("dispensasjon", True),   # Standard norsk
        ("søknad", True),         # ø
        ("utnyttelse", True),     # Standard
        ("nærmere", True),        # æ
        ("oppføring", True),      # ø
        ("høyde", True),          # ø
        ("å bygge", True),        # å
    ]
    for term, should_find in norwegian_searches:
        hits = hg.search(text=term)
        found = len(hits) > 0
        if found == should_find:
            tests_passed += 1
        else:
            tests_failed += 1
            failures.append(f"Norsk søk: '{term}' ga {len(hits)} treff (forventet {'treff' if should_find else 'ingen'})")

    # Test 4: Tema-oppslag med bindestrek
    theme_tests = [
        "avstand-hovedregel",
        "unntak-soknadsplikt",
        "grad-av-utnytting",
        "ulovlighetsoppfoelging",  # oe-form
    ]
    for theme in theme_tests:
        result = hg.lookup_theme(theme)
        if result:
            tests_passed += 1
        else:
            tests_failed += 1
            failures.append(f"Tema-oppslag: '{theme}' ikke funnet")

    # Test 5: Dokumenter med spesialtegn i label — kan de søkes?
    special_char_docs = []
    search_failures = []
    for doc in hg.nodes_of_type("document"):
        label = doc.get("label", "")
        # Finn dokumenter med «» (guillemets), – (en-dash), § i label
        if any(c in label for c in "«»–§"):
            special_char_docs.append(doc["id"])

    # Test at en-dash ikke blokkerer søk
    # Prøv å søke med vanlig bindestrek der en-dash brukes
    docs_with_endash = [d for d in hg.nodes_of_type("document") if "–" in d.get("label", "")]
    if docs_with_endash:
        sample = docs_with_endash[0]
        label = sample.get("label", "")
        # Trekk ut et ord etter –
        parts = label.split("–")
        if len(parts) > 1:
            search_word = parts[1].strip().split()[0] if parts[1].strip() else ""
            if search_word and len(search_word) > 3:
                hits = hg.search(text=search_word)
                if hits:
                    tests_passed += 1
                else:
                    tests_failed += 1
                    search_failures.append(f"Søk etter '{search_word}' (fra en-dash label) ga 0 treff")

    total_tests = tests_passed + tests_failed
    score = tests_passed / max(total_tests, 1)

    results["total_tests"] = total_tests
    results["passed"] = tests_passed
    results["failed"] = tests_failed
    results["docs_with_special_chars"] = len(special_char_docs)
    results["docs_with_endash"] = len(docs_with_endash)
    results["special_char_score"] = round(score, 3)
    results["assessment"] = _score_label(score)

    if verbose or failures:
        results["failures"] = failures
        results["search_failures"] = search_failures

    return results


# ──────────────────────────────────────────────────────────────
#  Dimensjon 8: Relasjonstype-tilgang
# ──────────────────────────────────────────────────────────────

def test_relation_type_access(hg: HypergraphQuery, verbose: bool = False) -> dict:
    """Analyserer relasjonstyper — dokumenter kun tilgjengelig via svake relasjoner.

    Svake relasjoner (refererer, relatert) gir 0 poeng i rangeringen,
    så dokumenter KUN knyttet via slike er effektivt usynlige ved
    resolve_question_ranked().
    """
    results = {"dimension": "relasjoner", "label": "Relasjonstype-tilgang"}

    STRONG = {"tolker", "hjemmel", "utfyller", "veileder", "anvender", "forarbeid-til"}
    WEAK = {"refererer", "relatert"}

    relation_counts = Counter()
    docs_only_weak = []
    docs_only_strong = []

    for edge in hg._raw.get("hyperedges", []):
        doc_id = edge.get("document", "")
        relations = set()
        for sec in edge.get("sections", []):
            if isinstance(sec, dict):
                relations.add(sec.get("relation", "refererer"))
            else:
                relations.add("refererer")

        for rel in relations:
            relation_counts[rel] += 1

        has_strong = bool(relations & STRONG)
        has_weak = bool(relations & WEAK)

        if has_weak and not has_strong:
            doc_node = hg.node(doc_id)
            if doc_node:
                docs_only_weak.append({
                    "id": doc_id,
                    "label": _trunc(doc_node.get("label", "?")),
                    "relations": sorted(relations),
                })
        elif has_strong and not has_weak:
            docs_only_strong.append(doc_id)

    total_docs_with_edges = sum(1 for _ in hg._raw.get("hyperedges", []))
    strong_ratio = 1.0 - (len(docs_only_weak) / max(total_docs_with_edges, 1))

    results["total_edges"] = total_docs_with_edges
    results["relation_distribution"] = dict(relation_counts.most_common())
    results["docs_only_weak_relations"] = len(docs_only_weak)
    results["docs_only_strong_relations"] = len(docs_only_strong)
    results["relation_score"] = round(strong_ratio, 3)
    results["assessment"] = _score_label(strong_ratio)

    if verbose:
        results["docs_only_weak_detail"] = docs_only_weak[:20]

    return results


# ──────────────────────────────────────────────────────────────
#  Dimensjon 9: Isolerte noder
# ──────────────────────────────────────────────────────────────

def test_isolated_nodes(hg: HypergraphQuery, verbose: bool = False) -> dict:
    """Finner noder uten noen kanter — fullstendig utilgjengelige via graf-traversering."""
    results = {"dimension": "isolerte", "label": "Isolerte noder"}

    # Samle alle noder som deltar i kanter
    connected_ids: set[str] = set()
    for edge in hg._raw.get("hyperedges", []):
        connected_ids.add(edge.get("document", ""))
        for sec in edge.get("sections", []):
            sec_id = sec["id"] if isinstance(sec, dict) else sec
            connected_ids.add(sec_id)
        for t in edge.get("themes", []):
            connected_ids.add(t)
        for c in edge.get("concepts", []):
            connected_ids.add(c)

    # Også kapitler med sections
    for chapter in hg.nodes_of_type("chapter"):
        if chapter.get("sections"):
            connected_ids.add(chapter["id"])
            for sec_id in chapter["sections"]:
                connected_ids.add(sec_id)

    # Sjekk paragraph_index
    for sec_id, doc_ids in hg._paragraph_index.items():
        connected_ids.add(sec_id)
        connected_ids.update(doc_ids)

    isolated: dict[str, list] = defaultdict(list)
    total_nodes = 0
    for node in hg._raw.get("nodes", []):
        total_nodes += 1
        if node["id"] not in connected_ids:
            isolated[node["type"]].append({
                "id": node["id"],
                "label": _trunc(node.get("label", node.get("title", "?"))),
            })

    total_isolated = sum(len(v) for v in isolated.values())
    isolation_rate = total_isolated / max(total_nodes, 1)

    results["total_nodes"] = total_nodes
    results["isolated_nodes"] = total_isolated
    results["isolated_by_type"] = {k: len(v) for k, v in isolated.items()}
    results["isolation_rate"] = round(isolation_rate, 4)
    results["connectivity_score"] = round(1.0 - isolation_rate, 3)
    results["assessment"] = _score_label(1.0 - isolation_rate)

    if verbose:
        results["isolated_detail"] = dict(isolated)

    return results


# ──────────────────────────────────────────────────────────────
#  Dimensjon 10: Dybde-tilgjengelighet (multi-hopp)
# ──────────────────────────────────────────────────────────────

def test_depth_accessibility(hg: HypergraphQuery, verbose: bool = False) -> dict:
    """Tester informasjon som kun er tilgjengelig gjennom indirekte kjeder.

    Simulerer vanskeligheten for en agent: fra et spørsmål, gjennom
    paragraf-klassifisering, til relevante dokumenter. Noen dokumenter
    krever 2-3 hopp.
    """
    results = {"dimension": "dybde", "label": "Dybde-tilgjengelighet"}

    # Mål: for hvert dokument, hva er minimalt antall hopp fra en paragraf?
    doc_min_hops: dict[str, int] = {}

    for doc_node in hg.nodes_of_type("document"):
        doc_id = doc_node["id"]
        edge = hg._edges_by_doc.get(doc_id, {})

        sections = edge.get("sections", [])
        if sections:
            # Direkte koblet til paragraf(er) → 1 hopp
            doc_min_hops[doc_id] = 1
        else:
            # Ikke direkte koblet. Kan den nås via paragraph_index?
            found_in_index = False
            for sec_id, doc_ids in hg._paragraph_index.items():
                if doc_id in doc_ids:
                    found_in_index = True
                    break
            if found_in_index:
                doc_min_hops[doc_id] = 1
            else:
                # Sjekk om den kan nås via kryssreferanser (2 hopp)
                found_via_xref = False
                for other_edge in hg._raw.get("hyperedges", []):
                    xrefs = other_edge.get("cross_references", [])
                    if doc_id in xrefs:
                        found_via_xref = True
                        break
                if found_via_xref:
                    doc_min_hops[doc_id] = 2
                else:
                    # Sjekk keyword-søk (3 hopp — krever at agenten gjetter søkeord)
                    has_text = bool(
                        doc_node.get("text_snippet", "").strip() or
                        doc_node.get("label", "").strip()
                    )
                    doc_min_hops[doc_id] = 3 if has_text else 99  # 99 = utilgjengelig

    total = len(doc_min_hops)
    hop_dist = Counter(doc_min_hops.values())

    direct = hop_dist.get(1, 0)
    two_hop = hop_dist.get(2, 0)
    three_hop = hop_dist.get(3, 0)
    unreachable = hop_dist.get(99, 0)

    # Vektet score: direkte=1.0, 2-hopp=0.5, 3-hopp=0.2, utilgjengelig=0
    weighted = (direct * 1.0 + two_hop * 0.5 + three_hop * 0.2) / max(total, 1)

    results["total_documents"] = total
    results["direct_access"] = direct
    results["two_hop_access"] = two_hop
    results["three_hop_access"] = three_hop
    results["unreachable"] = unreachable
    results["hop_distribution"] = dict(hop_dist)
    results["depth_score"] = round(weighted, 3)
    results["assessment"] = _score_label(weighted)

    if verbose:
        # Vis de vanskeligst tilgjengelige dokumentene
        hard_to_reach = [
            {"id": did, "hops": hops, "label": _trunc(hg.node(did).get("label", "?") if hg.node(did) else "?")}
            for did, hops in doc_min_hops.items()
            if hops >= 3
        ]
        results["hard_to_reach"] = sorted(hard_to_reach, key=lambda x: -x["hops"])[:20]

    return results


# ──────────────────────────────────────────────────────────────
#  Sammenfattende rapport
# ──────────────────────────────────────────────────────────────

def run_all_tests(verbose: bool = False) -> list[dict]:
    """Kjører alle dimensjonstester og returnerer resultater."""
    hg = HypergraphQuery()

    tests = [
        test_section_coverage,
        test_document_reachability,
        test_text_searchability,
        test_theme_coverage,
        test_concept_coverage,
        test_cross_reference_resolution,
        test_special_character_handling,
        test_relation_type_access,
        test_isolated_nodes,
        test_depth_accessibility,
    ]

    results = []
    for test_fn in tests:
        result = test_fn(hg, verbose=verbose)
        results.append(result)

    return results


def print_report(results: list[dict], verbose: bool = False):
    """Skriver ut en tilgjengelighetsrapport."""
    print("\n" + "=" * 70)
    print("  TILGJENGELIGHETSRAPPORT — Byggsok Hypergraf")
    print("  Rangering av informasjonstilgjengelighet for agenter")
    print("=" * 70)

    # Sorter etter score (lavest først = mest kritisk)
    score_key = {
        "dekning": "coverage_score",
        "soekbarhet": "reachability_score",
        "soekbarhet_tekst": "searchability_score",
        "tema": "combined_score",
        "begrep": "concept_score",
        "kryssref": "resolution_rate",
        "spesialtegn": "special_char_score",
        "relasjoner": "relation_score",
        "isolerte": "connectivity_score",
        "dybde": "depth_score",
    }

    scored = []
    for r in results:
        dim = r["dimension"]
        key = score_key.get(dim, "score")
        score = r.get(key, 0)
        scored.append((score, r))

    scored.sort(key=lambda x: x[0])

    print("\n  RANGERING (lavest tilgjengelighet først):\n")
    print(f"  {'Nr':<4} {'Dimensjon':<30} {'Score':<8} {'Vurdering':<10}")
    print(f"  {'─' * 4} {'─' * 30} {'─' * 8} {'─' * 10}")

    for i, (score, r) in enumerate(scored, 1):
        label = r["label"]
        assessment = r["assessment"]
        print(f"  {i:<4} {label:<30} {score:<8.3f} {assessment:<10}")

    # Detaljert gjennomgang
    print(f"\n{'─' * 70}")
    print("  DETALJERT GJENNOMGANG")
    print(f"{'─' * 70}")

    for score, r in scored:
        dim = r["dimension"]
        print(f"\n  ▸ {r['label']} (score: {score:.3f} — {r['assessment']})")

        if dim == "dekning":
            print(f"    {r['total_sections']} paragrafer totalt")
            print(f"    {r['without_docs']} uten dokumenter")
            print(f"    {r['with_few_docs']} med bare 1-2 dokumenter")
            print(f"    {r['blind_spots']} helt blinde (ingen docs OG ingen fulltext)")

        elif dim == "soekbarhet":
            print(f"    {r['total_documents']} dokumenter totalt")
            print(f"    {r['single_path_docs']} med kun 1 inngangssti")
            print(f"    {r['few_paths_docs']} med 2-3 stier")
            print(f"    {r['well_connected_docs']} godt koblet (5+)")
            print(f"    Gjennomsnitt: {r['avg_paths_per_doc']} stier per dokument")

        elif dim == "soekbarhet_tekst":
            print(f"    {r['total_documents']} dokumenter totalt")
            print(f"    {r['no_snippet']} uten text_snippet")
            print(f"    {r['short_snippet']} med kort snippet (<50 tegn)")
            print(f"    {r['no_label']} uten label")
            print(f"    Gj.snitt tekstlengde: {r['avg_text_length']} tegn")

        elif dim == "tema":
            print(f"    {r['docs_without_theme']}/{r['total_documents']} dokumenter uten tema")
            print(f"    {r['sections_without_theme']}/{r['total_sections']} paragrafer uten tema")
            print(f"    {r['underused_themes']} temaer med ≤3 dokumenter")

        elif dim == "begrep":
            print(f"    {r['docs_without_concepts']}/{r['total_documents']} dokumenter uten begreper")
            print(f"    {r['orphan_concepts']} begreper med kun 1 kobling")

        elif dim == "kryssref":
            print(f"    {r['total_cross_refs']} kryssreferanser totalt")
            print(f"    {r['resolved']} løst, {r['unresolved']} uløst")

        elif dim == "spesialtegn":
            print(f"    {r['total_tests']} tester: {r['passed']} OK, {r['failed']} feilet")
            if r.get("failures"):
                for f in r["failures"]:
                    print(f"    ✗ {f}")

        elif dim == "relasjoner":
            print(f"    {r['docs_only_weak_relations']} dokumenter kun via svake relasjoner")
            print(f"    Relasjonsdistribusjon: {r['relation_distribution']}")

        elif dim == "isolerte":
            print(f"    {r['isolated_nodes']}/{r['total_nodes']} noder er isolerte")
            if r.get("isolated_by_type"):
                for t, c in r["isolated_by_type"].items():
                    print(f"      {t}: {c}")

        elif dim == "dybde":
            print(f"    {r['direct_access']} direkte tilgjengelig (1 hopp)")
            print(f"    {r['two_hop_access']} via kryssreferanse (2 hopp)")
            print(f"    {r['three_hop_access']} kun via keyword-søk (3 hopp)")
            print(f"    {r['unreachable']} utilgjengelige")

        # Vis detaljer i verbose
        if verbose:
            detail_keys = [k for k in r if k.endswith("_detail") or k == "failures"]
            for dk in detail_keys:
                data = r[dk]
                if isinstance(data, list) and data:
                    print(f"\n    Eksempler ({dk}):")
                    for item in data[:10]:
                        if isinstance(item, dict):
                            print(f"      - {item.get('id', item.get('ref', '?'))}: {item.get('label', '')}")
                        else:
                            print(f"      - {item}")

    # Oppsummering
    avg_score = sum(s for s, _ in scored) / len(scored)
    print(f"\n{'=' * 70}")
    print(f"  SAMLET TILGJENGELIGHETSSCORE: {avg_score:.3f} ({_score_label(avg_score)})")
    print(f"{'=' * 70}")

    critical = [r for s, r in scored if s < 0.5]
    if critical:
        print(f"\n  KRITISKE DIMENSJONER ({len(critical)} stk):")
        for r in critical:
            print(f"    ✗ {r['label']}: {r['assessment']}")

    print()


# ──────────────────────────────────────────────────────────────
#  Hovedprogram
# ──────────────────────────────────────────────────────────────

def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Tilgjengelighetstester for Byggsok-hypergrafen"
    )
    parser.add_argument("--verbose", "-v", action="store_true",
                        help="Vis detaljer for alle dimensjoner")
    parser.add_argument("--dimension", "-d", type=str,
                        help="Kjør bare én dimensjon")
    parser.add_argument("--report", action="store_true",
                        help="Generer full rapport")
    parser.add_argument("--json", action="store_true",
                        help="Output som JSON")
    args = parser.parse_args()

    if args.dimension:
        dim_map = {
            "dekning": test_section_coverage,
            "soekbarhet": test_document_reachability,
            "soekbarhet_tekst": test_text_searchability,
            "tema": test_theme_coverage,
            "begrep": test_concept_coverage,
            "kryssref": test_cross_reference_resolution,
            "spesialtegn": test_special_character_handling,
            "relasjoner": test_relation_type_access,
            "isolerte": test_isolated_nodes,
            "dybde": test_depth_accessibility,
        }
        test_fn = dim_map.get(args.dimension)
        if not test_fn:
            print(f"Ukjent dimensjon: {args.dimension}")
            print(f"Tilgjengelige: {', '.join(dim_map.keys())}")
            sys.exit(1)

        hg = HypergraphQuery()
        result = test_fn(hg, verbose=True)

        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print(f"\n  {result['label']} — {result['assessment']}")
            print(f"  {'─' * 40}")
            for k, v in result.items():
                if k not in ("dimension", "label", "assessment") and not k.endswith("_detail"):
                    print(f"  {k}: {v}")
            # Detaljer
            for k, v in result.items():
                if k.endswith("_detail"):
                    print(f"\n  {k}:")
                    if isinstance(v, list):
                        for item in v[:15]:
                            if isinstance(item, dict):
                                print(f"    {item.get('id', '?')}: {item.get('label', '')}")
                            else:
                                print(f"    {item}")
                    elif isinstance(v, dict):
                        for sk, sv in list(v.items())[:15]:
                            print(f"    {sk}: {sv}")
        return

    results = run_all_tests(verbose=args.verbose)

    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        print_report(results, verbose=args.verbose)


if __name__ == "__main__":
    main()
