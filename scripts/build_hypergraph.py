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
    DATA_DIR / "veileder",      # DiBK-veiledninger TEK17 + SAK10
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

            # Resolve related references to section/chapter IDs
            related_refs = fm.get("related", [])
            section_ids = _resolve_related_to_section_ids(related_refs)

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
        mapping = yaml.safe_load(f)

    if not mapping:
        return 0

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
            "label": (f"{law_abbrev} § {section} bokstav {letter}"
                      if letter != "gen"
                      else f"{law_abbrev} § {section} (generell)"),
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
    "dok:data:kdd-2023-dispensasjon-vindkraft": ["fordel-ulempe-vurdering"],
    "dok:data:kdd-2025-dispensasjon-statlig-reguleringsplan": ["enkeltvedtak", "fordel-ulempe-vurdering"],
    "dok:data:kdd-2022-22_3006": ["tiltaksbegrep", "byggegrense"],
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

    # --- Split §4-1 veiledning into per-bokstav nodes ---
    split_veiledning_41(nodes, hyperedges, paragraph_index)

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
