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
| R7 | **Feil §-klassifisering** | Bruker nevner feil § eller systemet klassifiserer til feil §. Hele søket går mot feil kandidatpool. | Høy |
| R8 | **Kryssreferanse-gap** | Spørsmål krysser paragrafgrenser (§31-2/§31-3/§32-3/§12-4), men grafen mangler kanter mellom samspillende §§ | Middels |
| R9 | **For bred tema-tag** | Temaer som «ulovlighetsoppfoelging» fanger alt fra tvangsmulkt til saksbehandlingsfrister — ingen granularitet | Middels |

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

### Case 2: Kommunalt pålegg om retting av planstridig tiltak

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
  | Somb-saker (Grimstad, Frøya, Asker, Frogn) | Handler om *saksbehandlingstid*, ikke planstrid/retting | R9 |
  | KDD 12/893-4 (Vågsøy) | Tilbakeføring av ulovlig bruksendring, ikke planstrid | R9 |
  | KDD 22/1943-2 | Bruksendring av eldre bygning, tangerer men treffer ikke | R1 |
  | HR-2022-234-A | Vei i LNF, generell forholdsmessighet | R2 |
  | DiBK-veiledning SAK10 § 16-1 | Overtredelsesgebyr-satser, helt irrelevant | R7 |
  | KDD 18/5344-13 | Veganlegg og § 31-3, perifert | R1 |
  | KDD 13/1048-2 | Rett adressat for pålegg, ikke relevant | R9 |
  | KDD 20/6894-2 | Eier vs. leietaker som adressat | R9 |

- **Rotårsaksanalyse**:
  1. **R7 — Feil §-klassifisering**: § 32-10 (samordning av sanksjoner) ble klassifisert, men spørsmålet handlet om § 32-3 (retting) og § 31-3 (planstrid). Hele søket gikk delvis mot feil kandidatpool.
  2. **R9 — For bred tema-tag**: Temaet `ulovlighetsoppfoelging` matcher alt fra tvangsmulkt-beregning til saksbehandlingsfrister. Fyllmassen (Sivilombudet-saker om tidsfrister) kom inn via dette temaet.
  3. **R8 — Kryssreferanse-gap**: Den viktigste kilden (KDD 17/1530-2) er tagget under `pbl-31-2`, ikke `pbl-31-3` eller `pbl-32-3`. Spørsmålet krysser §§ 31-2, 31-3, 12-4 og 11-6, men grafen mangler kanter for dette samspillet.
  4. **R2 — Bred § oversvømmer**: § 32-3 og § 31-3 har mange tilknyttede docs om ulike aspekter av ulovlighetsoppfølging, og de 4 relevante drukner.

- **Reformuleringer som traff**: Ikke testet systematisk — de 4 nyttige ble funnet i første og andre søkerunde.

- **Forbedringsforslag**:
  1. Granulære tema-tags under `ulovlighetsoppfoelging` (f.eks. `planstrid-eksisterende-bygg`, `rettingspaalegg`, `saksbehandlingstid-ulovlighet`)
  2. Kryssreferanse-kanter mellom §§ 31-2 ↔ 31-3 ↔ 32-3 ↔ 12-4
  3. Bedre klassifiserings-kontekst for § 32-3 vs § 32-10 (nøkkelord-disambiguering)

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

## Konsolidering

> Fylles ut etter 5-10 eksperimenter. Identifiser de 2-3 vanligste rotårsakene
> og prioriter løsninger som adresserer flest cases.
