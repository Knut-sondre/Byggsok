# Aksjonsplan: Byggsok MCP-server for norsk bygningsrett

> Sist oppdatert: 2026-02-20
> Status: Fase 0–3 ferdig. Fase 1B (vertikal utbygging) pågår — dispensasjon komplett.
>
> Se `data/KATEGORISERING.md` for komplett kartlegging av rettskildehierarkiet.

## Mål

Bygge en **salgbar tjeneste** i form av en MCP-server som gir Claude
(i Claude Code og claude.ai) tilgang til strukturerte rettskilder for norsk
bygningsrett. Brukere skal kunne stille juridiske spørsmål og få svar fundert
i korrekte, oppdaterte rettskilder med full kildehenvisning.

---

## Oversikt over fasene

| Fase | Hva | Status |
|------|-----|--------|
| **0** | Kartlegging og schema | **Ferdig** — datamodell, filstruktur, JSON Schema |
| **1A** | Referansefiler (kjerne) | **Ferdig** — 12 filer, pbl/TEK17/SAK10 |
| **2** | MCP-server | **Ferdig** — TypeScript, 4 verktøy |
| **3** | Deployment | **Ferdig** — Render.com, Streamable HTTP, CI/CD |
| **1B** | Vertikal utbygging | **Pågår** — dispensasjon ferdig, neste tema TBD |
| **1C** | Typede relasjoner i grafen | **Åpen** — se diskusjon nedenfor |
| **4** | Forbedring | Planlagt — semantisk søk, skill, auto-oppdatering |

---

## Ferdigstilte faser (0, 1A, 2, 3)

### Fase 0: Kartlegging og schema — FERDIG

- [x] Kartlagt rettskildetyper og normhierarki
- [x] Designet YAML frontmatter-schema med typespesifikke felter
- [x] Definert filstruktur (data/ med lov/, forskrift/, tolkningsuttalelser/ osv.)
- [x] JSON Schema for validering (`data/schema/frontmatter.schema.json`)
- [x] Komplett kartlegging i `data/KATEGORISERING.md`

### Fase 1A: Kjerne-referansefiler — FERDIG

12 filer opprettet:

| Type | Fil | Status |
|------|-----|--------|
| Lov | pbl kap. 1, 19, 20, 21, 29, 31, 32 | Ferdig |
| Forskrift | TEK17 kap. 5, 11 | Ferdig |
| Forskrift | SAK10 kap. 2-4 | Ferdig |
| Tolkningsuttalelse | 2 stk (dispensasjon) | Ferdig |

### Fase 2: MCP-server — FERDIG

- [x] TypeScript med `@modelcontextprotocol/sdk`
- [x] 4 verktøy: `search_rettskilder`, `get_lovtekst`, `search_tolkningsuttalelser`, `list_sources`
- [x] Markdown+frontmatter parser, invertert søkeindeks
- [x] Stdio- og HTTP-transport (Streamable HTTP)

### Fase 3: Deployment — FERDIG

- [x] Render.com med Dockerfile
- [x] GitHub Actions CI/CD
- [x] HTTPS-endepunkt

---

## Fase 1B: Vertikal utbygging — PÅGÅR

Strategi: Bygg ut **vertikalt** — komplett dekning per tema, nedover hele
rettskildehierarkiet (lov → forskrift → veiledning → tolkningsuttalelser →
forarbeider → rundskriv → tilgrensende lovverk).

### Nåværende dekning (28 innholdsfiler)

| Kilde | Filer | Temaer dekket |
|-------|:-----:|---------------|
| Lov (pbl) | 7 | kap. 1, 19, 20, 21, 29, 31, 32 |
| Lov (nml) | 1 | kap. 2 (§§ 7-12, miljørettslige prinsipper) |
| Forskrift (TEK17) | 2 | kap. 5, 11 |
| Forskrift (SAK10) | 1 | kap. 2-4 |
| Tolkningsuttalelser | 9 | 7 dispensasjon, 2 strandsone |
| Forarbeider | 2 | Ot.prp. 32 (dispensasjon), Prop. 169 L |
| Rundskriv | 2 | SPR strandsonen, H-2/14 innsigelse |
| Veiledning | 0 | — |
| Temaveiledere | 0 | — |

### Dispensasjonsvertikalen — FERDIG

Første tema bygd ut komplett gjennom alle hierarkinivåer:

```
pbl § 19-2 (Dispensasjonsvedtaket)
    │
    ├── Tolkningsuttalelser (9 stk)
    │   ├── 2024: Relevante fordeler                            ✅
    │   ├── 2025: Samlet eller enkeltvis                        ✅
    │   ├── 2025: VA-anlegg i 100-metersbeltet                  ✅
    │   ├── 2025: Dispensasjon fra statlig reguleringsplan       ✅
    │   ├── 2023: Vindkraft — plan vs. dispensasjon              ✅
    │   ├── 2025: Samtykke regional planbestemmelse (§ 8-5)      ✅
    │   └── 2016: Vilkår for dispensasjon — villavogner           ✅
    │
    ├── Strandsone-tolkninger (2 stk)
    │   ├── 2016: Eldre planer uten byggegrense                  ✅
    │   └── 2019: Byggegrense etter § 1-8 tredje ledd            ✅
    │
    ├── Forarbeider (2 stk)
    │   ├── Ot.prp. nr. 32 (2007-2008) — plandelen              ✅
    │   │   (rettsanvendelsesskjønn vs. fritt skjønn,
    │   │    Trallfa-dommen, kvalifisert interesseovervekt)
    │   └── Prop. 169 L (2020-2021) — endring § 19-2            ✅
    │       (forkastede forslag, videreført terskel)
    │
    ├── Rundskriv (2 stk)
    │   ├── SPR strandsonen (differensiert forvaltning)          ✅
    │   └── H-2/14 innsigelse (nasjonale/regionale interesser)   ✅
    │
    └── Tilgrensende lovverk
        └── Naturmangfoldloven §§ 7-12 (miljøprinsipper)        ✅
            (§ 7 portalbestemmelse, Sivilombudet-praksis,
             sjekkliste for dispensasjonssaker)
```

**Erfaringer fra dispensasjonsvertikalen:**
- Vertikal utbygging ga høy sammenhengskraft — alle kilder refererer hverandre
- Tolkningsuttalelser er den mest verdifulle kildetypen for praktikere
- Forarbeider med sidereferanser og rettslige distinksjoner gir dybde
- Tilgrensende lovverk (nml) viste seg kritisk — uten det mangler sjekklisten
- Kryssreferanser (`related`-feltet) er nå 13 oppføringer i kap19 alene →
  motiverer **typede relasjoner** (se fase 1C)

### Neste vertikal — velg tema

| # | Tema | Kompleksitet | Praktisk nytte | Anbefaling |
|---|------|:------------:|:--------------:|------------|
| 1 | **Søknadssystemet** (pbl kap. 20-21, SAK10 kap. 2-5) | Middels | Svært høy | **Anbefalt neste** |
| 2 | Brannsikkerhet (TEK17 kap. 11, VTEK17) | Høy | Høy | Veileder-tung |
| 3 | Grad av utnytting (TEK17 kap. 5, H-2300) | Middels | Høy | Kalkulasjonstung |
| 4 | Plassering og avstand (§ 29-4, H-8/15) | Middels | Svært høy | Mye tolkningspraksis |
| 5 | Naturfare (§ 28-1, TEK17 kap. 7) | Middels | Høy | Temaveileder-tung |

**Anbefaling**: Søknadssystemet, fordi:
- Kap. 20-21 finnes allerede i lov-filene — mye grunnlag på plass
- SAK10 kap. 2-4 finnes allerede
- Svarer på den vanligste typen spørsmål: «Trenger jeg søknad?» / «Hva slags søknad?»
- Mange tolkningsuttalelser tilgjengelig om grensedragningene

---

## Fase 1C: Typede relasjoner — ÅPEN

### Problem

`related`-feltet er i dag en flat liste med ID-er:

```yaml
related:
  - pbl-kap1
  - nml-kap2-prinsipper
  - ot-prp-32-2007-2008-dispensasjon
  - kdd-2024-dispensasjon-relevante-fordeler
  - spr-strandsonen
```

Med 13+ relasjoner i dispensasjonsfilen er det umulig å vite **hva slags
relasjon** det er uten å slå opp dokumentet. MCP-serveren kan heller ikke
prioritere eller filtrere.

### Forslag til typede relasjoner

Tre mulige tilnærminger — venter på diskusjon:

#### Alternativ A: Objekt-per-relasjon (mest eksplisitt)

```yaml
related:
  - id: kdd-2024-dispensasjon-relevante-fordeler
    rel: tolket_av
  - id: ot-prp-32-2007-2008-dispensasjon
    rel: forarbeid
  - id: nml-kap2-prinsipper
    rel: sektorlov
```

#### Alternativ B: Gruppert per type (mest lesbart)

```yaml
related:
  tolket_av:
    - kdd-2024-dispensasjon-relevante-fordeler
    - kdd-2025-dispensasjon-samlet-enkeltvis
  forarbeid:
    - ot-prp-32-2007-2008-dispensasjon
    - prop-169-l-2020-2021
  sektorlov:
    - nml-kap2-prinsipper
  rundskriv:
    - spr-strandsonen
    - h-2-14-innsigelse
```

#### Alternativ C: Flat liste + konvensjon (minst endring)

Beholde flat liste, men la MCP-serveren utlede relasjonstype fra
dokumentets `type`-felt i frontmatter. Fordel: ingen skjemaendring.
Ulempe: mister relasjoner som `sektorlov`, `endret_ved`, `hjemmel`.

### Foreslåtte relasjonstyper

| Relasjonstype | Retning | Beskrivelse | Eksempel |
|---------------|---------|-------------|----------|
| `hjemmel` | lov → forskrift | Forskrift er hjemlet i denne | pbl § 29-5 → TEK17 |
| `utfyller` | forskrift → lov | Utfyller/detaljerer loven | SAK10 kap. 4 → pbl § 20-5 |
| `veileder` | veiledning → forskrift | Veiledning til denne | VTEK17 § 11-2 → TEK17 § 11-2 |
| `tolket_av` | lov → tolkningsuttalelse | Tolkningsuttalelse om denne | pbl § 19-2 → KDD-uttalelse |
| `forarbeid` | lov → forarbeid | Forarbeid drøfter denne | pbl kap. 19 → Ot.prp. 32 |
| `endret_ved` | lov → endringslov | Endret av lov/proposisjon | pbl § 19-2 → Prop. 169 L |
| `sektorlov` | lov → annen lov | Tverrgående lovkrav | pbl § 19-2 → nml §§ 8-12 |
| `rundskriv` | lov → rundskriv | Rundskriv om denne | pbl § 19-2 → SPR strandsonen |
| `erstattet_av` | gammel → ny | Historisk avløsning | pbl 1985 → pbl 2008 |
| `relatert` | * → * | Generell tematisk | Fallback |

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
- [ ] Scraper/RSS for nye tolkningsuttalelser fra regjeringen.no
- [ ] Varsling ved lovendringer (Lovdata API?)
- [ ] Versjonering av referansefiler (git-basert changelog)

### 4.4 Juridisk metode-skill
- [ ] Lag en juridisk metode-prompt som Claude Code-skill
- [ ] Skill instruerer Claude i rettskildelære og bruk av MCP-verktøyene
- [ ] Kombinasjon: MCP for data + skill for metode = komplett rådgivning

### 4.5 Kommersialisering
- [ ] Prismodell (per bruker, per organisasjon, per API-kall)
- [ ] Brukeradministrasjon og autentisering
- [ ] Onboarding-guide for kunder
- [ ] Landing page / markedsføring

---

## Beslutninger

| # | Beslutning | Valgt | Status |
|---|-----------|-------|--------|
| 1 | Granularitet lovfiler | Én fil per kapittel | **Besluttet** |
| 2 | Språk MCP-server | TypeScript | **Besluttet** |
| 3 | Hosting | Render.com | **Besluttet** |
| 4 | Autentisering | TBD | Åpen |
| 5 | Opphavsrett til innhold | Offentlige rettskilder, strukturert gjengivelse | Antas OK |
| 6 | Søketeknologi | Tekstsøk først, embeddings i fase 4 | **Besluttet** |
| 7 | Utbyggingsstrategi | Vertikal (ett tema komplett) | **Besluttet** |
| 8 | Relasjonstyper i grafen | A (objekt), B (gruppert), eller C (flat) | **Åpen — diskuteres** |
| 9 | Neste vertikal | Søknadssystemet anbefalt | **Åpen** |
