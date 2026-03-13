# Pickup-prompt: Semantisk relevans i søkerangering

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort

Fase 0-1 (Eckhoff-metrikker, vekting, diversitetsinjeksjon) er ferdig.
Fase 2 delvis ferdig:
- ✅ §-parsing for rettspraksis og forarbeider (32 nye koblinger)
- ✅ Confidence-gated Eckhoff boost i RRF-fusjon

Oppdaterte metrikker etter disse forbedringene:
- eckhoff_score: 0.312 (opp fra 0.289)
- eckhoff_ndcg: 0.348
- recall: 0.775
- Eckhoff snitt-dybde: 2.34
- §§ med ≥3 kildetyper: 199 (40.7%)

## Kjerneproblemet vi skal løse

Graf-kanalen i resolve_question_broad() belønner TILHØRIGHET (riktig §),
ikke RELEVANS (handler om spørsmålet). En KDD-uttalelse om "tidsfrister"
og en om "avstandskrav" scorer identisk hvis begge er koblet til § 29-4.

Scoren i resolve_question_ranked():
  score = overlap × 3 + relation_score × 2 + theme_score × 5

- KDD med `tolker: 3` → scorer 9 per seksjonsmatch
- HR-dom med `anvender: 1` → scorer 5 per seksjonsmatch
- Ingen semantisk relevans-faktor

En presis HR-dom som faktisk omtaler problemstillingen er mye mer
verdt enn en KDD-uttalelse som bare tilfeldigvis er koblet til
samme paragraf.

## Oppgaver (prioritert)

### 1. BM25-vektet graf-scoring [Hovedoppgave]

Endre graf-kanalen slik at strukturelle treff vektes med tekstlikhet.
I stedet for binær overlap (koblet=ja/nei), multipliser graf-score
med BM25-likhet mellom spørsmålets keywords og dokumentets innhold.

Et dokument koblet til riktig § OG som omtaler problemstillingen
skal score markant høyere enn et som bare er på riktig §.

Implementering: I resolve_question_broad(), etter at graf-kanalen
har produsert resultater (graph_results), re-rank dem med BM25-score
mot keywords. Eller: kombiner graf-rank og BM25-rank per dokument
før RRF-fusjon.

### 2. Oppdater benchmark gold docs [Støtteoppgave]

De 20 benchmark-casene i tests/test_broad_benchmark.py har gold docs
som er nesten utelukkende KDD-uttalelser. Legg til relevante HR-dommer
og forarbeider som gold docs der de finnes. Dette sikrer at
optimaliseringen belønner presise kilder, ikke bare KDD-volum.

### 3. Juster relation weights [Etter benchmark-oppdatering]

Etter at benchmark har riktige gold docs:
- Øk `anvender` (rettspraksis) fra 1 til 2
- Øk `forarbeid-til` fra 1 til 2
- Evaluer om dette forbedrer uten recall-regresjon

## Evaluerings-workflow

1. `python scripts/eckhoff_judge.py --set-baseline` → sett baseline FØR endring
2. Gjør endring
3. For graf-endringer: `python scripts/build_hypergraph.py` → rebuild
4. `python scripts/eckhoff_judge.py` → evaluer mot baseline
5. Forbedret? Commit. Regresjon? Revert.

VIKTIG: eckhoff_judge.py kjører med disable_injection=True for å
måle organisk grafkvalitet. Installer PyStemmer og rank_bm25 hvis
de mangler (pip install PyStemmer rank_bm25).

## Nøkkelfiler

- `byggsok/hypergraph_query.py` — resolve_question_broad() med 6 kanaler + RRF
- `byggsok/search.py` — BM25Index og rrf_fuse()
- `scripts/build_hypergraph.py` — bygger hypergraph.json
- `scripts/eckhoff_judge.py` — evaluering med Eckhoff-metrikker
- `tests/test_broad_benchmark.py` — 20 benchmark-cases med gold docs

## Designprinsipper

- KDD-uttalelser som ikke har semantisk relevans til spørsmålet skal
  nedprioriteres, selv om de er koblet til riktig paragraf
- Presise HR-dommer, sivilombudet-uttalelser og forarbeider som
  faktisk omtaler problemstillingen er mer verdifulle
- Multi-kanal bekreftelse (funnet av graf + BM25 + keyword) er et
  sterkt signal om relevans
- Mål → forbedring → mål → behold/forkast. Ingen endring uten
  målbar forbedring.

Start med oppgave 1 (BM25-vektet graf-scoring). Les først
hypergraph_query.py for å forstå resolve_question_broad(),
deretter implementer og evaluer.
```
