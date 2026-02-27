#!/usr/bin/env python3
"""
Update stored law texts from official Lovdata sources.

Reads parsed Lovdata sections from lovdata_cache/ and updates the
corresponding markdown files in data/lov/ and data/forskrift/.

IMPORTANT: This script preserves the ### Merknader sections. Only the
official law text (between the ## heading and ### Merknader) is replaced.

Usage:
  # Dry run — show what would change without modifying files:
  python scripts/update_law_texts.py --dry-run

  # Update a specific law:
  python scripts/update_law_texts.py --law pbl

  # Update a specific section:
  python scripts/update_law_texts.py --law pbl --section 1-7

  # Update all:
  python scripts/update_law_texts.py
"""

import json
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CACHE_DIR = BASE_DIR / "lovdata_cache"
DATA_DIR = BASE_DIR / "data"

LAW_CONFIG = {
    "pbl": {
        "data_dir": DATA_DIR / "lov" / "pbl",
        "label": "Plan- og bygningsloven",
    },
    "sak10": {
        "data_dir": DATA_DIR / "forskrift" / "sak10",
        "label": "Byggesaksforskriften (SAK10)",
    },
    "tek17": {
        "data_dir": DATA_DIR / "forskrift" / "tek17",
        "label": "Byggteknisk forskrift (TEK17)",
    },
}


def find_section_in_files(data_dir: Path, section_num: str) -> tuple:
    """
    Find which markdown file contains a given section number.

    Returns (file_path, full_content) or (None, None).
    """
    pattern = re.compile(
        rf"^##\s+§\s*{re.escape(section_num)}\.", re.MULTILINE
    )
    for md_file in sorted(data_dir.glob("kap*.md")):
        content = md_file.read_text(encoding="utf-8")
        if pattern.search(content):
            return md_file, content
    return None, None


def replace_section_text(
    content: str, section_num: str, new_law_text: str
) -> str:
    """
    Replace the law text for a specific section in a markdown file.

    Preserves:
      - The ## heading
      - The ### Merknader section (if any)
      - The --- separator

    Only replaces the text between the heading and Merknader/separator.
    """
    # Find the section heading
    heading_pattern = re.compile(
        rf"(^##\s+§\s*{re.escape(section_num)}\.\s*.+?$)",
        re.MULTILINE,
    )
    heading_match = heading_pattern.search(content)
    if not heading_match:
        return content

    heading_end = heading_match.end()

    # Find the next section heading or end of file
    next_section = re.compile(r"^##\s+§\s*[\d]", re.MULTILINE)
    next_match = next_section.search(content, heading_end + 1)
    section_end = next_match.start() if next_match else len(content)

    # Get the section block (everything between this heading and the next)
    section_block = content[heading_end:section_end]

    # Find Merknader section within this block
    merknader_match = re.search(r"(^###\s+Merknader.+)", section_block, re.MULTILINE | re.DOTALL)
    merknader_text = ""
    if merknader_match:
        merknader_text = merknader_match.group(1)

    # Find trailing separator
    trailing_sep = ""
    if section_block.rstrip().endswith("---"):
        # Merknader or law text might end with ---
        pass

    # Build new section block
    new_block = "\n\n" + new_law_text.strip() + "\n"

    if merknader_text:
        # Remove trailing --- from merknader if present, we'll add it back
        merknader_clean = merknader_text.rstrip()
        if merknader_clean.endswith("---"):
            merknader_clean = merknader_clean[:-3].rstrip()
        new_block += "\n" + merknader_clean + "\n"

    new_block += "\n---\n"

    # If the next section follows, add a blank line
    if next_match:
        new_block += "\n"

    # Reconstruct
    new_content = content[:heading_end] + new_block + content[section_end:]
    return new_content


def format_law_text_as_markdown(paragraphs: list) -> str:
    """
    Convert a list of official law text paragraphs into markdown format.

    Each paragraph (ledd) becomes a separate text block.
    Numbered lists within paragraphs are preserved.
    """
    if not paragraphs:
        return ""

    # Join paragraphs with double newlines
    return "\n\n".join(p.strip() for p in paragraphs if p.strip())


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Oppdater lovtekster fra Lovdata-cache"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Vis endringer uten å skrive til fil",
    )
    parser.add_argument(
        "--law",
        choices=["pbl", "sak10", "tek17"],
        help="Oppdater bare én lov/forskrift",
    )
    parser.add_argument(
        "--section",
        help="Oppdater bare én paragraf (f.eks. 1-7)",
    )
    args = parser.parse_args()

    laws_to_update = [args.law] if args.law else list(LAW_CONFIG.keys())
    total_updated = 0
    total_skipped = 0
    total_missing_file = 0

    for law_id in laws_to_update:
        config = LAW_CONFIG[law_id]
        cache_file = CACHE_DIR / f"{law_id}_sections.json"

        if not cache_file.exists():
            print(f"⚠ Ingen Lovdata-cache for {law_id}. Kjør fetch_lovdata.py først.")
            continue

        with open(cache_file, encoding="utf-8") as f:
            official = json.load(f)

        print(f"\n=== {config['label']} ===")
        print(f"  {len(official['sections'])} paragrafer fra Lovdata")

        for section in official["sections"]:
            num = re.sub(r"^§\s*", "", section["number"]).strip()

            if args.section and num != args.section:
                continue

            # Find the file containing this section
            md_file, content = find_section_in_files(config["data_dir"], num)

            if not md_file:
                total_missing_file += 1
                if args.section:
                    print(f"  § {num}: ikke funnet i noen kapittel-fil")
                continue

            new_text = format_law_text_as_markdown(section["paragraphs"])
            if not new_text:
                continue

            # Try replacing
            new_content = replace_section_text(content, num, new_text)

            if new_content == content:
                total_skipped += 1
                continue

            total_updated += 1
            print(f"  § {num}: oppdatert i {md_file.name}")

            if args.dry_run:
                # Show a preview of the change
                old_lines = content.splitlines()
                new_lines = new_content.splitlines()
                # Find first difference
                for i, (old, new) in enumerate(zip(old_lines, new_lines)):
                    if old != new:
                        print(f"    Linje {i+1}:")
                        print(f"    - {old[:80]}")
                        print(f"    + {new[:80]}")
                        break
            else:
                md_file.write_text(new_content, encoding="utf-8")

    # Summary
    print(f"\n=== Resultat ===")
    print(f"  Oppdatert: {total_updated}")
    print(f"  Uendret: {total_skipped}")
    print(f"  Mangler kapittel-fil: {total_missing_file}")
    if args.dry_run:
        print(f"\n  (Dry-run: ingen filer ble endret)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
