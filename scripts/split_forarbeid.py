#!/usr/bin/env python3
"""Split a forarbeid proposition into per-§ markdown files.

Usage:
    python scripts/split_forarbeid.py split_plan.json raw.txt OUTPUT_DIR PROPOSITION_ID

Arguments:
    split_plan.json   JSON file with LLM-generated split plan (see SPLITTING_PROMPT.md)
    raw.txt           Source text from pdftotext -layout
    OUTPUT_DIR        Target directory (e.g. data/forarbeider/prop-115-l-2024-2025)
    PROPOSITION_ID    Parent proposition ID (e.g. prop-115-l-2024-2025)

The script:
1. Reads the LLM-generated split plan (section_id, title, start_marker, etc.)
2. Finds each start_marker in the source text
3. Clips text between consecutive markers
4. Writes per-§ .md files with frontmatter from the plan
5. Post-processes: removes page numbers, document titles, excess whitespace

Does NOT touch _felles.md — write that manually or with a separate step.
"""

import json
import re
import sys
import os
from pathlib import Path


# --- Page number / header patterns (customize per proposition) ---

# Common patterns — extend RE_PAGE_PATTERNS for each new proposition
RE_PAGE_PATTERNS = [
    # "176 Ot.prp. nr. 32 2007–2008" (page first)
    re.compile(r'^\d{2,3}\s+Ot\.prp\.\s+nr\.\s+\d+\s+\d{4}[–-]\d{4}\s*$'),
    # "2007–2008 Ot.prp. nr. 32 175" (year first)
    re.compile(r'^\d{4}[–-]\d{4}\s+Ot\.prp\.\s+nr\.\s+\d+\s+\d{2,3}\s*$'),
    # "176 Ot.prp. nr. 32" (no year)
    re.compile(r'^\d{2,3}\s+Ot\.prp\.\s+nr\.\s+\d+\s*$'),
    # Prop. L format: "Prop. 115 L 37" or "37 Prop. 115 L"
    re.compile(r'^\d{2,3}\s+Prop\.\s+\d+\s+L\s*$'),
    re.compile(r'^Prop\.\s+\d+\s+L\s+\d{2,3}\s*$'),
    re.compile(r'^\d{2,3}\s+Prop\.\s+\d+\s+L\s+\(\d{4}[–-]\d{4}\)\s*$'),
    re.compile(r'^\d{4}[–-]\d{4}\s+Prop\.\s+\d+\s+L\s+\d{2,3}\s*$'),
]

# Inline page numbers (mid-line)
RE_INLINE_PATTERNS = [
    re.compile(r'\d{2,3}\s+Ot\.prp\.\s+nr\.\s+\d+\s+\d{4}[–-]\d{4}'),
    re.compile(r'\d{4}[–-]\d{4}\s+Ot\.prp\.\s+nr\.\s+\d+\s+\d{2,3}'),
    re.compile(r'\d{2,3}\s+Prop\.\s+\d+\s+L\s+\(\d{4}[–-]\d{4}\)'),
]

# Document title lines to strip
RE_DOC_TITLES = [
    re.compile(r'^Om lov om planlegging og byggesaksbehandling.*$'),
    re.compile(r'^Endringer i plan- og bygningsloven.*$'),
    # Add more as needed per proposition
]


def load_plan(path: str) -> list[dict]:
    """Load and validate split plan JSON."""
    with open(path) as f:
        plan = json.load(f)

    # Filter out warning entries
    entries = [e for e in plan if '_warning' not in e]

    # Validate required fields
    for i, entry in enumerate(entries):
        for field in ('section_id', 'title', 'start_marker'):
            if field not in entry:
                print(f"ERROR: Entry {i} missing '{field}': {entry}")
                sys.exit(1)

    return entries


def find_markers(text: str, entries: list[dict]) -> list[tuple[dict, int]]:
    """Find each start_marker in text. Returns (entry, position) pairs."""
    found = []
    not_found = []

    for entry in entries:
        marker = entry['start_marker']
        pos = text.find(marker)

        if pos == -1:
            # Fuzzy: search for first 4-6 words, allowing flexible whitespace
            # and soft hyphens (­) between them
            words = marker.split()[:6]
            pattern = r'[\s\u00AD­]+'.join(re.escape(w) for w in words)
            m = re.search(pattern, text)
            if m:
                pos = m.start()
                print(f"  FUZZY: {entry['section_id']} — matched at {pos} "
                      f"via word pattern")
            else:
                # Try with fewer words (first 3)
                pattern = r'[\s\u00AD­]+'.join(re.escape(w) for w in words[:3])
                m = re.search(pattern, text)
                if m:
                    pos = m.start()
                    print(f"  FUZZY: {entry['section_id']} — matched at {pos} "
                          f"via 3-word pattern (verify manually)")
                else:
                    not_found.append(entry)
                    continue

        # Check uniqueness
        second = text.find(marker, pos + 1)
        if second != -1:
            print(f"  WARNING: Non-unique marker for {entry['section_id']} "
                  f"(found at {pos} and {second})")

        found.append((entry, pos))

    if not_found:
        print(f"\nERROR: {len(not_found)} markers not found:")
        for e in not_found:
            print(f"  - {e['section_id']}: \"{e['start_marker'][:60]}...\"")
        print("\nTip: Check for OCR artifacts, line breaks, or encoding differences.")
        print("The script will continue with found markers only.\n")

    # Sort by position
    found.sort(key=lambda x: x[1])
    return found


def clip_sections(text: str, found: list[tuple[dict, int]]) -> list[tuple[dict, str]]:
    """Clip text between consecutive markers."""
    sections = []
    for i, (entry, pos) in enumerate(found):
        if i + 1 < len(found):
            end = found[i + 1][1]
        else:
            end = len(text)

        body = text[pos:end].strip()
        sections.append((entry, body))

    return sections


def clean_text(text: str) -> str:
    """Remove page numbers, document titles, and excess whitespace."""
    lines = text.split('\n')
    cleaned = []

    for line in lines:
        stripped = line.strip()

        # Skip page number lines
        if any(p.match(stripped) for p in RE_PAGE_PATTERNS):
            continue

        # Skip document title lines
        if any(p.match(stripped) for p in RE_DOC_TITLES):
            continue

        # Remove inline page numbers
        for p in RE_INLINE_PATTERNS:
            line = p.sub('', line)

        cleaned.append(line)

    result = '\n'.join(cleaned)

    # Collapse 3+ blank lines to 2
    result = re.sub(r'\n{4,}', '\n\n\n', result)

    return result.strip()


def build_frontmatter(entry: dict, proposition_id: str) -> str:
    """Build YAML frontmatter from plan entry."""
    sid = entry['section_id']
    fm = [
        '---',
        f'id: {proposition_id}-{sid}',
        'type: forarbeid',
        'subtype: paragrafmerknad',
        f'parent_proposition: {proposition_id}',
        'law_sections:',
        f'  - {sid}',
    ]

    xrefs = entry.get('cross_references', [])
    if xrefs:
        fm.append('cross_references:')
        for ref in sorted(set(xrefs)):
            fm.append(f'  - {ref}')

    topics = entry.get('topics', [])
    if topics:
        fm.append('topics:')
        for t in topics:
            fm.append(f'  - {t}')

    fm.append('---')
    return '\n'.join(fm)


def write_files(sections: list[tuple[dict, str]], output_dir: str,
                proposition_id: str) -> None:
    """Write per-§ markdown files."""
    os.makedirs(output_dir, exist_ok=True)

    for entry, body in sections:
        sid = entry['section_id']
        title = entry['title']
        filename = f"{sid}.md"
        filepath = os.path.join(output_dir, filename)

        frontmatter = build_frontmatter(entry, proposition_id)
        cleaned_body = clean_text(body)

        # Strip law prefix: pbl-1-8 → 1-8, sak10-4-1 → 4-1, tek17-12-1 → 12-1
        law = entry.get('law', '')
        section_num = sid[len(law) + 1:] if law and sid.startswith(law + '-') else sid
        content = f"{frontmatter}\n\n# § {section_num} — {title}\n\n{cleaned_body}\n"

        with open(filepath, 'w') as f:
            f.write(content)

    print(f"\nWrote {len(sections)} files to {output_dir}/")


def print_report(entries: list[dict], found: list[tuple[dict, int]],
                 sections: list[tuple[dict, str]]) -> None:
    """Print summary report."""
    print(f"\n{'='*60}")
    print(f"SPLIT REPORT")
    print(f"{'='*60}")
    print(f"Plan entries:     {len(entries)}")
    print(f"Markers found:    {len(found)}")
    print(f"Files written:    {len(sections)}")
    print(f"Markers missing:  {len(entries) - len(found)}")

    # Size stats
    sizes = [len(body) for _, body in sections]
    if sizes:
        print(f"\nBody sizes (chars):")
        print(f"  Min:    {min(sizes):,}")
        print(f"  Max:    {max(sizes):,}")
        print(f"  Median: {sorted(sizes)[len(sizes)//2]:,}")
        print(f"  Total:  {sum(sizes):,}")

    # Warn about very short sections (< 100 chars)
    short = [(e['section_id'], len(b)) for e, b in sections if len(b) < 100]
    if short:
        print(f"\nWARNING: {len(short)} very short sections (<100 chars):")
        for sid, size in short:
            print(f"  - {sid}: {size} chars")

    # Warn about very large sections (> 10000 chars)
    large = [(e['section_id'], len(b)) for e, b in sections if len(b) > 10000]
    if large:
        print(f"\nNOTE: {len(large)} large sections (>10k chars):")
        for sid, size in large:
            print(f"  - {sid}: {size:,} chars")

    print(f"\n{'='*60}")


def main():
    if len(sys.argv) < 5:
        print(__doc__)
        sys.exit(1)

    plan_path = sys.argv[1]
    text_path = sys.argv[2]
    output_dir = sys.argv[3]
    proposition_id = sys.argv[4]

    print(f"Loading plan: {plan_path}")
    entries = load_plan(plan_path)
    print(f"  {len(entries)} entries")

    print(f"Loading text: {text_path}")
    with open(text_path) as f:
        text = f.read()
    print(f"  {len(text):,} chars")

    print(f"\nFinding markers...")
    found = find_markers(text, entries)
    print(f"  {len(found)}/{len(entries)} found")

    print(f"\nClipping sections...")
    sections = clip_sections(text, found)

    print(f"\nWriting files to {output_dir}/...")
    write_files(sections, output_dir, proposition_id)

    print_report(entries, found, sections)

    # Write warnings from plan
    warnings = [e for e in json.load(open(plan_path)) if '_warning' in e]
    if warnings:
        print(f"\nWARNINGS from LLM plan:")
        for w in warnings:
            print(f"  - {w.get('_warning')}: {w.get('description', '')}")
            print(f"    Location: {w.get('approximate_location', 'unknown')}")


if __name__ == '__main__':
    main()
