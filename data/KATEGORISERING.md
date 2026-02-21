# Kategorisering av rettskilder for Byggsok

> Sist oppdatert: 2026-02-20
> Status: Kartlegging gjennomført. Dispensasjonsvertikalen ferdig (16 filer).
> 28 innholdsfiler totalt.

## Oversikt

Dette dokumentet kartlegger det fullstendige rettskildelandskapet for norsk
bygningsrett og definerer hvordan referansefilene i Byggsok skal kategoriseres,
relateres til hverandre, og prioriteres for utvidelse.

---

## 1. Rettskildehierarkiet (normhierarkiet)

Norsk bygningsrett følger et klart normhierarki der hver kilde har ulik
rettslig vekt:

```
Stortinget
    │
    ▼
LOV (plan- og bygningsloven)                    ← Bindende, primærkilde
    │
    ▼
FORSKRIFT (TEK17, SAK10, DOK m.fl.)             ← Bindende, utfyller loven
    │
    ▼
VEILEDNING (VTEK17, VSAK10)                     ← Ikke bindende, men preaksepterte ytelser
    │
    ▼
TOLKNINGSUTTALELSER (KDD, DIBK)                  ← Ikke bindende, men tillegges stor vekt
    │
    ▼
FORARBEIDER (Ot.prp., NOU)                      ← Lovgiverviljen, historisk kontekst
    │
    ▼
RUNDSKRIV / TEMAVEILEDERE                        ← Praktisk veiledning
```

### Rettslig status per kildetype

| Kilde | Type | Bindende? | Utgiver |
|-------|------|:---------:|---------|
| Plan- og bygningsloven | Lov | Ja | Stortinget |
| TEK17 | Forskrift | Ja | Departementet |
| SAK10 | Forskrift | Ja | Departementet |
| DOK | Forskrift | Ja | Departementet |
| Kart- og planforskriften | Forskrift | Ja | Departementet |
| KU-forskriften | Forskrift | Ja | Kongen i statsråd |
| VTEK17 | Veiledning | **Nei** | DiBK |
| VSAK10 | Veiledning | **Nei** | DiBK |
| Tolkningsuttalelser | Uttalelse | **Nei** (autoritativ) | KDD / DiBK |
| Forarbeider | Forarbeid | **Nei** (lovgivervilje) | Stortinget/dep. |

---

## 2. Grafstruktur (DAG — rettet asyklisk graf)

Rettskildene danner en **rettet asyklisk graf (DAG)**, ikke et enkelt tre.
Årsaken er at:

1. **Én tolkningsuttalelse kan berøre flere lovparagrafer**
2. **Én forskriftsparagraf kan ha hjemmel i flere lovparagrafer**
3. **Forarbeider dekker hele kapitler/temaer** — ikke enkeltparagrafer
4. **Temaveiledere krysser på tvers** av lov, forskrift og veiledning

### Relasjonstyper i grafen

For å modellere grafen korrekt trenger vi **typede relasjoner** i `related`-feltet:

| Relasjonstype | Beskrivelse | Eksempel |
|---------------|-------------|----------|
| `hjemmel` | Forskrift er hjemlet i lovparagraf | TEK17 → pbl § 29-5 |
| `utfyller` | Forskrift utfyller/detaljerer lov | SAK10 kap. 4 → pbl § 20-5 |
| `veileder` | Veiledning til forskriftsbestemmelse | VTEK17 § 11-2 → TEK17 § 11-2 |
| `tolker` | Tolkningsuttalelse om bestemmelse | KDD-uttalelse → pbl § 19-2 |
| `forarbeid-til` | Forarbeid drøfter bestemmelse | Ot.prp. 32 → pbl kap. 19 |
| `endret-ved` | Bestemmelse endret ved lov/forskrift | pbl § 19-2 → Prop. 169 L |
| `relatert` | Generell tematisk sammenheng | pbl § 29-4 → TEK17 kap. 5 |

> **Merknad**: I første versjon brukes det flate `related`-feltet med ID-er.
> Typede relasjoner kan innføres som et fremtidig skjema-tillegg.

---

## 3. Komplett kartlegging: Plan- og bygningsloven

Plan- og bygningsloven (LOV-2008-06-27-71) har **35 kapitler i 6 deler**
med ca. **240+ paragrafer**.

### Del I: Alminnelige bestemmelser

| Kap. | Tittel | §§ | Delegerer til | Prioritet |
|------|--------|-----|---------------|-----------|
| 1 | Fellesbestemmelser | 1-1 – 1-9 | — | ✅ Ferdig |
| 2 | Kartgrunnlag, stedfestet info | 2-1 – 2-4 | Kart- og planforskriften | Lav |

### Del II: Plandelen

| Kap. | Tittel | §§ | Delegerer til | Prioritet |
|------|--------|-----|---------------|-----------|
| 3 | Oppgaver og myndighet | 3-1 – 3-7 | — | Lav |
| 4 | Utredningskrav | 4-1 – 4-3 | KU-forskriften | Lav |
| 5 | Medvirkning | 5-1 – 5-7 | — | Lav |
| 6 | Statlige planretningslinjer | 6-1 – 6-4 | — | Lav |
| 7 | Regional planstrategi | 7-1 – 7-2 | — | Lav |
| 8 | Regional plan | 8-1 – 8-5 | — | Lav |
| 9 | Interkommunalt samarbeid | 9-1 – 9-7 | — | Lav |
| 10 | Kommunal planstrategi | 10-1 | — | Lav |
| **11** | **Kommuneplan** | **11-1 – 11-18** | TEK17 kap. 5, Kart-forskr. | **Høy** |
| **12** | **Reguleringsplan** | **12-1 – 12-18** | TEK17 kap. 5, Kart-forskr. | **Høy** |
| 12A | Grunneierfinansiering | 12A-1 – 12A-13 | — | Lav |
| 13 | Midlertidig forbud | 13-1 – 13-4 | — | Lav |
| 14 | Konsekvensutredninger | 14-1 – 14-6 | KU-forskriften | Lav |

### Del III: Gjennomføring

| Kap. | Tittel | §§ | Delegerer til | Prioritet |
|------|--------|-----|---------------|-----------|
| 15 | Innløsning og erstatning | 15-1 – 15-3 | — | Lav |
| 16 | Ekspropriasjon | 16-1 – 16-12 | — | Lav |
| 17 | Utbyggingsavtaler | 17-1 – 17-7 | SAK10 kap. 17 | Middels |
| 18 | Opparbeidelsesplikt/refusjon | 18-1 – 18-13 | SAK10 kap. 17 | Lav |
| **19** | **Dispensasjon** | **19-1 – 19-4** | SAK10 | ✅ Ferdig |

### Del IV: Byggesaksdelen

| Kap. | Tittel | §§ | Delegerer til | Prioritet |
|------|--------|-----|---------------|-----------|
| **20** | **Søknadsplikt** | **20-1 – 20-10** | SAK10 kap. 2-4 | ✅ Ferdig |
| **21** | **Krav til søknad** | **21-1 – 21-10** | SAK10 kap. 5-8, TEK17 kap. 2 | ✅ Ferdig |
| 22 | Sentral godkjenning | 22-1 – 22-5 | SAK10 kap. 13 | Middels |
| 23 | Ansvar i byggesaker | 23-1 – 23-9 | SAK10 kap. 12, TEK17 | Middels |
| 24 | Kvalitetssikring/kontroll | 24-1 – 24-2 | SAK10 kap. 14 | Middels |
| **25** | **Tilsyn** | **25-1 – 25-5** | SAK10 kap. 15 | **Høy** |
| 26 | Eiendomsendring | 26-1 | — | Lav |
| 27 | Tilknytning til infrastruktur | 27-1 – 27-6 | TEK17 | Middels |
| **28** | **Krav til byggetomta** | **28-1 – 28-10** | TEK17 kap. 7-8 | **Høy** |
| **29** | **Krav til tiltaket** | **29-1 – 29-12** | TEK17 (hoveddel), DOK | ✅ Ferdig |
| 30 | Særskilte tiltak | 30-1 – 30-6 | TEK17 kap. 11 | Middels |
| **31** | **Eksisterende byggverk** | **31-1 – 31-14** | TEK17, SAK10 | ✅ Ferdig |

### Del V: Håndheving

| Kap. | Tittel | §§ | Delegerer til | Prioritet |
|------|--------|-----|---------------|-----------|
| **32** | **Ulovlighetsoppfølging** | **32-1 – 32-10** | SAK10 kap. 16 | ✅ Ferdig |
| 33 | Gebyr | 33-1 – 33-2 | — | Lav |

### Del VI: Sluttbestemmelser

| Kap. | Tittel | §§ | Prioritet |
|------|--------|-----|-----------|
| 34 | Ikrafttreden | 34-1 – 34-4 | Lav |
| 35 | Endringer i annet lovverk | 35-1 – 35-2 | Lav |

---

## 4. Komplett kartlegging: TEK17

TEK17 (FOR-2017-06-19-840) har **18 kapitler** med ca. **100 paragrafer**.

| Kap. | Tittel | §§ | Hjemmel i pbl | Prioritet |
|------|--------|-----|---------------|-----------|
| 1 | Fellesbestemmelser | 1-1 – 1-3 | Generelt | Middels |
| 2 | Dokumentasjon | 2-1 – 2-4 | § 29-5 | Middels |
| 3 | Byggevarer | 3-1 | § 29-7 | Lav |
| 4 | FDV-dokumentasjon | 4-1 – 4-2 | §§ 29-5, 21-10 | Lav |
| **5** | **Grad av utnytting** | **5-1 – 5-9** | §§ 11-1, 12-1, 29-4 | **Høy** ✅ (data) |
| 6 | Beregnings- og måleregler | 6-1 – 6-5 | § 29-4 | Middels |
| **7** | **Sikkerhet mot naturpåkjenninger** | **7-1 – 7-4** | §§ 28-1, 29-5 | **Høy** |
| 8 | Uteareal og plassering | 8-1 – 8-10 | §§ 28-6 – 28-8 | Middels |
| 9 | Ytre miljø | 9-1 – 9-10 | §§ 29-5, 29-8 | Middels |
| 10 | Konstruksjonssikkerhet | 10-1 – 10-3 | § 29-5 | Middels |
| **11** | **Sikkerhet ved brann** | **11-1 – 11-17** | §§ 29-5, 30-1 – 30-6 | **Høy** ✅ (data) |
| **12** | **Planløsning og bygningsdeler** | **12-1 – 12-18** | §§ 29-3, 29-5, 29-10 | **Høy** |
| **13** | **Inneklima og helse** | **13-1 – 13-16** | § 29-5 | **Høy** |
| **14** | **Energi** | **14-1 – 14-5** | § 29-5 | **Høy** |
| 15 | Installasjoner og anlegg | 15-1 – 15-12 | § 29-6 | Middels |
| 16 | Sikkerhetskontroll av heis | 16-1 – 16-8 | § 29-9 | Lav |
| 17 | Klima og livsløp | 17-1 | § 29-5 | Middels |
| 18 | Ikrafttreden | 18-1 – 18-2 | §§ 34-3, 34-4 | Lav |

---

## 5. Komplett kartlegging: SAK10

SAK10 (FOR-2010-03-26-488) har **5 deler og 20 kapitler**.

| Del | Kap. | Tittel | §§ | Hjemmel i pbl | Prioritet |
|-----|------|--------|-----|---------------|-----------|
| 1 | 1 | Generelle bestemmelser | 1-1 – 1-5 | Generelt | Middels |
| 2 | 2 | Tiltak som krever søknad | 2-1 – 2-2 | §§ 20-1, 20-2 | Høy |
| 2 | 3 | Tiltak tiltakshaver kan forestå | 3-1 – 3-2 | §§ 20-3, 20-4 | Høy |
| 2 | **4** | **Unntak fra søknadsplikt** | **4-1 – 4-4** | **§ 20-5** | **Høy** ✅ (data) |
| 2 | 5 | Søknad og dokumentasjon | 5-1 – 5-5 | §§ 21-2, 21-4 | Høy |
| 2 | 6 | Kommunens saksbehandling | 6-1 – 6-9 | §§ 21-4, 21-5 | Middels |
| 2 | 7 | Tidsfrister | 7-1 – 7-6 | § 21-5 | Middels |
| 2 | 8 | Ferdigstillelse | 8-1 – 8-2 | § 21-10 | Middels |
| 3 | 9 | Foretak og tiltaksklasser | 9-1 – 9-4 | §§ 22-5, 23-8 | Middels |
| 3 | 10 | Krav til kvalitetssikring | 10-1 – 10-2 | § 24-1 | Middels |
| 3 | 11 | Krav til utdanning/praksis | 11-1 – 11-5 | §§ 22-3, 23-8 | Middels |
| 3 | 12 | Ansvar | 12-1 – 12-6 | §§ 23-1 – 23-8 | Middels |
| 3 | 13 | Sentral godkjenning | 13-1 – 13-10 | §§ 22-3, 22-5 | Lav |
| 4 | 14 | Kontroll av tiltak | 14-1 – 14-8 | §§ 24-1, 24-2 | Middels |
| 4 | 15 | Tilsyn | 15-1 – 15-3 | §§ 25-1, 25-2 | Middels |
| 4 | 16 | Overtredelsesgebyr | 16-1 – 16-4 | § 32-8 | Middels |
| 5 | 17 | Refusjon | 17-1 – 17-10 | § 18-8 | Lav |
| 5 | 19 | Bevaringsverdige bygninger | 19-1 – 19-6 | § 31-4 | Lav |
| 5 | 20 | Ikrafttreden | 20-1 – 20-4 | §§ 34-3, 34-4 | Lav |

---

## 6. Øvrige forskrifter

| Forskrift | Forkortelse | Hjemmel | Relevans for Byggsok |
|-----------|-------------|---------|---------------------|
| Dokumentasjonsforskriften | DOK | pbl §§ 29-5, 29-7 | Middels |
| Kart- og planforskriften | — | pbl §§ 2-1, 11-1, 12-1 | Lav |
| Konsekvensutredningsforskriften | KU | pbl §§ 4-2, 14-1 | Lav |

---

## 7. Fortolkningskilder

### Tolkningsuttalelser

- **Utgiver**: KDD (departementet) — DiBK publiserer **ikke** formelle tolkningsuttalelser
- **Omfang**: Ca. 2400+ uttalelser totalt på regjeringen.no (alle rettsområder)
  - Anslagsvis 100-300+ spesifikt om pbl og forskriftene
- **Organisering**: Per lov/forskrift → per paragraf, med tre hovedkategorier:
  - [Om plan- og bygningsloven](https://www.regjeringen.no/no/dokument/lover_regler/tolkningsuttalelser/plan--og-bygningsrett/plan--og-bygningsloven/id600034/)
  - [Om byggesaksforskriften (SAK10)](https://www.regjeringen.no/no/dokument/lover_regler/tolkningsuttalelser/plan--og-bygningsrett/byggesaksforskriften/id650377/)
  - [Om byggteknisk forskrift (TEK)](https://www.regjeringen.no/no/dokument/lover_regler/tolkningsuttalelser/plan--og-bygningsrett/byggteknisk-forskrift/id650176/)
- **Søk**: [Søk i tolkningsuttalelser](https://www.regjeringen.no/no/dokument/lover_regler/tolkningssok/id1760/)
- **Prioriterte temaer for Byggsok**:
  - Dispensasjon (§ 19-2) — 2 ferdig, mange flere tilgjengelig
  - Søknadsplikt/unntak (§§ 20-1 – 20-5, SAK10 § 4-1)
  - Avstandskrav og plassering (§ 29-4)
  - Grad av utnytting (TEK17 kap. 5)
  - Tilsyn og ulovlighetsoppfølging (kap. 25, 32)

### Forarbeider

**NOU-er (utredninger)**:

| Dokument | Tittel | År | Prioritet |
|----------|--------|:--:|-----------|
| NOU 2001:7 | Bedre kommunal og regional planlegging (I) | 2001 | Lav |
| NOU 2003:14 | Bedre kommunal og regional planlegging (II) | 2003 | Middels |
| NOU 2003:24 | Mer effektiv bygningslovgivning (I) | 2003 | Middels |
| NOU 2005:12 | Mer effektiv bygningslovgivning (II) | 2005 | Middels |

**Proposisjoner (hovedlov)**:

| Dokument | Tema | År | Prioritet |
|----------|------|:--:|-----------|
| Ot.prp. nr. 32 (2007-2008) | Plandelen av ny pbl | 2008 | **Høy** |
| Ot.prp. nr. 45 (2007-2008) | Byggesaksdelen av ny pbl | 2008 | **Høy** |

**Endringsproposisjoner**:

| Dokument | Tema | År | Prioritet |
|----------|------|:--:|-----------|
| Prop. 99 L (2013-2014) | Forenklinger byggesaksdelen | 2014 | Middels |
| Prop. 110 L (2016-2017) | Effektive planprosesser, KU | 2017 | Middels |
| Prop. 64 L (2020-2021) | Eksisterende byggverk, nytt kap. 31 | 2021 | Middels |
| Prop. 169 L (2020-2021) | Endring § 19-2 dispensasjon | 2021 | **Høy** |
| Prop. 125 L (2021-2022) | Overvannshåndtering | 2022 | Lav |
| Prop. 115 L (2024-2025) | Fortetting, grunneierfinansiering | 2025 | Middels |

**Lovkommentar** (departementets oppdaterte tolkningsguide):
- [Lovkommentar til plandelen (2022)](https://www.regjeringen.no/no/dokumenter/lovkommentar-til-plandelen-av-plan-og-bygningsloven-2022/id2904210/)

> **Struktur i en Ot.prp./Prop. L**: Bakgrunn → Lovutvalgets forslag →
> Høringsuttalelser → Departementets vurdering → **Merknader til de enkelte
> bestemmelsene** (mest sitert i rettspraksis) → Lovforslag.

### Rundskriv

| Rundskriv | Tema | År | Prioritet |
|-----------|------|:--:|-----------|
| H-1/10 | Ikrafttredelse byggesaksdelen | 2010 | **Høy** |
| H-2/14 | Innsigelse i plansaker | 2014 | **Høy** |
| H-8/15 | § 29-4: Plassering, høyde, avstand | 2015 | **Høy** |
| H-6/17 | Ikrafttr. endringer pbl/matrikkellova 2017 | 2017 | Middels |
| H-5/18 | Samfunnssikkerhet i plan og byggesak | 2018 | Middels |
| H-6/18 | Planlegging i sjøområder | 2018 | Lav |
| H-4/21 | Elbil-ladepunkter og pbl | 2021 | Lav |

### Temaveiledere (DiBK)

**Aktive webbaserte veiledere**:

| Temaveileder | Tema | Prioritet |
|--------------|------|-----------|
| Utbygging i fareområder | Naturfare, § 28-1, TEK17 kap. 7 | **Høy** |
| Uavhengig kontroll | pbl kap. 24, SAK10 kap. 14 | Middels |
| Kommunalt tilsyn (HO-2/2012) | pbl kap. 25, SAK10 kap. 15 | Middels |
| Brannteknisk prosjektering | TEK17 kap. 11 | **Høy** |
| Tilsyn universell utforming | TEK17 kap. 12 | Middels |
| H-2300 Grad av utnytting | BYA, BRA, %BYA, %TU | **Høy** |

**Eldre HO-meldinger** (ca. 20 stk, fremdeles referert):
- HO-3/2007: Brannsikkerhetsstrategi
- HO-1/2008: Utbygging i fareområder
- HO-1/2009: Hus og helse
- m.fl. — fullstendig liste på [DiBK](https://www.dibk.no/regelverk/liste-over-tidligere-regelverk/Eldre-temaveiledninger)

> **Merk**: DiBK publiserer **ikke** formelle tolkningsuttalelser slik KDD
> gjør. DiBKs tolkningsarbeid er innbakt i veiledningstekstene (VTEK17,
> VSAK10). `data/tolkningsuttalelser/dibk/`-mappen bør derfor primært
> inneholde referanser til DiBKs veiledningsavklaringer, ikke selvstendige
> tolkningsuttalelser.

---

## 8. Hjemmelskjeder: Lov → Forskrift → Veiledning

### Kart over delegering

```
pbl §§ 29-3 til 29-10, 28-1, 28-6-8, 30-1-6, 31-2 m.fl.
    └── TEK17 (18 kap, ~100 §§) ← tekniske krav
        └── VTEK17 ← preaksepterte ytelser (1:1 mapping)

pbl §§ 20-1, 20-4, 20-5, 21-2, 21-4, 22-3, 23-8, 24-1, 25-1 m.fl.
    └── SAK10 (20 kap, ~100 §§) ← saksbehandling
        └── VSAK10 ← veiledning (1:1 mapping)

pbl §§ 29-5, 29-7
    └── DOK (4 kap) ← produktdokumentasjon
```

### Eksempel: Vertikal kjede for «brannsikkerhet»

```
pbl § 29-5 (Tekniske krav)
    │
    ├── TEK17 kap. 11 (Sikkerhet ved brann, §§ 11-1 – 11-17)
    │   │
    │   ├── VTEK17 kap. 11 (preaksepterte ytelser per §)
    │   │   ├── Risikoklassetabell
    │   │   ├── Brannklassetabell
    │   │   ├── REI-krav per brannklasse
    │   │   └── Materialkrav per plassering
    │   │
    │   ├── Tolkningsuttalelser (DIBK)
    │   │   ├── Om risikoklasser
    │   │   ├── Om brannklasser for høye bygg
    │   │   └── Om sprinkler som kompenserende tiltak
    │   │
    │   └── Temaveiledere (DIBK)
    │       ├── Brannvern i småhusbebyggelse
    │       └── Brannsikker bruk av treverk
    │
    └── pbl § 30-1 – 30-6 (Særskilte tiltak)
        └── Forarbeider: Ot.prp. nr. 45 (2007-2008)
```

### Eksempel: Vertikal kjede for «dispensasjon» — FERDIG

```
pbl § 19-2 (Dispensasjonsvedtaket)
    │
    ├── Tolkningsuttalelser (KDD) — 9 stk
    │   ├── 2024: Relevante fordeler                            ✅
    │   ├── 2025: Samlet eller enkeltvis                        ✅
    │   ├── 2025: VA-anlegg i 100-metersbeltet                  ✅
    │   ├── 2025: Dispensasjon fra statlig reguleringsplan       ✅
    │   ├── 2023: Vindkraft — plan vs. dispensasjon              ✅
    │   ├── 2025: Samtykke regional planbestemmelse (§ 8-5)      ✅
    │   ├── 2016: Vilkår for dispensasjon — villavogner           ✅
    │   ├── 2016: Eldre planer uten byggegrense (strandsone)     ✅
    │   └── 2019: Byggegrense etter § 1-8 tredje ledd            ✅
    │
    ├── Forarbeider — 2 stk
    │   ├── Ot.prp. nr. 32 (2007-2008) — plandelen              ✅
    │   │   (rettsanvendelsesskjønn vs. fritt skjønn,
    │   │    Trallfa-dommen, kvalifisert interesseovervekt)
    │   └── Prop. 169 L (2020-2021) — endring § 19-2            ✅
    │       (forkastede forslag, videreført terskel)
    │
    ├── Rundskriv — 2 stk
    │   ├── SPR strandsonen (differensiert forvaltning)          ✅
    │   └── H-2/14 innsigelse (nasjonale/regionale interesser)   ✅
    │
    ├── Tilgrensende lovverk
    │   └── Naturmangfoldloven §§ 7-12 (miljøprinsipper)        ✅
    │
    └── Mangler (lav prioritet)
        ├── SAK10 — prosedyrekrav for dispensasjonssøknad
        └── VSAK10 — veiledning til prosedyrekrav
```

---

## 9. Nåværende dekning vs. totalt omfang

> Sist oppdatert: 2026-02-20 — etter ferdigstillelse av dispensasjonsvertikalen.

| Kilde | Totalt omfang | I Byggsok | Prosent | Neste prioritet |
|-------|:------------:|:---------:|:-------:|----------------|
| pbl kapitler | ~35 | 7 | 20% | Kap. 11, 12, 25, 28 |
| Tilgrensende lov | mange | 1 (nml) | — | Avhenger av tema |
| TEK17 kapitler | 18 | 2 | 11% | Kap. 7, 12, 13, 14 |
| SAK10 kapitler | 20 | 1 | 5% | Kap. 2-3, 5, 11-12 |
| VTEK17 kapitler | 18 | 0 | 0% | Kap. 11 (brann) |
| VSAK10 kapitler | 20 | 0 | 0% | Kap. 4 (unntak) |
| DOK | 4 kap | 0 | 0% | Lav prioritet |
| Tolkningsuttalelser | ~100-300 | 9 | 3-9% | Søknadsplikt, § 29-4 |
| Forarbeider | ~5-8 dok | 2 | 25-40% | Ot.prp. 45 |
| Rundskriv | ~10-20 | 2 | 10-20% | H-8/15, H-1/10 |
| Temaveiledere | ~10-15 | 0 | 0% | Fareområder, brann |

---

## 10. Anbefalte temaer for vertikal utbygging

Basert på kartleggingen anbefales det å bygge ut **vertikalt** — komplett
dekning per tema, nedover hele hierarkiet.

### Ferdigstilt

| Tema | Filer | Status |
|------|:-----:|--------|
| **Dispensasjon (kap. 19)** | 16 | **FERDIG** — lov, 9 tolkningsuttalelser, 2 forarbeider, 2 rundskriv, nml |

### Prioritet 1: Neste vertikaler

| Tema | Mangler | Estimat filer | Anbefaling |
|------|---------|:-------------:|------------|
| **Søknadssystemet** (kap. 20-21) | Tolkningsuttalelser, VSAK10, Ot.prp. 45, H-1/10 | 8-12 | **Anbefalt neste** |
| Brannsikkerhet (TEK17 kap. 11) | VTEK17 kap. 11, temaveiledere, tolkningsuttalelser | 5-8 | Veileder-tung |
| Grad av utnytting (TEK17 kap. 5) | VTEK17 kap. 5, H-2300, tolkningsuttalelser | 3-5 | Kalkulasjonstung |

### Prioritet 2: Nye temaer med stor etterspørsel

| Tema | Innhold | Estimat filer |
|------|---------|:-------------:|
| Plassering og avstand (§ 29-4) | pbl, TEK17 kap. 6, H-8/15, tolkningsuttalelser | 5-8 |
| Naturfare (§ 28-1, TEK17 kap. 7) | pbl, TEK17, VTEK17, temaveileder | 5-8 |
| Kommuneplan (kap. 11) | pbl, arealformål, hensynssoner | 3-5 |
| Reguleringsplan (kap. 12) | pbl, planprosess, bestemmelser | 3-5 |
| Energikrav (TEK17 kap. 14) | TEK17, VTEK17 | 3-5 |

### Prioritet 3: Supplerende kilder

| Kilde | Innhold | Estimat filer |
|-------|---------|:-------------:|
| Ot.prp. nr. 45 (2007-2008) | Byggesaksdelen — utdrag per tema | 3-5 |
| Tilsyn (pbl kap. 25) | pbl, SAK10 kap. 15 | 2-3 |
| Ansvar (pbl kap. 23) | pbl, SAK10 kap. 11-12 | 3-5 |

---

## 11. Nåværende filstruktur

```
data/
├── lov/
│   ├── pbl/
│   │   ├── _index.yaml                         ✅
│   │   ├── kap01-fellesbestemmelser.md          ✅
│   │   ├── kap19-dispensasjon.md                ✅ (13 kryssreferanser)
│   │   ├── kap20-soeknadssystemet.md            ✅
│   │   ├── kap21-krav-til-soeknad.md            ✅
│   │   ├── kap29-krav-til-tiltaket.md           ✅
│   │   ├── kap31-eksisterende-byggverk.md       ✅
│   │   └── kap32-ulovlighetsoppfoelging.md      ✅
│   │
│   └── nml/
│       ├── _index.yaml                          ✅
│       └── kap2-miljorettslige-prinsipper.md    ✅ (§§ 7-12, sjekkliste)
│
├── forskrift/
│   ├── tek17/
│   │   ├── _index.yaml                          ✅
│   │   ├── kap05-grad-av-utnytting.md           ✅
│   │   └── kap11-sikkerhet-ved-brann.md         ✅
│   │
│   └── sak10/
│       ├── _index.yaml                          ✅
│       └── kap02-04-soeknadssystemet.md         ✅
│
├── tolkningsuttalelser/
│   ├── _index.yaml                              ✅ (9 dokumenter)
│   └── kdd/
│       ├── dispensasjon/
│       │   ├── 2024-relevante-fordeler.md       ✅
│       │   ├── 2025-samlet-eller-enkeltvis.md   ✅
│       │   ├── 2025-va-anlegg-100-metersbeltet.md ✅
│       │   ├── 2025-dispensasjon-fra-statlig-reguleringsplan.md ✅
│       │   ├── 2023-vindkraft-dispensasjon.md   ✅
│       │   ├── 2025-samtykke-regional-planbestemmelse.md ✅
│       │   └── 2016-vilkaar-dispensasjon-villavogner.md ✅
│       │
│       └── strandsone/
│           ├── 2016-eldre-reguleringsplaner-uten-byggegrense.md ✅
│           └── 2019-byggegrense-tredje-ledd.md  ✅
│
├── forarbeider/
│   ├── _index.yaml                              ✅
│   ├── ot-prp-32-2007-2008-dispensasjon.md      ✅ (sidereferanser, Trallfa)
│   └── prop-169-l-2020-2021.md                  ✅ (forkastede forslag)
│
├── rundskriv/
│   ├── _index.yaml                              ✅
│   ├── spr-strandsonen.md                       ✅ (3 soner)
│   └── h-2-14-innsigelse.md                     ✅
│
├── veiledning/                                  (tom — planlagt)
├── temaveiledere/                               (tom — planlagt)
│
└── schema/
    ├── frontmatter.schema.json                  ✅
    └── README.md                                ✅
```

**Totalt: 28 innholdsfiler + 7 index-filer + 2 schema-filer = 37 filer**

---

## 12. Neste steg

1. **Beslutt relasjonsmodell**: Alternativ A, B eller C — se `AKSJONSPLAN.md` fase 1C
2. **Velg neste vertikal**: Søknadssystemet anbefalt (se AKSJONSPLAN.md)
3. **Bygg ut VTEK17/VSAK10**: Veiledningslaget mangler helt — kritisk for brannsikkerhet
4. **Vurder temaveiledere**: Særlig fareområder og brannvern
