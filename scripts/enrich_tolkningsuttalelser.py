#!/usr/bin/env python3
"""
Enrich structured tolkningsuttalelser with LLM-generated metadata.

Uses Claude Sonnet via Anthropic SDK to generate:
- summary, question_summary, conclusion_summary
- topics (from 26 valid hypergraph themes)
- concepts (from 71 valid hypergraph concepts)
- law_sections (verified/supplemented paragraph references)

Run after convert_sak10_to_structured.py or convert_sivilombudet_to_structured.py.

Usage:
  python scripts/enrich_tolkningsuttalelser.py data/tolkningsuttalelser/sak10/
  python scripts/enrich_tolkningsuttalelser.py data/tolkningsuttalelser/sivilombudet/
  python scripts/enrich_tolkningsuttalelser.py --dry-run data/tolkningsuttalelser/sak10/
  python scripts/enrich_tolkningsuttalelser.py --force data/tolkningsuttalelser/sak10/
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

import yaml

from conversion_utils import (
    VALID_CONCEPTS,
    VALID_TOPICS,
    _wrap_yaml_text,
)

# ---------------------------------------------------------------------------
# YAML frontmatter parser (same as build_hypergraph.py)
# ---------------------------------------------------------------------------

RE_FRONTMATTER_END = re.compile(r"^---\s*$", re.MULTILINE)


def parse_frontmatter(md_path: Path) -> tuple[dict | None, str]:
    """Parse YAML frontmatter from a markdown file.

    Returns (frontmatter_dict, body_text). Returns (None, '') on failure.
    """
    text = md_path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return None, ''
    m = RE_FRONTMATTER_END.search(text, 4)
    if m is None:
        return None, ''
    try:
        fm = yaml.safe_load(text[3:m.start()])
        body = text[m.end():].strip()
        return fm, body
    except yaml.YAMLError:
        return None, ''


# ---------------------------------------------------------------------------
# LLM prompt
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """Du er en juridisk assistent som analyserer norske tolkningsuttalelser om
plan- og bygningslovgivning. Du svarer alltid i gyldig JSON-format."""

USER_PROMPT_TEMPLATE = """Les denne tolkningsuttalelsen og generer følgende metadata:

1. **summary**: Konsis oppsummering av uttalelsen (2-3 setninger, maks 100 ord). Skriv på norsk.
2. **question_summary**: Hva var det rettslige spørsmålet? (1-2 setninger, norsk)
3. **conclusion_summary**: Hva var konklusjonen? (1-2 setninger, norsk)
4. **topics**: Velg 1-5 relevante temaer fra denne listen:
   {topics}
5. **concepts**: Velg 1-10 relevante begreper fra denne listen:
   {concepts}
6. **law_sections**: Liste over relevante lovparagrafer i formatet:
   - PBL: "pbl-XX-Y" (f.eks. "pbl-19-2", "pbl-29-4")
   - SAK10: "sak10-XX-Y" (f.eks. "sak10-12-2")
   - TEK17: "tek17-XX-Y" (f.eks. "tek17-8-1")

Svar KUN med et JSON-objekt (ingen markdown-kodeblokker):
{{"summary": "...", "question_summary": "...", "conclusion_summary": "...", "topics": [...], "concepts": [...], "law_sections": [...]}}

---

**Tittel:** {title}

**Uttalelse:**
{body}"""


def build_prompt(title: str, body: str) -> str:
    """Build the user prompt with the document content."""
    # Truncate body to ~8000 chars to stay within token limits
    if len(body) > 8000:
        body = body[:8000] + "\n\n[... tekst avkortet ...]"

    return USER_PROMPT_TEMPLATE.format(
        topics=", ".join(VALID_TOPICS),
        concepts=", ".join(VALID_CONCEPTS),
        title=title,
        body=body,
    )


# ---------------------------------------------------------------------------
# LLM call
# ---------------------------------------------------------------------------

def call_llm(title: str, body: str, client) -> dict | None:
    """Call Claude Sonnet and return parsed JSON response."""
    prompt = build_prompt(title, body)

    for attempt in range(4):
        try:
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            )

            text = response.content[0].text.strip()

            # Strip markdown code fences if present
            if text.startswith("```"):
                text = re.sub(r'^```(?:json)?\n?', '', text)
                text = re.sub(r'\n?```$', '', text)

            return json.loads(text)

        except json.JSONDecodeError as e:
            print(f"    JSON parse error (attempt {attempt+1}): {e}")
            if attempt < 3:
                time.sleep(2 ** attempt)
        except Exception as e:
            error_str = str(e)
            if "rate_limit" in error_str.lower() or "529" in error_str or "429" in error_str:
                wait = 2 ** (attempt + 1)
                print(f"    Rate limited, waiting {wait}s...")
                time.sleep(wait)
            else:
                print(f"    API error (attempt {attempt+1}): {e}")
                if attempt < 3:
                    time.sleep(2 ** attempt)

    return None


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_and_merge(existing_fm: dict, llm_result: dict) -> dict:
    """Validate LLM results and merge with existing frontmatter."""
    updated = dict(existing_fm)

    # Text fields — LLM overwrites heuristic values
    for key in ['summary', 'question_summary', 'conclusion_summary']:
        if key in llm_result and llm_result[key]:
            updated[key] = llm_result[key]

    # Topics — union of existing + LLM (validated against VALID_TOPICS)
    existing_topics = set(existing_fm.get('topics', []) or [])
    llm_topics = set(t for t in (llm_result.get('topics', []) or []) if t in VALID_TOPICS)
    updated['topics'] = sorted(existing_topics | llm_topics)

    # Concepts — LLM only (validated against VALID_CONCEPTS)
    llm_concepts = [c for c in (llm_result.get('concepts', []) or []) if c in VALID_CONCEPTS]
    updated['concepts'] = sorted(set(llm_concepts))

    # Law sections — union of existing + LLM
    existing_secs = set(existing_fm.get('law_sections', []) or [])
    llm_secs = set(llm_result.get('law_sections', []) or [])
    # Validate format: must match pbl-XX-Y, sak10-XX-Y, or tek17-XX-Y
    valid_sec_re = re.compile(r'^(pbl|sak10|tek17)-\d{1,2}-\d{1,2}$')
    validated_secs = {s for s in (existing_secs | llm_secs) if valid_sec_re.match(s)}
    updated['law_sections'] = sorted(validated_secs)

    updated['llm_enriched'] = True
    return updated


# ---------------------------------------------------------------------------
# File rewriter
# ---------------------------------------------------------------------------

def rewrite_file(md_path: Path, updated_fm: dict, body: str) -> None:
    """Rewrite a markdown file with updated frontmatter."""
    lines = ['---']

    # Preserve the exact field order from write_structured_file
    field_order = [
        'id', 'type', 'title', 'short_title', 'summary', 'question_summary',
        'conclusion_summary', 'topics', 'concepts', 'source_url', 'source_name',
        'date', 'last_verified', 'status', 'issuer', 'case_reference',
        'law_sections', 'related', 'llm_enriched',
    ]

    for key in field_order:
        if key not in updated_fm:
            continue
        val = updated_fm[key]

        if key in ('id', 'type', 'source_name', 'status', 'issuer'):
            lines.append(f'{key}: {val}')
        elif key in ('title', 'short_title'):
            escaped = str(val).replace('"', '\\"')
            lines.append(f'{key}: "{escaped}"')
        elif key in ('summary', 'question_summary', 'conclusion_summary'):
            lines.append(f'{key}: >')
            for chunk in _wrap_yaml_text(str(val)):
                lines.append(f'  {chunk}')
        elif key in ('topics', 'concepts', 'law_sections', 'related'):
            if val:
                lines.append(f'{key}:')
                for item in val:
                    lines.append(f'  - {item}')
            else:
                lines.append(f'{key}: []')
        elif key == 'source_url':
            lines.append(f'source_url: {val}')
        elif key in ('date', 'last_verified'):
            lines.append(f'{key}: "{val}"')
        elif key == 'case_reference':
            escaped = str(val).replace('"', '\\"')
            lines.append(f'case_reference: "{escaped}"')
        elif key == 'llm_enriched':
            lines.append(f'llm_enriched: true')

    lines.append('---')
    lines.append('')
    lines.append(body.strip())
    lines.append('')

    md_path.write_text('\n'.join(lines), encoding='utf-8')


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Enrich tolkningsuttalelser with LLM metadata")
    parser.add_argument("path", type=Path, help="Directory or file to enrich")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be changed without writing")
    parser.add_argument("--force", action="store_true", help="Re-enrich even if already enriched")
    args = parser.parse_args()

    # Check API key
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("ERROR: ANTHROPIC_API_KEY environment variable not set")
        sys.exit(1)

    # Import anthropic
    try:
        import anthropic
    except ImportError:
        print("ERROR: anthropic package not installed. Run: pip install anthropic")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)

    # Find files to process
    target = args.path.resolve()
    if target.is_file():
        md_files = [target]
    elif target.is_dir():
        md_files = sorted(target.rglob("*.md"))
    else:
        print(f"ERROR: {target} is not a file or directory")
        sys.exit(1)

    # Filter to only structured files (with frontmatter)
    to_process = []
    for md_path in md_files:
        fm, body = parse_frontmatter(md_path)
        if fm is None or fm.get("type") != "tolkningsuttalelse":
            continue
        if fm.get("llm_enriched") and not args.force:
            continue
        to_process.append((md_path, fm, body))

    total = len(to_process)
    if total == 0:
        print("No files need enrichment.")
        return

    print(f"Enriching {total} files with Claude Sonnet...")
    if args.dry_run:
        print("(DRY RUN — no files will be modified)\n")
    print()

    enriched = 0
    errors = 0

    for i, (md_path, fm, body) in enumerate(to_process, 1):
        title = fm.get("title", "")
        rel_path = md_path.relative_to(Path.cwd()) if md_path.is_relative_to(Path.cwd()) else md_path
        print(f"  [{i}/{total}] {rel_path}")

        llm_result = call_llm(title, body, client)
        if llm_result is None:
            print(f"    FAILED — skipping")
            errors += 1
            continue

        updated = validate_and_merge(fm, llm_result)

        if args.dry_run:
            print(f"    topics: {updated.get('topics', [])}")
            print(f"    concepts: {updated.get('concepts', [])}")
            print(f"    law_sections: {updated.get('law_sections', [])}")
            print(f"    summary: {updated.get('summary', '')[:80]}...")
        else:
            rewrite_file(md_path, updated, body)
            print(f"    OK — {len(updated.get('concepts', []))} concepts, {len(updated.get('topics', []))} topics")

        enriched += 1

        # Small delay to avoid rate limiting
        if i < total:
            time.sleep(0.5)

    print(f"\nDone: {enriched} enriched, {errors} errors")


if __name__ == "__main__":
    main()
