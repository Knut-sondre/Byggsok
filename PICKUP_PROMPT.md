# Pickup-prompt: Gold Doc Audit (58 cases)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort

Benchmarken har 103 cases i `tests/test_broad_benchmark.py`.
Cases 45-102 (PRACTICAL_CASES) fikk gold_docs i forrige sesjon,
men **uten tilstrekkelig manuell verifisering**. Gold docs ble
valgt basert på søkeresultater og label-tekst, men dokumentinnhold
ble ikke systematisk lest og vurdert mot ratio decidendi-kravet.

### Aktuelle metrikker (etter merge)

| Metrikk | Verdi |
|---------|-------|
| eckhoff_score | 0.486 |
| recall | 0.970 |
| breadth | 0.568 |
| Cases med gold docs | 103 |
| Gold docs totalt (45-102) | 180 |

Hovedbranch: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

## Oppgave: Systematisk audit av gold docs for cases 45-102

Verifiser **hvert gold doc** i alle 58 cases. For hvert dokument:
les innholdet og vurder om det oppfyller ratio decidendi-kravet.
Rett opp feil, fjern irrelevante, legg til manglende.

Prosesser **6 cases per batch** for grundig vurdering.

### Kjente risikoer fra forrige sesjon

1. **Context compaction** — batch 8 (cases 91-102) ble lagt inn
   etter at søkeresultatene forsvant fra konteksten. Høy risiko
   for feil i disse casene.
2. **Label-basert valg** — noen gold docs ble valgt basert på
   tittel/label uten å lese innholdet. Kan gi bakgrunns-docs
   i stedet for ratio decidendi-docs.
3. **Court rulings** — noen rettspraksis-IDer kunne ikke slås
   opp med lookup_document(). Disse ble inkludert basert på
   label alene.

### Metode per batch

**Steg 1 — Vis nåværende gold docs og søkeresultater:**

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

for idx in range(45, 51):  # JUSTER RANGE PER BATCH
    case = ALL_CASES[idx]
    results = hq.resolve_question_broad(
        case['sections'], case.get('themes', []),
        keywords=case.get('keywords', []),
        disable_injection=True
    )
    result_ids = [r['id'] for r in results]

    print(f'\n{\"=\"*80}')
    print(f'Case {idx}: {case[\"question\"]}')
    print(f'Beskrivelse: {case[\"description\"]}')
    print(f'Seksjoner: {case[\"sections\"]}')
    print(f'Nåværende gold_docs: {case[\"gold_docs\"]}')
    print(f'{\"=\"*80}')

    # Sjekk om gold docs finnes i resultater
    for gd in case['gold_docs']:
        found = '  IN TOP-15' if gd in result_ids else '  NOT FOUND'
        rank = result_ids.index(gd) + 1 if gd in result_ids else '-'
        print(f'  Gold: {gd}  rank={rank}{found}')

    print(f'  ---')
    for i, r in enumerate(results[:10]):
        node = node_dict.get(r['id'], {})
        ntype = node.get('type', '?')
        label = node.get('label', '')[:90]
        score = r.get('relevance_score', 0)
        is_gold = ' ★' if r['id'] in case['gold_docs'] else ''
        print(f'  {i+1:2d}. [{ntype:18s}] score={score:3d}  {r[\"id\"]}{is_gold}')
        print(f'      {label}')
"
```

**Steg 2 — Les innholdet i HVERT gold doc:**

For hvert gold doc i caset, les dokumentinnholdet og vurder:

```bash
python3 -c "
import sys; sys.path.insert(0, '.')
from byggsok.hypergraph_query import HypergraphQuery
hq = HypergraphQuery()
doc = hq.lookup_document('dok:data:kdd-XXXX-XX-XXXX-X')
if doc.get('title') == 'NOT FOUND':
    print('NOT FOUND — sjekk ID')
else:
    print(f'Tittel: {doc.get(\"title\", \"\")}')
    print(f'Dato: {doc.get(\"date\", \"\")}')
    print(f'Seksjoner: {doc.get(\"law_sections\", [])}')
    print(f'Konklusjon: {doc.get(\"conclusion_summary\", \"\")[:300]}')
    print(f'---')
    content = doc.get('full_content', doc.get('text_snippet', ''))
    print(content[:2500])
"
```

**Steg 3 — Vurder hvert gold doc mot disse kriteriene:**

For hvert gold doc, svar JA/NEI på disse tre spørsmålene:

| # | Kriterium | Spørsmål |
|---|-----------|----------|
| 1 | **Ratio decidendi** | Er dokumentets konklusjon/avgjørelse *direkte* relevant for spørsmålet? (Ikke bare kontekst, bakgrunn, eller at temaet nevnes.) |
| 2 | **Riktig paragraf** | Behandler dokumentet de samme paragrafene som caset spør om? |
| 3 | **Praktisk verdi** | Ville en juridisk rådgiver anbefale dette dokumentet til en klient med dette spørsmålet? |

**Handlinger:**
- **3× JA** → Behold
- **2× JA** → Behold, men noter svakheten i kommentar
- **1× JA eller 0** → Fjern og erstatt

**Steg 4 — Sjekk om bedre kandidater mangler:**

Se på topp-10 resultater som IKKE er gold docs. Er noen av disse
mer relevante enn de nåværende gold docs? Spesielt:
- Court rulings eller forarbeider som gir sterkere juridisk
  grunnlag enn en KDD-uttalelse
- Dokumenter fra andre kildetyper som gir Eckhoff-bredde

**Steg 5 — Oppdater og commit per batch:**

```bash
# Etter å ha rettet gold_docs for 6 cases:
git add tests/test_broad_benchmark.py
git commit -m "Gold doc audit batch N: cases XX-YY — N endringer"
```

### Batchplan

| Batch | Cases | Tema | Risiko |
|-------|-------|------|--------|
| 1 | 45-50 | Plan, plankonflikt, strandsone | Middels |
| 2 | 51-56 | Strandsone, reguleringsplan | Middels |
| 3 | 57-62 | Reguleringsplan, dispensasjon | Middels |
| 4 | 63-68 | Dispensasjon, søknadsplikt | Middels |
| 5 | 69-74 | Søknadsplikt, bruksendring, behandling | Middels |
| 6 | 75-80 | Frister, klage, tilsyn, infrastruktur | Middels |
| 7 | 81-86 | Tomt, krav til tiltak, brann | Middels |
| 8 | 87-92 | UU, estetikk, særskilte tiltak | Middels-Høy |
| 9 | 93-98 | Eksisterende byggverk, kap 31 | **Høy** |
| 10 | 99-102 | Vern, ulovlighet, kap 32 | **Høy** |

Batch 8-10 har høyest risiko fordi de ble lagt inn etter
context compaction i forrige sesjon.

### Audit-logg

Før hvert batch, skriv en oppsummering til stdout:

```
=== AUDIT BATCH N: cases XX-YY ===
Case XX: [spørsmål kort]
  - dok:data:kdd-... → BEHOLD (ratio decidendi: ja, riktig §, praktisk)
  - dok:data:kdd-... → FJERN (bare bakgrunn, handler om annet tema)
  - dok:data:kdd-... → NY (erstatning, bedre ratio decidendi)
  Endring: fjernet 1, lagt til 1
Case YY: ...
  Endring: ingen
```

### Kvalitetskriterier (uendret)

- **2-5 gold docs per case** (1-2 for sparse cases)
- **Ratio decidendi** — dokumentets konklusjon avgjør spørsmålet
- **Eckhoff-bredde** — minst 2 kildetyper der mulig
- **Realistisk** — docs en juridisk rådgiver ville anbefalt
- **Riktig §** — dokumentet behandler caseets paragrafer

### Etter siste batch

```bash
# Sett ny baseline
python scripts/eckhoff_judge.py --set-baseline
git add results/eckhoff_baseline.json tests/test_broad_benchmark.py
git commit -m "Auditert baseline: 103 cases, N gold docs endret"
```

Rapporter til slutt:
- Antall gold docs endret (fjernet/erstattet/lagt til)
- Antall cases uten endringer
- Cases der alle gold docs ble byttet ut (mulig systematisk feil)
- Nye metrikker etter audit

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| tests/test_broad_benchmark.py | Alle 103 cases med gold docs |
| scripts/eckhoff_judge.py | Evaluering (--set-baseline) |
| results/eckhoff_baseline.json | Baseline for sammenligning |
| tasks/lessons.md | Lessons learned (les ratio decidendi-reglene) |
```
