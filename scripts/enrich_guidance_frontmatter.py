#!/usr/bin/env python3
"""
Enrich DiBK guidance file frontmatter with missing metadata fields.

Adds: short_title, summary, topics, concepts, source_name, last_verified,
status, law_sections (moved from related).

Usage:
    python scripts/enrich_guidance_frontmatter.py                # Dry run (default)
    python scripts/enrich_guidance_frontmatter.py --write        # Write changes
    python scripts/enrich_guidance_frontmatter.py --dir sak10    # Only SAK10
    python scripts/enrich_guidance_frontmatter.py --dir tek17    # Only TEK17
    python scripts/enrich_guidance_frontmatter.py --chapter 4    # Only chapter 4
"""

import argparse
import os
import re
import sys
import yaml
from collections import Counter
from pathlib import Path

# ── Config ──────────────────────────────────────────────────────────────────

BASE_DIR = Path(__file__).parent.parent
VEILEDER_SAK10 = BASE_DIR / "data" / "veileder" / "sak10"
VEILEDER_TEK17 = BASE_DIR / "data" / "veileder" / "tek17"
TODAY = "2026-03-18"

# Chapter → primary topics mapping (manually curated from domain knowledge)
CHAPTER_TOPICS = {
    # SAK10 chapters
    "sak10-1": [],  # Generelle bestemmelser - no specific topic
    "sak10-2": ["soknadsplikt", "saksbehandling"],
    "sak10-3": ["soknadsplikt", "saksbehandling"],
    "sak10-4": ["unntak-soknadsplikt", "soknadsplikt"],
    "sak10-5": ["saksbehandling", "soknadsplikt"],
    "sak10-6": ["saksbehandling"],
    "sak10-7": ["saksbehandling"],
    "sak10-8": ["ferdigattest", "saksbehandling"],
    "sak10-9": ["tiltaksklasse", "ansvarsrett"],
    "sak10-10": ["ansvarsrett"],
    "sak10-11": ["ansvarsrett", "tiltaksklasse"],
    "sak10-12": ["ansvarsrett", "saksbehandling"],
    "sak10-13": ["ansvarsrett"],
    "sak10-14": ["tilsyn", "saksbehandling"],
    "sak10-15": ["tilsyn"],
    "sak10-16": ["overtredelsesgebyr", "ulovlighetsoppfoelging"],
    "sak10-17": ["refusjon"],
    "sak10-18": ["utbyggingsavtale"],
    "sak10-19": ["eksisterende-byggverk"],
    "sak10-20": ["overgangsbestemmelser"],
    # TEK17 chapters
    "tek17-1": [],  # Generelle bestemmelser
    "tek17-2": [],  # Dokumentasjon
    "tek17-3": [],  # Dokumentasjon av sikkerhet
    "tek17-4": [],  # Dokumentasjon for forvaltning
    "tek17-5": ["grad-av-utnytting", "bya"],
    "tek17-6": [],  # Beregnings- og måleregler
    "tek17-7": ["naturfare"],
    "tek17-8": ["universell-utforming"],
    "tek17-9": [],  # Ytre miljø
    "tek17-10": [],  # Konstruksjonssikkerhet
    "tek17-11": ["brannsikkerhet"],
    "tek17-12": ["universell-utforming"],
    "tek17-13": ["universell-utforming"],
    "tek17-14": [],  # Energi
    "tek17-15": [],  # Installasjoner
    "tek17-16": [],  # Forurensning
    "tek17-17": [],  # Ikrafttredelse
}

# Section-specific topic overrides (more precise than chapter-level)
SECTION_TOPICS = {
    "sak10-4-1": ["unntak-soknadsplikt", "soknadsplikt"],
    "sak10-4-2": ["unntak-soknadsplikt", "midlertidige-tiltak"],
    "sak10-4-3": ["unntak-soknadsplikt"],
    "sak10-4-4": ["unntak-soknadsplikt", "infrastruktur-tilknytning"],
    "sak10-5-1": ["saksbehandling", "soknadsplikt"],
    "sak10-5-2": ["saksbehandling"],
    "sak10-5-3": ["saksbehandling"],
    "sak10-5-4": ["saksbehandling", "soknadsplikt"],
    "sak10-6-1": ["saksbehandling"],
    "sak10-6-2": ["saksbehandling", "dispensasjon"],
    "sak10-6-3": ["saksbehandling", "byggetillatelse"],
    "sak10-6-4": ["rammetillatelse", "saksbehandling"],
    "sak10-6-5": ["igangsettingstillatelse", "saksbehandling"],
    "sak10-7-1": ["saksbehandling"],
    "sak10-7-2": ["saksbehandling"],
    "sak10-8-1": ["ferdigattest", "saksbehandling"],
    "sak10-8-2": ["ferdigattest", "midlertidig-brukstillatelse"],
    "sak10-9-1": ["tiltaksklasse"],
    "sak10-9-2": ["tiltaksklasse"],
    "sak10-12-2": ["ansvarsrett", "saksbehandling"],
    "sak10-14-2": ["tilsyn", "saksbehandling"],
    "sak10-14-3": ["tilsyn"],
    "sak10-15-1": ["tilsyn"],
    "sak10-15-3": ["tilsyn", "ulovlighetsoppfoelging"],
    "sak10-16-1": ["overtredelsesgebyr"],
    "tek17-5-2": ["grad-av-utnytting", "bya"],
    "tek17-5-3": ["grad-av-utnytting"],
    "tek17-5-4": ["grad-av-utnytting", "bya"],
    "tek17-7-2": ["naturfare"],
    "tek17-7-3": ["naturfare"],
    "tek17-7-4": ["naturfare"],
    "tek17-8-1": ["universell-utforming"],
    "tek17-8-2": ["universell-utforming"],
    "tek17-8-3": ["universell-utforming"],
    "tek17-8-4": ["universell-utforming"],
    "tek17-8-5": ["universell-utforming"],
    "tek17-8-6": ["universell-utforming"],
    "tek17-8-7": ["universell-utforming"],
    "tek17-8-8": ["universell-utforming"],
    "tek17-8-9": ["universell-utforming"],
    "tek17-8-10": ["universell-utforming"],
    "tek17-11-2": ["brannsikkerhet"],
    "tek17-11-3": ["brannsikkerhet"],
    "tek17-11-4": ["brannsikkerhet"],
    "tek17-11-6": ["brannsikkerhet"],
    "tek17-11-7": ["brannsikkerhet"],
    "tek17-11-8": ["brannsikkerhet"],
    "tek17-11-9": ["brannsikkerhet"],
    "tek17-11-10": ["brannsikkerhet"],
    "tek17-11-11": ["brannsikkerhet"],
    "tek17-11-12": ["brannsikkerhet"],
    "tek17-11-13": ["brannsikkerhet"],
    "tek17-11-14": ["brannsikkerhet"],
    "tek17-12-1": ["universell-utforming"],
    "tek17-12-2": ["universell-utforming"],
    "tek17-12-7": ["universell-utforming"],
}

# ── Keyword/concept extraction helpers ──────────────────────────────────────

# Common domain-specific terms to look for in body text
CONCEPT_PATTERNS = [
    # Tiltak og bygningstyper
    (r'\bgara(?:sje|sjer)\b', 'garasje'),
    (r'\bbod(?:er)?\b', 'bod'),
    (r'\btilbygg\b', 'tilbygg'),
    (r'\bpåbygg\b', 'påbygg'),
    (r'\blevegg(?:er)?\b', 'levegg'),
    (r'\bantenne(?:r)?\b', 'antenne'),
    (r'\bforstøtningsmur(?:er)?\b', 'forstøtningsmur'),
    (r'\buthus\b', 'uthus'),
    (r'\bboenhet(?:er)?\b', 'boenhet'),
    (r'\bbruksendr(?:ing|inger)\b', 'bruksendring'),
    (r'\bfasadeendr(?:ing|inger)\b', 'fasadeendring'),
    (r'\briving\b', 'riving'),
    (r'\bnabovar(?:sel|sling)\b', 'nabovarsling'),
    (r'\bnabosamtykke\b', 'nabosamtykke'),
    (r'\bdispensasjon(?:er)?\b', 'dispensasjon'),
    (r'\bferdigattest(?:er)?\b', 'ferdigattest'),
    (r'\bmidlertidig brukstillatelse\b', 'midlertidig-brukstillatelse'),
    (r'\brammetillatelse\b', 'rammetillatelse'),
    (r'\bigangsettingstillatelse\b', 'igangsettingstillatelse'),
    (r'\btiltaksklasse(?:r)?\b', 'tiltaksklasse'),
    (r'\bansvarsrett\b', 'ansvarsrett'),
    (r'\bkontrollforetak\b', 'kontrollforetak'),
    (r'\buavhengig kontroll\b', 'uavhengig-kontroll'),
    (r'\brisikoklasse(?:r)?\b', 'risikoklasse'),
    (r'\bbrannklasse(?:r)?\b', 'brannklasse'),
    (r'\brømning(?:svei(?:er)?)?\b', 'rømning'),
    (r'\bbrannmotstand\b', 'brannmotstand'),
    (r'\bbranncelle(?:r)?\b', 'branncelle'),
    (r'\bbrannalarmanlegg\b', 'brannalarmanlegg'),
    (r'\bsprinkleranlegg\b', 'sprinkleranlegg'),
    (r'\bBRA\b', 'BRA'),
    (r'\bBYA\b', 'BYA'),
    (r'\bgrad av utnytting\b', 'grad-av-utnytting'),
    (r'\bavstandskrav(?:et)?\b', 'avstandskrav'),
    (r'\bnabogrense(?:n)?\b', 'nabogrense'),
    (r'\bterrenginngrep\b', 'terrenginngrep'),
    (r'\bregulerings(?:plan|bestemmelse)\b', 'reguleringsplan'),
    (r'\bkommuneplan(?:en)?\b', 'kommuneplan'),
    (r'\bstrøm\b', 'elektriske-installasjoner'),
    (r'\bventilasjon\b', 'ventilasjon'),
    (r'\bheis(?:er)?\b', 'heis'),
    (r'\benergi(?:krav|rammer|tiltak)\b', 'energikrav'),
    (r'\bradon\b', 'radon'),
    (r'\bfukt(?:sikring)?\b', 'fuktsikring'),
    (r'\buniversell utforming\b', 'universell-utforming'),
    (r'\btilgjengelighet\b', 'tilgjengelighet'),
    (r'\bsnuareal\b', 'snuareal'),
    (r'\bflom(?:fare|nivå|sonekart)?\b', 'flom'),
    (r'\bskred(?:fare|sonekart)?\b', 'skredfare'),
    (r'\bovervann\b', 'overvann'),
    (r'\blydkrav\b', 'lydkrav'),
    (r'\bstøy\b', 'støy'),
    (r'\bkonstruksjons(?:sikkerhet|krav)\b', 'konstruksjonssikkerhet'),
    (r'\bdriftsbygning\b', 'driftsbygning'),
    (r'\bfrittliggende\b', 'frittliggende-bygg'),
    (r'\bovertr(?:edelsesgebyr)\b', 'overtredelsesgebyr'),
    (r'\btvangsmulkt\b', 'tvangsmulkt'),
    (r'\bpålegg\b', 'pålegg'),
    (r'\bsentral godkjenning\b', 'sentral-godkjenning'),
    (r'\brefusjon\b', 'refusjon'),
    (r'\butbyggingsavtale(?:r)?\b', 'utbyggingsavtale'),
]


def parse_frontmatter(content: str) -> tuple[dict | None, str]:
    """Parse YAML frontmatter and body from markdown content."""
    if not content.startswith("---"):
        return None, content
    parts = content.split("---", 2)
    if len(parts) < 3:
        return None, content
    try:
        fm = yaml.safe_load(parts[1])
    except yaml.YAMLError:
        return None, content
    return fm, parts[2]


def serialize_frontmatter(fm: dict, body: str) -> str:
    """Serialize frontmatter dict + body back to markdown."""
    # Custom YAML serialization to preserve field order and formatting
    lines = ["---"]

    # Ordered fields
    field_order = [
        "id", "type", "title", "short_title", "summary",
        "source_url", "source_name", "date", "last_verified",
        "status",
        "law_sections", "related", "topics", "concepts",
        "llm_enriched", "enrichment_version",
    ]

    written = set()
    for key in field_order:
        if key not in fm:
            continue
        written.add(key)
        val = fm[key]
        lines.append(format_yaml_field(key, val))

    # Any remaining fields
    for key, val in fm.items():
        if key not in written:
            lines.append(format_yaml_field(key, val))

    lines.append("---")
    return "\n".join(lines) + body


def format_yaml_field(key: str, val) -> str:
    """Format a single YAML field."""
    if val is None:
        return f"{key}:"
    if isinstance(val, bool):
        return f"{key}: {'true' if val else 'false'}"
    if isinstance(val, (int, float)):
        return f"{key}: {val}"
    if isinstance(val, str):
        # Use > for multi-line, quotes for single-line with special chars
        if "\n" in val:
            indent = "  "
            wrapped = val.strip().replace("\n", f"\n{indent}")
            return f"{key}: >\n{indent}{wrapped}"
        if any(c in val for c in ":#{}[]|>&*!%@`"):
            return f"{key}: '{val}'"
        if val.startswith("'") or val.startswith('"'):
            return f"{key}: '{val}'"
        # Quote dates
        if re.match(r"^\d{4}-\d{2}-\d{2}$", val):
            return f"{key}: '{val}'"
        return f"{key}: {val}"
    if isinstance(val, list):
        if not val:
            return f"{key}: []"
        lines = [f"{key}:"]
        for item in val:
            if isinstance(item, str):
                lines.append(f"- {item}")
            else:
                lines.append(f"- {item}")
        return "\n".join(lines)
    # Fallback
    return f"{key}: {val}"


def extract_short_title(title: str) -> str:
    """Extract short_title from full title.

    'DiBK veiledning til SAK10 § 4-1 — Tiltak som ikke krever søknad og tillatelse'
    -> 'SAK10 § 4-1 Tiltak som ikke krever søknad'
    """
    # Remove 'DiBK veiledning til ' prefix
    short = re.sub(r"^DiBK veiledning til\s+", "", title)
    # Replace em-dash with space
    short = short.replace(" — ", " ")
    short = short.replace("—", " ")
    # Truncate to ~70 chars
    if len(short) > 70:
        short = short[:67].rsplit(" ", 1)[0] + "..."
    return short


def extract_summary(body: str, title: str) -> str:
    """Extract a 2-4 sentence summary from the body text."""
    # Clean the body
    text = body.strip()

    # Skip chapter header lines
    lines = text.split("\n")
    content_lines = []
    for line in lines:
        stripped = line.strip()
        # Skip empty lines, headers, and chapter titles
        if not stripped:
            continue
        if stripped.startswith("#"):
            continue
        if stripped.startswith("Kapittel "):
            continue
        if stripped.startswith("## §"):
            continue
        if stripped.startswith("Innledning til veiledning"):
            continue
        if stripped.startswith("Veiledning til"):
            continue
        if stripped.startswith("| ") or stripped.startswith("|"):  # table rows
            continue
        if "|---|" in stripped:  # table separators
            continue
        if stripped.startswith("- "):  # bullet points
            continue
        if stripped.startswith("Tabell:"):  # table labels
            continue
        # Found a content paragraph
        content_lines.append(stripped)

    if not content_lines:
        return f"DiBK veiledning for {title.split('—')[-1].strip() if '—' in title else title}."

    # Take first 2-3 paragraphs, up to ~400 chars
    summary_text = ""
    for para in content_lines:
        if summary_text and len(summary_text) + len(para) > 400:
            break
        if summary_text:
            summary_text += " "
        summary_text += para

    # Trim to complete sentences if too long
    if len(summary_text) > 400:
        # Find last sentence boundary
        for end_char in [".", "!", "?"]:
            idx = summary_text[:400].rfind(end_char)
            if idx > 100:
                summary_text = summary_text[: idx + 1]
                break
        else:
            summary_text = summary_text[:397] + "..."

    return summary_text


def extract_concepts(body: str) -> list[str]:
    """Extract domain-specific concepts from body text."""
    found = set()
    body_lower = body.lower()
    for pattern, concept in CONCEPT_PATTERNS:
        if re.search(pattern, body, re.IGNORECASE):
            found.add(concept)

    # Also extract §-references as concepts
    section_refs = re.findall(r"§\s*(\d+-\d+[a-z]?)", body)
    # Don't add these as concepts - they go in related

    # Return sorted, deduplicated, max 10
    return sorted(found)[:10]


def extract_related_sections(body: str, primary_section: str) -> list[str]:
    """Extract cross-referenced sections from body text."""
    found = set()
    law_prefix = "pbl"

    # Match § X-Y patterns
    for match in re.finditer(r"(?:pbl\.?\s*)?§\s*(\d+-\d+[a-z]?)", body):
        sec = match.group(1)
        ref = f"pbl-{sec}"
        if ref != primary_section:
            found.add(ref)

    # Match SAK10 § X-Y
    for match in re.finditer(r"(?:SAK10|sak10|byggesaksforskriften)\s*§\s*(\d+-\d+[a-z]?)", body, re.IGNORECASE):
        sec = match.group(1)
        ref = f"sak10-{sec}"
        if ref != primary_section:
            found.add(ref)

    # Match TEK17 § X-Y
    for match in re.finditer(r"(?:TEK17|tek17|byggteknisk forskrift)\s*§\s*(\d+-\d+[a-z]?)", body, re.IGNORECASE):
        sec = match.group(1)
        ref = f"tek17-{sec}"
        if ref != primary_section:
            found.add(ref)

    return sorted(found)


def get_chapter_key(section_id: str) -> str:
    """Get chapter key from section id. E.g. 'sak10-4-1' -> 'sak10-4'."""
    parts = section_id.split("-")
    if len(parts) >= 2:
        return f"{parts[0]}-{parts[1]}"
    return section_id


def get_topics(section_id: str) -> list[str]:
    """Get topics for a section, using section-specific or chapter-level mapping."""
    if section_id in SECTION_TOPICS:
        return SECTION_TOPICS[section_id]

    chapter_key = get_chapter_key(section_id)
    if chapter_key in CHAPTER_TOPICS:
        return CHAPTER_TOPICS[chapter_key]

    return []


def enrich_file(filepath: Path, dry_run: bool = True) -> dict:
    """Enrich a single guidance file with missing frontmatter fields.

    Returns dict with stats about what was changed.
    """
    content = filepath.read_text(encoding="utf-8")
    fm, body = parse_frontmatter(content)

    if fm is None:
        return {"file": filepath.name, "status": "no_frontmatter"}

    if fm.get("type") != "veiledning":
        return {"file": filepath.name, "status": "not_veiledning"}

    changes = []
    section_id = fm.get("related", [""])[0] if fm.get("related") else ""

    # 1. law_sections: copy from related (veiledning is direct link)
    if "law_sections" not in fm and fm.get("related"):
        fm["law_sections"] = list(fm["related"])
        changes.append("law_sections")

    # 2. Keep related unchanged — build_hypergraph.py uses it for hyperedge creation
    # Cross-referenced sections are NOT added to avoid diluting Eckhoff metrics
    # The build script already parses §-refs from body text for veiledning type

    # 3. short_title
    if "short_title" not in fm:
        fm["short_title"] = extract_short_title(fm.get("title", ""))
        changes.append("short_title")

    # 4. summary
    if "summary" not in fm:
        fm["summary"] = extract_summary(body, fm.get("title", ""))
        changes.append("summary")

    # 5. source_name
    if "source_name" not in fm:
        fm["source_name"] = "DiBK"
        changes.append("source_name")

    # 6. last_verified
    if "last_verified" not in fm:
        fm["last_verified"] = TODAY
        changes.append("last_verified")

    # 7. status
    if "status" not in fm:
        fm["status"] = "gjeldende"
        changes.append("status")

    # 8. topics
    if "topics" not in fm:
        topics = get_topics(section_id)
        if topics:
            fm["topics"] = topics
            changes.append("topics")

    # 9. concepts
    if "concepts" not in fm:
        concepts = extract_concepts(body)
        if concepts:
            fm["concepts"] = concepts
            changes.append("concepts")

    # 10. LLM enrichment flags
    fm["llm_enriched"] = True
    fm["enrichment_version"] = 1

    if not changes:
        return {"file": filepath.name, "status": "no_changes"}

    if not dry_run:
        new_content = serialize_frontmatter(fm, body)
        filepath.write_text(new_content, encoding="utf-8")

    return {
        "file": filepath.name,
        "status": "enriched",
        "changes": changes,
        "section": section_id,
        "topics": fm.get("topics", []),
        "concepts": fm.get("concepts", []),
    }


def main():
    parser = argparse.ArgumentParser(description="Enrich guidance frontmatter")
    parser.add_argument("--write", action="store_true", help="Write changes (default: dry run)")
    parser.add_argument("--dir", choices=["sak10", "tek17"], help="Only process one directory")
    parser.add_argument("--chapter", type=str, help="Only process specific chapter number")
    parser.add_argument("--file", type=str, help="Only process a single file")
    args = parser.parse_args()

    dry_run = not args.write

    if dry_run:
        print("=== DRY RUN (use --write to apply changes) ===\n")

    dirs = []
    if args.dir == "sak10" or args.dir is None:
        dirs.append(("SAK10", VEILEDER_SAK10))
    if args.dir == "tek17" or args.dir is None:
        dirs.append(("TEK17", VEILEDER_TEK17))

    total_enriched = 0
    total_files = 0
    all_changes = Counter()

    for label, vdir in dirs:
        if not vdir.exists():
            print(f"Warning: {vdir} does not exist, skipping")
            continue

        files = sorted(vdir.glob("*.md"))
        if args.chapter:
            prefix = f"{'sak10' if 'sak10' in str(vdir) else 'tek17'}-{args.chapter}-"
            files = [f for f in files if f.name.startswith(prefix)]
        if args.file:
            files = [f for f in files if f.name == args.file]

        print(f"\n{'='*60}")
        print(f"  {label}: {len(files)} files")
        print(f"{'='*60}")

        for filepath in files:
            result = enrich_file(filepath, dry_run=dry_run)
            total_files += 1

            if result["status"] == "enriched":
                total_enriched += 1
                changes = result.get("changes", [])
                for c in changes:
                    all_changes[c] += 1
                topics_str = ", ".join(result.get("topics", []))
                concepts_str = ", ".join(result.get("concepts", [])[:5])
                print(f"  ✓ {result['file']}: +{len(changes)} fields "
                      f"[topics: {topics_str}] [concepts: {concepts_str[:50]}]")
            elif result["status"] == "no_changes":
                print(f"  - {result['file']}: already enriched")
            else:
                print(f"  ✗ {result['file']}: {result['status']}")

    print(f"\n{'='*60}")
    print(f"  Summary: {total_enriched}/{total_files} files enriched")
    print(f"{'='*60}")
    for change, count in all_changes.most_common():
        print(f"  {change}: {count} files")

    if dry_run:
        print(f"\n  (Dry run — use --write to apply)")


if __name__ == "__main__":
    main()
