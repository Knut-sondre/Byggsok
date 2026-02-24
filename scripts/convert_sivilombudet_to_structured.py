#!/usr/bin/env python3
"""
Convert Sivilombudet tolkningsuttalelser from raw format to structured markdown.

Input:  tolkningsuttalelser/sivilombudet/_index.yaml + tolkningsuttalelser/sivilombudet/somb_*.md
Output: data/tolkningsuttalelser/sivilombudet/<tema>/<saksnr>.md

Deterministic conversion — no LLM required. Run enrich_tolkningsuttalelser.py
afterwards for LLM-based enrichment of summary/topics/concepts.
"""

import re
from datetime import date
from pathlib import Path

import yaml

from conversion_utils import (
    extract_ombudsmann_conclusion,
    generate_short_title,
    parse_dato,
    parse_pbl_refs_to_law_sections,
    sanitize_filename,
    write_structured_file,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = REPO_ROOT / "tolkningsuttalelser" / "sivilombudet"
OUTPUT_DIR = REPO_ROOT / "data" / "tolkningsuttalelser" / "sivilombudet"
INDEX_PATH = RAW_DIR / "_index.yaml"
TODAY = date.today().isoformat()


def load_index() -> dict:
    """Load _index.yaml and return full index."""
    with open(INDEX_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def parse_inline_metadata(content: str) -> dict:
    """Parse inline metadata from sivilombudet markdown files.

    Extracts:
      **Saksnummer:** 2010/2416
      **Dato:** 23.09.2011
      **Kilde:** Sivilombudet
      **URL:** https://...
      **PBL-referanser:** plan- og bygningsloven § 19-2, ...
    """
    meta = {}

    m = re.search(r'\*\*Saksnummer:\*\*\s*(.+?)$', content, re.MULTILINE)
    if m:
        meta['saksnummer'] = m.group(1).strip()

    m = re.search(r'\*\*Dato:\*\*\s*(.+?)$', content, re.MULTILINE)
    if m:
        meta['dato'] = m.group(1).strip()

    m = re.search(r'\*\*URL:\*\*\s*(.+?)$', content, re.MULTILINE)
    if m:
        meta['url'] = m.group(1).strip()

    m = re.search(r'\*\*PBL-referanser:\*\*\s*(.+?)$', content, re.MULTILINE)
    if m:
        meta['pbl_referanser'] = m.group(1).strip()

    return meta


def extract_title_summary(content: str) -> str:
    """Extract the H1 title which often contains a summary.

    The first line is usually:
      # Title text with brief description of the case
    """
    m = re.match(r'#\s+(.+?)(?:\n|$)', content)
    if m:
        return m.group(1).strip()
    return ''


def get_body_text(content: str) -> str:
    """Extract body text after the --- separator."""
    parts = content.split('\n---\n', 1)
    if len(parts) == 2:
        return parts[1].strip()
    # Fallback: skip metadata block
    lines = content.split('\n')
    body_start = 0
    for i, line in enumerate(lines):
        if line.strip() == '---':
            body_start = i + 1
            break
    return '\n'.join(lines[body_start:]).strip()


def get_themes_for_file(file_info: dict) -> list[str]:
    """Extract theme(s) as a list from file info."""
    if 'themes' in file_info:
        return file_info['themes']
    elif 'theme' in file_info:
        return [file_info['theme']]
    return []


def convert_file(file_id: str, file_info: dict) -> bool:
    """Convert a single sivilombudet file to structured format.

    Returns True if successful.
    """
    md_path = RAW_DIR / f"{file_id}.md"
    if not md_path.exists():
        print(f"  WARN: {md_path} not found, skipping")
        return False

    content = md_path.read_text(encoding="utf-8")

    # Get metadata from _index.yaml
    title = file_info.get("title", "")
    reference = file_info.get("reference", "")
    source_url = file_info.get("source", "")
    themes = get_themes_for_file(file_info)

    # Parse inline metadata from the markdown file
    inline_meta = parse_inline_metadata(content)

    # Use inline metadata as fallback/override
    if not reference and 'saksnummer' in inline_meta:
        reference = inline_meta['saksnummer']
    if not source_url and 'url' in inline_meta:
        source_url = inline_meta['url']

    # Date
    dato_str = inline_meta.get('dato', '')
    iso_date = parse_dato(dato_str) if dato_str else ''
    if not iso_date and reference:
        # Try to extract year from saksnummer like "2010/2416"
        m = re.match(r'(\d{4})/', reference)
        if m:
            iso_date = f"{m.group(1)}-01-01"

    # Law sections from PBL references
    pbl_refs = inline_meta.get('pbl_referanser', '')
    law_sections = parse_pbl_refs_to_law_sections(pbl_refs) if pbl_refs else []

    # Build ID from file_id (somb_2010_2416 → somb-2010-2416)
    doc_id = file_id.replace('_', '-')

    # Title summary (the H1 often contains the case summary)
    title_summary = extract_title_summary(content)
    # Use title_summary as summary if it's longer than the _index title
    summary = title_summary if len(title_summary) > len(title) else title

    # Get body text
    body = get_body_text(content)

    # Try to extract the ombudsman's concluding statement
    conclusion_text = extract_ombudsmann_conclusion(body)

    # Build the output body — prefer the ombudsman's conclusion
    if conclusion_text:
        output_body = f"# {title}\n\n"
        output_body += f"> **Kilde:** [{reference} — Sivilombudet]({source_url})\n\n"
        output_body += "## Ombudsmannens vurdering\n\n"
        output_body += conclusion_text
    else:
        # No conclusion marker found — include full body
        output_body = f"# {title}\n\n"
        output_body += f"> **Kilde:** [{reference} — Sivilombudet]({source_url})\n\n"
        output_body += body

    # Determine output filename from saksnummer
    if reference:
        filename = sanitize_filename(reference) + ".md"
    else:
        filename = f"{file_id}.md"

    # Primary theme for folder
    primary_theme = themes[0] if themes else "saksbehandling"

    # Build frontmatter
    frontmatter = {
        "id": doc_id,
        "type": "tolkningsuttalelse",
        "title": title,
        "short_title": generate_short_title(title),
        "summary": summary,
        "question_summary": "",
        "conclusion_summary": "",
        "topics": themes,
        "concepts": [],
        "source_url": source_url,
        "source_name": "Sivilombudet",
        "date": iso_date,
        "last_verified": TODAY,
        "status": "gjeldende",
        "issuer": "Sivilombudet",
        "case_reference": reference,
        "law_sections": law_sections,
        "related": [],
    }

    # Write
    output_path = OUTPUT_DIR / primary_theme / filename
    write_structured_file(frontmatter, output_body, output_path)
    return True


def main():
    index = load_index()
    files_def = index.get("files", {})

    print(f"Converting {len(files_def)} sivilombudet tolkningsuttalelser...")
    print(f"Output: {OUTPUT_DIR}\n")

    converted = 0
    errors = 0
    theme_counts: dict[str, int] = {}
    no_conclusion_marker = 0

    for file_id, file_info in files_def.items():
        try:
            if convert_file(file_id, file_info):
                converted += 1
                themes = get_themes_for_file(file_info)
                primary = themes[0] if themes else "saksbehandling"
                theme_counts[primary] = theme_counts.get(primary, 0) + 1
        except Exception as e:
            print(f"  ERROR: {file_id}: {e}")
            errors += 1

    print(f"\nDone: {converted} converted, {errors} errors")
    print(f"\nBy theme:")
    for theme in sorted(theme_counts):
        print(f"  {theme}: {theme_counts[theme]}")


if __name__ == "__main__":
    main()
