#!/usr/bin/env python3
"""
Fetch and parse official law texts from Lovdata's free public API.

Downloads gjeldende-lover.tar.bz2 and gjeldende-sentrale-forskrifter.tar.bz2,
extracts the XML for PBL, SAK10 and TEK17, and parses each paragraph into
structured data.

The parsed output is written to lovdata_cache/ as JSON files that can be
used by verify_law_texts.py to compare against our stored texts.

API endpoints (no authentication required, NLOD 2.0 license):
  - https://api.lovdata.no/v1/publicData/get/gjeldende-lover.tar.bz2
  - https://api.lovdata.no/v1/publicData/get/gjeldende-sentrale-forskrifter.tar.bz2
"""

import json
import re
import sys
import tarfile
import tempfile
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET

try:
    import requests
except ImportError:
    print("Krever 'requests'-pakken: pip install requests")
    sys.exit(1)


BASE_DIR = Path(__file__).resolve().parent.parent
CACHE_DIR = BASE_DIR / "lovdata_cache"

# Lovdata public API endpoints
URLS = {
    "lover": "https://api.lovdata.no/v1/publicData/get/gjeldende-lover.tar.bz2",
    "forskrifter": "https://api.lovdata.no/v1/publicData/get/gjeldende-sentrale-forskrifter.tar.bz2",
}

# Laws and regulations we care about, mapped to their Lovdata identifiers.
# Tarball file naming convention:
#   Laws:        nl/nl-YYYYMMDD-NNN.xml  (e.g., nl-20080627-071)
#   Regulations: sf/sf-YYYYMMDD-NNNN.xml (e.g., sf-20100326-0488)
TARGETS = {
    "pbl": {
        "type": "lov",
        "pattern": "nl-20080627-071",  # lov 2008-06-27 nr 71
        "label": "Plan- og bygningsloven",
    },
    "sak10": {
        "type": "forskrift",
        "pattern": "sf-20100326-0488",  # forskrift 2010-03-26 nr 488
        "label": "Byggesaksforskriften (SAK10)",
    },
    "tek17": {
        "type": "forskrift",
        "pattern": "sf-20170619-0840",  # forskrift 2017-06-19 nr 840
        "label": "Byggteknisk forskrift (TEK17)",
    },
}


def download_tarball(url: str, label: str) -> bytes:
    """Download a tarball from Lovdata API with progress indicator."""
    print(f"  Laster ned {label}...")
    resp = requests.get(url, stream=True, timeout=120)
    resp.raise_for_status()

    chunks = []
    total = 0
    for chunk in resp.iter_content(chunk_size=65536):
        chunks.append(chunk)
        total += len(chunk)
        mb = total / (1024 * 1024)
        print(f"\r  {mb:.1f} MB lastet ned...", end="", flush=True)

    print(f"\r  {total / (1024 * 1024):.1f} MB lastet ned. OK.")
    return b"".join(chunks)


def extract_text(element) -> str:
    """Recursively extract all text from an XML element."""
    parts = []
    if element.text:
        parts.append(element.text)
    for child in element:
        parts.append(extract_text(child))
        if child.tail:
            parts.append(child.tail)
    return "".join(parts)


def clean_text(text: str) -> str:
    """Normalize whitespace in extracted text."""
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tag_name(elem) -> str:
    """Get tag name without namespace."""
    t = elem.tag
    return t.split("}")[-1] if "}" in t else t


def _build_parent_map(root):
    """Build a child->parent mapping for the entire tree."""
    return {child: parent for parent in root.iter() for child in parent}


def parse_law_xml(xml_content: bytes, law_id: str) -> dict:
    """
    Parse a Lovdata XHTML file and extract all sections (paragraphs).

    Uses two strategies:
      1. ElementTree: find heading elements with "§", collect sibling content
      2. Regex fallback: split raw text at paragraph headings, extract <p> content

    Returns a dict with metadata and a list of sections, each containing:
      - number: e.g. "1-7"
      - title: e.g. "Felles behandling av plan- og byggesak"
      - paragraphs: list of paragraph texts (ledd)
      - full_text: all paragraphs joined
    """
    root = ET.fromstring(xml_content)
    sections = []

    # Build parent map once (proper ElementTree pattern)
    parent_map = _build_parent_map(root)

    # Pattern to match paragraph headings: "§ 1-7. Title" or "§ 29-4. Title"
    para_heading_re = re.compile(
        r"§\s*([\d]+-[\d]+[a-z]?)\.\s*(.*)", re.DOTALL
    )

    # Walk all elements looking for headings with "§"
    for elem in root.iter():
        tn = tag_name(elem)

        # Look for heading elements (h2, h3, h4, h5, h6)
        if tn not in ("h2", "h3", "h4", "h5", "h6"):
            continue

        heading_text = clean_text(extract_text(elem))
        match = para_heading_re.match(heading_text)
        if not match:
            continue

        section_num = match.group(1)
        title = match.group(2).strip()

        # Find parent using parent_map
        parent = parent_map.get(elem)

        paragraphs = []
        if parent is not None:

            # Collect content after the heading element.
            # Lovdata structure: each ledd is an <article class="legalP">
            # or <article class="numberedLegalP">. The law text is directly
            # in these elements (not wrapped in <p>). Skip "changesToParent"
            # elements which contain amendment notes, not law text.
            LEDD_CLASSES = ("legalP", "numberedLegalP", "listLegalP",
                            "listDefaultP")
            SKIP_CLASSES = ("changesToParent",)

            found_heading = False
            for child in parent:
                if child is elem:
                    found_heading = True
                    continue
                if not found_heading:
                    continue

                child_tn = tag_name(child)
                child_cls = child.get("class", "")

                # Stop at the next heading
                if child_tn in ("h2", "h3", "h4", "h5", "h6"):
                    break

                # Skip amendment notes
                if child_cls in SKIP_CLASSES:
                    continue

                # Ledd articles: extract text directly from the article
                if child_cls in LEDD_CLASSES:
                    para_text = clean_text(extract_text(child))
                    if para_text:
                        paragraphs.append(para_text)

                # Direct <p> elements
                elif child_tn == "p":
                    para_text = clean_text(extract_text(child))
                    if para_text:
                        paragraphs.append(para_text)

        sections.append({
            "number": section_num,
            "title": title,
            "paragraphs": paragraphs,
            "full_text": "\n\n".join(paragraphs),
        })

    # If ET-based parsing found headings but no paragraph text, try regex
    has_text = any(s["paragraphs"] for s in sections)
    if sections and not has_text:
        print(f"    ET-parsing fant {len(sections)} overskrifter men 0 ledd. "
              f"Prøver regex-fallback...")
        sections = _parse_with_regex(xml_content, law_id)

    return {
        "law_id": law_id,
        "label": TARGETS.get(law_id, {}).get("label", law_id),
        "section_count": len(sections),
        "sections": sections,
    }


def _parse_with_regex(xml_content: bytes, law_id: str) -> list:
    """
    Regex-based fallback parser for when ET parsing finds headings but no text.

    Splits the raw XML at paragraph heading patterns and extracts <p> content
    from each section.
    """
    text = xml_content.decode("utf-8", errors="replace")

    # Split at paragraph headings: look for heading tags containing "§ X-Y."
    # Pattern matches: <hN>§ 1-7. Title</hN> or <hN><span>§ 1-7.</span> Title</hN>
    heading_pattern = re.compile(
        r'<h[2-6][^>]*>(.*?)</h[2-6]>',
        re.DOTALL | re.IGNORECASE,
    )

    # Find all headings and their positions
    headings = []
    for m in heading_pattern.finditer(text):
        inner = re.sub(r'<[^>]+>', '', m.group(1))  # strip inner tags
        inner = re.sub(r'\s+', ' ', inner).strip()
        para_match = re.match(r'§\s*([\d]+-[\d]+[a-z]?)\.\s*(.*)', inner)
        if para_match:
            headings.append({
                "number": para_match.group(1),
                "title": para_match.group(2).strip(),
                "end_pos": m.end(),
            })

    # Extract ledd content between consecutive headings.
    # Lovdata uses <article class="legalP"> for ledd, not <p>.
    sections = []
    # Match both <article class="legalP"> and <article class="numberedLegalP">
    ledd_pattern = re.compile(
        r'<article\s+class="(?:numbered)?legalP"[^>]*>(.*?)</article>',
        re.DOTALL | re.IGNORECASE,
    )
    # Also try <p> as fallback
    p_pattern = re.compile(r'<p[^>]*>(.*?)</p>', re.DOTALL | re.IGNORECASE)

    for i, h in enumerate(headings):
        start = h["end_pos"]
        end = headings[i + 1]["end_pos"] if i + 1 < len(headings) else len(text)

        # Find section boundary more precisely: stop at next heading tag
        chunk = text[start:end]
        next_heading = re.search(r'<h[2-6][^>]*>.*?§\s*[\d]+-[\d]+', chunk,
                                 re.DOTALL | re.IGNORECASE)
        if next_heading:
            chunk = chunk[:next_heading.start()]

        # Try ledd articles first, then fall back to <p> elements
        paragraphs = []
        for pm in ledd_pattern.finditer(chunk):
            para_text = re.sub(r'<[^>]+>', '', pm.group(1))
            para_text = re.sub(r'\s+', ' ', para_text).strip()
            if para_text and len(para_text) > 5:
                paragraphs.append(para_text)

        if not paragraphs:
            for pm in p_pattern.finditer(chunk):
                para_text = re.sub(r'<[^>]+>', '', pm.group(1))
                para_text = re.sub(r'\s+', ' ', para_text).strip()
                if para_text and len(para_text) > 5:
                    paragraphs.append(para_text)

        sections.append({
            "number": h["number"],
            "title": h["title"],
            "paragraphs": paragraphs,
            "full_text": "\n\n".join(paragraphs),
        })

    if sections:
        with_text = sum(1 for s in sections if s["paragraphs"])
        print(f"    Regex-fallback: {len(sections)} paragrafer, "
              f"{with_text} med lovtekst")

    return sections


def dump_xml_structure(xml_content: bytes, max_depth: int = 4) -> str:
    """Show the XML tag structure for debugging."""
    root = ET.fromstring(xml_content)
    lines = []

    def walk(elem, depth=0):
        if depth > max_depth:
            return
        tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
        attrs = dict(elem.attrib)
        # Shorten long attribute values
        for k, v in attrs.items():
            if len(v) > 50:
                attrs[k] = v[:50] + "..."
        attr_str = f" {attrs}" if attrs else ""
        text_preview = ""
        if elem.text and elem.text.strip():
            t = elem.text.strip()[:60]
            text_preview = f' → "{t}"'
        lines.append(f"{'  ' * depth}<{tag}{attr_str}>{text_preview}")
        for child in list(elem)[:5]:  # Limit children shown
            walk(child, depth + 1)
        remaining = len(list(elem)) - 5
        if remaining > 0:
            lines.append(f"{'  ' * (depth+1)}... ({remaining} more children)")

    walk(root)
    return "\n".join(lines[:50])


def find_and_parse_from_tarball(tarball_data: bytes, targets: dict) -> dict:
    """
    Search a tarball for target law XML files and parse them.

    Returns dict of law_id -> parsed sections.
    """
    results = {}

    with tarfile.open(fileobj=BytesIO(tarball_data), mode="r:bz2") as tf:
        members = tf.getmembers()
        print(f"  Arkivet inneholder {len(members)} filer")

        # Show some sample filenames for debugging
        xml_members = [m for m in members if m.name.endswith(".xml")]
        print(f"  Herav {len(xml_members)} XML-filer")
        if xml_members[:5]:
            print(f"  Eksempler: {[m.name for m in xml_members[:5]]}")

        for law_id, info in targets.items():
            pattern = info["pattern"]
            matching = [m for m in xml_members if pattern in m.name]

            if matching:
                # Take the first (usually only) match
                member = matching[0]
                print(f"  Fant {law_id}: {member.name}")
                f = tf.extractfile(member)
                if f:
                    xml_content = f.read()
                    parsed = parse_law_xml(xml_content, law_id)
                    results[law_id] = parsed
                    print(f"    → {parsed['section_count']} paragrafer funnet")

                    # If no sections found, show XML structure for debugging
                    if parsed["section_count"] == 0:
                        print(f"    ADVARSEL: Ingen paragrafer funnet!")
                        print(f"    XML-struktur (diagnostikk):")
                        structure = dump_xml_structure(xml_content)
                        for line in structure.split("\n"):
                            print(f"      {line}")

                        # Save raw XML for manual inspection
                        debug_file = CACHE_DIR / f"{law_id}_raw_sample.xml"
                        # Save first 10KB for inspection
                        with open(debug_file, "wb") as df:
                            df.write(xml_content[:10240])
                        print(f"    Rå XML (første 10KB) lagret i: {debug_file}")
            else:
                print(f"  {law_id}: ikke funnet (mønster: {pattern})")
                # Show filenames that are closest to the pattern
                candidates = sorted(
                    xml_members,
                    key=lambda m: sum(
                        c1 == c2 for c1, c2 in zip(m.name, pattern)
                    ),
                    reverse=True,
                )[:3]
                if candidates:
                    print(f"    Nærmeste filnavn: {[m.name for m in candidates]}")

    return results


def main():
    """Download Lovdata data and parse target laws."""
    CACHE_DIR.mkdir(exist_ok=True)

    all_results = {}

    # Download and process laws
    print("\n=== Lover ===")
    law_targets = {k: v for k, v in TARGETS.items() if v["type"] == "lov"}
    if law_targets:
        data = download_tarball(URLS["lover"], "gjeldende lover")
        results = find_and_parse_from_tarball(data, law_targets)
        all_results.update(results)

    # Download and process regulations
    print("\n=== Forskrifter ===")
    reg_targets = {k: v for k, v in TARGETS.items() if v["type"] == "forskrift"}
    if reg_targets:
        data = download_tarball(URLS["forskrifter"], "gjeldende forskrifter")
        results = find_and_parse_from_tarball(data, reg_targets)
        all_results.update(results)

    # Write results
    for law_id, parsed in all_results.items():
        outfile = CACHE_DIR / f"{law_id}_sections.json"
        with open(outfile, "w", encoding="utf-8") as f:
            json.dump(parsed, f, ensure_ascii=False, indent=2)
        print(f"\n  Skrevet {outfile.name}: {parsed['section_count']} paragrafer")

    # Summary
    print("\n=== Oppsummering ===")
    for law_id, parsed in all_results.items():
        print(f"  {parsed['label']}: {parsed['section_count']} paragrafer")

    if not all_results:
        print("  ADVARSEL: Ingen lover/forskrifter ble funnet. Sjekk nettverkstilgang.")
        print("  Lovdata API krever tilgang fra tillatte IP-adresser.")
        print()
        print("  Alternativ: Last ned manuelt fra https://api.lovdata.no og")
        print("  legg tar.bz2-filene i lovdata_cache/raw/")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
