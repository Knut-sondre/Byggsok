#!/usr/bin/env python3
"""Compile forarbeider from per-document bolks into per-§ files.

Reads all markdown files in data/incoming/forarbeider-ferdig/,
extracts T-items grouped by §, and generates one compiled file
per § in data/forarbeider/per-paragraf/.

Each output file merges ALL forarbeider sources for one PBL §,
with structured frontmatter (sources list) and content organized
by source document (newest first, highest authority first).

Usage:
    python scripts/compile_forarbeider_per_paragraf.py [--dry-run]
"""

from __future__ import annotations

import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = BASE_DIR / "data" / "incoming" / "forarbeider-ferdig"
OUTPUT_DIR = BASE_DIR / "data" / "forarbeider" / "per-paragraf"

# ---------------------------------------------------------------------------
# Source metadata: normalized IDs, short titles, dates, document types
# ---------------------------------------------------------------------------

# Map from filename prefix (before -bolk-) to source metadata.
# We identify sources by the document, not the bolk.
SOURCE_META: dict[str, dict] = {
    "innst-o-50": {
        "id": "innst-o-50-2008-2009",
        "short_title": "Innst. O. nr. 50 (2008-2009)",
        "date": "2009-03-05",
        "document_type": "innst",
        "heading": "Innst. O. nr. 50 (2008-2009) — Stortingets komitéinnstilling",
    },
    "nou-2003-24": {
        "id": "nou-2003-24",
        "short_title": "NOU 2003:24",
        "date": "2003-10-01",
        "document_type": "nou",
        "heading": "NOU 2003:24 — Mer effektiv bygningslovgivning",
    },
    "nou-2005-12": {
        "id": "nou-2005-12",
        "short_title": "NOU 2005:12",
        "date": "2005-06-28",
        "document_type": "nou",
        "heading": "NOU 2005:12 — Mer effektiv bygningslovgivning II",
    },
    "ot-prp-112": {
        "id": "ot-prp-112-2001-2002",
        "short_title": "Ot.prp. nr. 112 (2001-2002)",
        "date": "2002-06-28",
        "document_type": "ot-prp",
        "heading": "Ot.prp. nr. 112 (2001-2002) — Tidsfrister og forenklinger",
    },
    "ot-prp-45": {
        "id": "ot-prp-45-2007-2008",
        "short_title": "Ot.prp. nr. 45 (2007-2008)",
        "date": "2008-03-14",
        "document_type": "ot-prp",
        "heading": "Ot.prp. nr. 45 (2007-2008) — Byggesaksdelen",
    },
    "prop-64L": {
        "id": "prop-64-l-2020-2021",
        "short_title": "Prop. 64 L (2020-2021)",
        "date": "2021-03-19",
        "document_type": "prop-l",
        "heading": "Prop. 64 L (2020-2021) — Eksisterende byggverk og hyblifisering",
    },
    "prop-99L": {
        "id": "prop-99-l-2013-2014",
        "short_title": "Prop. 99 L (2013-2014)",
        "date": "2014-06-13",
        "document_type": "prop-l",
        "heading": "Prop. 99 L (2013-2014) — Forenklinger i byggesaksdelen",
    },
}

# Authority ordering: lower number = higher authority & newer
SOURCE_ORDER = {
    "prop-l": 0,
    "ot-prp": 1,
    "innst": 2,
    "nou": 3,
}


def _source_sort_key(meta: dict) -> tuple:
    """Sort key: authority type first, then date descending."""
    type_order = SOURCE_ORDER.get(meta["document_type"], 99)
    # Negate date for descending sort (newest first within same type)
    return (type_order, meta["date"][::-1])


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------


@dataclass
class TItem:
    """A single tolkningsbidrag (T-item) from a forarbeid."""

    heading: str  # e.g. "### T1: Beskrivende tittel"
    title: str  # The descriptive part after T-number
    citation: str  # e.g. "**Side 20-21**" or "**Seksjon 16.5**"
    body: str  # Full text content
    source_file: str  # Which bolk file this came from
    t_number: int  # Original T-number for ordering


@dataclass
class SectionData:
    """Collected T-items for one § from one source document."""

    section_id: str  # e.g. "lov:pbl§31-2"
    source_key: str  # e.g. "prop-64L"
    bolk_file: str  # Source bolk filename
    section_heading: str  # e.g. "## § 31-2 — Krav ved tiltak..."
    t_items: list[TItem] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------

# Match level-2 headings (we filter by Hypergraf-node markers in body)
RE_LEVEL2_HEADING = re.compile(
    r"^## (.+)$", re.MULTILINE
)

# Match hypergraf-node markers — handles both singular and plural
RE_HYPERGRAF_NODE = re.compile(
    r"\*\*Hypergraf-node[r]?:\*\*\s*(.+)"
)

# Extract lov: references from hypergraf-node line
RE_LOV_REF = re.compile(r"`(lov:[a-z0-9]+§[\d]+[a-z]?-[\d]+[a-z]?)`")

# Match T-item headings
RE_T_ITEM = re.compile(r"^### (T(\d+):\s*(.+))$", re.MULTILINE)

# Match source citation lines (bold line after T-heading)
RE_CITATION = re.compile(
    r"^\*\*(?:Side|Seksjon|Linje|Kap\.?)\s+.+\*\*$", re.MULTILINE
)

# Match mapping table start
RE_MAPPING_TABLE = re.compile(r"^## Mapping", re.MULTILINE)


def _identify_source_key(filename: str) -> str | None:
    """Extract source key from filename (before -bolk- or variant suffix)."""
    basename = Path(filename).stem
    for key in sorted(SOURCE_META.keys(), key=len, reverse=True):
        if basename.startswith(key):
            return key
    return None


def _parse_frontmatter(text: str) -> tuple[dict, str]:
    """Parse YAML frontmatter and return (metadata, body)."""
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        return {}, text
    fm_text = text[3:end].strip()
    body = text[end + 4:].strip()
    # Simple key: value parsing (no full YAML needed)
    meta = {}
    for line in fm_text.split("\n"):
        if ":" in line:
            key, _, val = line.partition(":")
            meta[key.strip()] = val.strip().strip('"').strip("'")
    return meta, body


def _split_sections(body: str) -> list[tuple[str, str, int]]:
    """Split body into (heading_text, section_body, start_pos) tuples.

    Splits on ALL ## headings. Filters later by Hypergraf-node markers.
    Stops at mapping table or Oppsummering sections.
    """
    # Find mapping table or summary sections to exclude
    for pattern in (RE_MAPPING_TABLE,):
        mapping_match = pattern.search(body)
        if mapping_match:
            body = body[: mapping_match.start()]

    sections = []
    matches = list(RE_LEVEL2_HEADING.finditer(body))

    for i, m in enumerate(matches):
        heading_text = m.group(1)
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        section_body = body[start:end].strip()
        sections.append((heading_text, section_body, m.start()))

    return sections


def _extract_lov_refs(section_body: str) -> list[str]:
    """Extract lov: references from hypergraf-node marker in section body."""
    refs = []
    for line in section_body.split("\n")[:10]:  # Marker is near top
        if "Hypergraf-node" in line or "Hypergraf-noder" in line:
            refs.extend(RE_LOV_REF.findall(line))
            # Don't break — there might be multiple marker lines
    return refs


def _parse_t_items(section_body: str, source_file: str) -> list[TItem]:
    """Parse T-items from a section body."""
    items = []
    matches = list(RE_T_ITEM.finditer(section_body))

    for i, m in enumerate(matches):
        full_heading = m.group(1)
        t_number = int(m.group(2))
        title = m.group(3)

        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(section_body)
        t_body = section_body[start:end].strip()

        # Extract citation (first bold line)
        citation = ""
        body_lines = t_body.split("\n")
        body_start = 0
        for j, line in enumerate(body_lines):
            stripped = line.strip()
            if stripped.startswith("**") and stripped.endswith("**") and (
                "Side" in stripped
                or "Seksjon" in stripped
                or "Linje" in stripped
                or "Kap." in stripped
                or "Kap " in stripped
            ):
                citation = stripped
                body_start = j + 1
                break

        actual_body = "\n".join(body_lines[body_start:]).strip()

        items.append(
            TItem(
                heading=full_heading,
                title=title,
                citation=citation,
                body=actual_body,
                source_file=source_file,
                t_number=t_number,
            )
        )

    return items


def parse_all_files() -> dict[str, dict[str, list[SectionData]]]:
    """Parse all ferdig files and group by §-ID and source.

    Returns: {section_id: {source_key: [SectionData, ...]}}
    The inner list may have multiple entries when the same § appears
    in multiple bolks of the same source document.
    """
    result: dict[str, dict[str, list[SectionData]]] = defaultdict(
        lambda: defaultdict(list)
    )

    files = sorted(INPUT_DIR.glob("*.md"))
    skipped = []

    for filepath in files:
        if filepath.stat().st_size < 100:  # Skip tiny files like "sa"
            skipped.append(filepath.name)
            continue

        source_key = _identify_source_key(filepath.name)
        if source_key is None:
            skipped.append(filepath.name)
            continue

        text = filepath.read_text(encoding="utf-8")
        _, body = _parse_frontmatter(text)

        sections = _split_sections(body)

        for heading_text, section_body, _ in sections:
            lov_refs = _extract_lov_refs(section_body)

            if not lov_refs:
                # Try to extract from heading using a simple pattern
                # Skip sections without mappable § references
                continue

            t_items = _parse_t_items(section_body, filepath.name)
            if not t_items:
                continue

            for ref in lov_refs:
                # Only include pbl, sak10, tek17 refs (skip esl etc.)
                if not any(
                    ref.startswith(f"lov:{law}")
                    for law in ("pbl", "sak10", "tek17")
                ):
                    continue

                sd = SectionData(
                    section_id=ref,
                    source_key=source_key,
                    bolk_file=filepath.name,
                    section_heading=heading_text,
                    t_items=t_items,
                )
                result[ref][source_key].append(sd)

    if skipped:
        print(f"Skipped files: {skipped}")

    return result


# ---------------------------------------------------------------------------
# Output generation
# ---------------------------------------------------------------------------


def _section_id_to_filename(section_id: str) -> str:
    """Convert 'lov:pbl§31-2' to 'pbl-31-2.md'."""
    # Strip 'lov:' prefix and replace § with -
    s = section_id.replace("lov:", "").replace("§", "-")
    return f"{s}.md"


def _section_id_to_title(section_id: str) -> str:
    """Convert 'lov:pbl§31-2' to 'PBL § 31-2'."""
    s = section_id.replace("lov:", "")
    law, para = s.split("§", 1)
    return f"{law.upper().rstrip('-')} § {para}"


def _format_t_item_heading(item: TItem, source_short: str) -> str:
    """Format T-item as a descriptive heading with citation."""
    # Use the descriptive title, add citation in parentheses
    citation_short = ""
    if item.citation:
        # Extract the citation content from bold markers
        c = item.citation.strip("*").strip()
        citation_short = f" ({c})"
    return f"### {item.title}{citation_short}"


def generate_per_section_file(
    section_id: str,
    sources: dict[str, list[SectionData]],
) -> str:
    """Generate markdown content for one per-§ compiled file."""

    title = _section_id_to_title(section_id)
    # Get section title from first available heading
    section_title_suffix = ""
    for source_data_list in sources.values():
        for sd in source_data_list:
            # Extract title from "§ 31-2 — Title" or "§ 31-2 - Title"
            h = sd.section_heading
            for sep in (" — ", " - "):
                if sep in h:
                    section_title_suffix = sep + h.split(sep, 1)[1]
                    break
            if section_title_suffix:
                break
        if section_title_suffix:
            break

    # Build sorted source list
    sorted_sources = []
    for source_key, data_list in sources.items():
        meta = SOURCE_META.get(source_key)
        if not meta:
            continue
        # Merge T-items across bolks, deduplicate by title
        all_items: list[TItem] = []
        seen_titles: set[str] = set()
        for sd in data_list:
            for item in sd.t_items:
                # Deduplicate by title (same T-item in different bolks)
                if item.title not in seen_titles:
                    all_items.append(item)
                    seen_titles.add(item.title)

        if all_items:
            sorted_sources.append((meta, all_items))

    # Sort sources by authority + date
    sorted_sources.sort(key=lambda x: _source_sort_key(x[0]))

    # Build frontmatter
    law_section = section_id.replace("lov:", "").replace("§", "-")
    fm_sources = []
    for meta, items in sorted_sources:
        fm_sources.append(
            f'  - id: {meta["id"]}\n'
            f'    short_title: "{meta["short_title"]}"\n'
            f'    date: "{meta["date"]}"\n'
            f"    document_type: {meta['document_type']}\n"
            f"    t_count: {len(items)}"
        )

    frontmatter = (
        f"---\n"
        f"id: forarbeid-{law_section}\n"
        f"type: forarbeid-kompilert\n"
        f"section: {section_id.replace('lov:', '')}\n"
        f'title: "Forarbeider til {title}{section_title_suffix}"\n'
        f"sources:\n"
        + "\n".join(fm_sources)
        + "\n"
        f"law_sections:\n"
        f"  - {law_section}\n"
        f"---\n"
    )

    # Build content sections
    content_parts = []
    for meta, items in sorted_sources:
        heading = meta["heading"]
        source_short = meta["short_title"]

        section_lines = [f"## {heading}\n"]

        # Sort T-items by their original T-number for consistent ordering
        items.sort(key=lambda x: x.t_number)

        for item in items:
            # Use descriptive heading with citation
            item_heading = _format_t_item_heading(item, source_short)
            section_lines.append(item_heading)
            if item.body:
                section_lines.append(item.body)
            section_lines.append("")  # Blank line

        content_parts.append("\n".join(section_lines))

    content = "\n---\n\n".join(content_parts)

    return frontmatter + "\n" + content


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main():
    dry_run = "--dry-run" in sys.argv

    print(f"Parsing files from {INPUT_DIR}...")
    all_data = parse_all_files()

    print(f"Found {len(all_data)} unique § references")

    # Count statistics
    total_t_items = 0
    total_sources = 0
    multi_source_count = 0

    for section_id, sources in sorted(all_data.items()):
        n_sources = len(sources)
        total_sources += n_sources
        if n_sources > 1:
            multi_source_count += 1
        for source_key, data_list in sources.items():
            for sd in data_list:
                total_t_items += len(sd.t_items)

    print(f"Total T-items collected: {total_t_items}")
    print(f"§§ with multiple sources: {multi_source_count}")
    print(f"Average sources per §: {total_sources / len(all_data):.1f}")

    if dry_run:
        print("\n--- DRY RUN: Would generate these files ---")
        for section_id in sorted(all_data.keys()):
            fname = _section_id_to_filename(section_id)
            sources = all_data[section_id]
            n_items = sum(
                len(item.t_items)
                for sl in sources.values()
                for item in sl
            )
            src_keys = sorted(sources.keys())
            print(f"  {fname} ({n_items} T-items from {src_keys})")
        print(f"\nTotal: {len(all_data)} files")
        return

    # Generate output files
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    generated = 0
    for section_id in sorted(all_data.keys()):
        sources = all_data[section_id]
        content = generate_per_section_file(section_id, sources)
        filename = _section_id_to_filename(section_id)
        outpath = OUTPUT_DIR / filename
        outpath.write_text(content, encoding="utf-8")
        generated += 1

    print(f"\nGenerated {generated} per-§ files in {OUTPUT_DIR}")

    # Validation: count T-items in output
    output_t_count = 0
    for f in OUTPUT_DIR.glob("*.md"):
        text = f.read_text(encoding="utf-8")
        output_t_count += len(re.findall(r"^### ", text, re.MULTILINE))

    print(f"T-items in output: {output_t_count} (input: {total_t_items})")
    if output_t_count < total_t_items:
        diff = total_t_items - output_t_count
        print(f"  Note: {diff} T-items not in output (sections without lov: refs or duplicates)")


if __name__ == "__main__":
    main()
