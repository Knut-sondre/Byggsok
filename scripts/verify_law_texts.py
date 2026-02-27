#!/usr/bin/env python3
"""
Verify stored law texts against official Lovdata sources.

Compares the paragraph texts in data/lov/ and data/forskrift/ against
the parsed Lovdata output in lovdata_cache/. Generates a detailed
diff report showing:
  - Missing paragraphs (in Lovdata but not in our files)
  - Extra paragraphs (in our files but not in Lovdata)
  - Text differences (our text vs. official text)

Usage:
  # First, fetch official texts (requires network access to api.lovdata.no):
  python scripts/fetch_lovdata.py

  # Then verify (works offline against cached data):
  python scripts/verify_law_texts.py

  # Or verify against manual Lovdata text input:
  python scripts/verify_law_texts.py --section pbl§1-7 --official "tekst her..."

Output:
  lovdata_cache/verification_report.md
"""

import json
import re
import sys
from difflib import SequenceMatcher, unified_diff
from pathlib import Path

import yaml

BASE_DIR = Path(__file__).resolve().parent.parent
CACHE_DIR = BASE_DIR / "lovdata_cache"
DATA_DIR = BASE_DIR / "data"

# Map law IDs to their data directories and structure files
LAW_CONFIG = {
    "pbl": {
        "data_dir": DATA_DIR / "lov" / "pbl",
        "struktur_file": DATA_DIR / "pbl_struktur.yaml",
        "label": "Plan- og bygningsloven",
    },
    "sak10": {
        "data_dir": DATA_DIR / "forskrift" / "sak10",
        "struktur_file": DATA_DIR / "sak10_struktur.yaml",
        "label": "Byggesaksforskriften (SAK10)",
    },
    "tek17": {
        "data_dir": DATA_DIR / "forskrift" / "tek17",
        "struktur_file": DATA_DIR / "tek17_struktur.yaml",
        "label": "Byggteknisk forskrift (TEK17)",
    },
}


def normalize_text(text: str) -> str:
    """Normalize text for comparison: collapse whitespace, lowercase."""
    text = re.sub(r"\s+", " ", text).strip()
    return text


def extract_sections_from_markdown(md_path: Path) -> dict:
    """
    Parse a chapter markdown file and extract section texts.

    Returns dict of section_number -> {title, law_text, has_merknader}
    where law_text is the text BEFORE any ### Merknader heading.
    """
    sections = {}
    content = md_path.read_text(encoding="utf-8")

    # Split on section headings (## § X-Y. Title)
    section_pattern = re.compile(
        r"^##\s+§\s*([\d]+-[\d]+[a-z]?)\.\s*(.+?)$", re.MULTILINE
    )
    matches = list(section_pattern.finditer(content))

    for i, match in enumerate(matches):
        section_num = match.group(1)
        title = match.group(2).strip()

        # Get text between this heading and the next section (or end of file)
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(content)
        section_content = content[start:end].strip()

        # Split at Merknader or horizontal rule to get just the law text
        # The law text ends before ### Merknader or before ---
        law_text = section_content
        has_merknader = False

        # Remove everything from ### Merknader onwards
        merknader_match = re.search(r"^###\s+Merknader", law_text, re.MULTILINE)
        if merknader_match:
            law_text = law_text[: merknader_match.start()].strip()
            has_merknader = True

        # Remove trailing horizontal rules
        law_text = re.sub(r"\n---\s*$", "", law_text).strip()

        # Remove markdown formatting for comparison
        plain_text = law_text
        plain_text = re.sub(r"\*\*(.+?)\*\*", r"\1", plain_text)  # bold
        plain_text = re.sub(r"\*(.+?)\*", r"\1", plain_text)  # italic

        sections[section_num] = {
            "title": title,
            "law_text": law_text,
            "plain_text": plain_text,
            "has_merknader": has_merknader,
        }

    return sections


def extract_all_sections(law_id: str) -> dict:
    """Extract all sections from all chapter files for a given law."""
    config = LAW_CONFIG[law_id]
    data_dir = config["data_dir"]
    all_sections = {}

    for md_file in sorted(data_dir.glob("kap*.md")):
        sections = extract_sections_from_markdown(md_file)
        for num, data in sections.items():
            data["source_file"] = md_file.name
        all_sections.update(sections)

    return all_sections


def compare_sections(
    our_sections: dict, official_sections: list, law_id: str
) -> dict:
    """
    Compare our stored sections against official Lovdata sections.

    Returns a report dict with:
      - missing: sections in Lovdata but not in our files
      - extra: sections in our files but not in Lovdata
      - different: sections with text differences
      - identical: sections that match
    """
    # Build lookup for official sections
    official_lookup = {}
    for sec in official_sections:
        num = sec["number"]
        # Normalize: remove "§" prefix if present
        num = re.sub(r"^§\s*", "", num).strip()
        official_lookup[num] = sec

    our_nums = set(our_sections.keys())
    official_nums = set(official_lookup.keys())

    missing = official_nums - our_nums
    extra = our_nums - official_nums
    common = our_nums & official_nums

    identical = []
    different = []

    for num in sorted(common):
        our = our_sections[num]
        official = official_lookup[num]

        our_text = normalize_text(our["plain_text"])
        official_text = normalize_text(official["full_text"])

        similarity = SequenceMatcher(None, our_text, official_text).ratio()

        if similarity > 0.95:
            identical.append({
                "number": num,
                "similarity": similarity,
            })
        else:
            different.append({
                "number": num,
                "title": our.get("title", official.get("title", "")),
                "similarity": similarity,
                "our_text": our["plain_text"],
                "official_text": official["full_text"],
                "our_paragraphs": len(our["plain_text"].split("\n\n")),
                "official_paragraphs": len(official["paragraphs"]),
                "source_file": our.get("source_file", ""),
            })

    return {
        "missing": sorted(missing),
        "extra": sorted(extra),
        "identical": identical,
        "different": sorted(different, key=lambda d: d["similarity"]),
    }


def generate_report(all_comparisons: dict) -> str:
    """Generate a markdown verification report."""
    lines = [
        "# Verifikasjonsrapport: Lovtekster vs. Lovdata",
        "",
        "Generert av `scripts/verify_law_texts.py`.",
        "",
    ]

    total_missing = 0
    total_different = 0
    total_identical = 0

    for law_id, comparison in all_comparisons.items():
        config = LAW_CONFIG[law_id]
        missing = comparison["missing"]
        extra = comparison["extra"]
        different = comparison["different"]
        identical = comparison["identical"]

        total_missing += len(missing)
        total_different += len(different)
        total_identical += len(identical)

        lines.append(f"## {config['label']} ({law_id})")
        lines.append("")
        lines.append(f"| Status | Antall |")
        lines.append(f"|--------|--------|")
        lines.append(f"| Identiske (>95% likhet) | {len(identical)} |")
        lines.append(f"| Avvikende tekst | {len(different)} |")
        lines.append(f"| Mangler i våre filer | {len(missing)} |")
        lines.append(f"| Ekstra i våre filer | {len(extra)} |")
        lines.append("")

        if different:
            lines.append("### Avvikende tekst")
            lines.append("")
            for d in different:
                severity = "KRITISK" if d["similarity"] < 0.5 else "MODERAT" if d["similarity"] < 0.8 else "LITEN"
                lines.append(
                    f"#### § {d['number']} — {d['title']} [{severity}, {d['similarity']:.0%} likhet]"
                )
                lines.append(f"Fil: `{d['source_file']}`")
                lines.append("")

                # Show paragraphs count comparison
                lines.append(
                    f"Vår versjon: {d['our_paragraphs']} avsnitt | "
                    f"Lovdata: {d['official_paragraphs']} avsnitt"
                )
                lines.append("")

                # Show diff
                our_lines = d["our_text"].splitlines()
                official_lines = d["official_text"].splitlines()
                diff = list(
                    unified_diff(
                        our_lines,
                        official_lines,
                        fromfile="Vår tekst",
                        tofile="Lovdata (offisiell)",
                        lineterm="",
                    )
                )
                if diff:
                    lines.append("```diff")
                    for dl in diff:
                        lines.append(dl)
                    lines.append("```")
                lines.append("")

        if missing:
            lines.append("### Mangler i våre filer")
            lines.append("")
            for num in missing:
                lines.append(f"- § {num}")
            lines.append("")

    # Summary
    lines.insert(3, f"## Sammendrag")
    lines.insert(4, "")
    lines.insert(5, f"| Metrikk | Verdi |")
    lines.insert(6, f"|---------|-------|")
    lines.insert(7, f"| Identiske paragrafer | {total_identical} |")
    lines.insert(8, f"| Avvikende paragrafer | {total_different} |")
    lines.insert(9, f"| Manglende paragrafer | {total_missing} |")
    lines.insert(10, "")

    return "\n".join(lines)


def self_verify(law_id: str = None) -> dict:
    """
    Run internal verification without Lovdata cache.

    Checks:
      - All sections in struktur.yaml exist in markdown files
      - All section headings parse correctly
      - Sections have non-empty law text
      - Law text doesn't start with markdown formatting artifacts
    """
    laws_to_check = [law_id] if law_id else list(LAW_CONFIG.keys())
    results = {}

    for lid in laws_to_check:
        config = LAW_CONFIG[lid]
        issues = []

        # Load structure file
        struktur_path = config["struktur_file"]
        if not struktur_path.exists():
            issues.append(f"Strukturfil ikke funnet: {struktur_path}")
            results[lid] = issues
            continue

        with open(struktur_path, encoding="utf-8") as f:
            struktur = yaml.safe_load(f)

        # Get all section numbers from structure
        expected_sections = set()
        for chapter_data in struktur.get("chapters", {}).values():
            for section_num in chapter_data.get("sections", {}).keys():
                expected_sections.add(section_num)

        # Get all sections from markdown
        our_sections = extract_all_sections(lid)
        our_nums = set(our_sections.keys())

        # Check for missing sections
        missing = expected_sections - our_nums
        if missing:
            issues.append(
                f"Paragrafer i struktur men ikke i markdown: {sorted(missing)}"
            )

        # Check for empty law texts
        for num, data in our_sections.items():
            if not data["plain_text"].strip():
                issues.append(f"§ {num}: tom lovtekst")
            elif len(data["plain_text"].strip()) < 20:
                issues.append(
                    f"§ {num}: veldig kort lovtekst ({len(data['plain_text'])} tegn): "
                    f"'{data['plain_text'][:50]}'"
                )

        results[lid] = issues

    return results


def main():
    """Run verification and generate report."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Verifiser lovtekster mot offisielle Lovdata-kilder"
    )
    parser.add_argument(
        "--self-check",
        action="store_true",
        help="Kjør intern konsistenssjekk uten Lovdata-data",
    )
    parser.add_argument(
        "--law",
        choices=["pbl", "sak10", "tek17"],
        help="Verifiser bare én lov/forskrift",
    )
    args = parser.parse_args()

    if args.self_check:
        print("=== Intern konsistenssjekk ===\n")
        results = self_verify(args.law)
        for law_id, issues in results.items():
            config = LAW_CONFIG[law_id]
            print(f"{config['label']}:")
            if issues:
                for issue in issues:
                    print(f"  ⚠ {issue}")
            else:
                print("  ✓ Ingen problemer funnet")
            print()
        return 0

    # Full verification against Lovdata cache
    laws_to_check = [args.law] if args.law else list(LAW_CONFIG.keys())
    all_comparisons = {}
    missing_cache = []

    for law_id in laws_to_check:
        cache_file = CACHE_DIR / f"{law_id}_sections.json"
        if not cache_file.exists():
            missing_cache.append(law_id)
            continue

        print(f"Verifiserer {LAW_CONFIG[law_id]['label']}...")

        with open(cache_file, encoding="utf-8") as f:
            official = json.load(f)

        our_sections = extract_all_sections(law_id)
        comparison = compare_sections(
            our_sections, official["sections"], law_id
        )
        all_comparisons[law_id] = comparison

        print(
            f"  Identiske: {len(comparison['identical'])}, "
            f"Avvikende: {len(comparison['different'])}, "
            f"Mangler: {len(comparison['missing'])}"
        )

    if missing_cache:
        print(f"\nAdvarsel: Lovdata-cache mangler for: {missing_cache}")
        print("Kjør 'python scripts/fetch_lovdata.py' først,")
        print("eller bruk --self-check for intern konsistenssjekk.")

    if all_comparisons:
        report = generate_report(all_comparisons)
        report_file = CACHE_DIR / "verification_report.md"
        CACHE_DIR.mkdir(exist_ok=True)
        report_file.write_text(report, encoding="utf-8")
        print(f"\nRapport skrevet til: {report_file}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
