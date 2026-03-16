#!/usr/bin/env python3
"""Fetch nye KDD-tolkningsuttalelser (2024-2025) fra regjeringen.no.

Sammenligner med eksisterende uttalelser i data/tolkningsuttalelser/kdd/
og henter bare de som mangler.

Usage:
    python scripts/fetch_kdd_uttalelser.py               # List og hent nye
    python scripts/fetch_kdd_uttalelser.py --list-only    # Bare list nye (ikke hent)
    python scripts/fetch_kdd_uttalelser.py --all          # Hent alle (ikke bare nye)
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from html.parser import HTMLParser

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "data" / "incoming" / "kdd-2024-2025"
EXISTING_DIR = BASE_DIR / "data" / "tolkningsuttalelser" / "kdd"

# KDD-tolkningsuttalelser er listet på disse sidene
INDEX_URLS = {
    "pbl": "https://www.regjeringen.no/no/dokument/lover_regler/tolkningsuttalelser/plan--og-bygningsrett/plan--og-bygningsloven/id600034/",
    "sak10": "https://www.regjeringen.no/no/dokument/lover_regler/tolkningsuttalelser/plan--og-bygningsrett/byggesaksforskriften/id650377/",
    "tek17": "https://www.regjeringen.no/no/dokument/lover_regler/tolkningsuttalelser/plan--og-bygningsrett/byggteknisk-forskrift/id650176/",
}

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

# Generiske lov/forskrift-sider som IKKE er tolkningsuttalelser.
# Disse dukker opp som navigasjonslenker på indekssidene.
BLOCKED_URL_IDS = {
    "id570450",   # Plan- og bygningsloven (2008)
    "id173817",   # Plan- og bygningsloven (1985)
    "id610559",   # Byggesaksforskriften (SAK10)
    "id610558",   # Byggteknisk forskrift (TEK17)
    "id449156",   # Forvaltningsloven
    "id455530",   # Matrikkellova
    "id171893",   # Forurensningsloven
    "id455461",   # Tinglysingsloven
    "id2582696",  # Eierseksjonsloven (2017)
}


def is_blocked_url(href):
    """Check if URL is a generic law/regulation page, not a tolkningsuttalelse."""
    for blocked_id in BLOCKED_URL_IDS:
        if href.endswith(f"/{blocked_id}/") or href.endswith(f"/{blocked_id}"):
            return True
    return False


class LinkExtractor(HTMLParser):
    """Extract links and titles from KDD index pages."""

    def __init__(self):
        super().__init__()
        self.links = []
        self.current_href = None
        self.current_text = []
        self.in_link = False
        self.seen_urls = set()

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            attrs_dict = dict(attrs)
            href = attrs_dict.get("href", "")
            if href and "/dokumenter/" in href and not is_blocked_url(href):
                self.in_link = True
                self.current_href = href
                self.current_text = []

    def handle_endtag(self, tag):
        if tag == "a" and self.in_link:
            title = " ".join(self.current_text).strip()
            url = self.current_href
            # Dedupliser og filtrer
            if title and url and url not in self.seen_urls:
                self.seen_urls.add(url)
                self.links.append({
                    "url": url,
                    "title": title,
                })
            self.in_link = False

    def handle_data(self, data):
        if self.in_link:
            self.current_text.append(data.strip())


class ContentExtractor(HTMLParser):
    """Extract main content text from a KDD utterance page."""

    def __init__(self):
        super().__init__()
        self.result = []
        self.skip_tags = {"nav", "header", "footer", "script", "style", "noscript"}
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.skip_tags:
            self.skip_depth += 1
            return
        if self.skip_depth:
            return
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
            if not url.startswith("http"):
                url = "https://www.regjeringen.no" + url
            req = Request(url, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=30) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except (HTTPError, URLError, TimeoutError) as e:
            print(f"  Forsøk {attempt + 1} feilet: {e}")
            if attempt < retries - 1:
                time.sleep(delay * (2 ** attempt))
    return None


def normalize_url(url):
    """Normalize URL for comparison — strip trailing slash, lowercase."""
    url = url.strip().strip("'\"")
    if url.startswith("/"):
        url = "https://www.regjeringen.no" + url
    return url.rstrip("/").lower()


def get_existing_ids():
    """Find IDs of existing KDD documents."""
    existing = set()
    for dirpath, _, filenames in os.walk(EXISTING_DIR):
        for fn in filenames:
            if fn.endswith(".md"):
                filepath = Path(dirpath) / fn
                with open(filepath, "r", encoding="utf-8") as f:
                    for line in f:
                        if line.startswith("source_url:"):
                            url = line.split(":", 1)[1].strip().strip("'\"")
                            existing.add(normalize_url(url))
                            break
                        if line == "---" and existing:
                            break
                # Også bruk filnavn som fallback-ID
                existing.add(fn.replace(".md", ""))
    return existing


def extract_links_from_index(html):
    """Extract document links from a KDD index page."""
    parser = LinkExtractor()
    parser.feed(html)
    return parser.links


def fetch_document(url, title):
    """Fetch full content of a KDD document."""
    full_url = url if url.startswith("http") else f"https://www.regjeringen.no{url}"
    html = fetch_url(full_url)
    if not html:
        return None

    parser = ContentExtractor()
    parser.feed(html)
    text = parser.get_text()

    # Prøv å finne dato
    date_match = re.search(r"(\d{1,2}\.\s*\w+\s+\d{4}|\d{4}-\d{2}-\d{2})", text[:500])
    date = date_match.group(1) if date_match else ""

    return {
        "title": title,
        "url": full_url,
        "date": date,
        "content": text,
    }


def main():
    parser = argparse.ArgumentParser(description="Fetch nye KDD-tolkningsuttalelser")
    parser.add_argument("--list-only", action="store_true", help="Bare list nye (ikke hent)")
    parser.add_argument("--all", action="store_true", help="Hent alle (ikke bare nye)")
    parser.add_argument("--delay", type=float, default=1.5, help="Pause mellom requests")
    parser.add_argument("--law", choices=["pbl", "sak10", "tek17"], help="Bare denne loven")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Steg 1: Finn eksisterende
    existing = get_existing_ids()
    print(f"Eksisterende KDD-uttalelser: {len(existing)} URLs/filer funnet")

    # Steg 2: Hent indekssider
    all_links = []
    urls_to_scan = {k: v for k, v in INDEX_URLS.items()}
    if args.law:
        urls_to_scan = {args.law: INDEX_URLS[args.law]}

    for law, url in urls_to_scan.items():
        print(f"\nHenter indeks for {law.upper()}...")
        html = fetch_url(url)
        if not html:
            print(f"  FEILET — kunne ikke hente indeksside")
            continue

        links = extract_links_from_index(html)
        print(f"  Fant {len(links)} lenker")

        for link in links:
            link["law"] = law
        all_links.extend(links)
        time.sleep(args.delay)

    # Steg 3: Filtrer nye (med normalisert URL-sammenligning)
    new_links = []
    seen = set()
    for link in all_links:
        norm = normalize_url(link["url"])
        if norm in seen:
            continue  # Dedupliser på tvers av lov-indekser
        seen.add(norm)
        if args.all or norm not in existing:
            new_links.append(link)

    print(f"\nTotalt: {len(all_links)} lenker, {len(new_links)} nye")

    if args.list_only:
        print("\nNye uttalelser:")
        for i, link in enumerate(new_links, 1):
            print(f"  {i}. [{link['law']}] {link['title']}")
            print(f"     {link['url']}")
        return

    # Steg 4: Hent nye uttalelser
    fetched = []
    for i, link in enumerate(new_links, 1):
        print(f"\n[{i}/{len(new_links)}] Henter: {link['title'][:60]}...")
        doc = fetch_document(link["url"], link["title"])
        if doc:
            # Lag filnavn fra URL
            slug = re.sub(r"[^a-z0-9]+", "-", link["title"].lower()[:50]).strip("-")
            filename = f"{slug}.md"
            filepath = OUTPUT_DIR / filename

            with open(filepath, "w", encoding="utf-8") as f:
                f.write(f"---\n")
                f.write(f"title: \"{doc['title']}\"\n")
                f.write(f"source_url: {doc['url']}\n")
                f.write(f"law: {link['law']}\n")
                f.write(f"date: '{doc['date']}'\n")
                f.write(f"status: not_structured\n")
                f.write(f"---\n\n")
                f.write(doc["content"])

            fetched.append({"file": filename, "title": doc["title"], "law": link["law"]})
            print(f"  OK -> {filename}")
        else:
            print(f"  FEILET")

        time.sleep(args.delay)

    # Skriv _index.yaml
    if fetched:
        index_path = OUTPUT_DIR / "_index.yaml"
        with open(index_path, "w", encoding="utf-8") as f:
            f.write(f"# Nye KDD-tolkningsuttalelser hentet {time.strftime('%Y-%m-%d')}\n")
            f.write(f"total: {len(fetched)}\n")
            f.write(f"documents:\n")
            for doc in fetched:
                f.write(f"  - file: {doc['file']}\n")
                f.write(f"    title: \"{doc['title']}\"\n")
                f.write(f"    law: {doc['law']}\n")
                f.write(f"    status: not_structured\n")

    print(f"\nFerdig: {len(fetched)} uttalelser hentet -> {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
