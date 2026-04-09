"""
TEK17 Applicability Engine.

Evaluates which TEK17 sections and requirements apply to a given
project based on its tiltakstype and parameters.

Flow:
    1. Load profiles (tek17_profiles.yaml) and rules (tek17_applicability.yaml)
    2. Map tiltakstype → profile → applicable chapters
    3. For each applicable section, evaluate parameter-dependent requirements
    4. Return structured checklist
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
    offentlig_tilgjengelig: bool = False
    har_eksplosjonsfare: bool = False
    har_husdyr: bool = False

    # Derived parameters (computed by engine)
    risikoklasse: int | None = None
    brannklasse: int | None = None
    konsekvensklasse: str | None = None

    # Optional overrides
    bra_per_brannseksjon: float | None = None

    def as_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class Requirement:
    """A single resolved TEK17 requirement."""

    id: str
    section: str
    description: str
    value: str | None = None
    preakseptert: bool = False
    note: str | None = None
    applies: bool = True


@dataclass
class SectionResult:
    """Evaluation result for a single TEK17 section."""

    section_id: str
    title: str
    applies: bool = True
    scope: str | None = None  # "full", "første ledd", etc.
    requirements: list[Requirement] = field(default_factory=list)
    notes: str | None = None


@dataclass
class EvaluationResult:
    """Complete TEK17 evaluation result for a project."""

    tiltakstype: str
    profile_name: str
    profile_description: str
    tek17_ref: str | None
    parameters: dict[str, Any]
    sections: list[SectionResult] = field(default_factory=list)

    def applicable_sections(self) -> list[SectionResult]:
        return [s for s in self.sections if s.applies]

    def summary(self) -> str:
        total = len(self.sections)
        applicable = len(self.applicable_sections())
        reqs = sum(len(s.requirements) for s in self.applicable_sections())
        return (
            f"TEK17 evaluering: {self.tiltakstype} ({self.profile_name})\n"
            f"  Gjeldende seksjoner: {applicable}/{total}\n"
            f"  Kravpunkter: {reqs}\n"
            f"  Brannklasse: {self.parameters.get('brannklasse', '?')}\n"
            f"  Risikoklasse: {self.parameters.get('risikoklasse', '?')}"
        )


class TEK17Engine:
    """Evaluates TEK17 applicability for a project."""

    def __init__(self) -> None:
        self._profiles = _load_yaml(_PROFILES_PATH)
        self._rules = _load_yaml(_RULES_PATH)
        self._tek17_structure = self._load_tek17_structure()

    def _load_tek17_structure(self) -> dict:
        """Load TEK17 chapter/section structure."""
        path = _ROOT.parent / "data" / "tek17_struktur.yaml"
        if path.exists():
            return _load_yaml(path)
        return {}

    def evaluate(self, profile: ProjectProfile) -> EvaluationResult:
        """Evaluate TEK17 applicability for a project profile."""
        # Step 1: Resolve tiltakstype → profile
        profile_name = self._resolve_profile(profile.tiltakstype)
        profile_def = self._profiles["profiles"][profile_name]

        # Step 2: Derive parameters
        self._derive_parameters(profile)

        # Step 3: Get applicable chapters
        applicable_chapters = self._get_applicable_chapters(profile_def)

        # Step 4: Build section results
        sections = self._evaluate_sections(
            profile, profile_def, applicable_chapters
        )

        return EvaluationResult(
            tiltakstype=profile.tiltakstype,
            profile_name=profile_name,
            profile_description=profile_def.get("description", ""),
            tek17_ref=profile_def.get("tek17_ref"),
            parameters=profile.as_dict(),
            sections=sections,
        )

    def _resolve_profile(self, tiltakstype: str) -> str:
        """Map tiltakstype to profile name."""
        mapping = self._profiles.get("tiltakstype_mapping", {})
        profile_name = mapping.get(tiltakstype)
        if not profile_name:
            raise ValueError(
                f"Ukjent tiltakstype: {tiltakstype}. "
                f"Gyldige: {sorted(mapping.keys())}"
            )
        return profile_name

    def _derive_parameters(self, profile: ProjectProfile) -> None:
        """Derive risikoklasse, brannklasse, etc. from base parameters."""
        derivation = self._profiles.get("parameter_derivation", {})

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

    def _get_applicable_chapters(self, profile_def: dict) -> set[int]:
        """Get set of fully applicable chapter numbers."""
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
        """Evaluate all TEK17 sections against the profile."""
        results = []
        params = profile.as_dict()

        # Get all sections from TEK17 structure
        chapters = self._tek17_structure.get("chapters", {})

        for chap_num, chap_data in sorted(chapters.items(), key=lambda x: int(x[0])):
            chap_int = int(chap_num)
            sections = chap_data.get("sections", {})

            for sec_id, sec_title in sections.items():
                # Determine applicability from profile
                applies, scope = self._section_applies(
                    chap_int, sec_id, profile_def, applicable_chapters
                )

                section_result = SectionResult(
                    section_id=sec_id,
                    title=sec_title,
                    applies=applies,
                    scope=scope,
                )

                # If section applies and has rules, evaluate requirements
                if applies:
                    section_rules = self._rules.get("sections", {}).get(sec_id, {})
                    if section_rules:
                        reqs = self._evaluate_requirements(
                            sec_id, section_rules, params
                        )
                        section_result.requirements = reqs

                results.append(section_result)

        return results

    def _section_applies(
        self,
        chapter: int,
        section_id: str,
        profile_def: dict,
        applicable_chapters: set[int],
    ) -> tuple[bool, str | None]:
        """Check if a section applies under the profile.

        Returns (applies, scope) where scope is None for full
        applicability or a string like "første ledd" for partial.
        """
        # Check excluded sections
        excluded = profile_def.get("excluded_sections", [])
        if section_id in excluded:
            return False, None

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

    def _evaluate_requirements(
        self,
        section_id: str,
        section_rules: dict,
        params: dict[str, Any],
    ) -> list[Requirement]:
        """Evaluate requirements within a section."""
        results = []
        requirements = section_rules.get("requirements", [])

        for req_def in requirements:
            req = self._evaluate_single_requirement(section_id, req_def, params)
            if req:
                results.append(req)

        return results

    def _evaluate_single_requirement(
        self,
        section_id: str,
        req_def: dict,
        params: dict[str, Any],
    ) -> Requirement | None:
        """Evaluate a single requirement definition against parameters."""
        req_id = req_def.get("id", section_id)
        description = req_def.get("description", "")
        note = req_def.get("note")

        # Check applies_when condition
        applies_when = req_def.get("applies_when")
        if applies_when and applies_when != "always":
            if not _evaluate_complex_condition(applies_when, params):
                return Requirement(
                    id=req_id,
                    section=section_id,
                    description=description,
                    applies=False,
                    note=note,
                )

        # Resolve parameter-dependent values
        param_dep = req_def.get("parameter_dependent")
        value = req_def.get("value")
        preakseptert = req_def.get("preakseptert", False)

        if param_dep:
            # Find the matching parameter value
            for param_name, value_map in param_dep.items():
                param_val = params.get(param_name)
                if param_val is not None and param_val in value_map:
                    resolved = value_map[param_val]
                    if isinstance(resolved, dict):
                        value = resolved.get("value", value)
                        preakseptert = resolved.get("preakseptert", preakseptert)
                        note = resolved.get("note", note)
                    else:
                        value = resolved
                elif "default" in value_map:
                    resolved = value_map["default"]
                    if isinstance(resolved, dict):
                        value = resolved.get("value", value)
                    else:
                        value = resolved

        return Requirement(
            id=req_id,
            section=section_id,
            description=description,
            value=value,
            preakseptert=preakseptert,
            note=note,
            applies=True,
        )

    def list_tiltakstyper(self) -> list[str]:
        """Return all known tiltakstyper."""
        return sorted(self._profiles.get("tiltakstype_mapping", {}).keys())

    def get_profile_for(self, tiltakstype: str) -> dict:
        """Return profile definition for a tiltakstype."""
        name = self._resolve_profile(tiltakstype)
        return {"name": name, **self._profiles["profiles"][name]}


def _load_yaml(path: Path) -> dict:
    """Load a YAML file."""
    with open(path) as f:
        return yaml.safe_load(f)


def _evaluate_condition(condition_str: str, params: dict[str, Any]) -> bool:
    """Evaluate a simple condition string like 'risikoklasse <= 4 AND etasjer <= 2'."""
    # Split on AND/OR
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
        # Parse [1, 2, 3] list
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

    # Try numeric comparison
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
        # any: [...]
        if "any" in condition:
            return any(
                _evaluate_complex_condition(c, params) for c in condition["any"]
            )
        # all: [...]
        if "all" in condition:
            return all(
                _evaluate_complex_condition(c, params) for c in condition["all"]
            )
        # Simple parameter check: {parameter: X, operator: Y, value: Z}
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
    print(f"  Brannklasse: {p.get('brannklasse', '?')} | "
          f"Risikoklasse: {p.get('risikoklasse', '?')} | "
          f"Konsekvensklasse: {p.get('konsekvensklasse', '?')}")
    print()

    current_chapter = None
    for section in result.sections:
        # Chapter header
        chapter = section.section_id.split("-")[0]
        if chapter != current_chapter:
            current_chapter = chapter
            chap_title = _get_chapter_title(result, int(chapter))
            print(f"\n  KAP {chapter}: {chap_title.upper()}")

        # Section line
        if not section.applies:
            print(f"  ✗ §{section.section_id}  {section.title} — GJELDER IKKE")
            continue

        scope_note = ""
        if section.scope and section.scope not in ("full",):
            scope_note = f" [{section.scope}]"
        print(f"  ☐ §{section.section_id}  {section.title}{scope_note}")

        # Requirements
        for req in section.requirements:
            if not req.applies:
                print(f"      ✗ {req.description} — gjelder ikke")
                continue
            val = f": {req.value}" if req.value else ""
            pa = " (preakseptert)" if req.preakseptert else ""
            print(f"      → {req.description}{val}{pa}")
            if req.note:
                print(f"        NB: {req.note}")

    print()
    print(result.summary())


def _get_chapter_title(result: EvaluationResult, chapter: int) -> str:
    """Get chapter title from evaluation context."""
    # Titles for all TEK17 chapters
    titles = {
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
    return titles.get(chapter, f"Kapittel {chapter}")


if __name__ == "__main__":
    import sys

    # Quick demo
    engine = TEK17Engine()

    if len(sys.argv) > 1:
        tiltakstype = sys.argv[1]
    else:
        tiltakstype = "nybygg_bolig"

    profile = ProjectProfile(
        tiltakstype=tiltakstype,
        brukskategori=1,  # bolig
        bra=180,
        etasjer=2,
        boenheter=1,
    )

    result = engine.evaluate(profile)
    print_evaluation(result)
