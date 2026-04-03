# Embedding-evaluering: Multi-modell sammenligning

**Status:** Kode implementert, venter på kjøring (HuggingFace-tilgang nødvendig)
**Dato:** 2026-04-03
**Oppdatert:** Fra single-modell til multi-modell sammenligning

## Bakgrunn

Channel 5 i `resolve_question_broad()` bruker semantisk embedding-søk
over pre-beregnede dokumentvektorer. Implementasjonen er ferdig men
aldri kjørt — ingen embeddings-cache eksisterer.

**Spørsmål:** Hvilken modell fungerer best for norsk juridisk tekst?
Forbedrer Channel 5 faktisk recall på benchmark?

## Kandidatmodeller

| Modell | Dim | Prefix | Størrelse | Kommentar |
|--------|-----|--------|-----------|-----------|
| `paraphrase-multilingual-MiniLM-L12-v2` | 384 | Nei | ~470 MB | Baseline (opprinnelig valgt) |
| `intfloat/multilingual-e5-large` | 1024 | Ja | ~2.2 GB | State-of-art multilingual retrieval |
| `intfloat/multilingual-e5-base` | 768 | Ja | ~1.1 GB | Lettere E5-variant |

**E5-modeller krever prefix:** `"query: "` for spørringer, `"passage: "` for dokumenter.
Uten prefix fungerer modellen dårlig.

**Kilde:** Modellvalget er informert av `Jakobkoding2/lovdata-legal-ai` som
bruker E5-large for norsk juridisk semantisk søk (se `research/github-repo-undersokelse.md`).

## Testmetodikk

Testfilen `tests/test_embedding_quality.py` evaluerer modellene langs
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

### Fase 1: Modellsammenligning (par-evaluering)
```bash
python tests/test_embedding_quality.py
```
Kjører alle 85 par mot alle 3 kandidatmodeller. Resultater lagres
automatisk til `research/embedding-evaluering.json`.

### Fase 2: Bygg embeddings-cache (med vinnermodellen)
```bash
python -m byggsok.cli build-embeddings
```
Genererer `data/embeddings_cache/` med `embeddings.npy`, `doc_ids.json`,
og `meta.json` (modellnavn + prefix-config).

### Fase 3: End-to-end benchmark
```bash
python tests/test_broad_benchmark.py
```
Sammenligner metode E (Broad med embedding) vs F (Broad uten embedding).
Recall-delta viser om Channel 5 faktisk hjelper.

## Implementasjonsendringer

- `byggsok/embeddings.py`: Prefix-støtte (query_prefix, passage_prefix),
  meta.json-persistering, DEFAULT_MODEL = E5-large
- `byggsok/hypergraph_query.py`: `disable_embeddings`-parameter i
  `resolve_question_broad()`
- `tests/test_broad_benchmark.py`: Metode F (Broad-noEmb) lagt til
- `tests/test_embedding_quality.py`: Multi-modell loop med prefix-støtte

## Resultater

*Kjøres når HuggingFace-tilgang er tilgjengelig. Oppdater denne seksjonen
med faktiske tall fra `research/embedding-evaluering.json`.*

### Fase 1: Modellsammenligning

| Modell | Synonym snitt | Negativ snitt | Delta | Verdict |
|--------|--------------|---------------|-------|---------|
| MiniLM-L12 | ? | ? | ? | ? |
| E5-large | ? | ? | ? | ? |
| E5-base | ? | ? | ? | ? |

### Fase 3: Benchmark recall-delta

| Metrikk | E:Broad | F:Broad-noEmb | Delta |
|---------|---------|---------------|-------|
| Recall | ? | ? | ? |
| P@5 | ? | ? | ? |
