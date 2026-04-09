# TEK17 Prosjekteringsassistent — Implementeringsplan

> Sist oppdatert: 2026-04-09
> Branch: `claude/tek17-ai-design-MV1uf`
> Status: Arkitektur besluttet, implementering ikke startet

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

**Status:** ✅ POC ferdig, trenger utvidelse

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

**Status:** ⚠️ POC for kap 11 (for detaljert), resten mangler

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

### Fase 1: Input-modell + lag 2 slanking (denne/neste sesjon)

**Oppgave 1a: Utvid ProjectProfile** (programmatisk)
```python
# Nye felter:
energikategori: str | None          # "smaahus", "boligblokk", etc.
prosjekt_kontekst: str = "nybygg"   # "nybygg" | "eksisterende" | "bruksendring"
er_hovedombygging: bool = False     # PBL §31-2
har_heis: bool = False
har_sprinkler: bool = False
```

**Oppgave 1b: LLM leser §1-2 og verifiserer profiler** (LLM-vurdering)
- Les §1-2 alle 9 ledd
- Kryss-sjekk mot tek17_profiles.yaml
- Flagg eventuelle feil/mangler

**Oppgave 1c: LLM definerer seksjonsporter for alle kapitler** (LLM-vurdering)

Delt i 4 del-chats etter kompleksitet:

| Del-chat | Kapitler | Porter | Lovtekst å lese | Estimat |
|----------|----------|--------|-----------------|---------|
| **1c-i** | 7, 8, 9, 10, 16, 17 (enkle) | ~8 | ~15 korte seksjoner | ~20 min |
| **1c-ii** | 11 (brann) | ~6 | 17 seksjoner, POC finnes | ~30 min |
| **1c-iii** | 14 (energi) + 15 (installasjoner) | ~5 | 20 seksjoner | ~30 min |
| **1c-iv** | 12 (planløsning) + 13 (inneklima) | ~10 | 34 seksjoner, mest komplekst | ~45 min |

Hver del-chat bruker denne prompten:

```
Prosjekt: Byggsok TEK17 Prosjekteringsassistent
Branch: claude/tek17-ai-design-MV1uf

Les prosjektering/DESIGN_PLAN.md for kontekst.

Oppgave: Definer seksjonsporter for kapittel [X].

1. Les alle seksjoner i kapittelet fra data/lovdata_cache/tek17_sections.json
2. Identifiser kapittelets kategoriseringsakse og derivasjonslogikk
3. For hver seksjon: gjelder den alltid, eller har den betingelser?
4. Skriv porter som YAML i dette formatet:

  chapter_X:
    categorization_axis: [akse]
    derivation: [utledningsregel]
    section_gates:
      "X-Y": "betingelse"  # bare betingede seksjoner
    # Seksjoner uten gate gjelder alltid for sin profil

5. Legg resultatet inn i prosjektering/tek17_applicability.yaml
6. Commit og push til branchen
```

1c-ii (kap 11) skal OGSÅ slette de eksisterende 400 linjene med
komponent-krav og erstatte med ~6 slanke porter.

**Oppgave 1d: Energikategori-mapping** (LLM-vurdering, kan slås sammen med 1c-iii)
- Les §14-2 tabell og veiledning (`data/veiledning/Tek-17/tek17-14-2.md`)
- Definer mapping fra brukerinput til de 13 energikategoriene
- Håndter tvetydige case (brukskategori 1 → småhus ELLER boligblokk?)
- Håndter tvetydige tilfeller (brukskategori 1 → småhus ELLER boligblokk?)

### Fase 2: Lag 3 infrastruktur (neste sesjon)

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

2. **LLM-modell for lag 3:** Haiku (billig, rask) eller Sonnet/Opus
   (bedre tabellforståelse)? Tabellresolusjon krever presisjon.
   → Anbefaling: Sonnet for lag 3 (verdien av korrekthet > kostnad).

3. **Caching-strategi:** Cache per (seksjon × parametersett) eller
   per (kapittel × parametersett)?
   → Anbefaling: per kapittel — færre kall, bedre sammenheng.

4. **Offline-modus:** Skal systemet fungere uten API-tilgang (bare lag 1+2)?
   → Anbefaling: ja — sjekkpunktlisten (lag 1+2) er verdifull standalone.
