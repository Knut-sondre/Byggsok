# Forarbeider-audit: Manuell gjennomgang av proposisjoner

## Formål

Gå gjennom alle 8 forarbeidsdokumentene i `data/forarbeider/` og berik
dem med juridisk substans som mangler. Målet er at hvert dokument skal
være den **beste mulige sekundærkilden** for en jurist som trenger å
forstå lovgiverens intensjon bak hver paragraf.

## Kontekst

Forarbeidene er i dag strukturerte sammendrag med YAML-frontmatter
(`conclusions`, `related`, `topics`) og markdown-brødtekst. De er
koblet til hypergrafen via `related`-feltet (§-referanser) og brukes
av `resolve_question_broad()` som rettskilde i Eckhoff-hierarkiet.

**Status i dag**: 8 proposisjoner, koblet til ~109 §§ via
kapittel-ekspansjon. Sammendragene er bra på overordnet nivå, men
mangler viktig juridisk substans som gjør dem verdifulle for
spørsmålsruting.

## Instruksjoner

For **hvert** dokument i `data/forarbeider/` (8 filer), gjør følgende
audit. Arbeid med **én proposisjon om gangen** som separate agenter.

### A. Les dokumentet grundig

Les hele filen fra start til slutt. Forstå:
- Hva proposisjonen handler om
- Hvilke §§ den dekker
- Hva `conclusions`-feltet allerede sier
- Hva brødteksten allerede dekker

### B. Identifiser mangler i `conclusions`

`conclusions` er den viktigste strukturerte dataen — den brukes av
søkemotoren for å matche spørsmål. Sjekk om følgende mangler:

1. **Terskelvurderinger og vilkår**: Hva er vilkårene for at en regel
   gjelder? Hva er terskelen? Eksempel: «fordelene må være *klart*
   større» er en terskel. «Bagatellmessig» er en terskel.

2. **Rettslige standarder og skjønnsmarkører**: Ord som «forsvarlig»,
   «nødvendig», «vesentlig», «urimelig» — hva la departementet i
   disse? Fins det presiseringer av hva som faller innenfor/utenfor?

3. **Bevisste valg og forkastede alternativer**: Hva vurderte
   departementet men valgte IKKE? Eksempel: «vurderte automatisk
   tillatelse ved fristoverskridelse, men forkastet dette». Disse er
   gull for tolkning — de viser grensene for bestemmelsen.

4. **Forholdet mellom bestemmelser**: Hvordan samspiller §§ i
   proposisjonen? Eksempel: § 31-4 vs. § 19-2 har ulik terskel for
   unntak. § 20-5 fritar fra søknadsplikt men ikke fra materielle krav.

5. **Endringer fra tidligere rett**: Hva er nytt vs. videreført?
   Hva er innstramming vs. utvidelse? Dette er viktig fordi eldre
   tolkningsuttalelser kan være utdaterte.

6. **Overgangsbestemmelser**: Gjelder endringen tilbake i tid?
   Fra hvilken dato? Hva skjer med pågående saker?

7. **Delegering til forskrift**: Hvilke detaljer er delegert til
   SAK10/TEK17? Dette kobler forarbeidet til forskriftene.

8. **Paragraf-spesifikke konklusjoner**: Hver § som behandles i
   proposisjonen bør ha minst én conclusion. Sjekk om noen §§
   i `related`-feltet mangler en tilhørende conclusion.

### C. Identifiser mangler i brødteksten

Brødteksten gir kontekst og detaljer. Sjekk:

1. **Sitater fra proposisjonen**: Er de mest sentrale sitatene med?
   Sitater fra departementet er primærkilden — de veier tyngst.
   Viktigst er sitater som viser *terskel*, *skjønn* eller *grense*.

2. **Lovgivervilje vs. ordlyd**: Der proposisjonen forklarer hva
   lovgiver *mente* med en formulering (utover det ordlyden sier),
   er dette svært verdifullt. Eksempel: «Med 'vesentlig endring'
   menes...»

3. **Praktiske eksempler fra proposisjonen**: Proposisjoner gir
   ofte eksempler på typiske situasjoner. Disse er direkte
   anvendbare for brukerspørsmål.

4. **Høringsuttalelser og departementets svar**: Viktige innvendinger
   fra høringsinstansene og departementets respons viser tolknings-
   rommet.

5. **Manglende §§ i brødteksten**: Er det §§ i `related`-feltet
   som ikke har en seksjon i brødteksten?

### D. Sjekk `related`-feltet for manglende §§

Sammenlign `related` (§-koblinger) mot hva som faktisk diskuteres i
brødteksten og conclusions. Legg til §§ som mangler. Eksempler:

- Proposisjonen diskuterer § 29-4 i detalj → bør være i `related`
- Proposisjonen nevner § 1-1 som tolkningsmoment → bør være i `related`
- Proposisjonen nevner SAK10 § 4-1 som delegert forskrift → bør med

Formatet er `pbl-XX-X` (uten `lov:` prefix, med bindestrek).
SAK10: `sak10-X-X`. TEK17: `tek17-X-X`.

### E. Sjekk `topics`-feltet

Topics brukes for tema-basert søk. Sjekk om alle relevante temaer
er med. Gyldige temaer finnes i `data/pbl_struktur.yaml`,
`data/sak10_struktur.yaml` og `data/tek17_struktur.yaml` under
`topics`-nøkkelen, pluss temaer allerede brukt i andre forarbeider.

### F. Vurder informasjonstetthet

For hver proposisjon, vurder:

1. **Er sammmendraget for tynt?** Noen proposisjoner er 7-8 KB men
   originalproposisjonen er 200-400 sider. Er viktige deler utelatt?

2. **Er sammendraget for generelt?** Skriver det «departementet
   presiserte...» uten å si *hva* som ble presisert? Erstatt vage
   formuleringer med konkret substans.

3. **Mangler det §§ som proposisjonen åpenbart dekker?** Sjekk
   proposisjonens kapittelstruktur mot hva sammendraget dekker.

### G. Berik med informasjon fra originalkildene

Hent originalproposisjonene fra regjeringen.no (URL i `source_url`).
Bruk WebFetch for å lese proposisjonens fulle tekst. Se etter:

1. **Spesialmerknader til enkeltparagrafer** — disse er den mest
   verdifulle delen av en proposisjon. De står typisk i et eget
   kapittel (f.eks. «Merknader til de enkelte bestemmelsene» eller
   «Til § XX-X»).

2. **Departementets vurdering** — seksjoner merket «Departementets
   vurdering» eller «Departementets forslag» gir den endelige
   posisjonen.

3. **Høringsinstansenes syn** — viktige innvendinger som ble
   imøtegått eller tatt til følge.

4. **Proposisjonens tabell over lovendringer** — viser eksakt
   hva som ble endret, lagt til eller opphevet.

## Output-format

For hvert dokument, gjør endringer direkte i filen med Edit-verktøyet.
Behold eksisterende struktur og stil. Spesifikt:

### conclusions (YAML frontmatter)
```yaml
conclusions:
  - >
    § XX-X [kort tittel]: [Presis juridisk konklusjon med terskel,
    vilkår og grense. Inkluder skjønnsmarkører. Maks 3 setninger.]
```

Hver conclusion skal:
- Starte med §-referanse
- Inneholde den juridiske kjernen (ikke bare «departementet sa noe om X»)
- Være presis nok til at en LLM kan bruke den til å svare på et spørsmål
- Inkludere terskel/vilkår der relevant

### Brødtekst (markdown)
- Behold eksisterende seksjoner
- Legg til nye seksjoner for §§ som mangler
- Inkluder sitater med `>` markdown
- Følg mønsteret: overskrift → kontekst → sitat → presisering

### related (YAML frontmatter)
```yaml
related:
  - pbl-XX-X
  - sak10-X-X
```

## Rekkefølge

Start med de viktigste proposisjonene (mest brukt i spørsmål):

1. `ot-prp-32-2007-2008-dispensasjon.md` — Dispensasjon (hyppigst søkt)
2. `ot-prp-45-2007-2008.md` — Byggesaksdelen (bredest dekning)
3. `ot-prp-32-2007-2008-plandelen.md` — Plandelen (mange §§)
4. `prop-110-l-2016-2017.md` — Planprosesser (viktige endringer)
5. `prop-64-l-2020-2021.md` — Eksisterende byggverk (nyere)
6. `prop-169-l-2020-2021.md` — § 19-2 endring (viktig for dispensasjon)
7. `prop-99-l-2013-2014.md` — Forenklinger (søknadsplikt)
8. `prop-122-l-2009-2010.md` — Ansvarsrett (spesialisert)

## Sikkerhetsregler

- **Ikke endre `id` eller `type`** i frontmatter
- **Ikke fjern eksisterende conclusions** — bare legg til nye eller
  presiser eksisterende
- **Ikke fjern eksisterende related** — bare legg til nye
- **Merk endringer** med en kommentar øverst i commit-meldingen
- **Faktasjekk sitater** — hvis du henter sitater fra WebFetch,
  verifiser at de stemmer med konteksten i sammendraget
- **Ikke gjenskap hele filen** — bruk Edit for målrettede endringer

## Kvalitetskriterier

Etter auditen skal hvert dokument:

1. Ha **minst én conclusion per § i related-feltet**
2. Ha conclusions som er **presise nok til å svare på brukerspørsmål**
3. Ha brødtekst som dekker **alle §§ i related**
4. Ha **oppdatert related** med alle §§ som diskuteres
5. Ha **riktige topics** for tema-basert søk
6. Inneholde de **mest sentrale sitatene** fra proposisjonen

## Agentbruk

Kjør dette som agenter — én agent per proposisjon. Agentene skal:

1. Lese hele den eksisterende filen
2. Forsøke å hente originalproposisjonen via WebFetch (source_url)
3. Identifisere mangler (punkt B-F ovenfor)
4. Gjøre endringer direkte med Edit
5. Rapportere tilbake hva som ble endret

Agentene kan kjøres parallelt (2-3 om gangen), men ikke alle 8
samtidig — det blir for mye kontekst.

---

*Opprettet 2026-03-14 som del av Eckhoff-forbedring.*
*Mål: Øke informasjonstettheten i forarbeider for bedre spørsmålsruting.*
