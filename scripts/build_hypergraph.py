#!/usr/bin/env python3
"""
Build a hypergraph from tolkningsuttalelser.

Reads _index.yaml from each law source directory (pbl, SAK10, etc.),
extracts legal references, concepts, and cross-references from all
markdown files, then outputs a unified hypergraph JSON.
"""

import json
import re
import sys
from pathlib import Path

import yaml

# === Configuration ===

BASE_DIR = Path(__file__).resolve().parent.parent
TOLKNINGSUTTALELSER_DIR = BASE_DIR / "tolkningsuttalelser"
OUTPUT_FILE = BASE_DIR / "hypergraph.json"
LAW_STRUCTURE_DIR = BASE_DIR / "data"
KDD_DIR = BASE_DIR / "data" / "tolkningsuttalelser" / "kdd"
DATA_DIR = BASE_DIR / "data"
RETTSPRAKSIS_FILE = BASE_DIR / "research" / "data" / "rettspraksis.yaml"

# Mapping from frontmatter type → hypergraph node type
FRONTMATTER_TYPE_TO_NODE_TYPE = {
    "lov": "law_text",
    "forskrift": "regulation_text",
    "forarbeid": "preparatory_work",
    "rundskriv": "circular",
    "veiledning": "guidance",
    "temaveileder": "topic_guide",
    "rettspraksis": "court_ruling",
}

# Directories in data/ to scan for frontmatter-based files (excludes tolkningsuttalelser/kdd
# which is handled separately by process_kdd_source)
DATA_SCAN_DIRS = [
    DATA_DIR / "lov",
    DATA_DIR / "forskrift",
    DATA_DIR / "forarbeider",
    DATA_DIR / "rundskriv",
    DATA_DIR / "rettspraksis",
    # DiBK-veiledninger handled by process_veiledning() — not scanned generically
]

# Law source directories to process. Each must contain an _index.yaml.
# PBL has been migrated to KDD format in data/tolkningsuttalelser/kdd/ and is
# now processed via process_kdd_source(). SAK10 and Sivilombudet likewise.
# process_source() is retained for potential future use (P4).
LAW_SOURCES = [
    # {"id": "pbl", "dir": TOLKNINGSUTTALELSER_DIR / "pbl", "label": "Plan- og bygningsloven"},
]

# Known legal concepts to extract from document text.
# Keys are canonical IDs, values are regex patterns to match in text.
# NOTE: Concepts absorbed into themes (v3.1) are in THEME_REGEX below.
KNOWN_CONCEPTS = {
    # --- Existing concepts (not absorbed) ---
    "tvangsmulkt": r"\btvangsmulkt(?:en|er)?\b",
    "overtredelsesgebyr": r"\bovertredelsesgebyr(?:et|ene)?\b",
    "tilbakeforing": r"\btilbakeføring(?:en)?\b",
    "nabovarsling": r"\bnabovars(?:el|ling)(?:en)?\b",
    "nabosamtykke": r"\bnabosamtykke(?:t)?\b",
    "selvbygger": r"\bselvbygger(?:en|e)?\b",
    "grensejustering": r"\bgrensejustering(?:en)?\b",
    "terrenginngrep": r"\bterrenginngrep(?:et|ene)?\b",
    "stottemur": r"\bstøttemur(?:en|er)?\b",
    "boenhet": r"\bboenhet(?:en|er)?\b",
    "hybel": r"\bhybel(?:en|er|leilighet)?\b",
    "brannsikkerhet": r"\bbrann(?:sikkerhet|celle|krav)\b",
    "kvikkleire": r"\bkvikkleire\b",
    "flom": r"\bflom(?:fare|vurdering|sone)?\b",
    "ras": r"\b(?:skred|ras)(?:fare|sikring|vurdering)?\b",
    "estetikk": r"\bestetik(?:k|ken)\b|visuelle?\s+kvalitet",
    "gesimshojde": r"\bgesimshøyde(?:n)?\b",
    "utnyttingsgrad": r"\butnyttingsgrad(?:en)?\b",
    "bya": r"\bBYA\b|bebygd\s+areal",
    "bra": r"\bBRA\b|bruksareal(?:et)?\b",
    "utbyggingsavtale": r"\butbyggingsavtale(?:r|n)?\b",
    "gebyr": r"\bgebyr(?:et|ene|fastsettelse)?\b",
    "garasje": r"\bgarasje(?:n|r)?\b",
    "bod": r"\bbod(?:en|er)\b",
    "levegg": r"\blevegg(?:en|er)?\b",
    "flytebrygge": r"\bflytebrygge(?:n|r)?\b",
    "campingvogn": r"\bcampingvogn(?:en|er)?\b",
    "husbaat": r"\bhusbåt(?:en|er)?\b",
    "atkomst": r"\b(?:atkomst|tilkomst)(?:en|veg|vei)?\b",
    "vannforsyning": r"\bvannforsyning(?:en)?\b",
    "avlop": r"\bavløp(?:s(?:anlegg|vann|ledning))?\b",
    "va-anlegg": r"\bVA-anlegg\b|vann-?\s*og\s*avløp",
    "bortfall-tillatelse": r"\bbortfall\b.*\btillatelse\b",
    "enkeltvedtak": r"\benkeltvedtak(?:et)?\b",
    "forvaltningsrett": r"\bforvaltnings(?:loven|rett(?:en)?)\b",
    "privatrettslig": r"\bprivatrettslig(?:e)?\s+forhold\b",
    "tekniske-krav": r"\btekniske\s+krav\b",
    "samordningsplikt": r"\bsamordningsplikt(?:en)?\b",
    "tiltaksbegrep": r"\btiltaksbegrepet?\b",
    "tillatelse": r"\btillatelse(?:n|r)?\b",
    "forhandskonferanse": r"\bforhåndskonferanse(?:n|r)?\b",
    "refusjon": r"\brefusjon(?:en|er|skrav)?\b",
    "oppdeling-boenhet": r"\boppdeling\b.*\bboenhet\b|\boppdeling\b.*\bbruksenhet\b",
    "hoveddel": r"\bhoveddel(?:en|er)?\b",
    "tilleggsdel": r"\btilleggsdel(?:en|er)?\b",
    "romhojde": r"\bromhøyde(?:n)?\b",
    "seksjonering": r"\bseksjonering(?:en)?\b",
    "tilgjengelighet": r"\btilgjengelighet(?:en|skrav)?\b",
    "parkering": r"\bparkering(?:en|splass|snorm|skrav)?\b",
    "uteoppholdsareal": r"\buteoppholdsareal(?:et|ene)?\b",
    "byggegrense": r"\bbyggegrense(?:n|r)?\b",
    "tomtegrense": r"\btomtegrense(?:n|r)?\b",
    "frittliggende-smaabygg": r"\bfrittliggende\b.*\bsmåbygg\b|\bfrittliggende\b.*\bbygg\b",
    "fordel-ulempe-vurdering": r"\bfordel(?:er)?.*\bulempe(?:r)?\b",
    "midlertidig-dispensasjon": r"\bmidlertidig(?:e)?\s+dispensasjon\b",
    "byggetillatelse": r"\bbyggetillatelse(?:n|r)?\b",
    "fortetting": r"\bfortetting(?:en)?\b",
    "etterhaandssoknad": r"\betterhåndssøknad\b",
    "omgjoering": r"\bomgjøring(?:en)?\b",
    "LNF-omraade": r"\bLNF-område\b|\bLNF-formål\b",
    # --- New concepts (v3.1) ---
    "vedlikehold": r"\bvedlikehold(?:et|sarbeid)?\b",
    "paabygg": r"\bpåbygg(?:et|ing)?\b",
    "vesentlig-endring": r"\bvesentlig(?:e)?\s+endring(?:er)?\b",
    "gjennomfoeringsplan": r"\bgjennomføringsplan(?:en)?\b",
    "baerende-konstruksjon": r"\bbærende\s+konstruksjon(?:er)?\b",
    "brannskille": r"\bbrannskille(?:t|r)?\b|\bbranncelle(?:r)?\b",
    "oppholdsrom": r"\boppholdsrom(?:met)?\b",
    "vaatrom": r"\bvåtrom(?:met)?\b",
    "kumulering": r"\bkumuler(?:ing|ende|t)\b|\bkumulative?\b",
    "moenehoyde": r"\bmønehøyde(?:n)?\b",
    "riving": r"\briving(?:en|stillatelse)?\b|\brive\b",
    "overvann": r"\bovervann(?:s(?:håndtering|tiltak))?\b",
    "avkjoersel": r"\bavkjørsel(?:en|er)?\b",
    "driftsbygg": r"\bdriftsbygg(?:ning)?\b",
    "solceller": r"\bsolcelle(?:r|anlegg|panel)?\b",
    "ildsted": r"\bildsted(?:et|er)?\b",
    "varmepumpe": r"\bvarmepumpe(?:n|r)?\b",
    "radon": r"\bradon(?:tiltak|sikring)?\b",
    "forurenset-grunn": r"\bforurenset(?:e)?\s+grunn\b",
    "takhoyde": r"\btakhøyde(?:n)?\b",
    "preakseptert-ytelse": r"\bpreakseptert(?:e)?\s+ytelse(?:r)?\b",
    "tilfluktsrom": r"\btilfluktsrom(?:met)?\b",
    "flomvei": r"\bflomvei(?:er)?\b",
    "klage": r"\bklage(?:n|r|frist|rett|behandling)?\b",
    "teknisk-installasjon": r"\bteknisk(?:e)?\s+installasjon(?:er)?\b",
    "energikrav": r"\benergikrav(?:et|ene)?\b|\benergirammer?\b",
    "kontroll": r"\buavhengig\s+kontroll\b|\bobligatorisk\s+kontroll\b",
    "fasadeendring": r"\bfasadeendring(?:er)?\b",
    "stormflo": r"\bstormflo\b",
    "fjernvarme": r"\bfjernvarme(?:tilknytning)?\b",
    "avfallsplan": r"\bavfallsplan(?:en)?\b",
    "SEFRAK": r"\bSEFRAK\b",
    "legalitetsprinsippet": r"\blegalitetsprinsippet?\b",
    "innsigelse": r"\binnsigelse(?:n|r)?\b",
}

# Regex patterns for themes — used both for concept absorption (v3.1) and
# fulltext-based enrichment of law_section nodes.
# Keys must match theme IDs used in hypergraph (tema:X).
THEME_REGEX = {
    # --- Themes absorbed from concepts (v3.1) ---
    "bruksendring": r"\bbruksendring(?:en|er)?\b",
    "soknadsplikt": r"\bsøknadsplikt(?:en|ig|ige)?\b",
    "dispensasjon": r"\bdispensasjon(?:en|er|søknad)?\b",
    "ferdigattest": r"\bferdigattest(?:en|er)?\b",
    "midlertidig-brukstillatelse": r"\bmidlertidig(?:e)?\s+brukstillatelse\b",
    "tilsyn": r"\btilsyn(?:et|splikt|srapport)?\b",
    "ansvarsrett": r"\bansvarsrett(?:en)?\b",
    "fradeling": r"\bfradeling(?:en|er|ssak)?\b",
    "strandsone": r"\bstrandsone(?:n|r)?\b|100-meters?beltet",
    "naturfare": r"\bnaturfare(?:r)?\b",
    "plankrav": r"\bplankrav(?:et)?\b",
    "rekkefolgekrav": r"\brekkefølgekrav(?:et)?\b",
    "eksisterende-byggverk": r"\beksisterende\s+(?:bygg(?:verk|ning)?|bebyggelse)\b",
    "overgangsbestemmelser": r"\bovergangsbestemmelse(?:r|n)?\b",
    "kommuneplan": r"\bkommuneplan(?:en|ens?)?\b",
    "reguleringsplan": r"\breguleringsplan(?:en|er)?\b",
    "rammetillatelse": r"\brammetillatelse(?:n|r)?\b",
    "igangsettingstillatelse": r"\bigangsettingstillatelse(?:n|r)?\b",
    "universell-utforming": r"\buniversell\s+utforming\b",
    "grad-av-utnytting": r"\bgrad\s+av\s+utnytting\b|\butnyttingsgrad(?:en)?\b",
    "hovedombygging": r"\bhovedomb(?:ygging|ygning)(?:en)?\b",
    "arealformaal": r"\barealformål(?:et|ene)?\b",
    "hensynssone": r"\bhensynssone(?:n|r)?\b",
    "tiltaksklasse": r"\btiltaksklasse(?:n|r)?\b",
    # --- 12 themes that previously lacked regex ---
    "saksbehandling": r"\bsaksbehandl(?:ing|en|er)\b",
    "infrastruktur-tilknytning": r"\btilknytning(?:splikt|en)?\b.*\b(?:vann|avløp|vei|energi)\b|\binfrastruktur\b",
    "ulovlighetsoppfoelging": r"\bulovlighetsoppfølg(?:ing|en)\b|\bulovlig(?:e)?\s+(?:tiltak|bygg|arbeid)\b",
    "avstand-hovedregel": r"\bavstand\b.*\b(?:4\s*meter|nabogrense)\b|\bavstandskrav(?:et)?\b",
    "unntak-soknadsplikt": r"\b(?:unnta(?:tt|k)\b.*\bsøknadsplikt|uten\s+(?:å\s+)?søk(?:e|nad))\b",
    "midlertidige-tiltak": r"\bmidlertidig(?:e)?\s+(?:tiltak|bygning|konstruksjon|installasjon)\b",
    "avstand-spesialtiltak": r"\bavstand\b.*\b(?:garasje|uthus|tilbygg|frittliggende)\b",
    "bortfall-av-tillatelse": r"\bbortfall\b.*\btillatelse\b|\btillatelse\b.*\bbortfall\b",
    "medvirkning": r"\bmedvirkning(?:en|sprosess)?\b",
    "statlig-planlegging": r"\bstatlig(?:e)?\s+(?:plan|arealplan|planretningslinje)\b",
    "konsekvensutredning": r"\bkonsekvensutredning(?:en|er)?\b",
    "midlertidig-forbud": r"\bmidlertidig(?:e)?\s+(?:forbud|dele-?\s*og\s*bygge-?forbud)\b",
    # --- Themes in REMOVED_THEMES (regex for fulltext detection only) ---
    "estetikk": r"\bestetik(?:k|ken)\b|visuelle?\s+kvalitet",
    "gebyr": r"\bgebyr(?:et|ene|fastsettelse)?\b",
    "nabovarsling": r"\bnabovars(?:el|ling)(?:en)?\b",
    "frittliggende-smaabygg": r"\bfrittliggende\b.*\b(?:småbygg|bygning|garasje)\b",
    "nabosamtykke-plassering": r"\bnabosamtykke\b|\bplassering\b.*\bnabogrense\b",
    "innsigelse": r"\binnsigelse(?:n|r)?\b",
    "innlosning": r"\binnløsning(?:en)?\b",
}

# Concept IDs absorbed into themes (v3.1). These should NOT appear as begrep:X.
# Derived from THEME_REGEX keys — any concept with a matching theme is absorbed.
ABSORBED_CONCEPTS = frozenset(f"begrep:{k}" for k in THEME_REGEX)

# Themes removed in v3.1 — these should NOT produce theme nodes.
# Documents tagged with these will keep their concept links.
REMOVED_THEMES = {
    "gebyr", "estetikk", "nabovarsling", "frittliggende-smaabygg",
    "nabosamtykke-plassering", "innsigelse", "innlosning",
}

# Concepts removed in v3.1 — too narrow or not operationally relevant.
REMOVED_CONCEPTS = frozenset({"begrep:villrein", "begrep:sakskostnader"})

# Canonical labels for all active themes (avoids .title() issues with Norwegian).
THEME_LABELS = {
    "saksbehandling": "Saksbehandling",
    "soknadsplikt": "Søknadsplikt",
    "plankrav": "Plankrav",
    "dispensasjon": "Dispensasjon",
    "infrastruktur-tilknytning": "Infrastruktur Tilknytning",
    "ansvarsrett": "Ansvarsrett",
    "ulovlighetsoppfoelging": "Ulovlighetsoppfølging",
    "avstand-hovedregel": "Avstand Hovedregel",
    "strandsone": "Strandsone",
    "bruksendring": "Bruksendring",
    "ferdigattest": "Ferdigattest",
    "unntak-soknadsplikt": "Unntak Søknadsplikt",
    "eksisterende-byggverk": "Eksisterende Byggverk",
    "tilsyn": "Tilsyn",
    "grad-av-utnytting": "Grad av Utnytting",
    "fradeling": "Fradeling",
    "midlertidige-tiltak": "Midlertidige Tiltak",
    "naturfare": "Naturfare",
    "avstand-spesialtiltak": "Avstand Spesialtiltak",
    "bortfall-av-tillatelse": "Bortfall av Tillatelse",
    "rekkefolgekrav": "Rekkefølgekrav",
    "reguleringsplan": "Reguleringsplan",
    "kommuneplan": "Kommuneplan",
    "medvirkning": "Medvirkning",
    "statlig-planlegging": "Statlig Planlegging",
    "konsekvensutredning": "Konsekvensutredning",
    "midlertidig-forbud": "Midlertidig Forbud",
    "rammetillatelse": "Rammetillatelse",
    "igangsettingstillatelse": "Igangsettingstillatelse",
    "midlertidig-brukstillatelse": "Midlertidig Brukstillatelse",
    "overgangsbestemmelser": "Overgangsbestemmelser",
    "universell-utforming": "Universell Utforming",
    "hovedombygging": "Hovedombygging",
    "arealformaal": "Arealformål",
    "hensynssone": "Hensynssone",
    "tiltaksklasse": "Tiltaksklasse",
    "estetikk": "Estetikk",
    "gebyr": "Gebyr",
    "nabovarsling": "Nabovarsling",
    "frittliggende-smaabygg": "Frittliggende Småbygg",
    "nabosamtykke-plassering": "Nabosamtykke Plassering",
    "innsigelse": "Innsigelse",
    "innlosning": "Innløsning",
}


# === Regex patterns for extracting legal references ===

# Match § X-Y with optional subsections
RE_PARAGRAPH = re.compile(
    r"§\s*(\d{1,2}-\d{1,2})"
    r"(?:\s+(første|andre|tredje|fjerde|femte)\s+ledd)?"
    r"(?:\s+bokstav\s+([a-z])\)?)?"
)

# Match SAK10 references — allow "(SAK10)" or similar between keyword and §
# "SAK" alone (without "10") is matched when followed by § X-Y (SAK10 format);
# old SAK used single-number §§ (e.g. § 5) so X-Y format is unambiguous.
# "forskrift om byggesak" with optional date/nr between name and § is also matched.
RE_SAK10 = re.compile(
    r"(?:SAK(?:\s*10)?|byggesaksforskriften|forskrift\s+om\s+byggesak(?:er)?)"
    r"(?:\s*\(SAK\s*10?\))?"
    r"(?:\s+\d{1,2}\.\s*(?:januar|februar|mars|april|mai|juni|juli|august|"
    r"september|oktober|november|desember)\s+\d{4}\s+nr\.\s*\d+)?"
    r"\s*§\s*(\d{1,2}-\d{1,2})",
    re.IGNORECASE,
)

# Match TEK references — allow "(TEK17)" etc. between keyword and §
RE_TEK = re.compile(
    r"(?:TEK\s*\d{2}|byggteknisk\s+forskrift)"
    r"(?:\s*\(TEK\s*\d{2}\))?"
    r"\s*§\s*(\d{1,2}-\d{1,2})",
    re.IGNORECASE,
)

# Patterns that indicate a § is NOT a pbl reference (SAK/TEK/other law context)
RE_NON_PBL_CONTEXT = re.compile(
    r"(?:SAK(?:\s*10)?|byggesaksforskriften|TEK\s*\d{2}|byggteknisk\s+forskrift|"
    r"forvaltningsloven|fvl\.|eierseksjonsloven|veglova|naturmangfoldloven|"
    r"jordskiftelova|friluftsloven|forurensningsloven|kulturminneloven|"
    r"havne-\s*og\s*farvannsloven|matrikkellova|grannelova|"
    r"forskrift\s+om\s+byggesak(?:er)?)"
    r"(?:\s*\(SAK\s*10?\))?"
    r"(?:\s+\d{1,2}\.\s*(?:januar|februar|mars|april|mai|juni|juli|august|"
    r"september|oktober|november|desember)\s+\d{4}\s+nr\.\s*\d+)?"
    r"\s*§",
    re.IGNORECASE,
)

# Match cross-references to other case IDs (e.g., "sak 16/5378")
RE_CASE_REF = re.compile(
    r"(?:sak|ref(?:eranse)?\.?)\s*(\d{2}/\d{3,5}(?:-\d{1,2})?)", re.IGNORECASE
)

# Match dates in Norwegian format
RE_DATE_LONG = re.compile(
    r"(\d{1,2})\.\s*(januar|februar|mars|april|mai|juni|juli|august|"
    r"september|oktober|november|desember)\s+(\d{4})",
    re.IGNORECASE,
)
RE_DATE_SHORT = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})")

# Match range references like "§§ 12-15 og 21-4" or "§§ 20-1 til 20-5"
RE_SECTION_RANGE = re.compile(
    r"§§\s*(\d{1,2}-\d{1,2})\s+(?:og|til|–|-)\s+(\d{1,2}-\d{1,2})"
)

# Match "jf. § X-Y" forward references
RE_JF_REF = re.compile(r"jf\.?\s*§+\s*(\d{1,2}-\d{1,2})")

MONTH_MAP = {
    "januar": "01", "februar": "02", "mars": "03", "april": "04",
    "mai": "05", "juni": "06", "juli": "07", "august": "08",
    "september": "09", "oktober": "10", "november": "11", "desember": "12",
}


SNIPPET_MAX = 3000
SNIPPET_HEAD = 1500
SNIPPET_TAIL = 1500
SNIPPET_SEP = " [...] "


def smart_snippet(clean_text: str, max_len: int = SNIPPET_MAX) -> str:
    """Build a snippet that captures both introduction and conclusion.

    Short texts (≤ max_len) are returned as-is.  For longer texts the
    snippet is composed of the first SNIPPET_HEAD characters and the last
    SNIPPET_TAIL characters, joined by a separator.  This ensures the
    legal conclusion (typically at the end) is included.
    """
    if len(clean_text) <= max_len:
        return clean_text

    head = clean_text[:SNIPPET_HEAD].rstrip()
    tail = clean_text[-(max_len - SNIPPET_HEAD - len(SNIPPET_SEP)):].lstrip()
    return head + SNIPPET_SEP + tail


def parse_date(text: str) -> str | None:
    """Try to extract the first date from text."""
    m = RE_DATE_LONG.search(text)
    if m:
        day, month_name, year = m.groups()
        month = MONTH_MAP.get(month_name.lower(), "01")
        return f"{year}-{month}-{int(day):02d}"
    m = RE_DATE_SHORT.search(text)
    if m:
        day, month, year = m.groups()
        return f"{year}-{int(month):02d}-{int(day):02d}"
    return None


def extract_paragraphs(text: str) -> list[dict]:
    """Extract all pbl § references from text, filtering out SAK/TEK/other law refs."""
    # First, find all positions where a non-pbl context precedes a §
    non_pbl_positions = set()
    for m in RE_NON_PBL_CONTEXT.finditer(text):
        # The § is at the end of this match; mark position of the §
        # Find § position within the match
        para_pos = text.find("§", m.start() + 1)
        if para_pos != -1 and para_pos < m.end() + 5:
            non_pbl_positions.add(para_pos)

    results = []
    seen = set()
    for m in RE_PARAGRAPH.finditer(text):
        # Skip if this § is in a non-pbl context
        if m.start() in non_pbl_positions:
            continue
        section = m.group(1)
        # Skip invalid section numbers (e.g. from old PBL-1985 references)
        if not is_valid_section("pbl", section):
            continue
        ledd = m.group(2)
        bokstav = m.group(3)
        node_id = f"lov:pbl§{section}"
        if node_id not in seen:
            seen.add(node_id)
            results.append({
                "id": node_id,
                "section": section,
                "ledd": ledd,
                "bokstav": bokstav,
            })
    return results


def extract_sak10(text: str) -> list[str]:
    """Extract SAK10 § references."""
    seen = set()
    for m in RE_SAK10.finditer(text):
        seen.add(f"lov:sak10§{m.group(1)}")
    return sorted(seen)


def extract_tek(text: str) -> list[str]:
    """Extract TEK § references (normalised to tek17)."""
    seen = set()
    for m in RE_TEK.finditer(text):
        seen.add(f"lov:tek17§{m.group(1)}")
    return sorted(seen)


def extract_concepts(text: str) -> list[str]:
    """Extract known legal concepts from text.

    Concepts absorbed into themes (v3.1) are excluded — they are
    detected via extract_themes_from_text() instead.
    """
    text_lower = text.lower()
    found = []
    for concept_id, pattern in KNOWN_CONCEPTS.items():
        if re.search(pattern, text_lower if pattern[0] != "\\" or pattern[1] != "b" else text,
                      re.IGNORECASE):
            full_id = f"begrep:{concept_id}"
            if full_id not in ABSORBED_CONCEPTS and full_id not in REMOVED_CONCEPTS:
                found.append(full_id)
    return sorted(found)


def extract_themes_from_text(text: str) -> list[str]:
    """Extract theme IDs from text using THEME_REGEX patterns.

    Returns theme IDs (without 'tema:' prefix) for themes detected in text.
    Used for absorbed concepts that are now themes.
    """
    found = []
    for theme_id, pattern in THEME_REGEX.items():
        if re.search(pattern, text, re.IGNORECASE):
            found.append(theme_id)
    return sorted(found)


def _theme_label(theme_id: str) -> str:
    """Get canonical label for a theme, falling back to title-cased ID."""
    return THEME_LABELS.get(theme_id, theme_id.replace("-", " ").title())


def _ensure_theme_node(theme_id: str, nodes: dict):
    """Ensure a theme node exists, creating it if needed. Skips removed themes."""
    if theme_id in REMOVED_THEMES:
        return
    tnid = f"tema:{theme_id}"
    if tnid not in nodes:
        nodes[tnid] = {
            "id": tnid,
            "type": "theme",
            "label": _theme_label(theme_id),
            "description": "",
            "paragraphs": [],
        }


def _filter_themes(theme_ids: list[str]) -> list[str]:
    """Filter out removed themes from a theme ID list."""
    return [t for t in theme_ids if t not in REMOVED_THEMES]


def extract_cross_refs(text: str, own_ref: str) -> list[str]:
    """Extract cross-references to other cases."""
    refs = set()
    for m in RE_CASE_REF.finditer(text):
        ref = m.group(1)
        if ref != own_ref:
            refs.add(ref)
    return sorted(refs)


def year_from_filename(filename: str) -> str | None:
    """Infer 4-digit year from filename.

    Handles:
      '24_797'       → '2024'  (2-digit prefix)
      'somb_2025_171' → '2025'  (sivilombudet format)
      'id2548448'     → None   (regjeringen.no ID)
    """
    parts = filename.split("_")
    prefix = parts[0]
    if prefix.isdigit():
        y = int(prefix)
        if y >= 90:
            return f"19{y}"
        else:
            return f"20{y:02d}"
    # Sivilombudet format: somb_YYYY_NNNN
    if prefix == "somb" and len(parts) >= 2 and parts[1].isdigit() and len(parts[1]) == 4:
        return parts[1]
    return None


def process_source(source_config: dict, nodes: dict, hyperedges: list,
                   all_files_def: dict):
    """Process a single law source directory and add to shared nodes/edges."""
    source_id = source_config["id"]
    source_dir = source_config["dir"]
    index_file = source_dir / "_index.yaml"

    if not index_file.exists():
        print(f"  WARN: {index_file} not found, skipping {source_id}", file=sys.stderr)
        return

    with open(index_file, "r", encoding="utf-8") as f:
        index = yaml.safe_load(f)

    themes_def = index.get("themes", {})
    files_def = index.get("files", {})

    # Register all file IDs so cross-references can resolve across sources
    all_files_def.update(files_def)

    # Theme nodes (skip removed themes)
    for theme_id, theme_info in themes_def.items():
        if theme_id in REMOVED_THEMES:
            continue
        nid = f"tema:{theme_id}"
        if nid not in nodes:
            nodes[nid] = {
                "id": nid,
                "type": "theme",
                "label": theme_info["title"],
                "description": theme_info.get("description", ""),
                "paragraphs": theme_info.get("paragraphs", []),
            }

    # Process each document
    doc_count = 0
    for file_id, file_info in files_def.items():
        file_id_str = str(file_id)
        md_path = source_dir / f"{file_id_str}.md"

        if not md_path.exists():
            print(f"  WARN: {md_path.name} not found in {source_id}, skipping",
                  file=sys.stderr)
            continue

        text = md_path.read_text(encoding="utf-8")
        reference = file_info.get("reference", file_id_str)
        # Support both "themes" (list) and "theme" (string, backward-compatible)
        theme_ids = file_info.get("themes", None)
        if theme_ids is None:
            single_theme = file_info.get("theme", "")
            theme_ids = [single_theme] if single_theme else []
        elif isinstance(theme_ids, str):
            theme_ids = [theme_ids] if theme_ids else []
        title = file_info.get("title", "")
        source_url = file_info.get("source", "")

        # Extract year from filename
        year = year_from_filename(file_id_str)

        # Extract date from document text
        header_text = text[:2000]
        doc_date = parse_date(header_text)

        # Extract all the things
        paragraphs = extract_paragraphs(text)
        sak10_refs = extract_sak10(text)
        tek_refs = extract_tek(text)
        concepts = extract_concepts(text)
        cross_refs = extract_cross_refs(text, str(reference))

        # Build a clean text snippet for full-text search
        clean_text = re.sub(r'[#*_\[\]()>`]', '', text)
        clean_text = re.sub(r'\s+', ' ', clean_text).strip()
        text_snippet = smart_snippet(clean_text)

        # Create document node with law_source tag
        doc_id = f"dok:{file_id_str}"
        content_path = str(md_path.relative_to(BASE_DIR))
        nodes[doc_id] = {
            "id": doc_id,
            "type": "document",
            "law_source": source_id,
            "label": title,
            "reference": str(reference),
            "source": source_url,
            "themes": theme_ids,
            "year": year,
            "date": doc_date,
            "text_snippet": text_snippet,
            "content_path": content_path,
        }

        # Create law section nodes (if not already present)
        section_ids = []
        for p in paragraphs:
            if p["id"] not in nodes:
                nodes[p["id"]] = {
                    "id": p["id"],
                    "type": "law_section",
                    "law": "pbl",
                    "section": p["section"],
                    "label": f"pbl. § {p['section']}",
                }
            section_ids.append(p["id"])

        for sak_id in sak10_refs:
            if sak_id not in nodes:
                section_num = sak_id.split("§")[1]
                nodes[sak_id] = {
                    "id": sak_id,
                    "type": "law_section",
                    "law": "sak10",
                    "section": section_num,
                    "label": f"SAK10 § {section_num}",
                }
            section_ids.append(sak_id)

        for tek_id in tek_refs:
            if tek_id not in nodes:
                section_num = tek_id.split("§")[1]
                nodes[tek_id] = {
                    "id": tek_id,
                    "type": "law_section",
                    "law": "tek17",
                    "section": section_num,
                    "label": f"TEK17 § {section_num}",
                }
            section_ids.append(tek_id)

        # Enrich with regex-detected themes from body text
        seen_themes = set(theme_ids)
        for tid in extract_themes_from_text(text):
            if tid not in seen_themes:
                seen_themes.add(tid)
                theme_ids.append(tid)

        # Filter out removed themes (v3.1)
        theme_ids = _filter_themes(theme_ids)

        # Create concept nodes
        for c in concepts:
            if c not in nodes:
                label = c.replace("begrep:", "").replace("-", " ").title()
                nodes[c] = {
                    "id": c,
                    "type": "concept",
                    "label": label,
                }

        # Ensure theme nodes exist
        for tid in theme_ids:
            _ensure_theme_node(tid, nodes)

        # Build hyperedge for this document — with typed relations
        theme_node_ids = [f"tema:{tid}" for tid in theme_ids if tid]
        sections_typed = []
        for sec_id in sorted(set(section_ids)):
            if sec_id.startswith("lov:sak10") or sec_id.startswith("lov:tek17"):
                relation = "utfyller"
            else:
                relation = "tolker"
            sections_typed.append({"id": sec_id, "relation": relation})

        hyperedge = {
            "id": f"he:{file_id_str}",
            "document": doc_id,
            "sections": sections_typed,
            "themes": theme_node_ids,
            "concepts": sorted(set(concepts)),
        }

        if cross_refs:
            # Store raw references as ref: — resolved in second pass
            hyperedge["cross_references"] = [f"ref:{cr}" for cr in cross_refs]

        hyperedges.append(hyperedge)
        doc_count += 1

    print(f"  {source_id}: {doc_count} documents processed")


# === Mapping from KDD topic keywords to existing theme IDs ===
# Updated for v3.1: removed themes are excluded, new themes added.
KDD_TOPIC_TO_THEME = {
    "dispensasjon": "dispensasjon",
    "strandsone": "strandsone",
    "100-metersbeltet": "strandsone",
    "byggeforbud": "strandsone",
    "vilkår": "dispensasjon",
    "midlertidig dispensasjon": "dispensasjon",
    "vindkraft": "dispensasjon",
    "VA-anlegg": "infrastruktur-tilknytning",
    "infrastruktur": "infrastruktur-tilknytning",
    "teknisk infrastruktur": "infrastruktur-tilknytning",
    "allerede utført tiltak": "ulovlighetsoppfoelging",
    "reguleringsplan": "reguleringsplan",
    "statlig reguleringsplan": "statlig-planlegging",
    "planbehandling": "plankrav",
    "arealforvaltning": "plankrav",
    "byggegrense": "strandsone",
    # Direct theme mappings (used by SAK10 and Sivilombudet sources)
    "ansvarsrett": "ansvarsrett",
    "avstand-hovedregel": "avstand-hovedregel",
    "avstand-spesialtiltak": "avstand-spesialtiltak",
    "bortfall-av-tillatelse": "bortfall-av-tillatelse",
    "bruksendring": "bruksendring",
    "eksisterende-byggverk": "eksisterende-byggverk",
    "ferdigattest": "ferdigattest",
    "fradeling": "fradeling",
    "grad-av-utnytting": "grad-av-utnytting",
    "infrastruktur-tilknytning": "infrastruktur-tilknytning",
    "midlertidige-tiltak": "midlertidige-tiltak",
    "naturfare": "naturfare",
    "plankrav": "plankrav",
    "rekkefolgekrav": "rekkefolgekrav",
    "saksbehandling": "saksbehandling",
    "soknadsplikt": "soknadsplikt",
    "tilsyn": "tilsyn",
    "ulovlighetsoppfoelging": "ulovlighetsoppfoelging",
    "unntak-soknadsplikt": "unntak-soknadsplikt",
    # New themes (v3.1)
    "rammetillatelse": "rammetillatelse",
    "igangsettingstillatelse": "igangsettingstillatelse",
    "midlertidig-brukstillatelse": "midlertidig-brukstillatelse",
    "overgangsbestemmelser": "overgangsbestemmelser",
    "universell-utforming": "universell-utforming",
    "hovedombygging": "hovedombygging",
    "arealformaal": "arealformaal",
    "hensynssone": "hensynssone",
    "tiltaksklasse": "tiltaksklasse",
    # KDD frontmatter topics (v3.2 — fra oppdaterte KDD-filer)
    "privatrettslig": "privatrettslig",
    "tiltaksbegrep": "tiltaksbegrep",
    "overtredelsesgebyr": "overtredelsesgebyr",
    "terrenginngrep": "terrenginngrep",
    "parkering": "parkering",
    "utbyggingsavtale": "utbyggingsavtale",
    "LNF-omraade": "LNF-omraade",
    "enkeltvedtak": "enkeltvedtak",
    "refusjon": "refusjon",
    "midlertidig-forbud": "midlertidig-forbud",
    "legalitetsprinsippet": "legalitetsprinsippet",
    "kommuneplan": "kommuneplan",
    "medvirkning": "medvirkning",
    "brannsikkerhet": "brannsikkerhet",
    "relevante-krav": "relevante-krav",
    "tvangsmulkt": "tvangsmulkt",
    "seksjonering": "seksjonering",
}

# === Cross-law reference mappings ===
# Structural connections between SAK10 and TEK17 that should be reflected
# in hyperedges when a document references one side of the connection.
# Format: SAK10 section → list of related TEK17 sections (and vice versa).
#
# These represent regulatory relationships where SAK10 procedural requirements
# directly relate to TEK17 technical requirements.  For example, SAK10 § 14-2
# mandates independent control for fire safety, which is governed by TEK17 kap 11.

CROSS_LAW_SAK10_TEK17 = {
    # SAK10 kap 14 (kontroll) → TEK17 kap 11 (brann) + kap 10, 13
    # SAK10 § 14-2 lists mandatory control areas: fire, structural, ventilation
    "sak10§14-2": ["tek17§11-1", "tek17§11-4", "tek17§11-6", "tek17§10-2", "tek17§13-1"],
    "sak10§14-3": ["tek17§11-1"],
    "sak10§14-6": ["tek17§11-1"],
    "sak10§14-7": ["tek17§11-1"],
    # SAK10 kap 9 (tiltaksklasser) → TEK17 kap 11 (brann risikoklasser)
    "sak10§9-3": ["tek17§11-2"],
    "sak10§9-4": ["tek17§11-2", "tek17§11-3"],
    # SAK10 § 2-1/2-2 (bruksendring/oppdeling) → TEK17 kap 12 (planløsning)
    "sak10§2-1": ["tek17§12-1", "tek17§12-2"],
    "sak10§2-2": ["tek17§12-1", "tek17§12-2"],
    # SAK10 § 5-5 (dokumentasjon) → TEK17 kap 2 (dokumentasjonskrav)
    "sak10§5-5": ["tek17§2-1"],
    # SAK10 § 5-4 (opplysninger i søknad) → TEK17 kap 2 (dokumentasjonskrav)
    "sak10§5-4": ["tek17§2-1", "tek17§2-2"],
    # SAK10 § 8-1 (ferdigattest) → TEK17 § 4-1 (FDV-dokumentasjon)
    "sak10§8-1": ["tek17§4-1"],
    "sak10§8-2": ["tek17§4-1", "tek17§4-2"],
    # SAK10 kap 3 (tiltaksklasser/søknad) → TEK17 kap 1-2 (virkeområde/dokumentasjon)
    "sak10§3-1": ["tek17§1-2"],
    "sak10§3-2": ["tek17§1-2", "tek17§2-1"],
    # SAK10 § 7 (ferdigattest utfyllende) → TEK17 kap 4 (kontroll)
    "sak10§7-1": ["tek17§4-1"],
    # SAK10 § 4-1 (unntak) → TEK17 kap 5-6 (grad av utnytting, måleregler)
    "sak10§4-1": ["tek17§5-2", "tek17§5-4", "tek17§6-1", "tek17§6-2", "tek17§6-3"],
    # SAK10 § 6-3 (plassering) → TEK17 kap 6 (beregnings- og måleregler)
    "sak10§6-3": ["tek17§6-1", "tek17§6-2", "tek17§6-3"],
    # SAK10 § 10-1 (kvalitetssikring) → TEK17 kap 2 (dokumentasjon)
    "sak10§10-1": ["tek17§2-1"],
    # SAK10 § 12-3 (ansvarlig prosjekterende) → TEK17 § 2-2
    "sak10§12-3": ["tek17§2-2"],
    # SAK10 § 12-4 (ansvarlig utførende) → TEK17 § 2-3, 2-4
    "sak10§12-4": ["tek17§2-3", "tek17§2-4"],
    # SAK10 § 19-3 (bevaringsverdige bygninger) → TEK17 § 1-2 (virkeområde)
    "sak10§19-3": ["tek17§1-2"],
}

# Reverse mapping: TEK17 → SAK10 (built automatically)
CROSS_LAW_TEK17_SAK10 = {}
for sak_sec, tek_secs in CROSS_LAW_SAK10_TEK17.items():
    for tek_sec in tek_secs:
        CROSS_LAW_TEK17_SAK10.setdefault(tek_sec, []).append(sak_sec)


RE_FRONTMATTER_END = re.compile(r"^---\s*$", re.MULTILINE)


def _parse_frontmatter(md_path: Path) -> dict | None:
    """Parse YAML frontmatter from a markdown file (between --- delimiters).

    The closing --- must appear at the start of a line to avoid false matches
    with --- inside URLs or other content.
    """
    text = md_path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return None
    m = RE_FRONTMATTER_END.search(text, 4)
    if m is None:
        return None
    try:
        return yaml.safe_load(text[3:m.start()])
    except yaml.YAMLError:
        return None


# Mapping from old PBL-1985 single-number sections to PBL-2008 chapter-section format.
# Used as fallback when a pbl-N reference fails validation against PBL-2008 structure.
PBL_1985_TO_2008: dict[str, str] = {
    "7": "19-2",    # Dispensasjon
    "14": "11-1",   # Kommuneplan
    "15": "6-2",    # Rikspolitiske retningslinjer → statlige planretningslinjer
    "20": "12-1",   # Reguleringsplan
    "25": "12-5",   # Arealformål
    "26": "12-1",   # Bebyggelsesplan
    "27-1": "27-4", # Tilknytning vei
    "27-2": "27-1", # Tilknytning vann/avløp
    "30": "12-4",   # Virkning av reguleringsplan
    "31": "31-2",   # Krav til eksisterende bygg
    "33": "13-1",   # Midlertidig forbud mot deling og byggearbeid
    "63": "26-1",   # Deling av eiendom
    "65": "28-1",   # Byggetomt/tomteinndeling
    "66": "27-4",   # Vei og avløp (tilknytningsplikt vei)
    "67": "18-1",   # Opparbeidelsesplikt
    "69": "28-7",   # Uteareal, lekeplass, garasjeanlegg
    "70": "29-4",   # Avstandskrav/plassering
    "74": "29-2",   # Estetikk/utforming
    "84": "20-5",   # Mindre tiltak
    "87": "31-2",   # Eksisterende bygg
    "88": "31-3",   # Vedlikehold
    "93": "20-1",   # Søknadsplikt
    "94": "21-4",   # Søknadsbehandling
    "95": "21-10",  # Ferdigattest
    "96": "20-1",   # Bruksendringstillatelse
    "109": "33-1",  # Gebyr
}


def _kdd_law_section_to_node_id(section_ref: str) -> str | None:
    """Convert KDD law_section format (e.g. 'pbl-19-2') to node ID ('lov:pbl§19-2').

    Supports pbl, sak10, and tek17 prefixes.
    Validates against structure YAML to filter out invalid references
    (old PBL-1985 numbers, hallucinated sections, etc.).

    For pbl references that fail validation, tries PBL_1985_TO_2008 mapping
    as a fallback to handle sivilombudet uttalelser using old paragraph numbers.
    """
    for prefix in ("pbl-", "sak10-", "tek17-"):
        if section_ref.startswith(prefix):
            law = prefix.rstrip("-")
            section = section_ref[len(prefix):]
            if is_valid_section(law, section):
                return f"lov:{law}§{section}"
            # Fallback: try PBL-1985 single-number mapping for pbl references
            if law == "pbl":
                new_section = PBL_1985_TO_2008.get(section)
                if new_section and is_valid_section(law, new_section):
                    return f"lov:{law}§{new_section}"
            return None
    return None


def process_kdd_source(kdd_dir: Path, nodes: dict, hyperedges: list,
                       all_files_def: dict | None = None):
    """Process KDD tolkningsuttalelser that use YAML frontmatter (no _index.yaml).

    Walks kdd_dir recursively for .md files, reads frontmatter, and creates
    document nodes + hyperedges following the same conventions as process_source.

    Handles deduplication: the same document may appear in multiple theme
    directories. Each unique document (by id) gets ONE node and ONE hyperedge,
    with topics and law_sections merged from all occurrences.

    If all_files_def is provided, registers documents for cross-reference
    resolution (mapping case_reference → doc ID).
    """
    if not kdd_dir.exists():
        print(f"  WARN: {kdd_dir} not found, skipping KDD source", file=sys.stderr)
        return

    md_files = sorted(kdd_dir.rglob("*.md"))

    # First pass: collect frontmatter and body, deduplicate by id.
    # Merge topics from files appearing in multiple theme directories.
    docs_data: dict[str, dict] = {}  # id → {fm, body, extra_topics}

    for md_path in md_files:
        fm = _parse_frontmatter(md_path)
        if fm is None or fm.get("type") != "tolkningsuttalelse":
            continue

        file_id = fm["id"]

        # Skip README/index files that are not actual tolkningsuttalelser
        if "readme" in file_id.lower():
            continue

        if file_id not in docs_data:
            text = md_path.read_text(encoding="utf-8")
            end = text.find("---", 3)
            body = text[end + 3:] if end != -1 else text
            docs_data[file_id] = {
                "fm": fm,
                "body": body,
                "md_path": md_path,
                "all_topics": set(fm.get("topics", []) or []),
                "all_law_sections": set(fm.get("law_sections", []) or []),
                "all_related": set(fm.get("related", []) or []),
            }
        else:
            # Merge topics, law_sections, and related from this duplicate occurrence
            for t in (fm.get("topics", []) or []):
                docs_data[file_id]["all_topics"].add(t)
            for ls in (fm.get("law_sections", []) or []):
                docs_data[file_id]["all_law_sections"].add(ls)
            for r in (fm.get("related", []) or []):
                docs_data[file_id]["all_related"].add(r)

    # Second pass: create nodes and hyperedges from deduplicated data
    doc_count = 0
    source_label = kdd_dir.name  # "kdd", "sak10", or "sivilombudet"

    for file_id, data in docs_data.items():
        fm = data["fm"]
        body = data["body"]

        doc_id = f"dok:data:{file_id}"
        title = fm.get("title", "")
        source_url = fm.get("source_url", "")
        date_str = str(fm.get("date", ""))
        year = date_str[:4] if date_str else None
        case_reference = fm.get("case_reference", "")

        # Build text snippet
        clean_text = re.sub(r'[#*_\[\]()>`]', '', body)
        clean_text = re.sub(r'\s+', ' ', clean_text).strip()
        text_snippet = smart_snippet(clean_text)

        # Map law_sections from frontmatter to node IDs (merged across all copies)
        section_ids = []
        for sec_ref in sorted(data["all_law_sections"]):
            node_id = _kdd_law_section_to_node_id(sec_ref)
            if node_id is None:
                continue
            section_ids.append(node_id)

        # Also include curated `related` section refs (format: pbl-29-4 → lov:pbl§29-4)
        for rel_ref in sorted(data.get("all_related", set())):
            node_id = _kdd_law_section_to_node_id(rel_ref)
            if node_id is not None and node_id not in section_ids:
                section_ids.append(node_id)

        # Supplement with regex-based extraction from body text.
        # Frontmatter law_sections typically only lists primary sections;
        # regex catches secondary references (SAK10, TEK17 mentions in text).
        for p in extract_paragraphs(body):
            if p["id"] not in section_ids:
                section_ids.append(p["id"])
        for sak_id in extract_sak10(body):
            if sak_id not in section_ids:
                section_ids.append(sak_id)
        for tek_id in extract_tek(body):
            if tek_id not in section_ids:
                section_ids.append(tek_id)

        # Ensure all section nodes exist
        for node_id in section_ids:
            if node_id not in nodes:
                law, section = node_id.split("§")
                law = law.replace("lov:", "")
                nodes[node_id] = {
                    "id": node_id,
                    "type": "law_section",
                    "law": law,
                    "section": section,
                    "label": _section_label(law, section),
                }

        # Map topics to existing themes (using merged topics from all occurrences)
        theme_ids = []
        seen_themes = set()
        for topic in sorted(data["all_topics"]):
            theme = KDD_TOPIC_TO_THEME.get(topic)
            if theme and theme not in seen_themes:
                seen_themes.add(theme)
                theme_ids.append(theme)

        # Enrich with regex-detected themes from body text
        for tid in extract_themes_from_text(body):
            if tid not in seen_themes:
                seen_themes.add(tid)
                theme_ids.append(tid)

        # Filter out removed themes (v3.1)
        theme_ids = _filter_themes(theme_ids)

        # Ensure theme nodes exist
        for tid in theme_ids:
            _ensure_theme_node(tid, nodes)

        # Extract concepts from body text (regex-based)
        concepts = extract_concepts(body)
        # Merge with frontmatter concepts (from LLM enrichment),
        # filtering out absorbed concepts (now themes)
        for c in (fm.get("concepts", []) or []):
            concept_id = f"begrep:{c}"
            if (concept_id not in concepts
                    and concept_id not in ABSORBED_CONCEPTS
                    and concept_id not in REMOVED_CONCEPTS):
                concepts.append(concept_id)
        for c in concepts:
            if c not in nodes:
                label = c.replace("begrep:", "").replace("-", " ").title()
                nodes[c] = {"id": c, "type": "concept", "label": label}

        # Determine law source from frontmatter (kdd, sivilombudet, etc.)
        law_source = (fm.get("source_name") or "kdd").lower()

        # Extract cross-references from body text
        cross_refs = extract_cross_refs(body, str(case_reference))

        # Register in all_files_def for cross-reference resolution.
        # The key uses "data:" prefix so resolve_cross_references() produces
        # the correct "dok:data:..." node ID.
        if all_files_def is not None and case_reference:
            all_files_def[f"data:{file_id}"] = {
                "reference": case_reference,
                "title": title,
            }

        # Create document node
        content_path = str(data["md_path"].relative_to(BASE_DIR))
        nodes[doc_id] = {
            "id": doc_id,
            "type": "document",
            "law_source": law_source,
            "label": title,
            "reference": case_reference,
            "source": source_url,
            "themes": theme_ids,
            "year": year,
            "date": date_str,
            "text_snippet": text_snippet,
            "content_path": content_path,
        }

        # Build hyperedge
        sections_typed = []
        for sec_id in sorted(set(section_ids)):
            relation = "utfyller" if ("sak10" in sec_id or "tek17" in sec_id) else "tolker"
            sections_typed.append({"id": sec_id, "relation": relation})

        theme_node_ids = [f"tema:{tid}" for tid in theme_ids]

        hyperedge = {
            "id": f"he:{law_source}:{file_id}",
            "document": doc_id,
            "sections": sections_typed,
            "themes": theme_node_ids,
            "concepts": sorted(set(concepts)),
        }

        if cross_refs:
            hyperedge["cross_references"] = [f"ref:{cr}" for cr in cross_refs]

        hyperedges.append(hyperedge)
        doc_count += 1

    print(f"  {source_label}: {doc_count} unique documents processed")


def _extract_document_section_refs(text: str) -> list[str]:
    """Extract §-references from document body text (rettspraksis, forarbeider).

    Assumes bare § X-Y references are PBL (plan- og bygningsloven),
    while SAK10/TEK17 references require explicit context keywords.
    Returns valid node IDs like 'lov:pbl§19-2'.
    """
    refs = set()

    # Collect positions of non-PBL § references to exclude them
    non_pbl_positions = set()
    for m in RE_NON_PBL_CONTEXT.finditer(text):
        para_pos = text.find("§", m.start() + 1)
        if para_pos != -1 and para_pos < m.end() + 5:
            non_pbl_positions.add(para_pos)

    # Bare § X-Y → PBL
    for m in RE_PARAGRAPH.finditer(text):
        if m.start() in non_pbl_positions:
            continue
        sec = m.group(1)
        if is_valid_section("pbl", sec):
            refs.add(f"lov:pbl§{sec}")

    # Explicit SAK10 references
    for m in RE_SAK10.finditer(text):
        sec = m.group(1)
        if is_valid_section("sak10", sec):
            refs.add(f"lov:sak10§{sec}")

    # Explicit TEK17 references
    for m in RE_TEK.finditer(text):
        sec = m.group(1)
        if is_valid_section("tek17", sec):
            refs.add(f"lov:tek17§{sec}")

    # Range references "§§ X-Y og Z-W"
    for m in RE_SECTION_RANGE.finditer(text):
        for g in (m.group(1), m.group(2)):
            if is_valid_section("pbl", g):
                refs.add(f"lov:pbl§{g}")

    # "jf. § X-Y" forward references
    for m in RE_JF_REF.finditer(text):
        sec = m.group(1)
        preceding = text[max(0, m.start() - 60):m.start()]
        if RE_NON_PBL_CONTEXT.search(preceding):
            continue
        if is_valid_section("pbl", sec):
            refs.add(f"lov:pbl§{sec}")

    return sorted(refs)


def _resolve_related_to_section_ids(related: list[str]) -> list[str]:
    """Convert related IDs from frontmatter to existing section node IDs.

    Handles formats like:
      'pbl-kap19'  → 'kap:pbl-19' (chapter node)
      'pbl-19-2'   → 'lov:pbl§19-2' (section node)
      'pbl-1-8'    → 'lov:pbl§1-8'
      'nml-8'      → 'lov:nml§8'  (single-number section)
      'sak10-kap2' → 'kap:sak10-2'
    """
    result = []
    for ref in related:
        # Chapter references: xxx-kapNN
        if "-kap" in ref:
            parts = ref.split("-kap", 1)
            law = parts[0]
            chap = parts[1]
            result.append(f"kap:{law}-{chap}")
            continue

        # Section references: law-section (e.g. pbl-19-2, nml-8, sak10-4-1)
        node_id = _kdd_law_section_to_node_id(ref)
        if node_id:
            result.append(node_id)
            continue

        # NML or other unknown prefix — try as-is
        for prefix in ("nml-",):
            if ref.startswith(prefix):
                section = ref[len(prefix):]
                result.append(f"lov:{prefix.rstrip('-')}§{section}")
                break

    return result


def process_data_tree(scan_dirs: list[Path], nodes: dict, hyperedges: list):
    """Process structured data files (lovtekster, forskrifter, forarbeider, rundskriv, rettspraksis).

    Walks each directory recursively for .md files with YAML frontmatter,
    creates typed nodes and hyperedges linking them to law sections.
    """
    total = 0
    by_type: dict[str, int] = {}
    text_ref_stats: dict[str, int] = {}  # Track §-refs added from text parsing

    for scan_dir in scan_dirs:
        if not scan_dir.exists():
            continue

        for md_path in sorted(scan_dir.rglob("*.md")):
            fm = _parse_frontmatter(md_path)
            if fm is None:
                continue

            fm_type = fm.get("type", "")
            node_type = FRONTMATTER_TYPE_TO_NODE_TYPE.get(fm_type)
            if node_type is None:
                continue

            file_id = fm["id"]
            doc_id = f"data:{file_id}"
            title = fm.get("title", "")
            short_title = fm.get("short_title", "")
            summary = fm.get("summary", "")
            source_url = fm.get("source_url", "")
            date_str = str(fm.get("date", ""))

            # Read body for text_snippet
            text = md_path.read_text(encoding="utf-8")
            fm_end = RE_FRONTMATTER_END.search(text, 4)
            body = text[fm_end.end():] if fm_end else text
            clean_text = re.sub(r'[#*_\[\]()>`]', '', body)
            clean_text = re.sub(r'\s+', ' ', clean_text).strip()
            text_snippet = smart_snippet(clean_text)

            # Resolve law_sections + related references to section/chapter IDs
            law_section_refs = fm.get("law_sections", []) or []
            related_refs = fm.get("related", []) or []
            all_refs = list(law_section_refs) + [r for r in related_refs if r not in law_section_refs]
            section_ids = _resolve_related_to_section_ids(all_refs)

            # Parse §-references from body text for rettspraksis, forarbeider and veiledning
            if fm_type in ("rettspraksis", "forarbeid", "veiledning"):
                text_refs = _extract_document_section_refs(body)
                existing = set(section_ids)
                added_from_text = 0
                for ref in text_refs:
                    if ref not in existing:
                        section_ids.append(ref)
                        existing.add(ref)
                        added_from_text += 1
                if added_from_text > 0:
                    text_ref_stats[file_id] = added_from_text

            # Determine the relation type based on document type
            if fm_type == "lov":
                relation = "hjemmel"
            elif fm_type == "forskrift":
                relation = "utfyller"
            elif fm_type == "forarbeid":
                relation = "forarbeid-til"
            elif fm_type == "rundskriv":
                relation = "veileder"
            elif fm_type == "veiledning":
                relation = "veileder"
            elif fm_type == "rettspraksis":
                relation = "anvender"
            else:
                relation = "relatert"

            # Create the node
            content_path = str(md_path.relative_to(BASE_DIR))
            nodes[doc_id] = {
                "id": doc_id,
                "type": node_type,
                "label": title,
                "short_title": short_title,
                "summary": summary,
                "source": source_url,
                "date": date_str,
                "status": fm.get("status", ""),
                "text_snippet": text_snippet,
                "content_path": content_path,
            }

            # Add type-specific fields
            if fm_type == "lov":
                nodes[doc_id]["law"] = file_id.split("-")[0]  # e.g. "pbl"
                nodes[doc_id]["chapter"] = fm.get("chapter", "")
            elif fm_type == "forskrift":
                nodes[doc_id]["chapter"] = fm.get("chapter", "")
            elif fm_type == "forarbeid":
                nodes[doc_id]["document_type"] = fm.get("document_type", "")
                nodes[doc_id]["parliament_session"] = fm.get("parliament_session", "")
            elif fm_type == "rettspraksis":
                nodes[doc_id]["court"] = fm.get("court", "")
                nodes[doc_id]["reference"] = fm.get("reference", "")
                nodes[doc_id]["result"] = fm.get("result", "")
                nodes[doc_id]["dissent"] = fm.get("dissent", False)

            # Build hyperedge linking this document to law sections/chapters
            sections_typed = []
            for sec_id in sorted(set(section_ids)):
                sections_typed.append({"id": sec_id, "relation": relation})

            # Extract concepts from body
            concepts = extract_concepts(body)
            for c in concepts:
                if c not in nodes:
                    label = c.replace("begrep:", "").replace("-", " ").title()
                    nodes[c] = {"id": c, "type": "concept", "label": label}

            # Build theme node IDs from topics
            theme_ids_raw = []
            if fm_type in ("rettspraksis", "rundskriv", "forarbeid", "veiledning"):
                seen_themes = set()
                for topic in (fm.get("topics", []) or []):
                    if fm_type in ("rundskriv", "forarbeid", "veiledning"):
                        tid = KDD_TOPIC_TO_THEME.get(topic)
                        if tid is None:
                            continue
                    else:
                        tid = topic
                    if tid in seen_themes:
                        continue
                    seen_themes.add(tid)
                    theme_ids_raw.append(tid)

                # Enrich with regex-detected themes from body text
                for tid in extract_themes_from_text(body):
                    if tid not in seen_themes:
                        seen_themes.add(tid)
                        theme_ids_raw.append(tid)

            # Filter out removed themes and ensure nodes exist
            theme_ids_raw = _filter_themes(theme_ids_raw)
            theme_node_ids = []
            for tid in theme_ids_raw:
                _ensure_theme_node(tid, nodes)
                theme_node_ids.append(f"tema:{tid}")

            hyperedge = {
                "id": f"he:data:{file_id}",
                "document": doc_id,
                "sections": sections_typed,
                "themes": theme_node_ids,
                "concepts": sorted(set(concepts)),
            }
            hyperedges.append(hyperedge)

            by_type[node_type] = by_type.get(node_type, 0) + 1
            total += 1

    for nt, count in sorted(by_type.items()):
        print(f"  data/{nt}: {count} documents processed")
    print(f"  data total: {total} documents processed")
    if text_ref_stats:
        total_refs = sum(text_ref_stats.values())
        print(f"  Text §-parsing: {total_refs} new section refs from "
              f"{len(text_ref_stats)} documents")


def _section_ref_to_node_id(ref: str) -> str:
    """Convert rettspraksis section ref (e.g. 'pbl§1-8') to node ID ('lov:pbl§1-8').

    Handles pbl, sak10, and tek17 prefixes.
    """
    for prefix in ("pbl§", "sak10§", "tek17§"):
        if ref.startswith(prefix):
            return f"lov:{ref}"
    return f"lov:{ref}"


def process_rettspraksis(rettspraksis_file: Path, nodes: dict, hyperedges: list):
    """Process court rulings from rettspraksis.yaml and add to shared nodes/edges.

    Creates court_ruling nodes for each Høyesterett and lagmannsrett ruling,
    and hyperedges linking them to law sections, themes, and concepts.
    """
    if not rettspraksis_file.exists():
        print(f"  WARN: {rettspraksis_file} not found, skipping rettspraksis",
              file=sys.stderr)
        return

    with open(rettspraksis_file, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    hr_count = 0
    lg_count = 0

    for court_key, source_label in [("hoeyesterett", "hr"), ("lagmannsrett", "lg")]:
        rulings = data.get(court_key, [])
        if not rulings:
            continue

        for ruling in rulings:
            dom_id = ruling["id"]  # e.g. "dom:hr-2024-2211-a"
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

            year = date_str[:4] if date_str else None

            # Create court_ruling node
            nodes[dom_id] = {
                "id": dom_id,
                "type": "court_ruling",
                "court": court,
                "law_source": source_label,
                "label": title,
                "reference": reference,
                "source": url,
                "date": date_str,
                "year": year,
                "result": result,
                "dissent": dissent,
                "ratio": ratio,
                "themes": theme_ids,
            }

            # Map section refs to node IDs and ensure section nodes exist
            section_ids = []
            for sec_ref in section_refs:
                node_id = _section_ref_to_node_id(sec_ref)
                section_ids.append(node_id)
                if node_id not in nodes:
                    law, section = node_id.replace("lov:", "").split("§")
                    nodes[node_id] = {
                        "id": node_id,
                        "type": "law_section",
                        "law": law,
                        "section": section,
                        "label": _section_label(law, section),
                    }

            # Filter removed themes and ensure theme nodes exist
            theme_ids = _filter_themes(theme_ids)

            # Enrich with regex-detected themes from ratio text
            if ratio:
                seen = set(theme_ids)
                for tid in extract_themes_from_text(ratio):
                    if tid not in seen:
                        seen.add(tid)
                        theme_ids.append(tid)
                theme_ids = _filter_themes(theme_ids)

            for tid in theme_ids:
                _ensure_theme_node(tid, nodes)

            # Extract concepts from the ratio text
            concepts = extract_concepts(ratio) if ratio else []
            for c in concepts:
                if c not in nodes:
                    label = c.replace("begrep:", "").replace("-", " ").title()
                    nodes[c] = {"id": c, "type": "concept", "label": label}

            # Build hyperedge
            sections_typed = []
            for sec_id in sorted(set(section_ids)):
                sections_typed.append({"id": sec_id, "relation": "anvender"})

            theme_node_ids = [f"tema:{tid}" for tid in theme_ids if tid]

            hyperedge = {
                "id": f"he:{dom_id.replace('dom:', '')}",
                "document": dom_id,
                "sections": sections_typed,
                "themes": theme_node_ids,
                "concepts": sorted(set(concepts)),
            }
            hyperedges.append(hyperedge)

            if source_label == "hr":
                hr_count += 1
            else:
                lg_count += 1

    print(f"  rettspraksis: {hr_count} HR-dommer, {lg_count} LG-dommer processed")


def _normalize_ref(ref: str) -> str:
    """Normalize a reference string for matching.

    - Converts underscores to slashes (16_5378 → 16/5378)
    - Strips leading zeros from each part (016/05378 → 16/5378)
    """
    normalized = ref.replace("_", "/")
    if "/" in normalized:
        parts = normalized.split("/", 1)
        parts[0] = parts[0].lstrip("0") or "0"
        parts[1] = parts[1].lstrip("0") or "0"
        normalized = "/".join(parts)
    return normalized


def build_ref_lookup(all_files_def: dict) -> dict[str, str]:
    """Build a lookup table from reference strings to file IDs.

    Maps both the full reference (e.g. "16/5378-2") and the base reference
    without suffix (e.g. "16/5378") to the file ID.  This allows cross-
    references like "sak 16/5378" to resolve even when the file's own
    reference includes a suffix.

    Also adds:
    - Normalized forms (underscores→slashes, stripped leading zeros)
    - File ID as slash-form reference for files without explicit reference
    - Short-year variants (2016/5378 → 16/5378)
    """
    lookup: dict[str, str] = {}
    for file_id, file_info in all_files_def.items():
        file_id_str = str(file_id)
        ref = str(file_info.get("reference", ""))

        # For files without a reference, derive one from the file ID
        if not ref:
            ref = file_id_str.replace("_", "/")

        # Map full reference  →  file ID
        lookup[ref] = file_id_str
        # Map base reference (without -N suffix)  →  file ID
        base = re.sub(r"-\d+$", "", ref)
        if base != ref:
            # Only set base mapping if not already claimed by a full ref
            lookup.setdefault(base, file_id_str)

        # Normalized form (underscores→slashes, strip leading zeros)
        normalized = _normalize_ref(ref)
        lookup.setdefault(normalized, file_id_str)
        norm_base = re.sub(r"-\d+$", "", normalized)
        if norm_base != normalized:
            lookup.setdefault(norm_base, file_id_str)

        # Full-year → short-year variant (2016/5378 → 16/5378)
        if "/" in ref:
            year_part = ref.split("/")[0]
            if len(year_part) == 4 and year_part.isdigit():
                short = ref[2:]  # "2016/5378" → "16/5378"
                lookup.setdefault(short, file_id_str)
                short_base = re.sub(r"-\d+$", "", short)
                if short_base != short:
                    lookup.setdefault(short_base, file_id_str)

        # Short-year → full-year variant (16/5378 → 2016/5378)
        if "/" in ref:
            year_part = ref.split("/")[0]
            if len(year_part) == 2 and year_part.isdigit():
                y = int(year_part)
                prefix = "19" if y >= 90 else "20"
                full_year = f"{prefix}{ref}"
                lookup.setdefault(full_year, file_id_str)
                full_base = re.sub(r"-\d+$", "", full_year)
                if full_base != full_year:
                    lookup.setdefault(full_base, file_id_str)

        # Also register file_id's slash-form if different from ref
        slash_form = file_id_str.replace("_", "/")
        if slash_form != ref:
            lookup.setdefault(slash_form, file_id_str)
            slash_base = re.sub(r"-\d+$", "", slash_form)
            if slash_base != slash_form:
                lookup.setdefault(slash_base, file_id_str)

    return lookup


def _lookup_ref(raw_ref: str, ref_lookup: dict[str, str]) -> str | None:
    """Try multiple normalization strategies to resolve a reference."""
    # 1. Exact match
    file_id = ref_lookup.get(raw_ref)
    if file_id is not None:
        return file_id

    # 2. Base without suffix (-N)
    base = re.sub(r"-\d+$", "", raw_ref)
    if base != raw_ref:
        file_id = ref_lookup.get(base)
        if file_id is not None:
            return file_id

    # 3. Normalized form (underscores→slashes, strip leading zeros)
    normalized = _normalize_ref(raw_ref)
    if normalized != raw_ref:
        file_id = ref_lookup.get(normalized)
        if file_id is not None:
            return file_id
        norm_base = re.sub(r"-\d+$", "", normalized)
        if norm_base != normalized:
            file_id = ref_lookup.get(norm_base)
            if file_id is not None:
                return file_id

    # 4. Year normalization: full year → short year (2016/5378 → 16/5378)
    if "/" in raw_ref:
        year_part = raw_ref.split("/")[0]
        if len(year_part) == 4 and year_part.isdigit():
            short = raw_ref[2:]
            file_id = ref_lookup.get(short)
            if file_id is not None:
                return file_id
            short_base = re.sub(r"-\d+$", "", short)
            if short_base != short:
                file_id = ref_lookup.get(short_base)
                if file_id is not None:
                    return file_id

    return None


def resolve_cross_references(hyperedges: list, ref_lookup: dict[str, str],
                             nodes: dict):
    """Second pass: resolve ref:XX/YYYY entries to dok: nodes where possible.

    Unresolvable references (cases not in the repository) are dropped from
    cross_references and logged for future enrichment.
    """
    resolved_count = 0
    dropped_count = 0
    dropped_refs: list[dict] = []
    for edge in hyperedges:
        if "cross_references" not in edge:
            continue
        new_refs = []
        for cr in edge["cross_references"]:
            if not cr.startswith("ref:"):
                new_refs.append(cr)
                continue
            raw_ref = cr[4:]  # strip "ref:" prefix
            file_id = _lookup_ref(raw_ref, ref_lookup)
            if file_id is not None:
                new_refs.append(f"dok:{file_id}")
                resolved_count += 1
            else:
                # Reference to external case not in repository — drop it
                dropped_count += 1
                dropped_refs.append({
                    "from_document": edge["document"],
                    "raw_reference": raw_ref,
                })
        edge["cross_references"] = new_refs
        # Remove empty cross_references lists
        if not edge["cross_references"]:
            del edge["cross_references"]
    return resolved_count, dropped_count, dropped_refs


def enrich_cross_law_refs(hyperedges: list, nodes: dict) -> int:
    """Enrich hyperedges with structural cross-law references.

    For each hyperedge, if it references a SAK10 section that has known
    TEK17 counterparts (or vice versa), add the counterpart sections
    with relation type 'utfyller'.

    Returns the number of new cross-law connections added.
    """
    added = 0
    for edge in hyperedges:
        existing_ids = {s["id"] for s in edge.get("sections", [])}
        new_sections = []

        for sec in list(edge.get("sections", [])):
            sec_id = sec["id"]
            # Strip "lov:" prefix for lookup
            bare_id = sec_id.replace("lov:", "")

            # SAK10 → TEK17
            for tek_sec in CROSS_LAW_SAK10_TEK17.get(bare_id, []):
                tek_node_id = f"lov:{tek_sec}"
                if tek_node_id not in existing_ids:
                    # Only add if the TEK17 section is valid
                    law, section = tek_sec.split("§")
                    if is_valid_section(law, section):
                        new_sections.append({"id": tek_node_id, "relation": "utfyller"})
                        existing_ids.add(tek_node_id)
                        # Ensure the node exists
                        if tek_node_id not in nodes:
                            nodes[tek_node_id] = {
                                "id": tek_node_id,
                                "type": "law_section",
                                "law": law,
                                "section": section,
                                "label": _section_label(law, section),
                            }

            # TEK17 → SAK10
            for sak_sec in CROSS_LAW_TEK17_SAK10.get(bare_id, []):
                sak_node_id = f"lov:{sak_sec}"
                if sak_node_id not in existing_ids:
                    law, section = sak_sec.split("§")
                    if is_valid_section(law, section):
                        new_sections.append({"id": sak_node_id, "relation": "utfyller"})
                        existing_ids.add(sak_node_id)
                        if sak_node_id not in nodes:
                            nodes[sak_node_id] = {
                                "id": sak_node_id,
                                "type": "law_section",
                                "law": law,
                                "section": section,
                                "label": _section_label(law, section),
                            }

        if new_sections:
            edge["sections"].extend(new_sections)
            # Re-sort sections for deterministic output
            edge["sections"] = sorted(edge["sections"], key=lambda s: s["id"])
            added += len(new_sections)

    return added


def build_paragraph_index(hyperedges: list) -> dict[str, list[str]]:
    """Build an inverted index: law section → list of document IDs.

    Enables queries like "give me all documents about § 29-4" without
    traversing every hyperedge.
    """
    index: dict[str, list[str]] = {}
    for edge in hyperedges:
        doc_id = edge["document"]
        for sec in edge.get("sections", []):
            section_id = sec["id"] if isinstance(sec, dict) else sec
            index.setdefault(section_id, []).append(doc_id)

    # Sort each list for deterministic output
    for section_id in index:
        index[section_id] = sorted(set(index[section_id]))

    # Return sorted by section ID
    return dict(sorted(index.items()))


def load_law_structure(law_id: str) -> dict | None:
    """Load a law structure YAML file (e.g. data/pbl_struktur.yaml)."""
    path = LAW_STRUCTURE_DIR / f"{law_id}_struktur.yaml"
    if not path.exists():
        print(f"  WARN: {path} not found, skipping law structure for {law_id}",
              file=sys.stderr)
        return None
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


LAW_LABEL_PREFIX = {
    "pbl": "pbl.",
    "sak10": "SAK10",
    "tek17": "TEK17",
}


# --- Valid section whitelist ---
# Built once from *_struktur.yaml files to filter out invalid paragraph nodes
# (old PBL-1985 refs, hallucinated section numbers, etc.)
_VALID_SECTIONS: dict[str, set[str]] | None = None


def _load_valid_sections() -> dict[str, set[str]]:
    """Load valid section numbers from law structure YAML files.

    Returns dict mapping law_id → set of valid section numbers,
    e.g. {"pbl": {"1-1", "1-2", ...}, "sak10": {"1-1", ...}, ...}
    """
    global _VALID_SECTIONS
    if _VALID_SECTIONS is not None:
        return _VALID_SECTIONS

    _VALID_SECTIONS = {}
    for law_id in ("pbl", "sak10", "tek17"):
        structure = load_law_structure(law_id)
        if not structure:
            continue
        sections = set()
        for chap_info in structure.get("chapters", {}).values():
            for sec_num in chap_info.get("sections", {}).keys():
                sections.add(sec_num)
        _VALID_SECTIONS[law_id] = sections
        # Don't log here — this is called early and would be noisy

    return _VALID_SECTIONS


def is_valid_section(law_id: str, section: str) -> bool:
    """Check if a section number is valid for the given law."""
    valid = _load_valid_sections()
    if law_id not in valid:
        return True  # No structure file → can't validate, allow through
    return section in valid[law_id]


def _section_label(law_id: str, sec_num: str) -> str:
    """Generate a human-readable label like 'pbl. § 20-1' or 'SAK10 § 4-1'."""
    prefix = LAW_LABEL_PREFIX.get(law_id, law_id)
    return f"{prefix} § {sec_num}"


def inject_law_structure(structure: dict, nodes: dict, paragraph_index: dict):
    """Create chapter nodes and enrich/create section nodes from law structure.

    - Adds chapter nodes (kap:pbl-20) with title and list of sections.
    - Enriches existing law_section nodes with title and chapter reference.
    - Creates new law_section nodes for sections in the law that have no
      tolkningsuttalelser yet (coverage gaps), marked with has_documents=false.
    """
    law_id = structure["law"]["id"]
    chapters = structure.get("chapters", {})
    parts = structure.get("parts", {})

    # Build part lookup: chapter number → part info
    chapter_to_part = {}
    for part_num, part_info in parts.items():
        for chap_num in part_info.get("chapters", []):
            chapter_to_part[chap_num] = {
                "part": int(part_num),
                "part_title": part_info["title"],
            }

    chapter_count = 0
    section_count_new = 0
    section_count_enriched = 0

    for chap_num, chap_info in chapters.items():
        chap_num_int = int(chap_num)
        chap_id = f"kap:{law_id}-{chap_num}"
        section_ids = []

        for sec_num, sec_title in chap_info.get("sections", {}).items():
            node_id = f"lov:{law_id}§{sec_num}"
            section_ids.append(node_id)

            if node_id in nodes:
                # Enrich existing node with title and chapter
                nodes[node_id]["title"] = sec_title
                nodes[node_id]["chapter"] = chap_id
                has_docs = len(paragraph_index.get(node_id, [])) > 0
                nodes[node_id]["has_documents"] = has_docs
                section_count_enriched += 1
            else:
                # Create new node for section without tolkningsuttalelser
                nodes[node_id] = {
                    "id": node_id,
                    "type": "law_section",
                    "law": law_id,
                    "section": sec_num,
                    "label": _section_label(law_id, sec_num),
                    "title": sec_title,
                    "chapter": chap_id,
                    "has_documents": False,
                }
                section_count_new += 1

        # Create chapter node
        part_info = chapter_to_part.get(chap_num_int, {})
        nodes[chap_id] = {
            "id": chap_id,
            "type": "chapter",
            "law": law_id,
            "chapter": chap_num_int,
            "label": f"Kapittel {chap_num}",
            "title": chap_info["title"],
            "sections": sorted(section_ids),
            "part": part_info.get("part"),
            "part_title": part_info.get("part_title"),
        }
        chapter_count += 1

    print(f"  Law structure ({law_id}): {chapter_count} chapters, "
          f"{section_count_enriched} sections enriched, "
          f"{section_count_new} new sections added")

    return chapter_count, section_count_new


# ── PBL §20-1 bokstav labels/keywords ──
_BOKSTAV_LABELS = {
    "a": "oppføring, tilbygg, påbygg, underbygg, plassering",
    "b": "vesentlig endring eller reparasjon",
    "c": "fasadeendring",
    "d": "bruksendring, vesentlig utvidelse, endring drift",
    "e": "riving",
    "f": "bygningstekniske installasjoner",
    "g": "oppdeling/sammenføyning bruksenheter",
    "h": "innhegning mot veg",
    "i": "skilt- og reklameinnretninger",
    "j": "midlertidige tiltak",
    "k": "vesentlig terrenginngrep",
    "l": "veg, parkering, landingsplass",
    "m": "eiendom/fradeling/matrikkel",
    "n": "hovedombygging",
    "gen": "generell søknadsplikt (tverrgående)",
}

_BOKSTAV_KEYWORDS = {
    "a": ["oppføring", "tilbygg", "påbygg", "underbygg", "plassering", "bygning",
           "konstruksjon", "anlegg", "nybygg", "garasje", "bod", "uthus", "anneks",
           "terrasse", "platting", "pergola", "balkong", "veranda", "levegg",
           "mikrohus", "flytebrygge", "dome", "mesanin"],
    "b": ["vesentlig endring", "vesentlig reparasjon", "rehabilitering"],
    "c": ["fasadeendring", "fasade", "vindu"],
    "d": ["bruksendring", "hybel", "boenhet", "utleie", "brukstillatelse",
           "drift", "asylmottak", "korttidsutleie", "institusjonshjem"],
    "e": ["riving", "rive", "rivning", "rivingstillatelse"],
    "f": ["installasjon", "skorstein", "pipe", "heis", "søppelsug",
           "solcelle", "ladepunkt", "ladestasjon", "solenergianlegg", "brønn"],
    "g": ["oppdeling", "sammenføyning", "bruksenhet"],
    "h": ["innhegning", "gjerde"],
    "i": ["skilt", "reklame"],
    "j": ["midlertidig", "campingvogn", "villavogn", "spikertelt",
           "husvogn", "fortelt", "kontorvogn", "camping"],
    "k": ["terrenginngrep", "fylling", "oppfylling", "graving"],
    "l": ["parkering", "parkeringsplass", "veg", "landingsplass",
           "tennisbane", "landbruksvei", "veganlegg"],
    "m": ["fradeling", "festegrunn", "grunneiendom", "anleggseiendom",
           "punktfeste", "grensejustering", "matrikkel", "arealoverføring",
           "eiendomsendring", "innløsning"],
    "n": ["hovedombygging"],
    "gen": ["søknadsplikt", "tiltak", "byggesak"],
}

# Level-2 sub-nodes for bokstav a (from PBL §20-1 a text).
# §20-1 a covers: "oppføring, tilbygging, påbygging, underbygging
# og plassering av bygning, konstruksjon og anlegg".
# Sub-categories follow the law text's object types (bygning/konstruksjon/anlegg)
# plus tilbygg (modification) and plassering (temporary placement).
_BOKSTAV_A_SUB_LABELS = {
    "oppforing": "oppføring av bygning",
    "tilbygg": "tilbygging, påbygging, underbygging",
    "konstruksjon": "oppføring av konstruksjon (ikke bygning)",
    "anlegg": "oppføring av anlegg",
    "plassering": "plassering av bygning, konstruksjon eller anlegg",
}

_BOKSTAV_A_SUB_KEYWORDS = {
    # Oppføring av bygning — nøkkelord for å skille bygning-docs fra
    # konstruksjon/anlegg/plassering. Holdes smale for å unngå at
    # bredt "bygning"-match aktiverer boost for aggressivt.
    "oppforing": ["oppføring", "nybygg", "garasje", "bod", "uthus",
                   "anneks", "sjøbod", "naust", "dome", "mikrohus",
                   "driftsbygning", "bu"],
    # Tilbygging, påbygging, underbygging — utvidelse av eksisterende bygning
    "tilbygg": ["tilbygg", "påbygg", "underbygg", "utvidelse", "mesanin",
                "innglassing", "tilbygging", "påbygging", "underbygging"],
    # Konstruksjon (ikke bygning) — fysiske strukturer uten romfunksjon
    "konstruksjon": ["konstruksjon", "mur", "støttemur", "gjerde",
                     "brygge", "flytebrygge",
                     "terrasse", "platting", "pergola", "levegg", "veranda",
                     "trapp", "sherpatrapp", "moring", "bøye",
                     "solcelle", "reingjerder", "hagestue"],
    # Anlegg — infrastruktur og tekniske anlegg
    "anlegg": ["anlegg", "vei", "veg", "parkering",
               "vindkraftverk", "klatresti", "via ferrata"],
    # Plassering — midlertidig oppstilling/oppankring
    "plassering": ["plassering", "campingvogn", "container",
                   "rigg", "lekter", "oppankring", "fortøyning",
                   "birøkt", "bikasse"],
}

# ── SAK10 §4-1 bokstav labels/keywords ──
_SAK10_41_BOKSTAV_LABELS = {
    "a": "frittliggende bygning ≤ 50 m² (ikke beboelse)",
    "b": "tilbygg ≤ 15 m²",
    "c": "frittliggende byggverk jordbruk/skogbruk ≤ 15 m²",
    "d": "terrasser ≤ 1,0 m høyde",
    "e": "mindre tiltak i eksisterende byggverk",
    "f": "mindre tiltak utendørs",
    "gen": "generelt om unntak fra søknadsplikt (tverrgående)",
}

_SAK10_41_BOKSTAV_KEYWORDS = {
    "a": ["frittliggende bygning", "garasje", "bod", "uthus", "anneks",
           "naust", "sjøbod", "mikrohus", "50 m2", "50 m²",
           "frittliggende", "mønehøyde", "gesimshøyde"],
    "b": ["tilbygg", "15 m2", "15 m²", "understøttet"],
    "c": ["jordbruk", "skogbruk", "reindrift", "driftsbygning",
           "landbruk"],
    "d": ["terrasse", "rekkverk", "fasadeliv"],
    "e": ["ikke-bærende vegg", "våtrom", "ildsted", "branncelle",
           "installasjon", "reparasjon"],
    "f": ["levegg", "skjermvegg", "innhegning", "forstøtningsmur",
           "antenne", "parabolantenne", "småcellebasestasjon",
           "solcelle", "solenergianlegg", "graving", "kabler",
           "drenering", "intern veg", "biloppstillingsplass",
           "skilt", "reklame", "fylling", "planering"],
    "gen": ["unntak", "søknadsplikt", "søknadsfritak"],
}

# ── Generalized bokstav config per section ──
# Each entry: (parent_id, law_id, section, chapter_id, mapping_file,
#              labels, keywords, sub_labels, sub_keywords)
# ── SAK10 §4-3 bokstav labels/keywords ──
_SAK10_43_BOKSTAV_LABELS = {
    "a": "offentlige veganlegg (veglov)",
    "b": "vannkraftanlegg/vassdrag (konsesjon)",
    "c": "elektrisk energi/fjernvarme (energiloven)",
    "d": "fornybar energi til havs (havenergilova)",
    "e": "landbruksveier (skogbrukslova/jordlova)",
    "f": "flytende akvakulturanlegg (akvakulturloven)",
    "g": "steinbrudd/gruver/massetak (mineralloven)",
    "h": "gjerder/anlegg reindrift (reindriftsloven)",
    "gen": "generelt om unntak etter andre lover",
}

_SAK10_43_BOKSTAV_KEYWORDS = {
    "a": ["veganlegg", "offentlig veg", "veglov", "reguleringsplan",
          "Statens vegvesen", "fylkeskommune", "bru", "tunnel"],
    "b": ["vannkraft", "vassdrag", "konsesjon", "vannfallrettighetsloven",
          "vassdragsreguleringsloven", "vannressursloven"],
    "c": ["elektrisk energi", "energiloven", "anleggskonsesjon", "fjernvarme",
          "vindkraft", "trafostasjon", "kraftstasjon", "områdekonsesjon"],
    "d": ["havenergi", "fornybar energi", "havenergilova", "til havs", "offshore"],
    "e": ["landbruksvei", "skogbrukslova", "jordlova", "landbruksformål",
          "landbruksveiforskriften"],
    "f": ["akvakultur", "oppdrettsanlegg", "akvakulturloven", "flytende"],
    "g": ["steinbrudd", "gruve", "massetak", "mineralloven", "knuseverk",
          "sorteringsanlegg"],
    "h": ["reindrift", "reindriftsloven", "reingjerder", "reindriftsanlegg"],
    "gen": ["unntak", "andre lover", "dobbeltbehandling", "sektorlovgivning"],
}

# ── SAK10 §8-1 ledd labels/keywords ──
_SAK10_81_BOKSTAV_LABELS = {
    "ledd1": "ferdigattest — generelle regler og unntak",
    "ledd2": "driftsfase dokumentasjon ved ferdigattest",
    "ledd3": "midlertidig brukstillatelse — krav og prosess",
    "ledd4": "gjennomføringsplan ved ferdigattest",
    "ledd5": "justeringer — oppdaterte tegninger ved ferdigattest",
    "ledd6": "ferdigattest for eldre byggesaker (1998-2010)",
    "gen": "generelt om ferdigstillelse",
}

_SAK10_81_BOKSTAV_KEYWORDS = {
    "ledd1": ["ferdigattest", "ferdigstillelse", "søknadspliktig tiltak",
              "unntak ferdigattest", "eiendom", "skilt", "midlertidige"],
    "ledd2": ["driftsfase", "FDV", "dokumentasjon", "overlevering", "eier"],
    "ledd3": ["midlertidig brukstillatelse", "brukstillatelse", "gjenstående arbeid",
              "sikkerhetsnivå", "14 dager", "bruk", "frist", "ferdigstillelse"],
    "ledd4": ["gjennomføringsplan", "samsvarserklæring", "kontrollerklæring",
              "avfallsplan", "sluttrapport", "kontroll"],
    "ledd5": ["justeringer", "oppdatert situasjonsplan", "tegninger",
              "plassering", "endringssøknad", "koordinater"],
    "ledd6": ["eldre byggesaker", "1998", "2010", "ferdigattest eldre",
              "midlertidig brukstillatelse eldre", "overgangsbestemmelse"],
    "gen": ["ferdigstillelse", "ferdigattest", "midlertidig brukstillatelse"],
}

# ── SAK10 §5-4 bokstav labels/keywords ──
_SAK10_54_BOKSTAV_LABELS = {
    "a": "tiltakshaver",
    "b": "eiendom og eksisterende bebyggelse",
    "c": "beskrivelse av tiltakets art",
    "d": "tiltakets størrelse og grad av utnytting",
    "e": "forhold til plangrunnlaget og § 1-8",
    "f": "universell utforming og arkitektonisk utforming",
    "g": "sikkerhet mot natur-/miljøfare",
    "h": "konsekvensanalyse (TEK17 § 9-4)",
    "i": "minsteavstand til bebyggelse/kraftlinjer/veg/VA",
    "j": "atkomst, vannforsyning, avløp, overvann, fjernvarme",
    "k": "behov for dispensasjon",
    "l": "forhåndskonferanse",
    "m": "tegninger og situasjonsplan",
    "n": "nabovarsling og nabomerknader",
    "o": "forholdet til andre myndigheter",
    "p": "gjennomføringsplan",
    "q": "erklæringer om ansvarsrett",
    "gen": "generelt om søknadsdokumentasjon",
}

_SAK10_54_BOKSTAV_KEYWORDS = {
    "a": ["tiltakshaver", "kontaktinformasjon"],
    "b": ["eiendom", "gårdsnummer", "bruksnummer", "bygningsnummer", "adresse"],
    "c": ["tiltakets art", "bygningstype", "bruk", "formål"],
    "d": ["størrelse", "grad av utnytting", "BRA", "BYA", "areal", "etasjer"],
    "e": ["plangrunnlag", "reguleringsplan", "kommuneplan", "arealplan", "§ 1-8"],
    "f": ["universell utforming", "arkitektonisk", "visuelle kvaliteter"],
    "g": ["naturfare", "miljøfare", "sikkerhet", "ras", "skred", "flom"],
    "h": ["konsekvensanalyse", "naturtype", "naturmangfoldsloven"],
    "i": ["minsteavstand", "avstand", "bebyggelse", "kraftlinje", "veg",
          "VA-ledning"],
    "j": ["atkomst", "vannforsyning", "avløp", "overvann", "fjernvarme",
          "infrastruktur"],
    "k": ["dispensasjon", "fravike", "§ 19-1"],
    "l": ["forhåndskonferanse"],
    "m": ["tegninger", "situasjonsplan", "fasadetegning", "plantegning",
          "målestokk"],
    "n": ["nabovarsling", "nabovarsel", "nabomerknader", "gjenboer"],
    "o": ["andre myndigheter", "Arbeidstilsynet", "samtykke"],
    "p": ["gjennomføringsplan", "§ 5-3"],
    "q": ["ansvarsrett", "erklæring", "ansvarlig foretak"],
    "gen": ["søknad", "dokumentasjon", "søknadsdokumentasjon", "opplysninger"],
}

# ── SAK10 §10-1 bokstav labels/keywords ──
_SAK10_101_BOKSTAV_LABELS = {
    "a": "identifisere og dokumentere oppfyllelse av krav",
    "b": "plikter og oppgaver etter ansvar/funksjon (kap. 12)",
    "c": "styring av andre foretak (underleverandører)",
    "d": "identifisere, behandle og lukke avvik",
    "gen": "generelt om kvalitetssikringsrutiner",
}

_SAK10_101_BOKSTAV_KEYWORDS = {
    "a": ["kvalitetssikring", "identifisere", "verifisere", "dokumentere",
          "krav", "ansvarsområde"],
    "b": ["plikter", "oppgaver", "ansvar", "funksjon", "søker",
          "prosjekterende", "utførende", "kontrollerende"],
    "c": ["underleverandør", "innleid foretak", "styring", "kompetanse",
          "tilknyttede foretak"],
    "d": ["avvik", "avviksbehandling", "lukke avvik", "retting",
          "kvalitetssikring"],
    "gen": ["kvalitetssikringsrutiner", "KS-rutiner", "foretak", "ansvarsrett",
            "sentral godkjenning"],
}

# ── SAK10 §16-1 bokstav labels/keywords ──
_SAK10_161_BOKSTAV_LABELS = {
    "a": "tiltak uten tillatelse (10k/50k/200k kr)",
    "b": "ulovlig bruk / manglende brukstillatelse (10k/50k/200k kr)",
    "c": "prosjektering/utførelse i strid med regelverket (10k/50k/200k kr)",
    "d": "tiltak uten ansvarlig foretak (10k/50k kr)",
    "e": "uavhengig kontroll — svikt (10k/50k/200k kr)",
    "f": "unnlatt å etterkomme skriftlig pålegg (10k/50k kr)",
    "g": "i strid med plan (10k/100k kr)",
    "h": "uriktige/villedende opplysninger (10k/50k/100k kr)",
    "gen": "generelt om overtredelsesgebyr",
}

_SAK10_161_BOKSTAV_KEYWORDS = {
    "a": ["uten tillatelse", "ulovlig bygging", "bygget uten å søke",
          "manglende tillatelse"],
    "b": ["ulovlig bruk", "bruksendring uten tillatelse", "manglende ferdigattest",
          "manglende brukstillatelse"],
    "c": ["prosjektering i strid", "utførelse i strid", "feil plassering",
          "avvik fra plan"],
    "d": ["uten ansvarlig foretak", "manglende ansvarsrett"],
    "e": ["kontroll", "uavhengig kontroll", "kontrollsvikt"],
    "f": ["pålegg", "skriftlig pålegg", "unnlatt å etterkomme"],
    "g": ["planstrid", "reguleringsplan", "arealformål", "byggeforbud"],
    "h": ["uriktige opplysninger", "villedende", "falske opplysninger",
          "dokumentforfalskning"],
    "gen": ["overtredelsesgebyr", "gebyr", "sanksjon", "bot", "§ 32-8"],
}

# ── SAK10 §12-3 bokstav labels/keywords ──
_SAK10_123_BOKSTAV_LABELS = {
    "a": "kvalitetssikre prosjektering (TEK17 kap. 2, produktdokumentasjon)",
    "b": "utarbeide situasjonsplan, sjekke situasjonskart",
    "c": "avfallsplan og miljøkartlegging",
    "d": "varsle om sikringstiltak (§ 28-2)",
    "e": "koordinere grensesnitt mot andre prosjekterende",
    "f": "gjennomføringsplan, kontroll, samsvarserklæring",
    "g": "underleverandør uten egen ansvarsrett",
    "h": "melde endringer som medfører søknadsplikt",
    "i": "FDV-dokumentasjon (TEK17 kap. 4)",
    "j": "lukke avvik, kontrollmerknad",
    "gen": "generelt om ansvarlig prosjekterendes ansvar",
}

_SAK10_123_BOKSTAV_KEYWORDS = {
    "a": ["kvalitetssikring", "prosjektering", "produktdokumentasjon",
          "TEK17 kapittel 2", "grunnlag for utførelse"],
    "b": ["situasjonsplan", "situasjonskart", "plassering", "kartgrunnlag"],
    "c": ["avfallsplan", "miljøkartlegging", "avfall", "§ 9-6", "§ 9-7"],
    "d": ["sikringstiltak", "§ 28-2", "nabogrunn", "fare"],
    "e": ["grensesnitt", "koordinering", "tverrfaglighet", "konsulent"],
    "f": ["gjennomføringsplan", "samsvarserklæring", "kontroll", "tilrettelegge"],
    "g": ["underleverandør", "underkonsulent", "ansvarsrett"],
    "h": ["endring", "søknadsplikt", "ansvarsforhold"],
    "i": ["FDV", "forvaltning", "drift", "vedlikehold", "TEK17 kapittel 4"],
    "j": ["avvik", "kontrollmerknad", "lukke", "verifikasjon"],
    "gen": ["ansvarlig prosjekterende", "prosjekteringsansvar", "§ 23-5"],
}

# ── SAK10 §11-1 ledd labels/keywords ──
_SAK10_111_BOKSTAV_LABELS = {
    "ledd1": "erklæring om ansvarsrett — kvalifikasjonskrav",
    "ledd2": "sentral godkjenning — dokumentasjon (a-c)",
    "ledd3": "kommunens vurdering av sentral godkjenning",
    "gen": "generelt om kvalifikasjonskrav",
}

_SAK10_111_BOKSTAV_KEYWORDS = {
    "ledd1": ["erklæring", "ansvarsrett", "faglig ledelse", "utdanning",
              "praksis", "kvalifikasjoner", "personell"],
    "ledd2": ["sentral godkjenning", "dokumentasjon", "vitnemål",
              "referanseprosjekt", "arbeidsavtale", "fast ansatt"],
    "ledd3": ["kommunen", "vurdering", "tilbaketrekking", "§ 6-9"],
    "gen": ["kvalifikasjonskrav", "utdanning", "praksis", "faglig ledelse",
            "kapittel 11"],
}

# ── SAK10 §13-5 fagområde labels/keywords ──
_SAK10_135_BOKSTAV_LABELS = {
    "soker": "søker — tiltaksklasse 1/2/3",
    "a": "prosjekterende: arkitektur",
    "b": "prosjekterende: veg/utearealer/landskap",
    "c": "prosjekterende: oppmåling",
    "d": "prosjekterende: brannkonsept",
    "e": "prosjekterende: geoteknikk",
    "f": "prosjekterende: konstruksjonssikkerhet",
    "g": "prosjekterende: bygningsfysikk",
    "h": "prosjekterende: sanitær",
    "i": "prosjekterende: varme/kulde",
    "j": "prosjekterende: slukke (sprinkler)",
    "k": "prosjekterende: ventilasjon/klima",
    "l": "prosjekterende: VA-anlegg",
    "m": "prosjekterende: fjernvarme",
    "n": "prosjekterende: løfteinnretninger (heis)",
    "o": "prosjekterende: lyd/vibrasjoner",
    "p": "prosjekterende: miljøsanering",
    "q": "prosjekterende: brannalarm",
    "r": "prosjekterende: ledesystem",
    "gen": "generelt om godkjenningsområder",
}

_SAK10_135_BOKSTAV_KEYWORDS = {
    "soker": ["ansvarlig søker", "søkerfunksjon", "koordinering"],
    "a": ["arkitektur", "arkitekturprosjektering", "visuelle kvaliteter"],
    "b": ["veg", "uteareal", "landskapsutforming", "uteområde"],
    "c": ["oppmåling", "oppmålingsteknisk", "utstikking"],
    "d": ["brannkonsept", "brannsikkerhet", "brannprosjektering"],
    "e": ["geoteknikk", "grunnforhold", "fundamentering"],
    "f": ["konstruksjonssikkerhet", "bæreevne", "stabilitet"],
    "g": ["bygningsfysikk", "fukt", "energi", "isolasjon"],
    "h": ["sanitær", "sanitærinstallasjon", "rørlegger"],
    "i": ["varme", "kulde", "varmepumpe", "kjøling"],
    "j": ["slukkeinstallasjon", "sprinkler", "slukkeanlegg"],
    "k": ["ventilasjon", "klima", "luftbehandling"],
    "l": ["vann", "avløp", "VA-anlegg", "vannforsyning"],
    "m": ["fjernvarme", "fjernvarmeanlegg"],
    "n": ["løfteinnretning", "heis", "løfteplattform"],
    "o": ["lyd", "vibrasjon", "lydforhold", "akustikk"],
    "p": ["miljøsanering", "forurensning", "miljøgifter"],
    "q": ["brannalarm", "brannalarmanlegg", "deteksjon"],
    "r": ["ledesystem", "merking", "rømning"],
    "gen": ["godkjenningsområde", "sentral godkjenning", "fagområde",
            "tiltaksklasse"],
}


# ── TEK17 §1-2 ledd labels/keywords ──
_TEK17_12_BOKSTAV_LABELS = {
    "ledd1": "driftsbygninger landbruk — krav a-g",
    "ledd2": "fritidsbolig/liten bolig — krav a-g",
    "ledd3": "husvære seterbruk/reindrift/skogsdrift",
    "ledd4": "konstruksjoner og anlegg",
    "ledd5": "midlertidige bygninger",
    "ledd6": "studentboliger — unntak UU",
    "ledd7": "andre studentboliger — tinglysingskrav",
    "ledd8": "bruksendring tilleggsdel↔hoveddel",
    "ledd9": "fritidsfartøy/husbåter",
    "gen": "generelt om forskriftens anvendelse",
}

_TEK17_12_BOKSTAV_KEYWORDS = {
    "ledd1": ["driftsbygning", "landbruk", "husdyr", "landbruksbygning"],
    "ledd2": ["fritidsbolig", "boenhet", "30 m2", "liten bolig", "frittliggende"],
    "ledd3": ["seter", "reindrift", "skogsdrift", "husvære"],
    "ledd4": ["konstruksjon", "anlegg", "midlertidig", "permanent"],
    "ledd5": ["midlertidig bygning", "brakke"],
    "ledd6": ["studentbolig", "studentsamskipnad", "tilskudd", "universell utforming"],
    "ledd7": ["studentbolig", "tinglysing", "utleie", "20 år"],
    "ledd8": ["bruksendring", "tilleggsdel", "hoveddel", "boenhet"],
    "ledd9": ["fritidsfartøy", "husbåt", "direktiv"],
    "gen": ["forskriftens anvendelse", "unntak", "særskilte tiltak"],
}

# ── TEK17 §1-3 bokstav labels/keywords ──
_TEK17_13_BOKSTAV_LABELS = {
    "a": "boenhet — definisjon",
    "b": "byggverk — definisjon",
    "c": "funksjonskrav — definisjon",
    "d": "gangatkomst — definisjon",
    "e": "hovedfunksjoner — definisjon",
    "f": "inngangsparti — definisjon",
    "g": "likeverdige standarder — definisjon",
    "h": "mellometasje — definisjon",
    "i": "opparbeidet uteareal — definisjon",
    "j": "preakseptert ytelse — definisjon",
    "k": "produksjonsunderlag — definisjon",
    "l": "rom for varig opphold — definisjon",
    "m": "trinnfri — definisjon",
    "n": "ytelse — definisjon",
    "gen": "generelt om definisjoner",
}

_TEK17_13_BOKSTAV_KEYWORDS = {
    "a": ["boenhet", "bruksenhet", "boligformål", "hovedfunksjoner"],
    "b": ["byggverk", "bygning", "konstruksjon", "anlegg"],
    "c": ["funksjonskrav", "overordnet formål", "oppgave"],
    "d": ["gangatkomst", "gangvei", "parkering", "inngangsparti"],
    "e": ["hovedfunksjoner", "stue", "kjøkken", "soverom", "bad", "toalett"],
    "f": ["inngangsparti", "atkomstområde", "hovedinngangsdør"],
    "g": ["likeverdige standarder", "fagområde", "kvalitet"],
    "h": ["mellometasje", "mesanin", "åpen forbindelse"],
    "i": ["opparbeidet uteareal", "atkomst", "parkeringsareal", "uteoppholdsareal"],
    "j": ["preakseptert ytelse", "DiBK", "funksjonskrav"],
    "k": ["produksjonsunderlag", "arbeidstegning", "spesifikasjon"],
    "l": ["rom for varig opphold", "arbeidsrom", "publikumsrom"],
    "m": ["trinnfri", "terskel", "nivåforskjell", "25 mm"],
    "n": ["ytelse", "kvalitet", "kapasitet", "egenskap"],
    "gen": ["definisjoner", "begreper", "TEK17 § 1-3"],
}

# ── TEK17 §7-2 ledd labels/keywords ──
_TEK17_72_BOKSTAV_LABELS = {
    "ledd1": "nasjonal beredskap — ikke i flomutsatt",
    "ledd2": "sikkerhetsklasser F1/F2/F3",
    "ledd3": "stormflo — sikkerhetsklasser",
    "ledd4": "kartlegging og dokumentasjon",
    "ledd5": "sikringstiltak mot flom",
    "ledd5-a": "sikringstiltak — laveste gulvnivå",
    "ledd5-b": "sikringstiltak — ingen vesentlig skade",
    "gen": "generelt om flom og stormflo",
}

_TEK17_72_BOKSTAV_KEYWORDS = {
    "ledd1": ["nasjonal beredskap", "krisehåndtering", "flomutsatt"],
    "ledd2": ["sikkerhetsklasse", "F1", "F2", "F3", "flom", "gjentaksintervall"],
    "ledd3": ["stormflo", "havnivåstigning", "sjø"],
    "ledd4": ["kartlegging", "flomfare", "dokumentasjon", "NVE"],
    "ledd5": ["sikringstiltak", "flomvern"],
    "ledd5-a": ["gulvnivå", "laveste", "flomhøyde"],
    "ledd5-b": ["vesentlig skade", "erosjon"],
    "gen": ["flom", "stormflo", "sikkerhet", "naturfare", "§ 7-2"],
}

# ── TEK17 §7-3 ledd labels/keywords ──
_TEK17_73_BOKSTAV_LABELS = {
    "ledd1": "nasjonal beredskap — ikke i skredutsatt",
    "ledd2": "sikkerhetsklasser S1/S2/S3 + tiltakskategorier",
    "ledd3": "sikringstiltak mot skred",
    "ledd3-a": "sikringstiltak — skredfare etter tiltak",
    "ledd3-b": "sikringstiltak — bygning tåler skredlast",
    "gen": "generelt om sikkerhet mot skred",
}

_TEK17_73_BOKSTAV_KEYWORDS = {
    "ledd1": ["nasjonal beredskap", "krisehåndtering", "skredutsatt"],
    "ledd2": ["sikkerhetsklasse", "S1", "S2", "S3", "skred", "tiltakskategori",
              "kvikkleire", "områdeskred"],
    "ledd3": ["sikringstiltak", "skredvern"],
    "ledd3-a": ["skredfare", "restskredfare", "etter tiltak"],
    "ledd3-b": ["skredlast", "dimensjonering", "bygning tåler"],
    "gen": ["skred", "snøskred", "steinsprang", "jordskred", "sikkerhet", "§ 7-3"],
}

# ── TEK17 §11-8 lettered section labels/keywords ──
_TEK17_118_BOKSTAV_LABELS = {
    "ledd1": "oppdeling i brannceller — generelt",
    "ledd2": "brannmotstand og areal-begrensninger",
    "gen": "generelt om brannceller",
}

_TEK17_118_BOKSTAV_KEYWORDS = {
    "ledd1": ["branncelle", "oppdeling", "brannenergi", "risikoklasse"],
    "ledd2": ["brannmotstand", "areal", "brannseksjon", "sprinkler"],
    "gen": ["branncelle", "branncellebegrensende", "§ 11-8"],
}

# ── TEK17 §11-12 bokstav labels/keywords ──
_TEK17_1112_BOKSTAV_LABELS = {
    "a": "brannslokkeanlegg RK4 med heis",
    "b": "brannslokkeanlegg brannseksjon >1200m²",
    "c": "brannslokkeanlegg overbygd gård",
    "ledd2-a": "brannalarmanlegg — krav per brukstype",
    "ledd2-b": "brannalarmanlegg — behovsmelding/varsling",
    "ledd3": "ledesystem for rømning",
    "ledd4": "slokkeutstyr (manuelt)",
    "ledd5": "stigeledning",
    "gen": "generelt om aktive tiltak rømning/redning",
}

_TEK17_1112_BOKSTAV_KEYWORDS = {
    "a": ["brannslokkeanlegg", "sprinkler", "risikoklasse 4", "heis"],
    "b": ["brannslokkeanlegg", "brannseksjon", "1200 m2", "sprinkler"],
    "c": ["overbygd gård", "automatisk sprinkler"],
    "ledd2-a": ["brannalarmanlegg", "risikoklasse", "detektor"],
    "ledd2-b": ["varsling", "behovsmelding", "alarmorganisering"],
    "ledd3": ["ledesystem", "rømning", "nødlys", "merking"],
    "ledd4": ["slokkeutstyr", "brannslange", "pulverapparat"],
    "ledd5": ["stigeledning", "vannforsyning", "brannvesen"],
    "gen": ["aktive tiltak", "rømning", "redning", "brann", "§ 11-12"],
}

# ── TEK17 §12-6 ledd+bokstav labels/keywords ──
_TEK17_126_BOKSTAV_LABELS = {
    "ledd1": "sikker og brukbar ferdsel/transport",
    "ledd2": "orientering og skilting",
    "ledd3": "krav til trapp",
    "ledd4": "krav til rampe",
    "ledd5-a": "tilgjengelig boenhet — trinnfritt",
    "ledd5-b": "tilgjengelig boenhet — heis",
    "ledd6-b": "UU korridor — bredde/takhøyde",
    "ledd6-c": "UU korridor — luminanskontrast",
    "ledd6-d": "UU trapp — håndlister/kontrast",
    "ledd6-e": "UU trapp — synlig/følbar markering",
    "ledd6-f": "UU rampe — stigning/hvileplan",
    "ledd6-g": "UU rampe — håndlister",
    "ledd6-h": "UU rampe — markering",
    "gen": "generelt om kommunikasjonsvei",
}

_TEK17_126_BOKSTAV_KEYWORDS = {
    "ledd1": ["kommunikasjonsvei", "ferdsel", "transport", "sikkerhet"],
    "ledd2": ["orientering", "skilting", "belysning"],
    "ledd3": ["trapp", "trappetrinn", "rekkverk"],
    "ledd4": ["rampe", "stigning", "rullestol"],
    "ledd5-a": ["tilgjengelig boenhet", "trinnfri", "gangatkomst"],
    "ledd5-b": ["heis", "tilgjengelig boenhet", "etasje"],
    "ledd6-b": ["korridor", "bredde", "takhøyde", "universell utforming"],
    "ledd6-c": ["luminanskontrast", "vegg", "gulv"],
    "ledd6-d": ["trapp", "håndlist", "kontrast", "universell utforming"],
    "ledd6-e": ["trapp", "markering", "synlig", "følbar"],
    "ledd6-f": ["rampe", "stigning", "hvileplan"],
    "ledd6-g": ["rampe", "håndlist"],
    "ledd6-h": ["rampe", "markering"],
    "gen": ["kommunikasjonsvei", "universell utforming", "tilgjengelighet", "§ 12-6"],
}

# ── TEK17 §11-17 lettered section labels/keywords ──
_TEK17_1117_BOKSTAV_LABELS = {
    "ledd1": "tilgjengelighet for brannvesen",
    "ledd2": "stigeadkomst/høyderedskap",
    "gen": "generelt om rednings- og slokkemannskap",
}

_TEK17_1117_BOKSTAV_KEYWORDS = {
    "ledd1": ["brannvesen", "atkomst", "innsats", "slokkemannskap"],
    "ledd2": ["stigeadkomst", "høyderedskap", "maskinstige"],
    "gen": ["redning", "slokkemannskap", "brannvesen", "§ 11-17"],
}

# ── Phase 4: SAK10 §7-1 Tidsfrister ──
_SAK10_71_BOKSTAV_LABELS = {
    "a": "forhåndskonferanse — 2 uker (5 dager ved skade)",
    "b": "søknad midlertidig brukstillatelse — 3 uker",
    "c": "klagesak kommunal forberedelse — 8 uker",
    "d": "klagesak klageinstans — 12 uker",
    "e": "utsatt iverksetting — 6 uker",
    "f": "refusjon — godkjenning og fastsetting — 6 uker",
    "gen": "generelt om tidsfrister for saksbehandling",
}

_SAK10_71_BOKSTAV_KEYWORDS = {
    "a": ["forhåndskonferanse", "2 uker", "5 dager", "brann", "naturskade",
          "ulykke", "akutt", "gjenoppbygging"],
    "b": ["midlertidig brukstillatelse", "3 uker", "ferdigattest",
          "gjenstående arbeid", "sikkerhet"],
    "c": ["klagesak", "klage", "kommunal", "forberedelse", "8 uker",
          "oversending", "fylkesmann", "politisk behandling"],
    "d": ["klagesak", "klageinstans", "12 uker", "avgjøring",
          "departement", "klagebehandling"],
    "e": ["utsatt iverksetting", "oppsettende virkning", "6 uker",
          "forvaltningsloven § 42"],
    "f": ["refusjon", "godkjenning", "planer", "fastsetting", "6 uker",
          "pbl § 18-8", "pbl § 18-9"],
    "gen": ["tidsfrister", "saksbehandling", "frist", "§ 21-7", "§ 21-8",
            "3 uker", "12 uker"],
}

# ── Phase 4: SAK10 §2-1 Bruksendring ──
_SAK10_21_BOKSTAV_LABELS = {
    "a": "bruk til annet enn tillatelse eller lovlig bruk",
    "b": "endret bruk påvirker plan- og bygningslovens hensyn",
    "c": "tilleggsdel til hoveddel eller omvendt",
    "gen": "generelt om bruksendring og søknadsplikt",
}

_SAK10_21_BOKSTAV_KEYWORDS = {
    "a": ["bruksendring", "lovlig bruk", "tillatelse", "tilrettelagt",
          "naust", "hytte", "kjeller", "bod", "innredning"],
    "b": ["omgivelser", "trafikk", "parkering", "brannsikkerhet",
          "tekniske krav", "arealplan", "hensyn"],
    "c": ["tilleggsdel", "hoveddel", "bod", "soverom", "garasje",
          "bruksenhet", "brannsikring"],
    "gen": ["bruksendring", "søknadsplikt", "varig", "tidsbestemt",
            "§ 20-1", "§ 31-2", "§ 31-4"],
}

# ── Phase 4: SAK10 §3-1 Tiltak uten ansvarsrett ──
_SAK10_31_BOKSTAV_LABELS = {
    "a": "tilbygg ≤ 50 m² BRA/BYA",
    "b": "frittliggende bygning ≤ 70 m² (ikke beboelse)",
    "c": "bruksendring tilleggsdel ↔ hoveddel innenfor bruksenhet",
    "d": "skilt-/reklameinnretning ≤ 6,5 m²",
    "e": "frittliggende boligbygning ≤ 30 m² BRA",
    "gen": "generelt om mindre tiltak på bebygd eiendom",
}

_SAK10_31_BOKSTAV_KEYWORDS = {
    "a": ["tilbygg", "50 m2", "50 m²", "BRA", "BYA", "kjeller",
          "næringseiendom", "driftsbygning"],
    "b": ["frittliggende", "70 m2", "70 m²", "ikke beboelse", "garasje",
          "verksted", "én etasje", "loft"],
    "c": ["bruksendring", "tilleggsdel", "hoveddel", "bruksenhet",
          "bod", "soverom"],
    "d": ["skilt", "reklame", "6,5 m2", "6,5 m²", "vegg", "frittstående",
          "personsikkerhet"],
    "e": ["boligbygning", "30 m2", "30 m²", "boenhet", "4,5 m",
          "én etasje", "uten kjeller", "pipe", "skorstein"],
    "gen": ["mindre tiltak", "bebygd eiendom", "§ 20-4", "ansvarsrett",
            "tiltakshaver"],
}

# ── Phase 4: SAK10 §4-2 Unntak midlertidige tiltak ──
_SAK10_42_BOKSTAV_LABELS = {
    "a": "bygninger/konstruksjoner på bygge-/anleggstomt",
    "b": "campingvogn og vinteropplag fritidsbåt på bebygd eiendom",
    "c": "campingvogn på campingplass",
    "gen": "generelt om unntak for plassering av midlertidige tiltak",
}

_SAK10_42_BOKSTAV_KEYWORDS = {
    "a": ["brakkerigger", "byggeplass", "anleggstomt", "byggearbeid",
          "midlertidig", "2 år", "fjerning", "terrenginngrep", "deponi"],
    "b": ["campingvogn", "fritidsbåt", "vinteropplag", "bebygd eiendom",
          "boligeiendom", "fritidseiendom"],
    "c": ["campingplass", "campingvogn", "§ 30-5"],
    "gen": ["midlertidig tiltak", "plassering", "søknadsfritak", "§ 20-5",
            "§ 30-5", "reguleringsplan"],
}

# ── Phase 4: SAK10 §14-2 Uavhengig kontroll ──
_SAK10_142_BOKSTAV_LABELS = {
    "a": "bygningsfysikk — energi, lufttetthet, fuktsikring",
    "b": "konstruksjonssikkerhet — hovedbæresystem",
    "c": "geoteknikk — kategori og pålitelighetsklasse",
    "d": "brannsikkerhet — konsept og verifikasjon",
    "gen": "generelt om obligatorisk uavhengig kontroll",
}

_SAK10_142_BOKSTAV_KEYWORDS = {
    "a": ["bygningsfysikk", "energieffektivitet", "lufttetthet",
          "fuktsikring", "byggfukt", "ventilasjon", "yttervegg", "tak"],
    "b": ["konstruksjonssikkerhet", "hovedbæresystem", "stabilitet",
          "lastantakelser", "materialegenskaper", "sammenbrudd"],
    "c": ["geoteknikk", "geoteknisk kategori", "pålitelighetsklasse",
          "grunnforhold", "byggeplass"],
    "d": ["brannsikkerhet", "brannkonsept", "brannsikkerhetsstrategi",
          "verifikasjon", "analyse", "NS 3901"],
    "gen": ["uavhengig kontroll", "fuktsikring", "våtrom", "lufttetthet",
            "bolig", "kontrollplan", "§ 24-1", "tiltaksklasse"],
}

# ── Phase 4: TEK17 §11-6 Brannspredning mellom byggverk ──
_TEK17_116_BOKSTAV_LABELS = {
    "ledd1": "formål — forebygging av brannspredning",
    "ledd2": "lave byggverk — 8 m avstand",
    "ledd3": "bruttoareal begrensning",
    "ledd4": "høye byggverk — brannvegg",
    "ledd5": "brannvegg — spesifikasjoner og krav",
    "ledd6": "særlig stor brannfare — industri/lager",
    "ledd7": "campingplasser — avstand og parseller",
    "gen": "generelt om brannspredning mellom byggverk",
}

_TEK17_116_BOKSTAV_KEYWORDS = {
    "ledd1": ["brannspredning", "forebygging", "sikkerhet", "husdyr"],
    "ledd2": ["lave byggverk", "8 meter", "8,0 m", "gesimshøyde",
              "mønehøyde", "9,0 meter", "branncellebegrensende"],
    "ledd3": ["bruttoareal", "arealgrense", "brannseksjon", "brannvegg"],
    "ledd4": ["høye byggverk", "brannvegg", "brannforløp"],
    "ledd5": ["brannvegg", "brannmotstand", "REI", "A2-s1,d0",
              "takkonstruksjon", "mekanisk", "ubrennbar"],
    "ledd6": ["industri", "lagerbygning", "trelastopplag", "driftsbygning",
              "brannenergi", "stor brannfare", "brakker"],
    "ledd7": ["campingplass", "campingenhet", "4,0 meter", "parsell",
              "branngate", "1200 m2", "75 m2", "bobil", "villavogn"],
    "gen": ["brannspredning", "byggverk", "avstand", "§ 11-6"],
}

# ── Phase 5: TEK17 §7-4 Unntak fjellskred/flodbølge ──
_TEK17_74_BOKSTAV_LABELS = {
    "ledd1": "vilkår for utbygging i fareområde — arealplan og beredskap",
    "a": "arealplan — alternative arealer og samfunnsmessig betydning",
    "b": "beredskap — overvåking, varsling og evakuering",
    "ledd2": "forenklet prosedyre — sannsynlighet ≤1/1000",
    "ledd3": "mindre tilbygging av eksisterende byggverk",
    "ledd4": "midlertidige brakkerigger — bygge-/anleggsarbeid",
    "gen": "generelt om unntak for fjellskred og flodbølge",
}

_TEK17_74_BOKSTAV_KEYWORDS = {
    "ledd1": ["fjellskred", "flodbølge", "fareområde", "utbygging",
              "unntaksbestemmelse", "§ 7-3"],
    "a": ["arealplan", "planprosess", "reguleringsplan", "ROS-analyse",
          "konsekvensutredning", "samfunnsmessig betydning",
          "alternative arealer", "sikringstiltak"],
    "b": ["overvåking", "varsling", "evakuering", "beredskap",
          "72 timer", "12 timer", "NVE", "sanntids", "periodisk",
          "tyfonanlegg", "GPS", "radar"],
    "ledd2": ["1/1000", "forenklet planendring", "§ 12-14",
              "beredskapsplan", "kartlegging"],
    "ledd3": ["tilbygging", "påbygging", "underbygging", "eksisterende",
              "boenhet", "mindre tiltak"],
    "ledd4": ["midlertidig", "brakkerigger", "bygge- og anleggsarbeid",
              "lektere", "flotell", "§ 4-2"],
    "gen": ["fjellskred", "flodbølge", "naturfare", "§ 7-4"],
}

# ── Phase 5: SAK10 §12-2 Ansvarlig søkers ansvar ──
_SAK10_122_BOKSTAV_LABELS = {
    "a": "forhåndskonferanse — deltakelse",
    "b": "nabovarsling — varsler og merknader",
    "c": "søknadsdokumentasjon — nødvendige opplysninger",
    "d": "ansvarsretter — identifisering og erklæringer",
    "e": "avfallsplan — miljøkartlegging og ombruk",
    "f": "sikringstiltak — prosjektering og utførelse",
    "g": "samordning — koordinering av foretak",
    "h": "videreformidling — tillatelser, vilkår og pålegg",
    "i": "sluttkontroll — samsvarserklæringer og kontrollerklæringer",
    "j": "ferdigattest — søknad og oppfølging",
    "k": "midlertidig brukstillatelse — gjenstående arbeid",
    "l": "tilsyn — tilrettelegging for kommunalt tilsyn",
    "m": "FDV-dokumentasjon — forvaltning, drift og vedlikehold",
    "n": "klimagassregnskap — byggematerialer",
    "gen": "generelt om ansvarlig søkers ansvar og koordineringsrolle",
}

_SAK10_122_BOKSTAV_KEYWORDS = {
    "a": ["forhåndskonferanse", "§ 6-1", "avklaring"],
    "b": ["nabovarsel", "nabomerknader", "gjenboere", "§ 21-2", "§ 21-3"],
    "c": ["søknad", "dokumentasjon", "§ 5-4", "gjennomføringsplan",
          "tiltaksklasse", "§ 9-4", "§ 5-3"],
    "d": ["ansvarsrett", "erklæring", "underskrift", "digital søknad",
          "ansvarsområde"],
    "e": ["avfallsplan", "miljøkartlegging", "ombruk", "sluttrapport",
          "§ 9-6", "§ 9-7", "§ 9-9"],
    "f": ["sikringstiltak", "§ 28-2", "sikring", "forbipasserende"],
    "g": ["samordning", "koordinering", "grensesnitt", "foretak",
          "gjennomføringsplan"],
    "h": ["videreformidle", "tillatelse", "vilkår", "pålegg",
          "endringssøknad"],
    "i": ["sluttkontroll", "samsvarserklæring", "kontrollerklæring",
          "§ 24-2"],
    "j": ["ferdigattest", "§ 8-1", "§ 21-10", "5 år", "§ 23-3"],
    "k": ["midlertidig brukstillatelse", "gjenstående arbeid",
          "sikkerhetsnivå", "ferdigstillelse"],
    "l": ["tilsyn", "tilrettelegging", "dokumenter", "møter"],
    "m": ["FDV", "forvaltning", "drift", "vedlikehold", "§ 8-2",
          "eier", "kvittering"],
    "n": ["klimagassregnskap", "byggematerialer", "§ 17-1",
          "boligblokk", "yrkesbygning"],
    "gen": ["ansvarlig søker", "koordinering", "påse-ansvar",
            "§ 23-4", "§ 12-2"],
}

# ── Phase 5: SAK10 §6-4 Rammetillatelse ──
_SAK10_64_BOKSTAV_LABELS = {
    "a": "tiltakets art og formål",
    "b": "størrelse, bruksenheter og utnyttingsgrad",
    "c": "plangrunnlag — samsvar med arealplan",
    "d": "form, plassering, parkering og visuell utforming",
    "e": "sikkerhet mot fare",
    "f": "utvalgte naturtyper — naturmangfoldloven",
    "g": "veg, vann, overvann og avløp",
    "h": "dispensasjon — behov og søknad",
    "i": "naboforhold — avklaring",
    "ledd2": "andre forhold — fleksibilitet i rammetillatelse",
    "gen": "generelt om rammetillatelse og trinnvis søknad",
}

_SAK10_64_BOKSTAV_KEYWORDS = {
    "a": ["tiltakets art", "formål", "nybygg", "tilbygg", "garasje",
          "næring", "bolig", "fritidsbolig"],
    "b": ["størrelse", "bruksenheter", "utnyttingsgrad", "BRA",
          "bebygd areal", "etasjer", "kapittel 5", "kapittel 6"],
    "c": ["plangrunnlag", "arealplan", "reguleringsplan", "formål",
          "hensynssone", "byggehøyde", "byggegrense"],
    "d": ["plassering", "parkering", "uteoppholdsareal", "fasade",
          "visuell utforming", "arkitektonisk"],
    "e": ["sikkerhet", "fare", "naturfare", "sikringstiltak", "grunnforhold"],
    "f": ["naturtype", "naturmangfoldloven", "hul eik", "§ 9-4",
          "konsekvensutredning", "miljøvedtaksregisteret"],
    "g": ["veg", "vann", "overvann", "avløp", "§ 18-1", "nabogrunn",
          "refusjon"],
    "h": ["dispensasjon", "§ 19-2", "unntak", "plan"],
    "i": ["nabo", "gjenboer", "nabovarsel", "nabomerknader"],
    "ledd2": ["andre forhold", "igangsettingstillatelse", "ansvarsrett",
              "prosjektering", "rammetillatelse", "fleksibilitet"],
    "gen": ["rammetillatelse", "trinnvis søknad", "ytre rammer",
            "§ 21-2", "§ 6-4"],
}

# ── Phase 5: SAK10 §13-6 Tilbaketrekking sentral godkjenning ──
_SAK10_136_BOKSTAV_LABELS = {
    "a": "alvorlige eller gjentatte overtredelser",
    "b": "manglende kvalifikasjoner",
    "c": "pålitelighet og dugelighet",
    "ledd2": "alvorlige overtredelser — eksempler og presisering",
    "ledd3": "retting av feil — vektlegging",
    "ledd4": "varsel — frist og prosess",
    "ledd5": "ny godkjenning — vilkår og dokumentasjon",
    "gen": "generelt om tilbaketrekking av sentral godkjenning",
}

_SAK10_136_BOKSTAV_KEYWORDS = {
    "a": ["alvorlig overtredelse", "gjentatte", "feil", "prosjektering",
          "utførelse", "kontroll", "igangsetting"],
    "b": ["kvalifikasjoner", "utdanning", "praksis", "rutiner",
          "kvalifikasjonsmangler"],
    "c": ["pålitelighet", "dugelighet", "tillitsforhold",
          "lojalitetsplikt", "vilje", "evne"],
    "ledd2": ["overtredelsesgebyr", "§ 32-8", "kvalitetssikring",
              "forfalskning", "tilsyn", "styringssystem"],
    "ledd3": ["retting", "feil rettet", "kommunen", "tilsyn",
              "helhetsvurdering"],
    "ledd4": ["varsel", "2 uker", "uttale", "forvaltningsloven", "§ 16"],
    "ledd5": ["ny søknad", "kvalitetssikringsrutiner", "gjennomgang",
              "avviksbehandling", "dokumentasjon"],
    "gen": ["sentral godkjenning", "tilbaketrekking", "§ 22-2",
            "§ 13-6", "sanksjon"],
}

# ── Phase 6: TEK17 §2-2 Dokumentasjon funksjonskrav ──
_TEK17_22_BOKSTAV_LABELS = {
    "ledd1": "ytelseskrav i forskriften skal oppfylles",
    "ledd2": "dokumentasjon — preaksepterte ytelser eller analyse",
    "ledd3": "analysemetode — egnethet, forutsetninger, sikkerhetsmarginer",
    "ledd4": "samlet oversikt over ytelser for detaljprosjektering",
    "gen": "generelt om dokumentasjon for funksjonskrav",
}

_TEK17_22_BOKSTAV_KEYWORDS = {
    "ledd1": ["ytelseskrav", "forskrift", "dispensasjon", "avvik", "kommunen",
              "tilgjengelig boenhet"],
    "ledd2": ["preaksepterte ytelser", "analyse", "dokumentasjon", "fravik",
              "likeverdig", "funksjonskrav"],
    "ledd3": ["analysemetode", "komparativ analyse", "risikoanalyse", "brann",
              "energi", "NS 3901", "SN-INSTA", "sikkerhetsmarginer"],
    "ledd4": ["detaljprosjektering", "ytelser", "tekniske løsninger",
              "tegninger", "oversikt"],
    "gen": ["dokumentasjon", "funksjonskrav", "ytelseskrav", "preakseptert",
            "analyse", "TEK17", "§ 2-2"],
}

# ── Phase 6: SAK10 §6-3 Plassering av tiltak ──
_SAK10_63_BOKSTAV_LABELS = {
    "a": "situasjonskart for eiendommer berørt av tiltaket",
    "b": "toleransegrenser for plassering i situasjonsplan og mark",
    "gen": "generelt om plassering, godkjenning, avstand, § 29-4",
}

_SAK10_63_BOKSTAV_KEYWORDS = {
    "a": ["situasjonskart", "eiendom", "kart", "kartgrunnlag", "digital",
          "geodata", "kart- og planforskriften", "situasjonsplan"],
    "b": ["toleransegrense", "plassering", "avvik", "høydeplassering",
          "utstikking", "justeringsadgang", "0,5 meter", "avstand"],
    "gen": ["plassering", "§ 29-4", "avstand", "nabogrense", "godkjenning",
            "høyde", "kommunen", "veilov"],
}

# ── Phase 6: SAK10 §3-2 Alminnelige driftsbygninger i landbruket ──
_SAK10_32_BOKSTAV_LABELS = {
    "ledd1": "definisjon — driftsbygning, landbruksdrift, 1000 m²",
    "ledd2-a": "oppføring, plassering, endring, riving, bruksendring ≤ 1000 m²",
    "ledd2-b": "tilbygg til driftsbygning, totalt ≤ 1000 m²",
    "gen": "generelt om driftsbygninger, unntak fra ansvarsrett",
}

_SAK10_32_BOKSTAV_KEYWORDS = {
    "ledd1": ["driftsbygning", "landbruk", "1000 m2", "1000 m²", "gårdbruk",
              "husdyr", "seterdrift", "skogsdrift", "ansvarsrett", "§ 20-4"],
    "ledd2-a": ["oppføring", "plassering", "riving", "bruksendring",
                "1000 m2", "BRA", "driftsbygning", "landbruk"],
    "ledd2-b": ["tilbygg", "totalareal", "1000 m2", "driftsbygning",
                "50 m2", "§ 3-1 bokstav a"],
    "gen": ["driftsbygning", "landbruk", "alminnelig", "§ 20-4", "§ 20-2",
            "ansvarsrett", "tiltakshaver", "1000 m²"],
}

# ── Phase 6: SAK10 §19-3 Bevaringsverdige bygninger ──
_SAK10_193_BOKSTAV_LABELS = {
    "ledd1": "bygninger med bevaringsstatus i plan (a-d)",
    "ledd2": "kriterier for bevaringsverdi (a-e): representativitet, autentisitet mv.",
    "gen": "generelt om bevaringsverdige bygninger og pålegg om utbedring",
}

_SAK10_193_BOKSTAV_KEYWORDS = {
    "ledd1": ["bevaringsstatus", "reguleringsplan", "hensynssone", "bevaring",
              "kulturmiljø", "LNFR", "§ 12-6", "§ 11-8", "fredet"],
    "ledd2": ["representativitet", "autentisitet", "arkitektonisk verdi",
              "identitetsverdi", "kulturmiljø", "naturmiljø", "bevaringsverdi",
              "kulturminneloven", "fylkeskommunen", "riksantikvaren"],
    "gen": ["bevaringsverdig", "bevaring", "§ 31-4", "utbedring", "pålegg",
            "kulturminne", "bygning", "§ 19-3"],
}

# ── Phase 6: SAK10 §11-3 Krav til utdanning og praksis ──
_SAK10_113_BOKSTAV_LABELS = {
    "ledd1": "tabell — utdanningsnivå og praksis per tiltaksklasse/funksjon",
    "ledd2-3": "unntak — praksis før endt videreutdanning, realkompetanse",
    "gen": "generelt om kvalifikasjonskrav, utdanning, praksis",
}

_SAK10_113_BOKSTAV_KEYWORDS = {
    "ledd1": ["utdanning", "praksis", "tiltaksklasse", "funksjon", "søker",
              "prosjekterende", "utførende", "kontrollerende", "§ 11-2",
              "praksistid", "relevant", "sentral godkjenning"],
    "ledd2-3": ["videreutdanning", "realkompetanse", "fag- eller svennebrev",
                "mesterbrev", "godskrives", "halv tid", "opplæringslova"],
    "gen": ["kvalifikasjonskrav", "utdanning", "praksis", "ansvarsrett",
            "sentral godkjenning", "§ 11-3", "tiltaksklasse", "faglig ledelse"],
}

# ── Phase 6: SAK10 §7-2 Beregning av tidsfrister ──
_SAK10_72_BOKSTAV_LABELS = {
    "ledd1": "friststart ved mottak — retting og supplering forlenger",
    "ledd2": "forhåndskonferanse — frist fra skriftlig redegjørelse",
    "ledd3": "søknad — frist fra fullstendig søknad til vedtak sendt",
    "ledd4": "klage — frist fra klagefristens utløp",
    "ledd5": "klageinstans — frist fra klagen er mottatt",
    "ledd6": "refusjon godkjenning — frist fra nødvendig materiale mottatt",
    "ledd7": "refusjon fastsetting — frist fra uttalelsesfristens utløp",
    "gen": "generelt om beregning av tidsfrister i byggesak",
}

_SAK10_72_BOKSTAV_KEYWORDS = {
    "ledd1": ["friststart", "mottak", "fullstendig søknad", "retting",
              "supplering", "forlengelse", "§ 21-7", "§ 21-2"],
    "ledd2": ["forhåndskonferanse", "skriftlig redegjørelse", "skjema",
              "forberedelse"],
    "ledd3": ["søknad", "fullstendig", "vedtak", "sendt", "12 uker",
              "gebyr", "§ 21-4"],
    "ledd4": ["klage", "klagefrist", "8 uker", "kommunal", "forberedelse",
              "oversending", "fylkesmann"],
    "ledd5": ["klageinstans", "vedtak", "klagesak", "underinstans",
              "forvaltningsloven § 33"],
    "ledd6": ["refusjon", "godkjenning", "planer", "§ 18-8", "materiale",
              "grunneiere", "kostnadsfordeling"],
    "ledd7": ["refusjon", "fastsetting", "§ 18-9", "regnskap",
              "uttalelsesfrist", "3 uker"],
    "gen": ["tidsfrister", "beregning", "frist", "saksbehandling", "§ 7-2",
            "byggesak"],
}

# ── Phase 6: TEK17 §11-13 Utgang fra branncelle ──
_TEK17_1113_BOKSTAV_LABELS = {
    "ledd1": "minst én utgang til sikkert sted eller to rømningsveier",
    "ledd2": "RK4 ≤ 8 etasjer — ett trapperom med vindu/balkong",
    "ledd3": "branncelle flere etasjer — utgang fra hver etasje",
    "ledd4": "lave byggverk — rømningsvindu som alternativ",
    "ledd5": "stort personantall — minst to utganger",
    "ledd6": "sporadisk opphold — utgang via annen branncelle",
    "ledd7": "dør til rømningsvei — bredde, åpning, låsesystem",
    "gen": "generelt om utgang fra branncelle",
}

_TEK17_1113_BOKSTAV_KEYWORDS = {
    "ledd1": ["utgang", "branncelle", "sikkert sted", "rømningsvei",
              "trapperom", "to uavhengige", "avstand", "Tr1", "Tr2", "Tr3"],
    "ledd2": ["risikoklasse 4", "bolig", "8 etasjer", "ett trapperom",
              "vindu", "balkong", "slokkeanlegg", "heis"],
    "ledd3": ["mellometasje", "flere etasjer", "rømningsvindu", "interntrapp",
              "skrå takflate", "stige", "utvendig trapp"],
    "ledd4": ["lave byggverk", "rømningsvindu", "én rømningsretning",
              "risikoklasse 1", "risikoklasse 2", "risikoklasse 3"],
    "ledd5": ["stort antall personer", "to utganger", "fri bredde",
              "1 cm per person", "300 personer", "600 personer"],
    "ledd6": ["sporadisk opphold", "lagerrom", "teknisk rom",
              "gjennom annen branncelle"],
    "ledd7": ["dør", "rømningsvei", "bredde", "høyde", "nøkkel", "låsesystem",
              "panikkbeslag", "selvlukkende", "0,86 m", "1,16 m", "UPS"],
    "gen": ["utgang", "branncelle", "rømning", "§ 11-13", "sikkert sted",
            "trapperom", "rømningsvindu"],
}

# ── Phase 6: TEK17 §11-9 Materialer og produkters egenskaper ved brann ──
_TEK17_119_BOKSTAV_LABELS = {
    "ledd1": "liten sannsynlighet for brannoppståelse og -spredning",
    "ledd2": "materialer — antennelse, varmeavgivelse, røyk, dråper",
    "gen": "generelt om materialer og produkters brannegenskaper",
}

_TEK17_119_BOKSTAV_KEYWORDS = {
    "ledd1": ["brann", "oppstå", "utvikle", "spre", "rømning", "redning",
              "bruk", "prosjektere", "utføre"],
    "ledd2": ["materialer", "produkter", "antennelse", "varmeavgivelse",
              "røykproduksjon", "brennende dråper", "overtenning",
              "innvendig overflate", "utvendig overflate", "kledning",
              "isolasjon", "taktekning", "brannklasse", "sandwichelement"],
    "gen": ["materialer", "brann", "overflater", "kledning", "isolasjon",
            "§ 11-9", "brannklasse", "risikoklasse"],
}

# ── Phase 6: TEK17 §11-14 Rømningsvei ──
_TEK17_1114_BOKSTAV_LABELS = {
    "ledd1": "bredde, høyde, egen branncelle, avstand trapp/utgang",
    "ledd2": "trapp over flere etasjer — skilt fra øvrig rømningsvei",
    "ledd3": "to rømningsretninger — oppdeling mot røyk",
    "ledd4": "hovedatkomst — tilrettelagt for sikker rømning",
    "ledd5": "dør i rømningsvei — bredde, panikkbeslag, automatikk",
    "ledd6": "overbygget gård/gate som rømningsvei — røykventilasjon",
    "ledd7": "heis og rulletrapp kan ikke være rømningsvei",
    "gen": "generelt om rømningsvei",
}

_TEK17_1114_BOKSTAV_KEYWORDS = {
    "ledd1": ["rømningsvei", "bredde", "høyde", "branncelle", "avstand",
              "15 meter", "30 meter", "trapperom", "svalgang", "altangang",
              "1 cm per person", "0,86 m", "1,16 m"],
    "ledd2": ["trapperom", "Tr1", "Tr2", "Tr3", "§ 11-8", "etasjer"],
    "ledd3": ["rømningsretninger", "røyk", "branngasser", "oppdeling",
              "E 30", "30 meter"],
    "ledd4": ["hovedatkomst", "større personantall", "risikoklasse 5",
              "sikker rømning"],
    "ledd5": ["dør", "panikkbeslag", "NS-EN 1125", "skyvedør", "automatikk",
              "strøm", "brannalarm", "risikoklasse 5", "risikoklasse 6"],
    "ledd6": ["overbygget gård", "gate", "røykventilasjon", "branncelle",
              "installasjon"],
    "ledd7": ["heis", "rulletrapp", "fluktvei", "brannalarm", "rullebånd"],
    "gen": ["rømningsvei", "rømning", "§ 11-14", "korridor", "trapp",
            "svalgang", "dør"],
}

# ── Phase 6: TEK17 §15-8 Utvendig avløpsanlegg, overvann og drensvann ──
_TEK17_158_BOKSTAV_LABELS = {
    "ledd1": "overvann — infiltrasjon, fordrøyning, avledning, 100-års nedbør",
    "ledd2": "drensvann — lokal håndtering, infiltrasjon",
    "ledd3": "oversvømmelsesvern — overtrykk i avløpsledning, lukt",
    "ledd4": "avløpsanlegg — krav a-f (dimensjonering, drift, tetthet)",
    "ledd5": "ubrukt stikkledning — frakobling",
    "gen": "generelt om utvendig avløp, overvann og drensvann",
}

_TEK17_158_BOKSTAV_KEYWORDS = {
    "ledd1": ["overvann", "infiltrasjon", "fordrøyning", "avledning",
              "100-års gjentaksintervall", "klimajustert", "IVF-kurve",
              "treleddsstrategi", "nedbør"],
    "ledd2": ["drensvann", "infiltrasjon", "lokal håndtering", "vannbalanse",
              "vannressursloven"],
    "ledd3": ["oversvømmelse", "overtrykk", "avløpsledning", "vannlås",
              "lukt", "0,90 meter", "tilbakestrømningssikring"],
    "ledd4": ["avløpsanlegg", "dimensjonering", "spillvann", "driftssikkerhet",
              "inspeksjon", "rengjøring", "tetthet", "frostskader", "varerør"],
    "ledd5": ["stikkledning", "frakobling", "hovedledning", "fremmedvann",
              "§ 31-6"],
    "gen": ["avløp", "overvann", "drensvann", "ledningsnett", "§ 15-8",
            "VA", "vann", "avløpsanlegg"],
}

# ── Phase 6: TEK17 §5-4 Bruksareal (BRA) — special case 58 docs ──
_TEK17_54_BOKSTAV_LABELS = {
    "ledd1": "BRA for bebyggelse på tomt — m²-BRA i hele tall",
    "ledd2": "beregning etter NS 3940 + parkeringsareal",
    "a": "etasjehøyde over 3 m — horisontalplan for hver tredje meter",
    "b": "bruksareal under terreng — planbestemmelser",
    "c": "energiberegning — uten tillegg for tenkte plan",
    "gen": "generelt om bruksareal, BRA, BYA, areaberegning",
}

_TEK17_54_BOKSTAV_KEYWORDS = {
    "ledd1": ["BRA", "bruksareal", "tomt", "m2-BRA", "bebyggelse", "hele tall"],
    "ledd2": ["NS 3940", "beregning", "parkeringsareal", "bruksenhet",
              "etasje", "bygning", "åpent overbygd areal", "takutstikk",
              "balkong", "veranda", "terrasse", "carport", "måleverdig"],
    "a": ["etasjehøyde", "3 meter", "horisontalplan", "glassgård",
          "stor romhøyde", "4,9 meter", "uinnredet"],
    "b": ["under terreng", "planbestemmelser", "kjeller", "måleverdige plan"],
    "c": ["energiberegning", "§ 14-1", "underlag"],
    "gen": ["bruksareal", "BRA", "BYA", "areal", "grad av utnytting",
            "§ 5-4", "NS 3940", "beregning", "måling"],
}

_BOKSTAV_CONFIGS = [
    {
        "parent_id": "lov:pbl§20-1",
        "law": "pbl",
        "section": "20-1",
        "chapter": "kap:pbl-20",
        "mapping_file": "pbl_20_1_bokstav_mapping.yaml",
        "labels": _BOKSTAV_LABELS,
        "keywords": _BOKSTAV_KEYWORDS,
        "sub_labels": {"a": _BOKSTAV_A_SUB_LABELS},
        "sub_keywords": {"a": _BOKSTAV_A_SUB_KEYWORDS},
    },
    {
        "parent_id": "lov:sak10§4-1",
        "law": "sak10",
        "section": "4-1",
        "chapter": "kap:sak10-4",
        "mapping_file": "sak10_4_1_bokstav_mapping.yaml",
        "labels": _SAK10_41_BOKSTAV_LABELS,
        "keywords": _SAK10_41_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    # --- Phase 1: High user value ---
    {
        "parent_id": "lov:sak10§4-3",
        "law": "sak10",
        "section": "4-3",
        "chapter": "kap:sak10-4",
        "mapping_file": "sak10_4_3_bokstav_mapping.yaml",
        "labels": _SAK10_43_BOKSTAV_LABELS,
        "keywords": _SAK10_43_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:sak10§8-1",
        "law": "sak10",
        "section": "8-1",
        "chapter": "kap:sak10-8",
        "mapping_file": "sak10_8_1_bokstav_mapping.yaml",
        "labels": _SAK10_81_BOKSTAV_LABELS,
        "keywords": _SAK10_81_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:sak10§5-4",
        "law": "sak10",
        "section": "5-4",
        "chapter": "kap:sak10-5",
        "mapping_file": "sak10_5_4_bokstav_mapping.yaml",
        "labels": _SAK10_54_BOKSTAV_LABELS,
        "keywords": _SAK10_54_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    # --- Phase 2: Medium user value ---
    {
        "parent_id": "lov:sak10§10-1",
        "law": "sak10",
        "section": "10-1",
        "chapter": "kap:sak10-10",
        "mapping_file": "sak10_10_1_bokstav_mapping.yaml",
        "labels": _SAK10_101_BOKSTAV_LABELS,
        "keywords": _SAK10_101_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:sak10§16-1",
        "law": "sak10",
        "section": "16-1",
        "chapter": "kap:sak10-16",
        "mapping_file": "sak10_16_1_bokstav_mapping.yaml",
        "labels": _SAK10_161_BOKSTAV_LABELS,
        "keywords": _SAK10_161_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:sak10§13-5",
        "law": "sak10",
        "section": "13-5",
        "chapter": "kap:sak10-13",
        "mapping_file": "sak10_13_5_bokstav_mapping.yaml",
        "labels": _SAK10_135_BOKSTAV_LABELS,
        "keywords": _SAK10_135_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:sak10§12-3",
        "law": "sak10",
        "section": "12-3",
        "chapter": "kap:sak10-12",
        "mapping_file": "sak10_12_3_bokstav_mapping.yaml",
        "labels": _SAK10_123_BOKSTAV_LABELS,
        "keywords": _SAK10_123_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:sak10§11-1",
        "law": "sak10",
        "section": "11-1",
        "chapter": "kap:sak10-11",
        "mapping_file": "sak10_11_1_bokstav_mapping.yaml",
        "labels": _SAK10_111_BOKSTAV_LABELS,
        "keywords": _SAK10_111_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    # --- TEK17 ---
    {
        "parent_id": "lov:tek17§1-2",
        "law": "tek17",
        "section": "1-2",
        "chapter": "kap:tek17-1",
        "mapping_file": "tek17_1_2_bokstav_mapping.yaml",
        "labels": _TEK17_12_BOKSTAV_LABELS,
        "keywords": _TEK17_12_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:tek17§1-3",
        "law": "tek17",
        "section": "1-3",
        "chapter": "kap:tek17-1",
        "mapping_file": "tek17_1_3_bokstav_mapping.yaml",
        "labels": _TEK17_13_BOKSTAV_LABELS,
        "keywords": _TEK17_13_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:tek17§7-2",
        "law": "tek17",
        "section": "7-2",
        "chapter": "kap:tek17-7",
        "mapping_file": "tek17_7_2_bokstav_mapping.yaml",
        "labels": _TEK17_72_BOKSTAV_LABELS,
        "keywords": _TEK17_72_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:tek17§7-3",
        "law": "tek17",
        "section": "7-3",
        "chapter": "kap:tek17-7",
        "mapping_file": "tek17_7_3_bokstav_mapping.yaml",
        "labels": _TEK17_73_BOKSTAV_LABELS,
        "keywords": _TEK17_73_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:tek17§11-8",
        "law": "tek17",
        "section": "11-8",
        "chapter": "kap:tek17-11",
        "mapping_file": "tek17_11_8_bokstav_mapping.yaml",
        "labels": _TEK17_118_BOKSTAV_LABELS,
        "keywords": _TEK17_118_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:tek17§11-12",
        "law": "tek17",
        "section": "11-12",
        "chapter": "kap:tek17-11",
        "mapping_file": "tek17_11_12_bokstav_mapping.yaml",
        "labels": _TEK17_1112_BOKSTAV_LABELS,
        "keywords": _TEK17_1112_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:tek17§11-17",
        "law": "tek17",
        "section": "11-17",
        "chapter": "kap:tek17-11",
        "mapping_file": "tek17_11_17_bokstav_mapping.yaml",
        "labels": _TEK17_1117_BOKSTAV_LABELS,
        "keywords": _TEK17_1117_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:tek17§12-6",
        "law": "tek17",
        "section": "12-6",
        "chapter": "kap:tek17-12",
        "mapping_file": "tek17_12_6_bokstav_mapping.yaml",
        "labels": _TEK17_126_BOKSTAV_LABELS,
        "keywords": _TEK17_126_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    # --- Phase 4: High impact (>10k tegn OG >5 docs) ---
    {
        "parent_id": "lov:sak10§7-1",
        "law": "sak10",
        "section": "7-1",
        "chapter": "kap:sak10-7",
        "mapping_file": "sak10_7_1_bokstav_mapping.yaml",
        "labels": _SAK10_71_BOKSTAV_LABELS,
        "keywords": _SAK10_71_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:sak10§2-1",
        "law": "sak10",
        "section": "2-1",
        "chapter": "kap:sak10-2",
        "mapping_file": "sak10_2_1_bokstav_mapping.yaml",
        "labels": _SAK10_21_BOKSTAV_LABELS,
        "keywords": _SAK10_21_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:sak10§3-1",
        "law": "sak10",
        "section": "3-1",
        "chapter": "kap:sak10-3",
        "mapping_file": "sak10_3_1_bokstav_mapping.yaml",
        "labels": _SAK10_31_BOKSTAV_LABELS,
        "keywords": _SAK10_31_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:sak10§4-2",
        "law": "sak10",
        "section": "4-2",
        "chapter": "kap:sak10-4",
        "mapping_file": "sak10_4_2_bokstav_mapping.yaml",
        "labels": _SAK10_42_BOKSTAV_LABELS,
        "keywords": _SAK10_42_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:sak10§14-2",
        "law": "sak10",
        "section": "14-2",
        "chapter": "kap:sak10-14",
        "mapping_file": "sak10_14_2_bokstav_mapping.yaml",
        "labels": _SAK10_142_BOKSTAV_LABELS,
        "keywords": _SAK10_142_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:tek17§11-6",
        "law": "tek17",
        "section": "11-6",
        "chapter": "kap:tek17-11",
        "mapping_file": "tek17_11_6_bokstav_mapping.yaml",
        "labels": _TEK17_116_BOKSTAV_LABELS,
        "keywords": _TEK17_116_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    # --- Phase 5: Large files, few docs (>15k tegn, 0-2 docs) ---
    {
        "parent_id": "lov:tek17§7-4",
        "law": "tek17",
        "section": "7-4",
        "chapter": "kap:tek17-7",
        "mapping_file": "tek17_7_4_bokstav_mapping.yaml",
        "labels": _TEK17_74_BOKSTAV_LABELS,
        "keywords": _TEK17_74_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    # --- Phase 6: Medium impact (8-14k chars) ---
    {
        "parent_id": "lov:tek17§2-2",
        "law": "tek17",
        "section": "2-2",
        "chapter": "kap:tek17-2",
        "mapping_file": "tek17_2_2_bokstav_mapping.yaml",
        "labels": _TEK17_22_BOKSTAV_LABELS,
        "keywords": _TEK17_22_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:sak10§12-2",
        "law": "sak10",
        "section": "12-2",
        "chapter": "kap:sak10-12",
        "mapping_file": "sak10_12_2_bokstav_mapping.yaml",
        "labels": _SAK10_122_BOKSTAV_LABELS,
        "keywords": _SAK10_122_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:sak10§6-4",
        "law": "sak10",
        "section": "6-4",
        "chapter": "kap:sak10-6",
        "mapping_file": "sak10_6_4_bokstav_mapping.yaml",
        "labels": _SAK10_64_BOKSTAV_LABELS,
        "keywords": _SAK10_64_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:sak10§6-3",
        "law": "sak10",
        "section": "6-3",
        "chapter": "kap:sak10-6",
        "mapping_file": "sak10_6_3_bokstav_mapping.yaml",
        "labels": _SAK10_63_BOKSTAV_LABELS,
        "keywords": _SAK10_63_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:sak10§13-6",
        "law": "sak10",
        "section": "13-6",
        "chapter": "kap:sak10-13",
        "mapping_file": "sak10_13_6_bokstav_mapping.yaml",
        "labels": _SAK10_136_BOKSTAV_LABELS,
        "keywords": _SAK10_136_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:sak10§3-2",
        "law": "sak10",
        "section": "3-2",
        "chapter": "kap:sak10-3",
        "mapping_file": "sak10_3_2_bokstav_mapping.yaml",
        "labels": _SAK10_32_BOKSTAV_LABELS,
        "keywords": _SAK10_32_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:sak10§19-3",
        "law": "sak10",
        "section": "19-3",
        "chapter": "kap:sak10-19",
        "mapping_file": "sak10_19_3_bokstav_mapping.yaml",
        "labels": _SAK10_193_BOKSTAV_LABELS,
        "keywords": _SAK10_193_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:sak10§11-3",
        "law": "sak10",
        "section": "11-3",
        "chapter": "kap:sak10-11",
        "mapping_file": "sak10_11_3_bokstav_mapping.yaml",
        "labels": _SAK10_113_BOKSTAV_LABELS,
        "keywords": _SAK10_113_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:sak10§7-2",
        "law": "sak10",
        "section": "7-2",
        "chapter": "kap:sak10-7",
        "mapping_file": "sak10_7_2_bokstav_mapping.yaml",
        "labels": _SAK10_72_BOKSTAV_LABELS,
        "keywords": _SAK10_72_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:tek17§11-13",
        "law": "tek17",
        "section": "11-13",
        "chapter": "kap:tek17-11",
        "mapping_file": "tek17_11_13_bokstav_mapping.yaml",
        "labels": _TEK17_1113_BOKSTAV_LABELS,
        "keywords": _TEK17_1113_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:tek17§11-9",
        "law": "tek17",
        "section": "11-9",
        "chapter": "kap:tek17-11",
        "mapping_file": "tek17_11_9_bokstav_mapping.yaml",
        "labels": _TEK17_119_BOKSTAV_LABELS,
        "keywords": _TEK17_119_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:tek17§11-14",
        "law": "tek17",
        "section": "11-14",
        "chapter": "kap:tek17-11",
        "mapping_file": "tek17_11_14_bokstav_mapping.yaml",
        "labels": _TEK17_1114_BOKSTAV_LABELS,
        "keywords": _TEK17_1114_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:tek17§15-8",
        "law": "tek17",
        "section": "15-8",
        "chapter": "kap:tek17-15",
        "mapping_file": "tek17_15_8_bokstav_mapping.yaml",
        "labels": _TEK17_158_BOKSTAV_LABELS,
        "keywords": _TEK17_158_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
    {
        "parent_id": "lov:tek17§5-4",
        "law": "tek17",
        "section": "5-4",
        "chapter": "kap:tek17-5",
        "mapping_file": "tek17_5_4_bokstav_mapping.yaml",
        "labels": _TEK17_54_BOKSTAV_LABELS,
        "keywords": _TEK17_54_BOKSTAV_KEYWORDS,
        "sub_labels": {},
        "sub_keywords": {},
    },
]


def _inject_single_bokstav_config(
    config: dict, nodes: dict, edges_by_doc: dict, paragraph_index: dict
) -> int:
    """Inject bokstav sub-nodes for a single section config.

    Returns number of sub-node edges created.
    """
    parent_id = config["parent_id"]
    law = config["law"]
    section = config["section"]
    chapter = config["chapter"]
    labels = config["labels"]
    keywords = config["keywords"]
    sub_labels_map = config.get("sub_labels", {})
    sub_keywords_map = config.get("sub_keywords", {})

    # Load mapping file
    mapping_path = DATA_DIR / config["mapping_file"]
    if not mapping_path.exists():
        print(f"  WARN: {config['mapping_file']} not found, skipping {parent_id} sub-nodes",
              file=sys.stderr)
        return 0

    with open(mapping_path, "r", encoding="utf-8") as f:
        mapping = yaml.safe_load(f) or {}

    parent_node = nodes.get(parent_id)
    if not parent_node:
        print(f"  WARN: {parent_id} node not found, skipping sub-nodes",
              file=sys.stderr)
        return 0

    law_abbrev = {"pbl": "pbl.", "sak10": "SAK10", "tek17": "TEK17"}.get(law, law)

    # Create level-1 sub-nodes
    sub_node_ids = []
    for letter, label in labels.items():
        sub_id = f"{parent_id}-{letter}"
        sub_node_ids.append(sub_id)
        nodes[sub_id] = {
            "id": sub_id,
            "type": "law_section_sub",
            "law": law,
            "section": section,
            "bokstav": letter,
            "parent": parent_id,
            "label": (f"{law_abbrev} § {section} (generell)"
                      if letter == "gen"
                      else f"{law_abbrev} § {section} {letter}"
                      if letter.startswith("ledd")
                      else f"{law_abbrev} § {section} bokstav {letter}"),
            "title": label,
            "chapter": chapter,
            "keywords": keywords.get(letter, []),
            "has_documents": False,
        }

    # Create level-2 sub-nodes (e.g., bokstav a → a:oppforing, a:tilbygg)
    all_level2_ids = []
    for bokstav_key, sub_labels in sub_labels_map.items():
        bokstav_parent_id = f"{parent_id}-{bokstav_key}"
        level2_ids = []
        sub_kws = sub_keywords_map.get(bokstav_key, {})
        for sub_key, sub_label in sub_labels.items():
            sub_id = f"{parent_id}-{bokstav_key}-{sub_key}"
            level2_ids.append(sub_id)
            all_level2_ids.append(sub_id)
            nodes[sub_id] = {
                "id": sub_id,
                "type": "law_section_sub",
                "law": law,
                "section": section,
                "bokstav": bokstav_key,
                "sub_category": sub_key,
                "parent": bokstav_parent_id,
                "label": f"{law_abbrev} § {section} {bokstav_key} — {sub_label}",
                "title": sub_label,
                "chapter": chapter,
                "keywords": sub_kws.get(sub_key, []),
                "has_documents": False,
            }
        if bokstav_parent_id in nodes:
            nodes[bokstav_parent_id]["sub_nodes"] = sorted(level2_ids)

    # Update parent node with sub-node list
    parent_node["sub_nodes"] = sorted(sub_node_ids)

    # Link documents to sub-nodes
    edges_created = 0
    for doc_id, letters in mapping.items():
        if not isinstance(letters, list):
            letters = [letters]

        edge = edges_by_doc.get(doc_id)
        if not edge:
            continue

        # Find relation type from parent section entry
        relation = "tolker"  # default
        for sec in edge.get("sections", []):
            sec_id = sec["id"] if isinstance(sec, dict) else sec
            if sec_id == parent_id:
                relation = sec.get("relation", "tolker") if isinstance(sec, dict) else "tolker"
                break

        existing_ids = {(s["id"] if isinstance(s, dict) else s) for s in edge.get("sections", [])}

        for letter_entry in letters:
            letter_entry = str(letter_entry)

            # Parse "X:sub_category" format for level-2 sub-nodes
            if ":" in letter_entry:
                bokstav_key, sub_cat = letter_entry.split(":", 1)
                bokstav_parent = f"{parent_id}-{bokstav_key}"
                targets = [bokstav_parent, f"{parent_id}-{bokstav_key}-{sub_cat}"]
            else:
                targets = [f"{parent_id}-{letter_entry}"]

            for sub_id in targets:
                if sub_id not in nodes:
                    continue

                if sub_id not in existing_ids:
                    edge["sections"].append({"id": sub_id, "relation": relation})
                    existing_ids.add(sub_id)
                    edges_created += 1

                # Update paragraph_index
                paragraph_index.setdefault(sub_id, [])
                if doc_id not in paragraph_index[sub_id]:
                    paragraph_index[sub_id].append(doc_id)

                # Mark sub-node as having documents
                nodes[sub_id]["has_documents"] = True

    # Sort paragraph_index entries
    all_ids = sub_node_ids + all_level2_ids
    for sub_id in all_ids:
        if sub_id in paragraph_index:
            paragraph_index[sub_id] = sorted(set(paragraph_index[sub_id]))

    # Stats
    sub_with_docs = sum(1 for sid in sub_node_ids if nodes[sid].get("has_documents"))
    level2_with_docs = sum(1 for sid in all_level2_ids if nodes[sid].get("has_documents"))
    section_label = f"§{section}"
    print(f"  {section_label} bokstav sub-nodes: {len(sub_node_ids)} created, "
          f"{sub_with_docs} with documents, {edges_created} edges added")
    if all_level2_ids:
        print(f"  {section_label} level-2 sub-nodes: {len(all_level2_ids)} created, "
              f"{level2_with_docs} with documents")

    return edges_created


def inject_bokstav_subnodes(
    nodes: dict, hyperedges: list, paragraph_index: dict
) -> int:
    """Create bokstav sub-nodes for all configured sections.

    Iterates over _BOKSTAV_CONFIGS and creates sub-nodes for each.
    Returns total number of sub-node edges created.
    """
    # Build edges-by-doc index (shared across configs)
    edges_by_doc = {}
    for edge in hyperedges:
        edges_by_doc[edge["document"]] = edge

    total_edges = 0
    for config in _BOKSTAV_CONFIGS:
        total_edges += _inject_single_bokstav_config(
            config, nodes, edges_by_doc, paragraph_index
        )

    return total_edges


# --- Veiledning splitting for SAK10 §4-1 ---

# Section boundary markers in sak10-4-1.md
# Each entry: (bokstav_key, start_pattern, parent_sub_node)
_VEIL_41_SECTIONS = [
    # Main bokstav boundaries (detected by forskrift text lines)
    ("intro", None, "lov:sak10§4-1"),  # From start to first bokstav
    ("a", r"^a\.\s+Frittliggende bygning", "lov:sak10§4-1-a"),
    ("b", r"^b\.\s+Tilbygg", "lov:sak10§4-1-b"),  # actually starts at "## Tillatt bruk" section
    ("c", r"^c\.\s+Frittliggende byggverk", "lov:sak10§4-1-c"),
    ("d", r"^d\.\s+Terrasser? ", "lov:sak10§4-1-d"),
    ("e", r"^e\.\s+Følgende", "lov:sak10§4-1-e"),
    ("f", r"^f\.\s+Følgende", "lov:sak10§4-1-f"),
]

# Sub-items within bokstav e and f
_VEIL_41_E_ITEMS = [
    ("e1", r"^1\.\s+ikke-bærende", "Ikke-bærende vegg innenfor branncelle/lydområde"),
    ("e2", r"^2\.\s+reparasjon", "Reparasjon av bygningstekniske installasjoner"),
    ("e3", r"^3\.\s+installering.*våtrom", "Installering/endring/reparasjon av våtrom"),
    ("e4", r"^4\.\s+installering.*enkle", "Enkle installasjoner (solenergianlegg, vann/avløp)"),
    ("e5", r"^5\.\s+installering.*ildsted", "Installering/endring/reparasjon av ildsted"),
]

_VEIL_41_F_ITEMS = [
    ("f1", r"^1\.\s+levegg.*1,8.*10,0", "Levegg ≤ 1,8m / ≤ 10m (≥ 1,0m fra nabogrense)"),
    ("f2", r"^2\.\s+levegg.*1,8.*5,0", "Levegg ≤ 1,8m / ≤ 5m (inntil nabogrense)"),
    ("f3", r"^3\.\s+innhegning", "Innhegning mot veg ≤ 1,5m"),
    ("f4", r"^4\.\s+skilt", "Skilt/reklameinnretning ≤ 3,0 m²"),
    ("f5", r"^5\.\s+småcellebasestasjon", "Antenne/parabolantenne/småcellebasestasjon"),
    ("f6", r"^6\.\s+mindre forstøtningsmur", "Forstøtningsmur"),
    ("f7", r"^7\.\s+mindre fylling", "Fylling/planering av terreng"),
    ("f8", r"^8\.\s+graving for kabler", "Graving for kabler"),
    ("f9", r"^9\.\s+lokal drenering", "Lokal drenering, rør-/ledningsbrudd"),
    ("f10", r"^10\.\s+intern veg", "Intern veg og biloppstillingsplasser"),
]

_VEIL_41_BOKSTAV_LABELS = {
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


def _find_line_index(lines: list[str], pattern: str, start: int = 0) -> int | None:
    """Find the first line matching pattern (case-insensitive) from start index."""
    pat = re.compile(pattern, re.IGNORECASE)
    for i in range(start, len(lines)):
        if pat.search(lines[i]):
            return i
    return None


def split_veiledning_41(nodes: dict, hyperedges: list, paragraph_index: dict) -> int:
    """Split the SAK10 §4-1 guidance file into per-bokstav document nodes.

    Replaces the single data:dibk-veil-sak10-4-1 node with 18-20 smaller
    nodes, each linked to the appropriate bokstav sub-node.

    Returns the number of new guidance nodes created.
    """
    veil_path = DATA_DIR / "veileder" / "sak10" / "sak10-4-1.md"
    if not veil_path.exists():
        print("  WARN: sak10-4-1.md not found, skipping veiledning split",
              file=sys.stderr)
        return 0

    original_id = "data:dibk-veil-sak10-4-1"
    source_url = "https://www.dibk.no/regelverk/sak/2/4/4-1"
    content_path = str(veil_path.relative_to(BASE_DIR))

    # Read and parse the file
    text = veil_path.read_text(encoding="utf-8")
    fm_end = RE_FRONTMATTER_END.search(text, 4)
    body = text[fm_end.end():] if fm_end else text
    lines = body.split("\n")

    # Find main bokstav boundaries
    boundaries: list[tuple[str, int, str]] = []  # (key, line_idx, parent_node)

    for key, pattern, parent in _VEIL_41_SECTIONS:
        if pattern is None:
            boundaries.append((key, 0, parent))
            continue
        idx = _find_line_index(lines, pattern)
        if idx is not None:
            boundaries.append((key, idx, parent))
        else:
            print(f"  WARN: Could not find boundary for bokstav {key} in sak10-4-1.md",
                  file=sys.stderr)

    # Sort by line index
    boundaries.sort(key=lambda x: x[1])

    # Find sub-items within e and f sections
    e_start = None
    f_start = None
    e_end = None
    f_end = None

    for i, (key, idx, _) in enumerate(boundaries):
        if key == "e":
            e_start = idx
            # e ends at start of f
            for j in range(i + 1, len(boundaries)):
                if boundaries[j][0] == "f":
                    e_end = boundaries[j][1]
                    break
        elif key == "f":
            f_start = idx
            # f ends at "Veiledning til andre ledd" or end of file
            ledd2_idx = _find_line_index(lines, r"^Veiledning til andre ledd", idx)
            f_end = ledd2_idx if ledd2_idx else len(lines)

    # Build sub-item boundaries for e
    e_sub_boundaries: list[tuple[str, int, str]] = []
    if e_start is not None and e_end is not None:
        for key, pattern, label in _VEIL_41_E_ITEMS:
            idx = _find_line_index(lines, pattern, e_start)
            if idx is not None and idx < e_end:
                e_sub_boundaries.append((key, idx, "lov:sak10§4-1-e"))
        e_sub_boundaries.sort(key=lambda x: x[1])

    # Build sub-item boundaries for f
    f_sub_boundaries: list[tuple[str, int, str]] = []
    if f_start is not None and f_end is not None:
        for key, pattern, label in _VEIL_41_F_ITEMS:
            idx = _find_line_index(lines, pattern, f_start)
            if idx is not None and idx < f_end:
                f_sub_boundaries.append((key, idx, "lov:sak10§4-1-f"))
        f_sub_boundaries.sort(key=lambda x: x[1])

    # Build all sections to extract
    # Format: (node_key, start_line, end_line, parent_section_id)
    sections_to_create: list[tuple[str, int, int, str]] = []

    for i, (key, idx, parent) in enumerate(boundaries):
        if key in ("e", "f"):
            # These are split into sub-items, skip the parent range
            continue
        # End is start of next boundary
        if i + 1 < len(boundaries):
            end = boundaries[i + 1][1]
        else:
            end = len(lines)
        sections_to_create.append((key, idx, end, parent))

    # Add e sub-items
    for i, (key, idx, parent) in enumerate(e_sub_boundaries):
        if i + 1 < len(e_sub_boundaries):
            end = e_sub_boundaries[i + 1][1]
        else:
            end = e_end or len(lines)
        sections_to_create.append((key, idx, end, parent))

    # Add f sub-items
    for i, (key, idx, parent) in enumerate(f_sub_boundaries):
        if i + 1 < len(f_sub_boundaries):
            end = f_sub_boundaries[i + 1][1]
        else:
            end = f_end or len(lines)
        sections_to_create.append((key, idx, end, parent))

    # Add ledd 2-4 section (after f ends)
    ledd2_idx = _find_line_index(lines, r"^Veiledning til andre ledd")
    if ledd2_idx is not None:
        sections_to_create.append(("ledd2-4", ledd2_idx, len(lines), "lov:sak10§4-1"))

    # Remove original node, its hyperedge, and stale paragraph_index entries
    if original_id in nodes:
        del nodes[original_id]
    original_edge_id = "he:data:dibk-veil-sak10-4-1"
    hyperedges[:] = [e for e in hyperedges if e["id"] != original_edge_id]
    for sec_id, doc_list in paragraph_index.items():
        if original_id in doc_list:
            doc_list.remove(original_id)

    # Create new nodes and edges
    created = 0
    for key, start, end, parent_id in sections_to_create:
        section_text = "\n".join(lines[start:end]).strip()
        if not section_text:
            continue

        node_id = f"data:dibk-veil-sak10-4-1-{key}"
        label_suffix = _VEIL_41_BOKSTAV_LABELS.get(key, key)
        label = f"DiBK veiledning SAK10 §4-1 {key}: {label_suffix}"

        # Clean text for snippet
        clean = re.sub(r'[#*_\[\]()>`]', '', section_text)
        clean = re.sub(r'\s+', ' ', clean).strip()
        snippet = smart_snippet(clean)

        nodes[node_id] = {
            "id": node_id,
            "type": "guidance",
            "label": label,
            "source": source_url,
            "date": "2026-03-16",
            "status": "",
            "text_snippet": snippet,
            "content_path": content_path,
        }

        # Create hyperedge linking to parent section
        edge = {
            "id": f"he:{node_id}",
            "document": node_id,
            "sections": [{"id": parent_id, "relation": "veileder"}],
            "themes": [],
            "concepts": [],
        }
        hyperedges.append(edge)

        # Update paragraph index
        if parent_id not in paragraph_index:
            paragraph_index[parent_id] = []
        paragraph_index[parent_id].append(node_id)

        created += 1

    print(f"  Veiledning §4-1 split: {created} guidance nodes created "
          f"(replaced single node)")
    return created


# --- Generalized veiledning splitting for SAK10/TEK17 ---

_LEDD_MAP = {
    "første": 1, "andre": 2, "annet": 2, "tredje": 3, "fjerde": 4,
    "femte": 5, "sjette": 6, "syvende": 7, "sjuende": 7, "åttende": 8,
    "niende": 9,
}


def _find_veil_boundaries(lines: list[str]) -> list[tuple[str, int]]:
    """Find all Veiledning/Innledning section boundaries in a veiledning file.

    Returns list of (key, line_index) tuples. Key examples:
    - "intro": Innledning section
    - "ledd1": Veiledning til første ledd (no bokstav)
    - "a": Veiledning til [any ledd] bokstav a (first-ledd assumed)
    - "ledd2-a": Veiledning til andre ledd bokstav a
    - "a-nr1": Veiledning til bokstav a nr. 1
    """
    boundaries: list[tuple[str, int]] = []

    for i, line in enumerate(lines):
        s = line.strip()

        # Innledning section
        if s.startswith("Innledning til veiledning"):
            boundaries.append(("intro", i))
            continue

        # "Veiledning til bestemmelsen" — general intro
        if re.match(r"^Veiledning til bestemmelsen\s*$", s, re.IGNORECASE):
            boundaries.append(("intro", i))
            continue

        # "Veiledning til Nth og Mth ledd" (compound, e.g. "andre og tredje ledd")
        m_compound = re.match(
            r"^Veiledning til\s+"
            r"(første|andre|annet|tredje|fjerde|femte|sjette|syvende|sjuende|åttende|niende)\s+og\s+"
            r"(første|andre|annet|tredje|fjerde|femte|sjette|syvende|sjuende|åttende|niende)\s+ledd\s*$",
            s, re.IGNORECASE,
        )
        if m_compound:
            n1 = _LEDD_MAP.get(m_compound.group(1).lower(), 0)
            n2 = _LEDD_MAP.get(m_compound.group(2).lower(), 0)
            key = f"ledd{n1}-{n2}"
            boundaries.append((key, i))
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
            # Also match "Veiledning til bokstav X [nr. N]" (no ledd prefix)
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
            # Bokstav in non-first ledd gets a "leddN-" prefix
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


# Veiledning split configs — per-paragraph instructions
# Each entry describes how to split a veiledning file into per-section nodes.
# "labels": maps section key → human-readable label for the guidance node
# "key_to_subnode": maps section key → sub-node ID to link to
#   (if omitted, derived automatically: single letter → {parent_id}-{letter},
#    otherwise → {parent_id})
_VEILEDNING_SPLIT_CONFIGS = [
    # --- SAK10 §4-3: Unntak etter andre lover ---
    {
        "parent_id": "lov:sak10§4-3",
        "law": "sak10",
        "section": "4-3",
        "source_url": "https://www.dibk.no/regelverk/sak/2/4/4-3",
        "labels": {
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
        },
    },
    # --- SAK10 §8-1: Ferdigstillelse ---
    {
        "parent_id": "lov:sak10§8-1",
        "law": "sak10",
        "section": "8-1",
        "source_url": "https://www.dibk.no/regelverk/sak/2/8/8-1",
        "labels": {
            "intro": "Innledning — ferdigstillelse av tiltak",
            "ledd1": "Første ledd — ferdigattest, unntak a-c",
            "ledd2": "Andre ledd — driftsfase dokumentasjon",
            "ledd3": "Tredje ledd — midlertidig brukstillatelse",
            "ledd4": "Fjerde ledd — gjennomføringsplan",
            "ledd5": "Femte ledd — justeringer, oppdaterte tegninger",
            "ledd6": "Sjette ledd — ferdigattest eldre byggesaker (1998-2010)",
        },
    },
    # --- SAK10 §5-4: Søknadsdokumentasjon ---
    {
        "parent_id": "lov:sak10§5-4",
        "law": "sak10",
        "section": "5-4",
        "source_url": "https://www.dibk.no/regelverk/sak/2/5/5-4",
        "labels": {
            "intro": "Innledning — søknadsopplysninger",
            "ledd1": "Første ledd — generelt om krav til opplysninger",
            "ledd2": "Andre ledd — midlertidige tiltak",
            "a": "Tiltakshaver",
            "b": "Eiendom og eksisterende bebyggelse",
            "c": "Beskrivelse av tiltakets art",
            "d": "Størrelse og grad av utnytting",
            "e": "Plangrunnlag og § 1-8",
            "f": "Universell utforming og arkitektonisk utforming",
            "g": "Sikkerhet mot natur-/miljøfare",
            "h": "Konsekvensanalyse (TEK17 § 9-4)",
            "i": "Minsteavstand til bebyggelse/kraftlinjer/veg/VA",
            "j": "Atkomst, vann, avløp, overvann, fjernvarme",
            "k": "Dispensasjon",
            "l": "Forhåndskonferanse",
            "m": "Tegninger og situasjonsplan",
            "n": "Nabovarsling og nabomerknader",
            "o": "Andre myndigheter",
            "p": "Gjennomføringsplan",
            "q": "Erklæringer om ansvarsrett",
            "ledd4": "Fjerde ledd — rammetillatelse unntak",
            "ledd4-a": "Universell utforming ved rammetillatelse",
            "ledd4-b": "Naturfare ved rammetillatelse",
            "ledd4-c": "Infrastruktur ved rammetillatelse",
            "ledd4-d": "Andre myndigheter ved rammetillatelse",
            "ledd4-e": "Ansvarsrett ved rammetillatelse",
        },
    },
    # --- SAK10 §10-1: Kvalitetssikringsrutiner ---
    {
        "parent_id": "lov:sak10§10-1",
        "law": "sak10",
        "section": "10-1",
        "source_url": "https://www.dibk.no/regelverk/sak/3/10/10-1",
        "labels": {
            "intro": "Innledning — kvalitetssikringsrutiner",
            "ledd1": "Første ledd — KS-rutiner for ansvarsrett",
            "a": "Identifisere og dokumentere oppfyllelse av krav",
            "b": "Plikter og oppgaver etter ansvar/funksjon",
            "c": "Styring av underleverandører",
            "d": "Identifisere, behandle og lukke avvik",
        },
    },
    # --- SAK10 §16-1: Overtredelsesgebyr ---
    {
        "parent_id": "lov:sak10§16-1",
        "law": "sak10",
        "section": "16-1",
        "source_url": "https://www.dibk.no/regelverk/sak/4/16/16-1",
        "labels": {
            "intro": "Innledning — overtredelsesgebyr",
            "ledd1": "Første ledd — gebyrrammer",
            "a": "Tiltak uten tillatelse",
            "a-nr1": "Uten tillatelse, vesentlig i samsvar (10k kr)",
            "a-nr2": "Uten tillatelse, ikke i samsvar (50k kr)",
            "a-nr3": "Uten tillatelse, alvorlig skade (200k kr)",
            "b": "Ulovlig bruk",
            "b-nr1": "Ulovlig bruk, vesentlig i samsvar (10k kr)",
            "b-nr2": "Ulovlig bruk, fare (50k kr)",
            "b-nr3": "Ulovlig bruk, alvorlig skade (200k kr)",
            "c": "Prosjektering/utførelse i strid",
            "c-nr1": "Mindre avvik (10k kr)",
            "c-nr2": "Avvik, fare (50k kr)",
            "c-nr3": "Alvorlig avvik (200k kr)",
            "d": "Tiltak uten ansvarlig foretak",
            "e": "Uavhengig kontroll — svikt",
            "f": "Unnlatt å etterkomme pålegg",
            "g": "I strid med plan",
            "h": "Uriktige/villedende opplysninger",
        },
    },
    # --- SAK10 §12-3: Ansvarlig prosjekterendes ansvar ---
    {
        "parent_id": "lov:sak10§12-3",
        "law": "sak10",
        "section": "12-3",
        "source_url": "https://www.dibk.no/regelverk/sak/3/12/12-3",
        "labels": {
            "intro": "Innledning — ansvarlig prosjekterendes ansvar",
            "a": "Kvalitetssikre prosjektering (TEK17 kap. 2)",
            "b": "Situasjonsplan og situasjonskart",
            "c": "Avfallsplan og miljøkartlegging",
            "d": "Varsle om sikringstiltak (§ 28-2)",
            "e": "Koordinere grensesnitt mot andre prosjekterende",
            "f": "Gjennomføringsplan, kontroll, samsvarserklæring",
            "g": "Underleverandør uten egen ansvarsrett",
            "h": "Melde endringer som medfører søknadsplikt",
            "i": "FDV-dokumentasjon (TEK17 kap. 4)",
            "j": "Lukke avvik, kontrollmerknad",
        },
    },
    # --- SAK10 §11-1: Kvalifikasjonskrav ---
    {
        "parent_id": "lov:sak10§11-1",
        "law": "sak10",
        "section": "11-1",
        "source_url": "https://www.dibk.no/regelverk/sak/3/11/11-1",
        "labels": {
            "intro": "Innledning — kvalifikasjonskrav",
            "ledd1": "Første ledd — ansvarsrett, kvalifikasjonskrav",
            "ledd2": "Andre ledd — sentral godkjenning, dokumentasjon a-c",
            "ledd3": "Tredje ledd — kommunens vurdering",
        },
    },
    # --- SAK10 §13-5: Godkjenningsområder ---
    # Consolidate 172 per-tiltaksklasse nodes → ~22 per-fagområde nodes.
    # Uses default veil_headers strategy (splits on "Veiledning til ..." headers)
    # then merges via merge_keys: ledd2-X → X (single letter for sub-node),
    # ledd3+ledd4 grouped into "utforende"/"kontrollerende" bulk nodes.
    {
        "parent_id": "lov:sak10§13-5",
        "law": "sak10",
        "section": "13-5",
        "source_url": "https://www.dibk.no/regelverk/sak/3/13/13-5",
        "merge_keys": {
            "intro": "intro",
            "ledd1": "soker",
            # Ledd 2 (prosjekterende) — one node per fagområde (a-r)
            "ledd2-a": "a", "ledd2-b": "b", "ledd2-c": "c", "ledd2-d": "d",
            "ledd2-e": "e", "ledd2-f": "f", "ledd2-g": "g", "ledd2-h": "h",
            "ledd2-i": "i", "ledd2-j": "j", "ledd2-k": "k", "ledd2-l": "l",
            "ledd2-m": "m", "ledd2-n": "n", "ledd2-o": "o", "ledd2-p": "p",
            "ledd2-q": "q", "ledd2-r": "r",
            # Ledd 3 (utførende) — all 20 fagområder into one bulk node
            "ledd3": "utforende",
            "ledd3-a": "utforende", "ledd3-b": "utforende",
            "ledd3-c": "utforende", "ledd3-d": "utforende",
            "ledd3-e": "utforende", "ledd3-f": "utforende",
            "ledd3-g": "utforende", "ledd3-h": "utforende",
            "ledd3-i": "utforende", "ledd3-j": "utforende",
            "ledd3-k": "utforende", "ledd3-l": "utforende",
            "ledd3-m": "utforende", "ledd3-n": "utforende",
            "ledd3-o": "utforende", "ledd3-p": "utforende",
            "ledd3-q": "utforende", "ledd3-r": "utforende",
            "ledd3-s": "utforende", "ledd3-t": "utforende",
            # Ledd 4 (kontrollerende) — all 7 fagområder into one bulk node
            "ledd4": "kontrollerende",
            "ledd4-a": "kontrollerende", "ledd4-b": "kontrollerende",
            "ledd4-c": "kontrollerende", "ledd4-d": "kontrollerende",
            "ledd4-e": "kontrollerende", "ledd4-f": "kontrollerende",
            "ledd4-g": "kontrollerende",
        },
        "labels": {
            "intro": "Innledning — godkjenningsområder sentral godkjenning",
            "soker": "Søker — tiltaksklasse 1-3",
            "a": "Prosjekterende — a. Arkitektur",
            "b": "Prosjekterende — b. Veg, utearealer og landskapsutforming",
            "c": "Prosjekterende — c. Oppmålingsteknisk prosjektering",
            "d": "Prosjekterende — d. Brannkonsept",
            "e": "Prosjekterende — e. Geoteknikk",
            "f": "Prosjekterende — f. Konstruksjonssikkerhet",
            "g": "Prosjekterende — g. Bygningsfysikk",
            "h": "Prosjekterende — h. Sanitærinstallasjoner",
            "i": "Prosjekterende — i. Varme- og kuldeinstallasjoner",
            "j": "Prosjekterende — j. Slukkeinstallasjoner",
            "k": "Prosjekterende — k. Ventilasjon og klimainstallasjoner",
            "l": "Prosjekterende — l. Vannforsynings- og avløpsanlegg",
            "m": "Prosjekterende — m. Fjernvarmeanlegg",
            "n": "Prosjekterende — n. Løfteinnretninger",
            "o": "Prosjekterende — o. Lydforhold og vibrasjoner",
            "p": "Prosjekterende — p. Miljøsanering",
            "q": "Prosjekterende — q. Brannalarmanlegg",
            "r": "Prosjekterende — r. Ledesystem",
            "utforende": "Utførende — alle fagområder (a-t, tiltaksklasse 1-3)",
            "kontrollerende": "Kontrollerende — alle fagområder (a-g, tiltaksklasse 1-3)",
        },
    },
    # --- TEK17 §1-2: Forskriftens anvendelse på særskilte tiltak ---
    {
        "parent_id": "lov:tek17§1-2",
        "law": "tek17",
        "section": "1-2",
        "source_url": "https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/1/1-2",
        "labels": {
            "intro": "Innledning — forskriftens anvendelse",
            "ledd1": "Første ledd — driftsbygninger landbruk (a-g)",
            "ledd2": "Andre ledd — fritidsbolig/liten bolig (a-g)",
            "ledd3": "Tredje ledd — husvære seter/reindrift/skogsdrift",
            "ledd4": "Fjerde ledd — konstruksjoner og anlegg",
            "ledd5": "Femte ledd — midlertidige bygninger",
            "ledd6": "Sjette ledd — studentboliger unntak",
            "ledd7": "Sjuende ledd — andre studentboliger",
            "ledd8": "Åttende ledd — bruksendring tilleggsdel↔hoveddel",
            "ledd9": "Niende ledd — fritidsfartøy/husbåter",
        },
    },
    # --- TEK17 §1-3: Definisjoner ---
    {
        "parent_id": "lov:tek17§1-3",
        "law": "tek17",
        "section": "1-3",
        "source_url": "https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/1/1-3",
        "labels": {
            "ledd1": "Første ledd — oversikt definisjoner",
            "a": "Boenhet — definisjon",
            "b": "Byggverk — definisjon",
            "c": "Funksjonskrav — definisjon",
            "d": "Gangatkomst — definisjon",
            "e": "Hovedfunksjoner — definisjon",
            "f": "Inngangsparti — definisjon",
            "g": "Likeverdige standarder — definisjon",
            "h": "Mellometasje — definisjon",
            "i": "Opparbeidet uteareal — definisjon",
            "j": "Preakseptert ytelse — definisjon",
            "k": "Produksjonsunderlag — definisjon",
            "l": "Rom for varig opphold — definisjon",
            "m": "Trinnfri — definisjon",
            "n": "Ytelse — definisjon",
        },
    },
    # --- TEK17 §7-2: Sikkerhet mot flom og stormflo ---
    {
        "parent_id": "lov:tek17§7-2",
        "law": "tek17",
        "section": "7-2",
        "source_url": "https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/7/7-2",
        "labels": {
            "intro": "Innledning — flom og stormflo, sikkerhetsklasser",
            "ledd1": "Første ledd — nasjonal beredskap",
            "ledd2": "Andre ledd — sikkerhetsklasser F1/F2/F3",
            "ledd3": "Tredje ledd — stormflo",
            "ledd4": "Fjerde ledd — kartlegging/dokumentasjon",
            "ledd5": "Femte ledd — sikringstiltak generelt",
            "ledd5-a": "Femte ledd bokstav a — laveste gulvnivå",
            "ledd5-b": "Femte ledd bokstav b — ingen vesentlig skade",
        },
    },
    # --- TEK17 §7-3: Sikkerhet mot skred ---
    {
        "parent_id": "lov:tek17§7-3",
        "law": "tek17",
        "section": "7-3",
        "source_url": "https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/7/7-3",
        "labels": {
            "intro": "Innledning — skred, sikkerhetsklasser, kartlegging",
            "ledd1": "Første ledd — nasjonal beredskap",
            "ledd2": "Andre ledd — sikkerhetsklasser S1/S2/S3",
            "ledd3": "Tredje ledd — sikringstiltak",
            "ledd3-a": "Tredje ledd bokstav a — restskredfare",
            "ledd3-b": "Tredje ledd bokstav b — bygning tåler skredlast",
        },
    },
    # --- TEK17 §11-8: Brannceller (lettered headers) ---
    {
        "parent_id": "lov:tek17§11-8",
        "law": "tek17",
        "section": "11-8",
        "source_url": "https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/11/iii/11-8",
        "strategy": "headers",
        "header_level": 2,
        "header_filter": r"^[A-Z]\.",
        "labels": {
            "ledd1": "Første ledd — oppdeling i brannceller",
            "ledd2": "Andre ledd — areal/brannmotstand",
        },
    },
    # --- TEK17 §11-12: Tiltak rømning/redning ---
    {
        "parent_id": "lov:tek17§11-12",
        "law": "tek17",
        "section": "11-12",
        "source_url": "https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/11/iv/11-12",
        "labels": {
            "intro": "Innledning — aktive tiltak og standarder",
            "ledd1": "Første ledd — brannslokkeanlegg generelt",
            "a": "Brannslokkeanlegg RK4 med heis",
            "b": "Brannslokkeanlegg brannseksjon >1200m²",
            "c": "Brannslokkeanlegg overbygd gård",
            "ledd2": "Andre ledd — brannalarmanlegg",
            "ledd2-a": "Brannalarm — krav per brukstype",
            "ledd2-b": "Brannalarm — varsling/behovsmelding",
            "ledd3": "Tredje ledd — ledesystem",
            "ledd4": "Fjerde ledd — slokkeutstyr",
            "ledd5": "Femte ledd — stigeledning",
        },
    },
    # --- TEK17 §11-17: Tilrettelegging rednings-/slokkemannskap (lettered headers) ---
    {
        "parent_id": "lov:tek17§11-17",
        "law": "tek17",
        "section": "11-17",
        "source_url": "https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/11/v/11-17",
        "strategy": "headers",
        "header_level": 2,
        "header_filter": r"^[A-Z]\.",
        "labels": {
            "ledd1": "Første ledd — tilgjengelighet brannvesen",
            "ledd2": "Andre ledd — stigeadkomst",
        },
    },
    # --- TEK17 §12-6: Kommunikasjonsvei ---
    {
        "parent_id": "lov:tek17§12-6",
        "law": "tek17",
        "section": "12-6",
        "source_url": "https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/12/ii/12-6",
        "labels": {
            "ledd1": "Første ledd — sikker/brukbar ferdsel",
            "ledd2": "Andre ledd — orientering/skilting",
            "ledd3": "Tredje ledd — krav til trapp",
            "ledd4": "Fjerde ledd — krav til rampe",
            "ledd5-a": "Femte ledd bokstav a — trinnfritt",
            "ledd5-b": "Femte ledd bokstav b — heis",
            "ledd6-b": "Sjette ledd bokstav b — korridor bredde/takhøyde",
            "ledd6-c": "Sjette ledd bokstav c — luminanskontrast",
            "ledd6-d": "Sjette ledd bokstav d — håndlister trapp",
            "ledd6-e": "Sjette ledd bokstav e — markering trapp",
            "ledd6-f": "Sjette ledd bokstav f — rampe stigning",
            "ledd6-g": "Sjette ledd bokstav g — rampe håndlister",
            "ledd6-h": "Sjette ledd bokstav h — rampe markering",
        },
    },
    # --- Phase 4: SAK10 §7-1 Tidsfrister ---
    {
        "parent_id": "lov:sak10§7-1",
        "law": "sak10",
        "section": "7-1",
        "source_url": "https://www.dibk.no/regelverk/sak/2/7/7-1",
        "labels": {
            "intro": "Innledning — tidsfrister for saksbehandling",
            "a": "Forhåndskonferanse — 2 uker (5 dager ved skade)",
            "b": "Midlertidig brukstillatelse — 3 uker",
            "c": "Klagesak kommunal forberedelse — 8 uker",
            "d": "Klagesak klageinstans — 12 uker",
            "e": "Utsatt iverksetting — 6 uker",
            "f": "Refusjon — godkjenning og fastsetting — 6 uker",
        },
    },
    # --- Phase 4: SAK10 §2-1 Bruksendring ---
    {
        "parent_id": "lov:sak10§2-1",
        "law": "sak10",
        "section": "2-1",
        "source_url": "https://www.dibk.no/regelverk/sak/2/2/2-1",
        "labels": {
            "intro": "Innledning — varig og tidsbestemt bruksendring",
            "a": "Bruk til annet enn tillatelse/lovlig bruk",
            "b": "Endret bruk påvirker plan-/bygningslovens hensyn",
            "c": "Tilleggsdel til hoveddel eller omvendt",
        },
    },
    # --- Phase 4: SAK10 §3-1 Tiltak uten ansvarsrett ---
    {
        "parent_id": "lov:sak10§3-1",
        "law": "sak10",
        "section": "3-1",
        "source_url": "https://www.dibk.no/regelverk/sak/2/3/3-1",
        "labels": {
            "intro": "Innledning — mindre tiltak på bebygd eiendom",
            "a": "Tilbygg ≤ 50 m² BRA/BYA",
            "b": "Frittliggende bygning ≤ 70 m² (ikke beboelse)",
            "c": "Bruksendring tilleggsdel ↔ hoveddel innenfor bruksenhet",
            "d": "Skilt-/reklameinnretning ≤ 6,5 m²",
            "e": "Frittliggende boligbygning ≤ 30 m² BRA",
        },
    },
    # --- Phase 4: SAK10 §4-2 Unntak midlertidige tiltak ---
    {
        "parent_id": "lov:sak10§4-2",
        "law": "sak10",
        "section": "4-2",
        "source_url": "https://www.dibk.no/regelverk/sak/2/4/4-2",
        "labels": {
            "intro": "Innledning — unntak for plassering av midlertidige tiltak",
            "a": "Bygninger/konstruksjoner på bygge-/anleggstomt",
            "b": "Campingvogn/vinteropplag fritidsbåt — bebygd eiendom",
            "c": "Campingvogn på campingplass",
            "ledd2": "Andre ledd — materielle krav (§ 30-5)",
        },
    },
    # --- Phase 4: SAK10 §14-2 Uavhengig kontroll ---
    {
        "parent_id": "lov:sak10§14-2",
        "law": "sak10",
        "section": "14-2",
        "source_url": "https://www.dibk.no/regelverk/sak/4/14/14-2",
        "labels": {
            "intro": "Innledning — obligatorisk uavhengig kontroll",
            "ledd1": "Første ledd — fuktsikring våtrom og lufttetthet",
            "ledd2": "Andre ledd — kontroll tiltaksklasse 2 og 3",
            "a": "Bygningsfysikk — energi, lufttetthet, fuktsikring",
            "b": "Konstruksjonssikkerhet — hovedbæresystem",
            "c": "Geoteknikk — kategori og pålitelighetsklasse",
            "d": "Brannsikkerhet — konsept og verifikasjon",
            "ledd3": "Tredje ledd — standarder og forenkling",
            "ledd4": "Fjerde ledd — unntak boligbygning ≤ 30 m²",
        },
    },
    # --- Phase 4: TEK17 §11-6 Brannspredning mellom byggverk ---
    {
        "parent_id": "lov:tek17§11-6",
        "law": "tek17",
        "section": "11-6",
        "source_url": "https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/11/iii/11-6",
        "labels": {
            "ledd1": "Første ledd — formål, forebygging brannspredning",
            "ledd2": "Andre ledd — lave byggverk, 8 m avstand",
            "ledd3": "Tredje ledd — bruttoareal begrensning",
            "ledd4": "Fjerde ledd — høye byggverk, brannvegg",
            "ledd5": "Femte ledd — brannvegg spesifikasjoner",
            "ledd6": "Sjette ledd — særlig stor brannfare",
            "ledd7": "Sjuende ledd — campingplasser",
        },
    },
    # === Phase 5: Large files, few documents (>15k chars, 0-2 docs) ===
    # --- TEK17 §7-4: Fjellskred/flodbølge unntaksbestemmelse (19.6k, 0 docs) ---
    {
        "parent_id": "lov:tek17§7-4",
        "law": "tek17",
        "section": "7-4",
        "source_url": "https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/7/7-4",
        "labels": {
            "ledd1": "Første ledd — vilkår for utbygging i fareområde",
            "a": "Bokstav a — arealplan, alternative areal, samfunnsmessig betydning",
            "b": "Bokstav b — beredskapssystem, overvåking, varsling, evakuering",
            "ledd2": "Andre ledd — forenklet prosedyre (≤1/1000 sannsynlighet)",
            "ledd3": "Tredje ledd — mindre tilbygg/påbygg eksisterende byggverk",
            "ledd4": "Fjerde ledd — midlertidige brakkerigger",
        },
    },
    # --- SAK10 §12-2: Ansvarlig søkers ansvar (18.5k, 2 docs) ---
    {
        "parent_id": "lov:sak10§12-2",
        "law": "sak10",
        "section": "12-2",
        "source_url": "https://www.dibk.no/regelverk/sak/3/12/12-2",
        "labels": {
            "intro": "Innledning — ansvarlig søkers ansvar og koordinering",
            "a": "Bokstav a — forhåndskonferanse",
            "b": "Bokstav b — nabovarsling og merknader",
            "c": "Bokstav c — søknadsdokumentasjon og gjennomføringsplan",
            "d": "Bokstav d — ansvarsretter og underskrifter",
            "e": "Bokstav e — avfallsplan og miljøkartlegging",
            "f": "Bokstav f — sikringstiltak (§ 28-2)",
            "g": "Bokstav g — samordning av foretak",
            "h": "Bokstav h — videreformidle tillatelser/pålegg",
            "i": "Bokstav i — sluttkontroll og samsvarserklæringer",
            "j": "Bokstav j — ferdigattest (§ 8-1)",
            "k": "Bokstav k — midlertidig brukstillatelse",
            "l": "Bokstav l — tilrettelegging for tilsyn",
            "m": "Bokstav m — FDV-dokumentasjon (§ 8-2)",
            "n": "Bokstav n — klimagassregnskap (TEK17 § 17-1)",
        },
    },
    # --- SAK10 §6-4: Rammetillatelse (17.1k, 2 docs) ---
    {
        "parent_id": "lov:sak10§6-4",
        "law": "sak10",
        "section": "6-4",
        "source_url": "https://www.dibk.no/regelverk/sak/2/6/6-4",
        "labels": {
            "intro": "Innledning — rammetillatelse, trinnvis søknad",
            "ledd1": "Første ledd — minimumskrav for rammetillatelse",
            "a": "Bokstav a — tiltakets art og formål",
            "b": "Bokstav b — størrelse, bruksenheter, grad av utnytting",
            "c": "Bokstav c — plangrunnlag",
            "d": "Bokstav d — form, plassering, utforming",
            "e": "Bokstav e — sikkerhet mot fare",
            "f": "Bokstav f — utvalgte naturtyper",
            "g": "Bokstav g — veg, vann, avløp",
            "h": "Bokstav h — dispensasjon",
            "i": "Bokstav i — naboforhold",
            "ledd2": "Andre ledd — ytterligere forhold, ansvar ved rammetillatelse",
        },
    },
    # --- SAK10 §13-6: Tilbaketrekking av sentral godkjenning (15.7k, 0 docs) ---
    {
        "parent_id": "lov:sak10§13-6",
        "law": "sak10",
        "section": "13-6",
        "source_url": "https://www.dibk.no/regelverk/sak/3/13/13-6",
        "labels": {
            "intro": "Innledning — tilbaketrekking av sentral godkjenning",
            "ledd1": "Første ledd — grunnlag for tilbaketrekking (a-c)",
            "ledd2": "Andre ledd — presisering av alvorlig overtredelse",
            "ledd3": "Tredje ledd — vektlegging av retting",
            "ledd4": "Fjerde ledd — varsel og frist",
            "ledd5": "Femte ledd — vilkår for ny godkjenning",
        },
    },
    # === Phase 6: Medium impact (8-14k chars) ===
    # --- TEK17 §2-2: Dokumentasjon funksjonskrav (10.4k, 16 docs) ---
    {
        "parent_id": "lov:tek17§2-2",
        "law": "tek17",
        "section": "2-2",
        "source_url": "https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/2/2-2",
        "labels": {
            "intro": "Innledning — funksjonskrav vs ytelseskrav",
            "ledd1": "Første ledd — ytelseskrav skal oppfylles",
            "ledd2": "Andre ledd — preaksepterte ytelser eller analyse",
            "ledd3": "Tredje ledd — analysemetode, sikkerhetsmarginer",
            "ledd4": "Fjerde ledd — samlet oversikt for detaljprosjektering",
        },
    },
    # --- SAK10 §6-3: Plassering av tiltak (9.0k, 16 docs) ---
    {
        "parent_id": "lov:sak10§6-3",
        "law": "sak10",
        "section": "6-3",
        "source_url": "https://www.dibk.no/regelverk/sak/2/6/6-3",
        "labels": {
            "intro": "Innledning — plassering, godkjenning, avstand",
            "ledd1": "Første ledd — kommunen godkjenner plassering, § 29-4",
            "a": "Bokstav a — situasjonskart for eiendommer",
            "b": "Bokstav b — toleransegrenser plassering",
        },
    },
    # --- SAK10 §3-2: Alminnelige driftsbygninger (8.6k, 12 docs) ---
    {
        "parent_id": "lov:sak10§3-2",
        "law": "sak10",
        "section": "3-2",
        "source_url": "https://www.dibk.no/regelverk/sak/2/3/3-2",
        "labels": {
            "intro": "Innledning — driftsbygning, ansvarsrett, kontroll",
            "ledd1": "Første ledd — definisjon driftsbygning, avgrensning",
            "ledd2": "Andre ledd — arealgrense 1000 m² BRA",
            "ledd2-a": "Oppføring, plassering, endring, riving ≤ 1000 m²",
            "ledd2-b": "Tilbygg, totalt ≤ 1000 m²",
        },
    },
    # --- SAK10 §19-3: Bevaringsverdige bygninger (8.3k, 10 docs) ---
    {
        "parent_id": "lov:sak10§19-3",
        "law": "sak10",
        "section": "19-3",
        "source_url": "https://www.dibk.no/regelverk/sak/5/19/19-3",
        "labels": {
            "intro": "Innledning — bevaringsverdi og utbedringspålegg",
            "ledd1": "Første ledd — bygninger med bevaringsstatus i plan (a-d)",
            "ledd2": "Andre ledd — kriterier bevaringsverdi (a-e)",
        },
    },
    # --- SAK10 §11-3: Krav til utdanning og praksis (8.9k, 4 docs) ---
    {
        "parent_id": "lov:sak10§11-3",
        "law": "sak10",
        "section": "11-3",
        "source_url": "https://www.dibk.no/regelverk/sak/3/11/11-3",
        "labels": {
            "intro": "Innledning — kvalifikasjonskrav, tiltaksklasse",
            "ledd1": "Første ledd — tabell utdanningsnivå/praksis",
            "ledd2-3": "Andre og tredje ledd — videreutdanning, realkompetanse",
        },
    },
    # --- SAK10 §7-2: Beregning av tidsfrister (11.8k, 3 docs) ---
    {
        "parent_id": "lov:sak10§7-2",
        "law": "sak10",
        "section": "7-2",
        "source_url": "https://www.dibk.no/regelverk/sak/2/7/7-2",
        "labels": {
            "intro": "Innledning — fullstendig søknad, tidsfrister",
            "ledd1": "Første ledd — friststart ved mottak, retting",
            "ledd2": "Andre ledd — forhåndskonferanse frist",
            "ledd3": "Tredje ledd — søknadsfrist, fullstendig søknad",
            "ledd4": "Fjerde ledd — klagesak kommunal frist",
            "ledd5": "Femte ledd — klageinstans frist",
            "ledd6": "Sjette ledd — refusjon godkjenning § 18-8",
            "ledd7": "Sjuende ledd — refusjon fastsetting § 18-9",
        },
    },
    # --- TEK17 §11-13: Utgang fra branncelle (13.9k, 0 docs) ---
    {
        "parent_id": "lov:tek17§11-13",
        "law": "tek17",
        "section": "11-13",
        "source_url": "https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/11/iv/11-13",
        "labels": {
            "ledd1": "Første ledd — utgang sikkert sted, to rømningsveier",
            "ledd2": "Andre ledd — RK4 ≤ 8 etasjer, ett trapperom",
            "ledd3": "Tredje ledd — branncelle flere etasjer, rømningsvindu",
            "ledd4": "Fjerde ledd — lave byggverk, rømningsvindu alternativ",
            "ledd5": "Femte ledd — stort antall personer, to utganger",
            "ledd6": "Sjette ledd — sporadisk opphold, utgang via annen",
            "ledd7": "Sjuende ledd — dør til rømningsvei, låsesystem",
        },
    },
    # --- TEK17 §11-9: Materialer brannegenskaper (13.0k, 0 docs) ---
    # Has ## A-F headers within annet ledd — use header strategy
    {
        "parent_id": "lov:tek17§11-9",
        "law": "tek17",
        "section": "11-9",
        "source_url": "https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/11/iii/11-9",
        "strategy": "headers",
        "header_level": 2,
        "header_filter": r"^[A-Z]\.",
        "labels": {
            "ledd1": "Første ledd — brannoppståelse og -spredning",
            "ledd2": "Andre ledd — materialer antennelse/varmeavgivelse",
        },
    },
    # --- TEK17 §11-14: Rømningsvei (12.3k, 0 docs) ---
    {
        "parent_id": "lov:tek17§11-14",
        "law": "tek17",
        "section": "11-14",
        "source_url": "https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/11/iv/11-14",
        "labels": {
            "ledd1": "Første ledd — bredde, høyde, avstand, svalgang",
            "ledd2": "Andre ledd — trapp over flere etasjer",
            "ledd3": "Tredje ledd — to rømningsretninger, oppdeling",
            "ledd4": "Fjerde ledd — hovedatkomst sikker rømning",
            "ledd5": "Femte ledd — dør i rømningsvei, panikkbeslag",
            "ledd6": "Sjette ledd — overbygget gård/gate, røykventilasjon",
            "ledd7": "Sjuende ledd — heis og rulletrapp",
        },
    },
    # --- TEK17 §15-8: Utvendig avløp, overvann, drensvann (12.7k, 1 doc) ---
    {
        "parent_id": "lov:tek17§15-8",
        "law": "tek17",
        "section": "15-8",
        "source_url": "https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/15/iii/15-8",
        "labels": {
            "ledd1": "Første ledd — overvann, 100-års nedbør, treleddsstrategi",
            "ledd2": "Andre ledd — drensvann, lokal håndtering",
            "ledd3": "Tredje ledd — oversvømmelsesvern, overtrykk",
            "ledd4-a": "Fjerde ledd bokstav a — dimensjonering avløpsvann",
            "ledd4-b": "Fjerde ledd bokstav b — driftssikkerhet, vedlikehold",
            "ledd4-c": "Fjerde ledd bokstav c — selvrensing, inspeksjon",
            "ledd4-d": "Fjerde ledd bokstav d — belastning, kjemisk",
            "ledd4-e": "Fjerde ledd bokstav e — frostskader",
            "ledd4-f": "Fjerde ledd bokstav f — tetthet",
            "ledd5": "Femte ledd — ubrukt stikkledning, frakobling",
        },
    },
    # --- TEK17 §5-4: Bruksareal BRA (9.0k, 58 docs — special case) ---
    {
        "parent_id": "lov:tek17§5-4",
        "law": "tek17",
        "section": "5-4",
        "source_url": "https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/5/5-4",
        "labels": {
            "ledd1": "Første ledd — BRA for tomt, m²-BRA",
            "ledd2": "Andre ledd — beregning NS 3940, parkeringsareal",
            "ledd2-a": "Bokstav a — etasjehøyde over 3 m, tenkte plan",
            "ledd2-b": "Bokstav b — bruksareal under terreng",
            "ledd2-c": "Bokstav c — energiberegning, uten tenkte plan",
        },
    },
]


def _merge_subitems(
    boundaries: list[tuple[str, int]],
    merge_keys: set[str] | None = None,
) -> list[tuple[str, int]]:
    """Merge sub-item boundaries (e.g., a-nr1, a-nr2) into parent bokstav.

    For §16-1: "a-nr1", "a-nr2", "a-nr3" are sub-items of "a".
    We keep only the parent "a" boundary and remove the sub-items.
    The text from sub-items stays within the parent section.

    If merge_keys is given, only those specific parent keys are merged.
    """
    if not merge_keys:
        return boundaries

    result = []
    for key, idx in boundaries:
        # Check if this is a sub-item (contains "-nr")
        parent_key = key.split("-nr")[0] if "-nr" in key else None
        if parent_key and parent_key in merge_keys:
            continue  # Skip sub-item, it's part of the parent section
        result.append((key, idx))
    return result


def split_veiledning_generalized(
    nodes: dict, hyperedges: list, paragraph_index: dict
) -> int:
    """Split all configured veiledning files into per-section guidance nodes.

    Uses _VEILEDNING_SPLIT_CONFIGS to split each file, creating smaller
    guidance nodes linked to the appropriate law section sub-nodes.

    Returns total number of new guidance nodes created.
    """
    total_created = 0

    for config in _VEILEDNING_SPLIT_CONFIGS:
        parent_id = config["parent_id"]
        law = config["law"]
        section = config["section"]
        source_url = config.get("source_url", "")
        labels = config.get("labels", {})
        strategy = config.get("strategy", "veil_headers")

        veil_path = DATA_DIR / "veileder" / law / f"{law}-{section}.md"
        if not veil_path.exists():
            print(f"  WARN: {veil_path.name} not found, skipping veiledning split",
                  file=sys.stderr)
            continue

        original_id = f"data:dibk-veil-{law}-{section}"
        content_path = str(veil_path.relative_to(BASE_DIR))

        # Read and parse the file
        text = veil_path.read_text(encoding="utf-8")
        fm_end = RE_FRONTMATTER_END.search(text, 4)
        body = text[fm_end.end():] if fm_end else text
        lines = body.split("\n")

        if strategy == "headers":
            # Split on markdown headers (for §13-5, §11-8, §11-17 etc.)
            level = config.get("header_level", 4)
            header_filter = config.get("header_filter")
            boundaries = _find_header_boundaries(lines, level, header_filter)
        else:
            # Default: split on "Veiledning til..." headers
            boundaries = _find_veil_boundaries(lines)

        if not boundaries:
            print(f"  WARN: No boundaries found in {veil_path.name}, skipping",
                  file=sys.stderr)
            continue

        # Sort by line index
        boundaries.sort(key=lambda x: x[1])

        # Build sections: (key, start_line, end_line)
        sections_to_create: list[tuple[str, int, int]] = []
        for i, (key, idx) in enumerate(boundaries):
            end = boundaries[i + 1][1] if i + 1 < len(boundaries) else len(lines)
            sections_to_create.append((key, idx, end))

        # Merge sections if configured (e.g. §13-5: 49 veil sections → 22)
        merge_keys = config.get("merge_keys")
        if merge_keys:
            from collections import OrderedDict
            grouped: OrderedDict[str, list[str]] = OrderedDict()
            for key, start, end in sections_to_create:
                mkey = merge_keys.get(key, key)
                if mkey not in grouped:
                    grouped[mkey] = []
                grouped[mkey].append("\n".join(lines[start:end]).strip())
            # Replace sections_to_create with merged (key, text) pairs
            section_entries: list[tuple[str, str]] = [
                (mkey, "\n\n".join(texts))
                for mkey, texts in grouped.items()
            ]
        else:
            section_entries = [
                (key, "\n".join(lines[start:end]).strip())
                for key, start, end in sections_to_create
            ]

        # Remove original guidance node and its hyperedge
        if original_id in nodes:
            del nodes[original_id]
        original_edge_id = f"he:{original_id}"
        hyperedges[:] = [e for e in hyperedges if e["id"] != original_edge_id]
        for sec_id, doc_list in paragraph_index.items():
            if original_id in doc_list:
                doc_list.remove(original_id)

        # Create new guidance nodes
        created = 0
        for key, section_text in section_entries:
            if not section_text:
                continue

            node_id = f"data:dibk-veil-{law}-{section}-{key}"
            label_suffix = labels.get(key, key)
            label = f"DiBK veiledning {law.upper()} §{section} {key}: {label_suffix}"

            # Clean text for snippet
            clean = re.sub(r'[#*_\[\]()>`]', '', section_text)
            clean = re.sub(r'\s+', ' ', clean).strip()
            snippet = smart_snippet(clean)

            nodes[node_id] = {
                "id": node_id,
                "type": "guidance",
                "label": label,
                "source": source_url,
                "date": "2026-03-16",
                "status": "",
                "text_snippet": snippet,
                "content_path": content_path,
            }

            # Determine which sub-node to link to
            target_id = _resolve_guidance_target(key, parent_id, nodes)

            edge = {
                "id": f"he:{node_id}",
                "document": node_id,
                "sections": [{"id": target_id, "relation": "veileder"}],
                "themes": [],
                "concepts": [],
            }
            hyperedges.append(edge)

            # Update paragraph index
            paragraph_index.setdefault(target_id, [])
            paragraph_index[target_id].append(node_id)

            created += 1

        total_created += created
        print(f"  Veiledning §{section} split: {created} guidance nodes created")

    return total_created


def _find_header_boundaries(
    lines: list[str], level: int = 4, header_filter: str | None = None,
) -> list[tuple[str, int]]:
    """Find markdown header boundaries at a specific level.

    For files like §13-5 that use #### headers instead of 'Veiledning til' pattern.

    Args:
        lines: File content split into lines.
        level: Markdown header level (e.g. 4 for ####).
        header_filter: Optional regex pattern the header text must match.
            E.g. r'^[A-Z]\.' to match only lettered sections like "A. Generelt".
    """
    prefix = "#" * level + " "
    boundaries: list[tuple[str, int]] = []
    filter_re = re.compile(header_filter) if header_filter else None

    # First add an intro boundary at the start
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("Innledning til veiledning"):
            boundaries.append(("intro", i))
            break
    else:
        boundaries.append(("intro", 0))

    # Also detect "Veiledning til ..." headers as boundaries
    veil_boundaries = _find_veil_boundaries(lines)
    boundaries.extend(veil_boundaries)

    # Find headers at the specified level
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith(prefix) and not s.startswith("#" * (level + 1)):
            # Extract header text and create a slug key
            header_text = s[len(prefix):].strip()
            # Apply filter if provided
            if filter_re and not filter_re.match(header_text):
                continue
            # Create a short key from the header
            key = _slugify_header(header_text)
            if key and ("intro", i) not in boundaries:
                boundaries.append((key, i))

    return boundaries


def _slugify_header(text: str) -> str:
    """Create a short slug from a header text for use as a node key."""
    # Remove common prefixes
    text = re.sub(r'^(Ansvarlig\s+|Overordnet\s+)', '', text, flags=re.IGNORECASE)
    # Take first 40 chars, lowercase, replace non-alnum with dash
    slug = text[:40].lower().strip()
    slug = re.sub(r'[^a-z0-9æøå]+', '-', slug)
    slug = slug.strip('-')
    return slug or "section"


def _resolve_guidance_target(
    key: str, parent_id: str, nodes: dict
) -> str:
    """Resolve which law section node a guidance section should link to.

    Rules:
    - Single letter (a-z): try {parent_id}-{letter}
    - leddN: try {parent_id}-leddN
    - intro: link to parent
    - leddN-X: try {parent_id}-leddN-X, fall back to {parent_id}
    - X-nrN: try {parent_id}-X (parent bokstav), fall back to parent
    - Anything else: fall back to parent
    """
    if key == "intro":
        return parent_id

    # Named sub-node key (e.g. "soker" → lov:sak10§13-5-soker)
    if key in ("soker", "utforende", "kontrollerende"):
        candidate = f"{parent_id}-{key}"
        if candidate in nodes:
            return candidate
        return parent_id

    # Single letter bokstav
    if re.match(r'^[a-z]$', key):
        candidate = f"{parent_id}-{key}"
        if candidate in nodes:
            return candidate
        return parent_id

    # Ledd-only key (e.g., ledd1, ledd2)
    if re.match(r'^ledd\d+$', key):
        candidate = f"{parent_id}-{key}"
        if candidate in nodes:
            return candidate
        return parent_id

    # Sub-item with nr (e.g., a-nr1) → link to parent bokstav
    if "-nr" in key:
        parent_letter = key.split("-nr")[0]
        candidate = f"{parent_id}-{parent_letter}"
        if candidate in nodes:
            return candidate
        return parent_id

    # Ledd-bokstav combo (e.g., ledd2-a, ledd4-b) → try multiple targets
    if key.startswith("ledd") and "-" in key:
        # 1. Exact match (e.g., ledd2-a → lov:§X-ledd2-a)
        candidate = f"{parent_id}-{key}"
        if candidate in nodes:
            return candidate
        # 2. Just the bokstav part (e.g., ledd2-a → lov:§X-a)
        suffix = key.split("-", 1)[1]
        bokstav_candidate = f"{parent_id}-{suffix}"
        if bokstav_candidate in nodes:
            return bokstav_candidate
        # 3. Just the ledd part (e.g., ledd4-a → lov:§X-ledd4)
        ledd_part = key.split("-", 1)[0]
        ledd_candidate = f"{parent_id}-{ledd_part}"
        if ledd_candidate in nodes:
            return ledd_candidate
        # 4. Fall back to gen
        gen_candidate = f"{parent_id}-gen"
        if gen_candidate in nodes:
            return gen_candidate
        return parent_id

    # Slugified header key — link to parent
    return parent_id


# ---------------------------------------------------------------------------
# Veiledning path resolution (shared with byggsok/classifier.py)
# ---------------------------------------------------------------------------

_VEILEDNING_DIR = DATA_DIR / "veiledning"
_VEILEDNING_DIR_MAP = {"sak10": "SAK10", "tek17": "Tek-17"}


def _veiledning_path_build(law_id: str, sec_num: str) -> tuple[Path | None, bool]:
    """Resolve path to veiledning. Returns (path, is_folder)."""
    folder_name = _VEILEDNING_DIR_MAP.get(law_id)
    if not folder_name:
        return None, False
    base = _VEILEDNING_DIR / folder_name
    folder_path = base / f"{law_id}-{sec_num}"
    if folder_path.is_dir():
        return folder_path, True
    file_path = base / f"{law_id}-{sec_num}.md"
    if file_path.exists():
        return file_path, False
    return None, False


def _extract_veiledning_body_build(text: str) -> str:
    """Extract only the ## Veiledning section from text."""
    marker = "\n## Veiledning\n"
    idx = text.find(marker)
    if idx >= 0:
        return text[idx + len(marker):].strip()
    if text.startswith("## Veiledning\n"):
        return text[len("## Veiledning\n"):].strip()
    return text.strip()


# Build a lookup: (law, section) → labels dict from split configs
_SPLIT_CONFIG_LABELS: dict[tuple[str, str], dict[str, str]] = {}
for _cfg in _VEILEDNING_SPLIT_CONFIGS:
    _key = (_cfg["law"], _cfg["section"])
    _SPLIT_CONFIG_LABELS[_key] = _cfg.get("labels", {})


def process_veiledning(
    nodes: dict, hyperedges: list, paragraph_index: dict,
) -> int:
    """Scan data/veiledning/ and create guidance nodes for all sections.

    Handles both single-file (.md) and folder-format (directory with
    _meta.yaml + sub-files) sections. Creates hyperedges linking each
    guidance node to its corresponding law section.

    Returns total number of guidance nodes created.
    """
    total_created = 0

    for law_id in ("sak10", "tek17"):
        folder_name = _VEILEDNING_DIR_MAP[law_id]
        index_path = _VEILEDNING_DIR / folder_name / "_index.yaml"
        if not index_path.exists():
            print(f"  WARN: {index_path} not found, skipping {law_id} veiledning",
                  file=sys.stderr)
            continue

        with open(index_path, "r", encoding="utf-8") as f:
            index_data = yaml.safe_load(f)

        sections = index_data.get("sections", [])
        law_created = 0

        for entry in sections:
            if entry.get("status") != "fetched":
                continue
            sec_num = entry["section"]
            sec_title = entry.get("title", "")
            parent_id = f"lov:{law_id}§{sec_num}"

            path, is_folder = _veiledning_path_build(law_id, sec_num)
            if path is None:
                continue

            labels = _SPLIT_CONFIG_LABELS.get((law_id, sec_num), {})

            if is_folder:
                created = _process_veiledning_folder(
                    path, law_id, sec_num, sec_title, parent_id,
                    labels, nodes, hyperedges, paragraph_index,
                )
            else:
                created = _process_veiledning_single(
                    path, law_id, sec_num, sec_title, parent_id,
                    labels, nodes, hyperedges, paragraph_index,
                )
            law_created += created

        total_created += law_created
        print(f"  Veiledning {law_id.upper()}: {law_created} guidance nodes created")

    return total_created


def _process_veiledning_single(
    path: Path, law_id: str, sec_num: str, sec_title: str,
    parent_id: str, labels: dict[str, str],
    nodes: dict, hyperedges: list, paragraph_index: dict,
) -> int:
    """Create guidance node(s) from a single .md file.

    If split-config labels exist for this section, use the existing
    split_veiledning_generalized logic (boundary detection + splitting).
    Otherwise, create one node for the whole section.
    """
    text = path.read_text(encoding="utf-8")
    # Parse frontmatter
    fm_end = RE_FRONTMATTER_END.search(text, 4) if text.startswith("---") else None
    body = text[fm_end.end():] if fm_end else text

    # Extract source_url from frontmatter
    source_url = ""
    if fm_end:
        fm_text = text[4:fm_end.start()]
        m = re.search(r"source_url:\s*['\"]?([^'\"\n]+)", fm_text)
        if m:
            source_url = m.group(1).strip()

    # Extract veiledning body
    veil_body = _extract_veiledning_body_build(body)
    if not veil_body:
        return 0

    # If we have split labels, try to split into sub-nodes
    if labels:
        config = None
        for cfg in _VEILEDNING_SPLIT_CONFIGS:
            if cfg["law"] == law_id and cfg["section"] == sec_num:
                config = cfg
                break
        if config:
            # Use existing split logic via boundary detection on full body
            lines = body.split("\n")
            strategy = config.get("strategy", "veil_headers")
            if strategy == "headers":
                level = config.get("header_level", 4)
                header_filter = config.get("header_filter")
                boundaries = _find_header_boundaries(lines, level, header_filter)
            else:
                boundaries = _find_veil_boundaries(lines)

            if boundaries:
                return _create_split_guidance_nodes(
                    boundaries, lines, config, law_id, sec_num,
                    source_url, str(path.relative_to(BASE_DIR)),
                    nodes, hyperedges, paragraph_index,
                )

    # No splitting — create one node for the whole section
    node_id = f"data:dibk-veil-{law_id}-{sec_num}"
    label = f"DiBK veiledning {law_id.upper()} §{sec_num}: {sec_title}"

    clean = re.sub(r'[#*_\[\]()>`]', '', veil_body)
    clean = re.sub(r'\s+', ' ', clean).strip()
    snippet = smart_snippet(clean)

    nodes[node_id] = {
        "id": node_id,
        "type": "guidance",
        "label": label,
        "source": source_url,
        "date": "2026-03-18",
        "status": "",
        "text_snippet": snippet,
        "content_path": str(path.relative_to(BASE_DIR)),
    }

    edge = {
        "id": f"he:{node_id}",
        "document": node_id,
        "sections": [{"id": parent_id, "relation": "veileder"}],
        "themes": [],
        "concepts": [],
    }
    hyperedges.append(edge)
    paragraph_index.setdefault(parent_id, [])
    paragraph_index[parent_id].append(node_id)

    return 1


def _process_veiledning_folder(
    folder: Path, law_id: str, sec_num: str, sec_title: str,
    parent_id: str, labels: dict[str, str],
    nodes: dict, hyperedges: list, paragraph_index: dict,
) -> int:
    """Create guidance nodes from a folder-format section.

    Creates one node per sub-file, each linked to the appropriate
    law section sub-node.
    """
    # Read _meta.yaml for shared metadata
    meta_path = folder / "_meta.yaml"
    source_url = ""
    date = "2026-03-18"
    if meta_path.exists():
        with open(meta_path, "r", encoding="utf-8") as f:
            meta = yaml.safe_load(f) or {}
        source_url = meta.get("source_url", "")
        date = str(meta.get("date", date))

    content_path_base = str(folder.relative_to(BASE_DIR))

    # Sort sub-files in natural order
    md_files = sorted(
        [f for f in folder.iterdir() if f.suffix == ".md"],
        key=lambda f: _natural_sort_key_build(f.name),
    )

    created = 0
    for md_file in md_files:
        key = md_file.stem  # e.g. "a", "ledd2", "intro"
        text = md_file.read_text(encoding="utf-8")
        veil_body = _extract_veiledning_body_build(text)
        if not veil_body:
            # For intro.md, use the full text (no ## Veiledning header)
            if key == "intro":
                veil_body = text.strip()
            if not veil_body:
                continue

        node_id = f"data:dibk-veil-{law_id}-{sec_num}-{key}"
        label_suffix = labels.get(key, f"{sec_title} — {key}")
        label = f"DiBK veiledning {law_id.upper()} §{sec_num} {key}: {label_suffix}"

        clean = re.sub(r'[#*_\[\]()>`]', '', veil_body)
        clean = re.sub(r'\s+', ' ', clean).strip()
        snippet = smart_snippet(clean)

        nodes[node_id] = {
            "id": node_id,
            "type": "guidance",
            "label": label,
            "source": source_url,
            "date": date,
            "status": "",
            "text_snippet": snippet,
            "content_path": f"{content_path_base}/{md_file.name}",
        }

        # Resolve target section node
        target_id = _resolve_guidance_target(key, parent_id, nodes)

        edge = {
            "id": f"he:{node_id}",
            "document": node_id,
            "sections": [{"id": target_id, "relation": "veileder"}],
            "themes": [],
            "concepts": [],
        }
        hyperedges.append(edge)
        paragraph_index.setdefault(target_id, [])
        paragraph_index[target_id].append(node_id)

        created += 1

    return created


def _create_split_guidance_nodes(
    boundaries: list[tuple[str, int]], lines: list[str],
    config: dict, law_id: str, sec_num: str, source_url: str,
    content_path: str,
    nodes: dict, hyperedges: list, paragraph_index: dict,
) -> int:
    """Create guidance nodes from boundary-based splitting (single-file with labels)."""
    parent_id = config["parent_id"]
    labels = config.get("labels", {})
    merge_keys_map = config.get("merge_keys")

    boundaries.sort(key=lambda x: x[1])

    # Build sections
    sections_to_create: list[tuple[str, int, int]] = []
    for i, (key, idx) in enumerate(boundaries):
        end = boundaries[i + 1][1] if i + 1 < len(boundaries) else len(lines)
        sections_to_create.append((key, idx, end))

    # Merge if configured
    if merge_keys_map:
        from collections import OrderedDict
        grouped: OrderedDict[str, list[str]] = OrderedDict()
        for key, start, end in sections_to_create:
            mkey = merge_keys_map.get(key, key)
            if mkey not in grouped:
                grouped[mkey] = []
            grouped[mkey].append("\n".join(lines[start:end]).strip())
        section_entries: list[tuple[str, str]] = [
            (mkey, "\n\n".join(texts)) for mkey, texts in grouped.items()
        ]
    else:
        section_entries = [
            (key, "\n".join(lines[start:end]).strip())
            for key, start, end in sections_to_create
        ]

    created = 0
    for key, section_text in section_entries:
        if not section_text:
            continue

        node_id = f"data:dibk-veil-{law_id}-{sec_num}-{key}"
        label_suffix = labels.get(key, key)
        label = f"DiBK veiledning {law_id.upper()} §{sec_num} {key}: {label_suffix}"

        clean = re.sub(r'[#*_\[\]()>`]', '', section_text)
        clean = re.sub(r'\s+', ' ', clean).strip()
        snippet = smart_snippet(clean)

        nodes[node_id] = {
            "id": node_id,
            "type": "guidance",
            "label": label,
            "source": source_url,
            "date": "2026-03-18",
            "status": "",
            "text_snippet": snippet,
            "content_path": content_path,
        }

        target_id = _resolve_guidance_target(key, parent_id, nodes)

        edge = {
            "id": f"he:{node_id}",
            "document": node_id,
            "sections": [{"id": target_id, "relation": "veileder"}],
            "themes": [],
            "concepts": [],
        }
        hyperedges.append(edge)
        paragraph_index.setdefault(target_id, [])
        paragraph_index[target_id].append(node_id)

        created += 1

    return created


def _natural_sort_key_build(filename: str) -> tuple:
    """Sort key for veiledning sub-files."""
    name = filename.removesuffix(".md")
    if name == "intro":
        return (0, 0, "")
    m = re.match(r"ledd(\d+)(.*)", name)
    if m:
        return (1, int(m.group(1)), m.group(2))
    if re.match(r"^[a-z]$", name):
        return (2, 0, name)
    m = re.match(r"([a-z])(\d+)", name)
    if m:
        return (2, int(m.group(2)), m.group(1))
    return (3, 0, name)


def inject_lovdata_texts(nodes: dict):
    """Load Lovdata section texts and add full_text to law_section nodes.

    Reads data/lovdata_cache/{law_id}_sections.json for each law and sets
    the full_text field on matching law_section nodes.
    """
    lovdata_dir = DATA_DIR / "lovdata_cache"
    total = 0

    for law_id in ("pbl", "sak10", "tek17"):
        path = lovdata_dir / f"{law_id}_sections.json"
        if not path.exists():
            print(f"  WARN: {path} not found, skipping Lovdata texts for {law_id}",
                  file=sys.stderr)
            continue

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        count = 0
        for section in data["sections"]:
            node_id = f"lov:{law_id}§{section['number']}"
            if node_id in nodes:
                full_text = section.get("full_text", "").strip()
                if full_text:
                    nodes[node_id]["full_text"] = full_text
                    count += 1

        total += count
        print(f"  Lovdata texts ({law_id}): {count} sections enriched with full_text")

    return total


# === Fulltext-based enrichment functions ===


def _extract_section_refs(text: str, source_law: str) -> list[str]:
    """Extract §-references from law text, returning valid node IDs.

    Uses context-aware parsing: PBL references use RE_PARAGRAPH with
    non-PBL filtering, SAK10/TEK17 references use dedicated patterns.
    """
    refs = set()

    # PBL references (only when source is PBL, to avoid misattribution)
    if source_law == "pbl":
        non_pbl_positions = set()
        for m in RE_NON_PBL_CONTEXT.finditer(text):
            para_pos = text.find("§", m.start() + 1)
            if para_pos != -1 and para_pos < m.end() + 5:
                non_pbl_positions.add(para_pos)

        for m in RE_PARAGRAPH.finditer(text):
            if m.start() in non_pbl_positions:
                continue
            sec = m.group(1)
            if is_valid_section("pbl", sec):
                refs.add(f"lov:pbl§{sec}")

    # SAK10 references (from any law)
    for m in RE_SAK10.finditer(text):
        sec = m.group(1)
        if is_valid_section("sak10", sec):
            refs.add(f"lov:sak10§{sec}")

    # TEK17 references (from any law)
    for m in RE_TEK.finditer(text):
        sec = m.group(1)
        if is_valid_section("tek17", sec):
            refs.add(f"lov:tek17§{sec}")

    # §§ range references (e.g., "§§ 12-15 og 21-4")
    for m in RE_SECTION_RANGE.finditer(text):
        for g in (m.group(1), m.group(2)):
            if is_valid_section(source_law, g):
                refs.add(f"lov:{source_law}§{g}")

    # "jf. § X-Y" forward references
    for m in RE_JF_REF.finditer(text):
        sec = m.group(1)
        # Check non-PBL context for jf-refs too
        preceding = text[max(0, m.start() - 60):m.start()]
        if RE_NON_PBL_CONTEXT.search(preceding):
            continue
        if is_valid_section(source_law, sec):
            refs.add(f"lov:{source_law}§{sec}")

    return sorted(refs)


def enrich_sections_from_fulltext(nodes: dict, hyperedges: list) -> dict:
    """Tag law_section nodes with themes/concepts from full_text + title.

    Creates new 'structural' hyperedges for cross-references found in law text.
    Returns enrichment stats.
    """
    stats = {"themes_added": 0, "concepts_added": 0, "xref_edges": 0}

    for nid, node in list(nodes.items()):
        if node["type"] != "law_section":
            continue

        text = node.get("full_text", "")
        title = node.get("title", "")
        combined = f"{title}\n{text}"

        if not combined.strip():
            continue

        # 1. Match themes via THEME_REGEX (skip removed themes)
        matched_themes = []
        for theme_id, pattern in THEME_REGEX.items():
            if theme_id in REMOVED_THEMES:
                continue
            if re.search(pattern, combined, re.IGNORECASE):
                matched_themes.append(theme_id)
                _ensure_theme_node(theme_id, nodes)

        # 2. Match concepts via KNOWN_CONCEPTS (skip absorbed/removed)
        matched_concepts = []
        for concept_id, pattern in KNOWN_CONCEPTS.items():
            full_id = f"begrep:{concept_id}"
            if full_id in ABSORBED_CONCEPTS or full_id in REMOVED_CONCEPTS:
                continue
            if re.search(pattern, combined, re.IGNORECASE):
                matched_concepts.append(full_id)

        # 3. Store on node for query layer
        if matched_themes:
            node["detected_themes"] = sorted(set(matched_themes))
            stats["themes_added"] += len(matched_themes)
        if matched_concepts:
            node["detected_concepts"] = sorted(set(matched_concepts))
            stats["concepts_added"] += len(matched_concepts)

        # 4. Extract §-references from full_text → structural xref edges
        if text:
            source_law = node.get("law", "pbl")
            xrefs = _extract_section_refs(text, source_law)
            valid_xrefs = [x for x in xrefs if x in nodes and x != nid]
            if valid_xrefs:
                edge_id = f"he:xref:{nid.replace('lov:', '')}"
                hyperedges.append({
                    "id": edge_id,
                    "document": nid,
                    "type": "law_cross_reference",
                    "sections": [{"id": x, "relation": "refererer"}
                                 for x in valid_xrefs],
                    "themes": matched_themes[:3] if matched_themes else [],
                    "concepts": matched_concepts[:3] if matched_concepts else [],
                })
                stats["xref_edges"] += 1

    return stats


def propagate_chapter_themes(nodes: dict) -> int:
    """Infer themes for sections based on chapter title keywords.

    Returns count of theme tags added.
    """
    CHAPTER_THEME_MAP = {
        # PBL chapters
        "søknad og tillatelse": ["soknadsplikt", "saksbehandling"],
        "dispensasjon": ["dispensasjon"],
        "krav til tiltaket": ["soknadsplikt"],
        "ansvar": ["ansvarsrett"],
        "ulovlighetsoppfølging": ["ulovlighetsoppfoelging"],
        "ferdigstillelse": ["ferdigattest"],
        "reguleringsplan": ["reguleringsplan"],
        "kommuneplanens arealdel": ["kommuneplan"],
        "konsekvensutredninger": ["konsekvensutredning"],
        "midlertidig forbud mot tiltak": ["midlertidig-forbud"],
        "innløsning og erstatning": ["innlosning"],
        "ekspropriasjon": ["innlosning"],
        "utbyggingsavtale": ["rekkefolgekrav"],
        "refusjon": ["infrastruktur-tilknytning"],
        "medvirkning": ["medvirkning"],
        "opparbeidelsesplikt": ["infrastruktur-tilknytning"],
        "fordeling av utgifter": ["infrastruktur-tilknytning"],
        "tilknytning til infrastruktur": ["infrastruktur-tilknytning"],
        "krav til byggetomta": ["naturfare"],
        "eksisterende byggverk": ["eksisterende-byggverk"],
        "bebygde eiendommer": ["eksisterende-byggverk"],
        "ikrafttreden": ["overgangsbestemmelser"],
        "overgangsbestemmelser": ["overgangsbestemmelser"],
        "endringer i annet lovverk": ["overgangsbestemmelser"],
        "statlige planretningslinjer": ["statlig-planlegging"],
        "regional plan": ["statlig-planlegging"],
        "interkommunalt plansamarbeid": ["kommuneplan"],
        "regional planstrategi": ["statlig-planlegging"],
        "oppgaver og myndighet i planleggingen": ["statlig-planlegging"],
        "krav til særskilte tiltak": ["soknadsplikt"],
        "søknadsplikt": ["soknadsplikt"],
        "innhold og behandling av søknader": ["saksbehandling"],
        "opprettelse og endring av eiendom": ["fradeling"],
        # TEK17 chapters
        "sikkerhet ved brann": ["naturfare"],
        "planløsning": ["universell-utforming"],
        "miljø og helse": ["naturfare"],
        "grad av utnytting": ["grad-av-utnytting"],
        "beregnings- og måleregler": ["grad-av-utnytting"],
        "sikkerhet mot naturpåkjenninger": ["naturfare"],
        "konstruksjonssikkerhet": ["naturfare"],
        "opparbeidet uteareal": ["universell-utforming"],
        # SAK10 chapters
        "tilsyn": ["tilsyn"],
        "godkjenning av foretak": ["ansvarsrett"],
        "kontroll": ["tilsyn"],
        "tiltaksklasser": ["soknadsplikt"],
        "ferdigattest": ["ferdigattest"],
        "overtredelsesgebyr": ["ulovlighetsoppfoelging"],
        "kommunenes adgang til å gi pålegg": ["eksisterende-byggverk"],
        "bevaringsverdige bygninger": ["eksisterende-byggverk"],
        "kommunens saksbehandling": ["saksbehandling"],
        "tidsfrister for saksbehandling": ["saksbehandling"],
    }

    count = 0
    for nid, node in nodes.items():
        if node["type"] != "chapter":
            continue
        title_lower = node.get("title", "").lower()
        for keyword, themes in CHAPTER_THEME_MAP.items():
            if keyword in title_lower:
                for sec_id in node.get("sections", []):
                    if sec_id in nodes:
                        existing = set(nodes[sec_id].get("detected_themes", []))
                        before = len(existing)
                        existing.update(themes)
                        if len(existing) > before:
                            nodes[sec_id]["detected_themes"] = sorted(existing)
                            for tid in themes:
                                _ensure_theme_node(tid, nodes)
                            count += len(existing) - before
    return count


# === PBL ↔ SAK10 cross-law mappings ===

CROSS_LAW_PBL_SAK10 = {
    # PBL kap 20 (søknadsplikt) → SAK10 kap 2-4
    "pbl§20-1": ["sak10§2-1", "sak10§2-2", "sak10§4-1"],
    "pbl§20-2": ["sak10§3-1", "sak10§3-2"],
    "pbl§20-3": ["sak10§3-1"],
    "pbl§20-4": ["sak10§4-1"],
    "pbl§20-5": ["sak10§4-1"],
    # PBL kap 21 (søknadsbehandling) → SAK10 kap 5-8
    "pbl§21-1": ["sak10§6-1"],
    "pbl§21-2": ["sak10§5-1", "sak10§5-2"],
    "pbl§21-3": ["sak10§5-2"],
    "pbl§21-4": ["sak10§7-1", "sak10§7-2"],
    "pbl§21-7": ["sak10§7-1", "sak10§7-2", "sak10§7-3"],
    "pbl§21-10": ["sak10§8-1", "sak10§8-2"],
    # PBL kap 22 (sentral godkjenning) → SAK10 kap 13
    "pbl§22-1": ["sak10§6-1", "sak10§6-2"],
    "pbl§22-2": ["sak10§13-6"],
    "pbl§22-3": ["sak10§13-1", "sak10§13-2"],
    # PBL kap 23 (ansvar) → SAK10 kap 9, 11, 12
    "pbl§23-1": ["sak10§9-1", "sak10§9-2"],
    "pbl§23-2": ["sak10§12-2", "sak10§12-3", "sak10§12-4", "sak10§12-5"],
    "pbl§23-3": ["sak10§10-1"],
    "pbl§23-4": ["sak10§12-2"],
    "pbl§23-5": ["sak10§12-3"],
    "pbl§23-6": ["sak10§12-4"],
    "pbl§23-7": ["sak10§12-5"],
    "pbl§23-8": ["sak10§11-1", "sak10§11-3"],
    # PBL kap 24 (kontroll) → SAK10 kap 14
    "pbl§24-1": ["sak10§14-1", "sak10§14-2"],
    "pbl§24-2": ["sak10§14-6", "sak10§14-7", "sak10§14-8"],
    # PBL kap 25 (tilsyn) → SAK10 kap 15
    "pbl§25-1": ["sak10§15-1"],
    "pbl§25-2": ["sak10§15-2"],
    # PBL kap 29 (krav til tiltaket) → SAK10 kap 4-5
    "pbl§29-1": ["sak10§5-4"],
    "pbl§29-4": ["sak10§4-1"],
    # PBL kap 30 (særskilte tiltak) → SAK10 kap 3
    "pbl§30-1": ["sak10§3-2"],
    # PBL kap 31 (eksisterende bygg) → SAK10 kap 19
    "pbl§31-12": ["sak10§19-1", "sak10§19-5"],
    # PBL kap 32 (ulovlighet) → SAK10 kap 16
    "pbl§32-1": ["sak10§16-1"],
    "pbl§32-8": ["sak10§16-1", "sak10§16-2"],
    # PBL dispensasjon → SAK10
    "pbl§19-2": ["sak10§19-1"],
}

# Reverse mapping: SAK10 → PBL
CROSS_LAW_SAK10_PBL = {}
for pbl_sec, sak_secs in CROSS_LAW_PBL_SAK10.items():
    for sak_sec in sak_secs:
        CROSS_LAW_SAK10_PBL.setdefault(sak_sec, []).append(pbl_sec)


def enrich_cross_law_refs_pbl_sak10(hyperedges: list, nodes: dict) -> int:
    """Enrich hyperedges with PBL ↔ SAK10 structural connections.

    For each hyperedge referencing a PBL section with a known SAK10 counterpart
    (or vice versa), add the counterpart with relation 'utfyller'.
    """
    added = 0
    for edge in hyperedges:
        existing_ids = {s["id"] for s in edge.get("sections", [])}
        new_sections = []

        for sec in list(edge.get("sections", [])):
            sec_id = sec["id"]
            bare_id = sec_id.replace("lov:", "")

            # PBL → SAK10
            for sak_sec in CROSS_LAW_PBL_SAK10.get(bare_id, []):
                sak_node_id = f"lov:{sak_sec}"
                if sak_node_id not in existing_ids:
                    law, section = sak_sec.split("§")
                    if is_valid_section(law, section):
                        new_sections.append({"id": sak_node_id, "relation": "utfyller"})
                        existing_ids.add(sak_node_id)
                        if sak_node_id not in nodes:
                            nodes[sak_node_id] = {
                                "id": sak_node_id,
                                "type": "law_section",
                                "law": law,
                                "section": section,
                                "label": _section_label(law, section),
                            }

            # SAK10 → PBL
            for pbl_sec in CROSS_LAW_SAK10_PBL.get(bare_id, []):
                pbl_node_id = f"lov:{pbl_sec}"
                if pbl_node_id not in existing_ids:
                    law, section = pbl_sec.split("§")
                    if is_valid_section(law, section):
                        new_sections.append({"id": pbl_node_id, "relation": "utfyller"})
                        existing_ids.add(pbl_node_id)
                        if pbl_node_id not in nodes:
                            nodes[pbl_node_id] = {
                                "id": pbl_node_id,
                                "type": "law_section",
                                "law": law,
                                "section": section,
                                "label": _section_label(law, section),
                            }

        edge["sections"].extend(new_sections)
        added += len(new_sections)

    return added


# === PBL ↔ TEK17 cross-law mappings ===
# PBL establishes the legal basis; TEK17 provides technical specifications.

CROSS_LAW_PBL_TEK17 = {
    # PBL kap 27 (tilknytning til infrastruktur) → TEK17 kap 15 (installasjoner)
    "pbl§27-1": ["tek17§15-5", "tek17§15-7"],       # vannforsyning
    "pbl§27-2": ["tek17§15-6", "tek17§15-8"],       # avløp
    "pbl§27-5": ["tek17§14-1", "tek17§14-4"],       # fjernvarme → energi
    # PBL kap 28 (byggetomt, sikkerhet) → TEK17 kap 7, 8, 9
    "pbl§28-1": ["tek17§7-1", "tek17§7-2", "tek17§7-3", "tek17§9-3"],  # byggegrunn
    "pbl§28-7": ["tek17§8-1", "tek17§8-3"],         # ubebygd del av tomta
    "pbl§28-10": ["tek17§13-11", "tek17§15-8"],     # overvannshåndtering
    # PBL kap 29 (krav til tiltaket) → TEK17 multiple chapters
    "pbl§29-3": ["tek17§12-1", "tek17§12-2", "tek17§12-3", "tek17§8-2"],  # universell utforming
    "pbl§29-4": ["tek17§6-1", "tek17§6-2", "tek17§6-3", "tek17§5-1"],    # plassering, høyde, avstand
    "pbl§29-5": ["tek17§11-1", "tek17§10-1", "tek17§13-1", "tek17§14-1"],  # tekniske krav (delegering)
    "pbl§29-6": ["tek17§15-1", "tek17§15-2", "tek17§15-3"],  # tekniske installasjoner
    "pbl§29-7": ["tek17§3-1"],                       # produkter til byggverk
    "pbl§29-8": ["tek17§9-5", "tek17§9-6", "tek17§9-7", "tek17§9-8"],  # avfallshåndtering
    "pbl§29-9": ["tek17§15-12", "tek17§15-13", "tek17§16-1"],  # heis, rulletrapp
    "pbl§29-10": ["tek17§9-1", "tek17§9-2", "tek17§13-1", "tek17§17-1"],  # miljøkrav
    # PBL kap 30 (særskilte tiltak) → TEK17 kap 10
    "pbl§30-4": ["tek17§10-1", "tek17§10-2"],       # varige konstruksjoner
    "pbl§30-5": ["tek17§1-2"],                       # midlertidige bygninger
    # PBL kap 31 (eksisterende bygg) → TEK17
    "pbl§31-2": ["tek17§1-2"],                       # tiltak på eksisterende
    "pbl§31-13": ["tek17§12-1"],                     # UU for eksisterende bygg
}

# Reverse mapping: TEK17 → PBL (built automatically)
CROSS_LAW_TEK17_PBL = {}
for pbl_sec, tek_secs in CROSS_LAW_PBL_TEK17.items():
    for tek_sec in tek_secs:
        CROSS_LAW_TEK17_PBL.setdefault(tek_sec, []).append(pbl_sec)


def enrich_cross_law_refs_pbl_tek17(hyperedges: list, nodes: dict) -> int:
    """Enrich hyperedges with PBL ↔ TEK17 structural connections.

    For each hyperedge referencing a PBL section with a known TEK17 counterpart
    (or vice versa), add the counterpart with relation 'utfyller'.
    """
    added = 0
    for edge in hyperedges:
        existing_ids = {s["id"] for s in edge.get("sections", [])}
        new_sections = []

        for sec in list(edge.get("sections", [])):
            sec_id = sec["id"]
            bare_id = sec_id.replace("lov:", "")

            # PBL → TEK17
            for tek_sec in CROSS_LAW_PBL_TEK17.get(bare_id, []):
                tek_node_id = f"lov:{tek_sec}"
                if tek_node_id not in existing_ids:
                    law, section = tek_sec.split("§")
                    if is_valid_section(law, section):
                        new_sections.append({"id": tek_node_id, "relation": "utfyller"})
                        existing_ids.add(tek_node_id)
                        if tek_node_id not in nodes:
                            nodes[tek_node_id] = {
                                "id": tek_node_id,
                                "type": "law_section",
                                "law": law,
                                "section": section,
                                "label": _section_label(law, section),
                            }

            # TEK17 → PBL
            for pbl_sec in CROSS_LAW_TEK17_PBL.get(bare_id, []):
                pbl_node_id = f"lov:{pbl_sec}"
                if pbl_node_id not in existing_ids:
                    law, section = pbl_sec.split("§")
                    if is_valid_section(law, section):
                        new_sections.append({"id": pbl_node_id, "relation": "utfyller"})
                        existing_ids.add(pbl_node_id)
                        if pbl_node_id not in nodes:
                            nodes[pbl_node_id] = {
                                "id": pbl_node_id,
                                "type": "law_section",
                                "law": law,
                                "section": section,
                                "label": _section_label(law, section),
                            }

        edge["sections"].extend(new_sections)
        added += len(new_sections)

    return added


# Manual concept patches for documents where regex detection misses concepts.
# Maps document node IDs to lists of concept IDs (without begrep: prefix).
# Only concepts in KNOWN_CONCEPTS and NOT in ABSORBED_CONCEPTS are valid.
_MANUAL_CONCEPT_PATCHES = {
    "dok:data:kdd-2015-15-3336-2": ["garasje", "tillatelse"],
    "dok:data:kdd-2015-15-3516-2": ["tiltaksbegrep"],
    "dok:data:kdd-2021-21-2860-2": ["enkeltvedtak"],
    "dok:data:kdd-2022-22-1044-2": ["tekniske-krav"],
    "dok:data:kdd-2022-22-1459-4": ["tillatelse"],
    "dok:data:kdd-2022-22-3006": ["tiltaksbegrep", "byggegrense"],
    "dok:data:kdd-2022-22-675-2": [],  # nabovarsling is absorbed into theme
    "dok:data:kdd-2021-21-790-3": ["fordel-ulempe-vurdering"],
    "dok:data:kdd-2025-dispensasjon-statlig-reguleringsplan": ["enkeltvedtak", "fordel-ulempe-vurdering"],
    "dok:data:sak10-id2609622": ["forvaltningsrett"],
    "dok:data:sak10-id2971041": ["tiltaksbegrep", "grensejustering"],
    "dok:data:sak10-id2959989": ["tillatelse"],
    "dok:data:somb-2010-2416": ["grensejustering", "privatrettslig"],
}


def patch_missing_concepts(hyperedges: list, nodes: dict) -> int:
    """Add manually curated concepts to documents that lack regex-detectable concepts.

    Returns the number of concept tags added.
    """
    added = 0

    # Build lookup: document ID → hyperedge
    doc_to_edge = {}
    for edge in hyperedges:
        doc_id = edge.get("document")
        if doc_id:
            doc_to_edge[doc_id] = edge

    for doc_id, concept_ids in _MANUAL_CONCEPT_PATCHES.items():
        if not concept_ids:
            continue

        edge = doc_to_edge.get(doc_id)
        if edge is None:
            print(f"  WARNING: patch_missing_concepts: no edge for {doc_id}")
            continue

        existing = set(edge.get("concepts", []))
        for cid in concept_ids:
            # Validate concept exists and is not absorbed/removed
            if cid not in KNOWN_CONCEPTS:
                print(f"  WARNING: patch_missing_concepts: unknown concept '{cid}'")
                continue
            full_id = f"begrep:{cid}"
            if full_id in ABSORBED_CONCEPTS or full_id in REMOVED_CONCEPTS:
                continue
            if full_id in existing:
                continue

            # Ensure concept node exists
            if full_id not in nodes:
                label = cid.replace("-", " ").title()
                nodes[full_id] = {
                    "id": full_id,
                    "type": "concept",
                    "label": label,
                }

            existing.add(full_id)
            added += 1

        edge["concepts"] = sorted(existing)

    return added


def build_hypergraph():
    """Main builder function — processes all law sources."""
    nodes = {}
    hyperedges = []
    all_files_def = {}

    for source in LAW_SOURCES:
        process_source(source, nodes, hyperedges, all_files_def)

    # --- KDD tolkningsuttalelser (frontmatter-based, includes PBL) ---
    process_kdd_source(KDD_DIR, nodes, hyperedges, all_files_def)

    # --- SAK10 and Sivilombudet tolkningsuttalelser (structured) ---
    process_kdd_source(DATA_DIR / "tolkningsuttalelser" / "sak10", nodes, hyperedges)
    process_kdd_source(DATA_DIR / "tolkningsuttalelser" / "sivilombudet", nodes, hyperedges)

    # --- Structured data tree (lovtekster, forskrifter, forarbeider, rundskriv) ---
    process_data_tree(DATA_SCAN_DIRS, nodes, hyperedges)

    # --- Rettspraksis is now processed via process_data_tree() from data/rettspraksis/ ---

    # --- Cross-reference resolution (second pass) ---
    ref_lookup = build_ref_lookup(all_files_def)
    resolved, dropped, dropped_refs = resolve_cross_references(
        hyperedges, ref_lookup, nodes
    )
    print(f"\n  Cross-references: {resolved} resolved, {dropped} dropped (external)")

    # --- Log dropped references for future enrichment ---
    if dropped_refs:
        report_path = BASE_DIR / "unresolved_references.json"
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(dropped_refs, f, ensure_ascii=False, indent=2)
        print(f"  Wrote {len(dropped_refs)} dropped references to {report_path.name}")

    # --- Cross-law enrichment (SAK10 ↔ TEK17) ---
    cross_law_added = enrich_cross_law_refs(hyperedges, nodes)
    print(f"  Cross-law enrichment: {cross_law_added} new SAK10↔TEK17 connections added")

    # --- Inverted paragraph index ---
    paragraph_index = build_paragraph_index(hyperedges)
    print(f"  Paragraph index:  {len(paragraph_index)} sections indexed")

    # --- Section validation stats ---
    valid = _load_valid_sections()
    for law_id, secs in valid.items():
        print(f"  Valid sections loaded ({law_id}): {len(secs)}")

    # --- Law structure injection ---
    for law_id in ("pbl", "sak10", "tek17"):
        structure = load_law_structure(law_id)
        if structure:
            inject_law_structure(structure, nodes, paragraph_index)

    # --- §20-1 bokstav sub-nodes ---
    inject_bokstav_subnodes(nodes, hyperedges, paragraph_index)

    # --- Process DiBK veiledning files (SAK10 + TEK17) ---
    veil_count = process_veiledning(nodes, hyperedges, paragraph_index)

    # --- Lovdata full_text injection ---
    inject_lovdata_texts(nodes)

    # --- Fulltext-based enrichment (themes, concepts, cross-references) ---
    enrichment = enrich_sections_from_fulltext(nodes, hyperedges)
    print(f"  Fulltext enrichment: {enrichment['themes_added']} theme tags, "
          f"{enrichment['concepts_added']} concept tags, "
          f"{enrichment['xref_edges']} cross-reference edges")

    # --- Chapter-theme propagation ---
    chapter_themes = propagate_chapter_themes(nodes)
    print(f"  Chapter-theme propagation: {chapter_themes} theme tags added")

    # --- PBL ↔ SAK10 cross-law enrichment ---
    pbl_sak10_added = enrich_cross_law_refs_pbl_sak10(hyperedges, nodes)
    print(f"  PBL↔SAK10 enrichment: {pbl_sak10_added} new connections added")

    # --- PBL ↔ TEK17 cross-law enrichment ---
    pbl_tek17_added = enrich_cross_law_refs_pbl_tek17(hyperedges, nodes)
    print(f"  PBL↔TEK17 enrichment: {pbl_tek17_added} new connections added")

    # --- Manual concept patches for documents missing regex-detectable concepts ---
    patched = patch_missing_concepts(hyperedges, nodes)
    print(f"  Manual concept patches: {patched} concept tags added")

    # --- Remove phantom law_section nodes not in any law structure ---
    # Nodes created by regex extraction from body text may reference
    # paragraphs that no longer exist (e.g. repealed SAK10 § 13-10).
    # After inject_law_structure, valid nodes have a "chapter" field.
    phantom_ids = set()
    for nid, node in list(nodes.items()):
        if (node["type"] == "law_section"
                and node.get("law") in ("sak10", "tek17")
                and "chapter" not in node):
            phantom_ids.add(nid)
            del nodes[nid]
    if phantom_ids:
        print(f"  Removed {len(phantom_ids)} phantom law_section node(s): "
              f"{', '.join(sorted(phantom_ids))}")
        # Clean up hyperedges and paragraph_index
        for edge in hyperedges:
            edge["sections"] = [s for s in edge["sections"]
                                if s["id"] not in phantom_ids]
        for pid in phantom_ids:
            paragraph_index.pop(pid, None)

    # Sort nodes by type then id
    node_list = sorted(nodes.values(), key=lambda n: (n["type"], n["id"]))

    # Statistics
    by_source = {}
    for n in node_list:
        if n["type"] == "document":
            src = n.get("law_source", "unknown")
            by_source[src] = by_source.get(src, 0) + 1

    law_sections = [n for n in node_list if n["type"] in ("law_section", "law_section_sub")]
    chapters_list = [n for n in node_list if n["type"] == "chapter"]
    by_law_sections = {}
    by_law_chapters = {}
    for n in law_sections:
        law = n.get("law", "unknown")
        by_law_sections[law] = by_law_sections.get(law, 0) + 1
    for n in chapters_list:
        law = n.get("law", "unknown")
        by_law_chapters[law] = by_law_chapters.get(law, 0) + 1
    court_rulings = [n for n in node_list if n["type"] == "court_ruling"]
    by_court = {}
    for n in court_rulings:
        src = n.get("law_source", "unknown")
        by_court[src] = by_court.get(src, 0) + 1

    stats = {
        "total_nodes": len(node_list),
        "documents": sum(1 for n in node_list if n["type"] == "document"),
        "documents_by_source": by_source,
        "court_rulings": len(court_rulings),
        "court_rulings_by_court": by_court,
        "chapters": len(chapters_list),
        "chapters_by_law": by_law_chapters,
        "law_sections": len(law_sections),
        "law_sections_by_law": by_law_sections,
        "law_sections_with_documents": sum(
            1 for n in law_sections if n.get("has_documents", True)
        ),
        "law_sections_without_documents": sum(
            1 for n in law_sections if not n.get("has_documents", True)
        ),
        "themes": sum(1 for n in node_list if n["type"] == "theme"),
        "concepts": sum(1 for n in node_list if n["type"] == "concept"),
        "law_texts": sum(1 for n in node_list if n["type"] == "law_text"),
        "regulation_texts": sum(1 for n in node_list if n["type"] == "regulation_text"),
        "preparatory_works": sum(1 for n in node_list if n["type"] == "preparatory_work"),
        "circulars": sum(1 for n in node_list if n["type"] == "circular"),
        "hyperedges": len(hyperedges),
        "cross_refs_resolved": resolved,
        "cross_refs_dropped": dropped,
        "paragraph_index_sections": len(paragraph_index),
    }

    from datetime import date

    all_source_labels = [s["label"] for s in LAW_SOURCES] + [
        "KDD (Kommunal- og distriktsdepartementet, PBL)",
        "Byggesaksforskriften (SAK10)",
        "Sivilombudet",
        "Rettspraksis (Høyesterett og lagmannsrett)",
    ]
    sources_desc = " + ".join(all_source_labels)
    all_source_ids = [s["id"] for s in LAW_SOURCES] + ["kdd", "sak10", "sivilombudet", "hr", "lg"]
    hypergraph = {
        "$schema": "hypergraph-v2",
        "description": f"Hypergraf over tolkningsuttalelser: {sources_desc}",
        "generated": date.today().isoformat(),
        "sources": all_source_ids,
        "regulation_stack": {
            "description": "Hierarki: lov → forskrift → forskrift",
            "layers": [
                {"id": "pbl", "type": "lov", "label": "Plan- og bygningsloven"},
                {"id": "sak10", "type": "forskrift", "label": "Byggesaksforskriften (SAK10)",
                 "hjemmel": "pbl"},
                {"id": "tek17", "type": "forskrift", "label": "Byggteknisk forskrift (TEK17)",
                 "hjemmel": "pbl"},
            ],
        },
        "stats": stats,
        "nodes": node_list,
        "hyperedges": hyperedges,
        "paragraph_index": paragraph_index,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(hypergraph, f, ensure_ascii=False, indent=2)

    print(f"\nHypergraph written to {OUTPUT_FILE}")
    print(f"  Nodes:      {stats['total_nodes']}")
    print(f"    Documents:      {stats['documents']} ({by_source})")
    print(f"    Court rulings:  {stats['court_rulings']} ({by_court})")
    print(f"    Chapters:       {stats['chapters']}")
    print(f"    Law sections:   {stats['law_sections']}"
          f" ({stats['law_sections_with_documents']} with docs,"
          f" {stats['law_sections_without_documents']} without)")
    print(f"    Themes:         {stats['themes']}")
    print(f"    Concepts:       {stats['concepts']}")
    print(f"    Law texts:      {stats['law_texts']}")
    print(f"    Regulations:    {stats['regulation_texts']}")
    print(f"    Prep. works:    {stats['preparatory_works']}")
    print(f"    Circulars:      {stats['circulars']}")
    print(f"  Hyperedges: {stats['hyperedges']}")
    print(f"  Paragraph index: {stats['paragraph_index_sections']} sections")


if __name__ == "__main__":
    build_hypergraph()
