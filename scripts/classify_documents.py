"""LLM-klassifisering av Eckhoff-kilder for forbedrede §-koblinger.

Leser rettspraksis, forarbeider, rundskriv og sivilombudet-uttalelser og ber
Claude Sonnet om å identifisere presise §-referanser, temaer/begreper og
rettslige konklusjoner. Oppdaterer frontmatter med forbedret metadata (bare med --write).

Bruk:
    python scripts/classify_documents.py                       # dry-run, alle typer
    python scripts/classify_documents.py --type rettspraksis   # bare dommer
    python scripts/classify_documents.py --type sivilombudet   # batch 2
    python scripts/classify_documents.py --file data/rettspraksis/hr-2020-1353-a.md
    python scripts/classify_documents.py --write               # skriv til disk
    python scripts/classify_documents.py --write --rebuild     # skriv + rebuild
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import yaml

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).parent.parent
SCRIPTS_DIR = Path(__file__).parent
sys.path.insert(0, str(BASE_DIR))

# Import from existing modules
from scripts.build_hypergraph import (
    KNOWN_CONCEPTS,
    THEME_REGEX,
    _extract_document_section_refs,
    _parse_frontmatter,
    is_valid_section,
)
from byggsok.classifier import build_section_context

# ---------------------------------------------------------------------------
# Document type → directory mappings
# ---------------------------------------------------------------------------
DOC_TYPE_DIRS: dict[str, list[Path]] = {
    "rettspraksis": [BASE_DIR / "data" / "rettspraksis"],
    "forarbeid": [BASE_DIR / "data" / "forarbeider"],
    "rundskriv": [BASE_DIR / "data" / "rundskriv"],
    "sivilombudet": [BASE_DIR / "data" / "tolkningsuttalelser" / "sivilombudet"],
    "kdd": [BASE_DIR / "data" / "tolkningsuttalelser" / "kdd"],
}

# Whether a doc type uses recursive directory scanning (subdirs per theme)
RECURSIVE_SCAN_TYPES = frozenset(["sivilombudet", "kdd"])

# Frontmatter types that should be processed
TARGET_TYPES = frozenset(["rettspraksis", "forarbeid", "rundskriv", "tolkningsuttalelse"])

# Doc-to-doc cross-reference pattern (e.g. "ot-prp-32-...", "prop-169-...")
RE_CROSS_DOC = re.compile(
    r"^(?:ot-prp|prop|hr-|rt-|la-|lb-|lc-|ld-|le-|lf-|lg-|kdd-|h-|t-|spr-)",
    re.IGNORECASE,
)

# Valid "pbl-XX-Y" section reference pattern (for related field)
RE_SECTION_REF = re.compile(r"^(?:pbl|sak10|tek17)-\d+(?:-\d+)+$")

# Chapter reference pattern
RE_CHAPTER_REF = re.compile(r"^(?:pbl|sak10|tek17)-kap\d+$")

# ---------------------------------------------------------------------------
# Build the combined topics list (themes + concepts, deduplicated)
# ---------------------------------------------------------------------------

def _build_topics_list() -> str:
    """Build formatted list of valid themes and concepts for the prompt."""
    themes = sorted(THEME_REGEX.keys())
    concepts = sorted(KNOWN_CONCEPTS.keys())
    lines = ["Gyldige temaer (tema:X):"]
    lines += [f"  {t}" for t in themes]
    lines += ["", "Gyldige begreper (begrep:X):"]
    lines += [f"  {c}" for c in concepts]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# System prompt for document classification
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """\
Du er juridisk ekspert på norsk plan- og bygningsrett.
Du skal analysere juridiske dokumenter (rettspraksis, forarbeider, rundskriv, tolkningsuttalelser)
og identifisere:
1. Hvilke lovparagrafer dokumentet er SENTRALT relevant for
2. Relevante temaer og begreper fra fastsatte lister
3. Dokumentets rettslige konklusjoner (ratio decidendi / tolkningsbidrag)

VIKTIG — skille mellom "sentralt relevant" og "nevnt":
- Rettspraksis: §§ som RETTEN ANVENDER i ratio decidendi (ikke bare nevnt i saksforhold)
- Forarbeider: §§ som LOVGIVER FORKLARER viljen bak (ikke bare sitert)
- Rundskriv: §§ som DEPARTEMENTET VEILEDER OM (ikke bare referert til)
- Tolkningsuttalelse (Sivilombudet): §§ som OMBUDET KRITISERER forvaltningens anvendelse av,
  eller vurderer direkte — ikke alle §§ som er referert i saksbakgrunnen
- Tolkningsuttalelse (KDD): §§ som DEPARTEMENTET TOLKER på forespørsel —
  fokuser på §§ som er SENTRALT TEMA for uttalelsen, ikke bare nevnt i kontekst

PBL/SAK10/TEK17-disambiguering:
- "§ 4-1" alene → PBL § 4-1 (ikke SAK10 § 4-1)
- Eksplisitt "SAK10 § 4-1" eller "byggteknisk forskrift § 4-1" → sak10§4-1
- "TEK17 §" eller "teknisk forskrift §" → tek17§X
- Dobbeltsjekk: kapittelstrukturen i §-listen avgjør

Seksjons-ID-format i JSON-output:
- PBL: "pbl-20-1" (for pbl. § 20-1)
- SAK10: "sak10-4-1" (for SAK10 § 4-1)
- TEK17: "tek17-12-2" (for TEK17 § 12-2)
- Kapittel: "pbl-kap20" (for PBL kap. 20)

GYLDIGE PARAGRAFER:
{section_list}

GYLDIGE TEMAER OG BEGREPER:
{topics_list}

Svar ALLTID med gyldig JSON (ingen markdown-kodeblokk, bare JSON):
{{
  "sections": [
    {{"id": "pbl-20-1", "relevance": "primary"}},
    {{"id": "sak10-6-2", "relevance": "secondary"}}
  ],
  "chapter_refs": ["pbl-kap20"],
  "topics": ["bruksendring", "soknadsplikt"],
  "conclusions": [
    "Terskelen for bruksendring er lav — enhver endring som skaper myndighetsvurdering er søknadspliktig."
  ],
  "reasoning": "Kort forklaring av valgte seksjoner og temaer."
}}

Regler:
- sections: Maks 10, sorter etter relevans (primary > secondary > tertiary)
- chapter_refs: Bare kapittelreferanser (pbl-kapX, sak10-kapX, tek17-kapX) — bare hvis KUN kapittel er relevant
- topics: 2-6 elementer fra de gyldige listene ovenfor
- conclusions: 1-3 presise rettslige konklusjoner, norsk
- reasoning: 2-4 setninger
"""


def _build_system_prompt() -> str:
    section_list = build_section_context()
    topics_list = _build_topics_list()
    return SYSTEM_PROMPT.format(section_list=section_list, topics_list=topics_list)


# ---------------------------------------------------------------------------
# Parse LLM response
# ---------------------------------------------------------------------------

def _parse_llm_response(text: str) -> dict | None:
    """Parse JSON response from LLM. Returns None on failure."""
    text = text.strip()
    # Strip markdown code fences if present
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
        text = text.strip()

    # Find outermost JSON object
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        return None

    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError as e:
        print(f"  JSON parse error: {e}", file=sys.stderr)
        return None


def _validate_section_id(section_id: str) -> str | None:
    """Validate and normalise a section ID like 'pbl-20-1' → 'pbl-20-1'.

    Returns None if invalid.
    """
    # Must match law-chapter-section pattern
    for law in ("pbl", "sak10", "tek17"):
        if section_id.startswith(f"{law}-"):
            suffix = section_id[len(law) + 1:]
            if is_valid_section(law, suffix):
                return section_id
    return None


def _validate_topic(topic: str) -> bool:
    """Check if topic is in THEME_REGEX or KNOWN_CONCEPTS."""
    return topic in THEME_REGEX or topic in KNOWN_CONCEPTS


def _validate_and_process_llm_output(
    data: dict,
    body_text: str,
    existing_related: list[str],
) -> dict:
    """Validate LLM output and merge with regex cross-checks.

    Returns dict with keys:
      - sections: list of validated section IDs (pbl-20-1 format)
      - chapter_refs: list of chapter refs (pbl-kap20 format)
      - topics: list of validated topic strings
      - conclusions: list of conclusion strings
      - regex_sections: sections found by regex (for cross-check reporting)
      - cross_doc_refs: doc-to-doc refs from existing related (preserved)
    """
    # 1. Validate sections
    raw_sections = data.get("sections", [])
    validated_sections = []
    for s in raw_sections:
        if isinstance(s, dict):
            sid = s.get("id", "")
        elif isinstance(s, str):
            sid = s
        else:
            continue
        v = _validate_section_id(sid)
        if v and v not in validated_sections:
            validated_sections.append(v)

    # 2. Validate chapter refs
    raw_chapters = data.get("chapter_refs", [])
    validated_chapters = []
    for ref in raw_chapters:
        if isinstance(ref, str) and RE_CHAPTER_REF.match(ref):
            validated_chapters.append(ref)

    # 3. Validate topics
    raw_topics = data.get("topics", [])
    validated_topics = []
    for t in raw_topics:
        if isinstance(t, str) and _validate_topic(t):
            validated_topics.append(t)

    # 4. Conclusions
    conclusions = [c for c in data.get("conclusions", []) if isinstance(c, str) and c.strip()]

    # 5. Regex cross-check from body text
    regex_refs = _extract_document_section_refs(body_text)
    # Convert node IDs (lov:pbl§20-1) to related format (pbl-20-1)
    regex_sections_fmt = []
    for ref in regex_refs:
        # "lov:pbl§20-1" → "pbl-20-1"
        m = re.match(r"lov:(\w+)§(.+)", ref)
        if m:
            regex_sections_fmt.append(f"{m.group(1)}-{m.group(2)}")

    # 6. Preserve doc-to-doc cross-references from existing related
    cross_doc_refs = [
        r for r in existing_related
        if RE_CROSS_DOC.match(r) and not RE_SECTION_REF.match(r) and not RE_CHAPTER_REF.match(r)
    ]

    return {
        "sections": validated_sections,
        "chapter_refs": validated_chapters,
        "topics": validated_topics,
        "conclusions": conclusions,
        "regex_sections": regex_sections_fmt,
        "cross_doc_refs": cross_doc_refs,
    }


# ---------------------------------------------------------------------------
# Frontmatter writing
# ---------------------------------------------------------------------------

def _write_frontmatter(md_path: Path, fm: dict, body: str) -> None:
    """Write updated frontmatter back to the markdown file."""
    # Dump YAML with proper formatting
    fm_yaml = yaml.dump(
        fm,
        allow_unicode=True,
        default_flow_style=False,
        sort_keys=False,
        width=120,
    )
    new_content = f"---\n{fm_yaml}---\n{body}"
    md_path.write_text(new_content, encoding="utf-8")


def _update_frontmatter(
    fm: dict,
    validated: dict,
    doc_type: str,
) -> tuple[dict, list[str]]:
    """Build updated frontmatter with LLM-enriched metadata.

    Returns (updated_fm, change_log).
    """
    changes = []
    updated = dict(fm)

    # Build new related list:
    # 1. LLM-identified sections (primary first)
    # 2. LLM-identified chapter refs (only if no specific §§ found)
    # 3. Preserved doc-to-doc cross-refs

    new_section_refs = validated["sections"]
    chapter_refs = validated["chapter_refs"]

    # Include chapter refs only if LLM found no specific sections
    if new_section_refs:
        new_related = list(new_section_refs)
    else:
        new_related = list(chapter_refs)

    # Append preserved cross-doc refs
    for ref in validated["cross_doc_refs"]:
        if ref not in new_related:
            new_related.append(ref)

    old_related = fm.get("related", []) or []
    if set(new_related) != set(old_related):
        changes.append(
            f"related: {old_related} → {new_related}"
        )
        updated["related"] = new_related

    # Update topics (merge, validate)
    old_topics = fm.get("topics", []) or []
    new_topics = list(dict.fromkeys(list(old_topics) + validated["topics"]))  # preserve order, deduplicate
    if set(new_topics) != set(old_topics):
        changes.append(f"topics: added {[t for t in new_topics if t not in old_topics]}")
        updated["topics"] = new_topics

    # Add conclusions if we got them
    if validated["conclusions"]:
        old_conclusions = fm.get("conclusions", []) or []
        if validated["conclusions"] != old_conclusions:
            changes.append(f"conclusions: {len(validated['conclusions'])} new")
            updated["conclusions"] = validated["conclusions"]

    return updated, changes


# ---------------------------------------------------------------------------
# Classify a single document
# ---------------------------------------------------------------------------

def classify_document(
    md_path: Path,
    client,
    system_prompt: str,
    model: str = "claude-sonnet-4-6-20250514",
    verbose: bool = False,
) -> dict | None:
    """Classify a single document and return result dict.

    Returns None if document cannot be processed.
    """
    fm = _parse_frontmatter(md_path)
    if fm is None:
        print(f"  SKIP: No frontmatter in {md_path.name}", file=sys.stderr)
        return None

    doc_type = fm.get("type", "")
    if doc_type not in TARGET_TYPES:
        print(f"  SKIP: type={doc_type!r} not in target types", file=sys.stderr)
        return None

    # For tolkningsuttalelse, use law_sections as existing_related fallback
    existing_related = fm.get("related", []) or []
    if doc_type == "tolkningsuttalelse" and not existing_related:
        # Migrate law_sections → related as reference point
        law_sections = fm.get("law_sections", []) or []
        existing_related = list(law_sections)

    # Read body
    text = md_path.read_text(encoding="utf-8")
    fm_end_match = re.search(r"^\-\-\-\s*$", text[3:], re.MULTILINE)
    if fm_end_match:
        body = text[3 + fm_end_match.end():]
    else:
        body = ""

    # Prepare user message
    doc_label = fm.get("title", md_path.stem)
    doc_summary = fm.get("summary", "")

    user_msg = f"""Dokument: {doc_label}
Type: {doc_type}
ID: {fm.get("id", md_path.stem)}

Eksisterende related-felt: {existing_related}

--- Dokumentinnhold ---
{body[:6000]}
"""

    # Call API
    try:
        response = client.messages.create(
            model=model,
            max_tokens=1000,
            system=system_prompt,
            messages=[{"role": "user", "content": user_msg}],
        )
    except Exception as e:
        print(f"  API error for {md_path.name}: {e}", file=sys.stderr)
        return None

    raw_text = response.content[0].text if response.content else ""
    if verbose:
        print(f"  Raw LLM response:\n{raw_text}\n")

    data = _parse_llm_response(raw_text)
    if data is None:
        print(f"  Could not parse LLM response for {md_path.name}", file=sys.stderr)
        return None

    validated = _validate_and_process_llm_output(data, body, existing_related)
    updated_fm, changes = _update_frontmatter(fm, validated, doc_type)

    return {
        "md_path": md_path,
        "fm": fm,
        "updated_fm": updated_fm,
        "body": body,
        "changes": changes,
        "validated": validated,
        "reasoning": data.get("reasoning", ""),
        "usage": response.usage,
    }


# ---------------------------------------------------------------------------
# Collect target files
# ---------------------------------------------------------------------------

def collect_files(
    doc_type: str | None = None,
    specific_file: Path | None = None,
) -> list[Path]:
    """Collect markdown files to process."""
    if specific_file:
        return [specific_file]

    files = []
    dirs_to_scan = {}
    if doc_type:
        if doc_type in DOC_TYPE_DIRS:
            dirs_to_scan = {doc_type: DOC_TYPE_DIRS[doc_type]}
        else:
            print(f"Unknown type: {doc_type}. Valid: {list(DOC_TYPE_DIRS)}", file=sys.stderr)
            sys.exit(1)
    else:
        dirs_to_scan = DOC_TYPE_DIRS

    for dtype, dirs in dirs_to_scan.items():
        recursive = dtype in RECURSIVE_SCAN_TYPES
        for d in dirs:
            if d.exists():
                if recursive:
                    files.extend(sorted(d.rglob("*.md")))
                else:
                    files.extend(sorted(d.glob("*.md")))

    # Filter out _index files and non-target types
    result = []
    for f in files:
        if f.name.startswith("_"):
            continue
        fm = _parse_frontmatter(f)
        if fm and fm.get("type") in TARGET_TYPES:
            result.append(f)

    return result


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="LLM-klassifisering av Eckhoff-dokumenter")
    parser.add_argument("--type", choices=["rettspraksis", "forarbeid", "rundskriv", "sivilombudet", "kdd"],
                        help="Kjør bare for én dokumenttype")
    parser.add_argument("--file", type=Path,
                        help="Klassifiser ett spesifikt dokument")
    parser.add_argument("--write", action="store_true",
                        help="Skriv endringer til disk (uten: dry-run)")
    parser.add_argument("--rebuild", action="store_true",
                        help="Kjør build_hypergraph.py etter skriving")
    parser.add_argument("--model", default="claude-sonnet-4-6-20250514",
                        help="Anthropic-modell å bruke")
    parser.add_argument("--verbose", action="store_true",
                        help="Vis rå LLM-svar")
    parser.add_argument("--delay", type=float, default=0.5,
                        help="Forsinkelse mellom API-kall (sekunder)")
    args = parser.parse_args()

    # Import Anthropic
    try:
        import anthropic
    except ImportError:
        print("ERROR: 'anthropic' er ikke installert. Kjør: pip install anthropic", file=sys.stderr)
        sys.exit(1)

    import os
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("ERROR: ANTHROPIC_API_KEY er ikke satt.", file=sys.stderr)
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)
    system_prompt = _build_system_prompt()

    # Collect files
    files = collect_files(args.type, args.file)
    if not files:
        print("Ingen filer funnet.", file=sys.stderr)
        sys.exit(1)

    print(f"{'DRY-RUN' if not args.write else 'SKRIVING'}: {len(files)} dokumenter")
    print(f"Modell: {args.model}\n")

    # Process each file
    results = []
    total_input_tokens = 0
    total_output_tokens = 0

    for i, md_path in enumerate(files, 1):
        rel_path = md_path.relative_to(BASE_DIR)
        print(f"[{i}/{len(files)}] {rel_path}")

        result = classify_document(
            md_path, client, system_prompt,
            model=args.model, verbose=args.verbose,
        )
        if result is None:
            print(f"  → FEILET\n")
            continue

        results.append(result)
        changes = result["changes"]
        validated = result["validated"]

        # Report findings
        print(f"  §§ fra LLM:   {result['validated']['sections']}")
        print(f"  §§ fra regex: {result['validated']['regex_sections']}")

        # Warn about discrepancies
        llm_set = set(result["validated"]["sections"])
        regex_set = set(result["validated"]["regex_sections"])
        only_regex = regex_set - llm_set
        if only_regex:
            print(f"  ⚠ Regex fant §§ LLM ikke nevnte: {sorted(only_regex)}")

        print(f"  Temaer:       {validated['topics']}")
        if validated["conclusions"]:
            print(f"  Konklusjon:   {validated['conclusions'][0][:80]}...")
        if result["reasoning"]:
            print(f"  Reasoning:    {result['reasoning'][:100]}...")

        if changes:
            print(f"  Endringer:")
            for c in changes:
                print(f"    - {c}")
        else:
            print(f"  Ingen endringer nødvendig")

        # Track tokens
        if result["usage"]:
            total_input_tokens += result["usage"].input_tokens
            total_output_tokens += result["usage"].output_tokens

        # Write if requested
        if args.write and changes:
            _write_frontmatter(md_path, result["updated_fm"], result["body"])
            print(f"  ✓ Skrevet")

        print()

        # Rate limiting
        if i < len(files):
            time.sleep(args.delay)

    # Summary
    print("=" * 60)
    print(f"Behandlet: {len(results)}/{len(files)} dokumenter")
    changed = sum(1 for r in results if r["changes"])
    print(f"Med endringer: {changed}")
    print(f"Tokens: {total_input_tokens} inn / {total_output_tokens} ut")

    # Estimated cost (Sonnet 4.6: $3/$15 per 1M tokens)
    cost = (total_input_tokens * 3 + total_output_tokens * 15) / 1_000_000
    print(f"Estimert kostnad: ${cost:.3f}")

    if args.write and changed > 0 and args.rebuild:
        print("\nKjører build_hypergraph.py...")
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "build_hypergraph.py")],
            capture_output=False,
        )
        if result.returncode != 0:
            print("ERROR: build_hypergraph.py feilet", file=sys.stderr)
            sys.exit(1)
        print("Rebuild ferdig.")

    if not args.write and changed > 0:
        print(f"\nKjør med --write for å lagre {changed} endringer.")


if __name__ == "__main__":
    main()
