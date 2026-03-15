# Pickup-prompt: Søkeforbedring (Fase 3B, sesjon 7)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort

Hypergrafen har 1502 noder (627 dokumenter, 489 §§, 15 §20-1 sub-noder,
54 rettspraksis, 21 rundskriv, 8 forarbeider) og 1124 hyperkanter.
Benchmarken har 103 cases med 325 gold docs (auditert 2026-03-15).
Alle Eckhoff-kilder er LLM-klassifisert med ratio decidendi §-koblinger.

### Fase 3B sesjon 6 — gjennomført 2026-03-15

§20-1 bokstav-oppdeling implementert (Oppgave 3 fra forrige prompt):

| Komponent | Detaljer |
|-----------|---------|
| Sub-noder | 15 stk (bokstav a-n + gen) med type `law_section_sub` |
| Mapping | 173 docs klassifisert via regex+keyword → `data/pbl_20_1_bokstav_mapping.yaml` |
| Build | `inject_bokstav_subnodes()` i build_hypergraph.py |
| Query | Boost 1.25× for matchende sub-noder, 0.80× demotion for ikke-matchende |
| Effekt | eckhoff 0.617→0.619, recall stabil 0.986, ingen regresjoner |
| Case 67 | Uendret (0.500) — somb-2022-6138 er på rank ~28, sub-node boost alene løfter ikke nok |
| Fase 2 | Bokstav a har 30 docs (>25 trigger), MEN ingen benchmark-dilution → **ikke nødvendig** |

### Aktuelle metrikker

| Metrikk | Sesjon 4 | Sesjon 5 | Sesjon 6 (nå) |
|---------|----------|----------|---------------|
| recall | ~0.973 | 0.986 | **0.986** |
| eckhoff_score | ~0.529 | 0.613 | **0.619** |
| Eckhoff snitt-dybde | 2.69 | 2.69 | **2.69** |
| §§ med ≥3 kildetyper | — | 49.9% | **49.9%** |
| Cases med recall < 1.0 | 4 | 4 | **4** |

### Gjenværende gap-cases

| Case | Recall | Seksjoner | Tema | Rotårsak |
|------|--------|-----------|------|----------|
| 67 | 0.500 | §20-1, §20-5 | søknadsplikt/riving | somb-2022-6138 rank ~28, sub-node boost 1.25× utilstrekkelig |
| 6 | 0.667 | §31-2, §31-4 | eksisterende bygg | lb-2020-19894 utenfor limit=18 |
| 47 | 0.667 | §12-4, §12-1 | plankonflikt | somb-2023-5332 displasert av rt-2000-1066 |
| 89 | 0.750 | §29-1, §23-1 | byggfeil/ansvar | prop-122 ikke i topp 25 |

Hovedbranch: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

## Oppgave: Tre forbedringsområder

Jobb gjennom dem i rekkefølge.

---

### 1. Forarbeider i BM25 — kontrollert fulltekst-indeksering

**Bakgrunn:** Forarbeider fulltekst i BM25 ga eckhoff +0.112 (enorm),
men MRR -0.148 pga bred vokabular-matching. Tema-berikelse (3× tema-ord)
ga +0.025 — mye tryggere men langt fra potensialet.

**Eksperiment-plan (test i rekkefølge):**

#### Eksperiment A: Conclusions-only i BM25
Legg bare `conclusions`-teksten inn i BM25. Allerede kuratert og spesifikk.

#### Eksperiment B: Summary + conclusions i BM25
Legg `summary` + `conclusions` inn i BM25 (maks ~500 tegn).

#### Eksperiment C: Oppdeling av forarbeider per PBL-kapittel
Splitt hvert forarbeid i separate tekster per kapittel/tema.
Da vil BM25 matche riktig tekst-node mot riktig søk.

---

### 2. Systematisk gold doc refresh (Fase 3A)

**Prioriter cases med eckhoff < 0.40 og recall = 1.0** — disse har
gode søkeresultater men smalt gold doc-utvalg.

---

### 3. §20-1 bokstav a sub-splitting

**Bakgrunn:** Bokstav a har 30 docs (29 KDD/somb + 1 dom) — allerede
den største bokstaven. Oppføring/tilbygg er den vanligste tiltakstypen,
så dette vil vokse mest når nye dokumenttyper legges til (DiBK-veiledere,
flere dommer, forarbeider). Sub-splitting bør gjøres proaktivt.

**Sub-noder (fra PBL-teksten):**

| Sub-node | Tiltakstype | Nøkkelord |
|----------|-------------|-----------|
| lov:pbl§20-1-a-oppforing | oppføring av bygning | nybygg, bolig, hytte, fritidsbolig |
| lov:pbl§20-1-a-tilbygg | tilbygging, påbygging, underbygging | tilbygg, påbygg, underbygg, utvidelse |
| lov:pbl§20-1-a-konstruksjon | konstruksjon (ikke bygning) | konstruksjon, mur, gjerde, brygge |
| lov:pbl§20-1-a-anlegg | anlegg | anlegg, vei, parkering |
| lov:pbl§20-1-a-plassering | plassering (midlertidig oppstilling) | plassering, campingvogn, container |

**Implementasjon:**
1. Klassifiser 30 bokstav-a docs til sub-noder (keyword + LLM)
2. Oppdater `data/pbl_20_1_bokstav_mapping.yaml` med sub-labels
3. Utvid `inject_bokstav_subnodes()` til å støtte nivå-2 sub-noder
4. Rebuild og mål effekt

---

### Case 67 — videre strategi

Sub-node bokstav-oppdeling er implementert men løser ikke Case 67 alene.
somb-2022-6138 er på rank ~28 med 173 konkurrerende docs. Mulige
neste steg:

1. **Sterkere sub-node-kanal** — bruk sub-node som egen RRF-kanal
   (ikke bare boost/demotion) for å gi matched-docs separat rangering
2. **Gold doc review** — vurder om Case 67 gold docs er optimale
3. **Direkte keyword-boost** — "riving" i spørsmål → boost docs med
   "riv" i tittel/sammendrag uavhengig av sub-node

---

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
| byggsok/hypergraph_query.py | Søkemotor (vekter, RRF, Eckhoff-injeksjon, sub-node boost, tema-BM25) |
| scripts/build_hypergraph.py | Grafbygging (§-parsing, bokstav-subnoder, kantopprettelse) |
| scripts/eckhoff_judge.py | Evaluering (--set-baseline, limit=18) |
| tests/test_broad_benchmark.py | 103 cases med gold docs |
| results/eckhoff_baseline.json | Baseline for sammenligning |
| data/pbl_20_1_bokstav_mapping.yaml | §20-1 dokument→bokstav mapping (173 docs) |
| tasks/lessons.md | Lessons learned |
| CLAUDE.md | Prosjektkontekst og konvensjoner |
| TASKS.md | Oppgaveoversikt (inkl. DiBK langsiktig plan) |

## Avhengigheter

```bash
pip install PyStemmer rank_bm25  # Kreves for søkemotor
```
```
