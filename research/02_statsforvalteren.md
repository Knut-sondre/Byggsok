# Research-rapport 2: Statsforvalterens klagevedtak

## Bakgrunn

Statsforvalteren (tidligere Fylkesmannen) er klageinstans for kommunale
byggesaksvedtak. Vedtakene er enkeltvedtak med rettsvirkning og etablerer
regional forvaltningspraksis. De er viktige fordi:

- De er **bindende** (til forskjell fra Sivilombudets uttalelser)
- De viser hvordan regelverket faktisk håndheves i klagesaker
- De avdekker variasjoner i praksis mellom ulike statsforvaltere
- De tolker vilkårene i dispensasjonsbestemmelsen (§ 19-2) i konkrete saker

## Kilder — foreløpig kartlegging

### Primærkilde: Statsforvalteren.no

- **Portal**: https://www.statsforvalteren.no/portal/plan-og-bygg/plan--og-bygningsrett/
- **Status**: Det finnes **ingen sentral, gratis database** over klagevedtak
- Individuelle embeter publiserer nyheter og noe veiledning, men ikke
  systematiske vedtakssamlinger
- Statsforvalteren i Innlandet: behandlet 272 plan- og byggesaker i 2022

### eInnsyn (offentlig journal)

- **URL**: https://einnsyn.no
- Offentlig postjournal der man kan søke etter dokumenter fra Statsforvalteren
- Kan brukes til å finne konkrete vedtak via saksnummer
- Begrenset søkbarhet for tematisk kartlegging

### Lovdata Pro

Lovdata Pro har en samling av statsforvaltervedtak i byggesaker.
Mer systematisk og søkbar enn statsforvalteren.no. Tilgjengelig
gratis via folkebiblioteker.

### Departementets klagevedtak

Kommunal- og distriktsdepartementet behandler enkelte klager som
«overordnet myndighet». Disse finnes på regjeringen.no.

## Søkestrategi

### Fase 1: Kartlegg tilgjengelige embeter

Identifiser hvilke av de 10 statsforvalterembetene som publiserer
byggesaksvedtak online:

| Embete | Publiserer? | URL |
|--------|-------------|-----|
| Oslo og Viken | Undersøkes | — |
| Innlandet | Undersøkes | — |
| Vestfold og Telemark | Undersøkes | — |
| Agder | Undersøkes | — |
| Rogaland | Undersøkes | — |
| Vestland | Undersøkes | — |
| Møre og Romsdal | Undersøkes | — |
| Trøndelag | Undersøkes | — |
| Nordland | Undersøkes | — |
| Troms og Finnmark | Undersøkes | — |

### Fase 2: Tematisk innhenting

For hvert embete som publiserer, søk etter vedtak gruppert etter tema:

**Høy prioritet** (mest dispensasjonspraksis):
- Dispensasjon fra plan (§ 19-2)
- Avstandskrav (§ 29-4)
- Strandsone (§ 1-8)
- Ulovlighetsoppfølging (kap. 32)

**Middels prioritet**:
- Plankrav og planstrid
- Bruksendring
- Ferdigattest og bortfall
- Nabovarsling

### Fase 3: Metadata-ekstraksjon

```yaml
id: "sf:2023-oslo-5678"
type: "klagevedtak"
title: "..."
date: "2023-09-01"
source_url: "https://..."
statsforvalter: "Oslo og Viken"
municipality: "Bærum kommune"
result: "stadfestet"  # stadfestet | opphevet | omgjort | avvist
sections:
  - "lov:pbl§19-2"
  - "lov:pbl§29-4"
themes:
  - "tema:dispensasjon"
  - "tema:avstand-hovedregel"
summary: "..."
key_points:
  - "Hensynene bak bestemmelsen ble ikke vesentlig tilsidesatt"
```

## Estimert omfang

- **Totalt tilgjengelig**: Vanskelig å anslå — avhenger av publiseringspraksis
- **Lovdata Pro**: Anslagsvis 500-1000 vedtak i byggesaker (2015-2025)
- **Førstegangs pilot**: 30-50 vedtak innenfor dispensasjon og avstandskrav

## Integrasjon i hypergrafen

### Ny nodetype

```python
{
    "id": "sf:2023-oslo-5678",
    "type": "klagevedtak",
    "label": "Klagevedtak — dispensasjon § 19-2",
    "statsforvalter": "Oslo og Viken",
    "municipality": "Bærum",
    "result": "opphevet",
    "date": "2023-09-01",
}
```

### Verdi for rollene

- **Ansvarlig søker**: Vet hva slags dispensasjonssøknader som typisk får medhold
- **Saksbehandler**: Ser hva klageinstansen har omgjort — justerer egen praksis
- **Investor**: Vurderer dispensasjonsrisiko basert på regional praksis

## Neste steg

- [ ] Kartlegg publiseringspraksis for alle 10 statsforvalterembeter
- [ ] Undersøk Lovdata Pro-tilgang og omfang av byggesaksvedtak
- [ ] Last ned 10 pilot-vedtak fra mest aktive embete
- [ ] Definer metadata-skjema og valider mot faktiske vedtak
- [ ] Vurder om vi trenger å skille mellom embeter i grafen
