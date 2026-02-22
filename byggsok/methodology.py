#!/usr/bin/env python3
"""
Eckhoff's legal methodology applied to Byggsok retrieval results.

Classifies retrieved documents by Eckhoff's seven legal source factors,
ranks them by weight hierarchy, detects coverage gaps and conflicts,
applies the full six-step decision algorithm, and outputs a structured
analysis scaffold.

Covers:
- Seven legal source factors with weight hierarchy
- Discretion type classification (rettsanvendelsesskjønn vs. fritt skjønn)
- Legalitetsprinsippet (Grl. § 113) detection for inngrepshjemler
- Interpretation result types (presiserende, utvidende, innskrenkende,
  analogisk, antitetisk)
- Collision principles (lex superior, lex specialis, lex posterior)
- Temporal supersession detection
- Six-step decision algorithm scaffold
- Confidence grading (A–D)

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
    result = analysis.analyze_documents(doc_ids, context="19-2")
"""

from __future__ import annotations

from dataclasses import dataclass, field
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


# ── Skjønnstype: discretion type for known sections ──────────────────
#
# In byggesaksretten, whether a provision grants fritt skjønn
# ("kan"-skjønn) or rettsanvendelsesskjønn has profound consequences
# for how strictly courts will review municipal decisions.
#
# - Rettsanvendelsesskjønn: the legal conditions (vilkår) are subject
#   to full judicial review. The court decides if the conditions are met.
# - Fritt skjønn: the authority "can" grant/deny — courts only review
#   for abuse of discretion, not the merits of the decision.
# - Blandet: the provision has both — vilkår that are reviewable AND
#   a discretionary element ("kan") once vilkår are met.

@dataclass(frozen=True)
class DiscretionMeta:
    """Discretion type metadata for a law section."""
    type: str                # "rettsanvendelsesskjonn" | "fritt_skjonn" | "blandet"
    label_no: str            # Norwegian description
    signal_words: list[str]  # Words in the provision that indicate this type
    review_intensity: str    # "full" | "begrenset" | "misbrukskontroll"
    guidance: str            # Short guidance for the interpreter


# Known sections with classified discretion type.
# Key: section number (e.g. "19-2"), not full node ID.
DISCRETION_BY_SECTION: dict[str, DiscretionMeta] = {
    # § 19-2: Dispensasjon — blandet (vilkår + "kan")
    "19-2": DiscretionMeta(
        type="blandet",
        label_no="Blandet skjønn (vilkår + kan)",
        signal_words=["kan", "ikke vesentlig tilsidesatt", "fordelene ved å gi dispensasjon"],
        review_intensity="full",
        guidance=(
            "Andre ledd vilkår (hensynene bak bestemmelsen ikke vesentlig "
            "tilsidesettes, fordelene ved å gi dispensasjon er klart større "
            "enn ulempene) er rettsanvendelsesskjønn — full domstolskontroll. "
            "Første ledd 'kan' er fritt skjønn — bare misbrukskontroll."
        ),
    ),
    # § 20-1: Søknadsplikt — rettsanvendelsesskjønn
    "20-1": DiscretionMeta(
        type="rettsanvendelsesskjonn",
        label_no="Rettsanvendelsesskjønn",
        signal_words=["skal"],
        review_intensity="full",
        guidance=(
            "Spørsmålet om et tiltak er søknadspliktig er "
            "rettsanvendelsesskjønn — full domstolsprøving."
        ),
    ),
    # § 20-5: Unntak fra søknadsplikt
    "20-5": DiscretionMeta(
        type="rettsanvendelsesskjonn",
        label_no="Rettsanvendelsesskjønn",
        signal_words=["er unntatt"],
        review_intensity="full",
        guidance=(
            "Om tiltaket faller innenfor unntaket er "
            "rettsanvendelsesskjønn. Vilkårene i bokstav a–e vurderes objektivt."
        ),
    ),
    # § 29-4: Byggverkets plassering, høyde og avstand
    "29-4": DiscretionMeta(
        type="blandet",
        label_no="Blandet skjønn (vilkår + godkjenne)",
        signal_words=["kan", "godkjenne"],
        review_intensity="full",
        guidance=(
            "Avstandskravet (4 meter) er rettsanvendelsesskjønn. "
            "Kommunens adgang til å 'godkjenne' nærmere plassering "
            "er fritt skjønn, men bundet av formålene i bestemmelsen."
        ),
    ),
    # § 32-1: Ulovlighetsoppfølging — fritt skjønn (om det skal forfølges)
    "32-1": DiscretionMeta(
        type="fritt_skjonn",
        label_no="Fritt skjønn",
        signal_words=["kan"],
        review_intensity="misbrukskontroll",
        guidance=(
            "Kommunen 'kan' forfølge ulovligheter — fritt skjønn om "
            "prioritering. Men dersom kommunen beslutter å forfølge, "
            "er reaksjonsvalget bundet av forholdsmessighet."
        ),
    ),
    # § 32-3: Pålegg om retting
    "32-3": DiscretionMeta(
        type="blandet",
        label_no="Blandet skjønn",
        signal_words=["kan", "pålegge"],
        review_intensity="full",
        guidance=(
            "Vilkåret 'i strid med bestemmelser' er rettsanvendelsesskjønn. "
            "Valget av reaksjon er fritt skjønn, men bundet av "
            "forholdsmessighetsprinsippet."
        ),
    ),
    # § 32-8: Overtredelsesgebyr
    "32-8": DiscretionMeta(
        type="blandet",
        label_no="Blandet skjønn",
        signal_words=["kan", "ilegges"],
        review_intensity="full",
        guidance=(
            "Vilkårene for ileggelse er rettsanvendelsesskjønn. "
            "Utmålingen av gebyret er fritt skjønn innenfor lovens rammer. "
            "NB: Legalitetsprinsippet setter strenge krav til hjemmelen."
        ),
    ),
    # § 21-4: Behandling av søknad — rettsanvendelsesskjønn
    "21-4": DiscretionMeta(
        type="rettsanvendelsesskjonn",
        label_no="Rettsanvendelsesskjønn",
        signal_words=["skal"],
        review_intensity="full",
        guidance=(
            "Kommunen 'skal' gi tillatelse når vilkårene er oppfylt. "
            "Ingen rom for fritt skjønn — rettsanvendelsesskjønn."
        ),
    ),
    # § 12-4: Rettsvirkning av reguleringsplan
    "12-4": DiscretionMeta(
        type="rettsanvendelsesskjonn",
        label_no="Rettsanvendelsesskjønn",
        signal_words=["i samsvar med"],
        review_intensity="full",
        guidance=(
            "Om et tiltak er 'i samsvar med' planen er "
            "rettsanvendelsesskjønn — full prøving."
        ),
    ),
    # § 1-8: Forbud mot tiltak mv. langs sjø og vassdrag
    "1-8": DiscretionMeta(
        type="rettsanvendelsesskjonn",
        label_no="Rettsanvendelsesskjønn",
        signal_words=["forbud", "skal ikke"],
        review_intensity="full",
        guidance=(
            "Byggeforbudet i 100-metersbeltet er rettsanvendelsesskjønn. "
            "Dispensasjon etter § 19-2 krever at vilkårene er oppfylt."
        ),
    ),
}


# ── Legalitetsprinsippet: inngrepshjemler ─────────────────────────────
#
# Grunnloven § 113: "Myndighetenes inngrep overfor den enkelte må ha
# grunnlag i lov." Sections involving inngrep (enforcement, sanctions,
# restrictions on property rights) must be interpreted strictly.
# In cases of doubt, the interpretation favoring the citizen prevails.
#
# Consequences for interpretation:
# - Inngrepshjemler tolkes strengt (ordlyden setter yttergrensen)
# - Ved tolkningstvil: borgervennlig tolkning
# - Uklare planbestemmelser ≠ tilstrekkelig avslagsgrunnlag
# - Forskriftshjemler kan ikke tolkes utvidende

@dataclass(frozen=True)
class LegalitetsprinsippMeta:
    """Legalitetsprinsippet metadata for a section."""
    is_inngrepshjemmel: bool
    severity: str           # "streng" | "moderat" | "lav"
    description: str
    interpretation_rule: str  # How this constrains interpretation


# Sections where legalitetsprinsippet is especially relevant.
# Inngrepshjemler: sanctions, enforcement, prohibitions, restrictions.
LEGALITET_BY_SECTION: dict[str, LegalitetsprinsippMeta] = {
    "32-1": LegalitetsprinsippMeta(
        is_inngrepshjemmel=True, severity="streng",
        description="Ulovlighetsoppfølging — pålegg og sanksjoner",
        interpretation_rule="Hjemmelen tolkes strengt. Tvil om vilkårene er oppfylt går i den enkeltes favør.",
    ),
    "32-2": LegalitetsprinsippMeta(
        is_inngrepshjemmel=True, severity="streng",
        description="Forhåndsvarsel om pålegg",
        interpretation_rule="Saksbehandlingsregler som verner borgeren — tolkes til borgerens fordel.",
    ),
    "32-3": LegalitetsprinsippMeta(
        is_inngrepshjemmel=True, severity="streng",
        description="Pålegg om retting og stans",
        interpretation_rule="Vilkåret 'i strid med' tolkes strengt. Tvil om strid → ikke pålegg.",
    ),
    "32-4": LegalitetsprinsippMeta(
        is_inngrepshjemmel=True, severity="streng",
        description="Forelegg om plikt til å etterkomme pålegg",
        interpretation_rule="Inngrep i eiendomsretten — strengt hjemmelskrav.",
    ),
    "32-5": LegalitetsprinsippMeta(
        is_inngrepshjemmel=True, severity="streng",
        description="Tvangsmulkt",
        interpretation_rule="Økonomisk sanksjon — strengt legalitetskrav. Forholdsmessighet.",
    ),
    "32-8": LegalitetsprinsippMeta(
        is_inngrepshjemmel=True, severity="streng",
        description="Overtredelsesgebyr",
        interpretation_rule=(
            "Pønalt preg — tolkes som straff etter EMK art. 6. "
            "Strengt legalitetskrav, uskyldspresumpsjon."
        ),
    ),
    "32-9": LegalitetsprinsippMeta(
        is_inngrepshjemmel=True, severity="streng",
        description="Straff",
        interpretation_rule="Grunnloven § 96 — strengeste legalitetskrav. Ingen analogi.",
    ),
    "32-10": LegalitetsprinsippMeta(
        is_inngrepshjemmel=True, severity="streng",
        description="Samordning av sanksjoner",
        interpretation_rule="Vern mot dobbeltstraff — EMK P7 art. 4.",
    ),
    "1-8": LegalitetsprinsippMeta(
        is_inngrepshjemmel=True, severity="moderat",
        description="Byggeforbudet i strandsonen",
        interpretation_rule="Generelt forbud — inngrep i eiendomsretten. Tolkes i lys av formålet.",
    ),
    "28-1": LegalitetsprinsippMeta(
        is_inngrepshjemmel=True, severity="moderat",
        description="Byggegrunn og miljøforhold",
        interpretation_rule="Avslag er inngrep — krav om klar hjemmel for nektelse.",
    ),
    "29-4": LegalitetsprinsippMeta(
        is_inngrepshjemmel=False, severity="lav",
        description="Avstandskrav — begrenser plassering men ikke byggeretten som sådan",
        interpretation_rule="Avstandskravet er objektive vilkår, ikke inngrepshjemmel i seg selv.",
    ),
}


# ── Tolkningsresultater ───────────────────────────────────────────────
#
# Eckhoff's five interpretation outcomes, plus collision principles.
# These are attached to the analysis output so that consumers (LLM or
# human) know which interpretation methods are available/relevant.

@dataclass(frozen=True)
class InterpretationType:
    """A type of legal interpretation result."""
    id: str
    label_no: str
    description: str
    when_applicable: str    # When this interpretation method is used


INTERPRETATION_TYPES: dict[str, InterpretationType] = {
    "presiserende": InterpretationType(
        id="presiserende",
        label_no="Presiserende tolkning",
        description="Ordlyden er klar og andre rettskilder bekrefter den",
        when_applicable="Lovteksten gir et klart svar som støttes av forarbeider og praksis",
    ),
    "utvidende": InterpretationType(
        id="utvidende",
        label_no="Utvidende tolkning",
        description="Bestemmelsen anvendes på tilfeller utenfor ordlydens kjerne",
        when_applicable=(
            "Formålet tilsier at bestemmelsen dekker tilfellet, "
            "selv om ordlyden ikke direkte omfatter det. "
            "NB: Ikke tillatt for inngrepshjemler (legalitetsprinsippet)."
        ),
    ),
    "innskrenkende": InterpretationType(
        id="innskrenkende",
        label_no="Innskrenkende tolkning",
        description="Ordlyden begrenses — noen tilfeller som språklig omfattes, utelukkes",
        when_applicable=(
            "Forarbeider, formål eller reelle hensyn tilsier at bestemmelsen "
            "ikke var ment å ramme dette tilfellet."
        ),
    ),
    "analogisk": InterpretationType(
        id="analogisk",
        label_no="Analogisk anvendelse",
        description="Bestemmelsen anvendes analogisk på et tilfelle den ikke direkte gjelder",
        when_applicable=(
            "Tilfellet har så sterke likheter med det regulerte tilfellet "
            "at det ville være urimelig å ikke la regelen gjelde. "
            "NB: Ikke tillatt for inngrepshjemler."
        ),
    ),
    "antitetisk": InterpretationType(
        id="antitetisk",
        label_no="Antitetisk tolkning (e contrario)",
        description="Motsetningsslutning — fordi lovgiver regulerte A men ikke B, er B utelukket",
        when_applicable=(
            "Bestemmelsen er uttømmende oppregning, eller lovgiverviljen "
            "tilsier at utelatelsen er bevisst."
        ),
    ),
}


# ── Collision principles ──────────────────────────────────────────────
#
# When legal norms conflict, these principles determine which prevails.

@dataclass(frozen=True)
class CollisionPrinciple:
    """A principle for resolving conflicts between legal norms."""
    id: str
    label_no: str
    latin: str
    description: str
    applies_when: str


COLLISION_PRINCIPLES: dict[str, CollisionPrinciple] = {
    "lex_superior": CollisionPrinciple(
        id="lex_superior",
        label_no="Trinnhøydeprinsippet",
        latin="Lex superior derogat legi inferiori",
        description="Normen av høyere rang går foran",
        applies_when=(
            "Forskrift strider mot lov, eller kommunal regulering "
            "strider mot nasjonal lovgivning. "
            "Hierarki: Grunnlov > lov > forskrift > planbestemmelse > vedtak."
        ),
    ),
    "lex_specialis": CollisionPrinciple(
        id="lex_specialis",
        label_no="Spesialitetsprinsippet",
        latin="Lex specialis derogat legi generali",
        description="Den spesielle regelen går foran den generelle",
        applies_when=(
            "En særbestemmelse regulerer tilfellet mer presist enn "
            "en generell bestemmelse. F.eks. SAK10 § 4-1 (unntak) "
            "er lex specialis til pbl § 20-1 (søknadsplikt)."
        ),
    ),
    "lex_posterior": CollisionPrinciple(
        id="lex_posterior",
        label_no="Nyere-lov-prinsippet",
        latin="Lex posterior derogat legi priori",
        description="Den nyere regelen går foran den eldre",
        applies_when=(
            "To bestemmelser av samme rang motstrir hverandre, "
            "og den nyere lovgiverviljen antas å ha tatt stilling "
            "til konflikten. Svakere enn lex superior og lex specialis."
        ),
    ),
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


# ── Normative level classification (for lex superior) ─────────────────

# Hierarchy: Grunnlov (5) > lov (4) > forskrift (3) > planbestemmelse (2) > vedtak (1)
NORMATIVE_LEVEL: dict[str, int] = {
    "lov": 4,
    "forskrift": 3,
    "hoyesterett": 4,       # Interprets at law level
    "lagmannsrett": 3,
    "prop_l": 4,            # Informs law-level intent
    "nou": 4,
    "innstilling": 4,
    "departement": 3,       # Interprets at regulation level
    "sivilombudet": 3,
    "dibk_veileder": 2,
    "rundskriv": 2,
    "kommunal_praksis": 1,
    "teori": 0,             # No normative level
    "veiledning": 1,
}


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
class CollisionFlag:
    """A detected collision between normative sources."""
    principle: str          # Key into COLLISION_PRINCIPLES
    source_a: str           # Doc ID or label of higher-priority source
    source_b: str           # Doc ID or label of lower-priority source
    description: str        # Human-readable explanation


@dataclass
class AlgorithmStep:
    """One step of Eckhoff's six-step decision algorithm."""
    step: int               # 1–6
    label_no: str           # Norwegian label for this step
    status: str             # "completed" | "needs_human" | "not_applicable"
    content: dict[str, Any]  # Step-specific structured data
    guidance: str           # Instructions for the interpreter


@dataclass
class AnalysisResult:
    """Complete Eckhoff analysis scaffold with full methodology."""
    context: str                        # What was analyzed (section, theme, etc.)
    factors: dict[str, FactorGroup]     # Keyed by factor ID
    confidence: ConfidenceAssessment
    conflicts: list[SourceConflict]
    collisions: list[CollisionFlag]     # Normative collision flags
    gaps: list[str]                     # Factor IDs without sources
    total_sources: int
    methodology_note: str               # Short description of method applied

    # New fields from the full Eckhoff methodology
    algorithm_steps: list[AlgorithmStep]        # 6-step decision scaffold
    discretion: DiscretionMeta | None           # Skjønnstype if known
    legalitet: LegalitetsprinsippMeta | None    # Legalitetsprinsippet if relevant
    available_interpretations: list[str]        # Keys into INTERPRETATION_TYPES
    flagging: list[str]                         # Warning flags for the interpreter

    def to_dict(self) -> dict[str, Any]:
        """Convert to a plain dict suitable for JSON serialization."""
        result: dict[str, Any] = {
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
            "collisions": [
                {
                    "principle": c.principle,
                    "principle_label": COLLISION_PRINCIPLES[c.principle].label_no,
                    "principle_latin": COLLISION_PRINCIPLES[c.principle].latin,
                    "source_a": c.source_a,
                    "source_b": c.source_b,
                    "description": c.description,
                }
                for c in self.collisions
            ],
            "gaps": self.gaps,
            "total_sources": self.total_sources,
            "methodology_note": self.methodology_note,
            "algorithm": [
                {
                    "step": step.step,
                    "label": step.label_no,
                    "status": step.status,
                    "content": step.content,
                    "guidance": step.guidance,
                }
                for step in self.algorithm_steps
            ],
            "available_interpretations": [
                {
                    "id": iid,
                    "label": INTERPRETATION_TYPES[iid].label_no,
                    "description": INTERPRETATION_TYPES[iid].description,
                    "when_applicable": INTERPRETATION_TYPES[iid].when_applicable,
                }
                for iid in self.available_interpretations
            ],
            "flagging": self.flagging,
        }

        if self.discretion:
            result["discretion"] = {
                "type": self.discretion.type,
                "label": self.discretion.label_no,
                "signal_words": list(self.discretion.signal_words),
                "review_intensity": self.discretion.review_intensity,
                "guidance": self.discretion.guidance,
            }

        if self.legalitet:
            result["legalitetsprinsippet"] = {
                "is_inngrepshjemmel": self.legalitet.is_inngrepshjemmel,
                "severity": self.legalitet.severity,
                "description": self.legalitet.description,
                "interpretation_rule": self.legalitet.interpretation_rule,
            }

        return result


# ── Collision detection (lex superior / specialis / posterior) ────────

def _detect_collisions(classified: list[ClassifiedSource]) -> list[CollisionFlag]:
    """Detect normative-level collisions between sources.

    Flags cases where sources at different normative levels may conflict:
    - Lex superior: lower-rank norm contradicts higher-rank norm
    - Lex posterior: same-rank norms from different time periods
    """
    collisions: list[CollisionFlag] = []

    # Group by normative level
    by_level: dict[int, list[ClassifiedSource]] = {}
    for src in classified:
        level = NORMATIVE_LEVEL.get(src.category.id, 0)
        by_level.setdefault(level, []).append(src)

    levels = sorted(by_level.keys(), reverse=True)

    # Lex superior: flag if lower-level sources exist without higher-level anchor
    for i, high_level in enumerate(levels):
        for low_level in levels[i + 1:]:
            if high_level - low_level >= 2:
                for low_src in by_level[low_level]:
                    collisions.append(CollisionFlag(
                        principle="lex_superior",
                        source_a=f"Nivå {high_level} ({by_level[high_level][0].category.label_no})",
                        source_b=low_src.label,
                        description=(
                            f"{low_src.category.label_no} (nivå {low_level}) "
                            f"bør verifiseres mot overordnet rettskilde "
                            f"(nivå {high_level}). Trinnhøydeprinsippet: "
                            f"normen av høyere rang går foran ved motstrid."
                        ),
                    ))
                break  # Only flag the largest gap

    # Lex posterior: same-level sources with large time gaps
    for level, sources in by_level.items():
        if len(sources) < 2:
            continue
        dated = [(s, s.date[:4]) for s in sources if s.date and s.date[:4].isdigit()]
        if len(dated) < 2:
            continue
        dated.sort(key=lambda x: x[1])
        oldest, oldest_year = dated[0]
        newest, newest_year = dated[-1]
        if int(newest_year) - int(oldest_year) >= 15:
            collisions.append(CollisionFlag(
                principle="lex_posterior",
                source_a=newest.label,
                source_b=oldest.label,
                description=(
                    f"Samme nivå ({level}): {newest.category.label_no} "
                    f"({newest_year}) vs. {oldest.category.label_no} "
                    f"({oldest_year}) — nyere kilde kan ha endret "
                    f"rettstilstanden (lex posterior)."
                ),
            ))

    return collisions


# ── Six-step decision algorithm ───────────────────────────────────────

def _build_algorithm_steps(
    section_ids: list[str],
    factor_groups: dict[str, FactorGroup],
    classified: list[ClassifiedSource],
    conflicts: list[SourceConflict],
    collisions: list[CollisionFlag],
    confidence: ConfidenceAssessment,
    discretion: DiscretionMeta | None,
    legalitet: LegalitetsprinsippMeta | None,
) -> list[AlgorithmStep]:
    """Build the six-step Eckhoff decision algorithm scaffold.

    Steps:
    1. Analyser ordlyden (klar/uklar/taus)
    2. Kartlegg rettskilder (sources by factor)
    3. Foreta slutning fra hver rettskilde (direction per source)
    4. Vurder vekt og motstrid (weight + conflict assessment)
    5. Harmoniser og konkluder (collision principles + legalitet)
    6. Angi konfidensgrad (confidence grading)
    """
    steps: list[AlgorithmStep] = []

    # ── Step 1: Analyser ordlyden ──
    has_lovtekst = bool(factor_groups.get("lovtekst", FactorGroup(
        factor=FACTORS["lovtekst"], sources=[], coverage="missing",
    )).sources)

    step1_content: dict[str, Any] = {
        "lovtekst_present": has_lovtekst,
        "sections_analyzed": section_ids,
    }
    if discretion:
        step1_content["signal_words"] = list(discretion.signal_words)
        step1_content["discretion_type"] = discretion.type

    step1_guidance = (
        "Fastslå om ordlyden gir et klart, uklart eller taust svar. "
        "Se etter signalord: 'skal' (plikt), 'kan' (fritt skjønn), "
        "'må' (krav). Ved klar ordlyd: presiserende tolkning er "
        "utgangspunktet."
    )
    if legalitet and legalitet.is_inngrepshjemmel:
        step1_guidance += (
            " NB: Inngrepshjemmel — ordlyden setter yttergrensen "
            "for tolkningen (legalitetsprinsippet)."
        )

    steps.append(AlgorithmStep(
        step=1,
        label_no="Analyser ordlyden",
        status="needs_human" if has_lovtekst else "not_applicable",
        content=step1_content,
        guidance=step1_guidance,
    ))

    # ── Step 2: Kartlegg rettskilder ──
    factor_summary = {}
    for fid, fg in factor_groups.items():
        factor_summary[fid] = {
            "count": len(fg.sources),
            "coverage": fg.coverage,
            "top_source": fg.sources[0].label if fg.sources else None,
        }

    steps.append(AlgorithmStep(
        step=2,
        label_no="Kartlegg rettskilder",
        status="completed",
        content={
            "factors_with_sources": sum(
                1 for fg in factor_groups.values() if fg.coverage == "present"
            ),
            "total_sources": sum(len(fg.sources) for fg in factor_groups.values()),
            "factor_summary": factor_summary,
        },
        guidance=(
            "Rettskildebildet er kartlagt automatisk. "
            "Se 'factors' for fullstendig oversikt over kilder "
            "gruppert etter Eckhoffs syv rettskildefaktorer."
        ),
    ))

    # ── Step 3: Foreta slutning fra hver rettskilde ──
    # This step requires human/LLM reasoning — we provide the scaffold
    inference_prompts = []
    for fid, fg in factor_groups.items():
        if not fg.sources:
            continue
        inference_prompts.append({
            "factor": fg.factor.label_no,
            "prompt": (
                f"Hvilken retning trekker {fg.factor.label_no.lower()}? "
                f"({len(fg.sources)} kilder tilgjengelig)"
            ),
            "source_labels": [s.label for s in fg.sources[:3]],
        })

    steps.append(AlgorithmStep(
        step=3,
        label_no="Foreta slutning fra hver rettskilde",
        status="needs_human",
        content={"inference_prompts": inference_prompts},
        guidance=(
            "For hver rettskildefaktor med dekning: bestem hvilken "
            "retning kilden trekker. Formuler slutningen som: "
            "'[Faktor] trekker i retning [konklusjon] fordi [begrunnelse]'. "
            "Merk eventuelle forbehold eller nyanser."
        ),
    ))

    # ── Step 4: Vurder vekt og motstrid ──
    step4_content: dict[str, Any] = {
        "temporal_conflicts": len(conflicts),
        "normative_collisions": len(collisions),
        "conflict_descriptions": [c.description for c in conflicts],
        "collision_descriptions": [c.description for c in collisions],
    }
    if discretion:
        step4_content["discretion_type"] = discretion.type
        step4_content["review_intensity"] = discretion.review_intensity

    step4_guidance = (
        "Vurder den relative vekten av hver rettskilde. "
        "Hovedregel: lovtekst > rettspraksis > forarbeider > "
        "forvaltningspraksis. Men: nyere praksis kan modifisere "
        "eldre forarbeider."
    )
    if conflicts or collisions:
        step4_guidance += (
            f" Det er påvist {len(conflicts)} temporale konflikter "
            f"og {len(collisions)} normative kollisjoner — "
            f"disse må håndteres eksplisitt."
        )

    steps.append(AlgorithmStep(
        step=4,
        label_no="Vurder vekt og motstrid",
        status="needs_human" if (conflicts or collisions) else "completed",
        content=step4_content,
        guidance=step4_guidance,
    ))

    # ── Step 5: Harmoniser og konkluder ──
    step5_content: dict[str, Any] = {
        "collision_principles_available": list(COLLISION_PRINCIPLES.keys()),
    }
    if legalitet:
        step5_content["legalitetsprinsippet"] = {
            "is_inngrepshjemmel": legalitet.is_inngrepshjemmel,
            "severity": legalitet.severity,
            "interpretation_rule": legalitet.interpretation_rule,
        }
    if discretion:
        step5_content["skjonnstype"] = {
            "type": discretion.type,
            "guidance": discretion.guidance,
        }

    step5_guidance = (
        "Harmoniser kildene til én konklusjon. Ved motstrid bruk: "
        "1) Lex superior (høyere rang vinner), "
        "2) Lex specialis (spesiell regel vinner), "
        "3) Lex posterior (nyere regel vinner)."
    )
    if legalitet and legalitet.is_inngrepshjemmel:
        step5_guidance += (
            f" Legalitetsprinsippet er relevant ({legalitet.severity}): "
            f"{legalitet.interpretation_rule}"
        )

    steps.append(AlgorithmStep(
        step=5,
        label_no="Harmoniser og konkluder",
        status="needs_human",
        content=step5_content,
        guidance=step5_guidance,
    ))

    # ── Step 6: Angi konfidensgrad ──
    steps.append(AlgorithmStep(
        step=6,
        label_no="Angi konfidensgrad",
        status="completed",
        content={
            "grade": confidence.grade,
            "label": confidence.label_no,
            "rationale": confidence.rationale,
        },
        guidance=(
            "Konfidensgraden er satt automatisk basert på "
            "kildedekning og motstridsnivå. Juster manuelt "
            "dersom trinn 3–5 avdekker forhold som endrer bildet."
        ),
    ))

    return steps


def _determine_available_interpretations(
    legalitet: LegalitetsprinsippMeta | None,
    has_lovtekst: bool,
    has_conflicts: bool,
) -> list[str]:
    """Determine which interpretation types are available given the context.

    Filters out interpretation types that are not permitted (e.g.
    utvidende/analogisk tolkning for inngrepshjemler).
    """
    available = list(INTERPRETATION_TYPES.keys())

    if legalitet and legalitet.is_inngrepshjemmel and legalitet.severity == "streng":
        # Inngrepshjemler: no utvidende or analogisk interpretation
        available = [i for i in available if i not in ("utvidende", "analogisk")]

    if not has_lovtekst:
        # Without statutory text, presiserende tolkning is not applicable
        available = [i for i in available if i != "presiserende"]

    return available


def _build_flagging(
    discretion: DiscretionMeta | None,
    legalitet: LegalitetsprinsippMeta | None,
    conflicts: list[SourceConflict],
    collisions: list[CollisionFlag],
    gaps: list[str],
    has_fritt_skjonn: bool,
) -> list[str]:
    """Build warning flags for the interpreter."""
    flags: list[str] = []

    if legalitet and legalitet.is_inngrepshjemmel:
        flags.append(
            f"LEGALITETSPRINSIPPET: Inngrepshjemmel ({legalitet.severity}). "
            f"{legalitet.interpretation_rule}"
        )

    if has_fritt_skjonn:
        flags.append(
            "FRITT SKJØNN: Bestemmelsen inneholder et 'kan'-skjønn. "
            "Domstolskontrollen er begrenset til misbrukslæren."
        )

    if discretion and discretion.type == "blandet":
        flags.append(
            "BLANDET SKJØNN: Bestemmelsen har både rettsanvendelsesskjønn "
            "(vilkår — full prøving) og fritt skjønn (kan — begrenset prøving). "
            "Skill mellom disse i analysen."
        )

    if conflicts:
        flags.append(
            f"TEMPORAL MOTSTRID: {len(conflicts)} mulige tidsbaserte "
            f"konflikter mellom kilder. Vurder om nyere praksis har "
            f"endret rettstilstanden."
        )

    if collisions:
        flags.append(
            f"NORMATIV KOLLISJON: {len(collisions)} mulige kollisjoner "
            f"mellom rettskilder på forskjellig nivå. "
            f"Bruk kollisjonsprinsippene."
        )

    if len(gaps) >= 4:
        flags.append(
            f"MANGELFULLT MATERIALE: {len(gaps)} av 7 rettskildefaktorer "
            f"mangler dekning. Konklusjonen har begrenset rettskildemessig "
            f"forankring."
        )

    return flags


# ── Main analysis engine ──────────────────────────────────────────────

class EckhoffAnalysis:
    """Applies Eckhoff's full legal methodology to hypergraph query results.

    Transforms raw retrieval results into a structured analysis
    scaffold organized by legal source factor hierarchy, enriched with:
    - Skjønnstype classification
    - Legalitetsprinsippet detection
    - Collision principle analysis
    - Six-step decision algorithm
    - Available interpretation types
    - Warning flags
    """

    def __init__(self, hg: HypergraphQuery):
        self._hg = hg

    def _classify_and_group(
        self,
        doc_ids: list[str],
        context: str,
        section_numbers: list[str] | None = None,
    ) -> AnalysisResult:
        """Core method: classify documents and build full analysis scaffold."""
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

        # Group by factor — sorted by weight desc, then newest first
        factor_groups: dict[str, FactorGroup] = {}
        for factor_id, factor in sorted(FACTORS.items(), key=lambda x: x[1].rank):
            sources = sorted(
                [s for s in classified if s.factor.id == factor_id],
                key=lambda s: (-s.practical_weight, _invert_date(s.date)),
            )
            factor_groups[factor_id] = FactorGroup(
                factor=factor,
                sources=sources,
                coverage="present" if sources else "missing",
            )

        # Detect temporal conflicts
        source_dicts = [
            {"doc": self._hg.node(s.doc_id) or {}, "category": s.category,
             "sections": s.sections}
            for s in classified
        ]
        conflicts = _detect_temporal_supersession(source_dicts)

        # Detect normative collisions
        collisions = _detect_collisions(classified)

        # Coverage gaps
        gaps = [fid for fid, fg in factor_groups.items() if fg.coverage == "missing"]

        # Confidence
        factor_coverage = {
            fid: fg.sources for fid, fg in factor_groups.items()
        }
        has_binding = any(s.factor.binding for s in classified)
        confidence = _assess_confidence(factor_coverage, bool(conflicts), has_binding)

        # Skjønnstype and legalitetsprinsippet from section metadata
        section_nums = section_numbers or []
        discretion = None
        legalitet = None
        for sec_num in section_nums:
            if sec_num in DISCRETION_BY_SECTION and not discretion:
                discretion = DISCRETION_BY_SECTION[sec_num]
            if sec_num in LEGALITET_BY_SECTION and not legalitet:
                legalitet = LEGALITET_BY_SECTION[sec_num]

        # Available interpretation types
        has_lovtekst = bool(factor_groups.get("lovtekst", FactorGroup(
            factor=FACTORS["lovtekst"], sources=[], coverage="missing",
        )).sources)
        available_interps = _determine_available_interpretations(
            legalitet, has_lovtekst, bool(conflicts),
        )

        # Section IDs for algorithm
        section_ids = []
        for s in classified:
            for sec in s.sections:
                sec_id = sec.get("id", sec) if isinstance(sec, dict) else sec
                if sec_id not in section_ids:
                    section_ids.append(sec_id)

        # Build 6-step algorithm scaffold
        algorithm_steps = _build_algorithm_steps(
            section_ids=section_ids,
            factor_groups=factor_groups,
            classified=classified,
            conflicts=conflicts,
            collisions=collisions,
            confidence=confidence,
            discretion=discretion,
            legalitet=legalitet,
        )

        # Build warning flags
        has_fritt = discretion is not None and discretion.type in ("fritt_skjonn", "blandet")
        flagging = _build_flagging(
            discretion, legalitet, conflicts, collisions, gaps, has_fritt,
        )

        return AnalysisResult(
            context=context,
            factors=factor_groups,
            confidence=confidence,
            conflicts=conflicts,
            collisions=collisions,
            gaps=gaps,
            total_sources=len(classified),
            methodology_note=(
                "Analyse basert på Eckhoffs rettskildelære (komplett). "
                "Kilder er klassifisert etter de syv rettskildefaktorene, "
                "vektet etter rettskildemessig hierarki tilpasset "
                "byggesaksrettens kontekst, og analysert gjennom "
                "seks-trinns beslutningsalgoritmen med skjønnstypevurdering, "
                "legalitetsprinsippet og kollisjonsprinsipper."
            ),
            algorithm_steps=algorithm_steps,
            discretion=discretion,
            legalitet=legalitet,
            available_interpretations=available_interps,
            flagging=flagging,
        )

    def _extract_section_numbers(self, section_id: str) -> list[str]:
        """Extract bare section numbers from a full section ID.

        'lov:pbl§19-2' -> ['19-2']
        """
        if "§" in section_id:
            return [section_id.split("§", 1)[1]]
        return []

    def analyze_section(self, section: str) -> AnalysisResult:
        """Analyze all sources for a law section through Eckhoff's framework.

        Retrieves all documents referencing the section, plus any
        data-tree documents (law texts, preparatory works) that
        cover the section.
        """
        section_data = self._hg.lookup_section(section)
        if not section_data:
            return self._classify_and_group(
                [], f"§ {section} (ingen treff)",
                section_numbers=[section],
            )

        doc_ids = [d["id"] for d in section_data.get("documents", [])]

        # Also search data-tree documents that reference this section
        section_id = section_data["id"]
        for edge in self._hg._edges_by_section.get(section_id, []):
            doc_id = edge["document"]
            if doc_id not in doc_ids:
                doc_ids.append(doc_id)

        # Extract section numbers for metadata lookup
        section_numbers = self._extract_section_numbers(section_id)

        return self._classify_and_group(
            doc_ids,
            f"Rettskildeanalyse for {section_data.get('label', section)}",
            section_numbers=section_numbers,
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

        # Extract all section numbers for metadata lookup
        section_numbers = []
        for sec_id in section_ids:
            nums = self._extract_section_numbers(sec_id)
            section_numbers.extend(n for n in nums if n not in section_numbers)

        return self._classify_and_group(
            doc_ids,
            f"Rettskildeanalyse for tema: {label}",
            section_numbers=section_numbers,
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
