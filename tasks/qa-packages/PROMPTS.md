# Claude.ai-prompter for Fase 3 QA

Tre prompter — én per gjenstående QA-oppgave. Hver er selvforsynt og
forutsetter at du laster opp **to filer** til claude.ai i samme sesjon:

1. `BRIEFING.md` (felles — gir claude.ai nødvendig kontekst)
2. Kapittelpakke (kapittelspesifikk — lovtekst + veiledning)

Etter upload limer du inn den prompten som matcher kapittelpakken.

---

## Prompt for Chat E — Kap 11 (Brann)

**Filer å laste opp:**
- `BRIEFING.md`
- `chat-e-kap11-brann.md`

**Prompt (lim inn etter upload):**

```
Du skal gjøre kvalitetssikring (QA) av TEK17 Kap 11 (Brann) for en
prosjekteringsassistent. Les BRIEFING.md først — den forklarer
hvorfor vi gjør dette, hvilken terminologi du skal bruke, og hva
QA-dokumentet skal inneholde.

Kapittelpakken (chat-e-kap11-brann.md) inneholder:
- Full lovtekst §§ 11-1 til 11-17 (17 paragrafer)
- All DiBK-veiledning, inkludert undermapper. Særlig merk:
  * tek17-11-8/ har 21 filer (intro, ledd1, ledd2, a–q) som dekker
    brannceller og preaksepterte ytelser for brannmotstand.
  * tek17-11-6/, tek17-11-9/, tek17-11-12/, tek17-11-13/,
    tek17-11-14/, tek17-11-17/ er også mapper med underfiler.

### Oppgaven

Produser en komplett QA-markdown-fil kalt `kap11-brann-qa.md` som
følger malen i BRIEFING.md (seksjon 4). Den skal dekke:

1. **Kapitteloversikt** — hva regulerer kap 11, hvilke
   ProjectProfile-felt er relevante, hvilken hovedakse styrer
   kravverdiene (her: brannklasse + risikoklasse).

2. **Seksjon-for-seksjon for alle 17 paragrafer** — ikke bare de
   mest opplagte. Inkluder:
   - § 11-1 (overordnet funksjonskrav)
   - § 11-2 (risikoklasser — hele tabellen til YAML)
   - § 11-3 (brannklasser — hele derivasjonstabellen til YAML,
     inkl. hvordan risikoklasse + etasjer + bruksareal gir BKL)
   - § 11-4 (bæreevne — R-klasser per BKL)
   - § 11-5 (eksplosjon)
   - § 11-6 (brannspredning mellom byggverk — avstandstabeller)
   - § 11-7 (brannseksjoner — størrelsestabell basert på BKL og
     spesifikk brannenergi)
   - § 11-8 (brannceller — LES ALLE 21 UNDERFILER i tek17-11-8/
     grundig; ekstraher alle tabeller om branncellestørrelse,
     branncellebegrensende konstruksjon, gjennomføringer)
   - § 11-9 (materialer og produkter — klassetabeller D-s2,d0,
     B-s1,d0, osv.)
   - § 11-10 (tekniske installasjoner — rørisolasjon, kanaler)
   - § 11-11 (rømning og redning — generelt)
   - § 11-12 (aktive tiltak — sprinkler-betingelser, alarmkategori
     per RK)
   - § 11-13 (utgang fra branncelle — antall utganger per RK/BKL)
   - § 11-14 (rømningsvei — lengder, bredder, trappekrav)
   - § 11-15 (husdyr)
   - § 11-16 (manuell slokking — brannslukkerkrav)
   - § 11-17 (tilrettelegging for brannvesen — adkomst,
     oppstillingsplass)

3. **Derivasjonsregler** — full YAML-tabell for hvordan
   `brannklasse` avledes fra `risikoklasse` + `etasjer` + `bra`
   (dette står i § 11-3).

4. **Struktur for tek17-11-8/-mappen** — dokumenter hva hver av
   filene a.md til q.md representerer (bokstavene tilsvarer
   sannsynligvis bokstav-ledd i veiledningen for § 11-8). Dette
   er viktig for at Lag 3 skal kunne laste rett fil.

5. **3 testscenarioer**:
   - Enebolig, `brukskategori=1`, `bra=180`, `etasjer=2` →
     forventet brannklasse, risikoklasse, og konkrete kravverdier
     for hver gjeldende §
   - Boligblokk, `brukskategori=1`, `bra=2000`, `etasjer=4`,
     `krav_om_heis=true` → samme
   - Sykehus, `brukskategori=4`, `bra=5000`, `etasjer=4` → samme

6. **Åpne spørsmål** — tabeller med formateringsproblemer,
   tvetydige verdier, uklare kryssreferanser.

### Viktig

- Bruk eksakte ProjectProfile-feltnavn (fra BRIEFING.md seksjon 2).
  Skriv `brannklasse` ikke BKL, `risikoklasse` ikke RK, osv.
- Hver tabellverdi skal ha en `kilde:` som peker til paragraf/ledd
  + filnavn fra pakken.
- Hvis du er usikker, flagg det — ikke gjett.
- Ikke bruk din generelle kunnskap om norske byggeregler. Alt skal
  hentes fra den uploadede pakken.

Start med kapitteloversikten, så gå systematisk gjennom paragrafene
i nummerrekkefølge.
```

---

## Prompt for Chat F — Kap 14 (Energi)

**Filer å laste opp:**
- `BRIEFING.md`
- `chat-f-kap14-energi.md`

**Prompt (lim inn etter upload):**

```
Du skal gjøre kvalitetssikring (QA) av TEK17 Kap 14 (Energi) for en
prosjekteringsassistent. Les BRIEFING.md først — den forklarer
hvorfor vi gjør dette, hvilken terminologi du skal bruke, og hva
QA-dokumentet skal inneholde.

Kapittelpakken (chat-f-kap14-energi.md) inneholder:
- Full lovtekst §§ 14-1 til 14-5 (5 paragrafer)
- DiBK-veiledning tek17-14-1.md til tek17-14-5.md

### Oppgaven

Produser en komplett QA-markdown-fil kalt `kap14-energi-qa.md` som
følger malen i BRIEFING.md (seksjon 4). Den skal dekke:

1. **Kapitteloversikt** — hva regulerer kap 14, hvilken akse styrer
   kravverdiene (her: `energikategori`, 13 kategorier).

2. **§ 14-1 (generelle krav)** — alle 6 ledd. Merk ledd 4 (lav
   innetemperatur-unntak), ledd 5 (kulturminne-unntak), ledd 6
   (EU-forordning 244/2012).

3. **§ 14-2 (energieffektivitet)** — kritisk viktig, mange ledd:
   - Ledd 1: Den fullstendige energirammetabellen for alle 13
     bygningskategorier (se BRIEFING seksjon 2). Ekstraher til YAML
     med nøkkel = `energikategori`-verdi (smaahus, boligblokk, …).
     NB: `smaahus` har formelen "100 + 1600/m² oppvarmet BRA".
     NB: sykehus, sykehjem og lett_industri har to verdier (normal
     og parentes-verdi for spesielle arealer).
   - Ledd 2: Alternativ compliance for boligbygning via "punktene
     1-9 i tabellen". Ekstraher HELE denne alternative tabellen.
   - Ledd 3: Flerfunksjonsbygninger med soner.
   - Ledd 4: NS 3031:2014 henvisning.
   - Ledd 5: Yrkesbygning-dobbeltberegning.
   - Ledd 6: Formålsdelte energimålere for boligblokker og
     yrkesbygninger.

4. **§ 14-3 (minimumsnivå)** — to komplette tabeller:
   - Tabell 1: Alle bygninger unntatt laftede (yttervegg, tak, gulv,
     vindu/dør, lekkasjetall)
   - Tabell 2: Boligbygning og fritidsbolig med laftede yttervegger
   - Ledd 2: Rørisolasjon

5. **§ 14-4 (energiforsyning)** — alle 4 ledd:
   - Ledd 1: Fossilt forbud (gjelder alltid)
   - Ledd 2: BRA > 1000 m² → energifleksibelt system (60%),
     lavtemperatur, felles varmesentral
   - Ledd 3: Unntak for småhus
   - Ledd 4: Skorsteinskrav i småhus + unntak

6. **§ 14-5 (unntak)** — alle 5 ledd. Disse er allerede implementert
   som porter i systemet, men du skal QA-verifisere verdiene:
   - Ledd 1: Frittstående bygning ≤ 70 m² → kun §§ 14-1, 14-3,
     14-4(1). ProjectProfile-felt: `er_frittstaende=true AND bra<=70`
   - Ledd 2: Fritidsbolig ≤ 70 m² → kap 14 ekskludert.
     ProjectProfile-felt: `er_fritidsbolig=true AND bra<=70`
   - Ledd 3: Fritidsbolig > 70 og ≤ 150 m² → kun §§ 14-1, 14-3,
     14-4(1). ProjectProfile-felt: `er_fritidsbolig=true AND bra<=150`
   - Ledd 4: Laftede yttervegger → § 14-2 ekskludert. Egen tabell
     "punktene 1-5" — ekstraher den.
   - Ledd 5: Fornybar elektrisitet (min. 20 kWh/m²) → +10 kWh/m²
     rammeøkning i § 14-2(1).

7. **2 testscenarioer**:
   - Småhus 180 m²: `energikategori=smaahus, bra=180, etasjer=2,
     er_fritidsbolig=false, er_frittstaende=false` → forventede
     kravverdier for hver gjeldende §
   - Kontorbygg 800 m²: `energikategori=kontorbygning, bra=800,
     etasjer=3, brukskategori=3` → samme

8. **Åpne spørsmål** — tvetydigheter i tabeller, uklare formler.

### Viktig

- Bruk de 13 `energikategori`-verdiene fra BRIEFING seksjon 2, ikke
  norske lovnavn direkte.
- Ekstraher NS 3031:2014-referanser som metadata, ikke som tabeller.
- Hver tabellverdi skal ha `kilde:`.
- Ikke bruk din generelle kunnskap om TEK17. Alt fra pakken.
```

---

## Prompt for Chat G — Kap 12 (Planløsning) + Kap 13 (Inneklima)

**Filer å laste opp:**
- `BRIEFING.md`
- `chat-g-kap12-13-uu-inneklima.md`

**Prompt (lim inn etter upload):**

```
Du skal gjøre kvalitetssikring (QA) av TEK17 Kap 12 (Planløsning og
bygningsdeler) og Kap 13 (Inneklima og helse) for en
prosjekteringsassistent. Les BRIEFING.md først — den forklarer
hvorfor vi gjør dette, hvilken terminologi du skal bruke, og hva
QA-dokumentet skal inneholde.

Kapittelpakken (chat-g-kap12-13-uu-inneklima.md) inneholder:
- Full lovtekst §§ 12-1 til 12-18 (18 paragrafer) og §§ 13-1 til
  13-16 (16 paragrafer)
- All DiBK-veiledning for begge kapitlene (inkludert undermapper
  som tek17-12-6/ og tek17-12-17/)

### Oppgaven

Produser en komplett QA-markdown-fil kalt `kap12-13-qa.md` med TO
hoveddeler (én per kapittel). Følg malen i BRIEFING.md seksjon 4.

---

#### Del 1: Kap 12 (Planløsning og bygningsdeler)

1. **Kapitteloversikt** — hva regulerer kap 12, hvilke
   ProjectProfile-felt styrer kravene (`krav_om_heis`,
   `offentlig_tilgjengelig`, `har_boenhet`, `etasjer`).

2. **Seksjon-for-seksjon for alle 18 paragrafer**. Mange §§ har
   UU-ledd som er betinget av `krav_om_heis` eller
   `offentlig_tilgjengelig`. For hver §, dokumenter:
   - Hvilke ledd gjelder alltid
   - Hvilke ledd er betinget (og av hvilket felt)
   - Konkrete målkrav i YAML (bredder, høyder, avstander, vinkler)

   Særlig viktige seksjoner med mange tallkrav:
   - § 12-3 (heis — hvem må ha heis)
   - § 12-4 (inngangsparti — terskler, dør-bredder, plassbehov)
   - § 12-5 (kommunikasjonsvei — korridorbredder, takhøyder)
   - § 12-6 (kommunikasjonsvei UU — detaljerte mål; undermappe)
   - § 12-7 (rom — arealkrav per romtype og funksjon)
   - § 12-8 (entré og garderobe)
   - § 12-9 (bad og toalett — rullestol-snuradius, fri plass)
   - § 12-10 (bod og oppbevaringsplass — arealkrav)
   - § 12-11 (balkong og terrasse — rekkverkshøyder)
   - § 12-13 (dør — bredder, terskler, betjeningshøyder)
   - § 12-14 (trapp — opptrinn, inntrinn, håndløperhøyde)
   - § 12-15 (leider)
   - § 12-16 (rampe — stigningsforhold, bredder)
   - § 12-17 (vindu og andre glassfelt; undermappe)
   - § 12-18 (skilt, styringspaneler, håndtak — monteringshøyder)

3. **Tilgjengelig boenhet-krav** — samle alle §§ og ledd som er
   spesifikke for "tilgjengelig boenhet" (§12-2 er primærkilden,
   men flere §§ har ledd knyttet til dette begrepet). Lag en
   oversikt som viser hvilke konkrete krav som utløses.

4. **3 testscenarioer**:
   - Enebolig, `brukskategori=1, bra=150, etasjer=1,
     krav_om_heis=false, offentlig_tilgjengelig=false` → hvilke
     §§/ledd gjelder
   - Boligblokk, `brukskategori=1, bra=2000, etasjer=4,
     krav_om_heis=true` → tilgjengelig boenhet-krav
   - Kontorbygg, `brukskategori=3, bra=800, etasjer=3,
     offentlig_tilgjengelig=true, krav_om_heis=true` → UU-krav

---

#### Del 2: Kap 13 (Inneklima og helse)

1. **Kapitteloversikt** — hva regulerer kap 13, hvilke felt styrer
   (primært `brukskategori` → bolig vs. publikum/arbeid, og
   romtype for Lag 3).

2. **Seksjon-for-seksjon for alle 16 paragrafer**:
   - § 13-1 (generelle krav inneklima)
   - § 13-2 (ventilasjon i boligbygning) — KOMPLETT tabell til YAML
     med krav per romtype: soverom (26 m³/h per sengeplass),
     boenhet gjennomsnitt (1.2 m³/h per m²), kjøkken-avtrekk
     (grunn/forsert), bad-avtrekk, toalett-avtrekk, vaskerom, osv.
   - § 13-3 (ventilasjon i publikum/arbeid) — KOMPLETT tabell til
     YAML med personbelastning per bygningstype (kontor 15 m²/pers,
     salgslokale 2 m²/pers, osv.) OG avtrekkskrav per romtype
     (bad/dusj, toalett, heissjakt, kjeller, garasje).
   - § 13-4 (termisk inneklima — temperaturområder per aktivitet)
   - § 13-5 (radon — ledd 1 krav, ledd 2-3 unntak, dokumenter
     hvilke bygningstyper/rom som er omfattet)
   - § 13-6 (lyd — lydklasse C per bygningstype, NS 8175:2012)
   - § 13-7 (dagslys — lux-nivåer / dagslysfaktor; ledd-for-ledd)
   - § 13-8 (utsyn — ledd 1 alltid, ledd 2 unntak)
   - § 13-9 (generelle krav fukt)
   - § 13-10 (fukt fra grunnen)
   - § 13-11 (nedbør)
   - § 13-12 (fukt fra inneluft)
   - § 13-13 (byggfukt)
   - § 13-14 (våtrom og rom med vanninstallasjoner — fall, drenering,
     dampsperre, membran)
   - § 13-15 (svømmebasseng)
   - § 13-16 (generelle krav til lys)

3. **Romtype-taksonomi** — Kap 13 krav avhenger av romtype. Lag en
   enhetlig liste over alle romtyper som er nevnt i kap 13 (soverom,
   kjøkken, bad, toalett, stue, vaskerom, kontor, møterom, …). Dette
   skal brukes både her og i et separat "romprogram"-system senere.
   Bruk snake_case engelske eller norske navn — vær konsistent.

4. **3 testscenarioer**:
   - Bolig med 3 soverom og 2 bad → samlet ventilasjonskrav
     beregnet fra tabellverdier (vis regnestykket)
   - Kontorbygg 800 m² åpent landskap (antatt 50 personer) →
     ventilasjonskrav per person
   - Skole med 10 klasserom á 30 elever → ventilasjonskrav per rom

---

### Felles for begge deler

- **Åpne spørsmål** til slutt: tvetydigheter, manglende tabeller,
  formateringsproblemer.

### Viktig

- Bruk eksakte ProjectProfile-feltnavn fra BRIEFING seksjon 2.
- Hver tabellverdi har `kilde:`.
- Vær konsistent med romtype-navngivning mellom kap 12 og kap 13.
- Dette er det lengste QA-dokumentet (34 paragrafer totalt). Ta deg
  tid, ikke hopp over ledd.
- Ikke bruk din generelle kunnskap om TEK17. Alt fra pakken.
```

---

## Etter at claude.ai er ferdig

Når du har fått et QA-dokument fra en claude.ai-sesjon:

1. Kopier hele teksten claude.ai produserte
2. Lagre den lokalt som én av:
   - `kap11-brann-qa.md`
   - `kap14-energi-qa.md`
   - `kap12-13-qa.md`
3. Last opp til GitHub på én av måtene beskrevet i README.md:
   - **Alternativ A:** GitHub web UI → "Add file" → "Create new file"
     i `tasks/qa-results/` på branchen `claude/review-building-code-chapters-qP1KI`
   - **Alternativ B:** Ny Claude Code-chat: lim inn innholdet og be
     meg committe det til riktig sti
   - **Alternativ C:** Lokalt git add/commit/push

Plasseringen skal være:

```
tasks/qa-results/
├── kap11-brann-qa.md
├── kap14-energi-qa.md
└── kap12-13-qa.md
```
