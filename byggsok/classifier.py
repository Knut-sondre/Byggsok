#!/usr/bin/env python3
"""
LLM classifier for mapping natural-language questions
to relevant law sections in PBL, SAK10 and TEK17.

Supports two workflows:
1. **Three-stage** (recommended, ~2800 tokens):
   - build_chapter_context() → LLM picks 3-5 chapters
   - build_section_detail() → LLM picks 1-8 sections
   - read_section_texts() → full legal text for selected sections

2. **Legacy single-stage** (~5000 tokens):
   - classification_context() → LLM picks 1-5 sections from flat list

Usage (three-stage):
    from byggsok.classifier import (
        build_chapter_context, parse_chapters,
        build_section_detail, read_section_texts,
        theme_context, parse_themes, parse_classification,
    )

    # Step 1: Read chapter overview (~720 tokens)
    ctx = build_chapter_context()
    # LLM selects chapters → [["pbl", 1], ["pbl", 12], ["sak10", 4]]

    # Step 2: Read enriched sections for selected chapters (~800 tokens)
    detail = build_section_detail([("pbl", 1), ("pbl", 12), ("sak10", 4)])
    # LLM selects sections → ["lov:pbl§1-7", "lov:pbl§12-15"]

    # Step 3: Read full legal text for selected sections (~1300 tokens)
    texts = read_section_texts(["lov:pbl§1-7", "lov:pbl§12-15"])

Usage (legacy):
    from byggsok.classifier import classify
    sections = classify("Kan jeg bygge garasje uten å søke?")
    # -> ["lov:pbl§20-5", "lov:sak10§4-1", "lov:pbl§20-1"]
"""

from __future__ import annotations

import json
import logging
import os
import re
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

try:
    import yaml
except ImportError:
    yaml = None  # type: ignore[assignment]

try:
    import anthropic
except ImportError:
    anthropic = None  # type: ignore[assignment]


DATA_DIR = Path(__file__).resolve().parent.parent / "data"

STRUCTURE_FILES = {
    "pbl": DATA_DIR / "pbl_struktur.yaml",
    "sak10": DATA_DIR / "sak10_struktur.yaml",
    "tek17": DATA_DIR / "tek17_struktur.yaml",
}

HIERARCHY_FILE = DATA_DIR / "regulation_hierarchy.yaml"

LAW_LABELS = {
    "pbl": "Plan- og bygningsloven (PBL)",
    "sak10": "Byggesaksforskriften (SAK10)",
    "tek17": "Byggteknisk forskrift (TEK17)",
}

# ---------------------------------------------------------------------------
# Three-stage classification: chapter → section → legal text
# ---------------------------------------------------------------------------

# Curated chapter descriptors for stage 1.
# Each entry maps (law_id, chapter_number) to a short keyword string
# that disambiguates the chapter for LLM classification.
CHAPTER_KEYWORDS: dict[tuple[str, int], str] = {
    # PBL
    ("pbl", 1): "formål, virkeområde, tiltaksbegrep(§1-6), felles plan+byggesak/rammetillatelse(§1-7), strandsone/100m-forbud(§1-8), klage(§1-9)",
    ("pbl", 2): "kart, geodata, grunnundersøkelser, naturfareutredninger",
    ("pbl", 3): "planleggingsmyndighet (kommune/region/stat)",
    ("pbl", 4): "planprogram, konsekvensutredning, ROS-analyse",
    ("pbl", 5): "medvirkning, høring, offentlig ettersyn, innsigelse, mekling",
    ("pbl", 6): "statlige planretningslinjer, statlig arealplan/reguleringsplan",
    ("pbl", 7): "regional planstrategi",
    ("pbl", 8): "regional plan, regional planbestemmelse, virkning",
    ("pbl", 9): "interkommunalt plansamarbeid",
    ("pbl", 10): "kommunal planstrategi",
    ("pbl", 11): "kommuneplan, samfunnsdel, arealdel, arealformål, hensynssoner, rettsvirkning, plankrav",
    ("pbl", 12): "reguleringsplan, områderegulering, detaljregulering, arealformål, rettsvirkning, felles plan+byggesøknad(§12-15)",
    ("pbl", 13): "midlertidig forbud mot tiltak, bygge-/deleforbud, varighet",
    ("pbl", 14): "konsekvensutredninger, naturmangfold, virkeområde",
    ("pbl", 15): "innløsning, ekspropriasjon, grunneierrettigheter, erstatning",
    ("pbl", 16): "utbyggingsavtale, avtalens innhold, forutsetninger, klage",
    ("pbl", 17): "opparbeidelsesplikt veg/vann/avløp, uteoppholdsareal, parkering",
    ("pbl", 18): "refusjon, fordeling av utgifter til veg/vann/avløp",
    ("pbl", 19): "dispensasjon, vilkår, midlertidig dispensasjon, dispensasjonsmyndighet",
    ("pbl", 20): "søknadsplikt, søknadspliktige tiltak(§20-1), unntak(§20-5), tiltakshaver(§20-4), bruksendring",
    ("pbl", 21): "søknadsbehandling, forhåndskonferanse, nabovarsel(§21-3), rammetillatelse(§21-4), saksbehandlingsfrister(§21-7), ferdigattest, bortfall",
    ("pbl", 22): "sentral godkjenning, foretak, ansvarsrett",
    ("pbl", 23): "ansvar: søker/prosjekterende/utførende/kontrollerende, kvalifikasjonskrav",
    ("pbl", 24): "kvalitetssikring, kontroll, prosjektering, utførelse",
    ("pbl", 25): "tilsyn, tilsynsplikt, eksisterende byggverk",
    ("pbl", 26): "opprettelse og endring av eiendom, fradeling",
    ("pbl", 27): "infrastruktur: vannforsyning, avløp, atkomst, fjernvarme",
    ("pbl", 28): "byggetomta, byggegrunn, nabogrunn, gjerde, overvann, sikring basseng/brønn",
    ("pbl", 29): "krav til tiltaket: utforming, plassering, høyde, avstand nabogrense(§29-4), universell utforming(§29-3), tekniske krav",
    ("pbl", 30): "særskilte tiltak: driftsbygning landbruk, farlige byggverk, skilt/reklame, midlertidige bygg",
    ("pbl", 31): "eksisterende byggverk: vedlikeholdsplikt(§31-1), krav ved tiltak(§31-2), planstrid(§31-3), unntak(§31-4), riving, sikring",
    ("pbl", 32): "ulovlighetsoppfølging: pålegg, stans, tvangsmulkt, overtredelsesgebyr, straff",
    ("pbl", 33): "gebyr, undersøkelse på fast eiendom",
    ("pbl", 34): "ikrafttreden, overgangsbestemmelser",
    ("pbl", 35): "endringer i annet lovverk",
    # SAK10
    ("sak10", 1): "generelle bestemmelser, definisjoner, virkeområde",
    ("sak10", 2): "søknadspliktige tiltak, oppdeling boenhet, bruksendring",
    ("sak10", 3): "tiltak tiltakshaver kan forestå, mindre tiltak, driftsbygning, fasadeendring",
    ("sak10", 4): "unntak fra byggesaksbehandling: garasje, uthus, tilbygg, levegg, avstandskrav, plassering",
    ("sak10", 5): "søknad og dokumentasjon, nabovarsling",
    ("sak10", 6): "kommunens saksbehandling, vilkår, dispensasjon",
    ("sak10", 7): "tidsfrister: 3-ukersfrist, 12-ukersfrist, oversittelse",
    ("sak10", 8): "ferdigstillelse, ferdigattest, midlertidig brukstillatelse",
    ("sak10", 9): "foretak og tiltaksklasser, inndeling",
    ("sak10", 10): "krav til kvalitetssikring",
    ("sak10", 11): "utdanning og praksis, kvalifikasjonskrav",
    ("sak10", 12): "ansvar: søker/prosjekterende/utførende/kontrollerende",
    ("sak10", 13): "sentral godkjenning for ansvarsrett",
    ("sak10", 14): "kontroll av tiltak, obligatorisk uavhengig kontroll",
    ("sak10", 15): "kommunens tilsyn, strategi, rapportering",
    ("sak10", 16): "overtredelsesgebyr",
    ("sak10", 17): "refusjon",
    ("sak10", 18): "utbyggingsavtaler",
    ("sak10", 19): "bevaringsverdige bygninger, pålegg om utbedring",
    ("sak10", 20): "ikrafttreden, overgangsbestemmelser",
    # TEK17
    ("tek17", 1): "felles bestemmelser, definisjoner, virkeområde, bruksendring",
    ("tek17", 2): "dokumentasjon for oppfyllelse av krav, funksjonskrav",
    ("tek17", 3): "dokumentasjon av byggevarer",
    ("tek17", 4): "FDV-dokumentasjon, forvaltning, drift, vedlikehold",
    ("tek17", 5): "grad av utnytting: BRA, BYA, tomteutnyttelse",
    ("tek17", 6): "beregnings- og måleregler: etasje, høyde, avstand, gesims",
    ("tek17", 7): "sikkerhet mot naturpåkjenninger: flom, skred, stormflo",
    ("tek17", 8): "uteareal: uteoppholdsareal, universell utforming, parkering, gangatkomst",
    ("tek17", 9): "ytre miljø: avfall, miljøgifter, forurensning",
    ("tek17", 10): "konstruksjonssikkerhet: bæreevne, stabilitet",
    ("tek17", 11): "sikkerhet ved brann: brannklasser, rømning, brannceller, brannspredning, avstand mellom bygg",
    ("tek17", 12): "planløsning: boenhet, tilgjengelighet, universell utforming, trapp, balkong, bod",
    ("tek17", 13): "inneklima og helse: ventilasjon, lys, fukt, radon, støy",
    ("tek17", 14): "energi: energikrav, energieffektivitet, energiforsyning",
    ("tek17", 15): "installasjoner: vann, avløp, heis, elektro, ventilasjon, drenering",
    ("tek17", 16): "sikkerhetskontroll av heis",
    ("tek17", 17): "klima og livsløp, klimagassregnskap",
    ("tek17", 18): "ikrafttredelse, overgangsbestemmelser",
}


def build_chapter_context() -> str:
    """Build a curated chapter overview for stage 1 classification (~720 tokens).

    Returns a hierarchical view of all laws with Del → Kap structure
    and curated keywords per chapter for disambiguation.
    Enriched with hierarchy hints from regulation_hierarchy.yaml.
    """
    hierarchy = _load_hierarchy()

    # Build reverse mapping: PBL chapter → [(reg_short, reg_chapters, desc)]
    pbl_ch_to_regs: dict[int, list[tuple[str, list[int], str]]] = {}
    reg_headers: dict[str, str] = {}  # reg_id → header hint
    reg_ch_to_pbl: dict[tuple[str, int], str] = {}  # (reg_id, ch) → hint

    if hierarchy:
        for reg_id, reg in hierarchy.get("regulations", {}).items():
            short = reg.get("short", reg_id.upper())
            hjemmel_ch = reg.get("hjemmel_chapters", [])
            reg_headers[reg_id] = (
                f"  ⬆ Forskrift til PBL (hjemmel kap. "
                f"{', '.join(str(c) for c in hjemmel_ch)})"
            )
            for ch_num, ch_map in reg.get("chapter_implements", {}).items():
                ch_int = int(ch_num)
                desc = ch_map.get("description", "")
                for pbl_ch in ch_map.get("pbl_chapters", []):
                    pbl_ch_to_regs.setdefault(pbl_ch, []).append(
                        (short, [ch_int], desc)
                    )
                pbl_refs = ch_map.get("pbl_chapters", [])
                if pbl_refs:
                    reg_ch_to_pbl[(reg_id, ch_int)] = (
                        f" [→PBL kap.{','.join(str(c) for c in pbl_refs)}]"
                    )

    lines: list[str] = []
    for law_id in ("pbl", "sak10", "tek17"):
        data = _load_structure(law_id)
        parts = data.get("parts", {})
        chapters = data.get("chapters", {})
        lines.append(f"=== {LAW_LABELS[law_id]} ===")

        # Regulation header hint
        if law_id in reg_headers:
            lines.append(reg_headers[law_id])

        if parts:
            for p_num in sorted(parts.keys()):
                p = parts[p_num]
                lines.append(f"Del {p_num}: {p['title']}")
                for cn in p.get("chapters", []):
                    ch = chapters.get(cn, {})
                    kw = CHAPTER_KEYWORDS.get((law_id, cn), "")
                    kw_str = f" — {kw}" if kw else ""
                    # Add hierarchy suffix for regulation chapters
                    hier = reg_ch_to_pbl.get((law_id, cn), "")
                    lines.append(
                        f"  Kap {cn}: {ch.get('title', '?')}{kw_str}{hier}"
                    )
        else:
            for cn in sorted(chapters.keys(), key=lambda x: int(x)):
                ch = chapters[cn]
                kw = CHAPTER_KEYWORDS.get((law_id, cn), "")
                kw_str = f" — {kw}" if kw else ""
                hier = reg_ch_to_pbl.get((law_id, cn), "")
                lines.append(
                    f"  Kap {cn}: {ch.get('title', '?')}{kw_str}{hier}"
                )

        # After PBL chapters, add a summary of implementing regulations
        if law_id == "pbl" and pbl_ch_to_regs:
            lines.append("  ---")
            lines.append(
                "  NB: For operative regler, se SAK10 (prosedyre) og TEK17 (teknikk)"
            )

        lines.append("")
    return "\n".join(lines)


def _valid_chapters() -> set[tuple[str, int]]:
    """Build a set of all valid (law_id, chapter_number) tuples."""
    chapters: set[tuple[str, int]] = set()
    for law_id in ("pbl", "sak10", "tek17"):
        data = _load_structure(law_id)
        for ch_num in data.get("chapters", {}):
            chapters.add((law_id, int(ch_num)))
    return chapters


def parse_chapters(text: str) -> list[tuple[str, int]]:
    """Parse chapter selection from LLM output.

    Accepts JSON like [["pbl", 1], ["pbl", 12], ["sak10", 4]]
    and validates against existing chapters.
    """
    text = text.strip()
    start = text.find("[")
    end = text.rfind("]")
    if start == -1 or end == -1:
        return []

    try:
        raw = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return []

    if not isinstance(raw, list):
        return []

    valid = _valid_chapters()
    result: list[tuple[str, int]] = []
    for item in raw:
        if isinstance(item, list) and len(item) == 2:
            law_id, ch_num = item[0], item[1]
            if isinstance(law_id, str) and isinstance(ch_num, int):
                pair = (law_id, ch_num)
                if pair in valid and pair not in result:
                    result.append(pair)

    return result[:7]


def _load_lovdata_cache(law_id: str) -> dict[str, dict]:
    """Load lovdata cache and return a dict mapping section number to data."""
    cache_file = DATA_DIR / "lovdata_cache" / f"{law_id}_sections.json"
    if not cache_file.exists():
        return {}
    with open(cache_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {s["number"]: s for s in data.get("sections", [])}


def _extract_cross_refs(text: str) -> list[str]:
    """Extract paragraph references (§ X-Y patterns) from legal text."""
    refs = re.findall(r"§§?\s*(\d+-\d+[a-z]?)", text)
    return list(dict.fromkeys(refs))[:6]


def _extract_legal_terms(text: str) -> list[str]:
    """Extract distinguishing legal terms from legal text."""
    terms = []
    text_lower = text.lower()
    for term in [
        "reguleringsplan", "plankrav", "arealformål", "arealdel",
        "boligbebyggelse", "rettsvirkning", "bindende", "vesentlige virkninger",
        "rammetillatelse", "byggetillatelse", "søknad", "tillatelse",
        "dispensasjon", "strandsone", "100-meter", "nabogrense",
        "bruksendring", "universell utforming", "eksisterende byggverk",
        "søknadsplikt", "unntak", "ansvarsrett", "tiltaksklasse",
        "ferdigattest", "midlertidig", "oppføring", "bygning",
        "riving", "tvangsmulkt", "overtredelsesgebyr", "innsigelse",
        "utbyggingsavtale", "ekspropriasjon", "refusjon",
        "boenhet", "tilgjengelighet", "brannkrav", "ventilasjon",
        "energikrav", "konstruksjonssikkerhet", "overvann",
        "uteoppholdsareal", "parkering", "avstand",
        "større bygge-", "planforslag", "kommuneplan",
    ]:
        if term in text_lower:
            terms.append(term)
    return terms[:5]


# Bokstav sub-section hints shown in build_section_detail() for long sections.
# Helps LLM/user understand what each bokstav covers without reading full text.
_SECTION_BOKSTAV_HINTS: dict[str, dict[str, str]] = {
    "pbl:20-1": {
        "a": "oppføring, tilbygg, påbygg, plassering av bygning/konstruksjon/anlegg",
        "b": "vesentlig endring eller reparasjon",
        "c": "fasadeendring",
        "d": "bruksendring, vesentlig utvidelse/endring av drift",
        "e": "riving",
        "f": "bygningstekniske installasjoner",
        "g": "oppdeling/sammenføyning av bruksenheter",
        "h": "innhegning mot veg",
        "i": "skilt- og reklameinnretninger",
        "j": "midlertidige tiltak",
        "k": "vesentlig terrenginngrep",
        "l": "veg, parkering, landingsplass",
        "m": "eiendom/fradeling/matrikkel",
        "n": "hovedombygging",
    },
    "sak10:4-1": {
        "a": "frittliggende bygning ≤ 50 m² (garasje, bod, uthus)",
        "b": "tilbygg ≤ 15 m²",
        "c": "frittliggende byggverk jordbruk/skogbruk ≤ 15 m²",
        "d": "terrasser ≤ 1,0 m høyde",
        "e": "mindre tiltak i eksisterende byggverk (vegg, våtrom, ildsted)",
        "f": "mindre tiltak utendørs (levegg, forstøtningsmur, antenne, graving)",
    },
    "sak10:4-3": {
        "a": "offentlige veganlegg (veglov)",
        "b": "vannkraftanlegg/vassdrag (konsesjon)",
        "c": "elektrisk energi/fjernvarme (energiloven)",
        "d": "fornybar energi til havs (havenergilova)",
        "e": "landbruksveier (skogbrukslova/jordlova)",
        "f": "flytende akvakulturanlegg (akvakulturloven)",
        "g": "steinbrudd/gruver/massetak (mineralloven)",
        "h": "gjerder/anlegg reindrift (reindriftsloven)",
    },
    "sak10:8-1": {
        "ledd1": "ferdigattest — generelle regler og unntak",
        "ledd3": "midlertidig brukstillatelse — krav og prosess",
        "ledd6": "ferdigattest for eldre byggesaker (1998-2010)",
    },
    "sak10:5-4": {
        "a-d": "tiltakshaver, eiendom, art, størrelse",
        "e-g": "plangrunnlag, universell utforming, naturfare",
        "h-j": "konsekvensanalyse, minsteavstand, infrastruktur",
        "k-q": "dispensasjon, tegninger, nabovarsel, ansvarsrett",
    },
    "sak10:16-1": {
        "a": "tiltak uten tillatelse (gebyr 10k-200k kr)",
        "b": "ulovlig bruk (gebyr 10k-200k kr)",
        "c": "prosjektering/utførelse i strid (gebyr 10k-200k kr)",
        "d-h": "foretak/kontroll/pålegg/plan/opplysninger (gebyr 10k-100k kr)",
    },
    "sak10:12-3": {
        "a": "kvalitetssikre prosjektering, produktdokumentasjon",
        "b": "situasjonsplan og situasjonskart",
        "e": "koordinere grensesnitt mot andre prosjekterende",
        "f": "gjennomføringsplan, kontroll, samsvarserklæring",
    },
    "tek17:1-2": {
        "ledd1": "driftsbygninger landbruk — unntak kap. 8/12/13/14",
        "ledd2": "fritidsbolig/liten bolig ≤30m² — unntak",
        "ledd6": "studentboliger — unntak universell utforming",
        "ledd8": "bruksendring tilleggsdel↔hoveddel — unntak",
    },
    "tek17:1-3": {
        "a": "boenhet — definisjon",
        "b": "byggverk — definisjon",
        "l": "rom for varig opphold — definisjon",
        "m": "trinnfri — definisjon (25mm terskel)",
    },
    "tek17:7-2": {
        "ledd2": "sikkerhetsklasser F1/F2/F3 flom",
        "ledd5": "sikringstiltak mot flom",
    },
    "tek17:7-3": {
        "ledd2": "sikkerhetsklasser S1/S2/S3 skred + tiltakskategorier",
        "ledd3": "sikringstiltak mot skred",
    },
    "tek17:11-12": {
        "a-c": "brannslokkeanlegg (sprinkler, RK4, overbygd gård)",
        "ledd2": "brannalarmanlegg",
        "ledd3": "ledesystem rømning",
    },
    "tek17:12-6": {
        "ledd3": "krav til trapp",
        "ledd4": "krav til rampe",
        "ledd5": "tilgjengelig boenhet (trinnfri, heis)",
        "ledd6": "universell utforming (korridor, trapp, rampe)",
    },
}


def build_section_detail(chapters: list[tuple[str, int]]) -> str:
    """Build enriched section list for selected chapters (stage 2, ~150 tok/kap).

    Shows all sections with title, cross-references, and key legal terms
    extracted from the legal text in lovdata_cache.
    Enriched with hierarchy hints showing implementing regulation sections.
    """
    hierarchy = _load_hierarchy()

    # Build PBL section → implementing regulation section hints
    pbl_sec_hints: dict[str, list[str]] = {}
    reg_ch_hints: dict[tuple[str, int], str] = {}
    if hierarchy:
        for reg_id, reg in hierarchy.get("regulations", {}).items():
            short = reg.get("short", reg_id.upper())
            # Section-level hints
            for reg_sec, mapping in reg.get("section_implements", {}).items():
                desc = mapping.get("description", "")
                for pbl_sec in mapping.get("pbl", []):
                    hint = f"    → {short} § {reg_sec}: {desc}"
                    pbl_sec_hints.setdefault(pbl_sec, []).append(hint)
            # Chapter-level hints for regulation chapters
            for ch_num, ch_map in reg.get("chapter_implements", {}).items():
                pbl_refs = ch_map.get("pbl_chapters", [])
                desc = ch_map.get("description", "")
                if pbl_refs:
                    reg_ch_hints[(reg_id, int(ch_num))] = (
                        f"  → Implementerer PBL kap. "
                        f"{', '.join(str(c) for c in pbl_refs)} — {desc}"
                    )

    lines: list[str] = []
    caches: dict[str, dict[str, dict]] = {}

    # Always include PBL chapter 1 (Fellesbestemmelser) — cross-cutting
    # provisions that frame the entire law (§ 1-6 tiltak, § 1-8 strandsone,
    # § 1-9 klage etc.). Cost: ~212 tokens. Prevents systematic misses.
    fellesdel = ("pbl", 1)
    has_fellesdel = any(
        law_id == "pbl" and ch == 1 for law_id, ch in chapters
    )
    if not has_fellesdel:
        chapters = [fellesdel] + list(chapters)

    for law_id, ch_num in chapters:
        if law_id not in caches:
            caches[law_id] = _load_lovdata_cache(law_id)
        cache = caches[law_id]

        data = _load_structure(law_id)
        ch = data.get("chapters", {}).get(ch_num, {})
        if not ch:
            continue

        auto_tag = ""
        if law_id == "pbl" and ch_num == 1 and not has_fellesdel:
            auto_tag = "  [Fellesdel — alltid inkludert]"
        lines.append(
            f"Kap {ch_num}: {ch['title']} ({law_id.upper()}){auto_tag}"
        )

        # Add regulation chapter → PBL hint
        ch_hint = reg_ch_hints.get((law_id, ch_num))
        if ch_hint:
            lines.append(ch_hint)

        for sec_num, sec_title in ch.get("sections", {}).items():
            sec_data = cache.get(sec_num, {})
            ft = sec_data.get("full_text", "")
            refs = _extract_cross_refs(ft)
            terms = _extract_legal_terms(ft)

            extras: list[str] = []
            if refs:
                extras.append("refs: §" + "§".join(refs))
            if terms:
                extras.append("[" + ", ".join(terms) + "]")

            suffix = f"  ({'; '.join(extras)})" if extras else ""
            lines.append(f"  § {sec_num}: {sec_title}{suffix}")

            # Add PBL section → regulation section hints
            if law_id == "pbl" and sec_num in pbl_sec_hints:
                for hint in pbl_sec_hints[sec_num]:
                    lines.append(hint)

            # Add bokstav sub-section hints with selectable IDs
            # Dynamic: from hypergraph sub-nodes (covers all 39 sections)
            section_id = f"lov:{law_id}§{sec_num}"
            dyn_hints = _load_bokstav_hints().get(section_id, [])
            if dyn_hints:
                for bokstav, title, sub_id, *rest in dyn_hints:
                    thematic = rest[0] if rest else False
                    if thematic:
                        lines.append(f"    • {title}  → ID: {sub_id}")
                    else:
                        lines.append(f"    {bokstav}) {title}  → ID: {sub_id}")
            else:
                # Fallback: static hints for sections not yet in hypergraph
                bokstav_info = _SECTION_BOKSTAV_HINTS.get(
                    f"{law_id}:{sec_num}"
                )
                if bokstav_info:
                    for letter, desc in bokstav_info.items():
                        sub_id_s = f"lov:{law_id}§{sec_num}-{letter}"
                        lines.append(
                            f"    {letter}) {desc}  → ID: {sub_id_s}"
                        )
        lines.append("")

    return "\n".join(lines)


_LEDD_WORDS = {
    "første": 1, "andre": 2, "annet": 2, "tredje": 3, "fjerde": 4,
    "femte": 5, "sjette": 6, "syvende": 7, "sjuende": 7, "åttende": 8,
    "niende": 9,
}

_VEIL_HEADER_RE = re.compile(
    r"^Veiledning til\s+"
    r"(?:(første|andre|annet|tredje|fjerde|femte|sjette|syvende|sjuende|åttende|niende)\s+ledd\s*)?"
    r"(?:bokstav\s+([a-z]))?"
    r"(?:\s*nr\.\s*(\d+))?\s*$",
    re.IGNORECASE,
)
_VEIL_BOKSTAV_RE = re.compile(
    r"^Veiledning til\s+bokstav\s+([a-z])(?:\s*nr\.\s*(\d+))?\s*$",
    re.IGNORECASE,
)


def _find_guidance_section(body: str, target_key: str) -> str | None:
    """Extract a specific section from guidance text by its key.

    Keys follow the same convention as build_hypergraph: "a", "ledd2",
    "ledd2-a", "a-nr1", "intro", etc.

    Returns the section text, or None if not found.
    """
    lines = body.split("\n")
    boundaries: list[tuple[str, int]] = []

    for i, line in enumerate(lines):
        s = line.strip()

        if s.startswith("Innledning til veiledning"):
            boundaries.append(("intro", i))
            continue

        # "Veiledning til bestemmelsen" — general intro, treated as boundary
        if re.match(r"^Veiledning til bestemmelsen\s*$", s, re.IGNORECASE):
            boundaries.append(("intro", i))
            continue

        m = _VEIL_HEADER_RE.match(s)
        if m:
            ledd_word, bokstav, nr = m.group(1), m.group(2), m.group(3)
            ledd_num = _LEDD_WORDS.get(ledd_word.lower()) if ledd_word else None

            if bokstav:
                key = f"ledd{ledd_num}-{bokstav}" if (ledd_num and ledd_num > 1) else bokstav
                if nr:
                    key += f"-nr{nr}"
            elif ledd_num:
                key = f"ledd{ledd_num}"
            else:
                continue
            boundaries.append((key, i))
            continue

        m2 = _VEIL_BOKSTAV_RE.match(s)
        if m2:
            bokstav = m2.group(1)
            nr = m2.group(2)
            key = f"{bokstav}-nr{nr}" if nr else bokstav
            boundaries.append((key, i))

    if not boundaries:
        return None

    # Find the target section
    for idx, (key, start_line) in enumerate(boundaries):
        if key == target_key:
            end_line = boundaries[idx + 1][1] if idx + 1 < len(boundaries) else len(lines)
            section = "\n".join(lines[start_line:end_line]).strip()
            return section

    # For sub-item keys like "a-nr1", try to find within parent "a" section
    if "-nr" in target_key:
        parent = target_key.split("-nr")[0]
        return _find_guidance_section(body, parent)

    return None


# ---------------------------------------------------------------------------
# Veiledning path resolution
# ---------------------------------------------------------------------------

_VEILEDNING_DIR = DATA_DIR / "veiledning"
_VEILEDNING_DIR_MAP = {"sak10": "SAK10", "tek17": "Tek-17"}


def _veiledning_path(law_id: str, sec_num: str) -> tuple[Path | None, bool]:
    """Resolve path to veiledning for a section.

    Returns (path, is_folder). path is None if not found.
    For single-file: path is the .md file.
    For folder: path is the directory containing _meta.yaml + sub-files.
    """
    folder_name = _VEILEDNING_DIR_MAP.get(law_id)
    if not folder_name:
        return None, False
    base = _VEILEDNING_DIR / folder_name
    # Check folder-format first (more specific)
    folder_path = base / f"{law_id}-{sec_num}"
    if folder_path.is_dir():
        return folder_path, True
    # Single-file format
    file_path = base / f"{law_id}-{sec_num}.md"
    if file_path.exists():
        return file_path, False
    return None, False


def _extract_veiledning_body(text: str) -> str:
    """Extract only the veiledning (guidance) part from a file's text.

    Handles three patterns:
    - Files with '## Bestemmelse' + '## Veiledning': returns after '## Veiledning'
    - Files starting with '## Veiledning': returns after that header
    - Files without either marker (e.g. intro.md): returns the full text
    """
    # Split on '## Veiledning' header
    marker = "\n## Veiledning\n"
    idx = text.find(marker)
    if idx >= 0:
        return text[idx + len(marker):].strip()
    # Check if file starts with '## Veiledning'
    if text.startswith("## Veiledning\n"):
        return text[len("## Veiledning\n"):].strip()
    # No marker — return full text (e.g. intro.md without headers)
    return text.strip()


def _natural_sort_key(filename: str) -> tuple:
    """Sort key for veiledning sub-files: intro first, then ledd1..N, then a..z."""
    name = filename.removesuffix(".md")
    if name == "intro":
        return (0, 0, "")
    # leddN or leddN-X
    m = re.match(r"ledd(\d+)(.*)", name)
    if m:
        return (1, int(m.group(1)), m.group(2))
    # single letters a, b, c, ...
    if re.match(r"^[a-z]$", name):
        return (2, 0, name)
    # e1, e2, f1, etc. (numbered sub-items)
    m = re.match(r"([a-z])(\d+)", name)
    if m:
        return (2, int(m.group(2)), m.group(1))
    return (3, 0, name)


def _load_guidance_text(
    law_id: str, sec_num: str, max_chars: int = 3000, bokstav: str = "",
) -> str:
    """Load DiBK guidance text for a SAK10/TEK17 section.

    Returns truncated guidance body, or empty string if not available.
    Only relevant for SAK10 and TEK17 (not PBL).

    Supports two on-disk formats:
    - Single-file: e.g. data/veiledning/SAK10/sak10-4-2.md
    - Folder: e.g. data/veiledning/SAK10/sak10-4-1/ with sub-files

    When bokstav is provided (e.g. "a", "ledd2", "ledd3"), extracts only
    the matching section from the veiledning file/folder.
    """
    if law_id not in ("sak10", "tek17"):
        return ""

    path, is_folder = _veiledning_path(law_id, sec_num)
    if path is None:
        return ""

    if is_folder:
        body = _load_guidance_folder(path, bokstav, max_chars)
    else:
        body = _load_guidance_single_file(path, bokstav)

    if not body:
        return ""

    return _truncate_guidance(body, max_chars)


def _load_guidance_single_file(path: Path, bokstav: str) -> str:
    """Load guidance from a single .md file (new structured format)."""
    text = path.read_text(encoding="utf-8")
    # Strip YAML frontmatter
    parts = text.split("---", 2)
    body = parts[2].strip() if len(parts) >= 3 else text
    # Extract only the veiledning part (skip ## Bestemmelse block)
    body = _extract_veiledning_body(body)
    # Remove chapter header line (e.g. "Kapittel 4 Tiltak som...")
    body = re.sub(r"^Kapittel \d+\S*\s.*\n+", "", body)
    # Remove section header (already shown in regulation text)
    body = re.sub(r"^##\s*§\s*\S+\..*\n+", "", body)
    body = body.strip()
    if not body:
        return ""

    # Sub-node-aware: extract only the relevant section
    if bokstav:
        section = _find_guidance_section(body, bokstav)
        if section:
            body = section

    return body


def _load_guidance_folder(folder: Path, bokstav: str, max_chars: int) -> str:
    """Load guidance from a folder-format section.

    With bokstav: loads the specific sub-file (a.md, ledd2.md, etc.)
    Without bokstav: concatenates all sub-files in natural order.
    """
    if bokstav:
        # Map bokstav key to filename
        target = folder / f"{bokstav}.md"
        if target.exists():
            text = target.read_text(encoding="utf-8")
            return _extract_veiledning_body(text)
        # Fallback: try intro.md
        intro = folder / "intro.md"
        if intro.exists():
            text = intro.read_text(encoding="utf-8")
            return _extract_veiledning_body(text)
        return ""

    # No bokstav: concatenate all sub-files
    md_files = sorted(
        [f for f in folder.iterdir()
         if f.suffix == ".md" and f.name != "_meta.yaml"],
        key=lambda f: _natural_sort_key(f.name),
    )
    parts: list[str] = []
    chars = 0
    for f in md_files:
        text = f.read_text(encoding="utf-8")
        body = _extract_veiledning_body(text)
        if not body:
            continue
        parts.append(body)
        chars += len(body)
        if chars >= max_chars:
            break

    return "\n\n".join(parts)


def _truncate_guidance(body: str, max_chars: int) -> str:
    """Truncate guidance text at a sentence boundary."""
    if len(body) <= max_chars:
        return body
    cut = body[:max_chars].rfind(". ")
    if cut > max_chars // 2:
        return body[: cut + 1] + f"\n\n[Veiledningen fortsetter — totalt {len(body)} tegn]"
    return body[:max_chars] + f"…\n\n[Veiledningen fortsetter — totalt {len(body)} tegn]"


# ---------------------------------------------------------------------------
# Legal commentary (lovkommentar) loading
# ---------------------------------------------------------------------------

_commentary_index: dict[str, str] | None = None


def _load_commentary_index() -> dict[str, str]:
    """Build section→filepath mapping from lovkommentar _index.yaml.

    Returns dict like {"1-1": "kap-01-.../§1-01-lovens-formaal.md", ...}.
    Cached after first call.
    """
    global _commentary_index
    if _commentary_index is not None:
        return _commentary_index

    index_path = DATA_DIR / "lovkommentar" / "_index.yaml"
    if not index_path.exists() or yaml is None:
        _commentary_index = {}
        return _commentary_index

    with open(index_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    mapping: dict[str, str] = {}
    for chapter in data.get("chapters", []):
        split_dir = chapter.get("split_dir", "")
        for sf in chapter.get("split_files", []):
            sec = sf.get("section")
            if sec and split_dir:
                mapping[sec] = f"{split_dir}{sf['file']}"
    _commentary_index = mapping
    return _commentary_index


def _load_commentary_text(law_id: str, sec_num: str) -> str:
    """Load KDD lovkommentar text for a PBL plandel section.

    Returns full commentary body, or empty string if not available.
    Only PBL sections covered by the plandel commentary are available.
    """
    if law_id != "pbl":
        return ""
    index = _load_commentary_index()
    rel_path = index.get(sec_num)
    if not rel_path:
        return ""
    full_path = DATA_DIR / "lovkommentar" / rel_path
    if not full_path.exists():
        return ""
    text = full_path.read_text(encoding="utf-8")
    # Strip the leading "## Til § X-Y ..." header (already shown in law text)
    text = re.sub(r"^##\s+Til\s+§.*\n+", "", text)
    # Strip the "### § X-Y ..." header line (section title, already shown)
    text = re.sub(r"^###\s+§\s+\d+-\d+\s+.*\n+", "", text)
    return text.strip()


# ---------------------------------------------------------------------------
# Arealformål loading (kart- og planforskriften)
# ---------------------------------------------------------------------------

_AREALFORMAAL_DIR = DATA_DIR / "forskrift" / "kart-og-planforskriften"

# Maps PBL section numbers to their arealformål vedlegg files
_AREALFORMAAL_PRIMARY = {
    "12-5": "vedlegg-I.yaml",   # Reguleringsplan
    "11-7": "vedlegg-II.yaml",  # Kommuneplan
}

_HENSYNSSONE_SECTIONS = {"11-8", "12-6"}

_arealformaal_cache: dict[str, Any] = {}


def _load_arealformaal_yaml(filename: str) -> dict | None:
    """Load and cache a kart-og-planforskriften YAML file."""
    if yaml is None:
        return None
    if filename in _arealformaal_cache:
        return _arealformaal_cache[filename]
    path = _AREALFORMAAL_DIR / filename
    if not path.exists():
        _arealformaal_cache[filename] = None
        return None
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    _arealformaal_cache[filename] = data
    return data


def _format_formaal_list(items: list, indent: int = 0) -> str:
    """Recursively format a hierarchical formål list to readable text."""
    lines: list[str] = []
    prefix = "  " * indent
    for item in items:
        if isinstance(item, str):
            lines.append(f"{prefix}- {item}")
        elif isinstance(item, dict):
            for key, sub_items in item.items():
                lines.append(f"{prefix}- {key}:")
                if isinstance(sub_items, list):
                    lines.append(_format_formaal_list(sub_items, indent + 1))
    return "\n".join(lines)


def _load_arealformaal(sec_num: str, *, detailed: bool = True) -> str:
    """Load arealformål context from kart- og planforskriften.

    For primary sections (§ 12-5, § 11-7): returns full hierarchical
    list of all hovedformål with underformål (~2000 chars).

    For hensynssone sections (§ 11-8, § 12-6): returns hensynssoner
    from vedlegg III (~800 chars).

    When detailed=False (for indirect triggers like § 19-2): returns
    only the 6 hovedformål names (~300 chars).
    """
    parts: list[str] = []

    # Primary: arealformål for reguleringsplan or kommuneplan
    vedlegg_file = _AREALFORMAAL_PRIMARY.get(sec_num)
    if vedlegg_file:
        data = _load_arealformaal_yaml(vedlegg_file)
        if data and "hovedformaal" in data:
            plan_type = data.get("type", "arealformål")
            hjemmel = data.get("hjemmel", "")
            parts.append(
                f"Arealformål ({plan_type}, hjemmel: {hjemmel}):"
            )
            for _key, hf in data["hovedformaal"].items():
                navn = hf.get("navn", "")
                hjemmel_ledd = hf.get("hjemmel_ledd", "")
                if detailed:
                    parts.append(f"\n{navn} ({hjemmel_ledd}):")
                    formaal = hf.get("formaal", [])
                    if formaal:
                        parts.append(_format_formaal_list(formaal, indent=1))
                    kombi = hf.get("kombinasjonsformaal", [])
                    if kombi:
                        parts.append("  Kombinasjonsformål:")
                        for k in kombi:
                            parts.append(f"    - {k}")
                else:
                    parts.append(f"  {navn} ({hjemmel_ledd})")

    # Hensynssoner for § 11-8 / § 12-6
    if sec_num in _HENSYNSSONE_SECTIONS:
        data = _load_arealformaal_yaml("vedlegg-III.yaml")
        if data and "soner" in data:
            parts.append("\nHensynssoner (kart- og planforskriften vedlegg III):")
            for _key, sone in data["soner"].items():
                navn = sone.get("navn", "")
                if detailed:
                    parts.append(f"\n{navn}:")
                    for t in sone.get("typer", []):
                        parts.append(f"  - {t}")
                else:
                    parts.append(f"  - {navn}")

    return "\n".join(parts) if parts else ""


# Pattern: section numbers are "X-Y" (e.g. "4-3", "8-1", "29-4")
# Sub-node keys are appended: "4-3-a", "8-1-ledd3", "4-3-ledd2-a"
_SEC_NUM_RE = re.compile(r"^(\d+-\d+)(?:-(.+))?$")


def _split_section_subnode(sec_full: str) -> tuple[str, str]:
    """Split a section identifier into base section and sub-node key.

    Examples:
        "4-3"       → ("4-3", "")
        "4-3-a"     → ("4-3", "a")
        "8-1-ledd3" → ("8-1", "ledd3")
        "4-3-ledd2-a" → ("4-3", "ledd2-a")
        "16-1-a-nr1" → ("16-1", "a-nr1")
        "29-4"      → ("29-4", "")
    """
    m = _SEC_NUM_RE.match(sec_full)
    if m:
        return m.group(1), m.group(2) or ""
    # Fallback: return as-is with no sub-node
    return sec_full, ""


def read_section_texts(
    section_ids: list[str],
    *,
    max_chars: int = 12000,
    include_guidance: bool = False,
    guidance_max_chars: int = 3000,
    include_commentary: bool = False,
    include_arealformaal: bool = True,
) -> str:
    """Read full legal text for selected sections (stage 3).

    Reads from lovdata_cache and concatenates, respecting a character budget.
    Prioritises sections in the order given (most important first).

    When include_guidance=True, appends DiBK guidance text for SAK10/TEK17
    sections directly after the regulation text. This gives the reader both
    the legal requirement and DiBK's official interpretation in one view.

    When include_commentary=True, appends KDD lovkommentar for PBL plandel
    sections. The commentary provides the department's authoritative
    interpretation of each provision.

    When include_arealformaal=True (default), automatically appends
    arealformål from kart- og planforskriften for PBL §§ 12-5, 11-7,
    11-8 and 12-6. This provides the exhaustive list of permitted
    land-use categories directly alongside the legal text.

    Args:
        section_ids: List like ["lov:pbl§1-7", "lov:pbl§12-15"]
        max_chars: Maximum total characters (default 12000 ≈ 3500 tokens)
        include_guidance: Append DiBK guidance for SAK10/TEK17 sections
        guidance_max_chars: Max chars per section's guidance text (default 3000)
        include_commentary: Append KDD lovkommentar for PBL plandel sections
        include_arealformaal: Append arealformål for PBL plan sections (default True)

    Returns:
        Formatted string with full legal text per section.
    """
    caches: dict[str, dict[str, dict]] = {}
    lines: list[str] = []
    chars_used = 0

    for sid in section_ids:
        # Parse "lov:pbl§1-7" → law_id="pbl", sec_num="1-7"
        # Also handles sub-nodes: "lov:sak10§4-3-a" → sec_num="4-3", bokstav="a"
        bare = sid.replace("lov:", "")
        if "§" not in bare:
            continue
        law_id, sec_full = bare.split("§", 1)

        # Separate base section from sub-node key
        # Pattern: "X-Y" (base) or "X-Y-key" (sub-node)
        # Keys: single letter (a-z), "leddN", "leddN-a", "gen", etc.
        sec_num, bokstav_key = _split_section_subnode(sec_full)

        if law_id not in caches:
            caches[law_id] = _load_lovdata_cache(law_id)
        cache = caches[law_id]

        sec_data = cache.get(sec_num)
        if not sec_data:
            continue

        title = sec_data.get("title", "")
        ft = sec_data.get("full_text", "")
        if not ft:
            continue

        entry = f"§ {sec_num} {title} ({law_id.upper()}):\n{ft}"

        # Append DiBK guidance for SAK10/TEK17 sections
        if include_guidance:
            guidance = _load_guidance_text(
                law_id, sec_num, guidance_max_chars, bokstav=bokstav_key,
            )
            if guidance:
                label = f"§ {sec_num}" + (f" bokstav {bokstav_key}" if bokstav_key else "")
                entry += f"\n\n— DiBK veiledning til {label} —\n{guidance}"

        # Append KDD lovkommentar for PBL plandel sections
        if include_commentary:
            commentary = _load_commentary_text(law_id, sec_num)
            if commentary:
                entry += f"\n\n— KDD lovkommentar til § {sec_num} —\n{commentary}"

        # Append arealformål from kart- og planforskriften
        if include_arealformaal and law_id == "pbl":
            arealformaal = _load_arealformaal(sec_num)
            if arealformaal:
                entry += (
                    f"\n\n— Kart- og planforskriften til § {sec_num} —\n"
                    f"{arealformaal}"
                )

        if chars_used + len(entry) > max_chars:
            # Try to fit a truncated version
            remaining = max_chars - chars_used - 100
            if remaining > 200:
                entry = f"§ {sec_num} {title} ({law_id.upper()}):\n{ft[:remaining]}…"
            else:
                break

        lines.append(entry)
        chars_used += len(entry)

    return "\n\n".join(lines)


SYSTEM_PROMPT = """\
Du er en ekspert på norsk byggesakslovgivning. Gitt et spørsmål fra en bruker,
skal du identifisere hvilke lovparagrafer som er mest relevante.

Nedenfor er en komplett liste over alle paragrafer i Plan- og bygningsloven (PBL),
Byggesaksforskriften (SAK10) og Byggteknisk forskrift (TEK17).

VIKTIG OM RETTSKILDEHIERARKIET:
PBL er hovedloven med generelle bestemmelser. SAK10 og TEK17 er forskrifter
som inneholder de operative detaljreglene. For spørsmål om praktiske regler
(unntak, krav, prosedyrer) ligger svaret oftest i forskriften, ikke i PBL.
Marker-linjene (→) i listen viser hvilke forskriftskapitler som utdyper
hvilke PBL-kapitler. Foretrekk den mest spesifikke forskriftsparagrafen.

{section_list}

INSTRUKSJONER:
- Returner 1-5 paragrafer som er mest relevante for brukerens spørsmål.
- Ranger dem med den viktigste først.
- For operative spørsmål: foretrekk SAK10/TEK17-paragrafer over generelle PBL-paragrafer.
- Bruk formatet: ["lov:pbl§20-5", "lov:sak10§4-1"]
- Returner KUN en JSON-array med strenger. Ingen annen tekst.
- Hvis spørsmålet ikke handler om byggesak, returner en tom array: []
"""


def _load_structure(law_id: str) -> dict:
    """Load a YAML structure file."""
    if yaml is None:
        raise ImportError("PyYAML is required: pip install pyyaml")
    path = STRUCTURE_FILES[law_id]
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _load_hierarchy() -> dict | None:
    """Load the regulation hierarchy file, or return None if unavailable."""
    if yaml is None or not HIERARCHY_FILE.exists():
        return None
    try:
        with open(HIERARCHY_FILE, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except Exception:
        logger.warning("Kunne ikke laste %s", HIERARCHY_FILE)
        return None


_HYPERGRAPH_CACHE: dict | None = None


def _load_hypergraph() -> dict | None:
    """Load and cache hypergraph.json.  Returns None on failure."""
    global _HYPERGRAPH_CACHE
    if _HYPERGRAPH_CACHE is not None:
        return _HYPERGRAPH_CACHE
    hg_path = Path(__file__).resolve().parent.parent / "hypergraph.json"
    if not hg_path.exists():
        return None
    try:
        with open(hg_path, encoding="utf-8") as f:
            _HYPERGRAPH_CACHE = json.load(f)
        return _HYPERGRAPH_CACHE
    except (json.JSONDecodeError, OSError):
        return None


def _load_bokstav_hints() -> dict[str, list[tuple[str, str, str, bool]]]:
    """Build bokstav hints from hypergraph sub-nodes.

    Returns:
        {section_id: [(bokstav, title, sub_node_id, thematic), ...]}
        e.g. {"lov:pbl§20-1": [("a", "oppføring, tilbygg, ...", "lov:pbl§20-1-a", False), ...]}
        Thematic nodes (e.g. § 19-2) use topic-based keys instead of bokstaver.
    """
    hg = _load_hypergraph()
    if not hg:
        return {}

    nodes_by_id = {n["id"]: n for n in hg.get("nodes", [])}
    result: dict[str, list[tuple[str, str, str, bool]]] = {}

    for node in hg["nodes"]:
        subs = node.get("sub_nodes", [])
        if not subs or node.get("type") != "law_section":
            continue
        nid = node["id"]
        entries = []
        for sub_id in subs:
            sub = nodes_by_id.get(sub_id, {})
            bokstav = sub.get("bokstav", "")
            title = sub.get("title", sub.get("label", ""))
            thematic = sub.get("thematic", False)
            if bokstav and title:
                entries.append((bokstav, title, sub_id, thematic))
        if entries:
            result[nid] = entries

    return result


def _build_hierarchy_indexes(hierarchy: dict) -> tuple[dict, dict, dict]:
    """Build lookup tables from the hierarchy data.

    Returns:
        (pbl_chapter_hints, pbl_section_hints, reg_chapter_hints)

        pbl_chapter_hints: {pbl_chapter_num: [hint_strings]}
            e.g. {20: ["→ Operative regler: SAK10 kap. 2-4 (...)"]}

        pbl_section_hints: {pbl_section_num: [hint_strings]}
            e.g. {"20-5": ["→ Se SAK10 § 4-1 for konkrete unntak ..."]}

        reg_chapter_hints: {(reg_id, chapter_num): hint_string}
            e.g. {("sak10", 4): "→ Implementerer PBL § 20-5 ..."}
    """
    pbl_ch_hints: dict[int, list[str]] = {}
    pbl_sec_hints: dict[str, list[str]] = {}
    reg_ch_hints: dict[tuple[str, int], str] = {}
    reg_header_hints: dict[str, str] = {}

    for reg_id, reg in hierarchy.get("regulations", {}).items():
        short = reg.get("short", reg_id.upper())
        hjemmel_chapters = reg.get("hjemmel_chapters", [])
        hjemmel_sections = reg.get("hjemmel_sections", [])

        # Regulation-level header hint
        ch_str = ", ".join(str(c) for c in hjemmel_chapters)
        sec_str = ", ".join(f"§ {s}" for s in hjemmel_sections)
        parts = [f"kap. {ch_str}"]
        if sec_str:
            parts.append(sec_str)
        reg_header_hints[reg_id] = (
            f"  ⬆ Forskrift til PBL — hjemmel i {', '.join(parts)}"
        )

        # Chapter-level: which PBL chapters does each regulation chapter implement?
        # Group by PBL chapter → list of (reg, chapter_range, description)
        ch_impl = reg.get("chapter_implements", {})
        pbl_to_reg_chapters: dict[int, list[tuple[str, int, str]]] = {}
        for ch_num, ch_map in ch_impl.items():
            ch_num_int = int(ch_num)
            desc = ch_map.get("description", "")
            for pbl_ch in ch_map.get("pbl_chapters", []):
                pbl_to_reg_chapters.setdefault(pbl_ch, []).append(
                    (short, ch_num_int, desc)
                )

            # Reverse: regulation chapter → PBL chapter hint
            pbl_refs = ch_map.get("pbl_chapters", [])
            if pbl_refs:
                pbl_ref_str = ", ".join(str(c) for c in pbl_refs)
                reg_ch_hints[(reg_id, ch_num_int)] = (
                    f"  → Implementerer PBL kap. {pbl_ref_str} — {desc}"
                )

        for pbl_ch, entries in pbl_to_reg_chapters.items():
            # Group consecutive chapter numbers for compact display
            ch_nums = sorted(set(e[1] for e in entries))
            if len(ch_nums) > 2:
                ch_range = f"{ch_nums[0]}-{ch_nums[-1]}"
            else:
                ch_range = ", ".join(str(c) for c in ch_nums)
            descriptions = "; ".join(
                e[2] for e in entries if e[2]
            )
            hint = f"  → Operative regler: {short} kap. {ch_range}"
            if descriptions:
                hint += f" ({descriptions})"
            pbl_ch_hints.setdefault(pbl_ch, []).append(hint)

        # Section-level: which regulation sections implement which PBL sections?
        for reg_sec, mapping in reg.get("section_implements", {}).items():
            desc = mapping.get("description", "")
            for pbl_sec in mapping.get("pbl", []):
                hint = f"    → Se {short} § {reg_sec}"
                if desc:
                    hint += f": {desc}"
                pbl_sec_hints.setdefault(pbl_sec, []).append(hint)

    return pbl_ch_hints, pbl_sec_hints, (reg_ch_hints, reg_header_hints)


def build_section_context() -> str:
    """Build the full section list for the system prompt.

    Returns a formatted string with all sections grouped by law and chapter,
    enriched with hierarchy hints from regulation_hierarchy.yaml.
    """
    hierarchy = _load_hierarchy()
    pbl_ch_hints: dict[int, list[str]] = {}
    pbl_sec_hints: dict[str, list[str]] = {}
    reg_ch_hints: dict[tuple[str, int], str] = {}
    reg_header_hints: dict[str, str] = {}

    if hierarchy:
        pbl_ch_hints, pbl_sec_hints, (reg_ch_hints, reg_header_hints) = (
            _build_hierarchy_indexes(hierarchy)
        )

    lines: list[str] = []
    for law_id in ("pbl", "sak10", "tek17"):
        data = _load_structure(law_id)
        label = LAW_LABELS[law_id]
        lines.append(f"=== {label} ===")

        # Add regulation-level header hint (e.g. "⬆ Forskrift til PBL")
        if law_id in reg_header_hints:
            lines.append(reg_header_hints[law_id])

        chapters = data.get("chapters", {})
        for ch_num in sorted(chapters.keys(), key=lambda x: int(x)):
            ch = chapters[ch_num]
            lines.append(f"Kap. {ch_num}: {ch['title']}")

            # Add regulation chapter → PBL hint
            if (law_id, int(ch_num)) in reg_ch_hints:
                lines.append(reg_ch_hints[(law_id, int(ch_num))])

            # Add PBL chapter → regulation hints
            if law_id == "pbl" and int(ch_num) in pbl_ch_hints:
                for hint in pbl_ch_hints[int(ch_num)]:
                    lines.append(hint)

            for sec_num, sec_title in ch.get("sections", {}).items():
                lines.append(f"  {law_id} § {sec_num}: {sec_title}")

                # Add PBL section → regulation section hints
                if law_id == "pbl" and sec_num in pbl_sec_hints:
                    for hint in pbl_sec_hints[sec_num]:
                        lines.append(hint)

        lines.append("")

    return "\n".join(lines)


def _valid_section_ids() -> set[str]:
    """Build a set of all valid section IDs from structure files.

    Also includes bokstav sub-node IDs from the hypergraph (e.g.
    ``lov:pbl§20-1-k``) so that classifiers can target specific
    sub-paragraphs instead of only the parent paragraph.
    """
    ids: set[str] = set()
    for law_id in ("pbl", "sak10", "tek17"):
        data = _load_structure(law_id)
        for ch in data.get("chapters", {}).values():
            for sec_num in ch.get("sections", {}):
                ids.add(f"lov:{law_id}§{sec_num}")

    # Add bokstav sub-node IDs from the hypergraph
    hg = _load_hypergraph()
    if hg:
        for node in hg.get("nodes", []):
            for sub_id in node.get("sub_nodes", []):
                if sub_id.startswith("lov:"):
                    ids.add(sub_id)

    return ids


def _parse_response(text: str, valid_ids: set[str]) -> list[str]:
    """Parse and validate the LLM response.

    Extracts a JSON array of section IDs, filters out any that
    don't exist in the structure files.
    """
    # Find the JSON array in the response
    text = text.strip()
    start = text.find("[")
    end = text.rfind("]")
    if start == -1 or end == -1:
        return []

    try:
        raw = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return []

    if not isinstance(raw, list):
        return []

    result = []
    for item in raw:
        if not isinstance(item, str):
            continue
        # Normalise: ensure lov: prefix
        sid = item if item.startswith("lov:") else f"lov:{item}"
        if sid in valid_ids and sid not in result:
            result.append(sid)

    return result[:8]


VALID_THEMES = [
    "ansvarsrett", "arealformaal", "avstand-hovedregel", "avstand-spesialtiltak",
    "bortfall-av-tillatelse", "bruksendring", "dispensasjon",
    "eksisterende-byggverk", "ferdigattest", "fradeling", "grad-av-utnytting",
    "hensynssone", "hovedombygging", "igangsettingstillatelse",
    "infrastruktur-tilknytning", "kommuneplan", "konsekvensutredning",
    "medvirkning", "midlertidig-brukstillatelse", "midlertidig-forbud",
    "midlertidige-tiltak", "naturfare", "overgangsbestemmelser", "plankrav",
    "rammetillatelse", "reguleringsplan", "rekkefolgekrav", "saksbehandling",
    "soknadsplikt", "statlig-planlegging", "strandsone", "tilsyn",
    "tiltaksklasse", "ulovlighetsoppfoelging", "universell-utforming",
    "unntak-soknadsplikt",
]


def classification_context() -> tuple[str, set[str]]:
    """Return the section list prompt and valid IDs for external classification.

    Use this when the calling LLM (e.g. Claude Code) can classify directly
    without needing a separate API call.

    Returns:
        (section_context, valid_ids) — the section list text and the set of
        valid section IDs for validation.

    Example workflow for Claude Code:
        context, valid_ids = classification_context()
        # Claude Code reads context, identifies relevant sections and themes
        # Then calls resolve_question_ranked() with sections + themes
    """
    return build_section_context(), _valid_section_ids()


def theme_context() -> str:
    """Return the theme list for LLM classification.

    The LLM should pick 1-3 themes that best match the question,
    in addition to classifying sections.
    """
    lines = ["=== Temaer ==="]
    for theme_id in VALID_THEMES:
        lines.append(f"  {theme_id}")
    return "\n".join(lines)


def parse_themes(text: str) -> list[str]:
    """Parse theme IDs from LLM output. Validates against known themes."""
    text = text.strip()
    start = text.find("[")
    end = text.rfind("]")
    if start == -1 or end == -1:
        return []

    try:
        raw = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return []

    if not isinstance(raw, list):
        return []

    result = []
    for item in raw:
        if not isinstance(item, str):
            continue
        # Strip tema: prefix if present
        bare = item.replace("tema:", "")
        if bare in VALID_THEMES and bare not in result:
            result.append(bare)

    return result[:3]


def parse_classification(text: str) -> list[str]:
    """Parse a classification response from any LLM (including Claude Code).

    Accepts a JSON array string like '["lov:pbl§20-5", "lov:sak10§4-1"]'
    and validates against known section IDs.
    """
    valid_ids = _valid_section_ids()
    return _parse_response(text, valid_ids)


# ---------------------------------------------------------------------------
# Source-priority detection: when should SAK10/TEK17 dominate context?
# ---------------------------------------------------------------------------

# SAK10 chapters where the forskrift + veiledning is the definitive source.
# These chapters contain detailed operative rules that rarely need
# supplementary KDD-uttalelser to answer questions.
_SAK10_PRIMARY_CHAPTERS: set[int] = {
    2,   # søknadspliktige tiltak — detaljerte regler for hva som krever søknad
    3,   # tiltak tiltakshaver kan forestå — hva du kan gjøre selv
    4,   # unntak fra byggesaksbehandling — garasje, uthus, tilbygg, avstand
    5,   # søknad og dokumentasjon — krav til innhold, nabovarsling
    7,   # tidsfrister — 3-uker, 12-uker, beregning, oversittelse
    8,   # ferdigstillelse — ferdigattest, midlertidig brukstillatelse
    9,   # foretak og tiltaksklasser — inndeling, krav
    11,  # utdanning og praksis — kvalifikasjonskrav per rolle
    14,  # kontroll av tiltak — uavhengig kontroll, obligatorisk kontroll
}

# TEK17 chapters where forskrift + veiledning is definitive.
# ALL TEK17 chapters are primary for their subject matter — TEK17 IS
# the definitive source for technical building requirements.
_TEK17_PRIMARY_CHAPTERS: set[int] = set(range(1, 19))  # kap 1-18


def classify_source_priority(section_ids: list[str]) -> dict[str, Any]:
    """Determine whether SAK10/TEK17 should dominate the context.

    Analyzes classified section IDs and returns a recommendation for
    how to configure the query — specifically whether to load DiBK
    guidance and whether to increase the forskrift token budget.

    Args:
        section_ids: Classified sections like ["lov:sak10§4-1", "lov:pbl§20-5"]

    Returns:
        dict with keys:
        - include_guidance: bool — load DiBK veiledning alongside forskrift
        - include_commentary: bool — load KDD lovkommentar for PBL plandel
        - guidance_max_chars: int — per-section char budget for guidance
        - forskrift_primary: bool — SAK10/TEK17 is the primary source
        - primary_law: str|None — "sak10", "tek17", or None
        - reason: str — human-readable explanation
    """
    sak10_sections: list[str] = []
    tek17_sections: list[str] = []
    pbl_sections: list[str] = []
    sak10_primary_count = 0
    tek17_primary_count = 0

    for sid in section_ids:
        bare = sid.replace("lov:", "")
        if "§" not in bare:
            continue
        law_id, sec_num = bare.split("§", 1)
        # Extract chapter number from section (e.g. "4-1" → 4)
        ch_match = re.match(r"(\d+)", sec_num)
        if not ch_match:
            continue
        ch_num = int(ch_match.group(1))

        if law_id == "sak10":
            sak10_sections.append(sec_num)
            if ch_num in _SAK10_PRIMARY_CHAPTERS:
                sak10_primary_count += 1
        elif law_id == "tek17":
            tek17_sections.append(sec_num)
            if ch_num in _TEK17_PRIMARY_CHAPTERS:
                tek17_primary_count += 1
        elif law_id == "pbl":
            pbl_sections.append(sec_num)

    total = len(section_ids)
    forskrift_count = len(sak10_sections) + len(tek17_sections)

    # Decision logic:
    # 1. If majority of classified sections are in SAK10/TEK17 primary chapters
    #    → forskrift is the primary source
    # 2. If any SAK10/TEK17 sections are present → load guidance
    # 3. Guidance char budget scales with how primary the forskrift is
    # 4. If any PBL plandel sections have lovkommentar → include commentary

    has_forskrift = forskrift_count > 0
    forskrift_majority = total > 0 and forskrift_count >= total * 0.5

    # Check if any PBL sections have lovkommentar available
    commentary_index = _load_commentary_index()
    has_commentary = any(
        sec_num in commentary_index for sec_num in pbl_sections
    )

    # Determine which forskrift is primary
    primary_law = None
    if tek17_primary_count > sak10_primary_count:
        primary_law = "tek17"
    elif sak10_primary_count > 0:
        primary_law = "sak10"
    elif tek17_primary_count > 0:
        primary_law = "tek17"

    # If forskrift sections dominate, this is a forskrift-primary question
    forskrift_primary = forskrift_majority and (
        sak10_primary_count + tek17_primary_count > 0
    )

    # Guidance is loaded whenever any SAK10/TEK17 section is classified.
    # It never displaces other text — if the entry (forskrift + guidance)
    # exceeds max_chars, the fallback strips guidance and keeps the
    # forskrift text. So guidance is always purely additive.
    #
    # When forskrift is primary, we increase max_chars to 20000 so that
    # 3-4 sections can fit with full guidance text.
    if forskrift_primary:
        guidance_max = 5000  # ~1500 tokens per section
        max_chars = 20000   # larger budget to fit forskrift + guidance
        reason = (
            f"Forskrift-primært spørsmål ({primary_law.upper()}). "
            f"Forskriftstekst + DiBK-veiledning er hovedkilden."
        )
    elif has_forskrift:
        guidance_max = 3000  # standard
        max_chars = 12000
        reason = (
            f"Blandet spørsmål med forskrift-elementer. "
            f"Veiledning inkluderes som supplement."
        )
    else:
        guidance_max = 0
        max_chars = 12000
        reason = "Kun PBL-spørsmål. Ingen veiledning relevant."

    return {
        "include_guidance": has_forskrift,
        "include_commentary": has_commentary,
        "guidance_max_chars": guidance_max,
        "max_chars": max_chars,
        "forskrift_primary": forskrift_primary,
        "primary_law": primary_law,
        "reason": reason,
    }


def classify(
    question: str,
    *,
    model: str = "claude-sonnet-4-6-20250514",
    api_key: str | None = None,
) -> list[str]:
    """Classify a question to 1-5 relevant section IDs via Anthropic API.

    Returns a list of section IDs like ["lov:pbl§20-5", "lov:sak10§4-1"],
    ranked by relevance.

    Requires ANTHROPIC_API_KEY. For use without API key (e.g. from Claude Code),
    use classification_context() + parse_classification() instead.
    """
    if anthropic is None:
        raise ImportError("anthropic SDK is required: pip install anthropic")

    section_context = build_section_context()
    system = SYSTEM_PROMPT.format(section_list=section_context)
    valid_ids = _valid_section_ids()

    key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        logger.error("ANTHROPIC_API_KEY er ikke satt. Klassifisering krever API-nøkkel.")
        raise EnvironmentError(
            "ANTHROPIC_API_KEY er ikke satt. "
            "Sett miljøvariabelen eller send api_key-parameter."
        )

    client = anthropic.Anthropic(api_key=key)

    try:
        response = client.messages.create(
            model=model,
            max_tokens=200,
            system=system,
            messages=[{"role": "user", "content": question}],
        )
    except anthropic.AuthenticationError:
        logger.error("Ugyldig ANTHROPIC_API_KEY. Sjekk at nøkkelen er korrekt.")
        raise
    except anthropic.RateLimitError:
        logger.warning("Rate limit nådd for Anthropic API. Prøv igjen om litt.")
        raise
    except anthropic.APIConnectionError as e:
        logger.error("Kunne ikke koble til Anthropic API: %s", e)
        raise
    except Exception as e:
        logger.error("Uventet feil ved klassifisering: %s: %s", type(e).__name__, e)
        raise

    text = response.content[0].text if response.content else ""
    result = _parse_response(text, valid_ids)
    if not result:
        logger.warning(
            "Klassifisering returnerte ingen paragrafer for: %r (LLM-svar: %r)",
            question, text,
        )
    else:
        logger.info("Klassifiserte %r → %s", question, result)
    return result
