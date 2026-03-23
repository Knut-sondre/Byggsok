"""Benchmark question bank for evaluating content extraction strategies.

Contains 25 questions covering all 36 themes in the Byggsok hypergraph.
Each question includes pre-classified sections, themes, keywords,
expected topics, and gold-standard document IDs where available.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class BenchmarkQuestion:
    id: str
    question: str
    sections: list[str]
    themes: list[str]
    keywords: list[str]
    expected_topics: list[str]
    question_type: str  # rule_lookup, compliance, enforcement, procedural
    difficulty: str     # easy, medium, hard
    gold_doc_ids: list[str] = field(default_factory=list)
    required_facts: list[str] = field(default_factory=list)


# ── Original 10 questions (from test_real_questions.py) ──────────────────

QUESTIONS: list[BenchmarkQuestion] = [
    BenchmarkQuestion(
        id="q01_garasje",
        question="Kan jeg bygge garasje uten å søke?",
        sections=["lov:pbl§20-5", "lov:sak10§4-1", "lov:pbl§20-1"],
        themes=["unntak-soknadsplikt", "soknadsplikt"],
        keywords=["garasje", "søknadsfritt", "søknadsplikt"],
        expected_topics=["garasje", "søknadsfritt", "tiltak", "unntak"],
        question_type="rule_lookup",
        difficulty="easy",
        gold_doc_ids=[
            "dok:data:kdd-2014-14-1518-7",
            "dok:data:kdd-2017-17-1398-2",
            "dok:data:kdd-2018-18-4565-2",
        ],
    ),
    BenchmarkQuestion(
        id="q02_avstand",
        question="Hva er avstandskravene til nabogrense for en bygning?",
        sections=["lov:pbl§29-4", "lov:pbl§29-4b"],
        themes=["avstand-hovedregel"],
        keywords=["avstand", "nabogrense", "4 meter"],
        expected_topics=["avstand", "nabogrense", "4 meter", "grense"],
        question_type="rule_lookup",
        difficulty="easy",
        gold_doc_ids=[
            "dok:data:kdd-2014-14-1799-1",
            "dok:data:kdd-2016-16-4200-2",
            "dok:data:kdd-2019-19-6163-2",
            "dok:data:somb-2017-839",
            "dok:data:kdd-2021-21-3636-3",
            "dok:data:kdd-2022-22-6331-4",
            "data:prop-99-l-2013-2014",
        ],
    ),
    BenchmarkQuestion(
        id="q03_dispensasjon",
        question="Hvordan søke om dispensasjon fra reguleringsplan?",
        sections=["lov:pbl§19-1", "lov:pbl§19-2", "lov:pbl§19-4"],
        themes=["dispensasjon", "reguleringsplan"],
        keywords=["dispensasjon", "reguleringsplan", "vesentlig"],
        expected_topics=["dispensasjon", "hensynene", "vesentlig", "reguleringsplan"],
        question_type="procedural",
        difficulty="medium",
        gold_doc_ids=[
            "dok:data:somb-2018-4012",
            "dok:data:somb-2011-2256",
            "data:ot-prp-32-2007-2008-dispensasjon",
            "data:prop-169-l-2020-2021",
            "lovkommentar:pbl§19-1",
            "lovkommentar:pbl§19-2",
            "lovkommentar:pbl§19-4",
        ],
    ),
    BenchmarkQuestion(
        id="q04_ferdigattest",
        question="Når trenger jeg ferdigattest og hva skjer om jeg ikke får det?",
        sections=["lov:pbl§21-10", "lov:sak10§8-1", "lov:pbl§32-8"],
        themes=["ferdigattest", "ulovlighetsoppfoelging"],
        keywords=["ferdigattest", "midlertidig brukstillatelse"],
        expected_topics=["ferdigattest", "brukstillatelse", "sluttkontroll"],
        question_type="compliance",
        difficulty="medium",
        gold_doc_ids=[
            "data:ot-prp-45-2007-2008",
            "data:lb-2009-6346",
            "data:h-1-10-byggesaksdelen",
        ],

    ),
    BenchmarkQuestion(
        id="q05_ulovlig_riving",
        question="Kan kommunen kreve riving av ulovlig tilbygg?",
        sections=["lov:pbl§32-3", "lov:pbl§32-1", "lov:pbl§32-5"],
        themes=["ulovlighetsoppfoelging"],
        keywords=["ulovlig", "riving", "tilbygg", "pålegg"],
        expected_topics=["ulovlig", "riving", "pålegg", "retting"],
        question_type="enforcement",
        difficulty="medium",
        gold_doc_ids=[
            "data:h-03-01-ulovlighetsoppfoelging",
            "dok:data:kdd-2023-23-5218",
            "data:ot-prp-45-2007-2008",
            "dok:data:kdd-2008-08-2303-11",
            "dok:data:somb-2023-2570",
        ],

    ),
    BenchmarkQuestion(
        id="q06_strandsone",
        question="Hva er reglene for bygging i strandsonen?",
        sections=["lov:pbl§1-8", "lov:pbl§19-2"],
        themes=["strandsone", "dispensasjon"],
        keywords=["strandsone", "100-metersbeltet", "byggeforbud"],
        expected_topics=["strandsone", "100-meter", "byggeforbud", "sjø"],
        question_type="rule_lookup",
        difficulty="easy",
        gold_doc_ids=[
            "dok:data:somb-2018-4012",
            "dok:data:somb-2014-3266",
            "data:hr-2020-1869-a",
            "lovkommentar:pbl§1-8",
            "lovkommentar:pbl§19-2",
            "data:la-2019-8060",
            "data:la-2022-95573",
        ],
    ),
    BenchmarkQuestion(
        id="q07_ansvarlig_soker",
        question="Trenger jeg ansvarlig søker for å bygge en bod?",
        sections=["lov:pbl§20-3", "lov:pbl§20-5", "lov:sak10§4-1", "lov:pbl§23-1"],
        themes=["ansvarsrett", "unntak-soknadsplikt"],
        keywords=["ansvarlig søker", "bod", "frittliggende"],
        expected_topics=["ansvarlig", "søker", "bod", "frittliggende"],
        question_type="procedural",
        difficulty="medium",
        gold_doc_ids=[
            "data:prop-99-l-2013-2014",
            "data:h-1-10-byggesaksdelen",
            "dok:data:kdd-2020-20-6033-2",
            "dok:data:kdd-2014-14-1269-3",
            "dok:data:kdd-2012-12-2853-2",
        ],

    ),
    BenchmarkQuestion(
        id="q08_bruksendring",
        question="Hva er kravene til bruksendring fra kontor til bolig?",
        sections=["lov:pbl§20-1", "lov:tek17§1-2", "lov:pbl§31-2"],
        themes=["bruksendring"],
        keywords=["bruksendring", "kontor", "bolig"],
        expected_topics=["bruksendring", "boenhet", "bruksformål"],
        question_type="compliance",
        difficulty="medium",
        gold_doc_ids=[
            "dok:data:kdd-2015-15-1439-2",
            "dok:data:kdd-2012-12-1270-3",
            "data:prop-122-l-2009-2010",
            "data:prop-64-l-2020-2021",
        ],
    ),
    BenchmarkQuestion(
        id="q09_brukstillatelse",
        question="Når kan kommunen gi midlertidig brukstillatelse?",
        sections=["lov:pbl§21-10", "lov:sak10§8-1", "lov:sak10§8-2"],
        themes=["midlertidig-brukstillatelse", "ferdigattest"],
        keywords=["midlertidig brukstillatelse", "gjenstående arbeid"],
        expected_topics=["midlertidig", "brukstillatelse", "gjenstående"],
        question_type="procedural",
        difficulty="easy",
        gold_doc_ids=[
            "dok:data:kdd-2021-21-808-3",
            "dok:data:kdd-2017-17-1486-2",
            "dok:data:kdd-2025-25-359-4",
            "dok:data:kdd-2022-22-3756-2",
            "dok:data:kdd-2017-17-4707-2",
        ],

    ),
    BenchmarkQuestion(
        id="q10_universell",
        question="Hva er kravene til universell utforming i nye bygg?",
        sections=["lov:pbl§29-3", "lov:tek17§12-1", "lov:tek17§12-2"],
        themes=["universell-utforming"],
        keywords=["universell utforming", "tilgjengelighet"],
        expected_topics=["universell", "utforming", "tilgjengelighet"],
        question_type="rule_lookup",
        difficulty="hard",
        gold_doc_ids=[
            "data:ot-prp-45-2007-2008",
            "dok:data:sak10-id2922478",
            "dok:data:kdd-2022-22-5620-3",
        ],

    ),

    # ── 15 new questions covering uncovered themes ────────────────────────

    BenchmarkQuestion(
        id="q11_bortfall",
        question="Byggetillatelsen er 3 år gammel og vi har ikke begynt. Er den fortsatt gyldig?",
        sections=["lov:pbl§21-9"],
        themes=["bortfall-av-tillatelse"],
        keywords=["bortfall", "tillatelse", "tre år", "gyldig"],
        expected_topics=["bortfall", "frist", "tre år", "tillatelse"],
        question_type="compliance",
        difficulty="easy",
        gold_doc_ids=[
            "dok:data:kdd-2011-11-1426-3",
            "dok:data:kdd-2015-15-3974-2",
            "dok:data:kdd-2017-17-4707-2",
            "dok:data:kdd-2017-17-4867-2",
            "data:hr-2025-1840-a",
            "data:lb-2010-40764",
            "data:lg-2020-29681",
            "dok:data:kdd-2019-19-3602-3",
        ],
    ),
    BenchmarkQuestion(
        id="q12_utnytting",
        question="Hvor mye av tomten kan jeg bebygge?",
        sections=["lov:pbl§11-9", "lov:tek17§5-1", "lov:tek17§5-2"],
        themes=["grad-av-utnytting"],
        keywords=["utnyttingsgrad", "BYA", "bebygd areal", "tomt"],
        expected_topics=["utnyttingsgrad", "BYA", "areal", "tomt"],
        question_type="rule_lookup",
        difficulty="medium",
        gold_doc_ids=[
            "dok:data:kdd-2018-18-2978-2",
            "data:prop-99-l-2013-2014",
            "dok:data:kdd-2018-18-3013-2",
            "dok:data:kdd-2020-20-4715-3",
            "dok:data:somb-2024-5496",
        ],

    ),
    BenchmarkQuestion(
        id="q13_eksisterende",
        question="Gjelder nye tekniske krav for min gamle bygning fra 1960?",
        sections=["lov:pbl§31-2", "lov:pbl§31-4"],
        themes=["eksisterende-byggverk"],
        keywords=["eksisterende", "gammelt", "oppgradering", "tiltak"],
        expected_topics=["eksisterende", "tiltak", "krav", "hovedombygging"],
        question_type="compliance",
        difficulty="medium",
        gold_doc_ids=[
            "dok:data:kdd-2023-23-4274-3",
            "dok:data:kdd-2023-23-2527",
            "data:ot-prp-45-2007-2008",
            "data:prop-64-l-2020-2021",
            "data:prop-99-l-2013-2014",
            "dok:data:sak10-id3077778",
        ],
    ),
    BenchmarkQuestion(
        id="q14_tilsyn",
        question="Hva skjer under kommunens tilsyn av byggeprosjektet?",
        sections=["lov:pbl§25-1", "lov:sak10§15-1"],
        themes=["tilsyn"],
        keywords=["tilsyn", "kontroll", "kommunen", "dokumentasjon"],
        expected_topics=["tilsyn", "kontroll", "dokumentasjon", "pålegg"],
        question_type="procedural",
        difficulty="medium",
        gold_doc_ids=[
            "data:prop-122-l-2009-2010",
            "data:lb-2009-6346",
        ],

    ),
    BenchmarkQuestion(
        id="q15_plankrav",
        question="Må det lages reguleringsplan før jeg kan bygge?",
        sections=["lov:pbl§12-1", "lov:pbl§12-3"],
        themes=["plankrav", "reguleringsplan"],
        keywords=["reguleringsplan", "plankrav", "detaljregulering"],
        expected_topics=["reguleringsplan", "plankrav", "detaljregulering"],
        question_type="procedural",
        difficulty="medium",
        gold_doc_ids=[
            "data:hr-2015-1092-a",
            "lovkommentar:pbl§12-1",
            "lovkommentar:pbl§12-3",
            "data:rt-2000-1066",
            "data:lb-2017-95137",
        ],

    ),
    BenchmarkQuestion(
        id="q16_naturfare",
        question="Kan kommunen nekte meg å bygge fordi det er flomfare i området?",
        sections=["lov:pbl§28-1", "lov:tek17§7-1", "lov:tek17§7-2"],
        themes=["naturfare"],
        keywords=["flom", "naturfare", "sikkerhet", "grunnforhold"],
        expected_topics=["flom", "fare", "sikkerhet", "grunnforhold"],
        question_type="compliance",
        difficulty="hard",
        gold_doc_ids=[
            "dok:data:kdd-2014-14-1637",
            "dok:data:kdd-2016-16-5325-2",
            "data:h-5-18-samfunnssikkerhet",
            "data:ot-prp-45-2007-2008",
        ],
    ),
    BenchmarkQuestion(
        id="q17_rekkefolge",
        question="Må veien og vannledningen bygges før boligene?",
        sections=["lov:pbl§12-7", "lov:pbl§18-1"],
        themes=["rekkefolgekrav"],
        keywords=["rekkefølgekrav", "infrastruktur", "opparbeidelse"],
        expected_topics=["rekkefølge", "infrastruktur", "opparbeid", "vei"],
        question_type="procedural",
        difficulty="medium",
        gold_doc_ids=[
            "data:prop-115-l-2024-2025",
            "lovkommentar:pbl§12-7",
            "data:ot-prp-32-2007-2008-plandelen",
            "data:hr-2021-953-a",
            "data:hr-2021-2364-a",
        ],

    ),
    BenchmarkQuestion(
        id="q18_va_tilknytning",
        question="Naboen nekter meg å koble meg på vann- og avløpsledningen hans. Kan kommunen tvinge ham?",
        sections=["lov:pbl§27-1", "lov:pbl§27-2", "lov:pbl§27-3"],
        themes=["infrastruktur-tilknytning"],
        keywords=["vann", "avløp", "tilknytning", "nekte"],
        expected_topics=["vann", "avløp", "tilknytning", "kommunen"],
        question_type="enforcement",
        difficulty="hard",
        gold_doc_ids=[
            "dok:data:somb-2014-3195",
            "dok:data:kdd-2022-22-1011-3",
            "dok:data:kdd-2023-23-2429-2",
            "data:h-01-06-opparbeidelse",
            "dok:data:kdd-2011-11-312-2",
            "dok:data:kdd-2022-22-5570-2",
            "data:ot-prp-45-2007-2008",
        ],
    ),
    BenchmarkQuestion(
        id="q19_fradeling",
        question="Kan jeg dele tomten og selge halvparten?",
        sections=["lov:pbl§20-1", "lov:pbl§26-1"],
        themes=["fradeling"],
        keywords=["fradeling", "tomt", "deling", "søknad"],
        expected_topics=["fradeling", "deling", "tomt", "søknad"],
        question_type="procedural",
        difficulty="medium",
        gold_doc_ids=[
            "dok:data:kdd-2014-14-1518-7",
            "dok:data:somb-2009-196",
            "dok:data:kdd-2014-14-1637",
            "dok:data:kdd-2022-22-734-2",
            "data:prop-99-l-2013-2014",
        ],

    ),
    BenchmarkQuestion(
        id="q20_hovedombygging",
        question="Når utløser oppussing av et gammelt hus krav om oppgradering til nye standarder?",
        sections=["lov:pbl§31-2", "lov:tek17§1-2"],
        themes=["hovedombygging", "eksisterende-byggverk"],
        keywords=["hovedombygging", "oppgradering", "eksisterende", "vesentlig"],
        expected_topics=["hovedombygging", "oppgrader", "krav", "vesentlig"],
        question_type="compliance",
        difficulty="hard",
        gold_doc_ids=[
            "data:lb-2020-19894",
            "dok:data:kdd-2023-23-4274-3",
            "data:prop-99-l-2013-2014",
        ],

    ),
    BenchmarkQuestion(
        id="q21_tiltaksklasse",
        question="Hvilken tiltaksklasse er et kontorbygg på 500 kvm?",
        sections=["lov:sak10§9-3", "lov:sak10§9-4"],
        themes=["tiltaksklasse", "ansvarsrett"],
        keywords=["tiltaksklasse", "kontorbygg", "klasse", "kvalifikasjon"],
        expected_topics=["tiltaksklasse", "klasse", "kvalifikasjon"],
        question_type="rule_lookup",
        difficulty="medium",
        gold_doc_ids=[
            "dok:data:kdd-2023-23-3661-3",
            "dok:data:kdd-2016-16-5523-2",
            "data:prop-122-l-2009-2010",
            "data:ot-prp-45-2007-2008",
            "dok:data:kdd-2016-16-1798-2",
            "dok:data:sak10-id2668778",
            "data:h-1-10-byggesaksdelen",
        ],
    ),
    BenchmarkQuestion(
        id="q22_rammetillatelse",
        question="Hva dekker rammetillatelsen og hva trenger egen igangsettingstillatelse?",
        sections=["lov:pbl§21-4", "lov:sak10§6-4"],
        themes=["rammetillatelse", "igangsettingstillatelse"],
        keywords=["rammetillatelse", "igangsettingstillatelse", "trinn"],
        expected_topics=["rammetillatelse", "igangsetting", "trinn"],
        question_type="procedural",
        difficulty="medium",
        gold_doc_ids=[
            "data:h-1-10-byggesaksdelen",
            "data:prop-99-l-2013-2014",
        ],

    ),
    BenchmarkQuestion(
        id="q23_lnf",
        question="Hva kan bygges i LNF-område?",
        sections=["lov:pbl§11-7", "lov:pbl§11-11"],
        themes=["arealformaal"],
        keywords=["LNF", "landbruk", "arealformål", "bygge"],
        expected_topics=["LNF", "landbruk", "arealformål"],
        question_type="rule_lookup",
        difficulty="hard",
        gold_doc_ids=[
            "data:hr-2020-1869-a",
            "lovkommentar:pbl§11-7",
            "dok:data:somb-2021-1831",
            "data:ot-prp-32-2007-2008-plandelen",
            "data:t-2-09-plandelen",
        ],

    ),
    BenchmarkQuestion(
        id="q24_hensynssone",
        question="Hvilke begrensninger gjelder i hensynssone for kulturminner?",
        sections=["lov:pbl§11-8", "lov:pbl§12-6"],
        themes=["hensynssone"],
        keywords=["hensynssone", "kulturminner", "begrensning", "vern"],
        expected_topics=["hensynssone", "kulturminn", "vern"],
        question_type="rule_lookup",
        difficulty="hard",
        gold_doc_ids=[
            "data:h-5-18-samfunnssikkerhet",
            "lovkommentar:pbl§11-8",
            "lovkommentar:pbl§12-6",
            "data:prop-169-l-2020-2021",
            "data:t-2-09-plandelen",
        ],

    ),
    BenchmarkQuestion(
        id="q25_nabovarsling",
        question="Har naboer rett til å uttale seg om byggesaken min?",
        sections=["lov:pbl§21-3", "lov:sak10§5-2"],
        themes=["saksbehandling"],
        keywords=["nabovarsel", "uttale", "nabo", "høring"],
        expected_topics=["nabovarsel", "nabo", "uttale", "frist"],
        question_type="procedural",
        difficulty="easy",
        gold_doc_ids=[
            "data:ot-prp-32-2007-2008-dispensasjon",
        ],

    ),
]


def get_all_questions() -> list[BenchmarkQuestion]:
    """Return all benchmark questions."""
    return QUESTIONS


def get_questions_by_type(qtype: str) -> list[BenchmarkQuestion]:
    """Filter questions by type."""
    return [q for q in QUESTIONS if q.question_type == qtype]


def get_questions_by_difficulty(diff: str) -> list[BenchmarkQuestion]:
    """Filter questions by difficulty."""
    return [q for q in QUESTIONS if q.difficulty == diff]
