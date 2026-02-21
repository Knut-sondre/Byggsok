# Research-rapport 5: DiBK-veiledninger til TEK17 og SAK10

## Bakgrunn

Direktoratet for byggkvalitet (DiBK) publiserer offisielle veiledninger
til TEK17 og SAK10. Disse er den mest brukte tolkningskilden i daglig
byggesaksarbeid:

- Veiledningen til TEK17 forklarer hvert krav med preaksepterte ytelser
- Veiledningen til SAK10 gir praktisk veiledning om prosessregler
- Begge oppdateres løpende av DiBK
- Ansvarlige søkere og saksbehandlere bruker dem som «daglig oppslagsverk»

## Kilder

### TEK17-veiledning

**URL**: https://dibk.no/regelverk/byggteknisk-forskrift-tek17/
**Struktur**: Paragrafvis — hvert krav har tilhørende veiledningstekst
**Format**: HTML med klar paragraf-struktur

### SAK10-veiledning

**URL**: https://dibk.no/regelverk/byggesaksforskriften-sak10/
**Struktur**: Paragrafvis
**Format**: HTML

## Innholdsoversikt

### TEK17-veiledning — kapitler

| Kapittel | Tema | Relevans for hypergraf |
|----------|------|----------------------|
| 1 | Felles bestemmelser | Middels |
| 2 | Dokumentasjon av oppfyllelse | Middels |
| 3 | Dokumentasjon av produkter | Lav |
| 4 | Dokumentasjon av funksjonalitet | Lav |
| 5 | Grad av utnytting | **Høy** — sentral for investor |
| 6 | Beregnings- og måleregler | **Høy** — avstandskrav |
| 7 | Sikkerhet mot naturpåkjenninger | **Høy** — naturfare |
| 8 | Uteareal og plassering | Middels |
| 9 | Ytre miljø | Lav |
| 10 | Konstruksjonssikkerhet | Middels |
| 11 | Sikkerhet ved brann | **Høy** — bruksendring |
| 12 | Planløsning og bygningsdeler | Middels |
| 13 | Miljø og helse | Middels |
| 14 | Energi | Middels |
| 15 | Installasjoner | Lav |
| 16 | Ikrafttreden | Lav |
| 17 | Overgangsbestemmelser | Middels |

### SAK10-veiledning — relevante kapitler

| Kapittel | Tema | Relevans |
|----------|------|----------|
| 1 | Generelt | Lav |
| 2 | Tiltaksbegrepet | **Høy** — definisjon av bruksendring |
| 3 | Særskilte tiltak | Middels |
| 4 | Unntak fra søknadsplikt | **Høy** — § 4-1 |
| 5 | Søknadens innhold | Middels |
| 6 | Beregnings- og måleregler | **Høy** — BYA, BRA, høyde |
| 7 | Tidsfrister | **Høy** — saksbehandler |
| 8 | Ferdigattest | **Høy** |
| 9-13 | Ansvar og kvalifikasjoner | **Høy** — ansvarsrett |

## Metadata-skjema

```yaml
id: "veil:tek17§5-2"
type: "veiledning"
law: "tek17"
section: "5-2"
title: "Veiledning til TEK17 § 5-2 — Bebygd areal (BYA)"
source_url: "https://dibk.no/regelverk/tek17/..."
last_updated: "2024-03-15"
preaccepted_solutions: true
sections_referenced:
  - "lov:tek17§5-2"
themes:
  - "tema:grad-av-utnytting"
concepts:
  - "begrep:bya"
  - "begrep:utnyttingsgrad"
```

## Innhentingsstrategi

### Trinn 1: Sitemap-analyse

DiBK har en strukturert nettside. Hent sitemap.xml for å kartlegge
alle veiledningssider.

### Trinn 2: Paragrafvis parsing

Hver veiledningsside følger mønsteret:
1. Forskriftstekst (selve kravet)
2. Veiledning (forklaring)
3. Preaksepterte ytelser (konkrete løsninger)
4. Figurer og eksempler

Parse hver seksjon separat for rikere metadata.

### Trinn 3: Prioritert innhenting

Start med kapitlene markert **Høy** relevans:
- TEK17 kap. 5 (grad av utnytting)
- TEK17 kap. 6 (beregnings- og måleregler)
- TEK17 kap. 7 (naturfare)
- TEK17 kap. 11 (brannsikkerhet)
- SAK10 kap. 2 (tiltaksbegrepet)
- SAK10 kap. 4 (unntak fra søknadsplikt)
- SAK10 kap. 6 (beregningsregler)

## Integrasjon i hypergrafen

### Ny nodetype: veiledning

Veiledningsnoder kobles direkte til forskriftsparagrafer:

```
lov:tek17§5-2 ←→ veil:tek17§5-2
```

Dette gir en 1:1-mapping mellom forskriftskrav og veiledning,
noe som er svært nyttig for alle tre roller.

### Chunk-strategi

Lange veiledningssider bør deles i:
- Veiledningstekst (forklaring)
- Preaksepterte ytelser (konkrete krav)
- Figurer/eksempler (metadata med referanse)

## Estimert omfang

- **TEK17**: ca. 135 paragrafer × veiledning = 135 veiledningsnoder
- **SAK10**: ca. 100 paragrafer × veiledning = 100 veiledningsnoder
- **Totalt**: ca. 235 nye noder

## Neste steg

- [ ] Hent DiBK sitemap for TEK17 og SAK10
- [ ] Parse 10 veiledningssider som pilot (kap. 5 og 6)
- [ ] Definer chunk-strategi for preaksepterte ytelser
- [ ] Lag parser-skript for DiBK-format
- [ ] Integrer i build_hypergraph.py
