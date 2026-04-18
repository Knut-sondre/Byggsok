# Autoreason-loop for Byggsok

Offline forbedringsrammeverk for gold-doc-kuratering (først) og andre
prosa-artefakter senere. Basert på NousResearch/autoreason-mønsteret
(incumbent A, adversariell B, syntese AB, blind Borda-dømming), tilpasset
Byggsoks guardrails og Eckhoff-målregime.

## Status

- **Fase 0 — Måleinfrastruktur**: ✅ implementert (denne commiten)
- **Fase 1 — Single-case pilot**: ✅ kjørt (`results/gold_docs/pilot_case_*.json`)
- **Fase 2 — Kalibrering**: ❌ 5-case batch med κ-måling
- **Fase 3 — Pilot-rollout**: ❌ 20-case med canaries aktivert
- **Fase 4 — Produksjonsskala**: ❌ alle 115 cases

## Designpremiss

Autoreason anvender aldri endringer direkte. Den produserer forslag
(`results/gold_docs/*.json`) som `experiment_loop.py` så måler og commiter/reverterer.

```
case → [turnering] → winner → [patch-forslag] → manual review → apply → experiment_loop
```

## Måling — fire lag

Uten disse brekker sirkulariteten. Gold docs er ground truth for
recall@k, så hvis autoreason endrer gold docs og vi måler recall mot dem,
måler vi mot et bevegelig mål.

**Lag 1 — Prosesskvalitet**: Fleiss' κ mellom 3 dommere, run-to-run
stabilitet, incumbent win-rate, rasjonale-grounding, blinding-sanity.

**Lag 2 — Strukturell dekning** (`byggsok/coverage_metrics.py`):
Eckhoff-tier-dekning per case, authority balance, temporal recency,
§-refinement-rate. Forankret i lovens hierarki, ikke systemets output.

**Lag 3 — Eksterne ankre**:
- Frozen canary-cases (`tests/canary_cases.py`) — aldri oppdatert av autoreason
- Verbatim-sitat-grounding (`core/grounding.py`) — hvert tillegg må siteres
- Ekspert-arbitrasjon på 10-20% sample
- Cross-validation split per runde

**Lag 4 — Utfallsmetrikker**: Recall/precision/NDCG på oppdaterte cases.
Kun etter Lag 1-3 passerer.

## Guardrails (arvet fra experiment_loop.py)

- Aldri kjør på protected branches
- Én target per kjøring (ikke mix edges+gold_docs)
- Gold-doc-removals krever manuell approval (asymmetri: additions er
  lav-risiko, removals er aktivt skadelig hvis feil)
- Pre-registrering: aksept-terskler committes før kjøring
- Co-evolution firewall: aldri apply retrieval + gold-doc-endringer i
  samme benchmark-syklus

## Katalogstruktur

```
scripts/autoreason_loop/
├── README.md                    # Denne filen
├── core/
│   ├── audit.py                 # Gold-doc audit-format (verbatim, rationale, reviewer)
│   ├── grounding.py             # Verbatim-sitat-validator
│   └── stability.py             # Run-to-run variance-måling
├── targets/                     # (Fremtidig) per-target adaptere
└── results/
    └── gold_docs/               # Turneringsartefakter per case
```

## Start her — nye sesjoner

1. Les `core/README.md` (denne filen)
2. Les eksisterende pilot: `results/gold_docs/pilot_case_*.json`
3. Se evalueringsnotater: `research/autoreason-pilot-review.md`
4. Før ny kjøring: bekreft `tests/canary_cases.py` canary-liste er gyldig
