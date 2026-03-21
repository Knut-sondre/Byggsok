# KDD-uttalelser — Fullstendig Index

> **Oppsummering av alle tolkningsuttalelser fra Kommunal- og Departementet (KDD) i Byggsok-databasen.**
>
> Databasen inneholder **306 strukturerte KDD-uttalelser** om plan- og bygningsloven, organisert tematisk.
>
> **Status:** 302 nylig konvertert fra rådata og strukturert med YAML-frontmatter + 5 tidligere ferdige uttalelser

---

## Oversikt

**Totalt:** 306 uttalelser

**Organisert i 8 kategorier:**

| Kategori | Antall | Beskrivelse |
|----------|--------|-------------|
| [Byggesak](#byggesak) | 115 | Søknadsplikt, tillatelse, saksbehandling |
| [Øvrig](#øvrig) | 141 | Diverse PBL-spørsmål |
| [Ulovlighetsfølging](#ulovlighetsfølging) | 20 | Ulovlige tiltak, kontroll, pålegg |
| [Eksisterende byggverk](#eksisterende-byggverk) | 13 | Tiltak på gamle bygg, bruksendring |
| [Rivning](#rivning) | 5 | Rivninger, nedrivningsplikt |
| [Klage](#klage) | 4 | Klageprosess, klagefrist |
| [Dispensasjon](#dispensasjon) | 7 | Dispensasjon fra plan- og byggelover |
| [Strandsone](#strandsone) | 1 | 100-metersbeltet, strandsonebeskyttelse |

---

## Kategorier

### Byggesak
**115 uttalelser** om søknadsplikt, byggetillatelse og saksbehandling

Dekker:
- Hvilket som må ha byggesøknad (pbl. § 20-1)
- Søknadsomfang og dokumentasjon
- Saksbehandlingstid og frister
- Betinget godkjenning
- Arkitektkrav og arbeidstegninger

Eksempler:
- `2010-10-2102-3.md` — Tiltak på eksisterende bebyggelse
- `2011-11-1082-2.md` — Søknadspliktige tiltak
- `2008-08-2303-11.md` — Ulovlighetssaker

**Plassering:** `/byggesak/`

---

### Øvrig
**141 uttalelser** om diverse PBL-spørsmål

Dette er en samlekat egori for uttalelser som ikke passer i andre kategorier, inkludert:
- Tolking av lovord
- Prosessuelle spørsmål
- Administrative rutiner
- Forholdet mellom ulike lovbestemmelser
- Tekniske og administrative forhold

**Plassering:** `/øvrig/`

---

### Ulovlighetsfølging
**20 uttalelser** om kommunenes plikt til å forfølge ulovlige tiltak

Dekker:
- Plan- og bygningsloven § 32-1 (forfølgingsplikt)
- Pålegg og riving
- Ordningsmulkt og tvangsmulkt
- Henvendelser om ulovlige forhold
- Prioritering av ulovlighetssaker
- Forholdet mellom tillatelse og ulovlighetspålegg

Eksempler:
- Pålegg om riving
- Håndtering av varsler om ulovlig bygging
- Ufravikelige frister for oppfølging

**Plassering:** `/ulovlighetsfølging/`

---

### Eksisterende byggverk
**13 uttalelser** om tiltak på eksisterende bygninger

Dekker:
- Pbl. § 31-2 (materielle krav ved tiltak)
- Bruksendring (§ 31-3)
- Energikrav ved ombygging
- Tilgjengelighetskrav
- Unntak for små tiltak
- Påbygg og tilbygg

Eksempler:
- Energikrav ved renovering
- Tilgjengelighet i eksisterende bygg
- Vannlekkasje og fuktproblemer

**Plassering:** `/eksisterende-byggverk/`

---

### Rivning
**5 uttalelser** om nedrivning av bygninger

Dekker:
- Rivningstillatelse (pbl. § 26-1)
- Rivningsplikt
- Kostnadsspørsmål ved rivning
- Arkeologiske krav

**Plassering:** `/rivning/`

---

### Klage
**4 uttalelser** om klagebehandling

Dekker:
- Klagefrist (pbl. § 30-5)
- Klageprosess
- Klagekompetanse
- Forholdet til kommune og fylkesmann

**Plassering:** `/klage/`

---

### Dispensasjon
**7 uttalelser** om dispensasjon fra plan- og byggelover

Dekker:
- Dispensasjonskriterier (pbl. § 19-2)
- Vilkår for dispensasjon
- Dispensasjonsmyndighet
- Klage på dispensasjon

Inkluderer de **5 tidligere ferdige uttalelsene**:
- `2016-vilkaar-dispensasjon-villavogner.md` — Vilkår for dispensasjon
- `2023-vindkraft-dispensasjon.md` — Vindkraft og dispensasjon
- `2024-relevante-fordeler.md` — Relevante fordeler
- `2025-dispensasjon-fra-statlig-reguleringsplan.md` — Statlige reguleringsplaner
- `2025-samtykke-regional-planbestemmelse.md` — Regional planbestemmelse

Plus 2 konverterte fra rådata.

**Plassering:** `/dispensasjon/`

---

### Strandsone
**1 uttalelse** (5 inkludert tidligere ferdig)

Dekker:
- Pbl. § 1-8 (100-metersbeltet)
- Byggegrens i strandsonen
- Eldre reguleringsplaner
- VA-anlegg

Inkluderer:
- `2016-eldre-reguleringsplaner-uten-byggegrense.md`
- `2019-byggegrense-tredje-ledd.md`
- `2025-va-anlegg-100-metersbeltet.md`

**Plassering:** `/strandsone/`

---

## Filstruktur

Hver uttalelse er nå strukturert som:

```markdown
---
id: kdd-<year>-<ref>
type: tolkningsuttalelse
issuer: KDD
date: "<year>-01-01"
reference: "<reference>"
title: "..."
url: "..."
summary: >
  ...
topics:
  - topic1
  - topic2
status: gjeldende
last_verified: "2026-02-23"
---

# Tittel

> **Kilde:** [link](url)
> **Referanse:** 10/2102-3

[Full statement text]
```

**Eksempel:** `/byggesak/2010-10-2102-3.md`

---

## Søk og Navigasjon

### Søk etter kategori
- [Byggesak](/byggesak/) (115)
- [Øvrig](/øvrig/) (141)
- [Ulovlighetsfølging](/ulovlighetsfølging/) (20)
- [Eksisterende byggverk](/eksisterende-byggverk/) (13)
- [Rivning](/rivning/) (5)
- [Klage](/klage/) (4)
- [Dispensasjon](/dispensasjon/) (7)
- [Strandsone](/strandsone/) (1+4)

### Søk etter lovbestemmelse
- **§ 20-1** (Søknadsplikt) → Byggesak
- **§ 21-** (Saksbehandling) → Byggesak
- **§ 26-1** (Rivning) → Rivning
- **§ 31-2** (Eksisterende byggverk) → Eksisterende byggverk
- **§ 32-1** (Ulovlighetsfølging) → Ulovlighetsfølging
- **§ 1-8** (Strandsone) → Strandsone
- **§ 19-2** (Dispensasjon) → Dispensasjon
- **§ 30-** (Klage) → Klage

---

## Kilder

Alle uttalelser er fra **Kommunal- og Departementet (KDD)** og hentet fra:

- **Nettsted:** https://www.regjeringen.no/
- **Dokumenttype:** Tolkningsuttalelser om plan- og bygningsloven
- **Status:** Alle marked som **gjeldende** per 2026-02-23

---

## Teknisk Info

### Konversjon
- **Dato:** 2026-02-23
- **Script:** `scripts/convert_raw_kdd_to_structured.py`
- **Input:** 301 rådata-filer fra `tolkningsuttalelser/pbl/`
- **Output:** Strukturert med YAML frontmatter + tematis k organisering

### Organisasjon
```
data/tolkningsuttalelser/kdd/
├── INDEX.md (dette dokumentet)
├── byggesak/ (115 filer)
├── dispensasjon/ (7 filer)
├── eksisterende-byggverk/ (13 filer)
├── klage/ (4 filer)
├── rivning/ (5 filer)
├── strandsone/ (1+4 filer)
├── ulovlighetsfølging/ (20 filer)
└── øvrig/ (141 filer)
```

**Totalt:** 306 markdown-filer

---

## Neste Steg

- [ ] Kvalitetskontroll av konverterte filer
- [ ] Legge til kryssreferanser mellom relaterte uttalelser
- [ ] Lage søkbar database basert på YAML-metadata
- [ ] Integrere med hypergraf-bygning
- [ ] Dokumentere søkemønstre og spørsmålsformuleringer

---

**Sist oppdatert:** 2026-02-23
