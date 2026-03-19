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
| R9 | **Manglende rettsinstitutt-ekspansjon** | Juridisk koblede rettsinstitutt (rekkefølgekrav↔utbyggingsavtale, unntak↔dispensasjon) ekspanderes ikke automatisk i klassifiseringen. Kryssreferanser i lovtekst fanges ikke. | Høy |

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
  | H-05/02 Utbyggingsavtaler (rundskriv om juridiske grenser for utbyggingsavtaler) | Tagget med `pbl-17-1` til `pbl-17-5`, topics `rekkefolgekrav`. Klassifiseringen inkluderte ikke kap. 17-§§ — rekkefølgekrav (§ 12-7 nr. 10) og utbyggingsavtaler (kap. 17) er juridisk tett koblet, men systemet ekspanderer ikke automatisk fra § 12-7 til relaterte gjennomføringsbestemmelser. | R7, R9 |
  | Somb-2011-1412 (tredjemanns rammetillatelse som avslagsgrunn) | Tagget med PBL 1985-§§ (`pbl-95`, `pbl-26`) uten mapping til PBL 2008. Topics inkluderer `rekkefolgekrav`. Relevant for rekkefølgekrav-håndhevelse via rammetillatelse-vilkår. | R7 |

- **Reformuleringer som traff**:
  1. `grep -rl "rekkefølgekrav|rekkefølgebestemmelse"` i tolkningsuttalelser → 17 filer, inkl. alle bommede
  2. `grep -rl "anleggsbidrag"` → Somb-2014-576 direkte
  3. `grep -rl "utbyggingsavtale.*rekkefølge"` → H-05/02

- **Mønster — manglende §-ekspansjon mellom rettsinstitutt**:

  Rekkefølgekrav (§ 12-7 nr. 10) og utbyggingsavtaler (kap. 17) er juridisk
  uatskillelige — Mortensrud-dommen (HR-2021-953-A) avgjorde at «adgangen til
  rekkefølgebestemmelser ses i sammenheng med reglene om utbyggingsavtaler».
  Men systemet behandler dem som separate §§ uten automatisk ekspansjon.
  H-05/02 er tagget med `pbl-17-*` og har topic `rekkefolgekrav`, men
  klassifiseringen inkluderer ikke kap. 17 med mindre brukeren eksplisitt
  nevner utbyggingsavtaler.

  **Ny rotårsak identifisert (R9):** Rettsinstitutt som er juridisk koblet
  (rekkefølgekrav ↔ utbyggingsavtale, søknadsplikt ↔ unntak, dispensasjon ↔
  planbestemmelse) ekspanderes ikke automatisk i klassifiseringen. Kryssreferanser
  i lovteksten (§ 12-7 nr. 10 → kap. 17) fanges ikke opp.

  **Sammenligning med Case 3:** Samme mønster — et rettsinstitutt (unntak § 4-1)
  er koblet til et annet (dispensasjon § 19-2), men systemet søker dem separat.
  R7 og R9 er gjennomgående.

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
| L9 | **Rettsinstitutt-ekspansjon** — bruk kryssreferanser i lovtekst (§ 12-7 → kap. 17) til automatisk §-ekspansjon i klassifiseringen | R9 | Middels | Høy |

## Konsolidering (foreløpig — 3 cases)

**Hyppigste rotårsaker etter 3 cases:**

| Rotårsak | Forekomst | Cases |
|----------|-----------|-------|
| R7 (Undertaging av law_sections) | 3/3 | Case 1, 3, 5 |
| R1 (Vokabularmismatch) | 2/3 | Case 1, 3 |
| R3 (Ingen multi-query) | 2/3 | Case 1, 3 |
| R9 (Manglende rettsinstitutt-ekspansjon) | 2/3 | Case 3, 5 |
| R2 (Brede §§ oversvømmer) | 1/3 | Case 3 |

**Fremvoksende mønster:** R7 og R9 er koblet — dokumenter er tagget med
primærkonteksten (den § de «handler om») men mangler sekundærkonteksten
(relaterte § de diskuterer). R9 forsterker dette ved at klassifiseringen
heller ikke ekspanderer til juridisk koblede §§. Resultatet er at
kryssfelt-dokumenter (Case 3: unntak+dispensasjon, Case 5:
rekkefølgekrav+utbyggingsavtale) systematisk bommer.

**Prioriterte løsninger:**
1. **L6 + L9** (§-ref-parsing + rettsinstitutt-ekspansjon) — adresserer R7+R9, de to hyppigste
2. **L1** (Multi-query) — adresserer R1+R3, billig å implementere
