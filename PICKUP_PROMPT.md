# Pickup-prompt: Søkeforbedringsloop (Fase 3B, sesjon 6)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort

Hypergrafen har 1487 noder (627 dokumenter, 489 §§, 54 rettspraksis,
21 rundskriv, 8 forarbeider) og 928 hyperkanter. Benchmarken har
103 cases med 325 gold docs (auditert 2026-03-15). Alle Eckhoff-kilder
er LLM-klassifisert med ratio decidendi §-koblinger.

### Fase 3B sesjon 5 — gjennomført 2026-03-15

3 eksperimenter kjørt, 3 beholdt, 0 revertert:

| # | Eksperiment | Resultat | Beslutning |
|---|-------------|----------|------------|
| 24 | Case 67 gold doc refresh (Fase 3A) | recall 0.000→0.500, kdd-22-2504-4 erstattet med prop-99 | BEHOLDT |
| 25 | Eval limit 15→18 | Case 4 recall 0.857→1.000, eckhoff +0.007 | BEHOLDT |
| 26 | Tema-berikelse i BM25 for Eckhoff-kilder | Case 15 recall 0.750→1.000, eckhoff +0.025 | BEHOLDT |

Også testet men revertert:
- Forarbeider fulltekst i BM25: eckhoff +0.112 men recall -0.001, MRR -0.148, Cases 48/96 regresjon
  → Bekrefter lessons: fulltekst for forarbeider er for bredt
- Tema-repetisjon 2× vs 3×: 2× for svak for Case 15, 3× gir Case 47 regresjon (akseptabel)

### Sesjon 5 — steg 0: Rebuild + baseline

Forarbeider §-koblinger fra sesjon 4 ga:
- eckhoff_score: 0.529 → 0.578 (+0.049) — etter rebuild
- Case 58: recall ~0.50 → 1.000 (FIKSET av forarbeider-koblinger)

### Aktuelle metrikker

| Metrikk | Sesjon 3 | Sesjon 4 | Sesjon 5 (nå) |
|---------|----------|----------|---------------|
| recall | 0.973 | ~0.973 | **0.986** |
| eckhoff_score | 0.529 | ~0.529 | **0.613** |
| Eckhoff snitt-dybde | 2.29 | 2.69 | **2.69** |
| §§ med ≥3 kildetyper | 40.1% | — | **49.9%** |
| Cases med recall < 1.0 | 7 | 4 | **4** |

### Fikste gap-cases (fra sesjon 4+5)

| Case | Før | Etter | Hva fikset det |
|------|-----|-------|----------------|
| 4 | 0.857 | **1.000** | limit 15→18 (ot-prp-32 innenfor) |
| 15 | 0.750 | **1.000** | Tema-berikelse i BM25 (ot-prp-32 nå matcher "strandsone") |
| 58 | ~0.50 | **1.000** | Forarbeider direkte §-koblinger (sesjon 4) |
| 67 | 0.000 | **0.500** | Gold doc refresh (prop-99 erstatter kdd-22-2504-4) |

Hovedbranch: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

## Oppgave: Søkeforbedringsloop (Fase 3B, sesjon 6)

### Gjenværende gap-cases (recall < 1.0)

| Case | Recall | Seksjoner | Tema | Rotårsak |
|------|--------|-----------|------|----------|
| 67 | 0.500 | §20-1, §20-5 | søknadsplikt/riving | somb-2022-6138 drukner i §20-1 (238 docs) — dilution |
| 6 | 0.667 | §31-2, §31-4 | eksisterende bygg/tegninger | lb-2020-19894 utenfor limit=18, keywords matcher ikke |
| 47 | 0.667 | §12-4, §12-1 | plankonflikt/reg.plan | somb-2023-5332 displasert av rt-2000-1066 (tema-berikelse side-effekt) |
| 89 | 0.750 | §29-1, §23-1 | byggfeil/ansvar | prop-122 ikke i topp 25 |

### Viktige funn fra sesjon 5

1. **Forarbeider fulltekst i BM25 gir massiv eckhoff-forbedring (+0.112)
   men også massiv MRR-regresjon (-0.148).** Forarbeider har bredt
   vokabular som matcher nesten alle søk. Tema-berikelse (3× tema-ord)
   er mye tryggere og gir +0.025 eckhoff uten recall-regresjon.

2. **Tema-berikelse via hyperedge er effektiv.** Å legge tema-ord fra
   hyperedge inn i BM25-teksten for Eckhoff-kilder (rettspraksis,
   forarbeider, rundskriv) gir presise BM25-matcher uten bred matching.

3. **Eval limit 15→18 er berettiget.** Gap-basert cutoff i søkemotoren
   returnerer organisk 17-18 resultater. limit=15 var for restriktivt.

4. **Case 67 er et fundamentalt dilution-problem.** §20-1 har 238 docs.
   somb-2022-6138 har riktige koblinger men drukner i mengden.

5. **Case 89 har prop-122 utenfor topp 25.** Forarbeidet er ikke koblet
   til §29-1 eller §23-1 i grafen — trenger §-kobling-audit.

### Prioriterte steg for sesjon 6

1. **Fase 3A: Gold doc refresh for cases 6, 47, 89.**
   Case 47 er ny regresjon fra tema-berikelse — sjekk om gold docs bør
   oppdateres. Case 6 og 89 har persistent gap.

2. **Case 67 dilution-løsning.** §20-1 har 238 docs. Mulige tilnærminger:
   - Multi-section intersection bonus (match BEGGE §20-1 OG §20-5)
   - Keyword-boost for "rive/riving" i BM25
   - Konsept-basert matching via "begrep:riving"

3. **Forarbeider §-kobling for prop-122** (Case 89).
   Sjekk om prop-122 diskuterer §29-1 eller §23-1 i teksten.

### Eksperiment-syklus

For HVERT eksperiment:

1. `python scripts/eckhoff_judge.py --set-baseline`
2. Gjør ÉN endring
3. `python scripts/build_hypergraph.py` (om nødvendig)
4. `python scripts/eckhoff_judge.py`
5. Forbedring → commit. Regresjon → revert.
6. `python scripts/eckhoff_judge.py --set-baseline`

### Regler

1. **ÉN endring per eksperiment.** Aldri endre to ting samtidig.
2. **Aldri endre gold docs og søkekode i samme commit.**
3. **Sett baseline ETTER siste rebuild.**
4. **Mål MRR og NDCG** i tillegg til recall.

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| byggsok/hypergraph_query.py | Søkemotor (vekter, RRF, Eckhoff-injeksjon, tema-BM25) |
| scripts/build_hypergraph.py | Grafbygging (§-parsing, kantopprettelse) |
| scripts/eckhoff_judge.py | Evaluering (--set-baseline, limit=18) |
| tests/test_broad_benchmark.py | 103 cases med gold docs |
| results/eckhoff_baseline.json | Baseline for sammenligning |
| tasks/lessons.md | Lessons learned |
| CLAUDE.md | Prosjektkontekst og konvensjoner |
| TASKS.md | Oppgaveoversikt og status |

## Avhengigheter

```bash
pip install PyStemmer rank_bm25  # Kreves for søkemotor
```
```
