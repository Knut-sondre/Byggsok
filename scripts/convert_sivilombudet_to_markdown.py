#!/usr/bin/env python3
"""
Convert Sivilombudet PBL statements from JSON to structured Markdown.

Reads from:
- /data/sivilombudet/pbl-uttalelser-fulltekst.json (full statements)
- /data/sivilombudet/pbl-uttalelser-index.json (metadata)

Writes to:
- /data/tolkningsuttalelser/sivilombudet/<kategori>/*.md

Each file includes:
- YAML frontmatter with metadata
- Full statement text
"""

import json
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import unicodedata

def slugify(text: str) -> str:
    """Create URL-friendly slug from text."""
    if not text:
        return "unknown"
    # Normalize unicode
    text = unicodedata.normalize('NFKD', text)
    text = text.encode('ascii', 'ignore').decode('ascii')
    # Replace non-alphanumeric with hyphens
    text = re.sub(r'[^\w\s-]', '', text).strip()
    text = re.sub(r'[-\s]+', '-', text)
    return text.lower()[:50]

def categorize_statement(pbl_refs: List[str], tags: List[str] = None) -> str:
    """
    Categorize statement based on PBL references.
    Returns folder name for organization.
    """
    refs_str = ' '.join(pbl_refs).lower()

    if any(ref in refs_str for ref in ['§ 1-8', '§ 1-4', 'strandsone']):
        return 'strandsone'
    elif any(ref in refs_str for ref in ['§ 19-2', '§ 19-3', 'dispensasjon']):
        return 'dispensasjon'
    elif any(ref in refs_str for ref in ['§ 32-1', '§ 32', 'ulovlighet']):
        return 'ulovlighetsfølging'
    elif any(ref in refs_str for ref in ['§ 21-', 'byggesøknad', 'tillatelse']):
        return 'byggesak'
    elif any(ref in refs_str for ref in ['§ 20-', 'søknad']):
        return 'byggesak'
    elif any(ref in refs_str for ref in ['§ 26-', 'rivning']):
        return 'rivning'
    elif any(ref in refs_str for ref in ['§ 30-', 'klage']):
        return 'klage'
    else:
        return 'øvrig'

def extract_summary(text: str, max_length: int = 300) -> str:
    """Extract first meaningful paragraph as summary."""
    # Remove common headers
    text = re.sub(r'^(Oppsummering|Sammendrag|Summary)\s*\n+', '', text, flags=re.IGNORECASE)
    # Get first paragraph
    paragraphs = text.split('\n\n')
    for para in paragraphs:
        para = para.strip()
        if para and len(para) > 50:
            if len(para) > max_length:
                return para[:max_length].rsplit(' ', 1)[0] + '...'
            return para
    return ''

def extract_key_points(text: str, max_points: int = 5) -> List[str]:
    """Extract key points from statement text."""
    points = []

    # Look for numbered lists
    for match in re.finditer(r'^\d+\.\s+(.+?)(?=\n\d+\.|$)', text, re.MULTILINE):
        point = match.group(1).strip()
        if point and len(point) > 10:
            points.append(point)
            if len(points) >= max_points:
                break

    # If not enough, look for bullet points
    if len(points) < max_points:
        for match in re.finditer(r'^[-•]\s+(.+?)$', text, re.MULTILINE):
            point = match.group(1).strip()
            if point and len(point) > 10 and point not in points:
                points.append(point)
                if len(points) >= max_points:
                    break

    return points[:max_points]

def create_markdown_file(statement: Dict, output_path: Path) -> None:
    """
    Create a markdown file with YAML frontmatter from statement data.
    """
    # Extract data
    dato = statement.get('dato', '')
    saksnummer = statement.get('saksnummer', '')
    url = statement.get('url', '')
    tittel = statement.get('tittel', '')
    pbl_refs = statement.get('pbl_referanser', [])
    andre_refs = statement.get('andre_lovreferanser', [])
    uttalelse_text = statement.get('uttalelse', '')

    # Create ID
    year = dato.split('.')[-1] if dato else datetime.now().year
    statement_id = f"somb-{year}-{slugify(tittel)}"

    # Extract metadata
    summary = extract_summary(uttalelse_text)
    key_points = extract_key_points(uttalelse_text)

    # Prepare YAML frontmatter
    title_escaped = tittel.replace('"', '\\"')
    yaml_front = f"""---
id: {statement_id}
type: tolkningsuttalelse
issuer: Sivilombudet
source: sivilombudet
date: "{dato}"
saksnummer: "{saksnummer}"
title: "{title_escaped}"
url: {url}
summary: >
  {summary}
topics:
"""

    # Add topics from PBL references
    for ref in pbl_refs[:5]:
        ref_clean = ref.lower().replace('plan- og bygningsloven ', '').replace('§ ', '').strip()
        yaml_front += f'  - "{ref_clean}"\n'

    yaml_front += "pbl_references:\n"
    for ref in pbl_refs:
        yaml_front += f'  - "{ref}"\n'

    if andre_refs:
        yaml_front += "other_references:\n"
        for ref in andre_refs[:10]:
            yaml_front += f'  - "{ref}"\n'

    yaml_front += f'status: gjeldende\nlast_verified: "{datetime.now().strftime("%Y-%m-%d")}"\n---\n\n'

    # Add content
    content = yaml_front
    content += f"# {tittel}\n\n"
    content += f"> **Kilde:** [Sivilombudet]({url})\n"
    content += f"> **Saksnummer:** {saksnummer}\n"
    content += f"> **Dato:** {dato}\n\n"

    if key_points:
        content += "## Hovedpunkter\n\n"
        for i, point in enumerate(key_points, 1):
            content += f"{i}. {point}\n"
        content += "\n"

    content += "## Fullstendig tekst\n\n"
    content += uttalelse_text

    # Write file
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(content)

def main():
    """Main conversion process."""
    # Paths
    repo_root = Path('/home/user/Byggsok')
    input_file = repo_root / 'sivilombudet' / 'pbl-uttalelser-fulltekst.json'
    output_dir = repo_root / 'data' / 'tolkningsuttalelser' / 'sivilombudet'

    print(f"Reading from: {input_file}")

    # Load statements
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    statements = data.get('uttalelser', [])
    total = len(statements)

    print(f"Found {total} statements to convert")
    print(f"Output directory: {output_dir}\n")

    # Statistics
    stats = {}
    processed = 0
    errors = 0

    # Process each statement
    for i, stmt in enumerate(statements, 1):
        try:
            # Determine category and filename
            category = categorize_statement(stmt.get('pbl_referanser', []))

            if category not in stats:
                stats[category] = 0
            stats[category] += 1

            # Create filename from date and slug
            dato = stmt.get('dato', '')
            year = dato.split('.')[-1] if dato else '0000'
            tittel = stmt.get('tittel', 'unknown')
            filename = f"{year}-{slugify(tittel)}.md"

            output_path = output_dir / category / filename

            # Create markdown file
            create_markdown_file(stmt, output_path)
            processed += 1

            if i % 50 == 0:
                print(f"Processed {i}/{total}...")

        except Exception as e:
            print(f"Error processing statement {i}: {e}")
            errors += 1

    # Summary
    print(f"\n{'='*60}")
    print(f"Conversion complete!")
    print(f"{'='*60}")
    print(f"Total processed: {processed}/{total}")
    print(f"Errors: {errors}")
    print(f"\nStatistics by category:")
    for cat in sorted(stats.keys()):
        print(f"  {cat}: {stats[cat]}")

if __name__ == '__main__':
    main()
