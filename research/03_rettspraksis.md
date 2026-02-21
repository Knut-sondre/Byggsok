# Research-rapport 3: Rettspraksis — domstolsavgjørelser

## Bakgrunn

Domstolsavgjørelser er den øverste rettskilden etter loven selv.
For byggesak er rettspraksis særlig viktig for:

- **Tolkningsspørsmål** som ikke er løst i forarbeider eller forskrift
- **Gyldigheten** av forvaltningsvedtak (ugyldighetslæren)
- **Erstatningsansvar** ved feil i byggesaksbehandling
- **Prejudikat** fra Høyesterett som binder alle lavere instanser

## Rettskildestruktur

```
Høyesterett (HR)
  ↑ bindende prejudikat
Lagmannsrett (LA/LB/LG/LF/LH/LE)
  ↑ veiledende
Tingrett (TOSLO, TBERG, etc.)
```

## Kilder

### Lovdata (primærkilde)

- **Lovdata.no** (gratis): Høyesterettsavgjørelser og utvalgte lagmannsrettsavgjørelser
- **Lovdata Pro** (abonnement): Komplett database inkl. tingretten

### Søkemetodikk

Strukturert søk med følgende parametere:
- Lov: Plan- og bygningsloven (LOV-2008-06-27-71)
- Forskrift: SAK10 (FOR-2010-03-26-488), TEK17 (FOR-2017-06-19-840)
- Årstall: 2008-2025 (ny lov)
- Instans: Filtrér på HR, lagmannsrett, tingrett

## Sentrale avgjørelser å kartlegge

### Høyesterettsavgjørelser (høyeste prioritet)

Kjente sentrale dommer om plan- og bygningsloven:

| Tema | Mulige søkeord | Relevante bestemmelser |
|------|----------------|----------------------|
| Dispensasjon | `dispensasjon § 19-2 byggesak` | § 19-2 |
| Strandsone | `100-metersbeltet strandsone` | § 1-8 |
| Ulovlighetsoppfølging | `ulovlig byggetiltak pålegg` | kap. 32 |
| Avstandskrav | `avstand nabogrense § 29-4` | § 29-4 |
| Reguleringsplan | `reguleringsplan rettsvirkning` | § 12-4 |
| Erstatning | `erstatning byggesak kommuneansvar` | — |
| Gyldighet | `ugyldig byggetillatelse` | fvl. § 35 |

### Lagmannsrettsavgjørelser (middels prioritet)

Fokuser på:
- Saker som departementet eller Sivilombudet har uttalt seg om
- Saker der Statsforvalterens vedtak er prøvd rettslig
- Saker med prinsipiell interesse for våre 26 temaer

## Metadata-skjema

```yaml
id: "dom:hr-2021-1975-a"
type: "rettsavgjorelse"
title: "Rt-2021-1975 (dispensasjon strandsone)"
date: "2021-10-15"
court: "Høyesterett"
instance: "HR"
reference: "HR-2021-1975-A"
lovdata_url: "https://lovdata.no/avgjorelse/hr-2021-1975-a"
sections:
  - "lov:pbl§1-8"
  - "lov:pbl§19-2"
themes:
  - "tema:strandsone"
  - "tema:dispensasjon"
result: "opphevet"  # medhold | delvis_medhold | frifinnelse | opphevet
dissent: false
ratio_decidendi: "Kort formulering av bærende rettssetning"
key_points:
  - "Hensynene bak strandsoneforbudet veier tungt"
  - "Dispensasjon krever konkret begrunnelse"
```

## Prioritering

### Tier 1: Høyesterettsavgjørelser (alle)
Kartlegg alle HR-avgjørelser som nevner pbl. §§ vi dekker.
Estimat: 20-40 avgjørelser.

### Tier 2: Sentrale lagmannsrettsavgjørelser
Avgjørelser som:
- Er publisert med sammendrag på Lovdata (utvalgt for publisering)
- Berører bestemmelser med mange tolkningsuttalelser
- Er nyere enn 2015

Estimat: 50-100 relevante avgjørelser.

### Tier 3: Tingrettsavgjørelser (selektiv)
Kun der de gir unike tolkningsbidrag, eller der lagmannsretten
har stadfestet tingrettens begrunnelse.

## Integrasjon i hypergrafen

### Ny nodetype: rettsavgjorelse

Rettsavgjørelser kobles til:
- **Paragrafer** de tolker
- **Tolkningsuttalelser** de eventuelt bekrefter/fraviker
- **Klagevedtak** fra Statsforvalteren som ble prøvd

### Rettskildevekt

Legge til et `weight`-felt som reflekterer rettskildevekten:

```python
COURT_WEIGHT = {
    "HR": 5,    # Bindende prejudikat
    "LA": 3,    # Veiledende
    "TING": 1,  # Begrenset vekt
}
```

## Neste steg

- [ ] Søk lovdata.no etter alle HR-avgjørelser med pbl-referanse (2008-2025)
- [ ] Katalogiser med paragraf, tema og utfall
- [ ] Identifiser de 10 mest sentrale dommene for pilot-integrasjon
- [ ] Undersøk Lovdata Pro API-muligheter
- [ ] Vurder om vi trenger et eget skript for domstols-innhenting
