# Pickup-prompt: Autoresearch Fase 2

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

Vi er midt i autoresearch-loopen. Fase 0 (Eckhoff-metrikker) og
Fase 1 (Eckhoff-vekting + diversitetsinjeksjon) er ferdig.

**Neste oppgave: Fase 2 — Dekningsgap-lukking.**

Prioritert rekkefølge:

1. **Rettspraksis §-parsing (2A)**: 54 dommer i `data/rettspraksis/`
   har tekst med §-referanser som ikke er koblet som kanter. Parse
   §-refs med regex → opprett nye hyperkanter i build_hypergraph.py.
   Mål: 58 → 100+ §§ med rettspraksis-kobling.

2. **Forarbeider §-parsing (2B)**: 7 proposisjoner i `data/forarbeider/`
   er koblet på kapittelnivå. Parse tekst for spesifikke §-refs →
   opprett §-nivå kanter. Mål: presise koblinger utover kap-ekspansjon.

3. **Sivilombudet-berikelse (2C)**: 42 av 259 frakoblet. PBL-1985 →
   PBL-2008 mapping. Detaljer i tasks/archive/plan-sivilombudet-berikelse.md.

**Workflow for hver forbedring:**
1. `python scripts/diagnose_hypergraph.py` → baseline
2. Gjør forbedring
3. `python scripts/build_hypergraph.py` → rebuild
4. `python scripts/diagnose_hypergraph.py` → mål delta
5. `python -m pytest tests/test_broad_benchmark.py -v` → recall
6. Forbedret? Commit. Regresjon? Revert.

**Viktige filer:**
- `byggsok/hypergraph_query.py` — søkemotor med RRF + Eckhoff-boost
- `scripts/build_hypergraph.py` — bygger hypergraph.json
- `scripts/diagnose_hypergraph.py` — Eckhoff-metrikker
- `tests/test_broad_benchmark.py` — 20 benchmark-cases

**Baseline-metrikker:**
- Eckhoff snitt-dybde: 2.29
- §§ med ≥3 kildetyper: 40.1%
- Broad recall: 72%
- Ranked recall: 80%

Start med oppgave 2A (rettspraksis §-parsing). Les først noen
rettspraksis-filer for å forstå formatet, deretter implementer
parsing og nye kanter i build_hypergraph.py.
```

---

## Alternativ: Full gjennomgang-prompt

```
Les CLAUDE.md og TASKS.md. Gi meg en statusoppdatering over hvor
prosjektet står, og foreslå de 3 viktigste neste stegene basert
på Eckhoff-metrikker og benchmark-resultater.
```
