# Kap 11 - Brann: QA-dokument for Lag 3

## 1. Kapitteloversikt

### Hva regulerer kapittelet?

Kapittel 11 regulerer sikkerhet ved brann i byggverk. Det stiller krav til klassifisering (risikoklasse og brannklasse), bæreevne ved brann, brannspredning mellom byggverk, oppdeling i brannseksjoner og brannceller, materialer, tekniske installasjoner, rømning og redning, aktive brannsikringstiltak, manuell slokking og tilrettelegging for brannvesen.

### Relevante ProjectProfile-felt

- `brukskategori` - styrer `risikoklasse` via § 11-2
- `risikoklasse` (avledet) - hovedakse for rømningskrav, alarmkategori, fluktveilengder
- `brannklasse` (avledet) - hovedakse for brannmotstand, materialkrav
- `etasjer` - inngår i derivasjon av `brannklasse`
- `bra` - brukes for seksjoneringsgrenser og sprinklerkrav
- `bygningshoyde` - brukes for høye vs lave byggverk (9 m grense), og 23 m grense for brannmannsheis
- `har_kjeller` - egne krav til angrepsvei, bæreevne under kjeller
- `har_eksplosjonsfare` - § 11-5
- `har_husdyr` - § 11-15
- `har_sprinkler` - mange paragrafer gir lempede krav med sprinkler
- `har_heis` / `krav_om_heis` - utløser sprinklerkrav i risikoklasse 4 (§ 11-12)
- `offentlig_tilgjengelig` - evakueringsplan (§ 11-12 ledd 4)
- `boenheter` - branncellekrav per boenhet
- `er_fritidsbolig` - røykvarsler-unntak
- `er_frittstaende` - relevant for § 11-6 avstandskrav

### Hovedakse for kravverdier

`brannklasse` (1-4) + `risikoklasse` (1-6) er de to primæraksene. De fleste tabeller med preaksepterte ytelser er indeksert på en eller begge av disse.

---

## 2. Seksjon-for-seksjon analyse

### § 11-1: Sikkerhet ved brann

**Sammendrag:** Overordnet funksjonskrav. Stiller krav om tilfredsstillende sikkerhet ved brann for personer, materielle verdier og miljø/samfunn.

**Ledd 1:** Overordnet krav om tilfredsstillende brannsikkerhet for personer, materielle verdier og miljø.
**Ledd 2:** Tilfredsstillende mulighet for redning av personer og husdyr, og effektiv slokkeinnsats.
**Ledd 3:** Sannsynligheten for brannspredning til andre byggverk skal være liten.
**Ledd 4:** Byggverk der brann kan utgjøre stor fare for miljøet/samfunnet - krever at sannsynlighet for skade reduseres.

**ProjectProfile-felt som styrer:** Ingen spesifikke - gjelder alltid. Ledd 4 er relevant for brannklasse 4-byggverk.

**Kilde:** TEK17 § 11-1, `tek17-11-1.md`

**Tvetydigheter:** Ingen.

---

### § 11-2: Risikoklasser

**Sammendrag:** Plasserer byggverk i risikoklasser 1-6 basert på bruksformål og forutsetninger for rømning. Risikoklassene er grunnlaget for krav til rømning, varsling og aktive tiltak.

**Ledd (eneste):** Byggverk plasseres i risikoklasser etter tabell. Forskriftstabellen har fire kriterier: sporadisk personopphold, kjennskap til rømningsveier, overnatting, liten brannfare.

```yaml
§11-2_risikoklasse_kriterier:
  risikoklasse_1:
    sporadisk_personopphold: ja
    kjenner_romningsforhold: ja
    overnatting: nei
    liten_brannfare: ja
  risikoklasse_2:
    sporadisk_personopphold: ja_eller_nei
    kjenner_romningsforhold: ja
    overnatting: nei
    liten_brannfare: nei
  risikoklasse_3:
    sporadisk_personopphold: nei
    kjenner_romningsforhold: ja
    overnatting: nei
    liten_brannfare: ja
  risikoklasse_4:
    sporadisk_personopphold: nei
    kjenner_romningsforhold: ja
    overnatting: ja
    liten_brannfare: ja
  risikoklasse_5:
    sporadisk_personopphold: nei
    kjenner_romningsforhold: nei
    overnatting: nei
    liten_brannfare: ja
  risikoklasse_6:
    sporadisk_personopphold: nei
    kjenner_romningsforhold: nei
    overnatting: ja
    liten_brannfare: ja
  kilde: "TEK17 § 11-2, tek17-11-2.md"
```

```yaml
§11-2_virksomhet_til_risikoklasse:
  risikoklasse_1:
    - Arbeidsbrakke
    - Båtnaust
    - Carport
    - Flyhangar
    - Fryselager
    - "Garasje og parkeringshus med én etasje"
    - Sagbruk
    - Skur
    - Trelastopplag
  risikoklasse_2:
    - Brannstasjon uten døgnbemanning
    - Driftsbygning med husdyrrom
    - Industri
    - "Kantine beregnet for egne ansatte til og med 150 personer"
    - Kjemisk fabrikk og kjemikalielager
    - Kontor
    - Laboratorium
    - Lager
    - "Parkeringshus og garasje med to eller flere etasjer eller plan"
    - Parkeringskjeller og garasje under terreng
    - Sprengstoffindustri
    - Trafo eller fordelingsstasjon
  risikoklasse_3:
    - Barnehage
    - Skole
  risikoklasse_4:
    - Barnehjem
    - Bolig
    - Boligbrakke
    - Brannstasjon med døgnbemanning
    - "Fritidsbolig, inkl. selvbetjente hytter, campinghytter og campingenheter"
    - Internat
    - Studentbolig
  risikoklasse_5:
    - Forsamlingslokale
    - Idrettshall
    - "Kantine beregnet for utleie eller for mer enn 150 personer"
    - Kinolokale
    - Kirke
    - Kongressenter
    - Messelokale
    - Museum
    - Salgslokale
    - Teaterlokale
    - Trafikkterminal
    - "Tribuneanlegg for mer enn 150 personer"
  risikoklasse_6:
    - Arrestlokaler og fengsel
    - Asylmottak og transittmottak
    - "Bolig beregnet for personer med behov for heldøgns pleie og omsorg"
    - "Bolig spesielt tilrettelagt og beregnet for personer med funksjonsnedsettelse, inkl. alders- og seniorboliger"
    - Feriekoloni og leirskole
    - Overnattingssted og hotell
    - Pleieinstitusjon
    - Sykehus og sykehjem
    - Turisthytte og vandrerhjem
  kilde: "TEK17 § 11-2 Tabell 1, tek17-11-2.md"
```

**Mapping til `brukskategori`:**

```yaml
§11-2_brukskategori_til_risikoklasse:
  brukskategori_1:  # bolig
    risikoklasse: 4
  brukskategori_2:  # publikumsbygg - avhenger av type
    risikoklasse: 5  # typisk, men se virksomhetsliste
  brukskategori_3:  # arbeidsbygning
    risikoklasse: 2  # kontor, industri
  brukskategori_4:  # sykehus/sykehjem
    risikoklasse: 6
  brukskategori_5:  # driftsbygning
    risikoklasse: 2  # med husdyrrom
  brukskategori_6:  # undervisning
    risikoklasse: 3  # skole, barnehage
  kilde: "Avledet fra § 11-2 Tabell 1, tek17-11-2.md"
  tvetydighet: "brukskategori_2 (publikumsbygg) kan mappe til risikoklasse 5 eller 6, avhengig av om det er overnatting"
```

**Kilde:** TEK17 § 11-2, `tek17-11-2.md`

**Tvetydigheter:** Mappingen fra `brukskategori` til `risikoklasse` er ikke 1:1. Spesielt `brukskategori=2` (publikumsbygg) kan gi risikoklasse 5 (forsamlingslokale, salgslokale) eller risikoklasse 6 (overnattingssted, hotell). Systemet bør bruke virksomhetstype som tilleggsinformasjon.

---

### § 11-3: Brannklasser

**Sammendrag:** Plasserer byggverk i brannklasser 1-4 basert på konsekvens ved brann. Brannklassen bestemmes av risikoklasse og antall etasjer, med unntak.

**Ledd (eneste):** Forskriften definerer brannklasse 1 (liten konsekvens) til 4 (særlig stor).

```yaml
§11-3_brannklasse_derivasjon:
  # Hovedtabell: risikoklasse x etasjer -> brannklasse
  # Kolonner: 1 etasje, 2 etasjer, 3-4 etasjer, 5+ etasjer
  tabell:
    risikoklasse_1:
      etasjer_1: null   # ikke plassert i brannklasse
      etasjer_2: 1
      etasjer_3_4: 2
      etasjer_5_pluss: 2
    risikoklasse_2:
      etasjer_1: 1
      etasjer_2: 1
      etasjer_3_4: 2
      etasjer_5_pluss: 3
    risikoklasse_3:
      etasjer_1: 1
      etasjer_2: 1
      etasjer_3_4: 2
      etasjer_5_pluss: 3
    risikoklasse_4:
      etasjer_1: 1
      etasjer_2: 1
      etasjer_3_4: 2
      etasjer_5_pluss: 3
    risikoklasse_5:
      etasjer_1: 1
      etasjer_2: 2
      etasjer_3_4: 3
      etasjer_5_pluss: 3
    risikoklasse_6:
      etasjer_1: 1
      etasjer_2: 2
      etasjer_3_4: 2
      etasjer_5_pluss: 3
  unntak:
    - beskrivelse: "Boligbygning risikoklasse 4, 3 etasjer, direkte utgang til terreng fra hver boenhet"
      resultat: 1
    - beskrivelse: "Forsamlings-/salgslokale, maks 2 etasjer, bruttoareal under 800 m2/etasje"
      resultat: 1
    - beskrivelse: "Overnattingsbygning, maks 2 etasjer, bruttoareal under 300 m2/etasje"
      resultat: 1
    - beskrivelse: "Boligbygning risikoklasse 6, 2 etasjer"
      resultat: 1
    - beskrivelse: "Særlig stor konsekvens for liv/helse/miljø/samfunn"
      resultat: 4
      note: "Ingen preaksepterte ytelser for brannklasse 4"
  kilde: "TEK17 § 11-3 Tabell 1, tek17-11-3.md"
```

**ProjectProfile-felt som styrer:** `risikoklasse` + `etasjer`

**Kilde:** TEK17 § 11-3, `tek17-11-3.md`

**Tvetydigheter:** For risikoklasse 1, 1 etasje gis det ingen brannklasse. Veiledningen sier at det da heller ikke gis preaksepterte ytelser, men byggverket må likevel ha tilfredsstillende rømningsforhold.

---

### § 11-4: Bæreevne og stabilitet

**Sammendrag:** Stiller krav til bærende konstruksjoners brannmotstand. Kravverdiene er R-klasser avhengig av brannklasse.

**Ledd 1:** Overordnet krav om tilfredsstillende bæreevne og stabilitet.
**Ledd 2:** Termisk påkjenning fra forventet brannenergi og brannforløp skal medregnes.
**Ledd 3:** Brannklasse 1 og 2: bæreevne i nødvendig tid for rømning og redning.
**Ledd 4:** Brannklasse 3 og 4: bærende hovedsystem gjennom fullstendig brannforløp.
**Ledd 5:** Sekundære konstruksjoner: nødvendig tid for rømning og redning.

```yaml
§11-4_baereevne:
  tabell_1:
    # Bærende bygningsdelers brannmotstand per brannklasse
    baerende_hovedsystem:
      brannklasse_1: "R 30"
      brannklasse_2: "R 60"
      brannklasse_3: "R 90 A2-s1,d0"
    sekundaere_baerende_og_etasjeskillere:
      brannklasse_1: "R 30"
      brannklasse_2: "R 60"
      brannklasse_3: "R 60 A2-s1,d0"
    trappeloep:
      brannklasse_1: "R 30"
      brannklasse_2: "R 30 A2-s1,d0"
      brannklasse_3: null  # ikke angitt i Tabell 1 - flagget som tvetydighet
    baerende_under_oeverste_kjeller:
      brannklasse_1: "R 60 A2-s1,d0"
      brannklasse_2: "R 90 A2-s1,d0"
      brannklasse_3: "R 120 A2-s1,d0"
    utvendig_trappeloep_beskyttet:
      brannklasse_1: "R 30 eller A2-s1,d0"
      brannklasse_2: "A2-s1,d0"
      brannklasse_3: "A2-s1,d0"
  unntak_ledd3:
    - "Byggverk 1 etasje risikoklasse 2, 3, 5: R 15"
    - "Brannklasse 1 risikoklasse 4: R 15"
    - "1 etasje risikoklasse 2, A2-s1,d0 bærekonstruksjon: ingen spesifisert R"
    - "Takkonstruksjon uten betydning for stabilitet, skilt med branncellebegr. bygningsdel: ingen spesifisert R"
    - "Brannklasse 3, maks 8 etasjer: etasjeskillere kan ha R 60 A2-s1,d0"
  kilde: "TEK17 § 11-4 Tabell 1, tek17-11-4.md"
```

**ProjectProfile-felt:** `brannklasse`, `etasjer`, `har_kjeller`

**Kilde:** TEK17 § 11-4, `tek17-11-4.md`

**Tvetydigheter:** Tabell 1 viser ikke trappeløp for brannklasse 3 eksplisitt som egen rad. Verdien "R 30 A2-s1,d0" brukes for brannklasse 2, og det antas at brannklasse 3 har minst samme.

---

### § 11-5: Sikkerhet ved eksplosjon

**Sammendrag:** Byggverk med eksplosjonsfare skal ha avlastningsflater. Funksjons-krav, styrt av `har_eksplosjonsfare`.

**Ledd (eneste):** Krav om avlastningsflater for å opprettholde personsikkerhet og bæreevne.

**Preaksepterte ytelser:**
- Rom med eksplosjonsfare: egen branncelle
- Minst en trykkavlastningsflate
- Avlastet trykk i sikker retning
- Ikke i takflater med mindre snølast ikke er til hinder

**ProjectProfile-felt:** `har_eksplosjonsfare`

**Kilde:** TEK17 § 11-5, `tek17-11-5.md`

**Tvetydigheter:** Ingen.

---

### § 11-6: Tiltak mot brannspredning mellom byggverk

**Sammendrag:** Avstandskrav og krav til brannvegger mellom byggverk. 7 ledd med spesifikke krav basert på bygningshøyde og avstand.

**Ledd 1:** Formålsbeskrivelse - forebygge brannspredning.
**Ledd 2:** Lave byggverk (gesims/mønehøyde inntil 9,0 m): min 8,0 m avstand, eller branncellbegrensende tiltak.
**Ledd 3:** Lave byggverk med avstand under 8,0 m: bruttoareal begrenses iht § 11-7 Tabell 1, eller brannvegg.
**Ledd 4:** Høye byggverk (over 9,0 m): min 8,0 m avstand eller brannvegg.
**Ledd 5:** Brannvegg-krav - brannmotstand avhengig av spesifikk brannenergi.
**Ledd 6:** Byggverk med særlig stor brannspredningsfare.
**Ledd 7:** Campingplasser - spesialregler.

```yaml
§11-6_avstand:
  lave_byggverk:  # gesims/moenehoeyde <= 9.0 m
    minimum_avstand_m: 8.0
    alternativ: "branncellebegrensende bygningsdel(er)"
    unntak_risikoklasse_1_under_50m2: "kan plasseres naermere, men < 2.0 m krever brannskille"
  hoeye_byggverk:  # gesims/moenehoeyde > 9.0 m
    minimum_avstand_m: 8.0
    alternativ: "brannvegg"
  kilde: "TEK17 § 11-6(2)-(4), tek17-11-6/ledd2.md, ledd4.md"

§11-6_brannvegg_motstand:
  # Avhengig av spesifikk brannenergi
  tabell:
    inntil_400_MJ_m2: "REI 120-M A2-s1,d0"
    400_til_600_MJ_m2: "REI 180-M A2-s1,d0"
    600_til_800_MJ_m2: "REI 240-M A2-s1,d0"
  tilleggskrav:
    - "Må føres min 0.5 m over høyeste tak (unntak: tak EI 60 A2-s1,d0)"
    - "Må stå selv om byggverket på en side raser"
    - "Hele brannveggen i A2-s1,d0 materialer"
  kilde: "TEK17 § 11-6(5) Tabell 1, tek17-11-6/ledd5.md"

§11-6_campingplass:
  avstand_mellom_campingenheter_m: 4.0
  maks_areal_campingenhet_m2: 75
  maks_hoeyde_campingenhet_m: 4.0
  parsell_maks_grunnareal_m2: 1200
  branngate_bredde_m: 8.0
  kilde: "TEK17 § 11-6(7), tek17-11-6/ledd7.md"
```

**ProjectProfile-felt:** `bygningshoyde`, `er_frittstaende`, `bra`

**Kilde:** TEK17 § 11-6, `tek17-11-6/`

**Tvetydigheter:** Ingen.

---

### § 11-7: Brannseksjoner

**Sammendrag:** Krav til oppdeling i brannseksjoner og krav til seksjoneringsvegger. Seksjonsstørrelse avhenger av brannenergi og aktive tiltak.

**Ledd 1:** Byggverk skal deles i brannseksjoner.
**Ledd 2:** Seksjoneringsvegg skal begrense brann til seksjonen der den startet.
**Ledd 3:** Brannskiller mellom ulike brannklasser: høyeste brannklasse gjelder.

```yaml
§11-7_seksjonsstoerrelse:
  # Største bruttoareal per etasje uten seksjonering
  tabell_1:
    over_400_MJ_m2:
      normalt_m2: 800
      med_brannalarmanlegg_m2: 1200
      med_sprinkleranlegg_m2: 5000
      med_roeykventilasjon: "Uegnet"
    50_til_400_MJ_m2:
      normalt_m2: 1200
      med_brannalarmanlegg_m2: 1800
      med_sprinkleranlegg_m2: 10000
      med_roeykventilasjon_m2: 4000
    under_50_MJ_m2:
      normalt_m2: 1800
      med_brannalarmanlegg_m2: 2700
      med_sprinkleranlegg: "Ubegrenset"
      med_roeykventilasjon_m2: 10000
  spesialkrav:
    - "Risikoklasse 6 sykehus/sykehjem: minst 2 vertikale brannseksjoner"
    - "Barnehager uten seksjonering: maks 600 m2"
  kilde: "TEK17 § 11-7 Tabell 1, tek17-11-7.md"

§11-7_seksjoneringsvegg_motstand:
  tabell_2:
    brannklasse_1:
      under_400_MJ_m2: "REI 90-M A2-s1,d0"
      400_til_600_MJ_m2: "REI 120-M A2-s1,d0"
      600_til_800_MJ_m2: "REI 180-M A2-s1,d0"
    brannklasse_2_og_3:
      under_400_MJ_m2: "REI 120-M A2-s1,d0"
      400_til_600_MJ_m2: "REI 180-M A2-s1,d0"
      600_til_800_MJ_m2: "REI 240-M A2-s1,d0"
  tilleggskrav:
    - "Min 0.5 m over tak (unntak: tak EI 60 A2-s1,d0)"
    - "Hele veggen i A2-s1,d0"
    - "Innvendig hjorne: 8.0 m forbi hjornet, eller 5.0 m i begge fasader"
  kilde: "TEK17 § 11-7 Tabell 2, tek17-11-7.md"
```

**ProjectProfile-felt:** `brannklasse`, `bra`, `har_sprinkler`, `brukskategori` (for sykehus-krav)

**Kilde:** TEK17 § 11-7, `tek17-11-7.md`

**Tvetydigheter:** Spesifikk brannenergi (MJ/m2) er ikke et ProjectProfile-felt. Systemet trenger en måte å estimere dette basert på virksomhetstype.

---

### § 11-8: Brannceller

**Sammendrag:** Den mest omfattende paragrafen. Stiller krav til oppdeling i brannceller, brannmotstand for branncellebegrensende konstruksjoner, dører, vinduer, sjakter, trapperom, røykkontroll og spesialrom. Veiledningen har 21 underfiler (a-q + intro, ledd1, ledd2).

**Ledd 1:** Byggverk skal deles opp i hensiktsmessige brannceller.
**Ledd 2:** Brannceller skal forhindre brann/røykspredning i nødvendig tid for rømning.

#### Struktur for tek17-11-8/-mappen

| Fil | Innhold |
|---|---|
| `intro.md` | Generell intro om bruttoareal |
| `ledd1.md` | Lovtekst ledd 1 + liste over hva som skal være egne brannceller |
| `ledd2.md` | Lovtekst ledd 2 |
| `a.md` | A. Generelt - sprinklerstandard, randsoner |
| `b.md` | B. Branncellebegrensende vegg og etasjeskiller - Tabell 1 |
| `c.md` | C. Dør og luke i branncellbegr. bygningsdel - Tabell 2 |
| `d.md` | D. Vindu i branncellebegr. bygningsdel |
| `e.md` | E. Heissjakt og installasjonssjakt |
| `f.md` | F. Trapperom (Tr 1, Tr 2, Tr 3) |
| `g.md` | G. Røykkontroll |
| `h.md` | H. Utvendig brannspredning mellom plan |
| `i.md` | I. Horisontal brannspredning via vinduer - Tabell 3 |
| `j.md` | J. Brannspredning via kaldt loft |
| `k.md` | K. Brannceller over flere plan |
| `l.md` | L. Brannskille mellom garasje og annet byggverk |
| `m.md` | M. Garasje i byggverk for annet formål |
| `n.md` | N. Rom som forbinder garasje og annet |
| `o.md` | O. Brannsluse |
| `p.md` | P. Rom for lagring av brensel - Tabell 4 |
| `q.md` | Q. Husdyrrom |

```yaml
§11-8_branncellebegrensende_motstand:
  tabell_1:
    generelt:
      brannklasse_1: "EI 30"
      brannklasse_2: "EI 60"
      brannklasse_3: "EI 60 A2-s1,d0"
    trapperom_heissjakt_installasjonssjakt:
      brannklasse_1: "EI 30"
      brannklasse_2: "EI 60"
      brannklasse_3: "EI 60 A2-s1,d0"
    heismaskinrom:
      brannklasse_1: "EI 60"
      brannklasse_2: "EI 60"
      brannklasse_3: "EI 60 A2-s1,d0"
    fyrrom_fast_brensel:
      brannklasse_1: "EI 60"
      brannklasse_2: "EI 60"
      brannklasse_3: "EI 60 A2-s1,d0"
    fyrrom_flytende_gass_under_50kW:
      brannklasse_1: "K210 A2-s1,d0"
      brannklasse_2: "K210 A2-s1,d0"
      brannklasse_3: "K210 A2-s1,d0"
    fyrrom_flytende_gass_50_100kW:
      brannklasse_1: "EI 30"
      brannklasse_2: "EI 60"
      brannklasse_3: "EI 60 A2-s1,d0"
    fyrrom_flytende_gass_over_100kW:
      brannklasse_1: "EI 60 A2-s1,d0"
      brannklasse_2: "EI 60 A2-s1,d0"
      brannklasse_3: "EI 60 A2-s1,d0"
  kilde: "TEK17 § 11-8 Tabell 1, tek17-11-8/b.md"

§11-8_doer_romnningsvei:
  tabell_2:
    branncelle_til_trapperom_Tr1:
      brannklasse_1: "EI2 30-CSa"
      brannklasse_2_og_3: "EI2 30-CSa"
    korridor_til_trapperom_Tr2:
      brannklasse_1: "E 30-CSa"
      brannklasse_2_og_3: "E 30-CSa"
    mellomliggende_rom_til_trapperom_Tr3:
      brannklasse_2_og_3: "EI2 60-CSa"
    garasje_til_brannsluse:
      brannklasse_1: "EI2 60-CSa"
      brannklasse_2_og_3: "EI2 60-CSa"
    branncelle_til_korridor:
      brannklasse_1: "EI2 30-Sa"
      brannklasse_2_og_3: "EI2 30-Sa"
    korridor_til_det_fri_med_Tr3:
      brannklasse_1: "EI2 30-Sa"
  kilde: "TEK17 § 11-8 Tabell 2, tek17-11-8/c.md"

§11-8_vinduer_horisontal_brannspredning:
  tabell_3:
    motstaaende_parallelle_brannklasse_1:
      L_under_3m: "Ett vindu EI 30 eller begge EI 15"
      L_3_til_6m: "Ett vindu E 30 eller begge EI 15"
      L_over_6m: "Uspesifisert"
    motstaaende_parallelle_brannklasse_2_og_3:
      L_under_3m: "Ett vindu EI 60 eller begge EI 30"
      L_3_til_6m: "Ett vindu E 60 eller begge E 30"
      L_over_6m: "Uspesifisert"
    innvendige_hjorner_brannklasse_1:
      L_under_2m: "Ett vindu EI 30 eller begge EI 15"
      L_2_til_4m: "Ett vindu E 30 eller begge EI 15"
      L_over_4m: "Uspesifisert"
    innvendige_hjorner_brannklasse_2_og_3:
      L_under_2m: "Ett vindu EI 60 eller begge EI 30"
      L_2_til_4m: "Ett vindu E 60 eller begge E 30"
      L_over_4m: "Uspesifisert"
  unntak_sprinkler: "Med sprinkler: vinduer uten spesifisert brannmotstand (unntak: mot romningsvei)"
  kilde: "TEK17 § 11-8 Tabell 3, tek17-11-8/i.md"

§11-8_brannceller_som_skal_vaere_egne:
  liste:
    - Romningsvei
    - Trapperom (selv om ikke romningsvei)
    - Hvert sykerom (sykehus/pleieinstitusjoner)
    - Hvert gjesterom (overnattingsbygg)
    - Hvert forsamlingslokale
    - Hvert salgslokale
    - Boenhet
    - Barnehageavdeling
    - Undervisningsrom med birom
    - Selvstendig kontorbruksenhet
    - Storkjokken
    - "Garasje (unntak: <= 50 m2 i enebolig)"
    - "Rom som forbinder garasje og andre rom (unntak: <= 50 m2 i enebolig)"
    - "Store hulrom (maks 400 m2)"
    - "Hulrom over nedforet himling i romningsvei (> 50 MJ/loepemeter kabler)"
    - Tekniske rom som betjener flere brannceller
    - Tavlerom ved romningsvei
    - Kulvert
    - Heissjakter og installasjonssjakter
    - Husdyrrom
  kilde: "TEK17 § 11-8(1), tek17-11-8/ledd1.md"

§11-8_garasje_brannskille:
  # Mellom garasje og annet byggverk (l.md)
  garasje_inntil_50m2_samme_bruksenhet: "Ingen brannskille kreves"
  garasje_inntil_50m2_annen_bruksenhet: "Min 2.0 m eller EI 30"
  garasje_50_til_400m2: "Min 8.0 m eller EI 60"
  garasje_over_400m2: "Min 8.0 m eller EI 90 A2-s1,d0"
  # Garasje i byggverk for annet formaal (m.md)
  garasje_i_byggverk_inntil_50m2_samme: "Tett mot eksos (vindsperre + dampsperre)"
  garasje_i_byggverk_inntil_50m2_annen: "EI 30"
  garasje_i_byggverk_50_til_400m2: "EI 60"
  garasje_i_byggverk_over_400m2: "EI 90 A2-s1,d0"
  kilde: "tek17-11-8/l.md og m.md"

§11-8_trapperom:
  Tr1:
    beskrivelse: "Dor direkte fra trapperom til bruksenhet"
    vegger: "Tabell 1 (EI 30 / EI 60 / EI 60 A2-s1,d0)"
    doer: "EI2 30-CSa"
  Tr2:
    beskrivelse: "Mellomliggende rom (korridor) mellom trapperom og branncelle"
    vegger: "Tabell 1"
    doer_korridor_trapperom: "E 30-CSa"
    note: "Kan gaa til kjeller med brannsluse"
  Tr3:
    beskrivelse: "Mellomliggende rom (egen branncelle) mellom trapperom og bruksenhet"
    vegger: "EI 60 A2-s1,d0"
    doer_branncelle_mellomrom: "EI2 30-Sa"
    doer_mellomrom_trapperom: "EI2 60-CSa"
    note: "Kan IKKE ha forbindelse til kjeller"
  kilde: "tek17-11-8/f.md"

§11-8_roeykkontroll:
  trapperom_mer_enn_2_etasjer: "Romningsvei-trapperom maa roeykventileres"
  Tr1_Tr2_inntil_8_etasjer: "Luke/vindu min 1.0 m2 oeverst, manuell bryter fra inngangsplanet"
  Tr2_mellomrom: "Mekanisk balansert ventilasjon"
  Tr3_mer_enn_8_etasjer: "Mellomliggende rom aapent mot det fri, eller trykksetting av trapperom"
  kilde: "tek17-11-8/g.md"

§11-8_husdyrrom:
  under_300m2: "EI 30"
  over_300m2: "EI 60"
  kilde: "tek17-11-8/q.md"

§11-8_brannsluse:
  vegger: "EI 60 A2-s1,d0"
  doerer: "EI2 60-CSa"
  krav: "Kan passeres uten aa aapne mer enn en door om gangen"
  ventilasjon: "Ikke via aapninger til rom som betjenes"
  kilde: "tek17-11-8/o.md"
```

**ProjectProfile-felt:** `brannklasse`, `risikoklasse`, `har_sprinkler`, `har_husdyr`, `har_heis`, `etasjer`

**Kilde:** TEK17 § 11-8, `tek17-11-8/`

**Tvetydigheter:** Tabell 4 (brensellagring, p.md) har kompleks formatering som er vanskelig å ekstrahere maskinlesbart. Den er ekstraheert delvis i YAML over.

---

### § 11-9: Materialer og produkters egenskaper ved brann

**Sammendrag:** Krav til overflater, kledninger, isolasjon og taktekning. Veiledningen har 6 underfiler (a-f + intro, ledd1, ledd2).

**Ledd 1:** Liten sannsynlighet for brannoppståelse, utvikling og spredning.
**Ledd 2:** Materialer skal ikke gi uakseptable bidrag til brannutvikling.

```yaml
§11-9_overflater_risikoklasse_1_5:
  tabell_1A:
    ikke_romningsvei:
      vegg_himling_inntil_200m2:
        brannklasse_1: "D-s2,d0"
        brannklasse_2: "D-s2,d0"
        brannklasse_3: "D-s2,d0"
      vegg_himling_over_200m2:
        brannklasse_1: "D-s2,d0"
        brannklasse_2: "B-s1,d0"
        brannklasse_3: "B-s1,d0"
      sjakter_hulrom:
        brannklasse_1: "B-s1,d0"
        brannklasse_2: "B-s1,d0"
        brannklasse_3: "B-s1,d0"
    romningsvei:
      vegg_himling:
        brannklasse_1: "B-s1,d0"
        brannklasse_2: "B-s1,d0"
        brannklasse_3: "B-s1,d0"
      gulv:
        brannklasse_1: "Dfl-s1"
        brannklasse_2: "Dfl-s1"
        brannklasse_3: "Dfl-s1"
    utvendig:
      ytterkledning:
        brannklasse_1: "D-s3,d0"
        brannklasse_2: "B-s3,d0"
        brannklasse_3: "B-s3,d0"
    kledninger:
      branncelle_inntil_200m2:
        brannklasse_1: "K210 D-s2,d0"
        brannklasse_2: "K210 D-s2,d0"
        brannklasse_3: "K210 D-s2,d0"
      branncelle_over_200m2:
        brannklasse_1: "K210 D-s2,d0"
        brannklasse_2: "K210 B-s1,d0"
        brannklasse_3: "K210 B-s1,d0"
      romningsvei:
        brannklasse_1: "K210 B-s1,d0"
        brannklasse_2: "K210 A2-s1,d0"
        brannklasse_3: "K210 A2-s1,d0"
      sjakter_hulrom:
        brannklasse_1: "K210 B-s1,d0"
        brannklasse_2: "K210 A2-s1,d0"
        brannklasse_3: "K210 A2-s1,d0"
  kilde: "TEK17 § 11-9 Tabell 1A, tek17-11-9/b.md"

§11-9_overflater_risikoklasse_6:
  tabell_1B:
    ikke_romningsvei:
      vegg_himling_sjakter_hulrom:
        brannklasse_1: "B-s1,d0"
        brannklasse_2: "B-s1,d0"
        brannklasse_3: "B-s1,d0"
      gulv:
        brannklasse_1: "Dfl-s1"
        brannklasse_2: "Dfl-s1"
        brannklasse_3: "Dfl-s1"
    romningsvei:
      vegg_himling:
        brannklasse_1: "B-s1,d0"
        brannklasse_2: "B-s1,d0"
        brannklasse_3: "B-s1,d0"
      gulv:
        brannklasse_1: "Dfl-s1"
        brannklasse_2: "Dfl-s1"
        brannklasse_3: "Dfl-s1"
    utvendig:
      ytterkledning:
        brannklasse_1: "D-s3,d0"
        brannklasse_2: "B-s3,d0"
        brannklasse_3: "B-s3,d0"
    kledninger:
      brannceller:
        brannklasse_1: "K210 B-s1,d0"
        brannklasse_2: "K210 B-s1,d0"
        brannklasse_3: "K210 B-s1,d0"
      romningsvei:
        brannklasse_1: "K210 A2-s1,d0"
        brannklasse_2: "K210 A2-s1,d0"
        brannklasse_3: "K210 A2-s1,d0"
      sjakter_hulrom:
        brannklasse_1: "K210 A2-s1,d0"
        brannklasse_2: "K210 A2-s1,d0"
        brannklasse_3: "K210 A2-s1,d0"
  kilde: "TEK17 § 11-9 Tabell 1B, tek17-11-9/b.md"

§11-9_taktekning:
  generelt: "BROOF(t2)"
  smaahus_over_8m_avstand: "Uklassifisert tillatt"
  ett_sjikts_duk_folie: "B-s3,d0"
  kilde: "tek17-11-9/f.md"
```

**ProjectProfile-felt:** `brannklasse`, `risikoklasse` (risikoklasse 6 har strengere krav)

**Kilde:** TEK17 § 11-9, `tek17-11-9/`

**Tvetydigheter:** Ingen.

---

### § 11-10: Tekniske installasjoner

**Sammendrag:** Krav til at tekniske installasjoner ikke øker brannfaren, og at installasjoner med brannfunksjon opprettholdes. Detaljerte krav til ventilasjonskanaler, rør, isolasjon, elektriske installasjoner.

**Ledd 1:** Installasjoner skal ikke øke brannfare vesentlig.
**Ledd 2:** Installasjoner med brannfunksjon skal opprettholdes i nødvendig tid.

Nøkkelkrav fra veiledningen:
- Ventilasjonskanaler: A2-s1,d0 materiale, fettfilter på komfyravtrekk
- Avtrekk fra storkjøkken: EI 30 A2-s1,d0
- Avtrekk fra kjøkken i boenhet: EI 15 A2-s1,d0 (ikke i sjakt)
- Småhus: A2-s1,d0 kanal, eller klasse E kanal + spiralfalset aluminium
- Kanal gjennom seksjoneringsvegg: brannspjeld med min. samme brannmotstand
- Plastrør inntil 32 mm: kan gjennom mur/støp EI 90 og lettvegger EI 60 med tettemasse
- Støpejernrør inntil 110 mm: kan gjennom mur/støp EI 60, min 180 mm tykkelse, 250 mm til brennbart
- Strømforsyning til branninstallasjoner: min 30 min (brannklasse 1), 60 min (brannklasse 2 og 3)

```yaml
§11-10_gjennomfoeringer:
  plastroer:
    maks_diameter_mm: 32
    mur_stoep_maks_brannmotstand: "EI 90 A2-s1,d0"
    lettvegg_maks_brannmotstand: "EI 60 A2-s1,d0"
    krav: "Tettemasse klassifisert for bruken, samme brannmotstand som konstruksjonen"
  stoepejernroer:
    maks_diameter_mm: 110
    mur_stoep_maks_brannmotstand: "EI 60 A2-s1,d0"
    mur_stoep_min_tykkelse_mm: 180
    avstand_til_brennbart_mm: 250
    krav: "Tettemasse eller omstoepes"
  stroemforsyning_branninstallasjoner:
    brannklasse_1_min_minutter: 30
    brannklasse_2_og_3_min_minutter: 60
    alternativ:
      - "Beskyttelse med sprinkleranlegg"
      - "Kabler i innstoepte roer med overdekning min 30 mm"
      - "Kabler som beholder funksjon i angitt tid"
  ventilasjonskanaler:
    generelt: "A2-s1,d0 hele tverrsnittet"
    avtrekk_storkjoekken: "EI 30 A2-s1,d0"
    avtrekk_kjoekken_boenhet_ikke_sjakt: "EI 15 A2-s1,d0"
    smaahus_alternativ: "Klasse E kanal eller spiralfalset aluminium"
    kanal_gjennom_seksjoneringsvegg: "Brannspjeld med min. samme brannmotstand"
  kilde: "TEK17 § 11-10, tek17-11-10.md"
```

**ProjectProfile-felt:** `brannklasse`

**Kilde:** TEK17 § 11-10, `tek17-11-10.md`

**Tvetydigheter:** Ingen.

---

### § 11-11: Generelle krav om rømning og redning

**Sammendrag:** Overordnede krav til rømning. 6 ledd med funksjonskrav. De spesifikke ytelsene er i §§ 11-12 til 11-14.

**Ledd 1:** Rask og sikker rømning, hensyn til funksjonsnedsettelse.
**Ledd 2:** Tilgjengelig rømningstid > nødvendig rømningstid + sikkerhetsmargin.
**Ledd 3:** Brannceller: varsling, rømning, redning raskt og effektivt. Preaksepterte ytelser: oversiktlig, min 1.16 m gangpassasje i forsamlingslokaler, 0.40 m mellom stolrygg og sete, min 0.86 m mellom reoler.
**Ledd 4:** Fluktvei oversiktlig. Maks avstand fra oppholdssted til utgang: se § 11-13 Tabell 1.
**Ledd 5:** Ingen kritiske forhold i branncelle/rømningsvei under rømningstiden.
**Ledd 6:** Skilt/merking av rømningsveier og sikkerhetsutstyr.

**ProjectProfile-felt:** `risikoklasse`

**Kilde:** TEK17 § 11-11, `tek17-11-11.md`

**Tvetydigheter:** Ingen.

---

### § 11-12: Tiltak for å påvirke rømnings- og redningstider

**Sammendrag:** Aktive tiltak: sprinkler, brannalarm, ledesystem, evakueringsplaner, merking.

**Ledd 1:** Sprinklerkrav.
- Risikoklasse 4 med krav om heis: automatisk brannslokkeanlegg (§ 11-12(1)a)
- Risikoklasse 6: automatisk brannslokkeanlegg (§ 11-12(1)b)
- Alternativt tiltak med dokumentert likeverdig sikkerhet (§ 11-12(1)c)

**Ledd 2:** Brannalarmanlegg.

```yaml
§11-12_brannalarmkategori:
  tabell_3:
    risikoklasse_2:
      etasjer_1: 1
      etasjer_2_pluss: 2
    risikoklasse_3:
      etasjer_1: 1
      etasjer_2_pluss: 2
    risikoklasse_4:
      etasjer_1: 1
      etasjer_2_pluss: 2
    risikoklasse_5:
      etasjer_1: 2
      etasjer_2_pluss: 2
    risikoklasse_6:
      etasjer_1_pluss: 2
  definisjoner:
    kategori_1: "Optiske roeykdetektorer i romningsveier og fellesarealer"
    kategori_2: "Heldekkende brannalarmanlegg med optiske roeykdetektorer i alle omraader"
  kilde: "TEK17 § 11-12 Tabell 3, tek17-11-12/ledd2-a.md"

§11-12_roeykvarsler_unntak:
  # I stedet for brannalarmanlegg
  tillatt_for:
    - "Industri/lager risikoklasse 2, bruttoareal <= 1200 m2, enkle romningsforhold"
    - "Kontor risikoklasse 2, bruttoareal <= 1200 m2, enkle romningsforhold"
    - "Eneboliger, to-firemannsboliger, rekkehus, kjedehus, fritidsbolig med 1 boenhet i risikoklasse 4"
    - "Risikoklasse 5, bruttoareal <= 600 m2, romningsveier direkte til terreng"
  bolig_krav:
    - "Dekke kjokken, stue, sone utenfor soverom, tekniske rom"
    - "Min 1 per etasje"
    - "Min 60 dB i oppholdsrom/soverom med lukkede doerer"
    - "Stroemtilkoblet med batteribackup"
    - "Seriekoblet i branncelle med flere varslere"
  kilde: "tek17-11-12/ledd2-b.md"

§11-12_sprinklerkrav:
  risikoklasse_4_med_heiskrav: true
  risikoklasse_6: true
  flerflanskrav:
    - "Branncelle med aapen forbindelse over flere plan, samlet bruttoareal > 800 m2"
    - "Areal med aapen forbindelse mot overbygd gaard"
  parkeringshus_garasje: "bruttoareal > 1200 m2: brannalarm eller sprinkler"
  kilde: "tek17-11-12/ledd1.md, ledd1-a.md, ledd1-b.md"
```

**Ledd 3:** Ledesystem.
- Store byggverk, mange personer, risikoklasse 5 og 6: ledesystem
- Store boligbygninger med flere boenheter i mer enn 2 etasjer: ledesystem
- Kontorkontorlandskap, skoler med store baser, offentlig tilgjengelig under terreng: ledesystem
- Brannklasse 1: min 30 min funksjonstid
- Brannklasse 2 og 3: min 60 min funksjonstid

**Ledd 4:** Evakueringsplaner for risikoklasse 5 og 6, publikumsbyggverk og arbeidsbygninger.

**Ledd 5:** Merking av branntekniske installasjoner.

**ProjectProfile-felt:** `risikoklasse`, `krav_om_heis`, `har_sprinkler`, `etasjer`, `bra`, `offentlig_tilgjengelig`

**Kilde:** TEK17 § 11-12, `tek17-11-12/`

**Tvetydigheter:** Ingen.

---

### § 11-13: Utgang fra branncelle

**Sammendrag:** Krav til antall utganger, trapperomtyper, fluktveielengde og persontall for dimensjonering.

**Ledd 1:** Min en utgang til sikkert sted, eller to uavhengige rømningsveier, eller en rømningsvei med to retninger.

```yaml
§11-13_fluktveilengde:
  tabell_1:
    risikoklasse_1_og_2:
      maks_avstand_m: 50
    risikoklasse_3_og_5:
      maks_avstand_m: 30
    risikoklasse_6:
      maks_avstand_m: 25
  note: "Risikoklasse 4 er ikke oppgitt i tabellen"
  kilde: "TEK17 § 11-13 Tabell 1, tek17-11-13/ledd1.md"

§11-13_trapperom:
  tabell_2:
    # Minst to trapperom av angitt type
    risikoklasse_1:
      inntil_8_etasjer: "Tr 1"
      over_8_etasjer: "Tr 3"
    risikoklasse_2:
      inntil_8_etasjer: "Tr 1"
      over_8_etasjer: "Tr 3"
    risikoklasse_3:
      inntil_8_etasjer: "Tr 2"
      over_8_etasjer: "Tr 3"
    risikoklasse_4:
      inntil_8_etasjer: "Tr 1"
      over_8_etasjer: "Tr 3"
    risikoklasse_5:
      inntil_8_etasjer: "Tr 2"
      over_8_etasjer: "Tr 3"
    risikoklasse_6:
      inntil_8_etasjer: "Tr 2"
      over_8_etasjer: "Tr 3"
  forutsetning: "Inntil 8 etasjer: oeverste gulv maks 23 m over oppstillingsplass"
  kilde: "TEK17 § 11-13 Tabell 2, tek17-11-13/ledd1.md"
```

**Ledd 2:** Risikoklasse 4 inntil 8 etasjer: kan ha ett trapperom Tr 1 dersom hver boenhet har vindu/balkong tilgjengelig for brannvesen.

**Ledd 3:** Brannceller over flere etasjer: min en utgang per etasje. Risikoklasse 1-4: vindu kan være utgang (med høydebegrensning).

**Ledd 4:** Lave byggverk risikoklasse 1-4: en rømningsretning tillatt med rømningsvindu.

**Ledd 5:** Stort antall personer: min to utganger.

```yaml
§11-13_persontall:
  tabell_3:
    salgslokaler_m2_per_person: 2
    kontor_m2_per_person: 15
    skoler_m2_per_person: 2
    barnehager_fritidshjem_m2_per_person: "4-5"
    forsamlingslokaler_uten_faste_sitteplasser_m2_per_person: 0.6
    spisesaler_m2_per_person: 1.4
  dimensjonering_fri_bredde: "1 cm per person"
  minst_en_utgang_per: 300  # personer
  to_utganger_inntil: 600  # personer
  en_utgang_til_sikkert_sted_inntil: 150  # personer
  kilde: "TEK17 § 11-13 Tabell 3, tek17-11-13/ledd5.md"
```

**Ledd 6:** Brannceller for sporadisk opphold: utgang kan gå via annen branncelle.

**Ledd 7:** Dør til rømningsvei: tilstrekkelig bredde/høyde, lett å åpne, slå ut i rømningsretning.
- Risikoklasse 1-4, 6: fri bredde min 0.86 m
- Risikoklasse 5: fri bredde min 1.16 m
- Fri høyde: min 2.0 m
- Maks åpningskraft: 67 N
- UPS avbruddsfri strømforsyning: min 30 min (brannklasse 1), min 60 min (brannklasse 2 og 3)

**ProjectProfile-felt:** `risikoklasse`, `etasjer`, `krav_om_heis`

**Kilde:** TEK17 § 11-13, `tek17-11-13/`

**Tvetydigheter:** Risikoklasse 4 mangler i fluktveilengde-tabell 1. Veiledningen gir ingen eksplisitt verdi. Sannsynligvis 30 m (konservativt, som risikoklasse 3).

---

### § 11-14: Rømningsvei

**Sammendrag:** Krav til rømningsveiens utforming: bredde, høyde, trapperom, svalganger, dører.

**Ledd 1:** Rømningsvei skal føre til sikkert sted, tilstrekkelig bredde/høyde, egen branncelle.

```yaml
§11-14_romningsvei:
  avstand_doer_til_trapp:
    en_trapp: 15  # meter
    sammenfallende_retning: 15  # meter
    flere_trapper: 30  # meter
  fri_bredde:
    risikoklasse_1_2_4: "min 0.86 m"
    risikoklasse_3_5_6: "min 1.16 m"
    risikoklasse_6_boliger: "min 0.86 m"  # unntak
  samlet_fri_bredde: "min 1 cm per person"
  dimensjonering_samtidig_roemning: "Fra to etasjer som ligger over hverandre med stoerste samlet persontall"
  svalgang_bredde: "min 1.20 m"
  svalgang_maks_avstand_mellom_trapper: 60  # meter
  svalgang_oppdeling: "branncellebegrensende bygningsdeler maks 30 m"
  kilde: "TEK17 § 11-14(1), tek17-11-14/ledd1.md"
```

**Ledd 2:** Trapp over flere etasjer: skilles fra øvrig rømningsvei (Tr 1/2/3).
**Ledd 3:** To rømningsretninger: korridor over 30 m deles med E 30-CSa dør.
**Ledd 4:** Hovedatkomst for større personantall: tilrettelagt for sikker rømning.
**Ledd 5:** Dør i rømningsvei: samme krav som § 11-13(7) + tilleggskrav. Risikoklasse 5 og 6: åpnes med ett grep uten nøkkel.
**Ledd 6:** Overbygd gård/gate som rømningsvei: må ha røykventilasjon + alternativ.
**Ledd 7:** Heis og rulletrapp kan IKKE være rømningsvei.

**ProjectProfile-felt:** `risikoklasse`, `etasjer`

**Kilde:** TEK17 § 11-14, `tek17-11-14/`

**Tvetydigheter:** Ingen.

---

### § 11-15: Tilrettelegging for redning av husdyr

**Sammendrag:** Driftsbygning med husdyrhold: prosjektert for rask og sikker redning.

**Preaksepterte ytelser:**
- Min 2 utganger uavhengig av størrelse
- Fri bredde: min 1.6 m (okse, ku, hest), min 1.0 m (gris, sau, geit)
- Maks 30 m fra oppholdssted til nærmeste utgang

**ProjectProfile-felt:** `har_husdyr`

**Kilde:** TEK17 § 11-15, `tek17-11-15.md`

**Tvetydigheter:** Ingen.

---

### § 11-16: Tilrettelegging for manuell slokking

**Sammendrag:** Krav til brannslokkeutstyr i byggverk.

**Ledd 1:** Effektiv manuell slokking.
**Ledd 2:** Manuelt brannslokkeutstyr i alle byggverk der brann kan oppstå.
**Ledd 3:** Plassering for effektiv slokkeinnsats. Brannslange maks 30 m.
**Ledd 4:** Tydelig merking (etterlysende/nødlysbelyst).

```yaml
§11-16_slokkeutstyr:
  risikoklasse_3_5_6_med_trykkvann: "Brannslange (+ haandslokker hvis ikke nok vann)"
  risikoklasse_1_2_4: "Haandslokkeapparat eller brannslange"
  haandslokkeapparat:
    - "Pulverapparat min 6 kg ABC-pulver"
    - "Skum-/vannapparat min 9 liter, eller min 6 liter med 21A"
  bolig: "Formstabil brannslange min 10 mm innvendig diameter"
  maks_slangelengde_m: 30
  risikoklasse_1_smaahus: "Kan vaere i naerliggende byggverk"
  kilde: "TEK17 § 11-16, tek17-11-16.md"
```

**ProjectProfile-felt:** `risikoklasse`

**Kilde:** TEK17 § 11-16, `tek17-11-16.md`

**Tvetydigheter:** Ingen.

---

### § 11-17: Tilrettelegging for rednings- og slokkemannskap

**Sammendrag:** Krav til brannvesenets tilgjengelighet, oppstillingsplass, vannforsyning og brannmannsheis.

**Ledd 1:** Brukbar tilgjengelighet for brannvesen.
**Ledd 2:** Brann lett å lokalisere og bekjempe.
**Ledd 3:** Merking av branntekniske installasjoner.

```yaml
§11-17_tilgjengelighet:
  hoeyderedskap:
    inntil_8_etasjer: "Maa ha tilgjengelighet for brannvesenets hoeyderedskap"
    maks_gulvhoeyde: 23  # meter over oppstillingsplass
    lave_byggverk: "Baerbare stiger kan vaere tilstrekkelig"
  kjoerbar_atkomst: "Helt fram til hovedinngang/angrepsvei"
  unntak_risikoklasse_4_brannklasse_1: "Maks 50 m avstand"
  universalnoekkel: "Over 50 rom"
  slangeutlegg_maks_m: 50  # alle deler av etasje
  kilde: "tek17-11-17/ledd1.md"

§11-17_brannmannsheis:
  krav: "Byggverk med mer enn 8 etasjer (oeverste gulv over 23 m)"
  heissjakt: "Egen branncelle, beskyttet min 60 min"
  stroem: "Beskyttet min 60 min"
  krav_sluse: "Dor kun mot sluse som egen branncelle i hver etasje"
  kilde: "tek17-11-17/d.md"

§11-17_parkeringskjeller:
  under_400m2_eller_sprinkler: "Normal ventilasjon tilstrekkelig"
  over_400m2_uten_sprinkler: "Roeykventilasjon paakrevd"
  lufthastighet: "min 1.0 m/s"
  angrepsvei: "Maks 50 m slangeutlegg til alle deler"
  brannsluse_mellom_heis_og_parkering: "Over 400 m2"
  kilde: "tek17-11-17/b.md"

§11-17_vannforsyning_utendors:
  smaahusbebyggelse_liter_min: 1200
  annen_bebyggelse_liter_min: 3000
  annen_bebyggelse_min_uttak: 2
  brannkum_avstand_m: "25-50 fra inngang angrepsvei"
  aapne_vannkilder_varighet_timer: 1
  kilde: "tek17-11-17/e.md"

§11-17_vannforsyning_innendors:
  krav: "Over 8 etasjer (oeverste gulv over 23 m)"
  stigeledning_liten_branncelle: "500 l/min (2 straaleror)"
  stigeledning_stor_branncelle: "750 l/min (3 straaleror)"
  slangeutlegg_maks_m: 50
  tilkobling: "2 parallelle tilkoblinger med stengeventiler"
  kilde: "tek17-11-17/e.md"
```

**ProjectProfile-felt:** `etasjer`, `bygningshoyde`, `har_sprinkler`, `bra`

**Kilde:** TEK17 § 11-17, `tek17-11-17/`

**Tvetydigheter:** Ingen.

---

## 3. Derivasjonsregler

### brannklasse-derivasjon

```yaml
brannklasse_derivasjon:
  input:
    - risikoklasse  # 1-6
    - etasjer       # heltall
  logikk: |
    1. Bestem etasjegruppe:
       - 1 etasje
       - 2 etasjer
       - 3-4 etasjer
       - 5+ etasjer
    2. Slå opp i § 11-3 Tabell 1 (se §11-3_brannklasse_derivasjon over)
    3. Sjekk unntak:
       a) risikoklasse 4, 3 etasjer, direkte utgang terreng -> brannklasse 1
       b) Forsamling/salg, <= 2 etasjer, bruttoareal < 800 m2/etasje -> brannklasse 1
       c) Overnatting, <= 2 etasjer, bruttoareal < 300 m2/etasje -> brannklasse 1
       d) risikoklasse 6, 2 etasjer -> brannklasse 1
       e) Saerlig stor konsekvens -> brannklasse 4
  kilde: "TEK17 § 11-3, tek17-11-3.md"
```

### risikoklasse-derivasjon

```yaml
risikoklasse_derivasjon:
  input:
    - brukskategori  # 1-6
  logikk: |
    brukskategori 1 (bolig) -> risikoklasse 4
    brukskategori 2 (publikumsbygg) -> risikoklasse 5 (uten overnatting) eller 6 (med overnatting)
    brukskategori 3 (arbeidsbygning) -> risikoklasse 2
    brukskategori 4 (sykehus/sykehjem) -> risikoklasse 6
    brukskategori 5 (driftsbygning) -> risikoklasse 2
    brukskategori 6 (undervisning) -> risikoklasse 3
  tvetydighet: "brukskategori alene er ikke tilstrekkelig for sikker mapping. Virksomhetstype trengs."
  kilde: "Avledet fra § 11-2 Tabell 1"
```

---

## 4. Testscenarioer

### Scenario 1: Enebolig, 180 m2, 2 etasjer

```yaml
input:
  tiltakstype: nybygg_bolig
  prosjekt_kontekst: nybygg
  brukskategori: 1
  bra: 180
  etasjer: 2
  boenheter: 1
  har_sprinkler: false
  har_heis: false
  har_husdyr: false
  har_eksplosjonsfare: false

avledede:
  risikoklasse: 4  # bolig
  brannklasse: 1  # risikoklasse 4, 2 etasjer -> brannklasse 1
  krav_om_heis: false  # boenhet, men < 3 etasjer

krav_per_paragraf:
  §11-1: "Gjelder - overordnet funksjonskrav"
  §11-2: "Risikoklasse 4. Kilde: tek17-11-2.md Tabell 1, Bolig"
  §11-3: "Brannklasse 1. Kilde: tek17-11-3.md Tabell 1, risikoklasse 4 + 2 etasjer"
  §11-4:
    baerende_hovedsystem: "R 30. Kilde: tek17-11-4.md Tabell 1"
    note: "Kan bruke R 15 (unntak brannklasse 1, risikoklasse 4)"
  §11-5: "Gjelder ikke (har_eksplosjonsfare=false)"
  §11-6: "Min 8.0 m avstand til nabobyggverk (lavt bygg). Kilde: tek17-11-6/ledd2.md"
  §11-7: "Seksjonering iht Tabell 1 (avhenger av brannenergi). Kilde: tek17-11-7.md"
  §11-8:
    branncellebegrensende: "EI 30. Kilde: tek17-11-8/b.md Tabell 1, brannklasse 1"
    boenhet_er_branncelle: true
  §11-9:
    overflater_vegg_himling: "D-s2,d0. Kilde: tek17-11-9/b.md Tabell 1A"
    romningsvei_overflater: "B-s1,d0"
  §11-10: "Gjelder - tekniske installasjoner, strom 30 min (brannklasse 1)"
  §11-11: "Gjelder - generelle romningskrav"
  §11-12:
    sprinkler: "Ikke krav (risikoklasse 4 uten heiskrav)"
    brannalarm: "Roeykvarsler tillatt (enebolig risikoklasse 4). Kilde: tek17-11-12/ledd2-b.md"
    ledesystem: "Ikke krav"
  §11-13:
    utgang: "Min en utgang. Kan bruke romningsvindu (lavt, risikoklasse 4). Kilde: tek17-11-13/ledd4.md"
    fluktveilengde: "Ikke spesifisert for risikoklasse 4 i tabell - flagget som tvetydighet"
  §11-14:
    romningsvei_bredde: "Min 0.86 m. Kilde: tek17-11-14/ledd1.md"
  §11-15: "Gjelder ikke (har_husdyr=false)"
  §11-16: "Haandslokkeapparat eller brannslange. Kilde: tek17-11-16.md"
  §11-17: "Kjoerbar atkomst (kan akseptere 50 m avstand, risikoklasse 4 brannklasse 1). Kilde: tek17-11-17/ledd1.md"
```

### Scenario 2: Boligblokk, 2000 m2, 4 etasjer

```yaml
input:
  tiltakstype: nybygg_bolig
  prosjekt_kontekst: nybygg
  brukskategori: 1
  bra: 2000
  etasjer: 4
  boenheter: 16  # antatt
  har_sprinkler: false  # vil bli utloest av krav
  har_heis: true
  har_husdyr: false

avledede:
  risikoklasse: 4
  brannklasse: 2  # risikoklasse 4, 4 etasjer (3-4 gruppen)
  krav_om_heis: true  # boenhet >= 3 etasjer
  er_boligblokk: true

krav_per_paragraf:
  §11-2: "Risikoklasse 4"
  §11-3: "Brannklasse 2"
  §11-4:
    baerende_hovedsystem: "R 60. Kilde: Tabell 1, brannklasse 2"
    sekundaere: "R 60"
    under_kjeller: "R 90 A2-s1,d0"
  §11-6: "Min 8.0 m (lavt bygg, gesimshoeyde < 9m antatt). Kilde: tek17-11-6/ledd2.md"
  §11-7: "Seksjonering iht Tabell 1"
  §11-8:
    branncellebegrensende: "EI 60. Kilde: Tabell 1, brannklasse 2"
    hver_boenhet_er_branncelle: true
    trapperom: "Min Tr 1. Kilde: tek17-11-13/ledd2.md (ett trapperom tillatt)"
  §11-9:
    overflater_vegg_himling: "D-s2,d0 (inntil 200 m2). Kilde: Tabell 1A"
    kledning_romningsvei: "K210 A2-s1,d0"
  §11-12:
    sprinkler: "JA - risikoklasse 4 med heiskrav. Kilde: tek17-11-12/ledd1-a.md"
    brannalarm: "Kategori 2 (risikoklasse 4, 4 etasjer). Kilde: Tabell 3"
    ledesystem: "Ja - stor boligbygning, flere boenheter, mer enn 2 etasjer. Kilde: tek17-11-12/ledd3.md"
    ledesystem_funksjonstid: "Min 60 min (brannklasse 2). Kilde: tek17-11-12/ledd3.md"
  §11-13:
    trapperom: "Kan ha 1 trapperom Tr 1 (risikoklasse 4, <= 8 etasjer, vindu/balkong tilgjengelig). Kilde: tek17-11-13/ledd2.md"
    doer_til_romningsvei_bredde: "Min 0.86 m"
  §11-14:
    romningsvei_bredde: "Min 0.86 m. Kilde: tek17-11-14/ledd1.md"
    avstand_doer_trapp: "15 m (ett trapperom) eller 30 m (flere)"
  §11-16: "Haandslokkeapparat eller brannslange. Formstabil slange min 10 mm for bolig."
  §11-17:
    hoeyderedskap: "Ja - inntil 8 etasjer. Oeverste gulv maks 23 m. Kilde: tek17-11-17/ledd1.md"
    brannmannsheis: "Nei (4 etasjer <= 8)"
```

### Scenario 3: Sykehus, 5000 m2, 4 etasjer

```yaml
input:
  tiltakstype: nybygg_bolig  # bør utvides med nybygg_sykehus e.l. i systemet
  brukskategori: 4
  prosjekt_kontekst: nybygg
  bra: 5000
  etasjer: 4
  har_sprinkler: false  # vil bli paakrevd
  har_heis: true
  har_husdyr: false

avledede:
  risikoklasse: 6  # sykehus
  brannklasse: 2  # risikoklasse 6, 4 etasjer (3-4 gruppen)
  krav_om_heis: true

krav_per_paragraf:
  §11-2: "Risikoklasse 6. Kilde: Tabell 1, Sykehus og sykehjem"
  §11-3: "Brannklasse 2. Kilde: Tabell 1, risikoklasse 6 + 4 etasjer"
  §11-4:
    baerende_hovedsystem: "R 60. Kilde: Tabell 1, brannklasse 2"
    under_kjeller: "R 90 A2-s1,d0"
  §11-7:
    seksjonering: "Minst 2 vertikale brannseksjoner (risikoklasse 6 sykehus). Kilde: tek17-11-7.md"
  §11-8:
    branncellebegrensende: "EI 60. Kilde: Tabell 1, brannklasse 2"
    hvert_sykerom_er_branncelle: true
  §11-9:
    # Risikoklasse 6 bruker Tabell 1B (strengere)
    overflater_vegg_himling: "B-s1,d0. Kilde: Tabell 1B"
    kledning_branncelle: "K210 B-s1,d0"
    kledning_romningsvei: "K210 A2-s1,d0"
  §11-12:
    sprinkler: "JA - risikoklasse 6. Kilde: tek17-11-12/ledd1-b.md"
    brannalarm: "Kategori 2 (risikoklasse 6, alle etasjetall). Kilde: Tabell 3"
    ledesystem: "Ja - risikoklasse 5/6. Min 60 min (brannklasse 2)."
    evakueringsplan: "Ja - risikoklasse 6. Kilde: tek17-11-12/ledd4.md"
  §11-13:
    fluktveilengde: "Maks 25 m. Kilde: Tabell 1, risikoklasse 6"
    trapperom: "Tr 2 (risikoklasse 6, <= 8 etasjer). Kilde: Tabell 2"
    avstand_doer_trapperom_rk6: "Maks 7.0 m. Kilde: tek17-11-13/ledd1.md figur 4"
    doer_bredde: "Min 1.16 m (risikoklasse 5-krav gjelder for risikoklasse 6 pga breddekrav romningsvei)"
    note: "Sengetransport krever tilpasset doerbredde"
  §11-14:
    romningsvei_bredde: "Min 1.16 m (risikoklasse 6). Unntak boliger i risikoklasse 6: 0.86 m. Kilde: tek17-11-14/ledd1.md"
    doer_romningsvei: "Maa kunne aapnes med ett grep uten noekkel (risikoklasse 6). Kilde: tek17-11-14/ledd5.md"
  §11-16: "Brannslange (risikoklasse 6 med trykkvann). Kilde: tek17-11-16.md"
  §11-17:
    hoeyderedskap: "Ja - inntil 8 etasjer. Kilde: tek17-11-17/ledd1.md"
    orientreringsplan: "Ja - risikoklasse 6. Kilde: tek17-11-17/ledd3.md"
    slangeutlegg_maks: "50 m"
```

---

## 5. Åpne spørsmål og tvetydigheter

1. **Risikoklasse 4 mangler i fluktveilengde-tabell (§ 11-13 Tabell 1):** Tabellen angir verdier for risikoklasse 1-2 (50 m), risikoklasse 3 og 5 (30 m) og risikoklasse 6 (25 m). Risikoklasse 4 er ikke nevnt. Systemet trenger en antagelse - 30 m er konservativt.

2. **Spesifikk brannenergi (MJ/m2) er ikke et ProjectProfile-felt:** §§ 11-6, 11-7 bruker spesifikk brannenergi for å bestemme brannvegg-/seksjoneringsveggens motstand og seksjonsstørrelse. Systemet trenger enten en default-verdi per virksomhetstype eller et nytt inputfelt.

3. **Mapping `brukskategori` til `risikoklasse` er ikke 1:1:** `brukskategori=2` (publikumsbygg) kan gi risikoklasse 5 (uten overnatting) eller 6 (med overnatting). Systemet bør bruke virksomhetstype/underkategori.

4. **Brannklasse 4:** Ingen preaksepterte ytelser gis av DiBK. Systemet bør flagge dette og kreve analytisk prosjektering.

5. **Risikoklasse 1, 1 etasje:** Plasseres ikke i brannklasse ifølge Tabell 1. Ingen preaksepterte ytelser, men funksjonskrav gjelder.

6. **§ 11-8 Tabell 4 (brensellagring):** Kompleks tabellstruktur med flere parametre (type rom, antall liter, brenseltype, vegg/dør/tanktype). Delvis ekstraheert, men kan trenge manuell verifisering.

7. **Trapperomtype (Tr 1, Tr 2, Tr 3) som ProjectProfile-felt:** Dette er ikke et direkte inputfelt, men avledes fra risikoklasse + etasjer via § 11-13 Tabell 2. Systemet bør avlede dette.

8. **Risikoklasse 6 boliger unntak i § 11-14:** Boliger i risikoklasse 6 (alders-/seniorboliger) har redusert krav til fri bredde i rømningsvei (0.86 m i stedet for 1.16 m). Systemet må identifisere "boliger i risikoklasse 6" som underkategori.

9. **§ 11-4 Tabell 1 trappeløp brannklasse 3:** Tabellen viser bare verdier for brannklasse 1 (R 30) og brannklasse 2 (R 30 A2-s1,d0). Brannklasse 3 er ikke angitt. Sannsynligvis dekkes dette av det generelle kravet om R 90 A2-s1,d0 for bærende hovedsystem i brannklasse 3, men dette er ikke eksplisitt.
