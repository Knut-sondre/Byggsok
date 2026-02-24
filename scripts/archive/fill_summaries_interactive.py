#!/usr/bin/env python3
"""
Interactive batch-fill summaries using Claude directly.
This generates prompts and saves them for manual processing or direct Claude input.
"""

import os
import json
import yaml
import re
from pathlib import Path
from collections import defaultdict

KDD_BASE = "/home/user/Byggsok/data/tolkningsuttalelser/kdd"


def read_file_with_frontmatter(filepath):
    """Read a markdown file and return (frontmatter, body)."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    if not content.startswith('---'):
        return None, content

    lines = content.split('\n')
    fm_end = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == '---':
            fm_end = i
            break

    if fm_end == -1:
        return None, content

    fm_text = '\n'.join(lines[1:fm_end])
    body = '\n'.join(lines[fm_end+1:]).lstrip('\n')

    try:
        frontmatter = yaml.safe_load(fm_text)
    except:
        return None, content

    return frontmatter, body


def extract_text_from_body(body, max_length=2000):
    """Extract plain text from markdown body."""
    text = re.sub(r'#+ ', '', body)
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    text = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', text)
    text = re.sub(r'- ', '', text)
    return text[:max_length].strip()


def find_all_kdd_files():
    """Find all markdown files in KDD directory structure."""
    files = []
    for root, dirs, filenames in os.walk(KDD_BASE):
        for filename in filenames:
            if filename.endswith('.md'):
                filepath = os.path.join(root, filename)
                files.append(filepath)
    return sorted(files)


def main():
    print("=" * 70)
    print("Phase 2: Fill Summaries (Interactive)")
    print("=" * 70)

    # Find files needing summaries
    print("\n1. Scanning for files needing summaries...")
    all_files = find_all_kdd_files()
    files_to_process = []

    for filepath in all_files:
        fm, body = read_file_with_frontmatter(filepath)
        if fm and not fm.get('summary', '').strip():
            files_to_process.append((filepath, fm, body))

    print(f"   ✓ Found {len(files_to_process)} files needing summaries (out of {len(all_files)} total)")

    if not files_to_process:
        print("   → All files already have summaries!")
        return

    # Create a batch prompt for first 10 files as example
    print("\n2. Creating batch prompt for demonstration (first 10 files)...")
    sample_batch = files_to_process[:10]

    prompt_parts = []
    file_refs = []

    for i, (filepath, fm, body) in enumerate(sample_batch, 1):
        title = fm.get('title', 'Ukjent tittel')
        case_ref = fm.get('case_reference', '')
        body_text = extract_text_from_body(body, 1500)

        prompt_parts.append(f"""FILE {i}: {case_ref}
TITLE: {title}
BODY: {body_text[:1200]}
---
""")
        file_refs.append(case_ref)

    # Build full prompt
    full_prompt = f"""Du skal generere oppsummeringer for {len(sample_batch)} tolkningsuttalelser fra KDD.
For hver fil, fyll inn tre felt basert på brødteksten: summary, question_summary, conclusion_summary.

INSTRUKSJONER:
1. summary: 1–3 setninger (maks 500 tegn). Start med «KDD klargjør/presiserer/vurderer/uttaler seg om...»
2. question_summary: Én setning (maks 200 tegn). Formuler som spørsmål eller «Departementet tar stilling til...»
3. conclusion_summary: Én setning (maks 200 tegn). Departementets svar/konklusjon. Vær presis og juridisk korrekt.

KRAV:
- Norsk — alt innhold skal være på norsk
- Juridisk presisjon — ikke endre, forenkle eller overfortolke substansen
- Hvis brødteksten er kort: gjør ditt beste med det som finnes

OUTPUT FORMAT:
Returnér BARE en JSON-array med objekter med denne strukturen:
[
  {{
    "case_reference": "10/2102-3",
    "summary": "...",
    "question_summary": "...",
    "conclusion_summary": "..."
  }},
  ...
]

Her er filene som skal oppsummeres:

{''.join(prompt_parts)}

Returnér BARE valid JSON-array, ingen annen tekst."""

    # Save prompt to file
    prompt_file = "/home/user/Byggsok/batch_prompt_sample_10.txt"
    with open(prompt_file, 'w', encoding='utf-8') as f:
        f.write(full_prompt)
    print(f"   ✓ Sample prompt saved to: {prompt_file}")
    print(f"   ✓ This covers case references: {', '.join(file_refs)}")

    # Print instruction for user
    print("\n" + "=" * 70)
    print("NEXT STEPS:")
    print("=" * 70)
    print(f"""
1. Copy the prompt from: {prompt_file}
2. Paste it into Claude (or your Claude Code session)
3. Run it to get the JSON output
4. Save the JSON output to: /home/user/Byggsok/batch_results_10.json
5. Run: python3 /home/user/Byggsok/apply_batch_results.py

This will:
- Apply the results to the first 10 files
- Continue generating for the remaining {len(files_to_process) - 10} files in batches

Or, for a more efficient workflow:
- Process all {len(files_to_process)} files in {(len(files_to_process) + 9) // 10} batches
- Each batch processes 10 files
""")

    # Create mapping file for apply script
    mapping = {
        "batch_size": 10,
        "total_files": len(files_to_process),
        "files": [
            {
                "filepath": filepath,
                "case_reference": fm.get('case_reference', ''),
                "title": fm.get('title', '')
            }
            for filepath, fm, body in files_to_process
        ]
    }

    mapping_file = "/home/user/Byggsok/kdd_files_mapping.json"
    with open(mapping_file, 'w', encoding='utf-8') as f:
        json.dump(mapping, f, indent=2, ensure_ascii=False)
    print(f"\n✓ File mapping saved to: {mapping_file}")


if __name__ == "__main__":
    main()
