# Plan: Autonom Forbedringsloop for Byggsok

> **Branch**: `autoresearch/hypergraf-forbedring`
> **Base**: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`
> **Inspirert av**: karpathy/autoresearch + davebcn87/pi-autoresearch
> **Dato**: 2026-03-13

## Bakgrunn

Evaluering av to autoresearch-repositorier viser at mønsteret
«mål → endre → rebuild → mål → behold/forkast → gjenta» passer
perfekt for Byggsoks dekningsgap. Vi har allerede 70% av
infrastrukturen (diagnose, benchmark, eval-harness). Det som mangler
er selve loop-scriptet og resultat-logging.

## Arkitektur

```
autoresearch/hypergraf-forbedring (branch)
│
├── scripts/experiment_loop.py   ← NY: Orkestrerer syklusen
├── results.jsonl                ← NY: Append-only logg (i .gitignore)
│
├── scripts/diagnose_hypergraph.py   (eksisterende — metrikk-måling)
├── scripts/build_hypergraph.py      (eksisterende — rebuild)
├── tests/test_broad_benchmark.py    (eksisterende — søke-benchmark)
└── scripts/eval/harness.py          (eksisterende — eval-harness)
```

## Implementasjonsplan

### Fase 1: Infrastruktur (~300 linjer Python)

- [ ] **1.1** Opprett branch `autoresearch/hypergraf-forbedring` fra hovedbranch
- [ ] **1.2** Lag `scripts/experiment_loop.py` med:
  - `measure()` — kjører diagnose, returnerer metrikk-dict
  - `compare(before, after)` — beregner delta for alle metrikker
  - `log_result(result)` — appender til `results.jsonl`
  - `run_cycle(improvement_fn)` — én full syklus
  - `main()` — CLI med `--target` og `--max-cycles`
- [ ] **1.3** Legg `results.jsonl` til `.gitignore`
- [ ] **1.4** Definer JSONL-format:
  ```json
  {
    "cycle": 1,
    "timestamp": "2026-03-13T10:00:00",
    "target": "auto-theme-orphans",
    "before": {"orphaned_pct": 32.1, "sak10_orphaned": 42},
    "after": {"orphaned_pct": 30.5, "sak10_orphaned": 40},
    "delta": {"orphaned_pct": -1.6, "sak10_orphaned": -2},
    "status": "keep",
    "commit": "a1b2c3d",
    "description": "Auto-tematiserte 15 foreldreløse §§ med regex"
  }
  ```
- [ ] **1.5** Verifiser at `diagnose_hypergraph.py` kan importeres som modul
      (ikke bare kjøres som script)

### Fase 2: Forbedringsfunksjoner (én per target)

- [ ] **2.1** `improve_auto_theme()` — Bruker diagnosen sine 110 forslag
  - Leser `suggested_themes` fra diagnose-output
  - Oppdaterer `hypergraph.json` med nye tema-kanter
  - Batch: 10-20 §§ per syklus
- [ ] **2.2** `improve_crossrefs()` — Løser 55 kryssreferanser
  - Leser `fulltext_cross_references` fra diagnose
  - Oppretter hyperkanter mellom refererte §§
- [ ] **2.3** `improve_sak10_links()` — Kobler SAK10-dokumenter
  - Søker eksisterende docs for SAK10 §-referanser
  - Oppretter nye hyperkanter
- [ ] **2.4** `improve_tek17_links()` — Tilsvarende for TEK17

### Fase 3: Git-integrasjon

- [ ] **3.1** Auto-commit ved forbedring (med beskrivende melding)
- [ ] **3.2** `git reset --hard` ved regresjon (kun på autoresearch-branch)
- [ ] **3.3** Sikkerhetssjekk: refuse å kjøre hvis ikke på `autoresearch/*`-branch

### Fase 4: Verifisering og merge

- [ ] **4.1** Kjør loopen med `--max-cycles 5` og verifiser resultater
- [ ] **4.2** Kjør benchmark før/etter for å sjekke søkekvalitet
- [ ] **4.3** Lag PR fra `autoresearch/hypergraf-forbedring` → hovedbranch
- [ ] **4.4** Manuell gjennomgang av alle endringer

## Sikkerhetsmekanismer

1. **Branch-lås**: Script nekter å kjøre utenfor `autoresearch/*`
2. **Regresjon-revert**: Automatisk `git reset --hard` ved dårligere metrikker
3. **Max-cycles**: Standard grense på 20 sykluser
4. **Dry-run modus**: `--dry-run` viser hva som ville skjedd
5. **Metrikk-terskel**: Minimum 0.5% forbedring for å beholde en endring

## Forventet utbytte

| Metrikk | Nåverdi | Mål | Forbedring |
|---------|---------|-----|------------|
| Foreldreløse §§ | 32.1% | ~20% | -12pp |
| SAK10-dekning | 59.6% | ~80% | +20pp |
| TEK17-dekning | 49.6% | ~70% | +20pp |
| Søke-recall | ~65% | ~75% | +10pp |

## Neste steg

1. Godkjenn denne planen
2. Opprett branch og implementer Fase 1
3. Test med auto-tematisering (lavest risiko, høyest presisjon)
4. Iterer gjennom Fase 2-4
