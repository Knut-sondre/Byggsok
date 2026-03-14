"""Bulk classification of KDD tolkningsuttalelser using regex + heuristics.

Updates frontmatter fields without API calls:
- related: primary §§ extracted from title + question_summary
- law_sections: merged from existing + extracted
- conclusions: from conclusion_summary field

Usage:
    python scripts/classify_kdd_bulk.py              # dry-run
    python scripts/classify_kdd_bulk.py --write      # write changes
    python scripts/classify_kdd_bulk.py --write --rebuild
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

import yaml

BASE_DIR = Path(__file__).parent.parent
SCRIPTS_DIR = Path(__file__).parent
sys.path.insert(0, str(BASE_DIR))

from scripts.build_hypergraph import (
    _parse_frontmatter,
    is_valid_section,
)

# ---------------------------------------------------------------------------
# Section reference extraction
# ---------------------------------------------------------------------------

# PBL-1985 → PBL-2008 mapping for old-format references
PBL_85_TO_08 = {
    "7": "19-2",
    "14": "11-1",
    "20": "12-1",
    "25": "12-5",
    "26": "12-1",
    "27-1": "27-4",
    "27-2": "27-1",
    "31": "31-2",
    "33": "33-1",
    "63": "26-1",
    "66": "27-1",
    "67": "18-1",
    "70": "29-4",
    "74": "29-2",
    "84": "20-5",
    "85": "20-2",
    "86": "19-2",
    "87": "31-2",
    "88": "31-3",
    "93": "20-1",
    "94": "21-4",
    "95": "21-10",
    "96": "20-1",
    "109": "18-6",
}

# Regex patterns for § extraction
# Matches: § 29-4, §§ 23-3, § 29-4 tredje ledd, § 20-1 bokstav a
RE_SECTION = re.compile(
    r"§+\s*(\d+(?:-\d+)?(?:\s+[a-z](?:\)|\b))?)",
    re.IGNORECASE,
)

# Explicit SAK10/TEK17 prefix
RE_SAK10_PREFIX = re.compile(r"SAK\s?10\s+§\s*(\d+-\d+)", re.IGNORECASE)
RE_TEK17_PREFIX = re.compile(r"TEK\s?(?:17|10)?\s+§\s*(\d+-\d+)", re.IGNORECASE)

# "pbl. § X-Y" or "plan- og bygningsloven § X-Y"
RE_PBL_PREFIX = re.compile(
    r"(?:pbl\.?\s*|plan-\s*og\s*bygningsloven\s*)§+\s*(\d+(?:-\d+)?)",
    re.IGNORECASE,
)

# Old PBL format: "pbl.85 § 70" or "pbl av 1985 § 70"
RE_PBL85 = re.compile(
    r"(?:pbl\.?\s*(?:85|1985)|plan-\s*og\s*bygningsloven\s*(?:av\s*)?1985)\s*§+\s*(\d+(?:-\d+)?)",
    re.IGNORECASE,
)

# "byggesaksforskriften § X-Y" → SAK10
RE_BYGGESAK = re.compile(
    r"byggesaksforskriften\s+§+\s*(\d+-\d+)",
    re.IGNORECASE,
)

# "byggteknisk forskrift § X-Y" → TEK17
RE_BYGGTEK = re.compile(
    r"byggteknisk\s+forskrift\s+§+\s*(\d+-\d+)",
    re.IGNORECASE,
)


def _normalise_section_num(s: str) -> str:
    """Clean section number: '29-4 tredje' → '29-4', '20-1 a)' → '20-1'."""
    return re.sub(r"\s+[a-z].*$", "", s.strip())


def _is_old_pbl(section_num: str) -> bool:
    """Check if a section number looks like PBL-1985 (single number, no dash)."""
    return "-" not in section_num and section_num.isdigit()


def extract_sections_from_text(
    text: str,
    default_law: str = "pbl",
) -> list[str]:
    """Extract validated section references from text.

    Returns list of 'pbl-29-4' format strings.
    """
    results = []
    seen = set()
    # Track section numbers already matched with explicit law prefix
    explicit_nums = set()

    def _add(law: str, num: str, explicit: bool = False):
        num = _normalise_section_num(num)
        ref = f"{law}-{num}"
        if ref not in seen and is_valid_section(law, num):
            seen.add(ref)
            results.append(ref)
            if explicit:
                explicit_nums.add(num)

    # 1. Explicit SAK10 refs
    for m in RE_SAK10_PREFIX.finditer(text):
        _add("sak10", m.group(1), explicit=True)
    for m in RE_BYGGESAK.finditer(text):
        _add("sak10", m.group(1), explicit=True)

    # 2. Explicit TEK17 refs
    for m in RE_TEK17_PREFIX.finditer(text):
        _add("tek17", m.group(1), explicit=True)
    for m in RE_BYGGTEK.finditer(text):
        _add("tek17", m.group(1), explicit=True)

    # 3. PBL-1985 refs → map to PBL-2008
    for m in RE_PBL85.finditer(text):
        old_num = _normalise_section_num(m.group(1))
        new_num = PBL_85_TO_08.get(old_num)
        if new_num:
            _add("pbl", new_num, explicit=True)

    # 4. Explicit PBL refs
    for m in RE_PBL_PREFIX.finditer(text):
        num = _normalise_section_num(m.group(1))
        if _is_old_pbl(num):
            mapped = PBL_85_TO_08.get(num)
            if mapped:
                _add("pbl", mapped, explicit=True)
        else:
            _add("pbl", num, explicit=True)

    # 5. Generic § refs (assume PBL unless already matched with explicit law)
    for m in RE_SECTION.finditer(text):
        num = _normalise_section_num(m.group(1))
        if _is_old_pbl(num):
            mapped = PBL_85_TO_08.get(num)
            if mapped:
                _add("pbl", mapped)
            continue
        # Skip if this number was already matched with an explicit prefix
        if num in explicit_nums:
            continue
        # Try PBL first, then SAK10, then TEK17
        if is_valid_section("pbl", num):
            _add("pbl", num)
        elif is_valid_section("sak10", num):
            _add("sak10", num)
        elif is_valid_section("tek17", num):
            _add("tek17", num)

    return results


# ---------------------------------------------------------------------------
# Frontmatter update
# ---------------------------------------------------------------------------

def _write_frontmatter(md_path: Path, fm: dict, body: str) -> None:
    """Write updated frontmatter back to the markdown file."""
    fm_yaml = yaml.dump(
        fm,
        allow_unicode=True,
        default_flow_style=False,
        sort_keys=False,
        width=120,
    )
    new_content = f"---\n{fm_yaml}---\n{body}"
    md_path.write_text(new_content, encoding="utf-8")


def process_file(md_path: Path) -> dict | None:
    """Process a single KDD file and return change information."""
    fm = _parse_frontmatter(md_path)
    if fm is None:
        return None

    doc_type = fm.get("type", "")
    if doc_type != "tolkningsuttalelse":
        return None

    # Read body
    text = md_path.read_text(encoding="utf-8")
    fm_end_match = re.search(r"^\-\-\-\s*$", text[3:], re.MULTILINE)
    body = text[3 + fm_end_match.end():] if fm_end_match else ""

    title = fm.get("title", "")
    question_summary = fm.get("question_summary", "") or ""
    conclusion_summary = fm.get("conclusion_summary", "") or ""
    existing_law_sections = fm.get("law_sections", []) or []
    existing_related = fm.get("related", []) or []
    existing_topics = fm.get("topics", []) or []

    changes = []

    # 1. Extract primary §§ from title (most reliable)
    title_sections = extract_sections_from_text(title)

    # 2. Extract additional §§ from question_summary
    question_sections = extract_sections_from_text(question_summary)

    # 3. Extract from first 2000 chars of body for secondary refs
    body_sections = extract_sections_from_text(body[:2000])

    # Build primary sections (from title — what the doc is ABOUT)
    primary = list(dict.fromkeys(title_sections))

    # Convert old-format law_sections (e.g. 'pbl-93' → 'pbl-20-1')
    converted_law_sections = []
    for s in existing_law_sections:
        parts = s.split("-", 1)
        if len(parts) >= 2:
            law = parts[0]
            num = s[len(law) + 1:]
            if is_valid_section(law, num):
                converted_law_sections.append(s)
            elif law == "pbl" and _is_old_pbl(num):
                # Try PBL-1985 → PBL-2008 mapping
                mapped = PBL_85_TO_08.get(num)
                if mapped and is_valid_section("pbl", mapped):
                    converted_law_sections.append(f"pbl-{mapped}")

    # Build merged law_sections: converted existing + title + question
    all_sections = list(dict.fromkeys(
        converted_law_sections + title_sections + question_sections
    ))

    # 4. Build related (= primary §§ from title)
    new_related = primary if primary else all_sections[:5]

    # 5. Build conclusions from conclusion_summary
    new_conclusions = []
    if conclusion_summary and len(conclusion_summary.strip()) > 20:
        # Clean up — remove leading quotes, truncate if too long
        conc = conclusion_summary.strip().strip('"').strip()
        if len(conc) > 500:
            conc = conc[:497] + "..."
        new_conclusions = [conc]

    # 6. Determine changes
    updated = dict(fm)

    # Update related
    if set(new_related) != set(existing_related):
        changes.append(f"related: {existing_related} → {new_related}")
        updated["related"] = new_related

    # Update law_sections if we found new ones
    if set(all_sections) != set(existing_law_sections) and len(all_sections) > len(existing_law_sections):
        changes.append(f"law_sections: {len(existing_law_sections)} → {len(all_sections)} refs")
        updated["law_sections"] = all_sections

    # Add conclusions
    if new_conclusions and not fm.get("conclusions"):
        changes.append(f"conclusions: added 1")
        updated["conclusions"] = new_conclusions

    return {
        "md_path": md_path,
        "fm": fm,
        "updated_fm": updated,
        "body": body,
        "changes": changes,
        "title_sections": title_sections,
        "all_sections": all_sections,
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Bulk classification of KDD tolkningsuttalelser"
    )
    parser.add_argument("--write", action="store_true",
                        help="Write changes to disk")
    parser.add_argument("--rebuild", action="store_true",
                        help="Rebuild hypergraph after writing")
    parser.add_argument("--subdir", type=str, default=None,
                        help="Process only one subdirectory")
    parser.add_argument("--verbose", action="store_true",
                        help="Show detailed output per file")
    args = parser.parse_args()

    kdd_dir = BASE_DIR / "data" / "tolkningsuttalelser" / "kdd"
    if args.subdir:
        files = sorted((kdd_dir / args.subdir).glob("*.md"))
    else:
        files = sorted(kdd_dir.rglob("*.md"))
    files = [f for f in files if not f.name.startswith("_") and f.name != "INDEX.md"]

    print(f"{'DRY-RUN' if not args.write else 'SKRIVING'}: {len(files)} KDD-filer\n")

    results = []
    changed_count = 0
    no_sections_count = 0

    for i, md_path in enumerate(files, 1):
        rel_path = md_path.relative_to(BASE_DIR)
        result = process_file(md_path)

        if result is None:
            if args.verbose:
                print(f"[{i}/{len(files)}] SKIP: {rel_path}")
            continue

        results.append(result)

        if result["changes"]:
            changed_count += 1
            if args.verbose or len(result["changes"]) > 0:
                print(f"[{i}/{len(files)}] {rel_path}")
                print(f"  §§ (title): {result['title_sections']}")
                print(f"  §§ (all):   {result['all_sections']}")
                for c in result["changes"]:
                    print(f"  → {c}")

            if args.write:
                _write_frontmatter(md_path, result["updated_fm"], result["body"])
        else:
            if args.verbose:
                print(f"[{i}/{len(files)}] {rel_path} — no changes")

        if not result["all_sections"]:
            no_sections_count += 1

    # Summary
    print(f"\n{'='*60}")
    print(f"Behandlet: {len(results)}/{len(files)} filer")
    print(f"Med endringer: {changed_count}")
    print(f"Uten §-referanser: {no_sections_count}")

    if args.write and changed_count > 0 and args.rebuild:
        print("\nKjører build_hypergraph.py...")
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "build_hypergraph.py")],
            capture_output=False,
        )
        if result.returncode != 0:
            print("ERROR: build_hypergraph.py feilet", file=sys.stderr)
            sys.exit(1)
        print("Rebuild ferdig.")

    if not args.write and changed_count > 0:
        print(f"\nKjør med --write for å lagre {changed_count} endringer.")


if __name__ == "__main__":
    main()
