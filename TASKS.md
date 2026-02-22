# Byggsok — Oppgaveoversikt og status

> Sist oppdatert: 2026-02-22 (Fase 5 lagt til)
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
| Tolkningsuttalelser (pbl/KDD) | ~300 (rå-scrape fra regjeringen.no) |
| Tolkningsuttalelser (KDD kuratert) | 9 (strukturert frontmatter-format) |
| Tolkningsuttalelser (SAK10) | 27 |
| Sivilombudet-uttalelser | 260 (integrert) |
| Lovtekster i hypergraf | 8 |
| Forskriftstekster i hypergraf | 3 |
| Forarbeider i hypergraf | 2 |
| Rundskriv i hypergraf | 2 |
| Strukturerte innholdsfiler (data/) | ~37 |
| Kryssreferanser løst | ~51% (128/251) |
| Kjente konsepter | ~80 regex-mønstre |

### Teknisk stack

| Komponent | Teknologi |
|-----------|-----------|
| Språk | Python 3 |
| Byggesystem | `scripts/build_hypergraph.py` (856 linjer) |
| Query-lag | `byggsok/hypergraph_query.py` (429 linjer) |
| CLI | `byggsok/cli.py` (271 linjer) |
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
| 3 | Rettspraksis | **RESEARCH FERDIG** | `research/03_rettspraksis.md` + `research/data/rettspraksis.yaml` — 25+ HR-avgjørelser kartlagt |
| 4 | Rundskriv | **RESEARCH FERDIG** | `research/04_rundskriv.md` + `research/data/rundskriv.yaml` — 20 rundskriv paragrafmappet |
| 5 | DiBK-veiledninger | **RESEARCH FERDIG** | `research/05_dibk_veiledninger.md` — struktur kartlagt |
| 6 | Forarbeider | **RESEARCH FERDIG** | `research/06_forarbeider.md` — nøkkelbestemmelser kartlagt |

### Hva «research ferdig» betyr vs. hva som gjenstår

Research-rapportene kartlegger *hva som finnes* og *hvordan det bør struktureres*.
Men dataen er **ikke integrert i hypergrafen ennå**. Det som gjenstår:

#### Prompt 3 — Rettspraksis → Integrasjon
- `research/data/rettspraksis.yaml` inneholder ~25 HR-avgjørelser med YAML-struktur
- **Gjenstår:** Skrive markdown-filer med sammendrag, opprette noder i hypergrafen

#### Prompt 4 — Rundskriv → Integrasjon
- `research/data/rundskriv.yaml` inneholder 20 rundskriv med paragrafmapping
- `data/rundskriv/` har allerede 2 ferdige markdown-filer (H-2/14, SPR strandsonen)
- **Gjenstår:** Utvide `data/rundskriv/` med de 18 resterende rundskrivene, integrere i hypergrafen

#### Prompt 5 — DiBK-veiledninger → Integrasjon
- Struktur kartlagt i `research/05_dibk_veiledninger.md`
- **Gjenstår:** Alt — ingen data er hentet inn ennå. Krever web-scraping av dibk.no

#### Prompt 6 — Forarbeider → Integrasjon
- Nøkkelforarbeider kartlagt i `research/06_forarbeider.md`
- `data/forarbeider/` har allerede 2 ferdige markdown-filer (Ot.prp. 32, Prop. 169 L)
- **Gjenstår:** Utvide med flere proposisjoner (Ot.prp. 45, Prop. 99 L, Prop. 110 L, m.fl.)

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
  - 2 forarbeider (type: `preparatory_work`) — Ot.prp. 32 (2007-2008), Prop. 169 L (2020-2021)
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
- **Forarbeider**: Fra 2 → 8+ filer (basert på `research/06_forarbeider.md`)
- **Rettspraksis**: Ny mappe `data/rettspraksis/` med ~25 HR-avgjørelser (basert på `research/data/rettspraksis.yaml`)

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
| `byggsok/hypergraph_query.py` | 429 | Query-klasse: search, lookup, related, themes |
| `byggsok/cli.py` | 271 | CLI: `python -m byggsok.cli section 29-4` |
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
| `data/forarbeider/` | 2 md + _index.yaml | **I hypergrafen** (type: preparatory_work) |
| `data/rundskriv/` | 2 md + _index.yaml | **I hypergrafen** (type: circular) |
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

**Status:** Ikke startet — designbeslutning tatt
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

#### Valgt tilnærming: To-trinns LLM-klassifisering

Bruk Claude (Haiku) i to trinn: først rut spørsmålet til riktig lov/del,
deretter klassifiser mot paragrafene innenfor valgt del. Lovverket er
naturlig hierarkisk organisert i deler, og det utnytter vi.

**Trinn 1 — Rut til lov/del (~456 tokens kontekst, 15 alternativer):**

```
PBL Del 1: Alminnelige bestemmelser
  Lovens formål, virkeområde, hva som er et «tiltak», forbud mot
  bygging langs sjø og vassdrag (100-metersbeltet), forholdet til
  forvaltningsloven og klage.

PBL Del 2: Plandelen
  Kommuneplanens arealdel, reguleringsplaner, arealformål, hensynssoner,
  planbestemmelser, konsekvensutredning, medvirkning, regional planlegging.

PBL Del 3: Gjennomføring
  Innløsning, ekspropriasjon, utbyggingsavtaler, opparbeidelsesplikt for
  veg/vann/avløp, refusjon, dispensasjon fra planer og bestemmelser.

PBL Del 4: Byggesaksdelen
  Søknadsplikt og unntak, nabovarsling, saksbehandling, tidsfrister,
  ansvar og kontroll, tilsyn, krav til byggetomt, avstand, høyde,
  tekniske krav, eksisterende byggverk, bruksendring, ferdigattest.

PBL Del 5: Håndhevings- og gebyrregler
  Ulovlighetsoppfølging, pålegg om retting/riving, tvangsmulkt,
  overtredelsesgebyr, foreldelse, gebyr for saksbehandling.

PBL Del 6: Sluttbestemmelser
  Ikrafttreden, overgangsbestemmelser for eldre planer og tillatelser.

SAK10 Del 1: Generelle bestemmelser
  Virkeområde og definisjoner for byggesaksforskriften.

SAK10 Del 2: Søknadsplikt og saksbehandling
  Hvilke tiltak krever søknad, hvilke kan tiltakshaver stå for selv,
  unntak fra søknadsplikt (garasje, bod, tilbygg), krav til søknad
  og dokumentasjon, kommunens saksbehandling, tidsfrister, ferdigattest.

SAK10 Del 3: Kvalifikasjoner og ansvar
  Tiltaksklasser, krav til utdanning og praksis, ansvarsrett,
  sentral godkjenning av foretak.

SAK10 Del 4: Kontroll og tilsyn
  Uavhengig kontroll, kommunalt tilsyn, overtredelsesgebyr.

SAK10 Del 5: Diverse
  Refusjon, utbyggingsavtaler, bevaringsverdige bygninger.

TEK17 Del 1: Generelle bestemmelser
  Dokumentasjonskrav, byggevarer, FDV-dokumentasjon,
  grad av utnytting (BYA, BRA, %BYA, %TU).

TEK17 Del 2: Natur og uteareal
  Sikkerhet mot naturfare (flom, skred, kvikkleire), beregnings- og
  måleregler, krav til uteareal, ytre miljø.

TEK17 Del 3: Krav til byggverk
  Konstruksjonssikkerhet, brannsikkerhet (risikoklasser, brannklasser),
  planløsning (universell utforming, romhøyde, trapp), inneklima/helse,
  energikrav, installasjoner (vann, avløp, ventilasjon).

TEK17 Del 4: Diverse
  Sikkerhetskontroll av heis, klima og livsløp, ikrafttreden.
```

Et spørsmål kan matche 1-3 deler. "Garasje i strandsonen" ruter til
PBL Del 1 (§ 1-8), PBL Del 4 (§ 20-5) og SAK10 Del 2 (§ 4-1).

**Trinn 2 — Klassifiser mot paragrafene i valgte deler:**

Paragrafene for valgte deler lastes fra strukturfilene. Konteksten
varierer etter del:

| Del | Paragrafer | Tokens |
|-----|:----------:|:------:|
| PBL Del 4 (største) | 93 | ~1 100 |
| TEK17 Del 3 | 74 | ~890 |
| PBL Del 2 | 78 | ~940 |
| SAK10 Del 2 | 30 | ~360 |
| PBL Del 1 | 12 | ~144 |
| Typisk (1-3 deler) | 30-130 | ~400-1 500 |

LLM-en returnerer 1-5 spesifikke paragraf-IDer, rangert etter relevans.

**Komplett flyt:**

```
Bruker: "Kan jeg bygge ut kjelleren til en leilighet?"
    │
    ▼
[1] Trinn 1: Ruting (Haiku, ~456 tokens)
    Kontekst: 15 deler med beskrivelser
    Resultat: ["PBL Del 4", "TEK17 Del 3"]
    │
    ▼
[2] Trinn 2: Paragrafvalg (Haiku, ~1 100 + 890 tokens)
    Kontekst: §§ fra PBL Del 4 + TEK17 Del 3
    Resultat: ["pbl§20-1", "pbl§31-2", "tek17§12-7"]
    │
    ▼
[3] Validering
    Sjekk at returnerte IDer finnes i strukturfilene
    Filtrer bort eventuelle hallusinasjoner
    │
    ▼
[4] Graftraversering (eksisterende)
    hg.lookup_section("20-1")  → lovtekst + tolkningsuttalelser + forarbeider
    hg.lookup_section("31-2")  → lovtekst + Sivilombudet-uttalelser
    │
    ▼
[5] Resultat til bruker
    Paragraftekst + tilknyttede kilder, gruppert per paragraf
```

**Hvorfor to-trinns er bedre enn ett-trinns:**

- **Presisjon**: Trinn 1 er en enkel 15-veis klassifisering med rike beskrivelser
  — nesten umulig å feile. Trinn 2 ser bare 30-130 paragrafer, ikke 469.
- **Fokusert kontekst**: LLM-en trenger ikke skille mellom PBL § 20-5 (unntak
  fra søknadsplikt) og SAK10 § 4-1 (detaljene om unntakene) i én omgang —
  den ser først at begge lov/del er relevante, deretter finner riktig § i hver.
- **Billigere totalt**: ~456 + ~1000 = ~1 500 tokens, vs. 5 600 tokens for
  ett-trinns. To Haiku-kall á ~300ms er ~600ms totalt — akseptabelt.
- **Skalerbar**: Når nye lover legges til (f.eks. naturmangfoldloven), legges
  de til som nye deler i trinn 1 uten å øke trinn 2-konteksten.

**Hvorfor dette er bedre enn statiske alternativer:**

- **Dekning**: Håndterer *alle* formuleringer, inkludert "airbnb", "telt på camping",
  og andre spørsmål ingen YAML-fil ville forutsett
- **Komposisjon**: "Garasje i strandsonen uten å søke" → PBL Del 1 + Del 4 +
  SAK10 Del 2 → pbl§1-8 + pbl§20-5 + sak10§4-1
- **Vedlikeholdsfritt**: Nye paragrafer legges i strukturfilen, nye deler legges
  i rutingsbeskrivelsen. Ingen triggere, ingen regex.
- **Validering**: Hallusinerte paragrafnumre filtreres ut mot strukturfilene

**Avhengigheter:**

- Anthropic API-nøkkel (eller annen LLM-tilgang)
- Nettverkstilgang for API-kall (to kall i sekvens)
- Fallback: eksisterende keyword-søk for offline/feilsituasjoner

#### Implementeringsplan

1. **`data/deler_beskrivelser.yaml`** — Rutingsbeskrivelser (~15 deler)
   - Én inngang per del med lov-ID, del-nummer, beskrivelse, kapittel-liste
   - Beskrivelsene skal fange *differensiering* mellom delene, med
     stikkord en ikke-jurist ville bruke
   - Vedlikeholdes manuelt, oppdateres ved lovendring

2. **`byggsok/classifier.py`** — Ny modul (~150 linjer)
   - `classify_parts(question)` — Trinn 1: rut til 1-3 deler
   - `classify_sections(question, parts)` — Trinn 2: velg 1-5 paragrafer
   - `classify(question)` — Full pipeline: trinn 1 → trinn 2 → validering
   - Leser rutingsbeskrivelser fra YAML, paragraf-lister fra strukturfiler
   - Kaller Haiku via Anthropic SDK, parser JSON-svar
   - Fallback ved API-feil: returner tom liste → eksisterende søk overtar

3. **`byggsok/hypergraph_query.py`** — Ny metode `resolve_question()`
   - Tar brukerens spørsmål som input
   - Kaller classifier → får paragraf-IDer
   - Kjører `lookup_section()` for hver → aggregerer resultat
   - Returnerer samlet kildebilde gruppert per paragraf

4. **`byggsok/cli.py`** — Ny kommando `ask`
   ```
   python -m byggsok.cli ask "Kan jeg bygge ut kjelleren til leilighet?"
   ```

5. **Prompt-design** — Viktig å få riktig:
   - Trinn 1: del-beskrivelser som system-kontekst, spørsmål som user-melding,
     instruks om å returnere 1-3 del-IDer i JSON
   - Trinn 2: paragraf-liste som system-kontekst, spørsmål som user-melding,
     instruks om å returnere 1-5 paragraf-IDer i rangert rekkefølge
   - Begge: eksplisitt instruks om å returnere tom liste ved usikkerhet

6. **Testing** — Evalueringsrunde med 20-30 spørsmål:
   - Verifiser trinn 1 (riktige deler valgt)
   - Verifiser trinn 2 (riktige paragrafer valgt)
   - Mål latens og kostnad per spørsmål
   - Test edge cases: tverrfaglige spørsmål, vage spørsmål, nynorsk

---

## Git-status

- **master**: Alle 5 oppgaver (A-E) merget, hypergraph.json rebuildt
- **claude/research-prompt-4-7xWIv**: Rundskriv-research (denne branchen)
- Alle task-brancher (complete-task-a/b/c/d/e) er merget og lukket
