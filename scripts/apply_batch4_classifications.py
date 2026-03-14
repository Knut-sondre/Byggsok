#!/usr/bin/env python3
"""Apply batch 4 classifications to SAK10 tolkningsuttalelser."""

import re
import yaml
import os

CLASSIFICATIONS = [
    # === Batch 1: ansvarsrett ===
    {
        "file": "data/tolkningsuttalelser/sak10/ansvarsrett/16-1609-2.md",
        "sections": [
            {"id": "sak10-12-2", "relevance": "primary"},
            {"id": "pbl-23-4", "relevance": "primary"},
            {"id": "pbl-23-8", "relevance": "secondary"},
            {"id": "pbl-23-3", "relevance": "secondary"},
        ],
        "topics": ["ansvarsrett", "saksbehandling"],
        "concepts": ["ansvarsrett", "ferdigattest", "tilsyn", "samordningsplikt"],
        "conclusions": [
            "Ansvarlig søker har et administrativt «påse-ansvar» for samordning, ikke faglig ansvar for innholdet i de andre foretakenes arbeid.",
            "Ansvarlig søker skal sikre at ansvarsdekningen er komplett og at nødvendig informasjon tilflyter ansvarlige foretak gjennom byggesaksprosessen.",
            "Samordningsfunksjonen etter SAK10 § 12-2 bokstav g er en restkompetanse som gjelder der ansvarsfordelingen ikke fremgår av gjennomføringsplan eller ansvarsrettserklæringer.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/ansvarsrett/17-5546-2.md",
        "sections": [
            {"id": "sak10-11-2", "relevance": "primary"},
            {"id": "sak10-11-1", "relevance": "secondary"},
            {"id": "sak10-11-3", "relevance": "secondary"},
            {"id": "sak10-9-1", "relevance": "secondary"},
            {"id": "pbl-23-8", "relevance": "secondary"},
        ],
        "topics": ["ansvarsrett", "tiltaksklasse"],
        "concepts": ["ansvarsrett"],
        "conclusions": [
            "Kompetansebevis utstedt av fylkeskommunen etter realkompetansevurdering dokumenterer utdanning tilsvarende fag-/svennebrevnivå etter SAK10 § 11-2 bokstav a.",
            "Sentral godkjenning kan ikke gis uten at minimumskravet til relevant utdanning er oppfylt — det ville innebære en dispensasjon det ikke er hjemmel for.",
            "Utdanning fra andre EØS-stater skal aksepteres på lik linje med norsk utdanning etter SAK10 § 11-5.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/ansvarsrett/17-5742-2.md",
        "sections": [
            {"id": "sak10-9-1", "relevance": "primary"},
            {"id": "sak10-11-1", "relevance": "primary"},
            {"id": "sak10-11-2", "relevance": "primary"},
            {"id": "sak10-11-3", "relevance": "secondary"},
            {"id": "sak10-13-5", "relevance": "secondary"},
            {"id": "pbl-23-5", "relevance": "secondary"},
            {"id": "pbl-23-8", "relevance": "secondary"},
        ],
        "topics": ["ansvarsrett", "tilsyn", "tiltaksklasse"],
        "concepts": ["ansvarsrett", "tilsyn", "brannsikkerhet", "forvaltningsrett"],
        "conclusions": [
            "Faglig ledelse skal normalt være fast ansatt i foretaket for sentral godkjenning, men for erklæring om ansvarsrett i tiltaket stilles ikke krav om at oppgavene utføres av egne ansatte.",
            "Vedtak om tilbaketrekking av ansvarsrett er svært inngripende og det bør ikke foreligge betydelig tvil om at vilkårene er oppfylt.",
            "DiBKs krav om arbeidsgruppe på minimum 3 personer for brannkonsept i tiltaksklasse 3 hadde ikke hjemmel i forskriften.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/ansvarsrett/18-2402-2.md",
        "sections": [
            {"id": "sak10-13-5", "relevance": "primary"},
            {"id": "sak10-11-1", "relevance": "primary"},
            {"id": "sak10-11-2", "relevance": "secondary"},
            {"id": "sak10-11-3", "relevance": "secondary"},
            {"id": "pbl-22-5", "relevance": "secondary"},
        ],
        "topics": ["ansvarsrett", "tilsyn", "tiltaksklasse"],
        "concepts": ["ansvarsrett", "brannsikkerhet", "tilsyn"],
        "conclusions": [
            "Godkjenningsområdene i SAK10 § 13-5 er kun bindende for den sentrale godkjenningsordningen, ikke for kommunens vurdering av lokal ansvarsrett.",
            "Varsel og vedtak om tilbaketrekking av ansvarsrett må ha hjemmel i forskrift, og veiledning til byggesaksforskriften er ikke juridisk bindende.",
            "Ved erklæring av ansvarsrett i byggesak må kommunen forholde seg til SAK10 §§ 11-1 til 11-3 om kvalifikasjonskrav.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/ansvarsrett/21-799-2.md",
        "sections": [
            {"id": "sak10-6-8", "relevance": "primary"},
            {"id": "pbl-23-8", "relevance": "secondary"},
        ],
        "topics": ["ansvarsrett"],
        "concepts": ["selvbygger", "boenhet", "ansvarsrett"],
        "conclusions": [
            "Selvbyggerbestemmelsen i SAK10 § 6-8 gjelder kun ene- eller fritidsbolig til eget bruk.",
            "Tomannsbolig, rekkehus og andre flermannsboliger omfattes ikke av selvbyggeransvaret.",
            "Heller ikke påbygg eller tilbygg til flermannsboliger kan gjennomføres med selvbyggeransvar.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/ansvarsrett/22-5890-2.md",
        "sections": [
            {"id": "sak10-6-8", "relevance": "primary"},
            {"id": "pbl-23-8", "relevance": "secondary"},
        ],
        "topics": ["ansvarsrett"],
        "concepts": ["selvbygger", "boenhet", "seksjonering", "ansvarsrett"],
        "conclusions": [
            "Kjedede eneboliger og eneboliger med seksjonert sekundærleilighet er ikke utelukkende til eget bruk og kvalifiserer normalt ikke for selvbyggeransvar.",
            "Det er opp til kommunens frie skjønn å godkjenne ansvarsrett for selvbygger — ingen har krav på slik ansvarsrett.",
            "Plan- og bygningsloven og matrikkelloven er ikke harmonisert, og begreper kan ha ulikt innhold på tvers av regelverkene.",
        ],
    },
    # === Batch 2: bruksendring ===
    {
        "file": "data/tolkningsuttalelser/sak10/bruksendring/20-4414-3.md",
        "sections": [
            {"id": "sak10-2-2", "relevance": "primary"},
            {"id": "pbl-20-1", "relevance": "secondary"},
            {"id": "pbl-20-2", "relevance": "secondary"},
            {"id": "tek17-1-3", "relevance": "secondary"},
        ],
        "topics": ["bruksendring", "soknadsplikt"],
        "concepts": ["boenhet", "hybel", "oppdeling-boenhet", "seksjonering", "hoveddel"],
        "conclusions": [
            "Om et nybygg inneholder én eller flere boenheter må vurderes konkret basert på bruk, belastning, størrelse og planløsning.",
            "Søknad om seksjonering etter eierseksjonsloven er en klar indikasjon på at det er opprettet en ny boenhet.",
            "Utleie av del av bolig utløser ikke i seg selv søknadsplikt, forutsatt at arealet lovlig kan brukes som hoveddel.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/bruksendring/22-3045-2.md",
        "sections": [
            {"id": "sak10-2-2", "relevance": "primary"},
            {"id": "pbl-20-1", "relevance": "secondary"},
            {"id": "pbl-20-2", "relevance": "secondary"},
        ],
        "topics": ["bruksendring", "soknadsplikt"],
        "concepts": ["boenhet", "oppdeling-boenhet"],
        "conclusions": [
            "SAK10 § 2-2 er en saksbehandlingsregel for eksisterende boliger, men vurderingsmomentene har overføringsverdi ved nybygg.",
            "Antall boenheter i nybygg avgjøres gjennom en konkret helhetsvurdering der blant annet enhetens bruk og belastning inngår.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/bruksendring/22-7082-2.md",
        "sections": [
            {"id": "sak10-2-1", "relevance": "primary"},
            {"id": "pbl-20-1", "relevance": "secondary"},
            {"id": "pbl-20-2", "relevance": "secondary"},
        ],
        "topics": ["bruksendring", "soknadsplikt"],
        "concepts": ["bruksendring", "boenhet"],
        "conclusions": [
            "Bruk av bolig som institusjonshjem for 1-3 ungdommer med et par ansatte voksne vil normalt ikke stride mot arealformålet bolig.",
            "Terskelen for søknadspliktig bruksendring er lav og beror på konkret vurdering av om endringen berører hensyn plan- og bygningslovgivningen skal ivareta.",
            "Boligformålet retter seg mot boligfunksjonen, ikke mot egenskaper ved beboerne.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/bruksendring/23-2587-2.md",
        "sections": [
            {"id": "sak10-2-2", "relevance": "primary"},
            {"id": "sak10-2-1", "relevance": "secondary"},
            {"id": "pbl-20-1", "relevance": "secondary"},
            {"id": "pbl-20-2", "relevance": "secondary"},
            {"id": "tek17-1-3", "relevance": "secondary"},
            {"id": "tek17-12-9", "relevance": "secondary"},
        ],
        "topics": ["bruksendring", "soknadsplikt"],
        "concepts": ["boenhet", "oppdeling-boenhet", "hoveddel", "tilleggsdel", "vaatrom"],
        "conclusions": [
            "Alle hovedfunksjoner må fremgå av tegninger på søknadstidspunktet for at søknadsplikt etter SAK10 § 2-2 skal foreligge.",
            "En vask alene er ikke tilstrekkelig til å utgjøre et 'bad' i henhold til TEK17.",
            "Det kan være tilstrekkelig for bruksendring at det er lagt til rette for å etablere kjøkken i et anneks, selv om kjøkken ikke faktisk er installert.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/bruksendring/23-4123-2.md",
        "sections": [
            {"id": "sak10-2-1", "relevance": "primary"},
            {"id": "pbl-20-1", "relevance": "secondary"},
            {"id": "pbl-20-2", "relevance": "secondary"},
            {"id": "tek17-11-2", "relevance": "secondary"},
        ],
        "topics": ["bruksendring", "soknadsplikt"],
        "concepts": ["bruksendring", "brannsikkerhet"],
        "conclusions": [
            "Grensen for søknadspliktig bruksendring ved korttidsutleie beror på konkret vurdering av om bruken endrer karakter til næringsvirksomhet.",
            "Endret bruk som medfører endring i risiko- og brannklasse kan indikere søknadspliktig bruksendring.",
            "Departementet ser behov for å tydeliggjøre SAK10 § 2-1 for korttidsutleie, men har ikke igangsatt forskriftsarbeid.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/bruksendring/id2609374.md",
        "sections": [
            {"id": "sak10-2-2", "relevance": "primary"},
            {"id": "pbl-20-1", "relevance": "secondary"},
            {"id": "pbl-20-2", "relevance": "secondary"},
            {"id": "tek17-1-3", "relevance": "secondary"},
        ],
        "topics": ["bruksendring", "soknadsplikt"],
        "concepts": ["boenhet", "hybel", "oppdeling-boenhet", "seksjonering", "brannsikkerhet"],
        "conclusions": [
            "Om et nybygg har én eller flere boenheter avgjøres gjennom konkret vurdering der kriteriene i SAK10 § 2-2 er relevante men ikke alene avgjørende.",
            "En liten enhet med intern forbindelse til hovedboligen er normalt en hybel, ikke en selvstendig boenhet.",
            "At enheter kan brukes helt uavhengig av hverandre og som to egne økonomiske enheter taler for to selvstendige boenheter.",
        ],
    },
    # === Batch 3: fradeling, midlertidige-tiltak, saksbehandling ===
    {
        "file": "data/tolkningsuttalelser/sak10/fradeling/23-642-3.md",
        "sections": [
            {"id": "sak10-4-3", "relevance": "primary"},
            {"id": "pbl-20-6", "relevance": "secondary"},
            {"id": "pbl-20-1", "relevance": "secondary"},
            {"id": "pbl-20-2", "relevance": "secondary"},
        ],
        "topics": ["fradeling", "soknadsplikt", "unntak-soknadsplikt"],
        "concepts": ["fradeling", "soknadsplikt", "tiltaksbegrep"],
        "conclusions": [
            "Fradeling til offentlige veganlegg er som hovedregel ikke unntatt søknadsplikt etter SAK10 § 4-3 første ledd bokstav a) — unntaket gjelder kun selve anleggelsen av veganlegget.",
            "Dersom eiendomsutformingen er detaljert avklart i reguleringsplanen, er det ikke behov for egen søknad om fradeling.",
            "Hensynet til harmonisert regelverk mellom matrikkelforskriften og SAK10 § 4-3 tilsier at fradeling ikke er unntatt søknadsplikt.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/midlertidige-tiltak/10-1897-3.md",
        "sections": [
            {"id": "sak10-4-2", "relevance": "primary"},
            {"id": "pbl-20-1", "relevance": "secondary"},
            {"id": "pbl-20-2", "relevance": "secondary"},
            {"id": "pbl-20-3", "relevance": "secondary"},
            {"id": "pbl-29-4", "relevance": "secondary"},
        ],
        "topics": ["midlertidige-tiltak", "soknadsplikt", "ulovlighetsoppfoelging"],
        "concepts": ["campingvogn", "tiltaksbegrep", "brannsikkerhet", "soknadsplikt"],
        "conclusions": [
            "Tradisjonelle prefabrikkerte fortelt som kan nedmonteres og flyttes er unntatt søknadsplikt som midlertidige tiltak.",
            "Spikertelt som ikke er laget for å medflyttes anses som varige byggverk og er søknadspliktige etter pbl. § 20-1.",
            "Campingvogner plassert over to år kan ikke anses som midlertidige og krever søknad og tillatelse.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/midlertidige-tiltak/22-741-2.md",
        "sections": [
            {"id": "sak10-4-2", "relevance": "primary"},
            {"id": "pbl-20-5", "relevance": "secondary"},
            {"id": "pbl-30-5", "relevance": "secondary"},
        ],
        "topics": ["midlertidige-tiltak", "unntak-soknadsplikt"],
        "concepts": ["tiltaksbegrep", "forhandskonferanse", "tilsyn", "soknadsplikt"],
        "conclusions": [
            "Midlertidige konstruksjoner på byggeplass må ha direkte sammenheng med og være nødvendige for bygge- eller anleggsarbeidet for å være unntatt søknadsplikt.",
            "Reguleringsformål, størrelse, varighet, plassering og forholdet til omgivelsene er relevante momenter ved vurdering av unntaket i SAK10 § 4-2 bokstav a.",
            "Tiltakshaver kan be om forhåndskonferanse dersom det er uklart om vilkårene for unntak er oppfylt.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/saksbehandling/18-5350-2.md",
        "sections": [
            {"id": "sak10-6-3", "relevance": "primary"},
        ],
        "topics": ["saksbehandling", "grad-av-utnytting"],
        "concepts": ["gesimshojde", "utnyttingsgrad", "bra"],
        "conclusions": [
            "Konkrete tallverdier angitt i lov og forskrift er absolutte krav uten justeringsadgang.",
            "Toleranser gjelder kun der de er uttrykkelig fastsatt i forskrift eller vedtak jf. SAK10 § 6-3.",
            "Veiledningen «Grad av utnytting» er kun retningsgivende ved tolkningstvil og gir ikke selvstendig hjemmel for toleranser.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/saksbehandling/id3077776.md",
        "sections": [
            {"id": "sak10-4-1", "relevance": "primary"},
            {"id": "pbl-20-1", "relevance": "secondary"},
            {"id": "pbl-20-5", "relevance": "secondary"},
            {"id": "pbl-29-2", "relevance": "secondary"},
            {"id": "pbl-29-4", "relevance": "secondary"},
        ],
        "topics": ["saksbehandling", "unntak-soknadsplikt", "soknadsplikt"],
        "concepts": ["soknadsplikt", "estetikk", "tiltaksbegrep", "fasadeendring"],
        "conclusions": [
            "Flere tiltak som hver for seg er unntatt søknadsplikt kan bli søknadspliktige dersom de til sammen utgjør en større enhet.",
            "Materielle krav som pbl. §§ 29-2 og 29-4 gjelder også for tiltak unntatt søknadsplikt etter SAK10 § 4-1.",
            "Det gjelder en høy terskel for når tiltak unntatt søknadsplikt utgjør søknadspliktig fasadeendring, men unntak kan gjelde for bevaringsverdige bygninger.",
        ],
    },
    # === Batch 4: ulovlighetsoppfoelging + unntak-soknadsplikt (first 5) ===
    {
        "file": "data/tolkningsuttalelser/sak10/ulovlighetsoppfoelging/23-2153-2.md",
        "sections": [
            {"id": "sak10-16-1", "relevance": "primary"},
            {"id": "sak10-16-2", "relevance": "primary"},
            {"id": "pbl-32-8", "relevance": "primary"},
            {"id": "pbl-32-10", "relevance": "secondary"},
        ],
        "topics": ["ulovlighetsoppfoelging", "overtredelsesgebyr", "reguleringsplan"],
        "concepts": ["overtredelsesgebyr", "forvaltningsrett"],
        "conclusions": [
            "Trefelling i strid med reguleringsplan kan utgjøre en «særlig alvorlig overtredelse» etter SAK10 § 16-1 andre ledd basert på en konkret helhetsvurdering der irreversibel skade, profesjonell aktør og økonomisk gevinst er skjerpende.",
            "Ved svært høye overtredelsesgebyrer bør bygningsmyndigheten vurdere om påtalemyndigheten er rett instans, da gebyr i øvre sjikt kan være tvilsomt etter EMK.",
            "Motiv om å avverge skaderisiko kan være et formildende moment i helhetsvurderingen av overtredelsesgebyrets størrelse.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/unntak-soknadsplikt/18-1128-2.md",
        "sections": [
            {"id": "sak10-4-1", "relevance": "primary"},
            {"id": "pbl-20-5", "relevance": "secondary"},
            {"id": "pbl-20-2", "relevance": "secondary"},
        ],
        "topics": ["unntak-soknadsplikt", "soknadsplikt"],
        "concepts": ["hoveddel", "tilleggsdel", "boenhet", "oppholdsrom"],
        "conclusions": [
            "Et vindfang er ikke rom for beboelse eller varig opphold, og kan derfor inngå i tilbygg inntil 15 m2 unntatt søknadsplikt etter SAK10 § 4-1 bokstav b.",
            "Begrepet beboelse i SAK10 § 4-1 bokstav b skal tolkes slik det er definert i veiledningen til § 4-1 bokstav a og § 3-1 bokstav b.",
            "Rom for varig opphold er definert i TEK17 § 1-3 bokstav l som stue, kjøkken og soverom — vindfang faller utenfor.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/unntak-soknadsplikt/22-1405-4.md",
        "sections": [
            {"id": "sak10-4-1", "relevance": "primary"},
            {"id": "sak10-3-2", "relevance": "primary"},
            {"id": "pbl-20-5", "relevance": "secondary"},
            {"id": "pbl-20-4", "relevance": "secondary"},
        ],
        "topics": ["unntak-soknadsplikt", "soknadsplikt", "LNF-omraade"],
        "concepts": ["frittliggende-smaabygg", "driftsbygg", "bra", "bya"],
        "conclusions": [
            "Mindre driftsbygninger i landbruket kan være unntatt søknadsplikt etter SAK10 § 4-1 bokstav a (inntil 50 m2) selv om driftsbygninger inntil 1000 m2 er søknadspliktige etter SAK10 § 3-2.",
            "SAK10 § 4-1 bokstav a kan brukes uavhengig av arealformål, også i LNFR-områder, så lenge eiendommen er bebygd.",
            "SAK10 § 4-1 bokstav c gir et selvstendig unntak for frittliggende byggverk inntil 15 m2 til drift av jordbruks-/skogbruksområder, også på ubebygd eiendom.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/unntak-soknadsplikt/22-5018-2.md",
        "sections": [
            {"id": "sak10-4-1", "relevance": "primary"},
        ],
        "topics": ["unntak-soknadsplikt", "saksbehandling"],
        "concepts": ["soknadsplikt"],
        "conclusions": [
            "Plikten til å melde inn tiltak etter SAK10 § 4-1 fjerde ledd er ikke sanksjonert.",
            "Manglende innmelding innen fireukersfristen har ingen konsekvenser for tiltakshavers rett til å benytte unntaket fra søknadsplikt.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/unntak-soknadsplikt/22-6902-2.md",
        "sections": [
            {"id": "sak10-4-1", "relevance": "primary"},
            {"id": "pbl-20-1", "relevance": "secondary"},
            {"id": "pbl-20-2", "relevance": "secondary"},
        ],
        "topics": ["unntak-soknadsplikt", "soknadsplikt"],
        "concepts": ["solceller", "teknisk-installasjon", "fasadeendring", "boenhet", "brannsikkerhet"],
        "conclusions": [
            "Solenergianlegg på enebolig (én bruksenhet) kan være unntatt søknadsplikt som enkel installasjon etter SAK10 § 4-1 bokstav e nr. 4.",
            "Ved vurderingen av om installasjonen er enkel skal det legges vekt på omfang, vanskelighetsgrad og konsekvenser av feil.",
            "Montering av solcelleanlegg på bygg med flere bruksenheter er søknadspliktig fordi installasjonen ikke skjer innenfor én bruksenhet.",
        ],
    },
    # === Batch 5: unntak-soknadsplikt (last 5) ===
    {
        "file": "data/tolkningsuttalelser/sak10/unntak-soknadsplikt/23-3026-2.md",
        "sections": [
            {"id": "sak10-4-1", "relevance": "primary"},
            {"id": "pbl-20-5", "relevance": "secondary"},
            {"id": "pbl-20-2", "relevance": "secondary"},
            {"id": "pbl-20-1", "relevance": "secondary"},
        ],
        "topics": ["unntak-soknadsplikt", "soknadsplikt"],
        "concepts": ["levegg", "tiltaksbegrep", "tomtegrense", "soknadsplikt"],
        "conclusions": [
            "Levegg inntil 1,8 m høyde og 10 m lengde med minst 1 m avstand til nabogrense, eller inntil 5 m lengde inntil nabogrense, er unntatt søknadsplikt etter SAK10 § 4-1 bokstav f.",
            "Gjerde mot vei inntil 1,5 m som ikke hindrer sikten er unntatt søknadsplikt, mens tette tyngre gjerder kan være søknadspliktige.",
            "Flere levegger i kombinasjon er ikke unntatt søknadsplikt.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/unntak-soknadsplikt/23-3107-3.md",
        "sections": [
            {"id": "sak10-4-1", "relevance": "primary"},
            {"id": "pbl-2-1", "relevance": "secondary"},
            {"id": "pbl-32-4", "relevance": "secondary"},
        ],
        "topics": ["unntak-soknadsplikt", "saksbehandling", "ulovlighetsoppfoelging"],
        "concepts": ["soknadsplikt", "tilsyn", "enkeltvedtak"],
        "conclusions": [
            "Tiltak meldt etter SAK10 § 4-1 fjerde ledd skal som hovedregel registreres i matrikkelen for å sikre oppdatert kartgrunnlag, selv om kommunen er usikker på lovligheten.",
            "Registrering i matrikkelen innebærer ikke at tiltaket er lovlig etter plan- og bygningsloven.",
            "Kommunen kan unnlate registrering kun der tiltaket er åpenbart ulovlig og det kreves retting eller stans etter pbl. § 32-4.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/unntak-soknadsplikt/24-2213-5.md",
        "sections": [
            {"id": "sak10-4-1", "relevance": "primary"},
            {"id": "pbl-20-5", "relevance": "secondary"},
            {"id": "pbl-20-1", "relevance": "secondary"},
        ],
        "topics": ["unntak-soknadsplikt", "soknadsplikt"],
        "concepts": ["soknadsplikt", "frittliggende-smaabygg", "tiltaksbegrep", "kumulering"],
        "conclusions": [
            "Unntakene i SAK10 § 4-1 gjelder normalt bare ett tiltak om gangen; flere tiltak som oppføres samtidig eller suksessivt skal vurderes samlet og er søknadspliktige.",
            "Tiltak som isolert sett er unntatt men er del av et større prosjekt må omsøkes samlet.",
            "En annen tilnærming ville gjøre at regelverket omgås og mister sin funksjon.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/unntak-soknadsplikt/id2922478.md",
        "sections": [
            {"id": "sak10-4-3", "relevance": "primary"},
            {"id": "pbl-20-6", "relevance": "secondary"},
            {"id": "sak10-4-1", "relevance": "secondary"},
            {"id": "pbl-20-5", "relevance": "secondary"},
            {"id": "pbl-20-2", "relevance": "secondary"},
        ],
        "topics": ["unntak-soknadsplikt", "infrastruktur-tilknytning", "reguleringsplan"],
        "concepts": ["soknadsplikt", "fasadeendring", "tekniske-krav"],
        "conclusions": [
            "Støyskjermer og støyvoller kan inngå i 'offentlig veganlegg' og være unntatt søknadsplikt etter SAK10 § 4-3 bokstav a dersom de er en naturlig del av veganlegget.",
            "Unntaket krever at tiltaket er detaljert avklart i reguleringsplan med hensyn til plassering, høyde, utstrekning, utforming og materialvalg.",
            "Fasadetiltak er sjelden tilstrekkelig detaljert avklart i reguleringsplan og vil normalt ikke være unntatt søknadsplikt etter SAK10 § 4-3.",
        ],
    },
    {
        "file": "data/tolkningsuttalelser/sak10/unntak-soknadsplikt/id3077778.md",
        "sections": [
            {"id": "sak10-3-1", "relevance": "primary"},
            {"id": "sak10-4-1", "relevance": "secondary"},
            {"id": "pbl-20-1", "relevance": "secondary"},
            {"id": "pbl-20-2", "relevance": "secondary"},
            {"id": "pbl-20-4", "relevance": "secondary"},
            {"id": "tek17-11-6", "relevance": "secondary"},
            {"id": "tek17-1-2", "relevance": "secondary"},
            {"id": "pbl-31-2", "relevance": "secondary"},
        ],
        "topics": ["unntak-soknadsplikt", "avstand-hovedregel", "soknadsplikt"],
        "concepts": ["frittliggende-smaabygg", "boenhet", "bra", "brannsikkerhet", "soknadsplikt", "vesentlig-endring", "baerende-konstruksjon"],
        "conclusions": [
            "Mikrohus (SAK10 § 3-1 bokstav e) kan ikke slås sammen fordi kravet til 'frittliggende' da ikke er oppfylt.",
            "Hovedregelen om 8 meters innbyrdes avstand mellom bygninger gjelder også mellom mikrohus, jf. TEK17 § 11-6.",
            "Tilbygg inntil 15 m2 til mikrohus kan isolert sett unntas søknadsplikt etter SAK10 § 4-1 bokstav b, men kan utgjøre en 'vesentlig endring' av en bygning på bare 30 m2 og dermed være søknadspliktig.",
        ],
    },
]


def update_frontmatter(filepath, classification):
    """Update frontmatter of a markdown file with classification data."""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Parse frontmatter
    fm_match = re.match(r"^---\n(.*?)\n---\n(.*)$", content, re.DOTALL)
    if not fm_match:
        print(f"  ERROR: No frontmatter in {filepath}")
        return False

    fm_text = fm_match.group(1)
    body = fm_match.group(2)

    # Parse YAML
    fm = yaml.safe_load(fm_text)

    # Build related list from sections (primary first, then secondary)
    related = []
    for sec in classification["sections"]:
        sid = sec["id"]
        # Convert to lov: format
        if sid.startswith("pbl-"):
            ref = f"lov:pbl§{sid[4:]}"
        elif sid.startswith("sak10-"):
            ref = f"lov:sak10§{sid[6:]}"
        elif sid.startswith("tek17-"):
            ref = f"lov:tek17§{sid[6:]}"
        else:
            continue
        related.append(ref)

    # Update fields
    fm["related"] = related
    fm["topics"] = classification["topics"]
    fm["concepts"] = classification.get("concepts", fm.get("concepts", []))
    fm["conclusions"] = classification["conclusions"]
    fm["llm_enriched"] = True

    # Rebuild YAML with proper formatting
    # Use custom dumper to get clean output
    class CleanDumper(yaml.SafeDumper):
        pass

    def str_representer(dumper, data):
        if "\n" in data or len(data) > 80:
            return dumper.represent_scalar("tag:yaml.org,2002:str", data, style=">")
        if any(c in data for c in ":#{}[]&*?|>',\""):
            return dumper.represent_scalar("tag:yaml.org,2002:str", data, style='"')
        return dumper.represent_scalar("tag:yaml.org,2002:str", data)

    CleanDumper.add_representer(str, str_representer)

    # Write back - preserve original key order
    ordered_keys = [
        "id", "type", "title", "short_title", "summary", "question_summary",
        "conclusion_summary", "topics", "concepts", "source_url", "source_name",
        "date", "last_verified", "status", "issuer", "case_reference",
        "law_sections", "llm_enriched", "related", "conclusions",
    ]

    lines = ["---"]
    written_keys = set()
    for key in ordered_keys:
        if key in fm:
            val = fm[key]
            written_keys.add(key)
            if isinstance(val, list):
                if not val:
                    lines.append(f"{key}: []")
                elif all(isinstance(v, str) for v in val):
                    lines.append(f"{key}:")
                    for item in val:
                        if any(c in item for c in ':#{}[]&*?|>\'"'):
                            lines.append(f'  - "{item}"')
                        else:
                            lines.append(f"  - {item}")
                else:
                    lines.append(f"{key}:")
                    for item in val:
                        lines.append(f"  - {item}")
            elif isinstance(val, bool):
                lines.append(f"{key}: {'true' if val else 'false'}")
            elif isinstance(val, str):
                if "\n" in val or len(val) > 80:
                    lines.append(f"{key}: >")
                    for line in val.strip().split("\n"):
                        lines.append(f"  {line}")
                elif any(c in val for c in ':#{}[]&*?|>\'"'):
                    lines.append(f'{key}: "{val}"')
                else:
                    lines.append(f"{key}: {val}")
            else:
                lines.append(f"{key}: {val}")

    # Write any remaining keys
    for key in fm:
        if key not in written_keys:
            val = fm[key]
            if isinstance(val, list):
                if not val:
                    lines.append(f"{key}: []")
                else:
                    lines.append(f"{key}:")
                    for item in val:
                        if isinstance(item, str) and any(c in item for c in ':#{}[]&*?|>\'"'):
                            lines.append(f'  - "{item}"')
                        else:
                            lines.append(f"  - {item}")
            elif isinstance(val, bool):
                lines.append(f"{key}: {'true' if val else 'false'}")
            elif isinstance(val, str):
                if "\n" in val or len(val) > 80:
                    lines.append(f"{key}: >")
                    for line in val.strip().split("\n"):
                        lines.append(f"  {line}")
                elif any(c in val for c in ':#{}[]&*?|>\'"'):
                    lines.append(f'{key}: "{val}"')
                else:
                    lines.append(f"{key}: {val}")
            else:
                lines.append(f"{key}: {val}")

    lines.append("---")

    new_content = "\n".join(lines) + "\n" + body

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(new_content)

    return True


def main():
    updated = 0
    failed = 0

    for cls in CLASSIFICATIONS:
        filepath = os.path.join("/home/user/Byggsok", cls["file"])
        if not os.path.exists(filepath):
            print(f"  MISSING: {filepath}")
            failed += 1
            continue

        n_primary = sum(1 for s in cls["sections"] if s["relevance"] == "primary")
        n_secondary = sum(1 for s in cls["sections"] if s["relevance"] == "secondary")
        section_ids = [s["id"] for s in cls["sections"]]

        print(f"  {cls['file']}")
        print(f"    §§: {n_primary}P + {n_secondary}S = {section_ids}")
        print(f"    topics: {cls['topics']}")
        print(f"    concepts: {cls.get('concepts', [])}")
        print(f"    conclusions: {len(cls['conclusions'])}")

        if update_frontmatter(filepath, cls):
            updated += 1
        else:
            failed += 1

    print(f"\nDone: {updated} updated, {failed} failed")


if __name__ == "__main__":
    main()
