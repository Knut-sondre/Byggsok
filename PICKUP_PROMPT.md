# Pickup-prompt: Søkeforbedringsloop (Fase 3B)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort

Hypergrafen har 1487 noder (627 dokumenter, 489 §§, 54 rettspraksis,
21 rundskriv, 8 forarbeider) og 927 hyperkanter. Benchmarken har
103 cases med 325 gold docs (auditert 2026-03-14). Alle Eckhoff-kilder
er LLM-klassifisert med ratio decidendi §-koblinger.

### Aktuelle metrikker

| Metrikk | Verdi |
|---------|-------|
| recall | 0.967 |
| eckhoff_score | ~0.486 |
| Eckhoff snitt-dybde per § | 2.34 |
| §§ med ≥3 kildetyper | 196 (40.1%) |
| Cases med recall < 1.0 | 10 |
| Gold docs som ALDRI finnes | ~15 |

Hovedbranch: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

## Oppgave: Søkeforbedringsloop (Fase 3B)

Gjennomfør en serie eksperimenter for å forbedre søkemotoren.
Mål: øke recall og eckhoff_score uten å endre gold docs.

### Kjente gap (cases med recall < 1.0)

Disse 10 casene mister gold docs:

| Case | Recall | Manglende gold doc | Type |
|------|--------|--------------------|------|
| 67 | 0.00 | kdd-2022-22-2504-4, somb-2022-6138 | doc, doc |
| 6 | 0.67 | lb-2020-19894 | court_ruling |
| 14 | 0.67 | kdd-2020-20-5393 | doc |
| 4 | 0.71 | ot-prp-32-2007-2008-dispensasjon, kdd-2024-24-3279 | prep_work, doc |
| 8 | 0.75 | h-8-15-avstandskrav | circular |
| 15 | 0.75 | ot-prp-32-2007-2008-dispensasjon | prep_work |
| 36 | 0.75 | hr-2024-2308-a | court_ruling |
| 58 | 0.75 | somb-2013-2962 | doc |
| 16 | 0.80 | h-8-15-avstandskrav | circular |
| 38 | 0.80 | hr-2020-312-a | court_ruling |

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

### Prioriterte eksperimenter

Kjør i denne rekkefølgen. Stopp etter 6-8 eksperimenter
eller når du når context-grensen.

#### Eksperiment 1: Kryssreferanse-resolusjon

53 §§ har `jf. §`-referanser i lovteksten uten kanter i grafen.
Disse kryssreferansene er viktige for graf-traversering.

```bash
# Finn §§ med kryssreferanser
python3 -c "
import json
with open('hypergraph.json') as f:
    hg = json.load(f)
for n in hg['nodes']:
    if n.get('type') == 'law_section':
        ft = n.get('full_text', '')
        if 'jf. §' in ft or 'jf §' in ft or 'jfr. §' in ft:
            refs = []
            import re
            for m in re.finditer(r'jf[r]?\.\s*§\s*([\d-]+)', ft):
                refs.append(m.group(1))
            if refs:
                print(f'{n[\"id\"]}: {refs}')
"
```

**Implementasjon:** Legg til kanter av type `relatert` fra §→§
basert på `jf. §`-refs i lovteksten. Gjør dette i
`build_hypergraph.py`.

#### Eksperiment 2: Diagnose av case 67 (recall=0)

Case 67 har 0% recall — begge gold docs mangler helt.
Undersøk hvorfor og fiks graf-koblinger eller søkelogikk.

```bash
python3 -c "
import sys, json
sys.path.insert(0, '.')
sys.path.insert(0, 'tests')
from byggsok.hypergraph_query import HypergraphQuery
from test_broad_benchmark import ALL_CASES
hq = HypergraphQuery()

case = ALL_CASES[67]
print(f'Spørsmål: {case[\"question\"]}')
print(f'Seksjoner: {case[\"sections\"]}')
print(f'Temaer: {case.get(\"themes\", [])}')
print(f'Keywords: {case.get(\"keywords\", [])}')
print(f'Gold docs: {case[\"gold_docs\"]}')

# Sjekk om gold docs finnes i grafen
with open('hypergraph.json') as f:
    hg = json.load(f)
node_ids = {n['id'] for n in hg['nodes']}
for gd in case['gold_docs']:
    found = gd in node_ids or f'dok:{gd}' in node_ids
    print(f'  {gd} i graf: {found}')

# Kjør søk
results = hq.resolve_question_broad(
    case['sections'], case.get('themes', []),
    keywords=case.get('keywords', [])
)
for i, r in enumerate(results[:10]):
    print(f'  {i+1}. score={r.get(\"relevance_score\",0)} {r[\"id\"]}')
"
```

#### Eksperiment 3: Forarbeider-findability

`ot-prp-32-2007-2008-dispensasjon` mangler i case 4 og 15
(dispensasjon). Undersøk hvorfor forarbeidet ikke dukker opp
og juster enten §-koblinger eller scoring.

#### Eksperiment 4: Rundskriv-findability

`h-8-15-avstandskrav` mangler i case 8 og 16 (avstandskrav/gjerde).
Undersøk rundskrivets §-koblinger. Sjekk om det er koblet
til riktige §§ (29-4, 30-5).

#### Eksperiment 5: Rettspraksis-boost tuning

3 court_rulings mangler (lb-2020-19894, hr-2024-2308-a,
hr-2020-312-a). Undersøk om `anvender`-vekt (nå 1.8) er
for lav, eller om disse mangler §-koblinger.

#### Eksperiment 6: Keyword-ekspansjon

Sjekk om cases med manglende gold docs har keywords som
matcher dokumentinnholdet. Utvidelse av synonym-mapping
i `hypergraph_query.py` kan hjelpe.

#### Eksperiment 7: Hierarki-ekspansjon i query

`_expand_with_hierarchy()` er planlagt men ikke implementert.
Når bruker spør om PBL §20-5, bør søket også hente
SAK10 §4-1 (implementerende forskrift). Sjekk om dette
gir forbedring for cases som spør om forskriftskrav.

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
  recall:       0.967 → X.XXX (±X.XXX)
  eckhoff_score: 0.486 → X.XXX (±X.XXX)
  MRR:          X.XXX → X.XXX (±X.XXX)
Beslutning: BEHOLD / REVERT
Begrunnelse: [kort]
```

### Etter siste eksperiment

```bash
# Sett endelig baseline
python scripts/eckhoff_judge.py --set-baseline
git add results/eckhoff_baseline.json
git commit -m "Oppdatert baseline etter søkeforbedringsloop"
```

Rapporter til slutt:
- Antall eksperimenter kjørt
- Antall beholdt vs revertert
- Recall-forbedring totalt
- eckhoff_score-forbedring totalt
- Cases som fikk bedre recall (med detaljer)
- Forslag til neste Fase 3A (gold doc refresh) hvis relevant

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
