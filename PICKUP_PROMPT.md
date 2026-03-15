# Pickup-prompt: Søkeforbedring (Fase 3B, sesjon 8)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort

Hypergrafen har 1507 noder (627 dokumenter, 489 §§, 20 §20-1 sub-noder,
54 rettspraksis, 21 rundskriv, 8 forarbeider) og 928 hyperkanter.
Benchmarken har 103 cases med 325 gold docs (auditert 2026-03-15).
Alle Eckhoff-kilder er LLM-klassifisert med ratio decidendi §-koblinger.

### Fase 3B sesjon 7 — gjennomført 2026-03-15

§20-1 bokstav a sub-splitting implementert (Oppgave 3 fra forrige prompt):

| Komponent | Detaljer |
|-----------|---------|
| Nivå-2 sub-noder | 5 stk under lov:pbl§20-1-a: oppforing(7), konstruksjon(11), tilbygg(5), anlegg(4), plassering(3) |
| Mapping-format | `a:oppforing`, `a:tilbygg` etc. i `data/pbl_20_1_bokstav_mapping.yaml` |
| Build | `inject_bokstav_subnodes()` støtter nå nivå-2 via `a:sub` format |
| Query | Nivå-1 boost 1.25×/0.80× + nivå-2 boost 1.20×/0.85× (nested) |
| Effekt | eckhoff +0.003, breadth +0.005, recall stabil 0.986, ingen regresjoner |
| Keyword-lærdom | Brede keywords (bolig, fjøs) ga recall-regresjon. Smale doc-deriverte keywords er riktige — nivå-2 skal differensiere *innad i* bokstav a, ikke fange alt |

### Sub-node hierarki (§20-1)

```
lov:pbl§20-1 (173 docs)
├── lov:pbl§20-1-a (30 docs)
│   ├── a-oppforing (7) — bygning (bod, uthus, anneks, dome, sjøbod, mikrohus)
│   ├── a-konstruksjon (11) — gjerde, brygge, terrasse, levegg, mur, pergola
│   ├── a-tilbygg (5) — tilbygg/påbygg/underbygg, mesanin, innglassing
│   ├── a-anlegg (4) — vindkraftverk, klatresti
│   └── a-plassering (3) — rigg, lekter, birøkt
├── lov:pbl§20-1-b (3) — vesentlig endring
├── lov:pbl§20-1-c (3) — fasadeendring
├── lov:pbl§20-1-d (26) — bruksendring ✓
├── lov:pbl§20-1-e (2) — riving ← SVAK
├── lov:pbl§20-1-f (10) — installasjoner
├── lov:pbl§20-1-g (3) — oppdeling bruksenhet
├── lov:pbl§20-1-h (3) — innhegning
├── lov:pbl§20-1-i (1) — skilt/reklame ← KRITISK
├── lov:pbl§20-1-j (19) — midlertidige tiltak ✓
├── lov:pbl§20-1-k (4) — terrenginngrep
├── lov:pbl§20-1-l (6) — veg/parkering
├── lov:pbl§20-1-m (29) — eiendom/fradeling ✓
├── lov:pbl§20-1-n (1) — hovedombygging ← KRITISK
└── lov:pbl§20-1-gen (56) — generell søknadsplikt ✓
```

### Aktuelle metrikker

| Metrikk | Sesjon 5 | Sesjon 6 | Sesjon 7 (nå) |
|---------|----------|----------|---------------|
| recall | 0.986 | 0.986 | **0.986** |
| eckhoff_score | 0.613 | 0.619 | **0.618** |
| breadth | — | 0.748 | **0.752** |
| top5_diversity | — | 0.510 | **0.510** |
| mrr | — | 0.703 | **0.701** |
| Eckhoff snitt-dybde | 2.69 | 2.69 | **2.69** |
| §§ med ≥3 kildetyper | 49.9% | 49.9% | **49.9%** |
| Cases med recall < 1.0 | 4 | 4 | **4** |

### Gjenværende gap-cases

| Case | Recall | Seksjoner | Tema | Rotårsak |
|------|--------|-----------|------|----------|
| 67 | 0.500 | §20-1, §20-5 | søknadsplikt/riving | somb-2022-6138 rank ~28, bokstav e har bare 2 docs |
| 6 | 0.667 | §31-2, §31-4 | eksisterende bygg | lb-2020-19894 utenfor limit=18 |
| 47 | 0.667 | §12-4, §12-1 | plankonflikt | somb-2023-5332 displasert av rt-2000-1066 |
| 89 | 0.750 | §29-1, §23-1 | byggfeil/ansvar | prop-122 ikke i topp 25 |

Hovedbranch: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

## Oppgave: Fire forbedringsområder

Jobb gjennom dem i rekkefølge. Hvert eksperiment: baseline → ÉN endring → mål → commit/revert.

---

### 1. Forarbeider i BM25 — kontrollert fulltekst-indeksering

**Bakgrunn:** Forarbeider fulltekst i BM25 ga eckhoff +0.112 (enorm),
men MRR -0.148 pga bred vokabular-matching. Tema-berikelse (3× tema-ord)
ga +0.025 — mye tryggere men langt fra potensialet.

Forarbeider har strukturerte `conclusions` (11-90 kuraterte punkter per
dokument, totalt ~2965-20877 tegn) og `summary` (276-974 tegn). Disse
er allerede filtrert for juridisk relevans og mye smalere enn full body.

`_build_search_text_cache()` laster bare type `document` — forarbeider
(type `preparatory_work`) faller tilbake til `text_snippet` i BM25.

**Eksperiment-plan (test i rekkefølge):**

#### Eksperiment A: Conclusions-only i BM25
Legg bare `conclusions`-teksten inn i BM25. Allerede kuratert og spesifikk.
Endre `_ensure_bm25_index()` til å inkludere conclusions for preparatory_work.

#### Eksperiment B: Summary + conclusions i BM25
Legg `summary` + `conclusions` inn i BM25 (maks ~500 tegn per felt).

#### Eksperiment C: Oppdeling av forarbeider per PBL-kapittel
Splitt hvert forarbeid i separate tekster per kapittel/tema.
Da vil BM25 matche riktig tekst-node mot riktig søk.

---

### 2. Systematisk gold doc refresh (Fase 3A)

**Prioriter cases med eckhoff < 0.40 og recall = 1.0** — disse har
gode søkeresultater men smalt gold doc-utvalg.

---

### 3. §20-1 Eckhoff-dybde — koble flere kildetyper

**Bakgrunn:** §20-1 har 173 docs men ~90% er KDD (forvaltningspraksis).
Eckhoff-dybde for §20-1 er estimert ~2.4 — *under* systemsnittet (2.69).
Flere kildetyper bør kobles for å gi brukeren bredere juridisk grunnlag.

**Status per kildetype koblet til §20-1:**
- KDD (forvaltningspraksis): 156 docs ✅ Sterk
- Rettspraksis: 8 docs ⚠️ Svak (HR/LG/Rt)
- Forarbeider: 5 docs ⚠️ Svak
- Rundskriv: 4 docs ⚠️ Svak
- Lovtekst/forskrift: 0 (koblet via kap, ikke direkte) ❌

**Eksperiment-plan:**

#### A: Klassifiser rettspraksis til bokstav
8 rettspraksis er koblet til §20-1 men kun 5 er bokstav-klassifisert
(3 er `gen`). Parse tekst og tildel riktig bokstav for bedre sub-node
matching.

#### B: Klassifiser rundskriv til bokstav
4 rundskriv er koblet men bare 2 har bokstav. H-1/10 (byggesaksdelen)
og H-20/95 (samlerundskriv) dekker sannsynligvis flere bokstaver —
parse tekst og opprett koblinger.

#### C: Parse rettspraksis-tekst for §20-1-refs
54 rettspraksis finnes i systemet. Parse body-tekst for eksplisitte
referanser til §20-1 (og underbokstaver). Forvent 4+ nye koblinger
utover de 8 som allerede er indeksert.

#### D: Styrk svake bokstaver (e, i, n)
Bokstav e (riving) har bare 2 docs, i (skilt) har 1, n (hovedombygging)
har 1. Søk i KDD-korpuset etter docs som burde vært klassifisert hit
men som mangler i mapping. Case 67 (riving) blokkeres direkte av at
bokstav e er for svak.

---

### 4. Case 67 — direkte angrep på rivings-gapet

**Status:** somb-2022-6138 (riving av garasje) er korrekt koblet til
bokstav e, men rank ~28 blant 173 konkurrerende §20-1 docs.

**Mulige tiltak (test én om gangen):**
1. **Styrk bokstav e** med flere docs (fra oppgave 3D over)
2. **Sterkere sub-node-kanal** — bruk sub-node som egen RRF-kanal
   (ikke bare boost/demotion) for å gi matched-docs separat rangering
3. **Keyword-title-boost** — "riving" i spørsmål → boost docs med
   "riv" i tittel/sammendrag uavhengig av sub-node
4. **Gold doc review** — vurder om Case 67 gold docs er optimale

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
| byggsok/hypergraph_query.py | Søkemotor (vekter, RRF, Eckhoff-injeksjon, sub-node boost nivå 1+2, tema-BM25) |
| scripts/build_hypergraph.py | Grafbygging (§-parsing, bokstav-subnoder nivå 1+2, kantopprettelse) |
| scripts/eckhoff_judge.py | Evaluering (--set-baseline, limit=18) |
| tests/test_broad_benchmark.py | 103 cases med gold docs |
| results/eckhoff_baseline.json | Baseline for sammenligning |
| data/pbl_20_1_bokstav_mapping.yaml | §20-1 dokument→bokstav mapping (173 docs, a:sub format) |
| tasks/lessons.md | Lessons learned |
| CLAUDE.md | Prosjektkontekst og konvensjoner |
| TASKS.md | Oppgaveoversikt (inkl. DiBK langsiktig plan) |

## Avhengigheter

```bash
pip install PyStemmer rank_bm25  # Kreves for søkemotor
```
```
