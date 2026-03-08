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
- [ ] Runde 4: Feilanalyse + iterasjon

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
