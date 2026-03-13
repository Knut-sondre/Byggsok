# Pickup-prompt: Autoresearch Fase 2

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

Vi er midt i autoresearch-loopen. Fase 0 (Eckhoff-metrikker) og
Fase 1 (Eckhoff-vekting + diversitetsinjeksjon) er ferdig.

**Neste oppgave: Fase 2 — Dekningsgap-lukking (fortsetter).**

2A (rettspraksis) og 2B (forarbeider) er delvis ferdig:
- Body-text §-ref parsing implementert i build_hypergraph.py
- 3 frontmatter-fikser + 28 nye forarbeid-kanter
- Eckhoff: 2.29→2.34 dybde, 196→199 §§ med ≥3 kildetyper
- Rettspraksis: 58→59 §§ (begrenset av korte sammendrag)

Prioritert rekkefølge for neste sesjon:

1. **Sivilombudet-berikelse (2C)**: 42 av 259 frakoblet. PBL-1985 →
   PBL-2008 mapping. Detaljer i tasks/archive/plan-sivilombudet-berikelse.md.
   Mål: frakoblede < 10, dekning > 96%.

2. **Kryssreferanse-resolusjon (2D)**: 55 §§ med `jf. §`-refs i
   lovtekst som ikke er koblet. Parse og opprett kanter.

3. **Berike rettspraksis-filer**: Legg til flere §-refs og SAK10/TEK17-
   koblinger i eksisterende dommer for å øke 59→100+ §§.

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

**Nåværende metrikker:**
- Eckhoff snitt-dybde: 2.34 (var 2.29)
- §§ med ≥3 kildetyper: 40.7% (var 40.1%)
- Broad recall: 72%
- Ranked recall: 80%

Start med oppgave 2C (sivilombudet-berikelse). Les
tasks/archive/plan-sivilombudet-berikelse.md for detaljer
om PBL-1985→PBL-2008 mapping.
```

---

## Alternativ: Full gjennomgang-prompt

```
Les CLAUDE.md og TASKS.md. Gi meg en statusoppdatering over hvor
prosjektet står, og foreslå de 3 viktigste neste stegene basert
på Eckhoff-metrikker og benchmark-resultater.
```
