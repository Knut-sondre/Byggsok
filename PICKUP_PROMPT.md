# Pickup-prompt: §20-1 Reklassifisering — gen → spesifikk bokstav (Sesjon 13)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 12)

Tre steg fullført:

1. **B-dekning ot-prp-45 og ot-prp-32:** Sjekket og fikset manglende
   §-headings. Begge har nå 100% B-dekning.

2. **Anvender-vekt 1.8 → 2.5:** eckhoff +0.007, breadth +0.005.
   Commit: `ab8afeb`.

3. **Gap-cases:** Undersøkt cases 67, 6, 47, 89. Recall forbedret
   etter gold doc refresh i sesjon 11.

Branch: `claude/check-b-coverage-ot-prp-fJIoe` (merget)

### Nåværende metrikker

| Metrikk | Verdi |
|---------|-------|
| eckhoff_score | ~0.677 |
| recall | ~0.985 |
| breadth | ~0.799 |
| mrr | ~0.767 |
| forarbeid-til vekt | 2.5 |
| anvender vekt | 2.5 |

---

## OPPGAVE: Systematisk §20-1 reklassifisering

### Problem

§20-1 (søknadspliktige tiltak) har 173 mappede dokumenter i
`data/pbl_20_1_bokstav_mapping.yaml`. Av disse sitter **49 på
bare `gen`** (generelt) uten spesifikk bokstav-tilordning.

Nåværende fordeling:

| Bokstav | Docs | Beskrivelse |
|---------|------|-------------|
| gen | 54 (49 alene) | Generelle / ikke-klassifiserte |
| d | 27 | Ny frittstående småbygning |
| m | 29 | Eiendomsgrenser |
| j | 19 | Mindre tiltak |
| a:* | 30 | Oppføring/tilbygg/konstruksjon/anlegg/plassering |
| f | 10 | Bruksendring |
| k | 5 | Arkitektur-godkjenning |
| l | 6 | Vegeiendeler, sluser |
| b | 3 | Endring av bygning |
| c | 3 | Delvis riving |
| e | 2 | Riving |
| g | 3 | Vesentlige virkninger |
| h | 3 | Bruksendring bolig |
| i | 1 | Skilt/reklame |
| n | 2 | Hovedombygging |

### Hvorfor dette er viktig

§20-1 er den bredeste paragrafen i PBL med 173 docs. Søkemotoren
bruker bokstav sub-node keyword-boosting (1.25× match, 0.80×
demotion) for å filtrere relevante docs. Docs på `gen` får alltid
boost — de unnslipper filtreringen, noe som diluterer presisjon.

Case 67 (riving av garasje) hadde 0% recall nettopp fordi gold docs
druknet i 173-doc-poolen (lessons learned 2026-03-15). Færre `gen`-
docs betyr bedre filtrering for alle §20-1-spørsmål.

### Metode

For HVER av de 49 gen-only docs:

1. **Les dokumentets innhold** (tittel, summary, conclusions, body)
2. **Identifiser tiltakstypen** ut fra PBL §20-1 bokstav a-n:
   - a: oppføring, tilbygging, påbygging, underbygging av bygning/konstruksjon/anlegg
   - b: vesentlig endring/reparasjon av bygning
   - c: fasadeendring
   - d: ny frittstående/fastbygd småbygning (uthus, garasje, bod)
   - e: riving av bygning/konstruksjon/anlegg
   - f: bruksendring eller vesentlig utvidelse
   - g: vesentlig terrenginngrep (endring/anlegg med vesentlige virkninger)
   - h: bruksendring/oppdeling av boenhet
   - i: skilt/reklame
   - j: mindre tiltak på bebygd eiendom
   - k: ombygging/endring med godkjenning
   - l: vesentlig utvidelse/endring av VA
   - m: opprettelse av ny grunneiendom/eiendomsendring
   - n: hovedombygging
   - **gen** — behold KUN for docs som genuint handler om §20-1
     søknadspliktsystemet generelt (prosedyre, prosess, ikke tiltak)
3. **For bokstav a**: velg sub-nivå (oppforing/tilbygg/konstruksjon/anlegg/plassering)
4. **Oppdater** `data/pbl_20_1_bokstav_mapping.yaml`

### Viktige klassifiseringsregler

- Et dokument kan ha **flere bokstaver** (f.eks. [d, j] for
  frittstående byggverk som også er mindre tiltak)
- Fokuser på **hva tiltaket ER**, ikke konsekvenser/håndhevelse
- Rundskriv og forarbeider som handler om §20-1-systemet generelt
  (ot-prp-45, prop-99-l etc.) er korrekt som `gen`
- HR-dommer og KDD-uttalelser som handler om et konkret tiltak
  bør ALLTID ha spesifikk bokstav

### Gjennomføring

#### Steg 1: List gen-only docs med kontekst

```python
from byggsok.hypergraph_query import HypergraphQuery
import re

hq = HypergraphQuery()

with open('data/pbl_20_1_bokstav_mapping.yaml') as f:
    text = f.read()

# Finn alle gen-only docs
gen_docs = re.findall(r"'([^']+)': \[gen\]", text)
print(f'Gen-only docs: {len(gen_docs)}\n')

for doc_id in gen_docs:
    node = hq.graph['nodes'].get(doc_id, {})
    label = node.get('label', 'UKJENT')
    source_type = node.get('source_type', '?')
    conclusions = node.get('conclusions', [])
    summary = node.get('summary', '')[:120]
    print(f'--- {doc_id} [{source_type}] ---')
    print(f'  {label}')
    if summary:
        print(f'  Summary: {summary}')
    if conclusions:
        print(f'  Conclusions: {conclusions[0][:100]}')
    print()
```

#### Steg 2: Klassifiser i batches

Gå gjennom 10-15 docs om gangen. For hvert doc:
- Les innholdet (bruk `hq.read_full_content(doc_id)` om nødvendig)
- Bestem bokstav(er)
- Logg beslutningen

#### Steg 3: Oppdater mapping-filen

Rediger `data/pbl_20_1_bokstav_mapping.yaml` med nye bokstaver.
Behold YAML-formatet (Python dict literal med unquoted bokstaver).

#### Steg 4: Verifiser og mål

```bash
# Rebuild hypergraf (sub-noder leses fra mapping)
python scripts/build_hypergraph.py

# Mål effekt
python scripts/eckhoff_judge.py --no-review
```

**Forventet effekt:** Bedre presisjon for §20-1-søk, spesielt
cases der sub-node boosting nå kan filtrere mer effektivt.
Recall bør forbli stabil eller øke.

#### Steg 5: Commit og baseline

```bash
# Separate commits
git add data/pbl_20_1_bokstav_mapping.yaml
git commit -m "Reklassifiser N gen-docs til spesifikke §20-1 bokstaver"

python scripts/build_hypergraph.py
git add hypergraph.json
git commit -m "Rebuild hypergraf etter §20-1 reklassifisering"

python scripts/eckhoff_judge.py --set-baseline
```

---

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| `data/pbl_20_1_bokstav_mapping.yaml` | Doc → bokstav mapping (173 docs) |
| `scripts/build_hypergraph.py` | `inject_bokstav_subnodes()` linje ~1946 |
| `byggsok/hypergraph_query.py` | Sub-node boosting linje ~2149 |
| `tests/test_broad_benchmark.py` | 103 cases med gold docs |
| `scripts/eckhoff_judge.py` | Evaluering |
| `tasks/lessons.md` | Se §20-1 lessons (2026-03-15) |

## Regler

1. **Les dokumentet før du klassifiserer** — ikke gjett fra ID alene
2. **Behold gen for genuint generelle docs** — mål er ~15-20 gen, ikke 0
3. **Rebuild etter mapping-endring** — sub-noder genereres fra filen
4. **Separate commits** for mapping-endring og rebuild
5. **Sett baseline** etter rebuild, mål effekt med eckhoff_judge
6. **Case 67 er strukturelt vanskelig** — ikke forvent mirakel der,
   men færre gen-docs hjelper generelt
```
