# Pickup-prompt: Relation weights og søke-gap

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort

Fase 0-2d ferdig:
- ✅ Eckhoff-metrikker, vekting, diversitetsinjeksjon (fase 0-1)
- ✅ §-parsing for rettspraksis og forarbeider (+32 koblinger)
- ✅ Confidence-gated Eckhoff boost i RRF-fusjon
- ✅ BM25 post-cutoff re-ranking (recall +0.017, MRR +0.093)
- ✅ Gold doc-oppdatering: 12/20 cases nå med HR-dommer, forarbeider, rundskriv

Oppdaterte metrikker etter fase 2c+2d:
- eckhoff_score: 0.308
- recall: 0.698 (lavere pga strengere gold docs — korrekt adferd)
- gold_doc_findability: ~70% (30% av gold docs finnes ALDRI)
- Eckhoff snitt-dybde: 2.34
- §§ med ≥3 kildetyper: 199 (40.7%)

## Kjerneproblemet vi skal løse nå

HR-dommer og forarbeider er lagt til som gold docs, men de dukker
nesten aldri opp i søkeresultatene. Hovedårsakene:

| Faktor          | KDD (finnes)   | HR-dom (finnes ikke) |
|-----------------|---------------|---------------------|
| Relasjonsvekt   | tolker: 3     | anvender: 1         |
| §-koblinger     | 2-4 per doc   | 1-2 per doc         |
| BM25-match      | Sterk         | Svakere (jur. prosa)|
| Antall i graf   | 368           | 54                  |

En HR-dom med anvender=1 gir graf-score 5 per match.
En KDD med tolker=3 gir graf-score 9 per match.
Med 2-4 §-overlap dominerer KDD fullstendig.

## Oppgave: Juster relation weights [Fase 2E]

### Steg 1: Øk relasjonsvekter
I `build_hypergraph.py` eller `hypergraph_query.py`:
- Øk `anvender` (rettspraksis) fra 1 til 2
- Øk `forarbeid-til` fra 1 til 2
- Behold `tolker` på 3

### Steg 2: Evaluer
```bash
python scripts/eckhoff_judge.py --set-baseline  # Sett baseline FØR
# Gjør endring
python scripts/build_hypergraph.py               # Rebuild
python scripts/eckhoff_judge.py                  # Mål delta
```

Mål: recall opp (flere HR/forarbeid gold docs funnet) uten at
presise KDD-docs faller ut av topp-15.

### Steg 3: Mulige tilleggsstrategier om vekter alene ikke hjelper
- BM25 channel boost for court_ruling/preparatory_work
- Dedikert kanal i RRF for ikke-KDD kildetyper
- Reduser gap-cutoff terskel for å beholde flere resultater

## Tofase-loop design (VIKTIG)

Loopen har nå to faser som alternerer:

**Fase A (gold doc refresh):** Etter grafberikelse, re-evaluer
om nye kilder burde være gold docs. Commit separat.

**Fase B (søkeoptimalisering):** Med fast benchmark, juster
søkealgoritmene. Mål mot baseline. Commit separat.

ALDRI endre gold docs og søkekode i samme commit.

## Evaluerings-workflow

1. `python scripts/eckhoff_judge.py --set-baseline` → sett baseline
2. Gjør endring
3. For graf-endringer: `python scripts/build_hypergraph.py` → rebuild
4. `python scripts/eckhoff_judge.py` → evaluer mot baseline
5. Forbedret? Commit. Regresjon? Revert.

VIKTIG: eckhoff_judge.py kjører med disable_injection=True for å
måle organisk grafkvalitet.

## Nøkkelfiler

- `byggsok/hypergraph_query.py` — resolve_question_broad() med 6 kanaler + RRF
- `byggsok/search.py` — BM25Index og rrf_fuse()
- `scripts/build_hypergraph.py` — bygger hypergraph.json
- `scripts/eckhoff_judge.py` — evaluering med Eckhoff-metrikker
- `tests/test_broad_benchmark.py` — 20 benchmark-cases med gold docs
- `tests/test_methodology_comparison.py` — COMPARISON_CASES (10 cases)
- `tasks/lessons.md` — Lessons learned (les ved sesjonstart)

## Designprinsipper

- Gold docs representerer IDEELT svar, ikke hva søket faktisk finner
- Gold docs som aldri finnes er verdifulle: de avdekker søke-gap
- Multi-kanal bekreftelse er et sterkt relevanssignal
- Skille benchmark-endringer fra søkeendringer (separate commits)
- Mål → forbedring → mål → behold/forkast

Start med oppgave 2E (relation weights). Sett baseline først,
deretter implementer og evaluer.
```
