"""Gold-doc audit-format: bakoverkompatibel utvidelse.

Nåværende gold-doc-format i tests/test_broad_benchmark.py er en
liste av dokument-ID-strenger:

    gold_docs: ["dok:data:kdd-2024-24-2555", ...]

Autoreason trenger sporbarhet for endringer — hvem foreslo hva, når,
med hvilket rasjonale og verbatim-sitat. Vi utvider formatet slik at
BÅDE rene strenger og strukturerte entries er gyldige:

    gold_docs: [
        "dok:data:kdd-2014-14-1269-3",          # Legacy — fortsatt gyldig
        {                                        # Utvidet — med audit
            "id": "dok:data:kdd-2024-24-2555",
            "added_by": "autoreason|manual|import",
            "added_at": "2026-04-18",
            "rationale": "...",
            "verbatim_quote": "...",            # Påkrevd når added_by=autoreason
            "reviewer": "user|null",
            "run_id": "pilot_case_17",          # Lenke til turneringsartefakt
        }
    ]

Utility-funksjonene her tar enten form og returnerer normaliserte data.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Iterable


@dataclass
class GoldDocEntry:
    """Normalisert gold-doc-oppføring.

    `added_by="legacy"` betyr at oppføringen ble importert som ren streng
    (ingen audit-trail). Disse må re-valideres manuelt før de stoles på i
    autoreason-beslutninger.
    """
    id: str
    added_by: str = "legacy"
    added_at: str | None = None
    rationale: str | None = None
    verbatim_quote: str | None = None
    reviewer: str | None = None
    run_id: str | None = None

    @classmethod
    def from_raw(cls, raw: str | dict) -> "GoldDocEntry":
        if isinstance(raw, str):
            return cls(id=raw)
        return cls(
            id=raw["id"],
            added_by=raw.get("added_by", "unknown"),
            added_at=raw.get("added_at"),
            rationale=raw.get("rationale"),
            verbatim_quote=raw.get("verbatim_quote"),
            reviewer=raw.get("reviewer"),
            run_id=raw.get("run_id"),
        )

    def to_raw(self) -> str | dict:
        """Serialiser tilbake — legacy-entries forblir rene strenger."""
        if self.added_by == "legacy" and not any([
            self.rationale, self.verbatim_quote, self.reviewer, self.run_id,
        ]):
            return self.id
        out = {"id": self.id, "added_by": self.added_by}
        if self.added_at:
            out["added_at"] = self.added_at
        if self.rationale:
            out["rationale"] = self.rationale
        if self.verbatim_quote:
            out["verbatim_quote"] = self.verbatim_quote
        if self.reviewer:
            out["reviewer"] = self.reviewer
        if self.run_id:
            out["run_id"] = self.run_id
        return out


def load_entries(gold_docs: list) -> list[GoldDocEntry]:
    """Parse en gold_docs-liste til normaliserte entries."""
    return [GoldDocEntry.from_raw(g) for g in gold_docs]


def ids(gold_docs: list) -> list[str]:
    """Hent bare ID-ene — erstatning for direkte indexing i benchmark-kode."""
    return [e.id for e in load_entries(gold_docs)]


def requires_verbatim(entry: GoldDocEntry) -> bool:
    """Autoreason-foreslåtte tillegg må ha verbatim-sitat før apply."""
    return entry.added_by == "autoreason"


def validate(entries: Iterable[GoldDocEntry]) -> list[str]:
    """Returner liste av valideringsfeil. Tom liste = alt OK."""
    errors: list[str] = []
    seen: set[str] = set()
    for e in entries:
        if e.id in seen:
            errors.append(f"duplikat: {e.id}")
        seen.add(e.id)
        if requires_verbatim(e) and not e.verbatim_quote:
            errors.append(f"{e.id}: added_by=autoreason mangler verbatim_quote")
        if e.added_by == "autoreason" and not e.run_id:
            errors.append(f"{e.id}: added_by=autoreason mangler run_id")
    return errors


def new_autoreason_entry(
    doc_id: str,
    rationale: str,
    verbatim_quote: str,
    run_id: str,
    reviewer: str | None = None,
) -> GoldDocEntry:
    """Fabrikk for autoreason-foreslåtte entries med alle påkrevde felter."""
    return GoldDocEntry(
        id=doc_id,
        added_by="autoreason",
        added_at=date.today().isoformat(),
        rationale=rationale,
        verbatim_quote=verbatim_quote,
        reviewer=reviewer,
        run_id=run_id,
    )
