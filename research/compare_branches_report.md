# Sammenligning av søkeresultater: Ansvarlig søker

**10 vanskelige spørsmål** testet mot to versjoner av hypergrafen.

| Versjon | Commit | Dato | Beskrivelse |
|---------|--------|------|-------------|
| **Gammel** | `a606824` | 2026-03-12 | Baseline (før Eckhoff-forbedringer) |
| **Ny** | `HEAD` | 2026-03-15 | Nåværende (etter 50+ PRs med Eckhoff, BM25, diversitetsinjeksjon) |

## Oppsummering per spørsmål

| # | Spørsmål | Gml | Ny | Overlap | Gml typer | Nye typer | Gml snitt-score | Ny snitt-score |
|---|---------|-----|-----|---------|-----------|----------|-----------------|----------------|
| Q01 | Hva er ansvarlig søkers plikter ved avvik mellom rammet... | 15 | 15 | 20.0% | 2 | 5 | 36.5 | 38.0 |
| Q02 | Kan ansvarlig søker trekke seg fra et prosjekt etter at... | 15 | 15 | 25.0% | 1 | 4 | 36.2 | 51.1 |
| Q03 | Hvilke krav gjelder for ansvarlig søkers samordningspli... | 15 | 15 | 15.4% | 1 | 4 | 38.0 | 46.3 |
| Q04 | Hva er reglene for søknad om ferdigattest når det oppda... | 15 | 15 | 30.4% | 1 | 4 | 45.9 | 60.3 |
| Q05 | Hvordan skal ansvarlig søker håndtere nabovarsling ved ... | 15 | 15 | 15.4% | 1 | 5 | 42.7 | 45.2 |
| Q06 | Hvilket ansvar har ansvarlig søker for å dokumentere at... | 15 | 15 | 25.0% | 1 | 5 | 40.3 | 47.5 |
| Q07 | Hva er konsekvensene for ansvarlig søker ved mangelfull... | 7 | 15 | 46.7% | 2 | 5 | 40.4 | 42.5 |
| Q08 | Kan kommunen kreve at ansvarlig søker innhenter uavheng... | 15 | 15 | 36.4% | 3 | 4 | 32.9 | 57.7 |
| Q09 | Hvordan skal ansvarlig søker forholde seg til dispensas... | 15 | 15 | 20.0% | 1 | 4 | 42.7 | 60.6 |
| Q10 | Hva er ansvarlig søkers rolle og ansvar ved bruksendrin... | 15 | 15 | 36.4% | 1 | 4 | 42.3 | 82.6 |

## Aggregerte metrikker

| Metrikk | Gammel | Ny | Endring |
|---------|--------|-----|---------|
| Gjennomsnittlig overlap | — | — | 27.1% |
| Kildetyper (snitt) | 1.4 | 4.4 | +3.0 |
| Relevans-score (snitt) | 39.8 | 53.2 | +13.4 |
| Unike kildetyper (totalt) | 4 | 5 | +1 |

## Eckhoff-diversitetsanalyse

Antall spørsmål med minst én kilde av hver type:

| Kildetype | Gammel | Ny |
|-----------|--------|-----|
| document | 10/10 | 10/10 |
| court_ruling | 1/10 | 10/10 ✅ |
| preparatory_work | 0/10 | 10/10 ✅ |
| circular | 1/10 | 10/10 ✅ |
| law_text | 0/10 | 0/10 |
| regulation_text | 0/10 | 0/10 |

## Detaljert sammenligning per spørsmål

### Q01: Hva er ansvarlig søkers plikter ved avvik mellom rammetillatelse og igangsettingstillatelse?

**Overlap**: 20.0% — **Score**: 36.5 → 38.0

**Topp 5 (gammel versjon):**

1. `dok:data:kdd-2020-20-3746-4` — score=46, type=document ✅
   *§ 21-7 - Departementet svarer på undersøkelse fra Sivilombudsmannen om tolkingen av plan- og bygningsloven § 21-7*
2. `dok:data:kdd-2018-18-3496-2` — score=45, type=document ✅
   *§ 21-5 og SAK10 § 6-2 - Om vegmyndighet kan unnlate å gi samtykke, tillatelse eller uttalelse på henvendelser fra tiltak*
3. `dok:data:kdd-2016-16-3588-2` — score=42, type=document ✅
   *§ 21-5 - Departementet besvarer spørsmål om hva kommunen kan gjøre dersom en særlovsmyndighet har avslått tiltaket etter*
4. `dok:data:somb-2022-5706` — score=40, type=document ❌
   *Søknad om endring av rammetillatelse til oppføring av enebolig*
5. `dok:data:somb-2011-730` — score=40, type=document ❌
   *Endring av det materielle rettsgrunnlaget i søkerens disfavør gjennom rettsstridig opptreden fra forvaltningen – spørsmå*

**Topp 5 (ny versjon):**

1. `data:prop-99-l-2013-2014` — score=66, type=preparatory_work 🆕
   *Prop. 99 L (2013-2014) — Endringer i plan- og bygningsloven (forenklinger i byggesaksdelen og oppheving av krav om lokal*
2. `data:prop-122-l-2009-2010` — score=56, type=preparatory_work 🆕
   *Prop. 122 L (2009-2010) — Endringer i plan- og bygningsloven (byggesaksdelen)*
3. `data:h-1-10-byggesaksdelen` — score=53, type=circular 🆕
   *Rundskriv H-1/10 — Ikraftsetting av byggesaksdelen i plan- og bygningsloven*
4. `dok:data:kdd-2020-20-3746-4` — score=53, type=document ✅
   *§ 21-7 - Departementet svarer på undersøkelse fra Sivilombudsmannen om tolkingen av plan- og bygningsloven § 21-7*
5. `data:ot-prp-45-2007-2008` — score=51, type=preparatory_work 🆕
   *Ot.prp. nr. 45 (2007-2008) — Om lov om planlegging og byggesaksbehandling (byggesaksdelen)*

**Nye funn (10 dokumenter kun i ny versjon):**
- `data:h-1-10-byggesaksdelen` (circular) — *Rundskriv H-1/10 — Ikraftsetting av byggesaksdelen i plan- og bygningsloven*
- `data:ot-prp-45-2007-2008` (preparatory_work) — *Ot.prp. nr. 45 (2007-2008) — Om lov om planlegging og byggesaksbehandling (byggesaksdelen)*
- `data:prop-122-l-2009-2010` (preparatory_work) — *Prop. 122 L (2009-2010) — Endringer i plan- og bygningsloven (byggesaksdelen)*
- `data:prop-99-l-2013-2014` (preparatory_work) — *Prop. 99 L (2013-2014) — Endringer i plan- og bygningsloven (forenklinger i byggesaksdelen og oppheving av krav om lokal*
- `dok:data:kdd-2014-14-1967` (document) — *§ 29-4 og SAK 10 § 6-4 - Om beregning av gesimshøyde -takterrasser/ altan i skrå flate*
- ... og 5 til

**Ikke lenger i topp (10 dokumenter kun i gammel):**
- `dok:data:kdd-2016-16-3679-2` (document) — *§ 21-4 m.fl - Departementets tolkingsuttalelse - nabovarsel til panthaver og fastsettelse av tiltaksklasse*
- `dok:data:kdd-2017-17-549-2` (document) — *Forholdet mellom naturmangfoldloven § 44 og plan- og bygningsloven*
- `dok:data:kdd-2021-21-1883-4` (document) — *§ 21-5 - Om samordningsplikten og planbestemmelser om dokumentasjon*
- `dok:data:kdd-2022-22-2504-4` (document) — *§ 21-2 og § 21-4 - Om søknad om riving, ferdigattest og oppføring av nybygg*
- `dok:data:kdd-2023-23-4688-3` (document) — *§ 25-1 - Om kommunens adgang til å føre tilsyn med flomveier i byggesak*
- ... og 5 til

---

### Q02: Kan ansvarlig søker trekke seg fra et prosjekt etter at tillatelse er gitt, og hva skjer da?

**Overlap**: 25.0% — **Score**: 36.2 → 51.1

**Topp 5 (gammel versjon):**

1. `dok:data:kdd-2023-23-1820` — score=61, type=document ✅
   *§ 23-1 - Om kommunens adgang til å unnta fra krav om ansvarsrett ved søknad om etterfølgende tillatelse når foretaket so*
2. `dok:data:sak10-id2548448` — score=49, type=document ✅
   *§ 12-2 - Ansvarlig søkers samordningsansvar*
3. `dok:data:kdd-2016-16-1798-2` — score=47, type=document ✅
   *§ 23-8 - Departementets tolkingsuttalelse om personlig ansvarsrett som selvbygger, jf. pbl. § 23-8 andre ledd og SAK §§ *
4. `dok:data:kdd-2020-20-3746-4` — score=45, type=document ✅
   *§ 21-7 - Departementet svarer på undersøkelse fra Sivilombudsmannen om tolkingen av plan- og bygningsloven § 21-7*
5. `dok:data:kdd-2016-16-3679-2` — score=41, type=document ✅
   *§ 21-4 m.fl - Departementets tolkingsuttalelse - nabovarsel til panthaver og fastsettelse av tiltaksklasse*

**Topp 5 (ny versjon):**

1. `data:hr-2020-312-a` — score=64, type=court_ruling 🆕
   *Bori III / Solem — ansvarlig søker*
2. `dok:data:kdd-2023-23-1820` — score=61, type=document ✅
   *§ 23-1 - Om kommunens adgang til å unnta fra krav om ansvarsrett ved søknad om etterfølgende tillatelse når foretaket so*
3. `data:prop-99-l-2013-2014` — score=58, type=preparatory_work 🆕
   *Prop. 99 L (2013-2014) — Endringer i plan- og bygningsloven (forenklinger i byggesaksdelen og oppheving av krav om lokal*
4. `data:hr-2021-2201-a` — score=57, type=court_ruling 🆕
   *Bori IV / Kruse Smith — terskel for tredjepartsansvar*
5. `dok:data:sak10-id2548448` — score=57, type=document ✅
   *§ 12-2 - Ansvarlig søkers samordningsansvar*

**Nye funn (9 dokumenter kun i ny versjon):**
- `data:h-1-10-byggesaksdelen` (circular) — *Rundskriv H-1/10 — Ikraftsetting av byggesaksdelen i plan- og bygningsloven*
- `data:hr-2017-1834-a` (court_ruling) — *Bori II / Branncelle — ansvarlig utførende*
- `data:hr-2020-312-a` (court_ruling) — *Bori III / Solem — ansvarlig søker*
- `data:hr-2021-2201-a` (court_ruling) — *Bori IV / Kruse Smith — terskel for tredjepartsansvar*
- `data:ot-prp-45-2007-2008` (preparatory_work) — *Ot.prp. nr. 45 (2007-2008) — Om lov om planlegging og byggesaksbehandling (byggesaksdelen)*
- ... og 4 til

**Ikke lenger i topp (9 dokumenter kun i gammel):**
- `dok:data:kdd-2015-15-4533-2` (document) — *§ 23-1 Tilbakemelding på henvendelse om muligheten for å unnta fra krav om ansvarsrett ved etablering av asylmottak*
- `dok:data:kdd-2016-16-5523-2` (document) — *Departementet besvarer henvendelse om sentral godkjenning ifm. avslag på fornyelse av godkjenningsområder for bl.a. utfø*
- `dok:data:kdd-2017-17-4308-2` (document) — *Departementet besvarer henvendelse om ansvarsrett for prosjektering og utførelse ifm. leveranse av utstyr*
- `dok:data:kdd-2017-17-5351-2` (document) — *Departementets tolking av begrepet husvogn og om plassering på egen tomt er et søknadspliktig tiltak*
- `dok:data:kdd-2018-18-1556-2` (document) — *§ 20-1 - Om hvilke regler som gjelder for midlertidige mobile knuseverk*
- ... og 4 til

---

### Q03: Hvilke krav gjelder for ansvarlig søkers samordningsplikt mellom de ansvarlige foretakene?

**Overlap**: 15.4% — **Score**: 38.0 → 46.3

**Topp 5 (gammel versjon):**

1. `dok:data:kdd-2023-23-1820` — score=59, type=document ✅
   *§ 23-1 - Om kommunens adgang til å unnta fra krav om ansvarsrett ved søknad om etterfølgende tillatelse når foretaket so*
2. `dok:data:sak10-id2548448` — score=50, type=document ✅
   *§ 12-2 - Ansvarlig søkers samordningsansvar*
3. `dok:data:kdd-2016-16-3679-2` — score=45, type=document ✅
   *§ 21-4 m.fl - Departementets tolkingsuttalelse - nabovarsel til panthaver og fastsettelse av tiltaksklasse*
4. `dok:data:kdd-2098-98-6718` — score=44, type=document ❌
   *§ 86 - Dispensasjon etter plan- og bygningsloven § 86 B*
5. `dok:data:kdd-2020-20-3746-4` — score=41, type=document ❌
   *§ 21-7 - Departementet svarer på undersøkelse fra Sivilombudsmannen om tolkingen av plan- og bygningsloven § 21-7*

**Topp 5 (ny versjon):**

1. `dok:data:kdd-2023-23-1820` — score=70, type=document ✅
   *§ 23-1 - Om kommunens adgang til å unnta fra krav om ansvarsrett ved søknad om etterfølgende tillatelse når foretaket so*
2. `data:prop-99-l-2013-2014` — score=60, type=preparatory_work 🆕
   *Prop. 99 L (2013-2014) — Endringer i plan- og bygningsloven (forenklinger i byggesaksdelen og oppheving av krav om lokal*
3. `dok:data:sak10-id2548448` — score=58, type=document ✅
   *§ 12-2 - Ansvarlig søkers samordningsansvar*
4. `data:ot-prp-45-2007-2008` — score=56, type=preparatory_work 🆕
   *Ot.prp. nr. 45 (2007-2008) — Om lov om planlegging og byggesaksbehandling (byggesaksdelen)*
5. `data:prop-122-l-2009-2010` — score=53, type=preparatory_work 🆕
   *Prop. 122 L (2009-2010) — Endringer i plan- og bygningsloven (byggesaksdelen)*

**Nye funn (11 dokumenter kun i ny versjon):**
- `data:h-1-10-byggesaksdelen` (circular) — *Rundskriv H-1/10 — Ikraftsetting av byggesaksdelen i plan- og bygningsloven*
- `data:hr-2020-312-a` (court_ruling) — *Bori III / Solem — ansvarlig søker*
- `data:hr-2021-2201-a` (court_ruling) — *Bori IV / Kruse Smith — terskel for tredjepartsansvar*
- `data:ot-prp-45-2007-2008` (preparatory_work) — *Ot.prp. nr. 45 (2007-2008) — Om lov om planlegging og byggesaksbehandling (byggesaksdelen)*
- `data:prop-110-l-2016-2017` (preparatory_work) — *Prop. 110 L (2016-2017) — Endringer i plan- og bygningsloven m.m. (mer effektive planprosesser, enklere saksbehandling o*
- ... og 6 til

**Ikke lenger i topp (11 dokumenter kun i gammel):**
- `dok:data:kdd-2011-11-1082-2` (document) — *§ 21-5 - Om samordningsplikt og SAK10 § 6-2*
- `dok:data:kdd-2017-17-5351-2` (document) — *Departementets tolking av begrepet husvogn og om plassering på egen tomt er et søknadspliktig tiltak*
- `dok:data:kdd-2018-18-2402-6` (document) — *§§ 23-3 og 32-10 - Svar på anmodning om omgjøring av Fylkesmannen i Oslo og Viken sitt vedtak av 02.05.2019. Fratagelse *
- `dok:data:kdd-2018-18-3496-2` (document) — *§ 21-5 og SAK10 § 6-2 - Om vegmyndighet kan unnlate å gi samtykke, tillatelse eller uttalelse på henvendelser fra tiltak*
- `dok:data:kdd-2020-20-3746-4` (document) — *§ 21-7 - Departementet svarer på undersøkelse fra Sivilombudsmannen om tolkingen av plan- og bygningsloven § 21-7*
- ... og 6 til

---

### Q04: Hva er reglene for søknad om ferdigattest når det oppdages ulovlige avvik under sluttkontrollen?

**Overlap**: 30.4% — **Score**: 45.9 → 60.3

**Topp 5 (gammel versjon):**

1. `dok:data:kdd-2023-23_5451` — score=71, type=document ✅
   *§§ 23-3 og 18-1 - Om § 23-3 er en selvstendig hjemmel for pålegg om retting, og om adgangen til å stille krav om bankgar*
2. `dok:data:kdd-2024-24-4458` — score=68, type=document ✅
   *§ 21-10 - Mulighet for å utstede ferdigattest der sluttrapport som viser faktisk disponering av avfall mangler*
3. `dok:data:kdd-2023-23-1820` — score=63, type=document ✅
   *§ 23-1 - Om kommunens adgang til å unnta fra krav om ansvarsrett ved søknad om etterfølgende tillatelse når foretaket so*
4. `dok:data:kdd-2023-23-1487` — score=51, type=document ❌
   *§ 18-1 - Om midlertidig utsettelse fra opparbeidelsesplikten ved fradeling etter § 20-1 bokstav m*
5. `dok:data:kdd-2011-11-1426-3` — score=48, type=document ❌
   *§ 21-9 - Om bortfall av tillatelse og spørsmål om ferdigattest*

**Topp 5 (ny versjon):**

1. `data:prop-122-l-2009-2010` — score=103, type=preparatory_work 🆕
   *Prop. 122 L (2009-2010) — Endringer i plan- og bygningsloven (byggesaksdelen)*
2. `data:prop-99-l-2013-2014` — score=80, type=preparatory_work 🆕
   *Prop. 99 L (2013-2014) — Endringer i plan- og bygningsloven (forenklinger i byggesaksdelen og oppheving av krav om lokal*
3. `data:ot-prp-45-2007-2008` — score=77, type=preparatory_work 🆕
   *Ot.prp. nr. 45 (2007-2008) — Om lov om planlegging og byggesaksbehandling (byggesaksdelen)*
4. `dok:data:kdd-2024-24-4458` — score=76, type=document ✅
   *§ 21-10 - Mulighet for å utstede ferdigattest der sluttrapport som viser faktisk disponering av avfall mangler*
5. `dok:data:kdd-2023-23_5451` — score=70, type=document ✅
   *§§ 23-3 og 18-1 - Om § 23-3 er en selvstendig hjemmel for pålegg om retting, og om adgangen til å stille krav om bankgar*

**Nye funn (8 dokumenter kun i ny versjon):**
- `data:h-1-10-byggesaksdelen` (circular) — *Rundskriv H-1/10 — Ikraftsetting av byggesaksdelen i plan- og bygningsloven*
- `data:hr-2020-312-a` (court_ruling) — *Bori III / Solem — ansvarlig søker*
- `data:hr-2021-2201-a` (court_ruling) — *Bori IV / Kruse Smith — terskel for tredjepartsansvar*
- `data:lb-2009-6346` (court_ruling) — *Erstatning for manglende kontroll ved brukstillatelse*
- `data:ot-prp-45-2007-2008` (preparatory_work) — *Ot.prp. nr. 45 (2007-2008) — Om lov om planlegging og byggesaksbehandling (byggesaksdelen)*
- ... og 3 til

**Ikke lenger i topp (8 dokumenter kun i gammel):**
- `dok:data:kdd-2010-` (document) — *§§ 23-3 og 18-1 - Om § 23-3 er en selvstendig hjemmel for pålegg om retting, og om adgangen til å stille krav om bankgar*
- `dok:data:kdd-2011-11-1426-3` (document) — *§ 21-9 - Om bortfall av tillatelse og spørsmål om ferdigattest*
- `dok:data:kdd-2020-20-3746-4` (document) — *§ 21-7 - Departementet svarer på undersøkelse fra Sivilombudsmannen om tolkingen av plan- og bygningsloven § 21-7*
- `dok:data:kdd-2022-22-3414-2` (document) — *§ 21-10 - Om ferdigattest på bolig med feil på det elektriske anlegget*
- `dok:data:kdd-2023-23-1487` (document) — *§ 18-1 - Om midlertidig utsettelse fra opparbeidelsesplikten ved fradeling etter § 20-1 bokstav m*
- ... og 3 til

---

### Q05: Hvordan skal ansvarlig søker håndtere nabovarsling ved tiltak som berører flere eiendommer?

**Overlap**: 15.4% — **Score**: 42.7 → 45.2

**Topp 5 (gammel versjon):**

1. `dok:data:kdd-2020-20_5393` — score=74, type=document ✅
   *§ 21-3 - Om nabovarsel i sameier*
2. `dok:data:kdd-2016-16-3679-2` — score=50, type=document ❌
   *§ 21-4 m.fl - Departementets tolkingsuttalelse - nabovarsel til panthaver og fastsettelse av tiltaksklasse*
3. `dok:data:somb-2021-2112` — score=45, type=document ✅
   *Tolkning av reguleringsplan – spørsmål om bindende tomtegrenser*
4. `dok:data:kdd-2022-22-675-2` — score=43, type=document ❌
   *§ 21-3 - Om nabovarsel når mottaker er død og dødsboet eller boets adresse ikke fremgår av matrikkelen*
5. `dok:data:kdd-2024-24-797` — score=41, type=document ✅
   *Om det er nødvendig med dispensasjon fra plangrunnlaget ved søknad om byggetiltak der det tidligere er gitt tillatelse t*

**Topp 5 (ny versjon):**

1. `dok:data:kdd-2020-20_5393` — score=88, type=document ✅
   *§ 21-3 - Om nabovarsel i sameier*
2. `data:prop-99-l-2013-2014` — score=82, type=preparatory_work 🆕
   *Prop. 99 L (2013-2014) — Endringer i plan- og bygningsloven (forenklinger i byggesaksdelen og oppheving av krav om lokal*
3. `data:ot-prp-45-2007-2008` — score=73, type=preparatory_work 🆕
   *Ot.prp. nr. 45 (2007-2008) — Om lov om planlegging og byggesaksbehandling (byggesaksdelen)*
4. `data:ot-prp-32-2007-2008-dispensasjon` — score=68, type=preparatory_work 🆕
   *Ot.prp. nr. 32 (2007-2008) — Om dispensasjon (kapittel 19)*
5. `data:hr-2020-312-a` — score=60, type=court_ruling 🆕
   *Bori III / Solem — ansvarlig søker*

**Nye funn (11 dokumenter kun i ny versjon):**
- `data:h-1-10-byggesaksdelen` (circular) — *Rundskriv H-1/10 — Ikraftsetting av byggesaksdelen i plan- og bygningsloven*
- `data:hr-2020-312-a` (court_ruling) — *Bori III / Solem — ansvarlig søker*
- `data:ot-prp-32-2007-2008-dispensasjon` (preparatory_work) — *Ot.prp. nr. 32 (2007-2008) — Om dispensasjon (kapittel 19)*
- `data:ot-prp-45-2007-2008` (preparatory_work) — *Ot.prp. nr. 45 (2007-2008) — Om lov om planlegging og byggesaksbehandling (byggesaksdelen)*
- `data:prop-122-l-2009-2010` (preparatory_work) — *Prop. 122 L (2009-2010) — Endringer i plan- og bygningsloven (byggesaksdelen)*
- ... og 6 til

**Ikke lenger i topp (11 dokumenter kun i gammel):**
- `dok:data:kdd-2016-16-3679-2` (document) — *§ 21-4 m.fl - Departementets tolkingsuttalelse - nabovarsel til panthaver og fastsettelse av tiltaksklasse*
- `dok:data:kdd-2020-20-3746-4` (document) — *§ 21-7 - Departementet svarer på undersøkelse fra Sivilombudsmannen om tolkingen av plan- og bygningsloven § 21-7*
- `dok:data:kdd-2020-20-4288-3` (document) — *§ 29-4 - Om gjenboer må samtykke til plassering av forstøtningsmur nærmere enn 4 meter fra tomtegrense*
- `dok:data:kdd-2022-22-675-2` (document) — *§ 21-3 - Om nabovarsel når mottaker er død og dødsboet eller boets adresse ikke fremgår av matrikkelen*
- `dok:data:kdd-2023-23-1820` (document) — *§ 23-1 - Om kommunens adgang til å unnta fra krav om ansvarsrett ved søknad om etterfølgende tillatelse når foretaket so*
- ... og 6 til

---

### Q06: Hvilket ansvar har ansvarlig søker for å dokumentere at tiltaket oppfyller TEK17 krav til universell utforming?

**Overlap**: 25.0% — **Score**: 40.3 → 47.5

**Topp 5 (gammel versjon):**

1. `dok:data:kdd-2023-23-1820` — score=57, type=document ✅
   *§ 23-1 - Om kommunens adgang til å unnta fra krav om ansvarsrett ved søknad om etterfølgende tillatelse når foretaket so*
2. `dok:data:kdd-2024-24-4458` — score=49, type=document ❌
   *§ 21-10 - Mulighet for å utstede ferdigattest der sluttrapport som viser faktisk disponering av avfall mangler*
3. `dok:data:kdd-2020-20-3746-4` — score=45, type=document ✅
   *§ 21-7 - Departementet svarer på undersøkelse fra Sivilombudsmannen om tolkingen av plan- og bygningsloven § 21-7*
4. `dok:data:kdd-2015-15-3058-22` — score=45, type=document ✅
   *§ 28-1 og SAK § 5-4 - Kommunens adgang til å kreve dokumentasjon av sikkerhet mot fare ved søknad om fradeling ifm innlø*
5. `dok:data:kdd-2024-24-2387` — score=45, type=document ❌
   *§ 29-4 - Måling av avstand til nabogrense og TEK17 § 6-2*

**Topp 5 (ny versjon):**

1. `data:ot-prp-45-2007-2008` — score=78, type=preparatory_work 🆕
   *Ot.prp. nr. 45 (2007-2008) — Om lov om planlegging og byggesaksbehandling (byggesaksdelen)*
2. `dok:data:kdd-2020-20-3746-4` — score=59, type=document ✅
   *§ 21-7 - Departementet svarer på undersøkelse fra Sivilombudsmannen om tolkingen av plan- og bygningsloven § 21-7*
3. `data:hr-2020-312-a` — score=58, type=court_ruling 🆕
   *Bori III / Solem — ansvarlig søker*
4. `data:prop-99-l-2013-2014` — score=57, type=preparatory_work 🆕
   *Prop. 99 L (2013-2014) — Endringer i plan- og bygningsloven (forenklinger i byggesaksdelen og oppheving av krav om lokal*
5. `dok:data:kdd-2023-23-1820` — score=56, type=document ✅
   *§ 23-1 - Om kommunens adgang til å unnta fra krav om ansvarsrett ved søknad om etterfølgende tillatelse når foretaket so*

**Nye funn (9 dokumenter kun i ny versjon):**
- `data:h-1-10-byggesaksdelen` (circular) — *Rundskriv H-1/10 — Ikraftsetting av byggesaksdelen i plan- og bygningsloven*
- `data:hr-2020-312-a` (court_ruling) — *Bori III / Solem — ansvarlig søker*
- `data:ot-prp-45-2007-2008` (preparatory_work) — *Ot.prp. nr. 45 (2007-2008) — Om lov om planlegging og byggesaksbehandling (byggesaksdelen)*
- `data:prop-122-l-2009-2010` (preparatory_work) — *Prop. 122 L (2009-2010) — Endringer i plan- og bygningsloven (byggesaksdelen)*
- `data:prop-99-l-2013-2014` (preparatory_work) — *Prop. 99 L (2013-2014) — Endringer i plan- og bygningsloven (forenklinger i byggesaksdelen og oppheving av krav om lokal*
- ... og 4 til

**Ikke lenger i topp (9 dokumenter kun i gammel):**
- `dok:data:kdd-2017-17-5351-2` (document) — *Departementets tolking av begrepet husvogn og om plassering på egen tomt er et søknadspliktig tiltak*
- `dok:data:kdd-2019-19-5053-3` (document) — *§ 28-5 - Departementet svarer på spørsmål om tolking av plan- og bygningsloven § 28-5*
- `dok:data:kdd-2022-22-5620-3` (document) — *§ 20-1 - Om søknadsplikt for avvikling av heis*
- `dok:data:kdd-2023-23-1848` (document) — *§ 28-7, § 30-6 - Parkeringskrav og beregning av utnytting for fritidsbebyggelse*
- `dok:data:kdd-2024-24-2387` (document) — *§ 29-4 - Måling av avstand til nabogrense og TEK17 § 6-2*
- ... og 4 til

---

### Q07: Hva er konsekvensene for ansvarlig søker ved mangelfull gjennomføringsplan etter SAK10?

**Overlap**: 46.7% — **Score**: 40.4 → 42.5

**Topp 5 (gammel versjon):**

1. `dok:data:kdd-2015-15-3058-22` — score=54, type=document ✅
   *§ 28-1 og SAK § 5-4 - Kommunens adgang til å kreve dokumentasjon av sikkerhet mot fare ved søknad om fradeling ifm innlø*
2. `dok:data:kdd-2023-23-1820` — score=53, type=document ✅
   *§ 23-1 - Om kommunens adgang til å unnta fra krav om ansvarsrett ved søknad om etterfølgende tillatelse når foretaket so*
3. `dok:data:sak10-id2548448` — score=49, type=document ✅
   *§ 12-2 - Ansvarlig søkers samordningsansvar*
4. `dok:data:kdd-2016-16-3679-2` — score=49, type=document ✅
   *§ 21-4 m.fl - Departementets tolkingsuttalelse - nabovarsel til panthaver og fastsettelse av tiltaksklasse*
5. `dok:data:kdd-2020-20-3746-4` — score=48, type=document ✅
   *§ 21-7 - Departementet svarer på undersøkelse fra Sivilombudsmannen om tolkingen av plan- og bygningsloven § 21-7*

**Topp 5 (ny versjon):**

1. `data:prop-99-l-2013-2014` — score=59, type=preparatory_work 🆕
   *Prop. 99 L (2013-2014) — Endringer i plan- og bygningsloven (forenklinger i byggesaksdelen og oppheving av krav om lokal*
2. `dok:data:sak10-id2548448` — score=59, type=document ✅
   *§ 12-2 - Ansvarlig søkers samordningsansvar*
3. `dok:data:kdd-2023-23-1820` — score=53, type=document ✅
   *§ 23-1 - Om kommunens adgang til å unnta fra krav om ansvarsrett ved søknad om etterfølgende tillatelse når foretaket so*
4. `dok:data:kdd-2015-15-3058-22` — score=53, type=document ✅
   *§ 28-1 og SAK § 5-4 - Kommunens adgang til å kreve dokumentasjon av sikkerhet mot fare ved søknad om fradeling ifm innlø*
5. `data:prop-122-l-2009-2010` — score=50, type=preparatory_work 🆕
   *Prop. 122 L (2009-2010) — Endringer i plan- og bygningsloven (byggesaksdelen)*

**Nye funn (8 dokumenter kun i ny versjon):**
- `data:h-1-10-byggesaksdelen` (circular) — *Rundskriv H-1/10 — Ikraftsetting av byggesaksdelen i plan- og bygningsloven*
- `data:hr-2020-312-a` (court_ruling) — *Bori III / Solem — ansvarlig søker*
- `data:hr-2021-2201-a` (court_ruling) — *Bori IV / Kruse Smith — terskel for tredjepartsansvar*
- `data:ot-prp-45-2007-2008` (preparatory_work) — *Ot.prp. nr. 45 (2007-2008) — Om lov om planlegging og byggesaksbehandling (byggesaksdelen)*
- `data:prop-122-l-2009-2010` (preparatory_work) — *Prop. 122 L (2009-2010) — Endringer i plan- og bygningsloven (byggesaksdelen)*
- ... og 3 til

---

### Q08: Kan kommunen kreve at ansvarlig søker innhenter uavhengig kontroll, og i hvilke tilfeller?

**Overlap**: 36.4% — **Score**: 32.9 → 57.7

**Topp 5 (gammel versjon):**

1. `dok:data:kdd-2023-23-1820` — score=65, type=document ✅
   *§ 23-1 - Om kommunens adgang til å unnta fra krav om ansvarsrett ved søknad om etterfølgende tillatelse når foretaket so*
2. `dok:data:kdd-2018-18-1449-2` — score=48, type=document ✅
   *§ 24-1 - Om forhåndsvarsel av uavhengig kontroll etter SAK10 § 14-3*
3. `dok:data:kdd-2016-16-1798-2` — score=48, type=document ✅
   *§ 23-8 - Departementets tolkingsuttalelse om personlig ansvarsrett som selvbygger, jf. pbl. § 23-8 andre ledd og SAK §§ *
4. `dok:data:kdd-2015-15-3058-22` — score=38, type=document ❌
   *§ 28-1 og SAK § 5-4 - Kommunens adgang til å kreve dokumentasjon av sikkerhet mot fare ved søknad om fradeling ifm innlø*
5. `dok:data:kdd-2023-23-5451` — score=37, type=document ✅
   *§§ 23-3 og 18-1 - Om § 23-3 er en selvstendig hjemmel for pålegg om retting, og om adgangen til å stille krav om bankgar*

**Topp 5 (ny versjon):**

1. `data:prop-122-l-2009-2010` — score=96, type=preparatory_work 🆕
   *Prop. 122 L (2009-2010) — Endringer i plan- og bygningsloven (byggesaksdelen)*
2. `data:ot-prp-45-2007-2008` — score=79, type=preparatory_work 🆕
   *Ot.prp. nr. 45 (2007-2008) — Om lov om planlegging og byggesaksbehandling (byggesaksdelen)*
3. `data:h-1-10-byggesaksdelen` — score=69, type=circular ✅
   *Rundskriv H-1/10 — Ikraftsetting av byggesaksdelen i plan- og bygningsloven*
4. `dok:data:kdd-2023-23-1820` — score=67, type=document ✅
   *§ 23-1 - Om kommunens adgang til å unnta fra krav om ansvarsrett ved søknad om etterfølgende tillatelse når foretaket so*
5. `dok:data:kdd-2023-23-5451` — score=64, type=document ✅
   *§§ 23-3 og 18-1 - Om § 23-3 er en selvstendig hjemmel for pålegg om retting, og om adgangen til å stille krav om bankgar*

**Nye funn (7 dokumenter kun i ny versjon):**
- `data:hr-2020-312-a` (court_ruling) — *Bori III / Solem — ansvarlig søker*
- `data:ot-prp-45-2007-2008` (preparatory_work) — *Ot.prp. nr. 45 (2007-2008) — Om lov om planlegging og byggesaksbehandling (byggesaksdelen)*
- `data:prop-122-l-2009-2010` (preparatory_work) — *Prop. 122 L (2009-2010) — Endringer i plan- og bygningsloven (byggesaksdelen)*
- `data:prop-99-l-2013-2014` (preparatory_work) — *Prop. 99 L (2013-2014) — Endringer i plan- og bygningsloven (forenklinger i byggesaksdelen og oppheving av krav om lokal*
- `data:rt-2015-276` (court_ruling) — *Bori I — tredjepartsansvar for ansvarlige foretak*
- ... og 2 til

**Ikke lenger i topp (7 dokumenter kun i gammel):**
- `dok:data:kdd-2014-14-5639-2` (document) — *Tilbakemelding på henvendelse om kommunenes ansvar for feil ansvarlig søker har gjort under byggesaksbehandlingen*
- `dok:data:kdd-2015-15-3058-22` (document) — *§ 28-1 og SAK § 5-4 - Kommunens adgang til å kreve dokumentasjon av sikkerhet mot fare ved søknad om fradeling ifm innlø*
- `dok:data:kdd-2015-15-4533-2` (document) — *§ 23-1 Tilbakemelding på henvendelse om muligheten for å unnta fra krav om ansvarsrett ved etablering av asylmottak*
- `dok:data:kdd-2024-24-969` (document) — *§ 21-6 - Om endring av reguleringsplan og oppheving av vedak i strid med privatrettslige rettigheter*
- `dok:data:somb-2015-1370` (document) — *Betydningen av økonomiske og praktiske konsekvenser i en etterhåndssøknad om dispensasjon*
- ... og 2 til

---

### Q09: Hvordan skal ansvarlig søker forholde seg til dispensasjonssøknad for tiltak i LNF-område med strandsone?

**Overlap**: 20.0% — **Score**: 42.7 → 60.6

**Topp 5 (gammel versjon):**

1. `dok:data:kdd-2024-24_3279` — score=71, type=document ✅
   *§ 19-2 - Spørsmål om krav til dispensasjon fra 100-metersbeltet eller LNFR for etablering av VA-anlegg*
2. `dok:data:kdd-2015-15-3058-22` — score=66, type=document ✅
   *§ 28-1 og SAK § 5-4 - Kommunens adgang til å kreve dokumentasjon av sikkerhet mot fare ved søknad om fradeling ifm innlø*
3. `dok:data:kdd-2017-17-1557-2` — score=65, type=document ✅
   *§ 27-1, § 27-2 og § 27-4 - Om dokumentasjon ved fradeling til uendret bruk*
4. `dok:data:kdd-2015-15-1665` — score=57, type=document ✅
   *§ 1-8,  § 20-1 og kapittel 20 - Oppfylling av sandstrender langs kysten*
5. `dok:data:somb-2014-3266` — score=46, type=document ❌
   *Undersøkelse av eget tiltak – Gulen kommunes praksis ved dispensasjon fra kommuneplanens arealdel Ombudsmannen har av eg*

**Topp 5 (ny versjon):**

1. `dok:data:kdd-2024-24_3279` — score=78, type=document ✅
   *§ 19-2 - Spørsmål om krav til dispensasjon fra 100-metersbeltet eller LNFR for etablering av VA-anlegg*
2. `data:hr-2020-1869-a` — score=71, type=court_ruling 🆕
   *Strandsone og kommuneplan — LNF-formål i sjønære områder*
3. `data:prop-99-l-2013-2014` — score=67, type=preparatory_work 🆕
   *Prop. 99 L (2013-2014) — Endringer i plan- og bygningsloven (forenklinger i byggesaksdelen og oppheving av krav om lokal*
4. `dok:data:kdd-2015-15-3058-22` — score=65, type=document ✅
   *§ 28-1 og SAK § 5-4 - Kommunens adgang til å kreve dokumentasjon av sikkerhet mot fare ved søknad om fradeling ifm innlø*
5. `data:ot-prp-45-2007-2008` — score=64, type=preparatory_work 🆕
   *Ot.prp. nr. 45 (2007-2008) — Om lov om planlegging og byggesaksbehandling (byggesaksdelen)*

**Nye funn (10 dokumenter kun i ny versjon):**
- `data:hr-2020-1869-a` (court_ruling) — *Strandsone og kommuneplan — LNF-formål i sjønære områder*
- `data:la-2019-8060` (court_ruling) — *Sjøbod i strandsone — presedenseffekt*
- `data:la-2022-95573` (court_ruling) — *Etterhåndsgodkjennelse i strandsone — allerede utført tiltak*
- `data:lb-2024-8424` (court_ruling) — *Brygge i Bærum — dispensasjon i nedbygget strandsone*
- `data:ot-prp-32-2007-2008-plandelen` (preparatory_work) — *Ot.prp. nr. 32 (2007-2008) — Om lov om planlegging og byggesaksbehandling (plandelen, kap. 1-18)*
- ... og 5 til

**Ikke lenger i topp (10 dokumenter kun i gammel):**
- `dok:data:kdd-2016-eldre-planer-strandsonen` (document) — *Byggeforbudet i 100-metersbeltet — virkning for eldre reguleringsplaner uten byggegrense*
- `dok:data:kdd-2016-vilkaar-dispensasjon-villavogner` (document) — *Vilkår for dispensasjon — villavogner i strandsonen*
- `dok:data:kdd-2020-20-3746-4` (document) — *§ 21-7 - Departementet svarer på undersøkelse fra Sivilombudsmannen om tolkingen av plan- og bygningsloven § 21-7*
- `dok:data:kdd-2023-23-4688-3` (document) — *§ 25-1 - Om kommunens adgang til å føre tilsyn med flomveier i byggesak*
- `dok:data:kdd-2025-dispensasjon-va-anlegg` (document) — *Krav til dispensasjon fra 100-metersbeltet eller LNFR for etablering av VA-anlegg*
- ... og 5 til

---

### Q10: Hva er ansvarlig søkers rolle og ansvar ved bruksendring fra næring til bolig etter PBL § 20-1?

**Overlap**: 36.4% — **Score**: 42.3 → 82.6

**Topp 5 (gammel versjon):**

1. `dok:data:kdd-2020-201011320eotkh-guh` — score=62, type=document ✅
   *§ 20-1 - Om oppføring av reingjerder, og forholdet mellom reindriftsloven og plan- og bygningsloven*
2. `dok:data:kdd-2012-12_5919` — score=52, type=document ✅
   *§ 20-1 første ledd bokstav m - Omgjøring av festegrunn til grunneiendom - Miljøverndepartementets brev*
3. `dok:data:kdd-2022-22-1943-2` — score=48, type=document ✅
   *§ 20-1 - Om bruksendring av eldre bygning og mulighet for unntak fra tekniske krav etter § 31-2*
4. `dok:data:kdd-2015-15-1439-2` — score=47, type=document ✅
   *§ 20-1 - Om hyblifisering og bruksendring*
5. `dok:data:kdd-2022-22-4570-2` — score=47, type=document ✅
   *§ 20-1 - Om bruksendring i boenhet  og om SAK10 § 2-1*

**Topp 5 (ny versjon):**

1. `data:prop-99-l-2013-2014` — score=129, type=preparatory_work 🆕
   *Prop. 99 L (2013-2014) — Endringer i plan- og bygningsloven (forenklinger i byggesaksdelen og oppheving av krav om lokal*
2. `data:ot-prp-45-2007-2008` — score=109, type=preparatory_work 🆕
   *Ot.prp. nr. 45 (2007-2008) — Om lov om planlegging og byggesaksbehandling (byggesaksdelen)*
3. `data:prop-122-l-2009-2010` — score=97, type=preparatory_work 🆕
   *Prop. 122 L (2009-2010) — Endringer i plan- og bygningsloven (byggesaksdelen)*
4. `dok:data:kdd-2022-22-1943-2` — score=92, type=document ✅
   *§ 20-1 - Om bruksendring av eldre bygning og mulighet for unntak fra tekniske krav etter § 31-2*
5. `dok:data:kdd-2015-15-1439-2` — score=89, type=document ✅
   *§ 20-1 - Om hyblifisering og bruksendring*

**Nye funn (7 dokumenter kun i ny versjon):**
- `data:h-1-10-byggesaksdelen` (circular) — *Rundskriv H-1/10 — Ikraftsetting av byggesaksdelen i plan- og bygningsloven*
- `data:lf-2024-88140` (court_ruling) — *Ulovlig utleie — straff for bruksendring uten søknad*
- `data:ot-prp-45-2007-2008` (preparatory_work) — *Ot.prp. nr. 45 (2007-2008) — Om lov om planlegging og byggesaksbehandling (byggesaksdelen)*
- `data:prop-122-l-2009-2010` (preparatory_work) — *Prop. 122 L (2009-2010) — Endringer i plan- og bygningsloven (byggesaksdelen)*
- `data:prop-99-l-2013-2014` (preparatory_work) — *Prop. 99 L (2013-2014) — Endringer i plan- og bygningsloven (forenklinger i byggesaksdelen og oppheving av krav om lokal*
- ... og 2 til

**Ikke lenger i topp (7 dokumenter kun i gammel):**
- `dok:data:kdd-2010-10-2102-3` (document) — *§ 31-2 - Om tiltak på eksisterende bebyggelse*
- `dok:data:kdd-2014-14-1637` (document) — *§ 28-1 - Om utbygging i fareområde*
- `dok:data:kdd-2014-14-6652-2` (document) — *§ 31-2  - Om uforholdmessige kostnader og forståelsen av fjerde ledd*
- `dok:data:kdd-2017-17-5351-2` (document) — *Departementets tolking av begrepet husvogn og om plassering på egen tomt er et søknadspliktig tiltak*
- `dok:data:kdd-2020-20-3746-4` (document) — *§ 21-7 - Departementet svarer på undersøkelse fra Sivilombudsmannen om tolkingen av plan- og bygningsloven § 21-7*
- ... og 2 til

---
