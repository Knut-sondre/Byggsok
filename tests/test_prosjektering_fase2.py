"""
Dummy-tester for Fase 2-infrastrukturen i prosjekteringsmodulen.

Dekker oppgavene 2a (context_loader), 2c (parser), 2d (cache) og 2f
(offline-modus / --with-requirements) fra
``prosjektering/DESIGN_PLAN.md``.

Alle tester er raske og har ingen runtime-avhengighet av Anthropic SDK.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from prosjektering.cache import (
    RequirementCache,
    make_cache_key,
)
from prosjektering.context_loader import (
    ContextLoader,
    _extract_tables,
    _ledd_sort_key,
    _strip_yaml_frontmatter,
)
from prosjektering.engine import ProjectProfile, TEK17Engine
from prosjektering.parser import (
    ParseError,
    Requirement,
    parse_llm_response,
)


# ---------------------------------------------------------------------
# 2a — ContextLoader
# ---------------------------------------------------------------------


class TestContextLoader:
    def test_loads_single_file_section(self) -> None:
        cl = ContextLoader()
        result = cl.load_sections(["12-5"])
        assert "12-5" in result
        ctx = result["12-5"]
        assert ctx.section_id == "12-5"
        assert ctx.title  # Lovdata title present
        assert len(ctx.lovtekst) > 0
        assert len(ctx.veiledning) > 0
        assert ctx.sources == ["tek17-12-5.md"]

    def test_loads_directory_section_with_subsections(self) -> None:
        cl = ContextLoader()
        result = cl.load_sections(["11-8"])
        ctx = result["11-8"]
        # 11-8 has a split directory with many leaf files
        assert len(ctx.sources) > 5
        # All sources must be under tek17-11-8/
        assert all(s.startswith("tek17-11-8/") for s in ctx.sources)
        # And the directory-mode lovtekst should still load
        assert len(ctx.lovtekst) > 0

    def test_normalises_section_id_with_paragraph_sign(self) -> None:
        cl = ContextLoader()
        result = cl.load_sections(["§12-5", "12-5"])
        # Both forms should collapse to the same key
        assert list(result.keys()) == ["12-5"]

    def test_prioritises_files_with_preaksepterte_ytelser(self) -> None:
        cl = ContextLoader()
        result = cl.load_sections(["11-8"])
        sources = result["11-8"].sources
        # intro.md does NOT mention preaksepterte ytelser and should be
        # bubbled to the bottom; bokstav/ledd files come first.
        intro_idx = next(
            (i for i, s in enumerate(sources) if s.endswith("intro.md")), -1
        )
        first_bokstav_idx = next(
            (
                i
                for i, s in enumerate(sources)
                if s.endswith("/a.md") or s.endswith("/b.md")
            ),
            -1,
        )
        assert intro_idx > first_bokstav_idx > -1

    def test_returns_empty_context_for_unknown_section(self) -> None:
        cl = ContextLoader()
        result = cl.load_sections(["99-99"])
        assert result["99-99"].is_empty()
        assert result["99-99"].sources == []

    def test_ledd_sort_key_orders_correctly(self) -> None:
        assert _ledd_sort_key("ledd1") < _ledd_sort_key("ledd1-a")
        assert _ledd_sort_key("ledd1-a") < _ledd_sort_key("ledd1-b")
        assert _ledd_sort_key("ledd1-b") < _ledd_sort_key("ledd2")

    def test_strip_yaml_frontmatter(self) -> None:
        text = "---\nid: foo\ndate: 2026-01-01\n---\n# body"
        assert _strip_yaml_frontmatter(text).strip() == "# body"
        # No frontmatter — unchanged
        assert _strip_yaml_frontmatter("# body") == "# body"

    def test_extract_tables_handles_pipe_tables(self) -> None:
        text = (
            "prose\n"
            "| col1 | col2 |\n"
            "|------|------|\n"
            "| a    | b    |\n"
            "\n"
            "more prose"
        )
        tables = _extract_tables(text)
        assert len(tables) == 1
        assert "col1" in tables[0]


# ---------------------------------------------------------------------
# 2c — Output parser
# ---------------------------------------------------------------------


class TestParser:
    def test_parses_requirements_array(self) -> None:
        payload = json.dumps(
            {
                "requirements": [
                    {
                        "section_id": "11-8",
                        "krav_type": "brannmotstand",
                        "verdi": "EI 60",
                        "kilde": "tek17-11-8/b.md",
                    }
                ]
            }
        )
        reqs = parse_llm_response(payload)
        assert len(reqs) == 1
        assert isinstance(reqs[0], Requirement)
        assert reqs[0].section_id == "11-8"
        assert reqs[0].verdi == "EI 60"
        assert reqs[0].ledd is None

    def test_parses_bare_list(self) -> None:
        payload = json.dumps(
            [
                {
                    "section_id": "14-2",
                    "krav_type": "energiramme",
                    "verdi": "115",
                    "enhet": "kWh/m²·år",
                }
            ]
        )
        reqs = parse_llm_response(payload)
        assert len(reqs) == 1
        assert reqs[0].enhet == "kWh/m²·år"

    def test_parses_section_keyed_dict(self) -> None:
        payload = json.dumps(
            {
                "11-8": [
                    {"krav_type": "brannmotstand", "verdi": "EI 30"},
                    {"krav_type": "brannmotstand", "verdi": "EI 60"},
                ],
                "12-5": {"krav_type": "sikkerhet", "verdi": "merking"},
            }
        )
        reqs = parse_llm_response(payload)
        assert len(reqs) == 3
        ids = {r.section_id for r in reqs}
        assert ids == {"11-8", "12-5"}

    def test_strips_markdown_code_fence(self) -> None:
        payload = (
            '```json\n'
            '{"requirements": [{"section_id": "11-8", '
            '"krav_type": "brannmotstand", "verdi": "EI 60"}]}\n'
            '```'
        )
        reqs = parse_llm_response(payload)
        assert len(reqs) == 1

    def test_rejects_missing_required_field(self) -> None:
        payload = json.dumps(
            {"requirements": [{"section_id": "11-8", "verdi": "EI 60"}]}
        )
        with pytest.raises(ParseError):
            parse_llm_response(payload)

    def test_rejects_unknown_field(self) -> None:
        payload = json.dumps(
            {
                "requirements": [
                    {
                        "section_id": "11-8",
                        "krav_type": "brannmotstand",
                        "verdi": "EI 60",
                        "garbage": 42,
                    }
                ]
            }
        )
        with pytest.raises(ParseError):
            parse_llm_response(payload)

    def test_rejects_invalid_section_id(self) -> None:
        payload = json.dumps(
            {
                "requirements": [
                    {
                        "section_id": "not-a-section",
                        "krav_type": "brannmotstand",
                        "verdi": "EI 60",
                    }
                ]
            }
        )
        with pytest.raises(ParseError):
            parse_llm_response(payload)

    def test_rejects_empty_string(self) -> None:
        with pytest.raises(ParseError):
            parse_llm_response("")

    def test_rejects_invalid_json(self) -> None:
        with pytest.raises(ParseError):
            parse_llm_response("{not json")

    def test_coerces_numeric_value_to_string(self) -> None:
        payload = json.dumps(
            {
                "requirements": [
                    {"section_id": "14-2", "krav_type": "u_verdi", "verdi": 0.18}
                ]
            }
        )
        reqs = parse_llm_response(payload)
        assert reqs[0].verdi == "0.18"


# ---------------------------------------------------------------------
# 2d — Runtime cache
# ---------------------------------------------------------------------


class TestRequirementCache:
    def test_set_and_get_roundtrip(self, tmp_path: Path) -> None:
        cache = RequirementCache(cache_dir=tmp_path)
        params = {"brannklasse": 2, "risikoklasse": 4, "etasjer": 4}
        reqs = [
            Requirement(
                section_id="11-8",
                krav_type="brannmotstand",
                verdi="EI 60",
                ledd="1",
                kilde="tek17-11-8/b.md",
            )
        ]

        key = cache.set(chapter=11, params=params, requirements=reqs)
        assert len(key) == 16
        assert cache.size() == 1

        retrieved = cache.get(chapter=11, params=params)
        assert retrieved is not None
        assert len(retrieved) == 1
        assert retrieved[0].section_id == "11-8"
        assert retrieved[0].verdi == "EI 60"

    def test_miss_returns_none(self, tmp_path: Path) -> None:
        cache = RequirementCache(cache_dir=tmp_path)
        assert cache.get(chapter=11, params={"brannklasse": 2}) is None

    def test_key_differs_on_relevant_param_change(self, tmp_path: Path) -> None:
        p1 = {"brannklasse": 1, "risikoklasse": 4}
        p2 = {"brannklasse": 2, "risikoklasse": 4}
        assert make_cache_key(11, p1) != make_cache_key(11, p2)

    def test_key_stable_on_irrelevant_param_change(self, tmp_path: Path) -> None:
        """Changing a non-relevant param must not change the cache key."""
        p1 = {"brannklasse": 2, "risikoklasse": 4, "bra": 180}
        p2 = {"brannklasse": 2, "risikoklasse": 4, "bra": 450}
        assert make_cache_key(11, p1) == make_cache_key(11, p2)

    def test_key_stable_on_param_ordering(self, tmp_path: Path) -> None:
        p1 = {"brannklasse": 2, "risikoklasse": 4}
        p2 = {"risikoklasse": 4, "brannklasse": 2}
        assert make_cache_key(11, p1) == make_cache_key(11, p2)

    def test_ttl_expiry(self, tmp_path: Path) -> None:
        import time

        cache = RequirementCache(cache_dir=tmp_path)
        params = {"brannklasse": 2}
        reqs = [
            Requirement(section_id="11-8", krav_type="x", verdi="y")
        ]
        cache.set(11, params, reqs, ttl_seconds=0.01)
        time.sleep(0.05)
        assert cache.get(11, params) is None

    def test_clear_removes_all_entries(self, tmp_path: Path) -> None:
        cache = RequirementCache(cache_dir=tmp_path)
        reqs = [Requirement(section_id="11-8", krav_type="x", verdi="y")]
        cache.set(11, {"brannklasse": 1}, reqs)
        cache.set(11, {"brannklasse": 2}, reqs)
        cache.set(14, {"brannklasse": 2}, reqs)
        assert cache.size() == 3
        assert cache.clear() == 3
        assert cache.size() == 0

    def test_invalidate_single_entry(self, tmp_path: Path) -> None:
        cache = RequirementCache(cache_dir=tmp_path)
        reqs = [Requirement(section_id="11-8", krav_type="x", verdi="y")]
        cache.set(11, {"brannklasse": 1}, reqs)
        assert cache.invalidate(11, {"brannklasse": 1}) is True
        assert cache.invalidate(11, {"brannklasse": 1}) is False


# ---------------------------------------------------------------------
# 2f — Offline-modus / --with-requirements
# ---------------------------------------------------------------------


class TestOfflineMode:
    def test_evaluate_offline_sets_requirements_note(self) -> None:
        engine = TEK17Engine()
        profile = ProjectProfile(
            tiltakstype="nybygg_bolig",
            brukskategori=1,
            bra=180,
            etasjer=2,
            boenheter=1,
        )
        result = engine.evaluate(profile)
        assert result.requirements_resolved is False
        assert result.requirements == []
        assert "--with-requirements" in result.requirements_note
        assert "IKKE LØST" in result.summary()

    def test_evaluate_with_requirements_requires_resolver(self) -> None:
        engine = TEK17Engine()
        profile = ProjectProfile(tiltakstype="nybygg_bolig", brukskategori=1)
        with pytest.raises(ValueError, match="resolver"):
            engine.evaluate(profile, with_requirements=True)

    def test_evaluate_with_dummy_resolver(self) -> None:
        engine = TEK17Engine()
        profile = ProjectProfile(
            tiltakstype="nybygg_bolig",
            brukskategori=1,
            bra=180,
            etasjer=2,
            boenheter=1,
        )

        def dummy_resolver(profile, sections):  # noqa: ARG001
            return [
                Requirement(
                    section_id="11-8",
                    krav_type="brannmotstand",
                    verdi="EI 60",
                    kilde="dummy",
                )
            ]

        result = engine.evaluate(
            profile, with_requirements=True, resolver=dummy_resolver
        )
        assert result.requirements_resolved is True
        assert len(result.requirements) == 1
        assert "IKKE LØST" not in result.summary()

    def test_engine_does_not_import_anthropic(self) -> None:
        """Running the offline path must not pull in the Anthropic SDK."""
        import subprocess

        script = (
            "import sys\n"
            "class _Block:\n"
            "    def find_spec(self, name, path, target=None):\n"
            "        if name == 'anthropic' or name.startswith('anthropic.'):\n"
            "            raise ImportError('blocked: ' + name)\n"
            "        return None\n"
            "sys.meta_path.insert(0, _Block())\n"
            "from prosjektering.engine import TEK17Engine, ProjectProfile\n"
            "e = TEK17Engine()\n"
            "r = e.evaluate(ProjectProfile(tiltakstype='nybygg_bolig', "
            "brukskategori=1, bra=180, etasjer=2, boenheter=1))\n"
            "assert not r.requirements_resolved\n"
            "print('OK')\n"
        )
        result = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            cwd=str(Path(__file__).resolve().parent.parent),
        )
        assert result.returncode == 0, result.stderr
        assert "OK" in result.stdout


# ---------------------------------------------------------------------
# Fase 1 regression — the 5 baseline scenarios from DESIGN_PLAN.md
# ---------------------------------------------------------------------


class TestFase1Scenarios:
    """Safety net: the 5 scenarios from Fase 1 must still pass."""

    @pytest.mark.parametrize(
        "name,kwargs,expected_profile,min_applicable",
        [
            (
                "Enebolig 180m² 2etg",
                dict(
                    tiltakstype="nybygg_bolig",
                    brukskategori=1,
                    bra=180,
                    etasjer=2,
                    boenheter=1,
                ),
                "standard",
                80,
            ),
            (
                "Boligblokk 4etg",
                dict(
                    tiltakstype="nybygg_bolig",
                    brukskategori=1,
                    bra=2000,
                    etasjer=4,
                    boenheter=20,
                ),
                "standard",
                100,
            ),
            (
                "Driftsbygning",
                dict(
                    tiltakstype="driftsbygg_over1000",
                    brukskategori=5,
                    bra=1200,
                    etasjer=1,
                ),
                "driftsbygning",
                70,
            ),
            (
                "Riving",
                dict(tiltakstype="riving_helt", bra=200),
                "riving",
                5,
            ),
            (
                "Kontorbygg 3etg",
                dict(
                    tiltakstype="nybygg_over70",
                    brukskategori=3,
                    bra=1500,
                    etasjer=3,
                    offentlig_tilgjengelig=True,
                ),
                "standard",
                100,
            ),
        ],
    )
    def test_scenario(self, name, kwargs, expected_profile, min_applicable):
        engine = TEK17Engine()
        result = engine.evaluate(ProjectProfile(**kwargs))
        assert result.profile_name == expected_profile, name
        applicable = len(result.applicable_sections())
        assert applicable >= min_applicable, (
            f"{name}: {applicable} < {min_applicable}"
        )
