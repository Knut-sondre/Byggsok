# Byggsok — Oppgaveoversikt

> Sist oppdatert: 2026-02-27
> Formål: Holde oversikt over aktive oppgaver og teknisk gjeld.

---

## Aktive oppgaver — Prioritert

### P0: Verifiser og oppdater lovtekster mot Lovdata ✅ FERDIG

**Status:** Ferdig ✅
**Kompleksitet:** Middels–Høy
**Branch:** `claude/integrate-lovdata-texts-0EV5l`
**Dato:** 2026-02-27

#### Problemet

Lovtekstene i `data/lov/` og `data/forskrift/` er **ufullstendige og delvis
feilsiterte**. De er oppsummeringer/parafraseringer — ikke ordrett lovtekst
fra Lovdata. Dette fører til:

1. **Feil i spørsmålsklassifisering:** § 1-7 (Felles behandling av plan- og
   byggesak) manglet teksten om rammetillatelse, slik at paragrafen ble usynlig
   for spørsmål om rammesøknad før reguleringsplan.
2. **Manglende krysshenvisninger:** Når lovteksten mangler «jf. §§ 12-15 og
   21-4», mister hypergrafen viktige koblinger.
3. **Manglende paragrafer:** 39 paragrafer finnes i strukturfilene men ikke
   i markdown-filene (20 PBL, 8 SAK10, 11 TEK17).

**Intern konsistenssjekk avdekket:**

| Lov | Manglende §§ | Eksempler |
|-----|-------------|-----------|
| PBL | 20 | §§ 20-7–20-10, 29-7a–c, 31-7–31-14, 32-8a |
| SAK10 | 8 | §§ 2-1, 2-2, 3-1, 3-2, 4-1–4-4 |
| TEK17 | 11 | §§ 5-6–5-9, 11-9–11-11, 11-14–11-17 |

#### Løsning: Tre-stegs verktøykjede

Lovdata åpnet i november 2025 et **gratis API** (NLOD 2.0-lisens) med alle
gjeldende lover og forskrifter:

| Skript | Formål |
|--------|--------|
| `scripts/fetch_lovdata.py` | Henter offisielle lovtekster fra Lovdata API (`gjeldende-lover.tar.bz2` + `gjeldende-sentrale-forskrifter.tar.bz2`), parser XML, lagrer JSON i `lovdata_cache/` |
| `scripts/verify_law_texts.py` | Sammenligner våre markdown-filer mot Lovdata-cache, genererer avviksrapport med diff og alvorlighetsgradering |
| `scripts/update_law_texts.py` | Oppdaterer lovtekst i markdown-filene mens den **bevarer Merknader-seksjoner**. Støtter `--dry-run`, `--law`, `--section` |

#### Oppgaveliste

**Fase 1: Verktøy** ✅
- [x] Lage `scripts/fetch_lovdata.py` (nedlasting + XML-parsing)
- [x] Lage `scripts/verify_law_texts.py` (sammenligning + rapport)
- [x] Lage `scripts/update_law_texts.py` (oppdatering med Merknader-bevaring)
- [x] Intern konsistenssjekk (`--self-check`)

**Fase 2: Hente og verifisere** ✅
- [x] Kjøre `fetch_lovdata.py` — JSON lagret i `data/lovdata_cache/`
- [x] Verifisere at parseren håndterer Lovdata-formatet korrekt
- [x] Generere full avviksrapport

**Fase 3: Oppdatere lovtekster** ✅
- [x] Lage `scripts/update_law_chapters.py` — nytt script som oppdaterer kapittel-MD
- [x] Oppdatere PBL: 210 oppdatert, 36 nye, 1 opphevet (247 totalt)
- [x] Oppdatere SAK10: 91 oppdatert, 10 nye, 3 opphevet (104 totalt)
- [x] Oppdatere TEK17: 121 oppdatert, 11 nye, 1 opphevet (133 totalt)
- [x] Alle Merknader-seksjoner bevart uendret
- [x] Opphevede paragrafer markert med *Opphevet*

**Fase 4: Rebuild og verifisere** ✅
- [x] `build_hypergraph.py` utvidet med `inject_lovdata_texts()` for full_text
- [x] Rebuild hypergrafen — 459 av 469 lovnoder har nå full_text
- [x] Oppdatere nøkkeltall i CLAUDE.md og TASKS.md

#### Bruk

```bash
# Steg 1: Hent offisielle tekster (krever nettverkstilgang til api.lovdata.no)
python scripts/fetch_lovdata.py

# Steg 2: Generer avviksrapport
python scripts/verify_law_texts.py

# Steg 3: Forhåndsvis endringer
python scripts/update_law_texts.py --dry-run

# Steg 4: Oppdater (paragraf for paragraf eller alt)
python scripts/update_law_texts.py --law pbl --section 1-7
python scripts/update_law_texts.py
```

#### Hvorfor dette er høyeste prioritet

Alle andre forbedringer (bedre tematisering, krysslov-koblinger, ny rettspraksis)
bygger på at **lovteksten er korrekt**. Feil i lovteksten propagerer gjennom
hele systemet — fra nøkkelordsøk til LLM-klassifisering til brukersvar.
Korrekt lovtekst er grunnmuren alt annet hviler på.

---

### P1: Refaktorer hypergrafen til å kun lese fra `data/` ⚡ FERDIG ✅

**Status:** Ferdig ✅
**Kompleksitet:** Middels
**Branch:** `claude/refactor-hypergraph-pbl-wTdC7`
**Dato:** 2026-02-25

#### Hva ble gjort

PBL-tolkningsuttalelser leses nå kun fra `data/tolkningsuttalelser/kdd/` (KDD-format).
Legacy-lesing fra `tolkningsuttalelser/pbl/` via `process_source()` er fjernet.

**Endringer i `build_hypergraph.py`:**
- PBL fjernet fra `LAW_SOURCES` (kommentert ut, `process_source()` beholdt for fremtidig bruk)
- `process_kdd_source()` refaktorert med deduplicering: 704 filer → 341 unike dokumenter
- Temaer merges fra alle forekomster i ulike tema-mapper
- Kryssreferanser ekstraheres nå fra KDD body-tekst (124 løst, 149 droppet)
- Regex-basert paragrafekstraksjon supplerer frontmatter `law_sections`
- Tema-noder opprettes eksplisitt (var tidligere avhengig av `process_source()`)

**Endringer i `hypergraph_query.py`:**
- `_resolve_doc_id()` helper: resolves legacy PBL-IDer via case_reference reverse lookup
- `lookup_document()` og `related_documents()` bruker ny resolver
- Reverse-indeks `_ref_to_doc_id` for oppslag fra gammel ID → ny KDD-ID

#### Resultat (før → etter)

| Metrikk | Før | Etter | Merknad |
|---------|-----|-------|---------|
| Dokumenter | 927 | 627 | -300 PBL-duplikater fjernet |
| Hyperkanter | 1 440 | 781 | Dedup + fjernet PBL-duplikater |
| §§ med dokumenter | 232 | 252 | +20 fra regex-ekstraksjon |
| Temaer | 34 | 34 | Bevart |
| Begreper | 82 | 82 | Bevart |
| Kryssreferanser løst | 115 | 124 | +9 fra KDD body-tekst |
| Gamle `dok:`-noder | 300 | 0 | Alle migrert til `dok:data:kdd-...` |
| CLI bakoverkompatibilitet | — | ✅ | `doc 08_2303-11` fungerer |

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
- [x] **`_index.yaml` mangler kapitler** — Alle 20 kapitler er nå listet i `data/forskrift/sak10/_index.yaml`.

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

### P10: Rundskriv — Synliggjør tema-koblinger i hypergrafen ⚡ RASK GEVINST

**Status:** Ferdig ✅
**Kompleksitet:** Lav (kodeendring i `build_hypergraph.py`)
**Dato:** 2026-02-25

#### Problemet

21 rundskriv finnes som noder i hypergrafen, men `topics:`-feltet i
`data/rundskriv/_index.yaml` blir **ikke konvertert til tema-koblinger** av
`build_hypergraph.py`. Rundskriv har 45+ tema-referanser i YAML som er helt
usynlige i grafen.

**Eksempel:** H-8/15 (Avstandskrav) har `topics: [avstand-hovedregel,
frittliggende-smaabygg, nabosamtykke-plassering]` i YAML, men disse kobles
aldri til tema-noder i hyperkantene.

**Årsak:** `process_data_tree()` (linje ~700-827) leser `topics:` fra
frontmatter kun for rettspraksis (linje ~800). For rundskriv settes
relasjonstype til `veileder` uten tema-prosessering.

#### Implementeringsplan

| # | Steg |
|---|------|
| 1 | Utvid `process_data_tree()` til å lese `topics:` fra `_index.yaml` for rundskriv |
| 2 | Konverter topics→temaer via eksisterende tema-mapping (som KDD bruker) |
| 3 | Inkluder tema-koblinger i hyperkantene for rundskriv |
| 4 | Rebuild og verifiser at rundskriv dukker opp i tema-spørringer |

**Resultat:** 43 nye tema-kanter for 21 rundskriv.

---

### P11: Forarbeider — Legg til tema-koblinger ⚡ RASK GEVINST

**Status:** Ferdig ✅
**Kompleksitet:** Lav (kodeendring + YAML-oppdatering)
**Dato:** 2026-02-25

#### Problemet

7 forarbeider-dokumenter finnes og dekker 20+ kapitler via `covers:`-feltet,
men har ingen tema-koblinger. Kun 2 hyperkanter refererer forarbeider.

#### Implementeringsplan

| # | Steg |
|---|------|
| 1 | Legg til `topics:`-felt i `data/forarbeider/_index.yaml` for hvert dokument |
| 2 | Utvid `process_data_tree()` til å konvertere topics→temaer for forarbeider |
| 3 | Vurder å legge til NOU 2003:24 og NOU 2005:12 (planlagt men ikke skrevet) |
| 4 | Rebuild og verifiser |

**Forarbeider og foreslåtte temaer:**

| Dokument | Dekker | Foreslåtte temaer |
|----------|--------|-------------------|
| Ot.prp. 32 (2007-2008) | pbl kap. 19 | dispensasjon |
| Ot.prp. 45 (2007-2008) | pbl kap. 20,21,22,27,29,31,32 | soknadsplikt, saksbehandling, ansvarsrett, ulovlighetsoppfoelging |
| Prop. 99 L (2013-2014) | pbl kap. 20,22 + sak10 kap. 4 | soknadsplikt, unntak-soknadsplikt |
| Prop. 110 L (2016-2017) | pbl kap. 12,19 | plankrav, dispensasjon |
| Prop. 64 L (2020-2021) | pbl kap. 31 | eksisterende-byggverk |
| Prop. 122 L (2009-2010) | pbl kap. 22,23,24 | ansvarsrett |
| Prop. 169 L (2020-2021) | pbl kap. 19 | dispensasjon |

**Resultat:** 18 nye tema-kanter for 7 forarbeider. Totalt P10+P11: 61 nye tema-kanter.

---

### P12: Audit 92 dokumenter med `source: null`

**Status:** Ferdig ✅
**Kompleksitet:** Middels
**Dato:** 2026-02-25

#### Problemet

92 dokumenter (8.9% av totalen) hadde `source: null` og var fullstendig isolerte.

#### Analyse

- **91 phantom-noder** (`dok:missing:*`): Opprettet av kryssreferanse-resolusjon for
  eksterne saker som ikke finnes i repositoriet. Disse var kun referert fra
  `cross_references` i hyperkanter — aldri som dokumenter i egne hyperkanter.
- **1 KDD README-fil** (`dok:data:kdd-2026-readme`): Feilaktig prosessert som
  tolkningsuttalelse.

#### Løsning

- Filtrerer ut README-filer i `process_kdd_source()`
- Phantom-noder fjernet ved å endre `resolve_cross_references()` til å droppe
  uløselige referanser (se P13)

**Resultat:** source:null redusert fra 92 → 0.

---

### P13: Resolv 101 brutte kryssreferanser

**Status:** Ferdig ✅
**Kompleksitet:** Middels
**Dato:** 2026-02-25

#### Problemet

101 kryssreferanser i hyperkantene pekte til dokumenter som ikke finnes i grafen
(f.eks. `dok:missing:89-2592`). Disse var brutte lenker som svekket
navigasjonsevnen.

#### Analyse

- Alle 91 unike referanser ble sjekket mot `tolkningsuttalelser/pbl/` og
  `data/tolkningsuttalelser/kdd/` — **ingen matchet**
- Referansene peker til eksterne departementssaker som ikke er inkludert i
  repositoriet (referanseperiode: 1987–2024)

#### Løsning

- `resolve_cross_references()` dropper nå uløselige referanser i stedet for
  å opprette phantom-noder (`dok:missing:*`)
- Tomme `cross_references`-lister fjernes fra hyperkanter
- Droppede referanser logges til `unresolved_references.json` for fremtidig berikelse

**Resultat:** Brutte kryssreferanser: 101 → 0. Phantom-noder: 91 → 0.

---

### P14: PBL plandelen — Rettspraksis og tolkningsdekning

**Status:** Ikke startet
**Kompleksitet:** Høy (research + dataproduksjon)
**Dato:** 2026-02-24

#### Problemet

Hele PBL plandelen (§§ 3-14, ~25% av loven) har nesten **ingen rettspraksis**
og svak tolkningsdekning i hypergrafen. Viktige kapitler uten dekning:

| Kapittel | Tema | Paragrafer | Rettspraksis |
|----------|------|-----------|--------------|
| Kap. 3 | Oppgaver og myndighet | 7 §§ | 0 |
| Kap. 4 | Utredningskrav | 3 §§ | 0 |
| Kap. 5 | Medvirkning | 7 §§ | 0 |
| Kap. 6-10 | Statlig/regional/kommunal planstrategi | ~15 §§ | 0 |
| Kap. 11 | Kommuneplan (**17 §§**) | Mest brukt plantype | 0 |
| Kap. 13 | Midlertidig forbud | 2 §§ | 0 |
| Kap. 14 | Konsekvensutredninger | 3 §§ | 0 |

Andre PBL-hull med manglende rettspraksis:
- §§ 22 (Sentral godkjenning), 24 (Kvalitetssikring), 25 (Tilsyn) — ingen
- §§ 27-28 (Infrastruktur, byggetomta) — sparsomt
- §§ 30 (Særskilte tiltak) — ingen

#### Implementeringsplan

| # | Steg |
|---|------|
| 1 | Research rettspraksis for planvedtak i Lovdata/domstolene |
| 2 | Prioriter: kap. 11 (kommuneplan), kap. 12 (reguleringsplan) |
| 3 | Skriv strukturerte rettspraksis-filer med frontmatter |
| 4 | Koble eksisterende tolkningsuttalelser som omhandler plansaker |
| 5 | Opprett nye temaer for plandelen (se P17) |

**Estimert effekt:** 10-20 nye rettspraksis-noder + koblinger

---

### P15: Tematiser 397 utaggede dokumenter

**Status:** Ikke startet
**Kompleksitet:** Middels
**Dato:** 2026-02-24

#### Problemet

29.3% av dokumentene (397 stk) har 0 temaer. De er koblet til paragrafer og
begreper, men mangler i det tematiske nettverket. Spesielt:

- **164 KDD-dokumenter i kategorien «øvrig»** som trenger omfordeling til
  eksisterende eller nye temaer
- Mange dokumenter som handler om klart identifiserbare temaer (dispensasjon,
  avstand, etc.) men aldri ble tagget

#### Implementeringsplan

| # | Steg |
|---|------|
| 1 | Analyser de 164 «øvrig»-dokumentene — identifiser passende temaer |
| 2 | For resten: bruk `law_sections` til å inferere temaer automatisk |
| 3 | Oppdater frontmatter i kildefilene |
| 4 | Rebuild og verifiser at tema-fordeling er mer balansert |

**Estimert effekt:** ~400 nye tema-kanter, bedre tematisk navigasjon

---

### P16: Re-tematiser sivilombudet-uttalelser

**Status:** Ferdig ✅
**Kompleksitet:** Middels
**Dato:** 2026-02-25

#### Problemet

43 av 259 sivilombudet-uttalelser hadde kun temaet «saksbehandling» uten
mer spesifikke undertemaer. (Ytterligere 171 hadde saksbehandling pluss
andre temaer, og 45 hadde andre temaer uten saksbehandling.)

#### Løsning

- Bygget paragraf→tema-mapping basert på eksisterende tema-fordeling i
  hypergrafen (hvilke temaer som oftest brukes med hvilke paragrafer)
- Inkluderte mapping for gamle PBL-1985 seksjoner (§§ 7, 66, 70, 93, 95, 96)
- Oppdaterte frontmatter i 32 sivilombudet-filer med 45 nye tema-tilordninger
- 11 filer gjenstår med kun saksbehandling (gamle PBL-referanser uten klar mapping)

**Resultat:**
- Kun saksbehandling: 43 → 11 (74% reduksjon)
- Sivilombudet med spesifikke temaer: 216 → 248

---

### P17: Opprett nye temaer for manglende juridiske områder

**Status:** Ikke startet
**Kompleksitet:** Lav
**Dato:** 2026-02-24

#### Problemet

26 temaer finnes, men viktige juridiske områder mangler:

| Foreslått tema | Relevante paragrafer | Begrunnelse |
|----------------|---------------------|-------------|
| kommuneplan | pbl kap. 11 (17 §§) | Mest brukt plantype, null dekning |
| reguleringsplan | pbl kap. 12 (15 §§) | Grunnlag for byggesak |
| medvirkning | pbl kap. 5 (7 §§) | Rettssikkerhetsgaranti |
| konsekvensutredning | pbl kap. 14 | Viktig for større tiltak |
| klage | pbl + fvl | Hyppig prosessuelt tema |
| brannkrav | tek17 kap. 11 (17 §§) | Kritisk sikkerhetskrav |
| universell-utforming | tek17 kap. 12 | Tilgjengelighetskrav |
| energikrav | tek17 kap. 14 | Økende klimarelevans |
| kvalitetssikring | pbl kap. 24 + sak10 kap. 10 | Krysslov-tema |

#### Implementeringsplan

| # | Steg |
|---|------|
| 1 | Definer temaer med `id`, `title`, `description`, `paragraphs` |
| 2 | Legg til i `_index.yaml` for tolkningsuttalelser |
| 3 | Koble eksisterende dokumenter til nye temaer |
| 4 | Rebuild og verifiser |

**Estimert effekt:** ~9 nye tema-noder + koblinger til eksisterende dokumenter

---

### P18: Styrk krysslov-koblinger

**Status:** Ferdig
**Kompleksitet:** Middels
**Dato:** 2026-02-25

#### Problemet (opprinnelig analyse)

Opprinnelig rapport påsto 11.6% krysslov-koblinger og 91.4% `tolker`. Faktisk
baseline (før P18) var allerede bedre: 30.2% krysslov-koblinger, 74.9% `tolker`,
14.3% `utfyller`. Likevel manglet:
- SAK10 kap 14 (kontroll) → TEK17 kap 11 (brann): 0 koblinger
- Triple-lov-kanter (pbl+sak10+tek17): kun 31 stk
- 3 temaer uten TEK17-kobling: bortfall-av-tillatelse, gebyr, nabovarsling
- 18 dokumenter med tomme `law_sections` i frontmatter

#### Implementering

| # | Steg | Status |
|---|------|--------|
| 1 | Analysert alle 8 temaer for TEK17-relevans | ✅ |
| 2 | Lagt til `CROSS_LAW_SAK10_TEK17`-tabell i `build_hypergraph.py` | ✅ |
| 3 | Implementert `enrich_cross_law_refs()` for automatisk berikelse | ✅ |
| 4 | Oppdatert frontmatter i 18 dokumenter med manglende `law_sections` | ✅ |
| 5 | Rebuild og verifisert krysslov-statistikk | ✅ |

#### Resultater

| Metrikk | Før P18 | Etter P18 | Endring |
|---------|---------|-----------|---------|
| `utfyller`-relasjoner | 390 (14.3%) | 448 (16.1%) | +58 |
| Triple-lov (pbl+sak10+tek17) | 31 | 52 | +21 (+68%) |
| SAK10 kap14 ↔ TEK17 kap11 | 0 | 8 | **ny!** |
| Eksplisitte frontmatter-refs | — | 18 docs oppdatert | |

#### Detaljer

**Krysslov-referansetabell** (`CROSS_LAW_SAK10_TEK17`):
- SAK10 § 14-2/3/6/7 (kontroll) → TEK17 § 11-1/11-4/11-6 (brann)
- SAK10 § 9-3/9-4 (tiltaksklasser) → TEK17 § 11-2/11-3 (risikoklasser)
- SAK10 § 2-1/2-2 (bruksendring) → TEK17 § 12-1/12-2 (planløsning)
- SAK10 § 5-5 (dokumentasjon) → TEK17 § 2-1
- SAK10 § 8-1/8-2 (ferdigattest) → TEK17 § 4-1/4-2 (FDV)

**Temaanalyse (8 temaer):**
- dispensasjon: TEK17 § 6-4/6-5 (arealberegning) — 4 filer oppdatert
- estetikk: PBL § 29-2 lagt til i 4 filer (rent PBL-tema, ingen TEK17-relevans)
- bortfall-av-tillatelse: PBL § 21-9 lagt til i 7 filer (prosedyrelt, ingen TEK17)
- gebyr: PBL § 33-1 lagt til i 3 filer (administrativt, ingen TEK17)
- nabovarsling, strandsone, plankrav, saksbehandling: ingen genuine TEK17-koblinger

**Viktig konklusjon:** 5 av 8 opprinnelig identifiserte temaer (gebyr, nabovarsling,
strandsone, plankrav, saksbehandling) er rent prosedyrelle/plankrav uten faglig
grunnlag for TEK17-koblinger. Å tvinge slike koblinger ville vært misvisende.

---

### P19: TEK17 — Vurder omfang og strategi 🔵 BESLUTNING

**Status:** Åpen beslutning
**Dato:** 2026-02-24

#### Spørsmålet

TEK17 har 135 paragrafer men kun 30 (22.2%) har tilknyttede dokumenter.
7 av 18 kapitler er helt tomme. Kun 2 av 18 kapitler har veiledningstekster.
DiBK publiserer offisielle veiledningstekster for alle TEK17-paragrafer.

**Alternativene:**

| Alternativ | Fordeler | Ulemper |
|-----------|---------|--------|
| **A: Integrer i denne hypergrafen** | Alt samlet, krysslov-koblinger naturlig | Kan bli for kompleks, TEK17 er mer teknisk enn juridisk, grafen vokser kraftig (~135 nye noder + veiledninger) |
| **B: Egen TEK17-hypergraf** | Rendyrket teknisk fokus, lettere vedlikehold, kan ha egen struktur tilpasset preaksepterte ytelser | Mister krysslov-koblinger, to grafer å vedlikeholde |
| **C: Minimal TEK17 her + egen graf** | Beholder paragraf-noder for kryssreferanser, detaljert innhold i egen graf | Middelvei, men mer arkitektur-kompleksitet |

**Uavhengig av valg:** De 40 tolkningsuttalelsene som allerede nevner TEK17
bør kobles bedre i denne hypergrafen (dette er PBL/SAK10-uttalelser som
refererer TEK17, ikke TEK17-spesifikke veiledninger).

**TEK17-kapitler uten dekning (tomme):**
- Kap. 2: Dokumentasjon for oppfyllelse av krav (4 §§)
- Kap. 3: Dokumentasjon av byggevarer (1 §)
- Kap. 10: Konstruksjonssikkerhet (3 §§)
- Kap. 14: Energi (5 §§) — økende klimarelevans
- Kap. 16: Sikkerhetskontroll av heis (8 §§)
- Kap. 17: Klima og livsløp (1 § — ny fra 2024)
- Kap. 18: Ikrafttredelse (2 §§)

**Neste steg:** Beslutning før videre arbeid med TEK17-innhold.

---

### P20: Totrinnsk klassifisering (kapittel → paragraf med lovtekst)

**Status:** Implementert ✅
**Kompleksitet:** Middels
**Branch:** `claude/explore-autoresearch-cY6VS`
**Dato:** 2026-03-08

#### Problemet

Klassifisereren (spørsmål → paragrafer) ser kun paragraftitler — 489 linjer
uten kontekst om hva paragrafene faktisk inneholder. For implisitte spørsmål
("Kommunen svarer ikke") og sammensatte spørsmål ("Gjøre kjeller om til
hybel") treffer den feil eller ufullstendig fordi tittelen alene ikke gir
nok informasjon.

486 av 489 paragrafer har `full_text` i hypergrafen, men dette brukes aldri
i klassifiseringen.

#### Løsning: Totrinns LLM-klassifisering

**Steg 1 — Kapittelvalg (~2.7k tokens kontekst):**
- LLM ser alle 73 kapitler med titler og paragraf-hint
- Velger 1-5 relevante kapitler
- Rask og billig (lite kontekst)

**Steg 2 — Paragrafvalg med full lovtekst (~3-10k tokens):**
- LLM ser full lovtekst for alle paragrafer i valgte kapitler
- Kan lese ordlyden og velge presist
- Cap på 2000 tegn per paragraf for å holde konteksten håndterbar

**Fallback:** Hvis steg 1 eller 2 gir tomt resultat, faller tilbake til
original ettstegs-klassifisering.

#### Nye funksjoner i `classifier.py`

| Funksjon | Formål |
|----------|--------|
| `build_chapter_context()` | Bygger kapittelliste for steg 1 |
| `build_section_fulltext_context(chapters)` | Bygger lovtekst-kontekst for steg 2 |
| `classify_two_stage(question)` | Full totrinns klassifisering via API |
| `two_stage_context()` | Kontekst for Claude Code direkte klassifisering |
| `_parse_chapter_response()` | Parser kapittel-IDer fra LLM-svar |
| `_load_full_texts()` | Laster lovtekster fra hypergraph.json (cached) |

#### Forventet effekt

| Spørsmålstype | Nåværende | Med totrinns |
|---------------|-----------|--------------|
| Åpenbare | ~90% | ~95% |
| Implisitte | ~55% | ~80% |
| Sammensatte | ~35% | ~70% |
| Vektet snitt | ~72% | ~85% |

---

### P21: Evalueringssett for klassifisering

**Status:** Implementert ✅
**Kompleksitet:** Middels
**Branch:** `claude/explore-autoresearch-cY6VS`
**Dato:** 2026-03-08

#### Problemet

Ingen systematisk måte å måle klassifiseringskvalitet på. Uten evaluering
er alle forbedringer gjetning — man vet ikke om endringer hjelper eller
skader.

#### Løsning: Auto-generert evalueringssett fra hypergrafen

Bruker de 627 eksisterende dokumentene som gratis testcases:
- Dokumentets label brukes som proxy-spørsmål
- Dokumentets tilknyttede paragrafer (fra hyperkanter) er gold standard
- Dokumenter med >8 paragrafer filtreres ut (catch-all-dokumenter er noisy)

**Evalueringssettet (`data/classification_eval_set.json`):**

| Metrikk | Verdi |
|---------|-------|
| Test cases | 610 |
| Unike paragrafer dekket | 314 / 489 (64%) |
| Kilder | KDD 433, Sivilombudet 175, Rettspraksis 2 |
| Vanskelighetsgrad | Easy 223, Medium 203, Hard 184 |
| Snitt paragrafer per case | 3.7 |
| Snitt temaer per case | 2.8 |

**Evaluerings-metrics:**
- Section precision, recall, F1
- Any-hit rate (minst én riktig paragraf)
- Chapter recall (riktig kapittel)
- Per-source og per-difficulty breakdown

#### Nye filer

| Fil | Formål |
|-----|--------|
| `scripts/eval/classification_eval.py` | Bygger og evaluerer klassifisering |
| `data/classification_eval_set.json` | 610 test cases med gold standard |

#### Bruk

```bash
# Bygg evalueringssettet (kan kjøres på nytt etter hypergraf-endringer)
python -m scripts.eval.classification_eval build

# Vis statistikk
python -m scripts.eval.classification_eval stats
```

For å kjøre evaluering programmatisk:

```python
from scripts.eval.classification_eval import load_eval_set, evaluate_classifier
from byggsok.classifier import classify, classify_two_stage

cases = load_eval_set()

# Evaluer ettstegs vs. totrinns
result_1step = evaluate_classifier(cases[:50], classify, verbose=True)
result_2step = evaluate_classifier(cases[:50], classify_two_stage, verbose=True)

print(f"1-step F1: {result_1step['avg_f1']}")
print(f"2-step F1: {result_2step['avg_f1']}")
```

#### Neste steg

- [ ] Kjør baseline-evaluering med `classify()` (krever API-nøkkel)
- [ ] Kjør evaluering med `classify_two_stage()`
- [ ] Sammenlign og identifiser feilmønstre
- [ ] Bruk feilanalysen til å forbedre prompter og kontekst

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
organisert i 27 tema-kategorier. Integrert i hypergraf (P1 ferdig).

---

## Nøkkeltall

| Metrikk | Verdi |
|---------|-------|
| Noder i hypergraf | 1 459 |
| Hyperkanter | 781 |
| Dokumenter tilkoblet / totalt | 627 / 627 (100%) |
| Dokumenter med `source: null` (isolerte) | 0 (0%) |
| KDD-tolkningsuttalelser (PBL + SAK10) | 368 (341 KDD + 27 SAK10) |
| Sivilombudet-uttalelser | 259 |
| Rettspraksis | 54 (HR + LG) |
| Rundskriv | 21 |
| Forarbeider | 7 proposisjoner |
| Lovparagrafer totalt | 489 (PBL 252, SAK10 104, TEK17 133) |
| Lovparagrafer med full_text | 477 / 489 (97.5%) |
| Paragrafer MED dokumenter | 262 / 489 (53.6%) |
| Temaer (alle brukt) | 34 |
| Begreper (alle brukt) | 82 |
| Kryssreferanser løst | 124 (149 droppet som eksterne) |
| SAK10 veiledningstekster | 20 av 20 kapitler |
| TEK17 veiledningstekster | 2 av 18 kapitler |
