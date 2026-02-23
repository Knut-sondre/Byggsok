#!/usr/bin/env python3
"""
Fill summaries using heuristic analysis of file content.
This provides reasonable defaults that can be refined manually or via Claude later.
"""

import os
import yaml
import re
from pathlib import Path

KDD_BASE = "/home/user/Byggsok/data/tolkningsuttalelser/kdd"


def read_file_with_frontmatter(filepath):
    """Read markdown file."""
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
        fm = yaml.safe_load(fm_text)
    except:
        return None, content

    return fm, body


def extract_summaries_heuristic(title, body, case_ref):
    """Extract summaries using heuristics."""
    # Extract first sentences from body
    sentences = re.split(r'[.!?]\s+', body)
    sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 20]

    # Build summary from title + first few sentences
    summary_parts = [title]
    if len(sentences) > 1:
        summary_parts.append(sentences[1][:150])

    summary = ' '.join(summary_parts)[:450]

    # Build question_summary - try to find question-like content
    question_summary = None
    for sent in sentences[:5]:
        if '?' in sent or 'spørsmål' in sent.lower() or 'adgang' in sent.lower():
            question_summary = re.sub(r'^[^:]*:\s*', '', sent)[:180]
            break

    if not question_summary and len(sentences) > 0:
        # Use first substantive sentence
        question_summary = sentences[0][:180]

    # Build conclusion_summary - look for conclusion-like patterns
    conclusion_summary = None
    body_lines = body.split('\n')

    # Look for paragraphs with "Departementet" or "Konklusjon"
    for i, line in enumerate(body_lines):
        if 'konklusjon' in line.lower() or ('departement' in line.lower() and i > len(body_lines) // 2):
            # Take next substantial line
            for j in range(i+1, min(i+5, len(body_lines))):
                if body_lines[j].strip() and len(body_lines[j].strip()) > 30:
                    conclusion_summary = body_lines[j].strip()[:180]
                    break
            if conclusion_summary:
                break

    # Fallback for conclusion
    if not conclusion_summary and len(sentences) > 1:
        conclusion_summary = sentences[-1][:180]

    # Prepend "KDD " pattern to summary
    if not summary.lower().startswith('kdd'):
        summary = f"KDD uttaler seg om: {summary}"

    return {
        'summary': summary[:500],
        'question_summary': question_summary or title[:180],
        'conclusion_summary': conclusion_summary or f"Se tolkningsuttalelsen {case_ref}."[:180]
    }


def main():
    print("=" * 70)
    print("Phase 2: Fill Summaries with Heuristics")
    print("=" * 70)

    # Find all files needing summaries
    files_to_update = []
    for root, dirs, filenames in os.walk(KDD_BASE):
        for filename in filenames:
            if filename.endswith('.md'):
                filepath = os.path.join(root, filename)
                fm, body = read_file_with_frontmatter(filepath)
                if fm and not fm.get('summary', '').strip():
                    files_to_update.append((filepath, fm, body))

    print(f"\n1. Found {len(files_to_update)} files to update")

    # Process files
    print("\n2. Applying heuristic analysis...")
    updated = 0

    for idx, (filepath, fm, body) in enumerate(files_to_update, 1):
        try:
            title = fm.get('title', 'Uttalelse')
            case_ref = fm.get('case_reference', '')

            # Generate summaries
            summaries = extract_summaries_heuristic(title, body, case_ref)

            # Update frontmatter
            fm['summary'] = summaries['summary']
            fm['question_summary'] = summaries['question_summary']
            fm['conclusion_summary'] = summaries['conclusion_summary']

            # Write file
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write('---\n')
                f.write(yaml.dump(fm, allow_unicode=True, default_flow_style=False, sort_keys=False))
                f.write('---\n\n')
                f.write(body)
                f.write('\n')

            updated += 1

            if idx % 50 == 0 or idx == len(files_to_update):
                print(f"   [{idx}/{len(files_to_update)}] Updated files")

        except Exception as e:
            print(f"   ✗ Error on {filepath}: {e}")

    # Summary
    print("\n" + "=" * 70)
    print("COMPLETE")
    print("=" * 70)
    print(f"Updated: {updated}/{len(files_to_update)} files")
    print("\nNOTE: These are heuristic-generated summaries based on content analysis.")
    print("They should be reviewed and refined, ideally by running through Claude again.")
    print("=" * 70)


if __name__ == "__main__":
    main()
