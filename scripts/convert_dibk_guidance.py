#!/usr/bin/env python3
"""Convert DiBK guidance files from incoming/ to structured format in data/veileder/.

Reads files from data/incoming/dibk-sak10/ and data/incoming/dibk-tek17/,
transforms frontmatter to the format expected by build_hypergraph.py,
and writes to data/veileder/sak10/ and data/veileder/tek17/.
"""

import re
import sys
from pathlib import Path

import yaml

BASE_DIR = Path(__file__).resolve().parent.parent
INCOMING_DIR = BASE_DIR / "data" / "incoming"
OUTPUT_DIR = BASE_DIR / "data" / "veileder"

SOURCES = [
    {"regulation": "sak10", "incoming": "dibk-sak10"},
    {"regulation": "tek17", "incoming": "dibk-tek17"},
]

# Regex to split YAML frontmatter
RE_FRONTMATTER = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def convert_file(src_path: Path, regulation: str, out_dir: Path) -> bool:
    """Convert a single guidance file. Returns True if successful."""
    text = src_path.read_text(encoding="utf-8")

    m = RE_FRONTMATTER.match(text)
    if not m:
        print(f"  SKIP (no frontmatter): {src_path.name}")
        return False

    try:
        fm = yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        print(f"  SKIP (bad YAML): {src_path.name}")
        return False

    if not isinstance(fm, dict):
        print(f"  SKIP (invalid frontmatter): {src_path.name}")
        return False

    section = fm.get("section", "")
    title = fm.get("title", "")
    source_url = fm.get("source_url", "")

    if not section or not title:
        print(f"  SKIP (missing section/title): {src_path.name}")
        return False

    # Build new frontmatter
    file_id = f"dibk-veil-{regulation}-{section}"
    new_title = f"DiBK veiledning til {regulation.upper()} § {section} — {title}"
    related_ref = f"{regulation}-{section}"

    body = text[m.end():]

    new_fm = {
        "id": file_id,
        "type": "veiledning",
        "title": new_title,
        "source_url": source_url,
        "date": "2026-03-16",
        "related": [related_ref],
    }

    # Write with YAML frontmatter
    out_path = out_dir / src_path.name
    fm_yaml = yaml.dump(new_fm, allow_unicode=True, default_flow_style=False, sort_keys=False)
    out_path.write_text(f"---\n{fm_yaml}---\n{body}", encoding="utf-8")
    return True


def main():
    total = 0
    for source in SOURCES:
        regulation = source["regulation"]
        incoming_dir = INCOMING_DIR / source["incoming"]
        out_dir = OUTPUT_DIR / regulation

        if not incoming_dir.exists():
            print(f"SKIP: {incoming_dir} does not exist")
            continue

        out_dir.mkdir(parents=True, exist_ok=True)

        # Read index for file list
        index_path = incoming_dir / "_index.yaml"
        if index_path.exists():
            with open(index_path) as f:
                index = yaml.safe_load(f)
            sections = index.get("sections", [])
        else:
            # Fallback: glob all .md files
            sections = [{"file": p.name, "status": "fetched"} for p in sorted(incoming_dir.glob("*.md"))]

        converted = 0
        skipped = 0
        for entry in sections:
            status = entry.get("status", "fetched")
            if status == "failed":
                skipped += 1
                continue

            filename = entry.get("file", "")
            if not filename or not filename.endswith(".md"):
                continue

            src_path = incoming_dir / filename
            if not src_path.exists():
                print(f"  MISSING: {src_path}")
                skipped += 1
                continue

            if convert_file(src_path, regulation, out_dir):
                converted += 1
            else:
                skipped += 1

        print(f"{regulation.upper()}: {converted} converted, {skipped} skipped → {out_dir}")
        total += converted

    print(f"\nTotal: {total} guidance files converted")


if __name__ == "__main__":
    main()
