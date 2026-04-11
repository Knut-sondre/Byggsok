# BRIEFING: TEK17 prosjekteringsassistent — kontekst for QA-arbeid

> **Dette dokumentet gir deg (claude.ai) nødvendig bakgrunn for å gjøre
> kvalitetssikring av ett TEK17-kapittel.** Les det én gang, så bruker
> du det som referanse underveis. Den kapittelpakken du også har lastet
> opp inneholder full lovtekst + DiBK-veiledning for kapittelet.

---

## 1. Hva er dette, og hvorfor gjør vi QA?

Vi bygger en TEK17 prosjekteringsassistent som skal svare på spørsmål
av typen "hvilke TEK17-krav gjelder for dette byggeprosjektet, og hva
er kravverdiene?"

Systemet har tre lag:

- **Lag 1** (ferdig): Klassifiserer tiltakstype (nybygg_bolig, tilbygg,
  riving, osv.) og bestemmer hvilke TEK17-kapitler som gjelder, basert
  på § 1-2.
- **Lag 2** (ferdig): Seksjonsporter — for hver § avgjør vi om den
  gjelder for det konkrete prosjektet, basert på prosjektparametre.
- **Lag 3** (under bygging): AI-kravresolusjon — for hver gjeldende §,
  returnerer konkrete kravverdier (f.eks. "brannmotstand R60" eller
  "26 m³/h per sengeplass").

**QA-dokumentet du skal produsere er referansegrunnlaget for Lag 3.**
Når Lag 3 skal svare på "hva er energirammen for en kontorbygning",
skal svaret komme fra tabellene du ekstraherer her.

Dokumentet skal derfor være:

- **Faktaorientert** — verdier hentet direkte fra lovtekst/veiledning,
  aldri fra hukommelse.
- **Kildehenvist** — hver kravverdi skal kunne spores tilbake til
  paragraf/ledd/veiledningsfil.
- **Maskinlesbart der det teller** — tabeller og tallverdier skal
  være i YAML-blokker slik at vi kan lese dem programmatisk senere.
- **Lesbart for menneske** — resten kan være naturlig norsk prosa.

---

## 2. Prosjektparametre (ProjectProfile-felt)

Dette er de eksakte feltnavnene vi bruker i koden. **Når du refererer
til en prosjektparameter i QA-dokumentet, bruk disse navnene**, ikke
forkortelser eller synonymer. Slik unngår vi mismatch når Lag 3 skal
lese QA-dokumentet.

### Direkte inputfelt (brukeren oppgir disse)

| Feltnavn | Type | Beskrivelse |
|---|---|---|
| `tiltakstype` | str | F.eks. `nybygg_bolig`, `tilbygg_over50`, `riving_helt` |
| `brukskategori` | int | 1=bolig, 2=publikumsbygg, 3=arbeidsbygning, 4=sykehus/sykehjem, 5=driftsbygning, 6=undervisning |
| `bra` | float | Bruksareal i m² |
| `etasjer` | int | Antall etasjer (inkl. kjeller hvis oppvarmet) |
| `boenheter` | int | Antall boenheter |
| `bygningshoyde` | float | Gesimshøyde i meter |
| `har_kjeller` | bool | Har kjeller |
| `er_fritidsbolig` | bool | Er fritidsbolig (hytte) |
| `er_frittstaende` | bool | Frittstående bygning (§14-5(1)) |
| `offentlig_tilgjengelig` | bool | Publikumsbygg eller arbeidsbygning |
| `har_eksplosjonsfare` | bool | Har eksplosjonsrisiko (§11-5) |
| `har_husdyr` | bool | Har husdyrhold (§11-15) |
| `prosjekt_kontekst` | str | `nybygg` / `eksisterende` / `bruksendring` |
| `er_hovedombygging` | bool | PBL §31-2 hovedombygging |
| `har_vedovn` | bool | Vedfyringsovn (§9-10) |
| `i_fjellskredomraade` | bool | §7-4 unntak |
| `har_heis` | bool | Har heisinstallasjon |
| `har_loefteplattform` | bool | Har løfteplattform |
| `har_rulletrapp` | bool | Har rulletrapp |
| `har_trappeheis` | bool | Har trappeheis |
| `har_sprinkler` | bool | Har sprinkleranlegg |
| `har_sentralvarme` | bool | Har vannbåren/luftbåren sentralvarme (§15-2) |
| `har_skorstein` | bool | Har forbrenningsbasert oppvarming (§15-3) |
| `har_varmepumpe` | bool | Har varmepumpe (§15-4) |
| `energikategori` | str | §14-2-kategori (se under) |

### Avledede felt (regnes ut av systemet, men du kan referere til dem)

| Feltnavn | Type | Hvordan avledes |
|---|---|---|
| `risikoklasse` | int (1–6) | Fra `brukskategori` via §11-2 |
| `brannklasse` | int (1–4) | Fra `risikoklasse` + `etasjer` + `bra` via §11-3 |
| `konsekvensklasse` | str (CC1–CC3) | Fra prosjekttype |
| `har_boenhet` | bool | `brukskategori == 1` |
| `krav_om_heis` | bool | §12-3: publikum/arbeid 2+ etasjer ELLER boenhet 3+ etasjer |
| `er_boligblokk` | bool | `brukskategori == 1 AND etasjer >= 3` |

### Energikategori-verdier (§14-2 tabell)

Gyldige verdier for `energikategori`:

```
smaahus, boligblokk, barnehage, kontorbygning, skolebygning,
universitet_hoeyskole, sykehus, sykehjem, hotellbygning,
idrettsbygning, forretningsbygning, kulturbygning, lett_industri
```

---

## 3. Terminologi-glossar

Bruk de fulle navnene, ikke forkortelsene, i QA-dokumentet:

| Forkortelse | Fullt navn | Kommentar |
|---|---|---|
| BKL | `brannklasse` | 1-4, fra §11-3 |
| RK | `risikoklasse` | 1-6, fra §11-2 |
| CC | `konsekvensklasse` | CC1-CC3 |
| BRA | `bra` | Bruksareal (NS 3940) |
| oppvarmet BRA | oppvarmet `bra` | Fotavtrykket brukt i kap 14 |
| UU | universell utforming | Se §12-1 |
| U-verdi | U-verdi [W/(m²K)] | Varmeoverføringskoeffisient |
| RF | relativ fuktighet | Kap 13 |

---

## 4. Hva QA-dokumentet skal inneholde

Dokumentet du produserer skal være en markdown-fil med følgende
innhold (fri prosa med YAML-blokker der det er tabeller/tallverdier):

### 4.1 Kort kapitteloversikt
- Hva regulerer kapittelet?
- Hvilke av ProjectProfile-feltene ovenfor er relevante for dette
  kapittelet? (liste, med kort begrunnelse per felt)
- Hvilken hovedakse styrer kravverdiene? (f.eks. for kap 14 er det
  `energikategori`, for kap 11 er det `brannklasse` + `risikoklasse`)

### 4.2 Seksjon-for-seksjon analyse

For HVER paragraf i kapittelet, gi:

1. **§-nummer og tittel**
2. **Kort sammendrag** (1-3 setninger)
3. **Ledd-for-ledd analyse** — hva sier hvert ledd, og hvilke
   ProjectProfile-felt styrer om leddet gjelder
4. **Tabeller** — hvis § eller dens veiledning har preaksepterte
   ytelser i tabellform, ekstraher dem til YAML
5. **Kilde** — hvilken fil fra den uploadede pakken inneholder
   tabellen (f.eks. `tek17-11-8/a.md` eller `tek17-14-2.md`)
6. **Tvetydigheter** — hvis noe er uklart, flagg det

**Eksempel for en enkel §:**

```
### § 14-3: Minimumsnivå for energieffektivitet

**Sammendrag:** Angir minimumskrav for U-verdier, lekkasjetall og
rørisolasjon som alltid skal oppfylles, uavhengig av energirammen.

**Ledd 1** — Minimumstabeller for alle bygninger (unntatt laftede):

```yaml
§14-3:
  anvendelse:
    alltid: true
    unntak:
      - boligbygning_og_fritidsbolig_med_laftede_yttervegger  # egen tabell
  minimumskrav:
    yttervegg_u_verdi: 0.22        # W/(m²K)
    tak_u_verdi: 0.18              # W/(m²K)
    gulv_u_verdi: 0.18             # W/(m²K), på grunn og mot det fri
    vindu_og_dor_u_verdi: 1.2      # W/(m²K), inkl. karm/ramme
    lekkasjetall_50pa: 1.5         # luftveksling per time
  kilde: "TEK17 §14-3(1) + tek17-14-3.md"
```

**Ledd 2** — Rørisolasjon: "Rør, utstyr og kanaler som er knyttet til
bygningens varmesystem skal isoleres. Isolasjonstykkelsen skal være
økonomisk optimal beregnet etter norsk standard eller en likeverdig
europeisk standard."

**ProjectProfile-felt som styrer:** Ingen — gjelder alltid når kap 14
gjelder. Felt som trengs for isolasjonsberegning: ingen (normberegning).

**Kilde:** TEK17 §14-3, `tek17-14-3.md`

**Tvetydigheter:** Ingen.
```

### 4.3 Derivasjonsregler

Hvis kapittelet har regler som avleder én verdi fra andre (f.eks.
§11-3 som avleder `brannklasse` fra `risikoklasse` + `etasjer` + `bra`),
dokumenter hele derivasjonstabellen i YAML.

### 4.4 Testscenarioer

Kjør 2-3 konkrete scenarioer gjennom kapittelet. For hvert scenario:

1. List inputverdiene (ProjectProfile-felt)
2. List hver § som gjelder
3. For hver gjeldende §, gi den eksakte kravverdien med kildehenvisning

Eksempel:

```
### Scenario: Småhus 180 m², 2 etg, nybygg

Input:
  tiltakstype: nybygg_bolig
  brukskategori: 1
  bra: 180
  etasjer: 2
  energikategori: smaahus
  prosjekt_kontekst: nybygg

Forventede kap 14-krav:

§14-1: Generelt funksjonskrav — oppfyllelse av §14-2 OG §14-3.
§14-2(1): Energiramme = 100 + 1600/180 = 108.9 kWh/m² per år.
          Kilde: TEK17 §14-2(1) tabell, tek17-14-2.md.
§14-3(1): Ytterveggs U-verdi ≤ 0.22 W/(m²K). (komplett tabell)
§14-4(1): Ingen fossilt brensel tillatt.
§14-4(4): Skorstein påkrevd (boenhet i småhus) — unntak hvis
          vannbåren varme eller passivhusnivå.
§14-5: Ingen §14-5-unntak gjelder (ikke frittstående, ikke fritidsbolig).
```

### 4.5 Åpne spørsmål / tvetydigheter

Samle eventuelle tvetydigheter, manglende tabeller, formateringsproblemer
i en egen seksjon til slutt. Dette hjelper oss forbedre datagrunnlaget.

---

## 5. Hva du IKKE skal gjøre

- **Ikke** finn på verdier som ikke står i lovtekst/veiledning.
  Hvis noe mangler, skriv "ikke spesifisert" eller flagg det som
  tvetydighet.
- **Ikke** bruk din generelle kunnskap om norske byggeregler — alt
  skal hentes fra den uploadede pakken.
- **Ikke** mapp til kode-strukturer som ikke er beskrevet her. Hvis
  noe ikke passer inn i ProjectProfile-feltene ovenfor, dokumenter
  hva som trengs og la oss mappe det senere.
- **Ikke** produser bare prosa uten YAML — tabeller og tallverdier
  skal alltid være i maskinlesbar YAML-blokk.

---

## 6. Akseptansekriterier

QA-dokumentet er ferdig når:

- [ ] Hver § i kapittelet har ledd-for-ledd analyse
- [ ] Alle tabeller med tallverdier er ekstrahet til YAML
- [ ] Hver tabellverdi har en `kilde:` som peker til paragraf/ledd +
      filnavn fra den uploadede pakken
- [ ] ProjectProfile-felt er brukt med eksakte navn fra tabellen
      over (ikke forkortelser)
- [ ] Minst 2-3 testscenarioer med konkrete kravverdier er løst
- [ ] Åpne spørsmål/tvetydigheter er samlet i en egen seksjon

Lengde: ikke viktig, men forvent 5-20 sider avhengig av kapittelets
kompleksitet. Kap 14 blir kortest (5 §§), kap 11 og kap 12+13 blir
lengre.
