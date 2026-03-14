# Pickup-prompt: Sivilombudet-berikelse (fase 2G)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort

Alle 4 LLM-klassifiseringsbatcher er ferdig og integrert på hovedbranch:

| Batch | Type | Filer | Status |
|-------|------|-------|--------|
| 1 | Rettspraksis + forarbeider + rundskriv | 82 | ✅ Merget |
| 2 | Sivilombudet | 259 | ✅ Merget |
| 3 | KDD-tolkningsuttalelser | 703 | ✅ Merget |
| 4 | SAK10-tolkningsuttalelser | 27 | ✅ Merget |

Aktuelle metrikker (2026-03-14):

| Metrikk | Verdi |
|---------|-------|
| eckhoff_score | 0.497 |
| recall | 0.959 |
| Eckhoff snitt-dybde | 2.29 |
| §§ med ≥3 kildetyper | 38.9% (190/489) |
| Broad recall | 96% |

Hovedbranch: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

## Neste oppgave: Sivilombudet-berikelse (fase 2G)

42 av 259 sivilombudet-uttalelser er frakoblet fra hypergrafen.
To årsaker:

1. **44 filer** har PBL-1985-referanser i `law_sections` (f.eks. `pbl-7`,
   `pbl-93`) som ikke matcher PBL-2008-format → avvist av validering
2. **17 filer** mangler `law_sections` helt

Detaljert plan: `tasks/archive/plan-sivilombudet-berikelse.md`

### Steg 1 — PBL-1985 → PBL-2008 mapping i build_hypergraph.py

Legg til en mapping-dict og utvid `_kdd_law_section_to_node_id()`:

```python
PBL_1985_TO_2008 = {
    "7": "19-2",      # Dispensasjon
    "14": "11-1",     # Kommuneplan
    "20": "12-1",     # Reguleringsplan
    "25": "12-5",     # Arealformål
    "26": "12-1",     # Bebyggelsesplan
    "27-1": "27-4",   # Tilknytning vei
    "27-2": "27-1",   # Tilknytning vann/avløp
    "31": "31-2",     # Krav til eksisterende bygg
    "33": "33-1",     # Gebyr
    "63": "26-1",     # Deling av eiendom
    "66": "27-1",     # Vei og avløp
    "67": "18-1",     # Opparbeidelsesplikt
    "70": "29-4",     # Avstandskrav/plassering
    "74": "29-2",     # Estetikk/utforming
    "84": "20-5",     # Mindre tiltak
    "87": "31-2",     # Eksisterende bygg
    "88": "31-3",     # Vedlikehold
    "93": "20-1",     # Søknadsplikt
    "94": "21-4",     # Søknadsbehandling
    "95": "21-10",    # Ferdigattest
    "96": "20-1",     # Bruksendringstillatelse
    "109": "18-6",    # Refusjon
}
```

Funksjonen `_kdd_law_section_to_node_id()` må utvides med en
fallback der PBL-seksjoner som feiler validering sjekkes mot
mapping-tabellen. Se planen for detaljer.

### Steg 2 — Berik 17 filer uten law_sections

For hver av de 17 filene listet i planen:
1. Les title, summary, conclusion_summary
2. Identifiser relevante PBL/SAK10/TEK17-paragrafer
3. Legg til law_sections i frontmatter
4. Marker med `law_sections: []` hvis ikke PBL-relevant

### Steg 3 — Rebuild og mål

```bash
python scripts/build_hypergraph.py
python scripts/diagnose_hypergraph.py
python scripts/eckhoff_judge.py
```

Forventet effekt:

| Metrikk | Nå | Mål |
|---------|-----|-----|
| Frakoblede sivilombudet | 42 | < 10 |
| Sivilombudet med lovkobling | 217 (84%) | 250+ (96%) |
| PBL-1985-referanser løst | 0 | 44 |
| Filer uten law_sections | 17 | 0 |

### Steg 4 — Oppdater PICKUP_PROMPT.md

Etter berikelse, oppdater denne filen med neste oppgave.
Aktuelle kandidater:
- Kryssreferanse-resolusjon (53 §§ med jf.-refs)
- DiBK-veiledere (mangler helt)
- Gold doc refresh + benchmark-ekspansjon

## Nøkkelfiler

- scripts/build_hypergraph.py — mapping + fallback (linje 827-841)
- tasks/archive/plan-sivilombudet-berikelse.md — detaljert plan
- scripts/diagnose_hypergraph.py — Eckhoff-dekning
- scripts/eckhoff_judge.py — evaluering
- data/tolkningsuttalelser/sivilombudet/ — 259 filer
```
