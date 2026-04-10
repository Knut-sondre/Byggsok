# TEK17 Prosjekteringsassistent — Implementeringsplan

> Sist oppdatert: 2026-04-09
> Branch: `claude/ultrathink-phase-1-dDCY1`
> Status: Fase 1 ferdig, Fase 1.5 (kapittelverifisering) pågår

---

## Arkitekturbeslutning

Tre-lags arkitektur med klar arbeidsdeling:

```
Lag 1: Profil (YAML)        → Hvilke kapitler/seksjoner gjelder?
Lag 2: Derivasjon (YAML)    → Hva er styringsparametrene?
Lag 3: Kravresolusjon (LLM) → Hva krever hver seksjon konkret?
```

**Prinsipp:** YAML for deterministiske binære beslutninger.
LLM for tolkning av veiledning og tabellresolusjon.

---

## Datagrunnlag (allerede tilgjengelig)

| Data | Plassering | Omfang |
|------|-----------|--------|
| TEK17 lovtekst | `data/lovdata_cache/tek17_sections.json` | 133 §§, 105k tegn |
| TEK17 struktur | `data/tek17_struktur.yaml` | Kapitler, deler, seksjoner |
| DiBK veiledning | `data/veiledning/Tek-17/` | 265 md-filer, 13k linjer |
| DiBK veiledning (splittet) | Subseksjoner som `tek17-11-8/b.md` | Tabeller med preaksepterte ytelser |

**Viktig funn:** Veiledningsdataene inneholder de faktiske tabellene
med preaksepterte ytelser (brannmotstand, U-verdier, ventilasjonskrav).
Lag 3 trenger bare å LESE disse — ikke å vite dem på forhånd.

---

## Lag-for-lag: Programmatisk vs. LLM-vurdert

### Lag 1: Tiltakstype → Profil

**Status:** ✅ Ferdig (Fase 1 implementert)

#### Hva er programmatisk

| Oppgave | Metode | Begrunnelse |
|---------|--------|-------------|
| §1-2-parsing til profiler | Programmatisk | §1-2 lister eksplisitt hvilke §§ som gjelder for hver kategori. Lovteksten ER regelen. |
| Tiltakstype → profil mapping | Programmatisk (med LLM-verifisering) | Mappingen er stabil — 60 typer til 8 profiler. Kodes én gang. |
| Engine-evaluering | Programmatisk | Ren logikk: profil + kapittel → gjelder/gjelder ikke |

#### Hva trenger LLM-vurdering

| Oppgave | Hvorfor LLM | Kontekst som må leses | Estimat |
|---------|-------------|----------------------|---------|
| **Verifiser §1-2-profiler** | §1-2 har 9 ledd med komplekse leddhenvisninger. LLM bør lese og kryss-sjekke mot YAML. | §1-2 lovtekst (3263 tegn) + tek17_profiles.yaml | ~10 min |
| **Legg til prosjekt_kontekst-akse** | PBL §31-2 (eksisterende bygg) krever juridisk lesning. Hva trigger full TEK17 vs. berørte deler? | PBL §31-2 lovtekst + KDD-uttalelser om hovedombygging | ~30 min |
| **Kvalitetssjekk tiltakstype-mapping** | Noen mappinger er skjønnsmessige (fasadeendring → innvendig, tekn_inst → innvendig). Bør verifiseres. | Tiltakstypelisten + SAK10 §4-1 veiledning | ~15 min |

#### Konkret neste steg for lag 1

1. **LLM leser §1-2** og verifiserer at alle 9 ledd er korrekt kodet i profiles
2. **LLM leser PBL §31-2** og designer prosjekt_kontekst-aksen
3. Programmatisk: utvid `ProjectProfile` med nye felter
4. Programmatisk: oppdater engine.py til å håndtere prosjekt_kontekst

---

### Lag 2: Parameterderivering + Seksjonsporter

**Status:** ⚠️ Grunnstruktur ferdig (22 porter), trenger kapittelvis verifisering

#### Hva er programmatisk

| Oppgave | Metode | Begrunnelse |
|---------|--------|-------------|
| Risikoklasse-tabell (§11-2) | Programmatisk | 6 verdier, enkel lookup |
| Brannklasse-regler (§11-3) | Programmatisk | ~6 betingelsesregler |
| Konsekvensklasse | Programmatisk | ~3 regler |
| Engine som evaluerer porter | Programmatisk | Ren condition-matching |
| Opprydding av kap 11 YAML | Programmatisk | Slett komponent-detaljer, behold porter |

#### Hva trenger LLM-vurdering — PER KAPITTEL

Her er hovedarbeidet. For hvert kapittel må LLM:
1. Lese kapittelet i lovteksten
2. Identifisere kapittelets **kategoriseringsakse**
3. Definere **derivasjonsregler** for aksen
4. Identifisere seksjoner med **betinget applicability** (ikke alltid-gjelder)
5. Skrive ~2-5 seksjonsporter

**Kapittelgjennomgang — estimert arbeid:**

| Kap | Navn | Kategoriseringsakse | Seksjon-porter å definere | LLM-arbeid | Vanskelighetsgrad |
|-----|------|---------------------|--------------------------|------------|-------------------|
| 1 | Felles | Tiltakstype (allerede i lag 1) | 0 | Ingen | ✅ Ferdig |
| 2-4 | Dokumentasjon | Ingen betingelser | 0 | Ingen | ✅ Trivielt |
| 5-6 | Grad av utnytting | Reguleringsplan (utenfor scope) | 0 | Ingen | ✅ Utenfor scope |
| 7 | Naturpåkjenninger | Fareklasse (F1-F3, S1-S3) | 1 (§7-4 unntak) | Lese §7-1 til §7-4 | Lav |
| 8 | Uteareal | UU-kravnivå | 3-4 (§8-2, §8-5, §8-6, §8-7 UU-betinget) | Lese §8-1 til §8-9 | Lav |
| 9 | Ytre miljø | BRA-terskler | 2 (§9-6 >300m², §9-7 >100m²) | Lese §9-6, §9-7 | Lav |
| 10 | Konstruksjon | Konsekvensklasse (CC1-3) | 0 | Lese §10-2 | Lav |
| **11** | **Brann** | **BKL, RK** | **5-6** | **Lese §11-1 til §11-17** | **Middels** (allerede POC) |
| **12** | **Planløsning** | **Bygningstype + UU-terskel** | **6-8** | **Lese §12-1 til §12-18** | **Høy** |
| **13** | **Inneklima** | **Bygningsbruk + romtype** | **3-4** | **Lese §13-1 til §13-16** | **Middels** |
| **14** | **Energi** | **Energikategori (13 typer)** | **2-3** | **Lese §14-1 til §14-5** | **Middels** |
| 15 | Installasjoner | Systemtype | 2-3 (heis, VA) | Lese §15-1 til §15-15 | Middels |
| 16 | Heiskontroll | har_heis | 1 | Lese §16-1 | Lav |
| 17 | Klima/livsløp | BRA-terskel | 1 | Lese §17-1 | Lav |
| 18 | Overgang | Ikke relevant | 0 | Ingen | ✅ Utenfor scope |

**Totalt: ~25-35 seksjonsporter, fordelt på ~10 kapitler som trenger LLM-gjennomgang.**

#### Hvordan gjennomføre LLM-gjennomgangen

For hvert kapittel (prioritert rekkefølge: 11, 14, 12, 13, 15, resten):

```
1. Les alle seksjoner i kapittelet fra tek17_sections.json
2. For hver seksjon: gjelder den alltid, eller har den betingelser?
3. Hvis betinget: hva er betingelsen? (etasjer, brukskategori, BRA, etc.)
4. Skriv porten som YAML: "section_id: condition"
5. Identifiser kapittelets styringsparameter og derivasjonsregel
```

**Denne oppgaven er perfekt for LLM manuell vurdering** — det er
lovtekst-lesning som krever juridisk forståelse. ~2-3 timer totalt
fordelt på ~10 kapitler, med veiledning som støttekontekst.

---

### Lag 3: AI-kravresolusjon

**Status:** ❌ Ikke startet

Lag 3 har to komponenter: **infrastruktur** (programmatisk) og
**kravresolusjon** (LLM runtime).

#### Infrastruktur — programmatisk

| Komponent | Beskrivelse | Implementeringsarbeid |
|-----------|-------------|----------------------|
| **Kontekstlaster** | Mapper seksjon-ID → veiledningsfiler. Laster riktige md-filer basert på gjeldende seksjoner fra lag 2. | Moderat — les _index.yaml + filstruktur, bygg mapping |
| **Prompt-mal** | Strukturert prompt som gir LLM: prosjektprofil, styringsparametre, lovtekst, veiledning. Ber om strukturert output. | Moderat — prompt engineering |
| **Output-parser** | Parser LLM-output til `Requirement`-objekter. JSON mode eller strukturert format. | Lav |
| **Cache** | Cacher resultat for identiske (seksjon + parametre)-kombinasjoner. Samme BKL+seksjon = samme krav. | Lav |
| **Seksjon-gruppering** | Grupper seksjoner per kapittel for effektive LLM-kall. Ikke 87 enkelt-kall, men ~12 kapittel-kall. | Lav |

#### Kravresolusjon — LLM runtime

For hvert gjeldende kapittel, ett LLM-kall med:

**Input:**
```
Prosjekt: {tiltakstype}, {brukskategori}, {etasjer}, {bra}
Styringsparametre: BKL={brannklasse}, RK={risikoklasse}
Gjeldende seksjoner: §11-4, §11-6, §11-7, §11-8, ...

--- LOVTEKST ---
{full_text for gjeldende seksjoner}

--- VEILEDNING MED PREAKSEPTERTE YTELSER ---
{veiledning md-filer for gjeldende seksjoner}

Oppgave: For hver gjeldende seksjon, angi de konkrete
kravverdiene som gjelder for dette prosjektet.
Bruk preaksepterte ytelser fra veiledningen.
Formater som JSON.
```

**Output:** Strukturerte krav per seksjon med verdier, kilder, noter.

#### Kvalitetssikring av lag 3 — LLM manuell vurdering (utvikling)

Før lag 3 kan brukes i produksjon, trengs det kvalitetssikring
av veiledningsdataene per kapittel:

| Oppgave | Metode | Hvorfor |
|---------|--------|---------|
| **Tabelllesbarhet** | LLM leser veiledning, verifiserer at tabeller er parseable | Noen tabeller har formateringsproblemer (celler smelter sammen) |
| **Output-mal per seksjon** | LLM identifiserer hva hver seksjon "produserer" | §11-4 produserer brannmotstandsverdi, §14-2 produserer energiramme + U-verdier |
| **Input-behov per seksjon** | LLM identifiserer hvilke parametre som trengs | §11-8 trenger BKL + romtype, §14-2 trenger energikategori |
| **Spot-test: 10 scenarioer** | Kjør 10 prosjekter gjennom hele pipelinen, sammenlign med forventet output | Fanger systematiske feil |

**Prioritert rekkefølge for QA:**

1. **Kap 11 (brann)** — mest komplekst, 21 veiledningsfiler for §11-8 alene.
   LLM bør lese alle og verifisere at tabellene gir riktige verdier.
   Estimat: ~45 min LLM-arbeid.

2. **Kap 14 (energi)** — vel-strukturert, 13 bygningskategorier.
   Veiledningen (tek17-14-2.md) har komplett tabell.
   Estimat: ~15 min LLM-arbeid.

3. **Kap 12 (planløsning)** — mange betingede krav (UU, heis, tilgjengelig boenhet).
   18 seksjoner med varierende kompleksitet.
   Estimat: ~30 min LLM-arbeid.

4. **Kap 13 (inneklima)** — rom-avhengig, trenger romprogram-input.
   Estimat: ~20 min LLM-arbeid.

---

## Implementeringssekvens

### Fase 1: Input-modell + lag 2 slanking ✅ FERDIG

Ferdigstilt 2026-04-09 på `claude/ultrathink-phase-1-dDCY1`.

**Hva ble gjort:**
- **1a** ProjectProfile utvidet med 10 nye felter + 3 deriverte
- **1b** §1-2 verifisert (9 ledd) — fiks: bruksendring_tilleggsdel
  partial exclusion, nye profiler: studentbolig, seterbruk
- **1c** tek17_applicability.yaml slanket: 466→165 linjer,
  22 seksjonsporter + 1 kapittelport, kravverdier fjernet (→ Lag 3)
- **1d** Energikategori-mapping: 13 kategorier fra §14-2

**Testresultater (5 scenarioer, oppdatert etter Chat 6):**

| Scenario | Profil | Seksjoner | BKL | Heis |
|----------|--------|-----------|-----|------|
| Enebolig 180m² 2etg | standard | 100/133 | 1 | nei |
| Boligblokk 4etg | standard | 121/133 | 2 | ja |
| Driftsbygning | driftsbygning | 91/133 | 2 | nei |
| Riving 200m² | riving | 15/133 | 1 | nei |
| Kontorbygg 3etg | standard | 120/133 | 2 | ja |

---

### Fase 1.5: Kapittelvis verifisering (6 separate chatter)

> **Hvorfor egen fase:** Portene fra Fase 1 er basert på en
> førstegangslesning av lovtekstens førsteledd. Full verifisering
> krever lesning av HELE lovteksten + DiBK-veiledningen for å fange
> betingelser skjult i underordnede ledd, tabeller og unntak.
> Hvert kapittel tas i en egen chat for å holde konteksten fokusert.

**Metode for hver chat:**

```
1. Les ALLE §§ i kapittelet fra data/lovdata_cache/tek17_sections.json
2. Les veiledning fra data/veiledning/Tek-17/tek17-{kap}-*/
3. For hver §: gjelder den alltid, eller er den betinget?
4. Verifiser eksisterende porter i tek17_applicability.yaml
5. Legg til/korriger porter
6. Identifiser kapittelets styringsparametre for Lag 3
7. Kjør engine-test for kapittelet
8. Commit og push
```

**Chat-plan (prioritert rekkefølge):**

| # | Chat | Kapittel | §§ | Porter nå | Hva sjekkes | Vanskelighet |
|---|------|----------|-----|-----------|-------------|-------------|
| 1 | **Kap 11** | Brann | 17 | 2 (§11-5, §11-15) | Verifiser porter + identifiser styringsparametre (BKL, RK). Sjekk §11-12 sprinkler/alarm-betingelser. | Middels |
| 2 | **Kap 14** | Energi | 5 | 0 | §14-5 unntak (≤70m² frittstående, fritidsbolig). Verifiser energikategori-mapping mot veiledning. | Middels |
| 3 | **Kap 12** | Planløsning | 18 | 2 (§12-2, §12-3) | Mest komplekst. §12-7/§12-8 UU-betinget? §12-9 bad UU-betinget? §12-11 balkong? Mange potensielle nye porter. | Høy |
| 4 | **Kap 13** | Inneklima | 16 | 2 (§13-2, §13-3) | Bolig vs. ikke-bolig. §13-5 radon-betingelser? §13-8 utsyn? Romtype-avhengighet for Lag 3. | Middels |
| 5 | **Kap 15** | Installasjoner | 15 | 7 (heis/løft) | Sjekk VA-seksjoner (§15-5 til §15-8). Sjekk varme-seksjoner (§15-1 til §15-4). | Middels |
| 6 | **Kap 7-10 + 16-17** | Samlet | 25 | ✅ 7 porter (§7-4, §8-10, §9-6/8/9/10, §17-1) | Verifisert. §9-6/8/9 differensiert nybygg/endring. §8-10 opphevet. Kap 16 admin/drift. §17-1 krever nybygg/hovedombygging. | ✅ Ferdig |

**Pickup-prompt:** Se `prosjektering/PICKUP_PROMPT.md`

---

### Fase 2: Lag 3 infrastruktur

**Oppgave 2a: Kontekstlaster** (programmatisk)
- Bygg mapping: seksjon-ID → veiledningsfiler
- Håndter både enkeltfiler og mapper med subseksjoner
- Prioriter: last tabeller/preaksepterte ytelser fremfor generell tekst

**Oppgave 2b: Prompt-mal** (programmatisk + LLM-testing)
- Design prompt som gir korrekt og strukturert output
- Test med 3-5 seksjoner manuelt
- Iterer på format basert på LLM-output kvalitet

**Oppgave 2c: Output-parser + cache** (programmatisk)

### Fase 3: Lag 3 kvalitetssikring (1-2 sesjoner)

**Oppgave 3a: Kap 11 brann QA** (LLM-vurdering)
- Les alle 21 veiledningsfiler for §11-8
- Verifiser tabellverdier
- Kjør 3 testscenarioer (BKL1 enebolig, BKL2 blokk, BKL3 sykehus)

**Oppgave 3b: Kap 14 energi QA** (LLM-vurdering)
- Verifiser energiramme-tabell
- Verifiser U-verdi-tabell
- Test med 2 scenarioer (småhus, kontorbygg)

**Oppgave 3c: Kap 12+13 QA** (LLM-vurdering)

### Fase 4: End-to-end testing (1 sesjon)

**Oppgave 4a: 10 testscenarioer** (programmatisk + LLM-verifisering)
- 5 nybygg (enebolig, blokk, kontor, driftsbygning, mikrohus)
- 3 endring (tilbygg, bruksendring, innvendig)
- 2 spesial (riving, anlegg)

---

## Arbeidsdeling: Programmatisk vs. LLM

| Type arbeid | Timer | Hvem |
|-------------|-------|------|
| **Programmatisk** (kode, YAML, infrastruktur) | ~6-8t | Claude Code |
| **LLM manuell vurdering** (lesing av lovtekst og veiledning) | ~3-4t | Claude (i kontekst) |
| **Test og validering** | ~2-3t | Claude Code + verifisering |
| **Totalt** | **~12-15t** | **3-5 sesjoner** |

## Viktige designbeslutninger som gjenstår

1. **Romprogram-input for kap 13:** Trenger vi det, eller gir vi
   generelle krav og lar brukeren spørre per rom i lag 3?
   → Anbefaling: generelle krav + interaktiv per-rom i lag 3.

2. **LLM-modell for lag 3:** ✅ **BESLUTTET: Sonnet (claude-sonnet-4-6)**.
   Tabellresolusjon krever presisjon — verdien av korrekthet er høyere
   enn kostnadsforskjellen mot Haiku. Opus kan vurderes for
   kvalitetssikring av spesielt komplekse kapitler (§11-8 brannmotstand).

3. **Caching-strategi:** Cache per (seksjon × parametersett) eller
   per (kapittel × parametersett)?
   → Anbefaling: per kapittel — færre kall, bedre sammenheng.

4. **Offline-modus:** Skal systemet fungere uten API-tilgang (bare lag 1+2)?
   → Anbefaling: ja — sjekkpunktlisten (lag 1+2) er verdifull standalone.
