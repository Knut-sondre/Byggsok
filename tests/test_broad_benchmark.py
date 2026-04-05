#!/usr/bin/env python3
"""
Benchmark: resolve_question_broad() vs existing strategies.

Compares five search methods across 15 test cases:
  A. Grep-only      — hq.search(text=kw) per keyword, union
  B. SmartGrep       — per-keyword union with synonym expansion
  C. Ranked          — resolve_question_ranked with keywords
  D. Feedback        — resolve_question_with_feedback
  E. Broad           — resolve_question_broad (new)

Metrics: recall, P@5, best rank, total results, estimated tokens.

Usage:
    python tests/test_broad_benchmark.py
    python tests/test_broad_benchmark.py -v
    python tests/test_broad_benchmark.py --case 0
"""

from __future__ import annotations

import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from byggsok.hypergraph_query import HypergraphQuery, _expand_keywords

# Import existing 10 cases
from test_methodology_comparison import COMPARISON_CASES


# ── 5 new cross-paragraph cases ──
# These test scenarios where relevant documents are linked to different
# paragraphs than classification predicts.
CROSS_PARAGRAPH_CASES = [
    # ── 10. Anleggsvei i friluftsområde (motiverende case) ──
    {
        "question": "Kan vi lage midlertidig anleggsvei i friluftsområde for VA-prosjekt?",
        "sections": ["lov:pbl§20-1", "lov:pbl§20-1-j", "lov:pbl§30-5", "lov:sak10§4-2"],
        "themes": ["midlertidig-tiltak"],
        "keywords": ["midlertidig", "anleggsvei", "tiltak", "friluftsområde"],
        "gold_docs": [
            "dok:data:kdd-2018-18-1556-2",   # Knuseverk — grundig om §30-5
            "dok:data:kdd-2024-24-2555",      # Varige synlige spor — kritisk
            "dok:data:kdd-2014-14-1269-3",   # Om midlertidig bygning, konstruksjon eller anlegg
        ],
        "description": "Anleggsvei — cross-paragraph, §30-5 prinsipp",
    },

    # ── 11. Midlertidig tiltak med varige spor ──
    {
        "question": "Kan et midlertidig tiltak som etterlater varige spor i terrenget anses som midlertidig?",
        "sections": ["lov:pbl§20-1", "lov:pbl§30-5"],
        "themes": ["midlertidig-tiltak"],
        "keywords": ["midlertidig", "varige", "spor", "terreng"],
        "gold_docs": [
            "dok:data:kdd-2024-24-2555",      # Eksplisitt om varige synlige spor
            "dok:data:kdd-2018-18-1556-2",     # Knuseverk — midlertidig definisjon
            "dok:data:kdd-2014-14-1269-3",     # Om midlertidig bygning
            "data:ot-prp-45-2007-2008",       # Forarbeid: §20-1 f) midlertidige tiltak, §30-5
        ],
        "description": "Varige spor — nøkkelprinsipp fra KDD 24/2555",
    },

    # ── 12. Tiltak på anleggstomt ──
    {
        "question": "Trenger jeg søknad for brakker og utstyr på byggeplassen mens arbeidet pågår?",
        "sections": ["lov:sak10§4-1", "lov:sak10§4-2"],
        "themes": ["unntak-soknadsplikt"],
        "keywords": ["brakke", "byggeplass", "anlegg", "søknad"],
        "gold_docs": [
            "dok:data:sak10-id2960743",       # SAK10 §4-2 a konstruksjoner
            "dok:data:kdd-2022-22-5989-2",    # Kontorvogn — §4-2 varighet
        ],
        "description": "Tiltak på anleggstomt — SAK10 §4-2 cross-ref",
    },

    # ── 13. Sesongbaserte midlertidige tiltak ──
    {
        "question": "Vi setter opp uteservering hver sommer. Er dette midlertidig selv om det gjentas?",
        "sections": ["lov:pbl§20-1", "lov:pbl§20-5", "lov:pbl§30-5"],
        "themes": ["midlertidig-tiltak"],
        "keywords": ["uteservering", "sesong", "midlertidig", "gjentagende"],
        "gold_docs": [
            "dok:data:kdd-2024-24-2555",
            "dok:data:kdd-2018-18-1556-2",
            "dok:data:kdd-2022-22-6745-2",   # Om søknadsplikt for sesongbaserte midlertidige tiltak
        ],
        "description": "Sesongbaserte tiltak — gjentagende midlertidighet",
    },

    # ── 14. Nabovarsel og klage ──
    {
        "question": "Naboen har bygget uten at vi fikk nabovarsel. Hva kan vi gjøre?",
        "sections": ["lov:pbl§21-3", "lov:pbl§32-1"],
        "themes": ["nabovarsel", "ulovlighetsoppfoelging"],
        "keywords": ["nabovarsel", "klage", "ulovlig", "bygget"],
        "gold_docs": [
            "dok:data:kdd-2022-22-675-2",     # Om nabovarsel når mottaker er død
            "dok:data:kdd-2022-22-7494-2",    # Nabovarsel i borettslag
            "dok:data:kdd-2020-20-5393",      # Nabovarsel i sameier
            "data:ot-prp-45-2007-2008",       # Forarbeid: §21-3 nabovarsel, §32-1 ulovlighet
            "data:forarbeid-pbl-21-3",                 # Forarbeider §21-3 nabovarsling
        ],
        "description": "Nabovarsel + ulovlighet — tverrfaglig (KDD + forarbeid)",
    },
]

# ── 5 Eckhoff multi-source cases ──
# These test scenarios where the gold standard includes sources from
# multiple Eckhoff levels (lovtekst + rettspraksis + tolkningsuttalelse etc).
ECKHOFF_CASES = [
    # ── 15. Strandsone dispensasjon — krever HR + forarbeid + KDD ──
    {
        "question": "Kan kommunen gi dispensasjon fra byggeforbud i strandsonen?",
        "sections": ["lov:pbl§1-8", "lov:pbl§19-2"],
        "themes": ["dispensasjon", "strandsone"],
        "keywords": ["dispensasjon", "strandsone", "byggeforbud", "100-meter"],
        "gold_docs": [
            "data:hr-2020-1869-a",
            "data:ot-prp-32-2007-2008-dispensasjon",
            "dok:data:kdd-2016-eldre-planer-strandsonen",
            "data:lb-2024-8424",
            "data:la-2019-8060",
            "data:la-2022-95573",
            "data:rt-2009-661",              # Strandlov-dommen — HR om strandsone
        ],
        "description": "Eckhoff: strandsone-dispensasjon (HR + forarbeid + KDD + LG)",
    },

    # ── 16. Avstandskrav — krever rettspraksis + sivilombudet + KDD ──
    {
        "question": "Kan kommunen dispensere fra 4-meterskravet til nabogrense?",
        "sections": ["lov:pbl§29-4", "lov:pbl§19-2"],
        "themes": ["avstand-hovedregel", "dispensasjon"],
        "keywords": ["avstand", "nabogrense", "4 meter", "dispensasjon"],
        "gold_docs": [
            "dok:data:kdd-2020-20-281-2",
            "dok:data:kdd-2024-24-2387",
            "dok:data:kdd-2019-19-6163-2",
            "data:h-8-15-avstandskrav",
            "dok:data:kdd-2021-21-3636-3",
            "dok:data:kdd-2022-22-6331-4",
            "data:le-2010-201599",
        ],
        "description": "Eckhoff: avstandskrav (KDD + rundskriv + tolkningsendring)",
    },

    # ── 17. Søknadsplikt — krever KDD + SAK10-veiledning ──
    {
        "question": "Er det søknadsplikt for å bygge en bod under 15 m² i egen hage?",
        "sections": ["lov:pbl§20-5", "lov:sak10§4-1"],
        "themes": ["unntak-soknadsplikt"],
        "keywords": ["søknadsplikt", "bod", "15 m²", "frittliggende"],
        "gold_docs": [
            "dok:data:kdd-2020-20-6033-2",
            "dok:data:kdd-2018-18-4565-2",
            "dok:data:kdd-2018-18-2978-2",
            "data:prop-99-l-2013-2014",
            "dok:data:kdd-2017-17-5042-2",
        ],
        "description": "Eckhoff: søknadsplikt bod (KDD + SAK10 + forarbeid)",
    },

    # ── 18. Ulovlighetsoppfølging — krever sivilombudet + KDD ──
    {
        "question": "Kommunen har oppdaget ulovlig byggetiltak men gjør ingenting. Hva sier loven?",
        "sections": ["lov:pbl§32-1", "lov:pbl§32-3"],
        "themes": ["ulovlighetsoppfoelging"],
        "keywords": ["ulovlig", "oppfølging", "pålegg", "kommunen"],
        "gold_docs": [
            "dok:data:kdd-2023-23-5218",
            "dok:data:somb-2018-4398",
            "data:h-03-01-ulovlighetsoppfoelging",
            "dok:data:kdd-2024-24-183-4",
            "dok:data:somb-2017-3924",
            "data:rt-2002-209",
            "data:forarbeid-pbl-32-1",       # Forarbeid §32-1 ulovlighetsoppfølging
        ],
        "description": "Eckhoff: ulovlighetsoppfølging (KDD + sivilombudet + rundskriv)",
    },

    # ── 19. Bruksendring — krever HR + KDD ──
    {
        "question": "Er det bruksendring å gjøre om kontor til bolig i en bygård?",
        "sections": ["lov:pbl§20-1", "lov:pbl§20-1-d", "lov:pbl§31-2"],
        "themes": ["bruksendring"],
        "keywords": ["bruksendring", "kontor", "bolig", "søknadsplikt"],
        "gold_docs": [
            "dok:data:kdd-2015-15-1439-2",
            "dok:data:kdd-2022-22-4570-2",
            "dok:data:kdd-2022-22-1943-2",
            "data:rt-1983-1067",
            "data:rt-2010-291",
            "data:ot-prp-45-2007-2008",
            "dok:data:kdd-2023-23-2680-2",
            "dok:data:kdd-2014-14-7093-2",
        ],
        "description": "Eckhoff: bruksendring kontor→bolig (HR + Rt + KDD + forarbeid)",
    },
]

# ── Chapter-coverage cases (1 per uncovered PBL chapter) ──
# Generated to ensure all PBL chapters have benchmark representation.
# Chapters marked sparse=True have few docs in the graph.
CHAPTER_CASES = [
    # ── 20. Kap 2 — Kart og geodata ──
    {
        "question": "Må jeg levere kart og situasjonsplan når jeg søker om byggetillatelse?",
        "sections": ["lov:pbl§2-1", "lov:pbl§2-3"],
        "themes": [],
        "keywords": ["kart", "situasjonsplan", "geodata", "søknad"],
        "gold_docs": [
            "dok:data:sak10-id3025750",
        ],
        "description": "Kap 2: kart- og dokumentasjonskrav ved byggesøknad",
        "sparse": True,
    },

    # ── 21. Kap 3 — Oppgaver og myndighet i planleggingen ──
    {
        "question": "Hvem bestemmer over arealbruken i kommunen — kommunen selv eller staten?",
        "sections": ["lov:pbl§3-3", "lov:pbl§3-5"],
        "themes": [],
        "keywords": ["planmyndighet", "kommune", "stat", "arealbruk"],
        "gold_docs": [
            "dok:data:somb-2023-5332",
            "data:ot-prp-32-2007-2008-plandelen",
            "data:forarbeid-pbl-3-3",                  # Forarbeider §3-3 kommunens planmyndighet
        ],
        "description": "Kap 3: kommunal vs statlig planmyndighet",
        "sparse": True,
    },

    # ── 22. Kap 4 — Konsekvensutredning ──
    {
        "question": "Må det gjøres konsekvensutredning for det nye boligfeltet kommunen planlegger?",
        "sections": ["lov:pbl§4-2", "lov:pbl§4-3"],
        "themes": [],
        "keywords": ["konsekvensutredning", "planprogram", "ROS-analyse"],
        "gold_docs": [
            "dok:data:somb-2015-3565",
            "dok:data:somb-2022-1343",
            "dok:data:somb-2017-1921",
            "data:rt-2007-281",
            "data:h-5-18-samfunnssikkerhet",
        ],
        "description": "Kap 4: når kreves konsekvensutredning (HR + rundskriv + somb)",
    },

    # ── 23. Kap 5 — Medvirkning i planleggingen ──
    {
        "question": "Kan jeg som nabo klage på en ny reguleringsplan som tar utsikten min?",
        "sections": ["lov:pbl§5-1", "lov:pbl§5-4"],
        "themes": [],
        "keywords": ["medvirkning", "høring", "innsigelse", "reguleringsplan"],
        "gold_docs": [
            "dok:data:somb-2022-1303",
            "dok:data:somb-2023-5626",
            "data:hr-2021-1975-a",
            "data:ot-prp-32-2007-2008-plandelen",
        ],
        "description": "Kap 5: medvirkning og klagerett i plansaker",
    },

    # ── 24. Kap 6 — Statlige planretningslinjer ──
    {
        "question": "Kan staten overstyre kommunens arealplan med egne planretningslinjer?",
        "sections": ["lov:pbl§6-1", "lov:pbl§6-3"],
        "themes": [],
        "keywords": ["statlig", "planretningslinjer", "arealplan", "overstyre"],
        "gold_docs": [
            "data:hr-2021-1975-a",
            "data:spr-strandsonen",
            "data:ot-prp-32-2007-2008-plandelen",
        ],
        "description": "Kap 6: statlig overstyring av kommunal planlegging (HR + forarbeid)",
    },

    # ── 25. Kap 7 — Regional planstrategi ──
    {
        "question": "Hva er en regional planstrategi og påvirker den kommunens planer?",
        "sections": ["lov:pbl§7-1"],
        "themes": [],
        "keywords": ["regional", "planstrategi", "fylkeskommune"],
        "gold_docs": [
            "dok:data:kdd-2025-samtykke-regional-planbestemmelse",  # Samtykke regional planbestemmelse
            "data:ot-prp-32-2007-2008-plandelen",  # Forarbeid: §7-1 regional planstrategi
        ],
        "description": "Kap 7: regional planstrategi",
        "sparse": True,
    },

    # ── 26. Kap 8 — Regional plan og planbestemmelse ──
    {
        "question": "Kan fylkeskommunens regionale plan hindre kommunen i å tillate utbygging?",
        "sections": ["lov:pbl§8-1", "lov:pbl§8-5"],
        "themes": [],
        "keywords": ["regional", "plan", "planbestemmelse", "utbygging"],
        "gold_docs": [
            "dok:data:kdd-2025-samtykke-regional-planbestemmelse",
            "dok:data:kdd-2016-16-2137",
            "data:ot-prp-32-2007-2008-plandelen",
            "data:prop-169-l-2020-2021",
        ],
        "description": "Kap 8: regional plans rettsvirkning (KDD + forarbeid)",
    },

    # ── 27. Kap 9 — Interkommunalt plansamarbeid ──
    {
        "question": "Kan to nabokommuner lage en felles reguleringsplan for et industriområde på grensen?",
        "sections": ["lov:pbl§9-1"],
        "themes": [],
        "keywords": ["interkommunalt", "plansamarbeid", "felles", "reguleringsplan"],
        "gold_docs": [
            "dok:data:somb-2009-1402",
            "data:ot-prp-32-2007-2008-plandelen",
        ],
        "description": "Kap 9: interkommunalt plansamarbeid (somb + forarbeid)",
        "sparse": True,
    },

    # ── 28. Kap 10 — Kommunal planstrategi ──
    {
        "question": "Må kommunen vedta ny planstrategi etter hvert kommunevalg?",
        "sections": ["lov:pbl§10-1"],
        "themes": [],
        "keywords": ["kommunal", "planstrategi", "vedta", "kommunevalg"],
        "gold_docs": [
            "dok:data:somb-2023-5332",         # Trondheim-praksis — dispensasjon
            "data:ot-prp-32-2007-2008-plandelen",  # Forarbeid: §10-1 kommunal planstrategi
        ],
        "description": "Kap 10: kommunal planstrategi (somb + forarbeid)",
        "sparse": True,
    },

    # ── 29. Kap 11 — Kommuneplan ──
    {
        "question": "Kan jeg bygge på en tomt som i kommuneplanen er avsatt til friområde?",
        "sections": ["lov:pbl§11-5", "lov:pbl§11-6", "lov:pbl§11-7"],
        "themes": [],
        "keywords": ["kommuneplan", "arealdel", "arealformål", "friområde"],
        "gold_docs": [
            "dok:data:kdd-2024-24-797",
            "dok:data:somb-2017-1921",
            "dok:data:somb-2021-894",
            "data:rt-2004-1092",
            "data:rt-2009-661",
            "data:rt-1993-278",                        # Kommuneplanens rettsvirkning — HR
        ],
        "description": "Kap 11: kommuneplanens arealdel og byggerett (HR + somb)",
    },

    # ── 30. Kap 12 — Reguleringsplan ──
    {
        "question": "Kan kommunen nekte meg å bygge fordi det strider mot reguleringsplanen?",
        "sections": ["lov:pbl§12-1", "lov:pbl§12-4", "lov:pbl§12-7"],
        "themes": ["reguleringsplan"],
        "keywords": ["reguleringsplan", "rettsvirkning", "bestemmelser", "nekte"],
        "gold_docs": [
            "dok:data:somb-2024-284",
            "dok:data:somb-2021-2112",
            "dok:data:somb-2018-3829",
            "dok:data:kdd-2024-24-1648",
            "data:hr-2022-718-a",
            "data:ot-prp-32-2007-2008-plandelen",
        ],
        "description": "Kap 12: reguleringsplanens rettsvirkning (HR + somb + KDD)",
    },

    # ── 31. Kap 13 — Midlertidig forbud mot tiltak ──
    {
        "question": "Kommunen har lagt ned midlertidig byggeforbud i vårt område. Hvor lenge kan det vare?",
        "sections": ["lov:pbl§13-1"],
        "themes": [],
        "keywords": ["midlertidig", "forbud", "byggeforbud", "varighet"],
        "gold_docs": [
            "dok:data:kdd-2023-23-1069",
            "dok:data:somb-2013-2962",
            "data:rt-2002-683",
            "dok:data:somb-2009-196",
            "dok:data:somb-2007-2067",
        ],
        "description": "Kap 13: midlertidig forbud mot tiltak — varighet",
    },

    # ── 32. Kap 14 — Konsekvensutredninger etter annet lovverk ──
    {
        "question": "Må det gjøres konsekvensutredning for naturmangfold ved et utbyggingsprosjekt?",
        "sections": ["lov:pbl§14-1", "lov:pbl§14-2"],
        "themes": [],
        "keywords": ["konsekvensutredning", "naturmangfold", "utredning"],
        "gold_docs": [
            "data:rt-2007-281",
            "dok:data:somb-2022-3102",
            "dok:data:somb-2011-1327",
        ],
        "description": "Kap 14: konsekvensutredning og naturmangfold",
    },

    # ── 33. Kap 15 — Innløsning og ekspropriasjon ──
    {
        "question": "Kan kommunen tvinge meg til å selge eiendommen for å gjennomføre reguleringsplanen?",
        "sections": ["lov:pbl§15-2", "lov:pbl§15-3"],
        "themes": [],
        "keywords": ["innløsning", "ekspropriasjon", "erstatning", "reguleringsplan"],
        "gold_docs": [
            "dok:data:somb-2011-870-2",
            "data:rt-2010-1056",
            "data:rt-1998-416",
            "data:h-14-02-ekspropriasjon",
            "data:rt-2003-764",
        ],
        "description": "Kap 15: ekspropriasjon og innløsning",
    },

    # ── 34. Kap 16 — Utbyggingsavtaler ──
    {
        "question": "Kan kommunen kreve at utbygger betaler for offentlig infrastruktur gjennom en utbyggingsavtale?",
        "sections": ["lov:pbl§16-1", "lov:pbl§16-3"],
        "themes": [],
        "keywords": ["utbyggingsavtale", "infrastruktur", "rekkefølgekrav"],
        "gold_docs": [
            "dok:data:kdd-2021-21-3943",
            "dok:data:somb-2015-1194",
            "data:hr-2021-953-a",
            "data:h-05-02-utbyggingsavtaler",
            "data:hr-2021-2364-a",
        ],
        "description": "Kap 16: utbyggingsavtaler og rekkefølgekrav",
    },

    # ── 35. Kap 17 — Opparbeidelsesplikt ──
    {
        "question": "Må jeg bygge vei og legge vann og avløp til tomten før jeg kan bygge hus?",
        "sections": ["lov:pbl§17-1"],
        "themes": ["infrastruktur-tilknytning"],
        "keywords": ["opparbeidelse", "vei", "vann", "avløp"],
        "gold_docs": [
            "dok:data:kdd-2023-23-1487",       # Midlertidig utsettelse opparbeidelsesplikt
            "dok:data:kdd-2021-21-3943",       # Rekkefølgekrav gjennom avtale
            "data:ot-prp-32-2007-2008-plandelen",  # Forarbeid: §17-1 opparbeidelsesplikt
            "data:h-05-02-utbyggingsavtaler",          # Rundskriv om utbyggingsavtaler
        ],
        "description": "Kap 17: opparbeidelsesplikt for vei, vann og avløp (KDD + forarbeid)",
    },

    # ── 36. Kap 18 — Refusjon av utgifter til veg, vann og avløp ──
    {
        "question": "Kan kommunen kreve at jeg betaler for veien som er bygget forbi tomten min?",
        "sections": ["lov:pbl§18-1", "lov:pbl§18-3"],
        "themes": [],
        "keywords": ["refusjon", "vei", "vann", "avløp", "opparbeidelse"],
        "gold_docs": [
            "dok:data:kdd-2023-23-1487",
            "dok:data:kdd-2022-22-732-2",
            "dok:data:somb-2012-2705",
            "data:hr-2024-2308-a",
            "data:ot-prp-32-2007-2008-plandelen",
            "data:h-01-06-opparbeidelse",
            "dok:data:kdd-2023-23-2595-4",
            "data:forarbeid-pbl-18-1",                 # Forarbeider §18-1 opparbeidelse vei/VA
            "data:forarbeid-pbl-18-3",                 # Forarbeider §18-3 refusjonsberettigede tiltak
        ],
        "description": "Kap 18: refusjon av infrastrukturkostnader (KDD + HR + forarbeid)",
    },

    # ── 37. Kap 22 — Sentral godkjenning ──
    {
        "question": "Trenger håndverkerfirmaet sentral godkjenning for å jobbe med byggesaken min?",
        "sections": ["lov:pbl§22-1"],
        "themes": ["ansvarsrett"],
        "keywords": ["sentral", "godkjenning", "foretak", "ansvarsrett"],
        "gold_docs": [
            "dok:data:kdd-2023-23-1820",       # Kommunens adgang unnta ansvarsrett
            "dok:data:kdd-2016-16-1798-2",     # Personlig ansvarsrett
            "data:prop-122-l-2009-2010",       # Forarbeid: sentral godkjenning er frivillig
            "data:rt-2015-276",                # HR: Bori I — tredjepartsansvar foretak
            "data:prop-99-l-2013-2014",        # Forarbeid: §22-1 forenklinger godkjenningsordningen
            "data:forarbeid-pbl-22-1",                 # Forarbeider §22-1 godkjenning av foretak
        ],
        "description": "Kap 22: sentral godkjenning (KDD + forarbeid + HR)",
    },

    # ── 38. Kap 23 — Ansvar i byggesaker ──
    {
        "question": "Hvem er ansvarlig hvis det blir feil i byggeprosjektet — tiltakshaver eller foretaket?",
        "sections": ["lov:pbl§23-1", "lov:pbl§23-3", "lov:pbl§23-8"],
        "themes": ["ansvarsrett"],
        "keywords": ["ansvar", "foretak", "tiltakshaver", "ansvarsrett"],
        "gold_docs": [
            "dok:data:kdd-2023-23-1820",
            "dok:data:kdd-2016-16-1798-2",
            "dok:data:sak10-id2548448",
            "data:hr-2020-312-a",
            "data:rt-2015-276",
            "data:ot-prp-45-2007-2008",
            "data:prop-122-l-2009-2010",
            "dok:data:sak10-id2668777",
            "data:forarbeid-pbl-23-8",                 # Forarbeider §23-8 forskrifter om ansvar
        ],
        "description": "Kap 23: ansvar i byggesaker (KDD + HR Bori I+III + forarbeider)",
    },

    # ── 39. Kap 24 — Kvalitetssikring og kontroll ──
    {
        "question": "Når kreves uavhengig kontroll av byggeprosjektet mitt?",
        "sections": ["lov:pbl§24-1", "lov:pbl§24-2"],
        "themes": [],
        "keywords": ["uavhengig", "kontroll", "prosjektering", "kvalitetssikring"],
        "gold_docs": [
            "dok:data:kdd-2018-18-1449-2",     # Forhåndsvarsel uavhengig kontroll
            "dok:data:sak10-id2548448",        # Ansvarlig søkers samordningsansvar
            "data:h-1-10-byggesaksdelen",      # Rundskriv: byggesaksdelen
            "data:prop-122-l-2009-2010",       # Forarbeid: obligatorisk uavhengig kontroll
            "data:rt-2015-276",                # HR: Bori I — kontrollansvar og tredjepartsansvar
            "data:ot-prp-45-2007-2008",        # Forarbeid: §24-1/§24-2 kvalitetssikring
            "data:forarbeid-pbl-24-1",        # Kompilert forarbeid §24-1 kontroll
        ],
        "description": "Kap 24: uavhengig kontroll (KDD + forarbeider + HR)",
    },

    # ── 40. Kap 25 — Tilsyn ──
    {
        "question": "Kan kommunen føre tilsyn med huset mitt uten at jeg har søkt om noe?",
        "sections": ["lov:pbl§25-1", "lov:pbl§25-2"],
        "themes": ["tilsyn"],
        "keywords": ["tilsyn", "eksisterende", "byggverk", "kommunen"],
        "gold_docs": [
            "dok:data:kdd-2023-23-4688-3",
            "dok:data:somb-2024-682",
            "dok:data:kdd-2022-22-3218-4",
            "data:prop-99-l-2013-2014",
            "data:ot-prp-45-2007-2008",
            "data:prop-122-l-2009-2010",
            "data:lb-2009-6346",
            "data:forarbeid-pbl-25-1",        # Kompilert forarbeid §25-1 tilsynsplikt
        ],
        "description": "Kap 25: kommunalt tilsyn med eksisterende byggverk (KDD + forarbeider)",
    },

    # ── 41. Kap 26 — Opprettelse og endring av eiendom ──
    {
        "question": "Kan jeg dele fra en del av tomten min og selge den som egen eiendom?",
        "sections": ["lov:pbl§26-1"],
        "themes": [],
        "keywords": ["fradeling", "tomt", "eiendom", "oppdeling"],
        "gold_docs": [
            "dok:data:kdd-2017-17-1557-2",
            "dok:data:kdd-2022-22-5204-4",
            "dok:data:kdd-2024-24_562",
            "data:ot-prp-45-2007-2008",
            "data:prop-115-l-2024-2025",
            "data:forarbeid-pbl-26-1",                 # Forarbeider §26-1 fradeling
        ],
        "description": "Kap 26: fradeling og opprettelse av eiendom",
    },

    # ── 42. Kap 33 — Gebyr ──
    {
        "question": "Hvor mye kan kommunen kreve i gebyr for behandling av byggesaken min?",
        "sections": ["lov:pbl§33-1"],
        "themes": [],
        "keywords": ["gebyr", "byggesak", "selvkost", "kommunen"],
        "gold_docs": [
            "dok:data:kdd-2024-24-4130",       # Klageadgang på gebyr
            "dok:data:kdd-2023-23-5028",       # Tilleggsgebyr for merarbeid
            "dok:data:somb-2015-947",          # Gebyrforskrift uten fraviksmulighet
            "dok:data:somb-2012-1166",         # Brudd dokumentasjonskrav gebyr
            "data:forarbeid-pbl-33-1",                 # Forarbeider §33-1 gebyr
        ],
        "description": "Kap 33: gebyrer for byggesaksbehandling",
    },

    # ── 43. Kap 34 — Overgangsbestemmelser ──
    {
        "question": "Gjelder den gamle reguleringsplanen fra 1985 fortsatt under ny plan- og bygningslov?",
        "sections": ["lov:pbl§34-2", "lov:pbl§34-4"],
        "themes": [],
        "keywords": ["overgangsbestemmelse", "gammel", "plan", "rettsvirkning"],
        "gold_docs": [
            "dok:data:somb-2011-2155",
            "dok:data:kdd-2011-11-751-2",
            "dok:data:somb-2014-2809",
            "data:rt-2005-18",
            "dok:data:somb-2011-2413",
            "data:forarbeid-pbl-34-2",                 # Forarbeider §34-2 overgangsbestemmelser
            "data:forarbeid-pbl-34-4",                 # Forarbeider §34-4 ikrafttreden
        ],
        "description": "Kap 34: overgangsbestemmelser og eldre planer",
    },

    # ── 44. Kap 35 — Sluttbestemmelser ──
    {
        "question": "Hvilke lover ble endret da den nye plan- og bygningsloven trådte i kraft?",
        "sections": [],
        "themes": [],
        "keywords": ["endringer", "annet", "lovverk", "ikrafttreden"],
        "gold_docs": [
            "data:prop-122-l-2009-2010",
            "data:h-6-17-lovendringer",
        ],
        "description": "Kap 35: sluttbestemmelser (ingen §§ i graf)",
        "sparse": True,
    },
]

# ── Praktiske cases fra reelle brukerperspektiver ──
# Fyller hull i tema- og kapitteldekning. Gold docs oppdages via loopen.
PRACTICAL_CASES = [
    # ── 45. Søknadsfritt men ulovlig ──
    {
        "question": "Som ansvarlig søker satte jeg opp en liten redskapsbod i tro om at den var unntatt søknadsplikt. Nå sier kommunen at den er i strid med reguleringsplanen og derfor ulovlig. Hvordan kan et søknadsfritt tiltak være ulovlig?",
        "sections": ["lov:pbl§20-5", "lov:pbl§32-1", "lov:sak10§4-1", "lov:sak10§4-1-a"],
        "themes": ["unntak-soknadsplikt", "ulovlighetsoppfoelging"],
        "keywords": ["søknadsfritt", "ulovlig", "reguleringsplan", "bod"],
        "gold_docs": [
            "dok:data:kdd-2018-18-2978-2",  # KDD: §§20-2/20-5, SAK10 §4-1 søknadsplikt hagestuer/pergola
            "dok:data:somb-2024-682",        # Somb: ulovlighetsoppfølging §32-1 vs tilsynsplikt §25-1
        ],
        "description": "Søknadsfrihet vs planstrid — grunnleggende prinsipp",
    },

    # ── 46. Søke før reguleringsplan vedtatt ──
    {
        "question": "Vi planlegger et større utbyggingsprosjekt som krever ny detaljregulering. Kan vi søke om byggetillatelse før reguleringsplanen er endelig vedtatt, eller må vi vente til planen er godkjent?",
        "sections": ["lov:pbl§12-1", "lov:pbl§21-4"],
        "themes": ["plankrav"],
        "keywords": ["detaljregulering", "byggetillatelse", "plankrav", "rekkefølge"],
        "gold_docs": [
            "data:hr-2015-1092-a",
            "data:rt-2000-1066",
            "dok:data:kdd-2024-24-1648",
            "dok:data:somb-2021-894",
        ],
        "description": "Plankrav og rekkefølge — søknad før vedtatt plan",
    },

    # ── 47. Gammel reguleringsplan vs ny kommuneplan ──
    {
        "question": "Eiendommen min omfattes av en gammel reguleringsplan som tillater rekkehus, men i ny kommuneplan er området avsatt til grøntområde. Kan jeg fortsatt bygge rekkehus, eller stopper kommuneplanen det?",
        "sections": ["lov:pbl§11-6", "lov:pbl§12-4", "lov:pbl§34-2"],
        "themes": ["reguleringsplan", "kommuneplan"],
        "keywords": ["reguleringsplan", "kommuneplan", "motstrid", "rettsvirkning"],
        "gold_docs": [
            "data:rt-2005-18",
            "data:rt-1993-278",
            "dok:data:somb-2023-5332",
            "data:ot-prp-32-2007-2008-plandelen",
            "data:rt-2003-764",                        # Reguleringsgaranti — erstatning HR
        ],
        "description": "Plankonflikt — gammel reg.plan vs ny kommuneplan (HR + forarbeid)",
    },

    # ── 48. Tilbygg hytte i strandsonen ──
    {
        "question": "Hytta mi ble bygd før byggeforbudet i strandsonen kom. Nå ønsker jeg å bygge et lite tilbygg, 50 meter fra vannet. Trenger jeg dispensasjon selv om hytta allerede ligger innenfor 100-metersbeltet?",
        "sections": ["lov:pbl§1-8", "lov:pbl§19-2", "lov:pbl§20-1"],
        "themes": ["strandsone", "dispensasjon"],
        "keywords": ["tilbygg", "hytte", "strandsone", "100-meter", "dispensasjon"],
        "gold_docs": [
            "dok:data:kdd-2024-24_3279",
            "dok:data:somb-2024-5496",
            "data:lb-2024-8424",
            "data:ot-prp-32-2007-2008-plandelen",
        ],
        "description": "Strandsone med eksisterende bygg — tilbygg krever dispensasjon? (+ forarbeid)",
    },

    # ── 49. LNF-område og gardsturisme ──
    {
        "question": "Jeg driver en gård i et LNF-område og vil starte et lite gartneri med kafé på eiendommen. Må kommuneplanen endres, eller kan jeg søke dispensasjon for å få dette til?",
        "sections": ["lov:pbl§11-7", "lov:pbl§19-2"],
        "themes": ["LNF-omraade", "dispensasjon"],
        "keywords": ["LNF", "landbruk", "kafé", "dispensasjon", "næringsvirksomhet"],
        "gold_docs": [
            "dok:data:kdd-2024-24_3279",
            "dok:data:kdd-2024-24-797",
            "dok:data:somb-2021-1831",
            "data:rt-2007-257",
            "data:hr-2020-1869-a",                     # LNF-formål sjønære områder — HR
        ],
        "description": "LNF-bruk og dispensasjon — gardsturisme",
    },

    # ── 50. Fremtidig boligområde med tidsbegrensning ──
    {
        "question": "Kommuneplanens arealdel viser at deler av eiendommen min er satt av til 'framtidig boligområde etter 2030'. Betyr det at jeg ikke kan bygge noe der før år 2030?",
        "sections": ["lov:pbl§11-7", "lov:pbl§11-8"],
        "themes": ["kommuneplan", "hensynssone"],
        "keywords": ["framtidig", "boligområde", "kommuneplan", "hensynssone"],
        "gold_docs": [
            "data:lb-2019-43891",
            "data:t-2-09-plandelen",
        ],
        "description": "Kommuneplan — tidsbestemt arealformål",
        "sparse": True,
    },

    # ── 51. Omregulere LNF til bolig ──
    {
        "question": "Hvordan kan jeg få omregulert jordet mitt fra LNF til boligformål i kommuneplanen? Kan jeg selv be kommunen vurdere å endre arealbruken på eiendommen min?",
        "sections": ["lov:pbl§11-5", "lov:pbl§11-15"],
        "themes": ["kommuneplan", "LNF-omraade"],
        "keywords": ["omregulere", "LNF", "bolig", "kommuneplan", "innspill"],
        "gold_docs": [
            "dok:data:somb-2017-1921",
        ],
        "description": "Planprosess — innbyggerinitiativ til planendring",
        "sparse": True,
    },

    # ── 52. Eldre reguleringsplan med formkrav ──
    {
        "question": "Reguleringsplanen fra 1985 sier at alle hus skal ha flatt tak, men de fleste naboene har valmet tak. Må jeg følge plankravet om flatt tak, eller kan jeg søke om å få bygge saltak?",
        "sections": ["lov:pbl§12-4", "lov:pbl§19-2", "lov:pbl§34-2"],
        "themes": ["reguleringsplan", "dispensasjon", "overgangsbestemmelser"],
        "keywords": ["reguleringsplan", "flatt tak", "dispensasjon", "eldre plan"],
        "gold_docs": [
            "data:rt-2005-18",
            "dok:data:somb-2023-5332",
            "dok:data:somb-2014-3445",
            "dok:data:somb-2019-589",
            "data:ot-prp-32-2007-2008-plandelen",
        ],
        "description": "Eldre plan med utdaterte formkrav — dispensasjon (+ forarbeid)",
    },

    # ── 53. Fremtidig vei gjennom tomt ──
    {
        "question": "Reguleringsplanen viser en fremtidig vei tvers gjennom tomta mi. Betyr det at jeg ikke kan sette opp garasje der nå?",
        "sections": ["lov:pbl§12-4", "lov:pbl§15-2"],
        "themes": ["reguleringsplan"],
        "keywords": ["fremtidig", "vei", "båndlegging", "byggerett", "reguleringsplan"],
        "gold_docs": [
            "data:rt-2010-1056",
            "data:rt-1998-416",
            "data:rt-2003-764",
        ],
        "description": "Båndlegging i reguleringsplan — byggerett vs fremtidig formål",
    },

    # ── 54. Bevaring av kulturmiljø ──
    {
        "question": "Jeg er ansvarlig søker for å rehabilitere et hus i et område regulert til bevaring av kulturmiljø. Må vi ha en spesiell tillatelse for å endre på fasaden, eller gjelder vanlige byggesaksregler her?",
        "sections": ["lov:pbl§12-7", "lov:pbl§31-1"],
        "themes": ["eksisterende-byggverk", "reguleringsplan"],
        "keywords": ["bevaring", "kulturmiljø", "fasade", "rehabilitering"],
        "gold_docs": [
            "dok:data:kdd-2023-23-5177",
            "data:prop-110-l-2016-2017",
            "data:forarbeid-pbl-31-1",                 # Forarbeider §31-1 vedlikeholdsplikt
        ],
        "description": "Verneverdi — bevaring kulturmiljø og fasadeendring",
    },

    # ── 55. Tolkning av planbestemmelse ──
    {
        "question": "Reguleringsplanen har uklare formuleringer om takfarge – den sier 'jordfarge' på tak. Kan vi bruke grå takstein som regnes som jordfarget, og hvem avgjør om det er innenfor planen?",
        "sections": ["lov:pbl§12-4", "lov:pbl§12-7"],
        "themes": ["reguleringsplan"],
        "keywords": ["planbestemmelse", "tolkning", "takfarge", "jordfarge"],
        "gold_docs": [
            "data:hr-2022-718-a",
            "dok:data:somb-2012-1852",
            "dok:data:somb-2013-2341",
            "dok:data:somb-2018-3829",
        ],
        "description": "Plantolkning — uklare estetiske bestemmelser",
    },

    # ── 56. Dele tomt uten planendring ──
    {
        "question": "Reguleringsplanen viser én stor tomt, men vi vil dele den i to mindre og bygge to boliger. Kan vi fravike planens tomteinndeling uten å endre selve planen?",
        "sections": ["lov:pbl§12-7", "lov:pbl§26-1"],
        "themes": ["reguleringsplan", "fradeling"],
        "keywords": ["fradeling", "tomteinndeling", "reguleringsplan", "planendring"],
        "gold_docs": [
            "dok:data:somb-2021-2112",
            "dok:data:kdd-2022-22-5204-4",
            "dok:data:somb-2016-713",
            "data:ot-prp-32-2007-2008-plandelen",
            "data:prop-115-l-2024-2025",
        ],
        "description": "Fradeling vs reguleringsplan — tomteinndeling",
    },

    # ── 57. Plankrav for 10 boliger ──
    {
        "question": "Vi ønsker å bygge 10 eneboliger på en eiendom uten detaljregulering, men avsatt til boligformål i kommuneplanen. Kommunen sier vi må lage detaljregulering først. Gjelder det alltid?",
        "sections": ["lov:pbl§12-1"],
        "themes": ["plankrav", "reguleringsplan"],
        "keywords": ["plankrav", "detaljregulering", "boligfelt", "større tiltak"],
        "gold_docs": [
            "data:hr-2015-1092-a",
            "data:rt-2000-1066",
            "dok:data:kdd-2024-24-1648",
            "dok:data:somb-2021-894",
            "data:t-2-09-plandelen",                   # Rundskriv plandelen
        ],
        "description": "Plankrav — når kreves detaljregulering (§12-1 tredje ledd)",
    },

    # ── 58. Utdatert plan som avslagsgrunnlag ──
    {
        "question": "En reguleringsplan fra 1995 gir utbyggingsrett, men politikerne mener planen er utdatert. Kan vi avslå en byggesøknad med begrunnelse at planen ikke lenger er aktuell, uten ny plan eller byggeforbud?",
        "sections": ["lov:pbl§12-4", "lov:pbl§13-1"],
        "themes": ["reguleringsplan"],
        "keywords": ["utdatert", "reguleringsplan", "avslag", "byggesøknad", "utbyggingsrett"],
        "gold_docs": [
            "dok:data:somb-2011-720",
            "dok:data:kdd-2022-22-6460-3",
            "dok:data:somb-2013-2962",
            "dok:data:somb-2023-5332",
        ],
        "description": "Planens gyldighet — kan utdatert plan gi avslag?",
    },

    # ── 59. Dispensasjon fra parkeringskrav ──
    {
        "question": "Reguleringsplanen krever et minimum antall parkeringsplasser for nye boliger. Prosjektet vårt er ved en togstasjon, og vi ønsker færre p-plasser enn planens krav. Kan vi få dispensasjon fra parkeringskravet?",
        "sections": ["lov:pbl§19-2", "lov:pbl§12-7"],
        "themes": ["dispensasjon", "parkering"],
        "keywords": ["dispensasjon", "parkering", "reguleringsplan", "togstasjon"],
        "gold_docs": [
            "dok:data:kdd-2023-23-1848",
            "dok:data:somb-2018-194",
            "data:ot-prp-32-2007-2008-plandelen",
        ],
        "description": "Dispensasjon fra parkeringskrav — kollektivnært",
    },

    # ── 60. Flere dispensasjoner vs planendring ──
    {
        "question": "Prosjektet vårt bryter med reguleringsplanen på flere punkter (både byggehøyde og utnyttelsesgrad). Kan vi søke om flere dispensasjoner på én gang, eller bør vi heller be om planendring?",
        "sections": ["lov:pbl§19-2", "lov:pbl§12-14"],
        "themes": ["dispensasjon", "reguleringsplan"],
        "keywords": ["dispensasjon", "planendring", "byggehøyde", "utnyttelsesgrad"],
        "gold_docs": [
            "dok:data:somb-2015-1365",
            "dok:data:somb-2015-3269",
            "dok:data:somb-2014-3445",
            "data:ot-prp-32-2007-2008-plandelen",
            "data:prop-110-l-2016-2017",
            "data:forarbeid-pbl-19-2",                 # Forarbeider §19-2 dispensasjon
        ],
        "description": "Grensedragning — flere dispensasjoner vs planendring (+ forarbeid)",
    },

    # ── 61. Verneverdig bygård og energikrav ──
    {
        "question": "Vi rehabiliterer en gammel verneverdig bygård, men moderne energikrav vil ødelegge fasaden. Kan vi få dispensasjon fra isolasjons- og energieffektiviseringskravene av hensyn til byggets verneverdige fasade?",
        "sections": ["lov:pbl§19-2", "lov:pbl§31-1", "lov:tek17§14-2"],
        "themes": ["dispensasjon", "eksisterende-byggverk"],
        "keywords": ["verneverdig", "energikrav", "dispensasjon", "fasade", "isolasjon"],
        "gold_docs": [
            "dok:data:kdd-2014-14-6652-2",   # KDD: §31-2 uforholdsmessige kostnader eksist. bygg
            "dok:data:kdd-2023-23-5177",     # KDD: §29-2 visuelle kvaliteter og bevaring
            "data:forarbeid-pbl-19-2",                 # Forarbeider §19-2 dispensasjon
        ],
        "description": "Verneverdi vs energikrav — dispensasjon TEK17",
    },

    # ── 62. Statsforvalter fraråder dispensasjon ──
    {
        "question": "Vi har søkt om dispensasjon fra reguleringsplanen. Statsforvalteren har frarådet dispensasjon. Kan kommunen likevel innvilge den, eller må de følge Statsforvalterens råd?",
        "sections": ["lov:pbl§19-2", "lov:pbl§19-4"],
        "themes": ["dispensasjon"],
        "keywords": ["dispensasjon", "statsforvalter", "fraråde", "innvilge"],
        "gold_docs": [
            "dok:data:somb-2011-2256",
            "dok:data:somb-2014-3266",
            "data:la-2019-8060",
            "dok:data:somb-2018-4760",
        ],
        "description": "Dispensasjon — statsforvalterens rolle og vekt",
    },

    # ── 63. Dispensasjon i etterkant for ulovlig tiltak ──
    {
        "question": "Jeg bygde en større terrasse enn det planen tillater uten å søke først. Kan jeg unngå riving ved å søke om dispensasjon i etterkant?",
        "sections": ["lov:pbl§19-2", "lov:pbl§32-1", "lov:pbl§32-3"],
        "themes": ["dispensasjon", "ulovlighetsoppfoelging"],
        "keywords": ["dispensasjon", "etterkant", "ulovlig", "terrasse", "riving"],
        "gold_docs": [
            "dok:data:kdd-2023-23_1820",
            "data:la-2022-95573",
            "dok:data:somb-2008-1561",
            "dok:data:kdd-2008-08-2303-11",
            "data:rt-2002-209",                        # Sæther-dommen — forholdsmessighet HR
        ],
        "description": "Etterhåndsdispensasjon — ulovlig tiltak",
    },

    # ── 64. Gjenoppføring etter brann ──
    {
        "question": "Huset vårt brant ned i fjor. Kan vi gjenoppføre det slik det var uten en full byggesøknadsprosess, siden det sto et hus der fra før?",
        "sections": ["lov:pbl§20-1", "lov:pbl§31-2"],
        "themes": ["eksisterende-byggverk", "soknadsplikt"],
        "keywords": ["gjenoppføring", "brann", "søknadsplikt", "eksisterende"],
        "gold_docs": [
            "dok:data:kdd-2010-10-2102-3",   # KDD: §31-2 tiltak på eksisterende bebyggelse
            "dok:data:kdd-2014-14-6652-2",   # KDD: §31-2 uforholdsmessige kostnader
            "data:prop-64-l-2020-2021",      # Forarbeid: endringer PBL — eksisterende bygg
            "data:ot-prp-45-2007-2008",      # Forarbeid: §20-1/§31-2 gjenoppføring søknadsplikt
            "data:prop-99-l-2013-2014",      # Forarbeid: §20-1/§31-2 forenklinger
        ],
        "description": "Gjenoppføring etter brann — søknadsplikt og krav (+ forarbeider)",
    },

    # ── 65. Sammenslåing av leiligheter ──
    {
        "question": "Som ansvarlig søker for et borettslag som vil slå sammen to boliger til én: Må det søkes om bruksendring når to leiligheter slås sammen til én boenhet?",
        "sections": ["lov:pbl§20-1", "lov:pbl§20-1-d", "lov:sak10§2-1"],
        "themes": ["bruksendring", "soknadsplikt"],
        "keywords": ["sammenslåing", "leilighet", "boenhet", "bruksendring"],
        "gold_docs": [
            "dok:data:kdd-2022-22-4570-2",   # KDD: bruksendring i boenhet, SAK10 §2-1
            "data:rt-1983-1067",             # HR: bruksendring — definisjon og grenser
            "data:rt-2010-291",              # HR: Vangen Eiendom — bruksendring og søknadsplikt
            "dok:data:kdd-2015-15-1439-2",   # KDD: hyblifisering og bruksendring
        ],
        "description": "Bruksendring — sammenslåing av boenheter",
    },

    # ── 66. Kafé i bolig ──
    {
        "question": "Jeg vurderer å åpne en liten kafé i første etasje i huset mitt. Må jeg søke om bruksendring fra bolig til næringsformål?",
        "sections": ["lov:pbl§20-1", "lov:sak10§2-1"],
        "themes": ["bruksendring", "soknadsplikt"],
        "keywords": ["kafé", "bruksendring", "bolig", "næring"],
        "gold_docs": [
            "data:lf-2024-88140",
            "dok:data:kdd-2018-18-1639-3",
            "dok:data:kdd-2012-12-1270-3",
            "dok:data:kdd-2022-22-4570-2",
            "dok:data:kdd-2015-15-1439-2",
            "dok:data:kdd-2022-22-1943-2",             # Bruksendring eldre bygning KDD
        ],
        "description": "Bruksendring bolig → næring — klassisk case",
    },

    # ── 67. Riving av garasje ──
    {
        "question": "Kan jeg rive en gammel, frittstående garasje på tomta mi uten å søke kommunen om tillatelse?",
        "sections": ["lov:pbl§20-1", "lov:pbl§20-1-e", "lov:pbl§20-5"],
        "themes": ["soknadsplikt"],
        "keywords": ["rive", "garasje", "søknadsplikt", "frittstående"],
        "gold_docs": [
            "data:prop-99-l-2013-2014",
            "dok:data:somb-2022-6138",
            "data:forarbeid-pbl-20-5",                 # Forarbeider §20-5 unntak søknadsplikt
        ],
        "description": "Riving og søknadsplikt — frittstående garasje",
    },

    # ── 68. Reklameskilt på fasade ──
    {
        "question": "Må vi søke kommunen om lov før vi monterer et stort reklameskilt på fasaden?",
        "sections": ["lov:pbl§20-1", "lov:pbl§30-3"],
        "themes": ["soknadsplikt"],
        "keywords": ["skilt", "reklame", "fasade", "søknadsplikt"],
        "gold_docs": [
            "data:h-50-93-skilt-reklame",    # Rundskriv: H-50/93 skilt og reklameinnretninger
            "data:ot-prp-45-2007-2008",      # Forarbeid: §20-1/§30-3 skilt og reklame
            "data:forarbeid-pbl-30-3",                 # Forarbeider §30-3 skilt/reklame
        ],
        "description": "Skilt og reklame — søknadsplikt §30-3 (rundskriv + forarbeid)",
    },

    # ── 69. Fjerning av bærende vegg ──
    {
        "question": "Kunden min vil fjerne en bærende vegg for å få en åpen stue. Må jeg som ansvarlig søker søke om tillatelse for å rive en bærende innervegg?",
        "sections": ["lov:pbl§20-1"],
        "themes": ["soknadsplikt"],
        "keywords": ["bærende", "vegg", "konstruksjon", "søknadsplikt"],
        "gold_docs": [
            "dok:data:kdd-2010-10-2102-3",   # KDD: §31-2 tiltak på eksisterende bebyggelse
        ],
        "description": "Konstruktiv sikkerhet — bærende vegg søknadsplikt",
        "sparse": True,
    },

    # ── 70. Støttemur i nabogrense ──
    {
        "question": "Trengs det byggetillatelse for en to meter høy støttemur i grensen mot naboen?",
        "sections": ["lov:pbl§20-1", "lov:pbl§29-4"],
        "themes": ["soknadsplikt", "avstand-hovedregel", "terrenginngrep"],
        "keywords": ["støttemur", "nabogrense", "avstand", "terreng"],
        "gold_docs": [
            "dok:data:kdd-2024-24-2387",
            "dok:data:somb-2017-839",
            "dok:data:kdd-2017-17-5042-2",
            "data:prop-99-l-2013-2014",
            "data:le-2015-186577",
        ],
        "description": "Terrenginngrep — støttemur og avstandskrav",
    },

    # ── 71. Ett-trinn vs to-trinn søknad ──
    {
        "question": "Hva er forskjellen på en ett-trinnssøknad og en søknad med rammetillatelse og igangsettingstillatelse? Når lønner det seg å bruke to trinn?",
        "sections": ["lov:pbl§21-2", "lov:pbl§21-4"],
        "themes": ["rammetillatelse", "igangsettingstillatelse"],
        "keywords": ["ett-trinn", "rammetillatelse", "igangsettingstillatelse", "søknad"],
        "gold_docs": [
            "dok:data:kdd-2022-22-2504-4",   # KDD: §21-2/§21-4 riving, ferdigattest, nybygg
            "dok:data:kdd-2016-16-2572-2",   # KDD: §21-7/SAK §7-1 tidsfrist søknad om endring
            "data:ot-prp-45-2007-2008",      # Forarbeid: §21-2/§21-4 søknadssystem
            "data:prop-99-l-2013-2014",      # Forarbeid: §21-2/§21-4 forenklinger søknadsprosess
            "data:forarbeid-pbl-21-4",                 # Forarbeider §21-4 behandling av søknad
            "data:forarbeid-pbl-21-2",                 # Forarbeider §21-2 søknad om tillatelse
        ],
        "description": "Søknadssystem — ett-trinn vs ramme+igangsetting (KDD + forarbeider)",
    },

    # ── 72. Vilkår i byggetillatelse ──
    {
        "question": "Vi har fått byggetillatelse med flere vilkår, blant annet om å levere ekstra dokumentasjon før oppstart. Kan kommunen sette slike vilkår, og hva skjer hvis vi starter uten å oppfylle dem?",
        "sections": ["lov:pbl§21-4"],
        "themes": ["byggetillatelse"],
        "keywords": ["vilkår", "byggetillatelse", "dokumentasjon", "oppstart"],
        "gold_docs": [
            "dok:data:kdd-2012-12-994-2",    # KDD: §29-4 vilkårsfastsettelse og dokumentasjon
            "data:hr-2025-1840-a",           # HR: Sande-saken — bortfall av byggetillatelse
            "dok:data:kdd-2015-15-3058-22",  # KDD: §28-1 kommunens adgang til å kreve dokumentasjon
            "data:forarbeid-pbl-21-4",                 # Forarbeider §21-4 behandling av søknad
        ],
        "description": "Vilkårslære — vilkår i byggetillatelse",
    },

    # ── 73. Naboprotester og søknadsbehandling ──
    {
        "question": "Naboen har protestert på byggesøknaden vår i nabovarselet. Betyr det at kommunen vil avslå søknaden, eller kan vi få tillatelse likevel?",
        "sections": ["lov:pbl§21-3", "lov:pbl§21-4"],
        "themes": ["nabovarsel"],
        "keywords": ["nabovarsel", "protest", "merknader", "byggesøknad"],
        "gold_docs": [
            "dok:data:kdd-2020-20_5393",     # KDD: nabovarsel i sameier
            "dok:data:kdd-2016-16-3679-2",   # KDD: §21-4 nabovarsel til panthaver
            "dok:data:kdd-2023-23-4541",     # KDD: §21-7 hva er «merknader»
            "data:forarbeid-pbl-21-3",                 # Forarbeider §21-3 nabovarsling
        ],
        "description": "Nabovarsel — effekt av naboprotester",
    },

    # ── 74. Saksbehandlingsfrist ──
    {
        "question": "Hvor lang tid har kommunen lov til å bruke på å behandle byggesøknaden min? Finnes det frister for saksbehandlingen?",
        "sections": ["lov:pbl§21-7"],
        "themes": ["saksbehandling"],
        "keywords": ["saksbehandlingsfrist", "byggesøknad", "frist", "behandlingstid"],
        "gold_docs": [
            "dok:data:kdd-2014-14-4385-2",
            "dok:data:kdd-2016-16-3302-2",
            "dok:data:kdd-2020-20-3746-4",
            "dok:data:somb-2022-4625",
            "dok:data:kdd-2016-16-2572-2",
            "data:h-13-04-tidsfrister-sanksjoner",
        ],
        "description": "Saksbehandlingsfrister — §21-7",
    },

    # ── 75. Mangelbrev fra kommunen ──
    {
        "question": "Vi fikk brev om at byggesøknaden vår har mangler og at saksbehandlingen er satt på pause. Hva betyr det, og hvor lang tid har vi på å rette opp manglene?",
        "sections": ["lov:pbl§21-4", "lov:pbl§21-6"],
        "themes": ["saksbehandling"],
        "keywords": ["mangler", "søknad", "frist", "komplettering"],
        "gold_docs": [
            "dok:data:kdd-2022-22-729-4",
            "dok:data:kdd-2023-23-2123-2",
            "dok:data:kdd-2020-20-3746-4",
            "dok:data:kdd-2022-22-1354-2",
        ],
        "description": "Mangelbrev — kompletteringsfrist og konsekvens",
    },

    # ── 76. Klage på avslag ──
    {
        "question": "Byggesøknaden vår ble avslått av kommunen. Hvem kan vi klage til, og hvor lang frist har vi for å sende inn klage?",
        "sections": ["lov:pbl§1-9"],
        "themes": ["saksbehandling", "enkeltvedtak"],
        "keywords": ["klage", "avslag", "statsforvalter", "klagefrist"],
        "gold_docs": [
            "data:h-17-92-klage-utsatt-iverksetting",
            "dok:data:somb-2006-2066",
            "dok:data:kdd-2023-23-5218",
            "dok:data:somb-2018-756",
            "data:forarbeid-pbl-1-9",                  # Forarbeider §1-9 klage
        ],
        "description": "Klage på byggesaksvedtak — frist og instans",
    },

    # ── 77. Naboklage på innvilget tillatelse ──
    {
        "question": "Vi har fått innvilget byggetillatelse. Er vedtaket endelig, eller kan naboer klage og stoppe prosjektet vårt?",
        "sections": ["lov:pbl§21-4", "lov:pbl§1-9"],
        "themes": ["nabovarsel", "enkeltvedtak"],
        "keywords": ["klage", "tillatelse", "nabo", "vedtak", "rettskraft"],
        "gold_docs": [
            "data:h-17-92-klage-utsatt-iverksetting",
            "dok:data:somb-2022-2305",
            "dok:data:somb-2010-14",
            "data:forarbeid-pbl-1-9",                  # Forarbeider §1-9 klage
        ],
        "description": "Klagerett — naboklage på byggetillatelse",
    },

    # ── 78. Uanmeldt tilsyn ──
    {
        "question": "Kan kommunen ta en byggeplass på uanmeldt tilsyn uten å gi forhåndsvarsel, eller må de informere tiltakshaver først?",
        "sections": ["lov:pbl§25-1", "lov:pbl§25-2"],
        "themes": ["tilsyn"],
        "keywords": ["tilsyn", "uanmeldt", "forhåndsvarsel", "byggeplass"],
        "gold_docs": [
            "data:lb-2009-6346",             # LG: erstatning manglende kontroll brukstillatelse
            "dok:data:kdd-2023-23-4688-3",   # KDD: §25-1 tilsyn flomveier i byggesak
            "dok:data:somb-2024-682",        # Somb: tilsyn vs ulovlighetsoppfølging §32-1/§25-1
            "dok:data:kdd-2022-22-3218-4",   # KDD: §25-2 sakkyndig bistand på tiltakshavers regning
            "data:prop-99-l-2013-2014",      # Forarbeid: §25-1/§25-2 tilsyn
            "data:forarbeid-pbl-25-1",                 # Forarbeider §25-1 tilsynsplikt
        ],
        "description": "Tilsyn — uanmeldt kontroll og forhåndsvarsel",
    },

    # ── 79. Privat avløpsløsning ──
    {
        "question": "Vi har bygd nytt hus uten offentlig avløp. Kommunen sier vi må installere minirenseanlegg. Er det påbudt med egen renseløsning når det ikke finnes kommunalt avløpsnett?",
        "sections": ["lov:pbl§27-2"],
        "themes": ["infrastruktur-tilknytning"],
        "keywords": ["avløp", "minirenseanlegg", "privat", "renseløsning"],
        "gold_docs": [
            "dok:data:kdd-2023-23-2429-2",
            "dok:data:kdd-2022-22-5998-3",
            "dok:data:kdd-2022-22-6571-3",
            "data:h-01-06-opparbeidelse",
            "dok:data:somb-2014-3195",
            "data:forarbeid-pbl-27-2",                 # Forarbeider §27-2 avløp
        ],
        "description": "Privat VA — avløpskrav uten kommunalt nett",
    },

    # ── 80. Adkomst for utrykningskjøretøy ──
    {
        "question": "Adkomsten til tomta vår er en smal, privat grusvei. Kan kommunen avslå byggesøknaden hvis ikke veien utbedres, av hensyn til brannbiler?",
        "sections": ["lov:pbl§27-4", "lov:pbl§18-1"],
        "themes": ["infrastruktur-tilknytning"],
        "keywords": ["adkomst", "brannbil", "vei", "utrykningskjøretøy"],
        "gold_docs": [
            "dok:data:kdd-2024-24-2470",
            "dok:data:kdd-2024-24-1787",
            "data:h-01-06-opparbeidelse",
            "dok:data:kdd-2022-22-1407-2",
            "dok:data:kdd-2020-20-3814-4",
            "data:forarbeid-pbl-18-1",                 # Forarbeider §18-1 opparbeidelse
        ],
        "description": "Adkomstkrav — utrykningskjøretøy og byggetillatelse",
    },

    # ── 81. Tvangstilkobling kommunalt VA ──
    {
        "question": "Vi har privat brønn og septiktank på hytta. Nå har kommunen lagt vann- og avløpsledninger i området. Kan de tvinge oss til å koble til det kommunale nettet?",
        "sections": ["lov:pbl§27-1", "lov:pbl§27-2"],
        "themes": ["infrastruktur-tilknytning"],
        "keywords": ["tilknytningsplikt", "kommunalt", "vann", "avløp", "brønn"],
        "gold_docs": [
            "dok:data:kdd-2022-22-1011-3",
            "dok:data:kdd-2024-24-4205-5",
            "data:h-01-06-opparbeidelse",
            "dok:data:somb-2018-3058",
            "dok:data:kdd-2011-11-312-2",
            "dok:data:kdd-2022-22-732-2",
            "data:forarbeid-pbl-27-1",                 # Forarbeider §27-1 vannforsyning
            "data:forarbeid-pbl-27-2",                 # Forarbeider §27-2 avløp
        ],
        "description": "Tilknytningsplikt — tvangstilkobling kommunalt VA",
    },

    # ── 82. Kvikkleire og byggetillatelse ──
    {
        "question": "Tomta vår ligger i et område med kvikkleire. Hvilke undersøkelser og tiltak kreves for at vi skal få byggetillatelse her?",
        "sections": ["lov:pbl§28-1", "lov:tek17§7-3"],
        "themes": ["naturfare"],
        "keywords": ["kvikkleire", "grunnundersøkelse", "geoteknikk", "fare"],
        "gold_docs": [
            "dok:data:kdd-2014-14-1637",     # KDD: §28-1 utbygging i fareområde
            "dok:data:kdd-2015-15-3058-22",  # KDD: §28-1 dokumentasjon sikkerhet mot fare
            "data:h-5-18-samfunnssikkerhet", # Rundskriv: samfunnssikkerhet i planlegging
            "dok:data:kdd-2015-15-4970-2",   # KDD: §28-1 gravetiltak kvikkleireområder
            "data:forarbeid-pbl-28-1",                 # Forarbeider §28-1 byggegrunn
            "dok:data:kdd-2015-15-3058-7",             # Fradeling i fareområde §28-1 KDD
        ],
        "description": "Geoteknikk — kvikkleire og dokumentasjonskrav",
    },

    # ── 83. Skjemmende naboeienddom ──
    {
        "question": "Naboens eiendom ser ut som en skraphaug med bilvrak og rot. Kan kommunen pålegge ham å rydde opp på tomta si?",
        "sections": ["lov:pbl§28-4"],
        "themes": [],
        "keywords": ["vedlikehold", "ubebygd", "areal", "pålegg", "skjemmende"],
        "gold_docs": [
            "dok:data:somb-2011-870",
            "dok:data:kdd-2019-19-5053-3",
            "dok:data:kdd-2013-13-1048-2",
            "data:forarbeid-pbl-28-4",                 # Forarbeider §28-4 sikring
        ],
        "description": "Vedlikeholdsplikt ubebygd areal — §28-4",
        "sparse": True,
    },

    # ── 84. Solforhold og nabobygg ──
    {
        "question": "Naboen har bygget et stort hus som skygger for sola i hagen vår. Er det lovlig? Tar ikke kommunen hensyn til solforhold for naboene?",
        "sections": ["lov:pbl§29-1", "lov:pbl§29-2"],
        "themes": [],
        "keywords": ["sol", "skygge", "nabo", "estetikk", "hensyn"],
        "gold_docs": [
            "data:h-07-97-estetikk",
            "dok:data:kdd-2023-23-5177",
            "dok:data:kdd-2022-22-1719-2",
            "dok:data:kdd-2022-22-4185-2",
            "dok:data:kdd-2017-17-402-8",
            "data:forarbeid-pbl-29-1",                 # Forarbeider §29-1 plassering/høyde
        ],
        "description": "Solforhold og nabointeresser — §29-1/§29-2",
    },

    # ── 85. Estetikk som avslagsgrunnlag ──
    {
        "question": "Kan kommunen avslå en byggesøknad fordi det planlagte huset har en arkitektur som ikke passer inn i nabolaget?",
        "sections": ["lov:pbl§29-2"],
        "themes": [],
        "keywords": ["estetikk", "arkitektur", "avslag", "tilpasning", "omgivelser"],
        "gold_docs": [
            "dok:data:kdd-2023-23-5177",
            "data:h-07-97-estetikk",
            "dok:data:kdd-2019-19-3943-4",
            "dok:data:kdd-2022-22-1719-2",
            "dok:data:kdd-2017-17-402-8",
            "data:forarbeid-pbl-29-2",                 # Forarbeider §29-2 visuelle kvaliteter
        ],
        "description": "Estetikkravet §29-2 — arkitektonisk tilpasning",
    },

    # ── 86. Kjellerleilighet — dagslys og rømning ──
    {
        "question": "Jeg planlegger å innrede en kjellerleilighet, men kjelleren har bare små vinduer og ingen egen utgang. Finnes det krav til dagslys og rømningsvei som kan hindre godkjenning?",
        "sections": ["lov:pbl§20-1", "lov:tek17§13-1", "lov:tek17§13-12"],
        "themes": ["bruksendring"],
        "keywords": ["kjeller", "dagslys", "rømningsvei", "oppholdsrom", "vinduer"],
        "gold_docs": [
            "dok:data:kdd-2016-16-4200-2",   # KDD: §29-4 vindu og endret bruk kjeller
            "dok:data:kdd-2016-16-524-2",    # KDD: §29-5 forsvarlig planløsning bruksendring
            "dok:data:kdd-2022-22-4570-2",   # KDD: bruksendring boenhet SAK10 §2-1
            "dok:data:kdd-2023-23-2527",     # KDD: §31-2 slokkeanlegg nye boenheter
        ],
        "description": "Kjellerleilighet — TEK17 dagslys og rømning",
    },

    # ── 87. Anneks og brannkrav ──
    {
        "question": "Vi planlegger å bygge et anneks bare tre meter fra hovedhuset. Finnes det brannkrav som gjør at vi må bygge brannvegg eller øke avstanden?",
        "sections": ["lov:pbl§29-4", "lov:tek17§11-4"],
        "themes": ["brannsikkerhet", "avstand-hovedregel"],
        "keywords": ["anneks", "brann", "brannvegg", "avstand", "branncelle"],
        "gold_docs": [
            "dok:data:kdd-2024-24-2387",
            "dok:data:kdd-2022-22-6331-4",
            "dok:data:kdd-2019-19-6163-2",
            "data:h-8-15-avstandskrav",
        ],
        "description": "Brannsikkerhet — avstand mellom bygg og brannkrav",
    },

    # ── 88. Universell utforming nybygg ──
    {
        "question": "Må huset utformes med rullestolrampe og brede dører selv om ingen av beboerne er rullestolbrukere?",
        "sections": ["lov:pbl§29-3", "lov:tek17§12-1"],
        "themes": ["universell-utforming"],
        "keywords": ["universell", "utforming", "rullestol", "tilgjengelighet"],
        "gold_docs": [
            "data:forarbeid-pbl-29-3",                 # Forarbeider §29-3 universell utforming
        ],
        "description": "Universell utforming — krav til nye boliger",
        "sparse": True,
    },

    # ── 89. Byggfeil og kommuneansvar ──
    {
        "question": "Det nye påbygget vårt lekket vann fra taket selv om kommunen godkjente byggesøknaden. Kan vi holde kommunen ansvarlig, eller er det bare entreprenøren som har ansvaret?",
        "sections": ["lov:pbl§29-1", "lov:pbl§23-1"],
        "themes": ["ansvarsrett"],
        "keywords": ["byggfeil", "ansvar", "kommune", "entreprenør", "lekkasje"],
        "gold_docs": [
            "dok:data:kdd-2014-14-5639-2",
            "data:hr-2017-1834-a",
            "data:hr-2021-2201-a",
            "data:prop-122-l-2009-2010",
            "dok:data:kdd-2016-16-1798-2",
            "data:forarbeid-pbl-23-1",                 # Forarbeider §23-1 tiltakshavers ansvar
        ],
        "description": "Ansvarsfordeling — kommune vs entreprenør ved byggfeil",
    },

    # ── 90. Uvanlig byggemetode ──
    {
        "question": "Vi vurderer å bygge huset med en uvanlig metode (f.eks. halmballer eller fraktcontainere). Kan kommunen nekte en slik løsning selv om vi dokumenterer at alle tekniske krav oppfylles?",
        "sections": ["lov:pbl§29-1", "lov:tek17§2-2"],
        "themes": [],
        "keywords": ["uvanlig", "byggemetode", "dokumentasjon", "funksjonsbasert"],
        "gold_docs": [
            "data:h-20-95-samlerundskriv",   # Rundskriv: samlerundskriv byggesak
        ],
        "description": "Innovasjon — funksjonsbaserte krav og uvanlige løsninger",
        "sparse": True,
    },

    # ── 91. Driftsbygning i landbruket ──
    {
        "question": "Jeg skal bygge et nytt fjøs på gården. Gjelder de vanlige byggesøknadsreglene for driftsbygninger i landbruket, eller finnes det forenklede regler?",
        "sections": ["lov:pbl§20-1", "lov:pbl§30-1", "lov:sak10§4-3"],
        "themes": [],
        "keywords": ["driftsbygning", "landbruk", "fjøs", "unntak", "søknadsplikt"],
        "gold_docs": [
            "dok:data:kdd-2024-24-1648",    # KDD: driftsbygning landbruk søknadsplikt
            "dok:data:sak10-id2917905",      # SAK10 § 4-3: unntak driftsbygninger
            "data:forarbeid-pbl-30-1",                 # Forarbeider §30-1 landbruksbygg
        ],
        "description": "Landbruksbygg — forenklede regler for driftsbygninger",
    },

    # ── 92. Midlertidig brakke under renovering ──
    {
        "question": "Mens vi pusser opp huset, vil vi bo i en brakke på tomta i ca seks måneder. Må vi søke om lov til å ha en midlertidig brakkebolig på eiendommen?",
        "sections": ["lov:pbl§20-1", "lov:pbl§30-5"],
        "themes": ["midlertidig-tiltak"],
        "keywords": ["brakke", "midlertidig", "renovering", "bolig"],
        "gold_docs": [
            "dok:data:kdd-2014-14-1518",     # KDD: midlertidig tiltak §30-5
            "dok:data:kdd-2014-14-1269-3",   # KDD: midlertidige tiltak varighet
            "dok:data:kdd-2021-21-5812-2",   # KDD: midlertidig bruksendring
        ],
        "description": "Midlertidig bolig under renovering — §30-5",
    },

    # ── 93. Fritidsbolig som helårsbolig ──
    {
        "question": "Hytta vår ligger i et område regulert til fritidsbebyggelse. Kan vi folkeregistrere oss der og bo i hytta fast hele året, eller er det ulovlig?",
        "sections": ["lov:pbl§20-1", "lov:sak10§2-1", "lov:pbl§12-4"],
        "themes": ["bruksendring", "reguleringsplan"],
        "keywords": ["fritidsbolig", "helårsbolig", "bruksendring", "folkeregistrere"],
        "gold_docs": [
            "dok:data:kdd-2022-22-1943-2",   # KDD: bruksendring fritidsbolig helårsbolig
            "dok:data:kdd-2015-15-1439-2",   # KDD: fritidsbolig bruksendring
            "dok:data:kdd-2022-22-4570-2",   # KDD: bruksendring boenhet
            "dok:data:kdd-2012-12-1270-3",             # Bruksendring LNF hytte→bolig KDD
        ],
        "description": "Fritidsbolig til helårsbolig — bruksendring og plan",
    },

    # ── 94. Tilbakevirkende krav — rekkverk ──
    {
        "question": "Kommunen har gitt oss pålegg om å høyne rekkverket på den gamle verandaen vår fordi det ikke oppfyller dagens høydekrav. Må vi bygge om rekkverket selv om verandaen har vært slik i 60 år?",
        "sections": ["lov:pbl§31-3", "lov:pbl§31-4"],
        "themes": ["eksisterende-byggverk"],
        "keywords": ["rekkverk", "pålegg", "tilbakevirkende", "eldre", "krav"],
        "gold_docs": [
            "dok:data:kdd-2013-13-1048-2",   # KDD: pålegg eksisterende bygg §31-4
            "dok:data:kdd-2023-23-4274-3",   # KDD: tilbakevirkende krav eksisterende
            "data:prop-64-l-2020-2021",      # Forarbeid: endringer kap 31
            "data:forarbeid-pbl-31-4",                 # Forarbeider §31-4 pålegg utbedring
            "data:forarbeid-pbl-31-3",                 # Forarbeider §31-3 sikring/istandsetting
        ],
        "description": "Tilbakevirkende krav — §31-3/§31-4 på eksisterende bygg",
    },

    # ── 95. Heis i eldre boligblokk ──
    {
        "question": "Boligblokka vår fra 1970 mangler heis. Kan eldre beboere kreve at borettslaget installerer heis på grunn av reglene om universell utforming?",
        "sections": ["lov:pbl§31-4", "lov:tek17§12-1"],
        "themes": ["universell-utforming", "eksisterende-byggverk"],
        "keywords": ["heis", "universell", "utforming", "boligblokk", "ettermontering"],
        "gold_docs": [
            "dok:data:kdd-2023-23-2527",     # KDD: universell utforming eksisterende
            "dok:data:kdd-2022-22-5620-3",   # KDD: UU krav eldre bygninger
            "data:forarbeid-pbl-31-4",                 # Forarbeider §31-4 pålegg
        ],
        "description": "UU og eksisterende bygg — heis i eldre blokk",
    },

    # ── 96. Lovlig da bygd, nye regler nå ──
    {
        "question": "Eneboligen vår ble godkjent og oppført på 1980-tallet. Nå klager en nabo på at huset ligger for nær veien etter dagens regler. Kan kommunen kreve endringer når huset var lovlig da det ble bygd?",
        "sections": ["lov:pbl§31-1"],
        "themes": ["eksisterende-byggverk"],
        "keywords": ["lovlig", "oppført", "nye regler", "tilbakevirkende", "avstand"],
        "gold_docs": [
            "dok:data:kdd-2013-13-1162-2",
            "dok:data:somb-2011-3124",
            "data:prop-64-l-2020-2021",
        ],
        "sparse": True,
        "description": "Rettslig lovlighet over tid — lovlig da bygd",
    },

    # ── 97. Oppgradering gammel hytte ──
    {
        "question": "Hvilke krav gjelder når vi pusser opp en gammel hytte fra 1975 med dårlig isolasjon? Må hele hytta oppgraderes til dagens standard dersom vi vil bruke den mer om vinteren?",
        "sections": ["lov:pbl§31-2", "lov:pbl§31-4"],
        "themes": ["eksisterende-byggverk"],
        "keywords": ["oppgradering", "hytte", "isolasjon", "standard", "vedlikehold"],
        "gold_docs": [
            "dok:data:kdd-2023-23-4274-3",   # KDD: krav ved oppgradering §31-2
            "dok:data:kdd-2010-10-2102-3",   # KDD: hovedombygging vedlikehold
            "data:prop-64-l-2020-2021",      # Forarbeid: endringer kap 31
            "dok:data:kdd-2022-22-1943-2",   # KDD: bruksendring oppgradering
            "data:forarbeid-pbl-31-4",                 # Forarbeider §31-4 pålegg
        ],
        "description": "Oppgradering eksisterende — grensen for krav etter §31-2",
    },

    # ── 98. Falleferdig bygning ──
    {
        "question": "Det står en falleferdig, tom bygning i nabolaget vårt som er skjemmende og potensielt farlig. Kan kommunen pålegge eieren å sikre eller rive den?",
        "sections": ["lov:pbl§31-5", "lov:pbl§28-4"],
        "themes": [],
        "keywords": ["falleferdig", "sikring", "riving", "pålegg", "farlig"],
        "gold_docs": [
            "dok:data:kdd-2013-13-1048-2",   # KDD: sikring falleferdig §31-5
            "dok:data:somb-2012-1175",        # Somb: pålegg sikring/riving
            "dok:data:kdd-2015-15-1054-2",   # KDD: kommunens pålegg farlig bygg
            "data:forarbeid-pbl-31-5",                 # Forarbeider §31-5 avslå riving
            "data:forarbeid-pbl-28-4",                 # Forarbeider §28-4 sikring farlig bygning
        ],
        "description": "Sikring og riving — §31-5 falleferdige bygninger",
    },

    # ── 99. Vernet hus og vindusbytte ──
    {
        "question": "Huset vårt er fra 1850 og regulert til bevaring. Vi ønsker å bytte ut de gamle vinduene med nye kopier. Må vi søke om lov før vi skifter vinduene i et vernet bygg?",
        "sections": ["lov:pbl§31-1", "lov:pbl§12-7"],
        "themes": ["eksisterende-byggverk", "reguleringsplan"],
        "keywords": ["vernet", "bevaring", "vindu", "bytte", "søknadsplikt"],
        "gold_docs": [
            "dok:data:kdd-2023-23-5177",     # KDD: vedlikehold bevaringsverdig bygg
            "data:prop-110-l-2016-2017",     # Forarbeid: kulturminner/vern i pbl
            "data:forarbeid-pbl-31-1",                 # Forarbeider §31-1 vedlikeholdsplikt
        ],
        "description": "Vern og vedlikehold — vindusskifte i bevaringsverdig bygg",
    },

    # ── 100. Ulovlig garasje i 10 år ──
    {
        "question": "Vi har oppdaget et ulovlig oppført garasjebygg som har stått i 10 år. Kan vi pålegge eieren å rive det nå, eller er det for sent å gripe inn?",
        "sections": ["lov:pbl§32-1", "lov:pbl§32-3"],
        "themes": ["ulovlighetsoppfoelging"],
        "keywords": ["ulovlig", "garasje", "foreldelse", "riving", "pålegg"],
        "gold_docs": [
            "data:h-03-01-ulovlighetsoppfoelging",  # Rundskriv: ulovlighetsoppfølging
            "dok:data:kdd-2008-08-2303-11",  # KDD: ulovlig tiltak oppfølging
            "dok:data:somb-2018-4398",        # Somb: ulovlighetsoppfølging foreldelse
            "data:rt-2002-209",               # HR: foreldelse ulovlig byggetiltak
            "data:forarbeid-pbl-32-3",                 # Forarbeider §32-3 pålegg retting/stans
        ],
        "description": "Ulovlighetsoppfølging — foreldelse og tidsfrist",
    },

    # ── 101. Etterfølgende søknad etter ulovlig bygging ──
    {
        "question": "Jeg satte opp en bod uten å søke, men angrer nå. Bør jeg melde fra til kommunen og søke om tillatelse i ettertid, eller risikerer jeg gebyr uansett?",
        "sections": ["lov:pbl§32-1", "lov:pbl§20-1", "lov:pbl§32-8"],
        "themes": ["ulovlighetsoppfoelging", "soknadsplikt"],
        "keywords": ["etterfølgende", "søknad", "ulovlig", "overtredelsesgebyr"],
        "gold_docs": [
            "dok:data:kdd-2023-23_1820",     # KDD: etterfølgende søknad
            "dok:data:somb-2022-6138",        # Somb: ulovlig tiltak søknad i ettertid
            "dok:data:kdd-2024-24-183-4",    # KDD: overtredelsesgebyr
            "data:hr-2021-797-a",            # HR: ulovlighetsoppfølging
        ],
        "description": "Etterfølgende søknad — selvmelding av ulovlig tiltak",
    },

    # ── 102. Ny eier arver ulovlig tiltak ──
    {
        "question": "En ny huseier har 'arvet' et ulovlig bygget tiltak fra forrige eier. Må den nye eieren stå ansvarlig og risikere gebyr?",
        "sections": ["lov:pbl§32-1", "lov:pbl§32-8"],
        "themes": ["ulovlighetsoppfoelging"],
        "keywords": ["ny eier", "arvet", "ulovlig", "ansvar", "overtredelsesgebyr"],
        "gold_docs": [
            "dok:data:kdd-2019-19-1856-8",   # KDD: ansvar ny eier ulovlig tiltak
            "data:hr-2021-797-a",            # HR: eieransvar ulovlig bygg
            "data:h-03-01-ulovlighetsoppfoelging",  # Rundskriv: ulovlighetsoppfølging
            "data:lb-2016-76112",            # LG: ny eier overtredelsesgebyr
            "data:forarbeid-pbl-32-8",                 # Forarbeider §32-8 overtredelsesgebyr
        ],
        "description": "Eieransvar — ny eier av eiendom med ulovlig tiltak",
    },
]

# ── Eiendomsutviklere og ansvarlig søkere: unntak fra søknadsplikt ──
# Spesielt relevante for profesjonelle aktører som jobber med SAK10 kap. 4.
REAL_ESTATE_EXEMPTION_CASES = [
    # ── 103. Garasje under 50 m² — hva er «frittliggende»? ���─
    {
        "question": "Vi skal bygge en carport på 40 m² med én vegg mot hovedhuset. Er den fortsatt frittliggende etter SAK10 § 4-1 bokstav a, eller blir den et søknadspliktig tilbygg?",
        "sections": ["lov:sak10§4-1", "lov:sak10§4-1-a", "lov:pbl§20-5"],
        "themes": ["unntak-soknadsplikt"],
        "keywords": ["frittliggende", "carport", "tilbygg", "sammenbygget", "søknadsfritt"],
        "gold_docs": [
            "dok:data:kdd-2019-19-5689-3",   # KDD: om når en bygning er "frittliggende"
            "dok:data:kdd-2022-22-6368-4",   # KDD: garasje frittliggende med konstruksjon
            "dok:data:kdd-2018-18-4565-2",   # KDD: bod forbundet med levegg — frittliggende?
            "dok:data:kdd-2020-20-6033-2",   # KDD: søknadsplikt tilbygg til frittliggende
            "data:prop-99-l-2013-2014",      # Forarbeid: forenklinger søknadsplikt
        ],
        "description": "Frittliggende-vilkåret — carport/garasje mot hovedbygg",
    },

    # ── 104. Flere søknadsfrie tiltak på samme tomt ──
    {
        "question": "Som eiendomsutvikler har vi satt opp en garasje på 50 m², en bod på 15 m² og en levegg — alt søknadsfritt. Nå vil vi bygge terrasse også. Er det en grense for hvor mange søknadsfrie tiltak man kan ha på én eiendom?",
        "sections": ["lov:sak10§4-1", "lov:pbl§20-5"],
        "themes": ["unntak-soknadsplikt"],
        "keywords": ["flere", "tiltak", "kombinasjon", "antall", "samlet"],
        "gold_docs": [
            "dok:data:sak10-id3059359",      # SAK10: antall tiltak og kombinasjon av tiltak
            "dok:data:kdd-2015-15-3246-2",   # KDD: unntak kan føre til søknadsplikt samlet
            "dok:data:kdd-2017-17-1339-2",   # KDD: generelt om forenklinger og unntak
            "dok:data:sak10-id3077776",      # SAK10: saksbehandling av søknadsfrie tiltak
        ],
        "description": "Kumulering av søknadsfrie tiltak — samlet vurdering",
    },

    # ���─ 105. Tilbygg under 15 m² — hva teller som areal? ──
    {
        "question": "Vi vil bygge et tilbygg på 14 m² BRA til en enebolig. Tilbygget skal ha en liten åpen inngangsparti over. Teller overbygget inngangsparti med i de 15 m², og er det BRA eller BYA som gjelder for grensen i SAK10 § 4-1 b?",
        "sections": ["lov:sak10§4-1", "lov:sak10§4-1-b", "lov:pbl§20-5"],
        "themes": ["unntak-soknadsplikt"],
        "keywords": ["tilbygg", "15 m²", "BRA", "BYA", "areal", "beregning"],
        "gold_docs": [
            "dok:data:kdd-2020-20-6033-2",   # KDD: søknadsplikt tilbygg frittliggende
            "dok:data:sak10-id3077778",      # SAK10: mikrohus, avstand, tilbygg
            "dok:data:kdd-2017-17-1339-2",   # KDD: forenklinger og unntak søknadsplikt
            "data:prop-99-l-2013-2014",      # Forarbeid: forenklinger byggesaksregler
        ],
        "description": "Tilbygg 15 m² — arealberegning BRA/BYA",
    },

    # ── 106. Innglassing av balkong — søknadsplikt? ──
    {
        "question": "Borettslaget vil glasse inn alle balkongene i blokka. Er innglassing av eksisterende balkong søknadspliktig, eller kan det unntas som tiltak på eksisterende byggverk etter SAK10 § 4-1?",
        "sections": ["lov:sak10§4-1", "lov:pbl§20-1", "lov:pbl§20-5"],
        "themes": ["unntak-soknadsplikt", "soknadsplikt"],
        "keywords": ["innglassing", "balkong", "fasadeendring", "søknadsplikt"],
        "gold_docs": [
            "dok:data:kdd-2018-18-3013-2",   # KDD: søknadsplikt for innglassing balkong
            "dok:data:kdd-2017-17-1339-2",   # KDD: forenklinger og unntak
            "dok:data:kdd-2018-18-3480-3",   # KDD: fasadeendring på garasje søknadsplikt
        ],
        "description": "Innglassing balkong — fasadeendring vs unntak",
    },

    # ── 107. Avstandskrav 1 m for søknadsfrie tiltak ──
    {
        "question": "Vi planlegger en frittliggende garasje på 48 m² som ansvarlig søker har tegnet inn 0,8 m fra nabogrensen. Kan vi plassere et søknadsfritt bygg nærmere enn 1 meter fra grensen hvis naboen samtykker?",
        "sections": ["lov:sak10§4-1", "lov:sak10§4-1-a", "lov:pbl§29-4"],
        "themes": ["unntak-soknadsplikt", "avstand-hovedregel"],
        "keywords": ["avstand", "1 meter", "nabogrense", "søknadsfritt", "samtykke"],
        "gold_docs": [
            "dok:data:kdd-2022-22-6331-4",   # KDD: måling avstand, SAK §4-1
            "dok:data:kdd-2019-19-6163-2",   # KDD: avstandskrav tilbygg
            "dok:data:kdd-2017-17-1539-2",   # KDD: rundskriv H-8/15 avstandskrav
            "data:h-8-15-avstandskrav",      # Rundskriv: avstandskrav
            "dok:data:kdd-2020-20-281-2",    # KDD: avstandskrav SAK10 §4-1
        ],
        "description": "Avstandskrav 1 m — søknadsfrie tiltak og nabosamtykke",
    },

    # ── 108. Reguleringsplan trumfer søknadsfrihet ──
    {
        "question": "Reguleringsplanen for området har en bestemmelse om at det kun kan oppføres én bygning per tomt. Betyr det at vi ikke kan sette opp en søknadsfri garasje i tillegg til boligen, selv om SAK10 § 4-1 a i utgangspunktet tillater det?",
        "sections": ["lov:sak10§4-1", "lov:sak10§4-1-a", "lov:pbl§12-4", "lov:pbl§20-5"],
        "themes": ["unntak-soknadsplikt", "reguleringsplan"],
        "keywords": ["reguleringsplan", "planbestemmelse", "unntak", "overstyrer", "garasje"],
        "gold_docs": [
            "dok:data:kdd-2023-23-3414-2",   # KDD: søknadsplikt innhegning vs reguleringsplan
            "dok:data:kdd-2015-15-3246-2",   # KDD: unntatt tiltak kan føre til søknadsplikt
            "dok:data:kdd-2018-18-2978-2",   # KDD: søknadsplikt hagestue/pergola
            "dok:data:kdd-2017-17-1339-2",   # KDD: forenklinger og unntak generelt
        ],
        "description": "Planbestemmelse vs søknadsfrihet — reguleringsplan trumfer",
    },

    # ── 109. Solcelleanlegg på tak — søknadsfritt? ──
    {
        "question": "Vi utvikler et boligprosjekt og vil montere solcellepaneler på takene. Er solcelleanlegg på eksisterende bygning søknadsfritt, og gjelder det samme hvis panelene stikker opp over gesimshøyden?",
        "sections": ["lov:sak10§4-1", "lov:pbl§20-5", "lov:pbl§20-1"],
        "themes": ["unntak-soknadsplikt"],
        "keywords": ["solcelle", "solenergi", "tak", "gesimshøyde", "søknadsfritt"],
        "gold_docs": [
            "dok:data:sak10-id2959512",      # SAK10: søknadsplikt solenergianlegg
            "dok:data:kdd-2023-23-5591-2",   # KDD: høydebegrensninger solcelle flatt tak
            "dok:data:kdd-2015-15-3336-2",   # KDD: tiltak unntatt søknadsplikt
        ],
        "description": "Solcelleanlegg — unntak vs gesimshøyde og fasadeendring",
    },

    # ── 110. Meldeplikt og dokumentasjon etter søknadsfritt tiltak ──
    {
        "question": "Vi har bygd en frittliggende garasje på 50 m² uten å søke, slik SAK10 § 4-1 tillater. Men hva må vi melde til kommunen etterpå, og innen hvilken frist? Hva skjer hvis vi glemmer å melde inn?",
        "sections": ["lov:sak10§4-1"],
        "themes": ["unntak-soknadsplikt"],
        "keywords": ["meldeplikt", "fire uker", "frist", "dokumentasjon", "kommune"],
        "gold_docs": [
            "dok:data:sak10-id2959989",      # SAK10: frist for å melde inn søknadsfrie tiltak
            "dok:data:sak10-id3077776",      # SAK10: saksbehandling søknadsfrie tiltak
            "dok:data:kdd-2017-17-1339-2",   # KDD: forenklinger og regelverk unntak
        ],
        "description": "Meldeplikt 4 uker — søknadsfrie tiltak dokumentasjon",
    },

    # ── 111. Levegg og innhegning — grensedragning ──
    {
        "question": "Vi skal sette opp en 1,7 m høy levegg på 8 meter langs nabogrensen, og et gjerde mot veien på 1,4 m. Er begge deler søknadsfritt, og gjelder ulike regler for levegg vs gjerde?",
        "sections": ["lov:sak10§4-1", "lov:sak10§4-1-f", "lov:pbl§20-5"],
        "themes": ["unntak-soknadsplikt"],
        "keywords": ["levegg", "gjerde", "innhegning", "høyde", "søknadsfritt"],
        "gold_docs": [
            "dok:data:sak10-id2989935",      # SAK10: spørsmål om levegg
            "dok:data:kdd-2023-23-3414-2",   # KDD: søknadsplikt innhegning reguleringsplan
            "dok:data:kdd-2018-18-4565-2",   # KDD: bod forbundet med levegg
            "dok:data:kdd-2022-22-1025-2",   # KDD: søknadsplikt gjerde
        ],
        "description": "Levegg vs gjerde — ulike unntaksregler §4-1 f",
    },

    # ── 112. Bebygd eiendom — vilkår for søknadsfrie tiltak ──
    {
        "question": "En eiendomsutvikler har kjøpt en ubebygd tomt og ønsker å sette opp en bod på 15 m² før selve boligen er bygget. Kan man bruke unntaket i SAK10 § 4-1 på en tomt som ennå ikke har bebyggelse?",
        "sections": ["lov:sak10§4-1", "lov:sak10§4-1-a", "lov:pbl§20-5"],
        "themes": ["unntak-soknadsplikt"],
        "keywords": ["bebygd", "eiendom", "ubebygd", "tomt", "vilkår"],
        "gold_docs": [
            "dok:data:kdd-2011-11-2390-2",   # KDD: hva er bebygd eiendom
            "dok:data:kdd-2017-17-1339-2",   # KDD: forenklinger og unntak generelt
            "data:prop-99-l-2013-2014",      # Forarbeid: forenklinger byggesaksregler
        ],
        "description": "Bebygd eiendom-vilkåret — søknadsfritt kun på bebygd tomt",
    },

    # ── 113. Tiltak uten ansvarsrett — SAK10 kap. 3 ──
    {
        "question": "For hvilke tiltak kan tiltakshaver selv stå ansvarlig uten å engasjere ansvarlig søker og ansvarlig prosjekterende? Gjelder det noe ut over de helt søknadsfrie tiltakene?",
        "sections": ["lov:sak10§3-1", "lov:pbl§20-4", "lov:pbl§20-5"],
        "themes": ["unntak-soknadsplikt", "ansvarsrett"],
        "keywords": ["ansvarsrett", "tiltakshaver", "selv", "personlig", "uten foretak"],
        "gold_docs": [
            "dok:data:kdd-2023-23-1820",     # KDD: kommunens adgang unnta ansvarsrett
            "dok:data:kdd-2016-16-1798-2",   # KDD: personlig ansvarsrett selvbygger
            "dok:data:kdd-2017-17-1339-2",   # KDD: forenklinger og unntak
            "data:prop-99-l-2013-2014",      # Forarbeid: forenklinger ansvar
        ],
        "description": "Tiltak uten ansvarsrett — SAK10 kap 3 selvbygger",
    },

    # ── 114. Våtrom i kjeller uten søknad ──
    {
        "question": "Vi skal pusse opp badet i kjelleren og flytte noen lettvegger. Er rehabilitering av eksisterende våtrom og flytting av ikke-bærende vegger innenfor branncellenunntatt søknadsplikt etter SAK10 § 4-1 e?",
        "sections": ["lov:sak10§4-1", "lov:sak10§4-1-e", "lov:pbl§20-5"],
        "themes": ["unntak-soknadsplikt"],
        "keywords": ["våtrom", "ikke-bærende", "vegg", "branncelle", "innvendig"],
        "gold_docs": [
            "dok:data:kdd-2022-22-7365-2",   # KDD: våtrom i naust
            "dok:data:kdd-2022-22-1044-2",   # KDD: rehabilitering/endring skorstein
            "dok:data:kdd-2017-17-1339-2",   # KDD: forenklinger og unntak generelt
        ],
        "description": "Innvendig arbeid — våtrom og lettvegger §4-1 e",
    },
]

ALL_CASES = COMPARISON_CASES + CROSS_PARAGRAPH_CASES + ECKHOFF_CASES + CHAPTER_CASES + PRACTICAL_CASES + REAL_ESTATE_EXEMPTION_CASES


# ── Search methods ──

def method_grep_only(hg: HypergraphQuery, case: dict) -> list[dict]:
    """Pure grep: hq.search(text=kw) per keyword, union."""
    results = []
    seen = set()
    for kw in case["keywords"]:
        for doc in hg.search(text=kw):
            if doc["id"] not in seen:
                seen.add(doc["id"])
                results.append(doc)
    return results


def method_smart_grep(hg: HypergraphQuery, case: dict) -> list[dict]:
    """SmartGrep: per-keyword union with synonym expansion + dedup."""
    results = []
    seen = set()
    expanded = _expand_keywords(case["keywords"])
    for kw in expanded:
        for doc in hg.search(text=kw):
            dk = doc["id"].replace("_", "-")
            if dk not in seen:
                seen.add(dk)
                results.append(doc)
    return results


def method_ranked(hg: HypergraphQuery, case: dict) -> list[dict]:
    """Classification + keyword supplement via resolve_question_ranked."""
    return hg.resolve_question_ranked(
        case["sections"],
        case["themes"] or None,
        keywords=case["keywords"],
        limit=20,
    )


def method_feedback(hg: HypergraphQuery, case: dict) -> list[dict]:
    """Feedback loop via resolve_question_with_feedback."""
    return hg.resolve_question_with_feedback(
        case["sections"],
        case["themes"] or None,
        keywords=case["keywords"],
        limit=15,
        top_n_full_content=0,  # Skip enrichment for speed
    )


def method_broad(hg: HypergraphQuery, case: dict) -> list[dict]:
    """Broad search via resolve_question_broad."""
    return hg.resolve_question_broad(
        case["sections"],
        case["themes"] or None,
        keywords=case["keywords"],
        limit=15,
        top_n_full_content=0,  # Skip enrichment for speed
    )


def method_broad_no_emb(hg: HypergraphQuery, case: dict) -> list[dict]:
    """Broad search WITHOUT embedding channel (Channel 5 disabled)."""
    return hg.resolve_question_broad(
        case["sections"],
        case["themes"] or None,
        keywords=case["keywords"],
        limit=15,
        top_n_full_content=0,
        disable_embeddings=True,
    )


# ── Evaluation ──

def evaluate_method(results: list[dict], gold_ids: set[str]) -> dict:
    """Evaluate a method's results against gold standard."""
    result_ids = [r["id"] for r in results]
    result_set = set(result_ids)

    # Also check dedup-key variants
    result_dedup = {rid.replace("_", "-") for rid in result_ids}
    gold_dedup = {gid.replace("_", "-") for gid in gold_ids}

    found = gold_dedup & result_dedup
    missed = gold_dedup - result_dedup

    # Precision@5
    top5_dedup = {rid.replace("_", "-") for rid in result_ids[:5]}
    precision_5 = len(gold_dedup & top5_dedup) / min(5, len(result_ids)) if result_ids else 0

    # Recall
    recall = len(found) / len(gold_dedup) if gold_dedup else 1.0

    # Best rank (1-based)
    best_rank = None
    for i, rid in enumerate(result_ids):
        if rid.replace("_", "-") in gold_dedup:
            best_rank = i + 1
            break

    # Estimated tokens
    est_tokens = sum(
        len(r.get("full_content", r.get("text_snippet", r.get("label", ""))))
        for r in results
    ) // 4

    return {
        "total_results": len(results),
        "gold_found": len(found),
        "gold_total": len(gold_dedup),
        "recall": recall,
        "precision_5": precision_5,
        "best_rank": best_rank,
        "found": sorted(found),
        "missed": sorted(missed),
        "est_tokens": est_tokens,
    }


def run_benchmark(case_idx: int | None = None, verbose: bool = False):
    """Run the full benchmark."""
    hg = HypergraphQuery()

    cases = [ALL_CASES[case_idx]] if case_idx is not None else ALL_CASES
    start_idx = case_idx if case_idx is not None else 0

    methods = [
        ("A:Grep", method_grep_only),
        ("B:SmartGrep", method_smart_grep),
        ("C:Ranked", method_ranked),
        ("D:Feedback", method_feedback),
        ("E:Broad", method_broad),
        ("F:Broad-noEmb", method_broad_no_emb),
    ]

    totals = {
        name: {"recall_sum": 0, "prec_sum": 0, "rank_sum": 0, "rank_count": 0,
               "results_sum": 0, "tokens_sum": 0}
        for name, _ in methods
    }

    print(f"\n{'=' * 90}")
    print(f"  BROAD BENCHMARK: 5 metoder × {len(cases)} testcaser")
    print(f"{'=' * 90}")

    for i, case in enumerate(cases):
        idx = start_idx + i
        gold_ids = set(case["gold_docs"])

        # Verify gold docs exist
        existing_gold = set()
        for gid in gold_ids:
            if hg.node(gid) or hg.node(gid.replace("-", "_")):
                existing_gold.add(gid)
        gold_ids = existing_gold

        if not gold_ids:
            print(f"\n  Case {idx}: HOPPET OVER — ingen gold docs funnet")
            continue

        print(f"\n  {'─' * 86}")
        print(f"  Case {idx}: {case['question'][:70]}")
        print(f"  {case['description']} | Gold: {len(gold_ids)}")
        print(f"  {'─' * 86}")

        header = f"  {'Metode':<14} {'#Res':>5} {'Recall':>7} {'P@5':>5} {'Rank':>5} {'~Tok':>6} {'ms':>5}"
        print(header)
        print(f"  {'-' * 52}")

        for name, method_fn in methods:
            t0 = time.time()
            results = method_fn(hg, case)
            elapsed_ms = (time.time() - t0) * 1000

            ev = evaluate_method(results, gold_ids)

            totals[name]["recall_sum"] += ev["recall"]
            totals[name]["prec_sum"] += ev["precision_5"]
            totals[name]["results_sum"] += ev["total_results"]
            totals[name]["tokens_sum"] += ev["est_tokens"]
            if ev["best_rank"]:
                totals[name]["rank_sum"] += ev["best_rank"]
                totals[name]["rank_count"] += 1

            rank_str = str(ev["best_rank"]) if ev["best_rank"] else "-"
            print(f"  {name:<14} {ev['total_results']:>5} "
                  f"{ev['recall']:>6.0%} {ev['precision_5']:>5.0%} "
                  f"{rank_str:>5} {ev['est_tokens']:>5}k {elapsed_ms:>5.0f}")

            if verbose and ev["missed"]:
                for m in ev["missed"]:
                    print(f"    MANGLER: {m}")

    # ── Summary ──
    n = len(cases)
    print(f"\n{'=' * 90}")
    print(f"  OPPSUMMERING ({n} testcaser)")
    print(f"{'=' * 90}")
    print(f"  {'Metode':<14} {'Recall':>8} {'P@5':>6} {'Rank':>6} "
          f"{'Snitt #':>8} {'Snitt tok':>10}")
    print(f"  {'-' * 60}")

    for name, _ in methods:
        t = totals[name]
        avg_recall = t["recall_sum"] / n if n else 0
        avg_prec = t["prec_sum"] / n if n else 0
        avg_rank = t["rank_sum"] / t["rank_count"] if t["rank_count"] else float("inf")
        avg_results = t["results_sum"] / n if n else 0
        avg_tokens = t["tokens_sum"] / n if n else 0
        rank_str = f"{avg_rank:.1f}" if avg_rank < float("inf") else "-"
        print(f"  {name:<14} {avg_recall:>7.0%} {avg_prec:>6.0%} {rank_str:>6} "
              f"{avg_results:>7.1f} {avg_tokens:>9.0f}k")

    # ── Head-to-head: Broad vs Feedback ──
    print(f"\n  HEAD-TO-HEAD: Broad vs Feedback")
    print(f"  {'-' * 40}")
    tb = totals["E:Broad"]
    tf = totals["D:Feedback"]
    br = tb["recall_sum"] / n if n else 0
    fr = tf["recall_sum"] / n if n else 0
    delta = br - fr
    winner = "Broad" if delta > 0 else ("Feedback" if delta < 0 else "Uavgjort")
    print(f"  Recall: Broad {br:.0%} vs Feedback {fr:.0%} → {winner} (+{abs(delta):.1%})")
    print(f"\n{'=' * 90}\n")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Broad benchmark")
    parser.add_argument("--case", type=int, help="Kjør kun denne casen (0-basert)")
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args()

    run_benchmark(case_idx=args.case, verbose=args.verbose)


if __name__ == "__main__":
    main()
