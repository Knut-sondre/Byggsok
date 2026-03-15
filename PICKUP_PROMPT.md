# Pickup-prompt: Søkeforbedring (Fase 3B, sesjon 9)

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

### Fase 3B sesjon 8 — gjennomført 2026-03-15

Tre eksperiment-serier gjennomført:

| Eksperiment | Endring | Resultat |
|-------------|---------|----------|
| 1A: Forarbeider conclusions i BM25 | Leser `conclusions`-felt fra forarbeider-frontmatter, inkluderer i BM25-indeks | **eckhoff +0.041**, recall +0.006, breadth +0.036 ✅ COMMITTED |
| 1B: Summary + conclusions i BM25 | Legger til `summary` i tillegg | Nøytralt — ingen forbedring over conclusions-only. Revertert |
| 1B+: All Eckhoff conclusions i BM25 | Utvider til rettspraksis + rundskriv | Nøytralt med recall -0.006. Revertert — bare forarbeider-conclusions gir gevinst |
| 3A: Rettspraksis reklassifisering | hr-2010-412-a: gen→d, hr-2020-1353-a: gen→k | Nøytralt (eckhoff -0.004, recall +0.003). Committed (korrektere) |
| 3D+n: Legge til n for kdd-2012-12-1270-3 | Mapping: [a:oppforing, d] → [a:oppforing, d, n] | Inkludert i mapping-commit |
| 3D-e: Bokstav e styrking | Søkte etter riving-docs i KDD-korpus | Ingen kandidater kvalifiserte — de handler om §31 (pålegg), §19 (dispensasjon), ikke §20-1 |
| 4: Case 67 — keyword-title-boost | Additivt bonus for keyword→tittel-match | eckhoff -0.010, recall -0.007. Revertert |
| 4: Case 67 — sterkere sub-node boost | 1.25→1.40 boost, 0.80→0.75 demotion | Recall -0.008. Revertert |
| 4: Case 67 — sub-node som RRF-kanal | Dedikert kanal for bokstav-matchede docs | Ingen bedring for case 67. Revertert |

**Nøkkelinnsikt sesjon 8:**
- Forarbeider-conclusions i BM25 er den største enkeltforbedringen denne sesjonen (+0.041 eckhoff)
- Case 67 (riving) er et strukturelt problem: somb-2022-6138 er rank ~35 blant 173 §20-1 docs
  fordi den er koblet til mange enforcement-§§ (§32-8 etc.) som diluterer graf-score
- Bokstav e har bare 2 docs, og det finnes ingen KDD-docs som handler om riving under §20-1
- Sub-node boosting (1.25×) + demotion (0.80×) er allerede nær-optimal; sterkere verdier gir regresjon
- Rettspraksis/rundskriv conclusions i BM25 gir ikke forbedring — bare forarbeider

### Aktuelle metrikker

| Metrikk | Sesjon 6 | Sesjon 7 | Sesjon 8 (nå) |
|---------|----------|----------|---------------|
| recall | 0.986 | 0.986 | **0.992** |
| eckhoff_score | 0.619 | 0.618 | **0.659** |
| breadth | 0.748 | 0.752 | **0.791** |
| mrr | — | 0.701 | **0.668** |
| Eckhoff snitt-dybde | 2.69 | 2.69 | **2.69** |
| §§ med ≥3 kildetyper | 49.9% | 49.9% | **49.9%** |

### Gjenværende gap-cases

| Case | Recall | Seksjoner | Tema | Rotårsak |
|------|--------|-----------|------|----------|
| 67 | 0.500 | §20-1, §20-5 | søknadsplikt/riving | somb-2022-6138 rank ~35, strukturelt problem — svært mange §20-1 docs, enforcement-§§ diluterer |
| 6 | 0.667 | §31-2, §31-4 | eksisterende bygg | lb-2020-19894 utenfor limit=18 |
| 47 | 0.667 | §12-4, §12-1 | plankonflikt | somb-2023-5332 displasert av rt-2000-1066 |
| 89 | 0.750 | §29-1, §23-1 | byggfeil/ansvar | prop-122 ikke i topp 25 |

Hovedbranch: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

## Oppgave: Tre forbedringsområder

Jobb gjennom dem i rekkefølge. Hvert eksperiment: baseline → ÉN endring → mål → commit/revert.

---

### 1. Systematisk gold doc refresh (Fase 3A)

**Bakgrunn:** Benchmarken har 103 cases. Mange ble laget tidlig da grafen
var svakere. Nå som søket finner flere Eckhoff-kilder (rettspraksis,
forarbeider, rundskriv), bør gold docs oppdateres.

**Prioriter cases med eckhoff < 0.40 og recall = 1.0** — disse har
gode søkeresultater men smalt gold doc-utvalg.

**Metode:**
1. Kjør `python scripts/eckhoff_judge.py` og identifiser cases med eckhoff < 0.40
2. For hver: se hva søket faktisk returnerer
3. Vurder: Er noen nye topp-resultater bedre gold docs enn eksisterende?
4. Oppdater `tests/test_broad_benchmark.py` med bedre gold docs
5. **VIKTIG:** Commit gold doc-endringer SEPARAT fra søkeendringer

---

### 2. Case 6, 47, 89 — andre gap-cases

**Case 6 (§31-2, §31-4, eksisterende bygg):**
lb-2020-19894 (Drammensveien 41, hovedombygging) er utenfor limit=18.
- Mulighet: se om limit-økning for spesifikke §-kombisjoner hjelper
- Eller: vurder om gold doc bør byttes

**Case 47 (§12-4, §12-1, plankonflikt):**
somb-2023-5332 displasert av rt-2000-1066.
- Vurder om rt-2000-1066 er en bedre gold doc (rettspraksis > sivilombudet)
- Eller: finn måte å booste displasert doc

**Case 89 (§29-1, §23-1, byggfeil/ansvar):**
prop-122 ikke i topp 25.
- Forarbeider-conclusions i BM25 burde ha hjulpet — sjekk om det faktisk ga bedring

---

### 3. Forarbeider per-kapittel splitting (Eksperiment 1C)

**Bakgrunn:** Forarbeider er store dokumenter (Ot.prp. 45 dekker hele PBL).
I BM25 matcher de bredt. Splitting per PBL-kapittel ville gi smalere,
mer presise BM25-noder.

**Metode:**
- Bruk `conclusions`-feltets §-referanser til å dele opp forarbeider
- Hvert forarbeid → N sub-dokumenter (ett per kapittel/tema)
- Implementer i `_ensure_bm25_index()` som virtuelle sub-dokumenter

**Risiko:** Kan fragmentere forarbeider for mye. Test nøye.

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
| byggsok/hypergraph_query.py | Søkemotor (vekter, RRF, Eckhoff-injeksjon, sub-node boost, conclusions-BM25) |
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
