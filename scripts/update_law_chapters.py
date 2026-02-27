#!/usr/bin/env python3
"""
Update chapter markdown files with authoritative Lovdata law texts.

Reads section data from data/lovdata_cache/{law_id}_sections.json,
then updates the corresponding chapter .md files:
  - PBL:   data/lov/pbl/kap*.md
  - SAK10: data/forskrift/sak10/kap*.md
  - TEK17: data/forskrift/tek17/kap*.md

For each section:
  1. Replaces the law text body with the Lovdata version
  2. Preserves existing ### Merknader blocks unchanged
  3. Preserves YAML frontmatter (updates last_verified to today)
  4. Adds new sections that exist in Lovdata but are missing from chapters
  5. Marks repealed (opphevet) sections with *Opphevet*
"""

import json
import re
import sys
from datetime import date
from pathlib import Path

import yaml

BASE_DIR = Path(__file__).resolve().parent.parent
LOVDATA_CACHE = BASE_DIR / "data" / "lovdata_cache"
TODAY = date.today().isoformat()

# Law configurations: law_id → chapter directory
LAW_CONFIGS = {
    "pbl": {
        "chapter_dir": BASE_DIR / "data" / "lov" / "pbl",
        "section_prefix": "§",
        "label": "Plan- og bygningsloven",
    },
    "sak10": {
        "chapter_dir": BASE_DIR / "data" / "forskrift" / "sak10",
        "section_prefix": "§",
        "label": "Byggesaksforskriften (SAK10)",
    },
    "tek17": {
        "chapter_dir": BASE_DIR / "data" / "forskrift" / "tek17",
        "section_prefix": "§",
        "label": "Byggteknisk forskrift (TEK17)",
    },
}

# Regex to match section headings: ## § X-Y. Title  or  ### § X-Y. Title
RE_SECTION_HEADING = re.compile(
    r"^(#{2,3})\s+§\s+(\d{1,2}-\d{1,2}[A-Za-z]?)\.\s*(.*)"
)

# Regex to match merknader heading
RE_MERKNADER = re.compile(r"^###\s+Merknader\s*$")

# Regex to match section separator
RE_SEPARATOR = re.compile(r"^---\s*$")

# Regex to match chapter sub-headings (## Kapittel N. ...)
RE_CHAPTER_SUBHEADING = re.compile(r"^##\s+Kapittel\s+\d+")


def load_lovdata_sections(law_id: str) -> dict[str, dict]:
    """Load Lovdata sections JSON and return dict keyed by section number."""
    path = LOVDATA_CACHE / f"{law_id}_sections.json"
    if not path.exists():
        print(f"  ERROR: {path} not found", file=sys.stderr)
        return {}
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    sections = {}
    for s in data["sections"]:
        sections[s["number"]] = s
    print(f"  Loaded {len(sections)} sections from {path.name}")
    return sections


def parse_frontmatter(content: str) -> tuple[str, str]:
    """Split a markdown file into frontmatter (with delimiters) and body.

    Returns (frontmatter_block, body). frontmatter_block includes the --- delimiters.
    """
    if not content.startswith("---"):
        return "", content

    # Find the closing ---
    end = content.find("\n---", 3)
    if end == -1:
        return "", content

    # Include the closing --- and newline
    fm_end = end + 4  # len("\n---")
    frontmatter = content[:fm_end]
    body = content[fm_end:]
    return frontmatter, body


def update_frontmatter_date(frontmatter: str) -> str:
    """Update last_verified in frontmatter to today's date."""
    # Match last_verified: "YYYY-MM-DD" or last_verified: 'YYYY-MM-DD'
    updated = re.sub(
        r'(last_verified:\s*")[^"]*(")',
        rf"\g<1>{TODAY}\g<2>",
        frontmatter,
    )
    return updated


def parse_sections_from_body(body: str) -> list[dict]:
    """Parse existing sections from the markdown body.

    Returns a list of dicts with:
      - number: section number (e.g. "1-1")
      - heading_line: the full ## § X-Y. Title line
      - heading_level: 2 or 3
      - law_text: the law text content
      - merknader: the ### Merknader block (empty string if none)
      - trailing_separator: True if section ends with ---
    Also returns non-section blocks (chapter headings, intro text) preserved as-is.
    """
    lines = body.split("\n")
    sections = []
    current = None
    in_merknader = False
    preamble_lines = []  # Lines before first section

    i = 0
    while i < len(lines):
        line = lines[i]

        # Check for chapter sub-heading (## Kapittel N. ...) — must check
        # before section heading to avoid misparse, and before preamble
        # accumulation so chapter headings before any section are captured.
        if RE_CHAPTER_SUBHEADING.match(line):
            # Save current section first
            if current:
                _finalize_section(current)
                sections.append(current)
                current = None
                in_merknader = False
            # Preserve as a block
            sections.append({
                "type": "chapter_heading",
                "line": line,
            })
            i += 1
            continue

        # Check for section heading
        m = RE_SECTION_HEADING.match(line)
        if m:
            # Save previous section
            if current:
                _finalize_section(current)
                sections.append(current)

            heading_level = len(m.group(1))
            current = {
                "number": m.group(2),
                "heading_line": line,
                "heading_level": heading_level,
                "title": m.group(3).strip(),
                "law_text_lines": [],
                "merknader_lines": [],
                "trailing_separator": False,
                "type": "section",
            }
            in_merknader = False
            i += 1
            continue

        # If no current section, accumulate preamble
        if current is None:
            preamble_lines.append(line)
            i += 1
            continue

        # Check for Merknader heading
        if RE_MERKNADER.match(line):
            in_merknader = True
            current["merknader_lines"].append(line)
            i += 1
            continue

        # Check for separator
        if RE_SEPARATOR.match(line):
            current["trailing_separator"] = True
            # Don't add separator to content — we'll regenerate it
            i += 1
            continue

        # Add to current section
        if in_merknader:
            current["merknader_lines"].append(line)
        else:
            current["law_text_lines"].append(line)

        i += 1

    # Don't forget the last section
    if current:
        _finalize_section(current)
        sections.append(current)

    return preamble_lines, sections


def _finalize_section(section: dict):
    """Clean up section data: strip trailing blank lines from law text and merknader."""
    # Strip trailing blank lines from law text
    while section["law_text_lines"] and section["law_text_lines"][-1].strip() == "":
        section["law_text_lines"].pop()
    # Strip leading blank lines from law text
    while section["law_text_lines"] and section["law_text_lines"][0].strip() == "":
        section["law_text_lines"].pop(0)

    section["law_text"] = "\n".join(section["law_text_lines"])

    # Strip trailing blank lines from merknader
    while section["merknader_lines"] and section["merknader_lines"][-1].strip() == "":
        section["merknader_lines"].pop()

    section["merknader"] = "\n".join(section["merknader_lines"])


def format_section(number: str, title: str, full_text: str,
                   merknader: str = "", heading_level: int = 2,
                   is_repealed: bool = False) -> str:
    """Format a single section as markdown."""
    prefix = "#" * heading_level
    parts = [f"{prefix} § {number}. {title}"]

    if is_repealed:
        parts.append("")
        parts.append("*Opphevet*")
    elif full_text:
        parts.append("")
        parts.append(full_text)

    if merknader:
        parts.append("")
        parts.append(merknader)

    parts.append("")
    parts.append("---")
    return "\n".join(parts)


def get_chapter_numbers_for_file(sections: list[dict],
                                 lovdata_sections: dict,
                                 chapter_str: str | None) -> set[str]:
    """Determine which chapter numbers a file covers.

    Uses existing sections + the chapter field from frontmatter.
    """
    chapter_nums = set()

    # From existing sections
    for s in sections:
        if s.get("type") != "section":
            continue
        chap = s["number"].split("-")[0]
        chapter_nums.add(chap)

    # From frontmatter chapter field (handles "2-4" ranges)
    if chapter_str:
        if "-" in chapter_str and not chapter_str[0].isdigit():
            pass  # Not a range
        elif "-" in chapter_str:
            # Could be a range like "2-4" or a single section like "2"
            parts = chapter_str.split("-")
            if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                start, end = int(parts[0]), int(parts[1])
                if end > start and end - start < 20:
                    # It's a range
                    for n in range(start, end + 1):
                        chapter_nums.add(str(n))
                else:
                    chapter_nums.add(chapter_str)
            else:
                chapter_nums.add(chapter_str)
        else:
            chapter_nums.add(chapter_str)

    return chapter_nums


def update_chapter_file(filepath: Path, lovdata_sections: dict,
                        dry_run: bool = False) -> dict:
    """Update a single chapter markdown file with Lovdata texts.

    Returns stats dict with counts of updated, added, and repealed sections.
    """
    stats = {"updated": 0, "added": 0, "repealed": 0, "unchanged": 0}

    content = filepath.read_text(encoding="utf-8")
    frontmatter, body = parse_frontmatter(content)

    if not frontmatter:
        print(f"  WARN: No frontmatter in {filepath.name}, skipping")
        return stats

    # Parse chapter number from frontmatter
    fm_yaml = yaml.safe_load(frontmatter.strip("- \n"))
    chapter_str = str(fm_yaml.get("chapter", ""))

    # Update last_verified
    frontmatter = update_frontmatter_date(frontmatter)

    # Parse existing sections
    preamble_lines, existing_sections = parse_sections_from_body(body)

    # Build lookup of existing sections by number
    existing_by_number = {}
    for s in existing_sections:
        if s.get("type") == "section":
            existing_by_number[s["number"]] = s

    # Determine which chapters this file covers
    chapter_nums = get_chapter_numbers_for_file(
        existing_sections, lovdata_sections, chapter_str
    )

    # Get all Lovdata sections for these chapters, in order
    target_sections = []
    for sec_num, sec_data in lovdata_sections.items():
        chap = sec_num.split("-")[0]
        if chap in chapter_nums:
            target_sections.append(sec_data)

    # Sort by section number
    target_sections.sort(
        key=lambda s: (int(s["number"].split("-")[0]),
                       int(re.match(r"(\d+)", s["number"].split("-")[1]).group(1)),
                       s["number"].split("-")[1])
    )

    # Determine heading level from existing sections
    default_heading_level = 2
    for s in existing_sections:
        if s.get("type") == "section":
            default_heading_level = s.get("heading_level", 2)
            break

    # Build updated sections
    output_parts = []

    # Add preamble (# chapter title, etc.)
    preamble = "\n".join(preamble_lines).rstrip()
    if preamble:
        output_parts.append(preamble)

    # Track which Lovdata sections we've output (for multi-chapter files)
    processed_sections = set()

    # For multi-chapter files, group sections by chapter
    sections_by_chapter = {}
    for sec in target_sections:
        chap = sec["number"].split("-")[0]
        if chap not in sections_by_chapter:
            sections_by_chapter[chap] = []
        sections_by_chapter[chap].append(sec)

    # Check if this is a multi-chapter file (has chapter sub-headings)
    has_chapter_subheadings = any(
        s.get("type") == "chapter_heading" for s in existing_sections
    )

    if has_chapter_subheadings:
        # Multi-chapter file: preserve chapter headings, update sections within each
        current_chapter = None
        for item in existing_sections:
            if item.get("type") == "chapter_heading":
                # Extract chapter number from heading
                m = re.search(r"Kapittel\s+(\d+)", item["line"])
                if m:
                    current_chapter = m.group(1)
                output_parts.append("")
                output_parts.append(item["line"])

                # Output all Lovdata sections for this chapter
                if current_chapter and current_chapter in sections_by_chapter:
                    for sec in sections_by_chapter[current_chapter]:
                        existing = existing_by_number.get(sec["number"])
                        merknader = existing["merknader"] if existing else ""
                        heading_level = (existing["heading_level"]
                                         if existing else default_heading_level)

                        is_repealed = (
                            sec["title"].startswith("(Opphevet)")
                            or not sec.get("full_text", "").strip()
                        )

                        output_parts.append("")
                        output_parts.append(format_section(
                            sec["number"],
                            sec["title"],
                            sec.get("full_text", ""),
                            merknader,
                            heading_level,
                            is_repealed,
                        ))

                        processed_sections.add(sec["number"])
                        if existing:
                            if is_repealed:
                                stats["repealed"] += 1
                            else:
                                stats["updated"] += 1
                        else:
                            stats["added"] += 1

            elif item.get("type") == "section":
                # Skip — will be handled by chapter group above
                if item["number"] not in processed_sections:
                    # Section that's not in any chapter group (orphan)
                    processed_sections.add(item["number"])
                continue
    else:
        # Single-chapter file: output all target sections in order
        for sec in target_sections:
            existing = existing_by_number.get(sec["number"])
            merknader = existing["merknader"] if existing else ""
            heading_level = (existing["heading_level"]
                             if existing else default_heading_level)

            is_repealed = (
                sec["title"].startswith("(Opphevet)")
                or not sec.get("full_text", "").strip()
            )

            output_parts.append("")
            output_parts.append(format_section(
                sec["number"],
                sec["title"],
                sec.get("full_text", ""),
                merknader,
                heading_level,
                is_repealed,
            ))

            processed_sections.add(sec["number"])
            if existing:
                if is_repealed:
                    stats["repealed"] += 1
                else:
                    stats["updated"] += 1
            else:
                stats["added"] += 1

    # Build final output
    result = frontmatter + "\n" + "\n".join(output_parts) + "\n"

    # Clean up excessive blank lines (max 2 consecutive)
    result = re.sub(r"\n{4,}", "\n\n\n", result)

    if not dry_run:
        filepath.write_text(result, encoding="utf-8")

    return stats


def find_chapter_files(chapter_dir: Path) -> list[Path]:
    """Find all chapter markdown files in a directory."""
    files = sorted(chapter_dir.glob("kap*.md"))
    return files


def build_chapter_to_file_map(chapter_dir: Path,
                              index_path: Path) -> dict[str, Path]:
    """Build mapping from chapter number to chapter file path.

    Uses _index.yaml if available, then falls back to parsing filenames.
    """
    mapping = {}

    # Load from _index.yaml
    if index_path.exists():
        with open(index_path, "r", encoding="utf-8") as f:
            index_data = yaml.safe_load(f)

        for chap in index_data.get("chapters", []):
            chap_num = str(chap.get("number", ""))
            filename = chap.get("file", "")
            if filename:
                filepath = chapter_dir / filename
                if filepath.exists():
                    # Handle ranges like "2-4" → map 2, 3, 4 to same file
                    if "-" in chap_num:
                        parts = chap_num.split("-")
                        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                            for n in range(int(parts[0]), int(parts[1]) + 1):
                                mapping[str(n)] = filepath
                    else:
                        mapping[chap_num] = filepath

    # Also scan all chapter files to fill gaps
    for filepath in find_chapter_files(chapter_dir):
        content = filepath.read_text(encoding="utf-8")
        fm, _ = parse_frontmatter(content)
        if fm:
            fm_data = yaml.safe_load(fm.strip("- \n"))
            chap_str = str(fm_data.get("chapter", ""))
            if chap_str:
                if "-" in chap_str:
                    parts = chap_str.split("-")
                    if (len(parts) == 2 and parts[0].isdigit()
                            and parts[1].isdigit()):
                        for n in range(int(parts[0]), int(parts[1]) + 1):
                            if str(n) not in mapping:
                                mapping[str(n)] = filepath
                    else:
                        if chap_str not in mapping:
                            mapping[chap_str] = filepath
                else:
                    if chap_str not in mapping:
                        mapping[chap_str] = filepath

    return mapping


def process_law(law_id: str, dry_run: bool = False) -> dict:
    """Process a single law: update all chapter files with Lovdata texts."""
    config = LAW_CONFIGS[law_id]
    chapter_dir = config["chapter_dir"]
    label = config["label"]

    print(f"\n{'='*60}")
    print(f"Processing: {label} ({law_id})")
    print(f"{'='*60}")

    # Load Lovdata sections
    lovdata_sections = load_lovdata_sections(law_id)
    if not lovdata_sections:
        return {"error": f"No sections loaded for {law_id}"}

    # Build chapter → file mapping
    index_path = chapter_dir / "_index.yaml"
    chapter_map = build_chapter_to_file_map(chapter_dir, index_path)

    # Find which chapters have Lovdata sections
    lovdata_chapters = set()
    for sec_num in lovdata_sections:
        chap = sec_num.split("-")[0]
        lovdata_chapters.add(chap)

    # Check for chapters without files
    missing_chapters = lovdata_chapters - set(chapter_map.keys())
    if missing_chapters:
        print(f"  NOTE: {len(missing_chapters)} chapters have no MD file: "
              f"{sorted(missing_chapters, key=lambda x: int(x))}")

    # Group files to process (avoid processing same file twice)
    files_to_process = set()
    for chap_num in lovdata_chapters:
        if chap_num in chapter_map:
            files_to_process.add(chapter_map[chap_num])

    # Process each file
    total_stats = {"updated": 0, "added": 0, "repealed": 0, "unchanged": 0}
    for filepath in sorted(files_to_process):
        print(f"\n  Updating: {filepath.name}")
        stats = update_chapter_file(filepath, lovdata_sections, dry_run=dry_run)
        for key in total_stats:
            total_stats[key] += stats.get(key, 0)
        print(f"    Updated: {stats['updated']}, Added: {stats['added']}, "
              f"Repealed: {stats['repealed']}")

    print(f"\n  Totals for {law_id}:")
    print(f"    Updated: {total_stats['updated']}")
    print(f"    Added:   {total_stats['added']}")
    print(f"    Repealed: {total_stats['repealed']}")

    return total_stats


def main():
    """Run the update for all configured laws."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Update chapter MD files with Lovdata law texts"
    )
    parser.add_argument(
        "--law", choices=list(LAW_CONFIGS.keys()),
        help="Process only this law (default: all)"
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Parse and report changes without writing files"
    )
    args = parser.parse_args()

    laws = [args.law] if args.law else list(LAW_CONFIGS.keys())

    print(f"Update law chapters — {TODAY}")
    print(f"Lovdata cache: {LOVDATA_CACHE}")

    for law_id in laws:
        process_law(law_id, dry_run=args.dry_run)

    print("\nDone.")


if __name__ == "__main__":
    main()
