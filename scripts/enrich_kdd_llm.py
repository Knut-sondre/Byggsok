#!/usr/bin/env python3
"""
Smart document tagging for KDD tolkningsuttalelser.

Uses Claude Haiku to extract substantive metadata from each document,
distinguishing between "this document is ABOUT X" vs "document mentions X
in passing". Designed for precision over recall.

Key features:
- Substans-vurdering: only tags what the document substantively discusses
- QA-modus: compares LLM output with existing frontmatter, reports diffs
- Bokstav-resolusjon: resolves broad §§ (20-1, 4-1) to specific letters
- Cross-field identification: finds documents at the intersection of topics
- Pilot mode: run on N docs first, review, then scale

Usage:
  # Pilot run (20 docs, JSON report only — no file changes)
  python scripts/enrich_kdd_llm.py --pilot 20

  # Dry run on all docs (JSON report, no changes)
  python scripts/enrich_kdd_llm.py --dry-run

  # Apply changes
  python scripts/enrich_kdd_llm.py --apply

  # Single file
  python scripts/enrich_kdd_llm.py --file data/tolkningsuttalelser/kdd/2015-15-1439-2.md
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

import yaml

# Ensure scripts/ is on the path for conversion_utils
sys.path.insert(0, str(Path(__file__).parent))
from conversion_utils import VALID_TOPICS, VALID_CONCEPTS, _wrap_yaml_text

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

KDD_DIR = Path(__file__).parent.parent / "data" / "tolkningsuttalelser" / "kdd"

# Broad paragraphs that need letter-level classification
BOKSTAV_SECTIONS = {
    "pbl-20-1": {
        "a": "oppføring, tilbygg, påbygg, underbygg, plassering av bygning/konstruksjon/anlegg",
        "b": "vesentlig endring eller vesentlig reparasjon av tiltak",
        "c": "fasadeendring",
        "d": "bruksendring, vesentlig utvidelse/endring av drift",
        "e": "riving av tiltak",
        "f": "oppføring/endring/reparasjon av bygningstekniske installasjoner",
        "g": "oppdeling/sammenføyning av bruksenheter i boliger, annen ombygging",
        "h": "oppføring av innhegning mot veg",
        "i": "skilt- og reklameinnretninger",
        "j": "plassering av midlertidige bygninger/konstruksjoner/anlegg (≤ 2 år)",
        "k": "vesentlig terrenginngrep",
        "l": "anlegg av veg, parkeringsplass, landingsplass",
        "m": "opprettelse av ny grunneiendom, fradeling, matrikkeloperasjoner",
        "n": "hovedombygging (vesentlig endring/reparasjon likestilt med nybygg)",
    },
    "sak10-4-1": {
        "a": "frittliggende bygning ≤ 50 m² (ikke til beboelse)",
        "b": "tilbygg ≤ 15 m² (ikke selvstendig bruksenhet/bolig)",
        "c": "frittliggende byggverk jordbruk/skogbruk ≤ 15 m²",
        "d": "terrasser ≤ 1,0 m fra terreng",
        "e": "mindre tiltak i eksisterende byggverk (vegg, våtrom, ildsted etc.)",
        "f": "mindre tiltak utendørs (levegg, støttemur, gjerde, antenne, graving etc.)",
    },
    "sak10-4-3": {
        "a": "offentlige veganlegg (veglov)",
        "b": "vannkraftanlegg/vassdrag (konsesjon)",
        "c": "elektrisk energi/fjernvarme (energiloven)",
        "d": "fornybar energi til havs (havenergilova)",
        "e": "landbruksveier (skogbrukslova/jordlova)",
        "f": "flytende akvakulturanlegg (akvakulturloven)",
        "g": "steinbrudd/gruver/massetak (mineralloven)",
        "h": "gjerder/anlegg reindrift (reindriftsloven)",
    },
    "sak10-2-1": {
        "a": "oppføring/plassering/riving av bygning/konstruksjon/anlegg (pbl § 20-1 a, e, m)",
        "b": "endring av eksisterende byggverk (pbl § 20-1 b, c, d, f, g)",
    },
    "pbl-19-2": {},  # No letters, but flag for substans-vurdering
}

# Valid law_section format (with optional letter suffix)
VALID_LAW_RE = re.compile(
    r'^(pbl|sak10|tek17)-\d{1,2}[A-Za-z]?-\d{1,2}(?:-[a-z](?:\d)?)?$'
)

# ---------------------------------------------------------------------------
# YAML frontmatter parser
# ---------------------------------------------------------------------------

RE_FRONTMATTER_END = re.compile(r"^---\s*$", re.MULTILINE)


def parse_frontmatter(md_path: Path) -> tuple[dict | None, str]:
    """Parse YAML frontmatter from markdown file."""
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
# LLM prompt — the core of smart tagging
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """Du er en juridisk ekspert som analyserer norske tolkningsuttalelser om
plan- og bygningslovgivning. Du skal identifisere hva dokumentet SUBSTANSIELT
handler om — ikke bare hva som NEVNES i forbifarten.

VIKTIG DISTINKSJON:
- «Substansielt drøftet» = dokumentet tar rettslig stilling til dette,
  analyserer det, eller gir en konklusjon om det. DETTE SKAL TAGGES.
- «Nevnt i forbifarten» = dokumentet refererer til dette som kontekst,
  bakgrunn, eller i en opplisting uten analyse. DETTE SKAL IKKE TAGGES.

Svar alltid i gyldig JSON-format, ingen markdown-kodeblokker."""

USER_PROMPT_TEMPLATE = """Analyser dette KDD-dokumentet og generer metadata.

EKSISTERENDE FRONTMATTER:
- law_sections: {existing_law_sections}
- topics: {existing_topics}

BOKSTAVSPESIFIKKE PARAGRAFER (for brede §§):
{bokstav_context}

GYLDIG TOPICS-TAKSONOMI (velg KUN fra denne listen):
{valid_topics}

OPPGAVE — svar med JSON-objekt med disse feltene:

1. "law_sections_substantive": Liste over §§ som dokumentet SUBSTANSIELT
   drøfter eller tar rettslig stilling til. Format: "pbl-20-1", "sak10-4-1" etc.
   For brede §§ med bokstaver (se over), BRUK ALLTID bokstav-form
   (f.eks. "pbl-20-1-d" ikke "pbl-20-1") når dokumentet handler om en
   spesifikk bokstav.

2. "law_sections_mentioned": Liste over §§ som bare NEVNES i forbifarten
   (som kontekst, bakgrunn, opplisting). Disse skal IKKE brukes som tags.

3. "qa_existing": Kvalitetskontroll av eksisterende tags:
   {{
     "correct": ["pbl-20-1-d"],  // eksisterende tags som er riktige
     "wrong": ["sak10-2-1"],     // eksisterende tags som bør fjernes
     "missing": ["pbl-31-6"]     // §§ LLM fant men frontmatter mangler
   }}

4. "topics": 1-4 temaer fra taksonomien over som dokumentet substansielt
   handler om. ALDRI mer enn 4. Bare temaer dokumentet faktisk drøfter.

5. "concepts": 2-6 juridiske konsepter/nøkkelbegreper dokumentet drøfter.
   Bruk norsk, kebab-case (f.eks. "bruksendring", "passivitet",
   "forholdsmessighet", "nabovarsel"). Frie verdier, men vær presis.

6. "cross_fields": Hvis dokumentet drøfter skjæringspunktet mellom to
   rettsinstitutt, angi dem (f.eks. ["bruksendring", "tekniske-krav"]).
   Tom liste hvis ikke aktuelt.

7. "summary": 1-2 setninger om dokumentets hovedkonklusjon. Norsk.
   Fokuser på den rettslige konklusjonen, ikke prosessuell kontekst.

8. "question_summary": Hva var det rettslige spørsmålet? 1-2 setninger.

9. "conclusion_summary": Hva var hovedkonklusjonen? 1-2 setninger.

---

**Tittel:** {title}

**Dokumenttekst:**
{body}"""


def build_bokstav_context() -> str:
    """Build human-readable context about letter-subdivided paragraphs."""
    lines = []
    for section, letters in BOKSTAV_SECTIONS.items():
        if not letters:
            continue
        lines.append(f"\n§ {section}:")
        for letter, desc in letters.items():
            lines.append(f"  {section}-{letter}: {desc}")
    return "\n".join(lines)


def build_prompt(title: str, body: str, existing_fm: dict) -> str:
    """Build the user prompt with document content and existing metadata."""
    # Truncate body to ~10k chars (more than old script's 8k)
    if len(body) > 10000:
        body = body[:10000] + "\n\n[... tekst avkortet ...]"

    existing_law = existing_fm.get('law_sections', []) or []
    existing_topics = existing_fm.get('topics', []) or []

    return USER_PROMPT_TEMPLATE.format(
        existing_law_sections=json.dumps(existing_law),
        existing_topics=json.dumps(existing_topics),
        bokstav_context=build_bokstav_context(),
        valid_topics=", ".join(VALID_TOPICS),
        title=title,
        body=body,
    )


# ---------------------------------------------------------------------------
# LLM call
# ---------------------------------------------------------------------------

def call_llm(title: str, body: str, existing_fm: dict, client) -> dict | None:
    """Call Claude Haiku and return parsed JSON response."""
    prompt = build_prompt(title, body, existing_fm)

    for attempt in range(4):
        try:
            response = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=2048,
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
                wait = 2 ** (attempt + 2)
                print(f"    Rate limited, waiting {wait}s...")
                time.sleep(wait)
            else:
                print(f"    API error (attempt {attempt+1}): {e}")
                if attempt < 3:
                    time.sleep(2 ** attempt)

    return None


# ---------------------------------------------------------------------------
# Validation and QA report
# ---------------------------------------------------------------------------

def validate_law_section(s: str) -> bool:
    """Check if a law_section string is valid format."""
    return bool(VALID_LAW_RE.match(s))


def analyze_result(existing_fm: dict, llm_result: dict) -> dict:
    """Analyze LLM result vs existing frontmatter. Return QA report."""
    existing_secs = set(existing_fm.get('law_sections', []) or [])
    substantive = set(llm_result.get('law_sections_substantive', []) or [])
    mentioned = set(llm_result.get('law_sections_mentioned', []) or [])

    # Filter to valid format
    substantive = {s for s in substantive if validate_law_section(s)}
    mentioned = {s for s in mentioned if validate_law_section(s)}

    # QA analysis
    qa = {
        "existing_correct": sorted(existing_secs & substantive),
        "existing_wrong": sorted(existing_secs - substantive - mentioned),
        "existing_only_mentioned": sorted(existing_secs & mentioned),
        "missing_substantive": sorted(substantive - existing_secs),
        "new_law_sections": sorted(substantive),
    }

    # Topics analysis
    existing_topics = set(existing_fm.get('topics', []) or [])
    new_topics = set(t for t in (llm_result.get('topics', []) or [])
                     if t in VALID_TOPICS)
    qa["topics_added"] = sorted(new_topics - existing_topics)
    qa["topics_removed"] = sorted(existing_topics - new_topics)
    qa["topics_kept"] = sorted(existing_topics & new_topics)
    qa["new_topics"] = sorted(new_topics)

    return qa


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------

def format_report_entry(filepath: str, existing_fm: dict, llm_result: dict,
                        qa: dict) -> dict:
    """Format a single document's analysis for the JSON report."""
    return {
        "file": filepath,
        "id": existing_fm.get("id", ""),
        "title": existing_fm.get("title", ""),
        "existing_law_sections": existing_fm.get("law_sections", []),
        "existing_topics": existing_fm.get("topics", []),
        "llm_result": {
            "law_sections_substantive": llm_result.get("law_sections_substantive", []),
            "law_sections_mentioned": llm_result.get("law_sections_mentioned", []),
            "topics": llm_result.get("topics", []),
            "concepts": llm_result.get("concepts", []),
            "cross_fields": llm_result.get("cross_fields", []),
            "summary": llm_result.get("summary", ""),
            "question_summary": llm_result.get("question_summary", ""),
            "conclusion_summary": llm_result.get("conclusion_summary", ""),
        },
        "qa": qa,
        "changes": {
            "law_sections_changed": qa["new_law_sections"] != sorted(
                existing_fm.get("law_sections", []) or []),
            "topics_changed": qa["new_topics"] != sorted(
                existing_fm.get("topics", []) or []),
            "has_wrong_tags": len(qa.get("existing_wrong", [])) > 0
                or len(qa.get("existing_only_mentioned", [])) > 0,
        },
    }


# ---------------------------------------------------------------------------
# File writer (apply mode)
# ---------------------------------------------------------------------------

def apply_changes(md_path: Path, existing_fm: dict, body: str,
                  llm_result: dict, qa: dict) -> None:
    """Write updated frontmatter to file."""
    updated = dict(existing_fm)

    # Replace law_sections with substantive only
    updated['law_sections'] = qa['new_law_sections']

    # Replace topics with LLM's curated list
    updated['topics'] = qa['new_topics']

    # Update text fields if LLM provided better ones
    for key in ['summary', 'question_summary', 'conclusion_summary']:
        val = llm_result.get(key, '')
        if val and len(val) > 20:
            # Only overwrite if existing is empty or low quality
            existing_val = str(existing_fm.get(key, '') or '')
            if (not existing_val
                    or existing_val.startswith('Opprinnelig utgitt av')
                    or existing_val.startswith('#')
                    or len(existing_val) < 20):
                updated[key] = val

    # Add concepts if provided
    concepts = llm_result.get('concepts', [])
    if concepts:
        updated['concepts'] = sorted(set(concepts))

    # Mark as smart-enriched
    updated['smart_enriched'] = True

    # Write file
    _rewrite_file(md_path, updated, body)


def _rewrite_file(md_path: Path, fm: dict, body: str) -> None:
    """Rewrite markdown file with updated frontmatter."""
    lines = ['---']

    field_order = [
        'id', 'type', 'title', 'summary', 'question_summary',
        'conclusion_summary', 'topics', 'concepts', 'source_url',
        'source_name', 'date', 'last_verified', 'status', 'issuer',
        'case_reference', 'law_sections', 'related', 'conclusions',
        'smart_enriched',
    ]

    for key in field_order:
        if key not in fm:
            continue
        val = fm[key]

        if key in ('id', 'type', 'source_name', 'status', 'issuer'):
            lines.append(f'{key}: {val}')
        elif key in ('title',):
            escaped = str(val).replace('"', '\\"')
            lines.append(f'{key}: "{escaped}"')
        elif key in ('summary', 'question_summary', 'conclusion_summary'):
            if val:
                lines.append(f'{key}: >')
                for chunk in _wrap_yaml_text(str(val)):
                    lines.append(f'  {chunk}')
            else:
                lines.append(f"{key}: ''")
        elif key in ('topics', 'concepts', 'law_sections', 'related', 'conclusions'):
            if val and isinstance(val, list):
                lines.append(f'{key}:')
                for item in val:
                    if isinstance(item, str) and len(item) > 70:
                        escaped = item.replace("'", "''")
                        lines.append(f"  - '{escaped}'")
                    else:
                        escaped = str(item).replace("'", "''")
                        lines.append(f"  - '{escaped}'" if ":" in str(item) or '"' in str(item) else f"  - {item}")
            else:
                lines.append(f'{key}: []')
        elif key == 'source_url':
            lines.append(f'source_url: {val}')
        elif key in ('date', 'last_verified'):
            lines.append(f'{key}: "{val}"')
        elif key == 'case_reference':
            escaped = str(val).replace('"', '\\"')
            lines.append(f'case_reference: "{escaped}"')
        elif key == 'smart_enriched':
            lines.append('smart_enriched: true')

    # Add any remaining keys not in field_order
    for key, val in fm.items():
        if key not in field_order and key != 'short_title' and key != 'llm_enriched':
            lines.append(f'{key}: {json.dumps(val, ensure_ascii=False)}')

    lines.append('---')
    lines.append('')
    lines.append(body.strip())
    lines.append('')

    md_path.write_text('\n'.join(lines), encoding='utf-8')


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Smart document tagging for KDD tolkningsuttalelser")
    parser.add_argument("--pilot", type=int, metavar="N",
                        help="Run on first N docs only (report, no changes)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Analyze all docs, generate report, no changes")
    parser.add_argument("--apply", action="store_true",
                        help="Apply changes to files")
    parser.add_argument("--file", type=Path,
                        help="Process a single file")
    parser.add_argument("--output", type=Path, default=Path("smart_tagging_report.json"),
                        help="Output report path (default: smart_tagging_report.json)")
    args = parser.parse_args()

    if not args.pilot and not args.dry_run and not args.apply and not args.file:
        parser.error("Specify --pilot N, --dry-run, --apply, or --file")

    # Check API key
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("ERROR: ANTHROPIC_API_KEY environment variable not set")
        sys.exit(1)

    try:
        import anthropic
    except ImportError:
        print("ERROR: pip install anthropic")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)

    # Find files
    if args.file:
        md_files = [args.file.resolve()]
    else:
        md_files = sorted(KDD_DIR.rglob("*.md"))

    if args.pilot:
        md_files = md_files[:args.pilot]

    print(f"Processing {len(md_files)} files...")
    should_apply = args.apply and not args.pilot

    report = []
    stats = {
        "total": len(md_files),
        "processed": 0,
        "errors": 0,
        "law_sections_changed": 0,
        "topics_changed": 0,
        "wrong_tags_found": 0,
    }

    for i, md_path in enumerate(md_files):
        print(f"\n[{i+1}/{len(md_files)}] {md_path.name}")

        fm, body = parse_frontmatter(md_path)
        if fm is None:
            print("  SKIP: no frontmatter")
            stats["errors"] += 1
            continue

        # Call LLM
        title = fm.get('title', md_path.stem)
        llm_result = call_llm(title, body, fm, client)
        if llm_result is None:
            print("  ERROR: LLM call failed")
            stats["errors"] += 1
            continue

        # Analyze
        qa = analyze_result(fm, llm_result)
        entry = format_report_entry(str(md_path.name), fm, llm_result, qa)
        report.append(entry)

        # Stats
        stats["processed"] += 1
        if entry["changes"]["law_sections_changed"]:
            stats["law_sections_changed"] += 1
        if entry["changes"]["topics_changed"]:
            stats["topics_changed"] += 1
        if entry["changes"]["has_wrong_tags"]:
            stats["wrong_tags_found"] += 1

        # Print brief QA summary
        if qa["missing_substantive"]:
            print(f"  + Missing: {qa['missing_substantive']}")
        if qa["existing_wrong"]:
            print(f"  - Wrong: {qa['existing_wrong']}")
        if qa["existing_only_mentioned"]:
            print(f"  ~ Only mentioned: {qa['existing_only_mentioned']}")
        if qa["topics_added"]:
            print(f"  + Topics added: {qa['topics_added']}")
        if qa["topics_removed"]:
            print(f"  - Topics removed: {qa['topics_removed']}")

        # Apply if requested
        if should_apply:
            apply_changes(md_path, fm, body, llm_result, qa)
            print("  ✓ Applied")

        # Brief pause to be nice to rate limits
        if i < len(md_files) - 1:
            time.sleep(0.5)

    # Write report
    output = {
        "stats": stats,
        "entries": report,
    }
    args.output.write_text(json.dumps(output, indent=2, ensure_ascii=False),
                           encoding="utf-8")
    print(f"\n{'='*60}")
    print(f"Report written to {args.output}")
    print(f"Stats: {json.dumps(stats, indent=2)}")

    # Print summary of worst offenders
    if report:
        wrong = [e for e in report if e["changes"]["has_wrong_tags"]]
        if wrong:
            print(f"\nDocuments with wrong/only-mentioned tags ({len(wrong)}):")
            for e in wrong[:10]:
                qa = e["qa"]
                wrongs = qa.get("existing_wrong", []) + qa.get("existing_only_mentioned", [])
                print(f"  {e['file']}: {wrongs}")


if __name__ == "__main__":
    main()
