# P12: Undersøkelse av eksterne GitHub-ressurser

> Dato: 2026-04-03
> Status: Ferdig — research-fase

## Sammendrag

Undersøkt 3 prioriterte kandidater fra `research/github-ressurser-byggesak-ai.md`.
Rangert etter faktisk integrasjonsverdi for Byggsok-hypergrafen.

**Konklusjon:** Ingen av repoene gir umiddelbar høy verdi. DiBK tilsynsapp
har mest konkret data (strukturerte hjemmel-referanser), men er utdatert (TEK10).
`cloveras/lovdata2` sin nedlastingspipeline kan bli nyttig for bulk-refresh,
men vi har allerede bedre paragrafstruktur. `lovdata-legal-ai` gir nyttig
input til embedding-evaluering (P6), men er ikke direkte integrerbar.

---

## 1. cloveras/lovdata2

| Egenskap | Verdi |
|----------|-------|
| URL | https://github.com/cloveras/lovdata2 |
| Lisens | MIT |
| Aktivitet | 35 commits, 1 bidragsyter, siste commit 2026-03-04 |
| Stars/forks | 0/0 |

### Hva det gjør

Pipeline som laster ned Lovdatas offentlige tar.bz2-arkiver (alle gjeldende
lover + sentrale forskrifter), parser XML, og konverterer til JSON/HTML/Markdown.
Inkluderer en MCP-server for Claude Desktop.

### Teknisk tilnærming

- `download_raw.py` — henter fra `api.lovdata.no/v1/publicData/get/`
- `prepare_xml.py` — encoding-deteksjon, XML-normalisering
- `build_dataset.py` — lxml-parsing, metadata-ekstraksjon, JSON-output
- Avhengigheter: `requests`, `lxml`, `chardet`, `markdown`, `rich`

### Dekning av PBL/SAK10/TEK17

Ja, men ikke spesifikt — laster ned **alle** lover og forskrifter i bulk.
PBL, SAK10, TEK17 inkluderes som del av totalpakken.

### Vurdering for Byggsok

| Aspekt | Vurdering |
|--------|-----------|
| Erstatte lovdata_cache? | **Nei, ikke nå.** Vi har allerede paragraf-nivå struktur med `pbl_sections.json` etc. Repoet gir flat dokument-output uten paragraf-hierarki. |
| Bulk-refresh av lovtekster? | **Potensielt nyttig.** Nedlastingslogikken (`download_raw.py`) kan gjenbrukes for å automatisere oppdatering når lover endres. Men vi trenger paragraf-parsing oppå. |
| MCP-server? | **Ikke relevant.** Vår classifier + hypergraph_query er langt mer sofistikert. |
| Juridisk strukturforståelse? | **Ingen.** Flat dokumentprosessering uten §-refs, kryssreferanser eller grafstruktur. |

### Anbefaling

**Lav prioritet.** Nedlastingsscriptene er nyttige som referanse hvis vi
trenger automatisert lovtekst-oppdatering i fremtiden, men gir ingen
umiddelbar verdi. Byggsok har allerede bedre datastruktur.

---

## 2. DiBK veivisere + tilsynsapp

### 2a. Losen-rammeverket og veiviserne

| Egenskap | Verdi |
|----------|-------|
| Organisasjon | DirektoratetForByggkvalitet (36 offentlige repoer) |
| Rammeverk | `losen` — TypeScript wizard-framework (919 commits, v10.0.1) |
| Veivisere | 8-10 individuelle React-apper med JSON-beslutningslogikk |
| Lisens | MIT (veiviserbygger), Apache 2.0 (tilsynsapp), ustated (veivisere) |

**Veivisere funnet:**

| Repo | Tema | Forskrift | Sist oppdatert |
|------|------|-----------|----------------|
| `dibk-bus-garasje` | Garasje uten å søke | SAK10 kap 4 | Sep 2024 |
| `dibk-bus-tilbygg` | Tilbygg/bod uten å søke | SAK10 kap 4 | Jul 2023 |
| `dibk-bruksendring` | Bruksendring | PBL + TEK17 | Nov 2024 |
| `dibk-stort-bygge` | Hvor stort kan du bygge | BYA/BRA | Mai 2023 |
| `veiviser-ansvarsrett` | Ansvarsrett (v2) | SAK10 kap 9, 11 | Sep 2024 |
| `dibk-trappeveiviser` | Trappekrav | TEK17 kap 8, 12 | Mai 2025 |
| `dibk-prodok-sjekkliste` | Produktdokumentasjon | DOK-forskriften | Mai 2019 |

**Dataformat:** Hver veiviser er én JSON-fil (`src/api/{name}.json`, 50-300 KB)
med deklarative beslutningstrær: `Page → Radio/Checkbox → Branch → Result`.
Betingelser styres av `show`-property med `and/or`-klausuler.

**Hva som ER maskinlesbart:**
- Beslutningstrestruktur (betingelser, grener, utfall)
- Regulatoriske terskler (15 m², 50 m², 4.0 m avstand)
- Terminale utfall ("kan bygge uten å søke", "må søke med fagpersoner")

**Hva som IKKE er maskinlesbart:**
- §-referanser er **nesten fraværende** i JSON. Regelverksgrunnlaget er
  bakt inn som implisitte terskelverdier, ikke som `{lov: "SAK10", §: "4-1"}`.
- Unntak: Trappeveiviseren refererer eksplisitt TEK17 §§ 8-5, 8-9, 12-2.

### 2b. Tilsynsapp

| Egenskap | Verdi |
|----------|-------|
| URL | https://github.com/DirektoratetForByggkvalitet/tilsynsapp |
| Lisens | Apache 2.0 |
| Språk | PHP |
| Siste aktivitet | Aug 2018 (dormant) |

**Den mest verdifulle datakilden.** Tilsynsapp inneholder JSON-sjekklister med:

- **6 tilsynskategorier:** Energi, Universell utforming, Avfallshåndtering,
  Brannsikkerhet, Brukstillatelse/ferdigattest, Produkter
- **Eksplisitte hjemmel-referanser:** `hjemmel`-felt som peker til spesifikke
  paragrafer (TEK10 §§ 3-1 til 15-13, PBL §§ 21-10, 29-9, SAK10 §§ 5-5 etc.)
- **Strukturert format:** Tema → Sjekkliste → Spørsmål → Sjekkpunkt → Hjemmel

**Kritisk begrensning:** Referansene peker til **TEK10** (ikke TEK17).
Paragrafnumre må mappes til gjeldende forskrift. Data fra mars 2017.

### Vurdering for Byggsok

| Datakilde | Integrasjonsverdi | Innsats | Prioritet |
|-----------|-------------------|---------|-----------|
| **Tilsynsapp-sjekklister** | **MIDDELS-HØY** — strukturerte hjemmel-refs mapper direkte til grafnoder | Medium — parse JSON, map TEK10→TEK17 | 1. |
| **Veiviser-utfall** | **MIDDELS** — terminale Result-noder inneholder DiBKs offisielle posisjon | Høy — §-refs må reverse-engineeres | 2. |
| **Veiviser-beslutningslogikk** | **LAV-MIDDELS** — terskelverdier koder anvendt lov | Svært høy — implisitt kunnskap | 3. |

### Anbefaling

**Middels prioritet.** Tilsynsapp-sjekklistene har mest konkret verdi
(strukturerte hjemmel-referanser), men TEK10→TEK17-mappingen krever arbeid.
Veiviserne er interessante som DiBKs autoritative tolkninger, men mangler
strukturerte §-referanser — integrasjon krever manuell annotasjon.

---

## 3. Jakobkoding2/lovdata-legal-ai

| Egenskap | Verdi |
|----------|-------|
| URL | https://github.com/Jakobkoding2/lovdata-legal-ai |
| Lisens | MIT |
| Aktivitet | ~18 commits over 3 dager (nov 2025), 1 bidragsyter |
| Stars/forks | 1/0 |

### Hva det gjør

Autonom pipeline: Lovdata API → chunking → FAISS-indeks → RAG Q&A API.
Prosesserer ~4000 dokumenter / ~338.000 tekst-enheter. API med `/search`,
`/detect_overlap`, `/ask_law` (bruker Claude som LLM).

### Tekniske valg

| Komponent | Valg |
|-----------|------|
| Embedding-modell | `intfloat/multilingual-e5-large` (1024d, 560M params) |
| Vektorindeks | FAISS `IndexHNSWFlat` (M=32, efConstruction=200, efSearch=120) |
| Hybrid søk | Dense (0.8) + BM25 (0.2) lineær kombinasjon |
| Reranker | `cross-encoder/ms-marco-MiniLM-L-6-v2` (top-50 → top-5) |
| Chunking | Juridisk-strukturbevisst: seksjon → ledd → setning → 350-token chunks |
| E5-prefix | `"passage: "` for dokumenter, `"query: "` for spørringer |

### Vurdering for Byggsok (P6 embedding-evaluering)

**Nyttige innsikter for vår embedding-evaluering:**

1. **E5-large er en sterk kandidat** — XLM-RoBERTa-basert, god norsk dekning.
   Bør benchmarkes mot norskspesifikke modeller:
   - `intfloat/multilingual-e5-large` (deres valg, generell multilingual)
   - `NbAiLab/nb-bert-large` (norskspesifikk, eldre arkitektur)
   - `intfloat/e5-mistral-7b-instruct` (mye større, potensielt bedre for jus)

2. **Reranker-svakhet** — `ms-marco-MiniLM-L-6-v2` er engelsktrent.
   En flerspråklig cross-encoder ville vært bedre for norsk jus.

3. **HNSW-parametere** — M=32, efConstruction=200 er rimelige for vår
   korpusstørrelse (~2500 noder).

4. **E5-prefix er kritisk** — Modellen krever `"passage: "` / `"query: "`
   prefiks for å fungere korrekt. Må inkluderes i enhver evaluering.

### Anbefaling

**Relevant for P6, ikke for direkte integrasjon.** Modellvalgene og
arkitekturmønsteret gir nyttig input til vår embedding-evaluering.
Selve pipelinen er for enkel (flat indeksering) sammenlignet med
Byggsoks hypergraf-tilnærming.

---

## Samlet prioritering

| Rang | Ressurs | Verdi for Byggsok | Neste steg |
|------|---------|-------------------|------------|
| 1 | **DiBK tilsynsapp-sjekklister** | Strukturerte hjemmel-refs, ny kildetype | Parse JSON, map TEK10→TEK17, evaluer som tilsyns-noder |
| 2 | **E5-large embedding-modell** (fra lovdata-legal-ai) | Input til P6 | Inkluder i synonym-par evaluering |
| 3 | **DiBK veiviser-utfall** | DiBKs autoritative tolkninger | Ekstraher Result-noder med betingelser |
| 4 | **cloveras/lovdata2 download-pipeline** | Automatisert lovtekst-refresh | Bookmark for fremtidig bruk |

### Hva vi IKKE bør gjøre

- **Ikke erstatte lovdata_cache** med cloveras/lovdata2 — vi har bedre struktur
- **Ikke integrere veiviser-beslutningslogikk** uten manuell §-annotasjon — for høy innsats
- **Ikke bruke lovdata-legal-ai sin pipeline** direkte — vår er mer sofistikert
- **Ikke prioritere Kartverket/Geonorge** nå — scope-utvidelse, ikke kjerneforbedring

---

## Konklusjon

Undersøkelsen viser at de eksterne repoene gir **inkrementell verdi**, ikke
transformativ endring. De viktigste funnene er:

1. **Tilsynsapp-sjekklister** kan bli en ny kildetype i hypergrafen (tilsyns-sjekkpunkter
   med hjemmel-referanser), men krever TEK10→TEK17-mapping.
2. **E5-large** er en sterk embedding-kandidat for P6-evalueringen.
3. **Lovdata2** sin nedlastingslogikk er god referanse for fremtidig automatisering.

Ingen av funnene endrer den eksisterende prioriteringslisten vesentlig.
**P6 (Embedding-evaluering)** og **P8 (Hyperkanter for sub-noder)** forblir
høyere prioritet enn integrasjon av disse eksterne ressursene.
