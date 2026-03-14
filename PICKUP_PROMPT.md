# Pickup-prompt: Gold Doc Discovery Loop (103 cases)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort

Benchmarken er utvidet fra 45 til 103 cases. De 58 nye casene
(PRACTICAL_CASES i `tests/test_broad_benchmark.py`, case 45-102)
har **tomme gold_docs** — de trenger å bli fylt med riktige gold docs.

Alle cases er verifisert — alle gir 15 søkeresultater.

### Aktuelle metrikker (2026-03-14, cases 0-44)

| Metrikk | Verdi |
|---------|-------|
| eckhoff_score | 0.495 |
| recall | 0.964 |
| Eckhoff snitt-dybde | 2.29 |
| §§ med ≥3 kildetyper | 38.9% (190/489) |

Hovedbranch: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

## Oppgave: Gold Doc Discovery for cases 45-102

Kjør Fase A (gold doc discovery) for de 58 nye benchmark-casene.
Prosesser **8 cases per batch** for håndterbar kontekst.

### Metode per batch

**Steg 1 — Kjør søk og vis topp-10 resultater:**

```bash
python3 -c "
import sys, json
sys.path.insert(0, '.')
sys.path.insert(0, 'tests')
from byggsok.hypergraph_query import HypergraphQuery
from test_broad_benchmark import ALL_CASES

hq = HypergraphQuery()
with open('hypergraph.json') as f:
    hg = json.load(f)
node_dict = {n['id']: n for n in hg['nodes']}

for idx in range(45, 53):  # JUSTER RANGE PER BATCH
    case = ALL_CASES[idx]
    results = hq.resolve_question_broad(
        case['sections'], case.get('themes', []),
        keywords=case.get('keywords', []),
        disable_injection=True
    )
    print(f'\n{\"=\"*80}')
    print(f'Case {idx}: {case[\"question\"]}')
    print(f'Beskrivelse: {case[\"description\"]}')
    print(f'Seksjoner: {case[\"sections\"]}')
    print(f'{\"=\"*80}')
    for i, r in enumerate(results[:10]):
        node = node_dict.get(r['id'], {})
        ntype = node.get('type', '?')
        label = node.get('label', '')[:90]
        score = r.get('relevance_score', 0)
        print(f'  {i+1:2d}. [{ntype:18s}] score={score:3d}  {r[\"id\"]}')
        print(f'      {label}')
"
```

**Steg 2 — Vurder gold docs for hvert case:**

Velg 2-5 dokumenter fra topp-10 som oppfyller:

1. **Ratio decidendi** — dokumentets konklusjon er direkte
   relevant for spørsmålet (ikke bare kontekst/bakgrunn)
2. **Eckhoff-bredde** — velg fra flere kildetyper der mulig:
   court_ruling > preparatory_work > circular > document
3. **Findability-verdi** — docs som IKKE finnes i topp-15 er
   også verdifulle som gold docs (de avdekker søke-gap)

Les innholdet ved tvil:
```bash
python3 -c "
import sys; sys.path.insert(0, '.')
from byggsok.hypergraph_query import HypergraphQuery
hq = HypergraphQuery()
doc = hq.lookup_document('dok:data:kdd-XXXX-XX-XXXX-X')
content = doc.get('full_content', doc.get('text_snippet', ''))
print(content[:2000])
"
```

**Steg 3 — Oppdater gold_docs i test_broad_benchmark.py:**

```python
"gold_docs": [
    "dok:data:kdd-2024-24-XXXX",     # KDD: kort beskrivelse
    "data:rt-2015-276",               # HR: kort beskrivelse
    "data:h-XX-XX-rundskriv",         # Rundskriv: kort beskrivelse
],
```

**Steg 4 — Commit per batch:**

```bash
git add tests/test_broad_benchmark.py
git commit -m "Gold doc discovery batch N: cases XX-YY — [temaer]"
```

**Steg 5 — Etter siste batch, sett baseline:**

```bash
python scripts/eckhoff_judge.py --set-baseline
git add results/eckhoff_baseline.json
git commit -m "Ny baseline: 103 cases med gold docs"
```

### Batchplan

| Batch | Cases | Tema |
|-------|-------|------|
| 1 | 45-52 | Kap 1, 11, 12 — plan, plankonflikt, strandsone |
| 2 | 53-58 | Kap 12 — reguleringsplan i dybden |
| 3 | 59-63 | Kap 19 — dispensasjon |
| 4 | 64-70 | Kap 20 — søknadsplikt og bruksendring |
| 5 | 71-77 | Kap 21 — søknadsbehandling, frister, klage |
| 6 | 78-83 | Kap 25, 27, 28 — tilsyn, infrastruktur, tomt |
| 7 | 84-90 | Kap 29 — krav til tiltak, brann, UU, estetikk |
| 8 | 91-102 | Kap 30, 31, 32 — særskilte, eksisterende, ulovlighet |

### Kvalitetskriterier

- **2-5 gold docs per case** (1-2 for sparse cases)
- **Ratio decidendi** — ikke bakgrunn eller kontekst
- **Eckhoff-bredde** — minst 2 kildetyper der mulig
- **Realistisk** — velg docs en juridisk rådgiver ville anbefalt
- **Gold docs som aldri finnes er verdifulle** — de avdekker gap

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| tests/test_broad_benchmark.py | Alle 103 cases med gold docs |
| tests/test_methodology_comparison.py | De 10 opprinnelige casene |
| scripts/eckhoff_judge.py | Evaluering (--set-baseline) |
| results/eckhoff_baseline.json | Baseline for sammenligning |
| scripts/diagnose_hypergraph.py | Eckhoff-dekning per § |
```
