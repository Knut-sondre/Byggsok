#!/usr/bin/env python3
"""
Eckhoff's legal methodology applied to Byggsok retrieval results.

Classifies retrieved documents by Eckhoff's seven legal source factors,
ranks them by weight hierarchy, detects coverage gaps and conflicts,
and outputs a structured analysis scaffold.

The output is a plain dict/JSON — no LLM dependency. Any consumer
(CLI, web API, LLM prompt builder) can use it directly.

Usage:
    from byggsok.hypergraph_query import HypergraphQuery
    from byggsok.methodology import EckhoffAnalysis

    hg = HypergraphQuery()
    analysis = EckhoffAnalysis(hg)

    # Analyze all sources for a specific law section
    result = analysis.analyze_section("19-2")

    # Analyze a specific theme
    result = analysis.analyze_theme("dispensasjon")

    # Analyze a custom set of documents
    result = analysis.analyze_documents(doc_ids, section_context="19-2")
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any

from byggsok.hypergraph_query import HypergraphQuery


# ── Eckhoff's seven legal source factors ──────────────────────────────

@dataclass(frozen=True)
class EckhoffFactor:
    """One of Eckhoff's seven legal source factors."""
    id: str
    rank: int           # 1 = highest (lovtekst)
    label_no: str       # Norwegian label
    binding: bool       # Legally binding?
    default_weight: float  # 0.0–1.0 baseline weight


FACTORS: dict[str, EckhoffFactor] = {
    "lovtekst": EckhoffFactor(
        id="lovtekst", rank=1,
        label_no="Lovtekst",
        binding=True, default_weight=1.0,
    ),
    "rettspraksis": EckhoffFactor(
        id="rettspraksis", rank=2,
        label_no="Rettspraksis",
        binding=False, default_weight=0.95,
    ),
    "forarbeider": EckhoffFactor(
        id="forarbeider", rank=3,
        label_no="Lovforarbeider",
        binding=False, default_weight=0.85,
    ),
    "forvaltningspraksis": EckhoffFactor(
        id="forvaltningspraksis", rank=4,
        label_no="Forvaltningspraksis",
        binding=False, default_weight=0.60,
    ),
    "privates_praksis": EckhoffFactor(
        id="privates_praksis", rank=5,
        label_no="Privates praksis",
        binding=False, default_weight=0.30,
    ),
    "juridisk_teori": EckhoffFactor(
        id="juridisk_teori", rank=6,
        label_no="Juridisk teori",
        binding=False, default_weight=0.20,
    ),
    "reelle_hensyn": EckhoffFactor(
        id="reelle_hensyn", rank=7,
        label_no="Reelle hensyn",
        binding=False, default_weight=0.40,
    ),
}


# ── Classification: document type → Eckhoff factor ───────────────────
#
# Finer-grained than the 7 factors: sub-categories within
# forvaltningspraksis have different practical weights in
# byggesaksretten.

@dataclass(frozen=True)
class SourceCategory:
    """A concrete source type mapped to an Eckhoff factor."""
    id: str
    factor: str         # Key into FACTORS
    label_no: str
    practical_weight: float  # Adjusted weight for byggesaksrett context


SOURCE_CATEGORIES: dict[str, SourceCategory] = {
    # Lovtekst
    "lov": SourceCategory("lov", "lovtekst", "Lov", 1.0),
    "forskrift": SourceCategory("forskrift", "lovtekst", "Forskrift", 0.95),

    # Rettspraksis
    "hoyesterett": SourceCategory("hoyesterett", "rettspraksis", "Høyesterett", 0.95),
    "lagmannsrett": SourceCategory("lagmannsrett", "rettspraksis", "Lagmannsrett", 0.60),

    # Forarbeider
    "prop_l": SourceCategory("prop_l", "forarbeider", "Proposisjon", 0.85),
    "nou": SourceCategory("nou", "forarbeider", "NOU", 0.75),
    "innstilling": SourceCategory("innstilling", "forarbeider", "Innstilling", 0.80),

    # Forvaltningspraksis (sub-categories with different practical weight)
    "departement": SourceCategory("departement", "forvaltningspraksis",
                                  "Departementets tolkningsuttalelse", 0.65),
    "sivilombudet": SourceCategory("sivilombudet", "forvaltningspraksis",
                                   "Sivilombudets uttalelse", 0.70),
    "dibk_veileder": SourceCategory("dibk_veileder", "forvaltningspraksis",
                                    "DiBK-veileder", 0.60),
    "rundskriv": SourceCategory("rundskriv", "forvaltningspraksis",
                                "Rundskriv", 0.55),
    "kommunal_praksis": SourceCategory("kommunal_praksis", "forvaltningspraksis",
                                       "Kommunal praksis", 0.30),

    # Juridisk teori
    "teori": SourceCategory("teori", "juridisk_teori", "Juridisk teori", 0.20),

    # Veiledning (mapped to forvaltningspraksis)
    "veiledning": SourceCategory("veiledning", "forvaltningspraksis",
                                 "Veiledning", 0.50),
}


def classify_document(doc: dict) -> SourceCategory:
    """Classify a hypergraph document node into a source category.

    Uses the node's `type` and `law_source` fields to determine
    which Eckhoff factor and sub-category it belongs to.
    """
    node_type = doc.get("type", "")
    law_source = doc.get("law_source", "")

    # Data tree nodes have explicit types
    if node_type == "law_text":
        return SOURCE_CATEGORIES["lov"]
    if node_type == "regulation_text":
        return SOURCE_CATEGORIES["forskrift"]
    if node_type == "preparatory_work":
        # Could distinguish prop_l vs nou from title/ID
        title = doc.get("label", "").lower()
        if "nou" in title:
            return SOURCE_CATEGORIES["nou"]
        if "innst" in title:
            return SOURCE_CATEGORIES["innstilling"]
        return SOURCE_CATEGORIES["prop_l"]
    if node_type == "circular":
        return SOURCE_CATEGORIES["rundskriv"]
    if node_type == "guidance":
        return SOURCE_CATEGORIES["dibk_veileder"]
    if node_type == "interpretation":
        return SOURCE_CATEGORIES["departement"]

    # Regular document nodes — classify by law_source
    if law_source == "sivilombudet":
        return SOURCE_CATEGORIES["sivilombudet"]
    if law_source in ("pbl", "sak10"):
        return SOURCE_CATEGORIES["departement"]
    if law_source == "data":
        return SOURCE_CATEGORIES["departement"]

    return SOURCE_CATEGORIES["departement"]


# ── Confidence grading ────────────────────────────────────────────────

@dataclass
class ConfidenceAssessment:
    """Confidence grade for a legal analysis."""
    grade: str          # A, B, C, D
    label_no: str       # Norwegian description
    rationale: str      # Why this grade


def _assess_confidence(
    factor_coverage: dict[str, list],
    has_conflicts: bool,
    has_binding_source: bool,
) -> ConfidenceAssessment:
    """Determine confidence grade based on source coverage and agreement.

    A = Clear statutory text, sources agree, case law supports
    B = Unclear text but clear preparatory works / consistent practice
    C = Sources diverge, discretionary judgment, incomplete material
    D = Silent text, no sources, purely legal-political question
    """
    has_lovtekst = bool(factor_coverage.get("lovtekst"))
    has_rettspraksis = bool(factor_coverage.get("rettspraksis"))
    has_forarbeider = bool(factor_coverage.get("forarbeider"))
    has_forvaltning = bool(factor_coverage.get("forvaltningspraksis"))

    filled_factors = sum(1 for v in factor_coverage.values() if v)

    # D: No sources at all
    if filled_factors == 0:
        return ConfidenceAssessment(
            "D", "Meget lav",
            "Mangelfullt rettskildemateriale",
        )

    # A: Lovtekst + forarbeider, sources agree
    if has_lovtekst and has_forarbeider and not has_conflicts:
        extra = ", Høyesterettspraksis foreligger" if has_rettspraksis else ""
        return ConfidenceAssessment(
            "A", "Høy",
            f"Lovtekst og forarbeider peker i samme retning{extra}",
        )

    # A-: Lovtekst + forarbeider, but some conflicts
    if has_lovtekst and has_forarbeider and has_conflicts:
        return ConfidenceAssessment(
            "B", "Middels",
            "Lovtekst og forarbeider foreligger, men nyere praksis "
            "kan ha endret rettstilstanden",
        )

    # C: Only one factor type and no binding source
    if filled_factors <= 1 and not has_lovtekst:
        return ConfidenceAssessment(
            "C", "Lav",
            "Begrenset rettskildemateriale — kun én type rettskilde",
        )

    # C: Conflicts without binding anchor
    if has_conflicts and not has_lovtekst:
        return ConfidenceAssessment(
            "C", "Lav",
            "Rettskilder trekker i ulike retninger uten klar lovtekst",
        )

    # B: Multiple factors or lovtekst without forarbeider
    if has_lovtekst:
        return ConfidenceAssessment(
            "B", "Middels",
            "Lovtekst foreligger, men forarbeider mangler",
        )

    if has_forarbeider or (has_forvaltning and filled_factors >= 2):
        return ConfidenceAssessment(
            "B", "Middels",
            "Klare forarbeider og/eller samsvarende forvaltningspraksis",
        )

    return ConfidenceAssessment(
        "B", "Middels",
        "Flere rettskilder, men uten full dekning",
    )


# ── Conflict detection ────────────────────────────────────────────────

@dataclass
class SourceConflict:
    """A detected conflict between two sources."""
    doc_a: str
    doc_b: str
    category_a: str
    category_b: str
    description: str


def _detect_temporal_supersession(sources: list[dict]) -> list[SourceConflict]:
    """Detect cases where a newer source may supersede an older one.

    Only flags conflicts when sources of DIFFERENT Eckhoff factor rank
    (e.g. forarbeider vs forvaltningspraksis) reference the same law
    section with significant time gaps, or when two sources within the
    same sub-category are far apart and one is likely outdated.

    Only checks the primary section (most referenced) to avoid noise.
    """
    conflicts = []

    # 1. Cross-factor conflicts: higher-rank source vs lower-rank on same section
    # Group by section across all factors
    by_section: dict[str, list[dict]] = {}
    for src in sources:
        for sec in src.get("sections", []):
            sec_id = sec["id"] if isinstance(sec, dict) else sec
            by_section.setdefault(sec_id, []).append(src)

    seen_pairs = set()
    for section, group in by_section.items():
        if len(group) < 2:
            continue
        # Find sources from different factor ranks
        factors_present = {}
        for s in group:
            factor = s["category"].factor
            rank = FACTORS[factor].rank
            date = s["doc"].get("date") or s["doc"].get("year") or ""
            existing = factors_present.get(factor)
            # Keep newest per factor
            if not existing or date > existing[1]:
                factors_present[factor] = (s, date)

        # Only flag when a higher-rank source is OLDER than a lower-rank one
        factor_list = sorted(factors_present.items(), key=lambda x: FACTORS[x[0]].rank)
        for i, (f1, (s1, d1)) in enumerate(factor_list):
            for f2, (s2, d2) in factor_list[i + 1:]:
                if not d1 or not d2:
                    continue
                if not d1[:4].isdigit() or not d2[:4].isdigit():
                    continue
                y1, y2 = int(d1[:4]), int(d2[:4])
                # Flag if lower-rank source is significantly newer
                if y2 - y1 >= 10:
                    pair_key = (s1["doc"].get("id", ""), s2["doc"].get("id", ""))
                    if pair_key not in seen_pairs:
                        seen_pairs.add(pair_key)
                        conflicts.append(SourceConflict(
                            doc_a=s1["doc"].get("id", "?"),
                            doc_b=s2["doc"].get("id", "?"),
                            category_a=s1["category"].id,
                            category_b=s2["category"].id,
                            description=(
                                f"{FACTORS[f1].label_no} ({d1[:4]}) vs. "
                                f"{FACTORS[f2].label_no} ({d2[:4]}) "
                                f"om {section} — vurder om nyere praksis "
                                f"har endret rettstilstanden."
                            ),
                        ))

    return conflicts


# ── Main analysis class ───────────────────────────────────────────────

@dataclass
class ClassifiedSource:
    """A document classified with its Eckhoff metadata."""
    doc_id: str
    label: str
    date: str
    category: SourceCategory
    factor: EckhoffFactor
    sections: list[dict]
    practical_weight: float


@dataclass
class FactorGroup:
    """All sources within one Eckhoff factor."""
    factor: EckhoffFactor
    sources: list[ClassifiedSource]
    coverage: str  # "present" | "missing"


@dataclass
class AnalysisResult:
    """Complete Eckhoff analysis scaffold."""
    context: str                        # What was analyzed (section, theme, etc.)
    factors: dict[str, FactorGroup]     # Keyed by factor ID
    confidence: ConfidenceAssessment
    conflicts: list[SourceConflict]
    gaps: list[str]                     # Factor IDs without sources
    total_sources: int
    methodology_note: str               # Short description of method applied

    def to_dict(self) -> dict[str, Any]:
        """Convert to a plain dict suitable for JSON serialization."""
        return {
            "context": self.context,
            "factors": {
                fid: {
                    "rank": fg.factor.rank,
                    "label": fg.factor.label_no,
                    "binding": fg.factor.binding,
                    "coverage": fg.coverage,
                    "sources": [
                        {
                            "doc_id": s.doc_id,
                            "label": s.label,
                            "date": s.date,
                            "source_type": s.category.label_no,
                            "practical_weight": s.practical_weight,
                        }
                        for s in fg.sources
                    ],
                }
                for fid, fg in self.factors.items()
            },
            "confidence": {
                "grade": self.confidence.grade,
                "label": self.confidence.label_no,
                "rationale": self.confidence.rationale,
            },
            "conflicts": [
                {
                    "doc_a": c.doc_a,
                    "doc_b": c.doc_b,
                    "description": c.description,
                }
                for c in self.conflicts
            ],
            "gaps": self.gaps,
            "total_sources": self.total_sources,
            "methodology_note": self.methodology_note,
        }


class EckhoffAnalysis:
    """Applies Eckhoff's legal methodology to hypergraph query results.

    Transforms raw retrieval results into a structured analysis
    scaffold organized by legal source factor hierarchy.
    """

    def __init__(self, hg: HypergraphQuery):
        self._hg = hg

    def _classify_and_group(
        self,
        doc_ids: list[str],
        context: str,
    ) -> AnalysisResult:
        """Core method: classify documents and build analysis scaffold."""
        classified: list[ClassifiedSource] = []

        for doc_id in doc_ids:
            doc = self._hg.lookup_document(doc_id)
            if not doc:
                continue
            raw_node = self._hg.node(doc_id)
            if not raw_node:
                continue

            category = classify_document(raw_node)
            factor = FACTORS[category.factor]
            sections = doc.get("sections", [])

            classified.append(ClassifiedSource(
                doc_id=doc_id,
                label=raw_node.get("label", doc_id),
                date=raw_node.get("date") or raw_node.get("year") or "",
                category=category,
                factor=factor,
                sections=sections,
                practical_weight=category.practical_weight,
            ))

        # Group by factor
        factor_groups: dict[str, FactorGroup] = {}
        for factor_id, factor in sorted(FACTORS.items(), key=lambda x: x[1].rank):
            sources = sorted(
                [s for s in classified if s.factor.id == factor_id],
                key=lambda s: (-s.practical_weight, s.date),
                reverse=False,
            )
            # Within each factor: sort by weight desc, then date desc
            sources.sort(key=lambda s: (-s.practical_weight, s.date or ""), reverse=False)
            # Actually: highest weight first, then newest first
            sources.sort(key=lambda s: (-s.practical_weight, -(hash(s.date) if s.date else 0)))
            # Simpler: just sort by weight desc, then date desc (string comparison works for ISO dates)
            sources.sort(key=lambda s: (-s.practical_weight, s.date or "0000"), reverse=False)
            # Reverse date so newest first within same weight
            sources.sort(key=lambda s: (-s.practical_weight, "~" if not s.date else s.date), reverse=False)
            # Final: for same weight, newer dates should come first = reverse date sort
            sources = sorted(
                [s for s in classified if s.factor.id == factor_id],
                key=lambda s: (-s.practical_weight, _invert_date(s.date)),
            )

            factor_groups[factor_id] = FactorGroup(
                factor=factor,
                sources=sources,
                coverage="present" if sources else "missing",
            )

        # Detect conflicts
        source_dicts = [
            {"doc": self._hg.node(s.doc_id) or {}, "category": s.category,
             "sections": s.sections}
            for s in classified
        ]
        conflicts = _detect_temporal_supersession(source_dicts)

        # Coverage gaps
        gaps = [fid for fid, fg in factor_groups.items() if fg.coverage == "missing"]

        # Confidence
        factor_coverage = {
            fid: fg.sources for fid, fg in factor_groups.items()
        }
        has_binding = any(s.factor.binding for s in classified)
        confidence = _assess_confidence(factor_coverage, bool(conflicts), has_binding)

        return AnalysisResult(
            context=context,
            factors=factor_groups,
            confidence=confidence,
            conflicts=conflicts,
            gaps=gaps,
            total_sources=len(classified),
            methodology_note=(
                "Analyse basert på Eckhoffs rettskildelære. "
                "Kilder er klassifisert etter de syv rettskildefaktorene "
                "og vektet etter rettskildemessig hierarki tilpasset "
                "byggesaksrettens kontekst."
            ),
        )

    def analyze_section(self, section: str) -> AnalysisResult:
        """Analyze all sources for a law section through Eckhoff's framework.

        Retrieves all documents referencing the section, plus any
        data-tree documents (law texts, preparatory works) that
        cover the section.
        """
        section_data = self._hg.lookup_section(section)
        if not section_data:
            return self._classify_and_group([], f"§ {section} (ingen treff)")

        doc_ids = [d["id"] for d in section_data.get("documents", [])]

        # Also search data-tree documents that reference this section
        section_id = section_data["id"]
        for edge in self._hg._edges_by_section.get(section_id, []):
            doc_id = edge["document"]
            if doc_id not in doc_ids:
                doc_ids.append(doc_id)

        return self._classify_and_group(
            doc_ids,
            f"Rettskildeanalyse for {section_data.get('label', section)}",
        )

    def analyze_theme(self, theme: str) -> AnalysisResult:
        """Analyze all sources for a theme through Eckhoff's framework.

        Enriches theme-tagged documents with higher-rank sources
        (law texts, preparatory works) found via shared law sections.
        This ensures the analysis includes the full Eckhoff hierarchy,
        not just the forvaltningspraksis that themes typically tag.
        """
        docs = self._hg.documents_for_theme(theme)
        doc_ids = [d["id"] for d in docs]

        # Find all law sections referenced by theme documents
        theme_data = self._hg.lookup_theme(theme)
        label = theme_data["label"] if theme_data else theme

        # Enrich: find data-tree documents (lovtekst, forarbeider, etc.)
        # that reference the same sections as theme documents
        section_ids = set()
        if theme_data:
            for sec in theme_data.get("sections", []):
                sec_id = sec["id"] if isinstance(sec, dict) else sec
                section_ids.add(sec_id)

        for sec_id in section_ids:
            for edge in self._hg._edges_by_section.get(sec_id, []):
                enrich_id = edge["document"]
                if enrich_id not in doc_ids:
                    node = self._hg.node(enrich_id)
                    if node and node.get("type") in (
                        "law_text", "regulation_text", "preparatory_work",
                        "circular", "interpretation", "guidance",
                    ):
                        doc_ids.append(enrich_id)

        return self._classify_and_group(
            doc_ids,
            f"Rettskildeanalyse for tema: {label}",
        )

    def analyze_documents(
        self,
        doc_ids: list[str],
        context: str = "Egendefinert analyse",
    ) -> AnalysisResult:
        """Analyze a custom set of documents through Eckhoff's framework."""
        return self._classify_and_group(doc_ids, context)


def _invert_date(date_str: str) -> str:
    """Invert a date string for descending sort (newest first).

    Turns "2024-06-15" into a string that sorts in reverse.
    """
    if not date_str:
        return "~"  # Sorts after all real dates
    return "".join(chr(ord("9") - ord(c)) if c.isdigit() else c for c in date_str)
