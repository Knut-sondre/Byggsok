#!/usr/bin/env python3
"""
Two-stage LLM classifier for mapping natural-language questions
to relevant law sections in PBL, SAK10 and TEK17.

Stage 1 (chapter selection):
    Sends all 73 chapter titles as context (~1 500 tokens) and gets
    back 1-5 relevant chapters.

Stage 2 (section selection with full law text):
    Sends the full law text for sections in the selected chapters
    (~3-10k tokens depending on chapters) and gets back 1-5 ranked
    section IDs.

Also supports the original one-step classify() for backwards
compatibility.

Usage:
    from byggsok.classifier import classify_two_stage
    sections = classify_two_stage("Kan jeg bygge garasje uten å søke?")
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


# ---------------------------------------------------------------------------
# Two-stage classification
# ---------------------------------------------------------------------------

# Chapter IDs are formatted as "pbl-20", "sak10-4", "tek17-11" etc.
_VALID_CHAPTER_IDS: set[str] | None = None


def _build_valid_chapter_ids() -> set[str]:
    """Build the set of valid chapter IDs like 'pbl-20', 'sak10-4'."""
    global _VALID_CHAPTER_IDS
    if _VALID_CHAPTER_IDS is not None:
        return _VALID_CHAPTER_IDS
    ids: set[str] = set()
    for law_id in ("pbl", "sak10", "tek17"):
        data = _load_structure(law_id)
        for ch_num in data.get("chapters", {}):
            ids.add(f"{law_id}-{ch_num}")
    _VALID_CHAPTER_IDS = ids
    return ids


STAGE1_SYSTEM_PROMPT = """\
Du er en ekspert på norsk byggesakslovgivning. Gitt et spørsmål fra en bruker,
skal du identifisere hvilke KAPITLER i lovverket som er mest relevante.

Nedenfor er en komplett liste over alle kapitler i Plan- og bygningsloven (PBL),
Byggesaksforskriften (SAK10) og Byggteknisk forskrift (TEK17).

{chapter_list}

INSTRUKSJONER:
- Returner 1-5 kapitler som er mest relevante for brukerens spørsmål.
- Ranger dem med det viktigste først.
- Bruk formatet: ["pbl-20", "sak10-4", "tek17-11"]
- Returner KUN en JSON-array med strenger. Ingen annen tekst.
- Hvis spørsmålet ikke handler om byggesak, returner en tom array: []
- Tenk bredt: et spørsmål om garasje kan handle om søknadsplikt (kap. 20),
  unntak (SAK10 kap. 4), avstandskrav (kap. 29) OG tekniske krav (TEK17).
"""


STAGE2_SYSTEM_PROMPT = """\
Du er en ekspert på norsk byggesakslovgivning. Gitt et spørsmål fra en bruker,
skal du identifisere hvilke PARAGRAFER som er mest relevante.

Nedenfor er den fulle lovteksten for paragrafene i de relevante kapitlene.
Les lovteksten nøye for å identifisere de mest presise treffene.

{section_texts}

INSTRUKSJONER:
- Returner 1-5 paragrafer som er mest relevante for brukerens spørsmål.
- Ranger dem med den viktigste først.
- Bruk formatet: ["lov:pbl§20-5", "lov:sak10§4-1"]
- Returner KUN en JSON-array med strenger. Ingen annen tekst.
- Prioriter paragrafer der lovteksten direkte adresserer brukerens spørsmål.
"""


def build_chapter_context() -> str:
    """Build the chapter list for stage 1 of two-stage classification.

    Returns a compact list of all 73 chapters (~1 500 tokens).
    """
    lines: list[str] = []
    for law_id in ("pbl", "sak10", "tek17"):
        data = _load_structure(law_id)
        label = LAW_LABELS[law_id]
        lines.append(f"=== {label} ===")

        chapters = data.get("chapters", {})
        for ch_num in sorted(chapters.keys(), key=lambda x: int(x)):
            ch = chapters[ch_num]
            sec_count = len(ch.get("sections", {}))
            sec_titles = list(ch.get("sections", {}).values())
            # Show first 3 section titles as hints
            hints = ", ".join(sec_titles[:3])
            if len(sec_titles) > 3:
                hints += f" ... (+{len(sec_titles) - 3} til)"
            lines.append(
                f"  {law_id}-{ch_num}: {ch['title']} ({sec_count} §§: {hints})"
            )

        lines.append("")

    return "\n".join(lines)


def _parse_chapter_response(text: str) -> list[str]:
    """Parse chapter IDs from LLM response. Validates against known chapters."""
    valid = _build_valid_chapter_ids()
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
        if item in valid and item not in result:
            result.append(item)

    return result[:5]


def build_section_fulltext_context(
    chapter_ids: list[str],
    full_texts: dict[str, str] | None = None,
) -> str:
    """Build the section context with full law text for stage 2.

    Args:
        chapter_ids: Chapter IDs like ["pbl-20", "sak10-4"].
        full_texts: Optional dict mapping section IDs (e.g. "lov:pbl§20-5")
            to their full law text. If None, loads from hypergraph.json.

    Returns a formatted string with full law text per section in the
    selected chapters (~3-10k tokens typically).
    """
    if full_texts is None:
        full_texts = _load_full_texts()

    lines: list[str] = []
    for ch_id in chapter_ids:
        # Parse law_id and chapter number from "pbl-20"
        parts = ch_id.split("-", 1)
        if len(parts) != 2:
            continue
        law_id, ch_num = parts[0], parts[1]
        # Handle "sak10-4" → law_id="sak10", ch_num="4"
        if law_id not in STRUCTURE_FILES:
            # Try "sak10" or "tek17" which have digits in the law_id
            for known in STRUCTURE_FILES:
                if ch_id.startswith(known + "-"):
                    law_id = known
                    ch_num = ch_id[len(known) + 1:]
                    break
            else:
                continue

        data = _load_structure(law_id)
        chapters = data.get("chapters", {})
        # YAML may parse chapter keys as int or str — try both
        ch_key: Any = ch_num
        if ch_key not in chapters:
            try:
                ch_key = int(ch_num)
            except ValueError:
                continue
        if ch_key not in chapters:
            continue

        ch = chapters[ch_key]
        label = LAW_LABELS[law_id]
        lines.append(f"=== {label} — Kap. {ch_num}: {ch['title']} ===")

        for sec_num, sec_title in ch.get("sections", {}).items():
            sec_id = f"lov:{law_id}§{sec_num}"
            ft = full_texts.get(sec_id, "")
            lines.append(f"\n--- {law_id} § {sec_num}: {sec_title} ---")
            if ft:
                # Cap at 2000 chars per section to keep context manageable
                if len(ft) > 2000:
                    lines.append(ft[:2000] + " [...]")
                else:
                    lines.append(ft)
            else:
                lines.append("(lovtekst ikke tilgjengelig)")

        lines.append("")

    return "\n".join(lines)


_FULL_TEXTS_CACHE: dict[str, str] | None = None


def _load_full_texts() -> dict[str, str]:
    """Load full_text for all law_section nodes from hypergraph.json."""
    global _FULL_TEXTS_CACHE
    if _FULL_TEXTS_CACHE is not None:
        return _FULL_TEXTS_CACHE

    hg_path = Path(__file__).resolve().parent.parent / "hypergraph.json"
    with open(hg_path, "r", encoding="utf-8") as f:
        hg = json.load(f)

    texts: dict[str, str] = {}
    for node in hg.get("nodes", []):
        if node.get("type") == "law_section" and node.get("full_text"):
            texts[node["id"]] = node["full_text"]

    _FULL_TEXTS_CACHE = texts
    return texts


def two_stage_context() -> tuple[str, str, set[str]]:
    """Return contexts for two-stage classification by Claude Code.

    Returns:
        (chapter_context, theme_context, valid_section_ids)

    Workflow for Claude Code:
        1. Read chapter_context, pick 1-5 chapters
        2. Call build_section_fulltext_context(chapters) to get full law text
        3. Read the full text, pick 1-5 sections
        4. Call parse_classification() to validate
    """
    return build_chapter_context(), theme_context(), _valid_section_ids()


def classify_two_stage(
    question: str,
    *,
    model: str = "claude-sonnet-4-6-20250514",
    api_key: str | None = None,
) -> list[str]:
    """Two-stage classification via Anthropic API.

    Stage 1: Identify 1-5 relevant chapters from 73 chapters (~1.5k tokens).
    Stage 2: Select 1-5 sections with full law text from those chapters.

    Returns a list of section IDs like ["lov:pbl§20-5", "lov:sak10§4-1"].
    """
    if anthropic is None:
        raise ImportError("anthropic SDK is required: pip install anthropic")

    key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise EnvironmentError(
            "ANTHROPIC_API_KEY er ikke satt. "
            "Sett miljøvariabelen eller send api_key-parameter."
        )

    client = anthropic.Anthropic(api_key=key)

    # Stage 1: Chapter selection
    chapter_ctx = build_chapter_context()
    stage1_system = STAGE1_SYSTEM_PROMPT.format(chapter_list=chapter_ctx)

    try:
        resp1 = client.messages.create(
            model=model,
            max_tokens=200,
            system=stage1_system,
            messages=[{"role": "user", "content": question}],
        )
    except Exception as e:
        logger.error("Feil i steg 1 (kapittelvalg): %s: %s", type(e).__name__, e)
        raise

    text1 = resp1.content[0].text if resp1.content else ""
    chapters = _parse_chapter_response(text1)

    if not chapters:
        logger.warning(
            "Steg 1 returnerte ingen kapitler for: %r (LLM-svar: %r)",
            question, text1,
        )
        # Fallback to one-step classification
        return classify(question, model=model, api_key=key)

    logger.info("Steg 1: %r → kapitler %s", question, chapters)

    # Stage 2: Section selection with full law text
    full_texts = _load_full_texts()
    section_ctx = build_section_fulltext_context(chapters, full_texts)
    stage2_system = STAGE2_SYSTEM_PROMPT.format(section_texts=section_ctx)

    try:
        resp2 = client.messages.create(
            model=model,
            max_tokens=200,
            system=stage2_system,
            messages=[{"role": "user", "content": question}],
        )
    except Exception as e:
        logger.error("Feil i steg 2 (paragrafvalg): %s: %s", type(e).__name__, e)
        raise

    text2 = resp2.content[0].text if resp2.content else ""
    valid_ids = _valid_section_ids()
    result = _parse_response(text2, valid_ids)

    if not result:
        logger.warning(
            "Steg 2 returnerte ingen paragrafer for: %r (LLM-svar: %r)",
            question, text2,
        )
        # Fallback to one-step
        return classify(question, model=model, api_key=key)

    logger.info("Steg 2: %r → %s", question, result)
    return result
