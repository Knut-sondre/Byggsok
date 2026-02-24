#!/usr/bin/env python3
"""
Convert SAK10 tolkningsuttalelser from raw format to structured markdown.

Input:  tolkningsuttalelser/SAK10/_index.yaml + tolkningsuttalelser/SAK10/id*.md
Output: data/tolkningsuttalelser/sak10/<tema>/<referanse>.md

Deterministic conversion — no LLM required. Run enrich_tolkningsuttalelser.py
afterwards for LLM-based enrichment of summary/topics/concepts.
"""

from datetime import date
from pathlib import Path

import yaml

from conversion_utils import (
    clean_text,
    extract_conclusion_summary,
    extract_question_summary,
    extract_sak10_sections,
    extract_summary,
    extract_year_from_reference,
    generate_short_title,
    sanitize_filename,
    write_structured_file,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = REPO_ROOT / "tolkningsuttalelser" / "SAK10"
OUTPUT_DIR = REPO_ROOT / "data" / "tolkningsuttalelser" / "sak10"
INDEX_PATH = RAW_DIR / "_index.yaml"
TODAY = date.today().isoformat()


def load_index() -> dict:
    """Load _index.yaml and return (themes, files) dicts."""
    with open(INDEX_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def parse_raw_md(md_path: Path) -> tuple[str, str]:
    """Parse a raw SAK10 markdown file.

    Returns (header_block, body_text) where body_text is cleaned.
    """
    content = md_path.read_text(encoding="utf-8")

    # Split on --- separator
    parts = content.split('---\n', 1)
    if len(parts) == 2:
        raw_body = parts[1]
    else:
        # No separator — skip first lines (title, kilde, referanse)
        lines = content.split('\n')
        raw_body = '\n'.join(lines[4:])

    body = clean_text(raw_body)

    # Also strip common header noise from the body
    # Remove "Mottaker:" blocks and "Vår referanse:" blocks
    lines = body.split('\n')
    cleaned_lines = []
    skip_next_empty = False
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith('Mottaker:') or line.startswith('Vår referanse:') or line.startswith('Deres referanse:'):
            # Skip this line and the next non-empty line (the actual value)
            i += 1
            while i < len(lines) and lines[i].strip():
                i += 1
            continue
        cleaned_lines.append(lines[i])
        i += 1

    body = '\n'.join(cleaned_lines).strip()
    # Collapse runs of blank lines
    import re
    body = re.sub(r'\n{3,}', '\n\n', body)

    return content, body


def get_themes_for_file(file_info: dict) -> list[str]:
    """Extract theme(s) as a list from file info."""
    if 'themes' in file_info:
        return file_info['themes']
    elif 'theme' in file_info:
        return [file_info['theme']]
    return []


def convert_file(file_id: str, file_info: dict) -> bool:
    """Convert a single SAK10 file to structured format.

    Returns True if successful.
    """
    md_path = RAW_DIR / f"{file_id}.md"
    if not md_path.exists():
        print(f"  WARN: {md_path} not found, skipping")
        return False

    title = file_info.get("title", "")
    reference = file_info.get("reference", "")
    source_url = file_info.get("source", "")
    themes = get_themes_for_file(file_info)

    # Parse raw file
    _, body = parse_raw_md(md_path)

    # Extract year from reference
    year = extract_year_from_reference(reference)
    date_str = f"{year}-01-01" if year else ""

    # Extract law sections from title
    law_sections = extract_sak10_sections(title)

    # Build ID
    doc_id = f"sak10-{file_id}"

    # Determine output filename
    if reference:
        filename = sanitize_filename(reference) + ".md"
    else:
        filename = f"{file_id}.md"

    # Determine output directory (primary theme)
    primary_theme = themes[0] if themes else "oevrig"

    # Build frontmatter
    frontmatter = {
        "id": doc_id,
        "type": "tolkningsuttalelse",
        "title": title,
        "short_title": generate_short_title(title),
        "summary": extract_summary(body),
        "question_summary": extract_question_summary(body),
        "conclusion_summary": extract_conclusion_summary(body),
        "topics": themes,
        "concepts": [],
        "source_url": source_url,
        "source_name": "KDD",
        "date": date_str,
        "last_verified": TODAY,
        "status": "gjeldende",
        "issuer": "KDD",
        "case_reference": reference,
        "law_sections": law_sections,
        "related": [],
    }

    # Build body for output file
    output_body = f"# {title}\n\n"
    output_body += f"> **Merk**: Denne filen er en strukturert gjengivelse basert på offentlig\n"
    output_body += f"> tilgjengelig tolkningsuttalelse fra KDD. Fullstendig tekst finnes på\n"
    output_body += f"> [regjeringen.no]({source_url}).\n\n"
    output_body += "## Vurdering\n\n"
    output_body += body

    # Write
    output_path = OUTPUT_DIR / primary_theme / filename
    write_structured_file(frontmatter, output_body, output_path)
    return True


def main():
    index = load_index()
    files_def = index.get("files", {})

    print(f"Converting {len(files_def)} SAK10 tolkningsuttalelser...")
    print(f"Output: {OUTPUT_DIR}\n")

    converted = 0
    errors = 0
    theme_counts: dict[str, int] = {}

    for file_id, file_info in files_def.items():
        try:
            if convert_file(file_id, file_info):
                converted += 1
                themes = get_themes_for_file(file_info)
                primary = themes[0] if themes else "oevrig"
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
