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
Benchmarken har 103 cases med 334 gold docs (oppdatert 2026-03-15).
Alle Eckhoff-kilder er LLM-klassifisert med ratio decidendi §-koblinger.

### Fase 3B sesjon 9 — gjennomført 2026-03-15

To ting gjort:

| Eksperiment | Endring | Resultat |
|-------------|---------|----------|
| Gold doc refresh | Lagt til forarbeider som gold docs i 8 cases (21,23,25,38,40,71,78,96) | MRR +0.042, breadth +0.005, eckhoff nøytralt ✅ COMMITTED |
| Forarbeider-ekstraksjonstest | Sammenlignet 3 strategier (B: §-passasjer, C: conclusions-mapping, current: head+tail) | Se resultater under |

**Testresultater (26 case-doc par med forarbeider):**

| Metrikk | Current (head+tail) | B (§-passasjer) | C (conclusions) |
|---------|---------------------|------------------|-----------------|
| §-treff totalt | 30 | **92** | 79 |
| Tegn totalt | 78 234 | 48 702 | **15 511** |
| Signal-tetthet (§-treff/kT) | 0.38 | 1.89 | **5.09** |
| Cases bedre enn current | — | **22/26** | 20/26 |

**Konklusjon:** Current (head+tail) taper i ALLE 26 cases. B og C er komplementære:
- **B** gir flest §-treff (best for tier 1/2 visning)
- **C** gir høyest signal-tetthet (best for BM25 matching, tier 3)

Testscript: `tests/test_forarbeider_extraction.py`

### Aktuelle metrikker

| Metrikk | Sesjon 7 | Sesjon 8 | Sesjon 9 (nå) |
|---------|----------|----------|---------------|
| recall | 0.986 | 0.992 | **0.992** |
| eckhoff_score | 0.618 | 0.659 | **0.657** |
| breadth | 0.752 | 0.791 | **0.789** |
| mrr | 0.701 | 0.668 | **0.711** |
| Eckhoff snitt-dybde | 2.69 | 2.69 | **2.69** |
| §§ med ≥3 kildetyper | 49.9% | 49.9% | **49.9%** |

### Gjenværende gap-cases

| Case | Recall | Seksjoner | Tema | Rotårsak |
|------|--------|-----------|------|----------|
| 67 | 0.500 | §20-1, §20-5 | søknadsplikt/riving | Strukturelt — enforcement-§§ diluterer |
| 6 | 0.667 | §31-2, §31-4 | eksisterende bygg | lb-2020-19894 utenfor limit=18 |
| 47 | 0.667 | §12-4, §12-1 | plankonflikt | somb-2023-5332 displasert av rt-2000-1066 |
| 89 | 0.750 | §29-1, §23-1 | byggfeil/ansvar | prop-122 ikke i topp 25 |

Hovedbranch: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

## Oppgave: §-aware forarbeider-ekstraksjon (B+C)

Implementer §-segmentert ekstraksjon for forarbeider i hypergraph_query.py.
Kjør testene og mål effekt. Hvert eksperiment: baseline → ÉN endring → mål → commit/revert.

---

### Eksperiment 1: §-aware tier 1/2 for forarbeider (Strategi B)

**Hva:** Når et forarbeid vises i tier 1 eller tier 2, bruk §-passasjer
i stedet for head+tail. Faller tilbake til head+tail hvis ingen §-treff.

**Hvor:** `_smart_tier1()` og `_smart_tier2()` i `hypergraph_query.py`
(linje ~888-959). Disse er statiske metoder som ikke vet hvilke §§
brukeren spurte om. Endre `enrich_with_full_content()` (linje ~1085)
til å sende query-sections videre til tier 1/2 for forarbeider.

**Forventet effekt:** Brukeren ser juridisk relevant tekst om *spesifikke §§*
i stedet for generell innledning. Endrer ikke søkerangering — bare visning.

**Viktig:** Denne endringen påvirker IKKE benchmark-metrikker direkte
(recall, eckhoff osv.), siden den bare endrer hva som vises — ikke
hva som finnes. Verifiser med `tests/test_forarbeider_extraction.py`
at §-treff øker i faktisk utdata.

---

### Eksperiment 2: Conclusions-mapping for tier 3 (Strategi C)

**Hva:** For tier 3, i stedet for `_extract_relevant_passages()` med
400-tegns kontekstvindu, returner kun YAML-conclusions som matcher §§.

**Hvor:** `enrich_with_full_content()` tier 3-blokken (linje ~1115+).
For `preparatory_work`-noder, les conclusions fra frontmatter og
filtrer på query-sections.

**Forventet effekt:** Tier 3 viser kuraterte juridiske funn (5× høyere
signal-tetthet) i stedet for tilfeldige tekstpassasjer.

---

### Eksperiment 3: Gap-cases 6, 47, 89

Etter B+C-implementering, se om gap-cases er forbedret.
Spesielt case 89 (prop-122 ikke i topp 25) — sjekk om bedre
forarbeider-ekstraksjon har effekt.

---

### Eksperiment-syklus

For HVERT eksperiment:

1. `python scripts/eckhoff_judge.py --set-baseline`
2. Gjør ÉN endring
3. `python scripts/eckhoff_judge.py`
4. `python tests/test_forarbeider_extraction.py` (for B/C)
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
| tests/test_forarbeider_extraction.py | Sammenligning av ekstraksjonsstrategier (B vs C vs current) |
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
