# TEK17 Kap 12 + Kap 13 QA-dokument

> Kvalitetssikring av Kap 12 (Planløsning og bygningsdeler) og Kap 13 (Inneklima og helse)
> for TEK17 prosjekteringsassistent, Lag 3.

---

# DEL 1: Kap 12 - Planløsning og bygningsdeler

## 1.1 Kapitteloversikt

**Hva regulerer kapittelet?**
Kap 12 regulerer planløsning, universell utforming, tilgjengelighet i boenheter, heiskrav, inngangsparti, kommunikasjonsveier, romutforming, bad/toalett, dører, trapper, rekkverk, ramper, vinduer, skilt og betjeningspanel. Kapittelet har to hovedspor: (1) generelle sikkerhet/brukbarhetskrav som gjelder alle bygninger, og (2) tilgjengelighetskrav som utløses betinget av bygningstype og heiskrav.

**Relevante ProjectProfile-felt:**

- `krav_om_heis` - hovedbryter for mange UU/tilgjengelighetsledd
- `offentlig_tilgjengelig` - utløser universell utforming (§ 12-1(2))
- `har_boenhet` (avledet fra `brukskategori == 1`) - utløser boligspesifikke krav
- `etasjer` - inngår i heiskrav-derivasjon
- `brukskategori` - skiller bolig/publikum/arbeid
- `bra` - relevant for 50 m²-unntak i § 12-2(2)
- `boenheter` - relevant for løfteplattform-begrensning (maks 6)
- `er_fritidsbolig` - unntak fra tilgjengelighetskrav (§ 12-2(3))

**Hovedakse som styrer kravverdiene:**
`krav_om_heis` + `offentlig_tilgjengelig` (bestemmer om tilgjengelig boenhet / universell utforming gjelder).

**Avledet betingelse brukt i dette dokumentet:**
`tilgjengelig_boenhet` er ikke et felt i ProjectProfile, men en avledet tilstand. Den er sann når:

```yaml
tilgjengelig_boenhet_derivasjon:
  scenario_1:
    betingelse: "krav_om_heis == true AND har_boenhet == true"
    hjemmel: "§ 12-2(1)"
    unntak: "boenheter <= 50 m² bruksareal: 50 % kan unntas (§ 12-2(2))"
  scenario_2:
    betingelse: "krav_om_heis == false AND har_boenhet == true AND hovedfunksjoner_paa_inngangsplan"
    hjemmel: "§ 12-2(3)"
    unntak: "gangatkomst med bratt terreng (§ 8-5(2)), eller er_fritidsbolig med 1 boenhet, eller bra <= 30"
```

Alle steder i dette dokumentet der betingelsen `tilgjengelig_boenhet` brukes, refererer det til denne derivasjonen.

---

## 1.2 Seksjon-for-seksjon analyse

### § 12-1: Krav til planløsning og universell utforming av byggverk

**Sammendrag:** Overordnet funksjonskrav. Ledd 1 gjelder alle byggverk. Ledd 2 pålegger universell utforming for publikums- og arbeidsbygninger.

**Ledd 1** - Byggverk skal ha planløsning tilpasset funksjon. Gjelder alltid.

**Ledd 2** - Byggverk for publikum og arbeidsbygninger skal være universelt utformet. Unntak: deler av byggverket som etter sin funksjon er uegnet for personer med funksjonsnedsettelse.

**ProjectProfile-felt som styrer:**
- Ledd 1: Ingen - gjelder alltid.
- Ledd 2: `offentlig_tilgjengelig == true` ELLER `brukskategori` in [2, 3, 4, 6].

**Kilde:** TEK17 § 12-1, tek17-12-1.md

**Tvetydigheter:** Unntaket "uegnet for personer med funksjonsnedsettelse" krever skjønnsmessig vurdering; ikke direkte maskinlesbart.

---

### § 12-2: Krav om tilgjengelig boenhet

**Sammendrag:** Definerer når boenheter skal være tilgjengelige. Tre scenarier: (1) bygning med heiskrav, (2) unntak for små boenheter ≤ 50 m², (3) bygning uten heiskrav men med hovedfunksjoner på inngangsplan.

**Ledd 1** - Boenheter i bygning med krav om heis: alle hovedfunksjoner på inngangsplan, inngangsplan tilgjengelig.
- Betingelse: `krav_om_heis == true AND har_boenhet == true`

**Ledd 2** - Unntak: i bygning med heiskrav er det tilstrekkelig at minst 50 % av boenheter ≤ 50 m² oppfyller tilgjengelighetskrav.
- Betingelse: `krav_om_heis == true AND bra <= 50` (per boenhet)

**Ledd 3** - Bygning uten heiskrav: boenheter med alle hovedfunksjoner på bygningens inngangsplan skal være tilgjengelige, med mindre gangatkomst oppfyller unntaket i § 8-5(2) (bratt terreng).
- Betingelse: `krav_om_heis == false AND har_boenhet == true`
- Unntak: `er_fritidsbolig == true` med én boenhet, eller boligbygning ≤ 30 m² (§ 1-2(2))

```yaml
§12-2:
  ledd_1:
    betingelse: "krav_om_heis == true AND har_boenhet == true"
    krav: "alle hovedfunksjoner på inngangsplan, inngangsplan tilgjengelig"
  ledd_2:
    betingelse: "krav_om_heis == true AND boenhet_bra <= 50"
    unntak: "minst 50 % av slike boenheter trenger oppfylle tilgjengelighetskrav"
  ledd_3:
    betingelse: "krav_om_heis == false AND har_boenhet == true"
    krav: "tilgjengelig på inngangsplan hvis alle hovedfunksjoner er der"
    unntak: "gangatkomst med bratt terreng jf § 8-5(2), eller er_fritidsbolig med 1 boenhet, eller bra <= 30"
  kilde: "TEK17 § 12-2, tek17-12-2.md"
```

**Kilde:** TEK17 § 12-2, tek17-12-2.md

**Tvetydigheter:** "Alle hovedfunksjoner" er ikke eksplisitt definert i pakken, men veiledningen nevner stue, kjøkken, soverom, bad.

---

### § 12-3: Krav om heis i byggverk

**Sammendrag:** Definerer når heis eller løfteplattform kreves, og minimumsstørrelser.

**Ledd 1** - Publikums- og arbeidsbygninger med 2+ etasjer: krav om heis. Løfteplattform kan erstatte ved ≤ 3 etasjer med liten persontrafikk (≤ 12 arbeidsplasser).

**Ledd 2** - Bygninger med boenhet og 3+ etasjer: krav om heis. Løfteplattform kan erstatte ved nøyaktig 3 etasjer (maks 6 boenheter).

**Ledd 3** - Unntak fra ledd 2: (a) småhus med én boenhet, (b) atkomst fra inngangsparti til boenhet maks én etasje.

**Ledd 4** - Ved beregning av etasjetall gjelder ikke unntak i § 6-1 a-c.

```yaml
§12-3:
  ledd_1:
    betingelse: "offentlig_tilgjengelig == true AND etasjer >= 2"
    krav: "heis påkrevd"
    heisstol_3_pluss_etasjer:
      minimum_storrelse: "1.1 m x 2.1 m"  # minst én heisstol
    heisstol_2_etasjer:
      minimum_storrelse: "1.1 m x 1.6 m"
    loefteplattform:
      betingelse: "etasjer <= 3 AND liten_persontrafikk"
      minimum_storrelse: "1.1 m x 1.6 m"
      liten_persontrafikk_definisjon: "maks 12 arbeidsplasser"
  ledd_2:
    betingelse: "har_boenhet == true AND etasjer >= 3"
    krav: "heis påkrevd"
    heisstol:
      minimum_storrelse: "1.1 m x 2.1 m"
    loefteplattform:
      betingelse: "etasjer == 3"
      minimum_storrelse: "1.1 m x 1.4 m"
      maks_boenheter: { verdi: 6, enhet: "stk" }
  ledd_3_unntak:
    - "småhus med én boenhet"
    - "atkomst fra inngangsparti til boenhet maks én etasje"
  kilde: "TEK17 § 12-3, tek17-12-3.md"
```

**Kilde:** TEK17 § 12-3, tek17-12-3.md

**Tvetydigheter:** Ingen.

---

### § 12-4: Inngangsparti

**Sammendrag:** Krav til synlighet og brukbarhet for inngangspartier. Ledd 2 gir tilleggskrav for tilgjengelig boenhet og UU.

**Ledd 1** - Godt synlige, sentralt plasserte, oversiktlige, sikre. Gjelder alltid.

**Ledd 2** - Tilleggskrav for tilgjengelig boenhet og UU-byggverk:

```yaml
§12-4:
  ledd_2:
    betingelse: "krav_om_heis == true (tilgj. boenhet) ELLER offentlig_tilgjengelig == true"
    krav:
      belysning: "inngangsparti synlig med luminanskontrast min 0.4"
      oppmerksomhetsfelt: "visuelt og taktilt foran hovedinngangsdør"
      trinnfritt: true
      horisontalt_felt:
        storrelse: "1.5 m x 1.5 m"
        plassering: "utenfor hovedinngangsdør, utenfor slagradius ved sidehengslet dør"
      automatisk_dooraapner: "tilgjengelig for rullestol, unngå sammenstøt"
  kilde: "TEK17 § 12-4, tek17-12-4.md"
```

**Kilde:** TEK17 § 12-4, tek17-12-4.md

---

### § 12-5: Sikkerhet i bruk

**Sammendrag:** Overordnet funksjonskrav: byggverk skal forebygge fare for skade ved sammenstøt eller fall. Gjelder alltid. Kun ett ledd (funksjonskrav).

**Ledd 1** - Byggverk skal ha utforming som forebygger fare for skade på personer og husdyr ved sammenstøt eller fall.

```yaml
§12-5:
  gjelder_alltid: true
  preaksepterte_ytelser:
    utstikkende_bygningsdeler: "merkes og sikres"
    ledelinjer: "må ikke føre mot utstikkende bygningsdeler"
    overflatebelegg: "ikke glatt i tørr eller våt frostfri tilstand"
    nivaforskjeller_merking: "nivåforskjeller som utgjør fare merkes"
    nivaforskjeller_rekkverk: "nivåforskjeller > 0.5 m sikres med rekkverk eller annen forsvarlig måte"
  kilde: "TEK17 § 12-5(1), tek17-12-5.md"
```

**ProjectProfile-felt som styrer:** Ingen - gjelder alltid.

**Kilde:** TEK17 § 12-5, tek17-12-5.md

---

### § 12-6: Kommunikasjonsvei

**Sammendrag:** Krav til kommunikasjonsveier. Ledd 1-4 gjelder alltid. Ledd 5 gir tilleggskrav for tilgjengelig boenhet. Ledd 6 gir tilleggskrav for UU-byggverk.

**Ledd 1** - Sikre og brukbare. Gjelder alltid (ikke internt i boenhet).

```yaml
§12-6:
  ledd_1:
    gjelder_alltid: true
    preaksepterte_ytelser:
      hindringer: "ingen utstikkende bygningselementer, kanter, søyler i kommunikasjonsvei"
      skilt_fri_hoyde_under: { verdi: 2.25, enhet: "m" }  # skilt fra tak/vegg
    kilde: "TEK17 § 12-6(1), tek17-12-6/ledd1.md"
```

**Ledd 2** - Lette å finne og orientere seg i. Gjelder alltid.

**Ledd 3** - Nivåforskjeller tydelig merket med belysning. Gjelder alltid.

**Ledd 4** - Åpninger i gulv sikres. Gjelder alltid.

**Ledd 5** - Tilgjengelig boenhet:

```yaml
§12-6:
  ledd_5:
    betingelse: "har_boenhet == true AND (krav_om_heis == true ELLER hovedfunksjoner_paa_inngangsplan)"
    krav:
      trinnfritt: true
      korridor_fri_bredde: { verdi: 1.5, enhet: "m" }
      smalere_strekninger:
        betingelse: "under 5.0 m uten dør"
        fri_bredde: { verdi: 1.2, enhet: "m" }
      lange_korridorer:
        definisjon: "30 m eller mer"
        moeteplass_bredde: { verdi: 1.8, enhet: "m" }
        moeteplass_lengde: { verdi: 2.0, enhet: "m" }
  kilde: "TEK17 § 12-6(5), tek17-12-6/ledd5-a.md, tek17-12-6/ledd5-b.md"
```

**Ledd 6** - Universell utforming:

```yaml
§12-6:
  ledd_6:
    betingelse: "offentlig_tilgjengelig == true"
    krav:
      trinnfritt: true
      maks_stigning: "1:15"
      korridor_fri_bredde: { verdi: 1.5, enhet: "m" }
      smalere_strekninger:
        betingelse: "under 5.0 m uten dør"
        fri_bredde: { verdi: 1.2, enhet: "m" }
      skilt_luminanskontrast_tekst: { verdi: 0.8, enhet: "ratio" }
      etasjetall_visuelt_og_taktilt: true
      auditiv_info_suppleres_visuelt: true
      soeyler_luminanskontrast: { verdi: 0.4, enhet: "ratio" }  # til omgivelsene
      soeyler_merking_luminanskontrast: { verdi: 0.8, enhet: "ratio" }  # alternativ: merking i to høyder
      store_rom: "definert gangsone eller ledelinje"
  kilde: "TEK17 § 12-6(6), tek17-12-6/ledd6-b.md til ledd6-h.md"
```

**Kilde:** TEK17 § 12-6, tek17-12-6/ (undermapper ledd1-ledd6-h)

---

### § 12-7: Krav til utforming av rom og annet oppholdsareal

**Sammendrag:** Romhøyder, tilgjengelighet i rom, UU-krav for rom.

**Ledd 1** - Utforming tilpasset funksjon. Gjelder alltid.

**Ledd 2** - Romhøyder i boenheter:

```yaml
§12-7:
  ledd_2_romhoyde_bolig:
    varig_opphold: { verdi: 2.4, enhet: "m" }
    ikke_varig_opphold: { verdi: 2.2, enhet: "m" }
    frittstaaende_under_30m2:
      betingelse: "bra <= 30 AND boenheter == 1 AND etasjer == 1 AND ikke kjeller AND bygningshoyde <= 4.5"
      romhoyde: { verdi: 2.2, enhet: "m" }
    fritidsbolig_en_boenhet:
      romhoyde: { verdi: 2.2, enhet: "m" }
    deler_av_rom: "kan ha lavere høyde der det ikke påvirker funksjon"
    deler_av_rom_preakseptert:
      varig_opphold_horisontal_himling: { verdi: 2.2, enhet: "m" }
      skraa_himling: "kan være lavere enn 2.2 m"
  kilde: "TEK17 § 12-7(2), tek17-12-7.md"
```

**Ledd 3** - Bruksendring tilleggsdel til hoveddel: romhøyde kan være lavere enn 2.4 m.

```yaml
§12-7:
  ledd_3_bruksendring:
    betingelse: "prosjekt_kontekst == bruksendring"
    tilleggsdel_til_hoveddel:
      verdi: 2.20
      enhet: "m"
    omsøkt_for_2011_07_01:
      verdi: 2.00
      enhet: "m"
  kilde: "TEK17 § 12-7(3), tek17-12-7.md"
```

**Ledd 4** - Tilgjengelig boenhet: dimensjonert for rullestol på inngangsplan.

```yaml
§12-7:
  ledd_4_tilgjengelig_boenhet:
    betingelse: "tilgjengelig_boenhet"
    krav:
      trinnfri_tilgang: true
      snuareal_rullestol:
        snusirkel_diameter: { verdi: 1.5, enhet: "m" }
        alternativ_snurektangel: "1.3 m x 1.8 m"
        studentbolig_snusirkel: { verdi: 1.3, enhet: "m" }
        ikke_overlappe_slagareal: true
      fri_passasje_til_door_og_vindu: { verdi: 0.9, enhet: "m" }  # utenfor møbleringssone, varig opphold
  kilde: "TEK17 § 12-7(4), tek17-12-7.md"
```

**Ledd 5** - UU-byggverk: likestilt deltakelse, trinnfri, snuareal.

```yaml
§12-7:
  ledd_5_uu:
    betingelse: "offentlig_tilgjengelig == true"
    snuareal_rullestol:
      snusirkel_diameter: { verdi: 1.5, enhet: "m" }
      ikke_overlappe_slagareal: true
  kilde: "TEK17 § 12-7(5), tek17-12-7.md"
```

**Ledd 6** - UU: resepsjon eller informasjonstavle der nødvendig.

**Ledd 7** - UU med mange rom med samme funksjon: tilstrekkelig at 1/10 er universelt utformet.

```yaml
§12-7:
  ledd_7_uu_forholdstall:
    betingelse: "offentlig_tilgjengelig == true AND mange_rom_med_samme_funksjon"
    andel_uu: "1/10"
    unntak: "gjelder ikke der forutsatt bruk tilsier flere/alle"
  kilde: "TEK17 § 12-7(7), tek17-12-7.md"
```

**Kilde:** TEK17 § 12-7, tek17-12-7.md

**Tvetydigheter:** Ingen konkrete krav til minste romstørrelse (veiledningen bekrefter dette eksplisitt).

---

### § 12-8: Entré og garderobe

**Sammendrag:** Krav til entré i tilgjengelig boenhet, og garderobe i UU-byggverk.

**Ledd 1** - Tilgjengelig boenhet:

```yaml
§12-8:
  ledd_1:
    betingelse: "tilgjengelig_boenhet"
    krav:
      fri_passasje_utenfor_mobleringssone: { verdi: 0.9, enhet: "m" }
      snuareal_utenfor_slagareal:
        snusirkel: { verdi: 1.5, enhet: "m" }  # diameter
        alternativ_snurektangel: "1.3 m x 1.8 m"
        studentbolig_snusirkel: { verdi: 1.3, enhet: "m" }
  kilde: "TEK17 § 12-8(1), tek17-12-8.md"
```

**Ledd 2** - UU: 1/10 av garderober med betjeningshøyde maks 1.2 m.

```yaml
§12-8:
  ledd_2:
    betingelse: "offentlig_tilgjengelig == true"
    andel_garderober_tilgjengelig: "1/10"
    betjeningshoyde_maks: { verdi: 1.2, enhet: "m" }
  kilde: "TEK17 § 12-8(2), tek17-12-8.md"
```

---

### § 12-9: Bad og toalett

**Sammendrag:** Tilgjengelighetskrav for bad/toalett i boenheter og UU-byggverk.

**Ledd 1** - Alle boenheter (med tilgjengelighetskrav):

```yaml
§12-9:
  ledd_1:
    betingelse: "har_boenhet == true (med mindre unntak etter § 1-2 eller § 12-2(2))"
    krav:
      snuareal_foran_toalett:
        snusirkel_diameter: { verdi: 1.5, enhet: "m" }
        alternativ_snurektangel: "1.3 m x 1.8 m"
        studentbolig: { verdi: 1.3, enhet: "m" }  # diameter
      fri_plass_en_side_toalett: { verdi: 0.9, enhet: "m" }
      fri_plass_andre_side_toalett: { verdi: 0.2, enhet: "m" }
      fri_passasje_til_toalett: { verdi: 0.9, enhet: "m" }
      trinnfri_dusjsone: true
      fri_passasje_til_dusjsone: { verdi: 0.9, enhet: "m" }
      festemulighet_vegg_dusj_toalettsone: "opp til 1.8 m over gulv"
  kilde: "TEK17 § 12-9(1), tek17-12-9.md"
```

**Ledd 2** - UU-byggverk (1/10 og minst ett per etasje med bad/toalett):

```yaml
§12-9:
  ledd_2:
    betingelse: "offentlig_tilgjengelig == true"
    andel: "1/10 og minst ett per etasje"
    krav:
      luminanskontrast_gulv_vegg: { verdi: 0.4, enhet: "ratio" }  # minimum
      luminanskontrast_utstyr: { verdi: 0.4, enhet: "ratio" }  # til gulv og vegg
      fri_plass_begge_sider_toalett: { verdi: 0.9, enhet: "m" }
      haandstotte_begge_sider: true
      fri_passasje_til_toalett: { verdi: 0.9, enhet: "m" }
      snuareal_snusirkel: { verdi: 1.5, enhet: "m" }
      fri_plass_under_servant: { verdi: 0.67, enhet: "m" }  # høyde, 0.5 m dybde
      dusjsone:
        trinnfri: true
        storrelse: "1.6 m x 1.3 m"
        dusj_regulerbar_hoyde: true
        festemulighet: true
  kilde: "TEK17 § 12-9(2), tek17-12-9.md"
```

---

### § 12-10: Bod og oppbevaringsplass

**Sammendrag:** Krav til oppbevaring i boenheter.

**Ledd 1** - Tilstrekkelig plass for klær og mat. Gjelder alle boenheter.

**Ledd 2** - Bod/oppbevaringsplass:

```yaml
§12-10:
  ledd_2:
    betingelse: "har_boenhet == true"
    bod_areal:
      standard: { verdi: 5.0, enhet: "m²" }
      boenheter_inntil_50m2: { verdi: 2.5, enhet: "m²" }
    kan_deles: "i to enheter"
  kilde: "TEK17 § 12-10(2), tek17-12-10.md"
```

**Ledd 3** - Tilgjengelig boenhet: trinnfri atkomst til bod, tilgjengelig ved bruk av rullestol.

**Kilde:** TEK17 § 12-10, tek17-12-10.md

---

### § 12-11: Balkong, terrasse og lignende

**Sammendrag:** Sikkerhet og tilgjengelighet for uteplasser.

**Ledd 1** - Tilfredsstillende sikkerhet og brukskvalitet. Gjelder alltid.

**Ledd 2** - Nivåforskjeller > 0.5 m: rekkverk jf § 12-15.

**Ledd 3** - Tilgjengelig boenhet og UU:

```yaml
§12-11:
  ledd_3:
    betingelse: "tilgjengelig_boenhet ELLER offentlig_tilgjengelig == true"
    krav:
      trinnfri_atkomst: "i arbeids/publikumsbygninger og på boenhetens inngangsplan"
      snuareal_rullestol:
        tilgjengelig_boenhet:
          snusirkel: { verdi: 1.5, enhet: "m" }
          alternativ_snurektangel: "1.3 m x 1.8 m"
          studentbolig: { verdi: 1.3, enhet: "m" }
        uu_byggverk:
          snusirkel: { verdi: 1.5, enhet: "m" }
      snuareal_ikke_overlappe_slagareal: true
  kilde: "TEK17 § 12-11(3), tek17-12-11.md"
```

---

### § 12-12: Avfallssystem og kildesortering

**Sammendrag:** Kildesortering og tilgjengelig avfallssystem.

**Ledd 1** - Tilrettelegging for kildesortering. Gjelder alltid. Ikke sjenerende støy, lukt eller ulempe.

```yaml
§12-12:
  ledd_1:
    gjelder_alltid: true
    preaksepterte_ytelser:
      dimensjonering: "etter virksomhet, antall boenheter, sorteringsfraksjoner og innsamlingsintervall"
    kilde: "TEK17 § 12-12(1), tek17-12-12.md"
```

**Ledd 2** - Tilgjengelig boenhet og UU:

```yaml
§12-12:
  ledd_2:
    betingelse: "tilgjengelig_boenhet ELLER offentlig_tilgjengelig == true"
    krav:
      trinnfri_atkomst: true
      innkasthoyde_maks: { verdi: 1.2, enhet: "m" }
      avstand_maks: { verdi: 100, enhet: "m" }  # fra inngang/boenhet
      luminanskontrast_innkastluke: { verdi: 0.4, enhet: "ratio" }
  kilde: "TEK17 § 12-12(2), tek17-12-12.md"
```

---

### § 12-13: Dør, port og lignende

**Sammendrag:** Krav til dører: bredder, høyder, tilgjengelighet.

**Ledd 1** - Lett å se og bruke, ikke skade. Gjelder alltid.

**Ledd 2** - Bredde- og høydekrav:

```yaml
§12-13:
  ledd_2:
    gjelder_alltid: true
    fri_bredde:
      inngangsdor_og_kommunikasjonsvei: { verdi: 0.86, enhet: "m" }
      mange_personer: { verdi: 1.16, enhet: "m" }
      internt_i_boenhet: { verdi: 0.76, enhet: "m" }
      uu_internt: { verdi: 0.86, enhet: "m" }
      bad_overnattingsrom_unntak_uu: { verdi: 0.76, enhet: "m" }  # jf § 12-7(7))
    fri_hoyde: { verdi: 2.0, enhet: "m" }
    badstue_kjolerom_fryserom: "slå ut, åpnes fra innsiden uten nøkkel"
  kilde: "TEK17 § 12-13(2), tek17-12-13.md"
```

**Ledd 3** - Tilgjengelig boenhet:

```yaml
§12-13:
  ledd_3:
    betingelse: "tilgjengelig_boenhet"
    krav:
      aapningskraft_maks: { verdi: 30, enhet: "N" }  # dører til/i atkomst- og rømningsveier
      automatisk_dooraapner:
        betjeningshoyde: "0.8 m til 1.2 m"
        plassering: "utenfor slagradius"
        avstand_fra_hjorne: { verdi: 0.5, enhet: "m" }  # (bryter)
      terskler: "trinnfrie"
      fri_sideplass_manuell_door: { verdi: 0.3, enhet: "m" }  # ved låskant begge sider
      fri_sideplass_door_med_belastning:
        mot_deg: { verdi: 0.5, enhet: "m" }
        fra_deg: { verdi: 0.3, enhet: "m" }
  kilde: "TEK17 § 12-13(3), tek17-12-13.md"
```

**Ledd 4** - UU (tillegg):

```yaml
§12-13:
  ledd_4:
    betingelse: "offentlig_tilgjengelig == true"
    krav:
      aapningskraft_gjelder: "kun hovedatkomstvei og hovedrømningsvei"
      door_luminanskontrast: { verdi: 0.4, enhet: "ratio" }  # til omliggende vegger
  kilde: "TEK17 § 12-13(4), tek17-12-13.md"
```

---

### § 12-14: Trapp

**Sammendrag:** Detaljerte krav til trapper. Ledd 1 generelt, ledd 2 hovedtrapp (flere boenheter), ledd 3 UU, ledd 4 håndløpergrep, ledd 5 unntak.

**Ledd 1** - Generelle krav (alle trapper):

```yaml
§12-14:
  ledd_1:
    gjelder_alltid: true
    haandloper_begge_sider: true
    haandloper_hoyde: "0.8 m til 0.9 m over gulv/trinn"
    jevn_stigning: true
    inntrinn_ganglinje_min: { verdi: 0.25, enhet: "m" }
    trappeformel: "2 opptrinn + 1 inntrinn = 620 mm +/- 20 mm"
    repos_ved_hoydeforskjell_over: { verdi: 3.3, enhet: "m" }
    repos_dybde_min: "minst lik trappeløpets bredde"
    repos_uten_retningsendring_min: { verdi: 1.8, enhet: "m" }
    sklisikker_overflate: true
    rett_loep:
      bredde_generell: { verdi: 0.90, enhet: "m" }
      fri_hoyde_generell: { verdi: 2.1, enhet: "m" }
      bredde_internt_boenhet: { verdi: 0.80, enhet: "m" }
      fri_hoyde_internt_boenhet: { verdi: 2.0, enhet: "m" }
    svingt_trapp_tillegg_bredde: { verdi: 0.10, enhet: "m" }  # utover rett-løp-kravet
    avstand_door_trapp: { verdi: 0.5, enhet: "m" }  # 0.3 m internt i boenhet)
  kilde: "TEK17 § 12-14(1), tek17-12-14.md"
```

**Ledd 2** - Hovedtrapper (betjener flere boenheter):

```yaml
§12-14:
  ledd_2:
    betingelse: "trapp betjener mer enn 1 boenhet"
    bredde_rett_loep: { verdi: 1.10, enhet: "m" }
    fri_hoyde: { verdi: 2.1, enhet: "m" }
    haandloper:
      en_hoyde: { verdi: 0.8, enhet: "m" }
      to_hoyder: "0.9 m og 0.7 m"
      fores_utover_trinn: true
      avrundet_avslutning: true
      avsluttes_min_paa_repos: { verdi: 0.3, enhet: "m" }
    inntrinn_markering:
      luminanskontrast: { verdi: 0.8, enhet: "ratio" }
      dybde_maks: { verdi: 0.04, enhet: "m" }
      hele_bredden: true
    repos_dybde_min: { verdi: 1.5, enhet: "m" }  # fra trinnforkant/rekkverk til vegg)
    svingt_trapp_indre_ganglinje_min: { verdi: 0.15, enhet: "m" }
    svingt_romningsvei_mange_personer: { verdi: 0.20, enhet: "m" }
  kilde: "TEK17 § 12-14(2), tek17-12-14.md"
```

**Ledd 3** - UU-trapper:

```yaml
§12-14:
  ledd_3:
    betingelse: "offentlig_tilgjengelig == true"
    hovedtrapp_rett_loep_bredde: { verdi: 1.20, enhet: "m" }
    haandloper_luminanskontrast: { verdi: 0.8, enhet: "ratio" }
    haandloper_forbi_trinn: { verdi: 0.3, enhet: "m" }
    etasjeangivelse_paa_haandloper: true
    farefelt:
      plassering: "foran øverste trappetrinnet"
      luminanskontrast: { verdi: 0.8, enhet: "ratio" }
      taktilt: true
    oppmerksomhetsfelt:
      plassering: "foran og inntil nederste trinnet"
      luminanskontrast: { verdi: 0.8, enhet: "ratio" }
      taktilt: true
  kilde: "TEK17 § 12-14(3), tek17-12-14.md"
```

**Ledd 4** - Håndløpergrep (tilgj. boenhet + UU):

```yaml
§12-14:
  ledd_4:
    betingelse: "tilgjengelig_boenhet ELLER offentlig_tilgjengelig == true"
    rund_haandloper_diameter: "40 til 45 mm"
    oval_flat_haandloper_omkrets: "100 til 150 mm"
    fri_avstand_vegg: { verdi: 45, enhet: "mm" }
  kilde: "TEK17 § 12-14(4), tek17-12-14.md"
```

**Ledd 5** - Unntak: (a) amfi/tribuner: ikke krav om håndløper begge sider; (b) driftstrapper unntatt (men ikke i rømningsvei).

---

### § 12-15: Utforming av rekkverk

**Sammendrag:** Rekkverkshøyder og åpningskrav.

```yaml
§12-15:
  gjelder_alltid: true
  ledd_2:
    trapper_og_ramper:
      hoyde_min: { verdi: 0.9, enhet: "m" }  # over gulv/trinn
  ledd_3:
    balkonger_terrasser_tribuner:
      nivaforskjell_over_10m: { verdi: 1.2, enhet: "m" }
      nivaforskjell_inntil_10m: { verdi: 1.0, enhet: "m" }
  ledd_4:
    nivaforskjell_under_3m: "kan sikres på annen forsvarlig måte"
  ledd_5:
    aapninger:
      maks_opptil_0_75m: { verdi: 0.10, enhet: "m" }
      rekkverk_over_1m_aapning_maks: { verdi: 0.10, enhet: "m" }  # opp til 0.25 m under topp
      horisontal_avstand_bygningsdel_rekkverk: { verdi: 0.05, enhet: "m" }  # maks
  kilde: "TEK17 § 12-15, tek17-12-15.md"
```

---

### § 12-16: Rampe

**Sammendrag:** Krav til ramper - bredde, stigning, håndløper, UU-markering.

```yaml
§12-16:
  gjelder_alltid: true
  ledd_1:
    bredde_min: { verdi: 0.9, enhet: "m" }
  ledd_2:
    stigning_maks: "1:15"
    stigning_under_3m: "1:12"
    hvileplan_per_hoyde: { verdi: 1.0, enhet: "m" }  # høydeforskjell
    hvileplan_lengde: { verdi: 1.5, enhet: "m" }
  ledd_3:
    haandloper_begge_sider: true
    haandloper_en_hoyde: { verdi: 0.8, enhet: "m" }
    haandloper_to_hoyder: "0.9 m og 0.7 m"
    haandloper_grep:
      rund_diameter: "40 til 45 mm"
      oval_flat_omkrets: "100 til 150 mm"
      fri_avstand_vegg: { verdi: 45, enhet: "mm" }
    uu_haandloper_luminanskontrast: { verdi: 0.8, enhet: "ratio" }
  ledd_4:
    betingelse: "offentlig_tilgjengelig == true"
    markering_begynnelse:
      luminanskontrast: { verdi: 0.8, enhet: "ratio" }
      bredde_min: { verdi: 40, enhet: "mm" }
  kilde: "TEK17 § 12-16, tek17-12-16.md"
```

---

### § 12-17: Vindu og andre glassfelt

**Sammendrag:** Sikringskrav for glassfelt, kontrastmerking, barnesikring.

**Ledd 1** - Sikring mot sammenstøt/fall opp til 0.8 m over gulv:

```yaml
§12-17:
  ledd_1:
    sikring_hoyde: { verdi: 0.8, enhet: "m" }  # over gulv
    metoder: "brystning, personsikkerhetsrute, annen forsvarlig metode"
    boenhet:
      glassfelt_mot_balkong_terrasse: "alltid sikres"
      yttervegg_fra_hoyde: { verdi: 6.6, enhet: "m" }  # over terreng
    uu_byggverk:
      yttervegg_over_terreng: "alltid sikres"
      skoler_barnehager: "alle glassfelt der barn kan oppholde seg"
    inngangsparti_kommunikasjonsvei: "sikres i ferdselsretning (alle byggverk)"
  ledd_2:
    kontrastmerking:
      hoyder_senter: "0.9 m og 1.5 m over gulvet"
      synlig_begge_sider: true
      ulikt_monster_door_vs_glassfelt: true
  ledd_3:
    barnesikring:
      fra_hoyde: { verdi: 3.3, enhet: "m" }  # over terreng
      betingelse: "byggverk der barn kan oppholde seg"
      maks_aapning_underkant: { verdi: 0.08, enhet: "m" }  # luftestilling)
  kilde: "TEK17 § 12-17, tek17-12-17.md"
```

---

### § 12-18: Skilt, styrings- og betjeningspanel, håndtak, armaturer

**Sammendrag:** Krav til lesbarhet, betjeningshøyder.

**Ledd 1** - Enkle å forstå og betjene. Gjelder alltid.

**Ledd 2** - Luminanskontrast tekst/bakgrunn min 0.8. Viktig info tilgjengelig med tekst og lyd (taktilt kan erstatte lyd).

**Ledd 3** - Tilgjengelig boenhet og UU:

```yaml
§12-18:
  ledd_3:
    betingelse: "tilgjengelig_boenhet ELLER offentlig_tilgjengelig == true"
    betjeningspanel_hoyde: "0.8 m til 1.2 m"
    haandtak_hoyde: "0.8 m til 1.2 m"
    armatur_servanter_dusjer:
      betingelse: "offentlig_tilgjengelig == true (ikke tilgjengelig boenhet)"
      en_haand: true
      dusj_termostat: true
    vinduer:
      betingelse: "tilgjengelig_boenhet ELLER arbeidsbygning (ikke publikum)"
      en_haand: true
      liten_kraft: true
      naas_fra_sittende: true
    stikkontakter:
      avstand_fra_hjorne_min: { verdi: 0.5, enhet: "m" }
  kilde: "TEK17 § 12-18(3), tek17-12-18.md"
```

---

## 1.3 Tilgjengelig boenhet - samlet oversikt

Tilgjengelig boenhet utløses av § 12-2. Her er alle konkrete krav samlet:

```yaml
tilgjengelig_boenhet_krav:
  utloses_av: "§ 12-2 (krav_om_heis == true, eller hovedfunksjoner på inngangsplan)"
  §12-4_ledd_2: "trinnfritt inngangsparti, horisontalt felt 1.5x1.5 m, oppmerksomhetsfelt, belysning"
  §12-6_ledd_5: "trinnfri kommunikasjonsvei, korridor 1.5 m bred"
  §12-7_ledd_4: "trinnfri tilgang, snuareal 1.5 m sirkel, fri passasje 0.9 m"
  §12-8_ledd_1: "entré: fri passasje 0.9 m, snuareal utenfor slagareal"
  §12-9_ledd_1: "bad: snuareal foran toalett, 0.9 m + 0.2 m fri plass, trinnfri dusj"
  §12-10_ledd_3: "trinnfri atkomst til bod"
  §12-11_ledd_3: "trinnfri balkong/terrasse på inngangsplan, snuareal"
  §12-12_ledd_2: "avfallssystem: trinnfritt, innkast maks 1.2 m"
  §12-13_ledd_3: "dører: maks 30 N, automatisk døråpner 0.8-1.2 m, trinnfrie terskler, sideplass"
  §12-14_ledd_4: "håndløpergrep: rund 40-45 mm, fri avstand vegg 45 mm"
  §12-18_ledd_3: "betjeningspanel/håndtak 0.8-1.2 m, vinduer én hånd"
```

---

## 1.4 Testscenarioer Kap 12

### Scenario 1: Enebolig

```
Input:
  brukskategori: 1
  bra: 150
  etasjer: 1
  krav_om_heis: false
  offentlig_tilgjengelig: false
  boenheter: 1

Avledet:
  har_boenhet: true
  tilgjengelig_boenhet: true (hovedfunksjoner på inngangsplan, § 12-2(3))
    (forutsatt at gangatkomst IKKE oppfyller § 8-5(2) bratt terreng)

Gjeldende krav:
  § 12-1(1): Planløsning tilpasset funksjon.
  § 12-2(3): Tilgjengelig på inngangsplan.
  § 12-4(1): Inngangsparti synlig/sikkert.
  § 12-4(2): Trinnfritt, horisontalt felt 1.5x1.5 m, oppmerksomhetsfelt.
  § 12-5: Sikkerhet i bruk.
  § 12-6(1-5): Kommunikasjonsvei inkl. trinnfri, korridor 1.5 m.
  § 12-7(2): Romhøyde varig opphold ≥ 2.4 m, øvrig ≥ 2.2 m.
  § 12-7(4): Snuareal Ø1.5 m, fri passasje 0.9 m.
  § 12-8(1): Entré: passasje 0.9 m, snuareal.
  § 12-9(1): Bad: snuareal, 0.9+0.2 m, trinnfri dusj.
  § 12-10(2): Bod 5.0 m². Ledd 3: trinnfri atkomst.
  § 12-11(2-3): Rekkverk ved nivåforskjell > 0.5 m, trinnfri balkong.
  § 12-13(2): Dørbredde internt 0.76 m, inngang 0.86 m.
  § 12-13(3): Åpningskraft 30 N, trinnfrie terskler.
  § 12-14(1): Trappekrav generelle (bredde 0.80 m internt, inntrinn 0.25 m).
  § 12-15: Rekkverk 0.9 m i trapp, 1.0 m balkong.
  § 12-17(1a): Glassfelt mot balkong sikres.
  § 12-18(3): Betjeningspanel/håndtak 0.8-1.2 m.
```

### Scenario 2: Boligblokk

```
Input:
  brukskategori: 1
  bra: 2000
  etasjer: 4
  krav_om_heis: true
  offentlig_tilgjengelig: false
  boenheter: 20

Avledet:
  har_boenhet: true
  tilgjengelig_boenhet: true (§ 12-2(1), bygning med heiskrav)
  er_boligblokk: true

Gjeldende krav (tillegg utover scenario 1):
  § 12-3(2): Heis, minst én stol 1.1 x 2.1 m.
  § 12-2(2): Boenheter ≤ 50 m² - 50 % unntak mulig.
  § 12-14(2): Hovedtrapp 1.10 m bred, håndløper i to høyder,
              inntrinn-markering lum.kontrast 0.8, repos 1.5 m.
  § 12-17(1a): Glassfelt i yttervegg fra 6.6 m sikres.
  § 12-17(3): Barnesikring fra 3.3 m.
```

### Scenario 3: Kontorbygg

```
Input:
  brukskategori: 3
  bra: 800
  etasjer: 3
  offentlig_tilgjengelig: true
  krav_om_heis: true

Avledet:
  har_boenhet: false

Gjeldende krav (UU-spor):
  § 12-1(2): Universell utforming.
  § 12-3(1): Heis, minst én stol 1.1 x 2.1 m (3 etasjer).
  § 12-4(2): Trinnfritt, oppmerksomhetsfelt, belysning.
  § 12-6(6): Trinnfri, stigning maks 1:15, korridor 1.5 m,
             skilt lum.kontrast 0.8, etasjetall visuelt+taktilt.
  § 12-7(5): Snuareal Ø1.5 m.
  § 12-7(7): 1/10 av rom med samme funksjon UU.
  § 12-8(2): 1/10 garderober betjening maks 1.2 m.
  § 12-9(2): 1/10 bad/toalett UU (begge sider 0.9 m, dusj 1.6x1.3 m).
  § 12-13(2c): Dører internt 0.86 m.
  § 12-13(4): Dør lum.kontrast 0.4, åpningskraft 30 N hovedatkomst.
  § 12-14(3): Hovedtrapp 1.20 m, håndløper lum.kontrast 0.8,
              fare/oppmerksomhetsfelt.
  § 12-16(4): Rampemarkering lum.kontrast 0.8.
  § 12-17(1b): Alle glassfelt yttervegg over terreng sikres.
  § 12-18(3): Betjeningshøyde 0.8-1.2 m, armatur én hånd, termostat dusj.
  § 13-6(4): Lyd- og taleoverføringsutstyr.
```

---

# DEL 2: Kap 13 - Inneklima og helse

## 2.1 Kapitteloversikt

**Hva regulerer kapittelet?**
Kap 13 regulerer ventilasjon, termisk inneklima, radon, lyd/vibrasjoner, dagslys, utsyn, fukt (grunn, nedbør, inneluft, byggfukt), våtrom, og rengjøring. Kapittelet har to hovedspor for ventilasjon: § 13-2 (bolig) og § 13-3 (publikum/arbeid).

**Relevante ProjectProfile-felt:**
- `brukskategori` - bestemmer om § 13-2 eller § 13-3 gjelder
- `offentlig_tilgjengelig` - utløser § 13-3 og unntak i §§ 13-4, 13-7, 13-8
- `bra` - brukes i beregning av ventilasjonsmengder

**Hovedakse:** `brukskategori` (bolig vs. publikum/arbeid) + romtype (for Lag 3).

---

## 2.2 Seksjon-for-seksjon analyse

### § 13-1: Generelle krav til ventilasjon

**Sammendrag:** Overordnet funksjonskrav til ventilasjon. 7 ledd. Gjelder alltid.

**Ledd 1** - Ventilasjon tilpasset rom, bruk, forurensning/fukt. Gjelder alltid.

**Ledd 2** - Tilluftskvalitet sikres, uteluft renses ved behov.

**Ledd 3** - Tilpasset forurensningsbelastning fra personer.

**Ledd 4** - Luft skal ikke føres fra rom med lavere til rom med høyere luftkvalitet.

**Ledd 5** - Luftinntak/avkast plasseres slik at forurensning ikke tilbakeføres.

**Ledd 6** - Omluft: ikke benyttes der den forurenser rom med mennesker.

**Ledd 7** - Produkter til byggverk: ingen eller lav forurensning til inneluft.

```yaml
§13-1:
  ledd_2_soneinndeling:
    gul_sone:
      svevestov_PM10: "35-50 µg/m³ 7 døgn per år"
      nitrogendioksid_NO2: "40 µg/m³ vintermiddel"
    rod_sone:
      svevestov_PM10: "> 50 µg/m³ 7 døgn per år"
      nitrogendioksid_NO2: "40 µg/m³ årsmiddel"
  kilde: "TEK17 § 13-1, tek17-13-1.md"
```

**ProjectProfile-felt:** Ingen spesifikke - gjelder alltid.

---

### § 13-2: Ventilasjon i boligbygning

**Sammendrag:** Ventilasjonsluftmengder for boliger. Kritisk tabell.

**Ledd 1** - Gjennomsnittlig frisklufttilførsel ved bebodd boenhet.

**Ledd 2** - Soverom.

**Ledd 3** - Rom ikke for varig opphold.

**Ledd 4** - Avtrekk kjøkken, toalett, våtrom.

```yaml
§13-2:
  betingelse: "brukskategori == 1 (bolig)"
  ledd_1:
    gjennomsnittlig_friskluft_bebodd:
      verdi: 1.2
      enhet: "m³/h per m²"
      betingelse: "boenhet er bebodd"
      kilde: "TEK17 § 13-2(1), tek17-13-2.md"
  ledd_2:
    soverom:
      friskluft_per_sengeplass: { verdi: 26, enhet: "m³/h" }
      betingelse: "rommet er i bruk"
      kilde: "TEK17 § 13-2(2), tek17-13-2.md"
  ledd_3:
    ikke_varig_opphold:
      friskluft: { verdi: 0.7, enhet: "m³/h per m²" }
      kilde: "TEK17 § 13-2(3), tek17-13-2.md"
  ledd_4_avtrekk:
    kjoekken:
      grunnventilasjon: { verdi: 36, enhet: "m³/h" }
      forsert: { verdi: 108, enhet: "m³/h" }
      kilde: "TEK17 § 13-2(4), tek17-13-2.md Tabell 1"
    bad:
      grunnventilasjon: { verdi: 54, enhet: "m³/h" }
      forsert: { verdi: 108, enhet: "m³/h" }
      kilde: "TEK17 § 13-2(4), tek17-13-2.md Tabell 1"
    toalett:
      grunnventilasjon: { verdi: 36, enhet: "m³/h" }
      forsert: { verdi: 36, enhet: "m³/h" }
      kilde: "TEK17 § 13-2(4), tek17-13-2.md Tabell 1"
    vaskerom:
      grunnventilasjon: { verdi: 36, enhet: "m³/h" }
      forsert: { verdi: 72, enhet: "m³/h" }
      kilde: "TEK17 § 13-2(4), tek17-13-2.md Tabell 1"
```

---

### § 13-3: Ventilasjon i byggverk for publikum og arbeidsbygning

**Sammendrag:** Ventilasjonskrav basert på personbelastning + materialbelastning. Kritiske tabeller.

**Ledd 1** - Friskluft per person (lett aktivitet).

**Ledd 2** - Friskluft for materialforurensning.

**Ledd 3** - Avtrekk fra spesialrom.

```yaml
§13-3:
  betingelse: "brukskategori in [2, 3, 4, 5, 6] (ikke bolig)"
  ledd_1:
    friskluft_per_person_lett_aktivitet: { verdi: 26, enhet: "m³/h" }
    kilde_ledd_1: "TEK17 § 13-3(1), tek17-13-3.md"
    dimensjonerende_personbelastning:
      kontorbygning: { verdi: 15, enhet: "m²/person" }  # (bruttoareal)
      salgslokaler: { verdi: 2.0, enhet: "m²/person" }  # (netto publikumsareal)
      undervisningsrom_skoler_barnehager: { verdi: 2.0, enhet: "m²/person" }
      forsamlingslokaler_uten_faste_plasser: { verdi: 0.6, enhet: "m²/person" }
      rom_med_staaplasser: { verdi: 0.3, enhet: "m²/person" }
      serveringssteder: { verdi: 1.4, enhet: "m²/person" }
      kilde: "TEK17 § 13-3(1) preakseptert ytelse, tek17-13-3.md Tabell 1"
  ledd_2:
    materialbelastning:
      i_bruk: { verdi: 2.5, enhet: "m³/h per m²" }
      ikke_i_bruk: { verdi: 0.7, enhet: "m³/h per m²" }
      kilde: "TEK17 § 13-3(2), tek17-13-3.md"
  ledd_3_avtrekk:
    bad_dusj:
      verdi: 54
      enhet: "m³/h per dusj"
      kilde: "TEK17 § 13-3(3), tek17-13-3.md Tabell 2"
    toalett:
      verdi: 36
      enhet: "m³/h per toalettstol/urinal"
      kilde: "TEK17 § 13-3(3), tek17-13-3.md Tabell 2"
    heissjakt:
      verdi: 30
      enhet: "m³/h per m²"
      kilde: "TEK17 § 13-3(3), tek17-13-3.md Tabell 2"
    kjellerrom:
      verdi: 2.5
      enhet: "m³/h per m²"
      kilde: "TEK17 § 13-3(3), tek17-13-3.md Tabell 2"
    garasje_langtid:
      verdi: 3
      enhet: "m³/h per m²"
      kilde: "TEK17 § 13-3(3), tek17-13-3.md Tabell 2"
    garasje_korttid:
      verdi: 6
      enhet: "m³/h per m²"
      kilde: "TEK17 § 13-3(3), tek17-13-3.md Tabell 2"
  dimensjonering: "maks(personbelastning + materialbelastning, prosessbelastning)"
  kilde_dimensjonering: "tek17-13-3.md veiledning til bestemmelsen"
```

---

### § 13-4: Termisk inneklima

**Sammendrag:** Temperaturkrav for rom for varig opphold. Krav om åpningsbart vindu.

**Ledd 1** - Tilrettelegges for helse og komfort. Gjelder rom for varig opphold.

**Ledd 2** - Minst ett vindu/dør åpnes mot uteluft i rom for varig opphold.

**Ledd 3** - Unntak ledd 2 for arbeids-/publikumsbygg der åpningsbare vinduer er uønsket.

```yaml
§13-4:
  anbefalte_operative_temperaturer:
    lett_arbeid: "19-26 °C"
    middels_arbeid: "16-26 °C"
    tungt_arbeid: "10-26 °C"
  temperaturforskjell_fotter_hode_maks: "3-4 °C"
  daglig_variasjon_maks: "ca. 4 °C"
  anbefalt_maks_ved_oppvarming: { verdi: 22, enhet: "°C" }
  ledd_2:
    betingelse: "rom for varig opphold"
    krav: "minst ett vindu/dør åpningsbart mot uteluft"
  ledd_3_unntak:
    betingelse: "offentlig_tilgjengelig == true, åpningsbare vinduer uønsket"
  kilde: "TEK17 § 13-4, tek17-13-4.md (Tabell 1)"
```

**Tvetydigheter:** Temperaturverdiene er anbefalinger, ikke forskriftskrav.

---

### § 13-5: Radon

**Sammendrag:** Radonkrav for bygninger med rom for varig opphold.

```yaml
§13-5:
  ledd_1:
    betingelse: "bygning med rom for varig opphold"
    maks_radonkonsentrasjon: { verdi: 200, enhet: "Bq/m³" }  # (årsmiddelverdi)
  ledd_2:
    radonsperre_mot_grunnen: true
    tilrettelagt_for_trykkreduksjon:
      aktiveringsnivaa: { verdi: 100, enhet: "Bq/m³" }
      tiltak: "radonbrønner eller perforerte rør i kapillærbrytende sjikt"
  ledd_3_unntak:
    - "pilarer/stripefundamenter med gjennomlufting"
    - "bygning som står i vann"
    - "godt ventilerte kryperom"
    - "ventilert grunnplan uten rom for varig opphold, avgrenset med betong"
  kilde: "TEK17 § 13-5, tek17-13-5.md"
```

---

### § 13-6: Lyd og vibrasjoner

**Sammendrag:** Lydkrav (NS 8175:2012 lydklasse C), vibrasjonskrav, lyd-/taleoverføring.

```yaml
§13-6:
  ledd_1:
    krav: "lydklasse C i NS 8175:2012"
    gjelder: "alle byggverk og uteoppholdsareal"
  ledd_2:
    studentboliger:
      luftlydisolasjon_Rw_min: { verdi: 45, enhet: "dB" }  # (mellom boenhet og fellesareal)
  ledd_4:
    betingelse: "offentlig_tilgjengelig == true"
    krav: "lyd- og taleoverføringsutstyr"
    unntak: "dokumentert unødvendig for god taleforståelse"
    moeterom:
      teleslynge_eller_tradlost: true
      andel: "1/10 og minst ett"
    merking: "inngang til rom med forsterket lyd"
  kilde: "TEK17 § 13-6, tek17-13-6.md"
```

---

### § 13-7: Lys

**Sammendrag:** Dagslys- og belysningskrav. 3 ledd. Viktig dagslysfaktor.

**Ledd 1** - Byggverk skal ha tilfredsstillende tilgang på lys. Gjelder alle byggverk.

**Ledd 2** - Rom for varig opphold: tilfredsstillende tilgang på dagslys.

**Ledd 3** - Unntak for arbeids-/publikumsbygg der forutsatt bruk tilsier annet.

**Merk:** Pakken inneholder ingen lux-verdier (belysningsstyrke). Kravene er formulert som dagslysfaktor (prosent) og glassarealformel. NS-EN 12464-1:2011 er referert for beregningsforutsetninger men standarden er ikke inkludert i pakken.

```yaml
§13-7:
  ledd_1: "tilfredsstillende tilgang på lys (alle byggverk)"
  ledd_2:
    betingelse: "rom for varig opphold"
    preaksepterte_ytelser:
      dagslysfaktor_gjennomsnitt: { verdi: 2.0, enhet: "%" }  # (alternativ 1a)
      forenklet_metode_boenhet:  # alternativ 1b
        formel: "Ag >= 0.07 * ABRA / LT"
        forutsetning: "skjerming maks 45 grader fra horisontalplanet"
      forenklet_metode_fritidsbolig:  # alternativ 1c
        formel: "Ag >= 0.1 * ABRA"
      bruksendring:  # alternativ 2
        vindu_hoyde_min: { verdi: 0.60, enhet: "m" }
        vindu_bredde_min: { verdi: 0.50, enhet: "m" }
        sum_hoyde_bredde_min: { verdi: 1.50, enhet: "m" }
  ledd_3_unntak:
    betingelse: "offentlig_tilgjengelig == true, bruk tilsier annet"
  kilde: "TEK17 § 13-7, tek17-13-7.md"
```

---

### § 13-8: Utsyn

**Sammendrag:** Vindu med tilfredsstillende utsyn i rom for varig opphold.

```yaml
§13-8:
  ledd_1:
    betingelse: "rom for varig opphold"
    krav: "vindu med tilfredsstillende utsyn"
    preaksepterte_ytelser:
      boenhet_stue_underkant_glass_maks: { verdi: 1.0, enhet: "m" }
      arbeid_publikum_underkant_glass_maks: { verdi: 1.0, enhet: "m" }
  ledd_2_unntak:
    betingelse: "offentlig_tilgjengelig == true, bruk tilsier annet"
  kilde: "TEK17 § 13-8, tek17-13-8.md"
```

---

### § 13-9: Generelle krav om fukt

**Sammendrag:** Overordnet funksjonskrav for fuktsikring. Kun ett ledd.

**Ledd 1** - Grunnvann, overvann, nedbør, bruksvann og luftfuktighet skal ikke trenge inn og gi fuktskader, soppdannelse eller andre hygieniske problemer.

```yaml
§13-9:
  gjelder_alltid: true
  preaksepterte_ytelser:
    fuktomfintlige_produkter: "holdes tørre under lagring, transport og i byggefasen"
    materialer: "må tåle forventet fuktpåkjenning uten skader/inneklima-konsekvenser"
  kilde: "TEK17 § 13-9, tek17-13-9.md"
```

**ProjectProfile-felt:** Ingen - gjelder alltid.

**Kilde:** TEK17 § 13-9, tek17-13-9.md

---

### § 13-10: Fukt fra grunnen

**Sammendrag:** Tiltak for å lede bort sigevann og hindre fukt i konstruksjoner under terreng. Kun ett ledd. Gjelder alltid.

**Ledd 1** - Rundt bygningsdeler under terreng og under gulvkonstruksjoner på bakken: nødvendige tiltak for å lede bort sigevann og hindre fukt.

```yaml
§13-10:
  gjelder_alltid: true
  preaksepterte_ytelser:
    kapillarbrytende_sjikt: "yttervegger og gulv under/i kontakt med terreng"
    pukk_tykkelse: "minst to ganger kapillær stigehøyde"
    fiberduk: "drenerende masser sikres mot slam"
    vannavvisende_overflate: "vegger og gulv under terreng"
    vanntett: "del av bygning under grunnvannstand"
    drensledning: "tilstrekkelig dybde rundt grunnmur (kan sløyfes i selvdrenerende grunn)"
  kilde: "TEK17 § 13-10, tek17-13-10.md"
```

**ProjectProfile-felt:** Ingen - gjelder alltid.

**Kilde:** TEK17 § 13-10, tek17-13-10.md

---

### § 13-11: Overvann

**Sammendrag:** Terrengfall fra byggverk for å lede bort overvann. Kun ett ledd. Gjelder alltid.

**Ledd 1** - Terreng rundt byggverk skal ha tilstrekkelig fall fra byggverket dersom ikke andre tiltak er utført for å lede bort overvann, inkludert takvann.

```yaml
§13-11:
  gjelder_alltid: true
  preaksepterte_ytelser:
    fall_min: "1:50"  # kilde: tek17-13-11.md
    avstand_fra_vegg: { verdi: 3.0, enhet: "m" }  # kilde: tek17-13-11.md
    alternativ: "fall langs veggen, avskjæringsgrøfter der terreng gjør fall vanskelig"
  kilde: "TEK17 § 13-11, tek17-13-11.md"
```

**ProjectProfile-felt:** Ingen - gjelder alltid.

**Kilde:** TEK17 § 13-11, tek17-13-11.md

---

### § 13-12: Nedbør

**Sammendrag:** Fasade, vindu, dør, tak - beskyttelse mot nedbør. 3 ledd. Gjelder alltid.

**Ledd 1** - Fasadekledning, vindu, dør og gjennomføringer: nedbør som trenger inn dreneres bort, fukt kan tørke ut.

```yaml
§13-12:
  ledd_1:
    gjelder_alltid: true
    preaksepterte_ytelser:
      fasade: "nedbør renner av"
      bak_kledning: "nedbør dreneres raskt ut, fukt tørker ut"
      vindsperresjikt: "bak kledning, hindrer vann videre inn"
    kilde: "TEK17 § 13-12(1), tek17-13-12.md"
```

**Ledd 2** - Tak: tilstrekkelig fall og avløp. Nedbør, snøsmelting og ising skal ikke skade byggverket.

```yaml
§13-12:
  ledd_2:
    gjelder_alltid: true
    preaksepterte_ytelser:
      fall: "tilstrekkelig til at vanndammer ikke oppstår"
      asfalt_takbelegg_min_helning: "1:40"  # kilde: tek17-13-12.md
      nedloep: "vann ledes bort fra konstruksjonen"
      kompakte_tak: "smeltevann ledes fra kaldere til varmere deler, frostfritt nedløp"
      oppkanter: "tilstrekkelige mot tilliggende konstruksjoner"
    kilde: "TEK17 § 13-12(2), tek17-13-12.md"
```

**Ledd 3** - Luftede takkonstruksjoner: vanntett undertak der kondens eller utetthet kan oppstå.

```yaml
§13-12:
  ledd_3:
    gjelder_alltid: true
    preaksepterte_ytelser:
      undertak: "egnet for takkonstruksjonen, hensyn til tekning, takfall og klima"
    kilde: "TEK17 § 13-12(3), tek17-13-12.md"
```

**ProjectProfile-felt:** Ingen - gjelder alltid.

**Kilde:** TEK17 § 13-12, tek17-13-12.md

---

### § 13-13: Fukt fra inneluft

**Sammendrag:** Ingen fuktskader fra kondensert vanndamp. Kun ett ledd. Gjelder alltid.

**Ledd 1** - Bygningsdeler og konstruksjoner skal prosjekteres og utføres slik at det ikke oppstår fuktskader på grunn av kondensert vanndamp fra inneluften.

```yaml
§13-13:
  gjelder_alltid: true
  preaksepterte_ytelser:
    dampsperre:
      plassering: "varm side av varmeisolasjon"
      sd_verdi_min: { verdi: 10, enhet: "m" }  # vanndampmotstand), kilde: tek17-13-13.md
      skjoter: "lufttette"
    vindsperresjikt:
      plassering: "utsiden av isolasjon"
      egenskap: "mest mulig dampåpent, mot ventilert hulrom"
      skjoter: "lufttette"
    oevrig: "ikke sjikt med stor damptetthet andre steder enn i dampsperresjiktet"
  kilde: "TEK17 § 13-13, tek17-13-13.md"
```

**ProjectProfile-felt:** Ingen - gjelder alltid.

**Kilde:** TEK17 § 13-13, tek17-13-13.md

---

### § 13-14: Byggfukt

**Sammendrag:** Produkter og konstruksjoner skal være tørre ved innbygging/forsegling. Kun ett ledd. Gjelder alltid.

**Ledd 1** - Produkter og konstruksjoner skal være så tørre ved innbygging eller forsegling at det ikke oppstår problemer med soppdannelse, nedbrytning av organiske materialer eller økt avgassing.

```yaml
§13-14:
  gjelder_alltid: true
  preaksepterte_ytelser:
    generelt: "fuktinnhold under kritisk verdi"
    trevirke_maks_fukt: { verdi: 20, enhet: "vektprosent" }  # kilde: tek17-13-14.md
    trevirke_lav_uttoerking: { verdi: 15, enhet: "vektprosent" }  # konstruksjoner mot terreng, kilde: tek17-13-14.md
    pvc_belegg: "fuktnivå under kritisk verdi for aktuell materialkombinasjon (lim/avrettingsmasse)"
  kilde: "TEK17 § 13-14, tek17-13-14.md"
```

**ProjectProfile-felt:** Ingen - gjelder alltid.

**Kilde:** TEK17 § 13-14, tek17-13-14.md

---

### § 13-15: Våtrom og rom med vanninstallasjoner

**Sammendrag:** Detaljerte krav til våtrom (sluk, fall, vanntett sjikt, membran) og øvrige rom med vann.

```yaml
§13-15:
  ledd_2_vaatrom:
    sluk: true
    fall_til_sluk:
      dusjsone_alternativ_1: "1:50 i 0.8 m rundt sluk"
      dusjsone_alternativ_2: "1:100 i nedslagsfeltet, nedsenket min 10 mm"
      ovrig_gulv: "1:100"
    lekkasjevann_synliggjoeres: true
    vanntett_sjikt:
      dekker: "hele våtsone minimum"
      hoyde_over_slukrist: { verdi: 25, enhet: "mm" }
      oppkant_ytterkanter: { verdi: 25, enhet: "mm" }  # over ferdig gulv
      oppkant_dooraapning: { verdi: 15, enhet: "mm" }  # over ferdig gulv
  ledd_3_rom_med_vanninstallasjoner:
    fuktbestandige_materialer: true
    lekkasje_synliggjoeres: true
    innebygd_sisterne: "prefabrikkert kassett eller hulrom med vanntett sjikt"
  kilde: "TEK17 § 13-15, tek17-13-15.md"
```

---

### § 13-16: Rengjøring før bygningen tas i bruk

**Sammendrag:** Overflater rengjort, frie for synlig støv og fett. Kun ett ledd. Gjelder alltid.

**Ledd 1** - Overflater i rom, kanaler og lignende skal være rengjort før bygningen tas i bruk. Overflatene skal være frie for synlig støv og fett.

```yaml
§13-16:
  gjelder_alltid: true
  krav:
    overflater: "frie for synlig støv og fett"
    omfang: "rom, kanaler og lignende"
    tidspunkt: "før bygningen tas i bruk"
  henvisning: "NS-INSTA 800-1:2018 for rengjøringskvalitet"
  kilde: "TEK17 § 13-16, tek17-13-16.md"
```

**ProjectProfile-felt:** Ingen - gjelder alltid.

**Kilde:** TEK17 § 13-16, tek17-13-16.md

---

## 2.3 Romtype-taksonomi

Alle romtyper nevnt i kap 13 (og relevante fra kap 12), i snake_case:

```yaml
romtype_taksonomi:
  bolig:
    - soverom          # § 13-2(2): 26 m³/h per sengeplass
    - stue             # rom for varig opphold
    - kjoekken         # § 13-2(4): avtrekk 36/108 m³/h
    - bad              # § 13-2(4): avtrekk 54/108 m³/h
    - toalett          # § 13-2(4): avtrekk 36/36 m³/h
    - vaskerom         # § 13-2(4): avtrekk 36/72 m³/h
    - entre            # § 12-8
    - bod              # § 12-10, § 13-2(3): 0.7 m³/h per m²
    - balkong_terrasse # § 12-11
    - kjeller          # § 13-2(3): 0.7 m³/h per m²
  publikum_arbeid:
    - kontor           # § 13-3 tabell 1: 15 m² per person
    - moeterom         # § 13-6(4): teleslynge
    - salgslokale      # § 13-3 tabell 1: 2.0 m² per person
    - undervisningsrom # § 13-3 tabell 1: 2.0 m² per person
    - forsamlingslokale # § 13-3 tabell 1: 0.6 m² per person
    - rom_med_staaplasser # § 13-3 tabell 1: 0.3 m² per person
    - serveringssted   # § 13-3 tabell 1: 1.4 m² per person
    - bad_dusj         # § 13-3 tabell 2: 54 m³/h per dusj
    - toalett_publikum # § 13-3 tabell 2: 36 m³/h per stol/urinal
    - heissjakt        # § 13-3 tabell 2: 30 m³/h per m²
    - kjellerrom       # § 13-3 tabell 2: 2.5 m³/h per m²
    - garasje_langtid  # § 13-3 tabell 2: 3 m³/h per m²
    - garasje_korttid  # § 13-3 tabell 2: 6 m³/h per m²
    - garderobe        # § 12-8(2)
    - svommebasseng    # § 13-15 (implisitt via fukt)
```

---

## 2.4 Testscenarioer Kap 13

### Scenario 1: Bolig med 3 soverom og 2 bad

```
Input:
  brukskategori: 1
  bra: 120 (antatt)
  soverom: 3 (antatt 2+2+1 = 5 sengeplasser)
  bad: 2
  toalett: 1 (integrert i ett bad, pluss separat)

Ventilasjonskrav:
  § 13-2(1): Gjennomsnitt bebodd = 1.2 * 120 = 144 m³/h
  § 13-2(2): Soverom ved bruk:
    Soverom 1 (2 pl): 2 * 26 = 52 m³/h
    Soverom 2 (2 pl): 2 * 26 = 52 m³/h
    Soverom 3 (1 pl): 1 * 26 = 26 m³/h
    Sum soverom: 130 m³/h

  § 13-2(4) Avtrekk (forsert):
    Kjøkken: 108 m³/h
    Bad 1:   108 m³/h
    Bad 2:   108 m³/h
    Sum avtrekk forsert: 324 m³/h

  § 13-2(4) Avtrekk (grunn):
    Kjøkken: 36 m³/h
    Bad 1:   54 m³/h
    Bad 2:   54 m³/h
    Sum avtrekk grunn: 144 m³/h

  Dimensjonerende: tilluft = avtrekk.
  Ved grunnventilasjon: 144 m³/h (matcher § 13-2(1) kravet).
  Ved forsert: 324 m³/h.
  Kilde: TEK17 § 13-2, tek17-13-2.md Tabell 1.
```

### Scenario 2: Kontorbygg 800 m², 50 personer

```
Input:
  brukskategori: 3
  bra: 800
  etasjer: 3
  antatt_personer: 50 (kontrollsjekk: 800/15 = 53 ≈ 50)

Ventilasjonskrav:
  § 13-3(1): Person: 50 * 26 = 1300 m³/h
  § 13-3(2): Materiale i bruk: 800 * 2.5 = 2000 m³/h
  Sum A+B = 1300 + 2000 = 3300 m³/h

  Dimensjonerende: maks(A+B, C) = 3300 m³/h
  (forutsatt ingen spesielle prosesser)

  § 13-3 tabell 2 (tillegg):
    Anta 6 toalettstoler: 6 * 36 = 216 m³/h
    Anta 2 dusjer: 2 * 54 = 108 m³/h

  Kilde: TEK17 § 13-3, tek17-13-3.md Tabell 1 og 2.
```

### Scenario 3: Skole med 10 klasserom a 30 elever

```
Input:
  brukskategori: 6
  klasserom: 10, 30 elever hver
  antatt areal per klasserom: 60 m² (30 * 2.0 m²/pers)

Ventilasjonskrav per klasserom:
  § 13-3(1): Person: 30 * 26 = 780 m³/h
  § 13-3(2): Materiale: 60 * 2.5 = 150 m³/h
  Sum A+B per rom = 780 + 150 = 930 m³/h

  Totalt 10 klasserom: 9300 m³/h (kun klasserom)

  Kilde: TEK17 § 13-3, tek17-13-3.md Tabell 1.
```

---

# Åpne spørsmål og tvetydigheter

1. **§ 12-2 "alle hovedfunksjoner"** - Ikke eksplisitt definert i forskriftsteksten. Veiledningen antyder stue, kjøkken, soverom, bad. Trenger eksplisitt definisjon for Lag 3.

2. **§ 12-3 "liten persontrafikk"** - Definert som maks 12 arbeidsplasser i veiledningen (preakseptert ytelse), ikke i forskriftsteksten. Lag 3 trenger en binær avgjørelse.

3. **§ 12-7 romstørrelse** - Ingen konkrete krav til minste romstørrelse. Veiledningen bekrefter dette eksplisitt. Lag 3 kan ikke gi tallkrav her.

4. **§ 13-4 temperatur** - Verdiene i tabell 1 er eksplisitt angitt som anbefalinger ("anbefales"), ikke forskriftskrav. Lag 3 bør presentere dem som anbefalte verdier, ikke krav.

5. **§ 13-6 NS 8175:2012** - Standarden er nevnt i forskriften men er ikke obligatorisk ("kan oppfylles"). Standardens innhold er ikke inkludert i pakken. Uten NS 8175 kan ikke konkrete lydkrav (dB-verdier per bygningstype og brukerområde) ekstraheres for Lag 3. Vurder separat ekstraksjon av NS 8175 tabell for lydklasse C.

6. **§ 13-7 dagslysfaktor vs. lux** - Pakken inneholder ingen lux-verdier (belysningsstyrke). Alle dagslyskrav er formulert som dagslysfaktor (%) eller glassarealformel. NS-EN 12464-1:2011 er referert for beregningsforutsetninger men ikke inkludert i pakken.

7. **§ 13-2 tabell 1 formatering** - Tabellen i kildefilen (tek17-13-2.md) mangler eksplisitte kolonneoverskrifter i ren tekst. Verdiene er ekstrahet fra kontekst (radnavn: Rom, kolonne 1: Grunnventilasjon, kolonne 2: Forsert ventilasjon). Bør verifiseres manuelt.

8. **§ 13-3 dimensjoneringsregel** - Regelen "maks(A+B, C)" er fra veiledningen (tek17-13-3.md), ikke forskriftsteksten direkte. Bør flagges som preakseptert ytelse, ikke forskriftskrav.

9. **§ 12-11 snuareal studentboliger** - 1.3 m diameter (istedenfor 1.5 m) nevnt flere steder for studentboliger etter § 1-2(6-7). Studentbolig er ikke et eget felt i ProjectProfile. Trenger eventuelt nytt felt eller avledet betingelse.

10. **Romtype-taksonomi** - Kap 13 bruker norske romtypenavn. For konsistens med eventuelt romprogramsystem bør det avklares om snake_case-navnene skal være norske eller engelske. Nåværende liste bruker norske navn.

11. **`tilgjengelig_boenhet` som avledet tilstand** - Dette dokumentet bruker `tilgjengelig_boenhet` som betingelse i mange YAML-blokker. Denne tilstanden er avledet fra § 12-2 og finnes ikke som eget felt i ProjectProfile. Se derivasjonsregelen i seksjon 1.1. Lag 3 bør implementere denne avledningen.

12. **Nummerering kap 13 fukt (§§ 13-9 til 13-16)** - Prompten som trigget denne QA-en har feilnummerering for §§ 13-11 til 13-16. Dette QA-dokumentet følger korrekt nummerering fra lovteksten. Verifiser at Lag 2-portene bruker korrekt nummerering.
