"""
Romprogram-inferens for TEK17-prosjektering.

Kap 13 (inneklima/ventilasjon) og deler av kap 12 (planløsning) har
romtype-avhengige krav. TEK17 §13-2 nevner eksplisitt soverom, kjøkken,
bad, toalett og vaskerom; §13-3 skiller mellom kontor, salgslokale,
undervisningsrom m.m. Lag 3 kan ikke produsere konkrete rom-krav uten
å vite hvilke rom prosjektet har.

Designbeslutning (DESIGN_PLAN.md §«Viktige designbeslutninger» #1):
hybrid romprogram. Brukeren kan oppgi eget romprogram, men hvis ikke
infererer systemet standardrom fra tiltakstypen. Alle inferrerte rom
markeres `må_bekreftes=True` slik at det er åpenbart hva som er
antakelser og hva brukeren faktisk har bekreftet.

Arbeidsflyt:
    1. `infer_romprogram(tiltakstype, bra, boenheter)` → standardrom
       (alle `må_bekreftes=True`).
    2. Brukeren oppgir eventuelt eget romprogram.
    3. `merge_romprogram(inferred, user_provided)` kombinerer:
         - Brukerangitte rom overstyrer inferrerte (romtype-match)
           og får `må_bekreftes=False`, `brukerangitt=True`.
         - Inferrerte rom som ikke overstyres beholdes med
           `må_bekreftes=True`.
         - Nye brukerangitte rom (uten match) legges til som
           `brukerangitt=True`, `må_bekreftes=False`.

Standardrom per tiltakstype er definert i `romprogram.yaml`.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

_ROOT = Path(__file__).resolve().parent
_ROMPROGRAM_PATH = _ROOT / "romprogram.yaml"


@dataclass
class Rom:
    """Et enkelt rom i et romprogram.

    Attributes:
        romtype: Navn på romtypen (stue, soverom, kontor, husdyrrom ...).
        areal: Areal for ett rom i m². Totalt areal = areal * antall.
        antall: Antall rom av denne typen i prosjektet.
        må_bekreftes: True hvis rommet er inferrert og må bekreftes av
            bruker før det brukes som grunnlag for kravresolusjon.
        brukerangitt: True hvis brukeren eksplisitt har oppgitt rommet.
    """

    romtype: str
    areal: float
    antall: int
    må_bekreftes: bool = False
    brukerangitt: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "romtype": self.romtype,
            "areal": self.areal,
            "antall": self.antall,
            "må_bekreftes": self.må_bekreftes,
            "brukerangitt": self.brukerangitt,
        }


@dataclass
class Romprogram:
    """Et sett med rom og deres opprinnelse.

    Attributes:
        rom: Liste av Rom-objekter.
        kilde: Beskrivelse av hvor romprogrammet kommer fra
            (inferens-hjemmel, brukerinput, sammenslåing, ...).
    """

    rom: list[Rom]
    kilde: str

    def total_areal(self) -> float:
        """Sum av alle rommenes areal * antall."""
        return sum(r.areal * r.antall for r in self.rom)

    def romtyper(self) -> list[str]:
        """Liste over unike romtyper i programmet."""
        seen: list[str] = []
        for r in self.rom:
            if r.romtype not in seen:
                seen.append(r.romtype)
        return seen

    def as_dict(self) -> dict[str, Any]:
        return {
            "kilde": self.kilde,
            "rom": [r.as_dict() for r in self.rom],
        }


def _load_romprogram_yaml(path: Path = _ROMPROGRAM_PATH) -> dict:
    with open(path) as f:
        return yaml.safe_load(f) or {}


def infer_romprogram(
    tiltakstype: str,
    bra: float,
    boenheter: int,
    data: dict | None = None,
) -> Romprogram:
    """Inferrer standard romprogram fra tiltakstype og parametre.

    Alle inferrerte rom får `må_bekreftes=True`. Brukeren må bekrefte
    eller overstyre (via merge_romprogram) før Lag 3 produserer
    endelige krav.

    Args:
        tiltakstype: DiBK-tiltakstype (f.eks. "nybygg_bolig").
        bra: Bruksareal i m² — brukes til per-100m²-skalering.
        boenheter: Antall boenheter — multipliserer per-boenhet-rom.
        data: Valgfritt overstyr av YAML-data (for testing).

    Returns:
        Romprogram med inferrerte rom, alle med må_bekreftes=True.
        Hvis tiltakstypen ikke har standardrom returneres tom liste —
        ikke alle tiltakstyper har rom (anlegg, eiendom, riving).
    """
    if data is None:
        data = _load_romprogram_yaml()

    tiltakstyper = data.get("tiltakstyper", {})
    spec = tiltakstyper.get(tiltakstype)

    if not spec:
        return Romprogram(
            rom=[],
            kilde=f"inferens — ingen standardrom definert for {tiltakstype}",
        )

    rom: list[Rom] = []

    # Per-boenhet rom (typisk bolig: stue, soverom, bad ...)
    boenheter_scale = max(int(boenheter), 1)
    for item in spec.get("per_boenhet", []) or []:
        antall = int(item.get("antall", 1)) * boenheter_scale
        rom.append(
            Rom(
                romtype=item["romtype"],
                areal=float(item.get("areal", 0)),
                antall=antall,
                må_bekreftes=True,
                brukerangitt=False,
            )
        )

    # Per-100-m²-BRA rom (typisk kontor: kontor, møterom, toalett ...)
    if bra > 0:
        scale = float(bra) / 100.0
        for item in spec.get("per_100m2_bra", []) or []:
            antall_raw = float(item.get("antall_per_100m2", 0)) * scale
            antall = max(1, round(antall_raw))
            rom.append(
                Rom(
                    romtype=item["romtype"],
                    areal=float(item.get("areal", 0)),
                    antall=antall,
                    må_bekreftes=True,
                    brukerangitt=False,
                )
            )

    # Faste rom (uavhengig av BRA/boenheter: resepsjon, melkerom ...)
    for item in spec.get("fixed", []) or []:
        rom.append(
            Rom(
                romtype=item["romtype"],
                areal=float(item.get("areal", 0)),
                antall=int(item.get("antall", 1)),
                må_bekreftes=True,
                brukerangitt=False,
            )
        )

    kilde_note = spec.get("kilde", "romprogram.yaml")
    return Romprogram(
        rom=rom,
        kilde=f"inferens fra {tiltakstype} — {kilde_note}",
    )


def merge_romprogram(
    inferred: Romprogram,
    user_provided: Romprogram | None,
) -> Romprogram:
    """Slår sammen brukerangitt romprogram med inferrerte standardrom.

    Regler:
        - Brukerangitte rom overstyrer inferrerte ved romtype-match.
          Det overstyrte rommet får areal/antall fra brukeren,
          `må_bekreftes=False` og `brukerangitt=True`.
        - Inferrerte rom uten match i brukerinput beholdes som de er
          (fortsatt `må_bekreftes=True`).
        - Brukerangitte rom uten inferrert match legges til med
          `må_bekreftes=False`, `brukerangitt=True`.
        - Hvis `user_provided` er None eller tomt returneres en kopi
          av `inferred` uendret.

    Args:
        inferred: Resultat fra `infer_romprogram()`.
        user_provided: Brukerangitt romprogram (eller None).

    Returns:
        Et sammenslått Romprogram.
    """
    if user_provided is None or not user_provided.rom:
        return Romprogram(
            rom=[_copy_rom(r) for r in inferred.rom],
            kilde=inferred.kilde,
        )

    user_by_type: dict[str, Rom] = {r.romtype: r for r in user_provided.rom}
    result: list[Rom] = []
    overstyrt: set[str] = set()

    # Gå gjennom inferrerte rom i opprinnelig rekkefølge
    for r in inferred.rom:
        if r.romtype in user_by_type:
            u = user_by_type[r.romtype]
            result.append(
                Rom(
                    romtype=u.romtype,
                    areal=u.areal,
                    antall=u.antall,
                    må_bekreftes=False,
                    brukerangitt=True,
                )
            )
            overstyrt.add(r.romtype)
        else:
            result.append(_copy_rom(r))

    # Legg til brukerangitte rom som ikke hadde inferrert match
    for r in user_provided.rom:
        if r.romtype not in overstyrt:
            result.append(
                Rom(
                    romtype=r.romtype,
                    areal=r.areal,
                    antall=r.antall,
                    må_bekreftes=False,
                    brukerangitt=True,
                )
            )

    kilde_parts = [inferred.kilde]
    if user_provided.kilde:
        kilde_parts.append(user_provided.kilde)
    kilde_parts.append("sammenslått med brukerinput")
    return Romprogram(rom=result, kilde=" | ".join(p for p in kilde_parts if p))


def _copy_rom(r: Rom) -> Rom:
    return Rom(
        romtype=r.romtype,
        areal=r.areal,
        antall=r.antall,
        må_bekreftes=r.må_bekreftes,
        brukerangitt=r.brukerangitt,
    )


# ──────────────────────────────────────────────────────────────
# CLI convenience
# ──────────────────────────────────────────────────────────────

def _print_romprogram(rp: Romprogram) -> None:
    print(f"Romprogram ({rp.kilde}):")
    if not rp.rom:
        print("  (ingen rom)")
        return
    for r in rp.rom:
        marks = []
        if r.brukerangitt:
            marks.append("brukerangitt")
        if r.må_bekreftes:
            marks.append("må bekreftes")
        mark_str = f" [{', '.join(marks)}]" if marks else ""
        print(
            f"  {r.antall:>3}x {r.romtype:<15} {r.areal:>5} m²{mark_str}"
        )
    print(f"  Totalt: {rp.total_areal():.0f} m²")


if __name__ == "__main__":
    import sys

    tiltakstype = sys.argv[1] if len(sys.argv) > 1 else "nybygg_bolig"
    bra = float(sys.argv[2]) if len(sys.argv) > 2 else 180.0
    boenheter = int(sys.argv[3]) if len(sys.argv) > 3 else 1

    rp = infer_romprogram(tiltakstype, bra=bra, boenheter=boenheter)
    _print_romprogram(rp)
