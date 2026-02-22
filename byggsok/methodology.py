#!/usr/bin/env python3
"""
Eckhoff methodology for Byggsok. Source classification, conflict/collision
detection, skjønnstype, legalitetsprinsippet, 6-step algorithm scaffold.
PBL-specific metadata included. General Eckhoff theory assumed known.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any
from byggsok.hypergraph_query import HypergraphQuery

# ── 7 rettskildefaktorer ──────────────────────────────────────────────

@dataclass(frozen=True)
class EckhoffFactor:
    id: str; rank: int; label_no: str; binding: bool; default_weight: float

FACTORS: dict[str, EckhoffFactor] = {f.id: f for f in [
    EckhoffFactor("lovtekst",            1, "Lovtekst",            True,  1.0),
    EckhoffFactor("rettspraksis",        2, "Rettspraksis",        False, 0.95),
    EckhoffFactor("forarbeider",         3, "Lovforarbeider",      False, 0.85),
    EckhoffFactor("forvaltningspraksis", 4, "Forvaltningspraksis", False, 0.60),
    EckhoffFactor("privates_praksis",    5, "Privates praksis",    False, 0.30),
    EckhoffFactor("juridisk_teori",      6, "Juridisk teori",      False, 0.20),
    EckhoffFactor("reelle_hensyn",       7, "Reelle hensyn",       False, 0.40),
]}

# ── 14 kildekategorier (sub-typer med differensiert vekt) ────────────

@dataclass(frozen=True)
class SourceCategory:
    id: str; factor: str; label_no: str; practical_weight: float

SOURCE_CATEGORIES: dict[str, SourceCategory] = {c.id: c for c in [
    SourceCategory("lov",              "lovtekst",            "Lov",                               1.0),
    SourceCategory("forskrift",        "lovtekst",            "Forskrift",                         0.95),
    SourceCategory("hoyesterett",      "rettspraksis",        "Høyesterett",                       0.95),
    SourceCategory("lagmannsrett",     "rettspraksis",        "Lagmannsrett",                      0.60),
    SourceCategory("prop_l",           "forarbeider",         "Proposisjon",                       0.85),
    SourceCategory("nou",              "forarbeider",         "NOU",                               0.75),
    SourceCategory("innstilling",      "forarbeider",         "Innstilling",                       0.80),
    SourceCategory("departement",      "forvaltningspraksis", "Departementets tolkningsuttalelse",  0.65),
    SourceCategory("sivilombudet",     "forvaltningspraksis", "Sivilombudets uttalelse",           0.70),
    SourceCategory("dibk_veileder",    "forvaltningspraksis", "DiBK-veileder",                     0.60),
    SourceCategory("rundskriv",        "forvaltningspraksis", "Rundskriv",                         0.55),
    SourceCategory("kommunal_praksis", "forvaltningspraksis", "Kommunal praksis",                  0.30),
    SourceCategory("teori",            "juridisk_teori",      "Juridisk teori",                    0.20),
    SourceCategory("veiledning",       "forvaltningspraksis", "Veiledning",                        0.50),
]}

def classify_document(doc: dict) -> SourceCategory:
    """Map hypergraph node → source category via type/law_source."""
    t = doc.get("type", "")
    if t == "law_text": return SOURCE_CATEGORIES["lov"]
    if t == "regulation_text": return SOURCE_CATEGORIES["forskrift"]
    if t == "preparatory_work":
        label = doc.get("label", "").lower()
        if "nou" in label: return SOURCE_CATEGORIES["nou"]
        if "innst" in label: return SOURCE_CATEGORIES["innstilling"]
        return SOURCE_CATEGORIES["prop_l"]
    if t == "circular": return SOURCE_CATEGORIES["rundskriv"]
    if t == "guidance": return SOURCE_CATEGORIES["dibk_veileder"]
    if t == "interpretation": return SOURCE_CATEGORIES["departement"]
    if doc.get("law_source") == "sivilombudet": return SOURCE_CATEGORIES["sivilombudet"]
    return SOURCE_CATEGORIES["departement"]

# ── Skjønnstype per PBL-paragraf ─────────────────────────────────────

@dataclass(frozen=True)
class DiscretionMeta:
    type: str           # rettsanvendelsesskjonn | fritt_skjonn | blandet
    label_no: str
    signal_words: list[str]
    review_intensity: str  # full | begrenset | misbrukskontroll
    guidance: str

DISCRETION_BY_SECTION: dict[str, DiscretionMeta] = {
    "19-2": DiscretionMeta("blandet", "Blandet skjønn (vilkår + kan)",
        ["kan", "ikke vesentlig tilsidesatt"], "full",
        "2. ledd vilkår = rettsanvendelse (full prøving). 1. ledd 'kan' = fritt skjønn."),
    "20-1": DiscretionMeta("rettsanvendelsesskjonn", "Rettsanvendelsesskjønn",
        ["skal"], "full", "Søknadsplikt — full prøving."),
    "20-5": DiscretionMeta("rettsanvendelsesskjonn", "Rettsanvendelsesskjønn",
        ["er unntatt"], "full", "Unntaksvilkår vurderes objektivt."),
    "29-4": DiscretionMeta("blandet", "Blandet skjønn",
        ["kan", "godkjenne"], "full",
        "4m-krav = rettsanvendelse. 'Godkjenne' plassering = fritt skjønn."),
    "32-1": DiscretionMeta("fritt_skjonn", "Fritt skjønn",
        ["kan"], "misbrukskontroll",
        "Prioritering = fritt skjønn. Reaksjonsvalg bundet av forholdsmessighet."),
    "32-3": DiscretionMeta("blandet", "Blandet skjønn",
        ["kan", "pålegge"], "full",
        "'I strid med' = rettsanvendelse. Reaksjon = fritt + forholdsmessighet."),
    "32-8": DiscretionMeta("blandet", "Blandet skjønn",
        ["kan", "ilegges"], "full",
        "Vilkår = rettsanvendelse. Utmåling = fritt. Legalitetsprinsippet."),
    "21-4": DiscretionMeta("rettsanvendelsesskjonn", "Rettsanvendelsesskjønn",
        ["skal"], "full", "'Skal' gi tillatelse når vilkår oppfylt."),
    "12-4": DiscretionMeta("rettsanvendelsesskjonn", "Rettsanvendelsesskjønn",
        ["i samsvar med"], "full", "'I samsvar med' planen — full prøving."),
    "1-8": DiscretionMeta("rettsanvendelsesskjonn", "Rettsanvendelsesskjønn",
        ["forbud"], "full", "100-metersbeltet. Dispensasjon § 19-2."),
}

# ── Legalitetsprinsippet (Grl. § 113) ────────────────────────────────

@dataclass(frozen=True)
class LegalitetsprinsippMeta:
    is_inngrepshjemmel: bool; severity: str; description: str; interpretation_rule: str

LEGALITET_BY_SECTION: dict[str, LegalitetsprinsippMeta] = {
    "32-1":  LegalitetsprinsippMeta(True, "streng", "Ulovlighetsoppfølging",  "Strengt. Tvil → borgerens favør."),
    "32-2":  LegalitetsprinsippMeta(True, "streng", "Forhåndsvarsel",         "Tolkes til borgerens fordel."),
    "32-3":  LegalitetsprinsippMeta(True, "streng", "Pålegg retting/stans",   "'I strid med' tolkes strengt."),
    "32-4":  LegalitetsprinsippMeta(True, "streng", "Forelegg",               "Inngrep eiendomsrett — strengt."),
    "32-5":  LegalitetsprinsippMeta(True, "streng", "Tvangsmulkt",            "Økonomisk sanksjon. Forholdsmessighet."),
    "32-8":  LegalitetsprinsippMeta(True, "streng", "Overtredelsesgebyr",     "Pønalt → EMK art. 6. Uskyldspresumpsjon."),
    "32-9":  LegalitetsprinsippMeta(True, "streng", "Straff",                 "Grl. § 96. Ingen analogi."),
    "32-10": LegalitetsprinsippMeta(True, "streng", "Samordning sanksjoner",  "EMK P7 art. 4 — dobbeltstraff."),
    "1-8":   LegalitetsprinsippMeta(True, "moderat", "Strandsoneforbud",      "Inngrep eiendomsrett. Formålsbasert."),
    "28-1":  LegalitetsprinsippMeta(True, "moderat", "Byggegrunn/miljø",      "Avslag = inngrep. Klar hjemmel."),
    "29-4":  LegalitetsprinsippMeta(False, "lav",    "Avstandskrav",          "Objektive vilkår, ikke inngrepshjemmel."),
}

# ── Tolkningstyper & kollisjoner (labels — Claude kjenner innholdet) ──

INTERPRETATION_TYPES: dict[str, str] = {
    "presiserende":  "Presiserende tolkning",
    "utvidende":     "Utvidende tolkning",
    "innskrenkende": "Innskrenkende tolkning",
    "analogisk":     "Analogisk anvendelse",
    "antitetisk":    "Antitetisk tolkning (e contrario)",
}

# id → (label, latin)
COLLISION_PRINCIPLES: dict[str, tuple[str, str]] = {
    "lex_superior":  ("Trinnhøydeprinsippet",  "Lex superior derogat legi inferiori"),
    "lex_specialis": ("Spesialitetsprinsippet", "Lex specialis derogat legi generali"),
    "lex_posterior": ("Nyere-lov-prinsippet",   "Lex posterior derogat legi priori"),
}

# Normativt nivå: Grunnlov=5, lov=4, forskrift=3, plan=2, vedtak=1
NORMATIVE_LEVEL: dict[str, int] = {
    "lov": 4, "forskrift": 3, "hoyesterett": 4, "lagmannsrett": 3,
    "prop_l": 4, "nou": 4, "innstilling": 4, "departement": 3,
    "sivilombudet": 3, "dibk_veileder": 2, "rundskriv": 2,
    "kommunal_praksis": 1, "teori": 0, "veiledning": 1,
}

# ── Konfidensgradering (A–D) ─────────────────────────────────────────

@dataclass
class ConfidenceAssessment:
    grade: str; label_no: str; rationale: str

def _assess_confidence(fc: dict[str, list], has_conflicts: bool, has_binding: bool) -> ConfidenceAssessment:
    lov = bool(fc.get("lovtekst")); rp = bool(fc.get("rettspraksis"))
    fa = bool(fc.get("forarbeider")); fv = bool(fc.get("forvaltningspraksis"))
    n = sum(1 for v in fc.values() if v)
    if n == 0:
        return ConfidenceAssessment("D", "Meget lav", "Mangelfullt rettskildemateriale")
    if lov and fa and not has_conflicts:
        return ConfidenceAssessment("A", "Høy",
            f"Lovtekst og forarbeider samstemmer{', HR-praksis foreligger' if rp else ''}")
    if lov and fa:
        return ConfidenceAssessment("B", "Middels", "Lovtekst+forarbeider, men nyere praksis kan ha endret tilstanden")
    if n <= 1 and not lov:
        return ConfidenceAssessment("C", "Lav", "Kun én type rettskilde")
    if has_conflicts and not lov:
        return ConfidenceAssessment("C", "Lav", "Motstrid uten klar lovtekst")
    if lov:
        return ConfidenceAssessment("B", "Middels", "Lovtekst uten forarbeider")
    if fa or (fv and n >= 2):
        return ConfidenceAssessment("B", "Middels", "Forarbeider og/eller samsvarende forvaltningspraksis")
    return ConfidenceAssessment("B", "Middels", "Flere rettskilder, uten full dekning")

# ── Konflikter & kollisjoner ──────────────────────────────────────────

@dataclass
class SourceConflict:
    doc_a: str; doc_b: str; category_a: str; category_b: str; description: str

@dataclass
class CollisionFlag:
    principle: str; source_a: str; source_b: str; description: str

def _detect_temporal_supersession(sources: list[dict]) -> list[SourceConflict]:
    """Flag cross-factor conflicts where lower-rank source is 10+ years newer."""
    conflicts, seen = [], set()
    by_section: dict[str, list[dict]] = {}
    for src in sources:
        for sec in src.get("sections", []):
            sid = sec["id"] if isinstance(sec, dict) else sec
            by_section.setdefault(sid, []).append(src)
    for section, group in by_section.items():
        if len(group) < 2: continue
        per_factor: dict[str, tuple] = {}
        for s in group:
            f = s["category"].factor
            d = s["doc"].get("date") or s["doc"].get("year") or ""
            if f not in per_factor or d > per_factor[f][1]:
                per_factor[f] = (s, d)
        ranked = sorted(per_factor.items(), key=lambda x: FACTORS[x[0]].rank)
        for i, (f1, (s1, d1)) in enumerate(ranked):
            for f2, (s2, d2) in ranked[i+1:]:
                if not d1 or not d2 or not d1[:4].isdigit() or not d2[:4].isdigit(): continue
                if int(d2[:4]) - int(d1[:4]) >= 10:
                    pair = (s1["doc"].get("id",""), s2["doc"].get("id",""))
                    if pair not in seen:
                        seen.add(pair)
                        conflicts.append(SourceConflict(pair[0], pair[1],
                            s1["category"].id, s2["category"].id,
                            f"{FACTORS[f1].label_no} ({d1[:4]}) vs. {FACTORS[f2].label_no} "
                            f"({d2[:4]}) om {section} — vurder rettstilstanden."))
    return conflicts

def _detect_collisions(classified: list) -> list[CollisionFlag]:
    """Detect lex superior (level gap ≥2) and lex posterior (time gap ≥15yr)."""
    collisions: list[CollisionFlag] = []
    by_level: dict[int, list] = {}
    for src in classified:
        by_level.setdefault(NORMATIVE_LEVEL.get(src.category.id, 0), []).append(src)
    levels = sorted(by_level.keys(), reverse=True)
    for i, hi in enumerate(levels):
        for lo in levels[i+1:]:
            if hi - lo >= 2:
                for s in by_level[lo]:
                    collisions.append(CollisionFlag("lex_superior",
                        f"Nivå {hi} ({by_level[hi][0].category.label_no})", s.label,
                        f"{s.category.label_no} (nivå {lo}) bør verifiseres mot "
                        f"overordnet kilde (nivå {hi})."))
                break
    for lvl, srcs in by_level.items():
        dated = [(s, s.date[:4]) for s in srcs if s.date and s.date[:4].isdigit()]
        if len(dated) < 2: continue
        dated.sort(key=lambda x: x[1])
        if int(dated[-1][1]) - int(dated[0][1]) >= 15:
            collisions.append(CollisionFlag("lex_posterior",
                dated[-1][0].label, dated[0][0].label,
                f"Nivå {lvl}: {dated[-1][1]} vs. {dated[0][1]} — lex posterior."))
    return collisions

# ── Dataklasser ───────────────────────────────────────────────────────

@dataclass
class ClassifiedSource:
    doc_id: str; label: str; date: str; category: SourceCategory
    factor: EckhoffFactor; sections: list[dict]; practical_weight: float

@dataclass
class FactorGroup:
    factor: EckhoffFactor; sources: list[ClassifiedSource]; coverage: str

@dataclass
class AlgorithmStep:
    step: int; label_no: str; status: str; data: dict[str, Any]

@dataclass
class AnalysisResult:
    context: str
    factors: dict[str, FactorGroup]
    confidence: ConfidenceAssessment
    conflicts: list[SourceConflict]
    collisions: list[CollisionFlag]
    gaps: list[str]
    total_sources: int
    methodology_note: str
    algorithm_steps: list[AlgorithmStep]
    discretion: DiscretionMeta | None
    legalitet: LegalitetsprinsippMeta | None
    available_interpretations: list[str]
    flagging: list[str]

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "context": self.context,
            "factors": {
                fid: {
                    "rank": fg.factor.rank, "label": fg.factor.label_no,
                    "binding": fg.factor.binding, "coverage": fg.coverage,
                    "sources": [{"doc_id": s.doc_id, "label": s.label, "date": s.date,
                                 "source_type": s.category.label_no,
                                 "practical_weight": s.practical_weight}
                                for s in fg.sources],
                } for fid, fg in self.factors.items()
            },
            "confidence": {"grade": self.confidence.grade, "label": self.confidence.label_no,
                           "rationale": self.confidence.rationale},
            "conflicts": [{"doc_a": c.doc_a, "doc_b": c.doc_b,
                           "description": c.description} for c in self.conflicts],
            "collisions": [{
                "principle": c.principle,
                "principle_label": COLLISION_PRINCIPLES[c.principle][0],
                "principle_latin": COLLISION_PRINCIPLES[c.principle][1],
                "source_a": c.source_a, "source_b": c.source_b,
                "description": c.description,
            } for c in self.collisions],
            "gaps": self.gaps,
            "total_sources": self.total_sources,
            "methodology_note": self.methodology_note,
            "algorithm": [{"step": s.step, "label": s.label_no,
                           "status": s.status, "data": s.data}
                          for s in self.algorithm_steps],
            "available_interpretations": [
                {"id": i, "label": INTERPRETATION_TYPES[i]}
                for i in self.available_interpretations],
            "flagging": self.flagging,
        }
        if self.discretion:
            d["discretion"] = {
                "type": self.discretion.type, "label": self.discretion.label_no,
                "signal_words": list(self.discretion.signal_words),
                "review_intensity": self.discretion.review_intensity,
                "guidance": self.discretion.guidance,
            }
        if self.legalitet:
            d["legalitetsprinsippet"] = {
                "is_inngrepshjemmel": self.legalitet.is_inngrepshjemmel,
                "severity": self.legalitet.severity,
                "description": self.legalitet.description,
                "interpretation_rule": self.legalitet.interpretation_rule,
            }
        return d

# ── Analyse-motor ─────────────────────────────────────────────────────

class EckhoffAnalysis:
    def __init__(self, hg: HypergraphQuery):
        self._hg = hg

    def _classify_and_group(self, doc_ids: list[str], context: str,
                            section_numbers: list[str] | None = None) -> AnalysisResult:
        classified: list[ClassifiedSource] = []
        for doc_id in doc_ids:
            doc = self._hg.lookup_document(doc_id)
            raw = self._hg.node(doc_id)
            if not doc or not raw: continue
            cat = classify_document(raw)
            classified.append(ClassifiedSource(
                doc_id, raw.get("label", doc_id),
                raw.get("date") or raw.get("year") or "",
                cat, FACTORS[cat.factor], doc.get("sections", []), cat.practical_weight))

        # Group by factor
        factor_groups: dict[str, FactorGroup] = {}
        for fid, f in sorted(FACTORS.items(), key=lambda x: x[1].rank):
            srcs = sorted([s for s in classified if s.factor.id == fid],
                         key=lambda s: (-s.practical_weight, _invert_date(s.date)))
            factor_groups[fid] = FactorGroup(f, srcs, "present" if srcs else "missing")

        # Conflicts & collisions
        src_dicts = [{"doc": self._hg.node(s.doc_id) or {}, "category": s.category,
                      "sections": s.sections} for s in classified]
        conflicts = _detect_temporal_supersession(src_dicts)
        collisions = _detect_collisions(classified)
        gaps = [fid for fid, fg in factor_groups.items() if fg.coverage == "missing"]

        # Confidence
        fc = {fid: fg.sources for fid, fg in factor_groups.items()}
        confidence = _assess_confidence(fc, bool(conflicts), any(s.factor.binding for s in classified))

        # Section metadata
        sec_nums = section_numbers or []
        discretion = next((DISCRETION_BY_SECTION[n] for n in sec_nums if n in DISCRETION_BY_SECTION), None)
        legalitet = next((LEGALITET_BY_SECTION[n] for n in sec_nums if n in LEGALITET_BY_SECTION), None)

        # Available interpretation types (filter for inngrepshjemler)
        interps = list(INTERPRETATION_TYPES.keys())
        if legalitet and legalitet.is_inngrepshjemmel and legalitet.severity == "streng":
            interps = [i for i in interps if i not in ("utvidende", "analogisk")]
        has_lov = bool(factor_groups.get("lovtekst",
                       FactorGroup(FACTORS["lovtekst"], [], "missing")).sources)
        if not has_lov:
            interps = [i for i in interps if i != "presiserende"]

        # 6-step algorithm scaffold
        n_factors = sum(1 for fg in factor_groups.values() if fg.coverage == "present")
        algorithm_steps = [
            AlgorithmStep(1, "Analyser ordlyden",
                "needs_human" if has_lov else "not_applicable",
                {"lovtekst_present": has_lov,
                 "discretion_type": discretion.type if discretion else None}),
            AlgorithmStep(2, "Kartlegg rettskilder", "completed",
                {"factors_with_sources": n_factors, "total": len(classified)}),
            AlgorithmStep(3, "Slutning per rettskilde", "needs_human",
                {"factors": [fg.factor.label_no
                             for fg in factor_groups.values() if fg.sources]}),
            AlgorithmStep(4, "Vekt og motstrid",
                "needs_human" if (conflicts or collisions) else "completed",
                {"conflicts": len(conflicts), "collisions": len(collisions)}),
            AlgorithmStep(5, "Harmoniser og konkluder", "needs_human",
                {"legalitet_relevant": bool(legalitet and legalitet.is_inngrepshjemmel),
                 "skjonnstype": discretion.type if discretion else None}),
            AlgorithmStep(6, "Konfidensgrad", "completed",
                {"grade": confidence.grade, "label": confidence.label_no}),
        ]

        # Flagging
        flags: list[str] = []
        if legalitet and legalitet.is_inngrepshjemmel:
            flags.append(f"LEGALITETSPRINSIPPET: Inngrepshjemmel ({legalitet.severity}). "
                         f"{legalitet.interpretation_rule}")
        if discretion and discretion.type in ("fritt_skjonn", "blandet"):
            flags.append("FRITT SKJØNN: 'Kan'-skjønn. Begrenset domstolskontroll.")
        if discretion and discretion.type == "blandet":
            flags.append("BLANDET SKJØNN: Skill mellom rettsanvendelsesskjønn og fritt skjønn.")
        if conflicts:
            flags.append(f"TEMPORAL MOTSTRID: {len(conflicts)} konflikter. Vurder rettstilstanden.")
        if collisions:
            flags.append(f"NORMATIV KOLLISJON: {len(collisions)} kollisjoner. Bruk kollisjonsprinsippene.")
        if len(gaps) >= 4:
            flags.append(f"MANGELFULLT MATERIALE: {len(gaps)}/7 faktorer mangler dekning.")

        return AnalysisResult(
            context, factor_groups, confidence, conflicts, collisions, gaps,
            len(classified),
            "Eckhoffs rettskildelære (komplett): 7 faktorer, skjønnstype, "
            "legalitetsprinsippet, kollisjoner, 6-trinns algoritme.",
            algorithm_steps, discretion, legalitet, interps, flags)

    @staticmethod
    def _extract_section_numbers(section_id: str) -> list[str]:
        return [section_id.split("§", 1)[1]] if "§" in section_id else []

    def analyze_section(self, section: str) -> AnalysisResult:
        sd = self._hg.lookup_section(section)
        if not sd:
            return self._classify_and_group([], f"§ {section} (ingen treff)", [section])
        doc_ids = [d["id"] for d in sd.get("documents", [])]
        sid = sd["id"]
        for edge in self._hg._edges_by_section.get(sid, []):
            if edge["document"] not in doc_ids:
                doc_ids.append(edge["document"])
        return self._classify_and_group(
            doc_ids, f"Rettskildeanalyse for {sd.get('label', section)}",
            self._extract_section_numbers(sid))

    def analyze_theme(self, theme: str) -> AnalysisResult:
        docs = self._hg.documents_for_theme(theme)
        doc_ids = [d["id"] for d in docs]
        td = self._hg.lookup_theme(theme)
        label = td["label"] if td else theme
        section_ids = set()
        if td:
            for sec in td.get("sections", []):
                section_ids.add(sec["id"] if isinstance(sec, dict) else sec)
        for sid in section_ids:
            for edge in self._hg._edges_by_section.get(sid, []):
                eid = edge["document"]
                if eid not in doc_ids:
                    node = self._hg.node(eid)
                    if node and node.get("type") in (
                        "law_text", "regulation_text", "preparatory_work",
                        "circular", "interpretation", "guidance"):
                        doc_ids.append(eid)
        sec_nums: list[str] = []
        for sid in section_ids:
            sec_nums.extend(n for n in self._extract_section_numbers(sid)
                           if n not in sec_nums)
        return self._classify_and_group(
            doc_ids, f"Rettskildeanalyse for tema: {label}", sec_nums)

    def analyze_documents(self, doc_ids: list[str],
                          context: str = "Egendefinert analyse") -> AnalysisResult:
        return self._classify_and_group(doc_ids, context)

def _invert_date(d: str) -> str:
    if not d: return "~"
    return "".join(chr(ord("9") - ord(c)) if c.isdigit() else c for c in d)
