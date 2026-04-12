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


class TestKravTypeNormalization:
    """Tests for krav_type normalization via the taxonomy."""

    def test_known_aliases_kap14(self):
        from prosjektering.parser import normalize_krav_type

        # The 6 known aliases from e2e-verifisering.md
        assert normalize_krav_type("u_verdi_vindu_dor", "14-3") == "u_verdi_vindu_og_dor"
        assert normalize_krav_type("minimum_u_verdi_vindu_dor", "14-3") == "u_verdi_vindu_og_dor"
        assert normalize_krav_type("lekkasjetall", "14-3") == "lekkasjetall_50pa"
        assert normalize_krav_type("minimum_lekkasjetall", "14-3") == "lekkasjetall_50pa"
        assert normalize_krav_type("forbud_fossilt_brensel", "14-4") == "fossilt_forbud"
        assert normalize_krav_type("minimum_u_verdi_yttervegg", "14-3") == "u_verdi_yttervegg"

    def test_canonical_names_unchanged(self):
        from prosjektering.parser import normalize_krav_type

        # Canonical names should pass through unchanged
        assert normalize_krav_type("energiramme", "14-2") == "energiramme"
        assert normalize_krav_type("u_verdi_yttervegg", "14-3") == "u_verdi_yttervegg"
        assert normalize_krav_type("lekkasjetall_50pa", "14-3") == "lekkasjetall_50pa"
        assert normalize_krav_type("fossilt_forbud", "14-4") == "fossilt_forbud"

    def test_unknown_krav_type_unchanged(self):
        from prosjektering.parser import normalize_krav_type

        # Unknown names should pass through unchanged
        assert normalize_krav_type("totally_unknown", "14-3") == "totally_unknown"

    def test_normalization_integrated_in_parse(self):
        """Verify that parse_llm_response normalizes krav_type automatically."""
        from prosjektering.parser import parse_llm_response
        import json

        payload = {
            "requirements": [
                {
                    "section_id": "14-3",
                    "krav_type": "minimum_u_verdi_yttervegg",
                    "verdi": "0.22",
                },
                {
                    "section_id": "14-3",
                    "krav_type": "lekkasjetall",
                    "verdi": "1.5",
                },
            ]
        }
        reqs = parse_llm_response(json.dumps(payload))
        assert reqs[0].krav_type == "u_verdi_yttervegg"
        assert reqs[1].krav_type == "lekkasjetall_50pa"


class TestChunking:
    """Tests for chunk_chapter_sections."""

    def test_chunk_chapter_sections_splits_large_chapter(self, engine, expected):
        """Kap 12 (18 sections) should be split into 2-3 groups under 220k chars each."""
        from prosjektering.context_loader import ContextLoader
        from prosjektering.prompts import chunk_chapter_sections

        profile = _build_profile(expected["scenarios"]["scenario_2_boligblokk"]["profile"])
        result = engine.evaluate(profile)

        kap12_ids = [s.section_id for s in result.applicable_sections() if s.chapter == 12]
        assert len(kap12_ids) >= 15, f"Expected >=15 kap 12 sections, got {len(kap12_ids)}"

        cl = ContextLoader()
        context = cl.load_sections(kap12_ids)

        chunks = chunk_chapter_sections(context, 12, max_chars=220_000)
        # Verify 1-3 chunks (not more than 3)
        assert 1 <= len(chunks) <= 3, f"Expected 1-3 chunks, got {len(chunks)}"

        # Verify all sections are present across chunks
        all_section_ids = set()
        for chunk in chunks:
            all_section_ids.update(chunk.keys())
        kap12_context_ids = {sid for sid in context if sid.startswith("12-")}
        assert all_section_ids == kap12_context_ids, (
            f"Missing sections: {kap12_context_ids - all_section_ids}"
        )

        # Verify each chunk is under max_chars
        for i, chunk in enumerate(chunks):
            total_chars = sum(
                len(ctx.lovtekst) + len(ctx.veiledning)
                for ctx in chunk.values()
            )
            assert total_chars <= 220_000, (
                f"Chunk {i} has {total_chars} chars, exceeds 220k"
            )

    def test_small_chapter_not_split(self, engine, expected):
        """Kap 14 (5 sections) should remain in a single chunk."""
        from prosjektering.context_loader import ContextLoader
        from prosjektering.prompts import chunk_chapter_sections

        cl = ContextLoader()
        sections_14 = [f"14-{i}" for i in range(1, 6)]
        context = cl.load_sections(sections_14)

        chunks = chunk_chapter_sections(context, 14, max_chars=220_000)
        assert len(chunks) == 1, f"Kap 14 should be 1 chunk, got {len(chunks)}"

    def test_chunk_with_very_small_limit(self, engine, expected):
        """With a very small char limit, each section becomes its own chunk."""
        from prosjektering.context_loader import ContextLoader
        from prosjektering.prompts import chunk_chapter_sections

        cl = ContextLoader()
        sections_14 = [f"14-{i}" for i in range(1, 6)]
        context = cl.load_sections(sections_14)

        # 1000 chars is tiny — each section should be its own chunk
        chunks = chunk_chapter_sections(context, 14, max_chars=1_000)
        assert len(chunks) >= 3, f"Expected >=3 chunks with 1k limit, got {len(chunks)}"


class TestKravTypePromptIntegration:
    """Test that krav_type taxonomy is included in prompts."""

    def test_kap14_prompt_includes_krav_types(self, engine, expected):
        from prosjektering.context_loader import ContextLoader
        from prosjektering.prompts import build_chapter_prompt

        profile = _build_profile(expected["scenarios"]["scenario_1_enebolig"]["profile"])
        engine.evaluate(profile)

        cl = ContextLoader()
        sections_14 = [f"14-{i}" for i in range(1, 6)]
        context = cl.load_sections(sections_14)

        messages = build_chapter_prompt(profile, 14, context)
        system_content = messages[0]["content"]

        # Verify canonical krav_type names are in the system prompt
        assert "energiramme" in system_content
        assert "u_verdi_yttervegg" in system_content
        assert "lekkasjetall_50pa" in system_content
        assert "fossilt_forbud" in system_content
        assert "kanoniske krav_type-navn" in system_content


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
