#!/usr/bin/env python3
"""Generate markdown files for rettspraksis from research/data/rettspraksis.yaml.

Creates one .md file per court ruling in data/rettspraksis/ with proper
frontmatter following the project's conventions.
"""

import yaml
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
YAML_FILE = BASE_DIR / "research" / "data" / "rettspraksis.yaml"
OUTPUT_DIR = BASE_DIR / "data" / "rettspraksis"

# Map section refs (pbl§19-2) to readable format
def section_display(ref: str) -> str:
    """Convert pbl§19-2 to pbl. § 19-2."""
    for law in ("pbl", "sak10", "tek17"):
        if ref.startswith(f"{law}§"):
            sec = ref[len(law)+1:]
            return f"{law}. § {sec}"
    return ref

# Map section refs to related IDs (pbl§19-2 -> pbl-19-2)
def section_to_related(ref: str) -> str:
    """Convert pbl§19-2 to pbl-19-2."""
    return ref.replace("§", "-")

# Map themes to Norwegian display names
THEME_NAMES = {
    "strandsone": "Strandsone",
    "ulovlighetsoppfoelging": "Ulovlighetsoppfølging",
    "dispensasjon": "Dispensasjon",
    "bruksendring": "Bruksendring",
    "soknadsplikt": "Søknadsplikt",
    "bortfall-av-tillatelse": "Bortfall av tillatelse",
    "rekkefolgekrav": "Rekkefølgekrav",
    "plankrav": "Plankrav",
    "infrastruktur-tilknytning": "Infrastruktur og tilknytning",
    "ansvarsrett": "Ansvarsrett",
    "saksbehandling": "Saksbehandling",
    "avstand-hovedregel": "Avstandskrav",
    "eksisterende-byggverk": "Eksisterende byggverk",
    "tilsyn": "Tilsyn",
}

RESULT_NAMES = {
    "opphevet": "Opphevet",
    "stadfestet": "Stadfestet",
    "domfellelse": "Domfellelse",
    "frifinnelse": "Frifinnelse",
}


def generate_md(ruling: dict) -> str:
    """Generate markdown content for a court ruling."""
    dom_id = ruling["id"].replace("dom:", "")
    title = ruling.get("title", "")
    date_str = ruling.get("date", "")
    court = ruling.get("court", "")
    reference = ruling.get("reference", "")
    url = ruling.get("url", "")
    result = ruling.get("result", "")
    dissent = ruling.get("dissent", False)
    ratio = ruling.get("ratio", "").strip()
    section_refs = ruling.get("sections", [])
    theme_ids = ruling.get("themes", [])

    # Build frontmatter
    topics_yaml = "\n".join(f"  - {t}" for t in theme_ids)
    sections_yaml = "\n".join(f"  - {section_to_related(s)}" for s in section_refs) if section_refs else ""

    # Build summary from ratio (first 1-2 sentences, max ~400 chars)
    summary = ratio
    if len(summary) > 400:
        # Try to cut at sentence boundary
        cut = summary[:400].rfind(".")
        if cut > 200:
            summary = summary[:cut+1]
        else:
            summary = summary[:397] + "..."

    # Build section display for body
    sections_display = ", ".join(section_display(s) for s in section_refs)

    # Determine result text
    result_text = RESULT_NAMES.get(result, result.title())
    dissent_text = " (dissens)" if dissent else ""

    md = f"""---
id: {dom_id}
type: rettspraksis
title: "{title}"
short_title: "{reference}"
court: "{court}"
reference: "{reference}"
date: "{date_str}"
result: "{result}"
dissent: {str(dissent).lower()}
summary: >
  {summary}
topics:
{topics_yaml}
source_url: {url}
source_name: Lovdata
last_verified: "2026-02-23"
status: gjeldende
"""
    if sections_yaml:
        md += f"""related:
{sections_yaml}
"""
    md += f"""---

# {reference} — {title}

> **Domstol:** {court} | **Dato:** {date_str} | **Resultat:** {result_text}{dissent_text}
>
> **Referanse:** [{reference}]({url})

"""
    if section_refs:
        md += f"## Berørte bestemmelser\n\n"
        for s in section_refs:
            md += f"- {section_display(s)}\n"
        md += "\n"

    md += f"""## Sammendrag (ratio decidendi)

{ratio}

## Temaer

"""
    for t in theme_ids:
        display = THEME_NAMES.get(t, t.replace("-", " ").title())
        md += f"- {display}\n"

    return md


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with open(YAML_FILE, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    count = 0
    for court_key in ("hoeyesterett", "lagmannsrett"):
        rulings = data.get(court_key, [])
        for ruling in rulings:
            dom_id = ruling["id"].replace("dom:", "")
            filename = f"{dom_id}.md"
            md_content = generate_md(ruling)

            out_path = OUTPUT_DIR / filename
            out_path.write_text(md_content, encoding="utf-8")
            count += 1
            print(f"  Created {filename}")

    print(f"\nTotal: {count} markdown files created in {OUTPUT_DIR}")

    # Generate _index.yaml
    generate_index(data)


def generate_index(data: dict):
    """Generate _index.yaml for the rettspraksis directory."""
    documents = []

    for court_key, label in [("hoeyesterett", "Høyesterett"), ("lagmannsrett", "Lagmannsrett")]:
        rulings = data.get(court_key, [])
        for ruling in rulings:
            dom_id = ruling["id"].replace("dom:", "")
            title = ruling.get("title", "")
            reference = ruling.get("reference", "")
            themes = ruling.get("themes", [])

            documents.append({
                "id": dom_id,
                "title": f"{reference} — {title}",
                "file": f"{dom_id}.md",
                "status": "ferdig",
                "court": label,
                "topics": themes,
            })

    index = {
        "title": "Rettspraksis",
        "description": (
            "Rettspraksis fra Høyesterett og lagmannsrettene om plan- og bygningsrett. "
            "Avgjørelsene tolker og anvender bestemmelser i plan- og bygningsloven (pbl), "
            "byggesaksforskriften (SAK10) og byggteknisk forskrift (TEK17). "
            "Høyesterettsdommer har prejudikatsverdi og er tungtveiende rettskilder."
        ),
        "sources": [
            {
                "id": "domstol",
                "name": "domstol.no",
                "url": "https://www.domstol.no/",
                "description": "Norges domstoler — avgjørelser publiseres her.",
            },
            {
                "id": "lovdata",
                "name": "Lovdata",
                "url": "https://lovdata.no/",
                "description": "Lovdata publiserer rettspraksis i fulltekst (delvis bak betalingsmur).",
            },
        ],
        "documents": documents,
    }

    index_path = OUTPUT_DIR / "_index.yaml"
    with open(index_path, "w", encoding="utf-8") as f:
        yaml.dump(index, f, default_flow_style=False, allow_unicode=True, sort_keys=False, width=100)

    print(f"  Created _index.yaml with {len(documents)} entries")


if __name__ == "__main__":
    main()
