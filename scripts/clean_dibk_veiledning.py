#!/usr/bin/env python3
"""Clean DiBK veiledning files by removing navigation/footer HTML garbage.

The raw HTML-to-markdown conversion leaves ~1400 lines of navigation,
breadcrumbs, table of contents, and search UI before the actual content,
plus footer/feedback forms after. This script extracts only the useful
content: the regulation text (forskriftstekst) and guidance (veiledning).

Usage:
    python scripts/clean_dibk_veiledning.py tek17          # Clean TEK17 files
    python scripts/clean_dibk_veiledning.py sak10          # Clean SAK10 files
    python scripts/clean_dibk_veiledning.py tek17 --dry-run # Preview without writing
    python scripts/clean_dibk_veiledning.py tek17 --file tek17-11-8.md  # Single file
"""

import argparse
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def extract_frontmatter(lines):
    """Extract YAML frontmatter (lines between --- markers)."""
    if not lines or lines[0].strip() != "---":
        return [], lines

    end = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break

    if end == -1:
        return [], lines

    return lines[: end + 1], lines[end + 1 :]


def find_content_start(lines):
    """Find the line where actual regulation content begins.

    Content starts at a line matching '## § X-X.' or 'Kapittel X' just
    before it. Returns the index of the content start line.
    """
    for i, line in enumerate(lines):
        stripped = line.strip()
        # Match "## § 11-8. Brannceller" or similar
        if re.match(r"^##\s+§\s+\d+", stripped):
            # Include "Kapittel X ..." header if it appears shortly before
            for j in range(max(0, i - 5), i):
                if re.match(r"^\s*Kapittel\s+\d+", lines[j].strip()):
                    return j
            return i
    return None


def find_content_end(lines, start):
    """Find the line where actual content ends.

    Scans forward from start to find the first end-marker:
    'Endringshistorikk', 'Til toppen', or 'Fant du det du lette etter'.
    """
    for i in range(start, len(lines)):
        stripped = lines[i].strip()
        if stripped.startswith("Endringshistorikk"):
            # Walk back to skip the empty "##" header before it
            for j in range(i - 1, max(start, i - 10), -1):
                if lines[j].strip() == "##":
                    return j
            return i
        if stripped == "Til toppen":
            return i
        if stripped.startswith("Fant du det du lette etter"):
            return i
    return len(lines)


def clean_content_lines(lines):
    """Clean the content lines by removing inline HTML artifacts."""
    cleaned = []
    for line in lines:
        stripped = line.strip()

        # Skip pure whitespace/tab lines
        if not stripped:
            cleaned.append("")
            continue

        # Skip HTML-like artifacts
        if stripped in (
            "-",
            "- ",
            "The document is being printed",
            "Innholdsfortegnelse",
            "Søk",
            "Send",
            "JA",
            "NEI",
        ):
            continue

        # Skip lines that are only tabs/spaces mixed with nothing
        if re.match(r"^[\s\t]+$", line):
            continue

        # Clean leading whitespace from content (preserving markdown structure)
        cleaned.append(stripped)

    return cleaned


def collapse_blank_lines(lines):
    """Collapse multiple consecutive blank lines into at most one."""
    result = []
    prev_blank = False
    for line in lines:
        if line == "":
            if not prev_blank:
                result.append("")
            prev_blank = True
        else:
            prev_blank = False
            result.append(line)

    # Strip leading/trailing blank lines
    while result and result[0] == "":
        result.pop(0)
    while result and result[-1] == "":
        result.pop()

    return result


def remove_empty_list_items(lines):
    """Remove list items that are just '- ' with nothing after."""
    result = []
    for line in lines:
        if line.strip() == "-":
            continue
        result.append(line)
    return result


def clean_file(filepath, dry_run=False):
    """Clean a single DiBK veiledning file. Returns (original_lines, cleaned_lines)."""
    with open(filepath, "r", encoding="utf-8") as f:
        all_lines = f.readlines()

    # Normalize line endings
    all_lines = [line.rstrip("\n").rstrip("\r") for line in all_lines]

    # Extract frontmatter
    frontmatter, body = extract_frontmatter(all_lines)

    # Find content boundaries
    start = find_content_start(body)
    if start is None:
        print(f"  SKIP — no content marker found")
        return len(all_lines), len(all_lines)

    end = find_content_end(body, start)
    content = body[start:end]

    # Clean content
    content = clean_content_lines(content)
    content = remove_empty_list_items(content)
    content = collapse_blank_lines(content)

    # Reassemble
    result = frontmatter + [""] + content + [""]

    if not dry_run:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(result) + "\n")

    return len(all_lines), len(result)


def main():
    parser = argparse.ArgumentParser(description="Clean DiBK veiledning files")
    parser.add_argument(
        "regulation", choices=["tek17", "sak10"], help="Which regulation"
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Preview without modifying files"
    )
    parser.add_argument("--file", help="Clean only this specific file")
    args = parser.parse_args()

    input_dir = BASE_DIR / "data" / "incoming" / f"dibk-{args.regulation}"
    if not input_dir.exists():
        print(f"Feil: {input_dir} finnes ikke")
        sys.exit(1)

    if args.file:
        files = [input_dir / args.file]
        if not files[0].exists():
            print(f"Feil: {files[0]} finnes ikke")
            sys.exit(1)
    else:
        files = sorted(input_dir.glob(f"{args.regulation}-*.md"))

    if not files:
        print(f"Ingen filer funnet i {input_dir}")
        sys.exit(1)

    total_before = 0
    total_after = 0
    action = "Forhåndsvisning" if args.dry_run else "Renser"

    print(f"{action} {len(files)} filer i {input_dir}/")
    if args.dry_run:
        print("(--dry-run: ingen filer endres)\n")

    for filepath in files:
        print(f"  {filepath.name}...", end=" ")
        before, after = clean_file(filepath, dry_run=args.dry_run)
        reduction = ((before - after) / before * 100) if before > 0 else 0
        print(f"{before} → {after} linjer ({reduction:.0f}% reduksjon)")
        total_before += before
        total_after += after

    reduction = ((total_before - total_after) / total_before * 100) if total_before > 0 else 0
    print(f"\nTotalt: {total_before} → {total_after} linjer ({reduction:.0f}% reduksjon)")
    if args.dry_run:
        print("\nKjør uten --dry-run for å faktisk rense filene.")


if __name__ == "__main__":
    main()
