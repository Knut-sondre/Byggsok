# Semantisk Eckhoff-evaluering i eksperiment-loopen

## Problemstilling

Dagens benchmark måler kun **ID-recall** ("fant vi dokumentet?"), ikke
**innholds-relevans** ("hjelper dokumentet faktisk med å svare på spørsmålet
i tråd med Eckhoffs rettskildehierarki?"). Uten semantisk evaluering kan
loopen forbedre recall uten å forbedre svarkvalitet.

## Design: LLM-as-Judge med Eckhoff-rubrikk

### Evalueringssteg (nytt steg 5.5 i loopen)

```
1. diagnose_hypergraph.py  → mål baseline
2. Gjør én forbedring
3. build_hypergraph.py     → rebuild
4. diagnose_hypergraph.py  → mål delta
5. test_broad_benchmark.py → recall/rangering (strukturell)
 → 5.5 NYTT: eckhoff_judge.py → semantisk kvalitetsvurdering
6. Forbedret på BEGGE? → commit. Ellers → vurder/revert.
```

### Evalueringsmodell

En LLM (Claude Haiku — billig, rask) vurderer hvert benchmark-case:

**Input per case:**
- Spørsmålet
- Topp 5-8 returnerte dokumenter (tittel + snippet ~500 tegn)
- Lovtekst for klassifiserte §§

**Rubrikk (Eckhoff-basert):**

| Dimensjon | 0 | 1 | 2 | 3 |
|-----------|---|---|---|---|
| **Rettslig relevans** | Ingen treff svarer på spørsmålet | Tangerer temaet | Direkte relevant for ≥1 delspørsmål | Dekker kjernen i spørsmålet |
| **Eckhoff-bredde** | Bare én kildetype | 2 kildetyper | 3 kildetyper | 4+ kildetyper med reell substans |
| **Eckhoff-dybde** | Kun forvaltningspraksis | + lovtekst/forskrift | + forarbeider eller rettspraksis | Lovtekst + forarbeid + rettspraksis + forvaltning |
| **Argumentasjonsgrunnlag** | Ikke nok til å besvare | Kan gi delvis svar | Kan gi godt svar med forbehold | Tilstrekkelig for fullstendig juridisk vurdering |

**Output per case:** 4 scores (0-3) + kort begrunnelse
**Aggregert:** Snittpoeng per dimensjon + totalsnitt (0-3 skala)

### Token-budsjett per case

- Systemprompt + rubrikk: ~800 tokens
- Spørsmål: ~50 tokens
- Lovtekst (2-4 §§): ~500 tokens
- 5-8 dokumenter × ~200 tokens snippet: ~1200 tokens
- **Totalt input: ~2500 tokens per case**
- Output (scores + begrunnelse): ~300 tokens
- **19 cases × ~2800 tokens = ~53k tokens totalt** (~$0.05 med Haiku)

### Implementasjon

- [ ] **Steg 1:** Lag `scripts/eckhoff_judge.py`
  - Tar resultater fra `resolve_question_broad()` for alle 19 benchmark-cases
  - Sender hvert case til Claude Haiku med Eckhoff-rubrikken
  - Parser scores, beregner aggregerte metrikker
  - Output: JSON med per-case scores + totaler

- [ ] **Steg 2:** Legg til `eckhoff_semantic_score` som primærmetrikk
  - Ny rad i CLAUDE.md metrikk-tabell
  - Baseline-måling med nåværende graf

- [ ] **Steg 3:** Integrer i eksperiment-syklusen
  - Kjøres etter `test_broad_benchmark.py`
  - Forbedring krever at BÅDE recall OG semantisk score er stabil/bedre
  - Regresjon på semantisk score = revert selv om recall øker

## Ikke-mål (bevisst utelatt)
- Erstatte ID-basert recall (beholder som komplementær metrikk)
- NDCG/MRR (kan legges til senere, men Eckhoff-rubrikken gir mer juridisk innsikt)
- Evaluering av selve svaret (vi evaluerer kildegrunnlaget, ikke generert tekst)
