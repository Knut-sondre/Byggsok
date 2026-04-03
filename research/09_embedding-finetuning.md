# Embedding fine-tuning for norsk byggesaksjuss

**Status:** Research / mulig oppgave
**Dato:** 2026-04-03
**Relatert:** `research/embedding-evaluering.md` (baseline-evaluering uten fine-tuning)

## Problemstilling

Channel 5 i `resolve_question_broad()` bruker en ferdig multilingual
embedding-modell. Spørsmålet er om fine-tuning på norsk byggesaksjuss
kan forbedre recall — og hva som kreves for å gjøre det riktig.

## Forutsetninger og risiko

### Kritisk antagelse: §-kobling ≠ semantisk relevans

Den mest nærliggende tilnærmingen — generer spørsmål per §, bruk alle
dokumenter koblet til den §-en som positive — har en grunnleggende
svakhet: **én § dekker mange undertemaer.**

Eksempel: PBL § 29-4 har dokumenter om avstand til nabogrense, avstand
til vei, gesimshøyde i avstandsberegning, og utnyttingsgrad. Et
spørsmål om gesimshøyde bør IKKE matche et dokument om avstand til vei,
selv om begge er koblet til § 29-4.

**Konsekvens:** Treningsdata med falske positiver → modellen lærer feil
signal.

### Risikovurdering

| Forutsetning | Risiko | Konsekvens |
|---|---|---|
| §-kobling ≈ semantisk relevans | **Høy** — én § dekker mange undertemaer | Treningsdata med falske positiver |
| Syntetiske spørsmål ligner ekte brukerspørsmål | **Middels** — LLM-spørsmål kan bli for "pene" | Modellen lærer feil distribusjon |
| Hard negatives er faktisk negative | **Middels** — dokument om samme § kan være relevant | Modellen straffes for riktige svar |
| 103 benchmark-cases er representative | **Middels** — kurert av oss, ikke brukere | Overfitting til vårt syn på relevans |
| Norsk juridisk fagspråk med multilingual base | **Lav** — nb-sbert/E5 er trent på norsk | Sannsynligvis OK |

## Tilgjengelige treningsressurser

Vi har allerede mye av det som trengs:

- **627 tolkningsuttalelser** med kurerte §-koblinger
- **103 benchmark-cases** med gold docs (spørsmål→dokument-par)
- **489 paragrafer** med full lovtekst
- **580 DiBK-veiledninger**
- Fungerende klassifiserings-pipeline (spørsmål → §§)

## Tilnærminger for syntetisk datagenerering

### Alternativ 1: Generer fra dokumentinnhold (anbefalt)

Istedenfor å utlede relevans fra §-kobling:
1. Les hvert KDD-dokuments faktiske innhold
2. Be Claude generere 3-5 spørsmål som *akkurat dette dokumentet* besvarer
3. Hard negatives = dokumenter fra samme § men annet undertema

**Fordel:** Spørsmål matcher dokumentets faktiske innhold, ikke bare §.
**Volum:** 627 uttalelser × 3 spørsmål = ~1900 treningspar.

### Alternativ 2: Bruk eksisterende søkeresultater

1. Kjør `resolve_question_broad()` på 500 genererte spørsmål
2. La en LLM *vurdere* om hvert resultat faktisk besvarer spørsmålet
3. Bruk de verifiserte parene som treningsdata

**Fordel:** Naturlig distribusjon av positiver og negativer.
**Risiko:** Seleksjonsbias — vi trener på det systemet allerede finner.

### Alternativ 3: Start uten fine-tuning (baseline først)

Prøv `intfloat/multilingual-e5-large` direkte. Mål recall på benchmark.
Hvis den gir 60%+ recall uten fine-tuning, er verdien av fine-tuning
kanskje bare 5-10 prosentpoeng — og da er ROI lav vs. overfitting-risiko.

**Viktig:** Dette er allerede planlagt i `research/embedding-evaluering.md`.
Baseline bør kjøres FØR vi investerer i fine-tuning.

## Foreslått faseplan

```
Fase 0: Baseline (forutsetning — allerede planlagt)
├── Kjør embedding-evaluering med ferdig modell (E5-large)
├── Mål recall på 103 benchmark-cases
├── Sammenlign med nåværende BM25/graf-søk
└── Beslutt: er fine-tuning verdt det?

Fase 1: Syntetisk datagenerering (~1-2 dager)
├── Generer spørsmål fra dokumentinnhold (alternativ 1)
├── 627 KDD-uttalelser × 3-5 spørsmål = ~2000-3000 par
├── Mine hard negatives fra samme kapittel men feil undertema
├── Kvalitetskontroll: LLM-vurdering av 10% av parene
└── Resultat: treningsdata i JSONL-format

Fase 2: Fine-tune (~1 dag)
├── sentence-transformers med MultipleNegativesRankingLoss
├── Base: intfloat/multilingual-e5-large (eller nb-sbert)
├── Hold ut 20% av benchmark-cases for evaluering
├── Evaluer på benchmark: recall, MRR, P@5
└── A/B mot baseline (ferdig modell)

Fase 3: Integrasjon (~1 dag)
├── Oppdater embeddings.py med fine-tuned modell
├── Rebuild embedding-cache
├── Kjør full benchmark (test_broad_benchmark.py)
└── Mål recall-delta for Channel 5
```

## Hva som gjør dette lettere enn generelt

- **Lukket domene** — bare byggesaksrett, ikke "alt norsk"
- **Eksisterende graf-struktur** — ground truth for §-koblinger
- **Begrenset vokabular** — juridisk fagterminologi er konsistent
- **Additiv, ikke erstattende** — embedding er én kanal i RRF-fusjon

## Hva som gjør dette vanskelig

- **Ground truth-kvalitet** — vi har ikke jurist-verifiserte par
- **Liten evalueringsmengde** — 103 cases er lite for statistisk styrke
- **Overfitting-risiko** — domene-fine-tuning med syntetisk data
  kan gi "narrow good, broadly worse"
- **Kostnaden for å generere treningsdata** — ~2000 Claude-kall

## Anbefaling

**Kjør baseline først (Fase 0).** Embedding-evalueringen i
`research/embedding-evaluering.md` er allerede planlagt men ikke kjørt.
Resultatene der avgjør om fine-tuning er verdt det:

- Hvis ferdig E5-large gir >50% recall alene → fine-tuning gir marginal gevinst
- Hvis ferdig E5-large gir <30% recall → fine-tuning kan doble verdien
- Uansett: Channel 5 er bare én av 6 kanaler i RRF

**Estimert total innsats:** ~4-6 dager (inkl. baseline)
**Avhengighet:** HuggingFace-tilgang for modellnedlasting
