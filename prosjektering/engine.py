"""
TEK17 Applicability Engine.

Evaluates which TEK17 sections apply to a given project based on
its tiltakstype, parameters, and section gates.

Architecture (Lag 1 + Lag 2):
    1. Lag 1: tiltakstype → profile → applicable chapters (tek17_profiles.yaml)
    2. Lag 2: section gates → which sections within chapters apply (tek17_applicability.yaml)
    3. Lag 3: AI requirement resolution (future — not in this module)

Derived parameters:
    - risikoklasse, brannklasse, konsekvensklasse (from profiles.yaml)
    - har_boenhet, krav_om_heis, er_boligblokk (from project params)
"""

from __future__ import annotations

import operator
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

_ROOT = Path(__file__).resolve().parent
_PROFILES_PATH = _ROOT / "tek17_profiles.yaml"
_RULES_PATH = _ROOT / "tek17_applicability.yaml"

# Operator mapping for condition evaluation
_OPS = {
    "==": operator.eq,
    "!=": operator.ne,
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
}


@dataclass
class ProjectProfile:
    """A building project's parameters for TEK17 evaluation."""

    tiltakstype: str
    brukskategori: int = 1
    bra: float = 0
    etasjer: int = 1
    boenheter: int = 1
    bygningshoyde: float = 0
    har_kjeller: bool = False
    er_fritidsbolig: bool = False
    er_frittstaende: bool = False             # frittstående bygning (§14-5 unntak)
    offentlig_tilgjengelig: bool = False
    har_eksplosjonsfare: bool = False
    har_husdyr: bool = False

    # New Fase 1 fields
    energikategori: str | None = None       # "smaahus", "boligblokk", etc. (§14-2)
    # prosjekt_kontekst (PBL §31-2): "nybygg" | "hovedombygging" |
    #     "endring_eksisterende" | "bruksendring"
    # None = auto-derive from tiltakstype + er_hovedombygging i _derive_parameters.
    # Se tek17_profiles.yaml → prosjekt_kontekst for derivasjonslogikk.
    prosjekt_kontekst: str | None = None
    er_hovedombygging: bool = False         # PBL §31-2 1. ledd 2. punktum — eksplisitt flagg
    har_heis: bool | None = None            # None = auto-derive from krav_om_heis
    har_sprinkler: bool = False
    har_vedovn: bool = False
    i_fjellskredomraade: bool = False
    har_loefteplattform: bool = False
    har_rulletrapp: bool = False
    har_trappeheis: bool = False
    har_sentralvarme: bool = False
    har_skorstein: bool = False
    har_varmepumpe: bool = False

    # Derived parameters (computed by engine)
    risikoklasse: int | None = None
    brannklasse: int | None = None
    konsekvensklasse: str | None = None
    har_boenhet: bool | None = None         # derived: brukskategori == 1
    krav_om_heis: bool | None = None        # derived: §12-3 conditions
    er_boligblokk: bool | None = None       # derived: bolig + 3+ etasjer

    # Optional overrides
    bra_per_brannseksjon: float | None = None

    def as_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class SectionResult:
    """Evaluation result for a single TEK17 section."""

    section_id: str
    title: str
    applies: bool = True
    scope: str | None = None      # "full", "første ledd", etc.
    gate_note: str | None = None  # why it does/doesn't apply
    chapter: int = 0


@dataclass
class EvaluationResult:
    """Complete TEK17 evaluation result for a project."""

    tiltakstype: str
    profile_name: str
    profile_description: str
    tek17_ref: str | None
    parameters: dict[str, Any]
    sections: list[SectionResult] = field(default_factory=list)
    requirements_resolved: bool = False
    requirements: list[Any] = field(default_factory=list)
    requirements_note: str = (
        "Krav ikke løst — kjør med --with-requirements for å hente "
        "kravverdier fra Lag 3."
    )

    def applicable_sections(self) -> list[SectionResult]:
        return [s for s in self.sections if s.applies]

    def summary(self) -> str:
        total = len(self.sections)
        applicable = len(self.applicable_sections())
        req_line = (
            f"\n  Krav: {len(self.requirements)} løste kravverdier"
            if self.requirements_resolved
            else f"\n  Krav: IKKE LØST — {self.requirements_note}"
        )
        return (
            f"TEK17 evaluering: {self.tiltakstype} ({self.profile_name})\n"
            f"  Gjeldende seksjoner: {applicable}/{total}\n"
            f"  Brannklasse: {self.parameters.get('brannklasse', '?')}\n"
            f"  Risikoklasse: {self.parameters.get('risikoklasse', '?')}\n"
            f"  Konsekvensklasse: {self.parameters.get('konsekvensklasse', '?')}"
            f"{req_line}"
        )


class TEK17Engine:
    """Evaluates TEK17 applicability for a project (Lag 1 + Lag 2)."""

    def __init__(self) -> None:
        self._profiles = _load_yaml(_PROFILES_PATH)
        self._rules = _load_yaml(_RULES_PATH)
        self._tek17_structure = self._load_tek17_structure()

    def _load_tek17_structure(self) -> dict:
        path = _ROOT.parent / "data" / "tek17_struktur.yaml"
        if path.exists():
            return _load_yaml(path)
        return {}

    def evaluate(
        self,
        profile: ProjectProfile,
        with_requirements: bool = False,
        resolver: Any = None,
    ) -> EvaluationResult:
        """Evaluate TEK17 applicability for a project profile.

        Parameters
        ----------
        profile : ProjectProfile
            The project to evaluate.
        with_requirements : bool, default False
            If False (the default, offline mode), Lag 1 + Lag 2 are
            evaluated and the returned ``EvaluationResult`` carries a
            ``requirements_note`` explaining that Lag 3 was skipped.
            No LLM client is imported or instantiated — the call is
            fully offline.
            If True, the caller must supply a ``resolver`` callable
            which will be invoked with the evaluation result and is
            expected to return a list of ``Requirement`` objects.
        resolver : callable | None
            Optional Lag 3 resolver. Signature:
            ``resolver(profile, applicable_sections) -> list[Requirement]``.
            Only called when ``with_requirements=True``.
        """
        # Step 1: Resolve tiltakstype → profile
        profile_name = self._resolve_profile(profile.tiltakstype)
        profile_def = self._resolve_profile_def(profile_name)

        # Step 2: Derive all parameters
        self._derive_parameters(profile)

        # Step 3: Get applicable chapters
        applicable_chapters = self._get_applicable_chapters(profile_def)

        # Step 4: Build section results with gate evaluation
        sections = self._evaluate_sections(
            profile, profile_def, applicable_chapters
        )

        result = EvaluationResult(
            tiltakstype=profile.tiltakstype,
            profile_name=profile_name,
            profile_description=profile_def.get("description", ""),
            tek17_ref=profile_def.get("tek17_ref"),
            parameters=profile.as_dict(),
            sections=sections,
        )

        # Step 5 (optional): Lag 3 kravresolusjon
        if with_requirements:
            if resolver is None:
                raise ValueError(
                    "with_requirements=True requires a resolver callable. "
                    "Pass resolver=... or keep --with-requirements off."
                )
            applicable = [s for s in sections if s.applies]
            result.requirements = list(resolver(profile, applicable))
            result.requirements_resolved = True
            result.requirements_note = (
                f"{len(result.requirements)} krav løst via Lag 3-resolver."
            )

        return result

    def _resolve_profile(self, tiltakstype: str) -> str:
        mapping = self._profiles.get("tiltakstype_mapping", {})
        profile_name = mapping.get(tiltakstype)
        if not profile_name:
            raise ValueError(
                f"Ukjent tiltakstype: {tiltakstype}. "
                f"Gyldige: {sorted(mapping.keys())}"
            )
        return profile_name

    def _resolve_profile_def(self, profile_name: str) -> dict:
        """Resolve profile definition, following 'inherits' links."""
        profile_def = self._profiles["profiles"][profile_name]
        if "inherits" in profile_def:
            parent = self._profiles["profiles"][profile_def["inherits"]]
            # Merge: child overrides parent
            merged = {**parent, **profile_def}
            del merged["inherits"]
            return merged
        return profile_def

    def _derive_parameters(self, profile: ProjectProfile) -> None:
        """Derive all parameters from base inputs."""
        derivation = self._profiles.get("parameter_derivation", {})

        # prosjekt_kontekst (PBL §31-2) — auto-derive fra tiltakstype +
        # er_hovedombygging-flagget. Brukeroverstyring vinner alltid.
        # Prioritet: user_explicit → er_hovedombygging → tiltakstype-mapping → "nybygg"
        if profile.prosjekt_kontekst is None:
            if profile.er_hovedombygging:
                profile.prosjekt_kontekst = "hovedombygging"
            else:
                kontekst_mapping = self._profiles.get(
                    "prosjekt_kontekst", {}
                ).get("tiltakstype_kontekst_mapping", {})
                profile.prosjekt_kontekst = kontekst_mapping.get(
                    profile.tiltakstype, "nybygg"
                )
        # Sett er_hovedombygging-flagget hvis kontekst er eksplisitt satt
        # til "hovedombygging" (speiles for seksjon-porter som bruker flagget).
        if profile.prosjekt_kontekst == "hovedombygging":
            profile.er_hovedombygging = True

        # Risikoklasse from brukskategori
        if profile.risikoklasse is None:
            rk_lookup = derivation.get("risikoklasse", {}).get("lookup", {})
            profile.risikoklasse = rk_lookup.get(profile.brukskategori, 4)

        # BRA per brannseksjon defaults to total BRA
        if profile.bra_per_brannseksjon is None:
            profile.bra_per_brannseksjon = profile.bra

        # Brannklasse from risikoklasse + etasjer + bra
        if profile.brannklasse is None:
            bkl_rules = derivation.get("brannklasse", {}).get("rules", [])
            params = profile.as_dict()
            for rule in bkl_rules:
                if _evaluate_condition(rule["condition"], params):
                    profile.brannklasse = rule["value"]
                    break
            if profile.brannklasse is None:
                profile.brannklasse = 2  # safe default

        # Konsekvensklasse
        if profile.konsekvensklasse is None:
            kk_rules = derivation.get("konsekvensklasse", {}).get("rules", [])
            params = profile.as_dict()
            for rule in kk_rules:
                if "default" in rule:
                    profile.konsekvensklasse = rule["default"]
                elif _evaluate_condition(rule["condition"], params):
                    profile.konsekvensklasse = rule["value"]
                    break

        # --- New derived parameters ---

        # har_boenhet: bolig = har boenhet
        if profile.har_boenhet is None:
            profile.har_boenhet = profile.brukskategori == 1

        # krav_om_heis: §12-3 conditions
        if profile.krav_om_heis is None:
            profile.krav_om_heis = (
                (profile.offentlig_tilgjengelig and profile.etasjer >= 2)
                or (profile.har_boenhet and profile.etasjer >= 3)
            )

        # har_heis: defaults to krav_om_heis unless user overrides
        if profile.har_heis is None:
            profile.har_heis = profile.krav_om_heis

        # er_boligblokk: bolig + 3+ etasjer
        if profile.er_boligblokk is None:
            profile.er_boligblokk = (
                profile.brukskategori == 1 and profile.etasjer >= 3
            )

    def _get_applicable_chapters(self, profile_def: dict) -> set[int]:
        chapters = profile_def.get("applicable_chapters", [])
        if chapters == "all":
            return set(range(1, 18))
        return set(chapters)

    def _evaluate_sections(
        self,
        profile: ProjectProfile,
        profile_def: dict,
        applicable_chapters: set[int],
    ) -> list[SectionResult]:
        results = []
        params = profile.as_dict()
        chapter_gates = self._rules.get("chapter_gates", {})
        section_gates = self._rules.get("section_gates", {})

        chapters = self._tek17_structure.get("chapters", {})

        for chap_num, chap_data in sorted(chapters.items(), key=lambda x: int(x[0])):
            chap_int = int(chap_num)
            sections = chap_data.get("sections", {})

            # Check chapter-level gate
            chap_gate = chapter_gates.get(chap_int, {})
            chap_gate_passed = True
            chap_gate_note = None
            if chap_gate:
                gate_def = chap_gate.get("gate", {})
                chap_gate_passed = _evaluate_complex_condition(gate_def, params)
                if not chap_gate_passed:
                    chap_gate_note = chap_gate.get("note", "Kapittelet gjelder ikke")

            for sec_id, sec_title in sections.items():
                # Step 1: Profile-level applicability
                applies, scope = self._section_applies(
                    chap_int, sec_id, profile_def, applicable_chapters
                )

                gate_note = None

                # Step 2: Chapter gate
                if applies and not chap_gate_passed:
                    applies = False
                    gate_note = chap_gate_note

                # Step 3: Section gate
                if applies and sec_id in section_gates:
                    gate_def = section_gates[sec_id].get("gate", {})
                    if not _evaluate_complex_condition(gate_def, params):
                        applies = False
                        gate_note = section_gates[sec_id].get("note")

                results.append(SectionResult(
                    section_id=sec_id,
                    title=sec_title,
                    applies=applies,
                    scope=scope,
                    gate_note=gate_note,
                    chapter=chap_int,
                ))

        return results

    def _section_applies(
        self,
        chapter: int,
        section_id: str,
        profile_def: dict,
        applicable_chapters: set[int],
    ) -> tuple[bool, str | None]:
        """Check if a section applies under the profile (Lag 1).

        Returns (applies, scope) where scope is None for excluded,
        "full" for fully applicable, or a string like "første ledd".
        """
        # Check excluded sections
        excluded = profile_def.get("excluded_sections", [])
        if section_id in excluded:
            return False, None

        # Check partial exclusions (section applies but some ledd excluded)
        partial_excluded = profile_def.get("partial_excluded_sections", {})
        if section_id in partial_excluded:
            excluded_ledd = partial_excluded[section_id]
            return True, f"gjelder, unntatt {excluded_ledd}"

        # Chapter fully applicable
        if chapter in applicable_chapters:
            return True, "full"

        # Check partial chapters
        partial = profile_def.get("partial_chapters", {})
        if chapter in partial:
            included = partial[chapter].get("included_sections", {})
            if section_id in included:
                scope = included[section_id]
                return True, scope
            return False, None

        # Check conditional chapters ("så langt det passer")
        conditional = profile_def.get("conditional_chapters", {})
        if chapter in conditional:
            return True, conditional[chapter]

        return False, None

    def list_tiltakstyper(self) -> list[str]:
        return sorted(self._profiles.get("tiltakstype_mapping", {}).keys())

    def get_profile_for(self, tiltakstype: str) -> dict:
        name = self._resolve_profile(tiltakstype)
        return {"name": name, **self._resolve_profile_def(name)}


def _load_yaml(path: Path) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def _evaluate_condition(condition_str: str, params: dict[str, Any]) -> bool:
    """Evaluate a simple condition string like 'risikoklasse <= 4 AND etasjer <= 2'."""
    if " AND " in condition_str:
        parts = condition_str.split(" AND ")
        return all(_evaluate_condition(p.strip(), params) for p in parts)
    if " OR " in condition_str:
        parts = condition_str.split(" OR ")
        return any(_evaluate_condition(p.strip(), params) for p in parts)

    # Handle 'in' operator: "risikoklasse in [1, 2]"
    if " in " in condition_str:
        param, _, values_str = condition_str.partition(" in ")
        param = param.strip()
        param_val = params.get(param)
        if param_val is None:
            return False
        values_str = values_str.strip().strip("[]")
        values = [int(v.strip()) for v in values_str.split(",")]
        return param_val in values

    # Simple comparison: "param op value"
    tokens = condition_str.strip().split()
    if len(tokens) != 3:
        return False

    param, op_str, val_str = tokens
    param_val = params.get(param)
    if param_val is None:
        return False

    op_func = _OPS.get(op_str)
    if not op_func:
        return False

    try:
        val = type(param_val)(val_str)
    except (ValueError, TypeError):
        val = val_str

    return op_func(param_val, val)


def _evaluate_complex_condition(condition: dict | str, params: dict) -> bool:
    """Evaluate a complex nested condition (any/all/parameter)."""
    if isinstance(condition, str):
        return condition == "always" or _evaluate_condition(condition, params)

    if isinstance(condition, dict):
        if "any" in condition:
            return any(
                _evaluate_complex_condition(c, params) for c in condition["any"]
            )
        if "all" in condition:
            return all(
                _evaluate_complex_condition(c, params) for c in condition["all"]
            )
        if "parameter" in condition:
            param = condition["parameter"]
            op_str = condition.get("operator", "==")
            val = condition.get("value")
            param_val = params.get(param)
            if param_val is None:
                return False
            op_func = _OPS.get(op_str)
            if not op_func:
                return False
            return op_func(param_val, val)

    return False


# ──────────────────────────────────────────────────────────────
# CLI convenience
# ──────────────────────────────────────────────────────────────

def print_evaluation(result: EvaluationResult) -> None:
    """Pretty-print an evaluation result."""
    print("=" * 60)
    print(f"  TEK17 SJEKKPUNKT — {result.tiltakstype}")
    print(f"  Profil: {result.profile_name}")
    if result.tek17_ref:
        print(f"  Hjemmel: TEK17 {result.tek17_ref}")
    print("=" * 60)
    p = result.parameters
    print(f"  BKL: {p.get('brannklasse', '?')} | "
          f"RK: {p.get('risikoklasse', '?')} | "
          f"CC: {p.get('konsekvensklasse', '?')} | "
          f"Heis: {'ja' if p.get('krav_om_heis') else 'nei'}")
    print()

    current_chapter = None
    applicable_count = 0
    total_count = 0

    for section in result.sections:
        total_count += 1
        chapter = section.section_id.split("-")[0]
        if chapter != current_chapter:
            current_chapter = chapter
            chap_title = _CHAPTER_TITLES.get(int(chapter), f"Kapittel {chapter}")
            print(f"\n  KAP {chapter}: {chap_title.upper()}")

        if not section.applies:
            note = ""
            if section.gate_note:
                note = f" — {section.gate_note}"
            elif section.scope is None:
                note = " — profil-unntak"
            print(f"  ✗ §{section.section_id}  {section.title}{note}")
            continue

        applicable_count += 1
        scope_note = ""
        if section.scope and section.scope not in ("full",):
            scope_note = f" [{section.scope}]"
        print(f"  ☐ §{section.section_id}  {section.title}{scope_note}")

    print()
    print(f"  Gjeldende: {applicable_count}/{total_count} seksjoner")
    print()
    print(result.summary())


_CHAPTER_TITLES = {
    1: "Felles bestemmelser",
    2: "Dokumentasjon for oppfyllelse av krav",
    3: "Dokumentasjon av byggevarer",
    4: "Dokumentasjon for forvaltning, drift og vedlikehold",
    5: "Grad av utnytting",
    6: "Beregnings- og måleregler",
    7: "Sikkerhet mot naturpåkjenninger",
    8: "Opparbeidet uteareal",
    9: "Ytre miljø",
    10: "Konstruksjonssikkerhet",
    11: "Sikkerhet ved brann",
    12: "Planløsning og bygningsdeler i byggverk",
    13: "Inneklima og helse",
    14: "Energi",
    15: "Installasjoner og anlegg",
    16: "Sikkerhetskontroll av heis",
    17: "Klima og livsløp",
}


def _cli(argv: list[str]) -> int:
    """CLI entry point for `python -m prosjektering.engine`.

    Usage::

        python -m prosjektering.engine [tiltakstype] [--with-requirements]

    By default, ``--with-requirements`` is OFF: the engine runs Lag 1 + Lag 2
    only and the output shows "Krav: IKKE LØST". Passing the flag activates
    Lag 3 (AI requirement resolution) via the default resolver, which
    requires the ``anthropic`` SDK and an API key. Without the flag, the
    CLI has no runtime dependency on the Anthropic SDK.
    """
    import argparse

    parser = argparse.ArgumentParser(
        prog="prosjektering.engine",
        description="TEK17 applicability engine (Lag 1 + Lag 2).",
    )
    parser.add_argument(
        "tiltakstype",
        nargs="?",
        default="nybygg_bolig",
        help="TEK17 tiltakstype (default: nybygg_bolig)",
    )
    parser.add_argument(
        "--with-requirements",
        action="store_true",
        default=False,
        help=(
            "Activate Lag 3 AI requirement resolution. Requires anthropic "
            "SDK and API key. Without this flag the engine runs offline."
        ),
    )
    parser.add_argument("--brukskategori", type=int, default=1)
    parser.add_argument("--bra", type=float, default=180)
    parser.add_argument("--etasjer", type=int, default=2)
    parser.add_argument("--boenheter", type=int, default=1)

    args = parser.parse_args(argv)

    engine = TEK17Engine()
    profile = ProjectProfile(
        tiltakstype=args.tiltakstype,
        brukskategori=args.brukskategori,
        bra=args.bra,
        etasjer=args.etasjer,
        boenheter=args.boenheter,
    )

    resolver = None
    if args.with_requirements:
        # Import the resolver lazily so that the default offline path
        # never imports the anthropic SDK.
        try:
            from prosjektering.resolver import default_resolver  # type: ignore
            resolver = default_resolver
        except ImportError as exc:
            print(
                "FEIL: --with-requirements krever prosjektering.resolver "
                f"(Lag 3), men import feilet: {exc}\n"
                "Kjør uten flagget for offline modus (kun Lag 1 + Lag 2).",
            )
            return 2

    result = engine.evaluate(
        profile,
        with_requirements=args.with_requirements,
        resolver=resolver,
    )
    print_evaluation(result)
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(_cli(sys.argv[1:]))
