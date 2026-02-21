# Research-rapport 4: Rundskriv fra KDD/KMD

## Bakgrunn

Rundskriv fra Kommunal- og distriktsdepartementet (KDD, tidl. KMD)
er generelle tolkningsanvisninger til kommunene. De er ikke rettslig
bindende, men har sterk faktisk betydning fordi:

- De uttrykker lovgivers (departementets) forståelse av loven
- Kommunene følger dem normalt slavisk
- De tolker forskriftsendringer og lovendringer
- De gir sammenhengende fremstilling av et rettsområde (i motsetning til
  enkeltuttalelser)

## Kilde

**URL**: https://www.regjeringen.no/no/dokumenter/rundskriv/
**Søkbar**: Ja — etter departement, årstall, tema
**Ansvarlig departement**: KDD (Kommunal- og distriktsdepartementet)

## Kjente relevante rundskriv

### Aktive rundskriv (bør inngå)

| Rundskriv | Tema | Bestemmelser |
|-----------|------|-------------|
| H-2/24 | *Undersøkes* | — |
| H-8/23 | Strandsone | § 1-8, § 19-2 |
| H-6/17 | Ulovlighetsoppfølging | kap. 32 |
| H-1/10 | Ikrafttredelse ny pbl | Overgangsbestemmelser |
| T-1/20 | Dispensasjon | § 19-2 |

### Historiske rundskriv (vurder relevans)

Eldre rundskriv kan være erstattet av nyere. Kartlegg:
- Hvilke som er opphevet/erstattet
- Hvilke som fortsatt er gjeldende
- Hvilke som gir tolkningsbidrag selv om de formelt er opphevet

## Søkestrategi

### Trinn 1: Komplett liste

Søk regjeringen.no etter alle rundskriv fra KDD/KMD med:
- Tema: Plan og bygg / byggesak
- Type: Rundskriv
- Departement: KDD, KMD, Miljøverndepartementet (historisk)

### Trinn 2: Vurder gyldighet

For hvert rundskriv:
- Er det fortsatt gjeldende?
- Er det delvis oppdatert av nyere rundskriv?
- Hvilke lovendringer har kommet etter rundskrivet?

### Trinn 3: Innholdskartlegging

```yaml
id: "rundskriv:h-6-17"
type: "rundskriv"
title: "Rundskriv H-6/17 — Ulovlighetsoppfølging"
date: "2017-06-15"
department: "KMD"
source_url: "https://www.regjeringen.no/..."
status: "gjeldende"  # gjeldende | delvis_oppdatert | opphevet
sections:
  - "lov:pbl§32-1"
  - "lov:pbl§32-3"
  - "lov:pbl§32-5"
  - "lov:pbl§32-8"
themes:
  - "tema:ulovlighetsoppfoelging"
summary: "Veileder om kommunens plikt til oppfølging av ulovlige tiltak"
chapters:
  - title: "Kommunens oppfølgingsplikt"
    sections_covered: ["§ 32-1"]
  - title: "Pålegg om retting"
    sections_covered: ["§ 32-3"]
```

## Estimert omfang

- **Rundskriv om plan og bygg**: ca. 15-25 gjeldende
- **Historiske (relevante)**: ca. 10-15 til
- **Totalt**: 25-40 rundskriv

## Integrasjon i hypergrafen

### Ny nodetype: rundskriv

Rundskriv skiller seg fra tolkningsuttalelser ved at de:
- Dekker et helt temaområde (ikke enkeltspørsmål)
- Er lengre og mer detaljerte
- Kan inneholde eksempler og illustrasjoner
- Har egne kapitler/avsnitt

Vurder om vi trenger å chunke rundskriv i mindre enheter
for bedre kobling til enkeltparagrafer.

### Kobling til tolkningsuttalelser

Rundskriv refererer ofte til egne tolkningsuttalelser.
Disse kryssreferansene bør fanges opp og kobles i grafen.

## Neste steg

- [ ] Hent komplett liste fra regjeringen.no over rundskriv fra KDD/KMD
- [ ] Klassifiser som gjeldende/opphevet
- [ ] Last ned de 5 viktigste som pilot
- [ ] Definer chunking-strategi for lange rundskriv
- [ ] Integrer i build_hypergraph.py
