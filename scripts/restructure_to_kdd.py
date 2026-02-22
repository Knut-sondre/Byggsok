#!/usr/bin/env python3
"""
Steg 1: Restructure tolkningsuttalelser to KDD frontmatter format.

Adds YAML frontmatter to all 587 tolkningsuttalelser files with
automatically derivable fields. Three fields (summary, question_summary,
conclusion_summary) are left as empty strings — these require LLM
processing in Steg 2.

Usage:
    python scripts/restructure_to_kdd.py                  # Dry run (preview)
    python scripts/restructure_to_kdd.py --write           # Actually modify files
    python scripts/restructure_to_kdd.py --stats           # Show statistics only
    python scripts/restructure_to_kdd.py --write --headings  # Also insert ## headings
"""

import argparse
import re
import sys
from datetime import date
from pathlib import Path

import yaml

# === Configuration ===

BASE_DIR = Path(__file__).resolve().parent.parent
TOLKNINGSUTTALELSER_DIR = BASE_DIR / "tolkningsuttalelser"

SOURCES = [
    {
        "id": "pbl",
        "dir": TOLKNINGSUTTALELSER_DIR / "pbl",
        "issuer": "KDD",
        "source_name": "KDD",
    },
    {
        "id": "sak10",
        "dir": TOLKNINGSUTTALELSER_DIR / "SAK10",
        "issuer": "KDD",
        "source_name": "KDD",
    },
    {
        "id": "sivilombudet",
        "dir": TOLKNINGSUTTALELSER_DIR / "sivilombudet",
        "issuer": "Sivilombudet",
        "source_name": "Sivilombudet",
    },
]

TODAY = date.today().isoformat()

# === Regex patterns (reused from build_hypergraph.py) ===

RE_PARAGRAPH = re.compile(
    r"§\s*(\d{1,2}-\d{1,2})"
    r"(?:\s+(første|andre|tredje|fjerde|femte)\s+ledd)?"
    r"(?:\s+bokstav\s+([a-z])\)?)?"
)

RE_SAK10 = re.compile(
    r"(?:SAK\s*10?|byggesaksforskriften)"
    r"(?:\s*\(SAK\s*10?\))?"
    r"\s*§\s*(\d{1,2}-\d{1,2})",
    re.IGNORECASE,
)

RE_TEK = re.compile(
    r"(?:TEK\s*\d{2}|byggteknisk\s+forskrift)"
    r"(?:\s*\(TEK\s*\d{2}\))?"
    r"\s*§\s*(\d{1,2}-\d{1,2})",
    re.IGNORECASE,
)

RE_NON_PBL_CONTEXT = re.compile(
    r"(?:SAK\s*10?|byggesaksforskriften|TEK\s*\d{2}|byggteknisk\s+forskrift|"
    r"forvaltningsloven|fvl\.|eierseksjonsloven|veglova|naturmangfoldloven|"
    r"jordskiftelova|friluftsloven|forurensningsloven|kulturminneloven|"
    r"havne-\s*og\s*farvannsloven|matrikkellova|grannelova|"
    r"forskrift\s+om\s+byggesak)"
    r"(?:\s*\(SAK\s*10?\))?"
    r"\s*§",
    re.IGNORECASE,
)

RE_DATE_LONG = re.compile(
    r"(\d{1,2})\.\s*(januar|februar|mars|april|mai|juni|juli|august|"
    r"september|oktober|november|desember)\s+(\d{4})",
    re.IGNORECASE,
)
RE_DATE_SHORT = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})")

MONTH_MAP = {
    "januar": "01", "februar": "02", "mars": "03", "april": "04",
    "mai": "05", "juni": "06", "juli": "07", "august": "08",
    "september": "09", "oktober": "10", "november": "11", "desember": "12",
}

# Heading patterns for auto-insertion
RE_DEPT_SVAR = re.compile(
    r"^(Departementets?\s+(?:svar|vurdering|uttalelse|merknader))\s*$",
    re.MULTILINE | re.IGNORECASE,
)


# === Extraction functions ===

def parse_date(text: str) -> str | None:
    """Extract the first date from text."""
    m = RE_DATE_LONG.search(text)
    if m:
        day, month_name, year = m.groups()
        month = MONTH_MAP.get(month_name.lower(), "01")
        return f"{year}-{month}-{int(day):02d}"
    m = RE_DATE_SHORT.search(text)
    if m:
        day, month, year = m.groups()
        return f"{year}-{int(month):02d}-{int(day):02d}"
    return None


def year_from_filename(filename: str) -> str | None:
    """Infer 4-digit year from filename."""
    parts = filename.split("_")
    prefix = parts[0]
    if prefix.isdigit():
        y = int(prefix)
        if y >= 90:
            return f"19{y}"
        else:
            return f"20{y:02d}"
    if prefix == "somb" and len(parts) >= 2 and parts[1].isdigit() and len(parts[1]) == 4:
        return parts[1]
    return None


def extract_pbl_sections(text: str) -> list[str]:
    """Extract pbl § references, filtering out SAK/TEK/other law refs."""
    non_pbl_positions = set()
    for m in RE_NON_PBL_CONTEXT.finditer(text):
        para_pos = text.find("§", m.start() + 1)
        if para_pos != -1 and para_pos < m.end() + 5:
            non_pbl_positions.add(para_pos)

    seen = set()
    for m in RE_PARAGRAPH.finditer(text):
        if m.start() in non_pbl_positions:
            continue
        section = m.group(1)
        ref_id = f"pbl-{section}"
        seen.add(ref_id)
    return sorted(seen)


def extract_sak10_sections(text: str) -> list[str]:
    """Extract SAK10 § references."""
    seen = set()
    for m in RE_SAK10.finditer(text):
        seen.add(f"sak10-{m.group(1)}")
    return sorted(seen)


def extract_tek_sections(text: str) -> list[str]:
    """Extract TEK17 § references."""
    seen = set()
    for m in RE_TEK.finditer(text):
        seen.add(f"tek17-{m.group(1)}")
    return sorted(seen)


def extract_law_sections(text: str) -> list[str]:
    """Extract all law section references from text."""
    sections = []
    sections.extend(extract_pbl_sections(text))
    sections.extend(extract_sak10_sections(text))
    sections.extend(extract_tek_sections(text))
    return sections


def generate_id(source_id: str, file_id: str) -> str:
    """Generate a KDD-compatible document ID.

    Pattern: ^[a-z0-9][a-z0-9-]*$
    """
    file_id_str = str(file_id)

    if source_id == "sivilombudet":
        # somb_2024_197 → somb-2024-197
        # somb_2011_799, tidligere sak 2008_434 → somb-2011-799
        clean = file_id_str.split(",")[0].strip()
        return re.sub(r"[_\s]+", "-", clean).lower()
    elif source_id == "sak10":
        # id2548448 → kdd-sak10-id2548448
        normalized = re.sub(r"[_\s]+", "-", file_id_str).lower()
        return f"kdd-sak10-{normalized}"
    else:
        # pbl: 14_1518 → kdd-pbl-14-1518
        normalized = re.sub(r"[_\s]+", "-", file_id_str).lower()
        return f"kdd-pbl-{normalized}"


def generate_short_title(title: str, issuer: str) -> str:
    """Generate a short_title from the full title."""
    # Strip leading § X-Y - pattern
    short = re.sub(r"^§\s*\d{1,2}-\d{1,2}\s*[-–—]\s*", "", title)
    # Truncate if too long
    if len(short) > 80:
        short = short[:77] + "..."
    if not short:
        return title
    # Avoid "KDD om om ..." when title already starts with "Om"
    if short.lower().startswith("om "):
        return f"{issuer}: {short}"
    return f"{issuer} om {short[0].lower()}{short[1:]}"


def resolve_topics(theme_ids: list[str], themes_def: dict) -> list[str]:
    """Convert theme IDs to human-readable topic strings."""
    topics = []
    for tid in theme_ids:
        if tid in themes_def:
            topics.append(themes_def[tid]["title"].lower())
        elif tid:
            topics.append(tid.replace("-", " "))
    return topics if topics else ["plan- og bygningsrett"]


def has_frontmatter(text: str) -> bool:
    """Check if a file already has YAML frontmatter."""
    return text.startswith("---\n")


def build_frontmatter(fields: dict) -> str:
    """Build YAML frontmatter string from a dict of fields."""
    lines = ["---"]

    # Ordered fields matching the KDD convention
    field_order = [
        "id", "type", "title", "short_title", "summary",
        "topics", "source_url", "source_name", "date", "last_verified",
        "status", "issuer", "case_reference",
        "question_summary", "conclusion_summary",
        "law_sections", "related",
    ]

    for key in field_order:
        if key not in fields:
            continue
        val = fields[key]

        if isinstance(val, list):
            if not val:
                lines.append(f"{key}: []")
            else:
                lines.append(f"{key}:")
                for item in val:
                    lines.append(f"  - {item}")
        elif isinstance(val, str):
            # Use quotes for strings that contain special YAML characters
            if val == "":
                lines.append(f'{key}: ""')
            elif any(c in val for c in ":#{}[]|>&*!%@`"):
                # Use YAML double-quoting
                escaped = val.replace("\\", "\\\\").replace('"', '\\"')
                lines.append(f'{key}: "{escaped}"')
            else:
                lines.append(f"{key}: {val}")
        else:
            lines.append(f"{key}: {val}")

    lines.append("---")
    return "\n".join(lines) + "\n"


def insert_headings(text: str) -> tuple[str, bool]:
    """Try to insert ## headings for 'Departementets svar' sections.

    Returns (modified_text, was_modified).
    """
    # Only modify if no ## headings exist yet
    if re.search(r"^##\s", text, re.MULTILINE):
        return text, False

    modified = RE_DEPT_SVAR.sub(r"## \1", text)
    was_modified = modified != text
    return modified, was_modified


def process_file(source_config: dict, file_id: str, file_info: dict,
                 themes_def: dict, args) -> dict:
    """Process a single tolkningsuttalelse file.

    Returns a stats dict with info about what was done.
    """
    source_id = source_config["id"]
    source_dir = source_config["dir"]
    issuer = source_config["issuer"]
    source_name = source_config["source_name"]

    file_id_str = str(file_id)
    md_path = source_dir / f"{file_id_str}.md"

    stats = {
        "file": str(md_path.relative_to(BASE_DIR)),
        "source": source_id,
        "skipped": False,
        "already_has_frontmatter": False,
        "heading_inserted": False,
        "date_found": False,
        "law_sections_count": 0,
    }

    if not md_path.exists():
        stats["skipped"] = True
        stats["skip_reason"] = "file not found"
        return stats

    text = md_path.read_text(encoding="utf-8")

    if has_frontmatter(text):
        stats["skipped"] = True
        stats["already_has_frontmatter"] = True
        stats["skip_reason"] = "already has frontmatter"
        return stats

    # --- Extract metadata ---
    title = file_info.get("title", "")

    # Theme(s) → topics
    theme_ids = file_info.get("themes", None)
    if theme_ids is None:
        single_theme = file_info.get("theme", "")
        theme_ids = [single_theme] if single_theme else []
    elif isinstance(theme_ids, str):
        theme_ids = [theme_ids] if theme_ids else []

    topics = resolve_topics(theme_ids, themes_def)

    # Source URL
    source_url = file_info.get("source", "")

    # Case reference
    case_reference = str(file_info.get("reference", ""))

    # Date: try text extraction first, then filename year, then reference year
    header_text = text[:2000]
    doc_date = parse_date(header_text)
    if not doc_date:
        year = year_from_filename(file_id_str)
        if not year and case_reference:
            # Try to extract year from reference like "10/1897-3" → 2010
            ref_match = re.match(r"(\d{2})/", case_reference)
            if ref_match:
                y = int(ref_match.group(1))
                year = f"19{y}" if y >= 90 else f"20{y:02d}"
        if year:
            doc_date = f"{year}-01-01"
    stats["date_found"] = doc_date is not None

    # Law sections from text
    law_sections = extract_law_sections(text)
    stats["law_sections_count"] = len(law_sections)

    # --- Build frontmatter ---
    frontmatter_fields = {
        "id": generate_id(source_id, file_id_str),
        "type": "tolkningsuttalelse",
        "title": title,
        "short_title": generate_short_title(title, issuer),
        "summary": "",  # Steg 2: LLM
        "topics": topics,
        "source_url": source_url,
        "source_name": source_name,
        "date": doc_date or "unknown",
        "last_verified": TODAY,
        "status": "gjeldende",
        "issuer": issuer,
        "case_reference": case_reference,
        "question_summary": "",  # Steg 2: LLM
        "conclusion_summary": "",  # Steg 2: LLM
        "law_sections": law_sections,
        "related": [],
    }

    frontmatter_str = build_frontmatter(frontmatter_fields)

    # --- Optionally insert headings ---
    body = text
    if args.headings:
        body, heading_inserted = insert_headings(text)
        stats["heading_inserted"] = heading_inserted

    # --- Compose final content ---
    new_content = frontmatter_str + "\n" + body

    # --- Write or preview ---
    if args.write:
        md_path.write_text(new_content, encoding="utf-8")

    return stats


def main():
    parser = argparse.ArgumentParser(
        description="Restructure tolkningsuttalelser to KDD frontmatter format"
    )
    parser.add_argument("--write", action="store_true",
                        help="Actually modify files (default: dry run)")
    parser.add_argument("--headings", action="store_true",
                        help="Also insert ## headings for Departementets svar")
    parser.add_argument("--stats", action="store_true",
                        help="Show statistics only, don't list individual files")
    args = parser.parse_args()

    if not args.write:
        print("=== DRY RUN (use --write to actually modify files) ===\n")

    total_stats = {
        "processed": 0,
        "skipped_missing": 0,
        "skipped_has_frontmatter": 0,
        "written": 0,
        "headings_inserted": 0,
        "dates_found": 0,
        "dates_missing": 0,
        "total_law_sections": 0,
        "by_source": {},
    }

    for source in SOURCES:
        source_id = source["id"]
        source_dir = source["dir"]
        index_file = source_dir / "_index.yaml"

        if not index_file.exists():
            print(f"WARN: {index_file} not found, skipping {source_id}",
                  file=sys.stderr)
            continue

        with open(index_file, "r", encoding="utf-8") as f:
            index = yaml.safe_load(f)

        themes_def = index.get("themes", {})
        files_def = index.get("files", {})

        source_count = 0

        for file_id, file_info in files_def.items():
            stats = process_file(source, file_id, file_info, themes_def, args)

            if stats["skipped"]:
                if stats.get("already_has_frontmatter"):
                    total_stats["skipped_has_frontmatter"] += 1
                else:
                    total_stats["skipped_missing"] += 1
                if not args.stats:
                    reason = stats.get("skip_reason", "unknown")
                    print(f"  SKIP  {stats['file']} ({reason})")
                continue

            total_stats["processed"] += 1
            total_stats["written"] += 1
            source_count += 1

            if stats["date_found"]:
                total_stats["dates_found"] += 1
            else:
                total_stats["dates_missing"] += 1

            if stats["heading_inserted"]:
                total_stats["headings_inserted"] += 1

            total_stats["total_law_sections"] += stats["law_sections_count"]

            if not args.stats:
                marker = "WRITE" if args.write else "WOULD"
                extra = " +heading" if stats["heading_inserted"] else ""
                sections = stats["law_sections_count"]
                print(f"  {marker} {stats['file']} "
                      f"(§:{sections}, date:{'✓' if stats['date_found'] else '✗'}"
                      f"{extra})")

        total_stats["by_source"][source_id] = source_count
        print(f"\n{source_id}: {source_count} files processed")

    # Summary
    print(f"\n{'=' * 60}")
    print(f"SUMMARY {'(DRY RUN)' if not args.write else ''}")
    print(f"{'=' * 60}")
    print(f"  Files processed:         {total_stats['processed']}")
    print(f"  By source:               {total_stats['by_source']}")
    print(f"  Skipped (already done):  {total_stats['skipped_has_frontmatter']}")
    print(f"  Skipped (file missing):  {total_stats['skipped_missing']}")
    print(f"  Dates extracted:         {total_stats['dates_found']}")
    print(f"  Dates missing:           {total_stats['dates_missing']}")
    print(f"  Headings inserted:       {total_stats['headings_inserted']}")
    print(f"  Total law_sections refs: {total_stats['total_law_sections']}")

    if not args.write:
        print(f"\nTo apply changes, run: python scripts/restructure_to_kdd.py --write")


if __name__ == "__main__":
    main()
