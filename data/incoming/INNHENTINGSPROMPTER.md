# Innhentingsprompter — Nye rettskilder

> Prioritert etter lavt arbeid først. Hver prompt er designet for å
> kjøres som en Claude Code-sesjon som henter og lagrer rå data.

---

## Prioritet 1: Prop. 115 L (2024-2025) — Lavt arbeid, høy impact

**Kilde:** https://www.regjeringen.no/no/dokumenter/prop.-115-l-20242025/id3096008/
**Målmappe:** `data/incoming/prop-115-l/`
**Endelig plassering:** `data/forarbeider/`

### Prompt

```
Hent Prop. 115 L (2024-2025) fra regjeringen.no. Dette er den nyeste
lovendringen i plan- og bygningsloven, vedtatt juni 2025. Den endrer
48 PBL-paragrafer knyttet til fortetting, transformasjon og
grunneierfinansiering av infrastruktur.

URL: https://www.regjeringen.no/no/dokumenter/prop.-115-l-20242025/id3096008/

Oppgave:
1. Hent innholdsfortegnelsen og identifiser alle kapitler
2. For hvert kapittel som omhandler PBL-endringer, hent full tekst
3. Lagre hvert kapittel som egen fil i data/incoming/prop-115-l/
4. Filformat: ren tekst/markdown, ett kapittel per fil
5. Opprett en _index.yaml med metadata:
   - id: prop-115-l-2024-2025
   - type: forarbeid
   - title: Prop. 115 L (2024-2025) — Nye virkemidler ved fortetting
     og transformasjon, grunneierfinansiering av infrastruktur mv.
   - date: 2025-06-16
   - source_url: (URL over)
   - chapters: [liste over kapitler med titler]
   - affected_sections: [liste over PBL-paragrafer som endres]

Ikke strukturer til endelig format ennå — bare hent rå data.
```

---

## Prioritet 2: KDD Lovkommentar til plandelen — Lavt-middels arbeid, høy impact

**Kilde:** https://www.regjeringen.no/no/dokumenter/lovkommentar-til-plandelen-av-plan-og-bygningsloven-2022/id2904210/
**Målmappe:** `data/incoming/lovkommentar-plandelen/`
**Endelig plassering:** Ny mappe `data/lovkommentar/` eller `data/veileder/`

### Prompt

```
Hent KDD Lovkommentar til plandelen av plan- og bygningsloven (2022)
fra regjeringen.no. Dette er en gratis kommentarutgave som dekker alle
paragrafer i plandelen (kap. 1-14) med detaljerte lovtolkninger.

URL: https://www.regjeringen.no/no/dokumenter/lovkommentar-til-plandelen-av-plan-og-bygningsloven-2022/id2904210/

Oppgave:
1. Hent innholdsfortegnelsen — identifiser alle kapitler/seksjoner
2. For hvert PBL-kapittel (1-14), hent full kommentartekst
3. Lagre kapittelvis i data/incoming/lovkommentar-plandelen/
4. Filnavn: kap-{nr}-{kort-tittel}.md (f.eks. kap-01-fellesbestemmelser.md)
5. Opprett _index.yaml med:
   - id: lovkommentar-plandelen-2022
   - type: lovkommentar
   - title: Lovkommentar til plandelen av plan- og bygningsloven (2022)
   - publisher: Kommunal- og distriktsdepartementet
   - date: 2022
   - source_url: (URL over)
   - chapters: [liste over kapitler med PBL-paragrafene de dekker]

Merk: Denne kilden er spesielt verdifull fordi den syntetiserer
forarbeider, rettspraksis og tolkningsuttalelser for hver paragraf.
Bevar all tekst — ikke forkort.
```

---

## Prioritet 3: Nye KDD-tolkningsuttalelser (2024-2025) — Lavt arbeid

**Kilde:** https://www.regjeringen.no/no/dokument/lover_regler/tolkningsuttalelser/plan--og-bygningsrett/plan--og-bygningsloven/id600034/
**Målmappe:** `data/incoming/kdd-2024-2025/`
**Endelig plassering:** `data/tolkningsuttalelser/kdd/{tema}/`

### Prompt

```
Hent nye KDD-tolkningsuttalelser om plan- og bygningsloven fra 2024-2025.

Steg 1 — Identifiser nye uttalelser:
Gå til disse sidene og list alle uttalelser fra 2024 og nyere:
- PBL: https://www.regjeringen.no/no/dokument/lover_regler/tolkningsuttalelser/plan--og-bygningsrett/plan--og-bygningsloven/id600034/
- SAK10: https://www.regjeringen.no/no/dokument/lover_regler/tolkningsuttalelser/plan--og-bygningsrett/byggesaksforskriften/id650377/
- TEK17: https://www.regjeringen.no/no/dokument/lover_regler/tolkningsuttalelser/plan--og-bygningsrett/byggteknisk-forskrift/id650176/

Steg 2 — Sjekk hva vi allerede har:
Les data/tolkningsuttalelser/kdd/ og sammenlign med funnet i steg 1.
Identifiser uttalelser som MANGLER i repositoriet.

Steg 3 — Hent manglende uttalelser:
For hver manglende uttalelse, hent full tekst fra regjeringen.no.
Lagre i data/incoming/kdd-2024-2025/ med filnavn basert på saksnr.

Steg 4 — Opprett _index.yaml:
For hver uttalelse, noter:
- id (saksnummer)
- title
- date
- source_url
- paragraf(er) den omhandler (f.eks. pbl-19-2, sak10-4-1)
- kort summary (1-2 setninger)

Prioriter uttalelser som dekker §§ med lav Eckhoff-dekning:
TEK17-§§, SAK10 kap. 4-5 (søknadsplikt/unntak), PBL kap. 27 (VA).
```

---

## Prioritet 4: Nye Sivilombudet-uttalelser (2024-2025) — Lavt arbeid

**Kilde:** https://www.sivilombudet.no/uttalelser/
**Målmappe:** `data/incoming/sivilombudet-2024-2025/`
**Endelig plassering:** `data/tolkningsuttalelser/sivilombudet/`

### Prompt

```
Hent nye Sivilombudet-uttalelser om plan- og bygningsloven fra 2024-2025.

Steg 1 — Identifiser nye uttalelser:
Søk på sivilombudet.no/uttalelser/ med filter for plan- og bygningsrett,
2024 og nyere. List alle relevante uttalelser med tittel, dato og URL.

Steg 2 — Sjekk eksisterende:
Les data/tolkningsuttalelser/sivilombudet/ (vi har 259 uttalelser).
Identifiser hvilke som mangler.

Steg 3 — Hent manglende:
For hver manglende uttalelse, hent full tekst.
Lagre i data/incoming/sivilombudet-2024-2025/.

Steg 4 — Opprett _index.yaml med metadata per uttalelse:
- id (saksnummer, f.eks. SOM-2024-682)
- title
- date
- source_url
- PBL-paragrafer den omhandler
- kort summary
- topics (dispensasjon, ulovlighetsoppfølging, etc.)
```

---

## Prioritet 5: DiBK veiledning TEK17 — Middels arbeid, veldig høy impact

**Kilde:** https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17
**Målmappe:** `data/incoming/dibk-tek17/`
**Endelig plassering:** Ny mappe `data/veileder/tek17/`

### Prompt

```
Hent DiBK veiledning til TEK17 (byggteknisk forskrift).

OBS: dibk.no kan blokkere direkte fetch (403). Prøv disse alternativene:
A) Sett User-Agent header til en vanlig browser
B) Bruk PDF-versjonen fra regjeringen.no:
   https://www.regjeringen.no/contentassets/20503ddfe0664fac9e2185c1a6c80716/veiledning-til-byggteknisk-forskrift-tek17_01_07_2017.pdf
C) Sjekk om det finnes en nyere PDF på dibk.no/globalassets/

URL-mønster for enkeltparagrafer:
https://www.dibk.no/regelverk/byggteknisk-forskrift-tek17/{kap}/{paragraf}
Eksempel: /regelverk/byggteknisk-forskrift-tek17/7/7-2

Oppgave:
1. Les data/tek17_struktur.yaml for komplett liste over §§
2. For hver § i TEK17, forsøk å hente veiledningsteksten
3. Lagre per paragraf: data/incoming/dibk-tek17/tek17-{kap}-{paragraf}.md
4. Separer forskriftstekst og veiledningstekst der mulig
5. Opprett _index.yaml med alle §§ og status (hentet/feilet)

Prioriter kap. 11 (brannsikkerhet), 12 (tilgjengelighet), 13 (miljø)
og 14 (energi) — dette er de mest etterspurte temaene.
```

---

## Prioritet 6: DiBK veiledning SAK10 — Middels arbeid, høy impact

**Kilde:** https://www.dibk.no/regelverk/sak
**Målmappe:** `data/incoming/dibk-sak10/`
**Endelig plassering:** Ny mappe `data/veileder/sak10/`

### Prompt

```
Hent DiBK veiledning til SAK10 (byggesaksforskriften).

Samme strategi som TEK17-innhentingen. URL-mønster:
https://www.dibk.no/regelverk/sak/{del}/{kapittel}/{paragraf}
Eksempel: /regelverk/sak/2/4/4-1

Alternativ: PDF fra dibk.no/globalassets/byggesaksforskriften-sak10/
byggesaksforskriften-sak-10.pdf

Oppgave:
1. Les data/sak10_struktur.yaml for komplett liste over §§
2. For hver § i SAK10, forsøk å hente veiledningsteksten
3. Lagre per paragraf: data/incoming/dibk-sak10/sak10-{kap}-{paragraf}.md
4. Separer forskriftstekst og veiledningstekst
5. Opprett _index.yaml med metadata

Prioriter kap. 4 (unntak søknadsplikt), kap. 5 (søknad uten
ansvarsrett), kap. 12-13 (ansvar/kontroll) — mest etterspurt.
```
