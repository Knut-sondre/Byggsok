# Pickup-prompt: Søkeforbedring (Fase 3B, sesjon 10)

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

### Fase 3B sesjon 9 — gjennomført 2026-03-15

**Tre oppgaver gjennomført:**

1. **Gold doc refresh** — Lagt til ot-prp-45-2007-2008 som gold doc for
   case 11 og 41 (forarbeider for byggesaksdelen). Committed separat.

2. **Gap-cases 6, 47** — Analysert og akseptert som strukturelle gap:
   - Case 6: lb-2020-19894 rank >30 (strukturelt, svært mange §31-docs)
   - Case 47: somb-2023-5332 rank 19 (displasert av rt-2000-1066)

3. **Forarbeider per-kapittel splitting (Eksperiment 1C)** ✅ COMMITTED
   - Ot.prp. 45 splittes i 14 kapittel-sub-docs i BM25-indeksen
   - Fiks: filter-betingelse matchet aldri (`"byggesak"` → `"ot-prp-45"`)
   - Chapter precision: 67% (8/12 queries matcher riktig kapittel)
   - 10 av 11 queries forbedret BM25-rank vs uten splitting
   - eckhoff +0.016, recall -0.006, broad recall 93% (uendret)

**Nøkkelinnsikt sesjon 9:**
- Forarbeider-splitting gir *mer relevant* forarbeider-innhold per query
- Viktig å verifisere at filter-betingelser faktisk matcher noe
- Ot-prp-32 (plandelen) splitting gir strandsone-regresjon — kun ot-prp-45

### Aktuelle metrikker

| Metrikk | Sesjon 7 | Sesjon 8 | Sesjon 9 (nå) |
|---------|----------|----------|---------------|
| recall | 0.986 | 0.992 | **0.987** |
| eckhoff_score | 0.618 | 0.659 | **0.671** |
| breadth | 0.752 | 0.791 | **0.786** |
| mrr | 0.701 | 0.668 | **0.711** |
| Eckhoff snitt-dybde | 2.69 | 2.69 | **2.69** |
| §§ med ≥3 kildetyper | 49.9% | 49.9% | **49.9%** |

### Gjenværende gap-cases

| Case | Recall | Seksjoner | Tema | Rotårsak |
|------|--------|-----------|------|----------|
| 67 | 0.500 | §20-1, §20-5 | søknadsplikt/riving | somb-2022-6138 rank ~35, strukturelt |
| 6 | 0.667 | §31-2, §31-4 | eksisterende bygg | lb-2020-19894 rank >30, strukturelt |
| 47 | 0.667 | §12-4, §12-1 | plankonflikt | somb-2023-5332 rank 19, akseptert |

Hovedbranch: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

## Oppgave: Neste forbedringsområder

Jobb gjennom dem i rekkefølge. Hvert eksperiment: baseline → ÉN endring → mål → commit/revert.

---

### 1. Rettspraksis §-parsing (Fase 2 fra Autoresearch)

**Bakgrunn:** 54 rettspraksis-dokumenter har tekst med §-referanser, men
bare 58 §§ har rettspraksis-koblinger. §-parsing av dommenes tekst kan
øke dekningen til 100+ §§.

**Metode:**
1. Les `conclusions`-feltet i rettspraksis-markdown-filer
2. Parse §-referanser (f.eks. "§ 29-4", "§ 20-1 bokstav a")
3. Opprett nye `related`-refs i YAML-frontmatter
4. Rebuild hypergraf og mål Eckhoff-dybde-endring

**Mål:** eckhoff_avg_depth fra 2.69 → ≥2.8, §§ med ≥3 kildetyper fra 49.9% → ≥52%

---

### 2. Forarbeider §-parsing (utover kapittel-nivå)

**Bakgrunn:** 7 forarbeider er koblet på kapittelnivå via kapittel-ekspansjon.
Men conclusions-teksten nevner spesifikke §§ som kan gi mer presise kanter.

**Metode:**
- Parse §-refs i conclusions og lag direkte §-kanter
- Forskjell fra splitting: dette endrer *hypergraf-kanter*, ikke BM25-indeks

---

### 3. Ot-prp-32 splitting (forsiktig)

**Bakgrunn:** Ot-prp-32 (plandelen) har 90 conclusions og 18 kapitler.
Splitting ga strandsone-regresjon i sesjon 8. Analysér HVORFOR og
prøv mer forsiktig splitting (f.eks. bare kapitler >5 conclusions).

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
| byggsok/hypergraph_query.py | Søkemotor (vekter, RRF, Eckhoff-injeksjon, sub-node boost, conclusions-BM25, kapittel-splitting) |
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
