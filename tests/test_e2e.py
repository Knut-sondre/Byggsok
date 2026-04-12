"""
End-to-end test suite for TEK17 prosjektering pipeline.

Tests 10 scenarios through Lag 1 + Lag 2 (engine.evaluate):
  - 5 nybygg (enebolig, boligblokk, kontorbygg, driftsbygning, mikrohus)
  - 3 endring (tilbygg, bruksendring, innvendig våtrom)
  - 2 spesial (riving, VA-trasé)

Lag 3 testing is performed manually via Claude Code agents (see
tasks/qa-results/e2e-verifisering.md for results).

Expected values are loaded from tests/fixtures/e2e-expected.yaml.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from prosjektering.engine import EvaluationResult, ProjectProfile, TEK17Engine

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

_FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
_EXPECTED_PATH = _FIXTURES_DIR / "e2e-expected.yaml"


@pytest.fixture(scope="module")
def engine() -> TEK17Engine:
    return TEK17Engine()


@pytest.fixture(scope="module")
def expected() -> dict:
    with open(_EXPECTED_PATH) as f:
        return yaml.safe_load(f)


def _build_profile(spec: dict) -> ProjectProfile:
    """Build a ProjectProfile from the YAML spec, filtering to valid fields."""
    valid_fields = set(ProjectProfile.__dataclass_fields__.keys())
    kwargs = {k: v for k, v in spec.items() if k in valid_fields}
    return ProjectProfile(**kwargs)


def _evaluate(engine: TEK17Engine, spec: dict) -> EvaluationResult:
    profile = _build_profile(spec)
    return engine.evaluate(profile)


def _applicable_chapters(result: EvaluationResult) -> list[int]:
    return sorted(set(s.chapter for s in result.applicable_sections()))


def _applicable_section_ids(result: EvaluationResult) -> set[str]:
    return {s.section_id for s in result.applicable_sections()}


# ---------------------------------------------------------------------------
# Shared assertion helpers
# ---------------------------------------------------------------------------


def _assert_scenario(
    engine: TEK17Engine,
    scenario: dict,
    scenario_name: str,
) -> EvaluationResult:
    """Run standard Lag 1+2 assertions for a scenario.

    Returns the EvaluationResult for optional further assertions.
    """
    profile_spec = scenario["profile"]
    exp = scenario["expected"]

    result = _evaluate(engine, profile_spec)

    # Profile name
    assert result.profile_name == exp["profile_name"], (
        f"[{scenario_name}] profile_name: {result.profile_name} != {exp['profile_name']}"
    )

    # Prosjekt_kontekst
    if "prosjekt_kontekst" in exp:
        assert result.parameters.get("prosjekt_kontekst") == exp["prosjekt_kontekst"], (
            f"[{scenario_name}] prosjekt_kontekst mismatch"
        )

    # Derived parameters
    for param in ("brannklasse", "risikoklasse", "har_boenhet", "krav_om_heis", "er_boligblokk"):
        if param in exp:
            actual = result.parameters.get(param)
            expected_val = exp[param]
            assert actual == expected_val, (
                f"[{scenario_name}] {param}: {actual} != {expected_val}"
            )

    # Applicable chapters — exact or subset assertions
    actual_chapters = _applicable_chapters(result)

    if "applicable_chapters" in exp:
        assert actual_chapters == exp["applicable_chapters"], (
            f"[{scenario_name}] chapters: {actual_chapters} != {exp['applicable_chapters']}"
        )

    if "applicable_chapters_must_include" in exp:
        required = set(exp["applicable_chapters_must_include"])
        missing = required - set(actual_chapters)
        assert not missing, (
            f"[{scenario_name}] missing expected chapters: {sorted(missing)}"
        )

    if "applicable_chapters_must_exclude" in exp:
        excluded = set(exp["applicable_chapters_must_exclude"])
        present = excluded & set(actual_chapters)
        assert not present, (
            f"[{scenario_name}] unexpected chapters present: {sorted(present)}"
        )

    # Must-apply sections
    applied_ids = _applicable_section_ids(result)

    for sec_id in exp.get("must_apply", []):
        assert sec_id in applied_ids, (
            f"[{scenario_name}] §{sec_id} should apply but doesn't"
        )

    for sec_id in exp.get("must_not_apply", []):
        assert sec_id not in applied_ids, (
            f"[{scenario_name}] §{sec_id} should NOT apply but does"
        )

    if "must_not_apply_chapters" in exp:
        for chap in exp["must_not_apply_chapters"]:
            chap_sections = {
                s.section_id for s in result.applicable_sections()
                if s.chapter == chap
            }
            assert not chap_sections, (
                f"[{scenario_name}] chapter {chap} should have no applicable "
                f"sections but found: {chap_sections}"
            )

    # Section count bounds
    n_applicable = len(result.applicable_sections())
    if "min_applicable_sections" in exp:
        assert n_applicable >= exp["min_applicable_sections"], (
            f"[{scenario_name}] too few sections: {n_applicable}"
        )
    if "max_applicable_sections" in exp:
        assert n_applicable <= exp["max_applicable_sections"], (
            f"[{scenario_name}] too many sections: {n_applicable}"
        )

    return result


# ---------------------------------------------------------------------------
# NYBYGG tests
# ---------------------------------------------------------------------------


class TestNybygg:
    """5 nybygg scenarios."""

    def test_scenario_1_enebolig(self, engine, expected):
        scenario = expected["scenarios"]["scenario_1_enebolig"]
        result = _assert_scenario(engine, scenario, "enebolig_180m2")
        # Additional: check that all kap 14 sections apply
        kap14 = {s.section_id for s in result.applicable_sections() if s.chapter == 14}
        assert "14-1" in kap14
        assert "14-2" in kap14
        assert "14-3" in kap14
        assert "14-4" in kap14
        assert "14-5" in kap14

    def test_scenario_2_boligblokk(self, engine, expected):
        scenario = expected["scenarios"]["scenario_2_boligblokk"]
        result = _assert_scenario(engine, scenario, "boligblokk_2000m2")
        # Boligblokk: krav_om_heis = True, all kap 12 sections apply
        kap12 = {s.section_id for s in result.applicable_sections() if s.chapter == 12}
        assert len(kap12) >= 15, f"Expected >=15 kap 12 sections, got {len(kap12)}"
        assert "12-2" in kap12  # tilgjengelig boenhet
        assert "12-3" in kap12  # heis

    def test_scenario_3_kontorbygg(self, engine, expected):
        scenario = expected["scenarios"]["scenario_3_kontorbygg"]
        result = _assert_scenario(engine, scenario, "kontorbygg_800m2")
        # Kontorbygg: energiramme gjelder, no boenhet-specific sections
        kap14 = {s.section_id for s in result.applicable_sections() if s.chapter == 14}
        assert "14-2" in kap14  # energiramme = 115 kWh
        assert "14-4" in kap14  # energiforsyning (under 1000 m²)

    def test_scenario_4_driftsbygning(self, engine, expected):
        scenario = expected["scenarios"]["scenario_4_driftsbygning"]
        _assert_scenario(engine, scenario, "driftsbygg_500m2")

    def test_scenario_5_mikrohus(self, engine, expected):
        scenario = expected["scenarios"]["scenario_5_mikrohus"]
        result = _assert_scenario(engine, scenario, "mikrohus_45m2")
        # Mikrohus uses smaabygg_fritidsbolig profile
        assert result.profile_name == "smaabygg_fritidsbolig"


# ---------------------------------------------------------------------------
# ENDRING tests
# ---------------------------------------------------------------------------


class TestEndring:
    """3 endring scenarios."""

    def test_scenario_6_tilbygg(self, engine, expected):
        scenario = expected["scenarios"]["scenario_6_tilbygg"]
        result = _assert_scenario(engine, scenario, "tilbygg_40m2")
        assert result.parameters["prosjekt_kontekst"] == "endring_eksisterende"

    def test_scenario_7_bruksendring(self, engine, expected):
        scenario = expected["scenarios"]["scenario_7_bruksendring"]
        result = _assert_scenario(engine, scenario, "bruksendring_bolig_kontor")
        assert result.parameters["prosjekt_kontekst"] == "bruksendring"
        assert result.parameters["har_boenhet"] is False  # kontor, not bolig

    def test_scenario_8_vatrom(self, engine, expected):
        scenario = expected["scenarios"]["scenario_8_vatrom"]
        result = _assert_scenario(engine, scenario, "innvendig_vatrom")
        assert result.profile_name == "innvendig"
        assert result.parameters["prosjekt_kontekst"] == "endring_eksisterende"


# ---------------------------------------------------------------------------
# SPESIAL tests
# ---------------------------------------------------------------------------


class TestSpesial:
    """2 special scenarios."""

    def test_scenario_9_riving(self, engine, expected):
        scenario = expected["scenarios"]["scenario_9_riving"]
        result = _assert_scenario(engine, scenario, "riving_200m2")
        # Riving: only chapters 1, 9, 10
        chapters = _applicable_chapters(result)
        assert chapters == [1, 9, 10], f"Riving should only have chapters 1,9,10 but got {chapters}"

    def test_scenario_10_va_trase(self, engine, expected):
        scenario = expected["scenarios"]["scenario_10_va_trase"]
        result = _assert_scenario(engine, scenario, "va_trase")
        assert result.profile_name == "konstruksjon_anlegg"


# ---------------------------------------------------------------------------
# Cross-scenario tests
# ---------------------------------------------------------------------------


class TestCrossScenario:
    """Tests that verify properties across multiple scenarios."""

    def test_all_scenarios_run_without_exception(self, engine, expected):
        """Every scenario must produce an EvaluationResult without errors."""
        for name, scenario in expected["scenarios"].items():
            result = _evaluate(engine, scenario["profile"])
            assert isinstance(result, EvaluationResult), f"{name} failed"
            assert len(result.sections) > 0, f"{name} has no sections"

    def test_nybygg_has_more_sections_than_riving(self, engine, expected):
        """Nybygg (full) should have far more applicable sections than riving."""
        nybygg = _evaluate(engine, expected["scenarios"]["scenario_1_enebolig"]["profile"])
        riving = _evaluate(engine, expected["scenarios"]["scenario_9_riving"]["profile"])
        assert len(nybygg.applicable_sections()) > len(riving.applicable_sections()) * 3

    def test_boligblokk_has_heis_enebolig_does_not(self, engine, expected):
        """Boligblokk (4 etg) has heiskrav; enebolig (2 etg) does not."""
        blokk = _evaluate(engine, expected["scenarios"]["scenario_2_boligblokk"]["profile"])
        ene = _evaluate(engine, expected["scenarios"]["scenario_1_enebolig"]["profile"])
        assert blokk.parameters["krav_om_heis"] is True
        assert ene.parameters["krav_om_heis"] is False

    def test_prosjekt_kontekst_derivation(self, engine, expected):
        """Verify prosjekt_kontekst is correctly derived for each scenario."""
        expected_kontekst = {
            "scenario_1_enebolig": "nybygg",
            "scenario_2_boligblokk": "nybygg",
            "scenario_3_kontorbygg": "nybygg",
            "scenario_4_driftsbygning": "nybygg",
            "scenario_5_mikrohus": "nybygg",
            "scenario_6_tilbygg": "endring_eksisterende",
            "scenario_7_bruksendring": "bruksendring",
            "scenario_8_vatrom": "endring_eksisterende",
            "scenario_9_riving": "endring_eksisterende",
            "scenario_10_va_trase": "nybygg",
        }
        for name, kontekst in expected_kontekst.items():
            result = _evaluate(engine, expected["scenarios"][name]["profile"])
            assert result.parameters["prosjekt_kontekst"] == kontekst, (
                f"{name}: expected {kontekst}, got {result.parameters['prosjekt_kontekst']}"
            )


# ---------------------------------------------------------------------------
# Lag 3 prompt building test (no API call)
# ---------------------------------------------------------------------------


class TestLag3PromptBuilding:
    """Test that Lag 3 prompts can be built for key scenarios.

    Does NOT call the Anthropic API — only validates that
    build_chapter_prompt produces structurally correct prompts.
    """

    def test_build_kap14_prompt_enebolig(self, engine, expected):
        from prosjektering.context_loader import ContextLoader
        from prosjektering.prompts import build_chapter_prompt, prompt_stats

        profile = _build_profile(expected["scenarios"]["scenario_1_enebolig"]["profile"])
        engine.evaluate(profile)  # derives parameters

        cl = ContextLoader()
        sections_14 = [f"14-{i}" for i in range(1, 6)]
        context = cl.load_sections(sections_14)

        messages = build_chapter_prompt(profile, 14, context)
        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert messages[1]["role"] == "user"

        stats = prompt_stats(messages, len(sections_14))
        assert stats.total_chars > 1000
        assert stats.estimated_tokens < 80_000  # within budget

    def test_build_kap12_prompt_boligblokk(self, engine, expected):
        from prosjektering.context_loader import ContextLoader
        from prosjektering.prompts import build_chapter_prompt, prompt_stats

        profile = _build_profile(expected["scenarios"]["scenario_2_boligblokk"]["profile"])
        engine.evaluate(profile)

        cl = ContextLoader()
        result = engine.evaluate(profile)
        kap12_ids = [s.section_id for s in result.applicable_sections() if s.chapter == 12]
        context = cl.load_sections(kap12_ids)

        messages = build_chapter_prompt(profile, 12, context)
        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert messages[1]["role"] == "user"
        assert "Prosjektinfo" in messages[1]["content"]

        stats = prompt_stats(messages, len(kap12_ids))
        assert stats.estimated_tokens < 80_000

    def test_build_kap14_prompt_kontorbygg(self, engine, expected):
        from prosjektering.context_loader import ContextLoader
        from prosjektering.prompts import build_chapter_prompt, prompt_stats

        profile = _build_profile(expected["scenarios"]["scenario_3_kontorbygg"]["profile"])
        engine.evaluate(profile)

        cl = ContextLoader()
        sections_14 = [f"14-{i}" for i in range(1, 6)]
        context = cl.load_sections(sections_14)

        messages = build_chapter_prompt(profile, 14, context)
        assert len(messages) == 2

        # Verify that kontorbygg-specific params appear in prompt
        user_content = messages[1]["content"]
        assert "brukskategori: 3" in user_content
        assert "bra: 800" in user_content

        stats = prompt_stats(messages, len(sections_14))
        assert stats.estimated_tokens < 80_000
