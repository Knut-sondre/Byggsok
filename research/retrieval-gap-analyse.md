# Retrieval Gap-analyse

> Systematisk kartlegging av dokumenter som `resolve_question_broad()` bommer på,
> med rotårsaksanalyse og forbedringsforslag.
>
> Opprettet: 2026-03-19 (sesjon 30)

## Problemstilling

Når brukere stiller juridiske spørsmål, kjører systemet `resolve_question_broad()`
som bruker tre kanaler: graftraversering, paragraf-referansesøk og keyword-søk (BM25).
For spørsmål der den relevante paragrafen har mange tilknyttede dokumenter (f.eks.
§ 19-2 med 152 docs, § 20-1 med 257 docs), drukner konseptuelt relevante men
leksikalsk ulike dokumenter i kandidatpoolen.

**Kjerneproblemet**: Systemet kjører én query med ett sett søkeord. Manuell
reformulering med alternative vokabular finner dokumenter systemet bommer på.
Dette er et **vokabularmismatch-problem** forsterket av **brede paragrafer**.

## Identifiserte rotårsaker

| # | Rotårsak | Beskrivelse | Estimert impact |
|---|----------|-------------|-----------------|
| R1 | **Vokabularmismatch** | Bruker sier «friområde», dokumentet sier «fellesareal/friareal/park/lekeplass». BM25 treffer ikke. | Høy |
| R2 | **Brede §§ oversvømmer** | § 19-2 (152 docs), § 20-1 (257 docs) — relevant doc drukner i kandidatpool | Høy |
| R3 | **Ingen multi-query** | Systemet kjører 1 query. Manuell reformulering (3-6 queries) finner mer. | Høy |
| R4 | **Svak synonym-ekspansjon** | Juridisk norsk har domene-spesifikke konseptkoblinger som generell synonymliste ikke dekker | Middels |
| R5 | **Mangelfull concept-tagging** | Dokumenter mangler granulære konsept-tags (f.eks. «passivitet», «manglende-gjennomforing», «planens-alder») | Middels |
| R6 | **Manglende sub-tematisering** | § 19-2 har ingen sub-temaer. «dispensasjon-arealformål» vs «dispensasjon-strandsone» ville snevret inn. | Middels |
| R7 | **Undertaging av law_sections** | Dokument diskuterer en § eksplisitt i brødteksten men mangler den i `law_sections`-metadata. Grafkant eksisterer ikke. | Høy |
| R8 | **Incoming-data ikke indeksert** | Data i `data/incoming/` er ikke integrert i hypergrafen. Autoritativt innhold utilgjengelig for søk. | Middels |
| R9 | **Feil §-klassifisering** | Bruker nevner feil § eller systemet klassifiserer til feil §. Hele søket går mot feil kandidatpool. | Høy |
| R10 | **Kryssreferanse-gap** | Spørsmål krysser paragrafgrenser (§31-2/§31-3/§32-3/§12-4), men grafen mangler kanter mellom samspillende §§ | Middels |
| R11 | **For bred tema-tag** | Temaer som «ulovlighetsoppfoelging» fanger alt fra tvangsmulkt til saksbehandlingsfrister — ingen granularitet | Middels |
| R12 | **Manglende rettsinstitutt-ekspansjon** | Juridisk koblede rettsinstitutt (rekkefølgekrav↔utbyggingsavtale, unntak↔dispensasjon) ekspanderes ikke automatisk i klassifiseringen. Kryssreferanser i lovtekst fanges ikke. | Høy |
| R13 | **Signal-word-ekspansjon blåser opp søkeseksjoner** | Signal-words fra keywords legger til generiske SAK10-§§ (§2-1, §4-1, §4-2) i søkesettet. Dokumenter koblet til disse brede §§ får kunstig høy overlap-score og fortrenger spesialiserte dokumenter. | Høy |
| R14 | **Flat seksjonsvekting i overlap-scoring** | Overlap-formelen (`overlap * 3`) skiller ikke mellom brukerens klassifiserte §§ og §§ lagt til av signal-word-ekspansjon eller sub-node-ekspansjon. Et treff på en generisk SAK10-§ gir like mye som et treff på kjerneseksjonen. | Høy |
| R15 | **Aggressiv sub-node-ekspansjon** | Brede §§ (TEK17 §1-2, SAK10 §4-1) ekspanderes til 20-37 sub-noder inkl. irrelevante ledd/bokstaver. Dokumenter som treffer *et vilkårlig* ledd får overlap-score. | Middels |

## Eksperiment-logg

Hver rad er ett brukerspørsmål der vi sammenligner førstegangs-søk med utvidet manuelt søk.

### Format

```
### Case N: [kort beskrivelse]
- **Spørsmål**: [brukerens spørsmål]
- **Klassifisert til**: [§§]
- **Kandidatpool**: [antall docs på valgte §§]
- **Funnet i første søk**: [antall relevante]
- **Funnet ved manuell reformulering**: [antall ekstra relevante]
- **Bommede dokumenter**:
  | Dokument | Hvorfor bommet | Rotårsak(er) |
  |----------|---------------|--------------|
  | ... | ... | R1, R3 |
- **Reformuleringer som traff**: [hvilke alternative queries fant dem]
```

---

### Case 1: Hevd og passivitet på friområde i reguleringsplan

- **Spørsmål**: «Hevd på en tomt som er regulert til friområde — hva sier plan- og bygningsloven?»
- **Klassifisert til**: PBL § 19-2, § 12-4, § 15-2, § 15-3
- **Kandidatpool**: ~152 docs (§ 19-2 alene)
- **Funnet i første søk**: 10-12 relevante dokumenter
- **Funnet ved manuell reformulering**: 3 ekstra genuint relevante

- **Bommede dokumenter**:

  | Dokument | Hvorfor bommet | Rotårsak(er) |
  |----------|---------------|--------------|
  | Somb-2021-1456 (fradeling i park/friareal) | Bruker «fradeling», «park», «vesentlighetsvilkåret» — ikke «hevd», «friområde» | R1, R3 |
  | Somb-2021-3135 (enebolig på lekeplass/fellesareal) | Bruker «fellesareal», «lekeplass», «arealformål» | R1, R3 |
  | Somb-2019-589 (systematisk undersøkelse, eldre planer) | Bruker «eldre reguleringsplaner», «uthuling», «dispensasjonspraksis» | R1, R3, R5 |

- **Reformuleringer som traff**:
  1. `"friområde dispensasjon reguleringsplan ikke gjennomført"` → Somb-2021-1456
  2. `"reguleringsplan alder bortfall gammel plan"` → Somb-2019-589
  3. `"innløsning friområde ekspropriasjon grunneier"` → diverse kontekst

---

### Case 3: Unntak fra søknadsplikt (SAK10 § 4-1) og forholdet til dispensasjon (PBL § 19-2)

- **Spørsmål**: «Hva er forskjellen på unntak fra søknadsplikt (SAK10 § 4-1) og dispensasjon (PBL kap. 19)? Kan man kombinere dem?»
- **Klassifisert til**: SAK10 § 4-1 (gen), PBL § 19-1, § 19-2, § 20-5, § 20-2
- **Temaer**: dispensasjon, unntak-soknadsplikt, soknadsplikt
- **Keywords**: dispensasjon, unntak søknadsplikt, planbestemmelse, søknad, SAK10 4-1, ansvarlig søker, tiltakshaver
- **Kandidatpool**: ~152 docs (§ 19-2) + ~15 docs (§ 4-1-gen) + ~20 docs (§ 20-5)
- **Funnet i første søk**: 18 resultater — hovedsakelig om søknadsplikt/unntak, men ingen om selve skjæringspunktet unntak+dispensasjon
- **Funnet ved manuell reformulering**: 2 ekstra genuint relevante (+ DiBK-veiledning via `read_section_texts`)

- **Bommede dokumenter**:

  | Dokument | Hvorfor bommet | Rotårsak(er) |
  |----------|---------------|--------------|
  | KDD 22/916-4 (isolert dispensasjonssøknad for unntatte tiltak) | Tagget med `pbl-29-4` og `pbl-19-2` i `law_sections`, men IKKE `sak10-4-1` — til tross for at dokumentet eksplisitt diskuterer forholdet mellom SAK10 § 4-1-unntak og dispensasjon. Graftraversering fra `lov:sak10§4-1-gen` finner den ikke. Fra `lov:pbl§19-2` konkurrerer den med ~152 andre docs og scorer under cutoff. | R7, R2 |
  | DiBK-veiledning SAK10 § 4-1 (innledning) | Ligger i `data/incoming/dibk-sak10/sak10-4-1.md` med `status: not_structured`. Ikke indeksert i hypergrafen. Inneholder det mest eksplisitte svaret: «Dersom dispensasjon innvilges vil det kunne utføres byggearbeid som er unntatt fra søknadsplikten». Funnet via `read_section_texts(include_guidance=True)` men ikke via `resolve_question_broad()`. | R8 |

- **Reformuleringer som traff**:
  1. `grep -rl "4-1.*dispensasjon"` i dokumentmappen → KDD 22/916-4 blant 35 treff
  2. `grep -rl "isolert.*dispensasjon"` → KDD 22/916-4 direkte
  3. `read_section_texts(["lov:sak10§4-1-gen"], include_guidance=True)` → DiBK-veiledning

- **Kryssfelt-mønster**:

  KDD 22/916-4 er et **kryssfelt-dokument** som behandler skjæringspunktet mellom to rettsinstitutt (unntak + dispensasjon). Slike dokumenter er de mest verdifulle for sammensatte spørsmål, men tagges med én primærkontekst (§ 29-4 avstand) og overser sekundærkonteksten (SAK10 § 4-1 unntak). `law_sections: [pbl-29-4, pbl-19-2]` mangler `sak10-4-1`. §-ref-parsing fra brødtekst (implementert for rettspraksis/forarbeider) ville fanget dette, men er ikke aktivert for KDD-docs.

---

### Case 4: Kommunalt pålegg om retting av planstridig tiltak

- **Spørsmål**: «Kan kommunen kreve retting av tiltak som var lovlig bygget men nå er i strid med ny reguleringsplan?»
- **Klassifisert til**: PBL § 32-10, § 32-3, § 31-3, § 12-4, § 11-6
- **Kandidatpool**: ~80 docs (sammensatt fra flere §§)
- **Funnet i første søk**: 4 genuint nyttige av 18 returnerte (22% presisjon)
- **Funnet ved manuell reformulering**: 0 ekstra (de 4 nyttige var tilstrekkelige)

- **Genuint nyttige dokumenter** (4):

  | Dokument | Hvorfor nyttig |
  |----------|---------------|
  | Ot.prp. nr. 32 (2007-2008) plandelen | «Eksisterende lovlig bruk kan fortsette» — kjerneargumentet |
  | KDD 17/1530-2 | «Bruken lovlig videreføres selv om den er i strid med plan» — direkte på punkt |
  | HR-2024-2211-A (Bryggesaken) | Ulovlighetsoppfølging forutsetter at tiltaket var ulovlig på oppføringstidspunktet |
  | Rt-2002-209 (Sæther-dommen) | Forholdsmessighetskravet som begrensning |

- **Fyllmasse / ikke nyttige dokumenter** (14):

  | Dokument | Hvorfor irrelevant | Rotårsak(er) |
  |----------|-------------------|--------------|
  | Somb-saker (Grimstad, Frøya, Asker, Frogn) | Handler om *saksbehandlingstid*, ikke planstrid/retting | R11 |
  | KDD 12/893-4 (Vågsøy) | Tilbakeføring av ulovlig bruksendring, ikke planstrid | R11 |
  | KDD 22/1943-2 | Bruksendring av eldre bygning, tangerer men treffer ikke | R1 |
  | HR-2022-234-A | Vei i LNF, generell forholdsmessighet | R2 |
  | DiBK-veiledning SAK10 § 16-1 | Overtredelsesgebyr-satser, helt irrelevant | R9 |
  | KDD 18/5344-13 | Veganlegg og § 31-3, perifert | R1 |
  | KDD 13/1048-2 | Rett adressat for pålegg, ikke relevant | R11 |
  | KDD 20/6894-2 | Eier vs. leietaker som adressat | R11 |

- **Rotårsaksanalyse**:
  1. **R9 — Feil §-klassifisering**: § 32-10 (samordning av sanksjoner) ble klassifisert, men spørsmålet handlet om § 32-3 (retting) og § 31-3 (planstrid). Hele søket gikk delvis mot feil kandidatpool.
  2. **R11 — For bred tema-tag**: Temaet `ulovlighetsoppfoelging` matcher alt fra tvangsmulkt-beregning til saksbehandlingsfrister. Fyllmassen (Sivilombudet-saker om tidsfrister) kom inn via dette temaet.
  3. **R10 — Kryssreferanse-gap**: Den viktigste kilden (KDD 17/1530-2) er tagget under `pbl-31-2`, ikke `pbl-31-3` eller `pbl-32-3`. Spørsmålet krysser §§ 31-2, 31-3, 12-4 og 11-6, men grafen mangler kanter for dette samspillet.
  4. **R2 — Bred § oversvømmer**: § 32-3 og § 31-3 har mange tilknyttede docs om ulike aspekter av ulovlighetsoppfølging, og de 4 relevante drukner.

- **Reformuleringer som traff**: Ikke testet systematisk — de 4 nyttige ble funnet i første og andre søkerunde.

- **Forbedringsforslag**:
  1. Granulære tema-tags under `ulovlighetsoppfoelging` (f.eks. `planstrid-eksisterende-bygg`, `rettingspaalegg`, `saksbehandlingstid-ulovlighet`)
  2. Kryssreferanse-kanter mellom §§ 31-2 ↔ 31-3 ↔ 32-3 ↔ 12-4
  3. Bedre klassifiserings-kontekst for § 32-3 vs § 32-10 (nøkkelord-disambiguering)

---

### Case 5: Rekkefølgekrav i reguleringsplan — grenser og gjennomføring

- **Spørsmål**: «Hva er rekkefølgekrav i reguleringsplan, og hvilke grenser gjelder for hva kommunen kan kreve?»
- **Klassifisert til**: PBL § 12-7, § 11-9, § 11-10, § 12-4, § 18-1
- **Temaer**: rekkefolgekrav, reguleringsplan
- **Keywords**: rekkefølgekrav, rekkefølgebestemmelse, infrastruktur, utbyggingsavtale, opparbeidelse
- **Kandidatpool**: Moderat (§ 12-7 er ikke blant de bredeste §§)
- **Funnet i første søk**: 18 resultater — HR-2021-953-A (Mortensrud), KDD 21/3943, forarbeider og rundskriv T-2/09. God treffsikkerhet for kjernekilder.
- **Funnet ved manuell reformulering**: 2 ekstra genuint relevante

- **Bommede dokumenter**:

  | Dokument | Hvorfor bommet | Rotårsak(er) |
  |----------|---------------|--------------|
  | Somb-2014-576 (Kommunedelplan Bø, anleggsbidrag som arealformålskriterium) | Tagget med `pbl-11-8` og `pbl-17-3`, men mangler `pbl-12-7` eller `pbl-11-9` i `law_sections`. Topics inkluderer `rekkefolgekrav`, men graftraversering fra § 12-7 finner den ikke. Dokumentet handler om grensene for å bruke privatrettslige avtaler som vilkår for arealformål — direkte relevant for rekkefølgekrav-problematikk. | R7 |
  | H-05/02 Utbyggingsavtaler (rundskriv om juridiske grenser for utbyggingsavtaler) | Tagget med `pbl-17-1` til `pbl-17-5`, topics `rekkefolgekrav`. Klassifiseringen inkluderte ikke kap. 17-§§ — rekkefølgekrav (§ 12-7 nr. 10) og utbyggingsavtaler (kap. 17) er juridisk tett koblet, men systemet ekspanderer ikke automatisk fra § 12-7 til relaterte gjennomføringsbestemmelser. | R7, R12 |
  | Somb-2011-1412 (tredjemanns rammetillatelse som avslagsgrunn) | Tagget med PBL 1985-§§ (`pbl-95`, `pbl-26`) uten mapping til PBL 2008. Topics inkluderer `rekkefolgekrav`. Relevant for rekkefølgekrav-håndhevelse via rammetillatelse-vilkår. | R7 |

- **Reformuleringer som traff**:
  1. `grep -rl "rekkefølgekrav|rekkefølgebestemmelse"` i tolkningsuttalelser → 17 filer, inkl. alle bommede
  2. `grep -rl "anleggsbidrag"` → Somb-2014-576 direkte
  3. `grep -rl "utbyggingsavtale.*rekkefølge"` → H-05/02

- **Mønster — manglende §-ekspansjon mellom rettsinstitutt (R12)**:

  Rekkefølgekrav (§ 12-7 nr. 10) og utbyggingsavtaler (kap. 17) er juridisk
  uatskillelige — Mortensrud-dommen (HR-2021-953-A) avgjorde at «adgangen til
  rekkefølgebestemmelser ses i sammenheng med reglene om utbyggingsavtaler».
  Men systemet behandler dem som separate §§ uten automatisk ekspansjon.
  H-05/02 er tagget med `pbl-17-*` og har topic `rekkefolgekrav`, men
  klassifiseringen inkluderer ikke kap. 17 med mindre brukeren eksplisitt
  nevner utbyggingsavtaler.

  **Sammenligning med Case 3 og Case 4:** Case 3 viste samme mønster —
  et rettsinstitutt (unntak § 4-1) koblet til et annet (dispensasjon § 19-2),
  men systemet søker dem separat. Case 4 identifiserte R10 (kryssreferanse-gap)
  mellom §§ 31-2, 31-3, 32-3 og 12-4. R10 og R12 er nært beslektet:
  begge handler om at paragrafer som juridisk samspiller ikke er koblet i
  grafen eller klassifiseringen. R10 gjelder *intra-lovs* kryssreferanser
  (§ 31-2 ↔ § 32-3), R12 gjelder *inter-institutt* ekspansjon
  (§ 12-7 → kap. 17). Løsningene overlapper: L10 (kryssreferanse-kanter)
  og L11 (rettsinstitutt-ekspansjon) kan implementeres med samme mekanisme.

---

### Case 6: Bruksendring næring→bolig i 1930-tallsbygg — TEK17-krav og §31-4-unntak

- **Spørsmål**: «Ved bruksendring fra næring til bolig i et bygg fra 1930-tallet, hvilke TEK17-krav utløses fullt ut, hvilke kan fravikes etter § 31-4, og hvem har bevisbyrden for at fravik er forsvarlig?»
- **Klassifisert til**: PBL § 31-2, § 31-4, TEK17 § 1-2, § 11-1, § 12-1, § 13-1, § 14-1
- **Temaer**: bruksendring, eksisterende-byggverk
- **Keywords**: bruksendring, næring til bolig, TEK17, eksisterende byggverk, 31-4, unntak, forsvarlig, 1930
- **Kandidatpool**: 7 input-seksjoner → **51 søkeseksjoner** etter ekspansjon
- **Funnet i første søk**: 18 resultater — dominert av støy (husvogner, knuseverk, lektere)
- **Funnet ved manuell reformulering**: 7 ekstra genuint relevante via `hq.search(section='31-2')`

- **Seksjonsekspansjon (kjerneproblem)**:

  | Ekspansjonstype | Antall | Eksempler |
  |-----------------|--------|-----------|
  | Input (klassifisert) | 7 | pbl§31-2, pbl§31-4, tek17§1-2, §11-1, §12-1, §13-1, §14-1 |
  | Hierarki-ekspansjon | 1 | sak10§19-3 |
  | Signal-words fra keywords | 6 | sak10§2-1, §2-2, §4-1, §4-2, §4-3, sak10§19-3-gen |
  | Sub-node-ekspansjon (tek17§1-2) | 37 | tek17§1-2-gen, -ledd1 ... -ledd9, etc. |

- **Bommede dokumenter**:

  | Dokument | Hvorfor bommet | Rotårsak(er) |
  |----------|---------------|--------------|
  | KDD 23/2527 (slokkeanlegg ved boenheter på loft) | Treffer 6 kjerneseksjoner (§31-2, §31-4, tek17§1-2, §11-1, §13-1, §14-1) men graph_score=67. Taper mot husvogn (score=90) som treffer 5 signal-word-seksjoner + 2 kjerneseksjoner. | R13, R14 |
  | KDD 23/4274-3 (underbygging, TEK17 §1-2(8)) | Svært relevant — TEK17 §1-2(8) gjelder IKKE næring→bolig. Drukner i 51-seksjons-poolen. | R13, R2 |
  | KDD 22/1943-2 (bruksendring eldre bygning) | Eksakt scenario. Graph_score=78 men utilstrekkelig mot signal-word-inflerte docs. | R13, R14 |
  | KDD 14/6652-2 (uforholdsmessige kostnader §31-2(4)) | Detaljert om forsvarlighetsvurdering og bevisbyrde. Score=60, langt under cutoff. | R13, R2 |
  | KDD 23/4597-2 (nye dispensasjoner ved bruksendring) | Bruksendring hele bygget → alle krav gjelder. Score=33. | R2 |

- **Støydokumenter i topp (feilrangerte)**:

  | Dokument | Hvorfor irrelevant | Graph score | RRF-rang |
  |----------|--------------------|-------------|----------|
  | KDD 17/5351-2 (husvogn på tomt) | Midlertidige tiltak, ikke bruksendring | 90 | **#1** |
  | KDD 18/1556-2 (knuseverk) | Midlertidige anlegg | 90 | **#2** |
  | KDD 22/5620-3 (avvikling av heis) | Tilgjengelighet, ikke konvertering | 50 | **#3** |
  | KDD 14/1269-3 (midlertidig bygning) | Generelt om midlertidighet | 90 | **#4** |

- **Rotårsaksanalyse**:

  **Nytt mønster — algoritmisk dilution (R13+R14+R15):**

  De 5 bommede casene (1-5) hadde alle **data-problemer** (feil tagging, manglende
  kanter, vokabularmismatch). Case 6 avdekker et **algoritmisk problem**: dokumentene
  ER korrekt tagget i hypergrafen, men `resolve_question_ranked()` rangerer dem feil
  fordi:

  1. **R13:** Signal-words fra keywords («bruksendring» → sak10§2-1/§2-2/§4-1/§4-2)
     legger til 6 generiske SAK10-§§ i søkesettet. Disse §§ har hundrevis av
     tilknyttede dokumenter. Husvogn-dokumentet treffer 5 av disse signal-word-
     seksjonene (det nevner §2-1, §4-1, §4-2 i generelle søknadsplikt-diskusjoner)
     og får overlap=10, mens slokkeanlegg-dokumentet treffer 6 *kjerneseksjoner*
     men bare overlap=7 fordi det ikke nevner SAK10-§§.

  2. **R14:** Overlap-formelen `overlap * 3 + relation * 2 + theme * 5` gir like
     mye for et treff på sak10§4-2 (anleggsbrakker) som for pbl§31-4 (kjernen i
     brukerens spørsmål). Resultat: graph_score 90 (husvogn) vs 67 (slokkeanlegg).

  3. **R15:** TEK17 §1-2 ekspanderes til 37 sub-noder. Midlertidig-dokumentet treffer
     tek17§1-2-ledd5 (midlertidige bygninger) — irrelevant for næring→bolig.

  **Sammenheng med R2 (brede §§):** R13 *forsterker* R2. Uten signal-word-ekspansjon
  ville kandidatpoolen vært ~7 §§ med kanskje 50-80 docs. Med signal-word-ekspansjon
  blir den 51 §§ med 200+ docs. R2 alene er et dataproblem (for mange docs per §).
  R13+R14 er et algoritmeproblem (feil vekting av ekspanderte vs. klassifiserte §§).

- **Reformuleringer som traff**:
  1. `hq.search(section='31-2', text='bruksendring')` → KDD 22/1943-2, 23/2527, 14/6652-2
  2. `hq.search(section='31-4')` → KDD 23/2680-2, 23/4274-3
  3. `hq.search(text='uforholdsmessige kostnader')` → KDD 14/6652-2 direkte

- **Se**: `research/08_signal-word-dilution.md` for detaljert scorer-analyse.

---

*Legg til nye cases under her etter hvert eksperiment.*

## Mulige løsninger (hypoteser å teste)

| # | Løsning | Rotårsak(er) | Kostnad | Forventet effekt |
|---|---------|--------------|---------|------------------|
| L1 | **Multi-query i klassifisering** — generer 3-5 reformulerte søkestrenger | R1, R3 | Lav (~500 tokens ekstra) | Høy |
| L2 | **Juridisk synonymtabell** — 50-100 begrepsfamilier | R1, R4 | Middels (vedlikehold) | Middels-høy |
| L3 | **Rikere concept-tagging** — re-tagg 627+ docs | R5 | Høy (engangsjobb) | Middels |
| L4 | **Sub-tematisering av § 19-2, § 20-1** | R2, R6 | Middels | Middels |
| L5 | **Embedding-søk som 4. kanal** | R1, R4 | Høy (infra) | Høy |
| L6 | **§-ref-parsing for KDD-docs** — parse sak10/tek17-refs fra brødtekst → nye `law_sections` | R7 | Lav (allerede implementert for rettspraksis) | Høy |
| L7 | **Manuell tagging-fiks** — legg til `sak10-4-1` i KDD 22/916-4 `law_sections` | R7 | Trivielt | Umiddelbar (dette caset) |
| L8 | **Kryssfelt-boost** — docs som matcher ≥2 av query-§§ i tekst får ekstra score | R2, R7 | Lav | Middels |
| L9 | **Granulære tema-tags for ulovlighetsoppfølging** — splitt `ulovlighetsoppfoelging` i sub-temaer | R11 | Middels | Middels |
| L10 | **Kryssreferanse-kanter §31-2 ↔ §31-3 ↔ §32-3** — eksplisitte kanter mellom samspillende §§ | R10 | Lav | Middels |
| L11 | **Rettsinstitutt-ekspansjon** — bruk kryssreferanser i lovtekst (§ 12-7 → kap. 17) til automatisk §-ekspansjon i klassifiseringen | R12 | Middels | Høy |
| L12 | **Seksjonstiering i overlap-scoring** — vekt input-§§ 3×, hierarki 2×, signal-words 1×, sub-nodes 1.5× | R13, R14 | Lav | Høy |
| L13 | **Signal-words som egen RRF-kanal** — flytt signal-word-seksjoner ut av grafkanalen og inn i en separat RRF-kanal med lavere vekt | R13, R14 | Lav | Høy |
| L14 | **Begrenset sub-node-ekspansjon** — ekspander sub-noder kun for seksjoner brukeren eksplisitt har valgt (f.eks. tek17§1-2-ledd8), ikke for alle input-seksjoner | R15 | Lav | Middels |

## Konsolidering (5 cases, sesjon 31)

**Hyppigste rotårsaker etter 5 cases:**

| Rotårsak | Forekomst | Cases |
|----------|-----------|-------|
| R7 (Undertaging av law_sections) | 3/5 | Case 1, 3, 5 |
| R2 (Brede §§ oversvømmer) | 3/5 | Case 3, 4, 6 |
| R13+R14 (Signal-word-dilution + flat vekting) | 1/5 | Case 6 |
| R1 (Vokabularmismatch) | 2/5 | Case 1, 3 |
| R3 (Ingen multi-query) | 2/5 | Case 1, 3 |
| R10+R12 (Kryssreferanse/rettsinstitutt-gap) | 2/5 | Case 4, 5 |
| R15 (Aggressiv sub-node-ekspansjon) | 1/5 | Case 6 |
| R11 (For bred tema-tag) | 1/5 | Case 4 |
| R9 (Feil §-klassifisering) | 1/5 | Case 4 |

### Tre problemklasser

| Kategori | Rotårsaker | Løsninger | Cases | Tradeoff-risiko |
|----------|------------|-----------|-------|-----------------|
| **Dataproblemer** (manglende kanter/tags) | R7, R10, R12 | L6 (LLM-berikelse), L10+L11 | 1, 3, 4, 5 | Lav — ren forbedring |
| **Algoritmeproblemer** (feil scoring/ekspansjon) | R2, R13, R14, R15 | L12 (seksjonstiering) | 3, 4, 6 | Lav-middels — krever benchmark |
| **Vokabularproblemer** (BM25-begrensning) | R1, R3, R4 | L5 (embedding-eval), evt. L1 | 1, 3 | Middels — multi-query kan gi støy |

### Analyse av hvert tiltak

**1. L12 (Seksjonstiering) — ANBEFALT SOM FØRSTE TILTAK**

Vekt brukerens input-§§ 3×, hierarki 2×, signal-words 1×, sub-nodes 1.5×.
Bevarer recall (ingen docs fjernes fra pool), bare re-vekter scoring.
Case 6: husvogn (5 signal-word-treff × 1 = 5) vs slokkeanlegg
(6 kjernetreff × 3 = 18). Riktig dokument vinner. Nesten ingen
tradeoff-risiko, men MÅ benchmarkes mot 20 testcases.

**2. LLM-berikelse av KDD-docs — SLÅTT SAMMEN MED FULL GJENNOMGANG**

LLM (ikke regex) over 627 KDD-docs. Identifiserer substansielle
§-referanser, konsepter, kryssfelt. Kan kombineres med annen
kvalitetskontroll i samme pass. Estimert kostnad ~2-3M tokens Haiku.
Ren forbedring — bedre tagging gir bedre graftraversering uten
å introdusere støy (LLM skiller substansiell diskusjon fra tilfeldig omtale).

**3. L10+L11 (Kryssreferanser + rettsinstitutt) — ETTER L12 OG L6**

Delvis implementert (2H: 146 law_cross_reference-kanter). Gjenstår:
rettsinstitutt-par-tabell (§12-7↔kap.17, §31-2↔§31-3↔§32-3).
Lav risiko — koblingene eksisterer i lovteksten.

**4. Embedding-evaluering — KVALITETSSJEKK FØR MULTI-QUERY**

Verifiser Channel 5 kvalitet: 50-100 norsk-juridiske synonym-par,
mål cosine-similarity. Hvis >0.7: embedding-søk løser R1 uten
multi-query (L1). Hvis <0.4: vurder modellbytte. Avgjør om L1
(multi-query) trengs eller om embeddings allerede dekker behovet.
Unngår risikoen for at multi-query gir ekstra støy.

### Fellesmønster: Sammensatte spørsmål krysser perspektiver

Det dypeste mønsteret i alle 5 cases: **systemet gjør ett søk med
ett perspektiv, mens juridiske spørsmål krysser flere rettsinstitutt.**
De mest verdifulle dokumentene er *kryssfelt-dokumenter* som behandler
skjæringspunktet (unntak+dispensasjon, rekkefølgekrav+utbyggingsavtale).
Disse er sjeldne, vanskelige å tagge, og drukner i brede §§-pools.

L12 + LLM-berikelse adresserer dette fra to sider: L12 sørger for at
dokumenter som treffer *flere* av brukerens kjerneseksjoner rangeres
høyere (via multi-section overlap bonus). LLM-berikelse sørger for at
kryssfelt-dokumenter faktisk er tagget med alle relevante §§.

### Prioritert handlingsplan

1. **L12** — Seksjonstiering (lav risiko, høy impact, ~20 linjer kode)
2. **LLM-berikelse** — Full KDD-gjennomgang med LLM (~$2-3, høy impact)
3. **L10+L11** — Kryssreferanse-kanter (middels effort)
4. **Embedding-evaluering** — Kvalitetssjekk (avgjør behov for L1)

### Case 8: Rammesøknad sammen med reguleringsplan
- **Spørsmål**: Kan rammesøknad sendes inn sammen med reguleringsplan?
- **Klassifisert til**: §1-7, §12-15, §21-4, §12-3
- **Kandidatpool**: Moderat (§1-7 og §12-15 har få docs)
- **Topp-3 fra resolve_question_broad()**:
  1. Ot.prp. nr. 32 (2007-2008) plandelen [score=68] ✅ Svært relevant
  2. HR-2015-1092-A [score=43] ✅ Relevant (plankrav)
  3. KDD 14/1967 gesimshøyde [score=28] ❌ Ikke relevant
- **Manglende dokumenter**: Ingen KDD-uttalelser funnet om felles behandling §1-7/§12-15
- **Reformulering**:
  - «felles behandling plan byggesak» → Ot.prp. treff (allerede funnet)
  - «parallell behandling reguleringsplan rammesøknad» → ingen nye treff
  - «§12-15 byggetillatelse reguleringsplan» → ingen nye treff
- **Rotårsak**: Ikke egentlig et retrieval-gap — det finnes trolig ingen
  KDD-uttalelser spesifikt om §1-7/§12-15. Forarbeidene og lovteksten
  er de primære kildene her. Relevante doc 3+ (gesimshøyde, gebyr,
  eiendomsskatt) er irrelevante — dette skyldes at §21-4 er en bred §
  som trekker inn mange urelaterte dokumenter (R2).
- **Tiltak**: Ingen — lovtekst + forarbeider dekker spørsmålet godt.
  Støy fra §21-4-pool er et kjent R2-problem.
- **Oppfølging (grundigere søk)**: Manuelt grep fant KDD lovkommentarer
  til §§ 1-7 og 12-15 (`data/lovkommentar/`) med vesentlige prosess-
  presiseringer (samtykke, rekkefølge, 6-ukers frist). Disse ble IKKE
  funnet av `resolve_question_broad()` fordi lovkommentarene ikke er
  indeksert i hypergrafen (R8). Også KDD 2024-24-1648 (plankrav
  landbruksvei) og KDD 2025-25-920-2 (plangrunnlag endringssøknad)
  er tangensielt relevante men ble ikke rangert i topp.
  **Rotårsak**: R8 (incoming/lovkommentar-data ikke indeksert i graf).
  Lovkommentarene er den viktigste kilden for prosessspørsmål som dette.

### Eksperiment: Section-balanced injection (P11, 2026-03-27)

- **Hypotese**: Section-balanced injection (`_MIN_PER_SECTION = 3`) kan
  kaste ut høyt-scorende docs for å gjøre plass til lavt-scorende fra
  underrepresenterte §§. Eckhoff-diversitetsinjeksjonen håndterer allerede
  bredde på kildetypenivå. Mulig redundans.
- **Metode**: Parameter sweep med `_MIN_PER_SECTION = 0, 1, 2, 3` over
  alle 103 benchmark-cases. Script: `scripts/experiment_section_balanced.py`.
- **Resultater**:

  | `_MIN_PER_SECTION` | Recall | P@5 | Avg Rank |
  |-------------------:|-------:|----:|---------:|
  | 0 (av) | 87.2% | 63.9% | 1.5 |
  | 1 | 87.2% | 63.9% | 1.5 |
  | 2 | 87.3% | 63.9% | 1.5 |
  | 3 (nåværende) | 87.5% | 63.9% | 1.5 |

- **Per-case diff (min=0 vs min=3)**: 99 uendret, 3 degradert, 1 forbedret.
  - Degradert: Case 6 (§31-2+§31-4, 100%→83%), Case 8 (§28-4+§29-4, 86%→71%),
    Case 38 (§23-1+§23-3+§23-8, 89%→78%)
  - Forbedret: Case 71 (§21-2+§21-4, 67%→83%)
- **Konklusjon**: Marginal netto nytte (+0.3pp recall). Mekanismen hjelper
  3 multi-section cases der én bred § dominerer, men skader 1 case der den
  fortrenger en relevant forarbeid. Effekten er for liten til å rettferdiggjøre
  endring — **beholdes som den er** (min=3).
- **Rotårsak for liten effekt**: Eckhoff-diversitetsinjeksjonen og RRF-fusjon
  med overlap-bonus sikrer allerede god bredde. Section-balanced injection er
  i praksis et sikkerhetsnett som sjelden aktiveres.

---

### Case 9: Ansvarsrett for branntekniske produkter — røykvarsler, slokkeutstyr og ledesystem

- **Spørsmål**: «Hvorfor er det ikke krav til PRO-ansvarsrett for røykvarsling
  og manuelt slokkeutstyr? Hvor går grensesnittet for ansvarsrett på ledesystem
  — gjelder det bare komplett system, eller også markeringsskilt og nødlys?»
- **Klassifisert til**: TEK17 § 11-12 ledd2-a, ledd2-b, ledd3, ledd4; SAK10 § 9-3,
  § 9-4, § 12-3, § 12-4
- **Temaer**: ansvarsrett, tiltaksklasse
- **Keywords**: brannalarm, røykvarsler, ledesystem, ansvarsrett, tiltaksklasse,
  slokkeutstyr, prosjektering brann, branntekniske installasjoner
- **Kandidatpool**: ~40 docs på §§ rundt ansvarsrett + tiltaksklasse
- **Funnet i første søk**: 23 resultater. Dekket Eckhoff-hierarkiet godt (Bori I/II/IV,
  Ot.prp. nr. 45, Prop. 122 L, KDD 17/5742-2, KDD 18/2402-2), men **ingen av
  toppresultatene adresserte direkte inndelingen av fagområder i SAK10 § 13-5** —
  som er selve svaret på spørsmålet.
- **Funnet ved manuell reformulering**: 4 sentrale dokumenter via `Grep` direkte
  mot veiledningsfiler som IKKE dukket opp i `resolve_question_broad()`.

- **Bommede dokumenter**:

  | Dokument | Hvorfor bommet | Rotårsak(er) |
  |----------|---------------|--------------|
  | `data/veiledning/SAK10/sak10-13-5/q.md` (Brannalarmanlegg som eget fagområde) | Guidance-node eksisterer i grafen, men scoret lavt. Spørsmålet klassifiserer ikke til `lov:sak10§13-5-q` fordi brukeren ikke kjenner kategoriene i § 13-5. Klassifikatoren mangler bro fra «brannalarm/røykvarsler» → § 13-5 bokstav q. | R4, R5 |
  | `data/veiledning/SAK10/sak10-13-5/r.md` (Ledesystem som eget fagområde, definerer komponenter) | Samme som q.md — guidance-node eksisterer men kobles ikke fra brannkrav-spørsmål | R4 |
  | `data/veiledning/SAK10/sak10-13-5/m.md` (Installasjon av brannalarmanlegg UTF) | Samme mønster | R4 |
  | `data/veiledning/SAK10/sak10-13-5/n.md` (Installasjon av ledesystem UTF) | Samme mønster | R4 |
  | `data/veiledning/Tek-17/tek17-11-12/ledd5.md` (merking av branntekniske installasjoner, håndslokker) | Fanget via `read_section_texts` med `include_guidance=True`, men ikke dukket opp i `resolve_question_broad()`-resultatlisten | R8 |

- **Reformuleringer som traff**:
  1. `Grep "røykvarsler|brannalarmanlegg|ledesystem|markeringsskilt"` i `data/` →
     direkte til `sak10-13-5/q.md`, `r.md`, `m.md`, `n.md` (sentrale svarfragmenter)
  2. `Grep "§ 11-16|manuelt slokkeutstyr|håndslokk"` → § 11-16 forskriftstekst
     (hjemmel for håndslokker-kravet i forebyggendeforskrift/brannvern)
  3. Klassifisering til bokstavnoder `lov:tek17§11-12-ledd2-a/b/3/4` ga
     god lovtekst-kontekst via `read_section_texts`

- **Rotårsaksanalyse**:

  Hovedproblemet her er *ikke* R1 (vokabularmismatch) eller R2 (brede §§). Keyword-søket
  etter «brannalarmanlegg» etc. returnerte 0 treff i `hg.search(text=...)` —
  indikerer at guidance-nodene for SAK10 § 13-5 bokstavene ikke er fulltekst-indeksert
  i grafens keyword-tekstsøk, eller at label-feltet er for kort til å matche.

  Verifisert: `grep 'brannalarm|ledesystem|røykvarsler' hypergraph.json` gir 0 treff
  i node-labels. Innholdet må da ligge i node-body/content-feltet — men dette
  søker `hg.search()` ikke i.

  Den dypere rotårsaken er **R16 (Ny): Manglende kobling fra TEK17-krav til SAK10 § 13-5-fagområder**.
  Et spørsmål om «ansvarsrett for brannalarmanlegg» burde automatisk dra inn
  `lov:sak10§13-5-q` som relevant, men grafen har ingen kant av typen
  «ansvarsrett-for» mellom `lov:tek17§11-12-ledd2-a` og `lov:sak10§13-5-q`.

  Samme mønster gjelder:
  - § 11-12 (3) ledesystem ↔ § 13-5 r (PRO) og n (UTF)
  - § 15-* VVS-installasjoner ↔ § 13-5 l
  - Konstruksjonssikkerhet § 10-* ↔ § 13-5 a-c
  - Universell utforming / tilgjengelighet ↔ § 13-5 diverse

- **Forbedringsforslag**:
  1. **Auto-berik kanter fra TEK17 til SAK10 § 13-5** basert på fagområde-matching.
     Mange av veiledningsfilene i `sak10-13-5/*.md` refererer eksplisitt til
     TEK17-paragrafer («For oppfyllelse av krav om brannalarmanlegg må veiledning
     til byggteknisk forskrift § 11-12 legges til grunn»). Dette er strukturert
     informasjon som kan parses og omformes til grafkanter.
  2. **Indekser body-tekst fra guidance-noder i BM25**. Per nå ser det ut som
     `hg.search(text=...)` ikke finner dokumentinnhold med ordene «brannalarmanlegg»,
     «ledesystem» eller «røykvarsler» — selv om guidance-filene er fulle av dem.
     Verifisere at full `content`-felt inngår i BM25-indeksen, ikke bare labels.
  3. **Klassifiseringshint for SAK10 § 13-5**: Når klassifikatoren identifiserer
     at spørsmålet handler om ansvarsrett OG et spesifikt teknisk fagområde,
     bør den auto-legge til relevant bokstav-node fra § 13-5. Eksempel:
     `section_ids=['lov:tek17§11-12-ledd2-a', 'lov:ansvarsrett']` →
     klassifikator foreslår også `lov:sak10§13-5-q`.

  **Ny rotårsak (kandidat)**:

  | Kode | Årsak | Beskrivelse | Prioritet |
  |------|-------|-------------|-----------|
  | R16 | **Manglende kobling TEK17-krav → SAK10 § 13-5-fagområde** | Spørsmål om ansvarsrett for en teknisk installasjon finner ikke fagområde-definisjonen i SAK10 § 13-5. Grafkant mangler. | Høy |
