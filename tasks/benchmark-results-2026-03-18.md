# Benchmark-resultater etter dynamisk klassifisering — 2026-03-18

## 1. Broad Benchmark (103 cases, 5 metoder)

| Metode | Recall | P@5 | Snitt Rank | Snitt # res | Snitt tokens |
|--------|--------|-----|------------|-------------|-------------|
| A: Grep | 65% | 7% | 42.5 | 323.5 | 238 628k |
| B: SmartGrep | 65% | 8% | 39.4 | 348.1 | 256 684k |
| C: Ranked | **72%** | 28% | 2.9 | 19.6 | 14 069k |
| D: Feedback | 65% | 28% | 2.8 | 14.2 | 10 283k |
| E: Broad | 64% | **32%** | **1.6** | 16.9 | 10 378k |

**Nøkkelfunn:**
- Ranked har best recall (72%)
- Broad har best P@5 (32%) og best ranking (1.6)
- Broad er mest token-effektiv av klassifiseringsmetodene
- Grep/SmartGrep er ~25x dyrere i tokens med dårligere presisjon

## 2. Eckhoff-diagnostikk

| Metrikk | Baseline (CLAUDE.md) | Nåværende | Endring |
|---------|---------------------|-----------|---------|
| Snitt Eckhoff-dybde | 3.52 | 3.46 | -0.06 |
| §§ med ≥3 kildetyper | 66.5% | 65.4% | -1.1pp |
| Isolerte §§ | — | 48 (9.8%) | — |
| Godt dekket (6+ kanter) | — | 240 (49%) | — |

Dekning per kildetype:
- veiledning: 376 §§
- forvaltningspraksis: 304 §§
- forskriftstekst: 275 §§
- lovtekst: 265 §§
- forarbeid: 265 §§
- rundskriv: 124 §§
- rettspraksis: 82 §§

## 3. Bokstav-presisjon (6 cases)

| Strategi | Snitt recall | Snitt rang | Vinnere |
|----------|-------------|------------|---------|
| Bred (hele §) | 33% | 12.7 | 2 |
| **Presis (bokstav)** | **46%** | **4.8** | **4** |
| Presis + Parent-fallback | 46% | 4.8 | 0 |

**Konklusjon:** Presis bokstav-klassifisering gir +13pp recall og 2.6x
bedre ranking. Parent-fallback tilfører kun støy.

## 4. Methodology Comparison (10 gold-standard cases)

| Metode | Snitt Recall | Snitt P@5 | Snitt Rank |
|--------|-------------|-----------|------------|
| Grep | 72% | 2% | 67.3 |
| Klassifisering | 77% | 33% | 4.1 |
| **Kombinert** | **82%** | **30%** | **2.2** |

## 5. Feedback Loop (10 cases)

| Metode | Snitt Recall | Snitt P@5 | Snitt Rank |
|--------|-------------|-----------|------------|
| Kombinert | 82% | 30% | 2.2 |
| Feedback | 72% | 28% | 2.3 |

## 6. Search Integration: 17/17 OK

## Sammenligning mot mål

| Metrikk | Baseline | Nåværende | Mål | Status |
|---------|----------|-----------|-----|--------|
| eckhoff_avg_depth | 3.52 | 3.46 | ≥4.0 | Under baseline |
| eckhoff_3plus_pct | 66.5% | 65.4% | ≥75% | Under baseline |
| broad_recall (103 cases) | — | 64% (Broad) / 72% (Ranked) | ≥80% | Under mål |
| ranked_recall (103 cases) | — | 72% | ≥85% | Under mål |

## Analyse

1. **Dynamisk bokstav-klassifisering virker** — +13pp recall og 2.6x bedre
   ranking i bokstav-casene
2. **Eckhoff-dybden marginalt ned** — trolig pga slettede veiledningsfiler
3. **Ranked er best på recall** (72%), men Broad vinner på presisjon (P@5=32%)
   og ranking (1.6)
4. De 57 nye praktiske casene og 25 kapittel-casene er vanskeligere enn de
   opprinnelige 20 casene, noe som forklarer lavere recall-tall
