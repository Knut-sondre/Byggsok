#!/usr/bin/env python3
"""
Build a hypergraph from tolkningsuttalelser.

Reads _index.yaml + all markdown files, extracts legal references,
concepts, and cross-references, then outputs a structured hypergraph JSON.
"""

import json
import re
import sys
from pathlib import Path

import yaml

# === Configuration ===

BASE_DIR = Path(__file__).resolve().parent.parent
PBL_DIR = BASE_DIR / "tolkningsuttalelser" / "pbl"
INDEX_FILE = PBL_DIR / "_index.yaml"
OUTPUT_FILE = BASE_DIR / "hypergraph.json"

# Known legal concepts to extract from document text.
# Keys are canonical IDs, values are regex patterns to match in text.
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
    "plankrav": r"\bplankrav(?:et)?\b|reguleringsplan(?:en|er)?\b",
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
}


# === Regex patterns for extracting legal references ===

# Match § X-Y with optional subsections
RE_PARAGRAPH = re.compile(
    r"§\s*(\d{1,2}-\d{1,2})"
    r"(?:\s+(første|andre|tredje|fjerde|femte)\s+ledd)?"
    r"(?:\s+bokstav\s+([a-z])\)?)?"
)

# Match SAK10 references — allow "(SAK10)" or similar between keyword and §
RE_SAK10 = re.compile(
    r"(?:SAK\s*10?|byggesaksforskriften)"
    r"(?:\s*\(SAK\s*10?\))?"
    r"\s*§\s*(\d{1,2}-\d{1,2})",
    re.IGNORECASE,
)

# Match TEK references — allow "(TEK17)" etc. between keyword and §
RE_TEK = re.compile(
    r"(?:TEK\s*\d{2}|byggteknisk\s+forskrift)"
    r"(?:\s*\(TEK\s*\d{2}\))?"
    r"\s*§\s*(\d{1,2}-\d{1,2})",
    re.IGNORECASE,
)

# Patterns that indicate a § is NOT a pbl reference (SAK/TEK/other law context)
RE_NON_PBL_CONTEXT = re.compile(
    r"(?:SAK\s*10?|byggesaksforskriften|TEK\s*\d{2}|byggteknisk\s+forskrift|"
    r"forvaltningsloven|fvl\.|eierseksjonsloven|veglova|naturmangfoldloven|"
    r"jordskiftelova|friluftsloven|forurensningsloven|kulturminneloven|"
    r"havne-\s*og\s*farvannsloven|matrikkellova|grannelova|"
    r"forskrift\s+om\s+byggesak)"
    r"(?:\s*\(SAK\s*10?\))?"
    r"\s*§",
    re.IGNORECASE,
)

# Match cross-references to other case IDs (e.g., "sak 16/5378")
RE_CASE_REF = re.compile(
    r"(?:sak|ref(?:eranse)?\.?)\s*(\d{2}/\d{3,5}(?:-\d{1,2})?)", re.IGNORECASE
)

# Match dates in Norwegian format
RE_DATE_LONG = re.compile(
    r"(\d{1,2})\.\s*(januar|februar|mars|april|mai|juni|juli|august|"
    r"september|oktober|november|desember)\s+(\d{4})",
    re.IGNORECASE,
)
RE_DATE_SHORT = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})")

MONTH_MAP = {
    "januar": "01", "februar": "02", "mars": "03", "april": "04",
    "mai": "05", "juni": "06", "juli": "07", "august": "08",
    "september": "09", "oktober": "10", "november": "11", "desember": "12",
}


def parse_date(text: str) -> str | None:
    """Try to extract the first date from text."""
    m = RE_DATE_LONG.search(text)
    if m:
        day, month_name, year = m.groups()
        month = MONTH_MAP.get(month_name.lower(), "01")
        return f"{year}-{month}-{int(day):02d}"
    m = RE_DATE_SHORT.search(text)
    if m:
        day, month, year = m.groups()
        return f"{year}-{int(month):02d}-{int(day):02d}"
    return None


def extract_paragraphs(text: str) -> list[dict]:
    """Extract all pbl § references from text, filtering out SAK/TEK/other law refs."""
    # First, find all positions where a non-pbl context precedes a §
    non_pbl_positions = set()
    for m in RE_NON_PBL_CONTEXT.finditer(text):
        # The § is at the end of this match; mark position of the §
        # Find § position within the match
        para_pos = text.find("§", m.start() + 1)
        if para_pos != -1 and para_pos < m.end() + 5:
            non_pbl_positions.add(para_pos)

    results = []
    seen = set()
    for m in RE_PARAGRAPH.finditer(text):
        # Skip if this § is in a non-pbl context
        if m.start() in non_pbl_positions:
            continue
        section = m.group(1)
        ledd = m.group(2)
        bokstav = m.group(3)
        node_id = f"lov:pbl§{section}"
        if node_id not in seen:
            seen.add(node_id)
            results.append({
                "id": node_id,
                "section": section,
                "ledd": ledd,
                "bokstav": bokstav,
            })
    return results


def extract_sak10(text: str) -> list[str]:
    """Extract SAK10 § references."""
    seen = set()
    for m in RE_SAK10.finditer(text):
        seen.add(f"lov:sak10§{m.group(1)}")
    return sorted(seen)


def extract_tek(text: str) -> list[str]:
    """Extract TEK § references."""
    seen = set()
    for m in RE_TEK.finditer(text):
        seen.add(f"lov:tek§{m.group(1)}")
    return sorted(seen)


def extract_concepts(text: str) -> list[str]:
    """Extract known legal concepts from text."""
    text_lower = text.lower()
    found = []
    for concept_id, pattern in KNOWN_CONCEPTS.items():
        if re.search(pattern, text_lower if pattern[0] != "\\" or pattern[1] != "b" else text,
                      re.IGNORECASE):
            found.append(f"begrep:{concept_id}")
    return sorted(found)


def extract_cross_refs(text: str, own_ref: str) -> list[str]:
    """Extract cross-references to other cases."""
    refs = set()
    for m in RE_CASE_REF.finditer(text):
        ref = m.group(1)
        if ref != own_ref:
            refs.add(ref)
    return sorted(refs)


def year_from_filename(filename: str) -> str | None:
    """Infer 4-digit year from 2-digit prefix."""
    prefix = filename.split("_")[0]
    if prefix.isdigit():
        y = int(prefix)
        if y >= 90:
            return f"19{y}"
        else:
            return f"20{y:02d}"
    return None


def build_hypergraph():
    """Main builder function."""
    # Load index
    with open(INDEX_FILE, "r", encoding="utf-8") as f:
        index = yaml.safe_load(f)

    themes_def = index.get("themes", {})
    files_def = index.get("files", {})

    # --- Build node sets ---
    nodes = {}  # id -> node dict
    hyperedges = []

    # 1. Theme nodes
    for theme_id, theme_info in themes_def.items():
        nid = f"tema:{theme_id}"
        nodes[nid] = {
            "id": nid,
            "type": "theme",
            "label": theme_info["title"],
            "description": theme_info.get("description", ""),
            "paragraphs": theme_info.get("paragraphs", []),
        }

    # 2. Process each document
    doc_count = 0
    all_concepts_found = set()

    for file_id, file_info in files_def.items():
        file_id_str = str(file_id)
        md_path = PBL_DIR / f"{file_id_str}.md"

        if not md_path.exists():
            print(f"  WARN: {md_path.name} not found, skipping", file=sys.stderr)
            continue

        text = md_path.read_text(encoding="utf-8")
        reference = file_info.get("reference", file_id_str)
        theme_id = file_info.get("theme", "")
        title = file_info.get("title", "")
        source = file_info.get("source", "")

        # Extract year from filename
        year = year_from_filename(file_id_str)

        # Extract date from document text (look in first 500 chars + metadata)
        header_text = text[:2000]
        doc_date = parse_date(header_text)

        # Extract all the things
        paragraphs = extract_paragraphs(text)
        sak10_refs = extract_sak10(text)
        tek_refs = extract_tek(text)
        concepts = extract_concepts(text)
        cross_refs = extract_cross_refs(text, str(reference))

        # Create document node
        doc_id = f"dok:{file_id_str}"
        nodes[doc_id] = {
            "id": doc_id,
            "type": "document",
            "label": title,
            "reference": str(reference),
            "source": source,
            "theme": theme_id,
            "year": year,
            "date": doc_date,
        }

        # Create law section nodes (if not already present)
        section_ids = []
        for p in paragraphs:
            if p["id"] not in nodes:
                nodes[p["id"]] = {
                    "id": p["id"],
                    "type": "law_section",
                    "law": "pbl",
                    "section": p["section"],
                    "label": f"pbl. § {p['section']}",
                }
            section_ids.append(p["id"])

        for sak_id in sak10_refs:
            if sak_id not in nodes:
                section_num = sak_id.split("§")[1]
                nodes[sak_id] = {
                    "id": sak_id,
                    "type": "law_section",
                    "law": "sak10",
                    "section": section_num,
                    "label": f"SAK10 § {section_num}",
                }
            section_ids.append(sak_id)

        for tek_id in tek_refs:
            if tek_id not in nodes:
                section_num = tek_id.split("§")[1]
                nodes[tek_id] = {
                    "id": tek_id,
                    "type": "law_section",
                    "law": "tek",
                    "section": section_num,
                    "label": f"TEK § {section_num}",
                }
            section_ids.append(tek_id)

        # Create concept nodes
        for c in concepts:
            all_concepts_found.add(c)
            if c not in nodes:
                label = c.replace("begrep:", "").replace("-", " ").title()
                nodes[c] = {
                    "id": c,
                    "type": "concept",
                    "label": label,
                }

        # Build hyperedge for this document
        theme_node_id = f"tema:{theme_id}" if theme_id else None
        hyperedge = {
            "id": f"he:{file_id_str}",
            "document": doc_id,
            "sections": sorted(set(section_ids)),
            "themes": [theme_node_id] if theme_node_id else [],
            "concepts": sorted(set(concepts)),
        }

        if cross_refs:
            # Map case refs back to doc IDs where possible
            cross_doc_ids = []
            for cr in cross_refs:
                # Try to find matching file_id: replace / with _ and handle variations
                normalized = cr.replace("/", "_")
                candidate_id = f"dok:{normalized}"
                if candidate_id in nodes or normalized in files_def:
                    cross_doc_ids.append(candidate_id)
                else:
                    # Store as unresolved reference
                    cross_doc_ids.append(f"ref:{cr}")
            hyperedge["cross_references"] = cross_doc_ids

        hyperedges.append(hyperedge)
        doc_count += 1

    # --- Build output ---
    # Sort nodes by type then id
    node_list = sorted(nodes.values(), key=lambda n: (n["type"], n["id"]))

    # Statistics
    stats = {
        "total_nodes": len(node_list),
        "documents": sum(1 for n in node_list if n["type"] == "document"),
        "law_sections": sum(1 for n in node_list if n["type"] == "law_section"),
        "themes": sum(1 for n in node_list if n["type"] == "theme"),
        "concepts": sum(1 for n in node_list if n["type"] == "concept"),
        "hyperedges": len(hyperedges),
    }

    hypergraph = {
        "$schema": "hypergraph-v1",
        "description": "Hypergraf over tolkningsuttalelser til plan- og bygningsloven (pbl.)",
        "generated": "2026-02-20",
        "stats": stats,
        "nodes": node_list,
        "hyperedges": hyperedges,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(hypergraph, f, ensure_ascii=False, indent=2)

    print(f"Hypergraph written to {OUTPUT_FILE}")
    print(f"  Nodes:      {stats['total_nodes']}")
    print(f"    Documents:    {stats['documents']}")
    print(f"    Law sections: {stats['law_sections']}")
    print(f"    Themes:       {stats['themes']}")
    print(f"    Concepts:     {stats['concepts']}")
    print(f"  Hyperedges: {stats['hyperedges']}")


if __name__ == "__main__":
    build_hypergraph()
