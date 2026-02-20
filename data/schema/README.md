# Schema og konvensjoner for referansefiler

## Filformat

Alle referansefiler er **Markdown med YAML frontmatter**:

```markdown
---
id: pbl-19-2
type: lov
title: Dispensasjonsvedtak
# ... flere felter
---

# Innhold her

Markdown-formatert innhold.
```

## Validering

Frontmatter valideres mot `frontmatter.schema.json`. Alle filer **må** ha disse feltene:

| Felt | Beskrivelse | Eksempel |
|------|-------------|----------|
| `id` | Unik ID (lowercase, bindestrek) | `pbl-19-2` |
| `type` | Rettskildetype | `lov`, `tolkningsuttalelse` |
| `title` | Full tittel | `Dispensasjonsvedtak` |
| `short_title` | Kort referansenavn | `pbl. § 19-2` |
| `summary` | 1-3 setninger for søkeresultater | `Regulerer adgangen til å gi dispensasjon...` |
| `topics` | Emneord (liste) | `[dispensasjon, plankrav]` |
| `source_name` | Utgiver | `Lovdata`, `KDD` |
| `date` | Dato (YYYY-MM-DD) | `2024-06-15` |
| `status` | Gjeldende status | `gjeldende`, `historisk`, `opphevet` |

## ID-konvensjoner

IDer er globalt unike og følger dette mønsteret:

| Type | Mønster | Eksempel |
|------|---------|----------|
| Lov | `<lov>-<kap>-<paragraf>` | `pbl-19-2` |
| Forskrift | `<forskrift>-<kap>-<paragraf>` | `tek17-11-2` |
| Veiledning | `v<forskrift>-<kap>-<paragraf>` | `vtek17-11-2` |
| Tolkningsuttalelse | `<organ>-<aar>-<tema>-<nr>` | `kdd-2024-dispensasjon-01` |
| Forarbeid | `<type>-<nr>-<sesjon>` | `ot-prp-32-2007-2008` |
| Rundskriv | `<serie>-<nr>-<aar>` | `h-2-16` |
| Temaveileder | `tv-<tema>` | `tv-brannvern-smaahubebyggelse` |

## Forkortelser brukt i IDer

| Forkortelse | Betydning |
|-------------|-----------|
| `pbl` | Plan- og bygningsloven |
| `tek17` | Byggteknisk forskrift (TEK17) |
| `sak10` | Byggesaksforskriften (SAK10) |
| `dok` | Dokumentasjonsforskriften (DOK) |
| `kdd` | Kommunal- og distriktsdepartementet |
| `dibk` | Direktoratet for byggkvalitet |

## Innholdsstruktur per type

### Lov / Forskrift

```markdown
## Bestemmelsen
[Lovteksten / forskriftsteksten]

## Formål
[Formålet med bestemmelsen]

## Vilkår
[Opplisting av vilkår der det er relevant]

## Merknader
[Sentrale tolkningsspørsmål og avklaringer]
```

### Tolkningsuttalelse

```markdown
## Spørsmål
[Hva ble spurt om]

## Bakgrunn
[Sakens bakgrunn]

## Vurdering
[Organets juridiske vurdering]

## Konklusjon
[Konklusjonen]
```

### Veiledning

```markdown
## Forskriftstekst
[Selve forskriftskravet]

## Veiledning
[DIBKs veiledning til bestemmelsen]

## Preaksepterte ytelser
[Konkrete løsninger som oppfyller kravet]

## Anbefalinger
[Anbefalinger utover minimumskrav]
```

### Forarbeid

```markdown
[Relevante utdrag, organisert per tema eller paragraf]
```

## Filnavn-konvensjoner

- Bruk lowercase med bindestrek: `kap19-dispensasjon.md`
- Prefix med kapittel der det er naturlig: `kap11-sikkerhet-ved-brann.md`
- Indeksfiler heter `_index.yaml`
- Bruk norske tegn i mapper/filnavn kun der det er nødvendig, ellers bruk translitterering

## Kryssreferanser

Bruk `related`-feltet i frontmatter for å lenke mellom dokumenter:

```yaml
related:
  - pbl-19-1      # Dispensasjonsbestemmelsen
  - kdd-2024-dispensasjon-01  # Tolkningsuttalelse om dispensasjon
  - ot-prp-32-2007-2008       # Forarbeidene
```

## _index.yaml

Hver hovedmappe har en `_index.yaml` som beskriver innholdet:

```yaml
title: Plan- og bygningsloven
short_name: pbl
full_name: Lov om planlegging og byggesaksbehandling
source_url: https://lovdata.no/dokument/NL/lov/2008-06-27-71
description: >
  Plan- og bygningsloven regulerer arealplanlegging og
  byggesaksbehandling i Norge.
chapters:
  - number: "19"
    title: Dispensasjon
    file: kap19-dispensasjon.md
```
