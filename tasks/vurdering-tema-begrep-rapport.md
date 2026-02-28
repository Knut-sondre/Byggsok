# Vurdering: Rapport om begreper og temaer for hypergraf

> Dato: 2026-02-28
> Kontekst: Kritisk gjennomgang av rapporten "Komplett kartlegging av begreper
> og temaer for hypergraf i norsk byggesaksjuss" opp mot faktisk tilstand i
> repositoriet og eksisterende plan i `tasks/plan-tema-konsept-integrasjon.md`.

---

## 1. Overordnet vurdering

Rapporten er **ambisiøs og grundig i sitt juridiske innhold**, men har
**betydelige svakheter som teknisk analyse** av vårt system. Den demonstrerer
god forståelse av byggesaksjussens substansielle kompleksitet, men svikter på
tre kritiske punkter:

1. **Faktafeil** — Flere "manglende" temaer og begreper finnes allerede
2. **Manglende systemforståelse** — Blander designrollene til temaer vs. begreper
3. **Overambisiøst omfang** — Foreslår ~170+ noder uten å adressere vedlikeholdsbyrde

Den eksisterende planen i `tasks/plan-tema-konsept-integrasjon.md` er på
alle disse punktene **mer presis, bedre begrunnet og mer implementerbar**.

---

## 2. Faktafeil i rapporten

### 2.1 Temaer som allerede finnes

Rapporten lister under "Ytterligere identifiserte gap — temaer" 12 temaer
som bør legges til. Av disse **finnes 2 allerede** og 1 er en variant:

| Rapportens forslag | Faktisk status | Dokumenter |
|---|---|---|
| `bruksendring` | **FINNES** som `tema:bruksendring` | 48 hyperkanter |
| `eksisterende-byggverk` | **FINNES** som `tema:eksisterende-byggverk` | 30 hyperkanter |
| `saksbehandling-og-prosess` | **FINNES** som `tema:saksbehandling` | 405 hyperkanter |

At rapporten identifiserer `bruksendring` som "det mest tolkningsintensive
enkelttemaet" som "fortjener egen temanivå-node" — når temaet allerede
finnes med 48 dokumenter — undergraver troverdigheten til gap-analysen.

### 2.2 Begreper som allerede finnes

Rapporten lister under "Ytterligere identifiserte gap — begreper" ~30
foreslåtte begreper. Av disse **finnes minst 13 allerede**:

| Begrep | Finnes som | Dokumenter |
|---|---|---|
| forhåndskonferanse | `begrep:forhandskonferanse` | 24 |
| igangsettingstillatelse | `begrep:igangsettingstillatelse` | 40 |
| midlertidig-brukstillatelse | `begrep:midlertidig-brukstillatelse` | 31 |
| nabosamtykke | `begrep:nabosamtykke` | 24 |
| selvbygger | `begrep:selvbygger` | 10 |
| universell-utforming | `begrep:universell-utforming` | 17 |
| levegg | `begrep:levegg` | 15 |
| støttemur | `begrep:stottemur` | 19 |
| reguleringsplan | `begrep:reguleringsplan` | 280 |
| kommuneplan | `begrep:kommuneplan` | 195 |
| BRA | `begrep:bra` | 57 |
| BYA | `begrep:bya` | 50 |
| utnyttingsgrad | `begrep:utnyttingsgrad` | 25 |

**43% av de "ytterligere manglende" begrepene finnes allerede.**

### 2.3 Konsekvens

Rapporten hevder systemet har "82 begreper og 34 temaer" (korrekt), men
når den foreslår utvidelser, sjekker den ikke om forslagene allerede er
dekket. Dette betyr at de estimerte tallene ("120–140 begreper" og
"45–55 temaer") er kunstig oppblåst.

---

## 3. Designkritikk av rapporten

### 3.1 Sammenblanding av tema- og begrep-roller

Rapporten mangler den viktigste designdistinksjonen i vårt system:

- **Temaer** = navigasjonskategorier (hva brukeren vil *utforske*)
- **Begreper** = søketermer (presise fagord som matcher i *lovtekst*)

Den eksisterende planen i `plan-tema-konsept-integrasjon.md` formulerer
dette eksplisitt og bruker det til å bestemme hva som bør være tema vs.
begrep. Rapporten gjør ikke dette skillet, og foreslår derfor ting som
`terrasse`, `balkong`, `platting`, `pergola`, `carport` som begreper —
men disse er for granulære for konseptmatching og bør håndteres som
**keywords** i strukturfilene (Fase 1 i eksisterende plan).

### 3.2 Domene-hierarkiet er overflødig

Rapporten foreslår et tre-nivås hierarki: domener → temaer → begreper.
Men dette gir begrenset verdi:

- Domener (7 stk) er for grovkornede for navigasjon
- Brukere tenker ikke i domener — de tenker i konkrete spørsmål
- Paragrafnoden er allerede den naturlige "hub" som skaper hierarki
- Implementering krever et nytt nodetype-lag uten klar gevinst

Det eksisterende systemet med flat temaliste + paragraf-kobling er
enklere og speiler myndighetenes egen organisering bedre.

### 3.3 Saksbehandling-problemet adresseres utilstrekkelig

Rapportens viktigste blinde flekk er `tema:saksbehandling`. Med 405 av
627 dokumenter (65%) er dette temaet **meningsløst som navigasjonskategori**.
Rapporten nevner ikke dette problemet overhodet.

Den eksisterende planen adresserer dette direkte med en gradvis
"peeling"-strategi der nye temaer (klage, kontroll, overgangsbestemmelser)
tar dokumenter bort fra saksbehandling over tid.

### 3.4 Overambisiøst omfang

Rapporten foreslår ~80 nye noder (30+ temaer + 50+ begreper). Dette
reiser spørsmål om:

- **Vedlikeholdsbyrde** — Hvem tagges nye dokumenter mot 170+ begreper?
- **Støygrense** — Brede regex-begreper (f.eks. `vedlikehold`) matcher
  i nesten all tekst og gir lav signal/støy
- **Classifier-ytelse** — Flere temaer = dyrere LLM-kall og mer
  forvirrende resultater

---

## 4. Hva rapporten gjør riktig

### 4.1 Tolkningstvil som organiseringsprinsipp

Rapportens sterkeste bidrag er rangeringen av grensedragninger etter
tolkningsvanskelighet (★-systemet). Denne innsikten — at bruksendring,
vedlikehold vs. tiltak og hovedombygging genererer mest tolkningstvil —
er korrekt og viktig for prioritering.

### 4.2 Sektormyndighetskoblinger via § 6-2

Ideen om å bruke SAK10 § 6-2 som "hub-node" for sektormyndigheter
(NVE, DSB, Riksantikvaren, Statens vegvesen) er verdifull. Brukere
som spør om "kvikkleire" trenger å nå NVE-veiledere via pbl § 28-1
og TEK17 kap. 7. Denne kryssreferansen mangler i den eksisterende
planen.

### 4.3 Korrekt identifisering av TEK17-gap

Rapporten dokumenterer godt at TEK17 har svakest dekning (23% av
seksjoner med tema). Kapitlene 10-14 (konstruksjon, brann, planløsning,
inneklima, energi) er nesten fullstendig orphaned. Dette matcher våre
egne funn.

### 4.4 Validering av de 9 foreslåtte manglende temaene

De 9 temaene i Del 4 som rapporten validerer som "nødvendige" er korrekt
identifisert — alle 9 mangler faktisk i hypergrafen. Disse overlapper
godt med Tier 1/Tier 2 i den eksisterende planen.

### 4.5 Tier 1 begreper er godt valgt

De 14 Tier 1-begrepene (hovedombygging, vedlikehold, påbygg, m.fl.)
i rapportens referanseinnhold til den eksisterende planen er faktisk
gode prioriteringer som alle mangler i systemet.

---

## 5. Kritikk av vårt eget oppsett

Rapporten avdekker reelle svakheter i nåværende system, selv om den
selv ikke alltid formulerer dem presist:

### 5.1 Overbelastede noder

| Node | Treff | Problem |
|------|-------|---------|
| `tema:saksbehandling` | 405 dok (65%) | Meningsløst som filter |
| `begrep:tillatelse` | 408 dok (65%) | Matcher alt |
| `begrep:forvaltningsrett` | 317 dok (51%) | For bredt |
| `begrep:dispensasjon` | 295 dok (47%) | Dobbeltrolle (tema + begrep) |
| `begrep:reguleringsplan` | 280 dok (45%) | Generisk planbegrep |

Disse fem nodene dominerer begrep-universet og genererer støy.
`begrep:tillatelse` matcher 242 av 489 seksjoner — nesten halvparten.

### 5.2 Underbrukte noder

| Node | Treff | Problem |
|------|-------|---------|
| `tema:statlig-planlegging` | 1 dok | Zombie-node |
| `tema:innsigelse` | 1 dok | Zombie-node |
| `tema:konsekvensutredning` | 1 dok | Zombie-node |
| `tema:midlertidig-forbud` | 1 dok | Zombie-node |
| `begrep:omgjoering` | 1 dok | For nisje |
| `begrep:sakskostnader` | 1 dok | Forvaltningsrettslig, ikke byggesak |
| `begrep:villrein` | 2 dok | Naturforvaltning, ikke byggesak |

De 4 zombie-temaene representerer reelle juridiske områder men mangler
innhold. De bør enten fylles med dokumenter eller fjernes fra grafen.

### 5.3 Asymmetrier mellom tema og begrep

Noen fagområder har tema men ikke begrep (eller omvendt):

| Asymmetri | Status |
|---|---|
| `tema:bruksendring` finnes, `begrep:bruksendring` finnes | OK |
| `begrep:brannsikkerhet` finnes, `tema:brannsikkerhet` finnes ikke | **Gap** |
| `begrep:universell-utforming` finnes, `tema:universell-utforming` finnes ikke | **Gap** |
| `begrep:gesimshojde` finnes, `begrep:moenehoyde` finnes ikke | **Gap** |
| `tema:naturfare` finnes, men sikkerhetsklasser mangler | **Gap** |
| `tema:ferdigattest` finnes, men `tema:riving` finnes ikke | **Gap** |

### 5.4 Klassifiserer-blindhet

Det mest alvorlige systemproblemet (korrekt identifisert i den
eksisterende planen men **ikke i rapporten**): Klassifisereren sender
kun paragraftitler til Haiku, uten temaer eller begreper. 222 av 489
seksjoner (45%) har null dokumenter og dermed null temaer/begreper.
Disse er usynlige for temabasert navigering.

### 5.5 Saksbehandling absorberer alt

81% av `begrep:forvaltningsrett`-treff, 80% av `begrep:rammetillatelse`,
og 83% av `begrep:tomtegrense` havner i `tema:saksbehandling`. Temaet
har blitt en «alt annet»-kategori som gjør tema-basert filtrering
meningsløs for halvparten av dokumentmassen.

---

## 6. Anbefalt tema/begrep-liste

Basert på analysen av rapporten, eksisterende plan og faktisk data,
er min anbefaling en **konservativ utvidelse** som prioriterer presisjon
over dekning.

### 6.1 Design-prinsipper

1. **Temaer er navigasjonskategorier** — bruker skal kunne klikke
   på et tema og forstå hva de ser. Maks ~50 temaer.
2. **Begreper er søkebegreper** — presise fagtermer som regex-matcher
   i lovtekst. Maks ~120 begreper.
3. **Keywords er kontekstord** — synonymer, folkespråk, tiltakstyper.
   Lagres i YAML-strukturfiler, ikke som begrep-noder.
4. **Hver ny node må forsvare sin plass** — gir den bedre treff enn
   eksisterende noder? Diskriminerer den mellom seksjoner?

### 6.2 Temaer: Beholde, legge til, vurdere

#### Beholdes uten endring (26 aktive temaer)

Alle 26 temaer med >2 dokumenter beholdes. De fungerer som stabile
navigasjonsankere.

#### Vurderes fjernet eller slått sammen (4 temaer)

| Tema | Dokumenter | Vurdering |
|------|------------|-----------|
| `tema:statlig-planlegging` | 1 | Slå sammen med `plankrav` |
| `tema:konsekvensutredning` | 1 | Slå sammen med `plankrav` |
| `tema:midlertidig-forbud` | 1 | Slå sammen med `plankrav` |
| `tema:innlosning` | 2 | Beholdes — eget juridisk regime |

De tre plan-relaterte zombie-temaene kan absorberes av `plankrav` inntil
vi har nok innhold til å rettferdiggjøre egne temaer.

#### Legges til — Prioritet 1 (7 nye temaer)

Disse sammenfaller med Tier 1 i den eksisterende planen:

| Nytt tema | Begrunnelse | Estimert dokument-dekning |
|-----------|-------------|---------------------------|
| `tema:riving` | Eget tiltaksbegrep pbl § 20-1 e). 13 KDD-uttalelser i rivning-mappen | ~15 dok |
| `tema:hovedombygging` | Utløser full TEK17. Kjernegrensedragning | ~10 dok |
| `tema:vedlikehold-vs-tiltak` | Mest etterspurte grensedragning | ~20 dok |
| `tema:klage` | 22 KDD-uttalelser i klage-mappen. Sivilombudet-tema | ~25 dok |
| `tema:brannsikkerhet` | TEK17 kap 11 er helt utagget. Livssikkerhet | ~15 dok |
| `tema:universell-utforming` | 28+ seksjoner. Pbl § 29-3. TEK17 kap 12 | ~10 dok |
| `tema:tiltaksklasse` | SAK10 §§ 9-1 til 9-4. Styrer hele ansvarssystemet | ~10 dok |

#### Legges til — Prioritet 2 (6 nye temaer)

| Nytt tema | Begrunnelse |
|-----------|-------------|
| `tema:teknisk-installasjon` | Pbl § 20-1 f). Solceller, varmepumpe, pipe |
| `tema:arealformaal` | Kjernen i planvurdering. Driver dispensasjonssøknader |
| `tema:energikrav` | TEK17 kap 14. Eget forskriftsregime |
| `tema:overgangsbestemmelser` | Kritisk for eldre planer og bygg |
| `tema:overvann` | Nytt lovkrav fra 2024. Pbl § 28-10 |
| `tema:kontroll` | Uavhengig kontroll, SAK10 kap 14. Distinkt fra tilsyn |

#### Legges til — Prioritet 3 (3 nye temaer, kun ved kapasitet)

| Nytt tema | Begrunnelse |
|-----------|-------------|
| `tema:fasadeendring` | Egen søknadspliktkategori med "bygningens karakter" |
| `tema:kulturminne-og-vern` | Kulturminneloven + pbl § 31-1 |
| `tema:fortetting-og-naboforhold` | Hyppigste klagegrunn |

**Totalt etter revisjon: 46–50 temaer** (30 eksisterende + 13–16 nye + 3 sammenslåtte)

### 6.3 Begreper: Beholde, fjerne, legge til

#### Fjernes (2 begreper)

| Begrep | Grunn |
|--------|-------|
| `begrep:villrein` | Naturforvaltning, ikke byggesak |
| `begrep:sakskostnader` | Forvaltningsrettslig, ikke byggesak-spesifikt |

#### Deprioriteres i ranking (2 begreper)

| Begrep | Grunn |
|--------|-------|
| `begrep:tillatelse` | 408 dok, 242 §§. Null diskriminerende verdi |
| `begrep:forvaltningsrett` | 317 dok, 183 §§. Støy |

Disse beholdes som regex for backward-compat men vektes ned i søk.

#### Legges til — Prioritet 1 (14 nye begreper)

Disse er **terskelbegreper** som utløser tolkningstvil:

| Nytt begrep | Regex | Diskriminerende verdi |
|-------------|-------|----------------------|
| `begrep:hovedombygging` | `\bhovedomb[yø]gging(?:en)?\b` | Terskel for full TEK17 |
| `begrep:vedlikehold` | `\bvedlikehold(?:et|sarbeid)?\b` | Grense mot tiltak |
| `begrep:paabygg` | `\bpåbygg(?:et|ing)?\b` | Distinkt fra tilbygg |
| `begrep:vesentlig-endring` | `\bvesentlig(?:e)?\s+endring\b` | Sentral terskel |
| `begrep:baerende-konstruksjon` | `\bbærende\s+konstruksjon(?:er)?\b` | Trigger søknadsplikt |
| `begrep:brannskille` | `\bbrannskille(?:t|r)?\b` | Trigger søknadsplikt |
| `begrep:oppholdsrom` | `\boppholdsrom(?:met)?\b` | Hoveddel/tilleggsdel-grense |
| `begrep:vaatrom` | `\bvåtrom(?:met)?\b` | Egen tiltakstype |
| `begrep:kumulering` | `\bkumul(?:ering|ative|ert)\b` | Søknadsunntak-prinsipp |
| `begrep:moenehoyde` | `\bmønehøyde(?:n)?\b` | Pendant til gesimshøyde |
| `begrep:arealformaal` | `\barealformål(?:et|ene)?\b` | Kjernen i planvurdering |
| `begrep:hensynssone` | `\bhensynssone(?:n|r)?\b` | Planrestriksjoner |
| `begrep:tiltaksklasse` | `\btiltaksklasse(?:n|r)?\b` | SAK10-klassifisering |
| `begrep:gjennomfoeringsplan` | `\bgjennomføringsplan(?:en)?\b` | SAK10-vedlegg |

#### Legges til — Prioritet 2 (12 nye begreper)

| Nytt begrep | Begrunnelse |
|-------------|-------------|
| `begrep:solceller` | Høy brukerfrekvens. Unntaksvurdering |
| `begrep:ildsted` | Søknadsplikt-grense |
| `begrep:varmepumpe` | Utvendig installasjon, tolkningsspørsmål |
| `begrep:overvann` | Nytt kravområde 2024 |
| `begrep:radon` | TEK17-krav, hensynssone |
| `begrep:avkjoersel` | Atkomst, infrastruktur |
| `begrep:preakseptert-ytelse` | TEK17-tolkningsmetode |
| `begrep:risikoklasse` | Brann, TEK17 kap 11 |
| `begrep:dagslys` | TEK17 kap 13, inneklima |
| `begrep:fredning` | Kulturminneloven |
| `begrep:SEFRAK` | Kulturminneregister |
| `begrep:driftsbygg` | LNF-unntaksbehandling |

#### IKKE legges til som begreper (flyttes til keywords)

Disse foreslås av rapporten men er for granulære eller generiske:

| Rapportens forslag | Anbefaling |
|--------------------|------------|
| terrasse, balkong, takterrasse, platting | **Keyword** i YAML |
| carport, pergola, anneks, mikrohus | **Keyword** i YAML |
| underbygg | **Keyword** i YAML |
| skilt-og-reklame | **Keyword** i YAML |
| BTA, %-BYA, MUA, P-rom, S-rom | **Keyword** i YAML |
| etasjeantall, kotehøyde | **Keyword** i YAML |
| detaljregulering, områderegulering | **Keyword** i YAML |
| plankart, innsigelse, byggeforbud | **Keyword** i YAML |
| branncelle, brannseksjon, rømningsvei | **Regex under brannsikkerhet** |
| sikkerhetsklasse-flom/skred (F1-F3/S1-S3) | **Keyword** i YAML |
| lufttetthet, bygningsfysikk | **Keyword** i YAML |

Disse er viktige *ord*, men de gir ikke diskriminerende verdi som
begrep-noder. De er bedre tjent som keywords i Fase 1 av den
eksisterende planen (nøkkelord-annotering per seksjon).

**Totalt etter revisjon: ~106 begreper** (82 - 2 fjernet + 26 nye)

### 6.4 Saksbehandling-strategien

Den eksisterende planens "peeling"-tilnærming er riktig:

1. **Nye temaer absorberer** — `tema:klage` tar klage-dokumenter,
   `tema:kontroll` tar kontroll-dokumenter, osv.
2. **Gradvis smalning** — Over 2-3 iterasjoner går saksbehandling
   fra 405 til ~200 dokumenter
3. **Ikke splitt direkte** — En "saksbehandling-lite" + "prosess" +
   "forvaltningsrett" splitting krever omtagging av 405 dokumenter
   og gir lite verdi

### 6.5 Hva rapporten tilfører utover eksisterende plan

Tre innsikter fra rapporten bør integreres i planen:

1. **SAK10 § 6-2 som hub-node** — Sektormyndighetskobling er en
   elegant måte å knytte NVE/DSB/Riksantikvaren til byggesak-paragrafer.
   Implementer som kryss-referanser i hyperkantene.

2. **Grensedragnings-begreper** — Rapporten identifiserer korrekt at
   bruksendring, vedlikehold vs. tiltak og hovedombygging er de tre
   viktigste *tolkningstvil-driverne*. Disse bør få ekstra metadata
   i hypergrafen (f.eks. `grensedragning: true`).

3. **Rettspraksis-kobling** — Rapportens referanser til HR-dommer
   (Rt. 1982 s. 1017, HR-2010-412-A m.fl.) for bruksendring viser
   at rettspraksis-nodene bør tagges med de nye begrepene.

---

## 7. Sammenligning: Rapport vs. eksisterende plan

| Dimensjon | Rapport | Eksisterende plan | Vurdering |
|-----------|---------|-------------------|-----------|
| Faktapresisjon | 3 tema-feil, 13 begrep-feil | Korrekt | Plan vinner |
| Juridisk dybde | Meget god | God | Rapport tilfører |
| Designdistinksjon tema/begrep | Mangler | Eksplisitt | Plan vinner |
| Saksbehandling-problemet | Ikke adressert | Peeling-strategi | Plan vinner |
| Sektormyndighetskoblinger | God (§ 6-2) | Mangler | Rapport tilfører |
| Implementerbarhet | Vag | Faseinndelt med kode | Plan vinner |
| Prioriteringsrammeverk | ★-system | Tier 1/2/3 | Begge gode |
| Omfangskontroll | Overambisiøst (~170+) | Kontrollert (~163) | Plan vinner |
| TEK17-dekning | God analyse | Begrenset | Rapport tilfører |
| Verifikasjonskriterier | Ingen | 10 testspørsmål | Plan vinner |

**Konklusjon:** Den eksisterende planen er bedre som implementeringsgrunnlag.
Rapporten fungerer som bakgrunnsdokument med verdifulle juridiske innsikter
som bør integreres selektivt.

---

## 8. Anbefalte neste steg

1. **Behold eksisterende plan som autoritativ** — `plan-tema-konsept-integrasjon.md`
   er riktig fundament. Oppdater med innsikter fra punkt 6.5.

2. **Implementer Tier 1 temaer** — 7 nye temaer som gir størst
   umiddelbar verdi (riving, hovedombygging, vedlikehold-vs-tiltak,
   klage, brannsikkerhet, universell-utforming, tiltaksklasse).

3. **Implementer Tier 1 begreper** — 14 nye begreper som dekker de
   mest tolkningsintensive grensedragningene.

4. **Start saksbehandling-peeling** — La nye temaer absorbere
   dokumenter fra `tema:saksbehandling`.

5. **Keywords i YAML** — Rapportens granulære tiltakstyper og
   arealberegningsbegreper hører hjemme som keywords i
   strukturfilene, ikke som begrep-noder.

6. **SAK10 § 6-2 hub** — Implementer sektormyndighetskobling
   som en egen prosessering i build_hypergraph.py.

---

## 9. Endringslogg for planen

Følgende bør legges til `plan-tema-konsept-integrasjon.md`:

### Ny seksjon: Sektormyndighetskoblinger (Fase 4)

Via SAK10 § 6-2:
- NVE → naturfare → flom/skred/kvikkleire
- DSB → brann → risikoklasse/brannklasse
- Riksantikvaren → kulturminne → fredning/SEFRAK
- Statens vegvesen → atkomst → avkjørsel/frisiktsone

### Ny seksjon: Grensedragnings-metadata

For begreper som representerer juridiske terskler, legg til metadata:

```json
{
  "id": "begrep:hovedombygging",
  "type": "concept",
  "grensedragning": true,
  "grense_mot": ["begrep:vedlikehold", "begrep:vesentlig-endring"],
  "tolkningstvil": 5
}
```

### Oppdatert testbatteri

Legg til 3 tester fra rapportens innsikter:

11. "Hva er forskjellen mellom vedlikehold og søknadspliktig tiltak?"
    → Skal returnere PBL §20-1 + §31-2 via tema:vedlikehold-vs-tiltak
12. "Må kommunen høre NVE om kvikkleire?"
    → Skal returnere PBL §28-1 + SAK10 §6-2 via sektormyndighetskobling
13. "Når er et tiltak hovedombygging?"
    → Skal returnere PBL §31-2 + TEK17 §1-2 via begrep:hovedombygging
