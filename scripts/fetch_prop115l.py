#!/usr/bin/env python3
"""Fetch Prop. 115 L (2024-2025) fra regjeringen.no.

Nyeste lovendring i PBL — endrer 48 paragrafer knyttet til fortetting,
transformasjon og grunneierfinansiering av infrastruktur.

Usage:
    python scripts/fetch_prop115l.py              # Hent alle kapitler
    python scripts/fetch_prop115l.py --chapter 5   # Hent bare kap. 5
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

BASE_URL = "https://www.regjeringen.no/no/dokumenter/prop.-115-l-20242025/id3096008/"
OUTPUT_DIR = Path("data/incoming/prop-115-l")

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

# regjeringen.no bruker ?ch= for kapitler.
# Vi vet ikke nøyaktig antall kapitler — scriptet prøver ch=1..20 og stopper
# når det får en tom side eller redirect.
MAX_CHAPTERS = 25


class HTMLToText(HTMLParser):
    """Simple HTML to markdown converter."""

    def __init__(self):
        super().__init__()
        self.result = []
        self.skip_tags = {"nav", "header", "footer", "script", "style", "noscript"}
        self.skip_depth = 0
        self.current_tag = None

    def handle_starttag(self, tag, attrs):
        if tag in self.skip_tags:
            self.skip_depth += 1
            return
        if self.skip_depth:
            return

        self.current_tag = tag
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
            return
        if tag in ("h1", "h2", "h3", "h4"):
            self.result.append("\n")

    def handle_data(self, data):
        if not self.skip_depth:
            self.result.append(data)

    def get_text(self):
        text = "".join(self.result).strip()
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text


def fetch_url(url, retries=3, delay=2):
    """Fetch URL with retries and exponential backoff."""
    for attempt in range(retries):
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=30) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except (HTTPError, URLError, TimeoutError) as e:
            print(f"  Forsøk {attempt + 1} feilet: {e}")
            if attempt < retries - 1:
                wait = delay * (2 ** attempt)
                print(f"  Prøver igjen om {wait}s...")
                time.sleep(wait)
    return None


def fetch_chapter(ch_num):
    """Fetch a single chapter. Returns (title, text) or None if empty."""
    url = f"{BASE_URL}?ch={ch_num}"
    print(f"Henter ch={ch_num}...", end=" ")

    html = fetch_url(url)
    if not html:
        print("FEILET")
        return None

    parser = HTMLToText()
    parser.feed(html)
    text = parser.get_text()

    if len(text) < 300:
        print(f"TOM ({len(text)} tegn)")
        return None

    # Prøv å hente tittelen fra første heading
    title_match = re.search(r"^#+ (.+)$", text, re.MULTILINE)
    title = title_match.group(1).strip() if title_match else f"Kapittel {ch_num}"

    print(f"OK ({len(text)} tegn) — {title[:60]}")
    return title, text


def main():
    parser = argparse.ArgumentParser(description="Fetch Prop. 115 L (2024-2025)")
    parser.add_argument("--chapter", type=int, help="Hent bare dette kapittelet (ch= parameter)")
    parser.add_argument("--delay", type=float, default=1.0, help="Pause mellom requests (sekunder)")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if args.chapter:
        chapters_to_fetch = [args.chapter]
    else:
        chapters_to_fetch = range(1, MAX_CHAPTERS + 1)

    fetched = []
    empty_streak = 0

    for ch in chapters_to_fetch:
        result = fetch_chapter(ch)
        if result:
            title, text = result
            empty_streak = 0
            slug = re.sub(r"[^a-z0-9]+", "-", title.lower()[:40]).strip("-")
            filename = f"kap-{ch:02d}-{slug}.md"
            filepath = OUTPUT_DIR / filename
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(f"# {title}\n\n")
                f.write(f"Kilde: {BASE_URL}?ch={ch}\n\n---\n\n")
                f.write(text)
            fetched.append({"ch": ch, "title": title, "file": filename})
        else:
            empty_streak += 1
            if empty_streak >= 3 and not args.chapter:
                print(f"3 tomme kapitler på rad — stopper ved ch={ch}")
                break

        time.sleep(args.delay)

    # Skriv _index.yaml
    if fetched:
        index_path = OUTPUT_DIR / "_index.yaml"
        with open(index_path, "w", encoding="utf-8") as f:
            f.write("id: prop-115-l-2024-2025\n")
            f.write("type: forarbeid\n")
            f.write("title: >-\n")
            f.write("  Prop. 115 L (2024-2025) — Nye virkemidler ved fortetting\n")
            f.write("  og transformasjon, grunneierfinansiering av infrastruktur mv.\n")
            f.write("date: '2025-06-16'\n")
            f.write(f"source_url: {BASE_URL}\n")
            f.write(f"\nchapters:\n")
            for ch_info in fetched:
                f.write(f"  - ch: {ch_info['ch']}\n")
                f.write(f"    title: \"{ch_info['title']}\"\n")
                f.write(f"    file: {ch_info['file']}\n")

    print(f"\nFerdig: {len(fetched)} kapitler hentet -> {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
