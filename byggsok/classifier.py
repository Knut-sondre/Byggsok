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

{section_list}

INSTRUKSJONER:
- Returner 1-5 paragrafer som er mest relevante for brukerens spørsmål.
- Ranger dem med den viktigste først.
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


def build_section_context() -> str:
    """Build the full section list for the system prompt.

    Returns a formatted string with all sections grouped by law and chapter.
    """
    lines: list[str] = []
    for law_id in ("pbl", "sak10", "tek17"):
        data = _load_structure(law_id)
        label = LAW_LABELS[law_id]
        lines.append(f"=== {label} ===")

        chapters = data.get("chapters", {})
        for ch_num in sorted(chapters.keys(), key=lambda x: int(x)):
            ch = chapters[ch_num]
            lines.append(f"Kap. {ch_num}: {ch['title']}")
            for sec_num, sec_title in ch.get("sections", {}).items():
                lines.append(f"  {law_id} § {sec_num}: {sec_title}")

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
