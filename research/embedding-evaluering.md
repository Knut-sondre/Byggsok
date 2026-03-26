# Embedding-evaluering: paraphrase-multilingual-MiniLM-L12-v2

**Status:** Test opprettet, venter på kjøring i miljø med HuggingFace-tilgang
**Dato:** 2026-03-26
**Modell:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384-dim)

## Bakgrunn

Channel 5 i `resolve_question_broad()` bruker semantisk embedding-søk
over pre-beregnede dokumentvektorer. Modellen er en multilingual
sentence-transformer med 384-dimensjonale embeddings.

**Spørsmål:** Fungerer denne modellen godt nok for norsk juridisk tekst?
Kan den fange synonymi mellom juridiske begreper som "dispensasjon" og
"fravikelse fra plan"?

## Testmetodikk

Testfilen `tests/test_embedding_quality.py` evaluerer modellen langs
tre akser:

### 1. Synonym-par (50 par)
Norsk-juridiske begreper med lik/overlappende betydning. Eksempler:
- "søknadsplikt" <-> "meldeplikt"
- "dispensasjon" <-> "unntak fra plan"
- "avstand til nabogrense" <-> "4-metersregelen"
- "ferdigattest" <-> "sluttdokumentasjon"
- "strandsonen" <-> "100-metersbeltet"

**Terskel:** Snitt > 0.50 = akseptabel, > 0.70 = god

### 2. Parafrase-par (15 par)
Samme juridiske konsept formulert på to ulike måter (bruker-spørsmål
vs. fagspråk). Eksempler:
- "Kan jeg bygge garasje uten å søke?" <-> "Er det søknadsplikt for oppføring av garasje?"
- "Hvor nært naboen kan jeg bygge?" <-> "Avstandskravet til nabogrense etter PBL"

**Terskel:** Snitt > 0.50 = akseptabel, > 0.70 = god

### 3. Negativ-par (20 par)
Begreper som IKKE bør matche — ulike juridiske temaer:
- "dispensasjon fra reguleringsplan" <-> "brannsikkerhet i tunneler"
- "søknadsplikt garasje" <-> "energikrav passivhus"

**Terskel:** Snitt < 0.30 = god separasjon

### Samlet vurdering
- **GOD:** synonym > 0.70, negativ < 0.25, delta > 0.40
- **AKSEPTABEL:** synonym > 0.50, negativ < 0.35, delta > 0.25
- **MARGINAL:** synonym > 0.40, delta > 0.15
- **UTILSTREKKELIG:** Under marginal — vurder modellbytte

## Kjøring

```bash
python tests/test_embedding_quality.py
```

Resultater lagres automatisk til `research/embedding-evaluering.json`.

## Kjente begrensninger med MiniLM-L12-v2

Basert på modellens treningsdata og arkitektur:

1. **Multilingual, ikke norsk-spesifikt:** Trent på 50+ språk via
   parallelle setninger. Norsk juridisk fagspråk er underrepresentert.

2. **384 dimensjoner:** Relativt lavdimensjonal. Kan mangle kapasitet
   for finkornet juridisk semantikk.

3. **Parafrase-optimalisert:** Trent for å finne parafrase, ikke
   nødvendigvis tematisk likhet. Kan være bra for spørsmål-dokument
   matching, men svakere for begrep-begrep likhet.

## Alternative modeller å teste ved dårlig resultat

| Modell | Dim | Størrelse | Kommentar |
|--------|-----|-----------|-----------|
| `intfloat/multilingual-e5-large` | 1024 | 2.2 GB | State-of-art multilingual, mye bedre for retrieval |
| `NbAiLab/nb-bert-large` | 1024 | 1.3 GB | Norsk BERT — beste for norsk tekst |
| `KBLab/sentence-bert-swedish-cased` | 768 | 500 MB | Svensk SBERT — nordisk, kan fungere for norsk |
| `intfloat/multilingual-e5-base` | 768 | 1.1 GB | Balanse mellom ytelse og størrelse |

**Anbefaling ved dårlig resultat:** Test `multilingual-e5-large` først
(generelt sterkest for cross-lingual retrieval), deretter `nb-bert-large`
(best for norsk, men ikke spesifikt for retrieval).

## Resultater

*Kjøres når HuggingFace-tilgang er tilgjengelig. Oppdater denne seksjonen
med faktiske tall fra `research/embedding-evaluering.json`.*
