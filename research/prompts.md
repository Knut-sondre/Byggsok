# Research-prompts for kildeutvidelse

Hver prompt er ment å limes inn i en ny chat-sesjon. De er designet for å
produsere strukturerte resultater som kan integreres i hypergrafen.

---

## Prompt 1: Sivilombudets uttalelser om byggesak

```
Du skal hjelpe meg med å kartlegge og strukturere Sivilombudets uttalelser
som er relevante for norsk byggesaksbehandling.

## Kontekst

Jeg bygger en hypergraf over norsk byggesakslovgivning. Den inneholder
allerede 327 tolkningsuttalelser fra departementet, koblet til paragrafer
i plan- og bygningsloven (pbl), SAK10 og TEK17. Nå skal vi utvide med
Sivilombudets uttalelser som et eget kildelag.

## Oppgave

### Trinn 1: Systematisk søk

Sivilombudets uttalelser finnes på https://www.sivilombudet.no/uttalelser/
Byggesaker kan filtreres med: ?sub_case_type=plan-og-bygg
Saksnummerformat: YYYY/NNNN (f.eks. 2024/5496)
Merk: Før 1. juli 2021 het institusjonen «Sivilombudsmannen».

Start med å hente alle uttalelser fra filteret sub_case_type=plan-og-bygg.
Paginer gjennom med ?page=1, ?page=2, osv.

Suppler deretter med fritekstsøk (?sok=...) for:

Runde 1 (hovedtemaer):
- "plan- og bygningsloven"
- "byggesak"
- "byggetillatelse"
- "dispensasjon byggesak"

Runde 2 (spesifikke bestemmelser):
- "§ 29-4" (avstandskrav)
- "§ 19-2" (dispensasjon)
- "§ 1-8" (strandsone)
- "§ 32" (ulovlighetsoppfølging)
- "§ 21-7" (tidsfrister)
- "§ 21-9" (bortfall av tillatelse)

Runde 3 (forvaltningsrettslige):
- "begrunnelsesplikt byggesak"
- "veiledningsplikt byggesak"
- "saksbehandlingstid byggesak"
- "nabovarsling"

Vi har allerede identifisert disse uttalelsene som startpunkt:
- Bygningsmyndighetenes handlingsrom ved ulovlighetsoppfølging
- Bortfall av dispensasjon etter pbl på grunn av utløpt frist
- Kommunens behandling og avslutning av sak om brudd på pbl
- Tolkning av reguleringsplan — byggegrenser i strandsonen
- Bebyggelsesplan uten grad av utnytting
- Manglende ulovlighetsoppfølging etter § 32-1
- Betydningen av dispensasjons konsekvenser for senere søknader

### Trinn 2: For hver relevant uttalelse, registrer

Lag en YAML-blokk per uttalelse:

```yaml
- id: "somb:ÅÅÅÅ-NNNN"
  title: "Tittel på uttalelsen"
  date: "ÅÅÅÅ-MM-DD"
  url: "https://www.sivilombudet.no/uttalelser/..."
  sections:
    - "pbl§XX-Y"
  themes:
    - "tema-id"  # bruk fra listen nedenfor
  outcome: "medhold_klager | delvis_medhold | ikke_medhold | veiledende"
  summary: "1-2 setninger om hva uttalelsen handler om"
  key_points:
    - "Viktigste rettssetning eller avklaring"
```

### Tilgjengelige temaer

Bruk disse tema-ID-ene (må matche vårt eksisterende system):
soknadsplikt, unntak-soknadsplikt, bruksendring, midlertidige-tiltak,
avstand-hovedregel, frittliggende-smaabygg, nabosamtykke-plassering,
avstand-spesialtiltak, ulovlighetsoppfoelging, saksbehandling,
infrastruktur-tilknytning, bortfall-av-tillatelse, fradeling,
eksisterende-byggverk, ansvarsrett, ferdigattest, naturfare,
grad-av-utnytting, tilsyn, nabovarsling, gebyr, estetikk,
plankrav, strandsone, dispensasjon, rekkefolgekrav

### Trinn 3: Oppsummering

Gi meg til slutt:
1. Totalt antall relevante uttalelser funnet
2. Fordeling per tema
3. Fordeling per tiår (2008-2015, 2016-2020, 2021-2025)
4. De 10 viktigste uttalelsene (størst prinsipiell betydning)
```

---

## Prompt 2: Statsforvalterens klagevedtak i byggesaker

```
Du skal hjelpe meg med å kartlegge tilgjengelige klagevedtak fra
Statsforvalteren (tidl. Fylkesmannen) i byggesaker.

## Kontekst

Jeg bygger en hypergraf over norsk byggesakslovgivning. Statsforvalteren
er klageinstans for kommunale byggesaksvedtak, og vedtakene deres
etablerer regional forvaltningspraksis. Jeg trenger å forstå hva som
er tilgjengelig og hvordan vi systematisk kan hente det inn.

## Oppgave

### Trinn 1: Kartlegg publiseringspraksis

Undersøk for hvert av disse statsforvalterembetene om de publiserer
byggesaksvedtak online:

1. Oslo og Viken (statsforvalteren.no/oslo-og-viken/)
2. Innlandet
3. Vestfold og Telemark
4. Agder
5. Rogaland
6. Vestland
7. Møre og Romsdal
8. Trøndelag
9. Nordland
10. Troms og Finnmark

For hvert embete, registrer:
- Publiserer de avgjørelser/prinsipputtalelser? (ja/nei)
- URL til eventuell database/samling
- Omfang (antall vedtak, tidsperiode)
- Filtrering mulig? (tema, paragraf, årstall)

### Trinn 2: Innhold på Lovdata

Søk på lovdata.no etter:
- "Statsforvalteren" + "plan- og bygningsloven"
- "Fylkesmannen" + "byggesak" (eldre vedtak)

Registrer hva som er tilgjengelig gratis vs. Lovdata Pro.

### Trinn 3: Prioriterte temaer

For de kildene som er tilgjengelig, søk spesifikt etter vedtak om:

Høy prioritet:
- Dispensasjon fra plan (§ 19-2)
- Avstandskrav (§ 29-4)
- Strandsone (§ 1-8)
- Ulovlighetsoppfølging (kap. 32)

Middels prioritet:
- Bruksendring
- Bortfall av tillatelse (§ 21-9)
- Ferdigattest

### Trinn 4: For hvert vedtak du finner, registrer

```yaml
- id: "sf:ÅÅÅÅ-embete-NNNN"
  title: "Kort beskrivelse"
  date: "ÅÅÅÅ-MM-DD"
  url: "https://..."
  statsforvalter: "Embete-navn"
  municipality: "Kommune"
  sections:
    - "pbl§XX-Y"
  themes:
    - "tema-id"
  result: "stadfestet | opphevet | omgjort | avvist"
  summary: "1-2 setninger"
```

### Trinn 5: Oppsummering

Gi meg:
1. Oversikt over tilgjengelighet per embete
2. Totalt antall vedtak identifisert
3. Anbefaling: hvor bør vi starte innhentingen?
```

---

## Prompt 3: Rettspraksis — Høyesterett og lagmannsrett

```
Du skal hjelpe meg med å kartlegge domstolsavgjørelser som er relevante
for norsk byggesaksbehandling etter plan- og bygningsloven.

## Kontekst

Jeg bygger en hypergraf over norsk byggesakslovgivning med 327
tolkningsuttalelser fra departementet. Nå skal vi legge til rettspraksis
som et eget kildelag. Høyesterettsavgjørelser har høyest rettskildevekt.

## Oppgave

### Trinn 1: Høyesterettsavgjørelser (alle)

Primærkilde: https://www.domstol.no/no/hoyesterett/avgjorelser/
(gratis, komplett tilbake til 2004)

Sekundærkilde: https://lovdata.no/register/avgjørelser
(gratis for nyere avgjørelser, betalt for eldre)

Vi har allerede identifisert disse 7 HR-avgjørelsene:
- HR-2024-2211-A (Bryggesaken, strandsone/legalitetsprinsippet)
- HR-2022-234-A (Vei i LNF, ulovlighetsoppfølging)
- HR-2021-953-A (Rekkefølgebestemmelser)
- HR-2020-1353-A (Straff ulovlig bygging strandsone)
- HR-2016-2229-A (Rettskildevekt Sivilombudets uttalelser)
- Rt-2007-257 (Trallfa-dommen, dispensasjon)
- Rt-2002-209 (Sæther-dommen, forholdsmessighet)

Viktig funn: Ingen HR-avgjørelse om § 29-4 (avstandskrav) — tolkningen
domineres av departementets tolkningsuttalelser og rundskriv H-8/15.

Søk etter FLERE Høyesterettsavgjørelser ut over de 7 ovenfor.
Bruk domstol.no og lovdata.no med søkeord:
- "plan- og bygningsloven"
- "byggetillatelse"
- "dispensasjon" + "plan"
- "strandsone"
- "ulovlig" + "byggetiltak"

For hver avgjørelse, registrer:

```yaml
- id: "dom:hr-ÅÅÅÅ-NNNN-a"
  title: "Kort beskrivelse (populærnavn hvis kjent)"
  date: "ÅÅÅÅ-MM-DD"
  court: "Høyesterett"
  reference: "HR-ÅÅÅÅ-NNNN-A"
  url: "https://lovdata.no/..."
  sections:
    - "pbl§XX-Y"
  themes:
    - "tema-id"
  result: "opphevet | stadfestet | frifinnelse | domfellelse"
  dissent: true/false
  ratio: "Bærende rettssetning i 1-2 setninger"
```

### Trinn 2: Sentrale lagmannsrettsavgjørelser

Søk etter lagmannsrettsavgjørelser om disse nøkkelbestemmelsene:

| Bestemmelse | Søkeord |
|-------------|---------|
| § 29-4 | "§ 29-4" avstand nabogrense lagmannsrett |
| § 19-2 | "§ 19-2" dispensasjon lagmannsrett |
| § 1-8 | "§ 1-8" strandsone lagmannsrett |
| § 32 | ulovlig byggetiltak lagmannsrett |
| § 31-2 | eksisterende byggverk tiltak lagmannsrett |
| § 21-9 | bortfall tillatelse lagmannsrett |
| § 20-1 | søknadsplikt tiltak lagmannsrett |

Registrer med samme YAML-format, men med court: "Lagmannsrett" og
reference: "LA/LB/LG-ÅÅÅÅ-NNNNN".

### Trinn 3: Prioritering og analyse

Gi meg til slutt:
1. Komplett liste over HR-avgjørelser om pbl (estimert 20-40 stk)
2. De 20 viktigste lagmannsrettsavgjørelsene
3. Fordeling per bestemmelse/tema
4. Identifiser avgjørelser som direkte berører tolkningsuttalelser vi
   allerede har i hypergrafen
5. Avgjørelser der domstolen har avveket fra departementets tolkning

### Tilgjengelige temaer

(Samme liste som i Prompt 1)
soknadsplikt, unntak-soknadsplikt, bruksendring, midlertidige-tiltak,
avstand-hovedregel, frittliggende-smaabygg, nabosamtykke-plassering,
avstand-spesialtiltak, ulovlighetsoppfoelging, saksbehandling,
infrastruktur-tilknytning, bortfall-av-tillatelse, fradeling,
eksisterende-byggverk, ansvarsrett, ferdigattest, naturfare,
grad-av-utnytting, tilsyn, nabovarsling, gebyr, estetikk,
plankrav, strandsone, dispensasjon, rekkefolgekrav
```

---

## Prompt 4: Rundskriv fra KDD/KMD

```
Du skal hjelpe meg med å kartlegge alle gjeldende rundskriv fra
Kommunal- og distriktsdepartementet (KDD, tidl. KMD) som er relevante
for byggesaksbehandling.

## Kontekst

Jeg bygger en hypergraf over norsk byggesakslovgivning. Rundskriv er
generelle tolkningsanvisninger som kommunene følger, og gir
sammenhengende fremstilling av hele temaområder.

## Oppgave

### Trinn 1: Hent komplett liste

Søk på regjeringen.no etter alle rundskriv fra KDD/KMD som gjelder
plan- og bygningsloven, byggesak, eller arealplanlegging.

URL: https://www.regjeringen.no/no/dokumenter?type=rundskriv

Filtrer på:
- Departement: Kommunal- og distriktsdepartementet
- Tema: Plan, bygg og eiendom

### Trinn 2: For hvert rundskriv, registrer

```yaml
- id: "rundskriv:h-N-ÅÅ"
  title: "Rundskriv H-N/ÅÅ — Fullt navn"
  date: "ÅÅÅÅ-MM-DD"
  department: "KDD | KMD | MD"
  url: "https://www.regjeringen.no/..."
  status: "gjeldende | delvis_oppdatert | opphevet"
  replaces: "rundskriv:h-X-YY"  # hvis det erstatter et eldre
  sections:
    - "pbl§XX-Y"
  themes:
    - "tema-id"
  summary: "Kort beskrivelse av innhold"
  page_count: N  # omtrentlig
```

### Trinn 3: Vurder gyldighet

For hvert rundskriv:
- Er det fortsatt gjeldende?
- Har det kommet lovendringer som gjør deler av rundskrivet utdatert?
- Er det erstattet av nyere rundskriv?

### Trinn 4: Oppsummering

Gi meg:
1. Komplett liste sortert etter dato
2. Hvilke som er gjeldende vs. opphevet
3. Dekningsanalyse: hvilke av våre 26 temaer har rundskriv, hvilke mangler?
4. De 5 viktigste rundskrivene for en byggesaksbehandler
```

---

## Prompt 5: DiBK-veiledninger

```
Du skal hjelpe meg med å kartlegge strukturen på Direktoratet for
byggkvalitets (DiBK) offisielle veiledninger til TEK17 og SAK10.

## Kontekst

Jeg bygger en hypergraf over norsk byggesakslovgivning. DiBK-veiledningene
er det mest brukte daglige oppslagsverket for ansvarlige søkere og
saksbehandlere. Vi vil integrere dem som et eget kildelag.

## Oppgave

### Trinn 1: Kartlegg veiledningsstruktur

Hent og kartlegg innholdsstrukturen for:

1. TEK17-veiledning: https://dibk.no/regelverk/byggteknisk-forskrift-tek17/
2. SAK10-veiledning: https://dibk.no/regelverk/byggesaksforskriften-sak10/

For hver veiledning, registrer:
- Komplett liste av kapitler og paragrafer som har veiledningstekst
- URL-mønster for veiledningssider
- Metadata tilgjengelig per side (sist oppdatert, etc.)

### Trinn 2: Prioriterte kapitler

Start med disse kapitlene og registrer detaljer:

TEK17:
- Kapittel 5: Grad av utnytting (§§ 5-1 til 5-10)
- Kapittel 6: Beregnings- og måleregler (§§ 6-1 til 6-5)
- Kapittel 7: Sikkerhet mot naturpåkjenninger (§§ 7-1 til 7-4)

SAK10:
- Kapittel 2: Tiltak som krever søknad og tillatelse (§§ 2-1 til 2-4)
- Kapittel 4: Unntak fra søknadsplikt (§§ 4-1 til 4-3)
- Kapittel 6: Beregnings- og måleregler (§§ 6-1 til 6-5)

### Trinn 3: For hver veiledningsside, registrer

```yaml
- id: "veil:tek17§5-2"
  law: "tek17"
  section: "5-2"
  title: "Veiledning til § 5-2 — Bebygd areal (BYA)"
  url: "https://dibk.no/..."
  has_preaccepted_solutions: true/false
  has_figures: true/false
  themes:
    - "tema-id"
  concepts:
    - "begrep-id"
```

### Trinn 4: Oppsummering

Gi meg:
1. Totalt antall veiledningssider for TEK17 og SAK10
2. URL-mønster (for automatisk innhenting)
3. Hvilke paragrafer som har veiledning vs. ikke
4. Kobling til eksisterende temaer i hypergrafen
```

---

## Prompt 6: Forarbeider til nøkkelbestemmelser

```
Du skal hjelpe meg med å kartlegge og indeksere forarbeider til
plan- og bygningsloven som er relevante for byggesaksbehandling.

## Kontekst

Jeg bygger en hypergraf over norsk byggesakslovgivning. Forarbeider
viser lovgivers intensjon og er sentrale ved tolkningstvil — særlig
for bestemmelser som § 19-2 (dispensasjon) og § 29-4 (avstandskrav).

## Oppgave

### Trinn 1: Kartlegg hovedforarbeidene

Identifiser og registrer alle proposisjoner, NOU-er og innstillinger
som er relevante for byggesaksdelen av plan- og bygningsloven:

Hovedproposisjoner:
- Ot.prp. nr. 32 (2007-2008) — Plandelen
- Ot.prp. nr. 45 (2007-2008) — Byggesaksdelen
- Innst. O. nr. 50 (2008-2009) — Stortingets innstilling

Endringsproposisjoner (søk på regjeringen.no):
- Prop. 99 L (2013-2014) — Unntak fra søknadsplikt
- Prop. 110 L (2016-2017) — Dispensasjonsbestemmelsen
- Prop. 64 L (2012-2013) — Eksisterende byggverk
- Alle andre Prop. L som endrer pbl byggesaksdelen

NOU-er:
- NOU 2003:24 — Mer effektiv bygningslovgivning I
- NOU 2005:12 — Mer effektiv bygningslovgivning II

### Trinn 2: Paragrafvis indeks av Ot.prp. nr. 45 (2007-2008)

For Ot.prp. nr. 45, som er hovedforarbeidet til byggesaksdelen,
lag en indeks som viser hvor i proposisjonen hver paragraf er behandlet.

For de 10 viktigste bestemmelsene:

```yaml
- section: "pbl§29-4"
  proposition: "Ot.prp. nr. 45 (2007-2008)"
  page_range: "s. 215-224"
  url: "https://www.regjeringen.no/..."
  key_points:
    - "Viktigste tolkningsmomenter fra forarbeidene"
    - "Hva lovgiver mente med bestemmelsen"
  themes:
    - "tema-id"
```

Prioriterte paragrafer (i rekkefølge):
1. § 29-4 (avstandskrav)
2. § 19-2 (dispensasjon)
3. § 20-1 (søknadsplikt)
4. § 20-5 (unntak søknadsplikt)
5. § 32-1 til § 32-8 (ulovlighetsoppfølging)
6. § 1-8 (strandsone)
7. § 31-2 (eksisterende byggverk)
8. § 21-9 (bortfall av tillatelse)
9. § 27-1 til § 27-4 (infrastruktur)
10. § 26-1 (fradeling)

### Trinn 3: Endringshistorikk

For bestemmelser som er endret etter 2008, lag en tidslinje:

```yaml
- section: "pbl§19-2"
  history:
    - date: "2008-07-01"
      source: "Ot.prp. nr. 32 (2007-2008)"
      change: "Ny bestemmelse — to kumulative vilkår"
    - date: "2017-07-01"
      source: "Prop. 110 L (2016-2017)"
      change: "Endring av vilkår — 'ikke vesentlig tilsidesatt'"
```

### Trinn 4: Oppsummering

Gi meg:
1. Komplett liste over relevante forarbeider med URL
2. Paragrafindeks for Ot.prp. nr. 45
3. Endringshistorikk for de 10 viktigste bestemmelsene
4. Hvilke bestemmelser som mangler forarbeidsdekning (hvis noen)
```

---

## Bruksinstruks

1. Åpne en ny chat per prompt
2. Lim inn hele prompten
3. Lagre resultatet som YAML-fil i `research/data/`
4. Resultatet kan deretter parses og integreres i hypergrafen med
   et script i `scripts/`
