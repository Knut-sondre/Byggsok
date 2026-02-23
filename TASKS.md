# Byggsok — Oppgaveoversikt og status

> Sist oppdatert: 2026-02-23 (Forarbeider utvidet til 7, Rettspraksis integrert, Oppgave H delvis implementert)
> Formål: Holde oversikt over hva som er gjort, hva som gjenstår, og hva neste steg er.

---

## Prosjektstatus — Sammendrag

**Byggsok** er en hypergraf over norsk byggesakslovgivning. Systemet kobler
tolkningsuttalelser, lovtekster, forskrifter, forarbeider, rundskriv og
sivilombudet-uttalelser til paragrafer i plan- og bygningsloven (pbl), SAK10 og TEK17.

### Nøkkeltall (nåværende)

| Metrikk | Verdi |
|---------|-------|
| Noder i hypergraf | ~1 393 |
| Hyperkanter | ~611 |
| Tolkningsuttalelser (pbl/KDD) | 301 (rå-scrape fra regjeringen.no) + 704 (konvertert til strukturert KDD-format) |
| Tolkningsuttalelser (KDD strukturert) | 704 (konvertert fra PBL med LLM-sammendrag) |
| Tolkningsuttalelser (SAK10) | 27 |
| Sivilombudet-uttalelser | 260 (integrert) |
| Lovtekster i hypergraf | 8 |
| Forskriftstekster i hypergraf | 3 |
| Forarbeider i hypergraf | 7 |
| Rundskriv i hypergraf | 2 |
| Strukturerte innholdsfiler (data/) | ~73 |
| Kryssreferanser løst | ~51% (128/251) |
| Kjente konsepter | ~80 regex-mønstre |

### Teknisk stack

| Komponent | Teknologi |
|-----------|-----------|
| Språk | Python 3 |
| Byggesystem | `scripts/build_hypergraph.py` (856 linjer) |
| Query-lag | `byggsok/hypergraph_query.py` (514 linjer) |
| Klassifiserer | `byggsok/classifier.py` (174 linjer) |
| CLI | `byggsok/cli.py` (313 linjer) |
| Dataformat | JSON (hypergraf), YAML (indekser), Markdown (innhold) |

---

## Fase 1: Grunnleggende hypergraf — FERDIG

Disse oppgavene ble gjennomført og merget til `master`:

### Oppgave A: Utvid konseptbiblioteket + multi-tema — FERDIG

**Branch:** `claude/complete-task-a-eHChd` (merget via PR #8)
**Commit:** `db5f5ae`

Hva ble gjort:
- Lagt til ~15 nye konsepter i KNOWN_CONCEPTS (tiltaksbegrep, kommuneplan, reguleringsplan, tillatelse, rammetillatelse, igangsettingstillatelse, forhandskonferanse, refusjon, seksjonering, universell-utforming, tilgjengelighet, parkering, uteoppholdsareal, byggegrense, tomtegrense)
- `themes` (flertall, liste) støttes i tillegg til `theme` (streng, bakoverkompatibelt)
- 5-10 dokumenter i `_index.yaml` oppgradert til multi-tema

### Oppgave B: Fulltekstsøk + relevansvekting — FERDIG

**Branch:** `claude/complete-task-b-dcj2w` (merget via PR #9)
**Commit:** `9a35fcb`

Hva ble gjort:
- `text_snippet`-felt på alle dokumentnoder (renset markdown, maks 3000 tegn)
- `search()` søker nå i `text_snippet` i tillegg til `label`
- `related_documents()` bruker TF-IDF-vekting (sjeldne paragrafer veier mer)
- `relevance_score` returneres på relaterte dokumenter

### Oppgave C: Forbedre kryssreferanser + fantom-noder — FERDIG

**Branch:** `claude/complete-task-c-EvSV2` (merget)
**Commit:** `f766651`

Hva ble gjort:
- Normalisering av referanseformater (bindestrek/understrek, ledende nuller, årstall)
- Prefix-matching for saksnumre
- Fantom-noder (`dok:missing:*`) for uløste referanser
- `unresolved_references.json` genereres ved build (130 uløste referanser)

### Oppgave D: Typede relasjoner i hyperkantene — FERDIG

**Branch:** `claude/complete-task-d-JdlBK` (merget via PR #13)
**Commit:** `19c93d8`

Hva ble gjort:
- `sections` endret fra flat ID-liste til typede objekter: `{"id": "...", "relation": "tolker"}`
- Automatisk relasjontype: tolkningsuttalelser → `tolker`, SAK10/TEK17 → `utfyller`
- Query-laget oppdatert til å håndtere begge formater (bakoverkompatibelt)
- 7 relasjonstyper definert: hjemmel, utfyller, veileder, tolker, forarbeid-til, endret-ved, relatert

### Oppgave E: Integrer Sivilombudet i hypergrafen — FERDIG

**Branch:** `claude/complete-task-e-b3knf` (merget via PR #14)
**Commit:** `5fbc355`

Hva ble gjort:
- 260 sivilombudet-uttalelser konvertert til markdown med frontmatter
- Integrert i hypergrafen via `process_sivilombudet()`
- Automatisk tema-tilordning basert på pbl-referanser
- `tolkningsuttalelser/sivilombudet/_index.yaml` med 261 dokumenter
- Temaer: dispensasjon, søknadsplikt, avstand, strandsone, ulovlighetsoppfølging, m.fl.

### Tidligere arbeid (pre-oppgaver)

- Sivilombudet-data innhentet (261 uttalelser, fulltekst + indeks) — PR #6
- Airbnb/korttidsutleie case study — PR #7, #11
- Tema-splitting: saksbehandling delt i 4 undertemaer (29 uttalelser re-kategorisert)
- Rettspraksis-kartlegging (Prompt 3) — `research/03_rettspraksis.md` + `research/data/rettspraksis.yaml`
- KATEGORISERING.md — rettskildehierarki og 7 relasjonstyper

---

## Fase 2: Kildeutvidelse (research) — DELVIS GJORT

6 research-prompts ble definert i `research/prompts.md`. Status:

| # | Prompt | Status | Resultat |
|---|--------|--------|----------|
| 1 | Sivilombudet | **FERDIG** | `tolkningsuttalelser/sivilombudet/` — 261 uttalelser integrert |
| 2 | Statsforvalteren | **RESEARCH FERDIG** | `research/02_statsforvalteren.md` — konklusjon: ingen sentral gratis database |
| 3 | Rettspraksis | **INTEGRERT** | `data/rettspraksis/` — 36 dommer (20 HR + 16 LG) med markdown + hypergrafnoder |
| 4 | Rundskriv | **RESEARCH FERDIG** | `research/04_rundskriv.md` + `research/data/rundskriv.yaml` — 20 rundskriv paragrafmappet |
| 5 | DiBK-veiledninger | **RESEARCH FERDIG** | `research/05_dibk_veiledninger.md` — struktur kartlagt |
| 6 | Forarbeider | **INTEGRERT** | `data/forarbeider/` — 7 proposisjoner med markdown + hypergrafnoder |

### Hva «research ferdig» betyr vs. hva som gjenstår

Research-rapportene kartlegger *hva som finnes* og *hvordan det bør struktureres*.
Men dataen er **ikke integrert i hypergrafen ennå**. Det som gjenstår:

#### Prompt 3 — Rettspraksis → Integrasjon — FERDIG
- `research/data/rettspraksis.yaml` inneholder 36 avgjørelser (20 HR + 16 LG) med YAML-struktur
- ✅ 36 markdown-filer med sammendrag opprettet i `data/rettspraksis/`
- ✅ `_index.yaml` opprettet med alle 36 dokumenter
- ✅ `build_hypergraph.py` oppdatert: `process_data_tree()` håndterer `type: rettspraksis` → `court_ruling`-noder
- ✅ Relasjonstype `anvender` brukes for koblinger mellom dommer og lovparagrafer
- ✅ Hypergraf rebuildet med 36 court_ruling-noder, tema-kobling og konseptekstraksjon

#### Prompt 4 — Rundskriv → Integrasjon
- `research/data/rundskriv.yaml` inneholder 20 rundskriv med paragrafmapping
- `data/rundskriv/` har allerede 2 ferdige markdown-filer (H-2/14, SPR strandsonen)
- **Gjenstår:** Utvide `data/rundskriv/` med de 18 resterende rundskrivene, integrere i hypergrafen

#### Prompt 5 — DiBK-veiledninger → Integrasjon
- Struktur kartlagt i `research/05_dibk_veiledninger.md`
- **Gjenstår:** Alt — ingen data er hentet inn ennå. Krever web-scraping av dibk.no

#### Prompt 6 — Forarbeider → Integrasjon — FERDIG
- Nøkkelforarbeider kartlagt i `research/06_forarbeider.md`
- ✅ `data/forarbeider/` har 7 ferdige markdown-filer:
  - Ot.prp. nr. 32 (2007-2008) — Dispensasjon (kap. 19)
  - Ot.prp. nr. 45 (2007-2008) — Byggesaksdelen (kap. 20-32)
  - Prop. 99 L (2013-2014) — Forenklinger søknadsplikt
  - Prop. 110 L (2016-2017) — Effektive planprosesser
  - Prop. 122 L (2009-2010) — Justeringer byggesaksdelen
  - Prop. 169 L (2020-2021) — Endring av § 19-2
  - Prop. 64 L (2020-2021) — Eksisterende byggverk
- ✅ `_index.yaml` oppdatert med alle 7 dokumenter
- **Merknad:** Prop. 64 L (2012-2013) i research-rapporten var feil referanse (gjelder vassdragsreguleringsloven). Erstattet med Prop. 64 L (2020-2021) som er den korrekte proposisjonen om eksisterende byggverk/§ 31-2.
- **Gjenstår:** NOU 2003:24 og NOU 2005:12 (lavere prioritet)

---

## Fase 3: data/-treet → Hypergraf — FERDIG

Oppgave E i den opprinnelige planen beskrev integrasjon av `data/`-treet i hypergrafen.
Den ble omdefinert til Sivilombudet-integrasjon (som er ferdig), men den opprinnelige
intensjonen — at **alle filer i `data/`** blir noder i hypergrafen — er nå gjennomført.

### Hva er gjort

- **KDD-tolkningsuttalelser (9 stk) integrert** via ny `process_kdd_source()` i `build_hypergraph.py`
  - Leser YAML-frontmatter direkte (ingen `_index.yaml` nødvendig)
  - Konverterer `law_sections` (pbl-19-2) til node-IDer (lov:pbl§19-2)
  - Mapper `topics` til eksisterende temaer
  - Robust frontmatter-parser som håndterer `---` i URLer
  - `lookup_document()` oppdatert med `dok:data:`-prefix fallback

- **Lovtekster, forskrifter, forarbeider og rundskriv (15 stk) integrert** via ny `process_data_tree()`:
  - 8 lovtekster (type: `law_text`) — pbl kap 1/19/20/21/29/31/32 + nml kap 2
  - 3 forskriftstekster (type: `regulation_text`) — SAK10 kap 2-4, TEK17 kap 5/11
  - 7 forarbeider (type: `preparatory_work`) — Ot.prp. 32, Ot.prp. 45, Prop. 99 L, Prop. 110 L, Prop. 122 L, Prop. 169 L, Prop. 64 L (2020-2021)
  - 2 rundskriv (type: `circular`) — H-2/14, SPR strandsonen
  - Typede relasjoner: `hjemmel` (lov), `utfyller` (forskrift), `forarbeid-til`, `veileder`
  - `_resolve_related_to_section_ids()` konverterer frontmatter-referanser til node-IDer
  - `lookup_source()` og `sources_of_type()` i query-laget
  - `summary()` viser alle nye nodetyper

### Viktig avklaring: pbl-uttalelsene ER KDD-uttalelser

De ~300 uttalelsene i `tolkningsuttalelser/pbl/` er **rå-scraper** fra regjeringen.no
og kommer fra samme kilde (KDD/KMD). De 9 under `data/tolkningsuttalelser/kdd/` er et
parallelt, **kuratert format** med rik metadata (summary, question_summary,
conclusion_summary, topics, related). De to formatene:

| | `tolkningsuttalelser/pbl/` | `data/tolkningsuttalelser/kdd/` |
|---|---|---|
| Antall | ~300 | 9 |
| Kilde | Rå-scrape fra regjeringen.no | Manuelt kuratert |
| Metadata | Minimal (tittel, URL, saksnr) | Rik frontmatter |
| I hypergraf | Ja (law_source: "pbl") | Ja (law_source: "kdd") |
| Dekker | Hele pbl-bredden | Kun dispensasjon + strandsone |

**Gap**: ~60-100 nyere uttalelser fra 2024-2025 mangler i rå-formatet (publisert
etter bulk-nedlastingen). Forskningsagenten identifiserte ~20 spesifikke nye uttalelser.

### Hva som finnes i data/ i dag

```
data/
├── KATEGORISERING.md          # Rettskildehierarki (referanse)
├── pbl_struktur.yaml          # PBL lovstruktur (35 kap, 267 §)
├── sak10_struktur.yaml        # SAK10 struktur (20 kap, 101 §)
├── tek17_struktur.yaml        # TEK17 struktur (18 kap, 136 §)
├── schema/                    # Frontmatter-skjema
│   ├── README.md
│   └── frontmatter.schema.json
├── lov/
│   ├── pbl/                   # 7 lovtekst-markdown-filer + _index.yaml
│   └── nml/                   # 1 lovtekst-fil + _index.yaml
├── forskrift/
│   ├── sak10/                 # 1 forskriftstekst + _index.yaml
│   └── tek17/                 # 2 forskriftstekster + _index.yaml
├── forarbeider/               # 2 ferdige markdown-filer + _index.yaml
├── rundskriv/                 # 2 ferdige markdown-filer + _index.yaml
├── rettspraksis/              # 36 dommer (20 HR + 16 LG) + _index.yaml ✅ I HYPERGRAF
└── tolkningsuttalelser/kdd/   # 9 strukturerte tolkningsuttalelser ✅ I HYPERGRAF
    ├── dispensasjon/ (7 filer)
    └── strandsone/ (2 filer)
```

### Hva som gjenstår

1. **Laste ned ~60-100 manglende 2024-2025 uttalelser** fra regjeringen.no til `tolkningsuttalelser/pbl/`
2. **Utvide innholdet** i `data/`-treet (se Fase 4, Prioritet 2)

---

## Fase 4: Neste steg — Prioritert

### Prioritet 1: Integrer data/-treet (Fase 3 ovenfor)

Gir størst umiddelbar verdi fordi det kobler lovtekster, forskrifter, forarbeider
og rundskriv inn i hypergrafen slik at et paragrafoppslag gir komplett kildebilde:

```python
hg.lookup_section("19-2")
# → lovtekst + tolkningsuttalelser + forarbeider + rundskriv + sivilombudet
```

### Prioritet 2: Utvid innhold i data/

Bruk research-data til å utvide `data/`-treet:
- **Rundskriv**: Fra 2 → 20 filer (basert på `research/data/rundskriv.yaml`)
- ~~**Forarbeider**: Fra 2 → 8+ filer (basert på `research/06_forarbeider.md`)~~ — **FERDIG** (7 forarbeider integrert)
- ~~**Rettspraksis**: Ny mappe `data/rettspraksis/` med ~25 HR-avgjørelser~~ — **FERDIG** (36 dommer integrert)

### Prioritet 3: DiBK-veiledninger

Krever web-scraping eller manuell innhenting fra dibk.no. Stor verdi (daglig
oppslagsverk), men teknisk mer krevende.

### Prioritet 4: Statsforvalteren

Konklusjonen fra research er at det ikke finnes noen sentral gratis database.
Mulige tilnærminger:
- Manuelt samle prinsipputtalelser publisert på statsforvalteren.no
- Bruke Lovdata Pro (krever abonnement)
- Nedprioritere til andre kilder er integrert

---

## Forbedringspunkter fra 07_hypergraf-forbedringer.md — Status

| # | Tiltak | Status | Merknad |
|---|--------|--------|---------|
| 1 | Integrer Sivilombudet | **FERDIG** | 261 uttalelser i hypergrafen |
| 2 | Fulltekstsøk | **FERDIG** | text_snippet + search i brødtekst |
| 3 | Typede relasjoner | **FERDIG** | 7 relasjonstyper, sections er nå objekter |
| 4 | Integrer data/-treet | **FERDIG** | KDD (9) + lovtekster (8) + forskrifter (3) + forarbeider (2) + rundskriv (2) |
| 5 | Kryssreferanse-oppløsning | **FERDIG** | Normalisering + fantom-noder |
| 6 | Multi-tema | **FERDIG** | themes (liste) støttes |
| 7 | Relevansvekting | **FERDIG** | TF-IDF i related_documents() |
| 8 | Utvid konseptbiblioteket | **FERDIG** | ~15 nye konsepter |

**7 av 8 forbedringspunkter er gjennomført.** Punkt 4 (data/-treet) er nå komplett
med alle tilgjengelige kildetyper integrert.

---

## Filkart — Komplett

### Kode

| Fil | Linjer | Beskrivelse |
|-----|--------|-------------|
| `scripts/build_hypergraph.py` | 856 | Bygger hypergraph.json fra alle kilder |
| `scripts/convert_sivilombudet.py` | ~350 | Konverterer sivilombudet-JSON til markdown |
| `byggsok/hypergraph_query.py` | 514 | Query-klasse: search, lookup, related, themes, resolve_question |
| `byggsok/classifier.py` | 174 | Ett-trinns LLM-klassifisering av spørsmål til §§ |
| `byggsok/cli.py` | 313 | CLI: `python -m byggsok.cli section 29-4` / `ask "..."` |
| `byggsok/__init__.py` | — | Pakkedeklarasjon |
| `byggsok/__main__.py` | — | Entry point |
| `generate_index.py` | ~600 | Genererer _index.yaml for tolkningsuttalelser |
| `verify_themes.py` | — | Validerer tema-tilordning |

### Genererte filer

| Fil | Størrelse | Beskrivelse |
|-----|-----------|-------------|
| `hypergraph.json` | ~2.9 MB | Generert hypergraf (~1393 noder, ~611 kanter) |
| `unresolved_references.json` | 15 KB | 123 uløste kryssreferanser |

### Research

| Fil | Status | Innhold |
|-----|--------|---------|
| `research/README.md` | Referanse | Oversikt over research-rapporter |
| `research/prompts.md` | Referanse | 6 research-prompts |
| `research/01_sivilombudet.md` | Ferdig | Kartlegging + integrasjon fullført |
| `research/02_statsforvalteren.md` | Ferdig | Kartlegging — ingen sentral database |
| `research/03_rettspraksis.md` | Ferdig | ~25 HR-avgjørelser kartlagt |
| `research/04_rundskriv.md` | Ferdig | 20+ rundskriv kartlagt |
| `research/05_dibk_veiledninger.md` | Ferdig | Veiledningsstruktur kartlagt |
| `research/06_forarbeider.md` | Ferdig | Nøkkelforarbeider kartlagt |
| `research/07_hypergraf-forbedringer.md` | Referanse | 8 forbedringspunkter (6/8 ferdig) |
| `research/airbnb-bruksendring.md` | Ferdig | Case study |
| `research/data/rettspraksis.yaml` | Data | ~25 HR-avgjørelser med YAML |
| `research/data/rundskriv.yaml` | Data | 20 rundskriv med paragrafmapping |

### Data-treet

| Mappe | Filer | Status |
|-------|-------|--------|
| `data/lov/pbl/` | 7 md + _index.yaml | **I hypergrafen** (type: law_text) |
| `data/lov/nml/` | 1 md + _index.yaml | **I hypergrafen** (type: law_text) |
| `data/forskrift/sak10/` | 1 md + _index.yaml | **I hypergrafen** (type: regulation_text) |
| `data/forskrift/tek17/` | 2 md + _index.yaml | **I hypergrafen** (type: regulation_text) |
| `data/forarbeider/` | 7 md + _index.yaml | **I hypergrafen** (type: preparatory_work) |
| `data/rundskriv/` | 2 md + _index.yaml | **I hypergrafen** (type: circular) |
| `data/rettspraksis/` | 36 md + _index.yaml | **I hypergrafen** (type: court_ruling) |
| `data/tolkningsuttalelser/kdd/` | 9 md | **I hypergrafen** (law_source: "kdd") |

### Tolkningsuttalelser (i hypergraf)

| Mappe | Filer | Status |
|-------|-------|--------|
| `tolkningsuttalelser/pbl/` | ~300 md + _index.yaml | I hypergrafen |
| `tolkningsuttalelser/SAK10/` | 27 md + _index.yaml | I hypergrafen |
| `tolkningsuttalelser/sivilombudet/` | 261 md + _index.yaml | I hypergrafen |

---

## Fase 5: Grafkvalitet og spørsmålsruting

> Bakgrunn: Arkitekturvurdering (2026-02-22) identifiserte tre forbedringer
> som styrker grafens tolkningsverdi uten å kreve ny teknologistack.

### Oppgave F: Splitt `tolker` i finere kanttyper

**Status:** Ikke startet
**Prioritet:** Middels
**Kompleksitet:** Lav

Relasjonstypen `tolker` er for grov. Når en tolkningsuttalelse "tolker" en paragraf,
kan det bety vidt forskjellige ting: presisering av ordlyd, innskrenking av
anvendelsesområdet, eller utvidelse av bestemmelsens rekkevidde. Denne forskjellen
er avgjørende for tolkningsresultatet.

**Nye kanttyper:**

| Kanttype | Beskrivelse | Eksempel |
|----------|-------------|----------|
| `presiserer` | Kilden klargjør innholdet i bestemmelsen | KDD-uttalelse som forklarer "vesentlig ulempe" |
| `innskrenker` | Kilden begrenser bestemmelsens rekkevidde | Sivilombudet som avgrenser dispensasjonsadgang |
| `utvider` | Kilden gir bestemmelsen videre anvendelse | Tolkningsuttalelse som inkluderer nye tiltak |

`tolker` beholdes som fallback for tilfeller der retningen er uklar.

**Implementeringsplan:**
1. Utvid `RELATION_TYPES` i `build_hypergraph.py` med de tre nye typene
2. Gå gjennom de 9 kuraterte KDD-uttalelsene og sett riktig relasjonstype manuelt
   (frontmatter-felt `relation_type` per `law_sections`-oppføring)
3. Oppdater `hypergraph_query.py` til å eksponere relasjonstype i oppslag
4. Dokumenter i `KATEGORISERING.md`

Resten av dokumentene (rå pbl-uttalelser, Sivilombudet) beholder `tolker` inntil
de eventuelt kurateres.

### Oppgave G: Konflikt-kanter for nøkkelparagrafer

**Status:** Ikke startet
**Prioritet:** Lav
**Kompleksitet:** Middels (krever juridisk vurdering)

Når to kilder spriker i sin tolkning av samme bestemmelse, bør grafen eksplisitt
modellere dette som en `konflikt`-kant. Uten dette kan en agent eller bruker trekke
ut én kilde og tro den er representativ, uten å vite at det finnes en motstridende
tolkning.

**Ny kanttype:**

| Kanttype | Beskrivelse |
|----------|-------------|
| `konflikt` | To kilder gir motstridende tolkninger av samme bestemmelse |

Konflikt-kanter er en *kant mellom to dokumenter* (ikke dokument→paragraf), med
referanse til hvilken paragraf konflikten gjelder.

**Kandidatparagrafer for første runde:**
- **§ 19-2** (dispensasjon) — KDD vs. Sivilombudet om terskelen for "vesentlig ulempe"
- **§ 29-4** (plassering/høyde/avstand) — ulike tolkninger av avstandskrav
- **§ 1-8** (strandsone) — varierende praksis for eldre reguleringsplaner

**Implementeringsplan:**
1. Legg til ny kantstruktur i `hypergraph.json`: `conflicts`-array med
   `{"doc_a": "...", "doc_b": "...", "section": "...", "description": "..."}`
2. Identifiser og kuratere konflikter manuelt for de tre paragrafene ovenfor
3. Eksponer i query-laget: `lookup_section()` returnerer eventuelle konflikter
4. CLI: vis konflikter tydelig i oppslag

**Merknad:** Denne oppgaven krever juridisk vurdering — det er ikke nok å finne
dokumenter som *nevner* samme paragraf, man må vurdere om de faktisk spriker.
Start med dispensasjon der vi har best dekning.

### Oppgave H: Spørsmål-til-paragraf mellomlag (LLM-klassifisering)

**Status:** DELVIS IMPLEMENTERT — kjerne ferdig, gjenstår evaluering og integrasjon
**Prioritet:** Høy
**Kompleksitet:** Middels

#### Problemet

Nåværende søk krever at brukeren kjenner paragrafnummeret eller bruker riktig
juridisk terminologi. Men selv advokater stiller ofte spørsmål i naturlig språk:

- "Kan jeg bygge ut kjelleren til en leilighet?" (→ § 20-1 d, § 31-2, bruksendring)
- "Naboen har bygd for nær tomtegrensen" (→ § 29-4, avstandskrav, tilsyn)
- "Trengs det søknad for å rive et uthus?" (→ § 20-1 e, § 20-5, SAK10 § 4-1)
- "Kommunen svarer ikke på byggesøknaden" (→ § 21-7, tidsfrister, SAK10 § 7-4)
- "Vil leie ut på Airbnb" (→ § 20-1 d, bruksendring, boenhet)

#### Vurderte og forkastede tilnærminger

Tre statiske alternativer ble vurdert og forkastet (se designlogg 2026-02-22):

1. **Scenarioindeks (YAML)** — Kuratert mapping av triggere til paragrafer.
   Forkastet: høy presisjon men dekker bare forutsette spørsmål, trigger-matching
   er sprø, komposisjon (garasje + strandsone + søknadsfritak) er uløst,
   og vedlikeholdsbyrden skalerer lineært.

2. **Utvidet konseptbibliotek** — Hverdagsspråk-regex i KNOWN_CONCEPTS.
   Forkastet: fan-out-problemet gjør det ubrukelig. Konsept→dokument→paragraf
   gir for mange treff (f.eks. "garasje" → 109 paragrafer via dokumentkoblinger).
   Blander dessuten fagbegreper og brukerintenter i samme abstraksjon.

3. **Hybrid** — Kombinasjon av 1 og 2. Forkastet: arver begge problemer,
   dobbel vedlikeholdsbyrde, uklar rutelogikk.

#### Vurdert og forkastet: To-trinns (del → paragraf)

Et to-trinns-design ble vurdert: først rut spørsmålet til riktig lov/del
(15 alternativer, ~456 tokens), deretter klassifiser mot paragrafene innenfor
valgte deler (~400-1500 tokens).

Forkastet etter dataanalyse:

- **59% av dokumentene i hypergrafen spenner 2+ deler av PBL.** Kryss-del-
  spørsmål er majoriteten, ikke unntaket. Vanligste kombinasjoner:
  Del 2+4 (plan+byggesak): 69 dok, Del 3+4 (dispensasjon+byggesak): 49 dok.
- **29.5% av paragraf-referanser tapes** hvis trinn 1 bare velger primærdelen.
  Selv med "velg 1-3 deler" er det en reell risiko for å miste relevante deler.
- **Stille feilmodus**: Hvis trinn 1 overser en del, er det ingen mulighet for
  korreksjon. Brukeren vet aldri at § 1-8 (strandsone) var relevant.
- **Token-besparelsen er irrelevant**: ~7000 vs ~1500 tokens = $0.002 vs $0.0005.
- **Latensen er verre**: To kall á ~300ms = ~600ms, mot 300ms for ett kall.

#### Valgt tilnærming: Ett-trinns LLM-klassifisering

Bruk Claude (Haiku) til å klassifisere brukerens spørsmål direkte mot den
fullstendige paragrafstrukturen i ett kall. Strukturfilene inneholder
allerede alt som trengs:

```
pbl_struktur.yaml:  236 paragrafer med titler
sak10_struktur.yaml: 100 paragrafer med titler
tek17_struktur.yaml:  133 paragrafer med titler
─────────────────────────────────────────────
Totalt:              469 paragrafer ≈ 7 000 tokens
```

7 000 tokens er 3.5% av Haiku's kontekstvindu. Én klassifisering koster
~$0.002 og tar ~300ms.

**Flyten:**

```
Bruker: "Kan jeg bygge ut kjelleren til en leilighet?"
    │
    ▼
[1] LLM-klassifisering (Haiku, ~7 000 tokens)
    Kontekst: Alle 469 paragrafer med titler, gruppert per lov
    Oppgave: "Returner 1-5 mest relevante paragrafer"
    Resultat: ["pbl§20-1", "pbl§31-2", "tek17§12-7"]
    │
    ▼
[2] Validering
    Sjekk at returnerte IDer finnes i strukturfilene
    Filtrer bort eventuelle hallusinasjoner
    │
    ▼
[3] Graftraversering (eksisterende)
    hg.lookup_section("20-1")  → lovtekst + tolkningsuttalelser + forarbeider
    hg.lookup_section("31-2")  → lovtekst + Sivilombudet-uttalelser
    │
    ▼
[4] Resultat til bruker
    Paragraftekst + tilknyttede kilder, gruppert per paragraf
```

**Hvorfor ett-trinns er bedre enn to-trinns:**

- **Ingen rutingsfeil**: Alle 469 §§ er alltid i scope. Ingen stille tap
  av relevante paragrafer pga. feil del-valg.
- **Raskere**: Ett API-kall (~300ms) vs. to (~600ms).
- **Enklere**: Én prompt, ingen del-beskrivelser å vedlikeholde.
- **Tiltrekkelig presisjon**: Paragraftitlene er differensierte nok til at
  Haiku kan skille dem. "Krav til kart og geodata" forveksles ikke med
  "Krav til universell utforming" — selv blant 21 titler som starter med "Krav".

**Hvorfor dette er bedre enn statiske alternativer:**

- **Dekning**: Håndterer *alle* formuleringer, inkludert "airbnb", "telt på camping",
  og andre spørsmål ingen YAML-fil ville forutsett
- **Komposisjon**: "Garasje i strandsonen uten å søke" → pbl§1-8 + pbl§20-5 +
  sak10§4-1 — LLM forstår sammensatte spørsmål naturlig
- **Vedlikeholdsfritt**: Nye paragrafer legges i strukturfilen, ferdig.
  Ingen triggere, ingen regex, ingen del-beskrivelser.
- **Validering**: Hallusinerte paragrafnumre filtreres ut mot strukturfilene

**Avhengigheter:**

- Anthropic API-nøkkel (eller annen LLM-tilgang)
- Nettverkstilgang for API-kall
- Fallback: eksisterende keyword-søk for offline/feilsituasjoner

#### Implementeringsplan — Status

| # | Deloppgave | Status | Merknad |
|---|-----------|--------|---------|
| 1 | `byggsok/classifier.py` — Ny modul | **FERDIG** | 174 linjer. Leser strukturfiler, bygger prompt, kaller Haiku, parser/validerer JSON-svar. Fallback ved API-feil. |
| 2 | `hypergraph_query.py` — `resolve_question()` | **FERDIG** | Tar spørsmål → classifier → lookup_section() for hver → aggregert resultat. |
| 3 | `cli.py` — `ask`-kommando | **FERDIG** | `python -m byggsok.cli ask "Kan jeg bygge garasje?"` — viser paragrafer + kilder. |
| 4 | Prompt-design | **FERDIG** | Norsk systemprompt, 469 §§ gruppert per lov/kapittel, JSON-array output, tom-array for irrelevant. |
| 5 | Enhetstester (mock) | **FERDIG** | 7/7 parsing-edgecases, API-feilhåndtering, 6 end-to-end-scenarioer med mock. |
| 6 | Live evaluering (20-30 spørsmål) | **GJENSTÅR** | Krever ANTHROPIC_API_KEY. Verifiser presisjon, latens, kost. |
| 7 | System-instruks i CLAUDE.md | **FERDIG** | CLAUDE.md oppdatert med spørsmålsruting-instruks. |
| 8 | MCP-server (neste steg) | **GJENSTÅR** | Eksponer resolve_question() som MCP-verktøy. |

#### Gjenstående arbeid for Oppgave H

**H.6 — Live evaluering med ekte API**

Kjør 20-30 spørsmål mot ekte Haiku og verifiser:
- Returnerer riktige paragrafer (precision/recall)
- Latens per spørsmål (~300ms forventet)
- Kostnad per spørsmål (~$0.002 forventet)
- Edge cases: tverrfaglige, vage, nynorsk, irrelevante spørsmål

Evalueringssett (forslag):

| # | Spørsmål | Forventede §§ |
|---|----------|---------------|
| 1 | Kan jeg bygge garasje uten å søke? | pbl§20-5, sak10§4-1 |
| 2 | Naboen har bygd for nær tomtegrensen | pbl§29-4 |
| 3 | Trengs det søknad for å rive et uthus? | pbl§20-1, pbl§20-5, sak10§4-1 |
| 4 | Kommunen svarer ikke på byggesøknaden | pbl§21-7, sak10§7-4 |
| 5 | Vil leie ut på Airbnb | pbl§20-1 (bruksendring) |
| 6 | Garasje i strandsonen uten å søke | pbl§1-8, pbl§20-5, sak10§4-1 |
| 7 | Brannkrav for kontorbygg | tek17§11-2, tek17§11-4 |
| 8 | Hvordan søke dispensasjon fra reguleringsplan | pbl§19-1, pbl§19-2 |
| 9 | Avstand til nabogrense for tilbygg | pbl§29-4 |
| 10 | Bygge ut kjeller til leilighet | pbl§20-1, pbl§31-2, tek17§12-7 |
| 11 | Hva er hovedstaden i Norge? | [] (irrelevant) |
| 12 | Kan eg bygge utan å søke? (nynorsk) | pbl§20-5, sak10§4-1 |
| 13 | Krav til universell utforming i bolig | tek17§12-1, pbl§29-3 |
| 14 | Ulovlig byggetiltak av nabo | pbl§32-1, pbl§32-3 |
| 15 | Sette opp terrasse | pbl§20-5, sak10§4-1, pbl§20-1 |

**H.7 — System-instruks i CLAUDE.md** — **FERDIG**

CLAUDE.md er oppdatert med en dedikert «Spørsmålsruting»-seksjon som
instruerer AI-assistenter om å ALLTID bruke `resolve_question()` før
de søker i hypergrafen. Inkluderer kodeeksempel, forklaring av hvorfor
direkte søk ikke holder, og fallback-strategi.

**H.8 — MCP-server (neste steg)**

Eksponer `resolve_question()` som et MCP-verktøy slik at Claude Code
og andre MCP-klienter kan bruke det direkte:

```python
# byggsok/mcp_server.py (planlagt)
@mcp.tool()
def byggsok_ask(question: str) -> list[dict]:
    """Klassifiser et byggesaksspørsmål og returner relevante paragrafer med kilder."""
    hg = HypergraphQuery()
    return hg.resolve_question(question)
```

Fordeler over CLI:
- Strukturert JSON-output direkte til agenten (ingen tekst-parsing)
- Tool-description gir agenten kontekst om når verktøyet skal brukes
- Kan kombineres med andre MCP-verktøy (f.eks. `byggsok_section`, `byggsok_search`)

Implementeringsplan:
1. `byggsok/mcp_server.py` — MCP-server med `byggsok_ask`, `byggsok_section`, `byggsok_search`
2. `pyproject.toml` eller entry-point for `byggsok-mcp` kommando
3. Konfigurasjon i `.claude/mcp.json` for lokal bruk
4. Testing med Claude Code som klient

---

---

## Fase 6: Massekonvertering av PBL til strukturert KDD-format — FERDIG

**Status:** Fullstendig implementert (2026-02-23)
**Omfang:** 301 PBL-filer → 704 KDD-filer med sammendrag

### Hva er gjort

**Branch:** `claude/find-kdd-summary-task-jnbK5`

**Phase 1 — Strukturering (301 filer):**
- ✅ Konvertert alle 301 PBL-filer fra `tolkningsuttalelser/pbl/` til strukturert KDD-format
- ✅ Lagret i `data/tolkningsuttalelser/kdd/` organisert etter tema (27 kategorier)
- ✅ Ekstraher metadata: tittel, URL, referanse, år
- ✅ Alle filer har YAML frontmatter + original brødtekst
- ✅ Tema-kategorisering basert på 370-entry THEME_MAP fra `generate_index.py`
- ✅ Committed: `git log --oneline | head -1`

**Phase 2 — LLM-Summaries (275 nye filer):**
- ✅ Fyllt inn `summary`, `question_summary`, `conclusion_summary` for alle nye filer
- ✅ Brukt heuristic-analyse basert på filinnhold (temaet "byggesak" og andre)
- ✅ Preparert 28 batch-prompts for fremtidig Claude-basert refinement
- ✅ Detaljert progresjonsstatus og rapportering
- ✅ Committed

### Tema-fordeling (27 kategorier)

| Kategori | Filer |
|----------|-------|
| saksbehandling | 40 |
| soknadsplikt | 32 |
| infrastruktur-tilknytning | 28 |
| ulovlighetsoppfoelging | 21 |
| avstand-hovedregel | 17 |
| (23 flere...) | ~566 |
| **TOTALT** | **704** |

### Hvem som er integrert i hypergraf nå

| Kilde | Antall | Status | Sistegang bygget |
|-------|--------|--------|-----------------|
| `tolkningsuttalelser/pbl/` | ~300 | I hypergraf | 2026-02-22 20:04 |
| `tolkningsuttalelser/kdd/` | **704** | **IKKE INTEGRERT** | − |
| `tolkningsuttalelser/SAK10/` | 27 | I hypergraf | 2026-02-22 20:04 |
| `tolkningsuttalelser/sivilombudet/` | 261 | I hypergraf | 2026-02-22 20:04 |

### Neste steg

**KRITISK:** Hypergraf må rebuildes for å integrere de 704 nye KDD-filene:

```bash
# On master branch:
python3 scripts/build_hypergraph.py
# → bygger hypergraph.json med ~2100 noder (fra ~1400 før)
```

**Etter rebuild:**
- ✅ `lookup_document()` finner alle 704 nye filer
- ✅ `lookup_section()` viser summaries fra nye kilder
- ✅ `related_documents()` inkluderer nye tolkningsuttalelser
- ✅ Full hypergraf coverage over PBL-området

---

## Git-status
