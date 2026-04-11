# Kap 14 - Energi: QA-dokument

## 4.1 Kapitteloversikt

Kapittel 14 regulerer energieffektivitet og energiforsyning for bygninger. Det stiller krav til maksimalt netto energibehov (energiramme), minimumsnivå for bygningskropp (U-verdier, lekkasjetall), forbud mot fossil oppvarming, og krav til energifleksible systemer for større bygninger.

**Relevante ProjectProfile-felt:**

- `energikategori` - hovedaksen som styrer energirammen i § 14-2(1). 13 kategorier.
- `bra` - oppvarmet bruksareal; brukes i energirammeformel for smaahus, arealgrenser i § 14-4 og § 14-5.
- `brukskategori` - avleder om det er bolig (1) vs. yrkesbygning.
- `er_fritidsbolig` - unntak i § 14-5(2) og (3).
- `er_frittstaende` - unntak i § 14-5(1).
- `har_skorstein` - § 14-4(4) skorsteinskrav.
- `har_sentralvarme` - relevant for § 14-4(4) unntak (vannbåren varme).
- `har_boenhet` - § 14-4(4) gjelder boenhet i småhus.
- `er_boligblokk` - § 14-2(6) formålsdelte energimålere.
- `prosjekt_kontekst` - ved `endring_eksisterende` eller `hovedombygging` kan kommunen gi unntak via pbl § 31-4.

**Hovedakse for kravverdier:** `energikategori` (13 verdier) styrer energirammen. Minimumskrav i § 14-3 er uavhengige av kategori (gjelder alltid). Energiforsyningskrav i § 14-4 styres av `bra` (over/under 1000 m²) og om bygget er småhus.

---

## 4.2 Seksjon-for-seksjon analyse

---

### § 14-1: Generelle krav

**Sammendrag:** Overordnet funksjonskrav om forsvarlig energibruk, med presiseringer om beregningsgrunnlag, unntak for lav innetemperatur og kulturminner, samt EU-forordning.

**Ledd 1** - Bygninger skal prosjekteres og utføres slik at det tilrettelegges for forsvarlig energibruk.
- Gjelder alltid når kap 14 gjelder.
- Veiledning presiserer at kravene også gjelder tiltak i eksisterende bygg (tilbygg, påbygg, underbygg, bruksendring). Ved tilbygg er samlet oppvarmet bra etter utbygging bestemmende for hvilke krav som gjelder for tilbygget.

**Ledd 2** - Energikravene gjelder for bygningens oppvarmede bruksareal (BRA).
- Veiledning: Oppvarmet bruksareal (`bra`) er definert i NS 3031:2014 og er ofte mindre enn totalt `bra`. Garasje og utvendig bod tas normalt ikke med. Delvis oppvarmede glassgårder regnes som fullt oppvarmede.

**Ledd 3** - U-verdier skal beregnes som gjennomsnitt for de ulike bygningsdelene.
- Veiledning: Gjelder yttervegg, tak, gulv, vindu/dør/glass. Karm, ramme og sprosser inkluderes. Gjelder hele kapitlet inkl. § 14-3.

**Ledd 4** - Bygning/del av bygning med lav innetemperatur: energikravene gjelder ikke dersom energibehovet holdes forsvarlig.
- Veiledning: Gjelder tilsiktet temperatur under 15 °C (lagerhaller, idrettsbygninger, slakterier osv.). Transmisjonsvarmetapet ved aktuell innetemperatur skal ikke overstige det som tillates i fullt oppvarmet bygning.
- **ProjectProfile-felt:** Ikke direkte modellert. Kan kreve nytt felt (`lav_innetemperatur: bool`).

**Ledd 5** - Kulturminner: kravene gjelder så langt de passer.
- Veiledning: Gjelder bygninger fredet etter kulturminneloven, regulert til bevaring, eller som oppfyller kriterier for verneplan.
- **ProjectProfile-felt:** Ikke direkte modellert. Kan kreve nytt felt.

**Ledd 6** - EU kommisjonsforordning 244/2012 gjelder som forskrift.
- Ingen tallkrav. Metadata-referanse.

**Kilde:** TEK17 § 14-1, `tek17-14-1.md`

**Tvetydigheter:** Ledd 4 og 5 er skjønnsbaserte unntak som ikke har eksakte terskelverdier utover "under 15 °C" for ledd 4.

---

### § 14-2: Krav til energieffektivitet

**Sammendrag:** Hovedkravet. Definerer energirammer per bygningskategori (ledd 1), alternativ tiltaksmetode for boligbygninger (ledd 2), flerfunksjonsbygninger (ledd 3), beregningsstandard (ledd 4), energibudsjett for yrkesbygninger (ledd 5), og energimålere (ledd 6).

**Ledd 1** - Totalt netto energibehov skal ikke overstige energirammene i tabellen, samtidig som § 14-3 oppfylles.

```yaml
§14-2_ledd1_energirammer:
  section_id: "14-2"
  ledd: "1"
  krav_type: "energiramme"
  enhet: "kWh/(m² oppvarmet bra per aar)"
  tabell:
    smaahus:
      formel: "100 + 1600 / oppvarmet_bra"
      merknad: "Gjelder også fritidsbolig over 150 m² oppvarmet bra"
    boligblokk:
      verdi: 95
    barnehage:
      verdi: 135
    kontorbygning:
      verdi: 115
    skolebygning:
      verdi: 110
    universitet_hoeyskole:
      verdi: 125
    sykehus:
      verdi: 225
      verdi_smitterisiko: 265
      merknad_parentes: "Parentes gjelder arealer der varmegjenvinning medfører risiko for spredning av forurensning/smitte"
    sykehjem:
      verdi: 195
      verdi_smitterisiko: 230
      merknad_parentes: "Parentes gjelder arealer der varmegjenvinning medfører risiko for spredning av forurensning/smitte"
    hotellbygning:
      verdi: 170
    idrettsbygning:
      verdi: 145
    forretningsbygning:
      verdi: 180
    kulturbygning:
      verdi: 130
    lett_industri:
      verdi: 140
      verdi_smitterisiko: 160
      merknad_parentes: "Parentes gjelder arealer der varmegjenvinning medfører risiko for spredning av forurensning/smitte"
  kilde: "TEK17 §14-2(1) tabell a, tek17-14-2.md linje 176-194"
```

**Ledd 2** - Alternativ tiltaksmetode for boligbygning. Oppfylles ved å følge punktene 1-9 i tabellen. Omfordeling tillatt forutsatt at varmetapstallet ikke øker og § 14-3 oppfylles.

```yaml
§14-2_ledd2_tiltaksmetode:
  section_id: "14-2"
  ledd: "2"
  anvendelse:
    betingelse: "brukskategori == 1 (bolig)"
    merknad: "Kan også benyttes for fritidsbolig jf. veiledning"
  tabell:
    - nr: 1
      krav_type: "u_verdi_yttervegg"
      enhet: "W/(m²K)"
      smaahus: 0.18
      boligblokk: 0.18
    - nr: 2
      krav_type: "u_verdi_tak"
      enhet: "W/(m²K)"
      smaahus: 0.13
      boligblokk: 0.13
    - nr: 3
      krav_type: "u_verdi_gulv"
      enhet: "W/(m²K)"
      smaahus: 0.10
      boligblokk: 0.10
    - nr: 4
      krav_type: "u_verdi_vindu_og_dor"
      enhet: "W/(m²K)"
      smaahus: 0.80
      boligblokk: 0.80
    - nr: 5
      krav_type: "andel_vindus_og_dorareal"
      enhet: "% av oppvarmet bra"
      smaahus: 25
      boligblokk: 25
    - nr: 6
      krav_type: "temperaturvirkningsgrad_varmegjenvinner"
      enhet: "%"
      smaahus: 80
      boligblokk: 80
    - nr: 7
      krav_type: "spesifikk_vifteeffekt_sfp"
      enhet: "kW/(m³/s)"
      smaahus: 1.5
      boligblokk: 1.5
    - nr: 8
      krav_type: "lekkasjetall_50pa"
      enhet: "luftveksling per time"
      smaahus: 0.6
      boligblokk: 0.6
    - nr: 9
      krav_type: "normalisert_kuldebroverdi"
      enhet: "W/(m²K)"
      smaahus: 0.05
      boligblokk: 0.07
  omfordeling:
    tillatt: true
    begrensning: "Varmetapstall skal ikke oke. SFP kan ikke omfordeles. Tiltak kan ikke vaere dårligere enn §14-3 minimumsnivå."
  kilde: "TEK17 §14-2(2) tabell, tek17-14-2.md linje 214-227"
```

**Ledd 3** - Flerfunksjonsbygninger deles i soner per bygningskategori. Respektive energirammer oppfylles per sone.
- **ProjectProfile-felt:** Ikke direkte modellert. Krever at flere `energikategori`-verdier kan tildeles soner.

**Ledd 4** - Beregninger etter NS 3031:2014.
- Metadata: standard-referanse NS 3031:2014.

**Ledd 5** - Yrkesbygning: energibudsjett med reelle verdier i tillegg til normert kontrollberegning.
- **ProjectProfile-felt:** `brukskategori != 1` (yrkesbygning).
- Veiledning spesifiserer minimumsliste med reelle verdier: lokale klimadata, skjerming, innetemperatur, driftstider, ventilasjonsluftmengder, varmetilskudd, tappevann, kjøling.

**Ledd 6** - Formålsdelte energimålere for oppvarming og tappevann.
- Gjelder: boligblokker med sentralt varmeanlegg OG yrkesbygninger.
- **ProjectProfile-felt:** `er_boligblokk AND har_sentralvarme` ELLER `brukskategori != 1`.
- Veiledning: Min. én måler for oppvarming og én for tappevann. Nøyaktighetsklasser: varmemåler klasse 3 (NS-EN 1434-1:2022), strømmåler klasse A (NEK-EN 50470-3:2022).

**Kilde:** TEK17 § 14-2, `tek17-14-2.md`

**Tvetydigheter:** Ingen vesentlige. Formelen for smaahus er entydig. Parentesverdiene for sykehus/sykehjem/lett_industri er klart definert.

---

### § 14-3: Minimumsnivå for energieffektivitet

**Sammendrag:** Absolutte minimumskrav til U-verdier og lekkasjetall som alltid skal oppfylles, uavhengig av valgt beregningsmetode. To tabeller: én for alle bygninger (unntatt laftede), én for laftede boliger/fritidsboliger. Ledd 2: rørisolasjon.

**Ledd 1, bokstav a** - Alle bygninger unntatt boligbygning og fritidsbolig med laftede yttervegger:

```yaml
§14-3_ledd1a_minimumsnivaa:
  section_id: "14-3"
  ledd: "1"
  anvendelse:
    alltid: true
    unntak: "boligbygning og fritidsbolig med laftede yttervegger (se bokstav b)"
  tabell:
    - krav_type: "u_verdi_yttervegg"
      verdi: 0.22
      enhet: "W/(m²K)"
    - krav_type: "u_verdi_tak"
      verdi: 0.18
      enhet: "W/(m²K)"
    - krav_type: "u_verdi_gulv"
      verdi: 0.18
      enhet: "W/(m²K)"
      note: "paa grunn og mot det fri"
    - krav_type: "u_verdi_vindu_og_dor"
      verdi: 1.2
      enhet: "W/(m²K)"
      note: "inkl. karm/ramme"
    - krav_type: "lekkasjetall_50pa"
      verdi: 1.5
      enhet: "luftveksling per time"
  kilde: "TEK17 §14-3(1) bokstav a, tek17-14-3.md linje 335-343"
```

**Ledd 1, bokstav b** - Boligbygning og fritidsbolig med laftede yttervegger:

```yaml
§14-3_ledd1b_laftet:
  section_id: "14-3"
  ledd: "1"
  anvendelse:
    betingelse: "boligbygning eller fritidsbolig med laftede yttervegger"
  tabell:
    - krav_type: "dimensjon_yttervegg"
      verdi: ">=6 tommer laft"
      enhet: "tommer"
    - krav_type: "u_verdi_tak"
      verdi: 0.18
      enhet: "W/(m²K)"
    - krav_type: "u_verdi_gulv"
      verdi: 0.18
      enhet: "W/(m²K)"
      note: "paa grunn og mot det fri"
    - krav_type: "u_verdi_vindu_og_dor"
      verdi: 1.2
      enhet: "W/(m²K)"
      note: "inkl. karm/ramme"
    - krav_type: "lekkasjetall_50pa"
      verdi: 6.0
      enhet: "luftveksling per time"
  kilde: "TEK17 §14-3(1) bokstav b, tek17-14-3.md linje 351-359"
```

**Ledd 2** - Rør, utstyr og kanaler knyttet til varmesystem skal isoleres. Økonomisk optimal isolasjonstykkelse beregnet etter norsk standard eller likeverdig europeisk standard.
- Veiledning: Omfatter varme- og distribusjonssystem inkl. tappevann. Kan beregnes etter NS-EN 12828:2012+A1:2014 kap. 4.8 og Tillegg C.
- Ingen tallverdi-krav (normberegning).

**ProjectProfile-felt som styrer:** Ingen spesifikke felt. Gjelder alltid når kap 14 gjelder.

**Kilde:** TEK17 § 14-3, `tek17-14-3.md`

**Tvetydigheter:** Ingen.

---

### § 14-4: Krav til løsninger for energiforsyning

**Sammendrag:** Fossilt forbud (ledd 1), energifleksible systemer for store bygninger (ledd 2), unntak for småhus (ledd 3), skorsteinskrav i småhus (ledd 4).

**Ledd 1** - Ikke tillatt å installere varmeinstallasjon for fossilt brensel.
- Gjelder alltid.
- Veiledning: Fornybart biobrensel (ved, trepellets, bioolje, biogass) er tillatt. Prosessanlegg og nødaggregater er unntatt.

**Ledd 2** - Bygning med over 1000 m² oppvarmet bra skal:
  a) ha energifleksible varmesystemer som dekker min. 60 % av normert netto varmebehov (NS 3031:2014)
  b) tilrettelegges for lavtemperatur varmeløsninger
  c) ha felles varmesentral

```yaml
§14-4_ledd2_energifleksibelt:
  section_id: "14-4"
  ledd: "2"
  anvendelse:
    betingelse: "bra > 1000"
    unntak: "smaahus (ledd 3)"
  krav:
    - krav_type: "energifleksibelt_andel"
      verdi: 60
      enhet: "% av normert netto varmebehov"
    - krav_type: "lavtemperatur"
      verdi: true
    - krav_type: "felles_varmesentral"
      verdi: true
  preaksepterte_ytelser:
    - krav_type: "turtemperatur_maks"
      verdi: 60
      enhet: "°C"
      note: "ved dimensjonerende forhold, unntatt tappevann"
    - krav_type: "varmesentral_areal"
      verdi: "10 + 0.01 * oppvarmet_bra"
      enhet: "m²"
      note: "maks 100 m²"
    - krav_type: "varmesentral_takhoyde_min"
      verdi: 2.5
      enhet: "m"
    - krav_type: "dor_fri_bredde_min"
      verdi: 1.0
      enhet: "m"
      note: "i transportvei til varmesentral"
  kilde: "TEK17 §14-4(2), tek17-14-4.md linje 402-436"
```

**Ledd 3** - Kravene i ledd 2 gjelder ikke for småhus.
- **ProjectProfile-felt:** Implisitt via `energikategori == smaahus`.

**Ledd 4** - Boenhet i småhus skal oppføres med skorstein. Unntak:
  a) boenheten oppføres med vannbåren varme, eller
  b) årlig netto energibehov til oppvarming ikke overstiger kravet til passivhus (NS 3700:2013)

```yaml
§14-4_ledd4_skorstein:
  section_id: "14-4"
  ledd: "4"
  anvendelse:
    betingelse: "har_boenhet AND energikategori == smaahus"
  krav: "skorstein"
  unntak:
    - betingelse: "har_sentralvarme == true"
      merknad: "Vannbåren varme skal dekke minimum behov for romoppvarming i stue/tilsvarende rom"
    - betingelse: "passivhusnivaa"
      merknad: "Årlig netto energibehov til oppvarming <= passivhuskrav (NS 3700:2013 tabell 3)"
  kilde: "TEK17 §14-4(4), tek17-14-4.md linje 440-454"
```

**Kilde:** TEK17 § 14-4, `tek17-14-4.md`

**Tvetydigheter:** Passivhuskravet i ledd 4b refererer til NS 3700:2013 tabell 3. Den eksakte verdien er ikke gjengitt i pakken.

---

### § 14-5: Unntak og krav til særskilte tiltak

**Sammendrag:** Fem ledd med unntak fra kapittelet basert på bygningstype og areal, samt bonus for fornybar elektrisitet.

**Ledd 1** - Frittstående bygning <= 70 m² oppvarmet bra: kun § 14-1, § 14-3 og § 14-4(1) gjelder.

```yaml
§14-5_ledd1:
  section_id: "14-5"
  ledd: "1"
  betingelse: "er_frittstaende == true AND bra <= 70"
  gjeldende_paragrafer: ["§14-1", "§14-3", "§14-4(1)"]
  ekskluderte_paragrafer: ["§14-2", "§14-4(2)", "§14-4(3)", "§14-4(4)", "§14-5"]
  merknad: "Gjelder ikke sammensatte enheter som overstiger 70 m². Unntak for anleggsbrakker (pbl §30-5)."
  kilde: "TEK17 §14-5(1), tek17-14-5.md linje 471-481"
```

**Ledd 2** - Fritidsbolig <= 70 m² oppvarmet bra: kap 14 gjelder ikke.

```yaml
§14-5_ledd2:
  section_id: "14-5"
  ledd: "2"
  betingelse: "er_fritidsbolig == true AND bra <= 70"
  gjeldende_paragrafer: []
  ekskluderte_paragrafer: ["hele kap 14"]
  merknad: "Gjelder ikke sammensatte enheter over 70 m²."
  kilde: "TEK17 §14-5(2), tek17-14-5.md linje 483"
```

**Ledd 3** - Fritidsbolig > 70 m² og <= 150 m² oppvarmet bra: kun § 14-1, § 14-3 og § 14-4(1) gjelder.

```yaml
§14-5_ledd3:
  section_id: "14-5"
  ledd: "3"
  betingelse: "er_fritidsbolig == true AND bra > 70 AND bra <= 150"
  gjeldende_paragrafer: ["§14-1", "§14-3", "§14-4(1)"]
  ekskluderte_paragrafer: ["§14-2", "§14-4(2)", "§14-4(3)", "§14-4(4)"]
  merknad: "Ved tilbygg er samlet oppvarmet bra etter tiltak bestemmende. Fritidsboliger med mer enn én bruksenhet anses som småhus."
  kilde: "TEK17 §14-5(3), tek17-14-5.md linje 485-495"
```

**Ledd 4** - Boligbygning og fritidsbolig med laftede yttervegger: § 14-2 gjelder ikke. Egen tiltakstabell (punktene 1-5):

```yaml
§14-5_ledd4_laftet:
  section_id: "14-5"
  ledd: "4"
  betingelse_del1: "laftede yttervegger AND (brukskategori == 1 OR er_fritidsbolig == true)"
  effekt_del1: "§14-2 gjelder ikke"
  betingelse_del2: "laftede yttervegger AND er_fritidsbolig == true AND bra > 70 AND bra <= 150"
  effekt_del2: "§14-4(4) gjelder heller ikke"
  tiltakstabell:
    boligbygning_og_fritidsbolig_over_150:
      - nr: 1
        krav_type: "dimensjon_yttervegg"
        verdi: ">=8 tommer laft"
        enhet: "tommer"
      - nr: 2
        krav_type: "u_verdi_tak"
        verdi: 0.13
        enhet: "W/(m²K)"
      - nr: 3
        krav_type: "u_verdi_gulv"
        verdi: 0.10
        enhet: "W/(m²K)"
        note: "paa grunn og mot det fri"
      - nr: 4
        krav_type: "u_verdi_vindu_og_dor"
        verdi: 0.80
        enhet: "W/(m²K)"
        note: "inkl. karm/ramme"
      - nr: 5
        krav_type: "lekkasjetall_50pa"
        verdi: 4.0
        enhet: "luftveksling per time"
    fritidsbolig_70_til_150:
      - nr: 1
        krav_type: "dimensjon_yttervegg"
        verdi: ">=8 tommer laft"
        enhet: "tommer"
      - nr: 2
        krav_type: "u_verdi_tak"
        verdi: 0.13
        enhet: "W/(m²K)"
      - nr: 3
        krav_type: "u_verdi_gulv"
        verdi: 0.15
        enhet: "W/(m²K)"
        note: "paa grunn og mot det fri"
      - nr: 4
        krav_type: "u_verdi_vindu_og_dor"
        verdi: 1.2
        enhet: "W/(m²K)"
        note: "inkl. karm/ramme"
      - nr: 5
        krav_type: "lekkasjetall_50pa"
        verdi: 4.5
        enhet: "luftveksling per time"
  omfordeling:
    tillatt: true
    begrensning: "Varmetapstall skal ikke oke. Tiltak kan ikke vaere dårligere enn §14-3. Vindus-/dorareal kan ikke omfordeles for laftede bygninger."
  kilde: "TEK17 §14-5(4), tek17-14-5.md linje 497-524"
```

**Ledd 5** - Fornybar elektrisitet: rammekravet i § 14-2(1) kan økes med inntil 10 kWh/m² per år, forutsatt at det produseres min. 20 kWh/m² fornybar elektrisitet på eiendommen.

```yaml
§14-5_ledd5_fornybar:
  section_id: "14-5"
  ledd: "5"
  betingelse: "fornybar_el_produksjon >= 20"  # kWh/m² oppvarmet bra per aar
  effekt: "energiramme i §14-2(1) okes med inntil 10 kWh/m² per aar"
  merknad: "Produksjon kan skje paa bygning og/eller eiendommen. Ingen krav til lagring av overskudd."
  kilde: "TEK17 §14-5(5), tek17-14-5.md linje 525-533"
```

**ProjectProfile-felt:** `er_frittstaende`, `er_fritidsbolig`, `bra` for ledd 1-3. Laftede yttervegger er ikke modellert i ProjectProfile (se tvetydigheter). Fornybar el er ikke modellert.

**Kilde:** TEK17 § 14-5, `tek17-14-5.md`

**Tvetydigheter:** 
- "Laftede yttervegger" krever et eget ProjectProfile-felt (`har_laftede_yttervegger: bool`), som ikke finnes i nåværende modell.
- Fornybar elektrisitetsproduksjon krever et felt (`fornybar_el_produksjon: float`), som heller ikke finnes.

---

## 4.3 Derivasjonsregler

Kapittel 14 har ingen derivasjonstabeller av typen brannklasse. Den viktigste avledningen er:

```yaml
energiramme_smaahus:
  formel: "100 + 1600 / oppvarmet_bra"
  eksempler:
    - bra: 100
      resultat: 116.0
    - bra: 150
      resultat: 110.67
    - bra: 180
      resultat: 108.89
    - bra: 250
      resultat: 106.4
  kilde: "TEK17 §14-2(1) tabell a"
```

Varmesentral-areal for § 14-4(2):

```yaml
varmesentral_areal:
  formel: "min(10 + 0.01 * oppvarmet_bra, 100)"
  eksempler:
    - bra: 1500
      resultat: 25.0
    - bra: 5000
      resultat: 60.0
    - bra: 10000
      resultat: 100.0
  kilde: "tek17-14-4.md preaksepterte ytelser"
```

---

## 4.4 Testscenarioer

### Scenario 1: Småhus 180 m², 2 etasjer, nybygg

```yaml
input:
  tiltakstype: nybygg_bolig
  brukskategori: 1
  bra: 180
  etasjer: 2
  energikategori: smaahus
  er_fritidsbolig: false
  er_frittstaende: false
  prosjekt_kontekst: nybygg

forventede_krav:
  §14-1:
    ledd1: "Gjelder - forsvarlig energibruk"
    ledd2: "Oppvarmet bra = 180 m²"
    ledd3: "U-verdier beregnes som gjennomsnitt"
    ledd4: "Ikke relevant (normal innetemperatur)"
    ledd5: "Ikke relevant (ikke kulturminne)"
    ledd6: "Gjelder som forskrift"

  §14-2:
    ledd1_energiramme: "100 + 1600/180 = 108.89 kWh/m² per aar"
    ledd1_kilde: "TEK17 §14-2(1) tabell a, smaahus"
    ledd2_alternativ: "Kan alternativt bruke tiltaksmetoden (9 punkter)"
    ledd3: "Ikke relevant (ikke flerfunksjon)"
    ledd4: "Beregning etter NS 3031:2014"
    ledd5: "Ikke relevant (bolig, ikke yrkesbygning)"
    ledd6: "Ikke relevant (ikke boligblokk med sentralvarme)"

  §14-3:
    ledd1a:
      yttervegg_u_verdi: "<=0.22 W/(m²K)"
      tak_u_verdi: "<=0.18 W/(m²K)"
      gulv_u_verdi: "<=0.18 W/(m²K)"
      vindu_og_dor_u_verdi: "<=1.2 W/(m²K)"
      lekkasjetall_50pa: "<=1.5"
    ledd1a_kilde: "TEK17 §14-3(1)a"
    ledd2: "Rorisolasjon - okonomisk optimal"

  §14-4:
    ledd1: "Fossilt brensel forbudt"
    ledd2: "Ikke relevant (bra <= 1000 m²)"
    ledd3: "Ledd 2 gjelder uansett ikke for smaahus"
    ledd4: "Skorstein paakrevd (boenhet i smaahus)"
    ledd4_unntak: "Vannbaaren varme eller passivhusnivaa"
    ledd4_kilde: "TEK17 §14-4(4)"

  §14-5:
    ledd1: "Ikke relevant (ikke frittstaende <= 70 m²)"
    ledd2: "Ikke relevant (ikke fritidsbolig)"
    ledd3: "Ikke relevant (ikke fritidsbolig)"
    ledd4: "Ikke relevant (antar ikke laftet)"
    ledd5: "Kan benyttes hvis fornybar el >= 20 kWh/m² -> ramme oker til 118.89"
```

### Scenario 2: Kontorbygg 800 m², 3 etasjer

```yaml
input:
  tiltakstype: nybygg_yrkesbygg
  brukskategori: 3
  bra: 800
  etasjer: 3
  energikategori: kontorbygning
  er_fritidsbolig: false
  er_frittstaende: false
  prosjekt_kontekst: nybygg

forventede_krav:
  §14-1:
    ledd1: "Gjelder"
    ledd2: "Oppvarmet bra = 800 m²"
    ledd3: "U-verdier som gjennomsnitt"
    ledd4: "Ikke relevant (normal kontortemperatur)"
    ledd5: "Ikke relevant"
    ledd6: "Gjelder som forskrift"

  §14-2:
    ledd1_energiramme: "115 kWh/m² per aar"
    ledd1_kilde: "TEK17 §14-2(1) tabell a, kontorbygning"
    ledd2: "Ikke relevant (ikke boligbygning)"
    ledd3: "Ikke relevant (antar ren kontorbygning)"
    ledd4: "Beregning etter NS 3031:2014"
    ledd5: "Energibudsjett med reelle verdier paakrevd (yrkesbygning)"
    ledd6: "Formaalsdelte energimaalere for oppvarming og tappevann paakrevd"

  §14-3:
    ledd1a:
      yttervegg_u_verdi: "<=0.22 W/(m²K)"
      tak_u_verdi: "<=0.18 W/(m²K)"
      gulv_u_verdi: "<=0.18 W/(m²K)"
      vindu_og_dor_u_verdi: "<=1.2 W/(m²K)"
      lekkasjetall_50pa: "<=1.5"
    ledd1a_kilde: "TEK17 §14-3(1)a"
    ledd2: "Rorisolasjon"

  §14-4:
    ledd1: "Fossilt brensel forbudt"
    ledd2: "Ikke relevant (bra <= 1000 m²)"
    ledd3: "Ikke relevant (ikke smaahus)"
    ledd4: "Ikke relevant (ikke boenhet i smaahus)"

  §14-5:
    alle_ledd: "Ingen unntak gjelder"
```

---

## 4.5 Åpne spørsmål / tvetydigheter

1. **Manglende ProjectProfile-felt for laftede yttervegger.** § 14-3(1)b, § 14-5(4) og delvis § 14-2 har egne regler for bygninger med laftede yttervegger. Det finnes ikke et felt `har_laftede_yttervegger` i ProjectProfile. Anbefales lagt til.

2. **Manglende felt for fornybar elektrisitetsproduksjon.** § 14-5(5) krever kunnskap om produsert fornybar el for å avgjøre om rammen kan økes. Krever felt som `fornybar_el_produksjon_kwh_per_m2`.

3. **Lav innetemperatur (§ 14-1 ledd 4).** Unntaket for bygninger med tilsiktet temperatur under 15 °C er skjønnsbasert. Ikke modellert i ProjectProfile.

4. **Kulturminner (§ 14-1 ledd 5).** Skjønnsbasert unntak. Ikke modellert.

5. **Passivhusnivå for skorsteinsunntak (§ 14-4 ledd 4b).** Den eksakte tallverdien for passivhuskravet finnes i NS 3700:2013 tabell 3, som ikke er inkludert i pakken.

6. **Tiltakstype-felt.** Scenario 2 bruker `tiltakstype: nybygg_yrkesbygg`, men denne verdien er ikke eksplisitt listet i BRIEFING. Verifiser at `nybygg_yrkesbygg` er en gyldig `tiltakstype`-verdi i systemet.

7. **Flerfunksjonsbygninger (§ 14-2 ledd 3).** Systemet støtter per nå kun én `energikategori` per prosjekt. Flerfunksjonsbygg krever soneinndeling med flere kategorier.
