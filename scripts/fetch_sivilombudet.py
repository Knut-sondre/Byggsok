#!/usr/bin/env python3
"""Fetch nye Sivilombudet-uttalelser (2024-2025) fra sivilombudet.no.

Sammenligner med eksisterende uttalelser i data/tolkningsuttalelser/sivilombudet/
og henter bare de som mangler.

Usage:
    python scripts/fetch_sivilombudet.py               # List og hent nye
    python scripts/fetch_sivilombudet.py --list-only    # Bare list nye
    python scripts/fetch_sivilombudet.py --all          # Hent alle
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
OUTPUT_DIR = BASE_DIR / "data" / "incoming" / "sivilombudet-2024-2025"
EXISTING_DIR = BASE_DIR / "data" / "tolkningsuttalelser" / "sivilombudet"

# Sivilombudet uttalelser-side med søkefilter for plan- og bygningsrett
# Merk: URL-parametre kan variere — sjekk sivilombudet.no manuelt
SEARCH_URL = "https://www.sivilombudet.no/uttalelser/"
# Alternativt API/søk:
SEARCH_PARAMS = "?LovId=56&fromDate=2024-01-01"  # LovId=56 = plan- og bygningsloven

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def is_utterance_url(href):
    """Check if URL is an actual sivilombudet utterance (not navigation/pagination)."""
    # Must contain /uttalelser/ followed by a slug
    # e.g. /uttalelser/bygging-av-landbruksvei-.../
    # NOT: /uttalelser/?page=2, /uttalelser/, /smj/uttalelser/...
    if not href:
        return False
    # Skip samisk version
    if "/smj/" in href:
        return False
    # Skip pagination and search links (contain ? or just /uttalelser/)
    if "?" in href:
        return False
    # Must match pattern: /uttalelser/<slug>/ where slug has letters
    m = re.search(r"/uttalelser/([a-z0-9][\w-]+)", href, re.IGNORECASE)
    return bool(m)


class LinkExtractor(HTMLParser):
    """Extract utterance links from sivilombudet.no search results."""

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
            if is_utterance_url(href):
                self.in_link = True
                self.current_href = href
                self.current_text = []

    def handle_endtag(self, tag):
        if tag == "a" and self.in_link:
            title = " ".join(self.current_text).strip()
            url = self.current_href
            # Dedupliser og skip short/navigation titles
            if (title and url and len(title) > 5
                    and url not in self.seen_urls):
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
    """Extract main content from a sivilombudet utterance page."""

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
    if not url.startswith("http"):
        url = "https://www.sivilombudet.no" + url
    # Validate URL — skip if it contains non-ASCII or invalid chars
    try:
        url.encode("ascii")
    except UnicodeEncodeError:
        print(f"  Ugyldig URL (ikke-ASCII tegn): {url[:60]}")
        return None
    for attempt in range(retries):
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=30) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except (HTTPError, URLError, TimeoutError) as e:
            print(f"  Forsøk {attempt + 1} feilet: {e}")
            if attempt < retries - 1:
                time.sleep(delay * (2 ** attempt))
    return None


def get_existing_ids():
    """Find IDs/URLs of existing sivilombudet documents."""
    existing = set()
    for dirpath, _, filenames in os.walk(EXISTING_DIR):
        for fn in filenames:
            if fn.endswith(".md"):
                filepath = Path(dirpath) / fn
                with open(filepath, "r", encoding="utf-8") as f:
                    for line in f:
                        if line.startswith("source_url:"):
                            url = line.split(":", 1)[1].strip().strip("'\"")
                            existing.add(url)
                            break
                        if line.startswith("id:"):
                            doc_id = line.split(":", 1)[1].strip().strip("'\"")
                            existing.add(doc_id)
                existing.add(fn.replace(".md", ""))
    return existing


def extract_case_id(url, title):
    """Extract case ID like SOM-2024-682 from URL or title."""
    # Fra URL: /uttalelser/2024/som-2024-682/
    m = re.search(r"(som-\d{4}-\d+)", url, re.IGNORECASE)
    if m:
        return m.group(1).lower()
    # Fra tittel
    m = re.search(r"SOM-(\d{4}-\d+)", title)
    if m:
        return f"somb-{m.group(1)}"
    return None


def main():
    parser = argparse.ArgumentParser(description="Fetch nye Sivilombudet-uttalelser")
    parser.add_argument("--list-only", action="store_true", help="Bare list nye")
    parser.add_argument("--all", action="store_true", help="Hent alle")
    parser.add_argument("--delay", type=float, default=1.5, help="Pause mellom requests")
    parser.add_argument("--pages", type=int, default=5, help="Antall søkeresultatsider")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Steg 1: Finn eksisterende
    existing = get_existing_ids()
    print(f"Eksisterende Sivilombudet-uttalelser: {len(existing)} IDs/URLs")

    # Steg 2: Hent søkeresultater
    all_links = []

    for page in range(1, args.pages + 1):
        page_param = f"&page={page}" if page > 1 else ""
        url = f"{SEARCH_URL}{SEARCH_PARAMS}{page_param}"
        print(f"Henter søkeside {page}...")

        html = fetch_url(url)
        if not html:
            print(f"  FEILET — stopper")
            break

        parser = LinkExtractor()
        parser.feed(html)
        if not parser.links:
            print(f"  Ingen lenker funnet — stopper")
            break

        print(f"  Fant {len(parser.links)} lenker")
        all_links.extend(parser.links)
        time.sleep(args.delay)

    # Dedupliser på tvers av sider
    seen_urls = set()
    deduped_links = []
    for link in all_links:
        url = link["url"].rstrip("/").lower()
        if url not in seen_urls:
            seen_urls.add(url)
            deduped_links.append(link)
    all_links = deduped_links

    # Steg 3: Filtrer nye
    new_links = []
    for link in all_links:
        case_id = extract_case_id(link["url"], link["title"])
        full_url = link["url"] if link["url"].startswith("http") else f"https://www.sivilombudet.no{link['url']}"
        is_existing = (full_url in existing or
                       (case_id and case_id in existing) or
                       (case_id and f"somb-{case_id.replace('som-', '')}" in existing))
        if args.all or not is_existing:
            link["case_id"] = case_id
            new_links.append(link)

    print(f"\nTotalt: {len(all_links)} lenker, {len(new_links)} nye")

    if args.list_only:
        print("\nNye uttalelser:")
        for i, link in enumerate(new_links, 1):
            print(f"  {i}. {link.get('case_id', '?')} — {link['title'][:70]}")
            print(f"     {link['url']}")
        return

    # Steg 4: Hent nye uttalelser
    fetched = []
    for i, link in enumerate(new_links, 1):
        print(f"\n[{i}/{len(new_links)}] Henter: {link['title'][:60]}...")
        full_url = link["url"] if link["url"].startswith("http") else f"https://www.sivilombudet.no{link['url']}"
        html = fetch_url(full_url)
        if not html:
            print(f"  FEILET")
            continue

        parser = ContentExtractor()
        parser.feed(html)
        text = parser.get_text()

        case_id = link.get("case_id") or f"unknown-{i}"
        filename = f"{case_id}.md"
        filepath = OUTPUT_DIR / filename

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(f"---\n")
            f.write(f"id: {case_id}\n")
            f.write(f"type: tolkningsuttalelse\n")
            f.write(f"title: \"{link['title']}\"\n")
            f.write(f"source_url: {full_url}\n")
            f.write(f"source_name: Sivilombudet\n")
            f.write(f"status: not_structured\n")
            f.write(f"---\n\n")
            f.write(text)

        fetched.append({"file": filename, "case_id": case_id, "title": link["title"]})
        print(f"  OK -> {filename} ({len(text)} tegn)")
        time.sleep(args.delay)

    # Skriv _index.yaml
    if fetched:
        index_path = OUTPUT_DIR / "_index.yaml"
        with open(index_path, "w", encoding="utf-8") as f:
            f.write(f"# Nye Sivilombudet-uttalelser hentet {time.strftime('%Y-%m-%d')}\n")
            f.write(f"total: {len(fetched)}\n")
            f.write(f"documents:\n")
            for doc in fetched:
                f.write(f"  - file: {doc['file']}\n")
                f.write(f"    case_id: {doc['case_id']}\n")
                f.write(f"    title: \"{doc['title']}\"\n")
                f.write(f"    status: not_structured\n")

    print(f"\nFerdig: {len(fetched)} uttalelser hentet -> {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
