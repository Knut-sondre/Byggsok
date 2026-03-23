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
            "data:ot-prp-45-2007-2008",       # Forarbeid: §21-3 nabovarsel, §32-1 ulovlighet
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
            "data:ot-prp-45-2007-2008",             # Forarbeid: §20-1/§31-2 bruksendring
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
            "data:ot-prp-32-2007-2008-plandelen",  # Forarbeid: §3-3/§3-5 planmyndighet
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
            "data:ot-prp-32-2007-2008-plandelen",  # Forarbeid: §5-1/§5-4 medvirkning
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
            "data:ot-prp-32-2007-2008-plandelen",  # Forarbeid: §6-1/§6-3 statlige planretningslinjer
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
            "dok:data:kdd-2025-samtykke-regional-planbestemmelse",  # Regional planbestemmelse og dispensasjon
            "dok:data:kdd-2016-16-2137",       # Kommunedelplan planbestemmelser
            "data:ot-prp-32-2007-2008-plandelen",  # Forarbeid: §8-1/§8-5 regional plan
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
            "dok:data:somb-2009-1402",         # Fylkesmannens prøvelsesadgang i reguleringssaker
            "data:ot-prp-32-2007-2008-plandelen",  # Forarbeid: §9-1 interkommunalt plansamarbeid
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
            "data:ot-prp-32-2007-2008-plandelen",  # Forarbeid: §12-1/§12-4/§12-7 reguleringsplan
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
            "data:ot-prp-32-2007-2008-plandelen",  # Forarbeid: §17-1 opparbeidelsesplikt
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
            "dok:data:kdd-2023-23-1487",       # Midlertidig utsettelse opparbeidelsesplikt
            "dok:data:kdd-2022-22-732-2",      # Opparbeiding hovedledninger
            "dok:data:somb-2012-2705",         # Kommunal overtakelse vei/VA
            "data:hr-2024-2308-a",             # Skårersletta — refusjon
            "data:ot-prp-32-2007-2008-plandelen",  # Forarbeid: §18-1/§18-3 refusjon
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
            "data:ot-prp-45-2007-2008",        # Forarbeid: §23-1/§23-3/§23-8 ansvar
            "data:prop-122-l-2009-2010",       # Forarbeid: §23-1/§23-3 justeringer ansvar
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
            "dok:data:kdd-2023-23-4688-3",     # Tilsyn med flomveier
            "dok:data:somb-2024-682",          # Kommunens avslutning av tilsynssak
            "dok:data:kdd-2022-22-3218-4",     # Sakkyndig bistand tilsyn
            "data:prop-99-l-2013-2014",        # Forarbeid: §25-1/§25-2 tilsyn
            "data:ot-prp-45-2007-2008",        # Forarbeid: §25-1/§25-2 tilsyn
            "data:prop-122-l-2009-2010",       # Forarbeid: §25-1/§25-2 tilsynsreformen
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
            "dok:data:kdd-2017-17-1557-2",     # Dokumentasjon ved fradeling
            "dok:data:kdd-2022-22-5204-4",     # Vilkår fradeling anleggseiendom
            "dok:data:kdd-2024-24_562",        # Søknadsplikt opprettelse punktfeste
            "data:ot-prp-45-2007-2008",       # Forarbeid: §26-1 eiendomsdeling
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

# ── Praktiske cases fra reelle brukerperspektiver ──
# Fyller hull i tema- og kapitteldekning. Gold docs oppdages via loopen.
PRACTICAL_CASES = [
    # ── 45. Søknadsfritt men ulovlig ──
    {
        "question": "Som ansvarlig søker satte jeg opp en liten redskapsbod i tro om at den var unntatt søknadsplikt. Nå sier kommunen at den er i strid med reguleringsplanen og derfor ulovlig. Hvordan kan et søknadsfritt tiltak være ulovlig?",
        "sections": ["lov:pbl§20-5", "lov:pbl§32-1", "lov:sak10§4-1"],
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
            "data:hr-2015-1092-a",           # HR: Maria Schultz' gate — krav om detaljregulering
            "data:rt-2000-1066",             # HR: Skotta — krav om reguleringsplan for større tiltak
            "dok:data:kdd-2024-24-1648",     # KDD: §12-1 søknadsplikt reguleringspliktige veier
            "dok:data:somb-2021-894",        # Somb: krav om reguleringsplan for tiltak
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
            "data:rt-2005-18",               # HR: Bygdøy Sjøbad — rettsvirkning eldre reguleringsplaner
            "data:rt-1993-278",              # HR: kommuneplanens rettsvirkning vs styringssignal
            "dok:data:somb-2023-5332",       # Somb: Trondheim praksis dispensasjon eldre planer
            "data:ot-prp-32-2007-2008-plandelen",  # Forarbeid: §12-4/§34-2 eldre planer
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
            "dok:data:kdd-2024-24_3279",     # KDD: dispensasjon fra 100-metersbeltet/LNFR for VA-anlegg
            "dok:data:somb-2024-5496",       # Somb: byggegrenser og omriss i strandsonen
            "data:lb-2024-8424",             # LG: dispensasjon i nedbygget strandsone — eksisterende bebyggelse
            "data:ot-prp-32-2007-2008-plandelen",  # Forarbeid: §1-8/§19-2 strandsone og dispensasjon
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
            "dok:data:kdd-2024-24_3279",     # KDD: dispensasjon fra LNFR-formål
            "dok:data:kdd-2024-24-797",      # KDD: dispensasjon fra plangrunnlag ved byggetiltak
            "dok:data:somb-2021-1831",       # Somb: spredt utbygging i kommunal plan/markaloven
            "data:rt-2007-257",              # HR: Trallfa — dispensasjon fra LNF, lederdomstolen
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
            "data:lb-2019-43891",            # LG: hensynssone i kommuneplan — rekkevidden av §11-8
            "data:t-2-09-plandelen",         # Rundskriv: T-2/09 ikraftsetting ny plandel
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
            "dok:data:somb-2017-1921",       # Somb: detaljregulering avviker fra kommuneplan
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
            "data:rt-2005-18",               # HR: Bygdøy Sjøbad — rettsvirkning eldre planer
            "dok:data:somb-2023-5332",       # Somb: Trondheim praksis eldre planer dispensasjon
            "dok:data:somb-2014-3445",       # Somb: dispensasjon eldre plan — hensynene bak
            "dok:data:somb-2019-589",        # Somb: dispensasjon fra eldre planer — systematisk
            "data:ot-prp-32-2007-2008-plandelen",  # Forarbeid: §12-4/§19-2/§34-2 dispensasjon eldre planer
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
            "data:rt-2010-1056",             # HR: Drangedal — innløsning eiendom regulert til offentlig formål
            "data:rt-1998-416",              # HR: Jordsameiedommen — erstatning for rådighetsinnskrenkninger
            "data:rt-2003-764",              # HR: Reguleringsgaranti — manglende gjennomføring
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
            "dok:data:kdd-2023-23-5177",     # KDD: §29-2 visuelle kvaliteter, bevaring, avslagshjemmel
            "data:prop-110-l-2016-2017",     # Forarbeid: endringer PBL — effektive planprosesser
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
            "data:hr-2022-718-a",            # HR: tolkning av reguleringsplan — utnyttelsesgrad
            "dok:data:somb-2012-1852",       # Somb: uklar planbestemmelse må tolkes
            "dok:data:somb-2013-2341",       # Somb: skjønnsmessig planbestemmelse vs §29-4
            "dok:data:somb-2018-3829",       # Somb: planbestemmelse vs retningslinjer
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
            "dok:data:somb-2021-2112",       # Somb: bindende tomtegrenser i reguleringsplan
            "dok:data:kdd-2022-22-5204-4",   # KDD: §26-1 fradeling anleggseiendom
            "dok:data:somb-2016-713",        # Somb: tomtens egnethet §26-1
            "data:ot-prp-32-2007-2008-plandelen",  # Forarbeid: plandelen kap. 1-19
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
            "data:hr-2015-1092-a",           # HR: Maria Schultz' gate — krav om detaljregulering
            "data:rt-2000-1066",             # HR: Skotta — krav om reguleringsplan for større tiltak
            "dok:data:kdd-2024-24-1648",     # KDD: §12-1 søknadsplikt reguleringspliktige veier
            "dok:data:somb-2021-894",        # Somb: krav om reguleringsplan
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
            "dok:data:somb-2011-720",        # Somb: endring plangrunnlag etter mottak byggesøknad
            "dok:data:kdd-2022-22-6460-3",   # KDD: §§21-4/11-6/12-4 — søknad mellom vedtak ved innsigelse
            "dok:data:somb-2013-2962",       # Somb: midlertidig forbuds virkning for byggesøknader
            "dok:data:somb-2023-5332",       # Somb: Trondheim praksis eldre planer dispensasjon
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
            "dok:data:kdd-2023-23-1848",     # KDD: parkeringskrav og beregning utnytting
            "dok:data:somb-2018-194",        # Somb: dispensasjon fra utnyttelsesgrad i reg.plan
            "data:ot-prp-32-2007-2008-plandelen",  # Forarbeid: plandelen kap. 1-19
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
            "dok:data:somb-2015-1365",       # Somb: dispensasjon utnyttelsesgrad — terskel
            "dok:data:somb-2015-3269",       # Somb: dispensasjon gesimshøyde + utnyttelsesgrad
            "dok:data:somb-2014-3445",       # Somb: eldre plan — hensynene bak vesentlig tilsidesatt
            "data:ot-prp-32-2007-2008-plandelen",  # Forarbeid: plandelen — dispensasjonsregler
            "data:prop-110-l-2016-2017",     # Forarbeid: §19-2/§12-14 planendringer 2017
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
            "dok:data:somb-2011-2256",       # Somb: fylkesmannens dispensasjon uten søknad
            "dok:data:somb-2014-3266",       # Somb: Gulen dispensasjonspraksis — eget tiltak
            "data:la-2019-8060",             # LG: sjøbod strandsone — presedenseffekt
            "dok:data:somb-2018-4760",       # Somb: fordel-/ulempevurderingen ved dispensasjon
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
            "dok:data:kdd-2023-23_1820",     # KDD: etterfølgende godkjenning — ansvarsrett
            "data:la-2022-95573",            # LG: etterhåndsgodkjennelse i strandsone
            "dok:data:somb-2008-1561",       # Somb: unnlate sanksjoner ulovlig tiltak
            "dok:data:kdd-2008-08-2303-11",  # KDD: §32-3 revidert søknad ulovlighetsoppfølging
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
        "sections": ["lov:pbl§20-1", "lov:sak10§2-1"],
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
            "data:lf-2024-88140",            # LG: ulovlig utleie — bruksendring uten søknad
            "dok:data:kdd-2018-18-1639-3",   # KDD: korttidsutleie, §20-2/§20-1/SAK §2-1
            "dok:data:kdd-2012-12-1270-3",   # KDD: bruksendring bu/uthus i LNF
            "dok:data:kdd-2022-22-4570-2",   # KDD: bruksendring i boenhet, SAK10 §2-1
        ],
        "description": "Bruksendring bolig → næring — klassisk case",
    },

    # ── 67. Riving av garasje ──
    {
        "question": "Kan jeg rive en gammel, frittstående garasje på tomta mi uten å søke kommunen om tillatelse?",
        "sections": ["lov:pbl§20-1", "lov:pbl§20-5"],
        "themes": ["soknadsplikt"],
        "keywords": ["rive", "garasje", "søknadsplikt", "frittstående"],
        "gold_docs": [
            "data:prop-99-l-2013-2014",      # Forarbeid: §20-5 unntak for garasje/uthus (forenklinger)
            "dok:data:somb-2022-6138",       # Somb: overtredelsesgebyr for riving uten tillatelse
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
            "dok:data:kdd-2024-24-2387",     # KDD: §29-4 avstand nabogrense TEK17 §6-2
            "dok:data:somb-2017-839",        # Somb: fylling nær nabogrense — avstandskrav
            "dok:data:kdd-2017-17-5042-2",   # KDD: «lignende mindre tiltak» §29-4
            "data:prop-99-l-2013-2014",      # Forarbeid: forenklinger byggesaksdelen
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
            "dok:data:kdd-2014-14-4385-2",   # KDD: §§21-7/33-1 saksbehandlingstid og gebyr
            "dok:data:kdd-2016-16-3302-2",   # KDD: §21-7/SAK §7-2/§7-3 fristberegning
            "dok:data:kdd-2020-20-3746-4",   # KDD: §21-7 Sivilombudsmannens undersøkelse
            "dok:data:somb-2022-4625",       # Somb: Frøya saksbehandlingstid byggesaker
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
            "dok:data:kdd-2022-22-729-4",    # KDD: §21-6 behandling søknad etter konkurs
            "dok:data:kdd-2023-23-2123-2",   # KDD: §21-7 fristberegning endret plangrunnlag
            "dok:data:kdd-2020-20-3746-4",   # KDD: §21-7 Sivilombudsmannens undersøkelse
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
            "data:h-17-92-klage-utsatt-iverksetting",  # Rundskriv: fvl. §42 klage byggesaker
            "dok:data:somb-2006-2066",       # Somb: oppreisning klagefrist byggesak
            "dok:data:kdd-2023-23-5218",     # KDD: klageinteresse miljøorganisasjoner
            "dok:data:somb-2018-756",        # Somb: saksbehandlingstid byggesaksklager Oslo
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
            "data:h-17-92-klage-utsatt-iverksetting",  # Rundskriv: fvl. §42 klage byggesaker
            "dok:data:somb-2022-2305",       # Somb: frafall av rett under klagebehandling
            "dok:data:somb-2010-14",         # Somb: avvisning søknad — rettskraft forvaltningsvedtak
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
            "dok:data:kdd-2023-23-2429-2",   # KDD: §§27-1/27-2 vann og avløp ved fradeling
            "dok:data:kdd-2022-22-5998-3",   # KDD: §27-2 tilknytningsplikt andre ledd
            "dok:data:kdd-2022-22-6571-3",   # KDD: §27-2 krav avløp ved endring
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
            "dok:data:kdd-2024-24-2470",     # KDD: §27-4 allemannsrett som adkomst
            "dok:data:kdd-2024-24-1787",     # KDD: §27-4 sikret adkomst fritidsbolig
            "data:h-01-06-opparbeidelse",    # Rundskriv: opparbeidingsreglene §67
            "dok:data:kdd-2022-22-1407-2",   # KDD: §18-1/§27-4 forholdet mellom bestemmelsene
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
            "dok:data:kdd-2022-22-1011-3",   # KDD: §27-1/§27-2 vilkår tilkopling
            "dok:data:kdd-2024-24-4205-5",   # KDD: §27-1/§27-2 tilknytningsplikt kommunal ledning
            "data:h-01-06-opparbeidelse",    # Rundskriv: opparbeidingsreglene §67
            "dok:data:somb-2018-3058",       # Somb: anleggsbidrag kommunalt avløp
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
            "dok:data:somb-2011-870",        # Somb: innløsning ubebygd areal
            "dok:data:kdd-2019-19-5053-3",   # KDD: §28-5 tolkning (nært beslektet)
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
            "data:h-07-97-estetikk",         # Rundskriv: estetikkbestemmelser PBL
            "dok:data:kdd-2023-23-5177",     # KDD: §29-2 visuelle kvaliteter, bevaring
            "dok:data:kdd-2022-22-1719-2",   # KDD: §29-2 forholdet til §29-4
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
            "dok:data:kdd-2023-23-5177",     # KDD: §29-2 visuelle kvaliteter, avslagshjemmel
            "data:h-07-97-estetikk",         # Rundskriv: estetikkbestemmelser PBL
            "dok:data:kdd-2019-19-3943-4",   # KDD: §29-2 presedens som avslag
            "dok:data:kdd-2022-22-1719-2",   # KDD: §29-2 forholdet til §29-4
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
            "dok:data:kdd-2024-24-2387",     # KDD: §29-4 avstand nabogrense TEK17 §6-2
            "dok:data:kdd-2022-22-6331-4",   # KDD: §29-4/SAK §4-1 avstand frittliggende
            "dok:data:kdd-2019-19-6163-2",   # KDD: §29-4 avstandskrav tilbygg frittliggende
        ],
        "description": "Brannsikkerhet — avstand mellom bygg og brannkrav",
    },

    # ── 88. Universell utforming nybygg ──
    {
        "question": "Må huset utformes med rullestolrampe og brede dører selv om ingen av beboerne er rullestolbrukere?",
        "sections": ["lov:pbl§29-3", "lov:tek17§12-1"],
        "themes": ["universell-utforming"],
        "keywords": ["universell", "utforming", "rullestol", "tilgjengelighet"],
        "gold_docs": [],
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
            "dok:data:kdd-2014-14-5639-2",   # KDD: kommunens ansvar for feil ansvarlig søker
            "data:hr-2017-1834-a",           # HR: Bori II — ansvarlig utførende branncelle
            "data:hr-2021-2201-a",           # HR: Bori IV — terskel tredjepartsansvar
            "data:prop-122-l-2009-2010",     # Forarbeid: endringer byggesaksdelen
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
            "dok:data:kdd-2013-13-1162-2",   # KDD: lovlig bygd, nye regler
            "dok:data:somb-2011-3124",        # Somb: bestandsvern §31-1
            "dok:data:prop-64-l-2020-2021",   # Forarbeid: §31-1 bestandsvern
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
        ],
        "description": "Eieransvar — ny eier av eiendom med ulovlig tiltak",
    },
]

ALL_CASES = COMPARISON_CASES + CROSS_PARAGRAPH_CASES + ECKHOFF_CASES + CHAPTER_CASES + PRACTICAL_CASES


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
