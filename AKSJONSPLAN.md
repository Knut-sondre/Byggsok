# Aksjonsplan: Byggsok MCP-server for norsk bygningsrett

> Sist oppdatert: 2026-02-20
> Status: Fase 3 ferdig — deployed. Kartlegging av rettskildelandskapet gjennomført.
>
> **Nytt**: Se `data/KATEGORISERING.md` for komplett kartlegging av rettskildehierarkiet
> og plan for utvidelse av referansedata.

## Mål

Bygge en MCP-server som gir Claude (i Claude Code og claude.ai) tilgang til
strukturerte rettskilder for norsk bygningsrett. Brukere skal kunne stille
juridiske spørsmål og få svar fundert i korrekte, oppdaterte rettskilder.

---

## Oversikt over fasene

| Fase | Hva | Resultat |
|------|-----|----------|
| **0** | Kartlegging og schema | Definert datamodell og filstruktur | Ferdig |
| **1** | Referansefiler | Strukturert innhold klart for søk (12 dok.) | Ferdig (kjerne) |
| **2** | MCP-server | Fungerende server med 4 søkeverktøy | Ferdig |
| **3** | Deployment | HTTP-transport, Dockerfile, CI/CD | Ferdig |
| **4** | Forbedring | Semantisk søk, flere kilder | Planlagt |

---

## Fase 0: Kartlegging og schema-design

### 0.1 Kartlegg rettskildetyper

Identifiser hvilke rettskilder som er relevante og tilgjengelige:

| Rettskildetype | Eksempler | Kilde/tilgang | Prioritet |
|----------------|-----------|---------------|-----------|
| **Lov** | Plan- og bygningsloven (pbl.) | Lovdata (offentlig) | Høy |
| **Forskrift** | TEK17, SAK10, Byggteknisk forskrift | Lovdata (offentlig) | Høy |
| **Veiledning til forskrift** | VTEK17, VSAK10 | DIBK.no | Høy |
| **Tolkningsuttalelser** | KDDs uttalelser om pbl. | Regjeringen.no | Høy |
| **Forarbeider** | Ot.prp. nr. 32 (2007-2008), NOU-er | Regjeringen.no | Medium |
| **Rundskriv** | H-rundskriv om byggesak | Regjeringen.no | Medium |
| **Temaveiledere** | DIBKs temaveiledere | DIBK.no | Medium |
| **Rettspraksis** | Sivilombudet, statsforvaltere | Diverse | Lav (fase 4) |

**Oppgaver:**
- [ ] Gå gjennom hver kildetype og vurder omfang
- [ ] Avklar opphavsrett/bruksrett for hver kilde
- [ ] Prioriter hvilke kilder som gir mest verdi først
- [ ] Bestem granularitetsnivå (hele lover vs. enkeltparagrafer)

### 0.2 Design schema for referansefiler

Alle referansefiler følger et felles metadataformat (frontmatter) + innhold (markdown).

#### Schema: Felles frontmatter

```yaml
---
id: string            # Unik identifikator, f.eks. "pbl-19-2"
type: enum            # lov | forskrift | veiledning | tolkningsuttalelse |
                      # forarbeid | rundskriv | temaveileder
title: string         # Tittel på dokumentet/bestemmelsen
short_title: string   # Kort referansenavn, f.eks. "pbl. § 19-2"
law_reference: string # Lovhenvisning, f.eks. "pbl-19-2"
chapter: string       # Kapittel, f.eks. "19"
section: string       # Paragraf, f.eks. "2"
topics: [string]      # Emneord for søk
source_url: string    # URL til originalkilden
source_name: string   # Navn på utgiver (KDD, DIBK, etc.)
date: string          # Dato for dokumentet/siste endring
last_verified: string # Dato vi sist verifiserte innholdet
status: enum          # gjeldende | historisk | opphevet
related: [string]     # Relaterte dokument-IDer
---
```

#### Schema: Per rettskildetype

**Lov/forskrift** (`type: lov` / `type: forskrift`):
```yaml
---
# ... felles felter ...
effective_date: string    # Ikrafttredelsesdato
amendment_history: string # Kort om siste endringer
---
# Lovtekst

## Bestemmelsen
[Lovteksten]

## Formål
[Formålet med bestemmelsen]

## Vilkår
[Opplisting av vilkår]

## Merknader
[Sentrale tolkningsspørsmål]
```

**Tolkningsuttalelse** (`type: tolkningsuttalelse`):
```yaml
---
# ... felles felter ...
issuer: string            # Utstedende organ (KDD, DIBK, etc.)
case_reference: string    # Saksnummer/referanse
question_summary: string  # Kort om spørsmålet
conclusion_summary: string # Kort om konklusjonen
law_sections: [string]    # Berørte lovbestemmelser
---
# Innhold

## Spørsmål
[Hva ble spurt om]

## Bakgrunn
[Sakens bakgrunn]

## Vurdering
[Organets juridiske vurdering]

## Konklusjon
[Konklusjonen]
```

**Veiledning** (`type: veiledning`):
```yaml
---
# ... felles felter ...
regulation_reference: string  # Hvilken forskrift den veileder til
---
# Innhold

## Forskriftstekst
[Selve forskriftskravet]

## Veiledning
[DIBKs veiledning]

## Preaksepterte ytelser
[Konkrete løsninger som oppfyller kravet]

## Anbefalinger
[Anbefalinger utover minimumskrav]
```

**Forarbeid** (`type: forarbeid`):
```yaml
---
# ... felles felter ...
document_type: string     # Ot.prp. | NOU | Innst. | Prop.
parliament_session: string # Stortingsperiode
---
# Innhold
[Relevante utdrag, organisert per tema/paragraf]
```

### 0.3 Design filstruktur

```
data/
├── schema/
│   ├── frontmatter.schema.json    # JSON Schema for validering
│   └── README.md                  # Dokumentasjon av schema
│
├── lov/
│   ├── pbl/                       # Plan- og bygningsloven
│   │   ├── _index.yaml            # Metadata om hele loven
│   │   ├── kap01-fellesbestemmelser.md
│   │   ├── kap19-dispensasjon.md
│   │   ├── kap20-soeknadssystemet.md
│   │   ├── kap21-krav-til-soeknad.md
│   │   ├── kap25-tilsyn.md
│   │   ├── kap28-krav-til-byggetomta.md
│   │   ├── kap29-krav-til-tiltaket.md
│   │   └── ...
│   └── naboloven/
│       └── ...
│
├── forskrift/
│   ├── tek17/
│   │   ├── _index.yaml
│   │   ├── kap01-fellesbestemmelser.md
│   │   ├── kap05-grad-av-utnytting.md
│   │   ├── kap07-sikkerhet-mot-naturpaakjenninger.md
│   │   ├── kap11-sikkerhet-ved-brann.md
│   │   ├── kap12-planlosning.md
│   │   └── ...
│   ├── sak10/
│   │   └── ...
│   └── dok/
│       └── ...
│
├── veiledning/
│   ├── vtek17/
│   │   ├── kap11-sikkerhet-ved-brann.md
│   │   ├── kap12-planlosning.md
│   │   └── ...
│   └── vsak10/
│       └── ...
│
├── tolkningsuttalelser/
│   ├── _index.yaml               # Oversikt over alle uttalelser
│   ├── kdd/                      # Kommunal- og distr.dep.
│   │   ├── dispensasjon/
│   │   │   ├── 2024-disp-plankrav.md
│   │   │   └── ...
│   │   ├── soeknadssystemet/
│   │   │   └── ...
│   │   └── tilsyn/
│   │       └── ...
│   └── dibk/                     # Direktoratet for byggkvalitet
│       └── ...
│
├── forarbeider/
│   ├── ot-prp-nr-32-2007-2008.md   # Hoveddokument for ny pbl.
│   ├── ot-prp-nr-45-2007-2008.md
│   ├── nou-2003-24.md
│   ├── nou-2005-12.md
│   └── ...
│
├── rundskriv/
│   └── ...
│
└── temaveiledere/
    ├── brannvern-i-smaahubebyggelse.md
    ├── universell-utforming.md
    └── ...
```

### 0.4 Design søkeindeks

For effektivt søk trenger vi en indeksfil:

```yaml
# data/search-index.yaml (genereres automatisk fra frontmatter)
entries:
  - id: "pbl-19-2"
    type: "lov"
    title: "Dispensasjon"
    topics: ["dispensasjon", "plankrav", "byggeforbud"]
    path: "data/lov/pbl/kap19-dispensasjon.md"
    sections: ["19-1", "19-2", "19-3", "19-4"]

  - id: "kdd-2024-disp-plankrav"
    type: "tolkningsuttalelse"
    title: "Dispensasjon fra plankrav"
    topics: ["dispensasjon", "plankrav", "LNF"]
    path: "data/tolkningsuttalelser/kdd/dispensasjon/2024-disp-plankrav.md"
    law_sections: ["19-2"]
```

### 0.5 Leveranser fase 0

- [ ] Endelig schema (frontmatter.schema.json)
- [ ] Mappestruktur opprettet
- [ ] _index.yaml for hver hovedkategori
- [ ] README med dokumentasjon av schema og konvensjoner
- [ ] Godkjenning av oppdeling/granularitet

---

## Fase 1: Referansefiler

### 1.1 Pilotinnhold — Dispensasjon (pbl. kap. 19)

Start med ett avgrenset tema for å teste schema og struktur:

- [ ] `data/lov/pbl/kap19-dispensasjon.md` — Lovtekst §§ 19-1 til 19-4
- [ ] `data/forarbeider/ot-prp-nr-32-dispensasjon.md` — Relevante utdrag
- [ ] `data/tolkningsuttalelser/kdd/dispensasjon/` — 3-5 uttalelser
- [ ] Validere at schema fungerer i praksis
- [ ] Juster schema basert på erfaringer

### 1.2 Kjerneinnhold — Plan- og bygningsloven

Utvid til de mest brukte kapitlene:

- [ ] Kap. 1: Fellesbestemmelser (formål, virkeområde)
- [ ] Kap. 11-12: Arealplaner (kommuneplan, reguleringsplan)
- [ ] Kap. 19: Dispensasjon (allerede gjort)
- [ ] Kap. 20: Søknadssystemet
- [ ] Kap. 21: Krav til søknad og tillatelse
- [ ] Kap. 25: Tilsyn
- [ ] Kap. 28: Krav til byggetomta
- [ ] Kap. 29: Krav til tiltaket
- [ ] Kap. 31: Krav til eksisterende byggverk
- [ ] Kap. 32: Ulovlighetsoppfølging

### 1.3 Kjerneinnhold — TEK17 og veiledning

- [ ] Kap. 5: Grad av utnytting (BYA, BRA, etc.)
- [ ] Kap. 7: Sikkerhet mot naturpåkjenninger
- [ ] Kap. 8: Uteareal og plassering av byggverk
- [ ] Kap. 11: Sikkerhet ved brann
- [ ] Kap. 12: Planløsning og bygningsdeler
- [ ] Kap. 13: Miljø og helse
- [ ] Kap. 14: Energi
- [ ] Tilhørende VTEK17-veiledning for hvert kapittel

### 1.4 Kjerneinnhold — SAK10

- [ ] Kap. 1-4: Tiltak uten søknadsplikt / med søknadsplikt
- [ ] Kap. 5: Krav til ansvarlige foretak
- [ ] Kap. 11-13: Kvalifikasjonskrav
- [ ] Kap. 14-16: Sentral godkjenning

### 1.5 Tolkningsuttalelser og forarbeider

- [ ] Samle tolkningsuttalelser fra KDD (systematisert per tema)
- [ ] Samle tolkningsuttalelser fra DIBK
- [ ] Utdrag fra Ot.prp. nr. 32 (2007-2008) — hovedproposisjonen
- [ ] Utdrag fra Ot.prp. nr. 45 (2007-2008) — byggesaksdelen
- [ ] Relevante NOU-er

### 1.6 Kvalitetssikring

- [ ] Alle filer validerer mot schema
- [ ] Kryssreferanser (related-felt) er korrekte
- [ ] Søkeindeks genereres korrekt
- [ ] Stikkprøvekontroll av innhold mot originalkilder
- [ ] Datoer og status er korrekte

### 1.7 Leveranser fase 1

- [ ] Komplett referansedatasett for prioriterte rettskilder
- [ ] Validert søkeindeks
- [ ] Dokumentasjon av dekningsgrad

---

## Fase 2: MCP-server

### 2.1 Prosjektoppsett

- [ ] Velg runtime: Node.js med TypeScript (anbefalt for MCP SDK)
- [ ] Initialiser prosjekt: `npm init`, `tsconfig.json`
- [ ] Installer MCP SDK: `@modelcontextprotocol/sdk`
- [ ] Sett opp mappestruktur for serveren

```
server/
├── src/
│   ├── index.ts           # Server entry point
│   ├── tools/
│   │   ├── search.ts      # Generell søkefunksjon
│   │   ├── lov.ts         # Lovoppslag
│   │   ├── tolkninger.ts  # Tolkningsuttalelser
│   │   ├── veiledning.ts  # Veiledningssøk
│   │   └── forarbeider.ts # Forarbeidssøk
│   ├── data/
│   │   ├── loader.ts      # Laster og parser markdown+frontmatter
│   │   └── indexer.ts     # Bygger søkeindeks ved oppstart
│   └── search/
│       ├── text-search.ts # Enkel tekstbasert søk
│       └── types.ts       # Delte typer
├── data/ -> ../data/      # Symlink til referansefiler
├── package.json
├── tsconfig.json
└── Dockerfile
```

### 2.2 Implementer datalag

- [ ] Markdown+frontmatter parser (gray-matter + marked)
- [ ] Dataloader som leser alle referansefiler ved oppstart
- [ ] Søkeindeks i minnet (invertert indeks over topics, paragrafer, etc.)
- [ ] Tekstsøk med relevans-scoring

### 2.3 Implementer MCP-verktøy

| Verktøy | Beskrivelse | Parametere |
|---------|-------------|------------|
| `search_rettskilder` | Generelt søk på tvers av alle kilder | `query`, `type?`, `paragraf?` |
| `get_lovtekst` | Hent lovtekst for spesifikk bestemmelse | `lov`, `paragraf` |
| `search_tolkningsuttalelser` | Søk i tolkningsuttalelser | `paragraf?`, `tema?`, `fritekst?` |
| `get_veiledning` | Hent veiledning til forskriftsbestemmelse | `forskrift`, `kapittel`, `paragraf?` |
| `search_forarbeider` | Søk i forarbeider | `paragraf?`, `tema?` |
| `list_sources` | List alle tilgjengelige kilder | `type?` |

- [ ] Implementer hvert verktøy
- [ ] Skriv server instructions som forklarer Claude når hvert verktøy er nyttig
- [ ] Legg til god feilhåndtering og valideringsbeskjeder

### 2.4 Testing

- [ ] Enhetstester for søkelogikk
- [ ] Integrasjonstester for MCP-verktøy
- [ ] Test med Claude Code lokalt: `claude mcp add --transport stdio byggsok node server/dist/index.js`
- [ ] Verifiser at Claude bruker verktøyene riktig på reelle spørsmål

### 2.5 Leveranser fase 2

- [ ] Fungerende MCP-server
- [ ] Alle verktøy implementert og testet
- [ ] Lokalt verifisert med Claude Code

---

## Fase 3: Deployment

### 3.1 Velg hosting

Vurder alternativer:

| Plattform | Fordeler | Ulemper |
|-----------|----------|---------|
| Railway | Enkelt, git-deploy | Kostnad ved mye trafikk |
| Render | Gratis tier tilgjengelig | Kald start |
| Cloudflare Workers | Svært rask, billig | Minnebegrensninger |
| Fly.io | God kontroll, rimelig | Noe mer oppsett |
| Egen VPS | Full kontroll | Drift og vedlikehold |

- [ ] Velg plattform
- [ ] Sett opp CI/CD (GitHub Actions → deploy ved push)

### 3.2 Gjør serveren tilgjengelig

- [ ] Deploy serveren med HTTPS-endepunkt
- [ ] Sett opp autentisering (API-nøkkel eller OAuth)
- [ ] Dokumenter tilkoblings-URL

### 3.3 Brukertilgang

- [ ] Dokumenter oppsett for Claude Code-brukere:
  ```bash
  claude mcp add --transport http byggsok https://byggsok.example.com/mcp \
    --header "Authorization: Bearer <nøkkel>"
  ```
- [ ] Dokumenter oppsett for claude.ai-brukere (Connectors)
- [ ] Lag en enkel onboarding-guide

### 3.4 Leveranser fase 3

- [ ] MCP-server live og tilgjengelig
- [ ] Brukerdokumentasjon
- [ ] Minimum 2 testbrukere har verifisert at det fungerer

---

## Fase 4: Forbedring (fremtidig)

### 4.1 Semantisk søk
- [ ] Generer embeddings for alle referansefiler
- [ ] Implementer vektorsøk (f.eks. med Qdrant eller pgvector)
- [ ] Hybrid søk: tekst + vektor

### 4.2 Utvidet innhold
- [ ] Rettspraksis fra Sivilombudet
- [ ] Vedtak fra statsforvaltere
- [ ] Kommunale vedtekter og planbestemmelser
- [ ] Standarder (NS-krav referert i TEK17)

### 4.3 Automatisk oppdatering
- [ ] Scraper/RSS for nye tolkningsuttalelser
- [ ] Varsling ved lovendringer
- [ ] Versjonering av referansefiler

### 4.4 Skill-fil for Claude Code
- [ ] Lag en juridisk metode-prompt som skill
- [ ] Skill instruerer Claude i rettskildelære og bruk av MCP-verktøyene
- [ ] Kombinasjon: MCP for data + skill for metode

---

## Neste steg

**Fase 0–3 er gjennomført.** Serveren er funksjonell med:
- 12 referansedokumenter (pbl., TEK17, SAK10, tolkningsuttalelser, forarbeider)
- 4 MCP-verktøy (search_rettskilder, get_lovtekst, search_tolkningsuttalelser, list_sources)
- Stdio- og HTTP-transport (Streamable HTTP)
- Dockerfile og GitHub Actions CI

**Neste prioriteringer:**
1. Velg hosting-plattform og deploy (Railway, Render, Fly.io)
2. Utvid referansedata (fase 1 har mer innhold som kan legges til)
3. Lag juridisk metode-skill (fase 4.4)
4. Vurder semantisk søk når datamengden vokser (fase 4.1)

---

## Beslutninger å ta

| # | Beslutning | Alternativer | Status |
|---|-----------|-------------|--------|
| 1 | Granularitet for lovfiler | Én fil per kapittel vs. én per paragraf | Åpen |
| 2 | Språk for MCP-server | TypeScript vs. Python | Anbefaler TS |
| 3 | Hosting-plattform | Se fase 3.1 | Åpen |
| 4 | Autentisering | API-nøkkel vs. OAuth | Åpen |
| 5 | Opphavsrett til innhold | Avklar bruksrett per kilde | Åpen |
| 6 | Søketeknologi | Tekstsøk vs. embeddings fra start | Anbefaler tekst først |
