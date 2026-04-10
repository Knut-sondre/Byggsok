# Pickup Prompt — TEK17 Kapittelverifisering

> Bruk denne prompten i en ny chat for å starte neste
> kapittelverifisering. Kopier hele prompten.

---

## Kontekst

Du jobber med TEK17 prosjekteringsassistenten i `prosjektering/`-mappen.
Branch: `claude/ultrathink-phase-1-dDCY1`

**Tre-lags arkitektur:**
- **Lag 1** (ferdig): tiltakstype → profil → gjeldende kapitler (`tek17_profiles.yaml`)
- **Lag 2** (under verifisering): seksjonsporter → gjeldende seksjoner (`tek17_applicability.yaml`)
- **Lag 3** (ikke startet): AI-kravresolusjon med veiledning

**Status:** Fase 1 er ferdig. 22 seksjonsporter + 1 kapittelport er
definert, men basert på en førstegangslesning. Nå skal hvert kapittel
verifiseres grundig mot full lovtekst + veiledning.

---

## Filer du trenger å lese

1. `prosjektering/DESIGN_PLAN.md` — Implementeringsplan (les Fase 1.5)
2. `prosjektering/tek17_applicability.yaml` — Nåværende porter (165 linjer)
3. `prosjektering/tek17_profiles.yaml` — Profiler og parameter-derivasjon
4. `prosjektering/engine.py` — Evalueringsmotor
5. `data/lovdata_cache/tek17_sections.json` — Lovtekst for alle 133 §§
6. `data/veiledning/Tek-17/` — DiBK-veiledning (265 md-filer)

---

## Chat-plan — alle kapitler verifisert

| # | Kapittel | Status | Merknader |
|---|----------|--------|---------------|
| 1 | Kap 11 (Brann) | ✅ Ferdig | Verifisert 2026-04-09. 2 porter (§11-5, §11-15). Lag 3-params dokumentert (BKL, RK). |
| 2 | Kap 14 (Energi) | ✅ Ferdig | Verifisert 2026-04-09. Kapittelport (fritidsbolig ≤70 m²) + §14-2/§14-5 gates for §14-5(1)(3)-unntak. Ny param: er_frittstaende. |
| 3 | Kap 12 (Planløsning) | ✅ Ferdig | §12-2 korrigert (har_boenhet), §12-8/§12-9/§12-10 lagt til. UU-/boenhet-betinget. |
| 4 | Kap 13 (Inneklima) | ✅ Ferdig | Kun §13-2/§13-3 porter. §13-5 radon verifisert som alltid-gjelder. Romtype-krav dokumentert for Lag 3. |
| 5 | Kap 15 (Installasjoner) | ✅ Ferdig | Nye porter: §15-2 (sentralvarme), §15-3 (skorstein), §15-4 (varmepumpe). §15-15 utvidet. |
| 6 | Kap 7-10 + 16-17 (Samlet) | ✅ Ferdig | §9-6/8/9 differensiert nybygg/endring. §8-10 opphevet. Kap 16 admin/drift. §17-1 krever nybygg/hovedombygging. |

**Status:** Alle 6 kapittelverifiseringer er ferdigstilt. Fase 1.5 er fullført. Klar for Fase 2 (Lag 3 infrastruktur).

---

## Generell oppgavebeskrivelse (gjelder ALLE chatter)

```
Les prosjektering/DESIGN_PLAN.md (spesielt Fase 1.5-seksjonen).

Jobb på branch claude/ultrathink-phase-1-dDCY1.

For kapittel [X], gjør følgende:

1. Les ALLE §§ i kapittelet fra data/lovdata_cache/tek17_sections.json
   (full tekst, alle ledd — ikke bare første ledd)

2. Les relevant veiledning fra data/veiledning/Tek-17/tek17-{X}-*/
   (fokuser på betingelser, unntak, tabeller)

3. For HVER § i kapittelet, vurder:
   a) Gjelder den ALLTID når kapittelet gjelder? → Ingen port nødvendig
   b) Er den BETINGET av prosjektparametere? → Definer port
   c) Er betingelsen allerede korrekt i tek17_applicability.yaml?

4. Oppdater tek17_applicability.yaml:
   - Korriger feilaktige porter
   - Legg til manglende porter
   - Fjern porter som viser seg å være unødvendige

5. Identifiser kapittelets STYRINGSPARAMETRE for Lag 3:
   - Hva er kapittelets kategoriseringsakse?
   - Hvilke parametre driver kravverdiene innenfor kapittelet?
   - Dokumenter dette som kommentar i YAML-en

6. Sjekk at nye/endrede porter trenger nye ProjectProfile-felter.
   Hvis ja, legg dem til i engine.py.

7. Kjør test:
   python3 -c "
   from prosjektering.engine import TEK17Engine, ProjectProfile
   engine = TEK17Engine()
   # Test med relevant scenario for kapittelet
   profile = ProjectProfile(tiltakstype='nybygg_bolig', ...)
   result = engine.evaluate(profile)
   for s in result.sections:
       if s.section_id.startswith('{X}-'):
           print(f'§{s.section_id}: applies={s.applies}, scope={s.scope}')
   "

8. Commit og push til claude/ultrathink-phase-1-dDCY1

9. Oppdater PICKUP_PROMPT.md — marker kapittelet som ✅
```

---

## Kapittelspesifikke instruksjoner

### Chat 1: Kap 11 (Brann) — 17 §§

**Nåværende porter:** §11-5 (eksplosjon), §11-15 (husdyr)

**Fokusområder:**
- §11-4: Bæreevne varierer med BKL — er det en port eller en Lag 3-sak?
  (Svar: Lag 3 — alle BKL-er har bæreevne-krav, bare VERDIEN varierer)
- §11-6: Brannspredning mellom byggverk — ledd 7 har campingplass-unntak
- §11-7: Brannseksjoner — gjelder alltid? Eller bare over viss størrelse?
- §11-12: Sprinkler (ledd 1) — betinget av RK≥4 + heis? Brannalarm (ledd 2) — RK 2-6?
  Er dette porter eller Lag 3? (Porter = seksjon gjelder/gjelder ikke.
  Sprinkler/alarm er krav INNENFOR §11-12, altså Lag 3.)
- §11-13 ledd 2: Bolig RK4 med ≤8 etasjer — ett trapperom tillatt
- §11-17: Oppstillingsplass — betinget av etasjer?

**Styringsparametre å identifisere:**
- BKL (brannklasse) — allerede i derivasjon
- RK (risikoklasse) — allerede i derivasjon
- Andre? (brannseksjonsstørrelse, sprinkler-modifikasjoner)

**Test-scenario:** Enebolig BKL1, blokk BKL2, kontorbygg BKL3

---

### Chat 2: Kap 14 (Energi) — 5 §§

**Nåværende porter:** Ingen (alle gjelder alltid)

**Fokusområder:**
- §14-5: TO separate unntak:
  - Ledd 1: Frittstående bygning ≤70 m² → kun §14-1, §14-3, §14-4(1)
  - Ledd 2: Fritidsbolig ≤70 m² → kap 14 gjelder IKKE
  Trenger porter for §14-2, §14-4, §14-5 basert på dette.
- §14-2: 13 energikategorier — verifiser mapping mot veiledning
- §14-3: Minimumskrav — gjelder alltid? Eller har den egne unntak?
- §14-4: Energiforsyning — ledd 1 vs. hele (se §14-5 ledd 1)

**Styringsparametre:** energikategori (13 typer)

**Test-scenario:** Småhus 180m², fritidsbolig 50m², kontorbygg 800m²

---

### Chat 3: Kap 12 (Planløsning) — 18 §§

**Nåværende porter:** §12-2 (tilgjengelig boenhet), §12-3 (heis)

**Fokusområder:**
- §12-1: Funksjonskrav — gjelder alltid, men UU-delen er betinget?
  Ledd 2: "Byggverk for publikum og arbeidsbygning skal være
  universelt utformet" — betinget av offentlig_tilgjengelig?
- §12-4: Inngangsparti — ledd har UU-krav. Port?
- §12-7: Rom — ledd 4 er "tilgjengelig boenhet"-spesifikt
- §12-8: Entré — ledd 1 UU, ledd 2 tilgjengelig boenhet
- §12-9: Bad — ledd 1 tilgjengelig boenhet, ledd 2 alltid?
- §12-10: Bod — annet ledd er boenhet-spesifikt
- §12-11: Balkong — ledd 3 tilgjengelig boenhet
- §12-12: Avfallssystem — gjelder alltid?
- §12-16: Rampe — UU-betinget?
- §12-18: Skilt etc. — UU-betinget?

**NB:** Mange §§ har LEDD som er UU/tilgjengelig-boenhet-betinget,
mens seksjonen som helhet gjelder alltid. Dette er typisk en
Lag 3-sak (hvilke ledd gjelder), ikke en port (seksjonen gjelder/ikke).
Vær kritisk: bare definer en port hvis HELE seksjonen kan falle bort.

**Styringsparametre:** krav_om_heis, offentlig_tilgjengelig, har_boenhet

**Test-scenario:** Enebolig 1etg (ingen heis), boligblokk 4etg (heis),
kontorbygg (UU)

---

### Chat 4: Kap 13 (Inneklima) — 16 §§

**Nåværende porter:** §13-2 (bolig), §13-3 (ikke-bolig)

**Fokusområder:**
- §13-1: Generelle ventilasjonskrav — gjelder alltid
- §13-2 vs §13-3: Gjensidig eksklusive (bolig vs. publikum/arbeid) — verifiser
- §13-4: Termisk inneklima — gjelder alltid?
- §13-5: Radon — ledd 1 alltid, ledd 2-3 betinget (boenhet med rom
  under terreng)? Sjekk lovtekst nøye.
- §13-6: Lyd — gjelder alltid? Eller betinget av bygningstype?
- §13-7: Lys — gjelder alltid
- §13-8: Utsyn — gjelder alltid? (Unntatt i bruksendring_tilleggsdel)
- §13-9 til §13-16: Fukt/våtrom — gjelder generelt alltid

**Styringsparametre for Lag 3:**
- Bygningsbruk (bolig vs. arbeid vs. publikum)
- Romtype (soverom, kjøkken, bad, kontor etc.)
- Ventilasjonskrav per romtype (26 m³/h per sengeplass etc.)

**Test-scenario:** Bolig (§13-2 gjelder), kontorbygg (§13-3 gjelder)

---

### Chat 5: Kap 15 (Installasjoner) — 15 §§

**Nåværende porter:** §15-9 til §15-15 (heis/løft)

**Fokusområder:**
- §15-1 til §15-4: Varme/kjøle — gjelder alltid? Eller bare når
  slik installasjon finnes? (§15-2 sentralvarme, §15-3 skorstein,
  §15-4 varmepumpe — logisk betinget av installasjon)
- §15-5 til §15-8: VA — gjelder alltid for byggverk med VA?
  (De fleste bygninger har VA. Anlegg/konstruksjoner kanskje ikke.)
- §15-9 til §15-15: Heis/løft — allerede dekket, verifiser

**Styringsparametre:** Hvilke installasjoner som finnes (heis, VA,
varme, kjøling, skorstein, varmepumpe)

**Test-scenario:** Bolig med vedovn, kontorbygg med heis

---

### Chat 6: Kap 7-10 + 16-17 (Samlet) — 25 §§

**Nåværende porter:** §7-4 (fjellskred), §9-6 (avfallsplan),
§9-7 (kartlegging), §9-10 (vedovn), kap 16 (har_heis), §17-1 (klimagass)

**Fokusområder:**
- Kap 7: §7-2 og §7-3 har sikkerhetsklasser (F1-F3, S1-S3).
  Er dette porter eller Lag 3? (Sannsynligvis Lag 3 — alle bygg
  i flomutsatt område trenger vurdering, verdien varierer.)
- Kap 8: §8-3 uteoppholdsareal — UU-ledd i ledd 5? §8-8 parkering
  — ledd 1-3 UU-betinget, ledd 4-5 elbil-betinget. §8-9 trapp —
  ledd 2 UU. Er disse porter eller Lag 3-saker?
- §9-8 og §9-9: Refererer til §9-6 — betinget av samme terskel?
- Kap 10: Ingen porter forventet, bekreft
- Kap 16: Er hele kapittelet relevant for prosjektering, eller
  bare administrative bestemmelser for drift?
- §17-1: Verifiser at "boligblokk og yrkesbygning" er riktig
  tolket (er_boligblokk OR brukskategori >= 2)

**Test-scenario:** Enebolig (ingen heis, ingen avfallsplan),
boligblokk (heis, avfallsplan, klimagassregnskap)

---

## Etter alle 6 chatter

Når alle kapitler er verifisert:
1. Oppdater denne filen — alle 6 markert ✅
2. Kjør full test med alle 5 scenarioer fra Fase 1
3. Oppdater DESIGN_PLAN.md — Fase 1.5 ferdig
4. Klar for Fase 2 (Lag 3 infrastruktur)
