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

**Oppgave 2a: Kontekstlaster** **[KODE]**
- Bygg mapping: seksjon-ID → veiledningsfiler
- Håndter både enkeltfiler og mapper med subseksjoner
- Prioriter: last tabeller/preaksepterte ytelser fremfor generell tekst

**Oppgave 2b: Prompt-mal** **[KODE]** + **[MANUELL]** (iterativ testing)
- Programmatisk: Skriv prompt-template med jinja2 eller f-strings
- Manuell: Claude-i-kontekst tester malen på 3-5 seksjoner og
  evaluerer output-kvalitet (struktur, korrekthet, tabelltolkning)
- Programmatisk: Itererer på mal basert på funn

**Oppgave 2c: Output-parser** **[KODE]**
- JSON mode eller strukturert format
- Parser LLM-output til `Requirement`-objekter

**Oppgave 2d: Runtime-cache** **[KODE]**
- Cache per (kapittel × parametersett) — valgt strategi
- Nøkkelformat: hash av kapittel + relevante params
- Lagringsform: lokal JSON/sqlite for v1, vurder Redis senere

**Oppgave 2e: Romprogram-inferens** **[KODE]** + **[MANUELL]** (regler)
- Programmatisk: `infer_romprogram(tiltakstype) → [Rom]` med
  `må_bekreftes=True` på alle inferrerte rom
- Manuell: Claude-i-kontekst definerer standardrom per tiltakstype
  basert på veiledningsdata (f.eks. nybygg_bolig → 3 soverom etc.)

### Fase 3: Lag 3 kvalitetssikring (claude.ai-arbeidsflyt)

> **Viktig — Fase 3 kjøres i claude.ai, ikke Claude Code.** Hvert
> kapittel har for store kontekstkrav (kap 11 alene har 21
> veiledningsfiler for §11-8) til at Claude Code-subagenter kan
> håndtere dem pålitelig. Claude.ai har større kontekstvindu og
> støtter fil-upload, noe som passer perfekt for disse oppgavene.

#### Arbeidsflyt

```
data/lovdata_cache/          ┌───────────────────────┐
data/veiledning/Tek-17/  ───▶│ build_qa_packages.py  │
                             └──────────┬────────────┘
                                        │
                             ┌──────────▼────────────┐
                             │  tasks/qa-packages/   │
                             │  ─ BRIEFING.md        │
                             │  ─ PROMPTS.md         │
                             │  ─ chat-e-kap11-*.md  │
                             │  ─ chat-f-kap14-*.md  │
                             │  ─ chat-g-kap12-13.md │
                             └──────────┬────────────┘
                                        │
                                    ┌───▼───┐
                                    │  Du   │  (last ned + upload)
                                    └───┬───┘
                                        │
                          ┌─────────────▼─────────────┐
                          │   claude.ai (Sonnet/Opus) │
                          │   - Upload 2 filer        │
                          │   - Lim inn prompt        │
                          │   - Produser QA-doc       │
                          └─────────────┬─────────────┘
                                        │
                                    ┌───▼───┐
                                    │  Du   │  (copy + commit)
                                    └───┬───┘
                                        │
                             ┌──────────▼────────────┐
                             │  tasks/qa-results/    │
                             │  ─ kap11-brann-qa.md  │
                             │  ─ kap14-energi-qa.md │
                             │  ─ kap12-13-qa.md     │
                             └───────────────────────┘
```

Full arbeidsflyt dokumentert i `tasks/qa-packages/README.md`.

#### Oppgaver

**Oppgave 3a: Kap 11 brann QA** **[MANUELL]** (claude.ai)
- Les alle 21 veiledningsfiler for §11-8
- Verifiser tabellverdier (brannmotstand per brannklasse)
- Dokumenter struktur for `tek17-11-8/`-mappen (a.md til q.md)
- Kjør 3 testscenarioer (enebolig brannklasse 1, boligblokk
  brannklasse 2, sykehus brannklasse 3)
- Output: `tasks/qa-results/kap11-brann-qa.md`

**Oppgave 3b: Kap 14 energi QA** **[MANUELL]** (claude.ai)
- Verifiser energiramme-tabell (13 bygningskategorier, §14-2(1))
- Verifiser alternativ compliance-tabell (§14-2(2), "punktene 1-9")
- Verifiser U-verdi-tabell (§14-3, både normal og laftede)
- Dokumenter alle 5 ledd i §14-5
- Test med 2 scenarioer (småhus, kontorbygg)
- Output: `tasks/qa-results/kap14-energi-qa.md`

**Oppgave 3c: Kap 12+13 QA** **[MANUELL]** (claude.ai)
- Kap 12: Alle 18 §§, UU-krav, heis-krav, tilgjengelig boenhet,
  målkrav (bredder, høyder, stigninger) til YAML
- Kap 13: Alle 16 §§, ventilasjonskrav per romtype (§13-2 bolig,
  §13-3 publikum/arbeid), radon, lyd, fukt, våtrom
- Romtype-taksonomi som matcher `prosjektering/romprogram.yaml`
- Output: `tasks/qa-results/kap12-13-qa.md`

#### Kvalitetskrav til QA-dokumentene

Hvert QA-dokument skal:

1. **Bruke eksakte ProjectProfile-feltnavn** (brannklasse, ikke
   BKL; risikoklasse, ikke RK; bra, ikke BRA). Se BRIEFING.md
   seksjon 2 for komplett liste.
2. **Bruke korrekte `prosjekt_kontekst`-verdier**: `nybygg`,
   `hovedombygging`, `endring_eksisterende`, `bruksendring`.
3. **Ha kildehenvisning** på hver tabellverdi, som peker til
   paragraf/ledd + veiledningsfil.
4. **Være flattbart til `Requirement`**-dataklassen fra
   `prosjektering/parser.py` — hver kravverdi skal kunne
   uttrykkes som (section_id, krav_type, verdi, ledd, enhet,
   kilde, note).
5. **Følge output-malen** i BRIEFING.md seksjon 4.

#### Gjenstående Fase 3-arbeid

Fase 3 dekker kun kap 11, 12, 13, 14. QA av kap 7-10, 15, 16, 17
er **ikke** planlagt. Disse kapitlene har enklere portlogikk og
mindre komplekse tabeller, så de kan håndteres i Fase 4/5 hvis
behovet viser seg.

### Fase 4: End-to-end testing ✅ FERDIG

**Oppgave 4a: 10 testscenarioer** **[KODE]** + **[MANUELL]** (verifisering)
- ✅ Programmatisk: `tests/test_e2e.py` med 17 pytest-tester over 10
  scenarioer. Alle passerer. Forventede verdier i
  `tests/fixtures/e2e-expected.yaml`.
- ✅ Manuell Lag 3-verifisering: 3 prioriterte scenarioer testet via
  Claude Code-agenter (100% kravmatch på alle 3). Dokumentert i
  `tasks/qa-results/e2e-verifisering.md`.
- 5 nybygg (enebolig, blokk, kontor, driftsbygning, mikrohus)
- 3 endring (tilbygg, bruksendring, innvendig)
- 2 spesial (riving, anlegg)

---

## Arbeidsdeling: Oppgavelista for gjenstående arbeid

**Marker-nøkkel:**
- **[KODE]** — Claude Code skriver kode/YAML/tester deterministisk.
  Ingen lovtekst-tolkning kreves. Rent kodearbeid.
- **[MANUELL]** — Claude-i-kontekst (LLM) leser lovtekst/veiledning og
  gjør juridisk vurdering. Resultatet lagres som YAML/MD-dokumentasjon
  eller kode. Éngangsarbeid under utvikling — ikke runtime.

### Gjenstående arbeid — kronologisk sjekkliste

| # | Oppgave | Type | Fil/output |
|---|---------|------|-----------|
| **Lag 1 gjenstående** | | | |
| L1.1 | ✅ Legg til `prosjekt_kontekst`-akse (PBL §31-2) | **[MANUELL]** | `tek17_profiles.yaml` + `engine.py` |
| L1.2 | ✅ Kvalitetssjekk tiltakstype-mapping (skjønnsmessige valg) | **[MANUELL]** | `tek17_profiles.yaml` |
| **Fase 2: Lag 3 infrastruktur** | | | |
| 2a | Kontekstlaster: seksjon → veiledningsfiler | **[KODE]** | `prosjektering/context_loader.py` |
| 2b.1 | Prompt-mal (template-kode) | **[KODE]** | `prosjektering/prompts.py` |
| 2b.2 | Prompt-mal (test/iter med 3-5 seksjoner) | **[MANUELL]** | `prosjektering/prompts.py` |
| 2c | Output-parser (JSON → `Requirement`) | **[KODE]** | `prosjektering/parser.py` |
| 2d | Runtime-cache (kapittel × params) | **[KODE]** | `prosjektering/cache.py` |
| 2e.1 | Romprogram-inferens (inferenskode + `må_bekreftes`) | **[KODE]** | `prosjektering/romprogram.py` |
| 2e.2 | Definer standardrom per tiltakstype | **[MANUELL]** | `prosjektering/romprogram.yaml` |
| 2f | Offline-modus / `--with-requirements`-flagg | **[KODE]** | `prosjektering/engine.py` |
| **Fase 3: Lag 3 kvalitetssikring** (kjøres i claude.ai, ikke Claude Code) | | | |
| 3a | Kap 11 brann QA (§11-8 tabeller) | **[MANUELL]** | `tasks/qa-results/kap11-brann-qa.md` |
| 3b | Kap 14 energi QA (energirammer, U-verdier) | **[MANUELL]** | `tasks/qa-results/kap14-energi-qa.md` |
| 3c | Kap 12+13 QA (UU, ventilasjon per rom) | **[MANUELL]** | `tasks/qa-results/kap12-13-qa.md` |
| **Fase 4: End-to-end** ✅ | | | |
| 4a.1 | ✅ Kjør 10 testscenarioer gjennom pipelinen | **[KODE]** | `tests/test_e2e.py`, `tests/fixtures/e2e-expected.yaml` |
| 4a.2 | ✅ Verifiser output mot lovtekst (3/3 Lag 3-tester 100%) | **[MANUELL]** | `tasks/qa-results/e2e-verifisering.md` |

**Oppsummering:**
- **[KODE]:** 9 oppgaver (2a, 2b.1, 2c, 2d, 2e.1, 2f, 4a.1)
- **[MANUELL]:** 9 oppgaver (L1.1, L1.2, 2b.2, 2e.2, 3a, 3b, 3c, 4a.2)

Hver **[MANUELL]**-oppgave produserer et konkret artefakt (YAML, MD
eller Python-struktur). Selve lesingen av lovtekst er ikke
sluttproduktet — den resulterer alltid i noe som lagres i repoet.

## Viktige designbeslutninger som gjenstår

1. **Romprogram-input for kap 13:** ✅ **BESLUTTET: Hybrid med inferens.**
   - Brukeren kan valgfritt oppgi romprogram (areal + bruk per rom).
   - Hvis ikke oppgitt: systemet infererer standard romtyper fra
     tiltakstype (f.eks. `nybygg_bolig` → 3 soverom, bad, kjøkken, stue).
   - **Inferrerte rom markeres ALLTID som `må_bekreftes: true`** i output,
     slik at brukeren ser hva som er antatt og hva som er oppgitt.
   - Lag 3 gir både generelle kapittelkrav OG per-rom-krav for de
     rom som er kjent (oppgitt eller inferrert).

2. **LLM-modell for lag 3:** ✅ **BESLUTTET: Sonnet (claude-sonnet-4-6)**.
   Tabellresolusjon krever presisjon — verdien av korrekthet er høyere
   enn kostnadsforskjellen mot Haiku. Opus kan vurderes for
   kvalitetssikring av spesielt komplekse kapitler (§11-8 brannmotstand).

3. **Caching-strategi:** Per (kapittel × parametersett) — anbefalt, ikke besluttet.
   > **NB:** Cache er IKKE et alternativ til LLM-manuelt arbeid.
   > De to er helt forskjellige ting:
   > - **LLM-manuelt arbeid** = éngangsverifisering (Fase 1.5, Fase 3)
   >   hvor Claude-i-kontekst leser lovtekst/veiledning under utvikling.
   >   Resultatene lagres som YAML-porter og dokumentasjon.
   > - **Cache (Fase 2c)** = runtime-optimalisering for Lag 3
   >   produksjonskall. Når en sluttbruker kjører motoren, caches
   >   LLM-svaret slik at identiske inputs ikke trigger nye API-kall.
   > Cachen sparer penger i drift, men erstatter ikke det manuelle
   > verifiseringsarbeidet som må gjøres uansett.

4. **Offline-modus:** Skal systemet fungere uten API-tilgang (bare lag 1+2)?
   → Anbefaling: ja — sjekkpunktlisten (lag 1+2) er verdifull standalone.

---

## Fase 5-vurdering: Produksjonsklarhet etter E2E-testing

> Vurdering utført etter fullført Fase 4 (2026-04-12).

### Er systemet klart for CLI-integrasjon?

**Ja, med forbehold.** Lag 1+2 er produksjonsklart:

1. **`TEK17Engine.evaluate()`** kjører deterministisk og offline for
   alle 10 testede scenarioer uten exception. Gjeldende kapitler og
   seksjoner stemmer med TEK17-reglene i `tek17_profiles.yaml` og
   `tek17_applicability.yaml`.
2. **Prosjektprofil-derivasjon** (brannklasse, risikoklasse,
   konsekvensklasse, prosjekt_kontekst, krav_om_heis, er_boligblokk)
   fungerer korrekt for alle testede kombinasjoner.
3. **CLI-grensesnittet** eksisterer allerede i `engine.py:_cli()` og
   kan integreres i `byggsok/cli.py` som en ny subkommando.

**Lag 3 krever Anthropic API-nøkkel** og er derfor en opt-in-funksjon
via `--with-requirements`. Promptene og parseren er verifisert, men
produksjonsbruk krever:
- Retry-logikk for API-feil
- Kostnadssporing per kall
- Rate limiting

### Er det systematiske mangler som må fikses før produksjon?

**Tre funn fra E2E-testingen:**

1. **krav_type-navngivning er ustandardisert.** LLM-en genererer
   frie snake_case-navn (`u_verdi_vindu_dor` vs. `u_verdi_vindu_og_dor`,
   `lekkasjetall` vs. `lekkasjetall_50pa`). Uten en kanonisk taksonomi
   er det vanskelig å sammenligne krav på tvers av prosjekter.

   *Anbefaling:* Definer en kanonisk krav_type-taksonomi per kapittel
   i YAML og inkluder den i system-prompten som eksempler. Alternativt
   kan `parser.py` utvides med en alias-mapping for normalisering.

2. **Risikoklasse-mapping er for grovkornet.** Brukskategori 5
   (driftsbygning) → RK 6 i lookupen, mens TEK17 §11-2 gir
   driftsbygning med husdyrrom RK 2. Brukskategori-systemet (6 verdier)
   er for grovt for direkte mapping til risikoklasser (6 verdier).

   *Anbefaling:* Legg til et `virksomhetstype`-felt i
   `ProjectProfile` som disambiguerer innen en brukskategori.

3. **Store kapitler nær token-grensen.** Kap 12 med 18 seksjoner
   genererer ~31k tokens i prompten. Kap 11 (brann) er sannsynligvis
   enda større. Ved full Lag 3-kjøring kan dette overskride Sonnet-
   budsjetter med mye kontekst.

   *Anbefaling:* Implementer chunking — del store kapitler i grupper
   på 5-8 seksjoner og kjør Lag 3 sekvensielt. Alternativt: bruk
   `applicable_sections()` til å filtrere bort seksjoner som er
   gated ut for det spesifikke prosjektet.

### Anbefalinger for neste fase

**Prioritert rekkefølge for Fase 5:**

| # | Oppgave | Type | Effekt | Status |
|---|---------|------|--------|--------|
| 5.1 | CLI-subkommando `prosjektering` i `byggsok/cli.py` | [KODE] | Brukertilgjengelig | ❌ Gjenstår |
| 5.2 | krav_type-taksonomi (YAML + prompt-integrasjon) | [MANUELL]+[KODE] | Konsistent output | ✅ Ferdig |
| 5.3 | Lag 3 retry + error handling | [KODE] | Produksjonsstabilitet | ❌ Gjenstår |
| 5.4 | Chunking av store kapitler | [KODE] | Skalering | ✅ Ferdig |
| 5.5 | Output-formatering (JSON, Markdown, tekst) | [KODE] | Brukervennlighet | ❌ Gjenstår |
| 5.6 | QA for kap 7-10, 15 (ved behov) | [MANUELL] | Bredere dekning | ❌ Gjenstår |
| 5.7 | Brukerdokumentasjon | [KODE] | Onboarding | ❌ Gjenstår |

**5.2 og 5.4 er ferdig (2026-04-12):**

- **5.2**: `prosjektering/krav_type_taksonomi.yaml` definerer kanoniske
  krav_type-navn for kap 11, 12, 13, 14 med aliaser. System-prompten
  inkluderer automatisk de kanoniske navnene per kapittel.
  `normalize_krav_type()` i `parser.py` mapper aliaser ved parsing.
  6 kjente alias-problemer fra E2E-testing løst.

- **5.4**: `chunk_chapter_sections()` i `prompts.py` deler store
  kapitler i grupper under max_chars (220k default). `call_lag3()`
  oppdatert til å automatisk chunke, bygge prompter per chunk, og
  konkatenere Requirement-listene. Kap 12 (120k chars) og kap 11
  (170k chars) passer i én chunk med 220k-grensen, men chunking
  aktiveres automatisk ved behov.

**5.1 er prerequisite for CLI-bruk.** Uten CLI-integrasjon er
pipelinen bare tilgjengelig via Python-import.
