# Plan: Autonom Rettskildeforbedringsloop for Byggsok

> **Branch**: `autoresearch/hypergraf-forbedring`
> **Base**: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`
> **Inspirert av**: karpathy/autoresearch + davebcn87/pi-autoresearch
> **Dato**: 2026-03-13 (revidert)

## Overordnet mål

Optimalisere systemets evne til å finne juridisk presise kilder fra
**alle relevante nivåer i Eckhoffs rettskildehierarki** for et gitt
brukerspørsmål — slik at en helhetlig juridisk vurdering kan gjøres.

## Nåsituasjon: Grafen som søkerute

Grafen ER søkeruten. Den mapper allerede:
- Spørsmål → §§ (via trestegs-klassifisering)
- §§ → tolkningsuttalelser (627 docs via hyperkanter)
- §§ → rettspraksis (54 dommer), rundskriv (21), forarbeider (7)

**Problemet**: Rangeringen er Eckhoff-blind. En KDD-tolkning kan
rangere over lovteksten. Og dekningshull betyr at for 160 §§ finnes
bare én kildetype — umulig å gjøre Eckhoff-vurdering.

### Baseline: Eckhoff-dybde per §

| Kildetyper | §§ | Andel |
|------------|-----|-------|
| 5 (best)   | 1   | 0.3%  |
| 4           | 25  | 6.5%  |
| 3           | 91  | 23.7% |
| 2           | 107 | 27.9% |
| 1           | 160 | 41.7% |
| 0 (isolert) | 105 | —     |

## Implementasjonsplan

### Fase 0: Eckhoff-metrikker (må finnes FØR loopen kan kjøre)

- [ ] **0.1** Legg til `document_type`-mapping i `diagnose_hypergraph.py`:
  ```python
  ECKHOFF_LEVELS = {
      "law_text": 1,        # Lovtekst
      "preparatory_work": 2, # Forarbeider
      "court_ruling": 3,     # Rettspraksis
      "document": 4,         # Forvaltningspraksis (KDD/Sivilombudet)
      "circular": 5,         # Rundskriv/veiledere
  }
  ```
- [ ] **0.2** Implementer `eckhoff_coverage(section_id)` — teller
  antall unike rettskildenivåer koblet til en §
- [ ] **0.3** Implementer `eckhoff_coverage_score()` — snitt over alle §§
- [ ] **0.4** Legg til Eckhoff-metrikker i diagnose-output JSON
- [ ] **0.5** Lag 5 Eckhoff-benchmark-cases i `test_broad_benchmark.py`:
  Test-cases der gold_docs KREVER kilder fra minst 3 rettskildenivåer
  (lovtekst + rettspraksis + tolkningsuttalelse)

### Fase 1: Eckhoff-vekting i rangering

- [ ] **1.1** Legg til `SOURCE_HIERARCHY_WEIGHT` i `hypergraph_query.py`:
  ```python
  SOURCE_HIERARCHY_WEIGHT = {
      "law_text": 5,
      "regulation_text": 4,
      "court_ruling": 5,         # HR har «meget høy vekt»
      "preparatory_work": 4,
      "document": 3,             # KDD/Sivilombudet
      "circular": 2,
  }
  ```
- [ ] **1.2** Modifiser `resolve_question_broad()` til å inkludere
  kildetype-vekt i RRF-fusjonen
- [ ] **1.3** Sikre at lovtekst ALLTID returneres for klassifiserte §§
  (den leses allerede i steg 3 av klassifiseringen)
- [ ] **1.4** Kjør benchmark før/etter — verifiser at rangering forbedres

### Fase 2: Dekningsgap-lukking (den autonome loopen)

Her bruker vi loop-mønsteret fra autoresearch:

- [ ] **2.1** Lag `scripts/experiment_loop.py` med syklus:
  1. Mål Eckhoff-dekning → baseline
  2. Identifiser §§ med lavest Eckhoff-dybde
  3. For disse §§: finn eksisterende kilder som mangler kobling
  4. Opprett nye hyperkanter
  5. Rebuild → mål delta → behold/forkast
- [ ] **2.2** `improve_forarbeider_links()`:
  - 7 proposisjoner er koblet til kapitler (grovt nivå)
  - Parse forarbeidstekster for §-referanser → koble til spesifikke §§
  - Mål: 12 → 50+ §§ med forarbeid-kobling
- [ ] **2.3** `improve_rettspraksis_links()`:
  - 54 dommer dekker 58 §§
  - Parse domstekster for §-referanser → finn nye koblinger
  - Mål: 58 → 80+ §§ med rettspraksis-kobling
- [ ] **2.4** `improve_rundskriv_links()`:
  - 21 rundskriv dekker 112 §§ — allerede bra
  - Verifiser at kryssreferanser i teksten er koblet
- [ ] **2.5** `improve_tema_consistency()`:
  - 110 foreldreløse §§ med tema-forslag klare fra diagnosen

### Fase 3: Loop-infrastruktur

- [ ] **3.1** `scripts/experiment_loop.py` med:
  - `measure()` → Eckhoff-metrikker + diagnose
  - `compare()` → delta-beregning
  - `log_result()` → append til `results.jsonl`
  - Branch-sikkerhet: nekter å kjøre utenfor `autoresearch/*`
  - `--max-cycles`, `--dry-run`, `--target`
- [ ] **3.2** Legg `results.jsonl` i `.gitignore`
- [ ] **3.3** JSONL-format:
  ```json
  {
    "cycle": 1,
    "timestamp": "2026-03-13T10:00:00",
    "target": "forarbeider-links",
    "eckhoff_before": {"avg_depth": 1.8, "sections_with_3plus": 117},
    "eckhoff_after": {"avg_depth": 2.1, "sections_with_3plus": 142},
    "status": "keep",
    "commit": "a1b2c3d",
    "description": "Koblet Ot.prp. 32 til 15 spesifikke §§ i kap 19"
  }
  ```

### Fase 4: Verifisering og merge

- [ ] **4.1** Kjør loopen med `--max-cycles 5` og verifiser
- [ ] **4.2** Kjør full benchmark før/etter
- [ ] **4.3** Manuell gjennomgang av alle Eckhoff-rangeringsendringer
- [ ] **4.4** PR fra `autoresearch/hypergraf-forbedring` → hovedbranch

## Prioritetsrekkefølge

**Hva gir størst Eckhoff-forbedring raskest?**

| Prioritet | Tiltak | Hvorfor |
|-----------|--------|---------|
| 1 | Eckhoff-vekting i rangering (Fase 1) | Bruker eksisterende data bedre |
| 2 | Forarbeider §-kobling (Fase 2.2) | Bare 12 §§ dekket, lett å utvide |
| 3 | Rettspraksis §-kobling (Fase 2.3) | 54 dommer, mange har §-refs i tekst |
| 4 | Eckhoff-metrikker (Fase 0) | Nødvendig for autonom loop |
| 5 | Loop-infrastruktur (Fase 3) | Automatiserer resten |

## Sikkerhetsmekanismer

1. **Branch-lås**: Script nekter å kjøre utenfor `autoresearch/*`
2. **Regresjon-revert**: `git reset --hard` ved dårligere metrikker
3. **Max-cycles**: Standard 20
4. **Dry-run**: `--dry-run` viser plan uten endringer
5. **Eckhoff-terskel**: Minimum 0.1 forbedring i snitt-dybde for å beholde

## Forventet utbytte

| Metrikk | Nåverdi | Mål |
|---------|---------|-----|
| Snitt Eckhoff-dybde per § | ~1.8 | ≥2.5 |
| §§ med ≥3 kildetyper | 117 (30%) | 200+ (52%) |
| Forarbeider-dekning | 12 §§ | 50+ §§ |
| Rettspraksis-dekning | 58 §§ | 80+ §§ |
| Benchmark recall | ~65% | ~75% |
