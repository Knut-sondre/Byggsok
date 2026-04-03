# Embedding-evaluering: Multi-modell sammenligning

**Status:** Fase 1 ferdig — MiniLM valgt som produksjonsmodell
**Dato:** 2026-04-03
**Oppdatert:** Resultater analysert, modellvalg tatt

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

### Fase 1: Modellsammenligning (kjørt 2026-04-03)

Rå data: `research/embedding-evaluering.json`

| Modell | Synonym | Parafrase | Negativ | Δ(syn-neg) | Verdict |
|--------|---------|-----------|---------|------------|---------|
| **MiniLM-L12** | **0.657** | 0.526 | **0.341** | **0.316** | **AKSEPTABEL** |
| E5-large | 0.873 | 0.849 | 0.806 | 0.068 | UTILSTREKKELIG |
| E5-base | 0.874 | 0.841 | 0.820 | 0.054 | UTILSTREKKELIG |

**Valgt modell: `paraphrase-multilingual-MiniLM-L12-v2`**

#### Detaljert analyse

**MiniLM-L12** (384d, ingen prefix):
- Synonym: snitt 0.657, min 0.300, 1 par under 0.30, 9 under 0.50
- Parafrase: snitt 0.526, min 0.229
- Negativ: snitt 0.341, max 0.628, 3 par over 0.50
- Delta synonym-negativ: 0.316 → **god diskriminering**
- Lastetid: 52s, encode: 3.9s

**E5-large** (1024d, query:/passage: prefix):
- Synonym: snitt 0.873, min 0.765 → utmerket absolutt score
- Parafrase: snitt 0.849, min 0.801 → brukte korrekt asymmetrisk prefix
- Negativ: snitt 0.806, min 0.771, **20/20 over 0.50** → katastrofalt
- Delta synonym-negativ: 0.068 → **kan ikke skille relevant fra irrelevant**
- Lastetid: 144s, encode: 4.3s

**E5-base** (768d, query:/passage: prefix):
- Samme mønster som E5-large, marginalt verre: delta 0.054
- Lastetid: 70s, encode: 0.9s

### Prefix-analyse: Asymmetrisk re-test bekrefter E5-svakhet

Fase 1-testen brukte `"query: "` på begge sider av synonym/negativ-par.
En dedikert asymmetrisk re-test (`test_embedding_asymmetric.py`) testet
alle 3 prefix-konfigurasjoner for E5. Resultater:

| Konfigurasjon | Synonym | Negativ | Δ(syn-neg) | Neg>0.5 |
|---------------|---------|---------|------------|---------|
| **MiniLM (no prefix)** | **0.657** | **0.341** | **0.316** | **3/20** |
| E5-large symmetric | 0.873 | 0.806 | 0.068 | 20/20 |
| E5-large **asymmetric** | 0.853 | 0.809 | **0.043** | 20/20 |
| E5-large no-prefix | 0.889 | 0.834 | 0.055 | 20/20 |
| E5-base symmetric | 0.874 | 0.820 | 0.054 | 20/20 |
| E5-base asymmetric | 0.847 | 0.807 | 0.039 | 20/20 |
| E5-base no-prefix | 0.893 | 0.847 | 0.046 | 20/20 |

Rå data: `research/embedding-asymmetric-test.json`

**Overraskende funn:** Asymmetrisk prefix (korrekt produksjonsbruk)
gir E5 *lavere* delta enn symmetrisk. E5-large asymmetrisk: delta
0.043 vs symmetrisk 0.068. Prefix-problemet var altså **ikke årsaken**
til E5s svakhet — modellen er fundamentalt ute av stand til å
diskriminere mellom norsk juridisk tekst.

E5 mapper all norsk tekst til en komprimert region av embedding-rommet
uavhengig av prefix-konfigurasjon. Alle 6 E5-konfigurasjoner har
20/20 negativ-par over 0.50. MiniLM har 7.3× bedre diskriminering
enn E5-large i riktig (asymmetrisk) konfigurasjon.

### Anbefaling

**MiniLM-L12 er klar vinner for Byggsok:**

| Kriterium | MiniLM | E5-large |
|-----------|--------|----------|
| Diskriminering (Δ) | 0.316 ✅ | 0.068 ❌ |
| Absolutt synonym-score | 0.657 | 0.873 |
| Modellstørrelse | ~470 MB | ~2.2 GB |
| Dimensjon | 384 | 1024 |
| Prefix-krav | Nei | Ja |
| Encode-hastighet | 3.9s | 4.3s |

Høyere absolutt score betyr ingenting når modellen ikke kan skille
relevante fra irrelevante dokumenter. MiniLM har 4.6× bedre
diskriminering med 4.7× mindre modell og enklere implementasjon.

### Beslutning

`DEFAULT_MODEL` i `byggsok/embeddings.py` satt til MiniLM-L12-v2 med
tomme prefixer. E5-modellene forkastet for denne bruken.

### Neste steg

1. ~~Fase 1: Modellsammenligning~~ ✅ MiniLM valgt
2. ~~Fase 2: Oppdater `byggsok/embeddings.py`~~ ✅ DEFAULT_MODEL → MiniLM
3. ~~Fase 2: Bygg embeddings-cache~~ ✅ 1073 docs, 15 sekunder
4. ~~Fase 3: Benchmark~~ ✅ **Embeddings skader recall — deaktivert**

### Fase 3: Benchmark recall-delta (kjørt 2026-04-03)

103 testcaser, 6 metoder. Embeddings-cache bygget med MiniLM (1073 docs).

| Metrikk | E:Broad (med emb) | F:Broad-noEmb | Delta |
|---------|-------------------|---------------|-------|
| **Recall** | 83% | **85%** | **-2pp** |
| **P@5** | 47% | **50%** | **-3pp** |
| **Snittrang** | 1.9 | **1.7** | **+0.2** |

**Overraskende resultat:** Embedding-kanalen (Channel 5) **skader**
recall og P@5. Broad uten embeddings er bedre på alle metrikker.

#### Cases der embeddings skader mest

| Case | E (med emb) | F (uten emb) | Delta |
|------|-------------|--------------|-------|
| 12 (brakker) | 50% | 100% | -50pp |
| 67 (riving garasje) | 33% | 67% | -34pp |
| 96 (lovlig da bygd) | 33% | 67% | -34pp |
| 4 (strandsone) | 62% | 88% | -26pp |
| 81 (VA tilknytning) | 88% | 100% | -12pp |

#### Cases der embeddings hjelper

| Case | E (med emb) | F (uten emb) | Delta |
|------|-------------|--------------|-------|
| 52 (eldre plan) | 100% | 80% | +20pp |
| 70 (støttemur) | 100% | 80% | +20pp |
| 83 (skraphaugvedlikehold) | 50% | 25% | +25pp |

Netto: embeddings hjelper i noen cases, men skader oftere og kraftigere.

#### Analyse

1. **MiniLMs delta 0.316 er for svak for reell retrieval** blant 1073 docs
2. **De 5 eksisterende kanalene** dekker allerede godt — embeddings tilfører støy
3. **Embedding-scores i RRF** drar irrelevante docs opp og presser gold docs ut

### Beslutning: Channel 5 deaktivert

`disable_embeddings=True` som default i `resolve_question_broad()`.
Koden beholdes for fremtidig bruk dersom en bedre norsk modell blir
tilgjengelig (f.eks. fine-tunet på norsk juridisk tekst).
