#!/usr/bin/env python3
"""
Convert raw KDD statements from tolkningsuttalelser/pbl to structured markdown.

Input:  /tolkningsuttalelser/pbl/*.md (301 raw files)
Output: /data/tolkningsuttalelser/kdd/<kategori>/*.md (structured with YAML frontmatter)

Each file will include:
- YAML frontmatter with metadata
- Full statement text properly formatted
"""

import re
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Tuple, Optional

def parse_kdd_file(file_path: Path) -> Optional[Dict]:
    """
    Parse a raw KDD file and extract metadata.
    Returns dict with: title, reference, source_url, text, law_sections
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Extract title (first line, remove #)
        title_match = re.match(r'#\s+(.+?)(?:\n|$)', content)
        if not title_match:
            return None
        title = title_match.group(1).strip()

        # Extract source URL
        url_match = re.search(r'\*\*Kilde:\*\*\s+(\S+)', content)
        source_url = url_match.group(1) if url_match else ""

        # Extract reference (format: MM/SSSS-VV or similar)
        ref_match = re.search(r'\*\*Referanse:\*\*\s+(\S+)', content)
        reference = ref_match.group(1) if ref_match else file_path.stem

        # Extract law section from title (e.g., "§ 31-2")
        law_section_match = re.search(r'§\s*([\d\-]+)', title)
        law_sections = [law_section_match.group(0)] if law_section_match else []

        # Extract year from reference (MM/SSSS = 2 digit year, next 2 digit number)
        year_match = re.match(r'(\d{2})', reference)
        year = f"20{year_match.group(1)}" if year_match else datetime.now().year

        # Get main text (after first divider ---)
        text_parts = content.split('---\n')
        if len(text_parts) > 2:
            main_text = text_parts[2].strip()
        else:
            main_text = content.split('\n\n', 3)[-1].strip() if '\n\n' in content else ""

        return {
            'title': title,
            'reference': reference,
            'source_url': source_url,
            'text': main_text,
            'law_sections': law_sections,
            'year': year,
            'file_path': file_path
        }
    except Exception as e:
        print(f"Error parsing {file_path}: {e}")
        return None

def categorize_by_law_section(law_sections: list) -> str:
    """
    Categorize statement based on PBL law sections.
    Returns folder name for organization.
    """
    if not law_sections:
        return 'øvrig'

    section_str = ' '.join(law_sections).lower()

    # Strandsone
    if any(s in section_str for s in ['§ 1-8', '§ 1-4']):
        return 'strandsone'

    # Dispensasjon
    elif any(s in section_str for s in ['§ 19-2', '§ 19-3', '§ 19']):
        return 'dispensasjon'

    # Ulovlighet
    elif any(s in section_str for s in ['§ 32-', '§ 1-4']):
        if '32-' in section_str:
            return 'ulovlighetsfølging'

    # Byggesak/søknad
    elif any(s in section_str for s in ['§ 20-', '§ 21-']):
        return 'byggesak'

    # Rivning
    elif '§ 26-' in section_str:
        return 'rivning'

    # Klage
    elif '§ 30-' in section_str:
        return 'klage'

    # Eksisterende byggverk
    elif '§ 31-' in section_str:
        return 'eksisterende-byggverk'

    # Tilsyn
    elif any(s in section_str for s in ['tilsyn', 'kontroll']):
        return 'tilsyn'

    return 'øvrig'

def extract_summary(text: str, max_length: int = 250) -> str:
    """Extract first meaningful paragraph as summary."""
    # Split into paragraphs
    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]

    for para in paragraphs:
        # Skip very short or common headers
        if len(para) > 50 and not any(skip in para for skip in ['Mottaker:', 'Vi viser til', 'Aktiver Javascript']):
            if len(para) > max_length:
                return para[:max_length].rsplit(' ', 1)[0] + '...'
            return para
    return ''

def create_structured_file(parsed_data: Dict, output_path: Path) -> None:
    """Create a structured markdown file with YAML frontmatter."""
    title = parsed_data['title']
    reference = parsed_data['reference']
    source_url = parsed_data['source_url']
    text = parsed_data['text']
    law_sections = parsed_data['law_sections']
    year = parsed_data['year']

    # Create ID
    reference_clean = reference.replace('/', '-').lower()
    statement_id = f"kdd-{year}-{reference_clean}"

    # Extract summary
    summary = extract_summary(text)

    # Escape quotes in title
    title_escaped = title.replace('"', '\\"')

    # Prepare YAML frontmatter
    yaml_content = f"""---
id: {statement_id}
type: tolkningsuttalelse
issuer: KDD
date: "{year}-01-01"
reference: "{reference}"
title: "{title_escaped}"
url: "{source_url}"
summary: >
  {summary}
topics:
"""

    # Add topics from law sections
    for section in law_sections[:3]:
        topic = section.replace('§ ', '').strip()
        yaml_content += f'  - "{topic}"\n'

    date_verified = datetime.now().strftime('%Y-%m-%d')
    yaml_content += f"""status: gjeldende
last_verified: "{date_verified}"
---

{title}

> **Kilde:** [{source_url}]({source_url})
> **Referanse:** {reference}

{text}
"""

    # Write file
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(yaml_content)

def main():
    """Main conversion process."""
    repo_root = Path('/home/user/Byggsok')
    input_dir = repo_root / 'tolkningsuttalelser' / 'pbl'
    output_base = repo_root / 'data' / 'tolkningsuttalelser' / 'kdd'

    print(f"Reading from: {input_dir}")
    print(f"Output base: {output_base}\n")

    # Collect all files
    input_files = sorted(input_dir.glob('*.md'))
    total = len(input_files)

    print(f"Found {total} raw KDD files to convert\n")

    # Statistics
    stats = {}
    processed = 0
    errors = 0
    skipped = 0

    # Process each file
    for i, file_path in enumerate(input_files, 1):
        try:
            # Parse file
            parsed = parse_kdd_file(file_path)
            if not parsed:
                skipped += 1
                continue

            # Categorize
            category = categorize_by_law_section(parsed['law_sections'])
            if category not in stats:
                stats[category] = 0
            stats[category] += 1

            # Create filename
            year = parsed['year']
            reference = parsed['reference'].replace('/', '-').lower()
            filename = f"{year}-{reference}.md"

            output_path = output_base / category / filename

            # Create structured file
            create_structured_file(parsed, output_path)
            processed += 1

            if i % 50 == 0:
                print(f"Processed {i}/{total}...")

        except Exception as e:
            print(f"Error processing {file_path}: {e}")
            errors += 1

    # Summary
    print(f"\n{'='*60}")
    print(f"Conversion complete!")
    print(f"{'='*60}")
    print(f"Total processed: {processed}/{total}")
    print(f"Skipped: {skipped}")
    print(f"Errors: {errors}")
    print(f"\nStatistics by category:")
    for cat in sorted(stats.keys()):
        print(f"  {cat}: {stats[cat]}")
    print(f"\nFiles organized in: {output_base}")

if __name__ == '__main__':
    main()
