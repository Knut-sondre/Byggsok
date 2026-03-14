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
        "sections": ["lov:pbl§20-1", "lov:pbl§30-5", "lov:sak10§4-2"],
        "themes": ["midlertidig-tiltak"],
        "keywords": ["midlertidig", "anleggsvei", "tiltak", "friluftsområde"],
        "gold_docs": [
            "dok:data:kdd-2018-18-1556-2",   # Knuseverk — grundig om §30-5
            "dok:data:kdd-2024-24-2555",      # Varige synlige spor — kritisk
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
            "dok:data:kdd-2024-24-2555",      # Søknadsplikt midlertidig parkeringsplass
            "dok:data:kdd-2018-18-1556-2",     # Knuseverk — midlertidig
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
        ],
        "description": "Nabovarsel + ulovlighet — tverrfaglig",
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
            "data:hr-2020-1869-a",                      # HR: strandsone LNF-formål
            "data:ot-prp-32-2007-2008-dispensasjon",     # Forarbeid: disp-bestemmelsene
            "dok:data:kdd-2016-eldre-planer-strandsonen", # KDD: byggeforbud strandsone
            "data:lb-2024-8424",                         # LG: brygge Bærum — dispensasjon nedbygget strandsone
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
            "dok:data:kdd-2020-20-281-2",           # KDD: avstandskrav
            "dok:data:kdd-2024-24-2387",            # KDD: måling avstand nabogrense
            "dok:data:kdd-2019-19-6163-2",          # KDD: avstandskrav tilbygg §29-4
            "data:h-8-15-avstandskrav",             # Rundskriv: §29-4 plassering, høyde, avstand
            "dok:data:kdd-2021-21-3636-3",          # KDD: levegg frittliggende — §29-4 tolkningsendring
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
            "dok:data:kdd-2020-20-6033-2",          # KDD: tilbygg frittliggende
            "dok:data:kdd-2018-18-4565-2",          # KDD: bod/levegg §29-4
            "dok:data:kdd-2018-18-2978-2",          # KDD: §20-2/20-5 søknadsplikt
            "data:prop-99-l-2013-2014",             # Forarbeid: forenklinger §20-5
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
            "dok:data:kdd-2023-23-5218",            # KDD: klageinteresse ulovlighetsoppfølging
            "dok:data:somb-2018-4398",              # Somb: manglende ulovlighetsoppfølging §32-1
            "data:h-03-01-ulovlighetsoppfoelging",  # Rundskriv: reaksjoner mot ulovligheter
        ],
        "description": "Eckhoff: ulovlighetsoppfølging (KDD + sivilombudet + rundskriv)",
    },

    # ── 19. Bruksendring — krever HR + KDD ──
    {
        "question": "Er det bruksendring å gjøre om kontor til bolig i en bygård?",
        "sections": ["lov:pbl§20-1", "lov:pbl§31-2"],
        "themes": ["bruksendring"],
        "keywords": ["bruksendring", "kontor", "bolig", "søknadsplikt"],
        "gold_docs": [
            "dok:data:kdd-2015-15-1439-2",          # KDD: hyblifisering og bruksendring
            "dok:data:kdd-2022-22-4570-2",          # KDD: bruksendring i boenhet
            "dok:data:kdd-2022-22-1943-2",          # KDD: bruksendring eldre bygning
            "data:rt-1983-1067",                    # Rt: definisjon og grenser for bruksendring
            "data:rt-2010-291",                     # Rt: Vangen Eiendom — bruksendring og søknadsplikt
        ],
        "description": "Eckhoff: bruksendring kontor→bolig (HR + Rt + KDD)",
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
            "dok:data:sak10-id3025750",        # Registrering tiltak unntatt søknadsplikt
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
            "dok:data:somb-2023-5332",         # Trondheim-praksis om dispensasjon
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
            "dok:data:somb-2015-3565",         # Manglende KU i kommuneplan
            "dok:data:somb-2022-1343",         # KU av alternative lokaliteter
            "dok:data:somb-2017-1921",         # Detaljreg som avviker fra arealdel
            "data:rt-2007-281",                # HR: manglende KU som ugyldighetsgrunn
            "data:h-5-18-samfunnssikkerhet",   # Rundskriv: samfunnssikkerhet i planlegging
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
            "dok:data:somb-2022-1303",         # Krav til medvirkning ved endring
            "dok:data:somb-2023-5626",         # Byggegrense mot sjø
            "data:hr-2021-1975-a",             # IKEA Vestby — innsigelse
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
            "data:hr-2021-1975-a",             # IKEA Vestby — statlig planbestemmelse
            "data:spr-strandsonen",            # Statlige planretningslinjer strandsone
        ],
        "description": "Kap 6: statlig overstyring av kommunal planlegging",
    },

    # ── 25. Kap 7 — Regional planstrategi ──
    {
        "question": "Hva er en regional planstrategi og påvirker den kommunens planer?",
        "sections": ["lov:pbl§7-1"],
        "themes": [],
        "keywords": ["regional", "planstrategi", "fylkeskommune"],
        "gold_docs": [
            "dok:data:kdd-2025-samtykke-regional-planbestemmelse",  # Samtykke regional planbestemmelse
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
            "dok:data:kdd-2025-samtykke-regional-planbestemmelse",  # Regional planbestemmelse og dispensasjon
            "dok:data:kdd-2016-16-2137",       # Kommunedelplan planbestemmelser
        ],
        "description": "Kap 8: regional plans rettsvirkning",
    },

    # ── 27. Kap 9 — Interkommunalt plansamarbeid ──
    {
        "question": "Kan to nabokommuner lage en felles reguleringsplan for et industriområde på grensen?",
        "sections": ["lov:pbl§9-1"],
        "themes": [],
        "keywords": ["interkommunalt", "plansamarbeid", "felles", "reguleringsplan"],
        "gold_docs": [
            "dok:data:somb-2009-1402",         # Fylkesmannens prøvelsesadgang i reguleringssaker
        ],
        "description": "Kap 9: interkommunalt plansamarbeid",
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
        ],
        "description": "Kap 10: kommunal planstrategi",
        "sparse": True,
    },

    # ── 29. Kap 11 — Kommuneplan ──
    {
        "question": "Kan jeg bygge på en tomt som i kommuneplanen er avsatt til friområde?",
        "sections": ["lov:pbl§11-5", "lov:pbl§11-6", "lov:pbl§11-7"],
        "themes": [],
        "keywords": ["kommuneplan", "arealdel", "arealformål", "friområde"],
        "gold_docs": [
            "dok:data:kdd-2024-24-797",        # Dispensasjon fra plangrunnlag
            "dok:data:somb-2017-1921",         # Detaljreg avviker fra arealdel
            "dok:data:somb-2021-894",          # Krav om reguleringsplan
            "data:rt-2004-1092",               # Eierseksjonering og kommuneplan
            "data:rt-2009-661",                # HR: Strandlov-dommen — kommuneplanens arealdel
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
            "dok:data:somb-2024-284",          # Rettsvirkninger tomtegrenser
            "dok:data:somb-2021-2112",         # Tolkning reguleringsplan — bindende tomtegrenser
            "dok:data:somb-2018-3829",         # Gyldighet av planbestemmelse
            "dok:data:kdd-2024-24-1648",       # Søknadsplikt for reguleringspliktige landbruksveier
            "data:hr-2022-718-a",              # HR: tolkning reguleringsplan — utnyttelsesgrad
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
            "dok:data:kdd-2023-23-1069",       # Frist for vedtak av midlertidig forbud
            "dok:data:somb-2013-2962",         # Midlertidig forbuds virkning
            "data:rt-2002-683",                # Vassøy Canning — midlertidig forbud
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
            "data:rt-2007-281",                # KU — manglende utredning som ugyldighetsgrunn
            "dok:data:somb-2022-3102",         # Mangelfull NML-vurdering i reguleringsplan
            "dok:data:somb-2011-1327",         # Manglende NML-vurdering reindrift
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
            "dok:data:somb-2011-870-2",        # Krav om innløsning
            "data:rt-2010-1056",               # Drangedal — innløsning regulert til offentlig formål
            "data:rt-1998-416",                # Jordsameiedommen — erstatning
            "data:h-14-02-ekspropriasjon",     # Rundskriv: ekspropriasjon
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
            "dok:data:kdd-2021-21-3943",       # Rekkefølgekrav gjennom avtale
            "dok:data:somb-2015-1194",         # Kommunedelplan med utbyggingsavtaler
            "data:hr-2021-953-a",              # Mortensrud — grenser for rekkefølgekrav
            "data:h-05-02-utbyggingsavtaler",  # Rundskriv: utbyggingsavtaler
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
        ],
        "description": "Kap 17: opparbeidelsesplikt for vei, vann og avløp",
    },

    # ── 36. Kap 18 — Refusjon av utgifter til veg, vann og avløp ──
    {
        "question": "Kan kommunen kreve at jeg betaler for veien som er bygget forbi tomten min?",
        "sections": ["lov:pbl§18-1", "lov:pbl§18-3"],
        "themes": [],
        "keywords": ["refusjon", "vei", "vann", "avløp", "opparbeidelse"],
        "gold_docs": [
            "dok:data:kdd-2023-23-1487",       # Midlertidig utsettelse opparbeidelsesplikt
            "dok:data:kdd-2022-22-732-2",      # Opparbeiding hovedledninger
            "dok:data:somb-2012-2705",         # Kommunal overtakelse vei/VA
            "data:hr-2024-2308-a",             # Skårersletta — refusjon
        ],
        "description": "Kap 18: refusjon av infrastrukturkostnader",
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
            "dok:data:kdd-2023-23-1820",       # Kommunens adgang unnta ansvarsrett
            "dok:data:kdd-2016-16-1798-2",     # Personlig ansvarsrett
            "dok:data:sak10-id2548448",        # Ansvarlig søkers samordningsansvar
            "data:hr-2020-312-a",              # Bori III — ansvarlig søker
            "data:rt-2015-276",                # HR: Bori I — tredjepartsansvar foretak
        ],
        "description": "Kap 23: ansvar i byggesaker (KDD + HR Bori I+III)",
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
        ],
        "description": "Kap 24: uavhengig kontroll (KDD + forarbeid + HR)",
    },

    # ── 40. Kap 25 — Tilsyn ──
    {
        "question": "Kan kommunen føre tilsyn med huset mitt uten at jeg har søkt om noe?",
        "sections": ["lov:pbl§25-1", "lov:pbl§25-2"],
        "themes": ["tilsyn"],
        "keywords": ["tilsyn", "eksisterende", "byggverk", "kommunen"],
        "gold_docs": [
            "dok:data:kdd-2023-23-4688-3",     # Tilsyn med flomveier
            "dok:data:somb-2024-682",          # Kommunens avslutning av tilsynssak
            "dok:data:kdd-2022-22-3218-4",     # Sakkyndig bistand tilsyn
        ],
        "description": "Kap 25: kommunalt tilsyn med eksisterende byggverk",
    },

    # ── 41. Kap 26 — Opprettelse og endring av eiendom ──
    {
        "question": "Kan jeg dele fra en del av tomten min og selge den som egen eiendom?",
        "sections": ["lov:pbl§26-1"],
        "themes": [],
        "keywords": ["fradeling", "tomt", "eiendom", "oppdeling"],
        "gold_docs": [
            "dok:data:kdd-2017-17-1557-2",     # Dokumentasjon ved fradeling
            "dok:data:kdd-2022-22-5204-4",     # Vilkår fradeling anleggseiendom
            "dok:data:kdd-2024-24_562",        # Søknadsplikt opprettelse punktfeste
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
            "dok:data:somb-2011-2155",         # Overgangsbestemmelsene plansaker
            "dok:data:kdd-2011-11-751-2",      # §34-4 overgangsbestemmelse
            "dok:data:somb-2014-2809",         # Byggeforbudet strandsone — eldre reguleringsplaner
            "data:rt-2005-18",                 # Bygdøy Sjøbad — eldre reguleringsplaner
        ],
        "description": "Kap 34: overgangsbestemmelser og eldre planer",
    },

    # ── 44. Kap 35 — Sluttbestemmelser ──
    {
        "question": "Hvilke lover ble endret da den nye plan- og bygningsloven trådte i kraft?",
        "sections": [],
        "themes": [],
        "keywords": ["endringer", "annet", "lovverk", "ikrafttreden"],
        "gold_docs": [],
        "description": "Kap 35: sluttbestemmelser (ingen §§ i graf)",
        "sparse": True,
    },
]

ALL_CASES = COMPARISON_CASES + CROSS_PARAGRAPH_CASES + ECKHOFF_CASES + CHAPTER_CASES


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
