# Pickup-prompt: Integrasjon av klassifiseringsbranch

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort

Alle 4 klassifiseringsbatcher er ferdig:

| Batch | Type | Filer | Status |
|-------|------|-------|--------|
| 1 | Rettspraksis + forarbeider + rundskriv | 82 | ✅ Ferdig |
| 2 | Sivilombudet | 259 | ✅ Ferdig |
| 3 | KDD-tolkningsuttalelser | 703 | ✅ Ferdig |
| 4 | SAK10-tolkningsuttalelser | 27 | ✅ Ferdig |

Totalt ~1071 dokumenter klassifisert med:
- `related:` — presise lov:-referanser (primær + sekundær)
- `topics:` / `concepts:` — validert mot gyldige lister
- `conclusions:` — 1-3 rettslige konklusjoner per dokument

Branch: `claude/llm-document-classification-mjxeb`
Hovedbranch: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

## Neste oppgave: Mål, vurder, integrer

### Steg 1 — Mål delta

Bygg hypergrafen og kjør alle metrikker på klassifiseringsbranchen:

```bash
git checkout claude/llm-document-classification-mjxeb
python scripts/build_hypergraph.py
python scripts/eckhoff_judge.py
python scripts/diagnose_hypergraph.py
python tests/test_broad_benchmark.py
```

Sammenlign mot baseline (hovedbranch):

| Metrikk | Hovedbranch | Mål |
|---------|-------------|-----|
| eckhoff_score | 0.483 | > 0.483 |
| recall | 0.953 | > 0.953 |
| Eckhoff snitt-dybde | 2.29 | > 2.29 |
| §§ med ≥3 kildetyper | 40.1% | > 40.1% |

Kjør også på hovedbranchen for å ha ferske tall:

```bash
git stash && git checkout claude/claude-md-mlggpmni6yvbnv90-NmAkK
python scripts/build_hypergraph.py && python scripts/eckhoff_judge.py
git checkout claude/llm-document-classification-mjxeb && git stash pop
```

### Steg 2 — Vurder hva som skal inn

Ikke alt fra klassifiseringsbranchen må inn. Vurder hver komponent:

**a) Frontmatter-endringer i .md-filer**
- Alle 1071 filer, eller utvalgte?
- `related:` og `conclusions:` er de viktigste feltene
- Sjekk stikkprøver: er klassifiseringen presis nok?
- Sjekk om noen filer har fått feil §§ eller mistet viktig info

**b) hypergraph.json**
- Alltid ja — hvis metrikker er positive
- Rebuild etter merge er uansett nødvendig

**c) Hjelpeskriptene**
- `scripts/classify_documents.py` — nyttig for fremtidige batcher?
- `scripts/apply_batch*_classifications.py` — engangsscripts, slett
- Eventuelle `_update_*.py` — vurder om de trengs i main

**d) Endringer i build_hypergraph.py**
- Sjekk diff: har klassifiseringsbranchen endret bygglogikk?
- Hvis ja: er endringene forbedringer eller hack?

### Steg 3 — Gjennomfør integrasjon

Anbefalt strategi:

1. Opprett PR fra `claude/llm-document-classification-mjxeb`
   → `claude/claude-md-mlggpmni6yvbnv90-NmAkK`
2. Ekskluder engangsscripts fra PR (eller slett dem først)
3. Merge PR
4. Rebuild hypergraf på hovedbranch
5. Sett ny baseline: `python scripts/eckhoff_judge.py --set-baseline`
6. Oppdater TASKS.md med nye metrikker

Alternativ ved konflikter: cherry-pick frontmatter-commits +
rebuild hypergraf manuelt.

### Steg 4 — Oppdater PICKUP_PROMPT.md

Etter integrasjon, oppdater denne filen med neste oppgave.
Aktuelle kandidater:
- Sivilombudet-berikelse (42 frakoblede, PBL-1985→2008 mapping)
- DiBK-veiledere (mangler helt)
- Kryssreferanse-resolusjon (53 §§ med jf.-refs)
- Gold doc refresh + benchmark-ekspansjon

## Nøkkelfiler

- byggsok/hypergraph_query.py — søkemotor
- scripts/build_hypergraph.py — bygger hypergraph.json
- scripts/eckhoff_judge.py — evaluering
- scripts/diagnose_hypergraph.py — Eckhoff-dekning
- tests/test_broad_benchmark.py — 45 cases benchmark
```
