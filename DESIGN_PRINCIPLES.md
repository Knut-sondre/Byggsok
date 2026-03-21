# Designprinsipper — Byggsok

> Arkitekturelle prinsipper for kontekststyring, søk og informasjonsflyt.
> Disse prinsippene er destillert fra erfaringer med systemet og
> inspirert av context engineering-litteraturen.

## 1. Kontekstvindus-økonomi

### 1.1 Attention er en knapp ressurs — budsjetter den eksplisitt

Hver komponent som sender tekst inn i kontekstvinduet **skal ha et
eksplisitt token-/tegnbudsjett**. Budsjettene dokumenteres i kode
og i denne filen.

| Komponent | Budsjett | Begrunnelse |
|-----------|----------|-------------|
| Kapitteloversikt (steg 1) | ~720 tokens | Nok til å velge 3-5 kapitler |
| Paragrafdetaljer (steg 2) | ~500-800 tokens | Skalerer med antall kapitler |
| Lovtekst PBL-primær (steg 3) | 12 000 tegn (~3k tokens) | Uten veiledning |
| Lovtekst forskrift-primær (steg 3) | 20 000 tegn (~5k tokens) | Med veiledning |
| Tier 1 fullt innhold | 8 000 tegn/doc × 5 | Hode + konklusjon |
| Tier 2 utdrag | 3 000 tegn/doc × 5 | Smart hode+hale |
| Tier 3 passasjer | 1 500 tegn/doc × 5 | §-kontekst og keywords |
| **Totalt per spørsmål** | **~10-25k tokens** | Godt innenfor 200k |

**Anti-mønster:** Ubegrenset innhold i kontekstvinduet. Selv om
modellen har 200k tokens, degraderer oppmerksomheten med lengden.
Bruk det minste settet med høy-signal tokens som gir riktig svar.

### 1.2 U-formet oppmerksomhet — plasser viktig innhold i start og slutt

LLM-er har sterkest oppmerksomhet på begynnelsen og slutten av
konteksten. Informasjon i midten har høyere risiko for å bli oversett
("lost in the middle").

**Implementering i Byggsok:**
- `_smart_tier1()` splitter dokumenter i **hode (60%) + konklusjon (40%)**
- Konklusjonsmarkører (`## Konklusjon`, `## Departementets vurdering`)
  sikrer at beslutningen alltid er med
- Separator `[...]` markerer utelatt midtdel

**Regel:** Når du kutter innhold, behold alltid start og slutt.
Midten kan komprimeres eller utelates.

### 1.3 Progressiv avsløring — last det du trenger, når du trenger det

Ikke last all informasjon på en gang. Bruk et trakt-mønster:

```
Steg 1: Hele loven → 3-5 kapitler        (~720 tokens)
Steg 2: Kapitlene → 1-8 paragrafer       (~800 tokens)
Steg 3: Paragrafene → full lovtekst      (~3-5k tokens)
Steg 4: Paragrafene → 5-15 dokumenter    (~5-14k tokens)
```

Hvert steg filtrerer ned kandidatpoolen med ~10-100×. Total
kontekstkostnad: ~10-25k tokens for et komplett juridisk oppslag.

**Prinsipp:** Informasjon som aldri blir relevant, bør aldri
lastes. Kostnaden ved å laste for mye er ikke bare tokens — det
er oppmerksomhetsdilution.

## 2. Søkearkitektur

### 2.1 Grafen er søkeruten — ren tekstsøk drukner i støy

Ren tekstsøk gir ~95% recall men ~8% precision (400+ treff).
Grafen fungerer som en trakt:

```
Spørsmål → §§ → hyperkanter → 5-15 presise kilder
```

**Regel:** Aldri bygg søk basert kun på fritekst. Strukturert
navigering (graf-traversering) gir presisjon, fritekst gir recall.
Kombiner dem via RRF-fusjon.

### 2.2 Multi-kanal-bekreftelse er kvalitetssignal

Et dokument funnet av 2+ uavhengige søkekanaler (graf, BM25,
keyword, §-referanse) er nesten garantert relevant.

**Implementering:** Confidence-gated Eckhoff-boost: score × (antall
kanaler / 2). Dokumenter bekreftet av 3+ kanaler får 150% boost.

**Prinsipp:** Uavhengig bekreftelse fra forskjellige signalkilder
er den sterkeste kvalitetsindikatoren vi har.

### 2.3 Bokstav-presisjon over bred paragraf

`lov:pbl§20-1-k` (terrenginngrep) → 7 dokumenter
`lov:pbl§20-1` (alle søknadspliktige tiltak) → 257 dokumenter

**Regel:** Foretrekk alltid den mest spesifikke identifikatoren.
37× reduksjon i kandidatpool gir dramatisk bedre presisjon.

### 2.4 Kuratert > fulltekst for rangering

Fulltekst fra brede juridiske kilder (forarbeider, rettspraksis)
matcher nesten alle søkeord ("dispensasjon", "søknad", "bygge-
tillatelse") og fortrenger spesifikke KDD-dokumenter.

| Innholdsnivå | Presisjon | Eksempel |
|--------------|-----------|----------|
| Conclusions (frontmatter) | Høy | 11-90 kuraterte konklusjoner |
| Tema-nøkkelord (3× repetert) | Middels | "strandsone", "dispensasjon" |
| Text_snippet (3k tegn) | Middels | Hode + hale |
| Full tekst | Lav | Matcher alt, diluterer presisjon |

**Regel:** Test mest restriktive variant først. Utvid kun hvis
recall er utilstrekkelig. Kuratert innhold gir bedre signal per
token enn rå fulltekst.

## 3. Kontekstforurensning og kontekstkollisjon

### 3.1 Kontekstforurensning — lavkvalitets-tokens fortrenger gode

Kontekstforurensning skjer når irrelevant eller generisk innhold
tar plass fra spesifikt, høy-signal innhold.

**Eksempler i Byggsok:**
- Signal-word-ekspansjon som legger til 44 irrelevante §§
  (husvogner, knuseverk) og fortrenger relevante KDD-uttalelser
- BM25 full-content for rettspraksis som matcher alle søk
- Gen-klassifisering som kobler dokumenter til 5+ sub-noder
  istedenfor 1 spesifikk

**Mitigering:**
- Seksjonstiering: kjerne (3×) > hierarki (2×) > signal (1×)
- BM25-begrensning: kun `document`-type får fulltekst
- Gap-basert cutoff: stopp ved største score-gap (min 5, max 18)

### 3.2 Kontekstkollisjon — motstridende kilder

Juridiske kilder kan motsi hverandre (gammel rettspraksis vs. ny
lovendring, departement vs. sivilombudet). Systemet bør:

1. **Signalisere motstrid** når kilder fra ulike Eckhoff-nivåer
   gir motstridende svar
2. **Prioritere etter Eckhoff**: lov > forskrift > forarbeider >
   rettspraksis > forvaltningspraksis
3. **Datere kildene**: nyere lex posterior ved motstrid på samme nivå

**Status:** Ikke implementert — manuell vurdering av LLM i dag.

## 4. Kildediversitet — Eckhoff som arkitekturprinsipp

### 4.1 Eckhoff-hierarkiet er mer enn rangering — det er kontekstkvalitet

Et svar basert kun på KDD-uttalelser mangler lovgiverviljen
(forarbeider) og domstolstolkningen (rettspraksis). Eckhoff-dybde
per § måler kontekstkvalitet, ikke bare kvantitet.

**Mål:** ≥3 kildetyper for flertallet av paragrafer.

### 4.2 Diversitetsinjeksjon sikrer bredde

Selv om RRF-rangering domineres av KDD-uttalelser (flest dokumenter,
best keyword-match), injiserer systemet automatisk den beste
rettspraksis, forarbeid og rundskriv hvis de mangler fra topp-
resultatene.

**Prinsipp:** Rangering optimaliserer for relevans. Diversitets-
injeksjon optimaliserer for juridisk fullstendighet. Begge trengs.

### 4.3 Kontekstuell vs. selvstendig kilde

Noen kilder er alltid kontekstuelle til en annen:
- DiBK-veiledning er kontekstuell til forskriften
- Kommentarutgaver er kontekstuelle til lovteksten

**Regel:** Kontekstuelle kilder presenteres som del av hoveddokumentet
(`include_guidance=True`), ikke som separate søkeresultater. De dukker
bare opp når klassifiseringen treffer den konkrete paragrafen.

## 5. Måling og eksperimentering

### 5.1 Ingen endring uten målbar effekt

Hver endring i søkemotor, graf eller rangering er et eksperiment:

```
1. Mål baseline (diagnose + benchmark)
2. Gjør én endring
3. Rebuild hypergraf
4. Mål delta
5. Forbedret? → commit. Regresjon? → revert.
```

### 5.2 Mål det riktige — unngå Goodhart-effekt

Gold docs som aldri oppdateres etter grafberikelse gir falsk
recall-platå. Benchmarken måler da "finner du de gamle KDD-docs"
— ikke "finner du de beste juridiske kildene".

**Regler:**
- Oppdater gold docs etter hver vesentlig grafberikelse (Fase A)
- Optimaliser søk mot fast benchmark (Fase B)
- Separate commits for benchmark-endringer og søke-endringer
- Mål kildetypespesifikke metrikker (forarbeider-recall, rettspraksis-recall)

### 5.3 Aksepter strukturelle begrensninger

Noen gap-cases er genuint vanskelige å løse via generell
søkeoptimalisering. Et dokument om *konsekvensen* av et tiltak
(overtredelsesgebyr) vil alltid tape for dokumenter som handler om
*definisjonen* av tiltaket.

**Regel:** Ikke tving globale endringer som gir regresjon for å
fikse ett edge-case. Bruk målrettet innholdskoblinger eller
aksepter begrensningen.

## 6. Minnearkitektur og tilstandshåndtering

### 6.1 Append-only eksperimentlogg

Eksperimenter logges til `results.jsonl` (append-only). Ingen
modifikasjon av historiske resultater. Dette gir:
- Full audit trail for hva som ble testet
- Mulighet til å spore trends over tid
- Reproduserbarhet

### 6.2 Lessons learned som systemminne

`tasks/lessons.md` er systemets langtidsminne. Hver korreksjon
eller overraskende resultat dokumenteres med:
- Problem og årsak
- Løsning
- Generaliserbar regel

**Prinsipp:** Systemet skal aldri gjøre samme feil to ganger.
Lessons learned leses ved sesjonsstart.

### 6.3 Schema-først for agentlesbar data

Alle innholdsfiler bruker YAML-frontmatter med konsistente felt.
Hypergrafen er maskinlesbar JSON. Strukturfiler er YAML.

**Regel:** Nye datakilder skal alltid ha en definert schema (felt,
typer, påkrevde verdier) før innhold legges til. Schema-løs data
er ugjenbrukbar for agenter.

## 7. Anti-mønstre

| Anti-mønster | Konsekvens | Riktig mønster |
|-------------|------------|----------------|
| Kaste tier-beriket innhold | Mister pre-beregnet relevans | Print alt fra resolve_question_broad() |
| Kjøre søk i subagent | Output overflow (>25k tokens) | Kjør i hovedkontekst |
| Ubegrenset signal-word-ekspansjon | 7→51 seksjoner, diluterer presisjon | Tier seksjoner: kjerne > hierarki > signal |
| BM25 fulltekst for alle kildetyper | Brede kilder fortrenger spesifikke | Kun `document`-type i fulltekst-BM25 |
| Generiske keywords i klassifisering | Matcher alt, klassifiserer ingenting | Tiered keywords: strong/normal/weak |
| Stole på hukommelse for lovdefinisjoner | Feil definisjoner → feil-klassifisering | Les faktisk lovtekst hver gang |
| Gold docs som aldri oppdateres | Goodhart-effekt, falsk recall | Oppdater etter grafberikelse |
| Amende en commit etter hook-feil | Ødelegger forrige commit | Lag ny commit |

## 8. Fremtidige prinsipper (ikke implementert)

### 8.1 Kontekstkollisjon-deteksjon

Automatisk deteksjon når kilder fra ulike Eckhoff-nivåer gir
motstridende svar. Flagg for LLM-vurdering med lex posterior
og lex specialis-prinsipper.

### 8.2 Adaptiv kontekst-komprimering

Istedenfor fast truncation, bruk LLM-basert komprimering av
middels-relevante dokumenter. Behold semantikk, reduser tokens.
Relevant for Tier 2-3 der vi allerede kutter.

### 8.3 BDI-modell for juridisk resonnering

Beliefs-Desires-Intentions-arkitektur for eksplisitt modellering av:
- **Beliefs**: Hva systemet tror om gjeldende rett basert på kildene
- **Desires**: Hva brukeren vil vite (klassifisert spørsmålstype)
- **Intentions**: Hvilken søkestrategi og kontekstsammensetning som velges

Gir forklarbarhet: "Jeg valgte disse kildene fordi..."

### 8.4 Retrieval-profiler per spørsmålstype

Ulike spørsmålstyper trenger ulik kontekstsammensetning:

| Spørsmålstype | Primærkilde | Sekundærkilde | Token-profil |
|---------------|-------------|---------------|--------------|
| "Kan jeg bygge X uten å søke?" | SAK10 kap 4 + veiledning | KDD-uttalelser | 20k forskrift, 5k KDD |
| "Har jeg krav på dispensasjon?" | PBL § 19-2 | Rettspraksis + KDD | 5k lov, 15k praksis |
| "Hvilke brannkrav gjelder?" | TEK17 + veiledning | DiBK-veiledere | 20k forskrift, minimal KDD |
| "Er vedtaket lovlig?" | PBL (prosess) | Sivilombudet + HR | 5k lov, 15k praksis |

`classify_source_priority()` gjør noe av dette i dag, men kan
utvides til mer eksplisitte profiler.

---

*Sist oppdatert: 2026-03-21. Oppdater denne filen når nye
arkitekturprinsipper etableres.*
