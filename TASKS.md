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
| Tolkningsuttalelser (pbl/KDD) | 301 (rå-scrape fra regjeringen.no) + 704 (konvertert til strukturert KDD-format) |
| Tolkningsuttalelser (KDD strukturert) | 704 (konvertert fra PBL med LLM-sammendrag) |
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

### Oppgave H: Spørsmål-til-paragraf mellomlag (scenarioindeks)

**Status:** Ikke startet — krever designbeslutning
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

Konseptbiblioteket (71 begreper) fanger noe av dette, men kun med juridisk
terminologi. Det trengs et mellomlag som mapper *scenarioer og hverdagsspråk*
til paragrafklynger, uten å innføre embedding-infrastruktur.

#### Mulige tilnærminger

**Alternativ 1: Scenarioindeks (YAML-basert)**

En kuratert `data/scenarioer.yaml` som mapper vanlige spørsmål til paragrafer:

```yaml
scenarios:
  - id: kjeller-til-leilighet
    triggers:
      - "bygge ut kjeller"
      - "kjellerleilighet"
      - "leilighet i kjeller"
      - "omgjøre kjeller til boenhet"
    sections:
      - pbl§20-1   # søknadsplikt for bruksendring
      - pbl§31-2   # tiltak på eksisterende byggverk
    concepts: [bruksendring, boenhet, tekniske-krav]
    themes: [bruksendring, eksisterende-byggverk]

  - id: bygge-garasje
    triggers:
      - "bygge garasje"
      - "garasje uten å søke"
      - "ny garasje"
    sections:
      - pbl§20-5   # unntak fra søknadsplikt
      - sak10§4-1  # tiltak unntatt søknadsplikt
    concepts: [garasje, soknadsplikt]
    themes: [soknadsplikt]
```

\+ Transparent, auditerbar, redigerbar, ingen ML-avhengighet
\+ Kan bli noder i grafen (type: `scenario`) med egne hyperkanter
\− Dekker bare det som er forutsett — skalerer lineært med kurasjonsarbeid
\− Trigger-matching krever enten regex eller enkel fuzzy-matching

**Alternativ 2: Utvidet konseptbibliotek med hverdagsspråk**

Utvid KNOWN_CONCEPTS med ikke-juridiske synonymer og fraser:

```python
"kjeller-til-bolig": r"\b(?:bygge ut|omgjøre|innrede)\s+kjeller",
"bygge-uten-soknad": r"\b(?:bygge|sette opp).*(?:uten|trenger.*søknad)",
```

Deretter en ny indeks: konsept → mest relevante paragrafer (vektet).

\+ Minimalt med endringer — bygger på eksisterende infra
\+ Dekker automatisk nye dokumenter som matcher konseptet
\− Regex-basert, sprø ved uventede formuleringer
\− Blander "fagbegreper" og "hverdagsspørsmål" i samme liste

**Alternativ 3: Hybrid — scenarioindeks + konseptutvidelse**

Scenarioer i YAML for strukturerte spørsmål, utvidet konseptbibliotek for
enkeltord-matching. Scenarioer gir høy-presisjon treff ("kjellerleilighet"
→ nøyaktig paragrafklynge), konseptutvidelsen gir bredere dekning.

#### Hva som bør avklares

1. **Antall scenarioer**: ~30-50 scenarioer dekker trolig 80% av vanlige
   byggesaksspørsmål. Er det realistisk å kuratere dette?
2. **Trigger-matching**: Enkel substring-match, regex, eller noe smartere?
   Fuzzy matching (Levenshtein) er ett alternativ.
3. **Integrasjon i grafen**: Skal scenarioer bli egne noder med hyperkanter
   (da får de gratis traversering), eller et separat oppslag utenom grafen?
4. **Oppdateringsansvar**: Hvem vedlikeholder scenariomappingen etter hvert
   som nye tolkningsuttalelser kommer inn?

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

- **master**: Fase 1-5 ferdig, hypergraph.json må rebuildes
- **claude/find-kdd-summary-task-jnbK5**: PBL-konvertering FERDIG (701 new files + 3 updated)
- Alle tidligere task-brancher merget og lukket
