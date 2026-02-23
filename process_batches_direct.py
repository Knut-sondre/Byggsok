#!/usr/bin/env python3
"""
Process all batches directly using Claude API.
Reads prompts and generates results.
"""

import os
import json
import time
from pathlib import Path
import re

BATCH_DIR = "/home/user/Byggsok/batch_prompts"

try:
    from anthropic import Anthropic
    HAS_ANTHROPIC = True
except ImportError:
    HAS_ANTHROPIC = False
    print("WARNING: anthropic not installed")


def process_batch_with_claude(batch_num, prompt_file):
    """Process one batch using Claude."""
    if not HAS_ANTHROPIC:
        return None

    try:
        with open(prompt_file, 'r', encoding='utf-8') as f:
            prompt = f.read()

        client = Anthropic()
        message = client.messages.create(
            model="claude-opus-4-6",
            max_tokens=8000,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        response_text = message.content[0].text

        # Extract JSON from response
        json_match = re.search(r'\[.*\]', response_text, re.DOTALL)
        if json_match:
            json_text = json_match.group(0)
            try:
                results = json.loads(json_text)
                return results
            except:
                return None

        return None
    except Exception as e:
        print(f"    ERROR: {e}")
        return None


def apply_batch_results(batch_meta, results):
    """Apply results to files."""
    if not results:
        return 0

    import yaml

    updated = 0
    results_by_ref = {r.get('case_reference'): r for r in results if r.get('case_reference')}

    for file_info in batch_meta['files']:
        filepath = file_info['filepath']
        case_ref = file_info['case_reference']
        result = results_by_ref.get(case_ref)

        if not result:
            continue

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()

            if not content.startswith('---'):
                continue

            lines = content.split('\n')
            fm_end = -1
            for i in range(1, len(lines)):
                if lines[i].strip() == '---':
                    fm_end = i
                    break

            if fm_end == -1:
                continue

            fm_text = '\n'.join(lines[1:fm_end])
            body = '\n'.join(lines[fm_end+1:]).lstrip('\n')

            fm = yaml.safe_load(fm_text)
            if not fm:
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
            continue

    return updated


def main():
    print("=" * 70)
    print("Processing All Batches with Claude")
    print("=" * 70)

    if not HAS_ANTHROPIC:
        print("ERROR: anthropic module not available")
        return

    # Load batch summary
    summary_file = os.path.join(BATCH_DIR, "BATCHES_SUMMARY.json")
    if not os.path.exists(summary_file):
        print("ERROR: Summary file not found")
        return

    with open(summary_file, 'r', encoding='utf-8') as f:
        summary = json.load(f)

    total_batches = summary['total_batches']
    total_files = summary['total_files']

    print(f"\nProcessing {total_batches} batches ({total_files} files total)")
    print("=" * 70)

    total_updated = 0

    for batch_info in summary['batches']:
        batch_num = batch_info['batch']
        prompt_file = batch_info['prompt_file']
        meta_file = batch_info['meta_file']

        print(f"\n[{batch_num}/{total_batches}] Processing batch {batch_num}...")

        # Process batch
        print(f"  → Calling Claude API...")
        results = process_batch_with_claude(batch_num, prompt_file)

        if not results:
            print(f"  ✗ No results from Claude")
            continue

        # Load batch metadata
        with open(meta_file, 'r', encoding='utf-8') as f:
            batch_meta = json.load(f)

        # Apply results
        updated = apply_batch_results(batch_meta, results)
        total_updated += updated
        print(f"  ✓ Updated {updated}/{batch_meta['file_count']} files")

        # Save results for reference
        result_file = os.path.join(BATCH_DIR, f"batch_{batch_num:02d}_result.json")
        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)

        # Delay between batches
        if batch_num < total_batches:
            time.sleep(1)

    # Summary
    print("\n" + "=" * 70)
    print("COMPLETE")
    print("=" * 70)
    print(f"Total updated: {total_updated}/{total_files} files")
    print("=" * 70)


if __name__ == "__main__":
    main()
