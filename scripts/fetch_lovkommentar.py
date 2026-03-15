#!/usr/bin/env python3
"""Fetch KDD Lovkommentar til plandelen fra regjeringen.no.

Henter lovkommentaren kapittelvis og lagrer i data/incoming/lovkommentar-plandelen/.
Krever direkte tilgang til regjeringen.no (blokkert bak proxy).

Usage:
    python scripts/fetch_lovkommentar.py           # Hent alle kapitler
    python scripts/fetch_lovkommentar.py --chapter 11  # Hent bare kap. 11
    python scripts/fetch_lovkommentar.py --pdf      # Hent PDF-versjonen
"""

import argparse
import os
import re
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from html.parser import HTMLParser

BASE_URL = "https://www.regjeringen.no/no/dokumenter/lovkommentar-til-plandelen-av-plan-og-bygningsloven-2022/id2904210/"
PDF_URL = "https://www.regjeringen.no/contentassets/9d58e1a860984f5ba1186dbbd36df8e9/no/pdfs/h-2522-b-lovkommentaren.pdf"
OUTPUT_DIR = Path("data/incoming/lovkommentar-plandelen")

# ch= parameter -> (PBL chapter, filename, title)
CHAPTERS = [
    (1, 1, "kap-01-fellesbestemmelser.md", "Kapittel 1 — Fellesbestemmelser"),
    (2, 2, "kap-02-kartgrunnlag.md", "Kapittel 2 — Kartgrunnlag"),
    (3, 3, "kap-03-oppgaver-myndighet.md", "Kapittel 3 — Oppgaver og myndighet"),
    (4, 4, "kap-04-utredningskrav.md", "Kapittel 4 — Utredningskrav"),
    (5, 5, "kap-05-medvirkning.md", "Kapittel 5 — Medvirkning"),
    (6, 6, "kap-06-statlige-planretningslinjer.md", "Kapittel 6 — Statlige planretningslinjer"),
    (7, 7, "kap-07-regional-planstrategi.md", "Kapittel 7 — Regional planstrategi"),
    (8, 8, "kap-08-regional-plan.md", "Kapittel 8 — Regional plan"),
    (9, 9, "kap-09-interkommunalt.md", "Kapittel 9 — Interkommunalt plansamarbeid"),
    (10, 10, "kap-10-kommunal-planstrategi.md", "Kapittel 10 — Kommunal planstrategi"),
    (11, 11, "kap-11-kommuneplan.md", "Kapittel 11 — Kommuneplan"),
    (12, 12, "kap-12-reguleringsplan.md", "Kapittel 12 — Reguleringsplan"),
    (13, 13, "kap-13-midlertidig-forbud.md", "Kapittel 13 — Midlertidig forbud"),
    (14, 14, "kap-14-konsekvensutredninger.md", "Kapittel 14 — Konsekvensutredninger"),
    (15, 15, "kap-15-innlosning.md", "Kapittel 15 — Innløsning og ekspropriasjon"),
    # ch=16 might be kap 19 dispensasjon, or might need ch=17
    (16, 19, "kap-19-dispensasjon.md", "Kapittel 19 — Dispensasjon"),
    (17, 19, "kap-19-dispensasjon-alt.md", "Kapittel 19 — Dispensasjon (alt ch)"),
]

USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


class HTMLToText(HTMLParser):
    """Simple HTML to text converter that preserves headings and paragraphs."""

    def __init__(self):
        super().__init__()
        self.result = []
        self.current_tag = None
        self.skip = False
        self.in_content = False

    def handle_starttag(self, tag, attrs):
        self.current_tag = tag
        attrs_dict = dict(attrs)
        css_class = attrs_dict.get("class", "")

        # Skip navigation, header, footer
        if tag in ("nav", "header", "footer", "script", "style"):
            self.skip = True
            return

        # Detect main content area
        if "article" in css_class or "content" in css_class or tag == "article":
            self.in_content = True

        if self.skip:
            return

        if tag in ("h1", "h2", "h3", "h4"):
            level = int(tag[1])
            self.result.append("\n" + "#" * level + " ")
        elif tag == "p":
            self.result.append("\n\n")
        elif tag == "br":
            self.result.append("\n")
        elif tag == "li":
            self.result.append("\n- ")

    def handle_endtag(self, tag):
        if tag in ("nav", "header", "footer", "script", "style"):
            self.skip = False
        if tag in ("h1", "h2", "h3", "h4"):
            self.result.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.result.append(data)

    def get_text(self):
        return "".join(self.result).strip()


def fetch_url(url, retries=3, delay=2):
    """Fetch URL with retries and exponential backoff."""
    for attempt in range(retries):
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=30) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except (HTTPError, URLError, TimeoutError) as e:
            print(f"  Attempt {attempt + 1} failed: {e}")
            if attempt < retries - 1:
                wait = delay * (2 ** attempt)
                print(f"  Retrying in {wait}s...")
                time.sleep(wait)
    return None


def html_to_markdown(html_content):
    """Convert HTML to simple markdown text."""
    parser = HTMLToText()
    parser.feed(html_content)
    text = parser.get_text()

    # Clean up excessive whitespace
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r" +", " ", text)

    return text


def fetch_chapter(ch_num, pbl_chapter, filename, title):
    """Fetch a single chapter from regjeringen.no."""
    url = f"{BASE_URL}?ch={ch_num}"
    print(f"Fetching ch={ch_num} ({title})...")

    html = fetch_url(url)
    if not html:
        print(f"  FAILED: Could not fetch ch={ch_num}")
        return False

    text = html_to_markdown(html)

    if len(text) < 500:
        print(f"  WARNING: Very short content ({len(text)} chars) — might be empty or error page")

    output_path = OUTPUT_DIR / filename
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"# {title}\n\n")
        f.write(f"Kilde: {url}\n\n")
        f.write(f"---\n\n")
        f.write(text)

    print(f"  OK: {len(text)} chars -> {output_path}")
    return True


def fetch_pdf():
    """Download the PDF version of the lovkommentar."""
    print(f"Downloading PDF from {PDF_URL}...")
    try:
        req = Request(PDF_URL, headers={"User-Agent": USER_AGENT})
        with urlopen(req, timeout=120) as resp:
            data = resp.read()
            output_path = OUTPUT_DIR / "h-2522-b-lovkommentaren.pdf"
            with open(output_path, "wb") as f:
                f.write(data)
            print(f"  OK: {len(data)} bytes -> {output_path}")
            return True
    except (HTTPError, URLError, TimeoutError) as e:
        print(f"  FAILED: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Fetch KDD Lovkommentar til plandelen")
    parser.add_argument("--chapter", type=int, help="Fetch only specific PBL chapter number")
    parser.add_argument("--pdf", action="store_true", help="Download PDF version instead")
    parser.add_argument("--delay", type=float, default=1.0, help="Delay between requests (seconds)")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if args.pdf:
        success = fetch_pdf()
        sys.exit(0 if success else 1)

    fetched = 0
    failed = 0

    for ch_num, pbl_chapter, filename, title in CHAPTERS:
        if args.chapter and pbl_chapter != args.chapter:
            continue

        success = fetch_chapter(ch_num, pbl_chapter, filename, title)
        if success:
            fetched += 1
        else:
            failed += 1

        time.sleep(args.delay)

    print(f"\nDone: {fetched} fetched, {failed} failed")

    if failed > 0:
        print("Hint: If you get 403 errors, try --pdf to download the PDF version instead.")
        sys.exit(1)


if __name__ == "__main__":
    main()
