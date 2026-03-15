# Analyse: Rettskilder som kan forbedre dekningen

**Dato:** 2026-03-15
**Formål:** Identifisere gode rettskilder som er enkle å importere og gir best mulig forbedring av Eckhoff-dekning for PBL, SAK10 og TEK17.

## Nåværende status

| Metrikk | Verdi |
|---------|-------|
| Snitt Eckhoff-dybde | 2.69 |
| §§ med ≥3 kildetyper | 244 (49.9%) |
| §§ med 0 kildetyper | 35 |
| §§ med 1 kildetype | 97 |

### Største gap per lov

| Lov | Dekket | Svakest |
|-----|--------|---------|
| PBL (252 §§) | 86.9% | court_ruling (21.8%), circular (31.3%) |
| SAK10 (104 §§) | 61.5% | court_ruling (21.2%), law_text (25.0%) |
| TEK17 (133 §§) | 51.1% | **court_ruling (3.8%)**, circular (12.8%) |

---

## Prioriterte kilder (rangert etter impact × enkelhet)

### 1. DiBK veiledning til TEK17 — HØYEST PRIORITET

**Kilde:** https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17
**Type:** Veileder (Eckhoff nivå 8 — rettslig sedvane/praksis)
**Lisens:** Fritt tilgjengelig, kan gjengis med kildeangivelse
**Volum:** ~130 paragrafer med veiledningstekst
**Dekker:** Alle TEK17-paragrafer

**Hvorfor:** TEK17 er den dårligst dekkede loven (51.1%). DiBK-veiledningen
er den autoritative tolkningen av TEK17 og dekker *alle* paragrafer.
Inneholder preaksepterte ytelser, forklaringer av funksjonskrav, og
praktiske eksempler. Ville umiddelbart løfte TEK17-dekningen dramatisk.

**URL-struktur:**
```
https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/{kapittel}/{paragraf}
# Eksempel: /regelverk/byggteknisk-forskrift-tek17/7/7-2  (§ 7-2)
# Kapittelinnledning: /regelverk/byggteknisk-forskrift-tek17/2/innledning
```

**Importstrategi:**
- Forutsigbar URL-struktur → kan bygge URL-liste fra tek17_struktur.yaml
- HTML-sider med strukturert innhold (forskriftstekst + veiledningstekst)
- Veiledningsteksten er tydelig adskilt fra forskriftsteksten
- Kan bruke vi-suffix i URL for kun veiledning: `/13/vi/13-15`
- Estimert arbeid: middels (scraping + markdown-konvertering)
- **OBS:** dibk.no blokkerer direkte fetch (403), kan kreve headers/cookies

**Impact:** +130 §§ med ny kildetype → Eckhoff-dybde TEK17 fra ~1.5 til ~2.5

### 2. DiBK veiledning til SAK10 — HØY PRIORITET

**Kilde:** https://www.dibk.no/regelverk/sak
**Type:** Veileder
**Lisens:** Fritt tilgjengelig
**Volum:** ~100 paragrafer med veiledningstekst
**Dekker:** Alle SAK10-paragrafer

**Hvorfor:** SAK10 har nest lavest dekning (61.5%). Veiledningen forklarer
søknadspliktsregler, ansvarsrett, tilsyn — de mest praktiske temaene.

**URL-struktur:**
```
https://www.dibk.no/regelverk/sak/{del}/{kapittel}/{paragraf}
# Eksempel: /regelverk/sak/2/4/4-1  (§ 4-1)
```

**Importstrategi:** Samme som TEK17 — forutsigbar URL-struktur.
**Impact:** +100 §§ med ny kildetype → SAK10 Eckhoff-dybde ↑↑

### 3. Nyere KDD-tolkningsuttalelser (2024-2025) — MIDDELS PRIORITET

**Kilde:** https://www.regjeringen.no/no/dokument/lover_regler/tolkningsuttalelser/plan--og-bygningsrett/plan--og-bygningsloven/id600034/
**Type:** Forvaltningspraksis (Eckhoff nivå 5)
**Lisens:** Offentlig tilgjengelig
**Volum:** Estimert 30-60 nye uttalelser fra 2024-2025
**Dekker:** PBL (hovedsakelig), noe SAK10

**Hvorfor:** Vi har allerede 368 KDD-uttalelser, men disse stopper trolig
rundt 2023-2024. Nyere uttalelser dekker lovendringer fra juli 2025
(Prop. 115 L — 48 endrede PBL-paragrafer). Eksempler på nye temaer:
- § 19-2 dispensasjonsvurdering (samlet vs enkeltvis)
- §§ 27-1/27-2 tilknytningsplikt VA
- § 12-14 endring av reguleringsplan

**Importstrategi:**
- Søkesiden har strukturert innhold (dato, paragraf, tittel)
- Hver uttalelse har egen URL med full tekst
- Kan filtrere på dato for å finne nye
- Format matcher eksisterende KDD-import
- Estimert arbeid: lavt (kjent format, eksisterende pipeline)

**Impact:** +30-60 dokumenter, forbedrer PBL-dekning spesielt for nyere §§

### 4. Nyere Sivilombudet-uttalelser (2024-2025) — MIDDELS PRIORITET

**Kilde:** https://www.sivilombudet.no/uttalelser/
**Type:** Forvaltningspraksis (Eckhoff nivå 5-6)
**Lisens:** Offentlig tilgjengelig
**Volum:** Estimert 20-40 nye uttalelser
**Dekker:** PBL (dispensasjon, ulovlighetsoppfølging, planspørsmål)

**Nye relevante uttalelser funnet:**
- Dispensasjonssaker (§ 19-1) — praksisomlegging i Vestland
- Ulovlighetsoppfølging (§ 32-1) — handlingsrom
- Reguleringsplantolkning — omriss/byggegrenser
- Trondheim dispensasjonspraksis — eldre reguleringsplaner

**Importstrategi:**
- Samme format som eksisterende sivilombudet-import
- Strukturerte HTML-sider med tydelig innhold
- Estimert arbeid: lavt

**Impact:** +20-40 dokumenter, bedre dekning av aktuelle problemstillinger

### 5. NOU-er (forarbeider) — MIDDELS PRIORITET

**Kilde:** regjeringen.no og lovdata.no
**Type:** Forarbeider (Eckhoff nivå 3)
**Lisens:** Offentlig tilgjengelig
**Volum:** 2-4 NOU-er

**Manglende NOU-er:**
- **NOU 2003:24** — Mer effektiv bygningslovgivning I
  (regjeringen.no HTML + lovdata.no PDF)
- **NOU 2005:12** — Mer effektiv bygningslovgivning II
  (https://lovdata.no/static/NOU/nou-2005-12.pdf)
- **NOU 2001:7** — Bedre kommunal og regional planlegging (plandelen)
- **NOU 2003:14** — Bedre kommunal og regional planlegging II

**Hvorfor:** Vi har allerede Ot.prp. nr. 45 og 32, men NOU-ene er
det underliggende utredningsarbeidet. De gir dypere begrunnelse for
lovvalg og er viktige for lovtolkning.

**Importstrategi:**
- PDF-er tilgjengelig på lovdata.no
- HTML-versjon på regjeringen.no (kapittelvis)
- Store dokumenter — bør segmenteres per kapittel/tema
- Estimert arbeid: middels-høyt (store dokumenter, §-parsing)

**Impact:** Forbedrer forarbeider-dekning betraktelig, spesielt for
byggesaksdelen (SAK10-relaterte §§)

### 6. Stortingsinnstillinger — LAV-MIDDELS PRIORITET

**Kilde:** stortinget.no
**Type:** Forarbeider (Eckhoff nivå 3)
**Volum:** 2-3 innstillinger

**Relevante:**
- **Innst. O. nr. 50 (2008-2009)** — Byggesaksdelen
- **Innst. O. nr. 32 (2008-2009)** — Plandelen

**Hvorfor:** Stortingskomiteens innstillinger viser Stortingets
syn på lovforslaget og eventuelle endringer. Kompletterer Ot.prp.

**Importstrategi:** HTML på stortinget.no
**Impact:** Begrenset men viktig for lovtolkning

### 7. DiBK temaveiledninger — LAV PRIORITET

**Kilde:** https://www.dibk.no/saksbehandling-tilsyn-og-kontroll/
**Type:** Veileder
**Volum:** 5-10 temaveiledninger

**Eksempler:**
- Temaveiledning utbygging i fareområder
- Temaveiledning om tilsyn

**Importstrategi:** Ustrukturerte HTML-sider, varierende format
**Impact:** Begrenset — dekker spesifikke temaer, ikke systematisk

---

## Anbefalt implementeringsrekkefølge

| Steg | Kilde | Arbeid | Impact | Eckhoff-effekt |
|------|-------|--------|--------|----------------|
| **1** | DiBK TEK17-veiledning | Middels | Veldig høy | TEK17 court_ruling 3.8%→??, ny kildetype for ~130 §§ |
| **2** | DiBK SAK10-veiledning | Middels | Høy | SAK10 +100 §§ med ny kildetype |
| **3** | Nye KDD-uttalelser 2024-25 | Lavt | Middels | +30-60 dok, PBL-oppdatering |
| **4** | Nye Sivilombudet 2024-25 | Lavt | Middels | +20-40 dok |
| **5** | NOU-er (2003:24, 2005:12) | Middels-høyt | Middels | Forarbeider-dybde ↑ |
| **6** | Stortingsinnstillinger | Middels | Lav-middels | Komplett forarbeider-kjede |

### Samlet estimert effekt

Hvis steg 1-4 gjennomføres:
- **Eckhoff snittdybde:** 2.69 → ~3.1-3.3 (over målet på 3.0)
- **§§ med ≥3 kildetyper:** 49.9% → ~60-65% (over målet på 55%)
- **TEK17 dekning:** 51.1% → ~85%+
- **SAK10 dekning:** 61.5% → ~80%+

---

## Tekniske utfordringer

### DiBK-scraping
- dibk.no returnerer 403 ved direkte fetch → kan trenge browser-headers
- Alternativ: PDF-versjon av hele TEK17/SAK10 finnes som nedlastbar fil
- PDF-URL for SAK10: https://www.dibk.no/globalassets/byggesaksforskriften-sak10/byggesaksforskriften-sak-10.pdf
- PDF for TEK17: Tilgjengelig via regjeringen.no

### §-parsing av store dokumenter
- NOU-er er 500+ sider — trenger smart segmentering
- Bør parse §-referanser for å opprette hyperkanter
- Kan bruke eksisterende §-parsing fra rettspraksis som utgangspunkt

### Metadata-ekstraksjon
- KDD-uttalelser har god metadata (dato, §, tittel)
- Sivilombudet har strukturerte sider
- NOU-er krever manuell kapittel-mapping

---

## Konklusjon

**Lavthengende frukt med størst impact:**

1. **DiBK TEK17+SAK10 veiledninger** — Fritt tilgjengelig, forutsigbar
   struktur, dekker den største svakheten (TEK17 51.1% dekning).
   PDF-versjon tilgjengelig som alternativ til scraping.

2. **Nye KDD + Sivilombudet-uttalelser** — Kjent format, eksisterende
   pipeline, oppdaterer med 50-100 nye dokumenter.

Disse fire kildene alene ville bringe Eckhoff-dybden over 3.0-målet.
