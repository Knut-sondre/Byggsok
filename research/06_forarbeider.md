# Research-rapport 6: Forarbeider til nøkkelbestemmelser

## Bakgrunn

Forarbeider (proposisjoner, NOU-er, innstillinger) er sentrale rettskilder
som viser lovgivers intensjon. De er særlig viktige for:

- Bestemmelser med skjønnsmessige vilkår (§ 19-2 dispensasjon)
- Bestemmelser som er endret over tid (§ 29-4, § 31-2)
- Tolkningsspørsmål der ordlyden er uklar
- Historisk kontekst for å forstå regelens formål

## Prioriterte bestemmelser

Basert på hypergrafens temafordeling og tolkningsvolum:

### Tier 1: Kritiske bestemmelser

| Bestemmelse | Tolkningsuttalelser | Forarbeid |
|-------------|--------------------:|-----------|
| § 29-4 (avstandskrav) | 70 | Ot.prp. nr. 45 (2007-2008) |
| § 20-1 (søknadsplikt) | 32 | Ot.prp. nr. 45 (2007-2008) |
| § 19-2 (dispensasjon) | 3 (!) | Ot.prp. nr. 32 (2007-2008), Prop. 110 L (2016-2017) |
| § 32-x (ulovlighet) | 22 | Ot.prp. nr. 45 (2007-2008) |
| § 27-x (infrastruktur) | 28 | Ot.prp. nr. 45 (2007-2008) |

### Tier 2: Viktige bestemmelser

| Bestemmelse | Tolkningsuttalelser | Forarbeid |
|-------------|--------------------:|-----------|
| § 1-8 (strandsone) | 1 | Ot.prp. nr. 32 (2007-2008) |
| § 20-5 (unntak søknadsplikt) | 17 | Prop. 99 L (2013-2014) |
| § 21-9 (bortfall) | 13 | Ot.prp. nr. 45 (2007-2008) |
| § 31-2 (eksisterende) | 10 | Prop. 64 L (2012-2013) |
| § 26-1 (fradeling) | 12 | Ot.prp. nr. 45 (2007-2008) |

### Tier 3: Endringsproposisjoner

Lovendringer som har påvirket tolkningen:

| Endring | Proposisjon | Berørte bestemmelser |
|---------|-------------|---------------------|
| Unntak søknadsplikt 2015 | Prop. 99 L (2013-2014) | § 20-5, SAK10 § 4-1 |
| Dispensasjonsendring 2017 | Prop. 110 L (2016-2017) | § 19-2 |
| Eksisterende byggverk | Prop. 64 L (2012-2013) | § 31-2 |
| Sentral godkjenning | Prop. 122 L (2009-2010) | kap. 22 |

## Metadata-skjema

```yaml
id: "forarb:ot-prp-45-2007"
type: "forarbeid"
title: "Ot.prp. nr. 45 (2007–2008) Om lov om planlegging og byggesaksbehandling"
date: "2008-03-14"
doc_type: "proposisjon"  # proposisjon | nou | innstilling
source_url: "https://www.regjeringen.no/no/dokumenter/otprp-nr-45-2007-2008-/id508535/"
stortingsperiode: "2007-2008"
sections_covered:
  - "lov:pbl§29-4"
  - "lov:pbl§20-1"
  - "lov:pbl§32-1"
themes:
  - "tema:avstand-hovedregel"
  - "tema:soknadsplikt"
  - "tema:ulovlighetsoppfoelging"
key_passages:
  - section: "§ 29-4"
    page_range: "215-224"
    summary: "Ny formulering av avstandskrav, innfører 'frittliggende småbygg'-unntaket"
  - section: "§ 19-2"
    page_range: "195-205"
    summary: "Nye vilkår for dispensasjon — 'hensynene bak bestemmelsen' og 'fordeler/ulemper'"
```

## Innhentingsstrategi

### Trinn 1: Kartlegg primærproposisjonen

Ot.prp. nr. 45 (2007-2008) er hovedforarbeidet til hele plan- og
bygningsloven. Denne er ca. 400 sider og dekker alle bestemmelser.

**Tilnærming**: Last ned PDF fra regjeringen.no, ekstraher relevante
avsnitt per paragraf.

### Trinn 2: Endringsproposisjoner

For hver lovendring etter 2008, identifiser proposisjonen og
ekstraher avsnittet om den endrede bestemmelsen.

### Trinn 3: NOU-er

NOU 2003: 24 (Mer effektiv bygningslovgivning I) og
NOU 2005: 12 (Mer effektiv bygningslovgivning II) gir
utdypende begrunnelser for flere bestemmelser.

### Trinn 4: Stortingsinnstillinger

Innst. O. nr. 50 (2008-2009) — Stortingets behandling.
Særlig relevant der Stortinget avvek fra proposisjonen.

## Chunk-strategi for forarbeider

Forarbeider er lange dokumenter. Foreslått chunking:

```
forarb:ot-prp-45-2007          # Dokumentnoden
  ├── forarb-avsnitt:otp45-§29-4   # Avsnitt om § 29-4
  ├── forarb-avsnitt:otp45-§19-2   # Avsnitt om § 19-2
  ├── forarb-avsnitt:otp45-§20-1   # Avsnitt om § 20-1
  └── ...
```

Hvert avsnitt kobles til sin paragraf i hypergrafen.

## Estimert omfang

- **Primærproposisjon**: 1 dokument → ca. 50-80 avsnitt (1 per paragraf)
- **Endringsproposisjoner**: ca. 5-8 dokumenter → ca. 20-30 avsnitt
- **NOU-er**: 2 dokumenter → ca. 30-40 avsnitt
- **Innstillinger**: 2-3 dokumenter → ca. 10-15 avsnitt
- **Totalt**: ca. 15 forarbeidsdokumenter, 120-165 avsnittnoder

## Neste steg

- [ ] Last ned Ot.prp. nr. 45 (2007-2008) fra regjeringen.no
- [ ] Ekstraher og indekser avsnitt om § 29-4, § 19-2, § 20-1 som pilot
- [ ] Kartlegg alle endringsproposisjoner fra 2008-2025
- [ ] Definer forholdet mellom forarbeid-avsnitt og paragrafnoder
- [ ] Vurder om forarbeider bør leses inn som fulltext eller bare som metadata
