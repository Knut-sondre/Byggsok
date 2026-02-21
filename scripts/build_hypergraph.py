#!/usr/bin/env python3
"""
Build a hypergraph from tolkningsuttalelser.

Reads _index.yaml from each law source directory (pbl, SAK10, etc.),
extracts legal references, concepts, and cross-references from all
markdown files, then outputs a unified hypergraph JSON.
"""

import json
import re
import sys
from pathlib import Path

import yaml

# === Configuration ===

BASE_DIR = Path(__file__).resolve().parent.parent
TOLKNINGSUTTALELSER_DIR = BASE_DIR / "tolkningsuttalelser"
SIVILOMBUDET_DIR = BASE_DIR / "sivilombudet"
OUTPUT_FILE = BASE_DIR / "hypergraph.json"
LAW_STRUCTURE_DIR = BASE_DIR / "data"

# Law source directories to process. Each must contain an _index.yaml.
LAW_SOURCES = [
    {"id": "pbl", "dir": TOLKNINGSUTTALELSER_DIR / "pbl", "label": "Plan- og bygningsloven"},
    {"id": "sak10", "dir": TOLKNINGSUTTALELSER_DIR / "SAK10", "label": "Byggesaksforskriften (SAK10)"},
]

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
    "korttidsutleie": r"\bkorttidsutleie\b|kort(?:tids|varig)\s+utleie",
    "plattformutleie": r"\bplattformutleie\b|(?:Airbnb|FINN|booking\.com)\b",
    "hyblifisering": r"\bhyblifisering(?:en)?\b",
    "eierseksjon": r"\beierseksjon(?:en|er|sloven)?\b",
    "hensynssone": r"\bhensynssone(?:n|r)?\b",
    "arealformaal": r"\barealformål(?:et|ene)?\b",
    "kulturminne": r"\bkulturminne(?:t|r|n|vern)?\b",
    "saksbehandlingstid": r"\bsaksbehandlingstid(?:en)?\b",
    "klage": r"\bklage(?:n|r|frist|behandling|sak)?\b",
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
    """Extract TEK § references (normalised to tek17)."""
    seen = set()
    for m in RE_TEK.finditer(text):
        seen.add(f"lov:tek17§{m.group(1)}")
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


def process_source(source_config: dict, nodes: dict, hyperedges: list,
                   all_files_def: dict):
    """Process a single law source directory and add to shared nodes/edges."""
    source_id = source_config["id"]
    source_dir = source_config["dir"]
    index_file = source_dir / "_index.yaml"

    if not index_file.exists():
        print(f"  WARN: {index_file} not found, skipping {source_id}", file=sys.stderr)
        return

    with open(index_file, "r", encoding="utf-8") as f:
        index = yaml.safe_load(f)

    themes_def = index.get("themes", {})
    files_def = index.get("files", {})

    # Register all file IDs so cross-references can resolve across sources
    all_files_def.update(files_def)

    # Theme nodes
    for theme_id, theme_info in themes_def.items():
        nid = f"tema:{theme_id}"
        if nid not in nodes:
            nodes[nid] = {
                "id": nid,
                "type": "theme",
                "label": theme_info["title"],
                "description": theme_info.get("description", ""),
                "paragraphs": theme_info.get("paragraphs", []),
            }

    # Process each document
    doc_count = 0
    for file_id, file_info in files_def.items():
        file_id_str = str(file_id)
        md_path = source_dir / f"{file_id_str}.md"

        if not md_path.exists():
            print(f"  WARN: {md_path.name} not found in {source_id}, skipping",
                  file=sys.stderr)
            continue

        text = md_path.read_text(encoding="utf-8")
        reference = file_info.get("reference", file_id_str)
        theme_id = file_info.get("theme", "")
        title = file_info.get("title", "")
        source_url = file_info.get("source", "")

        # Extract year from filename
        year = year_from_filename(file_id_str)

        # Extract date from document text
        header_text = text[:2000]
        doc_date = parse_date(header_text)

        # Extract all the things
        paragraphs = extract_paragraphs(text)
        sak10_refs = extract_sak10(text)
        tek_refs = extract_tek(text)
        concepts = extract_concepts(text)
        cross_refs = extract_cross_refs(text, str(reference))

        # Create document node with law_source tag
        doc_id = f"dok:{file_id_str}"
        nodes[doc_id] = {
            "id": doc_id,
            "type": "document",
            "law_source": source_id,
            "label": title,
            "reference": str(reference),
            "source": source_url,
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
                    "law": "tek17",
                    "section": section_num,
                    "label": f"TEK17 § {section_num}",
                }
            section_ids.append(tek_id)

        # Create concept nodes
        for c in concepts:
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
            # Store raw references as ref: — resolved in second pass
            hyperedge["cross_references"] = [f"ref:{cr}" for cr in cross_refs]

        hyperedges.append(hyperedge)
        doc_count += 1

    print(f"  {source_id}: {doc_count} documents processed")


def build_ref_lookup(all_files_def: dict) -> dict[str, str]:
    """Build a lookup table from reference strings to file IDs.

    Maps both the full reference (e.g. "16/5378-2") and the base reference
    without suffix (e.g. "16/5378") to the file ID.  This allows cross-
    references like "sak 16/5378" to resolve even when the file's own
    reference includes a suffix.
    """
    lookup: dict[str, str] = {}
    for file_id, file_info in all_files_def.items():
        ref = str(file_info.get("reference", ""))
        if not ref:
            continue
        file_id_str = str(file_id)
        # Map full reference  →  file ID
        lookup[ref] = file_id_str
        # Map base reference (without -N suffix)  →  file ID
        base = re.sub(r"-\d+$", "", ref)
        if base != ref:
            # Only set base mapping if not already claimed by a full ref
            lookup.setdefault(base, file_id_str)

    return lookup


def resolve_cross_references(hyperedges: list, ref_lookup: dict[str, str],
                             nodes: dict):
    """Second pass: resolve ref:XX/YYYY entries to dok: nodes where possible."""
    resolved_count = 0
    unresolved_count = 0
    for edge in hyperedges:
        if "cross_references" not in edge:
            continue
        new_refs = []
        for cr in edge["cross_references"]:
            if not cr.startswith("ref:"):
                new_refs.append(cr)
                continue
            raw_ref = cr[4:]  # strip "ref:" prefix
            # Try exact match first, then base (without suffix)
            file_id = ref_lookup.get(raw_ref)
            if file_id is None:
                base = re.sub(r"-\d+$", "", raw_ref)
                file_id = ref_lookup.get(base)
            if file_id is not None:
                new_refs.append(f"dok:{file_id}")
                resolved_count += 1
            else:
                new_refs.append(cr)  # keep as unresolved ref:
                unresolved_count += 1
        edge["cross_references"] = new_refs
    return resolved_count, unresolved_count


def build_paragraph_index(hyperedges: list) -> dict[str, list[str]]:
    """Build an inverted index: law section → list of document IDs.

    Enables queries like "give me all documents about § 29-4" without
    traversing every hyperedge.
    """
    index: dict[str, list[str]] = {}
    for edge in hyperedges:
        doc_id = edge["document"]
        for section_id in edge.get("sections", []):
            index.setdefault(section_id, []).append(doc_id)

    # Sort each list for deterministic output
    for section_id in index:
        index[section_id] = sorted(set(index[section_id]))

    # Return sorted by section ID
    return dict(sorted(index.items()))


def load_law_structure(law_id: str) -> dict | None:
    """Load a law structure YAML file (e.g. data/pbl_struktur.yaml)."""
    path = LAW_STRUCTURE_DIR / f"{law_id}_struktur.yaml"
    if not path.exists():
        print(f"  WARN: {path} not found, skipping law structure for {law_id}",
              file=sys.stderr)
        return None
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


LAW_LABEL_PREFIX = {
    "pbl": "pbl.",
    "sak10": "SAK10",
    "tek17": "TEK17",
}


def _section_label(law_id: str, sec_num: str) -> str:
    """Generate a human-readable label like 'pbl. § 20-1' or 'SAK10 § 4-1'."""
    prefix = LAW_LABEL_PREFIX.get(law_id, law_id)
    return f"{prefix} § {sec_num}"


def inject_law_structure(structure: dict, nodes: dict, paragraph_index: dict):
    """Create chapter nodes and enrich/create section nodes from law structure.

    - Adds chapter nodes (kap:pbl-20) with title and list of sections.
    - Enriches existing law_section nodes with title and chapter reference.
    - Creates new law_section nodes for sections in the law that have no
      tolkningsuttalelser yet (coverage gaps), marked with has_documents=false.
    """
    law_id = structure["law"]["id"]
    chapters = structure.get("chapters", {})
    parts = structure.get("parts", {})

    # Build part lookup: chapter number → part info
    chapter_to_part = {}
    for part_num, part_info in parts.items():
        for chap_num in part_info.get("chapters", []):
            chapter_to_part[chap_num] = {
                "part": int(part_num),
                "part_title": part_info["title"],
            }

    chapter_count = 0
    section_count_new = 0
    section_count_enriched = 0

    for chap_num, chap_info in chapters.items():
        chap_num_int = int(chap_num)
        chap_id = f"kap:{law_id}-{chap_num}"
        section_ids = []

        for sec_num, sec_title in chap_info.get("sections", {}).items():
            node_id = f"lov:{law_id}§{sec_num}"
            section_ids.append(node_id)

            if node_id in nodes:
                # Enrich existing node with title and chapter
                nodes[node_id]["title"] = sec_title
                nodes[node_id]["chapter"] = chap_id
                has_docs = len(paragraph_index.get(node_id, [])) > 0
                nodes[node_id]["has_documents"] = has_docs
                section_count_enriched += 1
            else:
                # Create new node for section without tolkningsuttalelser
                nodes[node_id] = {
                    "id": node_id,
                    "type": "law_section",
                    "law": law_id,
                    "section": sec_num,
                    "label": _section_label(law_id, sec_num),
                    "title": sec_title,
                    "chapter": chap_id,
                    "has_documents": False,
                }
                section_count_new += 1

        # Create chapter node
        part_info = chapter_to_part.get(chap_num_int, {})
        nodes[chap_id] = {
            "id": chap_id,
            "type": "chapter",
            "law": law_id,
            "chapter": chap_num_int,
            "label": f"Kapittel {chap_num}",
            "title": chap_info["title"],
            "sections": sorted(section_ids),
            "part": part_info.get("part"),
            "part_title": part_info.get("part_title"),
        }
        chapter_count += 1

    print(f"  Law structure ({law_id}): {chapter_count} chapters, "
          f"{section_count_enriched} sections enriched, "
          f"{section_count_new} new sections added")

    return chapter_count, section_count_new


# === Theme inference for Sivilombudet ===

# Mapping from concepts to themes for fallback inference.
# Only strong signals: the concept is a near-synonym for the theme.
_CONCEPT_THEME_FALLBACK = {
    "begrep:dispensasjon": "dispensasjon",
    "begrep:strandsone": "strandsone",
    "begrep:naturfare": "naturfare",
    "begrep:ferdigattest": "ferdigattest",
    "begrep:nabovarsling": "nabovarsling",
    "begrep:gebyr": "gebyr",
    "begrep:fradeling": "fradeling",
    "begrep:ansvarsrett": "ansvarsrett",
    "begrep:tilsyn": "tilsyn",
    "begrep:estetikk": "estetikk",
    "begrep:tvangsmulkt": "ulovlighetsoppfoelging",
    "begrep:overtredelsesgebyr": "ulovlighetsoppfoelging",
    "begrep:bruksendring": "bruksendring",
    "begrep:bortfall-tillatelse": "bortfall-av-tillatelse",
    "begrep:eksisterende-byggverk": "eksisterende-byggverk",
    "begrep:saksbehandlingstid": "saksbehandlingstid",
    "begrep:privatrettslig": "privatrettslige-forhold",
    "begrep:korttidsutleie": "bruksendring",
    "begrep:plattformutleie": "bruksendring",
    "begrep:hyblifisering": "bruksendring",
    # Note: plankrav and rekkefolgekrav are NOT in fallback because
    # "reguleringsplan" and "rekkefølgekrav" appear too broadly in text.
    # Theme is assigned only when kap. 11/12/17 sections are referenced.
}


def _build_theme_section_map(themes_defs: list[dict]) -> tuple[dict, dict]:
    """Build mappings from section node IDs to theme IDs.

    Parses the 'paragraphs' field in each theme definition and returns:
    - exact_map:   section node ID → list of theme IDs
    - chapter_map: (law, chapter_number_str) → list of theme IDs
    """
    exact_map: dict[str, list[str]] = {}
    chapter_map: dict[tuple[str, str], list[str]] = {}

    for themes_def in themes_defs:
        for theme_id, theme_info in themes_def.items():
            for para_ref in theme_info.get("paragraphs", []):
                # TEK17 chapter: "TEK17 kap. 5"
                m = re.match(r"TEK17\s+kap\.\s*(\d+)", para_ref)
                if m:
                    chapter_map.setdefault(("tek17", m.group(1)), []).append(theme_id)
                    continue

                # Chapter-level: "kap. 32"
                m = re.match(r"kap\.\s*(\d+)", para_ref)
                if m:
                    chapter_map.setdefault(("pbl", m.group(1)), []).append(theme_id)
                    continue

                # SAK10 section: "SAK10 § 4-1"
                m = re.match(r"SAK10\s*§\s*(\d+-\d+)", para_ref)
                if m:
                    node_id = f"lov:sak10§{m.group(1)}"
                    exact_map.setdefault(node_id, []).append(theme_id)
                    continue

                # PBL section: "§ 20-1" (possibly with ledd/bokstav suffix)
                m = re.match(r"§\s*(\d+-\d+)", para_ref)
                if m:
                    node_id = f"lov:pbl§{m.group(1)}"
                    exact_map.setdefault(node_id, []).append(theme_id)
                    continue

    return exact_map, chapter_map


def _infer_themes(section_ids: list[str], concepts: list[str],
                  exact_map: dict, chapter_map: dict) -> list[str]:
    """Infer themes for a document based on its sections and concepts.

    Returns a sorted list of theme IDs (without 'tema:' prefix).
    """
    themes: set[str] = set()

    for section_id in section_ids:
        # Direct section match
        if section_id in exact_map:
            themes.update(exact_map[section_id])

        # Chapter-level match: "lov:pbl§32-1" → law="pbl", chapter="32"
        m = re.match(r"lov:(\w+)§(\d+)-", section_id)
        if m:
            key = (m.group(1), m.group(2))
            if key in chapter_map:
                themes.update(chapter_map[key])

    # Concept-based fallback: only add if we have strong concept→theme signals
    for concept in concepts:
        fallback_theme = _CONCEPT_THEME_FALLBACK.get(concept)
        if fallback_theme:
            themes.add(fallback_theme)

    return sorted(themes)


def _sanitize_saksnummer(saksnummer: str) -> str:
    """Convert saksnummer like '2025/171' to a safe ID fragment 'somb-2025-171'."""
    return "somb-" + saksnummer.replace("/", "-")


def _parse_siv_date(dato_str: str | None) -> str | None:
    """Parse Sivilombudet date format 'DD.MM.YYYY' to 'YYYY-MM-DD'."""
    if not dato_str:
        return None
    m = RE_DATE_SHORT.search(dato_str)
    if m:
        day, month, year = m.groups()
        return f"{year}-{int(month):02d}-{int(day):02d}"
    return None


def _year_from_saksnummer(saksnummer: str) -> str | None:
    """Extract 4-digit year from saksnummer like '2025/171'."""
    parts = saksnummer.split("/")
    if parts and parts[0].isdigit() and len(parts[0]) == 4:
        return parts[0]
    return None


def _load_all_theme_defs() -> list[dict]:
    """Load theme definitions from all _index.yaml files."""
    defs = []
    for source in LAW_SOURCES:
        index_file = source["dir"] / "_index.yaml"
        if index_file.exists():
            with open(index_file, "r", encoding="utf-8") as f:
                index = yaml.safe_load(f)
            themes = index.get("themes", {})
            if themes:
                defs.append(themes)
    return defs


def process_sivilombudet(nodes: dict, hyperedges: list, all_files_def: dict,
                         theme_exact_map: dict, theme_chapter_map: dict):
    """Process Sivilombudet pbl-uttalelser and add to shared nodes/edges.

    Reads the fulltekst JSON which contains 261 uttalelser with full text.
    Extracts legal references, concepts, and cross-references using the same
    regex patterns as tolkningsuttalelser.  Infers themes from matched
    sections and concepts.
    """
    fulltekst_path = SIVILOMBUDET_DIR / "pbl-uttalelser-fulltekst.json"
    if not fulltekst_path.exists():
        print(f"  WARN: {fulltekst_path} not found, skipping Sivilombudet",
              file=sys.stderr)
        return

    with open(fulltekst_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    uttalelser = data.get("uttalelser", [])
    doc_count = 0
    themed_count = 0

    for entry in uttalelser:
        saksnummer = entry.get("saksnummer", "")
        if not saksnummer:
            continue

        text = entry.get("uttalelse", "")
        title = entry.get("tittel", "")
        url = entry.get("url", "")
        dato = entry.get("dato")

        file_id = _sanitize_saksnummer(saksnummer)
        doc_id = f"dok:{file_id}"

        # Skip if already present (shouldn't happen, but be safe)
        if doc_id in nodes:
            continue

        year = _year_from_saksnummer(saksnummer)
        doc_date = _parse_siv_date(dato)

        # Extract references from full text using same extractors
        paragraphs = extract_paragraphs(text) if text else []
        sak10_refs = extract_sak10(text) if text else []
        tek_refs = extract_tek(text) if text else []
        concepts = extract_concepts(text) if text else []
        cross_refs = extract_cross_refs(text, saksnummer) if text else []

        # Create law section nodes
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
                    "law": "tek17",
                    "section": section_num,
                    "label": f"TEK17 § {section_num}",
                }
            section_ids.append(tek_id)

        # Infer themes from sections and concepts
        inferred_themes = _infer_themes(
            section_ids, concepts, theme_exact_map, theme_chapter_map
        )
        primary_theme = inferred_themes[0] if inferred_themes else ""
        theme_node_ids = [f"tema:{t}" for t in inferred_themes]

        if inferred_themes:
            themed_count += 1

        # Create document node
        nodes[doc_id] = {
            "id": doc_id,
            "type": "document",
            "law_source": "sivilombudet",
            "label": title,
            "reference": saksnummer,
            "source": url,
            "theme": primary_theme,
            "year": year,
            "date": doc_date,
        }

        # Register in all_files_def for cross-reference resolution
        all_files_def[file_id] = {
            "reference": saksnummer,
            "title": title,
            "source": url,
        }

        # Create concept nodes
        for c in concepts:
            if c not in nodes:
                label = c.replace("begrep:", "").replace("-", " ").title()
                nodes[c] = {
                    "id": c,
                    "type": "concept",
                    "label": label,
                }

        # Build hyperedge
        hyperedge = {
            "id": f"he:{file_id}",
            "document": doc_id,
            "sections": sorted(set(section_ids)),
            "themes": theme_node_ids,
            "concepts": sorted(set(concepts)),
        }

        if cross_refs:
            hyperedge["cross_references"] = [f"ref:{cr}" for cr in cross_refs]

        hyperedges.append(hyperedge)
        doc_count += 1

    print(f"  sivilombudet: {doc_count} documents processed"
          f" ({themed_count} with themes, {doc_count - themed_count} without)")


def build_hypergraph():
    """Main builder function — processes all law sources."""
    nodes = {}
    hyperedges = []
    all_files_def = {}

    for source in LAW_SOURCES:
        process_source(source, nodes, hyperedges, all_files_def)

    # --- Build theme→section map for Sivilombudet inference ---
    all_theme_defs = _load_all_theme_defs()
    theme_exact_map, theme_chapter_map = _build_theme_section_map(all_theme_defs)

    # --- Sivilombudet integration ---
    process_sivilombudet(nodes, hyperedges, all_files_def,
                         theme_exact_map, theme_chapter_map)

    # --- Cross-reference resolution (second pass) ---
    ref_lookup = build_ref_lookup(all_files_def)
    resolved, unresolved = resolve_cross_references(hyperedges, ref_lookup, nodes)
    print(f"\n  Cross-references: {resolved} resolved, {unresolved} unresolved")

    # --- Inverted paragraph index ---
    paragraph_index = build_paragraph_index(hyperedges)
    print(f"  Paragraph index:  {len(paragraph_index)} sections indexed")

    # --- Law structure injection ---
    for law_id in ("pbl", "sak10", "tek17"):
        structure = load_law_structure(law_id)
        if structure:
            inject_law_structure(structure, nodes, paragraph_index)

    # Sort nodes by type then id
    node_list = sorted(nodes.values(), key=lambda n: (n["type"], n["id"]))

    # Statistics
    by_source = {}
    for n in node_list:
        if n["type"] == "document":
            src = n.get("law_source", "unknown")
            by_source[src] = by_source.get(src, 0) + 1

    law_sections = [n for n in node_list if n["type"] == "law_section"]
    chapters_list = [n for n in node_list if n["type"] == "chapter"]
    by_law_sections = {}
    by_law_chapters = {}
    for n in law_sections:
        law = n.get("law", "unknown")
        by_law_sections[law] = by_law_sections.get(law, 0) + 1
    for n in chapters_list:
        law = n.get("law", "unknown")
        by_law_chapters[law] = by_law_chapters.get(law, 0) + 1
    stats = {
        "total_nodes": len(node_list),
        "documents": sum(1 for n in node_list if n["type"] == "document"),
        "documents_by_source": by_source,
        "chapters": len(chapters_list),
        "chapters_by_law": by_law_chapters,
        "law_sections": len(law_sections),
        "law_sections_by_law": by_law_sections,
        "law_sections_with_documents": sum(
            1 for n in law_sections if n.get("has_documents", True)
        ),
        "law_sections_without_documents": sum(
            1 for n in law_sections if not n.get("has_documents", True)
        ),
        "themes": sum(1 for n in node_list if n["type"] == "theme"),
        "concepts": sum(1 for n in node_list if n["type"] == "concept"),
        "hyperedges": len(hyperedges),
        "cross_refs_resolved": resolved,
        "cross_refs_unresolved": unresolved,
        "paragraph_index_sections": len(paragraph_index),
    }

    from datetime import date

    all_sources = [s["id"] for s in LAW_SOURCES] + ["sivilombudet"]
    sources_desc = " + ".join(s["label"] for s in LAW_SOURCES) + " + Sivilombudet"
    hypergraph = {
        "$schema": "hypergraph-v2",
        "description": f"Hypergraf over tolkningsuttalelser: {sources_desc}",
        "generated": date.today().isoformat(),
        "sources": all_sources,
        "regulation_stack": {
            "description": "Hierarki: lov → forskrift → forskrift",
            "layers": [
                {"id": "pbl", "type": "lov", "label": "Plan- og bygningsloven"},
                {"id": "sak10", "type": "forskrift", "label": "Byggesaksforskriften (SAK10)",
                 "hjemmel": "pbl"},
                {"id": "tek17", "type": "forskrift", "label": "Byggteknisk forskrift (TEK17)",
                 "hjemmel": "pbl"},
            ],
        },
        "stats": stats,
        "nodes": node_list,
        "hyperedges": hyperedges,
        "paragraph_index": paragraph_index,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(hypergraph, f, ensure_ascii=False, indent=2)

    print(f"\nHypergraph written to {OUTPUT_FILE}")
    print(f"  Nodes:      {stats['total_nodes']}")
    print(f"    Documents:    {stats['documents']} ({by_source})")
    print(f"    Chapters:     {stats['chapters']}")
    print(f"    Law sections: {stats['law_sections']}"
          f" ({stats['law_sections_with_documents']} with docs,"
          f" {stats['law_sections_without_documents']} without)")
    print(f"    Themes:       {stats['themes']}")
    print(f"    Concepts:     {stats['concepts']}")
    print(f"  Hyperedges: {stats['hyperedges']}")
    print(f"  Paragraph index: {stats['paragraph_index_sections']} sections")


if __name__ == "__main__":
    build_hypergraph()
