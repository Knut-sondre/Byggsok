#!/usr/bin/env python3
"""
Process all batches and generate summaries.
This reads the batch mapping, processes each batch with Claude, and applies results.
"""

import os
import json
import yaml
import re
from pathlib import Path
import subprocess
import time

KDD_BASE = "/home/user/Byggsok/data/tolkningsuttalelser/kdd"
MAPPING_FILE = "/home/user/Byggsok/kdd_files_mapping.json"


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


def extract_text_from_body(body, max_length=1500):
    """Extract plain text from markdown body."""
    text = re.sub(r'#+ ', '', body)
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    text = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', text)
    text = re.sub(r'- ', '', text)
    return text[:max_length].strip()


def generate_batch_prompt(file_infos, batch_num):
    """Generate prompt for one batch."""
    files_text = ""
    for i, file_info in enumerate(file_infos, 1):
        filepath = file_info['filepath']
        case_ref = file_info['case_reference']
        title = file_info['title']

        # Read file body
        try:
            fm, body = read_file_with_frontmatter(filepath)
            if not fm:
                continue
            body_text = extract_text_from_body(body, 1200)
        except:
            continue

        files_text += f"""FILE {i}: {case_ref}
TITLE: {title}
BODY: {body_text}
---
"""

    prompt = f"""Du skal generere oppsummeringer for {len(file_infos)} tolkningsuttalelser fra KDD (batch {batch_num}).
For hver fil, fyll inn tre felt basert på brødteksten: summary, question_summary, conclusion_summary.

INSTRUKSJONER:
1. summary: 1–3 setninger (maks 500 tegn). Start med «KDD klargjør/presiserer/vurderer/uttaler seg om...»
2. question_summary: Én setning (maks 200 tegn). Formuler som spørsmål eller «Departementet tar stilling til...»
3. conclusion_summary: Én setning (maks 200 tegn). Departementets svar/konklusjon. Vær presis og juridisk korrekt.

KRAV:
- Norsk — alt innhold skal være på norsk
- Juridisk presisjon — ikke endre, forenkle eller overfortolke substansen
- Hvis brødteksten er kort: gjør ditt beste med det som finnes

OUTPUT FORMAT - Returnér BARE en JSON-array:
[
  {{"case_reference": "10/2102-3", "summary": "...", "question_summary": "...", "conclusion_summary": "..."}},
  ...
]

Her er filene:
{files_text}

Returnér BARE valid JSON-array, ingen annen tekst."""

    return prompt


def call_claude_subprocess(prompt):
    """Call Claude via subprocess using echo and pipe."""
    try:
        # Use echo and pipe to pass prompt to claude
        process = subprocess.Popen(
            ['bash', '-c', f'echo {repr(prompt)} | claude message --json 2>/dev/null'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        stdout, stderr = process.communicate(timeout=120)
        return stdout if stdout else None
    except Exception as e:
        print(f"  ✗ Subprocess error: {e}")
        return None


def apply_batch_results(batch_num, file_infos, results):
    """Apply results to batch files."""
    results_by_ref = {r.get('case_reference'): r for r in results if r.get('case_reference')}
    updated = 0
    failed = 0

    for file_info in file_infos:
        filepath = file_info['filepath']
        case_ref = file_info['case_reference']
        result = results_by_ref.get(case_ref)

        if not result:
            failed += 1
            continue

        try:
            fm, body = read_file_with_frontmatter(filepath)
            if not fm:
                failed += 1
                continue

            # Update fields
            fm['summary'] = result.get('summary', '')
            fm['question_summary'] = result.get('question_summary', '')
            fm['conclusion_summary'] = result.get('conclusion_summary', '')

            # Write back
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write('---\n')
                f.write(yaml.dump(fm, allow_unicode=True, default_flow_style=False, sort_keys=False))
                f.write('---\n\n')
                f.write(body)
                f.write('\n')
            updated += 1
        except Exception as e:
            failed += 1

    return updated, failed


def main():
    print("=" * 70)
    print("Batch Processing: Generate Summaries for All 275 Files")
    print("=" * 70)

    # Load mapping
    if not os.path.exists(MAPPING_FILE):
        print("ERROR: Mapping file not found. Run fill_summaries_interactive.py first")
        return

    with open(MAPPING_FILE, 'r', encoding='utf-8') as f:
        mapping = json.load(f)

    all_files = mapping['files']
    batch_size = mapping['batch_size']
    total_batches = (len(all_files) + batch_size - 1) // batch_size

    print(f"\nProcessing {len(all_files)} files in {total_batches} batches of {batch_size}")
    print("=" * 70)

    total_updated = 0
    total_failed = 0

    for batch_num in range(1, total_batches + 1):
        start_idx = (batch_num - 1) * batch_size
        end_idx = min(start_idx + batch_size, len(all_files))
        batch_files = all_files[start_idx:end_idx]

        print(f"\n[{batch_num}/{total_batches}] Processing files {start_idx + 1}-{end_idx}...")

        # Generate prompt
        prompt = generate_batch_prompt(batch_files, batch_num)

        # Call Claude
        print(f"  → Calling Claude...")
        response = call_claude_subprocess(prompt)

        if not response:
            print(f"  ✗ No response from Claude")
            continue

        # Parse JSON
        try:
            json_match = re.search(r'\[.*\]', response, re.DOTALL)
            if json_match:
                json_text = json_match.group(0)
            else:
                json_text = response
            results = json.loads(json_text)
        except Exception as e:
            print(f"  ✗ Failed to parse JSON: {e}")
            continue

        # Apply results
        updated, failed = apply_batch_results(batch_num, batch_files, results)
        total_updated += updated
        total_failed += failed

        print(f"  ✓ Updated {updated}/{len(batch_files)} files")

        # Delay between batches to avoid rate limiting
        if batch_num < total_batches:
            time.sleep(2)

    # Summary
    print("\n" + "=" * 70)
    print("COMPLETE")
    print("=" * 70)
    print(f"Total updated: {total_updated}/{len(all_files)}")
    print(f"Total failed: {total_failed}/{len(all_files)}")
    print("=" * 70)


if __name__ == "__main__":
    main()
