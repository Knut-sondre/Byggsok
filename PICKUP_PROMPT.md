# Pickup-prompt: B-dekning forarbeider → Gap-cases → Anvender-vekt (Sesjon 12)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 11)

Tre steg fullført i riktig rekkefølge:

1. **Fase A — Gold doc refresh:** 21 cases oppdatert med 22 nye
   forarbeider gold docs (ot-prp-45: 9, ot-prp-32-plandelen: 8,
   prop-99-l: 3, prop-122-l: 2, prop-110-l: 1). 41/103 cases har
   nå forarbeider som gold docs.

2. **Fase B — forarbeid-til vekt 2 → 2.5:** eckhoff +0.017,
   breadth +0.017, top5_diversity +0.012, recall +0.002.
   3.0 testet → recall-regresjon, forkastet.

3. **Dataforbedring Prop. 99 L:** 8 manglende §-headings lagt til.
   B-dekning 13% → 100%. recall +0.005.

Branch: `claude/pickup-prompt-task-mcmgx`

### Nåværende metrikker

| Metrikk | Verdi |
|---------|-------|
| eckhoff_score | 0.670 |
| recall | 0.985 |
| breadth | 0.794 |
| top5_diversity | 0.556 |
| mrr | 0.767 |
| forarbeid-til vekt | 2.5 |
| anvender vekt | 1.8 |

---

## STEG 1: B-dekning for ot-prp-45 og ot-prp-32-plandelen

### Bakgrunn

Prop. 99 L hadde 13% B-dekning (manglende `### §`-headings).
Ot-prp-45 (9 gold doc-cases) og ot-prp-32-plandelen (8 gold doc-
cases) er de to mest refererte forarbeidene. Hvis de har tilsvarende
hull, gir det stor innholdsgevinst å fikse dem.

### Sjekk B-dekning

```python
from byggsok.hypergraph_query import HypergraphQuery
import yaml

hq = HypergraphQuery()

for doc_id in ['ot-prp-45-2007-2008', 'ot-prp-32-2007-2008-plandelen']:
    full = hq.read_full_content(f'data:{doc_id}')
    # Les related fra frontmatter
    with open(f'data/forarbeider/{doc_id}.md') as f:
        text = f.read()
    fm = text.split('---')[1]
    meta = yaml.safe_load(fm)
    related = [r for r in meta.get('related', [])
               if r.startswith(('pbl-', 'sak10-', 'tek17-'))]

    found = 0
    missing = []
    for s in related:
        parts = s.split('-')
        snum = '-'.join(parts[1:])
        b = HypergraphQuery._extract_forarbeid_section(full, snum)
        if b:
            found += 1
        else:
            missing.append(snum)

    pct = 100 * found / len(related) if related else 0
    print(f'\n{doc_id}: {found}/{len(related)} ({pct:.0f}%)')
    if missing:
        print(f'  Mangler: {missing}')
```

### Metode for manglende §§

Samme som Prop. 99 L: les filen, finn der §§ omtales i body-teksten,
legg til `### § XX-Y — Tittel`-heading rett over avsnittet.

**Verifiser:** Kjør B-dekning-sjekken igjen etter endring.

---

## STEG 2: Undersøk gap-cases

### De 4 casene med lavest recall

Fra sesjon 10: cases 67 (0.5), 6 (0.667), 47 (0.667), 89 (0.750).
Sesjon 11 la til gold docs i case 6 og 47. Sjekk om recall er bedret.

```python
from byggsok.hypergraph_query import HypergraphQuery
import sys
sys.path.insert(0, 'tests')
from test_broad_benchmark import ALL_CASES

hq = HypergraphQuery()

for ci in [67, 6, 47, 89]:
    c = ALL_CASES[ci]
    results = hq.resolve_question_broad(
        section_ids=c.get('sections', []),
        theme_ids=c.get('themes', []),
        keywords=c.get('keywords', []),
        limit=18,
    )
    gold_ids = set(c.get('gold_docs', []))
    result_ids = {r['id'] for r in results}
    found = gold_ids & result_ids
    recall = len(found) / len(gold_ids) if gold_ids else 0
    print(f'Case {ci}: recall={recall:.3f} ({len(found)}/{len(gold_ids)})')
    for g in gold_ids - found:
        print(f'  MANGLER: {g}')
    for pos, r in enumerate(results[:5]):
        marker = '★' if r['id'] in gold_ids else ' '
        print(f'  {marker} {pos+1}. score={r["relevance_score"]:3d} {r["id"][:50]}')
```

For cases med recall < 1.0: undersøk om manglende gold docs har
feil §-koblinger (lessons learned: case 67 løst med gold doc-revisjon).

---

## STEG 3: Anvender-vekt eksperiment

### Bakgrunn

`forarbeid-til` 2 → 2.5 ga eckhoff +0.017. `anvender` (rettspraksis)
er 1.8. Med 54 dommer som gold docs i mange cases, kan økning gi
tilsvarende forbedring.

### Eksperiment

```python
# I byggsok/hypergraph_query.py linje ~1477:
"anvender": 2.0,  # Prøv opp fra 1.8
```

**Eksperiment-syklus:**
1. `python scripts/eckhoff_judge.py --set-baseline`
2. Endre anvender til 2.0
3. `python scripts/eckhoff_judge.py --no-review`
4. Forbedring? Commit. Regresjon? Revert. Prøv 2.2 hvis 2.0 ikke holder.

---

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| `data/forarbeider/ot-prp-45-2007-2008.md` | Byggesaksdelen — sjekk B-dekning |
| `data/forarbeider/ot-prp-32-2007-2008-plandelen.md` | Plandelen — sjekk B-dekning |
| `tests/test_broad_benchmark.py` | 103 cases med gold docs |
| `scripts/eckhoff_judge.py` | Evaluering |
| `byggsok/hypergraph_query.py` | Relation weights (~linje 1477) |

## Regler

1. **Dataforbedringer (B-dekning) trenger ikke rebuild** — verifiser med `_extract_forarbeid_section()`
2. **Sett ny baseline** før hvert Fase B-eksperiment
3. **ÉN endring per eksperiment** — aldri to vekter samtidig
4. **Separate commits** for dataforbedringer og søkeendringer
```
