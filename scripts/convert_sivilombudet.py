#!/usr/bin/env python3
"""
Convert Sivilombudet JSON data into markdown files and _index.yaml
for integration into the Byggsok hypergraph.

Reads:
  sivilombudet/pbl-uttalelser-index.json    (metadata + pbl references)
  sivilombudet/pbl-uttalelser-fulltekst.json (full statement text)

Produces:
  tolkningsuttalelser/sivilombudet/_index.yaml
  tolkningsuttalelser/sivilombudet/somb_YYYY_NNNN.md  (one per statement)
"""

import json
import re
import sys
from pathlib import Path

import yaml

BASE_DIR = Path(__file__).resolve().parent.parent
INDEX_JSON = BASE_DIR / "sivilombudet" / "pbl-uttalelser-index.json"
FULLTEKST_JSON = BASE_DIR / "sivilombudet" / "pbl-uttalelser-fulltekst.json"
OUTPUT_DIR = BASE_DIR / "tolkningsuttalelser" / "sivilombudet"

# Regex to parse pbl_referanser like "plan- og bygningsloven § 29-4 andre ledd"
RE_PBL_REF = re.compile(r"§\s*(\d{1,2}-\d{1,2})")

# Map from pbl section ranges to theme IDs (based on existing theme definitions)
SECTION_TO_THEME = {
    "1-1": "saksbehandling",
    "1-4": "saksbehandling",
    "1-6": "saksbehandling",
    "1-7": "saksbehandling",
    "1-8": "strandsone",
    "1-9": "saksbehandling",
    "19-1": "dispensasjon",
    "19-2": "dispensasjon",
    "19-3": "dispensasjon",
    "19-4": "dispensasjon",
    "20-1": "soknadsplikt",
    "20-2": "soknadsplikt",
    "20-3": "soknadsplikt",
    "20-4": "soknadsplikt",
    "20-5": "unntak-soknadsplikt",
    "21-1": "saksbehandling",
    "21-2": "saksbehandling",
    "21-3": "saksbehandling",
    "21-4": "saksbehandling",
    "21-5": "saksbehandling",
    "21-6": "saksbehandling",
    "21-7": "saksbehandling",
    "21-8": "saksbehandling",
    "21-9": "bortfall-av-tillatelse",
    "21-10": "ferdigattest",
    "25-1": "tilsyn",
    "25-2": "tilsyn",
    "26-1": "fradeling",
    "27-1": "infrastruktur-tilknytning",
    "27-2": "infrastruktur-tilknytning",
    "27-3": "infrastruktur-tilknytning",
    "27-4": "infrastruktur-tilknytning",
    "28-1": "naturfare",
    "29-1": "estetikk",
    "29-2": "estetikk",
    "29-4": "avstand-hovedregel",
    "30-5": "midlertidige-tiltak",
    "31-2": "eksisterende-byggverk",
    "31-6": "eksisterende-byggverk",
    "32-1": "ulovlighetsoppfoelging",
    "32-2": "ulovlighetsoppfoelging",
    "32-3": "ulovlighetsoppfoelging",
    "32-4": "ulovlighetsoppfoelging",
    "32-5": "ulovlighetsoppfoelging",
    "32-6": "ulovlighetsoppfoelging",
    "32-7": "ulovlighetsoppfoelging",
    "32-8": "ulovlighetsoppfoelging",
    "32-9": "ulovlighetsoppfoelging",
    "32-10": "ulovlighetsoppfoelging",
    "33-1": "gebyr",
    "33-2": "gebyr",
}


def saksnummer_to_file_id(saksnummer: str) -> str:
    """Convert saksnummer like '2025/171' to file ID 'somb_2025_171'."""
    return "somb_" + saksnummer.replace("/", "_")


def parse_dato(dato_str: str) -> str | None:
    """Convert date like '17.09.2025' to ISO format '2025-09-17'."""
    m = re.match(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", dato_str)
    if m:
        day, month, year = m.groups()
        return f"{year}-{int(month):02d}-{int(day):02d}"
    return None


def extract_pbl_sections(pbl_referanser: list[str]) -> list[str]:
    """Extract section numbers from pbl_referanser strings."""
    sections = set()
    for ref in pbl_referanser:
        for m in RE_PBL_REF.finditer(ref):
            sections.add(m.group(1))
    return sorted(sections)


def infer_themes(sections: list[str]) -> list[str]:
    """Infer themes from referenced sections."""
    themes = set()
    for sec in sections:
        theme = SECTION_TO_THEME.get(sec)
        if theme:
            themes.add(theme)
    # Fallback: if no specific theme found, use "saksbehandling"
    if not themes and sections:
        themes.add("saksbehandling")
    return sorted(themes)


def make_markdown(entry: dict, fulltekst: str) -> str:
    """Create markdown content for a sivilombudet statement."""
    title = entry.get("tittel", "Uten tittel")
    saksnr = entry.get("saksnummer", "?")
    dato = entry.get("dato", "?")
    url = entry.get("url", "")
    pbl_refs = entry.get("pbl_referanser", [])

    lines = [
        f"# {title}",
        "",
        f"**Saksnummer:** {saksnr}",
        f"**Dato:** {dato}",
        f"**Kilde:** Sivilombudet",
    ]
    if url:
        lines.append(f"**URL:** {url}")
    if pbl_refs:
        lines.append(f"**PBL-referanser:** {', '.join(pbl_refs)}")
    lines.append("")
    lines.append("---")
    lines.append("")

    # Clean up the full text
    text = fulltekst.strip()
    # Wrap long paragraphs for readability
    lines.append(text)
    lines.append("")

    return "\n".join(lines)


def main():
    # Load JSON files
    print("Loading Sivilombudet JSON data...")
    with open(INDEX_JSON, "r", encoding="utf-8") as f:
        index_data = json.load(f)
    with open(FULLTEKST_JSON, "r", encoding="utf-8") as f:
        fulltekst_data = json.load(f)

    index_entries = index_data.get("uttalelser", [])
    fulltekst_entries = fulltekst_data.get("uttalelser", [])

    # Build lookup from saksnummer → full text
    fulltekst_lookup = {}
    for entry in fulltekst_entries:
        saksnr = entry.get("saksnummer", "")
        fulltekst_lookup[saksnr] = entry.get("uttalelse", "")

    print(f"  Index entries: {len(index_entries)}")
    print(f"  Full-text entries: {len(fulltekst_entries)}")

    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Collect all themes used (will be defined in _index.yaml)
    all_themes_used = set()

    # Process each entry
    files_def = {}
    skipped = 0
    seen_ids = set()
    for entry in index_entries:
        saksnr = entry.get("saksnummer", "")
        if not saksnr:
            skipped += 1
            continue

        file_id = saksnummer_to_file_id(saksnr)
        # Handle duplicate saksnummer by appending suffix
        if file_id in seen_ids:
            file_id = file_id + "b"
        seen_ids.add(file_id)
        title = entry.get("tittel", "Uten tittel")
        dato = entry.get("dato", "")
        url = entry.get("url", "")
        pbl_refs = entry.get("pbl_referanser", [])

        # Parse date
        iso_date = parse_dato(dato) if dato else None

        # Extract sections and infer themes
        sections = extract_pbl_sections(pbl_refs)
        themes = infer_themes(sections)
        all_themes_used.update(themes)

        # Get full text
        fulltekst = fulltekst_lookup.get(saksnr, "")

        # Write markdown file
        md_content = make_markdown(entry, fulltekst)
        md_path = OUTPUT_DIR / f"{file_id}.md"
        md_path.write_text(md_content, encoding="utf-8")

        # Build _index.yaml entry
        file_entry = {
            "title": title,
            "reference": saksnr,
            "source": url,
        }
        if len(themes) == 1:
            file_entry["theme"] = themes[0]
        elif len(themes) > 1:
            file_entry["themes"] = themes
        else:
            file_entry["theme"] = "saksbehandling"

        files_def[file_id] = file_entry

    # Build _index.yaml with theme definitions
    # Reuse theme definitions from the pbl source
    theme_defs = {
        "dispensasjon": {
            "title": "Dispensasjon",
            "description": "Dispensasjon fra plan, lov og forskrift",
            "paragraphs": ["§ 19-2", "§ 19-4"],
        },
        "soknadsplikt": {
            "title": "Søknadsplikt",
            "description": "Hva er søknadspliktig? Spesifikke tiltak og tiltaksbegrep",
            "paragraphs": ["§ 20-1", "§ 20-2", "§ 20-3"],
        },
        "unntak-soknadsplikt": {
            "title": "Unntak fra søknadsplikt",
            "description": "Tiltak unntatt fra søknadsplikt",
            "paragraphs": ["§ 20-5"],
        },
        "saksbehandling": {
            "title": "Saksbehandling",
            "description": "Saksbehandlingsregler, tidsfrister, samordning, forvaltningsrett",
            "paragraphs": ["§ 21-4", "§ 21-7"],
        },
        "ulovlighetsoppfoelging": {
            "title": "Ulovlighetsoppfølging",
            "description": "Ulovlige tiltak, pålegg, tvangsmulkt, overtredelsesgebyr",
            "paragraphs": ["kap. 32"],
        },
        "avstand-hovedregel": {
            "title": "Avstandskrav – hovedregel",
            "description": "4-metersregelen, høydeberegning, måling av avstand",
            "paragraphs": ["§ 29-4"],
        },
        "strandsone": {
            "title": "Strandsone",
            "description": "Byggeforbud i 100-metersbeltet",
            "paragraphs": ["§ 1-8"],
        },
        "bortfall-av-tillatelse": {
            "title": "Bortfall av tillatelse",
            "description": "Tidsfrister, bortfall, gjenopptakelse",
            "paragraphs": ["§ 21-9"],
        },
        "eksisterende-byggverk": {
            "title": "Eksisterende byggverk",
            "description": "Tiltak på eksisterende byggverk, krav ved endring",
            "paragraphs": ["§ 31-2", "§ 31-6"],
        },
        "naturfare": {
            "title": "Naturfare",
            "description": "Sikkerhet mot naturpåkjenninger, flom, skred",
            "paragraphs": ["§ 28-1"],
        },
        "tilsyn": {
            "title": "Tilsyn",
            "description": "Kommunalt tilsyn med byggesaker",
            "paragraphs": ["§ 25-1", "§ 25-2"],
        },
        "fradeling": {
            "title": "Fradeling",
            "description": "Fradeling av eiendom",
            "paragraphs": ["§ 26-1"],
        },
        "ferdigattest": {
            "title": "Ferdigattest",
            "description": "Ferdigstillelse og ferdigattest",
            "paragraphs": ["§ 21-10"],
        },
        "estetikk": {
            "title": "Estetikk",
            "description": "Visuelle kvaliteter, estetiske krav",
            "paragraphs": ["§ 29-1", "§ 29-2"],
        },
        "infrastruktur-tilknytning": {
            "title": "Infrastruktur og tilknytning",
            "description": "Vei, vann, avløp, tilknytningsplikt",
            "paragraphs": ["§ 27-1", "§ 27-2"],
        },
        "midlertidige-tiltak": {
            "title": "Midlertidige tiltak",
            "description": "Midlertidige og flyttbare konstruksjoner",
            "paragraphs": ["§ 30-5"],
        },
        "gebyr": {
            "title": "Gebyr",
            "description": "Kommunale saksbehandlingsgebyr",
            "paragraphs": ["§ 33-1"],
        },
    }

    # Only include themes that are actually used
    active_themes = {k: v for k, v in theme_defs.items() if k in all_themes_used}

    index_yaml = {
        "themes": active_themes,
        "files": files_def,
    }

    # Write _index.yaml
    index_path = OUTPUT_DIR / "_index.yaml"
    with open(index_path, "w", encoding="utf-8") as f:
        f.write("# Sivilombudets uttalelser om plan- og bygningsloven\n")
        f.write("#\n")
        f.write("# 261 uttalelser konvertert fra sivilombudet/pbl-uttalelser-*.json\n")
        f.write("# Temaer tildelt automatisk basert på pbl-referanser.\n\n")
        yaml.dump(index_yaml, f, allow_unicode=True, default_flow_style=False,
                  sort_keys=False, width=120)

    # Stats
    theme_counts = {}
    for fid, finfo in files_def.items():
        themes = finfo.get("themes", [finfo.get("theme", "")])
        if isinstance(themes, str):
            themes = [themes]
        for t in themes:
            theme_counts[t] = theme_counts.get(t, 0) + 1

    print(f"\nConversion complete:")
    print(f"  Files written: {len(files_def)}")
    print(f"  Skipped: {skipped}")
    print(f"  Themes used: {len(active_themes)}")
    print(f"\n  Theme distribution:")
    for theme, count in sorted(theme_counts.items(), key=lambda x: -x[1]):
        print(f"    {theme:30s} {count:3d}")


if __name__ == "__main__":
    main()
