"""Verbatim-sitat-validator.

Hver autoreason-foreslått gold-doc-tillegg må inkludere et ordrett sitat
fra dokumentet som adresserer casens spørsmål. Dette tvinger grounding
og gjør hallusinert «relevans» umulig.

Sitatet må:
1. Eksistere ordrett i dokumentteksten (normalisert for whitespace)
2. Være minimum 20 tegn langt (ikke trivielle ord-stumper)
3. Være maksimum 500 tegn (ikke kopi av halve dokumentet)

Bruk:
    from scripts.autoreason_loop.core.grounding import verify_quote
    result = verify_quote(hq, doc_id, quote)
    if not result.valid:
        print(result.reason)
"""

from __future__ import annotations

import re
from dataclasses import dataclass


MIN_QUOTE_LEN = 20
MAX_QUOTE_LEN = 500

# Whitespace-normalisering: alle mellomrom/newlines → ett mellomrom
_WS_RE = re.compile(r"\s+")


@dataclass
class GroundingResult:
    valid: bool
    reason: str = ""
    char_offset: int = -1       # Posisjon i normalisert dokumenttekst
    matched_text: str = ""       # Faktisk matchet (normalisert)


def _normalize(text: str) -> str:
    """Kollapser whitespace og strip. Bevarer tegn for øvrig."""
    return _WS_RE.sub(" ", text).strip()


def verify_quote_in_text(quote: str, text: str) -> GroundingResult:
    """Sjekk om et sitat finnes ordrett i en tekst.

    Matcher etter whitespace-normalisering — autoreason-LLM kan bryte
    linjer annerledes enn kilden, men ord og tegnsetting må være like.
    """
    q_norm = _normalize(quote)
    if not q_norm:
        return GroundingResult(False, "tomt sitat")
    if len(q_norm) < MIN_QUOTE_LEN:
        return GroundingResult(
            False, f"sitat for kort ({len(q_norm)} < {MIN_QUOTE_LEN} tegn)"
        )
    if len(q_norm) > MAX_QUOTE_LEN:
        return GroundingResult(
            False, f"sitat for langt ({len(q_norm)} > {MAX_QUOTE_LEN} tegn)"
        )

    t_norm = _normalize(text)
    idx = t_norm.find(q_norm)
    if idx < 0:
        return GroundingResult(False, "sitat finnes ikke ordrett i kilden")
    return GroundingResult(
        True, "ok", char_offset=idx, matched_text=q_norm
    )


def verify_quote(hq, doc_id: str, quote: str) -> GroundingResult:
    """Sjekk sitatet mot `hq.read_full_content(doc_id)`.

    `hq` er en HypergraphQuery-instans. Hvis dokumentet ikke har
    content_path, returnerer vi invalid med informativ reason.
    """
    content = hq.read_full_content(doc_id)
    if content is None:
        return GroundingResult(False, f"dokument {doc_id} har ikke tilgjengelig innhold")
    return verify_quote_in_text(quote, content)


def verify_all(hq, proposals: list[dict]) -> list[tuple[dict, GroundingResult]]:
    """Valider en liste med forslag.

    `proposals` er liste av dicts med felter `id` og `verbatim_quote`.
    Returnerer (proposal, result) tupler. Bruk for batch-validering før
    apply.
    """
    out = []
    for p in proposals:
        if "verbatim_quote" not in p:
            out.append((p, GroundingResult(False, "mangler verbatim_quote")))
            continue
        out.append((p, verify_quote(hq, p["id"], p["verbatim_quote"])))
    return out
