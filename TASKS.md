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

### P9: SAK10 — Manglende paragrafer og veiledningstekster

**Status:** Ferdig ✅
**Kompleksitet:** Høy (mange deloppgaver)
**Branch:** `claude/sak10-missing-paragraphs-vcvdK`
**Dato:** 2026-02-24

#### Sammendrag

SAK10 har 100 paragrafer i `sak10_struktur.yaml`. **39 av disse** har
tilknyttede dokumenter (tolkningsuttalelser, KDD, rettspraksis, etc.) i
hypergrafen. **61 paragrafer er isolerte noder** uten noen koblinger.

Veiledningstekster under `data/forskrift/sak10/` dekker kun **1 av 20 kapitler**
(kap. 2-4). De resterende 19 kapitlene mangler helt.

#### A. Paragrafer uten tilknyttede dokumenter (65 av 100)

| Kap. | Paragrafer UTEN dokumenter | Antall |
|------|----------------------------|--------|
| 1 | §§ 1-1, 1-2, 1-3, 1-4, 1-5 | 5 |
| 4 | § 4-4 | 1 |
| 5 | §§ 5-1, 5-3, 5-5 | 3 |
| 6 | §§ 6-1, 6-5 (opphevet), 6-6 | 3 |
| 7 | §§ 7-5, 7-6 | 2 |
| 8 | § 8-2 | 1 |
| 9 | §§ 9-2, 9-3 | 2 |
| 10 | §§ 10-1, 10-2 | 2 |
| 11 | § 11-4 | 1 |
| 12 | §§ 12-3, 12-4, 12-5 | 3 |
| 13 | §§ 13-1, 13-1a, 13-1b, 13-2, 13-3, 13-4, 13-6, 13-6a, 13-7, 13-8, 13-9 | 11 |
| 14 | §§ 14-1, 14-4, 14-5, 14-6, 14-7, 14-8 | 6 |
| 15 | §§ 15-2, 15-3 | 2 |
| 16 | § 16-3 | 1 |
| 17 | §§ 17-1 – 17-10 (alle) | 10 |
| 18 | §§ 18-1 (opphevet), 18-2 | 2 |
| 19 | §§ 19-1 – 19-6 (alle) | 6 |
| 20 | §§ 20-1 – 20-4 (alle) | 4 |
| **Totalt** | | **65** |

**Paragrafer MED dokumenter (35):** §§ 2-1, 2-2, 3-1, 3-2, 4-1, 4-2, 4-3,
5-2, 5-4, 6-2, 6-3, 6-4, 6-7, 6-8, 6-9, 7-1, 7-2, 7-3, 7-4, 8-1, 9-1, 9-4,
11-1, 11-2, 11-3, 11-5, 12-1, 12-2, 12-6, 13-5, 14-2, 14-3, 15-1, 16-1, 16-2.

#### B. Manglende veiledningstekster (19 av 20 kapitler)

`data/forskrift/sak10/` har kun **1 innholdsfil**: `kap02-04-soeknadssystemet.md`
(dekker kap. 2-4). `_index.yaml` lister 8 kapitler som «planlagt» men ingen er skrevet.

| Prioritet | Kapittel | Tema | Begrunnelse |
|-----------|----------|------|-------------|
| Høy | Kap. 1 | Generelle bestemmelser | Grunnleggende definisjoner, virkeområde |
| Høy | Kap. 5 | Søknad og dokumentasjon | Praktisk viktig for søkere |
| Høy | Kap. 6 | Kommunens saksbehandling | Mye tolkningspraksis allerede |
| Høy | Kap. 7 | Tidsfrister | Mange tilknyttede dokumenter (§7-1 har 14) |
| Middels | Kap. 8 | Ferdigstillelse | Ferdigattest, FDV-dokumentasjon |
| Middels | Kap. 9 | Foretak og tiltaksklasser | Viktig for ansvarlige foretak |
| Middels | Kap. 10 | Kvalitetssikring | Utfyller kap. 9 |
| Middels | Kap. 11 | Utdanning og praksis | Kompetansekrav |
| Middels | Kap. 12 | Ansvar | Ansvarsfordeling |
| Middels | Kap. 13 | Sentral godkjenning | Nesten helt uten koblinger (11 av 12 §§) |
| Middels | Kap. 14 | Kontroll | Uavhengig kontroll |
| Lav | Kap. 15 | Tilsyn | Kommunalt tilsyn |
| Lav | Kap. 16 | Overtredelsesgebyr | Har noen tolkningsuttalelser |
| Lav | Kap. 17 | Refusjon | Alle 10 §§ isolerte, teknisk område |
| Lav | Kap. 18 | Utbyggingsavtaler | § 18-1 opphevet, § 18-2 enkel unntak |
| Lav | Kap. 19 | Pålegg bevaringsverdige bygg | Alle 6 §§ isolerte, nisjefelt |
| Lav | Kap. 20 | Ikrafttreden/overgang | Overgangsbestemmelser, lavt behov |

#### C. Datakvalitet — fiks

- [x] **Fjern anomal node `lov:sak10§13-10`** — Fjernet fra KDD-filer og lagt til phantom-cleanup i build_hypergraph.py som validerer mot struktur-YAML.
- [ ] **`_index.yaml` mangler kapitler** — Bare kap. 1-5, 11-13 er listet. Kap. 6-10, 14-20 mangler helt.

#### Oppgaveliste

**Fase 1: Datakvalitet og opprydding** ✅
- [x] Fjern `lov:sak10§13-10` fra hypergrafen (populert law_sections i KDD-dok)
- [x] Utvid `data/forskrift/sak10/_index.yaml` med alle 20 kapitler
- [x] Verifiser at opphevede paragrafer (§6-5, §18-1) er korrekt merket

**Fase 2: Veiledningstekster — høy prioritet** ✅
- [x] Skriv `kap01-generelle-bestemmelser.md` (definisjoner, virkeområde)
- [x] Skriv `kap05-soknad-og-dokumentasjon.md` (søknadskrav, nabovarsling)
- [x] Skriv `kap06-kommunens-saksbehandling.md` (forhåndskonferanse, rammetillatelse)
- [x] Skriv `kap07-tidsfrister.md` (saksbehandlingsfrister)

**Fase 3: Veiledningstekster — middels prioritet** ✅
- [x] Skriv `kap08-ferdigstillelse.md`
- [x] Skriv `kap09-foretak-og-tiltaksklasser.md`
- [x] Skriv `kap10-kvalitetssikring.md`
- [x] Skriv `kap11-utdanning-og-praksis.md`
- [x] Skriv `kap12-ansvar.md`
- [x] Skriv `kap13-sentral-godkjenning.md`
- [x] Skriv `kap14-kontroll.md`

**Fase 4: Veiledningstekster — lav prioritet** ✅
- [x] Skriv `kap15-tilsyn.md`
- [x] Skriv `kap16-overtredelsesgebyr.md`
- [x] Skriv `kap17-refusjon.md`
- [x] Skriv `kap18-utbyggingsavtaler.md`
- [x] Skriv `kap19-bevaringsverdige-bygninger.md`
- [x] Skriv `kap20-ikrafttreden.md`

**Fase 5: Koble tolkningsuttalelser til flere paragrafer** — FERDIG
- [x] Gjennomgå eksisterende 27 SAK10-tolkningsuttalelser for sekundærkoblinger
  - 5 nye SAK10-paragrafer i _index.yaml (§§ 9-1, 11-1, 11-3, 11-5, 6-7)
- [x] Koble KDD-uttalelser som omhandler SAK10-temaer (ansvar, kontroll, etc.)
  - 201 filer oppdatert med 231 nye SAK10 law_sections
- [x] Koble relevante sivilombudet-uttalelser til SAK10-paragrafer
  - 13 filer oppdatert, regex forbedret for flere varianter
- [x] Kjør `build_hypergraph.py` og verifiser nye koblinger
- [x] Oppdater nøkkeltall i `CLAUDE.md` og `TASKS.md`
  - SAK10 §§ med dokumenter: 35 → 40 (5 nye paragrafer dekket)

**Fase 6: Verifiser og oppdater** ✅
- [x] Fiks anomal node `lov:sak10§13-10` — fjernet fra KDD-filer, lagt til phantom-cleanup i build_hypergraph.py
- [x] Rebuild hypergraf og verifiser at 13-10 er borte (også fjernet phantom TEK17 §§ 7-27, 7-28)
- [x] Oppdater nøkkeltall i CLAUDE.md og TASKS.md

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
| Forarbeider (7 proposisjoner) | Integrert i `data/forarbeider/` |

### Fase 3: data/-treet i hypergrafen — FERDIG

Alle kildetyper i `data/` integrert: lovtekster (8), forskrifter (3),
forarbeider (7), rundskriv (21), rettspraksis (36), KDD-uttalelser (9 kuraterte).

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
| Noder i hypergraf | 1 841 |
| Hyperkanter | 1 379 |
| PBL-tolkningsuttalelser (rå) | 301 |
| KDD-tolkningsuttalelser (strukturert) | 704 |
| SAK10-tolkningsuttalelser | 27 |
| Sivilombudet-uttalelser | 259 |
| Rettspraksis | 36 (20 HR + 16 LG) |
| Rundskriv | 21 |
| Lovparagrafer dekket | 549 (PBL 316, SAK10 100, TEK17 133) |
| Lovparagrafer med dokumenter | 312 (SAK10: 39 av 100) |
| SAK10 veiledningstekster | 20 av 20 kapitler ✅ |
