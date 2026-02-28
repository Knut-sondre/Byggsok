# Optimal tema- og begrep-liste for hypergrafen

> Dato: 2026-02-28
> Status: Definitiv liste — klar for implementering
> Grunnlag: `plan-tema-konsept-integrasjon.md` + rapport-innsikter + faktavalidering
>
> **Designprinsipp:**
> - **Temaer** = navigasjonskategorier (det brukeren vil *utforske*)
> - **Begreper** = søketermer (presise fagord som matcher i *lovtekst* via regex)
> - **Keywords** = kontekstord i YAML-strukturfiler (synonymer, folkespråk, granulære tiltakstyper)

---

## DEL A: TEMAER (48 totalt)

### Eksisterende temaer — BEHOLDES (30)

Temaer med >2 dokumenter. Fungerer som stabile navigasjonsankere.

| # | Tema-ID | Tittel | Dok |
|---|---------|--------|-----|
| 1 | `tema:saksbehandling` | Saksbehandling | 405 |
| 2 | `tema:dispensasjon` | Dispensasjon | 160 |
| 3 | `tema:soknadsplikt` | Søknadsplikt | 135 |
| 4 | `tema:plankrav` | Plankrav | 97 |
| 5 | `tema:avstand-hovedregel` | Avstandskrav – hovedregel | 87 |
| 6 | `tema:ulovlighetsoppfoelging` | Ulovlighetsoppfølging | 82 |
| 7 | `tema:infrastruktur-tilknytning` | Infrastruktur og tilknytning | 70 |
| 8 | `tema:strandsone` | Strandsone | 59 |
| 9 | `tema:bruksendring` | Bruksendring | 48 |
| 10 | `tema:unntak-soknadsplikt` | Unntak fra søknadsplikt | 36 |
| 11 | `tema:ansvarsrett` | Ansvarsrett | 33 |
| 12 | `tema:fradeling` | Fradeling | 32 |
| 13 | `tema:eksisterende-byggverk` | Eksisterende byggverk | 30 |
| 14 | `tema:gebyr` | Gebyr | 26 |
| 15 | `tema:grad-av-utnytting` | Grad av utnytting | 26 |
| 16 | `tema:ferdigattest` | Ferdigattest | 24 |
| 17 | `tema:bortfall-av-tillatelse` | Bortfall av tillatelse | 24 |
| 18 | `tema:midlertidige-tiltak` | Midlertidige tiltak | 20 |
| 19 | `tema:tilsyn` | Tilsyn | 18 |
| 20 | `tema:avstand-spesialtiltak` | Avstandskrav – spesialtiltak | 16 |
| 21 | `tema:frittliggende-smaabygg` | Frittliggende småbygg | 15 |
| 22 | `tema:estetikk` | Estetikk | 12 |
| 23 | `tema:naturfare` | Naturfare | 12 |
| 24 | `tema:nabosamtykke-plassering` | Nabosamtykke og plassering | 12 |
| 25 | `tema:reguleringsplan` | Reguleringsplan | 12 |
| 26 | `tema:nabovarsling` | Nabovarsling | 11 |
| 27 | `tema:rekkefolgekrav` | Rekkefølgekrav | 11 |
| 28 | `tema:kommuneplan` | Kommuneplan | 5 |
| 29 | `tema:medvirkning` | Medvirkning | 2 |
| 30 | `tema:innlosning` | Innløsning | 2 |

### Eksisterende temaer — SLÅS SAMMEN (4 → absorberes av plankrav)

| Tema | Dok | Handling |
|------|-----|----------|
| `tema:statlig-planlegging` | 1 | Absorber i `tema:plankrav` |
| `tema:innsigelse` | 1 | Absorber i `tema:plankrav` |
| `tema:konsekvensutredning` | 1 | Absorber i `tema:plankrav` |
| `tema:midlertidig-forbud` | 1 | Absorber i `tema:plankrav` |

> Dokumentene omtagges til `tema:plankrav`. Nodene fjernes fra grafen.
> Gjenopprettes som egne temaer når vi har 5+ dokumenter per stk.

### Nye temaer — TIER 1: Kritisk (7 stk)

| # | Tema-ID | Tittel | Primær-§§ | Begrunnelse |
|---|---------|--------|-----------|-------------|
| 31 | `tema:riving` | Riving | PBL §20-1e, §20-5; SAK10 §5-4 | Egen tiltakskategori. 13 KDD-uttalelser. Annen logikk enn nybygg (avfallsplan, kulturminne) |
| 32 | `tema:hovedombygging` | Hovedombygging | PBL §31-2; TEK17 §1-2; SAK10 §2-1 | Utløser full TEK17. Kritisk grensedragning (★★★★). Skiller seg fra det bredere `eksisterende-byggverk` |
| 33 | `tema:vedlikehold-vs-tiltak` | Vedlikehold vs. tiltak | PBL §20-1, §20-5, §31-2; SAK10 §2-1, §3-1 | DEN klassiske grensedragningen (★★★★★). Gjennomgangstema i tolkningsuttalelser |
| 34 | `tema:klage` | Klage | PBL §1-9; Fvl. §28 ff. | 22 KDD-uttalelser. Viktigste kanal for peeling av `saksbehandling` |
| 35 | `tema:brannsikkerhet` | Brannsikkerhet | TEK17 §11-1–§11-17; SAK10 §14-2 | TEK17 kap 11 er HELT utagget. 15 paragrafer. Livssikkerhet |
| 36 | `tema:universell-utforming` | Universell utforming | PBL §29-3, §31-12, §31-13; TEK17 kap 12 | 28+ seksjoner. Håndhevingsbestemmelsene er fullstendig orphaned |
| 37 | `tema:tiltaksklasse` | Tiltaksklasse | SAK10 §9-1–§9-4, §11-4; PBL §22-1 | Styrer hele ansvarssystemet. Første vurdering for ansvarlig søker |

### Nye temaer — TIER 2: Høy prioritet (6 stk)

| # | Tema-ID | Tittel | Primær-§§ | Begrunnelse |
|---|---------|--------|-----------|-------------|
| 38 | `tema:teknisk-installasjon` | Teknisk installasjon | PBL §20-1f; SAK10 §3-1 | Solceller, varmepumpe, pipe, heis. Hyppig brukerspørsmål |
| 39 | `tema:arealformaal` | Arealformål | PBL §11-7, §12-5 | Driver dispensasjonssøknader. Mismatch formål/bruk |
| 40 | `tema:energikrav` | Energikrav | TEK17 §14-1–§14-6 | Eget forskriftsregime. Energiramme, minstekrav |
| 41 | `tema:overgangsbestemmelser` | Overgangsbestemmelser | PBL §34-2; SAK10 §20-1; TEK17 §17-1 | Kritisk for eldre planer og bygg. Peeler fra `saksbehandling` |
| 42 | `tema:overvann` | Overvann | PBL §28-10; TEK17 §15-8 | Nytt lovkrav 2024. Eget rettsområde |
| 43 | `tema:kontroll` | Kontroll | SAK10 §14-1–§14-7; PBL §24-1 | Uavhengig kontroll. Distinkt fra `tilsyn`. Peeler fra `saksbehandling` |

### Nye temaer — TIER 3: Legges til ved kapasitet (5 stk)

Tre fra eksisterende plan + to fra rapportens verdifulle tillegg.

| # | Tema-ID | Tittel | Primær-§§ | Kilde |
|---|---------|--------|-----------|-------|
| 44 | `tema:rammetillatelse` | Rammetillatelse | PBL §21-4; SAK10 §5-3 | Plan |
| 45 | `tema:fasadeendring` | Fasadeendring | PBL §20-1; §29-2 | Rapport |
| 46 | `tema:kulturminne-og-vern` | Kulturminne og vern | PBL §31-1; kulturminneloven | Rapport |
| 47 | `tema:fortetting-og-naboforhold` | Fortetting og naboforhold | PBL §29-4; §19-2 | Rapport |
| 48 | `tema:konstruksjonssikkerhet` | Konstruksjonssikkerhet | TEK17 kap 10 | Rapport |

> **Merk:** `tema:igangsettingstillatelse` og `tema:midlertidig-brukstillatelse`
> fra planens Tier 3 droppes. Disse dekkes allerede av begreper (som finnes)
> og av `tema:saksbehandling`. De er for smale til å rettferdiggjøre egne
> navigasjonskategorier.

### Saksbehandling-peeling (gradvis strategi)

Nye temaer som absorberer dokumenter fra `tema:saksbehandling`:

```
saksbehandling (405 dok)
  → klage (~25 dok peeles)
  → kontroll (~15 dok peeles)
  → overgangsbestemmelser (~10 dok peeles)
  → rammetillatelse (~10 dok peeles, Tier 3)

Estimert saksbehandling etter peeling: ~345 dok
```

Full splitting vurderes etter at Tier 1+2 temaer har stabilisert seg.

---

## DEL B: BEGREPER (120 totalt)

### Eksisterende begreper — BEHOLDES (80)

Alle 82 eksisterende beholdes, minus 2 som fjernes:

#### Fjernes (2)

| Begrep | Dok | Grunn |
|--------|-----|-------|
| `begrep:villrein` | 2 | Naturforvaltning, ikke byggesak |
| `begrep:sakskostnader` | 1 | Forvaltningsrettslig, ikke byggesak-spesifikt |

#### Deprioriteres i ranking (2)

Beholdes som regex for backward-compat, men vektes ned i søkeresultater:

| Begrep | Dok | Problem |
|--------|-----|---------|
| `begrep:tillatelse` | 408 | Matcher 49% av seksjoner. Null diskrimineringsverdi |
| `begrep:forvaltningsrett` | 317 | For bredt. Gir støy |

### Nye begreper — TIER 1: Grensedragninger, terskelbegreper og § 20-1 tiltakstyper (21 stk)

Disse utløser tolkningstvil og genererer tolkningsuttalelser.
Inkluderer nå **alle sentrale tiltakstyper fra PBL § 20-1** som mangler.

**Grensedragninger og terskelbegreper (14):**

| # | Begrep-ID | Regex | Diskriminerende verdi |
|---|-----------|-------|----------------------|
| 81 | `begrep:hovedombygging` | `\bhovedomb[yø]gging(?:en)?\b` | § 20-1 n). Terskel for full TEK17. PBL §31-2 |
| 82 | `begrep:vedlikehold` | `\bvedlikehold(?:et|sarbeid)?\b` | Grensedragning mot søknadspliktig tiltak |
| 83 | `begrep:paabygg` | `\bpåbygg(?:et|ing)?\b` | § 20-1 a). Distinkt fra tilbygg. Vertikal utvidelse |
| 84 | `begrep:vesentlig-endring` | `\bvesentlig(?:e)?\s+(?:endring|reparasjon)\b` | § 20-1 b). Sentral terskel i søknadspliktvurdering |
| 85 | `begrep:arealformaal` | `\barealformål(?:et|ene)?\b` | Kjernen i planvurdering |
| 86 | `begrep:hensynssone` | `\bhensynssone(?:n|r)?\b` | Planrestriksjoner. Gjennomgangsbegrep |
| 87 | `begrep:tiltaksklasse` | `\btiltaksklasse(?:n|r)?\b` | SAK10-klassifisering. Styrer ansvar og kontroll |
| 88 | `begrep:gjennomfoeringsplan` | `\bgjennomføringsplan(?:en)?\b` | Påkrevd vedlegg i SAK10 |
| 89 | `begrep:baerende-konstruksjon` | `\bbærende\s+konstruksjon(?:er)?\b` | Trigger søknadsplikt ved innvendig arbeid |
| 90 | `begrep:brannskille` | `\bbrannskille(?:t|r)?\b\|\bbranncelle(?:r)?\b` | Trigger søknadsplikt ved innvendig arbeid |
| 91 | `begrep:oppholdsrom` | `\boppholdsrom(?:met)?\b` | Grensebegrep hoveddel/tilleggsdel |
| 92 | `begrep:vaatrom` | `\bvåtrom(?:met)?\b` | Egen tiltakstype. Søknadsplikt-grense |
| 93 | `begrep:kumulering` | `\bkumul(?:ering|ative|ert)\b` | Søknadsunntak: flere små tiltak = søknadsplikt |
| 94 | `begrep:moenehoyde` | `\bmønehøyde(?:n)?\b` | Planbestemmelse. Pendant til gesimshøyde |

**§ 20-1 tiltakstyper som mangler (7):**

> PBL § 20-1 definerer 14 tiltakstyper (a–n). Av disse dekkes kun 5
> av eksisterende begreper (bruksendring, oppdeling-boenhet,
> terrenginngrep, fradeling, parkering). Påbygg og hovedombygging
> dekkes av listen over. Disse 7 mangler:

| # | Begrep-ID | Regex | § 20-1 | Diskriminerende verdi |
|---|-----------|-------|--------|----------------------|
| 95 | `begrep:tilbygg` | `\btilbygg(?:et|ing)?\b` | a) | Hyppigste tiltakstype i brukerspørsmål. «Tilbygg uten søknad?» |
| 96 | `begrep:riving` | `\briving(?:en|stillatelse)?\b\|\brive\b\|\brives\b` | e) | Har tema men mangler begrep — asymmetri |
| 97 | `begrep:fasadeendring` | `\bfasadeendring(?:en|er)?\b` | c) | «Er vindusbytte fasadeendring?» Klassisk spørsmål |
| 98 | `begrep:teknisk-installasjon` | `\bbyggingsteknisk(?:e)?\s+installasjon(?:er)?\b\|\bteknisk(?:e)?\s+installasjon\b` | f) | Pipe, ildsted, heis, varmepumpe, ventilasjon |
| 99 | `begrep:innhegning` | `\binnhegning(?:en|er)?\b\|\bgjerde(?:t|r)?\b` | h) | Gjerde mot veg. Egen tiltakstype med tolkningsspørsmål |
| 100 | `begrep:midlertidig-tiltak` | `\bmidlertidig(?:e)?\s+(?:bygning|konstruksjon|tiltak|anlegg)\b\|\bbrakke(?:rigg|r)?\b\|\bkontorvogn\b` | j) | Overbegrep for campingvogn/husbåt. «Hvor lenge kan brakke stå?» |
| 101 | `begrep:skilt-reklame` | `\bskilt(?:ing)?\b\|\breklame(?:innretning|skilt)?\b` | i) | Egen tiltakstype med plasserings- og fasaderegler. § 30-3 |

### Nye begreper — TIER 2: Høy brukerfrekvens (12 stk)

Hyppige i tolkningsuttalelser og viktige for minst to personaer.

| # | Begrep-ID | Regex | Diskriminerende verdi |
|---|-----------|-------|----------------------|
| 102 | `begrep:solceller` | `\bsolcelle(?:r\|anlegg\|panel)?\b` | Unntaksvurdering. Utbredt tiltak |
| 103 | `begrep:ildsted` | `\bildsted(?:et\|er)?\b` | Søknadsplikt-grense |
| 104 | `begrep:varmepumpe` | `\bvarmepumpe(?:n\|r)?\b` | Utvendig installasjon, tolkningsspørsmål |
| 105 | `begrep:overvann` | `\bovervann(?:shåndtering)?\b` | Nytt kravområde 2024. PBL §28-10 |
| 106 | `begrep:radon` | `\bradon(?:tiltak\|sikring\|konsentrasjon)?\b` | TEK17-krav. Hensynssone |
| 107 | `begrep:avkjoersel` | `\bavkjørsel(?:en\|er)?\b` | Infrastruktur, atkomstvurdering |
| 108 | `begrep:preakseptert-ytelse` | `\bpreakseptert(?:e)?\s+ytelse(?:r)?\b` | TEK17-tolkningsmetode. DiBK-veiledere |
| 109 | `begrep:driftsbygg` | `\bdriftsbygg(?:ning)?(?:en\|er)?\b` | LNF-unntaksbehandling. SAK10 §3-2 |
| 110 | `begrep:takhoyde` | `\btakhøyde(?:n)?\b` | Krav ved tilleggsdel→hoveddel konvertering |
| 111 | `begrep:forurenset-grunn` | `\bforurenset\s+grunn\b\|\bgrunnforurensning\b` | Undersøkelsesplikt. Forurensningsforskriften |
| 112 | `begrep:flomvei` | `\bflomvei(?:en\|er)?\b` | Nytt krav 2024. SAK10 §5-4(j) |
| 113 | `begrep:tilfluktsrom` | `\btilfluktsrom(?:met)?\b` | DSB-krav ved >1000 m² BRA |

### Nye begreper — TIER 3: Fra rapportens innsikter (7 stk)

Sektormyndighets- og vernebegreper som rapporten korrekt identifiserer.

| # | Begrep-ID | Regex | Kilde | Diskriminerende verdi |
|---|-----------|-------|-------|----------------------|
| 114 | `begrep:risikoklasse` | `\brisikoklasse(?:n\|r)?\b` | Rapport | Brann/TEK17 kap 11. RKL 1-6 |
| 115 | `begrep:fredning` | `\bfred(?:et\|ning\|ede)\b` | Plan | Kulturminneloven. Vernestatus |
| 116 | `begrep:SEFRAK` | `\bSEFRAK\b` | Plan | Kulturminneregister |
| 117 | `begrep:dagslys` | `\bdagslys(?:krav)?\b` | Rapport | TEK17 kap 13. Inneklima |
| 118 | `begrep:stormflo` | `\bstormflo(?:nivå)?\b` | Plan | Naturfarehensynssone |
| 119 | `begrep:fjernvarme` | `\bfjernvarme(?:tilknytning)?\b` | Plan | Tilknytningsplikt |
| 120 | `begrep:avfallsplan` | `\bavfallsplan(?:en)?\b` | Plan | Riving/rehabilitering |

### § 20-1 dekning — komplett oversikt

> Etter revisjon dekker begreper alle 14 tiltakstyper i PBL § 20-1:

| Bokstav | Tiltakstype | Begrep | Status |
|---------|-------------|--------|--------|
| a) | oppføring, tilbygg, påbygg, underbygg, plassering | `tilbygg` (NY), `paabygg` (NY) | underbygg → keyword |
| b) | vesentlig endring/reparasjon | `vesentlig-endring` (NY) | OK |
| c) | fasadeendring | `fasadeendring` (NY) | OK |
| d) | bruksendring | `bruksendring` (finnes) | OK |
| e) | riving | `riving` (NY) | OK |
| f) | bygningsteknisk installasjon | `teknisk-installasjon` (NY) | OK |
| g) | oppdeling/sammenføyning boenhet | `oppdeling-boenhet` (finnes) | OK |
| h) | innhegning mot veg | `innhegning` (NY) | OK |
| i) | skilt/reklame | `skilt-reklame` (NY) | OK |
| j) | midlertidige bygninger | `midlertidig-tiltak` (NY) | OK |
| k) | terrenginngrep | `terrenginngrep` (finnes) | OK |
| l) | veg, parkering, landingsplass | `parkering` (finnes) | OK |
| m) | fradeling, arealoverføring | `fradeling` (finnes) | OK |
| n) | hovedombygging | `hovedombygging` (NY) | OK |

### Begreper som IKKE legges til (håndteres som keywords)

Rapportens forslag og § 20-1-ord som er for granulære eller generiske
for begrep-noder. Legges inn som `keywords` i YAML-strukturfilene.

| Forslag | Keyword-plassering |
|---------|--------------------|
| underbygg (§20-1a) | PBL §20-1 keywords |
| terrasse, balkong, takterrasse, platting | PBL §20-5, SAK10 §4-1 keywords |
| carport, pergola, mikrohus, anneks | PBL §20-5, SAK10 §4-1 keywords |
| BTA, %-BYA, MUA, P-rom, S-rom | TEK17 kap 5 keywords |
| etasjeantall, kotehøyde, tomteareal | TEK17 kap 5 keywords |
| detaljregulering, områderegulering | PBL kap 12 keywords |
| plankart, byggeforbud, midlertidig-forbud-mot-tiltak | PBL kap 11-12 keywords |
| brannseksjon, rømningsvei, brannkonsept | TEK17 kap 11 keywords |
| sikkerhetsklasse F1-F3, S1-S3 | TEK17 kap 7 keywords |
| lufttetthet, bygningsfysikk | SAK10 §14-2 keywords |
| nabosamtykke (finnes allerede som begrep) | — |
| samsvarserklæring, kontrollerklæring, sluttrapport | SAK10 kap 14 keywords |
| situasjonsplan, mangelbrev, komplett-søknad | SAK10 kap 5 keywords |
| nabomerknader, gjenboer | PBL §21-3 keywords |
| legalitetsprinsippet, forholdsmessighet, føre-var | Meta-juridisk → keyword |

---

## DEL C: ASYMMETRIER SOM RETTES OPP

| Asymmetri | Nåtilstand | Etter revisjon |
|-----------|------------|----------------|
| Riving mangler som tema | `tema:strandsone` finnes, `tema:riving` ikke | Begge er temaer |
| Mønehøyde mangler som begrep | `begrep:gesimshojde` finnes | Begge er begreper |
| Brannsikkerhet kun begrep | `begrep:brannsikkerhet` finnes, tema ikke | Begge finnes |
| Universell utforming kun begrep | `begrep:universell-utforming` finnes, tema ikke | Begge finnes |
| Vedlikehold implisitt | Eksisterer ikke | `begrep:vedlikehold` + `tema:vedlikehold-vs-tiltak` |
| Bærende konstruksjon/brannskille | Eksisterer ikke | Begge som begreper |
| TEK17 kap 11 utagget | 0 av 15 seksjoner har tema | `tema:brannsikkerhet` dekker |
| TEK17 kap 12 utagget | 0 av 10+ seksjoner har tema | `tema:universell-utforming` dekker |
| TEK17 kap 14 utagget | 0 av 6 seksjoner har tema | `tema:energikrav` dekker |

---

## DEL D: RAPPORTENS TILLEGGSINNSIKTER SOM INTEGRERES

Tre bidrag fra rapporten som ikke dekkes av eksisterende plan:

### D1. SAK10 § 6-2 som sektormyndighets-hub

SAK10 § 6-2 lister alle sektormyndigheter med kompetanseområder.
Implementer som kryss-referanser i build_hypergraph.py:

```
SAK10 § 6-2 → NVE → naturfare → flom/skred/kvikkleire → PBL § 28-1 + TEK17 kap 7
SAK10 § 6-2 → DSB → brann → risikoklasse → PBL § 28-9 + TEK17 kap 11
SAK10 § 6-2 → Riksantikvaren → kulturminne → fredning/SEFRAK → PBL § 31-1
SAK10 § 6-2 → Vegvesen → atkomst → avkjørsel/frisiktsone → PBL § 27-4
```

### D2. Grensedragnings-metadata

For begreper som representerer juridiske terskler, legg til metadata
i build_hypergraph.py:

```python
GRENSEDRAGNINGER = {
    "hovedombygging": {"mot": ["vedlikehold", "vesentlig-endring"], "tolkningstvil": 5},
    "vedlikehold":    {"mot": ["soknadsplikt", "hovedombygging"], "tolkningstvil": 5},
    "bruksendring":   {"mot": ["hoveddel", "tilleggsdel", "boenhet"], "tolkningstvil": 5},
    "vesentlig-endring": {"mot": ["hovedombygging", "vedlikehold"], "tolkningstvil": 4},
    "oppholdsrom":    {"mot": ["hoveddel", "tilleggsdel"], "tolkningstvil": 3},
}
```

### D3. Rettspraksis-tagging

Rapportens HR-referanser for bruksendring (Rt. 1982 s. 1017,
Rt. 1983 s. 1067, HR-2010-412-A) viser at rettspraksis-nodene
bør tagges med de nye begrepene ved neste rebuild.

---

## DEL E: SAMMENDRAG

| Kategori | Nåtilstand | Etter Tier 1+2 | Etter komplett |
|----------|------------|----------------|----------------|
| **Temaer** | 34 | 43 | 48 |
| **Begreper** | 82 | 113 | 120 |
| **Keywords** | 0 | ~80 | ~120 |
| **§ 20-1 dekning** | 5/14 (36%) | 14/14 (100%) | 14/14 (100%) |
| **Saksbehandling-andel** | 65% | ~55% | ~45% |
| **TEK17-dekning** | 23% | ~50% | ~65% |
| **Orphan-seksjoner** | 222 (45%) | ~150 (31%) | ~100 (20%) |

### Implementeringsrekkefølge

```
1. TIER 1 temaer (7 nye)         → størst navigasjonsverdi
2. TIER 1 begreper (14 nye)      → størst søketreffverdi
3. Zombie-tema sammenslåing (4)  → rydder grafen
4. TIER 2 temaer (6 nye)         → TEK17-dekning
5. TIER 2 begreper (12 nye)      → brukerfrekvens
6. Keywords i YAML (~80)         → klassifiserer-kontekst
7. Saksbehandling-peeling        → gradvis over tid
8. TIER 3 (5 temaer + 7 begr.)  → ved kapasitet
9. § 6-2 hub-implementering      → sektormyndighetskoblinger
10. Grensedragnings-metadata     → søkeranking
```

### Testbatteri (13 spørsmål)

Verifiser at listen gir riktige treff:

| # | Spørsmål | Forventet treff |
|---|----------|-----------------|
| 1 | "Er det mulig å omsøke rammesøknad før reguleringsplan er godkjent?" | PBL §1-7, §21-2, §12-15 |
| 2 | "Hvilke krav gjelder for tiltaksklasse 3?" | SAK10 §9-1, §9-2, §9-3, §11-4 |
| 3 | "Hva er kravene til brannsikkerhet i bolighus?" | TEK17 §11-2, §11-5, §11-8, §11-12 |
| 4 | "Hva kreves for universell utforming av nye boliger?" | PBL §29-3 + TEK17 §12-* |
| 5 | "Hvilke energikrav gjelder for nybygg?" | TEK17 §14-1, §14-2 |
| 6 | "Er utskifting av bærende vegg søknadspliktig?" | PBL §20-1 via begrep:baerende-konstruksjon |
| 7 | "Hva er grensen mellom vedlikehold og tiltak?" | PBL §20-1, §31-2 via tema:vedlikehold-vs-tiltak |
| 8 | "Må jeg søke for å rive en garasje?" | PBL §20-1e, §20-5 via tema:riving |
| 9 | "Hva er kravene til overvannshåndtering?" | PBL §28-10, TEK17 §15-8 via tema:overvann |
| 10 | "Trenger jeg søknad for solceller på taket?" | PBL §20-1, §20-5 via begrep:solceller |
| 11 | "Hva er forskjellen mellom vedlikehold og søknadspliktig tiltak?" | PBL §20-1, §31-2 via tema:vedlikehold-vs-tiltak |
| 12 | "Må kommunen høre NVE om kvikkleire?" | PBL §28-1, SAK10 §6-2 via sektormyndighetskobling |
| 13 | "Når er et tiltak hovedombygging?" | PBL §31-2, TEK17 §1-2 via begrep:hovedombygging |
