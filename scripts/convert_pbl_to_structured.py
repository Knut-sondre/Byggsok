#!/usr/bin/env python3
"""
Convert tolkningsuttalelser from PBL format to structured KDD format.
Phase 1: Create YAML frontmatter + move files to category folders.
Phase 2 (later): Batch-generate summaries with Claude.
"""

import os
import re
import sys
import yaml
from pathlib import Path
from datetime import datetime
from collections import defaultdict
import shutil

PBL_DIR = "/home/user/Byggsok/tolkningsuttalelser/pbl"
KDD_OUTPUT_BASE = "/home/user/Byggsok/data/tolkningsuttalelser/kdd"
GENERATE_INDEX_PATH = "/home/user/Byggsok/scripts/generate_index.py"


def extract_theme_map():
    """Extract THEME_MAP dictionary from generate_index.py"""
    with open(GENERATE_INDEX_PATH, 'r', encoding='utf-8') as f:
        content = f.read()

    theme_map = {}
    lines = content.split('\n')
    in_theme_map = False

    for line in lines:
        if 'THEME_MAP = {' in line:
            in_theme_map = True
            continue
        if in_theme_map:
            if line.strip() == '}':
                break
            match = re.match(r'\s*"([^"]+)":\s*"([^"]+)"', line)
            if match:
                key, value = match.groups()
                theme_map[key] = value

    return theme_map


def extract_metadata(filepath):
    """Extract title, source URL, and reference from PBL file."""
    title = ""
    source_url = ""
    reference = ""

    with open(filepath, "r", encoding="utf-8") as f:
        lines = f.readlines()

    for line in lines[:20]:
        line_stripped = line.strip()
        if line_stripped.startswith("# ") and not title:
            title = line_stripped[2:].strip()
        elif line_stripped.startswith("**Kilde:**"):
            source_url = line_stripped.replace("**Kilde:**", "").strip()
        elif line_stripped.startswith("**Referanse:**"):
            reference = line_stripped.replace("**Referanse:**", "").strip()

    return title, source_url, reference


def get_body_text(filepath):
    """Extract body text (everything after the metadata header)."""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Skip header (first ~10 lines with title, source, reference)
    lines = content.split('\n')
    body_start = 0
    for i, line in enumerate(lines):
        if line.strip().startswith("Vi viser til") or i > 15:
            body_start = i
            break

    return '\n'.join(lines[body_start:]).strip()


def generate_frontmatter(filepath, filename_key, theme_map):
    """Generate YAML frontmatter for a PBL file."""
    title, source_url, reference = extract_metadata(filepath)

    # Extract year from reference (e.g., "10/2102-3" -> "2010")
    year_match = re.match(r'(\d{2})/(\d+-\d+)', reference)
    if year_match:
        year_str = year_match.group(1)
        year = f"20{year_str}" if int(year_str) < 50 else f"19{year_str}"
    else:
        year = "2010"  # fallback

    # Get theme
    theme = theme_map.get(filename_key, "øvrig")

    # Create short title
    short_title = re.sub(r'^§\s*\d+-\d+\s*[-–]\s*', '', title)[:80]

    # Create ID
    file_id = f"kdd-{year}-{reference.replace('/', '-')}"

    frontmatter = {
        'id': file_id,
        'type': 'tolkningsuttalelse',
        'title': title,
        'short_title': short_title,
        'summary': '',  # To be filled by batch process
        'topics': [theme],
        'source_url': source_url,
        'source_name': 'KDD',
        'date': year,
        'last_verified': datetime.now().strftime('%Y-%m-%d'),
        'status': 'gjeldende',
        'issuer': 'KDD',
        'case_reference': reference,
        'question_summary': '',  # To be filled by batch process
        'conclusion_summary': '',  # To be filled by batch process
        'law_sections': [],
        'related': []
    }

    return frontmatter


def convert_file(src_filepath, dst_dir, filename_key, theme_map):
    """Convert a single PBL file to structured KDD format."""
    try:
        # Generate frontmatter
        frontmatter = generate_frontmatter(src_filepath, filename_key, theme_map)

        # Create output directory if needed
        os.makedirs(dst_dir, exist_ok=True)

        # Generate output filename
        _, source_url, reference = extract_metadata(src_filepath)
        year_match = re.match(r'(\d{2})/(\d+-\d+)', reference)
        if year_match:
            year_str = year_match.group(1)
            year = f"20{year_str}" if int(year_str) < 50 else f"19{year_str}"
        else:
            year = "2010"

        output_filename = f"{year}-{reference.replace('/', '-')}.md"
        output_path = os.path.join(dst_dir, output_filename)

        # Read body text
        with open(src_filepath, "r", encoding="utf-8") as f:
            content = f.read()

        # Extract body (everything after metadata header)
        lines = content.split('\n')
        body_start = 0
        for i, line in enumerate(lines):
            if line.strip().startswith("Vi viser til") or i > 15:
                body_start = i
                break

        body = '\n'.join(lines[body_start:]).strip()

        # Build output file
        with open(output_path, 'w', encoding='utf-8') as f:
            # Write frontmatter
            f.write('---\n')
            f.write(yaml.dump(frontmatter, allow_unicode=True, default_flow_style=False, sort_keys=False))
            f.write('---\n\n')

            # Write body
            f.write(body)
            f.write('\n')

        return True, output_path
    except Exception as e:
        return False, str(e)


def main():
    print("=" * 70)
    print("PBL → KDD Converter (Phase 1: Structuring)")
    print("=" * 70)

    # Load theme map
    print("\n1. Loading theme map from generate_index.py...")
    try:
        theme_map = extract_theme_map()
        print(f"   ✓ Loaded {len(theme_map)} theme mappings")
    except Exception as e:
        print(f"   ✗ Failed to load theme map: {e}")
        sys.exit(1)

    # List PBL files
    print("\n2. Scanning PBL directory...")
    pbl_files = sorted([f for f in os.listdir(PBL_DIR) if f.endswith('.md')])
    print(f"   ✓ Found {len(pbl_files)} PBL files")

    # Convert files
    print("\n3. Converting files...")
    stats = defaultdict(int)
    errors = []

    for idx, filename in enumerate(pbl_files, 1):
        filename_key = filename.replace('.md', '')
        src_path = os.path.join(PBL_DIR, filename)

        # Get theme and output directory
        theme = theme_map.get(filename_key, "øvrig")
        output_dir = os.path.join(KDD_OUTPUT_BASE, theme)

        # Convert file
        success, result = convert_file(src_path, output_dir, filename_key, theme_map)

        if success:
            stats[theme] += 1
            if idx % 50 == 0 or idx == len(pbl_files):
                print(f"   [{idx}/{len(pbl_files)}] {filename} → {theme}/")
        else:
            errors.append((filename, result))
            print(f"   ✗ {filename}: {result}")

    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"\nSuccessfully converted: {sum(stats.values())}/{len(pbl_files)}")
    print("\nFiles per category:")
    for theme in sorted(stats.keys()):
        print(f"  {theme:.<40} {stats[theme]:>4}")

    if errors:
        print(f"\nErrors: {len(errors)}")
        for filename, error in errors[:10]:
            print(f"  - {filename}: {error}")

    print("\nNext step: Run batch-summary generation to fill in summary, question_summary, conclusion_summary")
    print("=" * 70)


if __name__ == "__main__":
    main()
