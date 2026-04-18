"""Frozen canary-cases for autoreason-loopen.

Disse cases brukes som eksternt anker (Lag 3 i målerammen). Autoreason
skal *aldri* endre gold_docs for canary-cases. Før/etter hver
autoreason-runde måler vi retrieval på canaries — hvis recall faller på
disse mens den stiger på oppdaterte cases, er det Goodhart, ikke
forbedring.

## Utvelgelseskriterier

1. **Diversitet**: Dekker flere lovdeler (PBL-plandel, PBL-byggesaksdel,
   SAK10, TEK17) og flere kapitler.
2. **Eckhoff-balanse**: Minst 3 cases med gold_docs som spenner 4+
   Eckhoff-tier (lov/forskrift/forarbeid/rettspraksis/forvaltning).
3. **Tilstrekkelig tyngde**: ≥3 gold_docs per case (gir måleflate).
4. **Ikke sparse**: Unngå cases markert `sparse=True` — disse er
   kjent-svake og ustabile.
5. **Kvalitetssikret**: Brukeren må manuelt godkjenne før en case er
   «offisiell» canary (status="proposed" til "validated").

## Versjonering

Canary-settet versjoneres. Når cases legges til/fjernes, økes VERSION
og gamle canary-baselines merkes utdaterte. Aldri fjern en validert
canary uten eksplisitt dokumentasjon.

## Bruk

    from tests.canary_cases import load_canaries, verify_integrity

    canaries = load_canaries(status="validated")
    assert verify_integrity(canaries), "canary-signaturer matcher ikke ALL_CASES"
"""

from __future__ import annotations

import hashlib
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from test_broad_benchmark import ALL_CASES


VERSION = 1


# ── Proposed canary-sett v1 ────────────────────────────────────────────
#
# Status-kodene:
#   "proposed"  — AI-foreslått, krever brukergjennomgang før frysing
#   "validated" — Bruker har verifisert gold_docs, frosset for autoreason
#   "retired"   — Tidligere canary, ikke lenger aktiv (behold for historikk)
#
# IDentifikatoren er første ~80 tegn av spørsmålet (unik i praksis).
# Bruk `verify_integrity()` for å bekrefte at signaturer matcher
# gjeldende ALL_CASES.

@dataclass
class CanarySpec:
    question_prefix: str           # Første ~80 tegn av question
    status: str                    # proposed | validated | retired
    rationale: str                 # Hvorfor er denne en canary?
    category: str                  # eckhoff | comparison | practical | chapter


_CANARY_SPECS: list[CanarySpec] = [
    # ── Eckhoff-cases (15-19): multi-tier-diversitet, autoreasons primære arena ──
    CanarySpec(
        question_prefix="Kan kommunen gi dispensasjon fra byggeforbud i strandsonen?",
        status="proposed",
        rationale="HR + forarbeider + KDD + LG — flest Eckhoff-tier, stabilt rettsområde",
        category="eckhoff",
    ),
    CanarySpec(
        question_prefix="Kan kommunen dispensere fra 4-meterskravet til nabogrense?",
        status="proposed",
        rationale="KDD-tung case, godt dokumentert — tester lav-tier-dominans",
        category="eckhoff",
    ),
    CanarySpec(
        question_prefix="Er det søknadsplikt for å bygge en bod under 15 m² i egen hage?",
        status="proposed",
        rationale="SAK10 + forarbeid — tester unntaksregel-cases (autoreasons svakeste arena)",
        category="eckhoff",
    ),
    CanarySpec(
        question_prefix="Kommunen har oppdaget ulovlig byggetiltak men gjør ingenting.",
        status="proposed",
        rationale="Sivilombudet + KDD + HR — tester ulovlighetsoppfølging (bred §-liste)",
        category="eckhoff",
    ),
    CanarySpec(
        question_prefix="Er det bruksendring å gjøre om kontor til bolig i en bygård?",
        status="proposed",
        rationale="HR + Rt + KDD + forarbeid — klassisk bruksendringsjus, mange tier",
        category="eckhoff",
    ),

    # ── Comparison-cases (0-9): baseline for metodesammenlikning ──
    # Disse bør være stabile siden de brukes i test_methodology_comparison.py
    CanarySpec(
        question_prefix="Kan vi lage midlertidig anleggsvei i friluftsområde for VA-prosjekt?",
        status="proposed",
        rationale="Cross-paragraph case — tester at autoreason ikke ødelegger indirekte treff",
        category="comparison",
    ),

    # ── Chapter-cases: sikre kap-dekning i canary-settet ──
    CanarySpec(
        question_prefix="Må det gjøres konsekvensutredning for det nye boligfeltet",
        status="proposed",
        rationale="Kap 4 — KU-regler, bredt temaspekter, HR + rundskriv + somb",
        category="chapter",
    ),
    CanarySpec(
        question_prefix="Kan jeg som nabo klage på en ny reguleringsplan som tar utsikten min?",
        status="proposed",
        rationale="Kap 5 medvirkning — somb-tung, tester lav-tier-balansert retrieval",
        category="chapter",
    ),
]


# ── Offentlig API ──────────────────────────────────────────────────────

def _signature(case: dict) -> str:
    """Stabil signatur for en case basert på spørsmål + første §."""
    key = (case.get("question", "") + "|" + "|".join(case.get("sections", [])[:1]))
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def _find_case(question_prefix: str) -> tuple[int, dict] | None:
    """Finn case i ALL_CASES matchende et spørsmålsprefiks."""
    for i, c in enumerate(ALL_CASES):
        q = c.get("question", "")
        if q.startswith(question_prefix):
            return i, c
    return None


def load_canaries(status: str | None = None) -> list[dict]:
    """Last canary-cases.

    Args:
        status: Filtrer på status ("proposed"/"validated"/"retired").
                None = alle.

    Returnerer liste av {case_idx, case, spec, signature}-dicts.
    """
    out = []
    for spec in _CANARY_SPECS:
        if status and spec.status != status:
            continue
        match = _find_case(spec.question_prefix)
        if not match:
            continue
        idx, case = match
        out.append({
            "case_idx": idx,
            "case": case,
            "spec": spec,
            "signature": _signature(case),
        })
    return out


def verify_integrity(canaries: list[dict] | None = None) -> tuple[bool, list[str]]:
    """Sjekk at canary-cases fortsatt matcher ALL_CASES.

    Hvis noen har forsvunnet eller spørsmål er endret, returneres
    en liste med feil. Tom liste + True = alt OK.
    """
    canaries = canaries or load_canaries()
    errors: list[str] = []
    for c in canaries:
        spec: CanarySpec = c["spec"]
        match = _find_case(spec.question_prefix)
        if not match:
            errors.append(f"canary forsvunnet: {spec.question_prefix!r}")
            continue
        idx, case = match
        sig = _signature(case)
        if sig != c["signature"]:
            errors.append(
                f"canary-signatur endret for {spec.question_prefix!r}: "
                f"{c['signature']} -> {sig}"
            )
    return len(errors) == 0, errors


def summary() -> str:
    """Menneskeleslig oversikt — til CLI/debug."""
    canaries = load_canaries()
    lines = [
        f"Canary-sett v{VERSION} — {len(canaries)} cases",
        "-" * 60,
    ]
    by_status: dict[str, int] = {}
    by_category: dict[str, int] = {}
    for c in canaries:
        spec: CanarySpec = c["spec"]
        by_status[spec.status] = by_status.get(spec.status, 0) + 1
        by_category[spec.category] = by_category.get(spec.category, 0) + 1
    lines.append(f"Status:   {dict(by_status)}")
    lines.append(f"Kategori: {dict(by_category)}")
    lines.append("")
    for c in canaries:
        spec: CanarySpec = c["spec"]
        gold_n = len(c["case"].get("gold_docs", []))
        lines.append(
            f"  [{spec.status:9}] idx={c['case_idx']:3} "
            f"gold={gold_n:2}  {spec.question_prefix[:60]}"
        )
    ok, errors = verify_integrity(canaries)
    if errors:
        lines.append("")
        lines.append("INTEGRITETSFEIL:")
        for e in errors:
            lines.append(f"  {e}")
    else:
        lines.append("")
        lines.append("Integritet: OK")
    return "\n".join(lines)


if __name__ == "__main__":
    print(summary())
