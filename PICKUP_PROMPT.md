# Pickup-prompt: Søkeforbedringsloop (Fase 3B, sesjon 3)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort

Hypergrafen har 1487 noder (627 dokumenter, 489 §§, 54 rettspraksis,
21 rundskriv, 8 forarbeider) og 928 hyperkanter. Benchmarken har
103 cases med 325 gold docs (auditert 2026-03-14). Alle Eckhoff-kilder
er LLM-klassifisert med ratio decidendi §-koblinger.

### Fase 3B sesjon 1 — gjennomført 2026-03-14

6 eksperimenter kjørt, 3 beholdt, 3 revertert.

### Fase 3B sesjon 2 — gjennomført 2026-03-14

7 eksperimenter kjørt, 4 beholdt, 3 revertert:

| # | Eksperiment | Resultat | Beslutning |
|---|-------------|----------|------------|
| 7 | Rettspraksis §-audit (lb-2009-6346, rt-2002-209) | recall -0.002 | REVERTERT |
| 8 | Case 67 gold doc review | Fase 3A kandidat | SKIPPET |
| 9 | Multi-section overlap bonus (+15% per §) | eckhoff +0.011, case 16: 0.80→1.00 | BEHOLDT |
| 10 | Økt multi-section bonus (15%→25%) | recall -0.006 | REVERTERT |
| 11 | Økt multi-section bonus (15%→25%) v2 | recall -0.006 | REVERTERT |
| 12 | Forarbeider Eckhoff-boost (0.010→0.012) | eckhoff +0.013, recall stabilt | BEHOLDT |
| 13 | Rundskriv Eckhoff-boost (0.005→0.008) | eckhoff +0.016, case 8: 0.75→1.00 | BEHOLDT |

### Aktuelle metrikker

| Metrikk | Før sesjon 1 | Etter sesjon 1 | Etter sesjon 2 | Endring s2 |
|---------|-------------|----------------|----------------|------------|
| recall | 0.967 | 0.976 | 0.976 | +0.000 |
| eckhoff_score | ~0.486 | 0.489 | 0.528 | +0.039 |
| Cases med recall < 1.0 | 10 | 7 | 5 | -2 |

Hovedbranch: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

## Oppgave: Søkeforbedringsloop (Fase 3B, sesjon 3)

Fortsett eksperimentene for å forbedre søkemotoren.
Mål: øke recall og eckhoff_score uten å endre gold docs.

### Kjente gap (5 cases med recall < 1.0)

| Case | Recall | Seksjoner | Tema | Rotårsak |
|------|--------|-----------|------|----------|
| 67 | 0.00 | §20-1, §20-5 | søknadsplikt | Fase 3A kandidat: gold docs koblet til §21-2/§21-4, ikke §20-1/§20-5 |
| 6 | 0.67 | §31-2, §31-4 | eksisterende byggverk | lb-2020-19894 ved rank 17 (outside limit=15) |
| 15 | 0.75 | §1-8, §19-2 | dispensasjon/strandsone | ot-prp-32 ved rank 18 (outside limit=15) |
| 58 | 0.75 | §12-4, §13-1 | reguleringsplan | kdd-2022-22-6460-3 rank 26, somb-2023-5332 rank 21 |
| 4 | 0.86 | §1-8, §19-1, §19-2 | strandsone/dispensasjon | ot-prp-32 ved rank 18 (outside limit=15) |

### Viktige funn fra sesjon 2

1. **Multi-section overlap bonus (15%) er stabil og effektiv.** Docs i
   BEGGE queried sections får ×1.15 bonus. Hjelper spesielt brede §§
   (§29-4+§19-2). Økning til 25% gir recall-regresjon.

2. **Eckhoff-booster fungerer godt for source-diversity.** Økning fra
   preparatory_work 0.010→0.012 og circular 0.005→0.008 ga +0.039
   eckhoff_score. Recall er stabilt (±0.001 støy).

3. **h-8-15 (rundskriv) for case 8 er løst.** Circular boost 0.005→0.008
   flyttet h-8-15 fra rank 16 til rank 12. Case 8: 0.75→1.00.

4. **Cases 6, 15, 4: gold docs ved rank 17-18 — nær men utenfor limit=15.**
   Eckhoff_judge bruker limit=15 konservativt. Alle gold docs for disse
   casene ER i top-18 (brukerne ser dem). For recall-forbedring i judge
   trenger vi å løfte dem inn i top 15.

5. **Case 58: gold docs ved rank 21-26.** Dypere problem. kdd-2022-22-6460-3
   har graph rank 1 men RRF-score er lav pga. konkurranse fra andre kanaler.
   somb-2023-5332 er ikke koblet til §13-1 (bare §12-4).

6. **Rettspraksis §-koblinger er risikofylte.** Ekspansjon av rettspraksis
   §-koblinger ga recall-regresjon (-0.002) i sesjon 2 mot i sesjon 1 der
   presise koblinger ga +recall. Vær kritisk — sjekk om kobling er
   ratio decidendi, ikke bare saksomtale.

### Prioriterte eksperimenter for sesjon 3

#### Eksperiment 14: Case 6 — lb-2020-19894 ved rank 17

lb-2020-19894 er koblet til §31-2 + §20-1 (ikke §31-4).
For å hjelpe dette til rank 15, kan vi prøve:
- Sjekk om lb-2020-19894 nevner §31-4 i tekst (er det ratio decidendi?)
- Alternativt: øk court_ruling boost litt (0.012→0.013) for å se om
  lagmannsrett-dommer generelt klatrer

#### Eksperiment 15: Case 67 — Fase 3A gold doc refresh

somb-2022-6138 er koblet til §20-1 (og mange andre §§) men er ved rank
134 av 237 for §20-1. kdd-2022-22-6460-4 er koblet til §21-2/§21-4.
For en ekte Fase 3A: finn bedre gold docs for "riving av garasje uten søknad".
Bruk resolve_question_broad() for å finne mer presise kandidater.

Spørsmål: Er det docs koblet DIREKTE til §20-5 (unntak fra søknadsplikt)
som omhandler riving?

#### Eksperiment 16: Kryssreferanse-ekspansjon i build_hypergraph.py

53 §§ har `jf. §`-referanser i lovtekst. Legg til edges av type `relatert`
mellom kryss-refererte §§ i hypergraph.json, og ekspander søket for en §
til å inkludere docs fra §§ som den refererer til via `jf. §`.

Merk: §21-7 refererer §13-1 og §19-1. Disse er relevante for case 58 og 4.

#### Eksperiment 17: somb-2023-5332 — legg til §13-1 kobling?

somb-2023-5332 er om "dispensasjon fra eldre reguleringsplaner" (Trondheim).
Spørsmål: Involverer dette midlertidig forbud mot tiltak (§13-1)?
Les dokumentet — er §13-1 ratio decidendi for Ombudets uttalelse?
Hvis ja: legg til §13-1 i related-felt og rebuild.

### Eksperiment-syklus

For HVERT eksperiment:

1. **Sett baseline FØR endring:**
   ```bash
   python scripts/eckhoff_judge.py --set-baseline
   ```

2. **Gjør ÉN endring** (vekter, scoring, kanter, eller grafbygging)

3. **Rebuild om nødvendig:**
   ```bash
   python scripts/build_hypergraph.py
   ```

4. **Mål delta:**
   ```bash
   python scripts/eckhoff_judge.py
   ```

5. **Beslutning:**
   - Forbedring → commit endringen
   - Regresjon → revert endringen
   - Nøytralt → vurder om det gir bedre Eckhoff-bredde

6. **Sett ny baseline etter commit:**
   ```bash
   python scripts/eckhoff_judge.py --set-baseline
   ```

### Regler

1. **ÉN endring per eksperiment.** Aldri endre to ting samtidig.
2. **Aldri endre gold docs.** Dette er Fase 3B (søkeoptimalisering),
   ikke Fase 3A (gold doc refresh).
3. **Aldri endre gold docs og søkekode i samme commit.**
4. **Sett baseline ETTER siste rebuild** (lessons learned).
5. **Mål NDCG og MRR** i tillegg til recall — recall alene
   skjuler rangeringsforskjeller.
6. **Logg hvert eksperiment** i stdout:

```
=== EKSPERIMENT N: [beskrivelse] ===
Endring: [hva ble gjort]
Filer: [hvilke filer ble endret]
Rebuild: ja/nei
Resultat:
  recall:       0.976 → X.XXX (±X.XXX)
  eckhoff_score: 0.528 → X.XXX (±X.XXX)
  MRR:          uendret
Beslutning: BEHOLD / REVERT
Begrunnelse: [kort]
```

### Etter siste eksperiment

```bash
# Sett endelig baseline
python scripts/eckhoff_judge.py --set-baseline
git add results/eckhoff_baseline.json
git commit -m "Oppdatert baseline etter søkeforbedringsloop sesjon 3"
```

Rapporter til slutt:
- Antall eksperimenter kjørt
- Antall beholdt vs revertert
- Recall-forbedring totalt (fra 0.976)
- eckhoff_score-forbedring totalt (fra 0.528)
- Cases som fikk bedre recall (med detaljer)
- Anbefalinger for Fase 3A (gold doc refresh)

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| byggsok/hypergraph_query.py | Søkemotor (vekter, RRF, Eckhoff-injeksjon) |
| scripts/build_hypergraph.py | Grafbygging (§-parsing, kantopprettelse) |
| scripts/eckhoff_judge.py | Evaluering (--set-baseline) |
| tests/test_broad_benchmark.py | 103 cases med gold docs (IKKE ENDRE) |
| results/eckhoff_baseline.json | Baseline for sammenligning |
| tasks/lessons.md | Lessons learned (les før du starter) |
| CLAUDE.md | Prosjektkontekst og konvensjoner |
| TASKS.md | Oppgaveoversikt og status |

## Avhengigheter

```bash
pip install PyStemmer rank_bm25  # Kreves for søkemotor
```
```
