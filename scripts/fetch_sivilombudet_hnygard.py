#!/usr/bin/env python3
"""Hent Sivilombudet-uttalelser fra HNygard/sivilombudet-uttalelser (GitHub).

Bruker det strukturerte datasettet istedenfor å scrape sivilombudet.no direkte.
Filtrerer på plan- og bygningsloven, SAK10 og TEK17, og sjekker mot
eksisterende uttalelser for å unngå duplikater.

Kilde: https://github.com/HNygard/sivilombudet-uttalelser

Usage:
    python scripts/fetch_sivilombudet_hnygard.py --list-only   # Se hva som er nytt
    python scripts/fetch_sivilombudet_hnygard.py               # Hent nye
    python scripts/fetch_sivilombudet_hnygard.py --all          # Hent alle (ignorer eksisterende)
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

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "data" / "incoming" / "sivilombudet-hnygard"
EXISTING_DIR = BASE_DIR / "data" / "tolkningsuttalelser" / "sivilombudet"

JSON_URL = "https://raw.githubusercontent.com/HNygard/sivilombudet-uttalelser/master/sivilombudet-uttalelser.json"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

# Lovreferanser vi er interessert i (case-insensitive matching).
# Matcher kun i lovRef-feltene (ikke i fritekst) for å unngå false positives.
LAW_FILTERS = [
    # Plan- og bygningsloven
    r"plan-?\s*og\s*bygningslov",
    r"\bpbl\b",
    # Byggesaksforskriften / SAK10
    r"byggesaksforskrift",
    r"\bsak\s*10\b",
    # Byggteknisk forskrift / TEK17 / TEK10
    r"byggteknisk\s*forskrift",
    r"\btek\s*1[07]\b",
]

# Kompilerte regex-mønstre
LAW_PATTERNS = [re.compile(p, re.IGNORECASE) for p in LAW_FILTERS]


def get_all_law_refs(item):
    """Collect all law references from all lovRef fields."""
    refs = []
    for field in ("uttalelse_lovRef", "tittel_lovRef", "beskrivelse_lovRef"):
        val = item.get(field)
        if isinstance(val, list):
            refs.extend(str(r) for r in val)
        elif isinstance(val, str) and val:
            refs.append(val)
    return refs


def matches_law_filter(item):
    """Check if an item is related to PBL, SAK10 or TEK17.

    Søker KUN i lovRef-feltene for å unngå false positives fra
    uttalelser som tilfeldigvis nevner §-numre fra andre lover.
    """
    law_refs = get_all_law_refs(item)
    ref_text = " ".join(law_refs)

    for pattern in LAW_PATTERNS:
        if pattern.search(ref_text):
            return True
    return False


def extract_law_sections(item):
    """Extract law section references from lovRef fields."""
    law_refs = get_all_law_refs(item)
    text = " ".join(law_refs)

    sections = []

    # PBL-paragrafer: "plan- og bygningsloven § 29-4" eller "pbl § 29-4"
    pbl_matches = re.findall(
        r"(?:plan-?\s*og\s*bygningslov\w*|pbl)\s*§\s*(\d+-\d+)",
        text, re.IGNORECASE
    )
    for s in pbl_matches:
        sections.append(f"pbl-{s}")

    # SAK10-paragrafer: "byggesaksforskriften § 4-1" eller "SAK10 § 4-1"
    sak_matches = re.findall(
        r"(?:byggesaksforskrift\w*|sak\s*10)\s*§\s*(\d+-\d+)",
        text, re.IGNORECASE
    )
    for s in sak_matches:
        sections.append(f"sak10-{s}")

    # TEK17-paragrafer: "byggteknisk forskrift § 11-6" eller "TEK17 § 11-6"
    tek_matches = re.findall(
        r"(?:byggteknisk\s*forskrift\w*|tek\s*1[07])\s*§\s*(\d+-\d+)",
        text, re.IGNORECASE
    )
    for s in tek_matches:
        sections.append(f"tek17-{s}")

    return list(dict.fromkeys(sections))  # Dedupliser, behold rekkefølge


def normalize_case_ref(ref):
    """Normalize case reference for comparison.
    HNygard uses 'SM-2024/1947' or '2024/1947',
    our files use 'somb-2024-1947' or case_reference '2024/1947'.
    """
    if not ref:
        return set()

    variants = set()
    ref = ref.strip()

    # SM-2024/1947 → somb-2024-1947
    m = re.search(r"(?:SM-)?(\d{4})[/-](\d+)", ref)
    if m:
        year, num = m.group(1), m.group(2)
        variants.add(f"somb-{year}-{num}")
        variants.add(f"{year}/{num}")
        variants.add(f"SM-{year}/{num}")
    return variants


def get_existing_ids():
    """Collect all existing IDs, case references and source URLs."""
    existing = set()

    for dirpath, _, filenames in os.walk(EXISTING_DIR):
        for fn in filenames:
            if not fn.endswith(".md"):
                continue

            filepath = Path(dirpath) / fn
            # Add filename-based ID
            existing.add(fn.replace(".md", ""))

            with open(filepath, "r", encoding="utf-8") as f:
                in_frontmatter = False
                for line in f:
                    line = line.strip()
                    if line == "---":
                        if not in_frontmatter:
                            in_frontmatter = True
                            continue
                        else:
                            break  # End of frontmatter

                    if in_frontmatter:
                        if line.startswith("id:"):
                            val = line.split(":", 1)[1].strip().strip("'\"")
                            existing.add(val)
                        elif line.startswith("case_reference:"):
                            val = line.split(":", 1)[1].strip().strip("'\"")
                            existing.add(val)
                            for v in normalize_case_ref(val):
                                existing.add(v)
                        elif line.startswith("source_url:"):
                            val = line.split(":", 1)[1].strip().strip("'\"")
                            existing.add(val.rstrip("/"))

    return existing


def fetch_json(url, retries=4, delay=2):
    """Fetch JSON dataset with retries and exponential backoff."""
    for attempt in range(retries):
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=120) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                return json.loads(raw)
        except (HTTPError, URLError, TimeoutError) as e:
            print(f"  Forsøk {attempt + 1} feilet: {e}")
            if attempt < retries - 1:
                wait = delay * (2 ** attempt)
                print(f"  Prøver igjen om {wait}s...")
                time.sleep(wait)
        except json.JSONDecodeError as e:
            print(f"  JSON-parse feilet: {e}")
            return None
    return None


def item_to_markdown(item):
    """Convert a HNygard JSON item to our markdown+frontmatter format."""
    case_num = item.get("sivilombudetSaksnummer", "") or ""
    title = (item.get("tittel", "") or "").strip()
    description = (item.get("beskrivelse", "") or "").strip()
    content = (item.get("uttalelse", "") or "").strip()
    url = (item.get("url", "") or "").strip().rstrip("/")
    date_uttalelse = (item.get("datoUttalelse", "") or "").strip()
    date_published = (item.get("datoPublisert", "") or "").strip()

    # Lovreferanser er i lister, ikke streng
    law_refs = get_all_law_refs(item)
    law_ref = "; ".join(law_refs[:10])

    # Hvis tittel er tom, hent fra starten av uttalelsen
    if not title and content:
        first_line = content.split("\n")[0].strip()
        title = re.split(r"\s*Dato og saksnummer:", first_line)[0].strip()
        title = title[:150]

    # Bruk uttalelsesdato, fallback til publiseringsdato
    date = date_uttalelse or date_published
    # Konverter norsk datoformat (31.10.2025) til ISO (2025-10-31)
    date_match = re.match(r"(\d{2})\.(\d{2})\.(\d{4})", date)
    if date_match:
        date = f"{date_match.group(3)}-{date_match.group(2)}-{date_match.group(1)}"

    # Generer ID fra saksnummer
    case_ref_clean = ""
    somb_id = ""
    for ref in re.split(r"[,;]\s*", case_num):
        ref = ref.strip()
        m = re.search(r"(?:SM-)?(\d{4})[/-](\d+)", ref)
        if m:
            year, num = m.group(1), m.group(2)
            if not somb_id:
                somb_id = f"somb-{year}-{num}"
                case_ref_clean = f"{year}/{num}"
            break

    if not somb_id:
        # Fallback: bruk slug fra URL
        slug_match = re.search(r"/uttalelser/(.+?)/?$", url)
        if slug_match:
            somb_id = slug_match.group(1)[:60]
        else:
            somb_id = f"unknown-{hash(title) % 100000}"

    # Ekstraher lovseksjoner
    law_sections = extract_law_sections(item)

    # Bygg frontmatter
    lines = [
        "---",
        f"id: {somb_id}",
        "type: tolkningsuttalelse",
        f"title: >-",
        f"  {title}",
    ]

    if description:
        # Trunkert summary
        summary = description[:300].replace('"', "'")
        lines.append(f"summary: >-")
        lines.append(f"  {summary}")

    lines.append(f"source_url: {url}")
    lines.append("source_name: Sivilombudet")
    lines.append(f"date: '{date}'")
    lines.append(f"last_verified: '{time.strftime('%Y-%m-%d')}'")
    lines.append("status: gjeldende")
    lines.append("issuer: Sivilombudet")

    if case_ref_clean:
        lines.append(f"case_reference: '{case_ref_clean}'")

    if law_ref:
        lines.append(f"law_reference_raw: >-")
        lines.append(f"  {law_ref[:200]}")

    if law_sections:
        lines.append("law_sections:")
        for sec in law_sections:
            lines.append(f"  - {sec}")

    lines.append("llm_enriched: false")
    lines.append("source_dataset: HNygard/sivilombudet-uttalelser")
    lines.append("---")
    lines.append("")

    # Innhold
    if content:
        # Rens HTML-rester
        content = re.sub(r"<[^>]+>", "", content)
        content = re.sub(r"&nbsp;", " ", content)
        content = re.sub(r"&amp;", "&", content)
        content = re.sub(r"&lt;", "<", content)
        content = re.sub(r"&gt;", ">", content)
        content = re.sub(r"\n{3,}", "\n\n", content)
        lines.append(content.strip())
    elif description:
        lines.append(description.strip())

    return somb_id, "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Hent Sivilombudet-uttalelser fra HNygard/sivilombudet-uttalelser"
    )
    parser.add_argument("--list-only", action="store_true",
                        help="Bare list nye relevante uttalelser")
    parser.add_argument("--all", action="store_true",
                        help="Hent alle (ignorer eksisterende)")
    parser.add_argument("--no-content", action="store_true",
                        help="Lagre uten fulltekst (bare metadata)")
    args = parser.parse_args()

    # Steg 1: Hent eksisterende
    print("Leser eksisterende uttalelser...")
    existing = get_existing_ids()
    print(f"  {len(existing)} eksisterende IDs/URLs/case_references")

    # Steg 2: Last ned JSON-datasettet
    print(f"\nLaster ned datasett fra GitHub...")
    data = fetch_json(JSON_URL)
    if not data:
        print("FEILET — kunne ikke laste ned datasettet")
        sys.exit(1)

    items = data.get("items", [])
    total = len(items)
    print(f"  {total} uttalelser i datasettet")
    print(f"  Sist oppdatert: {data.get('lastUpdated', 'ukjent')}")

    # Steg 3: Filtrer på relevante lover
    relevant = [item for item in items if matches_law_filter(item)]
    print(f"  {len(relevant)} relatert til PBL/SAK10/TEK17")

    # Steg 4: Fjern duplikater mot eksisterende
    new_items = []
    skipped = 0
    for item in relevant:
        case_num = item.get("sivilombudetSaksnummer", "") or ""
        url = (item.get("url", "") or "").rstrip("/")

        # Sjekk alle varianter av IDen
        is_existing = url in existing
        for ref in re.split(r"[,;]\s*", case_num):
            for variant in normalize_case_ref(ref):
                if variant in existing:
                    is_existing = True
                    break

        if args.all or not is_existing:
            new_items.append(item)
        else:
            skipped += 1

    print(f"  {skipped} allerede eksisterer lokalt")
    print(f"  {len(new_items)} nye uttalelser å hente")

    if args.list_only:
        print(f"\nNye uttalelser ({len(new_items)}):")
        for i, item in enumerate(new_items, 1):
            case_num = item.get("sivilombudetSaksnummer", "?")
            title = (item.get("tittel", "") or "").strip()
            # Tittel er ofte tom — hent fra starten av uttalelsen
            if not title:
                content = (item.get("uttalelse") or "")
                first_line = content.split("\n")[0].strip()
                title = re.split(r"\s*Dato og saksnummer:", first_line)[0].strip()
            title = title[:70]
            sections = extract_law_sections(item)
            pbl_refs = [r for r in get_all_law_refs(item) if "plan" in r.lower() or "byggesak" in r.lower() or "byggteknisk" in r.lower()]
            print(f"  {i}. {case_num} — {title}")
            if sections:
                print(f"     §§: {', '.join(sections)}")
            elif pbl_refs:
                print(f"     Lov: {'; '.join(pbl_refs[:3])}")
        return

    if not new_items:
        print("\nIngen nye uttalelser å hente.")
        return

    # Steg 5: Konverter og lagre
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    fetched = []

    for i, item in enumerate(new_items, 1):
        somb_id, md_content = item_to_markdown(item)

        if args.no_content:
            # Strip content, keep only frontmatter
            parts = md_content.split("---\n", 2)
            if len(parts) >= 3:
                md_content = f"---\n{parts[1]}---\n"

        filename = f"{somb_id}.md"
        filepath = OUTPUT_DIR / filename

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(md_content)

        title = (item.get("tittel", "") or "")[:50]
        case_num = item.get("sivilombudetSaksnummer", "?")
        sections = extract_law_sections(item)
        print(f"  [{i}/{len(new_items)}] {case_num} — {title}... -> {filename}")

        fetched.append({
            "file": filename,
            "id": somb_id,
            "case_num": case_num,
            "title": item.get("tittel", ""),
            "sections": sections,
        })

    # Steg 6: Skriv _index.yaml
    index_path = OUTPUT_DIR / "_index.yaml"
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(f"# Sivilombudet-uttalelser fra HNygard/sivilombudet-uttalelser\n")
        f.write(f"# Hentet {time.strftime('%Y-%m-%d')}\n")
        f.write(f"source: https://github.com/HNygard/sivilombudet-uttalelser\n")
        f.write(f"total_in_dataset: {total}\n")
        f.write(f"relevant_pbl_sak10_tek17: {len(relevant)}\n")
        f.write(f"already_existing: {skipped}\n")
        f.write(f"new_fetched: {len(fetched)}\n")
        f.write(f"\ndocuments:\n")
        for doc in fetched:
            f.write(f"  - id: {doc['id']}\n")
            f.write(f"    case_num: \"{doc['case_num']}\"\n")
            title_escaped = doc['title'].replace('"', "'")
            f.write(f"    title: \"{title_escaped[:80]}\"\n")
            if doc['sections']:
                f.write(f"    law_sections: [{', '.join(doc['sections'])}]\n")
            f.write(f"    status: not_structured\n")

    print(f"\nFerdig: {len(fetched)} uttalelser lagret -> {OUTPUT_DIR}/")
    print(f"Neste steg: Strukturer med temaer og flytt til data/tolkningsuttalelser/sivilombudet/")


if __name__ == "__main__":
    main()
