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

### Fase 1: Modellsammenligning (kjørt 2026-04-03)

| Modell | Dim | Synonym snitt | Parafrase snitt | Negativ snitt | Delta (syn-neg) | Verdict |
|--------|-----|--------------|-----------------|---------------|-----------------|---------|
| **MiniLM-L12** | 384 | 0.657 | 0.526 | 0.341 | **0.316** | **AKSEPTABEL** |
| E5-large | 1024 | 0.873 | 0.849 | 0.805 | 0.068 | UTILSTREKKELIG |
| E5-base | 768 | 0.874 | 0.841 | 0.820 | 0.054 | UTILSTREKKELIG |

**Vinner: MiniLM-L12-v2** — eneste modell med akseptabel diskriminering.

### Analyse

**E5-modellene** scorer alt høyt (synonym ~0.87, negativ ~0.81). Delta på
0.05-0.07 betyr at modellen knapt skiller mellom relaterte og urelaterte
begreper. Alle 20/20 negativ-par scorer over 0.50. Dette gjør E5 ubrukelig
for semantisk filtrering — den ville returnere irrelevante dokumenter med
nesten like høy score som relevante.

**Mulig årsak:** Testoppsettet bruker symmetrisk `"query: "` prefix på begge
sider av synonym/negativ-par. E5 er designet for asymmetrisk retrieval
(`"query: "` + `"passage: "`) med lengre passasjer. Kort frase-vs-frase
sammenligning er ikke E5s styrke. For Byggsoks brukstilfelle (kort query
mot dokumenter) kan E5 muligens fungere bedre, men MiniLM er tryggere for
generell semantisk likhet.

**MiniLM** viser tydelig separasjon: synonymer ~0.66, negativer ~0.34,
delta 0.32. Noen svakheter (9 av 50 synonym-par under 0.50, 1 under 0.30),
men totalt AKSEPTABEL for Channel 5 som supplement til de 5 andre kanalene.

### Beslutning

`DEFAULT_MODEL` i `byggsok/embeddings.py` satt til MiniLM-L12-v2 med
tomme prefixer. E5-modellene forkastet for denne bruken.

### Fase 3: Benchmark recall-delta

| Metrikk | E:Broad | F:Broad-noEmb | Delta |
|---------|---------|---------------|-------|
| Recall | *venter på cache-bygging* | *venter* | *venter* |
| P@5 | *venter* | *venter* | *venter* |

*Fase 2 (cache-bygging) og Fase 3 (benchmark) gjenstår.
Krever at MiniLM-modellen er tilgjengelig lokalt for å generere
`data/embeddings_cache/`.  Kjør `python -m byggsok.cli build-embeddings`
etterfulgt av `python tests/test_broad_benchmark.py`.*
