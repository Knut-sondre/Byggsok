"""Unit-tester for prosjektering/romprogram.py.

Dekker både inferens fra standarddata (romprogram.yaml) og merging med
brukerinput. Testene laster den faktiske YAML-filen for å verifisere at
datagrunnlaget og koden fungerer ende-til-ende.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from prosjektering.romprogram import (
    Rom,
    Romprogram,
    infer_romprogram,
    merge_romprogram,
)


# ──────────────────────────────────────────────────────────────
# infer_romprogram — standarddata fra romprogram.yaml
# ──────────────────────────────────────────────────────────────

def test_infer_bolig_has_tek17_13_2_rooms():
    """TEK17 §13-2 nevner eksplisitt stue, kjøkken, soverom, bad, toalett.
    Standardsettet for nybygg_bolig må dekke disse romtypene."""
    rp = infer_romprogram("nybygg_bolig", bra=180, boenheter=1)
    romtyper = {r.romtype for r in rp.rom}
    assert "stue" in romtyper
    assert "kjøkken" in romtyper
    assert "soverom" in romtyper
    assert "bad" in romtyper
    assert "toalett" in romtyper


def test_infer_bolig_all_rooms_need_confirmation():
    """Alle inferrerte rom skal være markert må_bekreftes=True."""
    rp = infer_romprogram("nybygg_bolig", bra=180, boenheter=1)
    assert len(rp.rom) > 0
    assert all(r.må_bekreftes for r in rp.rom), (
        "Alle inferrerte rom må ha må_bekreftes=True"
    )
    assert all(not r.brukerangitt for r in rp.rom), (
        "Inferrerte rom skal ikke markeres som brukerangitt"
    )


def test_infer_bolig_scales_with_boenheter():
    """Per-boenhet-rom skal multipliseres med antall boenheter."""
    single = infer_romprogram("nybygg_bolig", bra=180, boenheter=1)
    duplex = infer_romprogram("nybygg_bolig", bra=360, boenheter=2)

    single_sov = next(r for r in single.rom if r.romtype == "soverom")
    duplex_sov = next(r for r in duplex.rom if r.romtype == "soverom")
    assert duplex_sov.antall == 2 * single_sov.antall

    single_bad = next(r for r in single.rom if r.romtype == "bad")
    duplex_bad = next(r for r in duplex.rom if r.romtype == "bad")
    assert duplex_bad.antall == 2 * single_bad.antall


def test_infer_kontorbygg_scales_with_bra():
    """per_100m2_bra-rom skal skalere med BRA."""
    small = infer_romprogram("nybygg_over70", bra=100, boenheter=0)
    large = infer_romprogram("nybygg_over70", bra=500, boenheter=0)

    small_kontor = next(r for r in small.rom if r.romtype == "kontor")
    large_kontor = next(r for r in large.rom if r.romtype == "kontor")
    assert large_kontor.antall > small_kontor.antall
    # 500/100 * 5 = 25 kontorer, 100/100 * 5 = 5 kontorer
    assert large_kontor.antall == 25
    assert small_kontor.antall == 5


def test_infer_kontorbygg_has_fixed_rooms():
    """fixed-rom skal alltid finnes uavhengig av BRA."""
    rp = infer_romprogram("nybygg_over70", bra=100, boenheter=0)
    romtyper = {r.romtype for r in rp.rom}
    assert "resepsjon" in romtyper
    assert "pauserom" in romtyper


def test_infer_driftsbygg_populated():
    """Driftsbygg skal ha husdyrrom + servicerom."""
    rp = infer_romprogram("driftsbygg_under1000", bra=500, boenheter=0)
    romtyper = {r.romtype for r in rp.rom}
    assert "husdyrrom" in romtyper
    assert "foringsrom" in romtyper
    assert "melkerom" in romtyper
    assert all(r.må_bekreftes for r in rp.rom)


def test_infer_mikrohus_compact_rooms():
    """Mikrohus (§1-2(2)) skal ha forenklet romsett."""
    rp = infer_romprogram("mikrohus", bra=28, boenheter=1)
    assert len(rp.rom) >= 2
    assert all(r.må_bekreftes for r in rp.rom)
    romtyper = {r.romtype for r in rp.rom}
    # Mikrohus har typisk kombinert oppholdsrom, ikke egen stue
    assert "oppholdsrom" in romtyper or "stue" in romtyper


def test_infer_at_least_five_tiltakstyper_defined():
    """romprogram.yaml skal dekke minst 5 tiltakstyper."""
    required = [
        "nybygg_bolig",
        "nybygg_over70",
        "driftsbygg_under1000",
        "mikrohus",
        "nybygg_under70",
    ]
    defined = 0
    for t in required:
        rp = infer_romprogram(t, bra=200, boenheter=1)
        if rp.rom:
            defined += 1
    assert defined >= 5, (
        f"Forventet minst 5 tiltakstyper med rom, fant {defined}"
    )


def test_infer_unknown_tiltakstype_returns_empty():
    """Ukjente tiltakstyper skal returnere tomt program uten feil."""
    rp = infer_romprogram("ikke_en_ekte_tiltakstype", bra=100, boenheter=1)
    assert rp.rom == []
    assert "ingen standardrom" in rp.kilde.lower()


def test_infer_kilde_references_source():
    """Kildereferansen skal være informativ."""
    rp = infer_romprogram("nybygg_bolig", bra=180, boenheter=1)
    assert "inferens" in rp.kilde.lower()
    assert "nybygg_bolig" in rp.kilde


def test_infer_with_test_data_overrides_yaml():
    """data-parameter lar tester overstyre YAML-innlasting."""
    test_data = {
        "tiltakstyper": {
            "testcase": {
                "kilde": "test",
                "per_boenhet": [
                    {"romtype": "testrom", "areal": 10, "antall": 2}
                ],
            }
        }
    }
    rp = infer_romprogram("testcase", bra=0, boenheter=3, data=test_data)
    assert len(rp.rom) == 1
    assert rp.rom[0].romtype == "testrom"
    assert rp.rom[0].antall == 6  # 2 * 3 boenheter
    assert rp.rom[0].areal == 10
    assert rp.rom[0].må_bekreftes is True


# ──────────────────────────────────────────────────────────────
# merge_romprogram — bruker-overstyring
# ──────────────────────────────────────────────────────────────

def test_merge_user_override_marks_brukerangitt():
    """Brukerrom som matcher inferrert romtype skal overstyre verdier
    og settes brukerangitt=True, må_bekreftes=False."""
    inferred = infer_romprogram("nybygg_bolig", bra=180, boenheter=1)
    user = Romprogram(
        rom=[Rom(romtype="soverom", areal=12, antall=4)],
        kilde="bruker",
    )
    merged = merge_romprogram(inferred, user)

    soverom = [r for r in merged.rom if r.romtype == "soverom"]
    assert len(soverom) == 1
    assert soverom[0].antall == 4
    assert soverom[0].areal == 12
    assert soverom[0].brukerangitt is True
    assert soverom[0].må_bekreftes is False


def test_merge_non_overridden_rooms_stay_må_bekreftes():
    """Inferrerte rom uten brukeroverstyring skal beholdes med
    må_bekreftes=True."""
    inferred = infer_romprogram("nybygg_bolig", bra=180, boenheter=1)
    user = Romprogram(
        rom=[Rom(romtype="soverom", areal=12, antall=4)],
        kilde="bruker",
    )
    merged = merge_romprogram(inferred, user)

    stue = next(r for r in merged.rom if r.romtype == "stue")
    assert stue.må_bekreftes is True
    assert stue.brukerangitt is False


def test_merge_new_user_room_added():
    """Brukerrom uten inferrert match skal legges til."""
    inferred = infer_romprogram("nybygg_bolig", bra=180, boenheter=1)
    user = Romprogram(
        rom=[Rom(romtype="hjemmekontor", areal=8, antall=1)],
        kilde="bruker",
    )
    merged = merge_romprogram(inferred, user)

    hjemmekontor = [r for r in merged.rom if r.romtype == "hjemmekontor"]
    assert len(hjemmekontor) == 1
    assert hjemmekontor[0].brukerangitt is True
    assert hjemmekontor[0].må_bekreftes is False


def test_merge_none_user_preserves_inferred():
    """None eller tom brukerinput skal returnere inferrerte rom uendret."""
    inferred = infer_romprogram("nybygg_bolig", bra=180, boenheter=1)

    merged_none = merge_romprogram(inferred, None)
    assert len(merged_none.rom) == len(inferred.rom)
    assert all(r.må_bekreftes for r in merged_none.rom)

    merged_empty = merge_romprogram(
        inferred,
        Romprogram(rom=[], kilde="tom bruker"),
    )
    assert len(merged_empty.rom) == len(inferred.rom)
    assert all(r.må_bekreftes for r in merged_empty.rom)


def test_merge_does_not_duplicate_rooms():
    """Et overstyrt rom skal forekomme nøyaktig én gang."""
    inferred = infer_romprogram("nybygg_bolig", bra=180, boenheter=1)
    user = Romprogram(
        rom=[Rom(romtype="soverom", areal=12, antall=4)],
        kilde="bruker",
    )
    merged = merge_romprogram(inferred, user)

    romtyper = [r.romtype for r in merged.rom]
    assert romtyper.count("soverom") == 1


def test_merge_preserves_room_order():
    """Inferrerte rom skal beholde opprinnelig rekkefølge etter merge."""
    inferred = infer_romprogram("nybygg_bolig", bra=180, boenheter=1)
    original_order = [r.romtype for r in inferred.rom]
    user = Romprogram(
        rom=[Rom(romtype="soverom", areal=12, antall=4)],
        kilde="bruker",
    )
    merged = merge_romprogram(inferred, user)

    merged_inferred_order = [
        r.romtype for r in merged.rom if r.romtype in original_order
    ]
    assert merged_inferred_order == original_order


def test_merge_kilde_documents_source():
    """Etter merge skal kilde-strengen dokumentere sammenslåingen."""
    inferred = infer_romprogram("nybygg_bolig", bra=180, boenheter=1)
    user = Romprogram(
        rom=[Rom(romtype="soverom", areal=12, antall=4)],
        kilde="brukerinput fra CLI",
    )
    merged = merge_romprogram(inferred, user)
    assert "inferens" in merged.kilde.lower()
    assert "sammenslått" in merged.kilde.lower()


def test_merge_multiple_overrides_and_additions():
    """Kombinasjon: overstyre 2 inferrerte + legge til 1 nytt."""
    inferred = infer_romprogram("nybygg_bolig", bra=180, boenheter=1)
    user = Romprogram(
        rom=[
            Rom(romtype="stue", areal=30, antall=1),
            Rom(romtype="bad", areal=8, antall=2),
            Rom(romtype="walk_in", areal=4, antall=1),
        ],
        kilde="bruker",
    )
    merged = merge_romprogram(inferred, user)

    stue = next(r for r in merged.rom if r.romtype == "stue")
    assert stue.areal == 30 and stue.brukerangitt is True

    bad = next(r for r in merged.rom if r.romtype == "bad")
    assert bad.antall == 2 and bad.brukerangitt is True

    walk_in = next(r for r in merged.rom if r.romtype == "walk_in")
    assert walk_in.brukerangitt is True
    assert walk_in.må_bekreftes is False


# ──────────────────────────────────────────────────────────────
# Romprogram — hjelpemetoder
# ──────────────────────────────────────────────────────────────

def test_romprogram_total_areal():
    rp = Romprogram(
        rom=[
            Rom(romtype="stue", areal=25, antall=1),
            Rom(romtype="soverom", areal=10, antall=3),
        ],
        kilde="test",
    )
    assert rp.total_areal() == 25 + 30


def test_rom_as_dict_serializable():
    r = Rom(romtype="bad", areal=6, antall=1, må_bekreftes=True)
    d = r.as_dict()
    assert d["romtype"] == "bad"
    assert d["areal"] == 6
    assert d["antall"] == 1
    assert d["må_bekreftes"] is True
    assert d["brukerangitt"] is False
