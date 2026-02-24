# Byggsok — Oppgaveoversikt

> Sist oppdatert: 2026-02-24
> Formål: Holde oversikt over aktive oppgaver og teknisk gjeld.

---

## Aktive oppgaver — Prioritert

### P1: Refaktorer hypergrafen til å kun lese fra `data/` ⚡ HØYESTE PRIORITET

**Status:** Ikke startet
**Kompleksitet:** Middels
**Branch:** `claude/cleanup-duplicate-code-COgIN`

#### Problemet

`build_hypergraph.py` leser tolkningsuttalelser fra to steder:

1. **`tolkningsuttalelser/pbl/`** (301 rå-filer) via `process_source()` — bruker `_index.yaml`
2. **`data/tolkningsuttalelser/kdd/`** (704 strukturerte filer) via `process_kdd_source()` — bruker frontmatter

De 704 KDD-filene er *beriket versjon* av de 301 rå PBL-filene (pluss 403 duplikater
på tvers av temaer). De inneholder alt innholdet fra rå-filene pluss:
- YAML-frontmatter med `summary`, `question_summary`, `conclusion_summary`
- Tema-organisering i 27 kategorier
- Strukturerte `law_sections` og `topics`

**Mål:** Hypergrafen skal kun rute til `data/`-strukturen. Rå-filene i
`tolkningsuttalelser/pbl/` beholdes som arkiv, men hypergrafen skal ikke
lese dem. SAK10 og sivilombudet beholder nåværende ruting inntil de også
konverteres til `data/`-strukturen.

#### Implementeringsplan

| # | Steg | Beskrivelse |
|---|------|-------------|
| 1 | Fjern PBL fra `LAW_SOURCES` | Ta ut `pbl`-entry fra listen i `build_hypergraph.py` |
| 2 | Utvid `process_kdd_source()` | Oppdater til å håndtere alle 704 KDD-filer (i dag bare 9) |
| 3 | Oppdater node-IDer | KDD-filer bruker `dok:data:` prefix — sørg for konsistens |
| 4 | Oppdater `hypergraph_query.py` | `lookup_document()` må finne KDD-noder korrekt |
| 5 | Rebuild og verifiser | Bygg hypergraf, sjekk at alle paragrafoppslag fungerer |
| 6 | Oppdater statistikk | Verifiser at nøkkeltall stemmer etter migreringen |

#### Risiko
- KDD-filene finnes i **27 tema-mapper**, noen filer duplisert på tvers (samme uttalelse i flere temaer)
- Må sikre at duplikater håndteres (én node per unikt dokument, ikke per filforekomst)
- Kryssreferanser mellom dokumenter bruker `_index.yaml`-baserte IDer — må migrere

---

### P2: Konsolider rot-skript til `scripts/`

**Status:** Ikke startet
**Kompleksitet:** Lav

10 Python-skript ligger i rot-mappen som burde organiseres:

```
ROOT (flyttes → scripts/):
├── convert_pbl_to_kdd.py          (14.9 KB)
├── convert_pbl_to_structured.py   (7.8 KB)
├── fill_summaries_heuristic.py    (5.3 KB)
├── fill_summaries_interactive.py  (6.0 KB)
├── generate_index.py              (22.7 KB)
├── generate_summaries_batch.py    (8.8 KB)
├── prepare_all_batches.py         (6.1 KB)
├── process_all_batches.py         (7.5 KB)
├── process_batches_direct.py      (5.4 KB)
└── verify_themes.py               (5.3 KB)
```

Flere av disse (6 stk) er varianter av batch-prosessering fra massekonverteringen
og kan arkiveres til `scripts/archive/` eller slettes:
- `fill_summaries_heuristic.py`
- `fill_summaries_interactive.py`
- `generate_summaries_batch.py`
- `prepare_all_batches.py`
- `process_all_batches.py`
- `process_batches_direct.py`

Beholdes (flyttes til `scripts/`):
- `convert_pbl_to_kdd.py` — hovedverktøy for konvertering
- `convert_pbl_to_structured.py` — fase 1-konvertering
- `generate_index.py` — genererer `_index.yaml`
- `verify_themes.py` — tema-validering

Også: `batch_prompt_sample_10.txt` og `batch_prompts/` kan arkiveres.

---

### P3: Slå sammen konverteringsdokumentasjon

**Status:** Ikke startet
**Kompleksitet:** Lav

`CONVERSION_GUIDE.md` og `README_CONVERSION.md` dekker samme konverteringsprosess
med litt ulikt format. Slå sammen til én fil (`docs/conversion-guide.md` eller bare
beholde `CONVERSION_GUIDE.md` og slette den andre).

---

### P4: Konverter SAK10 og sivilombudet til `data/`-strukturen

**Status:** Ikke startet
**Kompleksitet:** Middels
**Avhenger av:** P1 (KDD-migrering fungerer først)

Etter at PBL er migrert til KDD-format, bør SAK10 (27 filer) og sivilombudet
(261 filer) også konverteres til `data/`-strukturen med frontmatter.
Når alle tre er migrert kan `process_source()` og `LAW_SOURCES` fjernes helt.

---

### P5: Splitt `tolker` i finere kanttyper

**Status:** Ikke startet
**Prioritet:** Middels
**Kompleksitet:** Lav

Relasjonstypen `tolker` er for grov. Nye kanttyper:
- `presiserer` — klargjør innhold
- `innskrenker` — begrenser rekkevidde
- `utvider` — gir videre anvendelse

Se detaljer i den opprinnelige Oppgave F-beskrivelsen.

---

### P6: Konflikt-kanter for nøkkelparagrafer

**Status:** Ikke startet
**Prioritet:** Lav

Modeller motstridende tolkninger eksplisitt. Kandidat: §19-2, §29-4, §1-8.
Se detaljer i den opprinnelige Oppgave G-beskrivelsen.

---

### P7: Live evaluering av spørsmålsklassifisering (H.6)

**Status:** Ikke startet
**Prioritet:** Middels

Kjør 20-30 spørsmål mot ekte Haiku API og verifiser presisjon, recall, latens.
Evalueringssett er definert i den opprinnelige Oppgave H-beskrivelsen.

---

### P8: MCP-server (H.8)

**Status:** Ikke startet
**Prioritet:** Middels

Eksponer `resolve_question()`, `lookup_section()`, `search()` som MCP-verktøy
for direkte bruk fra Claude Code og andre MCP-klienter.

---

## Gjennomført arbeid — Sammendrag

### Fase 1: Grunnleggende hypergraf (A-E) — FERDIG

| Oppgave | Hva | PR |
|---------|-----|----|
| A | Utvid konseptbibliotek + multi-tema | #8 |
| B | Fulltekstsøk + relevansvekting | #9 |
| C | Kryssreferanser + fantom-noder | merget |
| D | Typede relasjoner i hyperkanter | #13 |
| E | Integrer Sivilombudet (261 uttalelser) | #14 |

### Fase 2: Kildeutvidelse — DELVIS

| Kilde | Status |
|-------|--------|
| Sivilombudet (261) | Integrert |
| Rettspraksis (36 dommer) | Integrert i `data/rettspraksis/` |
| Rundskriv (21 stk) | Integrert i `data/rundskriv/` |
| Statsforvalteren | Research ferdig — ingen sentral database |
| DiBK-veiledninger | Research ferdig — krever web-scraping |
| Forarbeider | 2 av ~8 integrert |

### Fase 3: data/-treet i hypergrafen — FERDIG

Alle kildetyper i `data/` integrert: lovtekster (8), forskrifter (3),
forarbeider (2), rundskriv (21), rettspraksis (36), KDD-uttalelser (9 kuraterte).

### Fase 4: Spørsmålsruting (Oppgave H) — KJERNE FERDIG

`classifier.py` + `resolve_question()` + CLI `ask`-kommando implementert.
Gjenstår: live evaluering (P7) og MCP-server (P8).

### Fase 5: Massekonvertering PBL → KDD — FERDIG

301 PBL-filer konvertert til 704 strukturerte KDD-filer med sammendrag,
organisert i 27 tema-kategorier. Ikke integrert i hypergraf ennå (→ P1).

---

## Nøkkeltall

| Metrikk | Verdi |
|---------|-------|
| Noder i hypergraf | ~1 836 |
| Hyperkanter | ~1 358 |
| PBL-tolkningsuttalelser (rå) | 301 |
| KDD-tolkningsuttalelser (strukturert) | 704 |
| SAK10-tolkningsuttalelser | 27 |
| Sivilombudet-uttalelser | 261 |
| Rettspraksis | 36 (20 HR + 16 LG) |
| Rundskriv | 21 |
| Lovparagrafer dekket | 469 (PBL 236, SAK10 100, TEK17 133) |
