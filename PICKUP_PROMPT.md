# Pickup-prompt: Forarbeider dataforbedring + rangeringsforbedring (Fase 3B, sesjon 11)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort

Hypergrafen har 1507 noder og 928 hyperkanter. Benchmarken har 103 cases.
B+C-strategi er implementert i `enrich_with_full_content()` (sesjon 10):
- Tier 1: §-spesifikt innhold (konklusjon + proposisjonstekst) for forarbeider
- Tier 2/3: C-only konklusjoner
- Regex-bugfix: `\b<snum>\b` i stedet for `§\s*<snum>` — fikser `§§ 1-1 og 1-8`-headings

### B+C body-dekning per forarbeid (etter regex-fix)

| Forarbeid | C-conclusions | B-passages | Dekning |
|-----------|--------------|-----------|---------|
| Prop. 64 L (2020-2021) | 10 | 10 | 100% ✅ |
| Ot.prp. 32 (dispensasjon) | 6 | 6 | 100% ✅ |
| Ot.prp. 45 (2007-2008) | 77 | 74 | 96% ✅ |
| Ot.prp. 32 (plandelen) | 83 | 79 | 95% ✅ |
| Prop. 110 L (2016-2017) | 15 | 11 | 73% ⚠️ |
| Prop. 122 L (2009-2010) | 20 | 11 | 55% ⚠️ |
| Prop. 169 L (2020-2021) | 7 | 3 | 43% ⚠️ |
| **Prop. 99 L (2013-2014)** | **15** | **2** | **13% ❌** |
| **Totalt** | **233** | **196** | **84%** |

### Aktuelle metrikker (sesjon 10)

| Metrikk | Sesjon 8 | Sesjon 10 (nå) |
|---------|----------|----------------|
| eckhoff_score | 0.659 | 0.656 (nøytralt) |
| recall | 0.992 | 0.987 (nøytralt) |
| B+C body-dekning | — | 84% (196/233) |

B+C påvirker innholdsekstraksjon, IKKE rangering — eckhoff/recall er stabile.

### Rangeringsproblem (viktig kontekst)

Forarbeider dukker opp på posisjon 10-18 i søkeresultater, ikke topp 5.
B+C-gevinsten er størst for Tier 1 (posisjon 1-5). Kilden til problemet:
KDD-dokumenter dominerer via mange `tolker`-relasjoner, mens forarbeider
har `forarbeid-til`-vekt=2 men færre dokumenter.

Branch: `claude/implement-bc-pickup-prompt-fWCoM`

---

## Oppgave: To parallelle forbedringer

### 1. Dataforbedring: Legg til `### §`-headings i Prop. 99 L

**Fil:** `data/forarbeider/prop-99-l-2013-2014.md`

**Problem:** Prop. 99 L er en endringsproposisjon som omtaler mange §§ i
prosaform uten dedikerte `### § XX-Y`-overskrifter. Resultat: bare 2/15
§§ har B-passage, resten er C-only.

**Manglende §§ (trenger `### §`-heading i body):**
`29-4`, `20-1`, `20-4`, `21-2`, `21-4`, `21-9`, `21-10`, `22-3`
(pluss evt. andre fra listen på 15 conclusions)

**Metode:**
1. Les `data/forarbeider/prop-99-l-2013-2014.md` grundig
2. Finn der i body-teksten de aktuelle §§ omtales
3. Legg til `### § XX-Y — Tittel`-heading rett før det relevante avsnittet
4. Verifiser med:
   ```python
   from byggsok.hypergraph_query import HypergraphQuery
   hq = HypergraphQuery()
   full = hq.read_full_content('data:prop-99-l-2013-2014')
   for snum in ['29-4','20-1','20-4','21-2','21-4','21-9','21-10','22-3']:
       b = HypergraphQuery._extract_forarbeid_section(full, snum)
       print(f'§{snum}: {"OK" if b else "MANGLER"} ({len(b) if b else 0} tegn)')
   ```

**Samme for Prop. 122 L og Prop. 169 L** (55% og 43% dekning) om tid.

---

### 2. Rangeringsforbedring: Øk `forarbeid-til`-vekt (eksperiment)

**Mål:** Få forarbeider inn i Tier 1 (posisjon 1-5) for relevante spørsmål.
I dag: posisjon 10-18. B+C virker kun fullt for Tier 1.

**Metode (ÉN endring per eksperiment):**

```python
# I byggsok/hypergraph_query.py, rundt linje 1290-1300:
# Prøv: forarbeid-til 2 → 2.5 eller 3
"forarbeid-til": 2.5,  # opp fra 2
```

**Eksperiment-syklus:**
1. `python scripts/eckhoff_judge.py --set-baseline`
2. Endre vekten
3. `python scripts/eckhoff_judge.py --no-review`
4. Forbedring? Commit. Regresjon? Revert.

**Sjekk spesifikt om forarbeider rykker inn i topp 5 for:**
```python
results = hq.resolve_question_broad(
    section_ids=['lov:pbl§20-1'],
    theme_ids=[],
    keywords=['søknadsplikt', 'tiltak'],
)
for i, r in enumerate(results[:8]):
    print(f'{i+1}. {r["type"]:20} {r["id"][:50]} score={r["relevance_score"]}')
```

---

### 3. (Valgfritt) Verifiser Prop. 122 L / 169 L gap

Prop. 122 L mangler B for: `22-2`, `22-4`, `22-5`, `23-1`, `23-4`, `23-5`, `23-6`, `23-7`
Prop. 169 L mangler B for: `1-1`, `19-1`, `19-3`, `19-4`

Les filene og sjekk om det mangler headings eller om §§ genuint ikke har
egne avsnitt i proposisjonsteksten.

---

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| `byggsok/hypergraph_query.py` | `_extract_forarbeid_section()` (linje ~1140), `enrich_with_full_content()` (linje ~1237) |
| `data/forarbeider/prop-99-l-2013-2014.md` | Datafil som trenger `### §`-headings |
| `data/forarbeider/prop-122-l-2009-2010.md` | 55% B-dekning |
| `data/forarbeider/prop-169-l-2020-2021.md` | 43% B-dekning |
| `scripts/eckhoff_judge.py` | Evaluering (--set-baseline, --no-review) |

## Regler

1. **ÉN endring per eksperiment** for rangeringsforbedringer.
2. **Dataforbedringer (headings) trenger ikke rebuild** — leses fra fil ved query-tid.
3. **B+C endrer innholdsekstraksjon, IKKE rangering/BM25.**
4. **Verifiser alltid** med `_extract_forarbeid_section()` etter dataendringer.
```
