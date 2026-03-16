# Pickup-prompt: DiBK-veiledning integrert (Sesjon 16)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 15-16)

### DiBK-veiledninger integrert i hypergrafen

200 DiBK-veiledningsfiler (101 SAK10 + 99 TEK17) er konvertert fra
data/incoming/ til data/veileder/ og integrert i hypergrafen som
ny kildetype "guidance". Veiledning er KUN tilgjengelig via
graf-traversering fra konkrete §§ — ikke via tekstsøk (BM25/keyword/
embedding). Dette sikrer at veiledning ikke flommer kontekst.

### Eckhoff-løft

| Metrikk | Før | Etter |
|---------|-----|-------|
| Eckhoff snittdybde | 2.69 | **3.20** |
| §§ med ≥3 kildetyper | 49.9% | **59.5%** |
| §§ med 0 kildetyper | 35 | **7** |
| Veiledning-dekning | 0 §§ | **249 §§** |

### Infrastruktur opprettet (sesjon 14)

- `data/incoming/` — mappe for rå ustrukturert data
- `data/incoming/INNHENTINGSPROMPTER.md` — ferdige prompter per kilde
- `scripts/convert_dibk_guidance.py` — konverteringsskript for DiBK

### Bug-fix: lookup_document() type guard

Utvidet `lookup_document()` i hypergraph_query.py til å håndtere
alle dokumenttyper (guidance, court_ruling, etc.) og data-tree ID-format.

---

## OPPGAVER (prioritert rekkefølge)

### 1. §-referanse-parsing for veiledning [LAVT ARBEID, HØY IMPACT]

Veiledningstekster refererer ofte til andre §§ (f.eks. SAK10 § 4-1
nevner PBL § 20-5, § 29-4, § 30-4). Parsing av disse ville skapt
~300-500 nye kryssreferanse-kanter i hypergrafen.

**Oppgave:**
1. I `scripts/build_hypergraph.py`, linje ~1228: legg til `"veiledning"`
   i listen over typer som får §-referanse-parsing fra brødtekst:
   `if fm_type in ("rettspraksis", "forarbeid", "veiledning"):`
2. Rebuild hypergraf og mål antall nye kanter
3. Sjekk at kryssreferansene er korrekte (stikkprøve 5 filer)

### 2. Tema-ekstraksjon for veiledning [LAVT ARBEID, MIDDELS IMPACT]

Veiledninger bør tagges med temaer (soknadsplikt, dispensasjon, etc.)
for bedre graf-oppslag.

**Oppgave:**
1. I `scripts/build_hypergraph.py`, linje ~1298: legg til `"veiledning"`
   i listen over typer som får tema-ekstraksjon:
   `if fm_type in ("rettspraksis", "rundskriv", "forarbeid", "veiledning"):`
2. Rebuild og sjekk at veiledninger får relevante temaer

### 3. Hent manglende TEK17-veiledningsfiler [LAVT ARBEID]

34 TEK17-filer mangler fra incoming (kap. 12-15 delvis):
- tek17-12-12 til tek17-12-18 (7 filer)
- tek17-13-1 til tek17-13-16 (16 filer)
- tek17-14-1 til tek17-14-5 (5 filer)
- tek17-15-1 til tek17-15-6 (6 filer)

**Oppgave:**
1. Hent manglende filer fra dibk.no
2. Kjør convert_dibk_guidance.py på nytt
3. Rebuild hypergraf

### 4. Hent Prop. 115 L (2024-2025) [LAVT ARBEID, HØY IMPACT]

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

### 5. Hent KDD Lovkommentar til plandelen [LAVT-MIDDELS ARBEID]

Gratis kommentarutgave fra KDD (2022), dekker alle ~150 plandel-§§.

Kilde: https://www.regjeringen.no/no/dokumenter/lovkommentar-til-plandelen-av-plan-og-bygningsloven-2022/id2904210/

### 6. Hent nye KDD-uttalelser 2024-2025 [LAVT ARBEID]

Estimert 30-60 nye uttalelser vi mangler.

### 7. Hent nye Sivilombudet-uttalelser 2024-2025 [LAVT ARBEID]

Estimert 20-40 nye uttalelser.

---

## DiBK-veiledning: Arkitekturvalg

Viktig kontekst for fremtidige endringer:

- **Kun graf-traversering**: Guidance er bevisst utelatt fra
  `_SEARCHABLE_TYPES`, `_BM25_TYPES`, `_EMB_TYPES` i hypergraph_query.py
- **Relasjon "veileder"**: Brukt for guidance → § kobling (vekt 1)
- **Eckhoff-nivå**: guidance teller som eget Eckhoff-nivå i diagnose
- **Ingen Eckhoff-boost/injeksjon**: Guidance er IKKE i `_ECKHOFF_BOOST`
  eller `_ECKHOFF_TYPES` — dette er by design
- **Hvis recall for tekniske spørsmål er dårlig**: Vurder å legge
  guidance inn i BM25 med lav vekt for utvalgte kapitler (TEK17 5-7, 11)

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
| `data/veileder/sak10/` | 101 strukturerte SAK10-veiledninger |
| `data/veileder/tek17/` | 99 strukturerte TEK17-veiledninger |
| `scripts/convert_dibk_guidance.py` | Konverterer incoming → veileder |
| `scripts/build_hypergraph.py` | Bygger hypergraf (DATA_SCAN_DIRS inkl. veileder) |
| `scripts/diagnose_hypergraph.py` | Eckhoff-metrikker (inkl. guidance-nivå) |
| `data/incoming/INNHENTINGSPROMPTER.md` | Fullstendige prompter per kilde |
| `research/rettskilder-analyse-2026-03-15.md` | Full analyse av kilder |
| `scripts/eckhoff_judge.py` | Evaluering |
| `tasks/lessons.md` | Lessons learned |

## Lessons learned (sesjon 15-16)

1. **Graf-traversering er nok for veiledning** — DiBK-veiledning trenger
   ikke tekstsøk. Graf-traversering fra klassifiserte §§ gir presis
   oppdagelse uten kontekst-flood.
2. **lookup_document() type guard** — Nye nodetyper MÅ legges til i
   type-sjekker i query-laget (lookup_document, lookup_source). Ellers
   blokkeres CLI og andre oppslag.
3. **Eckhoff-effekten av veiledning er stor** — 200 filer løftet
   snittdybden fra 2.69 til 3.20 (+0.51) og ≥3 fra 49.9% til 59.5%.
4. **incoming/ som mellomledd** — rå data hentes først, struktureres
   etterpå. Unngår å miste data ved feil i struktureringen.
5. **Prop. 115 L mangler fortsatt** — 48 PBL-§§ endret juni 2025,
   kritisk for korrekte svar om gjeldende rett.
```
