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

### Case 2: Fordeling av utnyttingsgrad mellom arealformål i kombinerte reguleringsplaner

- **Spørsmål**: «Hvordan fordeles utnyttingsgrad (BRA) mellom ulike arealformål i kombinerte reguleringsplaner? Kan kommunen kreve at utnyttelsen fordeles mellom formålene?»
- **Klassifisert til**: TEK17 § 5-1, § 5-4, § 5-5, PBL § 12-5, § 12-7, § 11-7, § 11-10
- **Kandidatpool**: ~45 docs (§ 12-7), ~22 docs (§ 12-5)
- **Funnet i første søk**: 8 relevante dokumenter (score 45-60)
- **Funnet ved manuell reformulering**: 3 ekstra genuint relevante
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
  | HR-2022-718-A (BYA-beregning og plantolkning) | Graf-rang #44/238, score=23. §12-7 har 45 docs — dommen drukner. BM25/keyword finner den ikke fordi node-metadata mangler søkbare termer som «utnyttelsesgrad», «BYA», «eierrådighet». | R2, R1 |
  | KDD 22/5204-4 (aksessoriske tiltak i kombinerte formål) | Graf-rang #92/238, score=17. Primært tagget under fradeling (§26-1) med 13 §-koblinger — relevant passasje om «selvstendige vs. aksessoriske tiltak» er en bi-observasjon. 13 §§ fortynner graf-scoren. | R2, R5 |
  | Prop. 115 L (2024-2025) (sentrumsformål, kombinerte formål) | Ikke i hypergrafen. Kun i `data/incoming/`. Proposisjonen dekker 48 PBL-§§ inkl. nye regler om sentrumsformål og formålsfordeling. | Mangler i graf |

- **Reformuleringer som traff**:
  1. Direkte grep i `data/rettspraksis/` etter «utnyttelsesgrad» → HR-2022-718-A
  2. Direkte grep etter «aksessorisk» → KDD 22/5204-4
  3. Grep i `data/incoming/` etter «sentrumsformål» → Prop. 115 L

- **Analyse**:
  - **§12-7 er en strukturell bottleneck** — 45 docs under én paragraf uten undernoder. §12-7 har 14 nummererte punkter (nr. 1 om utnyttingsgrad, nr. 2 om vilkår, osv.) som naturlig kan bli sub-noder, tilsvarende §20-1-oppdelingen. Pool 45→~8 per undernummer.
  - **Court_ruling-noder har tynn metadata** — HR-2022-718-A matcher verken BM25 eller keyword fordi noden mangler `concepts`/`keywords` som «BYA», «utnyttelsesgrad», «eierrådighet», «legalitetsprinsipp».
  - **Bi-observasjoner i bredere dokumenter** er et generelt problem — KDD 22/5204-4 handler primært om fradeling, men har det mest presise avsnittet om aksessoriske tiltak. Systemet har ingen mekanisme for å surface slike tematiske bi-funn.
  | KDD 22/916-4 (isolert dispensasjonssøknad for unntatte tiltak) | Tagget med `pbl-29-4` og `pbl-19-2` i `law_sections`, men IKKE `sak10-4-1` — til tross for at dokumentet eksplisitt diskuterer forholdet mellom SAK10 § 4-1-unntak og dispensasjon. Graftraversering fra `lov:sak10§4-1-gen` finner den ikke. Fra `lov:pbl§19-2` konkurrerer den med ~152 andre docs og scorer under cutoff. | R7, R2 |
  | DiBK-veiledning SAK10 § 4-1 (innledning) | Ligger i `data/incoming/dibk-sak10/sak10-4-1.md` med `status: not_structured`. Ikke indeksert i hypergrafen. Inneholder det mest eksplisitte svaret: «Dersom dispensasjon innvilges vil det kunne utføres byggearbeid som er unntatt fra søknadsplikten». Funnet via `read_section_texts(include_guidance=True)` men ikke via `resolve_question_broad()`. | R8 |

- **Reformuleringer som traff**:
  1. `grep -rl "4-1.*dispensasjon"` i dokumentmappen → KDD 22/916-4 blant 35 treff
  2. `grep -rl "isolert.*dispensasjon"` → KDD 22/916-4 direkte
  3. `read_section_texts(["lov:sak10§4-1-gen"], include_guidance=True)` → DiBK-veiledning

- **Kryssfelt-mønster**:

  KDD 22/916-4 er et **kryssfelt-dokument** som behandler skjæringspunktet mellom to rettsinstitutt (unntak + dispensasjon). Slike dokumenter er de mest verdifulle for sammensatte spørsmål, men tagges med én primærkontekst (§ 29-4 avstand) og overser sekundærkonteksten (SAK10 § 4-1 unntak). `law_sections: [pbl-29-4, pbl-19-2]` mangler `sak10-4-1`. §-ref-parsing fra brødtekst (implementert for rettspraksis/forarbeider) ville fanget dette, men er ikke aktivert for KDD-docs.

---

*Legg til nye cases under her etter hvert eksperiment.*

## Mulige løsninger (hypoteser å teste)

| # | Løsning | Rotårsak(er) | Kostnad | Forventet effekt | Cases |
|---|---------|--------------|---------|------------------|-------|
| L1 | **Multi-query i klassifisering** — generer 3-5 reformulerte søkestrenger | R1, R3 | Lav (~500 tokens ekstra) | Høy | 1 |
| L2 | **Juridisk synonymtabell** — 50-100 begrepsfamilier | R1, R4 | Middels (vedlikehold) | Middels-høy | 1 |
| L3 | **Rikere concept-tagging** — re-tagg 627+ docs med konsepter | R5 | Høy (engangsjobb) | Middels | 1, 2 |
| L4 | **Sub-tematisering av brede §§** (§19-2, §20-1, §12-7) | R2, R6 | Middels | Middels-høy | 1, 2 |
| L5 | **Embedding-søk som kanal** (allerede implementert, men bare for document-type) | R1, R4 | Middels | Høy | 1, 2 |
| L6 | **Berike court_ruling-noder med søkbare keywords/concepts** | R1, R2 | Lav-middels (54 dommer) | Middels | 2 |
| L7 | **Indeksere Prop. 115 L (2024-2025)** i grafen | Mangler | Middels | Høy for nye §§ | 2 |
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

## Konsolidering

> Fylles ut etter 5-10 eksperimenter. Identifiser de 2-3 vanligste rotårsakene
> og prioriter løsninger som adresserer flest cases.
