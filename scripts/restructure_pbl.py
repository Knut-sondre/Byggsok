#!/usr/bin/env python3
"""
Restructure tolkningsuttalelser/pbl/ files by adding YAML frontmatter.

This script:
1. Reads each .md file in tolkningsuttalelser/pbl/
2. Parses existing metadata (title, source URL, reference, date, etc.)
3. Extracts law section references from titles and content
4. Looks up theme from _index.yaml
5. Generates YAML frontmatter conforming to data/schema/frontmatter.schema.json
6. Cleans web artifacts (e.g. "Aktiver Javascript...")
7. Writes back the file with frontmatter + cleaned content
"""

import re
import sys
from pathlib import Path

import yaml

BASE_DIR = Path(__file__).resolve().parent.parent
PBL_DIR = BASE_DIR / "tolkningsuttalelser" / "pbl"
INDEX_FILE = PBL_DIR / "_index.yaml"

# === Regex patterns ===

# Match § references like: § 31-2, §§ 18-1, § 29-4 tredje ledd bokstav b
RE_SECTION = re.compile(r"§\s*(\d{1,2}-\d{1,2})")
# Match SAK10/TEK17 references
RE_SAK10 = re.compile(r"SAK10\s*§\s*(\d{1,2}-\d{1,2})")
RE_TEK17 = re.compile(r"TEK17?\s*§\s*(\d{1,2}-\d{1,2})")

# Match date in format DD.MM.YYYY
RE_DATE_DMY = re.compile(r"Dato:\s*(\d{1,2})\.(\d{1,2})\.(\d{4})")

# Clean artifacts
ARTIFACT_PATTERNS = [
    r"Aktiver Javascript i din nettleser for en bedre opplevelse på regjeringen\.no\s*",
    r"Opprinnelig utgitt av:.*?\n\s*",
]


def load_index() -> dict:
    """Load _index.yaml and return files and themes dicts."""
    with open(INDEX_FILE, "r", encoding="utf-8") as f:
        index = yaml.safe_load(f)
    return index.get("files", {}), index.get("themes", {})


def extract_title(text: str) -> str:
    """Extract title from first # heading."""
    match = re.match(r"^#\s+(.+)", text.strip())
    return match.group(1).strip() if match else ""


def extract_source_url(text: str) -> str:
    """Extract source URL from **Kilde:** line."""
    match = re.search(r"\*\*Kilde:\*\*\s*(https?://\S+)", text)
    return match.group(1).strip() if match else ""


def extract_referanse(text: str) -> str:
    """Extract case reference from **Referanse:** line."""
    match = re.search(r"\*\*Referanse:\*\*\s*(\S+)", text)
    return match.group(1).strip() if match else ""


def extract_var_referanse(text: str) -> str:
    """Extract reference from 'Vår referanse:' pattern in content."""
    # Pattern: "Vår referanse:\n\nXX/YYYY-Z" or "Vår referanse: XX/YYYY-Z"
    match = re.search(r"Vår referanse:\s*\n?\s*\n?\s*(\d{2}/\d+-\d+(?:\s+\w+)?)", text)
    if match:
        return match.group(1).strip()
    # Also try inline pattern
    match = re.search(r"Vår referanse:\s*(\d{2}/\d+-\d+)", text)
    return match.group(1).strip() if match else ""


def extract_mottaker(text: str) -> str:
    """Extract recipient from Mottaker: line."""
    match = re.search(r"Mottaker:\s*\n?\s*(.+?)(?:\n\n|\n\s*Vår)", text, re.DOTALL)
    if match:
        recipient = match.group(1).strip()
        # Clean up multi-line recipients
        recipient = re.sub(r"\s+", " ", recipient).strip()
        # Remove trailing whitespace artifacts
        recipient = recipient.rstrip()
        return recipient
    return ""


def extract_date(text: str) -> str:
    """Extract date from content, return as YYYY-MM-DD or empty string."""
    match = RE_DATE_DMY.search(text)
    if match:
        day, month, year = match.group(1), match.group(2), match.group(3)
        return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
    return ""


def extract_lovhenvisning(text: str) -> str:
    """Extract law references from **Lovhenvisning:** line."""
    match = re.search(r"\*\*Lovhenvisning:\*\*\s*(.+?)(?:\n|$)", text)
    return match.group(1).strip() if match else ""


def extract_sammendrag(text: str) -> str:
    """Extract summary from **Sammendrag:** line."""
    match = re.search(r"\*\*Sammendrag:\*\*\s*(.+?)(?:\n---|\n\n|$)", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return ""


def extract_law_sections(title: str, lovhenvisning: str = "") -> list[str]:
    """Extract law section IDs from title and lovhenvisning.

    Returns list like ['pbl-31-2', 'pbl-18-1'] etc.
    """
    sections = set()

    combined = f"{title} {lovhenvisning}"

    # PBL sections
    for match in RE_SECTION.finditer(combined):
        sec = match.group(1)
        sections.add(f"pbl-{sec}")

    # SAK10 sections
    for match in RE_SAK10.finditer(combined):
        sec = match.group(1)
        sections.add(f"sak10-{sec}")

    # TEK17 sections
    for match in RE_TEK17.finditer(combined):
        sec = match.group(1)
        sections.add(f"tek17-{sec}")

    # Handle chapter references like "kap. 32" → pbl-32
    kap_matches = re.findall(r"kap\.?\s*(\d{1,2})", combined)
    for kap in kap_matches:
        sections.add(f"pbl-kap{kap}")

    return sorted(sections)


def year_from_filename(filename: str) -> str:
    """Extract year from filename like '10_2102-3' → '2010' or 'id3017102' → ''."""
    match = re.match(r"(\d{2})_", filename)
    if match:
        yy = int(match.group(1))
        year = 2000 + yy if yy < 50 else 1900 + yy
        return str(year)
    return ""


def make_short_title(title: str) -> str:
    """Generate a short title like 'KDD om § 31-2' from the full title."""
    # Extract the section reference portion (everything before the dash/description)
    match = re.match(r"(§§?\s*[\d-]+(?:\s*(?:og|,)\s*§?\s*[\d-]+)*)", title)
    if match:
        sec_part = match.group(1).strip()
        return f"KDD om {sec_part}"
    # Fall back to first ~50 chars of title
    short = title[:50]
    if len(title) > 50:
        short = short.rsplit(" ", 1)[0] + "…"
    return short


def make_id(file_id: str) -> str:
    """Generate a frontmatter ID from file ID."""
    # Clean up: replace underscores with dashes, ensure lowercase
    clean = file_id.replace("_", "-").lower()
    return f"pbl-{clean}"


def topics_from_theme(theme_ids: list[str], themes_def: dict) -> list[str]:
    """Convert theme IDs to topic keywords."""
    topics = []
    for tid in theme_ids:
        if tid:
            # Use the theme ID itself as a topic (it's already kebab-case)
            topics.append(tid.replace("-", " "))
    return topics if topics else ["byggesak"]


def generate_summary_from_title(title: str) -> str:
    """Generate a basic summary from the title when no explicit summary exists."""
    # Strip leading § reference to get the descriptive part
    match = re.match(r"§§?\s*[\d-]+(?:\s*(?:og|,)\s*§?\s*[\d-]+)*\s*[-–—]\s*(.+)", title)
    if match:
        description = match.group(1).strip()
        # Avoid "om Om" → lowercase first char if uppercase
        first = description[0].lower() if description[0].isupper() else description[0]
        # Avoid double "om" ("om om ...")
        desc_lower = f"{first}{description[1:]}"
        if desc_lower.startswith("om "):
            return f"KDD-tolkningsuttalelse {desc_lower}"
        return f"KDD-tolkningsuttalelse om {desc_lower}"
    return f"KDD-tolkningsuttalelse: {title}"


def clean_content(text: str) -> str:
    """Remove web artifacts and metadata lines that are now in frontmatter."""
    lines = text.split("\n")
    cleaned_lines = []
    skip_until_content = False
    found_first_hr = False
    metadata_section = True

    i = 0
    while i < len(lines):
        line = lines[i]

        # Remove "Aktiver Javascript..." artifact
        if "Aktiver Javascript" in line:
            i += 1
            # Skip blank line after
            if i < len(lines) and lines[i].strip() == "":
                i += 1
            continue

        # Remove "Opprinnelig utgitt av:" artifact
        if line.strip().startswith("Opprinnelig utgitt av:"):
            i += 1
            # Skip blank line after
            if i < len(lines) and lines[i].strip() == "":
                i += 1
            continue

        cleaned_lines.append(line)
        i += 1

    return "\n".join(cleaned_lines)


def build_frontmatter(file_id: str, file_info: dict, text: str,
                      themes_def: dict) -> str:
    """Build YAML frontmatter string for a file."""
    title = extract_title(text)
    source_url = extract_source_url(text)
    lovhenvisning = extract_lovhenvisning(text)
    sammendrag = extract_sammendrag(text)

    # Get case reference: prefer **Referanse:** header, fall back to content
    case_ref = extract_referanse(text)
    if not case_ref:
        case_ref = extract_var_referanse(text)
    # Also check _index.yaml reference
    idx_ref = file_info.get("reference", "")
    if idx_ref and not case_ref:
        case_ref = str(idx_ref)
    elif not case_ref:
        case_ref = ""

    # Get date
    date = extract_date(text)
    if not date:
        year = year_from_filename(file_id)
        if year:
            date = f"{year}-01-01"  # Approximate

    # Get mottaker
    mottaker = extract_mottaker(text)

    # Get law sections
    law_sections = extract_law_sections(title, lovhenvisning)

    # Get theme(s) from _index.yaml
    theme_ids = file_info.get("themes", None)
    if theme_ids is None:
        single_theme = file_info.get("theme", "")
        theme_ids = [single_theme] if single_theme else []
    elif isinstance(theme_ids, str):
        theme_ids = [theme_ids] if theme_ids else []

    topics = topics_from_theme(theme_ids, themes_def)

    # Summary: use explicit if available, otherwise generate
    summary = sammendrag if sammendrag else generate_summary_from_title(title)

    # Build YAML dict
    fm = {
        "id": make_id(file_id),
        "type": "tolkningsuttalelse",
        "title": title,
        "short_title": make_short_title(title),
        "summary": summary,
        "topics": topics,
        "source_url": source_url,
        "source_name": "KDD",
        "date": date if date else "unknown",
        "status": "gjeldende",
        "issuer": "KDD",
        "case_reference": str(case_ref),
        "law_sections": law_sections if law_sections else ["pbl"],
    }

    # Add optional fields
    if mottaker:
        fm["recipient"] = mottaker

    # Build YAML string manually to control formatting
    lines = ["---"]
    lines.append(f"id: {fm['id']}")
    lines.append(f"type: {fm['type']}")
    lines.append(f'title: "{_yaml_escape(fm["title"])}"')
    lines.append(f'short_title: "{_yaml_escape(fm["short_title"])}"')
    lines.append(f"summary: >")
    # Wrap summary at ~78 chars
    for wrap_line in _wrap_text(fm["summary"], 78):
        lines.append(f"  {wrap_line}")
    lines.append("topics:")
    for t in fm["topics"]:
        lines.append(f"  - {t}")
    lines.append(f"source_url: {fm['source_url']}")
    lines.append(f"source_name: {fm['source_name']}")
    lines.append(f'date: "{fm["date"]}"')
    lines.append(f"status: {fm['status']}")
    lines.append(f"issuer: {fm['issuer']}")
    lines.append(f'case_reference: "{fm["case_reference"]}"')
    lines.append("law_sections:")
    for s in fm["law_sections"]:
        lines.append(f"  - {s}")
    if mottaker:
        lines.append(f'recipient: "{_yaml_escape(mottaker)}"')
    lines.append("---")
    return "\n".join(lines)


def _yaml_escape(s: str) -> str:
    """Escape special characters for YAML double-quoted strings."""
    return s.replace("\\", "\\\\").replace('"', '\\"')


def _wrap_text(text: str, width: int) -> list[str]:
    """Simple word-wrap for summary text."""
    words = text.split()
    lines = []
    current = []
    current_len = 0
    for w in words:
        if current_len + len(w) + 1 > width and current:
            lines.append(" ".join(current))
            current = [w]
            current_len = len(w)
        else:
            current.append(w)
            current_len += len(w) + 1
    if current:
        lines.append(" ".join(current))
    return lines if lines else [""]


def restructure_file(md_path: Path, file_id: str, file_info: dict,
                     themes_def: dict, dry_run: bool = False) -> dict:
    """Restructure a single file. Returns stats dict."""
    text = md_path.read_text(encoding="utf-8")

    # Skip files that already have frontmatter
    if text.strip().startswith("---"):
        return {"status": "skipped", "reason": "already has frontmatter"}

    # Build frontmatter
    frontmatter = build_frontmatter(file_id, file_info, text, themes_def)

    # Clean content
    cleaned = clean_content(text)

    # Combine frontmatter + cleaned content
    # Add a blank line after frontmatter before the content
    new_content = frontmatter + "\n\n" + cleaned.lstrip("\n")

    if dry_run:
        return {"status": "would_write", "preview": new_content[:500]}

    md_path.write_text(new_content, encoding="utf-8")
    return {"status": "written"}


def main():
    dry_run = "--dry-run" in sys.argv
    single_file = None
    for arg in sys.argv[1:]:
        if not arg.startswith("--"):
            single_file = arg
            break

    files_def, themes_def = load_index()

    if single_file:
        # Process single file for testing
        file_id = single_file
        md_path = PBL_DIR / f"{file_id}.md"
        if not md_path.exists():
            print(f"ERROR: {md_path} not found")
            sys.exit(1)
        file_info = files_def.get(file_id, {})
        result = restructure_file(md_path, file_id, file_info, themes_def,
                                  dry_run=dry_run)
        print(f"{file_id}: {result['status']}")
        if "preview" in result:
            print(result["preview"])
        return

    # Process all files
    stats = {"written": 0, "skipped": 0, "missing": 0, "errors": 0}

    for file_id, file_info in files_def.items():
        file_id_str = str(file_id)
        md_path = PBL_DIR / f"{file_id_str}.md"

        if not md_path.exists():
            print(f"  WARN: {md_path.name} not found, skipping")
            stats["missing"] += 1
            continue

        try:
            result = restructure_file(md_path, file_id_str, file_info,
                                      themes_def, dry_run=dry_run)
            if result["status"] == "written":
                stats["written"] += 1
            elif result["status"] == "would_write":
                stats["written"] += 1
                if dry_run:
                    print(f"  {file_id_str}: would write")
            else:
                stats["skipped"] += 1
                print(f"  {file_id_str}: {result['status']} ({result.get('reason', '')})")
        except Exception as e:
            print(f"  ERROR {file_id_str}: {e}")
            stats["errors"] += 1

    # Also process .md files not in _index.yaml (should not happen, but be safe)
    indexed_ids = set(str(k) for k in files_def.keys())
    for md_path in sorted(PBL_DIR.glob("*.md")):
        stem = md_path.stem
        if stem not in indexed_ids and stem != "_index":
            print(f"  WARN: {stem} not in _index.yaml, skipping")

    action = "Would restructure" if dry_run else "Restructured"
    print(f"\n{action}: {stats['written']} files")
    print(f"Skipped: {stats['skipped']}")
    print(f"Missing: {stats['missing']}")
    print(f"Errors: {stats['errors']}")


if __name__ == "__main__":
    main()
