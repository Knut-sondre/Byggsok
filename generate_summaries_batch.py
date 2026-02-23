#!/usr/bin/env python3
"""
Batch-generate summaries for all KDD tolkningsuttalelser.
Phase 2: Fill in summary, question_summary, conclusion_summary for all 301 files.
"""

import os
import re
import sys
import json
import yaml
from pathlib import Path
from collections import defaultdict
import subprocess

KDD_BASE = "/home/user/Byggsok/data/tolkningsuttalelser/kdd"


def read_file_with_frontmatter(filepath):
    """Read a markdown file and return (frontmatter, body)."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    if not content.startswith('---'):
        return None, content

    # Find the second --- (end of frontmatter)
    lines = content.split('\n')
    fm_end = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == '---':
            fm_end = i
            break

    if fm_end == -1:
        return None, content

    # Parse frontmatter
    fm_text = '\n'.join(lines[1:fm_end])
    body = '\n'.join(lines[fm_end+1:]).lstrip('\n')

    try:
        frontmatter = yaml.safe_load(fm_text)
    except:
        return None, content

    return frontmatter, body


def extract_text_from_body(body, max_length=3000):
    """Extract plain text from markdown body."""
    # Remove markdown formatting, keep only text
    text = re.sub(r'#+ ', '', body)  # Remove headers
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)  # Remove bold
    text = re.sub(r'\*(.+?)\*', r'\1', text)  # Remove italics
    text = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', text)  # Remove links
    text = re.sub(r'- ', '', text)  # Remove bullets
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


def create_batch_prompt(files_data, batch_num, total_batches):
    """Create a prompt for batch-processing multiple files."""

    # Build file list for prompt
    files_text = ""
    for i, (filepath, fm, body) in enumerate(files_data, 1):
        title = fm.get('title', 'Ukjent tittel')
        case_ref = fm.get('case_reference', '')

        # Extract text snippet
        body_text = extract_text_from_body(body, 1000)

        files_text += f"""
FILE {i}: {case_ref}
TITLE: {title}
BODY: {body_text}
---
"""

    prompt = f"""Du skal generere oppsummeringer for {len(files_data)} tolkningsuttalelser fra KDD.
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
Returnér BARE en JSON-array med objekter der hver fil har denne strukturen:
{{
  "case_reference": "10/2102-3",
  "summary": "...",
  "question_summary": "...",
  "conclusion_summary": "..."
}}

Her er filene:
{files_text}

Returnér BARE valid JSON-array, ingen annen tekst."""

    return prompt


def call_claude_api(prompt):
    """Call Claude API via anthropic SDK."""
    try:
        import anthropic
    except ImportError:
        # Fall back to subprocess with claude CLI
        return call_claude_cli(prompt)

    try:
        client = anthropic.Anthropic()
        message = client.messages.create(
            model="claude-opus-4-6",
            max_tokens=8000,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        return message.content[0].text
    except Exception as e:
        print(f"API error: {e}")
        return None


def call_claude_cli(prompt):
    """Call Claude via CLI subprocess as fallback."""
    try:
        result = subprocess.run(
            ["claude", "message"],
            input=prompt,
            capture_output=True,
            text=True,
            timeout=60
        )
        return result.stdout
    except Exception as e:
        print(f"CLI error: {e}")
        return None


def process_batch(files_to_process, batch_num, total_batches):
    """Process a batch of files."""
    print(f"\n[Batch {batch_num}/{total_batches}] Processing {len(files_to_process)} files...")

    # Read all files in batch
    batch_data = []
    for filepath in files_to_process:
        fm, body = read_file_with_frontmatter(filepath)
        if fm:
            batch_data.append((filepath, fm, body))

    if not batch_data:
        print("  ✗ No valid files in batch")
        return 0

    # Create prompt
    prompt = create_batch_prompt(batch_data, batch_num, total_batches)

    # Call Claude API
    print(f"  → Calling Claude API...")
    response = call_claude_api(prompt)

    if not response:
        print("  ✗ No response from Claude")
        return 0

    # Parse response
    try:
        # Extract JSON from response (in case there's extra text)
        json_match = re.search(r'\[.*\]', response, re.DOTALL)
        if json_match:
            json_text = json_match.group(0)
        else:
            json_text = response

        results = json.loads(json_text)
    except Exception as e:
        print(f"  ✗ Failed to parse response: {e}")
        print(f"  Response preview: {response[:200]}")
        return 0

    # Update files with results
    updated_count = 0
    results_by_ref = {r.get('case_reference'): r for r in results}

    for filepath, fm, body in batch_data:
        case_ref = fm.get('case_reference', '')
        result = results_by_ref.get(case_ref)

        if not result:
            print(f"  ⚠ No result for {case_ref}")
            continue

        # Update frontmatter
        fm['summary'] = result.get('summary', '')
        fm['question_summary'] = result.get('question_summary', '')
        fm['conclusion_summary'] = result.get('conclusion_summary', '')

        # Write file back
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write('---\n')
                f.write(yaml.dump(fm, allow_unicode=True, default_flow_style=False, sort_keys=False))
                f.write('---\n\n')
                f.write(body)
                f.write('\n')
            updated_count += 1
        except Exception as e:
            print(f"  ✗ Failed to write {filepath}: {e}")

    print(f"  ✓ Updated {updated_count}/{len(batch_data)} files")
    return updated_count


def main():
    print("=" * 70)
    print("Phase 2: Batch-Generate Summaries for KDD Tolkningsuttalelser")
    print("=" * 70)

    # Find all files
    print("\n1. Scanning KDD directory...")
    all_files = find_all_kdd_files()
    print(f"   ✓ Found {len(all_files)} files")

    # Filter files that need summaries (summary field is empty)
    print("\n2. Filtering files that need summaries...")
    files_to_process = []
    for filepath in all_files:
        fm, body = read_file_with_frontmatter(filepath)
        if fm and not fm.get('summary', '').strip():
            files_to_process.append(filepath)

    print(f"   ✓ {len(files_to_process)} files need summaries")

    if not files_to_process:
        print("   → All files already have summaries!")
        return

    # Process in batches of 5-10 files per batch (to respect API limits)
    batch_size = 8
    total_batches = (len(files_to_process) + batch_size - 1) // batch_size

    total_updated = 0
    for batch_num in range(1, total_batches + 1):
        start_idx = (batch_num - 1) * batch_size
        end_idx = min(start_idx + batch_size, len(files_to_process))
        batch_files = files_to_process[start_idx:end_idx]

        updated = process_batch(batch_files, batch_num, total_batches)
        total_updated += updated

    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"\nUpdated: {total_updated}/{len(files_to_process)} files")
    print(f"Files with summaries now: {len(all_files)}")
    print("\n✓ Phase 2 complete!")
    print("=" * 70)


if __name__ == "__main__":
    main()
