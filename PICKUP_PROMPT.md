# Pickup-prompt: Rettskildeinnhenting (Sesjon 15)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 14)

### Rettskildeanalyse — nye kilder identifisert

Research av tilgjengelige offentlige rettskilder for å forbedre
Eckhoff-dekning. 6 kilder prioritert etter lavt arbeid først.
Full analyse: research/rettskilder-analyse-2026-03-15.md

### Infrastruktur opprettet

- `data/incoming/` — mappe for rå ustrukturert data
- `data/incoming/INNHENTINGSPROMPTER.md` — ferdige prompter per kilde
- CLAUDE.md oppdatert med incoming-workflow
- TASKS.md oppdatert med ny rettskildeseksjon

### Nåværende metrikker

| Metrikk | Verdi |
|---------|-------|
| Eckhoff snittdybde | 2.69 (mål: ≥3.0) |
| §§ med ≥3 kildetyper | 49.9% (mål: ≥55%) |
| eckhoff_score (judge) | ~0.677 |
| recall | ~0.985 |

---

## OPPGAVER (prioritert rekkefølge)

### 1. Hent Prop. 115 L (2024-2025) [LAVT ARBEID, HØY IMPACT]

Nyeste lovendring i PBL, vedtatt juni 2025. 48 endrede paragrafer.
Helt fraværende fra systemet — kritisk for gjeldende rett.

Kilde: https://www.regjeringen.no/no/dokumenter/prop.-115-l-20242025/id3096008/

**Oppgave:**
1. Hent innholdsfortegnelse og alle kapitler fra regjeringen.no
2. Lagre rå tekst i data/incoming/prop-115-l/ (ett kapittel per fil)
3. Opprett _index.yaml med metadata og liste over berørte §§
4. Strukturer til endelig format i data/forarbeider/
5. Rebuild hypergraf og mål Eckhoff-delta

Se fullstendig prompt i data/incoming/INNHENTINGSPROMPTER.md

### 2. Hent KDD Lovkommentar til plandelen [LAVT-MIDDELS ARBEID]

Gratis kommentarutgave fra KDD (2022), dekker alle ~150 plandel-§§.

Kilde: https://www.regjeringen.no/no/dokumenter/lovkommentar-til-plandelen-av-plan-og-bygningsloven-2022/id2904210/

**Oppgave:**
1. Hent kapittelvis fra regjeringen.no
2. Lagre i data/incoming/lovkommentar-plandelen/
3. Strukturer til data/lovkommentar/ (ny mappe)
4. Rebuild og mål

### 3. Hent nye KDD-uttalelser 2024-2025 [LAVT ARBEID]

Estimert 30-60 nye uttalelser vi mangler.

**Oppgave:**
1. List uttalelser på regjeringen.no (PBL + SAK10 + TEK17)
2. Sammenlign med eksisterende i data/tolkningsuttalelser/kdd/
3. Hent manglende → data/incoming/kdd-2024-2025/
4. Strukturer til data/tolkningsuttalelser/kdd/{tema}/

### 4. Hent nye Sivilombudet-uttalelser 2024-2025 [LAVT ARBEID]

Estimert 20-40 nye uttalelser.

**Oppgave:**
1. List uttalelser på sivilombudet.no
2. Sammenlign med eksisterende
3. Hent manglende → data/incoming/sivilombudet-2024-2025/
4. Strukturer til data/tolkningsuttalelser/sivilombudet/

### 5. Rettspraksis-kanter fra frontmatter [FRA FORRIGE SESJON]

54 rettspraksis-noder har 0 hyperkanter. Frontmatter har `related`-felt
som ikke brukes av build_hypergraph.py.

**Oppgave:** Utvid build_hypergraph.py til å opprette kanter fra
rettspraksis `related`-felt.

### 6. DiBK TEK17/SAK10 veiledninger [MIDDELS ARBEID, VELDIG HØY IMPACT]

Når lavt-arbeid-kilder er innhentet, gå videre med:
- DiBK TEK17 veiledning (~133 §§)
- DiBK SAK10 veiledning (~104 §§)
OBS: dibk.no kan blokkere direkte fetch — PDF-alternativ finnes.

---

## KORREKTE §20-1 bokstavdefinisjoner (fra lovtekst)

**VIKTIG**: Bruk ALLTID disse definisjonene.

| Bokstav | Tiltakstype |
|---------|-------------|
| a | oppføring, tilbygging, påbygging, underbygging av bygning, konstruksjon eller anlegg |
| b | vesentlig endring eller vesentlig reparasjon av tiltak som nevnt under a |
| c | fasadeendring |
| d | bruksendring eller vesentlig utvidelse eller vesentlig endring av tidligere drift |
| e | riving av tiltak som nevnt under a |
| f | oppføring, endring eller reparasjon av bygningstekniske installasjoner |
| g | oppdeling eller sammenføyning av bruksenheter i boliger, annen ombygging som medfører fravikelse fra bolig |
| h | oppføring av innhegning mot veg |
| i | plassering av skilt- og reklameinnretninger |
| j | plassering av midlertidige bygninger, konstruksjoner eller anlegg |
| k | vesentlig terrenginngrep |
| l | anlegg av veg, parkeringsplass og landingsplass |
| m | opprettelse av ny grunneiendom, ny anleggseiendom eller nytt jordsameie, opprettelse av ny festegrunn for bortfeste som kan gjelde i mer enn 10 år, eller arealoverføring |
| n | vesentlig endring av bygning, konstruksjon eller anlegg slik at det i det vesentlige blir som et nytt tiltak (hovedombygging) |

---

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| `data/incoming/INNHENTINGSPROMPTER.md` | Fullstendige prompter per kilde |
| `data/incoming/README.md` | Workflow for incoming-data |
| `research/rettskilder-analyse-2026-03-15.md` | Full analyse av kilder |
| `data/pbl_20_1_bokstav_mapping.yaml` | Doc → bokstav mapping (173 docs) |
| `scripts/build_hypergraph.py` | Bygger hypergraf |
| `scripts/eckhoff_judge.py` | Evaluering |
| `tasks/lessons.md` | Lessons learned |

## Lessons learned (sesjon 14)

1. **Lavt arbeid først** — prioriter kilder som er enkle å hente og
   strukturere (regjeringen.no HTML) over kilder som krever scraping
   (dibk.no med 403-blokkering).
2. **incoming/ som mellomledd** — rå data hentes først, struktureres
   etterpå. Unngår å miste data ved feil i struktureringen.
3. **KDD Lovkommentar er en gullgruve** — gratis kommentarutgave som
   syntetiserer flere Eckhoff-nivåer. Oversett i tidligere sesjoner.
4. **Prop. 115 L mangler** — 48 PBL-§§ endret juni 2025, kritisk
   for korrekte svar om gjeldende rett.
```
