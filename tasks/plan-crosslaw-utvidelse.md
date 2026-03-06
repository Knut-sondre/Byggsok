# Plan: Utvidelse av krysslov-koblinger i hypergrafen

> **Mål:** Utvide krysslov-referanser mellom PBL, SAK10 og TEK17
> for å styrke sammenkoblingen i hypergrafen. Legge til PBL↔TEK17
> som helt ny koblingskategori, og utvide eksisterende PBL↔SAK10
> og SAK10↔TEK17 mappinger.
>
> **Branch:** `claude/plan-crosslaw-expansion-0r0ao`
> **Dato:** 2026-03-06

---

## Bakgrunn

Norsk byggesakslovgivning har en trelagsstruktur:
- **PBL** (plan- og bygningsloven) — overordnet lov
- **SAK10** (byggesaksforskriften) — prosessforskrift
- **TEK17** (byggteknisk forskrift) — teknisk forskrift

PBL delegerer til forskrifter via formuleringen "departementet kan gi
forskrift om..." — dette er de juridiske koblingspunktene mellom lovene.

### Nåværende tilstand

| Kobling | Antall mappinger | Status |
|---------|-----------------|--------|
| PBL ↔ SAK10 | 15 | Delvis dekket |
| SAK10 ↔ TEK17 | 22 | Delvis dekket |
| PBL ↔ TEK17 | 0 | **Mangler helt** |

---

## Implementeringsplan

### Fase 1: Utvid CROSS_LAW_PBL_SAK10

Nye koblinger basert på lovtekstanalyse:

| PBL | SAK10 | Begrunnelse |
|-----|-------|-------------|
| §21-1 | §5-1, §5-3 | Søknad om tillatelse → søknadens innhold |
| §21-3 | §5-2 | Nabovarsel → nabovarsling |
| §21-5 | §6-1 | Forhåndskonferanse |
| §21-7 | §7-1, §7-2, §7-3 | Tidsfrister for behandling |
| §21-9 | §7-5 | Bortfall av tillatelse |
| §21-10 | §14-1 | Sluttkontroll → kontrollkrav |
| §23-5 | §9-1, §9-2, §9-3 | Tiltaksklasser |
| §23-7 | §11-1, §11-2 | Krav til foretak/ansvarsrett |
| §23-8 | §14-1, §14-2 | Uavhengig kontroll |
| §26-1 | §8-1, §8-2 | Ferdigattest |
| §33-2 | §16-1, §16-2, §16-3 | Overtredelsesgebyr |

**+11 nye PBL-nøkler = ~26 totalt**

### Fase 2: Legg til CROSS_LAW_PBL_TEK17 (ny)

PBL-paragrafer som eksplisitt delegerer til TEK17:

| PBL | TEK17 | Begrunnelse |
|-----|-------|-------------|
| §28-1 | §7-1, §7-2, §7-3 | Byggegrunn → sikkerhet mot naturpåkjenninger |
| §28-7 | §8-1, §8-3, §8-4 | Uteareal → universell utforming uteareal |
| §28-8 | §9-1, §9-2, §9-3 | Miljø byggegrunn → ytre miljø |
| §28-9 | §11-1 | Campingplasser/branngate → brannsikkerhet |
| §28-10 | §15-8 | Overvann → vannavløp/installasjoner |
| §29-3 | §12-1, §12-2, §12-3 | Universell utforming → planløsning |
| §29-4 | §6-1, §6-2, §6-3 | Plassering/høyde/avstand → beregningsregler |
| §29-5 | §1-2 | Tekniske krav → virkeområde TEK17 |
| §29-6 | §15-1, §15-5, §15-10 | Tekniske installasjoner → installasjoner |
| §29-7 | §3-1 | Produkter til byggverk → dokumentasjon |
| §29-8 | §9-5, §9-8 | Avfallshåndtering → avfallskrav |
| §29-9 | §15-12, §15-13 | Heis/rulletrapp |
| §29-10 | §13-1, §9-1, §9-2 | Miljø/ivaretakelse → innemiljø/ytre miljø |
| §30-1 | §1-2 | Driftsbygninger → virkeområde |
| §31-2 | §1-2, §1-3 | Eksisterende byggverk → virkeområde |
| §31-12 | §4-1 | Dokumentasjon/utbedring → FDV |
| §31-13 | §12-1, §12-2 | Universell utforming eksist. → planløsning |

**17 PBL-nøkler (helt ny kategori)**

### Fase 3: Utvid CROSS_LAW_SAK10_TEK17

Nye koblinger:

| SAK10 | TEK17 | Begrunnelse |
|-------|-------|-------------|
| §4-1 | §5-2, §5-3, §5-4 | Unntak fra søknadsplikt → størrelseskrav |
| §4-2 | §5-2, §5-3 | Unntak fra søknadsplikt del 2 |
| §9-1 | §10-1, §10-2 | Tiltaksklasser → konstruksjonssikkerhet |
| §9-2 | §10-1, §10-2 | Tiltaksklasser godkjenning |
| §14-4 | §10-1, §13-1 | Obligatorisk kontroll → konstruksjon/fukt |
| §14-5 | §10-1, §13-1 | Obligatorisk kontroll → konstruksjon/fukt |

**+6 nye SAK10-nøkler**

### Fase 4: Implementer enrich-funksjon for PBL↔TEK17

- Ny funksjon `enrich_cross_law_refs_pbl_tek17()` etter samme mønster
  som `enrich_cross_law_refs_pbl_sak10()`
- Integrer i `build_hypergraph()` etter PBL↔SAK10-steget

### Fase 5: Rebuild og verifiser

- Kjør `build_hypergraph.py`
- Kjør `diagnose_hypergraph.py`
- Verifiser at isolerte noder synker
- Verifiser at hyperkant-antallet øker

---

## Resultater

| Metrikk | Før | Etter |
|---------|-----|-------|
| Krysslov-mappinger PBL↔SAK10 | 15 nøkler | 27 nøkler (+12) |
| Krysslov-mappinger SAK10↔TEK17 | 22 nøkler | 28 nøkler (+6) |
| Krysslov-mappinger PBL↔TEK17 | 0 | 17 nøkler (ny!) |
| Nye koblinger SAK10↔TEK17 | — | 306 |
| Nye koblinger PBL↔SAK10 | — | 1 578 |
| Nye koblinger PBL↔TEK17 | — | 731 |
| Isolerte PBL-noder | 20.2% | 19.0% |
| Isolerte SAK10-noder | 49.0% | 47.1% |
| Isolerte TEK17-noder | — | 56.4% |
| Noder totalt | 1 460 | 1 467 |
| Hyperkanter | 927 | 927 (uendret) |
