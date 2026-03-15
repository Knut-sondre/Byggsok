#!/usr/bin/env python3
"""Run 10 ansvarlig-søker questions and output JSON results."""

import sys
import json

sys.path.insert(0, '.')
from byggsok.hypergraph_query import HypergraphQuery

QUESTIONS = [
    {
        "id": "Q01",
        "question": "Hva er ansvarlig søkers plikter ved avvik mellom rammetillatelse og igangsettingstillatelse?",
        "sections": ["lov:pbl§21-4", "lov:pbl§23-4", "lov:sak10§12-2"],
        "themes": ["ansvarsrett", "soknadsplikt"],
        "keywords": ["ansvarlig søker", "rammetillatelse", "igangsettingstillatelse", "avvik"],
    },
    {
        "id": "Q02",
        "question": "Kan ansvarlig søker trekke seg fra et prosjekt etter at tillatelse er gitt, og hva skjer da?",
        "sections": ["lov:pbl§23-4", "lov:sak10§12-1", "lov:sak10§12-2"],
        "themes": ["ansvarsrett"],
        "keywords": ["ansvarlig søker", "trekke seg", "fratredelse", "ansvarsrett"],
    },
    {
        "id": "Q03",
        "question": "Hvilke krav gjelder for ansvarlig søkers samordningsplikt mellom de ansvarlige foretakene?",
        "sections": ["lov:pbl§23-4", "lov:sak10§12-2"],
        "themes": ["ansvarsrett"],
        "keywords": ["samordning", "ansvarlig søker", "foretak", "koordinering"],
    },
    {
        "id": "Q04",
        "question": "Hva er reglene for søknad om ferdigattest når det oppdages ulovlige avvik under sluttkontrollen?",
        "sections": ["lov:pbl§21-10", "lov:pbl§23-4", "lov:sak10§8-1"],
        "themes": ["ansvarsrett", "ulovlighetsoppfoelging"],
        "keywords": ["ferdigattest", "avvik", "sluttkontroll", "ulovlig", "ansvarlig søker"],
    },
    {
        "id": "Q05",
        "question": "Hvordan skal ansvarlig søker håndtere nabovarsling ved tiltak som berører flere eiendommer?",
        "sections": ["lov:pbl§21-3", "lov:pbl§23-4", "lov:pbl§12-4"],
        "themes": ["nabovarsling", "reguleringsplan"],
        "keywords": ["nabovarsel", "ansvarlig søker", "reguleringsformål", "flere eiendommer"],
    },
    {
        "id": "Q06",
        "question": "Hvilket ansvar har ansvarlig søker for å dokumentere at tiltaket oppfyller TEK17 krav til universell utforming?",
        "sections": ["lov:pbl§23-4", "lov:pbl§29-3", "lov:tek17§12-1"],
        "themes": ["ansvarsrett", "universell-utforming"],
        "keywords": ["universell utforming", "dokumentasjon", "ansvarlig søker", "TEK17"],
    },
    {
        "id": "Q07",
        "question": "Hva er konsekvensene for ansvarlig søker ved mangelfull gjennomføringsplan etter SAK10?",
        "sections": ["lov:sak10§12-2", "lov:sak10§5-3", "lov:pbl§23-4"],
        "themes": ["ansvarsrett"],
        "keywords": ["gjennomføringsplan", "mangelfull", "ansvarlig søker", "SAK10", "konsekvenser"],
    },
    {
        "id": "Q08",
        "question": "Kan kommunen kreve at ansvarlig søker innhenter uavhengig kontroll, og i hvilke tilfeller?",
        "sections": ["lov:pbl§24-1", "lov:pbl§24-2", "lov:sak10§14-2"],
        "themes": ["uavhengig-kontroll", "ansvarsrett"],
        "keywords": ["uavhengig kontroll", "kommunen", "ansvarlig søker", "krav"],
    },
    {
        "id": "Q09",
        "question": "Hvordan skal ansvarlig søker forholde seg til dispensasjonssøknad for tiltak i LNF-område med strandsone?",
        "sections": ["lov:pbl§19-2", "lov:pbl§1-8", "lov:pbl§23-4"],
        "themes": ["dispensasjon", "strandsone"],
        "keywords": ["dispensasjon", "LNF", "strandsone", "ansvarlig søker", "byggeforbudet"],
    },
    {
        "id": "Q10",
        "question": "Hva er ansvarlig søkers rolle og ansvar ved bruksendring fra næring til bolig etter PBL § 20-1?",
        "sections": ["lov:pbl§20-1", "lov:pbl§23-4", "lov:pbl§31-2"],
        "themes": ["bruksendring", "ansvarsrett"],
        "keywords": ["bruksendring", "næring", "bolig", "ansvarlig søker", "§ 20-1"],
    },
]

hq = HypergraphQuery()

all_results = {}
for q in QUESTIONS:
    results = hq.resolve_question_broad(
        q['sections'],
        q.get('themes'),
        keywords=q.get('keywords'),
        limit=15,
    )
    output = []
    for r in results:
        output.append({
            'id': r.get('id', ''),
            'label': r.get('label', '')[:120],
            'type': r.get('type', ''),
            'relevance_score': r.get('relevance_score', 0),
            'matched_sections': r.get('matched_sections', []),
        })
    all_results[q['id']] = output
    print(f"{q['id']}: {len(output)} results", file=sys.stderr)

print(json.dumps(all_results, ensure_ascii=False, indent=2))
