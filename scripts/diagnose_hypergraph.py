#!/usr/bin/env python3
"""
Diagnose hypergraph coverage gaps.

Analyzes all law nodes in hypergraph.json to identify:
- Orphaned sections (0 hyperedges)
- Under-connected sections (1-2 hyperedges)
- Missing themes and concepts
- Cross-references extractable from full_text
- Suggested theme assignments for orphaned sections

Output: terminal report + tasks/hypergraph_diagnosis.json

Designed for repeated runs — pure read-only, no side effects on hypergraph.json.
"""

import json
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
HYPERGRAPH_FILE = BASE_DIR / "hypergraph.json"
OUTPUT_FILE = BASE_DIR / "tasks" / "hypergraph_diagnosis.json"

# === Regex patterns (reused from build_hypergraph.py) ===

RE_PARAGRAPH = re.compile(
    r"§\s*(\d{1,2}-\d{1,2})"
    r"(?:\s+(første|andre|tredje|fjerde|femte)\s+ledd)?"
    r"(?:\s+bokstav\s+([a-z])\)?)?"
)

RE_SAK10 = re.compile(
    r"(?:SAK(?:\s*10)?|byggesaksforskriften|forskrift\s+om\s+byggesak(?:er)?)"
    r"(?:\s*\(SAK\s*10?\))?"
    r"(?:\s+\d{1,2}\.\s*(?:januar|februar|mars|april|mai|juni|juli|august|"
    r"september|oktober|november|desember)\s+\d{4}\s+nr\.\s*\d+)?"
    r"\s*§\s*(\d{1,2}-\d{1,2})",
    re.IGNORECASE,
)

RE_TEK = re.compile(
    r"(?:TEK\s*\d{2}|byggteknisk\s+forskrift)"
    r"(?:\s*\(TEK\s*\d{2}\))?"
    r"\s*§\s*(\d{1,2}-\d{1,2})",
    re.IGNORECASE,
)

RE_NON_PBL_CONTEXT = re.compile(
    r"(?:SAK(?:\s*10)?|byggesaksforskriften|TEK\s*\d{2}|byggteknisk\s+forskrift|"
    r"forvaltningsloven|fvl\.|eierseksjonsloven|veglova|naturmangfoldloven|"
    r"jordskiftelova|friluftsloven|forurensningsloven|kulturminneloven|"
    r"havne-\s*og\s*farvannsloven|matrikkellova|grannelova|"
    r"forskrift\s+om\s+byggesak(?:er)?)"
    r"(?:\s*\(SAK\s*10?\))?"
    r"(?:\s+\d{1,2}\.\s*(?:januar|februar|mars|april|mai|juni|juli|august|"
    r"september|oktober|november|desember)\s+\d{4}\s+nr\.\s*\d+)?"
    r"\s*§",
    re.IGNORECASE,
)

# Additional patterns for cross-reference extraction from full_text
RE_SECTION_RANGE = re.compile(
    r"§§\s*(\d{1,2}-\d{1,2})\s*(?:og|til|,|–|-)\s*(\d{1,2}-\d{1,2})"
)
RE_JF_REF = re.compile(r"jf\.?\s*§+\s*(\d{1,2}-\d{1,2})")

# === Known concepts (from build_hypergraph.py) ===

KNOWN_CONCEPTS = {
    "bruksendring": r"\bbruksendring(?:en|er)?\b",
    "soknadsplikt": r"\bsøknadsplikt(?:en|ig|ige)?\b",
    "dispensasjon": r"\bdispensasjon(?:en|er|søknad)?\b",
    "ferdigattest": r"\bferdigattest(?:en|er)?\b",
    "midlertidig-brukstillatelse": r"\bmidlertidig(?:e)?\s+brukstillatelse\b",
    "tvangsmulkt": r"\btvangsmulkt(?:en|er)?\b",
    "overtredelsesgebyr": r"\bovertredelsesgebyr(?:et|ene)?\b",
    "tilbakeforing": r"\btilbakeføring(?:en)?\b",
    "nabovarsling": r"\bnabovars(?:el|ling)(?:en)?\b",
    "nabosamtykke": r"\bnabosamtykke(?:t)?\b",
    "tilsyn": r"\btilsyn(?:et|splikt|srapport)?\b",
    "ansvarsrett": r"\bansvarsrett(?:en)?\b",
    "selvbygger": r"\bselvbygger(?:en|e)?\b",
    "fradeling": r"\bfradeling(?:en|er|ssak)?\b",
    "grensejustering": r"\bgrensejustering(?:en)?\b",
    "terrenginngrep": r"\bterrenginngrep(?:et|ene)?\b",
    "stottemur": r"\bstøttemur(?:en|er)?\b",
    "boenhet": r"\bboenhet(?:en|er)?\b",
    "hybel": r"\bhybel(?:en|er|leilighet)?\b",
    "brannsikkerhet": r"\bbrann(?:sikkerhet|celle|krav)\b",
    "naturfare": r"\bnaturfare(?:r)?\b",
    "kvikkleire": r"\bkvikkleire\b",
    "flom": r"\bflom(?:fare|vurdering|sone)?\b",
    "ras": r"\b(?:skred|ras)(?:fare|sikring|vurdering)?\b",
    "strandsone": r"\bstrandsone(?:n|r)?\b|100-meters?beltet",
    "estetikk": r"\bestetik(?:k|ken)\b|visuelle?\s+kvalitet",
    "gesimshojde": r"\bgesimshøyde(?:n)?\b",
    "utnyttingsgrad": r"\butnyttingsgrad(?:en)?\b",
    "bya": r"\bBYA\b|bebygd\s+areal",
    "bra": r"\bBRA\b|bruksareal(?:et)?\b",
    "plankrav": r"\bplankrav(?:et)?\b",
    "rekkefolgekrav": r"\brekkefølgekrav(?:et)?\b",
    "utbyggingsavtale": r"\butbyggingsavtale(?:r|n)?\b",
    "gebyr": r"\bgebyr(?:et|ene|fastsettelse)?\b",
    "garasje": r"\bgarasje(?:n|r)?\b",
    "bod": r"\bbod(?:en|er)\b",
    "levegg": r"\blevegg(?:en|er)?\b",
    "flytebrygge": r"\bflytebrygge(?:n|r)?\b",
    "campingvogn": r"\bcampingvogn(?:en|er)?\b",
    "husbaat": r"\bhusbåt(?:en|er)?\b",
    "atkomst": r"\b(?:atkomst|tilkomst)(?:en|veg|vei)?\b",
    "vannforsyning": r"\bvannforsyning(?:en)?\b",
    "avlop": r"\bavløp(?:s(?:anlegg|vann|ledning))?\b",
    "va-anlegg": r"\bVA-anlegg\b|vann-?\s*og\s*avløp",
    "bortfall-tillatelse": r"\bbortfall\b.*\btillatelse\b",
    "enkeltvedtak": r"\benkeltvedtak(?:et)?\b",
    "forvaltningsrett": r"\bforvaltnings(?:loven|rett(?:en)?)\b",
    "privatrettslig": r"\bprivatrettslig(?:e)?\s+forhold\b",
    "eksisterende-byggverk": r"\beksisterende\s+(?:bygg(?:verk|ning)?|bebyggelse)\b",
    "tekniske-krav": r"\btekniske\s+krav\b",
    "samordningsplikt": r"\bsamordningsplikt(?:en)?\b",
    "overgangsbestemmelser": r"\bovergangsbestemmelse(?:r|n)?\b",
    "tiltaksbegrep": r"\btiltaksbegrepet?\b",
    "kommuneplan": r"\bkommuneplan(?:en|ens?)?\b",
    "reguleringsplan": r"\breguleringsplan(?:en|er)?\b",
    "tillatelse": r"\btillatelse(?:n|r)?\b",
    "rammetillatelse": r"\brammetillatelse(?:n|r)?\b",
    "igangsettingstillatelse": r"\bigangsettingstillatelse(?:n|r)?\b",
    "forhandskonferanse": r"\bforhåndskonferanse(?:n|r)?\b",
    "refusjon": r"\brefusjon(?:en|er|skrav)?\b",
    "oppdeling-boenhet": r"\boppdeling\b.*\bboenhet\b|\boppdeling\b.*\bbruksenhet\b",
    "hoveddel": r"\bhoveddel(?:en|er)?\b",
    "tilleggsdel": r"\btilleggsdel(?:en|er)?\b",
    "romhojde": r"\bromhøyde(?:n)?\b",
    "seksjonering": r"\bseksjonering(?:en)?\b",
    "universell-utforming": r"\buniversell\s+utforming\b",
    "tilgjengelighet": r"\btilgjengelighet(?:en|skrav)?\b",
    "parkering": r"\bparkering(?:en|splass|snorm|skrav)?\b",
    "uteoppholdsareal": r"\buteoppholdsareal(?:et|ene)?\b",
    "byggegrense": r"\bbyggegrense(?:n|r)?\b",
    "tomtegrense": r"\btomtegrense(?:n|r)?\b",
    "sakskostnader": r"\bsakskostnad(?:er|ene)?\b",
}

# === Theme keyword mapping for suggesting themes from full_text ===
# Each theme maps to keywords/phrases that indicate relevance.

THEME_KEYWORDS = {
    "dispensasjon": [
        r"\bdispensasjon",
        r"\bunntak\s+fra\b",
        r"\bfravike\b",
    ],
    "strandsone": [
        r"\bstrandsone",
        r"\b100-meter",
        r"\bbyggeforbud\s+(?:i|langs)\s+sjø",
        r"\bsjøområde",
    ],
    "soknadsplikt": [
        r"\bsøknadsplikt",
        r"\bsøknad\s+om\s+tillatelse",
        r"\btiltak\s+som\s+krever\s+søknad",
    ],
    "unntak-soknadsplikt": [
        r"\bunnta(?:tt|k)\s+fra\s+søknadsplikt",
        r"\buten\s+(?:å\s+)?søk(?:e|nad)",
        r"\bikke\s+søknadsplikt",
    ],
    "saksbehandling": [
        r"\bsaksbehandling",
        r"\bvedtak\b",
        r"\bklage(?:rett|frist|behandling)",
        r"\bforhåndskonferanse",
    ],
    "plankrav": [
        r"\bplankrav",
        r"\breguleringsplan",
        r"\bplanforslag",
        r"\bdetaljregulering",
        r"\bomraderegulering",
    ],
    "ansvarsrett": [
        r"\bansvarsrett",
        r"\bansvarlig\s+(?:søker|prosjekterende|utførende|kontrollerende)",
        r"\bgodkjenning\s+(?:av|for)\s+foretak",
    ],
    "ferdigattest": [
        r"\bferdigattest",
        r"\bmidlertidig\s+brukstillatelse",
        r"\bsluttdokumentasjon",
    ],
    "ulovlighetsoppfoelging": [
        r"\bulovlig(?:het)?",
        r"\bpålegg\b",
        r"\btvangsmulkt",
        r"\bovertredelsesgebyr",
        r"\btilbakeføring",
    ],
    "tilsyn": [
        r"\btilsyn(?:et|splikt|srapport|smyndighet)",
    ],
    "avstand-hovedregel": [
        r"\bavstand\s+(?:til|fra)\s+(?:nabo|grense)",
        r"\b4\s+meter\s+(?:fra|til)\s+(?:nabo|grense)",
        r"\bavstandskrav",
    ],
    "avstand-spesialtiltak": [
        r"\bavstand.*(?:garasje|carport|bod|uthus)",
        r"\b1\s+meter\s+(?:fra|til)\s+(?:nabo|grense)",
    ],
    "bruksendring": [
        r"\bbruksendring",
        r"\bendre\s+bruk\b",
    ],
    "eksisterende-byggverk": [
        r"\beksisterende\s+(?:bygg|bebyggelse)",
        r"\btiltak\s+på\s+eksisterende",
        r"\bpåbygg",
        r"\btilbygg",
    ],
    "estetikk": [
        r"\bestetik",
        r"\bvisuell(?:e|t)?\s+kvalitet",
        r"\barkitektonisk",
    ],
    "fradeling": [
        r"\bfradeling",
        r"\bgrensejustering",
        r"\boppmåling",
    ],
    "frittliggende-smaabygg": [
        r"\bfrittliggende",
        r"\bsmåbygg",
        r"\bbod\b",
        r"\buthus\b",
    ],
    "gebyr": [
        r"\bgebyr(?:et|ene|fastsettelse)",
        r"\bbetalingsregulativ",
    ],
    "grad-av-utnytting": [
        r"\butnyttingsgrad",
        r"\bBYA\b",
        r"\bBRA\b",
        r"\bbebygd\s+areal",
        r"\bbruksareal",
    ],
    "infrastruktur-tilknytning": [
        r"\btilknytningsplikt",
        r"\bvann\s+og\s+avløp",
        r"\bVA-anlegg",
        r"\bveg(?:tilknytning|rett)",
        r"\binfrastruktur",
    ],
    "midlertidige-tiltak": [
        r"\bmidlertidig(?:e)?\s+(?:tiltak|bygg|konstruksjon|tillatelse)",
    ],
    "nabovarsling": [
        r"\bnabovars(?:el|ling)",
        r"\bnabosamtykke",
    ],
    "nabosamtykke-plassering": [
        r"\bnabosamtykke.*plassering",
        r"\bsamtykke.*nabo.*(?:avstand|grense)",
    ],
    "naturfare": [
        r"\bnaturfare",
        r"\bflom(?:fare)?",
        r"\bskredfare",
        r"\bkvikkleire",
        r"\bgrunnforhold",
    ],
    "rekkefolgekrav": [
        r"\brekkefølgekrav",
        r"\brekkefølgebestemmelse",
    ],
    "bortfall-av-tillatelse": [
        r"\bbortfall\b.*\btillatelse",
        r"\btillatelse.*bortfal",
        r"\b3\s+år\b.*\btillatelse",
    ],
    "reguleringsplan": [
        r"\breguleringsplan",
        r"\bdetaljregulering",
        r"\bomraderegulering",
    ],
    "kommuneplan": [
        r"\bkommuneplan",
        r"\barealdel",
    ],
    "innsigelse": [
        r"\binnsigelse",
        r"\bmekling\b",
    ],
    "medvirkning": [
        r"\bmedvirkning",
        r"\bhøring\b",
        r"\boffentlig\s+ettersyn",
    ],
    "midlertidig-forbud": [
        r"\bmidlertidig\s+forbud",
    ],
    "konsekvensutredning": [
        r"\bkonsekvensutredning",
        r"\bKU\b",
    ],
    "innlosning": [
        r"\binnløsning",
        r"\berstatning\b",
        r"\bekspropriasjon",
    ],
    "statlig-planlegging": [
        r"\bstatlig\s+(?:plan|regulering|arealplan)",
    ],
}


def load_hypergraph() -> dict:
    """Load hypergraph.json."""
    with open(HYPERGRAPH_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def classify_law(node_id: str) -> str:
    """Return 'pbl', 'sak10', or 'tek17' from a law node ID."""
    if "pbl§" in node_id:
        return "pbl"
    if "sak10§" in node_id:
        return "sak10"
    if "tek17§" in node_id:
        return "tek17"
    return "unknown"


def extract_chapter(node_id: str) -> str:
    """Extract chapter number from node ID (e.g. 'lov:pbl§29-4' → '29')."""
    m = re.search(r"§(\d{1,2})-", node_id)
    return m.group(1) if m else "?"


def analyze_edge_coverage(hg: dict) -> dict:
    """Build section → edge mapping and classify coverage levels."""
    nodes = {n["id"]: n for n in hg["nodes"]}
    law_nodes = {nid: n for nid, n in nodes.items() if n.get("type") == "law_section"}
    edges = hg["hyperedges"]

    section_edges = defaultdict(list)
    section_themes = defaultdict(set)
    section_concepts = defaultdict(set)

    for edge in edges:
        for sec in edge.get("sections", []):
            sid = sec["id"] if isinstance(sec, dict) else sec
            section_edges[sid].append(edge["id"])
            for t in edge.get("themes", []):
                section_themes[sid].add(t)
            for c in edge.get("concepts", []):
                section_concepts[sid].add(c)

    # Classify each law section
    orphaned = []
    under_connected = []
    moderate = []
    well_covered = []

    for nid, node in sorted(law_nodes.items()):
        edge_count = len(section_edges.get(nid, []))
        entry = {
            "id": nid,
            "label": node.get("label", ""),
            "law": classify_law(nid),
            "chapter": extract_chapter(nid),
            "edge_count": edge_count,
            "theme_count": len(section_themes.get(nid, set())),
            "concept_count": len(section_concepts.get(nid, set())),
            "has_full_text": bool(node.get("full_text")),
            "has_documents": node.get("has_documents", False),
        }

        if edge_count == 0:
            orphaned.append(entry)
        elif edge_count <= 2:
            under_connected.append(entry)
        elif edge_count <= 5:
            moderate.append(entry)
        else:
            well_covered.append(entry)

    return {
        "law_nodes": law_nodes,
        "section_edges": dict(section_edges),
        "section_themes": {k: sorted(v) for k, v in section_themes.items()},
        "section_concepts": {k: sorted(v) for k, v in section_concepts.items()},
        "orphaned": orphaned,
        "under_connected": under_connected,
        "moderate": moderate,
        "well_covered": well_covered,
    }


def extract_fulltext_xrefs(hg: dict) -> dict:
    """Extract cross-references from full_text of law nodes."""
    nodes = {n["id"]: n for n in hg["nodes"]}
    all_law_ids = {nid for nid, n in nodes.items() if n.get("type") == "law_section"}
    xrefs = {}

    for nid, node in nodes.items():
        if node.get("type") != "law_section":
            continue
        full_text = node.get("full_text", "")
        if not full_text:
            continue

        refs = set()
        law = classify_law(nid)

        # Extract SAK10 references
        for m in RE_SAK10.finditer(full_text):
            ref_id = f"lov:sak10§{m.group(1)}"
            if ref_id != nid and ref_id in all_law_ids:
                refs.add(ref_id)

        # Extract TEK references
        for m in RE_TEK.finditer(full_text):
            ref_id = f"lov:tek17§{m.group(1)}"
            if ref_id != nid and ref_id in all_law_ids:
                refs.add(ref_id)

        # Extract PBL references (context-aware: skip non-PBL contexts)
        # Build set of positions where non-PBL context starts
        non_pbl_positions = set()
        for m in RE_NON_PBL_CONTEXT.finditer(full_text):
            non_pbl_positions.add(m.end() - 1)  # position of the § character

        for m in RE_PARAGRAPH.finditer(full_text):
            # Skip if this § is part of a non-PBL context
            para_pos = full_text.rfind("§", 0, m.start() + 2)
            if para_pos in non_pbl_positions:
                continue
            ref_id = f"lov:pbl§{m.group(1)}"
            if ref_id != nid and ref_id in all_law_ids:
                refs.add(ref_id)

        # Extract range references (§§ X-Y og X-Y)
        for m in RE_SECTION_RANGE.finditer(full_text):
            prefix = "pbl" if law == "pbl" else law
            for sec_num in [m.group(1), m.group(2)]:
                ref_id = f"lov:{prefix}§{sec_num}"
                if ref_id != nid and ref_id in all_law_ids:
                    refs.add(ref_id)

        # Extract jf. references
        for m in RE_JF_REF.finditer(full_text):
            # Check context
            prefix_text = full_text[max(0, m.start() - 80):m.start()]
            if RE_SAK10.search(prefix_text) or RE_TEK.search(prefix_text):
                continue  # handled above
            ref_id = f"lov:pbl§{m.group(1)}"
            if ref_id != nid and ref_id in all_law_ids:
                refs.add(ref_id)

        if refs:
            xrefs[nid] = sorted(refs)

    return xrefs


def suggest_themes_for_section(full_text: str) -> list[str]:
    """Suggest themes based on keyword matching in full_text."""
    if not full_text:
        return []
    text_lower = full_text.lower()
    suggestions = []
    for theme, patterns in THEME_KEYWORDS.items():
        for pattern in patterns:
            if re.search(pattern, text_lower):
                suggestions.append(theme)
                break
    return sorted(suggestions)


def suggest_concepts_for_section(full_text: str) -> list[str]:
    """Suggest concepts based on KNOWN_CONCEPTS regex matching in full_text."""
    if not full_text:
        return []
    concepts = []
    for concept_id, pattern in KNOWN_CONCEPTS.items():
        if re.search(pattern, full_text):
            concepts.append(f"begrep:{concept_id}")
    return sorted(concepts)


def find_inconsistencies(coverage: dict) -> list[dict]:
    """Find data inconsistencies (e.g. has_documents=true but 0 edges)."""
    issues = []
    for entry in coverage["orphaned"]:
        if entry["has_documents"]:
            issues.append({
                "type": "has_documents_but_no_edges",
                "section": entry["id"],
                "label": entry["label"],
                "description": "has_documents=true but zero hyperedges",
            })
    for entry in coverage["under_connected"] + coverage["moderate"] + coverage["well_covered"]:
        if entry["theme_count"] == 0:
            issues.append({
                "type": "has_edges_but_no_themes",
                "section": entry["id"],
                "label": entry["label"],
                "edge_count": entry["edge_count"],
                "description": f"{entry['edge_count']} edges but zero themes",
            })
    return issues


def build_report(hg: dict) -> dict:
    """Build the complete diagnosis report."""
    coverage = analyze_edge_coverage(hg)
    xrefs = extract_fulltext_xrefs(hg)
    inconsistencies = find_inconsistencies(coverage)

    nodes = {n["id"]: n for n in hg["nodes"]}

    # Suggest themes and concepts for orphaned sections
    suggested_themes = {}
    suggested_concepts = {}
    for entry in coverage["orphaned"]:
        node = nodes[entry["id"]]
        full_text = node.get("full_text", "")
        themes = suggest_themes_for_section(full_text)
        concepts = suggest_concepts_for_section(full_text)
        if themes:
            suggested_themes[entry["id"]] = themes
        if concepts:
            suggested_concepts[entry["id"]] = concepts

    # Also suggest for under-connected (they may benefit from additional themes)
    for entry in coverage["under_connected"]:
        node = nodes[entry["id"]]
        full_text = node.get("full_text", "")
        themes = suggest_themes_for_section(full_text)
        if themes:
            existing = set(coverage["section_themes"].get(entry["id"], []))
            new_themes = [t for t in themes if f"tema:{t}" not in existing]
            if new_themes:
                suggested_themes[entry["id"]] = new_themes

    # Per-law summary
    total = len(coverage["orphaned"]) + len(coverage["under_connected"]) + \
            len(coverage["moderate"]) + len(coverage["well_covered"])

    by_law = {}
    for law in ["pbl", "sak10", "tek17"]:
        orphaned_law = [e for e in coverage["orphaned"] if e["law"] == law]
        under_law = [e for e in coverage["under_connected"] if e["law"] == law]
        moderate_law = [e for e in coverage["moderate"] if e["law"] == law]
        well_law = [e for e in coverage["well_covered"] if e["law"] == law]
        total_law = len(orphaned_law) + len(under_law) + len(moderate_law) + len(well_law)
        by_law[law] = {
            "total": total_law,
            "orphaned": len(orphaned_law),
            "under_connected": len(under_law),
            "moderate": len(moderate_law),
            "well_covered": len(well_law),
            "coverage_pct": round((total_law - len(orphaned_law)) / total_law * 100, 1)
            if total_law > 0 else 0,
        }

    # Count orphaned with full_text
    orphaned_with_text = sum(1 for e in coverage["orphaned"] if e["has_full_text"])
    orphaned_with_xrefs = sum(1 for e in coverage["orphaned"] if e["id"] in xrefs)

    summary = {
        "total_sections": total,
        "orphaned": len(coverage["orphaned"]),
        "orphaned_pct": round(len(coverage["orphaned"]) / total * 100, 1),
        "under_connected": len(coverage["under_connected"]),
        "moderate": len(coverage["moderate"]),
        "well_covered": len(coverage["well_covered"]),
        "orphaned_with_full_text": orphaned_with_text,
        "orphaned_with_xrefs": orphaned_with_xrefs,
        "inconsistencies": len(inconsistencies),
        "suggested_theme_count": len(suggested_themes),
        "suggested_concept_count": len(suggested_concepts),
    }

    return {
        "generated": str(date.today()),
        "summary": summary,
        "by_law": by_law,
        "orphaned_sections": coverage["orphaned"],
        "under_connected_sections": coverage["under_connected"],
        "fulltext_cross_references": xrefs,
        "suggested_themes": suggested_themes,
        "suggested_concepts": suggested_concepts,
        "data_inconsistencies": inconsistencies,
    }


def print_report(report: dict):
    """Print human-readable report to terminal."""
    s = report["summary"]
    bl = report["by_law"]

    print("=" * 60)
    print("  BYGGSOK HYPERGRAF — DIAGNOSE")
    print(f"  Generert: {report['generated']}")
    print("=" * 60)

    print(f"\nSAMMENDRAG")
    print(f"  {s['total_sections']} paragrafer totalt")
    print(f"  {s['orphaned']} isolerte ({s['orphaned_pct']}%) — ingen kanter, temaer eller begreper")
    print(f"  {s['under_connected']} under-connected (1-2 kanter)")
    print(f"  {s['moderate']} moderat dekket (3-5 kanter)")
    print(f"  {s['well_covered']} godt dekket (6+ kanter)")

    print(f"\nPER LOV:")
    for law in ["pbl", "sak10", "tek17"]:
        d = bl[law]
        print(f"  {law.upper():6s}: {d['orphaned']:3d} isolerte av {d['total']:3d} "
              f"({100 - d['coverage_pct']:.1f}% isolert, {d['coverage_pct']:.1f}% dekket)")

    print(f"\nKRITISKE FUNN:")
    if report["data_inconsistencies"]:
        for issue in report["data_inconsistencies"]:
            print(f"  • {issue['section']}: {issue['description']}")
    else:
        print(f"  • Ingen datainkonsistenser funnet")

    print(f"  • {s['orphaned_with_full_text']} isolerte paragrafer har full_text → kan auto-tagges")
    print(f"  • {s['orphaned_with_xrefs']} isolerte paragrafer har kryssreferanser i full_text")
    print(f"  • {s['suggested_theme_count']} isolerte/under-connected paragrafer fikk tema-forslag")
    print(f"  • {s['suggested_concept_count']} isolerte paragrafer fikk begrep-forslag")

    # Group orphaned by law and chapter
    print(f"\nISOLERTE PARAGRAFER ({s['orphaned']} stk):")
    for law in ["pbl", "sak10", "tek17"]:
        sections = [e for e in report["orphaned_sections"] if e["law"] == law]
        if not sections:
            continue
        print(f"\n  {law.upper()} ({len(sections)} stk):")
        by_chapter = defaultdict(list)
        for e in sections:
            by_chapter[e["chapter"]].append(e)
        for ch in sorted(by_chapter, key=lambda x: int(x) if x.isdigit() else 99):
            entries = by_chapter[ch]
            ids = ", ".join(e["id"].split("§")[1] for e in entries)
            has_text = sum(1 for e in entries if e["has_full_text"])
            print(f"    Kap {ch:>2s}: §§ {ids} ({has_text}/{len(entries)} med full_text)")

    # Show theme suggestions (first 20)
    st = report["suggested_themes"]
    if st:
        print(f"\nFORESLÅTTE TEMAER (viser {min(20, len(st))} av {len(st)}):")
        for i, (sid, themes) in enumerate(sorted(st.items())):
            if i >= 20:
                print(f"  ... og {len(st) - 20} til")
                break
            print(f"  {sid}: {', '.join(themes)}")

    # Show cross-references for orphaned (first 15)
    xrefs = report["fulltext_cross_references"]
    orphaned_ids = {e["id"] for e in report["orphaned_sections"]}
    orphaned_xrefs = {k: v for k, v in xrefs.items() if k in orphaned_ids}
    if orphaned_xrefs:
        print(f"\nKRYSSREFERANSER FRA ISOLERTE (viser {min(15, len(orphaned_xrefs))} av {len(orphaned_xrefs)}):")
        for i, (sid, refs) in enumerate(sorted(orphaned_xrefs.items())):
            if i >= 15:
                print(f"  ... og {len(orphaned_xrefs) - 15} til")
                break
            print(f"  {sid} → {', '.join(refs)}")

    # Summary of cross-reference statistics
    total_xrefs = sum(len(v) for v in xrefs.values())
    orphan_xref_count = sum(len(v) for v in orphaned_xrefs.values())
    print(f"\nKRYSSREFERANSE-STATISTIKK:")
    print(f"  Totalt: {len(xrefs)} paragrafer har kryssreferanser ({total_xrefs} koblinger)")
    print(f"  Isolerte: {len(orphaned_xrefs)} har kryssreferanser ({orphan_xref_count} koblinger)")

    print(f"\nJSON-rapport lagret: {OUTPUT_FILE}")


def save_report(report: dict):
    """Save report as JSON."""
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)


def main():
    if not HYPERGRAPH_FILE.exists():
        print(f"ERROR: {HYPERGRAPH_FILE} not found", file=sys.stderr)
        sys.exit(1)

    print(f"Loading {HYPERGRAPH_FILE}...")
    hg = load_hypergraph()
    print(f"  {len(hg['nodes'])} nodes, {len(hg['hyperedges'])} hyperedges")

    print("Analyzing coverage...")
    report = build_report(hg)

    save_report(report)
    print_report(report)


if __name__ == "__main__":
    main()
