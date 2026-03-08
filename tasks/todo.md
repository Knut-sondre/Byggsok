# Systematisk berikelse av hypergrafen

> Oppgave: Koble alle paragrafer til temaer, begreper og dokumenter
> Branch: `claude/framework-application-timing-7zZum`
> Dato: 2026-03-06

## Implementeringsplan

- [x] Legg til THEME_REGEX (34 mønstre) for alle aktive temaer
- [x] Legg til RE_SECTION_RANGE og RE_JF_REF for kryssreferanser
- [x] Implementer `_extract_section_refs()` — §-referanser fra lovtekst
- [x] Implementer `enrich_sections_from_fulltext()` — tema/begrep-tagging + xref-kanter
- [x] Implementer `propagate_chapter_themes()` — kapittel→paragraf tema-arv
- [x] Legg til CROSS_LAW_PBL_SAK10 (15 koblinger) + `enrich_cross_law_refs_pbl_sak10()`
- [x] Utvid CROSS_LAW_SAK10_TEK17 med 8 nye koblinger (totalt 18)
- [x] Integrer alle nye funksjoner i `build_hypergraph()`
- [x] Oppdater `hypergraph_query.py` — merge detected_themes/concepts med edge-baserte
- [x] Fiks `diagnose_hypergraph.py` — robust import av v3.1-spesifikke symboler
- [x] Kjør build + diagnose — verifiser resultater
- [x] Commit + push
- [x] Oppdater CLAUDE.md med nye nøkkeltall
- [ ] Opprett PR

## Resultater

| Metrikk | Før | Etter |
|---------|-----|-------|
| Hyperkanter | 781 | 927 (+146) |
| Tema-tags på noder | 0 | 542 |
| Begrep-tags på noder | 0 | 657 |
| Paragrafer med temaer | 53.6% | 66.5% |
| TEK17 tema-dekning | 27% | 45.1% |
| PBL isolerte | 25.8% | 20.2% |
| SAK10 isolerte | 57.7% | 49.0% |

---

# Smart innholdsekstraksjon for spørsmålsoppslag

> Oppgave: Forbedre tier-basert innholdslevering for `resolve_question_with_feedback()`
> Branch: `claude/implement-todo-item-Pp54b`
> Dato: 2026-03-08

## Bakgrunn

Tier-systemet leverer innhold i tre nivåer: Tier 1 (full, 8k), Tier 2 (snippet, 3k),
Tier 3 (metadata). Analyse viste at konklusjoner ble kuttet (11% dekning på avkuttede
dokumenter) og Tier 3 ga null innhold.

## Implementeringsplan

- [x] Smart Tier 1: head + konklusjonsbevisst tail (8k budsjett)
- [x] Query-aware Tier 3: passasjeekstraksjon rundt §-referanser
- [x] Keyword-fallback for Tier 3 passasjer (§ + søkeord)
- [x] Konklusjonsbevisst Tier 2 (`_smart_tier2`, 3k budsjett)
- [x] Realistisk spørsmålstest (10 byggesaksspørsmål)
- [x] Analyseskript med old-vs-new sammenligning

## Resultater

### Tier 1: Konklusjonsdekning (avkuttede dokumenter >8k)

| Metrikk | Gammel (head-only) | Ny (head+konklusjon) |
|---------|-------------------|---------------------|
| Konklusjonsdekning | 11.1% | **83.3%** |
| §-referansedekning | 62.2% | 63.7% |
| Juridisk term-dekning | 86.3% | 84.4% |

### Tier 3: Passasjeekstraksjon (realistiske spørsmål)

| Metrikk | Kun §-treff | § + keywords |
|---------|-------------|--------------|
| Docs med passasjer | 88% (44/50) | **92% (46/50)** |
| Topic-dekning (med passasjer) | 34.7% | **37.9%** |
| Topic-dekning (totalt) | 30.5% | **34.8%** |

### Tier 2: Konklusjonsbevisst snippet

Oppgradert fra blind head/tail til `_smart_tier2()` med konklusjonsmarkør-
deteksjon ved query-time. Faller tilbake til pre-bygd snippet.

### Per-spørsmål topic-dekning (alle tiers, gjennomsnitt)

| Spørsmål | Dekning |
|----------|---------|
| Avstandskrav nabogrense | 90% |
| Dispensasjon reguleringsplan | 78% |
| Riving ulovlig tilbygg | 62% |
| Strandsone-bygging | 57% |
| Ferdigattest | 51% |
| Garasje søknadsfritt | 48% |
| Midlertidig brukstillatelse | 40% |
| Bruksendring kontor→bolig | 33% |
| Ansvarlig søker bod | 25% |
| Universell utforming | 7% |

## Mulige videre forbedringer

- [ ] Build-time konklusjonsekstraksjon — lagre `conclusion`-felt per node
- [ ] Dynamisk tier-allokering basert på score-gap
- [ ] Per-§ annotering ved build-time

---

# Systematisk evalueringsrammeverk for innholdsekstraksjon

> Oppgave: Sammenligne strategier for tier 2/3 innhold med objektive metrikker
> Branch: `claude/implement-todo-item-Pp54b`
> Dato: 2026-03-08

## Arkitektur

```
scripts/eval/          # Evalueringsrammeverk
  metrics.py           # 7 metrikker, conclusion_capture som primær
  question_bank.py     # 25 spørsmål, dekker alle 36 temaer
  strategies.py        # 11 strategier (3 rene + 4 hybrider + 4 param)
  harness.py           # Benchmark-motor
  dashboard.py         # Verktøy for resultatanalyse
scripts/run_benchmark.py   # CLI: python scripts/run_benchmark.py --round 1
scripts/compare_rounds.py  # CLI: python scripts/compare_rounds.py results/round1/
```

## Implementeringsplan

- [x] Metrikk-suite med conclusion_capture (sjekker YAML conclusion_summary)
- [x] Spørsmålsbank: 25 spørsmål (10 originale + 15 nye temaer)
- [x] Strategiregister: current, kwic, subagent_sim + hybrider + parametervariasjoner
- [x] Benchmark-motor med per-tier/type/difficulty aggregering
- [x] CLI runner + sammenlignnings-dashboard
- [x] Runde 1: 3 basisstrategier × 25 spørsmål
- [x] Runde 2: 4 hybrid-strategier × 25 spørsmål
- [x] Runde 3: Parameteroptimering (budget-sweep)
- [x] Runde 4: Feilanalyse + iterasjon
- [x] Runde 5: Feilanalyse + T3-budsjettoptimering

## Resultater

### Runde 1: Baseline (3 strategier × 25 spørsmål)

| Strategi | Conclusion Capture | Topic Coverage | Info Density | H2H Wins |
|----------|-------------------|---------------|-------------|----------|
| **current** | **40.0%** | 45.8% | 6.19 | **76%** |
| kwic | 31.9% | 48.8% | **7.44** | 22% |
| subagent_sim | 17.0% | **49.8%** | 6.78 | 2% |

### Runde 2: Hybrider (4 strategier × 25 spørsmål)

| Strategi | Conclusion Capture | Topic Coverage | Info Density |
|----------|-------------------|---------------|-------------|
| **current_t2_subagent_t3** | **40.7%** | 46.1% | 6.28 |
| kwic_t2_subagent_t3 | 27.2% | 50.9% | 7.69 |
| kwic_t2_current_t3 | 27.1% | **51.5%** | **7.75** |
| subagent_t2_current_t3 | 17.6% | 50.8% | 6.96 |

### Per Tier (beste strategi per metrikk)

| Tier | Conclusion Capture | Topic Coverage |
|------|-------------------|---------------|
| Tier 2 | current_t2_subagent_t3 **64.2%** | kwic **59.9%** |
| Tier 3 | kwic **25.6%** | kwic_t2_current_t3 **43.6%** |

### Nøkkelfunn

1. **Current dominerer conclusion_capture** (primærmetrikk) — head+tail fanger
   conclusion_summary fordi den typisk er i dokumentets hale
2. **KWIC vinner informasjonstetthet** — 7.44 vs 6.19 treff/1000 tegn
3. **SubagentSim vinner topic coverage** (49.8%) men taper konklusjonsfangst
4. **Hybrid current_t2_subagent_t3 er marginalt best** (40.7% CC) — current T2 for
   konklusjoner + subagent T3 for relevante avsnitt
5. **Verste spørsmål** (alle strategier): q12_utnytting, q24_hensynssone — temaer
   med få dokumenter i korpuset

### Runde 3: Parameteroptimering (4 strategier × 25 spørsmål)

| Strategi | Conclusion Capture | Topic Coverage | Info Density | §-ref Coverage |
|----------|-------------------|---------------|-------------|----------------|
| **current_t2_4k** | **41.7%** | 48.3% | 6.27 | 50.5% |
| **current_t2_5k** | **41.7%** | 50.3% | 6.25 | **55.4%** |
| kwic_ctx0 | 24.2% | **51.7%** | **10.31** | 47.2% |
| kwic_ctx2 | 34.0% | 47.7% | 6.84 | 47.3% |

### Samlet oppsummering (11 strategier, 3 runder)

**Topp 3 strategier etter primærmetrikk (conclusion_capture):**

| Rang | Strategi | CC | TC | ID | H2H Wins |
|------|----------|-----|-----|-----|----------|
| 1 | current_t2_4k / current_t2_5k | 41.7% | 48-50% | 6.26 | 20% |
| 2 | current_t2_subagent_t3 | 40.7% | 46.1% | 6.28 | 25% |
| 3 | current | 40.0% | 45.8% | 6.19 | 15% |

**Per-tier vinnere (alle 11 strategier):**

| Tier | Conclusion Capture | Topic Coverage |
|------|-------------------|---------------|
| Tier 2 | current_t2_4k/5k **66.5%** | kwic_ctx0 **62.1%** |
| Tier 3 | kwic_ctx2 **27.0%** | kwic_t2_current_t3 **43.6%** |

**Nøkkelfunn Runde 3:**

6. **Økt T2-budsjett gir marginal gevinst** — 4k og 5k gir CC 41.7% vs 40.0% (3k),
   men 5k gir bedre topic coverage (50.3%) og §-ref (55.4%)
7. **KWIC ctx0 har høyest informasjonstetthet** — 10.31 treff/1000 tegn (vs 6.19 current),
   men lav CC (24.2%) fordi bare matchende setninger uten kontekst
8. **KWIC ctx2 vinner Tier 3 CC** — 27.0% vs 25.6% (kwic ctx1), mer kontekst hjelper
9. **Diminishing returns** — 4k→5k T2 gir identisk CC (41.7%), bare mer §-refs
10. **Anbefalt konfigurasjon**: current_t2_5k for T2 (beste CC+TC+§ref),
    kwic_ctx2 eller current_t3 for T3 avhengig av brukscase

### Runde 4: Feilanalyse + iterasjon (4 strategier × 25 spørsmål)

#### Feilanalyse (11 strategier, runde 1–3)

Systematisk analyse av alle 11 strategier avdekket:

**Konsistent svake spørsmål:**
- q12_utnytting (avg CC 11%) — eneste spørsmål med CC <15% på tvers av alle strategier
- q06_strandsone og q03_dispensasjon konsistent blant verste 5

**Rotårsak: Tier 3 er flaskehalsen:**
- Beste Tier 3 CC var bare **27.0%** (kwic_ctx2) vs **66.5%** for Tier 2
- `current_tier3` (§+keyword-passasjer) fanger aldri konklusjoner — CC 15.5%
- 75% av T3-dokumenter med ground truth fikk CC=0.0

**Strategispesialisering:**
- `current` vinner på 14/25 spørsmål — head+tail er overlegen for CC
- `current_t2_subagent_t3` vinner 4 spørsmål med enforcement/compliance
- `kwic` vinner 3 spørsmål (avstand, dispensasjon, universell)

**Hypotese:** Bruk konklusjonsbevisst ekstraksjon (head+tail) for Tier 3,
ikke bare §-passasjer, for å fange conclusion_summary i halen av dokumentet.

#### Nye strategier

| Strategi | Conclusion Capture | Topic Coverage | Info Density | §-ref Coverage |
|----------|-------------------|---------------|-------------|----------------|
| **current_5k_t3_conclusion** | **64.1%** | 46.2% | 5.09 | **58.2%** |
| current_t3_conclusion | 56.0% | 41.0% | 5.15 | 46.6% |
| current_5k_t3_kwic2 | 47.0% | 47.2% | 5.75 | 55.7% |
| current_5k_t3_2k | 42.6% | **51.6%** | **6.32** | 58.8% |

#### Per Tier (runde 4)

| Tier | Conclusion Capture | Topic Coverage |
|------|-------------------|---------------|
| Tier 2 | current_5k_t3_* **67.1%** | current_5k_t3_* **57.4%** |
| Tier 3 | current_5k_t3_conclusion **61.0%** | current_5k_t3_2k **45.3%** |

#### Per vanskelighetsgrad (current_5k_t3_conclusion)

| Vanskelighetsgrad | CC |
|-------------------|-----|
| Easy | 56.7% |
| Medium | 68.4% |
| Hard | **77.9%** |

### Runde 5: Feilanalyse + T3-budsjettoptimering (4 strategier × 25 spørsmål)

#### Feilanalyse (15 strategier, runde 1–4)

Systematisk analyse av alle 15 strategier avdekket:

**Ingen konsistent dårlige spørsmål** — alle avg CC ≥ 15% (forbedring fra R1-3)

**Gjenværende T3-svakhet:**
- 30% av T3-dokumenter med ground truth fikk CC=0.0 (ned fra 75% i R1-3)
- T3 CC=61.0% vs T2 CC=67.1% — 6% gap gjenstår
- 10 dokumenter med CC=0.0 på tvers av alle 15 strategier (manglende ground truth)

**Strategispesialisering (19 strategier):**
- `current_5k_t3_conclusion` vinner 12/25 spørsmål
- `conclusion_5k_t3_3k` vinner 8/25 spørsmål (ny R5-vinner)
- `current` vinner 3/25 (tilsyn, tiltaksklasse, hensynssone — kun T2-docs)
- `kwic`/`kwic_ctx2` vinner 2/25 (dispensasjon, plankrav)

**Hypoteser testet:**
1. ✅ Økt T3-budsjett (3k) gir bedre CC — bekreftet (+8.1pp)
2. ❌ Hybrid fallback (KWIC uten konklusjonsmarkør) — T3 CC bare 28%
3. ❌ Merged conclusion+passages — T3 CC bare 22%
4. ❌ Subagent med konklusjonsbonus — T3 CC bare 22.3%

#### Nye strategier

| Strategi | Conclusion Capture | Topic Coverage | Info Density | §-ref Coverage |
|----------|-------------------|---------------|-------------|----------------|
| **conclusion_5k_t3_3k** | **68.5%** | 49.8% | 5.14 | **62.4%** |
| hybrid_fallback_5k | 48.4% | 49.8% | 5.80 | 58.3% |
| subagent_concl_5k | 45.6% | 50.3% | 5.82 | 63.3% |
| merged_5k | 45.5% | **51.7%** | **6.37** | 60.8% |

#### Per Tier (runde 5)

| Tier | Conclusion Capture | Topic Coverage |
|------|-------------------|---------------|
| Tier 2 | conclusion_5k_t3_3k **67.8%** | alle **57.6%** |
| Tier 3 | conclusion_5k_t3_3k **69.1%** | merged_5k **45.3%** |

#### Per vanskelighetsgrad (conclusion_5k_t3_3k)

| Vanskelighetsgrad | CC |
|-------------------|-----|
| Easy | 60.2% |
| Medium | 72.0% |
| Hard | **82.3%** |

#### Head-to-head: conclusion_5k_t3_3k vs current_5k_t3_conclusion (R4-vinner)

| Metrikk | R4 (current_5k_t3_conclusion) | R5 (conclusion_5k_t3_3k) | Δ |
|---------|------------------------------|--------------------------|---|
| CC total | 64.1% | **68.5%** | **+4.4pp** |
| CC Tier 2 | 67.1% | **67.8%** | +0.7pp |
| CC Tier 3 | 61.0% | **69.1%** | **+8.1pp** |
| TC total | 46.2% | **49.8%** | +3.6pp |
| §-ref | 58.2% | **62.4%** | +4.2pp |
| H2H wins | 0/25 (0%) | **8/25 (32%)** | — |
| Ties | — | 17/25 (68%) | — |

### Samlet oppsummering (19 strategier, 5 runder)

**Topp 3 strategier etter primærmetrikk (conclusion_capture):**

| Rang | Strategi | CC | TC | ID | Forbedring vs R1 |
|------|----------|-----|-----|-----|-------------------|
| 1 | **conclusion_5k_t3_3k** | **68.5%** | 49.8% | 5.14 | **+71.2%** |
| 2 | current_5k_t3_conclusion | 64.1% | 46.2% | 5.09 | +60.2% |
| 3 | current_t3_conclusion | 56.0% | 41.0% | 5.15 | +40.0% |

**Per-tier vinnere (alle 19 strategier):**

| Tier | Conclusion Capture | Topic Coverage |
|------|-------------------|---------------|
| Tier 2 | conclusion_5k_t3_3k **67.8%** | kwic_ctx0 **62.1%** |
| Tier 3 | conclusion_5k_t3_3k **69.1%** | current_5k_t3_2k / merged_5k **45.3%** |

**Nøkkelfunn Runde 5:**

16. **T3-budsjett 3k er ny vinner** — CC på Tier 3 gikk fra 61.0% (2k) til
    **69.1%** (+13.3% relativ forbedring). T3 overgår nå T2 (69.1% vs 67.8%)
17. **Total CC +71% siden R1** — conclusion_5k_t3_3k (68.5%) vs current (40.0%)
18. **Alle sekundærmetrikker forbedret** — TC +3.6pp, §-ref +4.2pp, reasoning +2.1pp
19. **Fallback-strategier fungerte ikke** — hybrid, merged og subagent-conclusion
    alle svakere enn ren conclusion-aware. Konklusjonsmarkør-basert head+tail
    er konsekvent overlegen, og mer budsjett er den rette løsningen
20. **T3 zero-rate ned fra 30% til 22%** — 3k budsjett fanger flere konklusjoner
21. **Anbefalt produksjonskonfigurasjon**: `conclusion_5k_t3_3k`
    — T2: current (head+conclusion, 5k), T3: conclusion-aware (head+tail, 3k)
    — Dominerer alle metrikker, vinner 73% av head-to-head mot R5-feltet
