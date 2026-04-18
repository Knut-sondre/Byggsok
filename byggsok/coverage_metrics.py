"""Strukturelle dekningsmetrikker (Lag 2 i autoreason-målerammen).

Disse metrikkene måler om et gold-doc-sett reflekterer *lovens*
kildestruktur, ikke *systemets* retrieval-output. De er derfor ikke-
sirkulære: autoreason kan forbedre dem uten å gjøre benchmark-recall
til et bevegelig mål.

Fire metrikker:

1. eckhoff_tier_coverage — Hvilke Eckhoff-nivåer er tilgjengelige i
   korpus for casens klassifiserte §§, og hvilke av dem er representert
   i gold_docs? Returnerer en score 0-1 + diagnostikk.

2. authority_balance_ratio — Ratio av høy-tier autoritet
   (lov/forskrift/forarbeider/rettspraksis) vs lav-tier
   (forvaltningspraksis/sivilombudet/rundskriv). Lav ratio = over-
   avhengighet av forvaltningspraksis.

3. temporal_recency_coverage — Inkluderes relevante nyere kilder?
   Måler om nyeste dokument i korpus for casens §§ (siste 3 år) er
   representert i gold_docs.

4. section_refinement_rate — Bruker gold_docs bokstav-IDer (§20-1-k)
   for paragrafer der slike finnes? Løsere binding = bredere treff =
   lavere presisjon.

Ingen av disse kan erstatte menneskelig dom. De er strukturelle
anker som fanger *mulige* forbedringer — ikke *bekreftede*.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

# Eckhoff-tier-gruppering. «High» er bindende/kvasi-bindende kilder.
# «Low» er tolkende/informerende kilder. Gruppering påvirker
# authority_balance_ratio.
HIGH_TIER_TYPES = {"law_text", "regulation_text", "preparatory_work", "court_ruling"}
LOW_TIER_TYPES = {"document", "circular", "guidance"}

# Returnerbare typer (brukes i resolve_question_broad-output)
RETURNABLE_TYPES = {
    "preparatory_work", "court_ruling", "document", "circular", "guidance"
}


@dataclass
class CoverageScore:
    """Aggregert Lag 2-score for én case."""
    case_idx: int | None = None
    eckhoff_tier_coverage: float = 0.0
    available_tiers: set[str] = field(default_factory=set)
    covered_tiers: set[str] = field(default_factory=set)
    missing_tiers: set[str] = field(default_factory=set)
    authority_balance_ratio: float = 0.0
    high_tier_count: int = 0
    low_tier_count: int = 0
    temporal_recency: float | None = None        # None = kan ikke beregnes
    newest_in_corpus: str | None = None           # YYYY-format
    newest_in_gold: str | None = None
    section_refinement_rate: float | None = None  # None hvis ingen brede §§
    broad_sections_with_letters: int = 0
    broad_sections_total: int = 0

    def composite(self) -> float:
        """Enkel lineær sammenslåing for rangering/sortering."""
        parts = [self.eckhoff_tier_coverage, self.authority_balance_ratio]
        if self.temporal_recency is not None:
            parts.append(self.temporal_recency)
        if self.section_refinement_rate is not None:
            parts.append(self.section_refinement_rate)
        return sum(parts) / len(parts)


def _collect_corpus_types_for_sections(hq, section_ids: list[str]) -> dict[str, set[str]]:
    """For hver §, returner settet av Eckhoff-typer som eksisterer i korpus."""
    result: dict[str, set[str]] = {}
    for sec in section_ids:
        docs = hq._paragraph_index.get(sec, [])
        types: set[str] = set()
        for doc_id in docs:
            node = hq._nodes_by_id.get(doc_id)
            if node:
                t = node.get("type", "")
                if t in RETURNABLE_TYPES:
                    types.add(t)
        result[sec] = types
    return result


def _gold_doc_types(hq, gold_doc_ids: list[str]) -> dict[str, str]:
    """Returnerer {doc_id: type} for alle gold docs som finnes i grafen."""
    out: dict[str, str] = {}
    for gid in gold_doc_ids:
        node = hq.node(gid) or hq.node(gid.replace("-", "_"))
        if node:
            out[gid] = node.get("type", "unknown")
    return out


def eckhoff_tier_coverage(
    hq, sections: list[str], gold_doc_ids: list[str]
) -> tuple[float, set[str], set[str], set[str]]:
    """Hvor stor andel av tilgjengelige Eckhoff-tier er representert?

    Returnerer (score, available, covered, missing).

    Tilgjengelige tier = union av Eckhoff-typer som finnes for *noen* av
    casens §§ i korpus. Dekte tier = Eckhoff-typer i gold_docs.

    Tolkning:
    - score=1.0 betyr alle potensielt tilgjengelige tier er representert
    - score<1.0 indikerer ukjørte kildetyper som kunne vært inkludert
    - Hvis tilgjengelige=∅ (ingen docs for §§) returnerer vi score=1.0
      fordi det ikke er noe å dekke.
    """
    corpus_types_per_sec = _collect_corpus_types_for_sections(hq, sections)
    available: set[str] = set().union(*corpus_types_per_sec.values()) if corpus_types_per_sec else set()

    gold_types = set(_gold_doc_types(hq, gold_doc_ids).values())
    # Filter til returnerbare — «unknown» teller ikke
    covered = gold_types & RETURNABLE_TYPES

    if not available:
        return 1.0, set(), covered, set()

    # Dekning = snittet av available og covered, normalisert til available
    relevant_covered = covered & available
    score = len(relevant_covered) / len(available)
    missing = available - covered
    return score, available, covered, missing


def authority_balance_ratio(
    hq, gold_doc_ids: list[str]
) -> tuple[float, int, int]:
    """High-tier count / (high + low). 1.0 = kun bindende kilder,
    0.0 = kun tolkende kilder. En balansert case har typisk 0.3-0.6.

    Returnerer (ratio, high_count, low_count).
    """
    types = _gold_doc_types(hq, gold_doc_ids)
    high = sum(1 for t in types.values() if t in HIGH_TIER_TYPES)
    low = sum(1 for t in types.values() if t in LOW_TIER_TYPES)
    total = high + low
    if total == 0:
        return 0.0, 0, 0
    return high / total, high, low


_YEAR_RE = re.compile(r"(19|20)\d{2}")


def _extract_year(node: dict) -> str | None:
    """Prøv å trekke ut år fra et dokument-node.

    Sjekker felter i prioritert rekkefølge:
    - `date` (full ISO-dato)
    - `year`
    - `id` (som inneholder år for KDD/somb/hr)
    - `label` (fallback — matcher første 4-sifrede år)
    """
    for field_name in ("date", "year"):
        val = node.get(field_name)
        if val:
            m = _YEAR_RE.search(str(val))
            if m:
                return m.group(0)
    for field_name in ("id", "label"):
        val = node.get(field_name, "")
        m = _YEAR_RE.search(str(val))
        if m:
            return m.group(0)
    return None


def temporal_recency_coverage(
    hq, sections: list[str], gold_doc_ids: list[str],
    recency_window_years: int = 3,
) -> tuple[float | None, str | None, str | None]:
    """Er nyeste tilgjengelige kilde (siste N år) representert i gold docs?

    Returnerer (score, newest_in_corpus, newest_in_gold).

    Score:
    - 1.0 = nyeste gold-doc er innenfor recency_window av nyeste korpus-doc
    - 0.0 = nyeste gold-doc er eldre enn recency_window
    - None = umulig å beregne (ingen år-data)
    """
    # Samle alle korpus-docs for casens §§
    all_doc_ids: set[str] = set()
    for sec in sections:
        for did in hq._paragraph_index.get(sec, []):
            all_doc_ids.add(did)

    def _year_for(doc_id: str) -> int | None:
        node = hq._nodes_by_id.get(doc_id)
        if not node:
            return None
        y = _extract_year(node)
        return int(y) if y else None

    corpus_years = [y for y in (_year_for(d) for d in all_doc_ids) if y]
    gold_years = [y for y in (_year_for(d) for d in gold_doc_ids) if y]

    if not corpus_years or not gold_years:
        return None, None, None

    newest_corpus = max(corpus_years)
    newest_gold = max(gold_years)

    # Score = 1.0 hvis gold-newest er innen N år av corpus-newest
    gap = newest_corpus - newest_gold
    if gap <= recency_window_years:
        score = 1.0
    else:
        # Graduell falloff: score = max(0, 1 - (gap - window) / 10)
        score = max(0.0, 1.0 - (gap - recency_window_years) / 10.0)

    return score, str(newest_corpus), str(newest_gold)


# Paragrafer hvor vi forventer bokstav-raffinering (kjente brede §§).
# Utvides når nye brede paragrafer identifiseres.
BROAD_SECTIONS_WITH_LETTERS = {
    "lov:pbl§20-1", "lov:pbl§20-3", "lov:pbl§20-4", "lov:pbl§20-5",
    "lov:sak10§4-1", "lov:sak10§4-2", "lov:sak10§4-3",
}

_LETTER_SUFFIX_RE = re.compile(r"-[a-z]$")


def section_refinement_rate(
    sections: list[str]
) -> tuple[float | None, int, int]:
    """For §§ som har bokstav-undernoder, hvor stor andel er refinert?

    Returnerer (rate, refined_count, broad_total).

    None returneres hvis casen ikke har noen brede §§ — refinement
    er da ikke applikabelt.
    """
    broad = [s for s in sections if s in BROAD_SECTIONS_WITH_LETTERS]
    if not broad:
        return None, 0, 0

    # Tell §§ hvor minst én bokstav-variant finnes i sections-listen
    refined = 0
    for broad_sec in broad:
        prefix = broad_sec  # f.eks. "lov:pbl§20-1"
        has_letter = any(
            s.startswith(prefix + "-") and _LETTER_SUFFIX_RE.search(s)
            for s in sections
        )
        if has_letter:
            refined += 1

    return refined / len(broad), refined, len(broad)


def score_case(hq, case: dict, case_idx: int | None = None) -> CoverageScore:
    """Beregn alle Lag 2-metrikker for én benchmark-case.

    `case` må ha felter: `sections`, `gold_docs`.
    Gold_docs kan være liste av strenger eller audit-dicts (se
    `scripts.autoreason_loop.core.audit`).
    """
    from scripts.autoreason_loop.core.audit import ids as _gold_ids
    sections = case.get("sections", [])
    gold_ids = _gold_ids(case.get("gold_docs", []))

    eckhoff_score, available, covered, missing = eckhoff_tier_coverage(
        hq, sections, gold_ids
    )
    balance, high_n, low_n = authority_balance_ratio(hq, gold_ids)
    recency, newest_corpus, newest_gold = temporal_recency_coverage(
        hq, sections, gold_ids
    )
    refinement, refined_n, broad_n = section_refinement_rate(sections)

    return CoverageScore(
        case_idx=case_idx,
        eckhoff_tier_coverage=round(eckhoff_score, 3),
        available_tiers=available,
        covered_tiers=covered,
        missing_tiers=missing,
        authority_balance_ratio=round(balance, 3),
        high_tier_count=high_n,
        low_tier_count=low_n,
        temporal_recency=round(recency, 3) if recency is not None else None,
        newest_in_corpus=newest_corpus,
        newest_in_gold=newest_gold,
        section_refinement_rate=round(refinement, 3) if refinement is not None else None,
        broad_sections_with_letters=refined_n,
        broad_sections_total=broad_n,
    )


def format_score(score: CoverageScore) -> str:
    """Menneskeleslig oppsummering."""
    lines = [
        f"Case {score.case_idx}" if score.case_idx is not None else "Case:",
        f"  Eckhoff-tier:  {score.eckhoff_tier_coverage:.3f} "
        f"(covered={sorted(score.covered_tiers)}, missing={sorted(score.missing_tiers)})",
        f"  Authority:     {score.authority_balance_ratio:.3f} "
        f"(high={score.high_tier_count}, low={score.low_tier_count})",
    ]
    if score.temporal_recency is not None:
        lines.append(
            f"  Recency:       {score.temporal_recency:.3f} "
            f"(corpus={score.newest_in_corpus}, gold={score.newest_in_gold})"
        )
    if score.section_refinement_rate is not None:
        lines.append(
            f"  §-refinement:  {score.section_refinement_rate:.3f} "
            f"({score.broad_sections_with_letters}/{score.broad_sections_total} brede §§)"
        )
    lines.append(f"  Composite:     {score.composite():.3f}")
    return "\n".join(lines)
