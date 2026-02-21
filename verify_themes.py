#!/usr/bin/env python3
"""Verify theme assignments by checking law section in title against theme."""

import os
import re
import yaml

BASE_DIR = "/home/user/Byggsok/tolkningsuttalelser/pbl"

# Map law sections to expected themes
SECTION_TO_THEME = {
    # Søknadssystemet
    "§ 20-1": ["soknadsplikt", "unntak-soknadsplikt", "bruksendring", "midlertidige-tiltak"],
    "§ 20-2": ["soknadsplikt", "unntak-soknadsplikt"],
    "§ 20-3": ["soknadsplikt"],
    "§ 20-5": ["unntak-soknadsplikt"],
    "§ 20-9": ["midlertidige-tiltak"],

    # Saksbehandling
    "§ 21-2": ["saksbehandling"],
    "§ 21-3": ["nabovarsling"],
    "§ 21-4": ["saksbehandling"],
    "§ 21-5": ["saksbehandling"],
    "§ 21-6": ["saksbehandling"],
    "§ 21-7": ["saksbehandling"],
    "§ 21-9": ["bortfall-av-tillatelse"],
    "§ 21-10": ["ferdigattest"],

    # Ansvar
    "§ 23-1": ["ansvarsrett"],
    "§ 23-3": ["ansvarsrett"],
    "§ 23-8": ["ansvarsrett"],
    "§ 24-1": ["ansvarsrett"],

    # Tilsyn
    "§ 25-1": ["tilsyn"],
    "§ 25-2": ["tilsyn"],
    "§ 25-4": ["tilsyn"],

    # Fradeling
    "§ 26-1": ["fradeling"],

    # Infrastruktur
    "§ 27-1": ["infrastruktur-tilknytning"],
    "§ 27-2": ["infrastruktur-tilknytning"],
    "§ 27-3": ["infrastruktur-tilknytning"],
    "§ 27-4": ["infrastruktur-tilknytning"],
    "§ 18-1": ["infrastruktur-tilknytning", "rekkefolgekrav"],
    "§ 18-3": ["infrastruktur-tilknytning"],

    # Naturfare
    "§ 28-1": ["naturfare"],
    "§ 28-5": ["naturfare"],
    "§ 28-7": ["grad-av-utnytting", "naturfare"],

    # Estetikk og avstand
    "§ 29-2": ["estetikk"],
    "§ 29-4": ["avstand-hovedregel", "frittliggende-smaabygg", "nabosamtykke-plassering", "avstand-spesialtiltak"],
    "§ 29-8": ["infrastruktur-tilknytning"],
    "§ 29-11": ["avstand-spesialtiltak"],

    # Midlertidige
    "§ 30-5": ["midlertidige-tiltak"],
    "§ 30-6": ["grad-av-utnytting"],

    # Eksisterende byggverk
    "§ 31-2": ["eksisterende-byggverk", "bruksendring", "avstand-spesialtiltak"],
    "§ 31-3": ["eksisterende-byggverk"],
    "§ 31-4": ["eksisterende-byggverk"],
    "§ 31-14": ["eksisterende-byggverk"],

    # Ulovlighetsoppfølging
    "§ 32-1": ["ulovlighetsoppfoelging"],
    "§ 32-2": ["ulovlighetsoppfoelging"],
    "§ 32-3": ["ulovlighetsoppfoelging"],
    "§ 32-4": ["ulovlighetsoppfoelging"],
    "§ 32-5": ["ulovlighetsoppfoelging"],
    "§ 32-8": ["ulovlighetsoppfoelging"],
    "§ 32-9": ["ulovlighetsoppfoelging"],
    "§ 32-10": ["ulovlighetsoppfoelging"],

    # Gebyr
    "§ 33-1": ["gebyr"],

    # Plan
    "§ 12-1": ["plankrav"],
    "§ 12-7": ["plankrav", "bruksendring", "soknadsplikt"],
    "§ 13-1": ["saksbehandling", "plankrav"],

    # Dispensasjon
    "§ 19-2": ["dispensasjon"],

    # Strandsone
    "§ 1-8": ["strandsone"],

    # Rekkefølgekrav
    "§ 17-3": ["rekkefolgekrav"],
    "§ 17-4": ["rekkefolgekrav"],
}


def extract_title(filepath):
    """Extract title from first line of file."""
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith("# "):
                return line[2:].strip()
    return ""


def extract_section_from_title(title):
    """Extract primary law section reference from title."""
    # Match patterns like "§ 29-4" at the start of title
    m = re.match(r"^§\s*(\d+-\d+)", title)
    if m:
        return f"§ {m.group(1)}"

    # Match patterns like "§§ 27-1" at the start
    m = re.match(r"^§§\s*(\d+-\d+)", title)
    if m:
        return f"§ {m.group(1)}"

    return None


def main():
    # Load current index
    index_path = os.path.join(BASE_DIR, "_index.yaml")
    with open(index_path, "r", encoding="utf-8") as f:
        index = yaml.safe_load(f)

    files = index.get("files", {})
    mismatches = []
    checked = 0
    no_section = 0

    for key, entry in sorted(files.items()):
        theme = entry["theme"]
        filepath = os.path.join(BASE_DIR, f"{key}.md")

        if not os.path.exists(filepath):
            continue

        title = extract_title(filepath)
        section = extract_section_from_title(title)

        if not section:
            no_section += 1
            continue

        checked += 1
        allowed_themes = SECTION_TO_THEME.get(section, [])

        if allowed_themes and theme not in allowed_themes:
            mismatches.append({
                "key": key,
                "title": title[:100],
                "section": section,
                "current_theme": theme,
                "expected_themes": allowed_themes,
            })

    print(f"Files with section in title: {checked}")
    print(f"Files without section in title: {no_section}")
    print(f"Mismatches found: {len(mismatches)}")
    print()

    for m in mismatches:
        print(f"  {m['key']}")
        print(f"    Title: {m['title']}")
        print(f"    Section: {m['section']} → expected: {m['expected_themes']}")
        print(f"    Current: {m['current_theme']}")
        print()


if __name__ == "__main__":
    main()
