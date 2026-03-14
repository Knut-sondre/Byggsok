# Forbedringsloopen — hvordan Byggsok blir bedre over tid

> Denne filen forklarer hvordan vi systematisk forbedrer søkekvaliteten
> i Byggsok. Ment for mennesker som vil forstå prosessen.

---

## Hva er målet?

Når en bruker spør «Trenger jeg dispensasjon for å bygge i strandsonen?»,
skal Byggsok finne de **juridisk beste kildene** — ikke bare
tolkningsuttalelser fra departementet, men også Høyesterettsdommer,
forarbeider og rundskriv. Dette kalles **Eckhoff-bredde**, oppkalt
etter Torstein Eckhoffs rettskildehierarki.

## Hvordan måler vi kvalitet?

Vi har **103 testspørsmål** med fasitsvar. Hvert spørsmål har en
liste over dokumenter som *burde* dukke opp (**gold docs**). Eksempel:

```
Spørsmål: «Kan kommunen gi dispensasjon fra byggeforbud i strandsonen?»
Gold docs:
  - HR-2020-1869-a (Høyesterett om strandsone)
  - Ot.prp. 32 (2007-2008) (forarbeid om dispensasjon)
  - KDD 2016 eldre planer (tolkningsuttalelse)
  - LB-2024-8424 (lagmannsrett om dispensasjon)
```

Så kjører vi søket og sjekker: **Hvor mange av gold docs fant vi?**

| Metrikk | Hva den måler |
|---------|--------------|
| **Recall** | Andel gold docs funnet i topp-15 |
| **Eckhoff-score** | Bredde i kildetyper (HR + forarbeid + KDD = bra) |
| **MRR** | Hvor høyt opp det viktigste dokumentet rangeres |

---

## Loopen — visuelt

```
  ┌─────────────────────────────────────────────────┐
  │                                                 │
  ▼                                                 │
╔═══════════════════════════════════════════╗        │
║  FASE A: Gold Doc Refresh                ║        │
║  «Hva BURDE søket finne?»               ║        │
╠═══════════════════════════════════════════╣        │
║                                          ║        │
║  1. Kjør søk for alle 103 spørsmål      ║        │
║  2. Se på resultatene:                   ║        │
║     «Hei, en ny HR-dom dukker opp       ║        │
║      på rank 3 — den burde være          ║        │
║      gold doc!»                          ║        │
║  3. Oppdater gold docs i benchmark       ║        │
║  4. Sett ny baseline                     ║        │
║  5. Commit                               ║        │
║                                          ║        │
╚══════════════════╤════════════════════════╝        │
                   │                                 │
                   ▼                                 │
╔═══════════════════════════════════════════╗        │
║  FASE B: Søkeoptimalisering              ║        │
║  «Finner søket det det BURDE finne?»     ║        │
╠═══════════════════════════════════════════╣        │
║                                          ║        │
║  1. Gjør ÉN endring:                    ║        │
║     - Juster vekter                      ║        │
║     - Legg til nye koblinger             ║        │
║     - Forbedre søkealgoritmen            ║        │
║  2. Rebuild hypergraf                    ║        │
║  3. Kjør evaluering → mål delta          ║        │
║  4. Forbedring? → Commit                 ║        │
║     Regresjon? → Revert                  ║        │
║  5. Sett ny baseline                     ║        │
║                                          ║        │
╚══════════════════╤════════════════════════╝        │
                   │                                 │
                   ▼                                 │
            ┌──────────────┐                         │
            │ Trigges       │                         │
            │ Fase A igjen? │                         │
            │              │                         │
            │ • Nye kilder │                         │
            │   i grafen   │                         │
            │ • >50 nye    │                         │
            │   koblinger  │                         │
            │ • Platå i    │                         │
            │   3+ runder  │                         │
            └──────┬───────┘                         │
                   │                                 │
                   └── ja ───────────────────────────┘
```

---

## Verktøyene

### Spørsmålene (benchmarken)

**Fil:** `tests/test_broad_benchmark.py`

103 spørsmål fordelt på fem grupper:

| Gruppe | Cases | Hva den tester |
|--------|-------|----------------|
| Comparison (0-9) | 10 | Grunnleggende — fra enkle til sammensatte |
| Cross-paragraph (10-14) | 5 | Finner docs koblet til andre §§ enn forventet |
| Eckhoff (15-19) | 5 | Krever HR + forarbeid + KDD i samme svar |
| Chapter (20-44) | 25 | Én case per PBL-kapittel |
| Practical (45-102) | 58 | Reelle brukerspørsmål fra ulike perspektiver |

Hvert spørsmål er klassifisert med:
- **sections** — relevante §§ (f.eks. `lov:pbl§19-2`)
- **themes** — juridiske temaer (f.eks. `dispensasjon`)
- **keywords** — søkeord
- **gold_docs** — fasit-dokumenter som burde finnes

### Fase A: Finn nye gold docs

**Kommando:**
```bash
python scripts/refresh_gold_docs.py
python scripts/refresh_gold_docs.py --case 45    # én case
python scripts/refresh_gold_docs.py --summary    # bare oppsummering
```

**Hva den gjør:** Kjører søk for alle cases og viser:
- Nye kandidater i topp-10 som ikke er gold docs
- Gold docs som aldri dukker opp (avdekker søke-gap)
- Eckhoff-kilder (HR, forarbeider, rundskriv) i grafen som ikke finnes i resultater

**Når brukes den:** Etter grafberikelse (nye dokumenter, nye koblinger).

### Fase B: Mål forbedringer

**Kommando:**
```bash
python scripts/eckhoff_judge.py                  # vis delta vs baseline
python scripts/eckhoff_judge.py --set-baseline   # lagre ny baseline
python scripts/eckhoff_judge.py --case 15        # én case
```

**Hva den gjør:** Kjører søk for alle cases, scorer mot gold docs,
og viser forskjellen mot forrige baseline. For hvert case vises:
- Recall, eckhoff-score, MRR (før → etter)
- Hvilke dokumenter er nye vs fjernet
- Fullt innhold for endrede dokumenter (for kvalitetsvurdering)

**Når brukes den:** Etter hver endring i søkekode, vekter eller graf.

### Støtteverktøy

| Verktøy | Kommando | Hva det gjør |
|---------|----------|-------------|
| Rebuild graf | `python scripts/build_hypergraph.py` | Bygger `hypergraph.json` på nytt |
| Diagnostikk | `python scripts/diagnose_hypergraph.py` | Eckhoff-dekning per §, orphans, gaps |

---

## Eksempel: Én runde i loopen

### Utgangspunkt
Recall er 0.96, men Case 37 («Trenger håndverkerfirmaet sentral
godkjenning?») returnerer bare KDD-tolkninger — ingen rettspraksis.

### Fase A — Discovery
Vi kjører `refresh_gold_docs.py` og ser at `rt-2015-276` (Bori I)
dukker opp på rank 3 med score 55. Vi leser dommen — den handler om
tredjepartsansvar for ansvarlige foretak. Direkte relevant.

Vi legger til Bori I som gold doc og setter ny baseline.

### Fase B — Optimalisering
Recall for Case 37 er nå 0.75 (Bori I finnes, men Bori III mangler).
Vi justerer `anvender`-vekten fra 1.0 til 1.8 for rettspraksis.

Rebuild → kjør eckhoff_judge → recall opp til 0.80. Commit.

### Resultat
Case 37 gikk fra «bare KDD-tolkninger» til «KDD + forarbeid +
Høyesterett» — 3 Eckhoff-nivåer i stedet for 1.

---

## Prinsipper

1. **Én endring om gangen** — ellers vet du ikke hva som hjalp
2. **Gold docs co-evolverer med grafen** — frosne gold docs gir
   Goodhart-effekt (optimaliserer for feil mål)
3. **Gold docs som aldri finnes er verdifulle** — de avdekker
   systematiske gap i søkemotoren
4. **Aldri endre gold docs og søkekode i samme commit** — hold
   benchmark-endringer og søke-endringer separate
5. **Regresjon = revert** — ingen endring uten målbar forbedring

---

## Filreferanse

| Fil | Rolle |
|-----|-------|
| `tests/test_broad_benchmark.py` | Alle 103 testspørsmål med gold docs |
| `tests/test_methodology_comparison.py` | De 10 opprinnelige casene (importeres) |
| `scripts/refresh_gold_docs.py` | Fase A — finn nye gold doc-kandidater |
| `scripts/eckhoff_judge.py` | Fase B — mål forbedringer mot baseline |
| `scripts/build_hypergraph.py` | Rebuild hypergraf etter endringer |
| `scripts/diagnose_hypergraph.py` | Dekningsgrad og Eckhoff-metrikker |
| `results/eckhoff_baseline.json` | Lagret baseline for sammenligning |
| `PICKUP_PROMPT.md` | Prompt for å starte neste sesjon |
| `TASKS.md` | Overordnet oppgaveoversikt |
| `tasks/lessons.md` | Feil vi har gjort og lært av |
