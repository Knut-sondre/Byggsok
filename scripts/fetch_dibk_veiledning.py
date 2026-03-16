#!/usr/bin/env python3
"""Fetch DiBK veiledning til TEK17 og SAK10 fra dibk.no.

Henter offisiell veiledningstekst for alle paragrafer i TEK17 (133 §§)
og SAK10 (104 §§). Bruker URL-mønster fra dibk.no.

Usage:
    python scripts/fetch_dibk_veiledning.py tek17           # Hent TEK17
    python scripts/fetch_dibk_veiledning.py sak10           # Hent SAK10
    python scripts/fetch_dibk_veiledning.py tek17 --chapter 7  # Bare kap. 7
    python scripts/fetch_dibk_veiledning.py tek17 --pdf     # Hent PDF istedenfor
"""

import argparse
import os
import re
import sys
import time
import yaml
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from html.parser import HTMLParser

BASE_DIR = Path(__file__).resolve().parent.parent

# URL-mønstre for DiBK
DIBK_URLS = {
    "tek17": {
        "base": "https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17",
        "pattern": "{base}/{chapter}/{section}",  # f.eks. /7/7-2
        "structure_file": BASE_DIR / "data" / "tek17_struktur.yaml",
        "output_dir": BASE_DIR / "data" / "incoming" / "dibk-tek17",
        "pdf_url": "https://www.regjeringen.no/contentassets/20503ddfe0664fac9e2185c1a6c80716/veiledning-til-byggteknisk-forskrift-tek17_01_07_2017.pdf",
    },
    "sak10": {
        "base": "https://www.dibk.no/regelverk/sak",
        "pattern": "{base}/{part}/{chapter}/{section}",  # f.eks. /2/4/4-1
        "structure_file": BASE_DIR / "data" / "sak10_struktur.yaml",
        "output_dir": BASE_DIR / "data" / "incoming" / "dibk-sak10",
        "pdf_url": None,  # Ingen kjent PDF-URL
    },
}

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


class ContentExtractor(HTMLParser):
    """Extract veiledningstekst from DiBK pages."""

    def __init__(self):
        super().__init__()
        self.result = []
        self.skip_tags = {"nav", "header", "footer", "script", "style", "noscript"}
        self.skip_depth = 0
        self.in_veiledning = False
        self.veiledning_text = []
        self.forskrift_text = []

    def handle_starttag(self, tag, attrs):
        if tag in self.skip_tags:
            self.skip_depth += 1
            return
        if self.skip_depth:
            return

        attrs_dict = dict(attrs)
        css_class = attrs_dict.get("class", "")

        # DiBK bruker ofte CSS-klasser for å skille forskrift og veiledning
        if "veiledning" in css_class.lower():
            self.in_veiledning = True

        if tag in ("h1", "h2", "h3", "h4"):
            level = int(tag[1])
            self.result.append("\n\n" + "#" * level + " ")
        elif tag == "p":
            self.result.append("\n\n")
        elif tag == "br":
            self.result.append("\n")
        elif tag == "li":
            self.result.append("\n- ")

    def handle_endtag(self, tag):
        if tag in self.skip_tags:
            self.skip_depth = max(0, self.skip_depth - 1)

    def handle_data(self, data):
        if not self.skip_depth:
            self.result.append(data)

    def get_text(self):
        text = "".join(self.result).strip()
        return re.sub(r"\n{3,}", "\n\n", text)


def fetch_url(url, retries=3, delay=2):
    """Fetch URL with retries."""
    for attempt in range(retries):
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=30) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except HTTPError as e:
            if e.code == 403:
                print(f"  403 Forbidden — dibk.no blokkerer kanskje scraping")
                return None
            if e.code == 404:
                print(f"  404 Not Found")
                return None
            print(f"  Forsøk {attempt + 1} feilet: {e}")
        except (URLError, TimeoutError) as e:
            print(f"  Forsøk {attempt + 1} feilet: {e}")
        if attempt < retries - 1:
            time.sleep(delay * (2 ** attempt))
    return None


def load_structure(filepath):
    """Load YAML structure file and return list of (chapter, section) tuples."""
    with open(filepath, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    sections = []
    chapters = data.get("chapters", data)

    if isinstance(chapters, dict):
        for chap_num, chap_data in chapters.items():
            if isinstance(chap_data, dict) and "sections" in chap_data:
                for sec_num, sec_title in chap_data["sections"].items():
                    sections.append({
                        "chapter": str(chap_num),
                        "section": str(sec_num),
                        "title": sec_title,
                    })

    return sections


def get_tek17_subpart(section):
    """Return the roman numeral sub-part for TEK17 sections in chapters 11-15.

    Chapters 11, 12, 13, and 15 use sub-parts (i, ii, iii, ...) in their
    DiBK URLs. Other chapters do not.
    """
    # Map section number to sub-part based on TEK17 regulation structure
    TEK17_SUBPARTS = {
        # Chapter 11: Sikkerhet ved brann
        "11-1": "i", "11-2": "i", "11-3": "i",
        "11-4": "ii", "11-5": "ii",
        "11-6": "iii", "11-7": "iii", "11-8": "iii", "11-9": "iii", "11-10": "iii",
        "11-11": "iv", "11-12": "iv", "11-13": "iv", "11-14": "iv", "11-15": "iv",
        "11-16": "v", "11-17": "v",
        # Chapter 12: Planløsning og bygningsdeler
        # I: Generelle krav (§§ 12-1 to 12-3)
        # II: Inngangsparti, sikkerhet, kommunikasjonsvei, rom (§§ 12-4 to 12-12)
        # III: Bygningsdeler (§§ 12-13 to 12-18)
        "12-1": "i", "12-2": "i", "12-3": "i",
        "12-4": "ii", "12-5": "ii",
        "12-6": "ii", "12-7": "ii", "12-8": "ii", "12-9": "ii",
        "12-10": "ii", "12-11": "ii", "12-12": "ii",
        "12-13": "iii", "12-14": "iii", "12-15": "iii",
        "12-16": "iii", "12-17": "iii", "12-18": "iii",
        # Chapter 13: Inneklima og helse
        # I: Ventilasjon (§§ 13-1 to 13-3)
        # II: Termisk inneklima (§ 13-4)
        # III: Stråling (§ 13-5)
        # IV: Lyd og vibrasjoner (§ 13-6)
        # V: Lys og utsyn (§§ 13-7, 13-8)
        # VI: Fukt (§§ 13-9 to 13-15)
        # VII: Rengjøring (§ 13-16)
        "13-1": "i", "13-2": "i", "13-3": "i",
        "13-4": "ii",
        "13-5": "iii",
        "13-6": "iv",
        "13-7": "v", "13-8": "v",
        "13-9": "vi", "13-10": "vi", "13-11": "vi", "13-12": "vi",
        "13-13": "vi", "13-14": "vi", "13-15": "vi",
        "13-16": "vii",
        # Chapter 15: Installasjoner og anlegg
        # I: Varme- og kjøleanlegg (§§ 15-1 to 15-4)
        # II: Innvendige vann- og avløpsinstallasjoner (§§ 15-5, 15-6)
        # III: Utvendige vann- og avløpsanlegg (§§ 15-7, 15-8)
        # IV: Løfteinnretninger (§§ 15-9 to 15-15)
        "15-1": "i", "15-2": "i", "15-3": "i", "15-4": "i",
        "15-5": "ii", "15-6": "ii",
        "15-7": "iii", "15-8": "iii",
        "15-9": "iv", "15-10": "iv", "15-11": "iv",
        "15-12": "iv", "15-13": "iv", "15-14": "iv", "15-15": "iv",
    }
    return TEK17_SUBPARTS.get(section)


def get_sak10_part(chapter):
    """Return the DiBK part number for a SAK10 chapter.

    SAK10 has 5 parts on dibk.no:
      Del 1: Kap 1 (Generelle bestemmelser)
      Del 2: Kap 2-8 (Søknadsplikt, innhold i og behandling av søknader)
      Del 3: Kap 9-13 (Kvalifikasjoner og ansvar)
      Del 4: Kap 14-16 (Kontroll, tilsyn og overtredelsesgebyr)
      Del 5: Kap 17-20 (Diverse bestemmelser)
    """
    chap_num = int(chapter)
    if chap_num <= 1:
        return 1
    elif chap_num <= 8:
        return 2
    elif chap_num <= 13:
        return 3
    elif chap_num <= 16:
        return 4
    else:
        return 5


## Known non-standard DiBK URLs (slug-based instead of number-based)
SAK10_SPECIAL_URLS = {
    "4-4": "https://www.dibk.no/regelverk/sak/2/4/-4-4.-unntak-for-nodvendige-sikringstiltak-etter-akutte-hendelser",
    "16-4": "https://www.dibk.no/regelverk/sak/4/16/-16-4-krav-til-innhold-i-varsel-om-overtredelsesgebyr",
}


def build_url(regulation, chapter, section):
    """Build DiBK URL for a specific section."""
    config = DIBK_URLS[regulation]
    base = config["base"]

    if regulation == "tek17":
        # TEK17: /regelverk/byggteknisk-forskrift-tek17/{kap}/{paragraf}
        # Chapters 11, 12, 13, 15 have sub-parts: /{kap}/{sub-part}/{paragraf}
        chap = section.split("-")[0]
        subpart = get_tek17_subpart(section)
        if subpart:
            return f"{base}/{chap}/{subpart}/{section}"
        return f"{base}/{chap}/{section}"
    elif regulation == "sak10":
        # Some SAK10 sections have non-standard slug-based URLs
        if section in SAK10_SPECIAL_URLS:
            return SAK10_SPECIAL_URLS[section]
        # SAK10: /regelverk/sak/{del}/{kapittel}/{paragraf}
        part = get_sak10_part(chapter)
        return f"{base}/{part}/{chapter}/{section}"

    return None


def fetch_pdf(regulation):
    """Download PDF version."""
    config = DIBK_URLS[regulation]
    pdf_url = config.get("pdf_url")
    if not pdf_url:
        print(f"Ingen PDF-URL kjent for {regulation}")
        return False

    output_dir = config["output_dir"]
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Laster ned PDF for {regulation}...")
    try:
        req = Request(pdf_url, headers={"User-Agent": USER_AGENT})
        with urlopen(req, timeout=120) as resp:
            data = resp.read()
            pdf_path = output_dir / f"{regulation}-veiledning.pdf"
            with open(pdf_path, "wb") as f:
                f.write(data)
            print(f"  OK: {len(data)} bytes -> {pdf_path}")
            return True
    except (HTTPError, URLError, TimeoutError) as e:
        print(f"  FEILET: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Fetch DiBK veiledning til TEK17/SAK10")
    parser.add_argument("regulation", choices=["tek17", "sak10"], help="Hvilken forskrift")
    parser.add_argument("--chapter", type=int, help="Bare dette kapittelet")
    parser.add_argument("--pdf", action="store_true", help="Hent PDF istedenfor HTML")
    parser.add_argument("--delay", type=float, default=1.0, help="Pause mellom requests")
    parser.add_argument("--test", action="store_true", help="Test med bare 3 paragrafer")
    args = parser.parse_args()

    config = DIBK_URLS[args.regulation]

    if args.pdf:
        success = fetch_pdf(args.regulation)
        sys.exit(0 if success else 1)

    # Last inn struktur
    struct_file = config["structure_file"]
    if not struct_file.exists():
        print(f"Feil: Finner ikke {struct_file}")
        sys.exit(1)

    sections = load_structure(struct_file)
    print(f"Fant {len(sections)} paragrafer i {args.regulation}_struktur.yaml")

    if args.chapter:
        sections = [s for s in sections if s["chapter"] == str(args.chapter)]
        print(f"Filtrert til {len(sections)} paragrafer i kapittel {args.chapter}")

    if args.test:
        sections = sections[:3]
        print(f"Test-modus: henter bare {len(sections)} paragrafer")

    output_dir = config["output_dir"]
    output_dir.mkdir(parents=True, exist_ok=True)

    fetched = []
    failed = []
    blocked = False

    for i, sec in enumerate(sections, 1):
        url = build_url(args.regulation, sec["chapter"], sec["section"])
        if not url:
            continue

        print(f"[{i}/{len(sections)}] § {sec['section']} ({sec['title'][:40]})...", end=" ")

        html = fetch_url(url)
        if html is None:
            failed.append(sec)
            if len(failed) >= 3 and len(fetched) == 0:
                print("\n3 feil på rad uten suksess — dibk.no blokkerer trolig.")
                print("Prøv --pdf for å hente PDF-versjonen istedenfor.")
                blocked = True
                break
            continue

        parser = ContentExtractor()
        parser.feed(html)
        text = parser.get_text()

        if len(text) < 200:
            print(f"TOM ({len(text)} tegn)")
            failed.append(sec)
            continue

        filename = f"{args.regulation}-{sec['section']}.md"
        filepath = output_dir / filename

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(f"---\n")
            f.write(f"regulation: {args.regulation}\n")
            f.write(f"section: \"{sec['section']}\"\n")
            f.write(f"title: \"{sec['title']}\"\n")
            f.write(f"source_url: {url}\n")
            f.write(f"status: not_structured\n")
            f.write(f"---\n\n")
            f.write(text)

        fetched.append({"section": sec["section"], "title": sec["title"], "file": filename})
        print(f"OK ({len(text)} tegn)")
        time.sleep(args.delay)

    # Skriv _index.yaml
    index_path = output_dir / "_index.yaml"
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(f"# DiBK veiledning til {args.regulation.upper()}\n")
        f.write(f"# Hentet {time.strftime('%Y-%m-%d')}\n")
        f.write(f"regulation: {args.regulation}\n")
        f.write(f"total_sections: {len(sections)}\n")
        f.write(f"fetched: {len(fetched)}\n")
        f.write(f"failed: {len(failed)}\n")
        if blocked:
            f.write(f"blocked: true\n")
            f.write(f"note: dibk.no blokkerer scraping — bruk --pdf\n")
        f.write(f"\nsections:\n")
        for sec in fetched:
            f.write(f"  - section: \"{sec['section']}\"\n")
            f.write(f"    title: \"{sec['title']}\"\n")
            f.write(f"    file: {sec['file']}\n")
            f.write(f"    status: fetched\n")
        for sec in failed:
            f.write(f"  - section: \"{sec['section']}\"\n")
            f.write(f"    title: \"{sec['title']}\"\n")
            f.write(f"    status: failed\n")

    print(f"\nFerdig: {len(fetched)} hentet, {len(failed)} feilet -> {output_dir}/")
    if blocked:
        print(f"\nTips: Prøv 'python scripts/fetch_dibk_veiledning.py {args.regulation} --pdf'")


if __name__ == "__main__":
    main()
