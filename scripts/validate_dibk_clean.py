#!/usr/bin/env python3
"""Validate cleaned DiBK veiledning files against Lovdata source text.

Checks that the authoritative regulation text (forskriftstekst) from
Lovdata is present in each cleaned DiBK file. This ensures the cleaning
script didn't accidentally remove actual legal content.

Also checks for common cleaning artifacts (leftover navigation, etc).

Usage:
    python scripts/validate_dibk_clean.py tek17
    python scripts/validate_dibk_clean.py sak10
    python scripts/validate_dibk_clean.py tek17 --verbose
"""

import argparse
import json
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

CONFIGS = {
    "tek17": {
        "lovdata_cache": BASE_DIR / "data" / "lovdata_cache" / "tek17_sections.json",
        "cleaned_dir": BASE_DIR / "data" / "incoming" / "dibk-tek17",
        "file_prefix": "tek17",
    },
    "sak10": {
        "lovdata_cache": BASE_DIR / "data" / "lovdata_cache" / "sak10_sections.json",
        "cleaned_dir": BASE_DIR / "data" / "incoming" / "dibk-sak10",
        "file_prefix": "sak10",
    },
}

# Patterns that should NOT appear in a well-cleaned file
GARBAGE_PATTERNS = [
    r"^\s*Forside\s*$",
    r"^\s*Regelverk\s*$",
    r"^\s*Innholdsfortegnelse\s*$",
    r"^\s*The document is being printed",
    r"^\s*Fant du det du lette etter",
    r"^\s*Takk for at du tok deg tid",
    r"^\s*Lenke kopiert til utklippstavlen",
    r"^\s*Skriv ut denne siden",
    r"^\s*Skriv ut hele forskriften",
    r"^\s*Vis all veiledningstekst",
    r"^\s*Lukk all veiledningstekst",
    r"^\s*JA\s*$",
    r"^\s*NEI\s*$",
    r"^\s*Send\s*$",
    r"^\s*Søk\s*$",
    r"^\s*INNHOLD (TEK17|SAK10)\s*$",
]


def normalize(text):
    """Normalize text for comparison: collapse whitespace, lowercase."""
    text = re.sub(r"\s+", " ", text).strip().lower()
    # Remove common unicode variants
    text = text.replace("\u2011", "-").replace("\u2010", "-")
    text = text.replace("\u00a0", " ")  # non-breaking space
    return text


def load_lovdata_sections(filepath):
    """Load authoritative regulation text from Lovdata cache."""
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    sections = {}
    for entry in data["sections"]:
        number = entry["number"]
        paragraphs = entry.get("paragraphs", [])
        full_text = entry.get("full_text", "")
        sections[number] = {
            "title": entry.get("title", ""),
            "paragraphs": paragraphs,
            "full_text": full_text,
        }
    return sections


def check_file(filepath, lovdata_entry, verbose=False):
    """Validate a single cleaned file. Returns (ok, warnings, errors)."""
    warnings = []
    errors = []

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    lines = content.split("\n")

    # 1. Check frontmatter exists
    if not content.startswith("---"):
        errors.append("Mangler YAML frontmatter")

    # 2. Check minimum content length
    non_empty = [l for l in lines if l.strip()]
    if len(non_empty) < 5:
        warnings.append(f"Svært kort fil: bare {len(non_empty)} ikke-tomme linjer")

    # 3. Check for garbage patterns
    for line in lines:
        for pattern in GARBAGE_PATTERNS:
            if re.match(pattern, line):
                errors.append(f"Navigasjons-artefakt: '{line.strip()}'")
                break  # One error per line is enough

    # 4. Check that section heading exists
    section_num = lovdata_entry["title"]
    heading_found = any(
        re.match(r"^##\s+§\s+", line.strip()) for line in lines
    )
    if not heading_found:
        errors.append("Paragraf-overskrift (## § X-X.) mangler")

    # 5. Check that each regulation paragraph from Lovdata is present
    content_normalized = normalize(content)
    missing_paragraphs = []

    for i, para in enumerate(lovdata_entry["paragraphs"]):
        para_norm = normalize(para)
        if len(para_norm) < 10:
            continue  # Skip very short fragments

        # Check if this paragraph text exists in the cleaned file
        if para_norm not in content_normalized:
            # Try partial match (first 80 chars) for long paragraphs
            partial = para_norm[:80]
            if partial not in content_normalized:
                missing_paragraphs.append((i + 1, para[:100]))

    if missing_paragraphs:
        for num, text in missing_paragraphs:
            errors.append(f"Forskriftstekst ledd {num} mangler: '{text}...'")

    # 6. Check for excessive blank lines (sign of incomplete cleaning)
    blank_runs = re.findall(r"\n{4,}", content)
    if blank_runs:
        warnings.append(
            f"{len(blank_runs)} steder med 3+ tomme linjer på rad"
        )

    ok = len(errors) == 0
    return ok, warnings, errors


def main():
    parser = argparse.ArgumentParser(
        description="Validate cleaned DiBK files against Lovdata"
    )
    parser.add_argument(
        "regulation", choices=["tek17", "sak10"], help="Which regulation"
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Show details for each file"
    )
    args = parser.parse_args()

    config = CONFIGS[args.regulation]

    # Load Lovdata reference
    if not config["lovdata_cache"].exists():
        print(f"Feil: {config['lovdata_cache']} finnes ikke")
        sys.exit(1)

    lovdata = load_lovdata_sections(config["lovdata_cache"])
    cleaned_dir = config["cleaned_dir"]

    if not cleaned_dir.exists():
        print(f"Feil: {cleaned_dir} finnes ikke")
        sys.exit(1)

    total = 0
    passed = 0
    warned = 0
    failed = 0
    all_errors = []

    prefix = config["file_prefix"]

    for section_num, lovdata_entry in sorted(lovdata.items()):
        filepath = cleaned_dir / f"{prefix}-{section_num}.md"
        if not filepath.exists():
            if args.verbose:
                print(f"  § {section_num}: FIL MANGLER ({filepath.name})")
            continue

        total += 1
        ok, warnings, errors = check_file(filepath, lovdata_entry, args.verbose)

        if ok and not warnings:
            passed += 1
            if args.verbose:
                print(f"  § {section_num}: OK")
        elif ok and warnings:
            warned += 1
            if args.verbose:
                print(f"  § {section_num}: OK (advarsler)")
                for w in warnings:
                    print(f"    ADVARSEL: {w}")
        else:
            failed += 1
            if args.verbose:
                print(f"  § {section_num}: FEIL")
                for e in errors:
                    print(f"    FEIL: {e}")
                for w in warnings:
                    print(f"    ADVARSEL: {w}")
            all_errors.append((section_num, errors))

    # Summary
    print(f"\nValidering av {args.regulation.upper()} DiBK-veiledning")
    print(f"{'=' * 50}")
    print(f"Filer sjekket:    {total}")
    print(f"OK:               {passed}")
    print(f"OK m/advarsler:   {warned}")
    print(f"Feilet:           {failed}")

    if all_errors:
        print(f"\nFeil som må fikses:")
        for section_num, errors in all_errors[:10]:
            print(f"\n  § {section_num}:")
            for e in errors:
                print(f"    - {e}")
        if len(all_errors) > 10:
            print(f"\n  ... og {len(all_errors) - 10} filer til med feil")

    if failed == 0:
        print(f"\nAlle {total} filer inneholder forskriftsteksten fra Lovdata.")
    else:
        print(
            f"\n{failed} filer mangler forskriftstekst — "
            f"sjekk rensescriptet."
        )

    sys.exit(1 if failed > 0 else 0)


if __name__ == "__main__":
    main()
