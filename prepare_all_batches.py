#!/usr/bin/env python3
"""
Prepare all batch prompts as individual files.
User can then process them with Claude one by one, or we process them here.
"""

import os
import json
import yaml
import re
from pathlib import Path

KDD_BASE = "/home/user/Byggsok/data/tolkningsuttalelser/kdd"
MAPPING_FILE = "/home/user/Byggsok/kdd_files_mapping.json"
BATCH_DIR = "/home/user/Byggsok/batch_prompts"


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


def extract_text_from_body(body, max_length=1200):
    """Extract plain text from markdown body."""
    text = re.sub(r'#+ ', '', body)
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    text = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', text)
    return text[:max_length].strip()


def create_batch_prompt(file_infos, batch_num, total_batches):
    """Create prompt for batch."""
    files_text = ""
    case_refs = []

    for i, file_info in enumerate(file_infos, 1):
        filepath = file_info['filepath']
        case_ref = file_info['case_reference']
        title = file_info['title']

        try:
            fm, body = read_file_with_frontmatter(filepath)
            if not fm:
                continue
            body_text = extract_text_from_body(body, 1000)
        except:
            continue

        case_refs.append(case_ref)
        files_text += f"""FILE {i}: {case_ref}
TITLE: {title}
BODY: {body_text}
---
"""

    prompt = f"""Du skal generere oppsummeringer for {len(file_infos)} tolkningsuttalelser fra KDD (batch {batch_num}/{total_batches}).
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

    return prompt, case_refs


def main():
    print("=" * 70)
    print("Preparing All Batch Prompts")
    print("=" * 70)

    # Load mapping
    if not os.path.exists(MAPPING_FILE):
        print("ERROR: Mapping file not found")
        return

    with open(MAPPING_FILE, 'r', encoding='utf-8') as f:
        mapping = json.load(f)

    all_files = mapping['files']
    batch_size = mapping['batch_size']
    total_batches = (len(all_files) + batch_size - 1) // batch_size

    # Create batch directory
    os.makedirs(BATCH_DIR, exist_ok=True)

    print(f"\nPreparing {total_batches} batches of {batch_size} files")
    print(f"Output directory: {BATCH_DIR}")

    batch_meta = []

    for batch_num in range(1, total_batches + 1):
        start_idx = (batch_num - 1) * batch_size
        end_idx = min(start_idx + batch_size, len(all_files))
        batch_files = all_files[start_idx:end_idx]

        prompt, case_refs = create_batch_prompt(batch_files, batch_num, total_batches)

        # Save prompt
        prompt_file = os.path.join(BATCH_DIR, f"batch_{batch_num:02d}_prompt.txt")
        with open(prompt_file, 'w', encoding='utf-8') as f:
            f.write(prompt)

        # Save metadata
        metadata = {
            "batch_number": batch_num,
            "total_batches": total_batches,
            "file_count": len(batch_files),
            "case_references": case_refs,
            "files": batch_files
        }
        meta_file = os.path.join(BATCH_DIR, f"batch_{batch_num:02d}_meta.json")
        with open(meta_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)

        batch_meta.append({
            "batch": batch_num,
            "files": len(batch_files),
            "case_refs": case_refs,
            "prompt_file": prompt_file,
            "meta_file": meta_file
        })

        if batch_num % 5 == 0 or batch_num == total_batches:
            print(f"  [{batch_num}/{total_batches}] Created batch files")

    # Summary file
    summary_file = os.path.join(BATCH_DIR, "BATCHES_SUMMARY.json")
    with open(summary_file, 'w', encoding='utf-8') as f:
        json.dump({
            "total_batches": total_batches,
            "total_files": len(all_files),
            "batch_size": batch_size,
            "batches": batch_meta
        }, f, indent=2, ensure_ascii=False)

    print(f"\n✓ Created {total_batches} batch prompt files")
    print(f"✓ Batch directory: {BATCH_DIR}")
    print(f"\nTo process:")
    print(f"1. Go to {BATCH_DIR}")
    print(f"2. For each batch_NN_prompt.txt, run it through Claude")
    print(f"3. Save the JSON output as batch_NN_result.json")
    print(f"4. Run: python3 /home/user/Byggsok/apply_all_batch_results.py")


if __name__ == "__main__":
    main()
