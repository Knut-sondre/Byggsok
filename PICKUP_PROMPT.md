# Pickup-prompt: Gold doc refresh → Rangeringsforbedring → Dataforbedring (Sesjon 11)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 10)

B+C-strategi implementert i `enrich_with_full_content()`:
- Tier 1: §-spesifikt innhold (konklusjon + proposisjonstekst) for forarbeider
- Tier 2/3: C-only konklusjoner
- Regex-bugfix: +15 body-passages, totalt 196/233 (84%) B-dekning

Branch: `claude/implement-bc-pickup-prompt-fWCoM`

---

## KRITISK: Gjør dette i riktig rekkefølge

### Hvorfor rekkefølge er avgjørende

Benchmarken har 0 forarbeider som gold docs i dag. Analyse viser 64 forarbeid-
treff i topp-5 med score ≥50 på tvers av 103 cases — ingen er gold docs.

Eksempler på åpenbare mangler:
- ot-prp-45: score=103 pos=1 for "Jeg satte opp en bod uten å søke..."
- ot-prp-45: score=96 pos=1 for "Huset brant ned — kan vi gjenoppføre?"
- prop-99-l: score=82 pos=1 for "Trenger håndverkerfirma sentral godkjenning?"

Hvis vi øker `forarbeid-til`-vekten UTEN å oppdatere gold docs:
- Forarbeider rykker fra pos 10 til pos 2
- Benchmarken rapporterer: recall UENDRET (de er ikke gold docs)
- Vi tror eksperimentet ga null effekt og reverter en reell forbedring
→ Goodhart-effekten: loopen optimaliserer for å finne KDD-docs, ikke juss.

---

## STEG 1: Fase A — Gold doc refresh (gjør dette FØRST)

### Kjør kandidatanalyse

```python
# Fra /home/user/Byggsok/tests/:
import sys
sys.path.insert(0, '.')
from test_broad_benchmark import ALL_CASES
sys.path.insert(0, '..')
from byggsok.hypergraph_query import HypergraphQuery

hq = HypergraphQuery()

for c in ALL_CASES:
    results = hq.resolve_question_broad(
        section_ids=c.get('sections', []),
        theme_ids=c.get('themes', []),
        keywords=c.get('keywords', []),
        limit=10,
    )
    gold_ids = set(c.get('gold_docs', []))
    for pos, r in enumerate(results[:5]):
        if r.get('type') == 'preparatory_work' and r['relevance_score'] >= 50:
            rid = r['id']
            if rid not in gold_ids:
                print(f'pos={pos+1} score={r["relevance_score"]:3d} | {rid.replace("data:","")}')
                print(f'  Q: {c["question"][:75]}')
                print(f'  §§: {[s.split(chr(167))[-1] for s in c.get("sections",[])]}\n')
```

### Vurderingskriterier (hvem skal inn som gold doc?)

Legg til som gold doc hvis:
- ✅ Forarbeidet er det primære rettsgrunnlaget for §§ i spørsmålet (f.eks. ot-prp-45 for byggesaksregler)
- ✅ Score ≥ 70 i topp-3 — sterk rangering tyder på høy tekstlig relevans
- ✅ Spørsmålet handler om departementets intensjon, lovgivervilje eller tolkningsprinsipper
- ❌ IKKE gold doc hvis spørsmålet handler om konkret kommunepraksis (KDD er bedre)
- ❌ IKKE gold doc hvis forarbeidet bare nevner §§ perifert

### Kjente kandidater (pos 1-3, score ≥70) — sannsynlig ja

| Score | Pos | Forarbeid | §§ | Spørsmål |
|-------|-----|-----------|-----|---------|
| 103 | 1 | ot-prp-45 | 32-1, 20-1 | Satte opp bod uten søknad — bør melde fra? |
| 96 | 1 | ot-prp-45 | 20-1, 31-2 | Huset brant ned — gjenoppføre uten søknad? |
| 91 | 2 | prop-99-l | 20-1, 31-2 | Huset brant ned — gjenoppføre uten søknad? |
| 85 | 3 | prop-122-l | 23-1, 23-3 | Hvem er ansvarlig for feil i byggeprosjekt? |
| 83 | 2 | ot-prp-45 | 20-1, 30-3 | Søknadsplikt for reklameskilt på fasaden? |
| 82 | 1 | prop-99-l | 22-1 | Trenger håndverkerfirma sentral godkjenning? |
| 81 | 2 | ot-prp-45 | 24-1, 24-2 | Når kreves uavhengig kontroll? |
| 80 | 2 | ot-prp-45 | 25-1, 25-2 | Kan kommunen ta uanmeldt tilsyn? |
| 80 | 2 | ot-prp-32-plandelen | 1-8, 19-2 | Hytta bygd før strandsoneforbud — endre? |
| 79 | 1 | ot-prp-45 | 21-3, 32-1 | Naboen bygget uten nabovarsel — hva gjøre? |
| 74 | 2 | ot-prp-45 | 20-1, 30-1 | Nytt fjøs på gården — vanlige søknadsregler? |
| 73 | 1 | ot-prp-32-plandelen | 18-1, 18-3 | Kan kommunen kreve betaling for vei forbi tomten? |
| 71 | 2 | ot-prp-45 | 22-1 | Trenger håndverkerfirma sentral godkjenning? |
| 70 | 3 | prop-99-l | 21-3, 21-4 | Naboen protestert på nabovarselet — betyr noe? |
| 70 | 1 | ot-prp-45 | 31-2, 31-4 | Slipper krav når huset mangler tegninger? |
| 69 | 4 | prop-99-l | 29-4, 19-2 | Dispensasjon fra 4-meterskrav til nabogrense? |
| 67 | 1 | ot-prp-32-plandelen | 8-1, 8-5 | Regional plan hindre kommunen? |
| 67 | 1 | prop-99-l | 21-4, 21-6 | Brev om mangler — saksbehandling stanser? |
| 67 | 1 | ot-prp-45 | 29-3, 12-1 | Krav om rullestolrampe selv om ingen er funksjonshemmet? |
| 67 | 3 | prop-64-l | 31-2, 31-4 | Slipper krav når huset mangler tegninger? |

### Slik legger du til gold docs i benchmarken

Finn riktig case i `tests/test_broad_benchmark.py` og legg til node-ID:

```python
# Eksempel: case om "Huset brant ned"
"gold_docs": [
    "dok:data:kdd-...",      # eksisterende
    "data:ot-prp-45-2007-2008",   # NY: forarbeid om §31-2/20-1
    "data:prop-99-l-2013-2014",   # NY: endringslov med direkte relevans
],
```

Node-IDs for forarbeider:
- `data:ot-prp-45-2007-2008` — Byggesaksdelen (kap. 20-32)
- `data:ot-prp-32-2007-2008-dispensasjon` — Dispensasjon (§19-*)
- `data:ot-prp-32-2007-2008-plandelen` — Plandelen (kap. 1-18)
- `data:prop-99-l-2013-2014` — Forenklinger, godkjenning
- `data:prop-122-l-2009-2010` — Justeringer ikrafttredelse 2010
- `data:prop-110-l-2016-2017` — Planendringer 2017
- `data:prop-169-l-2020-2021` — Dispensasjonsendringer 2021
- `data:prop-64-l-2020-2021` — Diverse endringer 2021

### Etter gold doc-oppdatering

```bash
# Mål ny baseline SEPARAT fra søkeendringer
python scripts/eckhoff_judge.py --set-baseline
git add tests/test_broad_benchmark.py
git commit -m "Fase A: Legg til forarbeider som gold docs (sesjon 11)"
```

---

## STEG 2: Fase B — Rangeringseksperiment (etter ny baseline)

### Eksperiment: øk `forarbeid-til`-vekt

**Mål:** Forarbeider skal nå inn i Tier 1 (topp 5) for relevante spørsmål.
I dag: posisjon 10-18 for de fleste spørsmål.

**Endre i `byggsok/hypergraph_query.py`** (rundt linje 1430-1445):
```python
# Prøv: forarbeid-til 2 → 2.5
"forarbeid-til": 2.5,
```

**Eksperiment-syklus:**
1. `python scripts/eckhoff_judge.py --set-baseline` (etter Fase A)
2. Endre vekten
3. `python scripts/eckhoff_judge.py --no-review`
4. Forbedring? Commit. Regresjon? Revert. Prøv 3.0 hvis 2.5 ikke holder.

**Sjekk at forarbeider faktisk rykker opp:**
```python
from byggsok.hypergraph_query import HypergraphQuery
hq = HypergraphQuery()
results = hq.resolve_question_broad(
    section_ids=['lov:pbl§20-1', 'lov:pbl§31-2'],
    theme_ids=[],
    keywords=['gjenoppføre', 'brant', 'søknad'],
)
for i, r in enumerate(results[:8]):
    print(f'{i+1}. {r.get("type",""):20} score={r["relevance_score"]:3d} {r["id"][:45]}')
```

---

## STEG 3: Dataforbedring — Prop. 99 L (etter Fase B)

### Problem: 13% B-dekning (2/15 §§ har body-passage)

Prop. 99 L er en endringsproposisjon som omtaler §§ i prosaform uten
dedikerte `### § XX-Y`-headings for de fleste paragrafene.

**Mangler B-passage for:** `29-4`, `20-1`, `20-4`, `21-2`, `21-4`, `21-9`, `21-10`, `22-3`

**Fil:** `data/forarbeider/prop-99-l-2013-2014.md`

**Metode:** Les filen, finn der §§ omtales i body-teksten, legg til
`### § XX-Y — Tittel`-heading rett over det relevante avsnittet.

**Verifiser etter endring:**
```python
from byggsok.hypergraph_query import HypergraphQuery
hq = HypergraphQuery()
full = hq.read_full_content('data:prop-99-l-2013-2014')
for snum in ['29-4','20-1','20-4','21-2','21-4','21-9','21-10','22-3']:
    b = HypergraphQuery._extract_forarbeid_section(full, snum)
    print(f'§{snum}: {"✅ OK" if b else "❌ MANGLER"} ({len(b) if b else 0} tegn)')
```

**NB:** Dataforbedringer trenger ikke rebuild — leses fra fil ved query-tid.

---

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| `tests/test_broad_benchmark.py` | 103 benchmark-cases med gold docs |
| `scripts/eckhoff_judge.py` | Evaluering (`--set-baseline`, `--no-review`) |
| `byggsok/hypergraph_query.py` | Relation weights (~linje 1430), `_extract_forarbeid_section()` (~linje 1140) |
| `data/forarbeider/prop-99-l-2013-2014.md` | Datafil med manglende §-headings |

## Regler

1. **Fase A (gold docs) alltid SEPARAT commit fra Fase B (søkeendringer)**
2. **Sett ny baseline etter Fase A** før du starter Fase B-eksperimenter
3. **ÉN endring per Fase B-eksperiment** — aldri to vekter samtidig
4. **Dataforbedringer (steg 3) trenger ikke rebuild** — verifiser med `_extract_forarbeid_section()`
```
