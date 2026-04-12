"""
Output parser for Lag 3 LLM responses.

Parses strict-JSON responses from the kravresolusjon-LLM into
``Requirement`` dataclasses. The expected schema is:

    {
      "requirements": [
        {
          "section_id": "11-8",
          "ledd": "1",                       // optional
          "krav_type": "brannmotstand",
          "verdi": "EI 60",
          "enhet": null,                     // optional
          "kilde": "tek17-11-8/b.md:tab1",
          "note": "BKL2, bærende bygningsdel"  // optional
        },
        ...
      ]
    }

The LLM may also emit a single requirement per section (dict) or a list
of requirements per section. ``parse_llm_response`` normalises all of
these into a flat ``list[Requirement]``.

Validation is strict — unknown schema shapes raise ``ParseError`` so
that upstream callers can retry with a reformatted prompt. Pure stdlib;
no runtime dependency on the Anthropic SDK.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml


class ParseError(ValueError):
    """Raised when an LLM response cannot be parsed to Requirements."""


@dataclass
class Requirement:
    """A single resolved TEK17 requirement for a project."""

    section_id: str
    krav_type: str
    verdi: str
    ledd: str | None = None
    enhet: str | None = None
    kilde: str | None = None
    note: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}


# Required fields per requirement object
_REQUIRED_FIELDS = ("section_id", "krav_type", "verdi")
_ALLOWED_FIELDS = set(Requirement.__dataclass_fields__.keys())


# ---------------------------------------------------------------------
# krav_type normalization
# ---------------------------------------------------------------------

_TAKSONOMI_PATH = Path(__file__).resolve().parent / "krav_type_taksonomi.yaml"

_alias_cache: dict[int, dict[str, str]] | None = None


def _load_alias_maps() -> dict[int, dict[str, str]]:
    """Load alias maps for all chapters from the taxonomy YAML."""
    global _alias_cache
    if _alias_cache is None:
        _alias_cache = {}
        with open(_TAKSONOMI_PATH) as f:
            taksonomi = yaml.safe_load(f)
        for key, chapter_data in taksonomi.items():
            if not key.startswith("kapittel_"):
                continue
            chapter_num = int(key.split("_")[1])
            aliaser = chapter_data.get("aliaser", {})
            _alias_cache[chapter_num] = {
                str(k): str(v) for k, v in aliaser.items()
            }
    return _alias_cache


def _chapter_from_section_id(section_id: str) -> int | None:
    """Extract chapter number from a section_id like '14-3' -> 14."""
    parts = section_id.split("-")
    if parts and parts[0].isdigit():
        return int(parts[0])
    return None


def normalize_krav_type(raw: str, section_id: str) -> str:
    """Map a raw krav_type to its canonical form.

    Uses the alias map from the taxonomy YAML for the chapter that
    ``section_id`` belongs to. If the raw name is already canonical
    or has no known alias, it is returned unchanged.

    Parameters
    ----------
    raw : str
        The krav_type string as returned by the LLM.
    section_id : str
        The section_id (e.g. "14-3") used to determine the chapter.

    Returns
    -------
    str
        The canonical krav_type name if a mapping exists, otherwise
        the original ``raw`` value.
    """
    chapter = _chapter_from_section_id(section_id)
    if chapter is None:
        return raw

    alias_maps = _load_alias_maps()
    chapter_aliases = alias_maps.get(chapter, {})
    return chapter_aliases.get(raw, raw)


def parse_llm_response(json_str: str) -> list[Requirement]:
    """Parse an LLM JSON response into a list of Requirements.

    Accepts the following shapes:

    - Object with a top-level ``"requirements"`` list
    - Object keyed by section_id (``{"11-8": {...}}`` or
      ``{"11-8": [{...}, {...}]}``)
    - Bare list of requirement objects
    - Single requirement object

    Raises
    ------
    ParseError
        If the input is not valid JSON, or if any requirement object is
        missing required fields / contains unknown fields.
    """
    payload = _loads(json_str)
    raw_reqs = _normalise(payload)

    requirements: list[Requirement] = []
    for idx, raw in enumerate(raw_reqs):
        requirements.append(_build_requirement(raw, idx))
    return requirements


# ---------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------


def _loads(json_str: str) -> Any:
    if not isinstance(json_str, str):
        raise ParseError(f"Expected JSON string, got {type(json_str).__name__}")
    text = json_str.strip()
    if not text:
        raise ParseError("Empty JSON string")
    # Strip markdown code fences if the model added them anyway
    text = _strip_code_fence(text)
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ParseError(f"Invalid JSON: {exc}") from exc


_FENCE_RE = re.compile(r"^```(?:json)?\s*\n(.*?)\n```\s*$", re.DOTALL)


def _strip_code_fence(text: str) -> str:
    m = _FENCE_RE.match(text)
    if m:
        return m.group(1).strip()
    return text


def _normalise(payload: Any) -> list[dict[str, Any]]:
    """Normalise the various accepted shapes into a list of dicts."""
    if isinstance(payload, list):
        return [_ensure_dict(item, i) for i, item in enumerate(payload)]

    if not isinstance(payload, dict):
        raise ParseError(
            f"Expected object or list at top level, got {type(payload).__name__}"
        )

    if "requirements" in payload:
        inner = payload["requirements"]
        if not isinstance(inner, list):
            raise ParseError("'requirements' must be a list")
        return [_ensure_dict(item, i) for i, item in enumerate(inner)]

    # Section-keyed dict: {"11-8": {...}} or {"11-8": [{...}]}
    if all(_looks_like_section_id(k) for k in payload.keys()):
        flattened: list[dict[str, Any]] = []
        for sec_id, value in payload.items():
            if isinstance(value, list):
                for item in value:
                    d = _ensure_dict(item, len(flattened))
                    d.setdefault("section_id", sec_id)
                    flattened.append(d)
            elif isinstance(value, dict):
                d = dict(value)
                d.setdefault("section_id", sec_id)
                flattened.append(d)
            else:
                raise ParseError(
                    f"Section '{sec_id}' has invalid value type "
                    f"{type(value).__name__}"
                )
        return flattened

    # Bare single requirement object
    return [payload]


def _ensure_dict(item: Any, idx: int) -> dict[str, Any]:
    if not isinstance(item, dict):
        raise ParseError(
            f"Requirement at index {idx} must be an object, got "
            f"{type(item).__name__}"
        )
    return dict(item)


_SECTION_ID_RE = re.compile(r"^\d+-\d+[a-z]?$")


def _looks_like_section_id(key: Any) -> bool:
    if not isinstance(key, str):
        return False
    k = key.lstrip("§").strip()
    return bool(_SECTION_ID_RE.match(k))


def _build_requirement(raw: dict[str, Any], idx: int) -> Requirement:
    missing = [f for f in _REQUIRED_FIELDS if f not in raw or raw[f] in (None, "")]
    if missing:
        raise ParseError(
            f"Requirement {idx} missing required fields: {missing}"
        )

    unknown = set(raw.keys()) - _ALLOWED_FIELDS
    if unknown:
        raise ParseError(
            f"Requirement {idx} has unknown fields: {sorted(unknown)}"
        )

    section_id = str(raw["section_id"]).lstrip("§").strip()
    if not _SECTION_ID_RE.match(section_id):
        raise ParseError(
            f"Requirement {idx} has invalid section_id: {raw['section_id']!r}"
        )

    krav_type = normalize_krav_type(str(raw["krav_type"]), section_id)

    return Requirement(
        section_id=section_id,
        krav_type=krav_type,
        verdi=_coerce_value(raw["verdi"]),
        ledd=_opt_str(raw.get("ledd")),
        enhet=_opt_str(raw.get("enhet")),
        kilde=_opt_str(raw.get("kilde")),
        note=_opt_str(raw.get("note")),
    )


def _opt_str(value: Any) -> str | None:
    if value is None:
        return None
    s = str(value).strip()
    return s or None


def _coerce_value(value: Any) -> str:
    """Convert scalar requirement values to strings, preserve composite."""
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, str):
        return value
    # Lists/dicts: keep as JSON so callers can round-trip to structured data
    return json.dumps(value, ensure_ascii=False)
