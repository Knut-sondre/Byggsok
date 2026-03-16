#!/usr/bin/env python3
"""
Diagnose hypergraph coverage gaps.

Analyzes all law nodes in hypergraph.json to identify:
- Orphaned sections (0 hyperedges)
- Under-connected sections (1-2 hyperedges)
- Missing themes and concepts
- Cross-references extractable from full_text
- Suggested theme/concept assignments for orphaned sections

Output: terminal report + tasks/hypergraph_diagnosis.json

Designed for repeated runs — pure read-only, no side effects on hypergraph.json.
Run before and after changes to measure improvement.

Imports regex patterns directly from build_hypergraph.py to avoid duplication.
"""

import json
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

# Import patterns from build_hypergraph.py (single source of truth)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_hypergraph import (
    KNOWN_CONCEPTS,
    THEME_REGEX,
    RE_PARAGRAPH,
    RE_SAK10,
    RE_TEK,
    RE_NON_PBL_CONTEXT,
)

# These may not exist on all branches — provide defaults
try:
    from build_hypergraph import ABSORBED_CONCEPTS
except ImportError:
    ABSORBED_CONCEPTS = frozenset()
try:
    from build_hypergraph import REMOVED_THEMES
except ImportError:
    REMOVED_THEMES = set()
try:
    from build_hypergraph import REMOVED_CONCEPTS
except ImportError:
    REMOVED_CONCEPTS = frozenset()

BASE_DIR = Path(__file__).resolve().parent.parent
HYPERGRAPH_FILE = BASE_DIR / "hypergraph.json"
OUTPUT_FILE = BASE_DIR / "tasks" / "hypergraph_diagnosis.json"

# Additional patterns for cross-reference extraction from full_text
RE_SECTION_RANGE = re.compile(
    r"§§\s*(\d{1,2}-\d{1,2})\s*(?:og|til|,|–|-)\s*(\d{1,2}-\d{1,2})"
)
RE_JF_REF = re.compile(r"jf\.?\s*§+\s*(\d{1,2}-\d{1,2})")

# Theme keyword mapping for suggesting themes from full_text.
# Supplements THEME_REGEX (which is regex-based) with broader keyword matching
# for themes that don't have regex patterns in build_hypergraph.py.
THEME_KEYWORDS = {
    "saksbehandling": [
        r"\bsaksbehandling",
        r"\bvedtak\b",
        r"\bklage(?:rett|frist|behandling)",
        r"\bforhåndskonferanse",
    ],
    "unntak-soknadsplikt": [
        r"\bunnta(?:tt|k)\s+fra\s+søknadsplikt",
        r"\buten\s+(?:å\s+)?søk(?:e|nad)",
        r"\bikke\s+søknadsplikt",
    ],
    "ulovlighetsoppfoelging": [
        r"\bulovlig(?:het)?",
        r"\bpålegg\b",
        r"\btvangsmulkt",
        r"\bovertredelsesgebyr",
        r"\btilbakeføring",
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
    "bortfall-av-tillatelse": [
        r"\bbortfall\b.*\btillatelse",
        r"\btillatelse.*bortfal",
        r"\b3\s+år\b.*\btillatelse",
    ],
    "medvirkning": [
        r"\bmedvirkning",
        r"\bhøring\b",
        r"\boffentlig\s+ettersyn",
    ],
    "statlig-planlegging": [
        r"\bstatlig\s+(?:plan|regulering|arealplan)",
    ],
    "konsekvensutredning": [
        r"\bkonsekvensutredning",
        r"\bKU\b",
    ],
    "midlertidig-forbud": [
        r"\bmidlertidig\s+forbud",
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


# Eckhoff source-type hierarchy.  Maps node types in the graph to
# a descriptive Eckhoff level.  Used for measuring how many distinct
# source types cover each law section.
ECKHOFF_LEVELS = {
    "law_text": "lovtekst",
    "regulation_text": "forskriftstekst",
    "preparatory_work": "forarbeid",
    "court_ruling": "rettspraksis",
    "document": "forvaltningspraksis",    # KDD + Sivilombudet
    "circular": "rundskriv",
    "guidance": "veiledning",
}


def eckhoff_coverage(hg: dict) -> dict:
    """Compute Eckhoff source-type coverage per law section.

    Returns dict with per-section data and aggregate statistics.
    """
    node_types = {n["id"]: n.get("type") for n in hg["nodes"]}
    law_sections = {n["id"] for n in hg["nodes"] if n.get("type") == "law_section"}

    # Build chapter → sections mapping for resolving chapter-level edges
    chapter_to_sections: dict[str, set[str]] = defaultdict(set)
    for n in hg["nodes"]:
        if n.get("type") == "law_section" and n.get("chapter"):
            chapter_to_sections[n["chapter"]].add(n["id"])

    # Map each section to set of source types linked via edges
    section_sources: dict[str, set[str]] = defaultdict(set)
    for edge in hg["hyperedges"]:
        doc_id = edge.get("document", "")
        doc_type = node_types.get(doc_id, "unknown")
        if doc_type not in ECKHOFF_LEVELS:
            continue
        for sec in edge.get("sections", []):
            sid = sec["id"] if isinstance(sec, dict) else sec
            if sid in law_sections:
                section_sources[sid].add(doc_type)
            elif sid.startswith("kap:"):
                # Resolve chapter-level links to individual sections
                for member_sid in chapter_to_sections.get(sid, set()):
                    section_sources[member_sid].add(doc_type)

    # Aggregate stats
    depth_distribution: dict[int, int] = defaultdict(int)
    for sid in law_sections:
        depth = len(section_sources.get(sid, set()))
        depth_distribution[depth] += 1

    # Coverage per source type
    type_coverage: dict[str, int] = {}
    for stype in ECKHOFF_LEVELS:
        type_coverage[stype] = sum(
            1 for sid in law_sections
            if stype in section_sources.get(sid, set())
        )

    total_sections = len(law_sections)
    total_depth = sum(len(s) for s in section_sources.values())
    avg_depth = total_depth / total_sections if total_sections else 0

    sections_with_3plus = sum(
        1 for sid in law_sections
        if len(section_sources.get(sid, set())) >= 3
    )

    return {
        "avg_depth": round(avg_depth, 2),
        "total_sections": total_sections,
        "sections_with_3plus": sections_with_3plus,
        "sections_with_3plus_pct": round(sections_with_3plus / total_sections * 100, 1)
        if total_sections else 0,
        "depth_distribution": dict(sorted(depth_distribution.items())),
        "type_coverage": type_coverage,
        "section_sources": {
            sid: sorted(sources) for sid, sources in sorted(section_sources.items())
        },
    }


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

    orphaned = []
    under_connected = []
    moderate = []
    well_covered = []

    for nid, node in sorted(law_nodes.items()):
        edge_count = len(section_edges.get(nid, []))
        entry = {
            "id": nid,
            "label": node.get("label", ""),
            "title": node.get("title", ""),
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
        non_pbl_positions = set()
        for m in RE_NON_PBL_CONTEXT.finditer(full_text):
            non_pbl_positions.add(m.end() - 1)

        for m in RE_PARAGRAPH.finditer(full_text):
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
            prefix_text = full_text[max(0, m.start() - 80):m.start()]
            if RE_SAK10.search(prefix_text) or RE_TEK.search(prefix_text):
                continue
            ref_id = f"lov:pbl§{m.group(1)}"
            if ref_id != nid and ref_id in all_law_ids:
                refs.add(ref_id)

        if refs:
            xrefs[nid] = sorted(refs)

    return xrefs


def suggest_themes_for_section(full_text: str) -> list[str]:
    """Suggest themes based on THEME_REGEX (from build_hypergraph.py) + THEME_KEYWORDS."""
    if not full_text:
        return []
    suggestions = set()

    # First: use THEME_REGEX from build_hypergraph.py (authoritative patterns)
    for theme_id, pattern in THEME_REGEX.items():
        if theme_id in REMOVED_THEMES:
            continue
        if re.search(pattern, full_text, re.IGNORECASE):
            suggestions.add(theme_id)

    # Second: supplement with THEME_KEYWORDS (broader matching for non-THEME_REGEX themes)
    text_lower = full_text.lower()
    for theme, patterns in THEME_KEYWORDS.items():
        if theme in REMOVED_THEMES or theme in suggestions:
            continue
        for pattern in patterns:
            if re.search(pattern, text_lower):
                suggestions.add(theme)
                break

    return sorted(suggestions)


def suggest_concepts_for_section(full_text: str) -> list[str]:
    """Suggest concepts using KNOWN_CONCEPTS from build_hypergraph.py."""
    if not full_text:
        return []
    concepts = []
    for concept_id, pattern in KNOWN_CONCEPTS.items():
        full_id = f"begrep:{concept_id}"
        if full_id in ABSORBED_CONCEPTS or full_id in REMOVED_CONCEPTS:
            continue
        if re.search(pattern, full_text, re.IGNORECASE):
            concepts.append(full_id)
    return sorted(concepts)


def find_inconsistencies(coverage: dict) -> list[dict]:
    """Find data inconsistencies."""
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
    eckhoff = eckhoff_coverage(hg)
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

    # Also suggest for under-connected sections
    for entry in coverage["under_connected"]:
        node = nodes[entry["id"]]
        full_text = node.get("full_text", "")
        themes = suggest_themes_for_section(full_text)
        if themes:
            existing = set(coverage["section_themes"].get(entry["id"], []))
            new_themes = [t for t in themes if f"tema:{t}" not in existing]
            if new_themes:
                suggested_themes[entry["id"]] = new_themes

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

    orphaned_with_text = sum(1 for e in coverage["orphaned"] if e["has_full_text"])
    orphaned_with_xrefs = sum(1 for e in coverage["orphaned"] if e["id"] in xrefs)

    # Hypergraph metadata for comparison across runs
    hg_stats = hg.get("stats", {})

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
        "hypergraph_generated": hg.get("generated", "unknown"),
        "hypergraph_stats": {
            "total_nodes": hg_stats.get("total_nodes", len(hg["nodes"])),
            "hyperedges": hg_stats.get("hyperedges", len(hg["hyperedges"])),
            "themes": hg_stats.get("themes", "?"),
            "concepts": hg_stats.get("concepts", "?"),
        },
        "summary": summary,
        "eckhoff": {
            "avg_depth": eckhoff["avg_depth"],
            "sections_with_3plus": eckhoff["sections_with_3plus"],
            "sections_with_3plus_pct": eckhoff["sections_with_3plus_pct"],
            "depth_distribution": eckhoff["depth_distribution"],
            "type_coverage": eckhoff["type_coverage"],
        },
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
    hs = report["hypergraph_stats"]

    print("=" * 60)
    print("  BYGGSOK HYPERGRAF — DIAGNOSE")
    print(f"  Generert: {report['generated']}")
    print(f"  Hypergraf: {report['hypergraph_generated']} "
          f"({hs['total_nodes']} noder, {hs['hyperedges']} kanter, "
          f"{hs['themes']} temaer, {hs['concepts']} konsepter)")
    print("=" * 60)

    print(f"\nSAMMENDRAG")
    print(f"  {s['total_sections']} paragrafer totalt")
    print(f"  {s['orphaned']} isolerte ({s['orphaned_pct']}%) — ingen kanter, temaer eller begreper")
    print(f"  {s['under_connected']} under-connected (1-2 kanter)")
    print(f"  {s['moderate']} moderat dekket (3-5 kanter)")
    print(f"  {s['well_covered']} godt dekket (6+ kanter)")

    # Eckhoff coverage
    eck = report.get("eckhoff", {})
    if eck:
        print(f"\nECKHOFF RETTSKILDEDEKNING:")
        print(f"  Snitt dybde per §: {eck['avg_depth']}")
        print(f"  §§ med ≥3 kildetyper: {eck['sections_with_3plus']} "
              f"({eck['sections_with_3plus_pct']}%)")
        dd = eck.get("depth_distribution", {})
        for depth in sorted(dd.keys(), key=int):
            bar = "█" * min(dd[depth] // 3, 30)
            print(f"    {depth} kildetyper: {dd[depth]:>4d} §§  {bar}")
        tc = eck.get("type_coverage", {})
        if tc:
            print(f"  Dekning per kildetype:")
            for stype, count in sorted(tc.items(), key=lambda x: -x[1]):
                label = ECKHOFF_LEVELS.get(stype, stype)
                print(f"    {label:25s}: {count:>4d} §§")

    print(f"\nPER LOV:")
    for law in ["pbl", "sak10", "tek17"]:
        d = bl[law]
        print(f"  {law.upper():6s}: {d['orphaned']:3d} isolerte av {d['total']:3d} "
              f"({100 - d['coverage_pct']:.1f}% isolert, {d['coverage_pct']:.1f}% dekket)")

    print(f"\nKRITISKE FUNN:")
    if report["data_inconsistencies"]:
        for issue in report["data_inconsistencies"]:
            print(f"  * {issue['section']}: {issue['description']}")
    else:
        print(f"  * Ingen datainkonsistenser funnet")

    print(f"  * {s['orphaned_with_full_text']} isolerte paragrafer har full_text (kan auto-tagges)")
    print(f"  * {s['orphaned_with_xrefs']} isolerte paragrafer har kryssreferanser i full_text")
    print(f"  * {s['suggested_theme_count']} paragrafer fikk tema-forslag")
    print(f"  * {s['suggested_concept_count']} isolerte paragrafer fikk begrep-forslag")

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
            print(f"    Kap {ch:>2s}: {ids} ({has_text}/{len(entries)} med full_text)")

    # Show theme suggestions (first 20)
    st = report["suggested_themes"]
    if st:
        print(f"\nFORESLATTE TEMAER (viser {min(20, len(st))} av {len(st)}):")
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
            print(f"  {sid} -> {', '.join(refs)}")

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
