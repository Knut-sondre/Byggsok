"""
Tests for ``prosjektering.prompts``.

Covers oppgave 2b.1 from ``prosjektering/DESIGN_PLAN.md``:

- ``build_chapter_prompt`` — messages-list format, prosjektparam-
  rendering, section inclusion, truncation under a low token budget.
- ``call_lag3`` — cache hit short-circuits the API, cache miss routes
  through an injected mock client, ``skip_cache`` bypasses entirely.
- Offline safety — the module must not import ``anthropic`` on the
  build-only path, so that offline ``engine.evaluate()`` keeps its
  zero-dependency guarantee.
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from prosjektering.cache import RequirementCache
from prosjektering.context_loader import ContextLoader, SectionContext
from prosjektering.engine import ProjectProfile, TEK17Engine
from prosjektering.parser import ParseError, Requirement
from prosjektering.prompts import (
    DEFAULT_MODEL,
    MIN_VEILEDNING_CHARS_PER_SECTION,
    build_chapter_prompt,
    call_lag3,
    prompt_stats,
)


# ---------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------


@pytest.fixture
def smaahus_profile() -> ProjectProfile:
    """Enebolig 180 m², 2 etasjer — matches kap14 QA scenario 1."""
    engine = TEK17Engine()
    profile = ProjectProfile(
        tiltakstype="nybygg_bolig",
        brukskategori=1,
        bra=180,
        etasjer=2,
        boenheter=1,
        energikategori="smaahus",
    )
    # Ensure derived parameters (brannklasse etc.) are filled in
    engine.evaluate(profile)
    return profile


@pytest.fixture
def kap14_context() -> dict[str, SectionContext]:
    cl = ContextLoader()
    return cl.load_sections(["14-1", "14-2", "14-3", "14-4", "14-5"])


# ---------------------------------------------------------------------
# Mock Anthropic client
# ---------------------------------------------------------------------


@dataclass
class _FakeTextBlock:
    text: str
    type: str = "text"


@dataclass
class _FakeResponse:
    content: list[_FakeTextBlock]


class FakeAnthropicClient:
    """Minimal stand-in for ``anthropic.Anthropic``.

    Records every call to ``messages.create`` and returns a canned
    response. Used so that tests never need a real API key.
    """

    def __init__(self, response_text: str) -> None:
        self._response_text = response_text
        self.calls: list[dict[str, Any]] = []
        self.messages = self  # so `client.messages.create(...)` works

    def create(self, **kwargs: Any) -> _FakeResponse:
        self.calls.append(kwargs)
        return _FakeResponse(content=[_FakeTextBlock(text=self._response_text)])


def _make_fake_response_json() -> str:
    return json.dumps(
        {
            "requirements": [
                {
                    "section_id": "14-2",
                    "ledd": "1",
                    "krav_type": "energiramme",
                    "verdi": "108.89",
                    "enhet": "kWh/(m²·år)",
                    "kilde": "TEK17 §14-2(1) tabell a, smaahus",
                    "note": "Formel 100 + 1600/180",
                },
                {
                    "section_id": "14-3",
                    "ledd": "1",
                    "krav_type": "u_verdi_yttervegg",
                    "verdi": "0.22",
                    "enhet": "W/(m²K)",
                    "kilde": "TEK17 §14-3(1) bokstav a",
                },
            ]
        }
    )


# ---------------------------------------------------------------------
# 2b.1 — build_chapter_prompt
# ---------------------------------------------------------------------


class TestBuildChapterPromptStructure:
    def test_returns_system_and_user_messages(
        self, smaahus_profile: ProjectProfile, kap14_context
    ) -> None:
        messages = build_chapter_prompt(smaahus_profile, 14, kap14_context)

        assert isinstance(messages, list)
        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert messages[1]["role"] == "user"
        assert "content" in messages[0]
        assert "content" in messages[1]

    def test_system_prompt_declares_json_contract(
        self, smaahus_profile: ProjectProfile, kap14_context
    ) -> None:
        messages = build_chapter_prompt(smaahus_profile, 14, kap14_context)
        system = messages[0]["content"]

        # TEK17-ekspert-rolle
        assert "TEK17" in system
        # Strict JSON requirement
        assert "JSON" in system or "json" in system
        # Requirement-schema fields
        assert "section_id" in system
        assert "krav_type" in system
        assert "verdi" in system
        assert "kilde" in system

    def test_user_prompt_includes_project_params(
        self, smaahus_profile: ProjectProfile, kap14_context
    ) -> None:
        messages = build_chapter_prompt(smaahus_profile, 14, kap14_context)
        user = messages[1]["content"]

        assert "tiltakstype: nybygg_bolig" in user
        assert "bra: 180" in user
        assert "brukskategori: 1" in user
        assert "energikategori: smaahus" in user
        # Derived params
        assert "brannklasse: 1" in user
        assert "risikoklasse: 4" in user
        assert "prosjekt_kontekst: nybygg" in user

    def test_user_prompt_lists_sections_and_embeds_lovtekst(
        self, smaahus_profile: ProjectProfile, kap14_context
    ) -> None:
        messages = build_chapter_prompt(smaahus_profile, 14, kap14_context)
        user = messages[1]["content"]

        # Section list
        for sec_id in ("14-1", "14-2", "14-3", "14-4", "14-5"):
            assert f"§{sec_id}" in user or f"§ {sec_id}" in user

        # Lovtekst for the biggest §§ must survive
        assert "bruksareal" in user.lower()
        # Veiledning block header
        assert "Veiledning" in user
        # Forskriftstekst block header
        assert "Forskriftstekst" in user

    def test_user_prompt_ends_with_json_task(
        self, smaahus_profile: ProjectProfile, kap14_context
    ) -> None:
        messages = build_chapter_prompt(smaahus_profile, 14, kap14_context)
        user = messages[1]["content"]
        assert "requirements" in user
        assert "Oppgave" in user

    def test_only_chapter_sections_included(
        self, smaahus_profile: ProjectProfile
    ) -> None:
        """Sections from other chapters in the context dict are ignored."""
        cl = ContextLoader()
        ctx = cl.load_sections(["14-1", "14-2", "12-5", "11-8"])
        messages = build_chapter_prompt(smaahus_profile, 14, ctx)
        user = messages[1]["content"]

        # 14-1 and 14-2 should be in there
        assert "§ 14-1" in user
        assert "§ 14-2" in user
        # 12-5 and 11-8 must NOT have their own section blocks in kap14
        assert "§ 12-5 —" not in user
        assert "§ 11-8 —" not in user

    def test_empty_sections_skipped(
        self, smaahus_profile: ProjectProfile
    ) -> None:
        empty = SectionContext(section_id="14-99")
        ctx = {"14-99": empty}
        messages = build_chapter_prompt(smaahus_profile, 14, ctx)
        user = messages[1]["content"]
        assert "14-99" not in user  # neither in section list nor body
        assert "ingen seksjoner å evaluere" in user

    def test_truncation_under_low_budget(
        self, smaahus_profile: ProjectProfile, kap14_context
    ) -> None:
        # Force a tight budget
        messages = build_chapter_prompt(
            smaahus_profile, 14, kap14_context, max_context_chars=20_000
        )
        user = messages[1]["content"]
        assert "veiledning kuttet" in user
        # User content should not wildly exceed budget
        assert len(user) < 60_000

    def test_min_floor_respected_under_very_low_budget(
        self, smaahus_profile: ProjectProfile, kap14_context
    ) -> None:
        """Even at an impossibly tight budget every section gets the floor."""
        messages = build_chapter_prompt(
            smaahus_profile, 14, kap14_context, max_context_chars=1
        )
        user = messages[1]["content"]
        # Each section still shows up and has ~floor chars of veiledning
        for sid in kap14_context:
            assert f"§ {sid}" in user
        # Crude floor check: must be at least n_sections * floor
        min_total = MIN_VEILEDNING_CHARS_PER_SECTION * len(kap14_context)
        assert len(user) >= min_total

    def test_prompt_stats_estimates_tokens(
        self, smaahus_profile: ProjectProfile, kap14_context
    ) -> None:
        messages = build_chapter_prompt(smaahus_profile, 14, kap14_context)
        stats = prompt_stats(messages, num_sections=len(kap14_context))
        assert stats.system_chars > 0
        assert stats.user_chars > 0
        assert stats.total_chars == stats.system_chars + stats.user_chars
        assert stats.estimated_tokens == stats.total_chars // 4
        assert stats.num_sections == 5

    def test_budget_kept_under_80k_tokens_for_kap11(self) -> None:
        """Kap 11 is the largest chapter — verify it still fits the budget."""
        engine = TEK17Engine()
        profile = ProjectProfile(
            tiltakstype="nybygg_over70",
            brukskategori=3,
            bra=800,
            etasjer=3,
            offentlig_tilgjengelig=True,
        )
        engine.evaluate(profile)

        cl = ContextLoader()
        ctx = cl.load_sections([f"11-{i}" for i in range(1, 18)])
        messages = build_chapter_prompt(profile, 11, ctx)
        stats = prompt_stats(messages, num_sections=len(ctx))
        # 80k * 4 char/token = 320k chars — we target well under this
        assert stats.total_chars < 320_000
        # And the crude token estimate should be below the budget
        assert stats.estimated_tokens < 80_000


# ---------------------------------------------------------------------
# call_lag3 — cache hit / miss paths
# ---------------------------------------------------------------------


class TestCallLag3:
    def test_cache_hit_returns_without_api_call(
        self,
        smaahus_profile: ProjectProfile,
        kap14_context,
        tmp_path: Path,
    ) -> None:
        cache = RequirementCache(cache_dir=tmp_path)
        seeded = [
            Requirement(
                section_id="14-2",
                krav_type="energiramme",
                verdi="108.89",
                ledd="1",
                enhet="kWh/(m²·år)",
                kilde="cache-seed",
            )
        ]
        cache.set(
            chapter=14,
            params=smaahus_profile.as_dict(),
            requirements=seeded,
            relevant_params=None,
        )

        # Reach into the module to use the right relevant_params — the
        # public call path does this itself, so we do it manually here
        # via a second `set()` call with the same list as call_lag3.
        from prosjektering.prompts import _CACHE_RELEVANT_PARAMS
        cache.clear()
        cache.set(
            chapter=14,
            params=smaahus_profile.as_dict(),
            requirements=seeded,
            relevant_params=_CACHE_RELEVANT_PARAMS,
        )

        client = FakeAnthropicClient(_make_fake_response_json())
        result = call_lag3(
            smaahus_profile,
            chapter=14,
            context=kap14_context,
            cache=cache,
            client=client,
        )
        assert len(result) == 1
        assert result[0].verdi == "108.89"
        # Cache hit → no call should have been made
        assert client.calls == []

    def test_cache_miss_invokes_client_and_persists_result(
        self,
        smaahus_profile: ProjectProfile,
        kap14_context,
        tmp_path: Path,
    ) -> None:
        cache = RequirementCache(cache_dir=tmp_path)
        client = FakeAnthropicClient(_make_fake_response_json())

        result = call_lag3(
            smaahus_profile,
            chapter=14,
            context=kap14_context,
            cache=cache,
            client=client,
        )

        assert len(client.calls) == 1
        call = client.calls[0]
        assert call["model"] == DEFAULT_MODEL
        assert "system" in call
        assert "messages" in call
        assert "max_tokens" in call
        assert all(m["role"] != "system" for m in call["messages"])

        # Parsed correctly
        assert len(result) == 2
        assert {r.section_id for r in result} == {"14-2", "14-3"}

        # Persisted — a second call should now be a cache hit
        client2 = FakeAnthropicClient(_make_fake_response_json())
        result2 = call_lag3(
            smaahus_profile,
            chapter=14,
            context=kap14_context,
            cache=cache,
            client=client2,
        )
        assert result2 == result
        assert client2.calls == []  # hit

    def test_skip_cache_always_calls_client(
        self,
        smaahus_profile: ProjectProfile,
        kap14_context,
        tmp_path: Path,
    ) -> None:
        cache = RequirementCache(cache_dir=tmp_path)
        client = FakeAnthropicClient(_make_fake_response_json())

        for _ in range(3):
            call_lag3(
                smaahus_profile,
                chapter=14,
                context=kap14_context,
                cache=cache,
                client=client,
                skip_cache=True,
            )
        assert len(client.calls) == 3
        # Nothing written to cache either
        assert cache.size() == 0

    def test_parse_error_propagates(
        self,
        smaahus_profile: ProjectProfile,
        kap14_context,
        tmp_path: Path,
    ) -> None:
        cache = RequirementCache(cache_dir=tmp_path)
        client = FakeAnthropicClient("not valid json at all")
        with pytest.raises(ParseError):
            call_lag3(
                smaahus_profile,
                chapter=14,
                context=kap14_context,
                cache=cache,
                client=client,
            )
        # Nothing should be cached on parse failure
        assert cache.size() == 0


# ---------------------------------------------------------------------
# Offline safety — no anthropic import on the build-only path
# ---------------------------------------------------------------------


class TestOfflineImportSafety:
    def test_offline_mode_no_api_import(self) -> None:
        """Building a prompt must not drag in the anthropic SDK.

        This guarantees that ``engine.evaluate()`` without
        ``--with-requirements`` remains offline-safe even if a user
        imports ``prosjektering.prompts`` at module load time.
        """
        script = (
            "import sys\n"
            "class _Block:\n"
            "    def find_spec(self, name, path, target=None):\n"
            "        if name == 'anthropic' or name.startswith('anthropic.'):\n"
            "            raise ImportError('blocked: ' + name)\n"
            "        return None\n"
            "sys.meta_path.insert(0, _Block())\n"
            "from prosjektering.prompts import build_chapter_prompt\n"
            "from prosjektering.context_loader import ContextLoader\n"
            "from prosjektering.engine import TEK17Engine, ProjectProfile\n"
            "engine = TEK17Engine()\n"
            "profile = ProjectProfile(\n"
            "    tiltakstype='nybygg_bolig', brukskategori=1,\n"
            "    bra=180, etasjer=2, boenheter=1,\n"
            "    energikategori='smaahus',\n"
            ")\n"
            "engine.evaluate(profile)\n"
            "cl = ContextLoader()\n"
            "ctx = cl.load_sections(['14-1','14-2','14-3','14-4','14-5'])\n"
            "messages = build_chapter_prompt(profile, 14, ctx)\n"
            "assert messages[0]['role'] == 'system'\n"
            "assert messages[1]['role'] == 'user'\n"
            "assert 'anthropic' not in sys.modules\n"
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
