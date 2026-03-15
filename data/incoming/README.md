# data/incoming/ — Ustrukturert innhentet data

Denne mappen inneholder **rå, ustrukturert data** hentet fra offentlige
rettskilder som ennå ikke er konvertert til repositoriets standardformat.

## Workflow

```
1. Hent rå data → data/incoming/{kilde}/
2. Strukturer til markdown med YAML-frontmatter → data/{målmappe}/
3. Rebuild hypergraf → python scripts/build_hypergraph.py
4. Verifiser med diagnose → python scripts/diagnose_hypergraph.py
5. Slett rå data fra incoming/ (eller behold som referanse)
```

## Undermapper

| Mappe | Kilde | Status |
|-------|-------|--------|
| `prop-115-l/` | Prop. 115 L (2024-2025) — fortetting/transformasjon | Ikke startet |
| `lovkommentar-plandelen/` | KDD Lovkommentar til plandelen (2022) | Ikke startet |
| `kdd-2024-2025/` | Nye KDD-tolkningsuttalelser | Ikke startet |
| `sivilombudet-2024-2025/` | Nye Sivilombudet-uttalelser | Ikke startet |
| `dibk-tek17/` | DiBK veiledning TEK17 | Ikke startet |
| `dibk-sak10/` | DiBK veiledning SAK10 | Ikke startet |

## Målformat

Alle filer skal konverteres til markdown med YAML-frontmatter som
matcher eksisterende filer i `data/`. Se eksempler i:
- `data/tolkningsuttalelser/kdd/` — KDD-uttalelser
- `data/rettspraksis/` — Rettspraksis
- `data/forarbeider/` — Proposisjoner
- `data/rundskriv/` — Rundskriv
