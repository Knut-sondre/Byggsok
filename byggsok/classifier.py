#!/usr/bin/env python3
"""
One-step LLM classifier for mapping natural-language questions
to relevant law sections in PBL, SAK10 and TEK17.

Sends all 469 section titles as context to Claude Haiku in a single
call (~7 000 tokens) and gets back 1-5 ranked section IDs.

Usage:
    from byggsok.classifier import classify
    sections = classify("Kan jeg bygge garasje uten å søke?")
    # -> ["lov:pbl§20-5", "lov:sak10§4-1", "lov:pbl§20-1"]
"""

from __future__ import annotations

import json
import logging
import os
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
    """Build a set of all valid section IDs from structure files."""
    ids: set[str] = set()
    for law_id in ("pbl", "sak10", "tek17"):
        data = _load_structure(law_id)
        for ch in data.get("chapters", {}).values():
            for sec_num in ch.get("sections", {}):
                ids.add(f"lov:{law_id}§{sec_num}")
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

    return result[:5]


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
