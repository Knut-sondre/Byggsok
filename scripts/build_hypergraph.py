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
OUTPUT_FILE = BASE_DIR / "hypergraph.json"
DATA_DIR = BASE_DIR / "data"
LAW_STRUCTURE_DIR = BASE_DIR / "data"

# Law source directories to process. Each must contain an _index.yaml.
LAW_SOURCES = [
    {"id": "pbl", "dir": TOLKNINGSUTTALELSER_DIR / "pbl", "label": "Plan- og bygningsloven"},
    {"id": "sak10", "dir": TOLKNINGSUTTALELSER_DIR / "SAK10", "label": "Byggesaksforskriften (SAK10)"},
    {"id": "sivilombudet", "dir": TOLKNINGSUTTALELSER_DIR / "sivilombudet", "label": "Sivilombudet"},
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
    "seksjonering": r"\bseksjonering(?:en)?\b",
    "universell-utforming": r"\buniversell\s+utforming\b",
    "tilgjengelighet": r"\btilgjengelighet(?:en|skrav)?\b",
    "parkering": r"\bparkering(?:en|splass|snorm|skrav)?\b",
    "uteoppholdsareal": r"\buteoppholdsareal(?:et|ene)?\b",
    "byggegrense": r"\bbyggegrense(?:n|r)?\b",
    "tomtegrense": r"\btomtegrense(?:n|r)?\b",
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
    """Infer 4-digit year from filename.

    Handles:
      '24_797'       → '2024'  (2-digit prefix)
      'somb_2025_171' → '2025'  (sivilombudet format)
      'id2548448'     → None   (regjeringen.no ID)
    """
    parts = filename.split("_")
    prefix = parts[0]
    if prefix.isdigit():
        y = int(prefix)
        if y >= 90:
            return f"19{y}"
        else:
            return f"20{y:02d}"
    # Sivilombudet format: somb_YYYY_NNNN
    if prefix == "somb" and len(parts) >= 2 and parts[1].isdigit() and len(parts[1]) == 4:
        return parts[1]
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
        # Support both "themes" (list) and "theme" (string, backward-compatible)
        theme_ids = file_info.get("themes", None)
        if theme_ids is None:
            single_theme = file_info.get("theme", "")
            theme_ids = [single_theme] if single_theme else []
        elif isinstance(theme_ids, str):
            theme_ids = [theme_ids] if theme_ids else []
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

        # Build a clean text snippet for full-text search
        clean_text = re.sub(r'[#*_\[\]()>`]', '', text)
        clean_text = re.sub(r'\s+', ' ', clean_text).strip()
        text_snippet = clean_text[:3000]

        # Create document node with law_source tag
        doc_id = f"dok:{file_id_str}"
        nodes[doc_id] = {
            "id": doc_id,
            "type": "document",
            "law_source": source_id,
            "label": title,
            "reference": str(reference),
            "source": source_url,
            "themes": theme_ids,
            "year": year,
            "date": doc_date,
            "text_snippet": text_snippet,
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

        # Create theme nodes for all themes
        for tid in theme_ids:
            tnid = f"tema:{tid}"
            if tnid not in nodes and tid in themes_def:
                tinfo = themes_def[tid]
                nodes[tnid] = {
                    "id": tnid,
                    "type": "theme",
                    "label": tinfo["title"],
                    "description": tinfo.get("description", ""),
                    "paragraphs": tinfo.get("paragraphs", []),
                }

        # Build hyperedge for this document — with typed relations
        theme_node_ids = [f"tema:{tid}" for tid in theme_ids if tid]
        sections_typed = []
        for sec_id in sorted(set(section_ids)):
            if sec_id.startswith("lov:sak10") or sec_id.startswith("lov:tek17"):
                relation = "utfyller"
            else:
                relation = "tolker"
            sections_typed.append({"id": sec_id, "relation": relation})

        hyperedge = {
            "id": f"he:{file_id_str}",
            "document": doc_id,
            "sections": sections_typed,
            "themes": theme_node_ids,
            "concepts": sorted(set(concepts)),
        }

        if cross_refs:
            # Store raw references as ref: — resolved in second pass
            hyperedge["cross_references"] = [f"ref:{cr}" for cr in cross_refs]

        hyperedges.append(hyperedge)
        doc_count += 1

    print(f"  {source_id}: {doc_count} documents processed")


def _normalize_ref(ref: str) -> str:
    """Normalize a reference string for matching.

    - Converts underscores to slashes (16_5378 → 16/5378)
    - Strips leading zeros from each part (016/05378 → 16/5378)
    """
    normalized = ref.replace("_", "/")
    if "/" in normalized:
        parts = normalized.split("/", 1)
        parts[0] = parts[0].lstrip("0") or "0"
        parts[1] = parts[1].lstrip("0") or "0"
        normalized = "/".join(parts)
    return normalized


def build_ref_lookup(all_files_def: dict) -> dict[str, str]:
    """Build a lookup table from reference strings to file IDs.

    Maps both the full reference (e.g. "16/5378-2") and the base reference
    without suffix (e.g. "16/5378") to the file ID.  This allows cross-
    references like "sak 16/5378" to resolve even when the file's own
    reference includes a suffix.

    Also adds:
    - Normalized forms (underscores→slashes, stripped leading zeros)
    - File ID as slash-form reference for files without explicit reference
    - Short-year variants (2016/5378 → 16/5378)
    """
    lookup: dict[str, str] = {}
    for file_id, file_info in all_files_def.items():
        file_id_str = str(file_id)
        ref = str(file_info.get("reference", ""))

        # For files without a reference, derive one from the file ID
        if not ref:
            ref = file_id_str.replace("_", "/")

        # Map full reference  →  file ID
        lookup[ref] = file_id_str
        # Map base reference (without -N suffix)  →  file ID
        base = re.sub(r"-\d+$", "", ref)
        if base != ref:
            # Only set base mapping if not already claimed by a full ref
            lookup.setdefault(base, file_id_str)

        # Normalized form (underscores→slashes, strip leading zeros)
        normalized = _normalize_ref(ref)
        lookup.setdefault(normalized, file_id_str)
        norm_base = re.sub(r"-\d+$", "", normalized)
        if norm_base != normalized:
            lookup.setdefault(norm_base, file_id_str)

        # Full-year → short-year variant (2016/5378 → 16/5378)
        if "/" in ref:
            year_part = ref.split("/")[0]
            if len(year_part) == 4 and year_part.isdigit():
                short = ref[2:]  # "2016/5378" → "16/5378"
                lookup.setdefault(short, file_id_str)
                short_base = re.sub(r"-\d+$", "", short)
                if short_base != short:
                    lookup.setdefault(short_base, file_id_str)

        # Short-year → full-year variant (16/5378 → 2016/5378)
        if "/" in ref:
            year_part = ref.split("/")[0]
            if len(year_part) == 2 and year_part.isdigit():
                y = int(year_part)
                prefix = "19" if y >= 90 else "20"
                full_year = f"{prefix}{ref}"
                lookup.setdefault(full_year, file_id_str)
                full_base = re.sub(r"-\d+$", "", full_year)
                if full_base != full_year:
                    lookup.setdefault(full_base, file_id_str)

        # Also register file_id's slash-form if different from ref
        slash_form = file_id_str.replace("_", "/")
        if slash_form != ref:
            lookup.setdefault(slash_form, file_id_str)
            slash_base = re.sub(r"-\d+$", "", slash_form)
            if slash_base != slash_form:
                lookup.setdefault(slash_base, file_id_str)

    return lookup


def _lookup_ref(raw_ref: str, ref_lookup: dict[str, str]) -> str | None:
    """Try multiple normalization strategies to resolve a reference."""
    # 1. Exact match
    file_id = ref_lookup.get(raw_ref)
    if file_id is not None:
        return file_id

    # 2. Base without suffix (-N)
    base = re.sub(r"-\d+$", "", raw_ref)
    if base != raw_ref:
        file_id = ref_lookup.get(base)
        if file_id is not None:
            return file_id

    # 3. Normalized form (underscores→slashes, strip leading zeros)
    normalized = _normalize_ref(raw_ref)
    if normalized != raw_ref:
        file_id = ref_lookup.get(normalized)
        if file_id is not None:
            return file_id
        norm_base = re.sub(r"-\d+$", "", normalized)
        if norm_base != normalized:
            file_id = ref_lookup.get(norm_base)
            if file_id is not None:
                return file_id

    # 4. Year normalization: full year → short year (2016/5378 → 16/5378)
    if "/" in raw_ref:
        year_part = raw_ref.split("/")[0]
        if len(year_part) == 4 and year_part.isdigit():
            short = raw_ref[2:]
            file_id = ref_lookup.get(short)
            if file_id is not None:
                return file_id
            short_base = re.sub(r"-\d+$", "", short)
            if short_base != short:
                file_id = ref_lookup.get(short_base)
                if file_id is not None:
                    return file_id

    return None


def resolve_cross_references(hyperedges: list, ref_lookup: dict[str, str],
                             nodes: dict):
    """Second pass: resolve ref:XX/YYYY entries to dok: nodes where possible.

    Creates phantom nodes (status=missing) for references that cannot be
    resolved to an existing document.
    """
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
            file_id = _lookup_ref(raw_ref, ref_lookup)
            if file_id is not None:
                new_refs.append(f"dok:{file_id}")
                resolved_count += 1
            else:
                # Create phantom node for unresolved reference
                phantom_id = f"dok:missing:{raw_ref.replace('/', '-')}"
                if phantom_id not in nodes:
                    nodes[phantom_id] = {
                        "id": phantom_id,
                        "type": "document",
                        "status": "missing",
                        "reference": raw_ref,
                        "label": f"[Mangler] Sak {raw_ref}",
                    }
                new_refs.append(phantom_id)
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
        for sec in edge.get("sections", []):
            section_id = sec["id"] if isinstance(sec, dict) else sec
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


# === data/ tree integration ===

# Map from frontmatter type → hypergraph node type
DATA_NODE_TYPE_MAP = {
    "lov": "law_text",
    "forskrift": "regulation_text",
    "forarbeid": "preparatory_work",
    "rundskriv": "circular",
    "tolkningsuttalelse": "interpretation",
    "veiledning": "guidance",
    "temaveileder": "guidance",
}

# Map from frontmatter type → relation to law sections
DATA_RELATION_MAP = {
    "lov": "hjemmel",
    "forskrift": "utfyller",
    "forarbeid": "forarbeid-til",
    "rundskriv": "veileder",
    "tolkningsuttalelse": "tolker",
    "veiledning": "veileder",
    "temaveileder": "veileder",
}


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Parse YAML frontmatter from markdown text."""
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            meta = yaml.safe_load(parts[1])
            body = parts[2].strip()
            return meta or {}, body
    return {}, text


def _frontmatter_ref_to_section_id(ref: str) -> str | None:
    """Convert a frontmatter law_sections reference to a section node ID.

    Examples:
        "pbl-19-2"  → "lov:pbl§19-2"
        "pbl-1-8"   → "lov:pbl§1-8"
        "sak10-4-1" → "lov:sak10§4-1"
        "tek17-5-2" → "lov:tek17§5-2"
    """
    for prefix in ("pbl-", "sak10-", "tek17-"):
        if ref.startswith(prefix):
            law = prefix.rstrip("-")
            section = ref[len(prefix):]
            # section is like "19-2" or "1-8"
            return f"lov:{law}§{section}"
    return None


def process_data_tree(nodes: dict, hyperedges: list):
    """Process the data/ tree and add structured reference files to the hypergraph.

    Reads all markdown files under data/ (excluding schema/ and KATEGORISERING.md),
    parses YAML frontmatter, creates typed nodes, extracts paragraph references,
    and builds hyperedges linking documents to law sections.
    """
    md_files = [
        p for p in DATA_DIR.rglob("*.md")
        if "schema" not in p.parts and p.name != "KATEGORISERING.md"
    ]

    doc_count = 0
    for md_path in sorted(md_files):
        text = md_path.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(text)

        if not meta or "id" not in meta:
            continue

        doc_id_raw = meta["id"]
        doc_type = meta.get("type", "unknown")
        node_type = DATA_NODE_TYPE_MAP.get(doc_type, "document")
        relation = DATA_RELATION_MAP.get(doc_type, "relatert")

        # Prefix with "data:" to avoid ID collisions with tolkningsuttalelser
        doc_id = f"dok:data:{doc_id_raw}"

        if doc_id in nodes:
            continue

        # Clean text for full-text search
        clean_text = re.sub(r'[#*_\[\]()>`]', '', body)
        clean_text = re.sub(r'\s+', ' ', clean_text).strip()

        nodes[doc_id] = {
            "id": doc_id,
            "type": node_type,
            "law_source": "data",
            "label": meta.get("title", doc_id_raw),
            "short_title": meta.get("short_title", ""),
            "summary": meta.get("summary", ""),
            "topics": meta.get("topics", []),
            "source_url": meta.get("source_url", ""),
            "source_name": meta.get("source_name", ""),
            "date": str(meta.get("date", "")),
            "status": meta.get("status", ""),
            "text_snippet": clean_text[:3000],
        }

        # Extract paragraph references from body text
        paragraphs = extract_paragraphs(body)
        sak10_refs = extract_sak10(body)
        tek_refs = extract_tek(body)
        concepts = extract_concepts(body)

        # Build section IDs from text extraction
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

        # Also use law_sections from frontmatter (tolkningsuttalelser have this)
        for law_sec in meta.get("law_sections", []):
            sec_id = _frontmatter_ref_to_section_id(law_sec)
            if sec_id and sec_id not in section_ids:
                section_ids.append(sec_id)
                if sec_id not in nodes:
                    sec_num = sec_id.split("§")[1] if "§" in sec_id else ""
                    law = sec_id.split(":")[1].split("§")[0] if ":" in sec_id else "pbl"
                    nodes[sec_id] = {
                        "id": sec_id,
                        "type": "law_section",
                        "law": law,
                        "section": sec_num,
                        "label": _section_label(law, sec_num),
                    }

        # Concept nodes
        for c in concepts:
            if c not in nodes:
                label = c.replace("begrep:", "").replace("-", " ").title()
                nodes[c] = {
                    "id": c,
                    "type": "concept",
                    "label": label,
                }

        # Build typed sections for hyperedge
        sections_typed = []
        for sec_id in sorted(set(section_ids)):
            sections_typed.append({"id": sec_id, "relation": relation})

        hyperedge = {
            "id": f"he:data:{doc_id_raw}",
            "document": doc_id,
            "sections": sections_typed,
            "themes": [],
            "concepts": sorted(set(concepts)),
        }

        # Store related document references for cross-document traversal
        related = meta.get("related", [])
        if related:
            hyperedge["related"] = [f"dok:data:{r}" for r in related]

        hyperedges.append(hyperedge)
        doc_count += 1

    print(f"  data/ tree: {doc_count} documents processed")


def build_hypergraph():
    """Main builder function — processes all law sources."""
    nodes = {}
    hyperedges = []
    all_files_def = {}

    for source in LAW_SOURCES:
        process_source(source, nodes, hyperedges, all_files_def)

    # --- data/ tree: structured reference files ---
    process_data_tree(nodes, hyperedges)

    # --- Cross-reference resolution (second pass) ---
    ref_lookup = build_ref_lookup(all_files_def)
    resolved, unresolved = resolve_cross_references(hyperedges, ref_lookup, nodes)
    print(f"\n  Cross-references: {resolved} resolved, {unresolved} unresolved")

    # --- Log unresolved references ---
    unresolved_refs = []
    for edge in hyperedges:
        for ref in edge.get("cross_references", []):
            if ref.startswith("dok:missing:"):
                raw_ref = nodes[ref]["reference"]
                unresolved_refs.append({
                    "from_document": edge["document"],
                    "raw_reference": raw_ref,
                    "phantom_node": ref,
                })
    if unresolved_refs:
        report_path = BASE_DIR / "unresolved_references.json"
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(unresolved_refs, f, ensure_ascii=False, indent=2)
        print(f"  Wrote {len(unresolved_refs)} unresolved references to {report_path.name}")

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
    by_type = {}
    for n in node_list:
        ntype = n["type"]
        by_type[ntype] = by_type.get(ntype, 0) + 1
        if ntype == "document":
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

    # Count data/ tree node types
    data_node_types = ("law_text", "regulation_text", "preparatory_work",
                       "circular", "interpretation", "guidance")
    data_counts = {t: by_type.get(t, 0) for t in data_node_types if by_type.get(t, 0) > 0}

    stats = {
        "total_nodes": len(node_list),
        "documents": sum(1 for n in node_list if n["type"] == "document"),
        "documents_by_source": by_source,
        "data_tree": data_counts,
        "data_tree_total": sum(data_counts.values()),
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
        "nodes_by_type": by_type,
    }

    from datetime import date

    sources_desc = " + ".join(s["label"] for s in LAW_SOURCES)
    hypergraph = {
        "$schema": "hypergraph-v3",
        "description": f"Hypergraf over norsk byggesakslovgivning: {sources_desc} + strukturerte referansefiler",
        "generated": date.today().isoformat(),
        "sources": [s["id"] for s in LAW_SOURCES] + ["data"],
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
    if data_counts:
        print(f"    Data tree:    {stats['data_tree_total']} ({data_counts})")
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
