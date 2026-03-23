#!/usr/bin/env python3
"""
Apply gold doc updates to source files.

Reads gold_doc_updates.json and gold_doc_refresh.json,
then rewrites the gold_docs lists in:
  - tests/test_methodology_comparison.py (cases 0-9)
  - tests/test_broad_benchmark.py (cases 10-102)

Uses regex-based replacement to preserve file structure.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

def load_updates() -> dict:
    """Load the updates from JSON."""
    with open(REPO_ROOT / "results" / "gold_doc_refresh.json") as f:
        refresh = json.load(f)
    return {r["case_idx"]: r for r in refresh}


def find_gold_docs_blocks(source: str) -> list[dict]:
    """Find all gold_docs blocks in Python source code.

    Returns list of {start, end, indent, case_number} for each block.
    """
    # Match "gold_docs": [ ... ],  or  "gold_docs": [],
    pattern = re.compile(
        r'("gold_docs":\s*\[)'  # opening
        r'(.*?)'                 # content (possibly multiline)
        r'(\],?)',               # closing
        re.DOTALL
    )

    blocks = []
    for m in pattern.finditer(source):
        # Find the indentation of the "gold_docs" line
        line_start = source.rfind('\n', 0, m.start()) + 1
        indent = ' ' * (m.start() - line_start)
        blocks.append({
            'start': m.start(),
            'end': m.end(),
            'full_match': m.group(0),
            'indent': indent,
        })

    return blocks


def format_gold_docs_list(doc_ids: list[str], indent: str) -> str:
    """Format a gold_docs list as Python source."""
    if not doc_ids:
        return '"gold_docs": [],'

    inner_indent = indent + "    "
    lines = ['"gold_docs": [']
    for doc_id in doc_ids:
        lines.append(f'{inner_indent}"{doc_id}",')
    lines.append(f'{indent}],')
    return '\n'.join(lines)


def update_file(filepath: Path, case_updates: dict[int, dict], case_offset: int):
    """Update gold_docs in a single file.

    case_offset: the global case index of the first case in this file.
    """
    source = filepath.read_text()
    blocks = find_gold_docs_blocks(source)

    if not blocks:
        print(f"  No gold_docs blocks found in {filepath.name}")
        return

    # Process in reverse order to preserve positions
    changes = 0
    for i, block in reversed(list(enumerate(blocks))):
        global_idx = case_offset + i
        if global_idx not in case_updates:
            continue

        update = case_updates[global_idx]
        if not update.get("changed", True):
            continue

        new_gold = update["updated_gold"]
        new_text = format_gold_docs_list(new_gold, block['indent'])

        source = source[:block['start']] + new_text + source[block['end']:]
        changes += 1

    filepath.write_text(source)
    print(f"  {filepath.name}: {changes} cases updated ({len(blocks)} blocks found)")


def main():
    refresh_data = load_updates()

    # Determine case ranges per file
    # COMPARISON_CASES: 0-9 (in test_methodology_comparison.py)
    # CROSS_PARAGRAPH_CASES: 10-14 (in test_broad_benchmark.py)
    # ECKHOFF_CASES: 15-19 (in test_broad_benchmark.py)
    # CHAPTER_CASES: 20-44 (in test_broad_benchmark.py)
    # PRACTICAL_CASES: 45-102 (in test_broad_benchmark.py)

    comp_file = REPO_ROOT / "tests" / "test_methodology_comparison.py"
    broad_file = REPO_ROOT / "tests" / "test_broad_benchmark.py"

    # Separate updates by file
    comp_updates = {k: v for k, v in refresh_data.items() if k < 10}
    broad_updates = {k: v for k, v in refresh_data.items() if k >= 10}

    print("Applying gold doc updates...")
    update_file(comp_file, comp_updates, case_offset=0)
    update_file(broad_file, broad_updates, case_offset=10)

    print("\nDone!")


if __name__ == "__main__":
    main()
