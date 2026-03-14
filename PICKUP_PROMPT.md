# Pickup-prompt: Søkeforbedringsloop (Fase 3B, sesjon 4)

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

### Fase 3B sesjon 3 — gjennomført 2026-03-14

7 eksperimenter kjørt, 0 beholdt, 6 revertert, 1 skippet:

| # | Eksperiment | Resultat | Beslutning |
|---|-------------|----------|------------|
| 14 | court_ruling boost (0.012→0.013) for Case 6 | recall -0.002, eckhoff nøytral | REVERTERT |
| 15 | Case 67 gold doc refresh (Fase 3A analyse) | Gold docs ikke koblet til §20-1/§20-5 | SKIPPET (Fase 3A) |
| 16 | Kryssreferanse-ekspansjon via jf.§ (Case 15) | Hjalp ot-prp-32, skadet andre gold docs | REVERTERT |
| 17 | somb-2023-5332 §13-1 kobling | §13-1 ikke ratio decidendi | SKIPPET |
| 18 | preparatory_work boost (0.012→0.014) | Case 65 regresjon (-0.250) vs Case 4 (+0.143) | REVERTERT |
| 19 | LEGAL_SYNONYMS: eksisterende→rehabilitering/vedlikehold | recall -0.003 | REVERTERT |
| 20 | lb-2020-19894 §31-4 kobling (Case 6) | rank 35→19, recall nøytral, rettspraksis risiko | REVERTERT |

### Aktuelle metrikker

| Metrikk | Før sesjon 1 | Etter sesjon 1 | Etter sesjon 2 | Etter sesjon 3 |
|---------|-------------|----------------|----------------|----------------|
| recall | 0.967 | 0.976 | 0.976 | 0.973 |
| eckhoff_score | ~0.486 | 0.489 | 0.528 | 0.529 |
| Cases med recall < 1.0 | 10 | 7 | 5 | 7 |

Merk: recall og case-count er non-deterministiske (embedding ±0.002–0.007).
Sesjon 3 er reelt nøytral — ingen forbedringer funnet, alle eksperimenter
var enten risikoeksponerte eller ga regresjon.

Hovedbranch: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

## Oppgave: Søkeforbedringsloop (Fase 3B, sesjon 4)

Fortsett eksperimentene for å forbedre søkemotoren.
Mål: øke recall og eckhoff_score uten å endre gold docs.

### Kjente gap (cases med recall < 1.0 — non-deterministisk)

| Case | Recall | Seksjoner | Tema | Rotårsak |
|------|--------|-----------|------|----------|
| 67 | 0.00 | §20-1, §20-5 | søknadsplikt/riving | Fase 3A: gold docs koblet til §21-2/§21-4, ikke §20-1/§20-5 |
| 6 | 0.67 | §31-2, §31-4 | eksisterende byggverk | lb-2020-19894 ved rank 17-19 (outside limit=15) |
| 15 | 0.75 | §1-8, §19-2 | dispensasjon/strandsone | ot-prp-32 ved rank 31-33 (17-point gap) |
| 4 | 0.86 | §1-8, §19-1, §19-2 | strandsone/dispensasjon | ot-prp-32 ved rank 18-19 (2-point gap) |

### Viktige funn fra sesjon 3

1. **court_ruling og preparatory_work boost er allerede på optimalt nivå.**
   Økning av enten til neste steg ga regresjon (displacing andre gold docs).
   court_ruling=0.012, preparatory_work=0.012, circular=0.008 er stabile.

2. **Synonym-ekspansjon er risikofylt.** Å legge til "rehabilitering/vedlikehold"
   som synonymer for "eksisterende" ga recall -0.003 (for brede matcher).

3. **Rettspraksis §-koblinger er risikofylte.** Konfirmert fra sesjon 2.
   Ikke legg til §-koblinger i rettspraksis uten ratio decidendi-sjekk.

4. **Case 6 er grensecasen.** lb-2020-19894 er ved rank 17-19 — kun 2 poeng
   fra limit=15. Dokumentet scorer lavt fordi det ikke har mange matchede
   seksjoner og keywords som "tegninger"/"gammelt" ikke fins i teksten.

5. **Case 15 og ot-prp-32: strukturell utfordring.** ot-prp-32 er ikke
   direkte koblet til §19-2 (bare til kap:pbl-19 via kapittelkobling).
   17-point gap gjør dette vanskelig uten store endringer.

6. **Kryssreferanse-ekspansjon (jf. §) er ambivalent.** 146 edges finnes
   i hypergraph.json men brukes ikke i query-laget. Ekspansjon hjalp
   ot-prp-32 for Case 15, men displaserte andre gold docs for Case 4.

### Prioriterte eksperimenter for sesjon 4

#### Eksperiment 21: Direct §-kobling for ot-prp-32

ot-prp-32-2007-2008-dispensasjon er koblet til kap:pbl-19 (via kapittel).
Sjekk om proposisjonen eksplisitt behandler §19-2 i tekst.
Legg eventuelt til `lov:pbl§19-2` direkte i `related`-feltet.
Merk: dette er forarbeider (preparatory_work), ikke rettspraksis — lavere risiko.

#### Eksperiment 22: Case 6 — BM25 keyword-matching

lb-2020-19894 inneholder "relevanskravet", "hovedombygging", "tiltak",
men ikke "tegninger" eller "gammelt" (Case 6 keywords). Vurder:
- Legg til relevante keywords i dokumentets `topics`-felt
- Alternativt: legg til synonymer i LEGAL_SYNONYMS for "eksisterende byggverk"

#### Eksperiment 23: Øke limit i eckhoff_judge (limit=15→17)?

eckhoff_judge.py bruker limit=15. Case 6 og Case 4 har gold docs ved
rank 17-19 — de er synlige for brukeren. Å øke limit til 17 vil gi
"recall credit" for disse casene. Vurder om dette er en valid metrikk-
endring eller bare inflasjon.

ADVARSEL: Aldri endre gold docs. Dette er fortsatt Fase 3B.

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
  recall:       0.973 → X.XXX (±X.XXX)
  eckhoff_score: 0.529 → X.XXX (±X.XXX)
  MRR:          uendret
Beslutning: BEHOLD / REVERT
Begrunnelse: [kort]
```

### Etter siste eksperiment

```bash
# Sett endelig baseline
python scripts/eckhoff_judge.py --set-baseline
git add results/eckhoff_baseline.json
git commit -m "Oppdatert baseline etter søkeforbedringsloop sesjon 4"
```

Rapporter til slutt:
- Antall eksperimenter kjørt
- Antall beholdt vs revertert
- Recall-forbedring totalt (fra 0.973)
- eckhoff_score-forbedring totalt (fra 0.529)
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
