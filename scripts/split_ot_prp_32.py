#!/usr/bin/env python3
"""Split Ot.prp. nr. 32 (2007-2008) kap. 6 into per-§ markdown files.

Reads the PDF-converted txt file, parses section markers (Merknader/Merknad til § X-Y),
cleans up PDF artifacts, and writes per-§ markdown files with YAML frontmatter.
"""

import re
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
TXT_FILE = BASE_DIR / "data" / "incoming" / "Ot.prp. nr. 32 (2007-2008).txt"
OUTPUT_DIR = BASE_DIR / "data" / "forarbeider" / "ot-prp-32-2007-2008"

# Only PBL sections from kap. 6 (lines 18169-26462)
# Sections after §34-1 are amendments to other laws — skip
KAP6_START_LINE = 18165  # just before first Merknad
KAP6_END_LINE = 26576    # line of §35-1 (endringer i andre lover)

# Regex to match section headings in kap. 6
# Handles: "Merknader til § X-Y", "Merknad til § X-Y", "Merknader § X-Y"
RE_SECTION_HEADING = re.compile(
    r'^[Mm]erknad(?:er)?\s+(?:til\s+)?§?\s*(\d+-\d+(?:-\w+)?)\b'
)

# Page number lines to remove
RE_PAGE_NUMBER = re.compile(
    r'^\d+\s+Ot\.prp\.\s+nr\.\s+32\s*$'
    r'|'
    r'^\d{4}[–-]\d{4}\s+Ot\.prp\.\s+nr\.\s+32\s+\d+'
)

# Document title line to remove
RE_DOC_TITLE = re.compile(
    r'^Om lov om planlegging og byggesaksbehandling'
)

# Soft hyphen at end of line: merge with next line
RE_SOFT_HYPHEN = re.compile(r'\xad\s*$')

# Regular hyphen at end of line followed by continuation
RE_LINE_HYPHEN = re.compile(r'-\s*$')

# Topic mapping: §-section → relevant topics
# Based on KDD_TOPIC_TO_THEME valid values
SECTION_TOPICS = {
    "1-1": ["planprosess"],
    "1-2": [],
    "1-3": ["soknadsplikt"],
    "1-4": ["saksbehandling"],
    "1-5": ["reguleringsplan", "kommuneplan"],
    "1-6": ["tiltaksbegrep", "soknadsplikt"],
    "1-7": ["saksbehandling", "rammetillatelse"],
    "1-8": ["strandsone"],
    "1-9": ["saksbehandling"],
    "2-1": ["saksbehandling"],
    "2-2": ["saksbehandling"],
    "3-1": ["planprosess", "medvirkning"],
    "3-2": ["saksbehandling"],
    "3-3": ["kommuneplan"],
    "3-4": ["statlig-planlegging"],
    "3-5": ["statlig-planlegging"],
    "3-6": ["planprosess"],
    "3-7": ["planprosess"],
    "4-1": ["konsekvensutredning", "planprosess"],
    "4-2": ["konsekvensutredning"],
    "4-3": ["naturfare", "konsekvensutredning"],
    "5-1": ["medvirkning"],
    "5-2": ["medvirkning", "planprosess"],
    "5-3": ["planprosess"],
    "5-4": ["statlig-planlegging"],
    "5-5": ["statlig-planlegging"],
    "5-6": ["saksbehandling"],
    "6-1": ["statlig-planlegging"],
    "6-2": ["statlig-planlegging"],
    "6-3": ["statlig-planlegging"],
    "6-4": ["statlig-planlegging"],
    "7-1": ["statlig-planlegging"],
    "7-2": ["statlig-planlegging"],
    "8-1": ["statlig-planlegging"],
    "8-2": ["statlig-planlegging"],
    "8-3": ["statlig-planlegging"],
    "8-4": ["statlig-planlegging"],
    "8-5": ["statlig-planlegging"],
    "9-1": ["planprosess"],
    "9-2": ["planprosess"],
    "9-3": ["planprosess"],
    "9-4": ["planprosess"],
    "9-5": ["planprosess"],
    "9-6": ["planprosess"],
    "9-7": ["planprosess"],
    "10-1": ["kommuneplan"],
    "11-1": ["kommuneplan"],
    "11-2": ["kommuneplan"],
    "11-3": ["kommuneplan", "plankrav"],
    "11-4": ["kommuneplan"],
    "11-5": ["kommuneplan", "arealformaal"],
    "11-6": ["kommuneplan", "plankrav"],
    "11-7": ["kommuneplan", "arealformaal"],
    "11-8": ["kommuneplan", "hensynssone"],
    "11-9": ["kommuneplan"],
    "11-10": ["kommuneplan", "arealformaal"],
    "11-11": ["kommuneplan", "arealformaal"],
    "11-12": ["kommuneplan", "planprosess"],
    "11-13": ["kommuneplan", "planprosess"],
    "11-14": ["kommuneplan", "planprosess"],
    "11-15": ["kommuneplan"],
    "11-16": ["kommuneplan"],
    "11-17": ["kommuneplan"],
    "11-18": ["kommuneplan"],
    "12-1": ["reguleringsplan"],
    "12-2": ["reguleringsplan"],
    "12-3": ["reguleringsplan"],
    "12-4": ["reguleringsplan", "plankrav"],
    "12-5": ["reguleringsplan", "arealformaal"],
    "12-6": ["reguleringsplan", "hensynssone"],
    "12-7": ["reguleringsplan", "rekkefolgekrav"],
    "12-8": ["reguleringsplan", "planprosess"],
    "12-9": ["reguleringsplan", "planprosess"],
    "12-10": ["reguleringsplan", "planprosess"],
    "12-11": ["reguleringsplan", "planprosess"],
    "12-12": ["reguleringsplan"],
    "12-13": ["reguleringsplan"],
    "12-14": ["reguleringsplan"],
    "12-15": ["reguleringsplan"],
    "13-1": ["midlertidig-forbud"],
    "13-2": ["midlertidig-forbud"],
    "13-3": ["midlertidig-forbud"],
    "13-4": ["midlertidig-forbud", "statlig-planlegging"],
    "14-1": ["konsekvensutredning"],
    "14-2": ["konsekvensutredning"],
    "14-3": ["konsekvensutredning"],
    "14-4": ["konsekvensutredning"],
    "14-5": ["konsekvensutredning"],
    "14-6": ["konsekvensutredning"],
    "15-1": ["refusjon"],
    "19-1": ["dispensasjon", "saksbehandling"],
    "19-2": ["dispensasjon"],
    "19-3": ["dispensasjon"],
    "19-4": ["dispensasjon"],
    "34-1": ["overgangsbestemmelser"],
}


def clean_text(lines: list[str]) -> str:
    """Clean PDF artifacts from extracted text lines."""
    cleaned = []
    i = 0
    while i < len(lines):
        line = lines[i]

        # Remove page number lines
        if RE_PAGE_NUMBER.match(line.strip()):
            i += 1
            continue

        # Remove document title lines
        if RE_DOC_TITLE.match(line.strip()):
            i += 1
            continue

        # Skip empty lines that appear right after page number removal
        # (but keep intentional paragraph breaks)
        cleaned.append(line)
        i += 1

    # Join lines with soft hyphens
    result = []
    i = 0
    while i < len(cleaned):
        line = cleaned[i]

        # Soft hyphen at end: merge with next line
        if RE_SOFT_HYPHEN.search(line) and i + 1 < len(cleaned):
            merged = RE_SOFT_HYPHEN.sub('', line) + cleaned[i + 1].lstrip()
            result.append(merged)
            i += 2
            continue

        result.append(line)
        i += 1

    # Collapse multiple blank lines into max 2
    final = []
    blank_count = 0
    for line in result:
        if line.strip() == '':
            blank_count += 1
            if blank_count <= 2:
                final.append('')
        else:
            blank_count = 0
            final.append(line)

    return '\n'.join(final).strip()


def extract_cross_references(text: str, own_section: str) -> list[str]:
    """Extract §-references from text, excluding the section's own reference."""
    refs = set()
    # Match § X-Y patterns
    for m in re.finditer(r'§\s*(\d+-\d+)', text):
        sec = m.group(1)
        if sec != own_section:
            refs.add(f"pbl-{sec}")
    return sorted(refs)


def section_id_to_filename(section: str) -> str:
    """Convert section number like '1-1' to filename like 'pbl-1-1.md'."""
    return f"pbl-{section}.md"


def section_title_from_heading(heading: str, section: str) -> str:
    """Extract the title part from a section heading line.

    Input:  'Merknader til § 1-1 Lovens formål'
    Output: 'Lovens formål'
    """
    # Remove the "Merknader til § X-Y" prefix
    pattern = rf'^[Mm]erknad(?:er)?\s+(?:til\s+)?§?\s*{re.escape(section)}\s+'
    title = re.sub(pattern, '', heading).strip()
    # Clean up any trailing soft hyphens or line artifacts
    title = title.replace('\xad', '')
    return title


def build_frontmatter(section: str, title: str, body: str, body_chars: int) -> str:
    """Build YAML frontmatter for a per-§ file."""
    file_id = f"ot-prp-32-2007-2008-pbl-{section}"
    law_section = f"pbl-{section}"
    topics = SECTION_TOPICS.get(section, [])
    cross_refs = extract_cross_references(body, section)

    fm_lines = [
        "---",
        f"id: {file_id}",
        "type: forarbeid",
        "subtype: paragrafmerknad",
        "parent_proposition: ot-prp-32-2007-2008-plandelen",
        "law_sections:",
        f"  - {law_section}",
    ]

    if cross_refs:
        fm_lines.append("cross_references:")
        for cr in cross_refs:
            fm_lines.append(f"  - {cr}")

    if topics:
        fm_lines.append("topics:")
        for t in topics:
            fm_lines.append(f"  - {t}")

    fm_lines.append("---")
    return '\n'.join(fm_lines)


def parse_kap6(txt_path: Path) -> dict[str, dict]:
    """Parse kap. 6 of the txt file into sections.

    Returns dict mapping section ID (e.g. '1-1') to:
      {'heading': str, 'title': str, 'lines': list[str]}
    """
    with open(txt_path, 'r', encoding='utf-8') as f:
        all_lines = f.readlines()

    # Only process kap. 6 range
    kap6_lines = all_lines[KAP6_START_LINE - 1:KAP6_END_LINE - 1]

    sections = {}
    current_section = None
    current_heading = ""
    current_lines = []

    for line in kap6_lines:
        line = line.rstrip('\n')
        m = RE_SECTION_HEADING.match(line)
        if m:
            # Save previous section
            if current_section:
                sections[current_section] = {
                    'heading': current_heading,
                    'title': section_title_from_heading(current_heading, current_section),
                    'lines': current_lines,
                }

            current_section = m.group(1)
            current_heading = line
            current_lines = []
        elif current_section:
            current_lines.append(line)

    # Save last section
    if current_section:
        sections[current_section] = {
            'heading': current_heading,
            'title': section_title_from_heading(current_heading, current_section),
            'lines': current_lines,
        }

    return sections


def write_section_files(sections: dict[str, dict], output_dir: Path) -> int:
    """Write per-§ markdown files. Returns count of files written."""
    output_dir.mkdir(parents=True, exist_ok=True)
    count = 0

    for section, data in sorted(sections.items(), key=lambda x: _sort_key(x[0])):
        body = clean_text(data['lines'])
        title = data['title']
        body_chars = len(body)

        frontmatter = build_frontmatter(section, title, body, body_chars)

        # Build markdown content
        if title:
            heading = f"# § {section} — {title}"
        else:
            heading = f"# § {section}"

        content = f"{frontmatter}\n\n{heading}\n\n{body}\n"

        filename = section_id_to_filename(section)
        filepath = output_dir / filename
        filepath.write_text(content, encoding='utf-8')
        count += 1
        print(f"  Wrote {filename} ({body_chars} chars, {len(data['lines'])} lines)")

    return count


def _sort_key(section: str) -> tuple:
    """Sort sections numerically: '1-1' < '1-8' < '2-1' < '11-1'."""
    parts = section.split('-')
    return tuple(int(p) for p in parts if p.isdigit())


def main():
    print(f"Reading {TXT_FILE}...")
    if not TXT_FILE.exists():
        print(f"ERROR: {TXT_FILE} not found")
        return

    sections = parse_kap6(TXT_FILE)
    print(f"Found {len(sections)} section markers in kap. 6")

    # Filter out non-PBL sections (amendments to other laws)
    pbl_sections = {}
    skipped = []
    for sec, data in sections.items():
        # Keep only sections that match PBL pattern (X-Y where X is 1-34)
        parts = sec.split('-')
        if len(parts) >= 2 and parts[0].isdigit():
            chapter = int(parts[0])
            if 1 <= chapter <= 34:
                pbl_sections[sec] = data
            else:
                skipped.append(sec)
        else:
            skipped.append(sec)

    if skipped:
        print(f"Skipped non-PBL sections: {skipped}")

    print(f"\nWriting {len(pbl_sections)} PBL section files to {OUTPUT_DIR}/")
    count = write_section_files(pbl_sections, OUTPUT_DIR)
    print(f"\nDone. {count} files written to {OUTPUT_DIR}/")


if __name__ == '__main__':
    main()
