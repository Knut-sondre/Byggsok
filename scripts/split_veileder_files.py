#!/usr/bin/env python3
"""Split monolithic DiBK veiledning files into per-sub-node files.

Reads from data/incoming/dibk-{law}/ (master source) and writes to
data/veileder/{law}/{section}/ (new directory structure).

Each output file has:
- YAML frontmatter (id, type, title, parent, source_url, etc.)
- ## heading
- ### Bestemmelse (blockquote from lovdata_cache)
- ### Veiledning (guidance text from incoming file)

Reuses boundary-detection logic from build_hypergraph.py.
"""

import json
import os
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
INCOMING_SAK10 = DATA_DIR / "incoming" / "dibk-sak10"
INCOMING_TEK17 = DATA_DIR / "incoming" / "dibk-tek17"
VEILEDER_DIR = DATA_DIR / "veileder"
LOVDATA_CACHE = DATA_DIR / "lovdata_cache"

# --- Ledd number mapping (from build_hypergraph.py) ---
_LEDD_MAP = {
    "første": 1, "andre": 2, "annet": 2, "tredje": 3, "fjerde": 4,
    "femte": 5, "sjette": 6, "syvende": 7, "sjuende": 7, "åttende": 8,
    "niende": 9,
}

_LEDD_WORDS = {
    1: "første", 2: "andre", 3: "tredje", 4: "fjerde", 5: "femte",
    6: "sjette", 7: "sjuende", 8: "åttende", 9: "niende",
}

# --- Frontmatter regex ---
RE_FRONTMATTER_END = re.compile(r"^---\s*$", re.MULTILINE)


def skip_frontmatter(text: str) -> str:
    """Return text after YAML frontmatter."""
    if text.startswith("---"):
        m = RE_FRONTMATTER_END.search(text, 4)
        if m:
            return text[m.end():]
    return text


# --- Boundary detection (ported from build_hypergraph.py) ---

def find_veil_boundaries(lines: list[str]) -> list[tuple[str, int]]:
    """Find Veiledning/Innledning section boundaries.
    Returns list of (key, line_index) tuples."""
    boundaries: list[tuple[str, int]] = []

    for i, line in enumerate(lines):
        s = line.strip()

        # Innledning
        if s.startswith("Innledning til veiledning"):
            boundaries.append(("intro", i))
            continue

        # "Veiledning til bestemmelsen"
        if re.match(r"^Veiledning til bestemmelsen\s*$", s, re.IGNORECASE):
            boundaries.append(("intro", i))
            continue

        # Compound ledd "Veiledning til Nth og Mth ledd"
        m_compound = re.match(
            r"^Veiledning til\s+"
            r"(første|andre|annet|tredje|fjerde|femte|sjette|syvende|sjuende|åttende|niende)\s+og\s+"
            r"(første|andre|annet|tredje|fjerde|femte|sjette|syvende|sjuende|åttende|niende)\s+ledd\s*$",
            s, re.IGNORECASE,
        )
        if m_compound:
            n1 = _LEDD_MAP.get(m_compound.group(1).lower(), 0)
            n2 = _LEDD_MAP.get(m_compound.group(2).lower(), 0)
            boundaries.append((f"ledd{n1}-{n2}", i))
            continue

        # "Veiledning til [Nth ledd] [bokstav X] [nr. N]"
        m = re.match(
            r"^Veiledning til\s+"
            r"(?:(første|andre|annet|tredje|fjerde|femte|sjette|syvende|sjuende|åttende|niende)\s+ledd\s*)?"
            r"(?:bokstav\s+([a-z]))?"
            r"(?:\s*nr\.\s*(\d+))?\s*$",
            s, re.IGNORECASE,
        )
        if not m:
            # "Veiledning til bokstav X [nr. N]" (no ledd prefix)
            m2 = re.match(
                r"^Veiledning til\s+bokstav\s+([a-z])(?:\s*nr\.\s*(\d+))?\s*$",
                s, re.IGNORECASE,
            )
            if m2:
                bokstav = m2.group(1)
                nr = m2.group(2)
                key = f"{bokstav}-nr{nr}" if nr else bokstav
                boundaries.append((key, i))
            continue

        ledd_word, bokstav, nr = m.group(1), m.group(2), m.group(3)
        ledd_num = _LEDD_MAP.get(ledd_word.lower()) if ledd_word else None

        if bokstav:
            if ledd_num and ledd_num > 1:
                key = f"ledd{ledd_num}-{bokstav}"
            else:
                key = bokstav
            if nr:
                key += f"-nr{nr}"
        elif ledd_num:
            key = f"ledd{ledd_num}"
        else:
            continue

        boundaries.append((key, i))

    return boundaries


def slugify_header(text: str) -> str:
    """Create a short slug from a header text."""
    text = re.sub(r'^(Ansvarlig\s+|Overordnet\s+)', '', text, flags=re.IGNORECASE)
    slug = text[:40].lower().strip()
    slug = re.sub(r'[^a-z0-9æøå]+', '-', slug)
    slug = slug.strip('-')
    return slug or "section"


def find_header_boundaries(
    lines: list[str], level: int = 4, header_filter: str | None = None,
) -> list[tuple[str, int]]:
    """Find markdown header boundaries at a specific level."""
    prefix = "#" * level + " "
    boundaries: list[tuple[str, int]] = []
    filter_re = re.compile(header_filter) if header_filter else None

    # Intro boundary
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("Innledning til veiledning"):
            boundaries.append(("intro", i))
            break
    else:
        boundaries.append(("intro", 0))

    # Veiledning til ... boundaries
    veil_boundaries = find_veil_boundaries(lines)
    boundaries.extend(veil_boundaries)

    # Headers at specified level
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith(prefix) and not s.startswith("#" * (level + 1)):
            header_text = s[len(prefix):].strip()
            if filter_re and not filter_re.match(header_text):
                continue
            key = slugify_header(header_text)
            if key and ("intro", i) not in boundaries:
                boundaries.append((key, i))

    return boundaries


# --- SAK10 §4-1 custom boundary detection ---

_VEIL_41_SECTIONS = [
    ("intro", None, "lov:sak10§4-1"),
    ("a", r"^a\.\s+Frittliggende bygning", "lov:sak10§4-1-a"),
    ("b", r"^b\.\s+Tilbygg", "lov:sak10§4-1-b"),
    ("c", r"^c\.\s+Frittliggende byggverk", "lov:sak10§4-1-c"),
    ("d", r"^d\.\s+Terrasser? ", "lov:sak10§4-1-d"),
    ("e", r"^e\.\s+Følgende", "lov:sak10§4-1-e"),
    ("f", r"^f\.\s+Følgende", "lov:sak10§4-1-f"),
]

_VEIL_41_E_ITEMS = [
    ("e1", r"^1\.\s+ikke-bærende"),
    ("e2", r"^2\.\s+reparasjon"),
    ("e3", r"^3\.\s+installering.*våtrom"),
    ("e4", r"^4\.\s+installering.*enkle"),
    ("e5", r"^5\.\s+installering.*ildsted"),
]

_VEIL_41_F_ITEMS = [
    ("f1", r"^1\.\s+levegg.*1,8.*10,0"),
    ("f2", r"^2\.\s+levegg.*1,8.*5,0"),
    ("f3", r"^3\.\s+innhegning"),
    ("f4", r"^4\.\s+skilt"),
    ("f5", r"^5\.\s+småcellebasestasjon"),
    ("f6", r"^6\.\s+mindre forstøtningsmur"),
    ("f7", r"^7\.\s+mindre fylling"),
    ("f8", r"^8\.\s+graving for kabler"),
    ("f9", r"^9\.\s+lokal drenering"),
    ("f10", r"^10\.\s+intern veg"),
]


def find_line_index(lines: list[str], pattern: str, start: int = 0) -> int | None:
    """Find first line matching pattern from start index."""
    pat = re.compile(pattern, re.IGNORECASE)
    for i in range(start, len(lines)):
        if pat.search(lines[i]):
            return i
    return None


def find_41_boundaries(lines: list[str]) -> list[tuple[str, int]]:
    """Find boundaries for SAK10 §4-1 using custom logic."""
    # Main bokstav boundaries
    main_boundaries: list[tuple[str, int]] = []
    for key, pattern, _ in _VEIL_41_SECTIONS:
        if pattern is None:
            main_boundaries.append((key, 0))
        else:
            idx = find_line_index(lines, pattern)
            if idx is not None:
                main_boundaries.append((key, idx))
    main_boundaries.sort(key=lambda x: x[1])

    # Find e and f ranges
    e_start = e_end = f_start = f_end = None
    for i, (key, idx) in enumerate(main_boundaries):
        if key == "e":
            e_start = idx
            for j in range(i + 1, len(main_boundaries)):
                if main_boundaries[j][0] == "f":
                    e_end = main_boundaries[j][1]
                    break
        elif key == "f":
            f_start = idx
            ledd2_idx = find_line_index(lines, r"^Veiledning til andre ledd", idx)
            f_end = ledd2_idx if ledd2_idx else len(lines)

    # E sub-items
    e_subs: list[tuple[str, int]] = []
    if e_start is not None and e_end is not None:
        for key, pattern in _VEIL_41_E_ITEMS:
            idx = find_line_index(lines, pattern, e_start)
            if idx is not None and idx < e_end:
                e_subs.append((key, idx))
        e_subs.sort(key=lambda x: x[1])

    # F sub-items
    f_subs: list[tuple[str, int]] = []
    if f_start is not None and f_end is not None:
        for key, pattern in _VEIL_41_F_ITEMS:
            idx = find_line_index(lines, pattern, f_start)
            if idx is not None and idx < f_end:
                f_subs.append((key, idx))
        f_subs.sort(key=lambda x: x[1])

    # Build final boundaries
    # Remove e and f (replaced by sub-items), keep intro, a-d
    result: list[tuple[str, int]] = []
    for key, idx in main_boundaries:
        if key not in ("e", "f"):
            result.append((key, idx))
    result.extend(e_subs)
    result.extend(f_subs)

    # Add ledd 2-4
    ledd2_idx = find_line_index(lines, r"^Veiledning til andre ledd")
    if ledd2_idx is not None:
        result.append(("ledd2-4", ledd2_idx))

    result.sort(key=lambda x: x[1])
    return result


# --- Bestemmelsestekst extraction from lovdata_cache ---

def load_lovdata_section(law: str, section: str) -> str:
    """Load the full text of a section from lovdata_cache."""
    cache_file = LOVDATA_CACHE / f"{law}_sections.json"
    if not cache_file.exists():
        return ""
    data = json.loads(cache_file.read_text(encoding="utf-8"))
    sections_list = data.get("sections", []) if isinstance(data, dict) else data
    for entry in sections_list:
        if not isinstance(entry, dict):
            continue
        num = entry.get("number", "")
        if num == section:
            return entry.get("full_text", entry.get("text", ""))
    return ""


def parse_bestemmelse_by_ledd(full_text: str) -> dict[str, str]:
    """Parse lovdata full_text into per-ledd chunks.

    Returns dict mapping 'leddN' to the ledd text, and
    'full' to the complete text.
    """
    result = {"full": full_text}

    # Split on (N) pattern for numbered ledd
    parts = re.split(r'(?=\(\d+\)\s)', full_text)
    for part in parts:
        m = re.match(r'\((\d+)\)\s', part)
        if m:
            ledd_num = int(m.group(1))
            result[f"ledd{ledd_num}"] = part.strip()

    return result


def extract_bestemmelse_for_key_sak10_41(
    key: str, lovdata_text: str
) -> str:
    """Extract bestemmelsestekst for a specific sak10-4-1 sub-section key."""
    if key == "intro":
        # First paragraph of the section (the general intro)
        lines = lovdata_text.split(".")
        # Take up to the "Frittliggende bygning" part
        idx = lovdata_text.find("Frittliggende bygning")
        if idx > 0:
            return lovdata_text[:idx].strip()
        return ""

    # For bokstav a-d: look for the pattern in the running text
    bokstav_patterns = {
        "a": (r"Frittliggende bygning på bebygd eiendom", r"Tilbygg som verken"),
        "b": (r"Tilbygg som verken", r"Frittliggende byggverk som er knyttet"),
        "c": (r"Frittliggende byggverk som er knyttet", r"Terrasser som har en høyde"),
        "d": (r"Terrasser som har en høyde", r"Følgende mindre tiltak i eksisterende"),
    }
    if key in bokstav_patterns:
        start_pat, end_pat = bokstav_patterns[key]
        start = lovdata_text.find(start_pat[:30])
        end = lovdata_text.find(end_pat[:30])
        if start >= 0 and end > start:
            return lovdata_text[start:end].strip()
        elif start >= 0:
            return lovdata_text[start:start+500].strip()
        return ""

    # For e1-e5
    e_patterns = {
        "e1": ("ikke-bærende vegg", "reparasjon av bygningstekniske"),
        "e2": ("reparasjon av bygningstekniske", "installering, endring og reparasjon av våtrom"),
        "e3": ("installering, endring og reparasjon av våtrom", "installering og endring av enkle"),
        "e4": ("installering og endring av enkle", "installering, endring og reparasjon av ildsted"),
        "e5": ("installering, endring og reparasjon av ildsted", "Følgende mindre tiltak utendørs"),
    }
    if key in e_patterns:
        start_pat, end_pat = e_patterns[key]
        start = lovdata_text.lower().find(start_pat.lower())
        end = lovdata_text.lower().find(end_pat.lower())
        if start >= 0 and end > start:
            return lovdata_text[start:end].strip()
        elif start >= 0:
            return lovdata_text[start:start+300].strip()
        return ""

    # For f1-f10
    f_patterns = {
        "f1": ("Levegg (skjermvegg) med høyde inntil 1,8 m og lengde inntil 10,0", "levegg (skjermvegg) med høyde inntil 1,8 m og lengde inntil 5,0"),
        "f2": ("levegg (skjermvegg) med høyde inntil 1,8 m og lengde inntil 5,0", "innhegning mot veg"),
        "f3": ("innhegning mot veg", "skilt- og reklameinnretning"),
        "f4": ("skilt- og reklameinnretning", "småcellebasestasjoner"),
        "f5": ("småcellebasestasjoner", "mindre forstøtningsmur"),
        "f6": ("mindre forstøtningsmur", "mindre fylling"),
        "f7": ("mindre fylling", "graving for kabler"),
        "f8": ("graving for kabler", "lokal drenering"),
        "f9": ("lokal drenering", "intern veg"),
        "f10": ("intern veg", "Tiltakshaver har ansvar"),
    }
    if key in f_patterns:
        start_pat, end_pat = f_patterns[key]
        start = lovdata_text.lower().find(start_pat.lower())
        end = lovdata_text.lower().find(end_pat.lower())
        if start >= 0 and end > start:
            return lovdata_text[start:end].strip()
        elif start >= 0:
            return lovdata_text[start:start+300].strip()
        return ""

    # ledd2-4: the last ledd
    if key == "ledd2-4":
        idx = lovdata_text.find("Tiltakshaver har ansvar")
        if idx >= 0:
            return lovdata_text[idx:].strip()
        return ""

    return ""


def extract_bestemmelse_for_key_ledd(
    key: str, lovdata_text: str
) -> str:
    """Extract bestemmelsestekst for a ledd-based key from lovdata cache."""
    ledd_map = parse_bestemmelse_by_ledd(lovdata_text)

    if key == "intro":
        return ""  # Intro has no bestemmelse

    # Simple ledd (ledd1, ledd2, ...)
    m = re.match(r'^ledd(\d+)$', key)
    if m:
        return ledd_map.get(f"ledd{m.group(1)}", "")

    # Compound ledd (ledd2-3)
    m = re.match(r'^ledd(\d+)-(\d+)$', key)
    if m:
        n1, n2 = int(m.group(1)), int(m.group(2))
        parts = []
        for n in range(n1, n2 + 1):
            t = ledd_map.get(f"ledd{n}", "")
            if t:
                parts.append(t)
        return "\n\n".join(parts)

    # Bokstav within a ledd (ledd5-a, a, etc.)
    m = re.match(r'^(?:ledd(\d+)-)?([a-z])$', key)
    if m:
        ledd_num = int(m.group(1)) if m.group(1) else None
        bokstav = m.group(2)
        # Find the bokstav text within the appropriate ledd
        if ledd_num:
            ledd_text = ledd_map.get(f"ledd{ledd_num}", lovdata_text)
        else:
            ledd_text = lovdata_text

        # Look for "a)" or "a." pattern in the ledd text
        pat = re.compile(
            rf'{bokstav}\)\s|{bokstav}\.\s',
            re.IGNORECASE
        )
        match = pat.search(ledd_text)
        if match:
            start = match.start()
            # Find end: next bokstav or end of ledd
            next_letter = chr(ord(bokstav) + 1)
            next_pat = re.compile(rf'{next_letter}\)\s|{next_letter}\.\s|\(\d+\)\s', re.IGNORECASE)
            next_match = next_pat.search(ledd_text, match.end())
            if next_match:
                return ledd_text[start:next_match.start()].strip()
            else:
                return ledd_text[start:].strip()
        return ""

    return ""


# --- Veiledning text extraction ---

def extract_veiledning_sections(
    lines: list[str],
    boundaries: list[tuple[str, int]],
) -> list[tuple[str, str, str]]:
    """Extract (key, bestemmelse_from_file, veiledning_text) for each boundary.

    The bestemmelse_from_file is the text found in the gap between the
    previous section's end and the current "Veiledning til..." line.
    """
    boundaries = sorted(boundaries, key=lambda x: x[1])
    sections: list[tuple[str, str, str]] = []

    for i, (key, start_idx) in enumerate(boundaries):
        end_idx = boundaries[i + 1][1] if i + 1 < len(boundaries) else len(lines)
        section_lines = lines[start_idx:end_idx]

        # The first line is typically the "Veiledning til..." header
        # Skip it and any immediately following blank lines
        veil_start = 0
        if section_lines and re.match(
            r'^(Veiledning til |Innledning til veiledning)',
            section_lines[0].strip(), re.IGNORECASE
        ):
            veil_start = 1
            while veil_start < len(section_lines) and not section_lines[veil_start].strip():
                veil_start += 1

        veiledning_text = "\n".join(section_lines[veil_start:]).strip()

        # Find bestemmelse in the gap before this boundary
        # (the text between end of previous section's veiledning and
        # the current "Veiledning til..." line)
        bestemmelse_from_file = ""
        if i > 0:
            prev_end = boundaries[i - 1][1]
            # Gap = lines from previous boundary's section content to current boundary
            # Actually: from end of previous section to start of current
            gap_start = boundaries[i - 1][1]
            gap_end = start_idx
            # The gap contains: previous veiledning + bestemmelse for current section
            # Find the last non-veil content: lines just before start_idx
            bestemmelse_lines = []
            for j in range(start_idx - 1, gap_start - 1, -1):
                line = lines[j].strip()
                if not line:
                    if bestemmelse_lines:
                        break  # Hit blank line after finding bestemmelse
                    continue
                # Stop if we hit a veiledning header
                if re.match(r'^(Veiledning til |Innledning|###|##\s)', line, re.IGNORECASE):
                    break
                bestemmelse_lines.insert(0, lines[j])
            bestemmelse_from_file = "\n".join(bestemmelse_lines).strip()

        sections.append((key, bestemmelse_from_file, veiledning_text))

    return sections


# --- File writing ---

def write_output_file(
    output_dir: Path,
    law: str,
    section: str,
    key: str,
    label: str,
    source_url: str,
    bestemmelse: str,
    veiledning: str,
    date: str = "2026-03-18",
):
    """Write a single output file with frontmatter, bestemmelse blockquote, and veiledning."""
    output_dir.mkdir(parents=True, exist_ok=True)

    node_id = f"dibk-veil-{law}-{section}-{key}"
    filename = f"{law}-{section}-{key}.md"
    filepath = output_dir / filename

    # Build title
    title = f"DiBK veiledning {law.upper()} § {section} {key}: {label}"

    # Build content
    parts = []

    # Frontmatter
    parts.append("---")
    parts.append(f"id: {node_id}")
    parts.append("type: veiledning")
    parts.append(f"title: '{title}'")
    parts.append(f"parent: {law}-{section}")
    parts.append(f"source_url: '{source_url}'")
    parts.append("source_name: DiBK")
    parts.append(f"date: '{date}'")
    parts.append("status: gjeldende")
    parts.append("related:")
    parts.append(f"- {law}-{section}")
    parts.append("---")
    parts.append("")

    # Heading
    heading_suffix = label
    if key == "intro":
        parts.append(f"## {heading_suffix}")
    elif key.startswith("ledd"):
        parts.append(f"## {heading_suffix}")
    elif re.match(r'^[a-h]$', key):
        parts.append(f"## Bokstav {key} — {heading_suffix}")
    elif re.match(r'^[a-z]\d+$', key):
        parts.append(f"## Bokstav {key[0]} nr. {key[1:]} — {heading_suffix}")
    elif re.match(r'^ledd\d+-[a-z]$', key):
        ledd = key.split("-")[0]
        bokstav = key.split("-")[1]
        parts.append(f"## {ledd.capitalize()} bokstav {bokstav} — {heading_suffix}")
    else:
        parts.append(f"## {heading_suffix}")
    parts.append("")

    # Bestemmelse blockquote
    if bestemmelse:
        parts.append("### Bestemmelse")
        parts.append("")
        for line in bestemmelse.split("\n"):
            line = line.strip()
            if line:
                parts.append(f"> {line}")
            else:
                parts.append(">")
        parts.append("")

    # Veiledning
    parts.append("### Veiledning")
    parts.append("")
    parts.append(veiledning)
    parts.append("")

    filepath.write_text("\n".join(parts), encoding="utf-8")
    return filepath


# === PILOT CONFIGURATIONS ===

# --- SAK10 §4-1 labels ---
SAK10_41_LABELS = {
    "intro": "Innledning — unntak fra søknadsplikt",
    "a": "Frittliggende bygning ≤ 50 m² (garasje, bod, uthus)",
    "b": "Tilbygg ≤ 15 m²",
    "c": "Frittliggende byggverk jordbruk/skogbruk ≤ 15 m²",
    "d": "Terrasser ≤ 1,0 m høyde",
    "e1": "Ikke-bærende vegg innenfor branncelle/lydområde",
    "e2": "Reparasjon av bygningstekniske installasjoner",
    "e3": "Installering/endring/reparasjon av våtrom",
    "e4": "Enkle installasjoner (solenergianlegg, vann/avløp)",
    "e5": "Installering/endring/reparasjon av ildsted",
    "f1": "Levegg ≤ 1,8m / ≤ 10m (≥ 1,0m fra nabogrense)",
    "f2": "Levegg ≤ 1,8m / ≤ 5m (inntil nabogrense)",
    "f3": "Innhegning mot veg ≤ 1,5m",
    "f4": "Skilt/reklameinnretning ≤ 3,0 m²",
    "f5": "Antenne/parabolantenne/småcellebasestasjon",
    "f6": "Forstøtningsmur",
    "f7": "Fylling/planering av terreng",
    "f8": "Graving for kabler",
    "f9": "Lokal drenering, rør-/ledningsbrudd",
    "f10": "Intern veg og biloppstillingsplasser",
    "ledd2-4": "Tiltakshavers ansvar og meldingsplikt (ledd 2-4)",
}

# --- SAK10 §4-3 labels ---
SAK10_43_LABELS = {
    "intro": "Innledning — unntak for tiltak etter andre lover",
    "ledd1": "Første ledd — omfang av unntak for bokstav a-h",
    "a": "Offentlige veganlegg (veglov)",
    "b": "Vannkraftanlegg/vassdrag",
    "c": "Elektrisk energi/fjernvarme (energiloven)",
    "d": "Fornybar energi til havs (havenergilova)",
    "e": "Landbruksveier (skogbrukslova/jordlova)",
    "f": "Flytende akvakulturanlegg (akvakulturloven)",
    "g": "Steinbrudd/gruver/massetak (mineralloven)",
    "h": "Gjerder/anlegg reindrift (reindriftsloven)",
    "ledd2": "Andre ledd — delvis unntak",
    "ledd2-a": "Bygninger/installasjoner til vannkraft/energi",
    "ledd2-b": "Jernbaneanlegg (jernbaneloven)",
    "ledd2-c": "Navigasjonsinnretninger",
    "ledd2-d": "Moloer/dekningsverk i sjø",
    "ledd3": "Brann- og eksplosjonsvernloven — unntak",
    "ledd4": "Underretning til kommunen",
}

# --- TEK17 §11-8 labels ---
TEK17_118_LABELS = {
    "intro": "Innledning — brannceller generelt",
    "ledd1": "Første ledd — oppdeling i brannceller",
    "ledd2": "Andre ledd — areal/brannmotstand",
    "a-generelt": "A. Generelt",
    "b-branncellebegrensende-vegg-og-etasjes": "B. Branncellebegrensende vegg og etasjeskiller",
    "c-dør-og-luke-i-branncellebegrensende-b": "C. Dør og luke i branncellebegrensende bygningsdel",
    "d-vindu-i-branncellebegrensende-bygning": "D. Vindu i branncellebegrensende bygningsdel",
    "e-heissjakt-og-installasjonssjakt": "E. Heissjakt og installasjonssjakt",
    "f-trapperom": "F. Trapperom",
    "g-røykkontroll": "G. Røykkontroll",
    "h-forebygging-av-utvendig-brannsprednin": "H. Forebygging av utvendig brannspredning",
    "i-forebygging-av-horisontal-brannspredn": "I. Forebygging av horisontal brannspredning via vinduer",
    "j-forebygging-av-brannspredning-via-kal": "J. Forebygging av brannspredning via kaldt loft",
    "k-brannceller-over-flere-plan": "K. Brannceller over flere plan",
    "l-brannskille-mellom-garasje-og-annet-b": "L. Brannskille mellom garasje og annet byggverk",
    "m-garasje-i-byggverk-for-annet-formål": "M. Garasje i byggverk for annet formål",
    "n-rom-som-forbinder-garasje-og-rom-for": "N. Rom som forbinder garasje og rom for annet formål",
    "o-brannsluse": "O. Brannsluse",
    "p-rom-for-lagring-av-brensel": "P. Rom for lagring av brensel",
    "q-husdyrrom": "Q. Husdyrrom",
}

# --- TEK17 §7-2 labels ---
TEK17_72_LABELS = {
    "intro": "Innledning — flom og stormflo, sikkerhetsklasser",
    "ledd1": "Første ledd — nasjonal beredskap",
    "ledd2": "Andre ledd — sikkerhetsklasser F1/F2/F3",
    "ledd3": "Tredje ledd — stormflo",
    "ledd4": "Fjerde ledd — erosjon",
    "ledd5": "Femte ledd — mindre tiltak F1",
    "ledd5-a": "Femte ledd bokstav a — tilbygg/påbygg ≤ 50 m²",
    "ledd5-b": "Femte ledd bokstav b — bruksendring/ombygging ≤ 50 m²",
}

# --- TEK17 §1-2 labels ---
TEK17_12_LABELS = {
    "intro": "Innledning — forskriftens anvendelse",
    "ledd1": "Første ledd — driftsbygninger landbruk",
    "ledd2": "Andre ledd — fritidsbolig/liten bolig",
    "ledd3": "Tredje ledd — husvære seter/reindrift/skogsdrift",
    "ledd4": "Fjerde ledd — konstruksjoner og anlegg",
    "ledd5": "Femte ledd — midlertidige bygninger",
    "ledd6": "Sjette ledd — studentboliger unntak",
    "ledd7": "Sjuende ledd — andre studentboliger",
    "ledd8": "Åttende ledd — bruksendring tilleggsdel↔hoveddel",
    "ledd9": "Niende ledd — fritidsfartøy/husbåter",
}


# === SPLITTING FUNCTIONS ===

def split_sak10_41():
    """Split SAK10 §4-1 into 21 files."""
    law, section = "sak10", "4-1"
    source_url = "https://www.dibk.no/regelverk/sak/2/4/4-1"
    incoming = INCOMING_SAK10 / f"{law}-{section}.md"

    print(f"\n=== Splitting {law} §{section} ===")
    text = incoming.read_text(encoding="utf-8")
    body = skip_frontmatter(text)
    lines = body.split("\n")

    # Find boundaries using custom §4-1 logic
    boundaries = find_41_boundaries(lines)
    print(f"  Found {len(boundaries)} boundaries: {[b[0] for b in boundaries]}")

    # Load lovdata cache
    lovdata_text = load_lovdata_section(law, section)

    # Extract sections
    boundaries_sorted = sorted(boundaries, key=lambda x: x[1])
    output_dir = VEILEDER_DIR / law / f"{law}-{section}"
    created = 0

    for i, (key, start_idx) in enumerate(boundaries_sorted):
        end_idx = boundaries_sorted[i + 1][1] if i + 1 < len(boundaries_sorted) else len(lines)
        section_text = "\n".join(lines[start_idx:end_idx]).strip()

        if not section_text:
            continue

        # For sak10-4-1, the boundaries are at the bestemmelsestekst lines
        # (a. Frittliggende...) except for intro and ledd2-4.
        # We need to separate bestemmelse from veiledning.

        # Find "Veiledning til..." within this section
        veil_line = None
        for j in range(start_idx, min(start_idx + 5, end_idx)):
            if re.match(r'^Veiledning til ', lines[j].strip(), re.IGNORECASE):
                veil_line = j
                break

        if veil_line is not None:
            # Bestemmelse = lines from start to veil_line
            bestemmelse_lines = lines[start_idx:veil_line]
            bestemmelse = "\n".join(bestemmelse_lines).strip()
            # Veiledning = lines from veil_line+1 to end
            veil_text = "\n".join(lines[veil_line + 1:end_idx]).strip()
        elif key == "intro":
            bestemmelse = ""
            veil_text = section_text
        elif key == "ledd2-4":
            # The veiledning header IS the first line
            bestemmelse = ""
            veil_text = section_text
            # Try to extract bestemmelse from lovdata
            bestemmelse = extract_bestemmelse_for_key_sak10_41(key, lovdata_text)
        else:
            # For e/f sub-items: the bestemmelse is the numbered line
            # Look for the regulation text line (the first line with "N. ...")
            first_line = lines[start_idx].strip() if start_idx < len(lines) else ""
            if re.match(r'^\d+\.\s', first_line):
                bestemmelse = first_line
                veil_idx = start_idx + 1
                # Skip to "Veiledning til" or next content
                while veil_idx < end_idx and not lines[veil_idx].strip():
                    veil_idx += 1
                # Check if next line is "Veiledning til..."
                if veil_idx < end_idx and re.match(
                    r'^Veiledning til', lines[veil_idx].strip(), re.IGNORECASE
                ):
                    veil_idx += 1
                veil_text = "\n".join(lines[veil_idx:end_idx]).strip()
            else:
                bestemmelse = ""
                veil_text = section_text

        # If we didn't get bestemmelse from file, try lovdata
        if not bestemmelse and key != "intro":
            bestemmelse = extract_bestemmelse_for_key_sak10_41(key, lovdata_text)

        label = SAK10_41_LABELS.get(key, key)
        write_output_file(
            output_dir, law, section, key, label, source_url,
            bestemmelse, veil_text,
        )
        created += 1

    print(f"  Created {created} files in {output_dir}")
    return created


def split_generic_veil(
    law: str,
    section: str,
    source_url: str,
    labels: dict[str, str],
    strategy: str = "veil_headers",
    header_level: int = 2,
    header_filter: str | None = None,
):
    """Split a veiledning file using veil_headers or headers strategy."""
    incoming_dir = INCOMING_SAK10 if law == "sak10" else INCOMING_TEK17
    incoming = incoming_dir / f"{law}-{section}.md"

    print(f"\n=== Splitting {law} §{section} (strategy: {strategy}) ===")
    text = incoming.read_text(encoding="utf-8")
    body = skip_frontmatter(text)
    lines = body.split("\n")

    # Find boundaries
    if strategy == "headers":
        boundaries = find_header_boundaries(lines, header_level, header_filter)
    else:
        boundaries = find_veil_boundaries(lines)

    # Deduplicate and sort
    seen = set()
    unique_boundaries = []
    for key, idx in sorted(boundaries, key=lambda x: x[1]):
        if key not in seen:
            seen.add(key)
            unique_boundaries.append((key, idx))
    boundaries = unique_boundaries

    print(f"  Found {len(boundaries)} boundaries: {[b[0] for b in boundaries]}")

    # Load lovdata cache
    lovdata_text = load_lovdata_section(law, section)

    output_dir = VEILEDER_DIR / law / f"{law}-{section}"
    created = 0

    for i, (key, start_idx) in enumerate(boundaries):
        end_idx = boundaries[i + 1][1] if i + 1 < len(boundaries) else len(lines)
        section_lines = lines[start_idx:end_idx]

        # Skip the "Veiledning til..." header line itself
        veil_start = 0
        if section_lines:
            first = section_lines[0].strip()
            if re.match(r'^(Veiledning til |Innledning til veiledning)', first, re.IGNORECASE):
                veil_start = 1
                # Skip blank lines after header
                while veil_start < len(section_lines) and not section_lines[veil_start].strip():
                    veil_start += 1

        raw_veil_lines = section_lines[veil_start:]

        # Strip trailing bestemmelsestekst block that belongs to the next section.
        # Find the start of the trailing regulation block by scanning backwards
        # from the end for contiguous regulation-like text.
        trail_start = len(raw_veil_lines)
        j = len(raw_veil_lines) - 1
        while j >= 0:
            line = raw_veil_lines[j].strip()
            if not line:
                j -= 1
                continue
            # Check if this line looks like bestemmelsestekst
            if re.match(r'^(\(\d+\)\s|[a-z]\)\s|[a-z]\.\s+[A-ZÆØÅ]|For\s+(tiltak|anlegg|eksisterende)\s)', line):
                trail_start = j
                j -= 1
            else:
                break
        # Only strip if the block starts with a clear regulation marker
        if trail_start < len(raw_veil_lines):
            first_trail = raw_veil_lines[trail_start].strip()
            if re.match(r'^(\(\d+\)\s|[a-z]\)\s|[a-z]\.\s+[A-ZÆØÅ]|For\s+(tiltak|anlegg|eksisterende)\s)', first_trail):
                # Also strip preceding blank lines
                while trail_start > 0 and not raw_veil_lines[trail_start - 1].strip():
                    trail_start -= 1
                raw_veil_lines = raw_veil_lines[:trail_start]

        # Strip trailing empty markdown headers (artifacts like "##\n")
        while raw_veil_lines:
            last = raw_veil_lines[-1].strip()
            if not last or re.match(r'^#{1,6}\s*$', last):
                raw_veil_lines.pop()
            else:
                break

        # For header-strategy sections, strip the duplicate header line
        if strategy == "headers" and raw_veil_lines:
            first_veil = raw_veil_lines[0].strip()
            if first_veil.startswith("## ") or first_veil.startswith("### "):
                raw_veil_lines = raw_veil_lines[1:]
                while raw_veil_lines and not raw_veil_lines[0].strip():
                    raw_veil_lines = raw_veil_lines[1:]

        veil_text = "\n".join(raw_veil_lines).strip()

        # Find bestemmelse from the gap before this boundary.
        # Scan backwards from the boundary to collect all regulation text
        # (may be multi-line with blank lines, e.g. "(1) ... a) ... b) ... g) ...")
        bestemmelse_from_file = ""
        if i > 0 and key != "intro":
            prev_key, prev_idx = boundaries[i - 1]
            # Collect all lines between the previous boundary's content
            # and the current boundary. The regulation text is at the end of this gap.
            gap_end = start_idx
            # Skip blank lines right before the boundary
            while gap_end > prev_idx and not lines[gap_end - 1].strip():
                gap_end -= 1

            # Scan backwards collecting regulation-like lines.
            # The regulation block starts with "(N)" or "a)" etc.
            # Once we find regulation lines, stop if we hit a non-regulation line.
            candidate_lines = []
            found_regulation = False
            j = gap_end - 1
            while j > prev_idx:
                line = lines[j].strip()
                if not line:
                    j -= 1
                    continue
                # Stop if we hit a clear veiledning marker
                if re.match(r'^(Veiledning til |Innledning|#{1,4}\s)', line, re.IGNORECASE):
                    break
                # Stop at list items
                if line.startswith("- "):
                    break
                is_reg = bool(re.match(
                    r'^(\(\d+\)\s|[a-z]\)\s|[a-z]\.\s+[A-ZÆØÅ]|For\s+(tiltak|anlegg|eksisterende)\s)',
                    line
                ))
                if is_reg:
                    found_regulation = True
                    candidate_lines.insert(0, lines[j])
                elif found_regulation:
                    # Hit a non-regulation line after finding regulation lines
                    # — this is likely the previous section's veiledning
                    break
                else:
                    # Haven't found regulation yet — this might be bestemmelse
                    candidate_lines.insert(0, lines[j])
                j -= 1

            # Verify the block starts with a regulation pattern
            if candidate_lines:
                first = candidate_lines[0].strip()
                if re.match(r'^(\(\d+\)\s|[a-z]\)\s|[a-z]\.\s+[A-ZÆØÅ]|For\s+(tiltak|anlegg|eksisterende)\s|Oppføring)', first):
                    bestemmelse_from_file = "\n".join(candidate_lines).strip()
                elif found_regulation:
                    # We found regulation lines but the block starts with
                    # non-regulation text — trim to just the regulation part
                    trimmed = []
                    for cl in candidate_lines:
                        if re.match(r'^(\(\d+\)\s|[a-z]\)\s|[a-z]\.\s+[A-ZÆØÅ])', cl.strip()):
                            trimmed.append(cl)
                        elif trimmed:
                            trimmed.append(cl)
                    if trimmed:
                        bestemmelse_from_file = "\n".join(trimmed).strip()

        # Also try lovdata cache
        bestemmelse_lovdata = extract_bestemmelse_for_key_ledd(key, lovdata_text)

        # Prefer file-extracted bestemmelse (more reliable for per-bokstav),
        # fall back to lovdata only if file extraction is empty
        bestemmelse = bestemmelse_from_file if bestemmelse_from_file else bestemmelse_lovdata

        # For header-strategy sections (A, B, C...) there's no per-section bestemmelse
        if strategy == "headers" and not key.startswith("ledd") and key != "intro":
            bestemmelse = ""  # These are sub-sections of ledd 2 veiledning

        label = labels.get(key, key)
        if not label or label == key:
            label = key.replace("-", " ").title()

        write_output_file(
            output_dir, law, section, key, label, source_url,
            bestemmelse, veil_text,
        )
        created += 1

    print(f"  Created {created} files in {output_dir}")
    return created


def main():
    print("=" * 60)
    print("Veiledning File Splitter — Pilot (5 candidates)")
    print("=" * 60)

    total = 0

    # 1. SAK10 §4-1 (most complex, 21 sub-nodes)
    total += split_sak10_41()

    # 2. SAK10 §4-3 (veil_headers + ledd-bokstav, 17 sub-nodes)
    total += split_generic_veil(
        law="sak10",
        section="4-3",
        source_url="https://www.dibk.no/regelverk/sak/2/4/4-3",
        labels=SAK10_43_LABELS,
    )

    # 3. TEK17 §11-8 (headers with A/B/C/D filter, 20 sub-nodes)
    total += split_generic_veil(
        law="tek17",
        section="11-8",
        source_url="https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/11/iii/11-8",
        labels=TEK17_118_LABELS,
        strategy="headers",
        header_level=2,
        header_filter=r"^[A-Z]\.",
    )

    # 4. TEK17 §7-2 (veil_headers + ledd, 8 sub-nodes)
    total += split_generic_veil(
        law="tek17",
        section="7-2",
        source_url="https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/7/7-2",
        labels=TEK17_72_LABELS,
    )

    # 5. TEK17 §1-2 (veil_headers + bokstav-i-ledd, 10 sub-nodes)
    total += split_generic_veil(
        law="tek17",
        section="1-2",
        source_url="https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/1/1-2",
        labels=TEK17_12_LABELS,
    )

    print(f"\n{'=' * 60}")
    print(f"Total: {total} files created")
    print("=" * 60)

    # Verify counts match expected sub-nodes
    expected = {
        "sak10-4-1": 21,
        "sak10-4-3": 17,
        "tek17-11-8": 20,
        "tek17-7-2": 8,
        "tek17-1-2": 10,
    }
    print("\n--- Verification ---")
    all_ok = True
    for section_key, expected_count in expected.items():
        law = section_key.split("-")[0]
        if law == "sak10":
            section = section_key[6:]  # strip "sak10-"
        else:
            section = section_key[6:]  # strip "tek17-"
        output_dir = VEILEDER_DIR / law / f"{law}-{section}"
        actual = len(list(output_dir.glob("*.md"))) if output_dir.exists() else 0
        status = "✅" if actual == expected_count else "❌"
        if actual != expected_count:
            all_ok = False
        print(f"  {status} {law}-{section}: {actual}/{expected_count} files")

    if all_ok:
        print("\nAll counts match! ✅")
    else:
        print("\nSome counts don't match — check boundaries. ❌")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
