# Pickup-prompt: Sesjon 20 — Veiledningsdekning + splitting

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 15-19)

### DiBK-veiledninger integrert (sesjon 15-17)
200 DiBK-veiledningsfiler (101 SAK10 + 99 TEK17) integrert som
guidance-noder i hypergrafen. 925 kryssreferanse-kanter.
classify_source_priority() avgjør når forskrift er primærkilde.

### SAK10 §4-1 bokstav-splitting (sesjon 18)
- Forskriften splittet i 7 bokstav-subseksjoner (a–f + gen)
- 80 dokumenter klassifisert til bokstav via mapping-fil
- Veiledningen splittet i 21 per-bokstav dokumentnoder
- Guidance-injeksjon i resolve_question_broad()
- Benchmark: 77% recall, Eckhoff 3.52

### Veiledning-splitting planlagt (sesjon 19)
- Fire splitting-strategier identifisert (bokstav, nummer, headers, ledd)
- 17 veiledningsfiler kartlagt for splitting
- Detaljert plan i denne prompten (Oppgave 2)

### TEK17 veiledning komplett (sesjon 20)
- 34 manglende TEK17-filer (kap. 12-15) kopiert fra kontrollsjekk
- Verifisert byte-for-byte identisk innhold (kun CRLF→LF konvertert)
- `data/incoming/dibk-tek17/` nå 133/133 filer — komplett

### Nåværende nøkkeltall
- Noder: 1734, Hyperkanter: 1148, Paragraph index: 510
- Guidance-noder: 220 (herav 21 for §4-1, resten 1-per-seksjon)
- Eckhoff snittdybde: 3.52
- §§ med ≥3 kildetyper: 66.5%
- Benchmark recall: 77%

---

## OPPGAVE 1 (HØYEST PRIORITET): Verifiser og kompletér SAK10-veiledningsfiler

### Bakgrunn
TEK17-veiledning er nå komplett (133/133 filer). Vi oppdaget at
34 filer manglet i `data/incoming/dibk-tek17/` — kopiert fra
kontrollsjekk-mappen og verifisert byte-for-byte (sesjon 20).

### Oppgave
Gjør tilsvarende verifisering for SAK10-veiledning:

1. **Last inn SAK10 kontrolldata**
   Brukeren må først opprette `data/incoming/dibk-SAK10-kontrollsjekk/`
   med uavhengig innhentet SAK10-veiledning (tilsvarende TEK17-kontrollsjekk).

2. **Sammenlign mot dibk-sak10/**
   - Tell filer i begge mapper
   - Sjekk om filer mangler i `dibk-sak10/`
   - Verifiser at felles filer har identisk innhold (ignorer CRLF/LF)
   - Kopier eventuelle manglende filer, konverter til LF

3. **Nåværende SAK10-status**
   `data/incoming/dibk-sak10/` har 101 .md-filer.
   SAK10 har 104 paragrafer totalt (ifølge sak10_struktur.yaml).
   Kjente mangler: §1-5 (fartøy), §14-9, §14-10 (opphevet).

### Suksesskriterier
- [ ] Kontrollsjekk-mappen er opprettet med uavhengig data
- [ ] Alle filer verifisert — ingen innholdstap
- [ ] Eventuelle manglende filer kopiert og LF-konvertert
- [ ] Fjern kontrollsjekk-mappen når verifisering er ferdig

---

## OPPGAVE 2 (NESTE PRIORITET): Veiledning-splitting for lange filer

### Problemet
Kun SAK10 §4-1 har veiledning splittet i per-bokstav noder.
Mange andre veiledningsfiler er 20-100k tegn og trunceres til 3k
i hypergrafen. Bokstav-spesifikk veiledning når aldri LLM-konteksten.

### De 15 største veiledningsfilene (ekskl. §4-1 som er ferdig)

| # | Veiledning | Tegn | Strategi | Seksjoner | Brukerverdi |
|---|-----------|------|----------|-----------|-------------|
| 1 | SAK10 §13-5 | 101k | Ledd | søker/proj./utf./kontr. | Middels |
| 2 | TEK17 §7-3 | 29k | Nummer | S1/S2/S3 | Middels |
| 3 | SAK10 §16-1 | 28k | Nummer | 21 gebyr-punkter | Middels |
| 4 | SAK10 §4-3 | 27k | Bokstav | a-l | **HØY** |
| 5 | TEK17 §11-8 | 25k | Headers | 38 deler | Middels |
| 6 | SAK10 §8-1 | 25k | Bokstav | a-e | HØY |
| 7 | SAK10 §10-1 | 24k | Bokstav | a-d + a-h | Middels |
| 8 | SAK10 §5-4 | 21k | Bokstav | a-m | HØY |
| 9 | TEK17 §11-12 | 21k | Bokstav | a-e | Middels |
| 10 | TEK17 §11-17 | 16k | Headers | 16 deler | Lav |
| 11 | TEK17 §7-2 | 14k | Nummer | S1/S2/S3 | Middels |
| 12 | SAK10 §11-1 | 14k | Bokstav | 3 deler | Middels |
| 13 | TEK17 §1-3 | 13k | Nummer | 29 definisjoner | Middels |
| 14 | TEK17 §1-2 | 11k | Bokstav | a-q | Middels |
| 15 | SAK10 §12-3 | 11k | Bokstav | a-h | Middels |
| 16 | TEK17 §12-6 | 10k | Bokstav | a-j | Middels |

### Fire splitting-strategier

**Strategi A: Bokstav-splitting (som §4-1)**
Parser "a. ", "b. " etc. som splittgrenser.
Gjelder: SAK10 §4-3, §8-1, §5-4, §10-1, §12-3, §11-1
          TEK17 §11-12, §1-2, §12-6

**Strategi B: Nummer-splitting**
Parser "1. ", "2. " etc. Primær- eller sekundærstruktur.
Primær: SAK10 §16-1, TEK17 §1-3, §7-3, §7-2
Sekundær: SAK10 §4-1 e/f (allerede implementert)

**Strategi C: Header-splitting**
Parser "## " som splittgrenser.
Gjelder: TEK17 §11-8, §11-17

**Strategi D: Ledd-splitting**
Parser per funksjon-ledd.
Gjelder: SAK10 §13-5 (søker/prosjekterende/utførende/kontrollerende)

### Prioritering

**Fase 1: Høy brukerverdi (3 stk)**
1. SAK10 §4-3 (27k, 12 bokstaver) — Unntak fra krav
2. SAK10 §8-1 (25k, 5 bokstaver) — Ferdigattest
3. SAK10 §5-4 (21k, 13 bokstaver) — Søknadsdokumentasjon

**Fase 2: Middels brukerverdi (8 stk)**
4-11. §10-1, §16-1, §13-5, TEK17 §11-12, §7-3, §7-2, §1-3, §11-8

**Fase 3: Lavere prioritet (5 stk)**
12-16. TEK17 §1-2, §11-17, §12-6, SAK10 §12-3, §11-1

### Implementasjonsplan per fil

1. Les veiledningsfilen, identifiser splittgrenser
2. Lag split-config entry i _VEILEDNING_SPLIT_CONFIGS
3. Opprett bokstav-sub-noder hvis de ikke finnes (_BOKSTAV_CONFIGS)
4. Rebuild + test

### Generalisert splitting-system

```python
_VEILEDNING_SPLIT_CONFIGS = [
    {"file": "data/veileder/sak10/sak10-4-3.md",
     "parent_id": "lov:sak10§4-3", "strategy": "bokstav"},
    {"file": "data/veileder/sak10/sak10-8-1.md",
     "parent_id": "lov:sak10§8-1", "strategy": "bokstav"},
    # ... etc.
]
```

Generalisert split_veiledning() dispatcher til riktig
parsing-strategi basert på config.

---

## OPPGAVE 3: Strukturer alle forskriftsfiler med metadata

### Bakgrunn
Etter at veiledningsfilene er komplett (oppgave 1) og splitting av
lange filer er gjort (oppgave 2), må alle forskriftsfiler i
`data/incoming/dibk-sak10/` og `data/incoming/dibk-tek17/` struktureres
med rik metadata for optimal matching mot brukerspørsmål.

### Oppgave
Gå gjennom alle ~237 forskriftsfiler (101 SAK10 + 133 TEK17 + 3 manglende)
og sørg for at hver fil har komplett og nyttig frontmatter.

### Metadata per fil
Hver fil skal ha YAML-frontmatter med minimum:

```yaml
---
id: dibk-veil-tek17-13-1
regulation: tek17          # tek17 eller sak10
section: "13-1"
title: "Generelle krav til ventilasjon"
chapter: 13
chapter_title: "Inneklima og helse"
source_url: https://www.dibk.no/regelverk/...
type: guidance
status: structured         # not_structured → structured

# Søkeoptimalisering:
temaord:                   # Norske temaord som matcher brukerspørsmål
  - ventilasjon
  - inneklima
  - luftkvalitet
konsepter:                 # Juridiske/tekniske konsepter
  - minstekrav til ventilasjon
  - luftmengder
  - avtrekk
relaterte_paragrafer:      # Kryssreferanser fra veiledningsteksten
  - tek17§13-2
  - pbl§29-6
brukerscenarier:           # Typiske spørsmål denne paragrafen besvarer
  - "Hva er kravene til ventilasjon i bolig?"
  - "Hvor mye ventilasjon trengs i et soverom?"
---
```

### Hvorfor temaord og konsepter?
- **Temaord**: Vanlige norske ord brukere søker med. Hjelper
  classifier.py å matche spørsmål → riktig paragraf. F.eks. søker
  folk "ventilasjon" ikke "TEK17 §13-2".
- **Konsepter**: Mer presise fagtermer som disambiguerer mellom
  paragrafer. F.eks. "minstekrav til ventilasjon" vs "avtrekk fra
  kjøkken" peker til ulike §§.
- **Brukerscenarier**: Eksempler på spørsmål. Kan brukes til å
  forbedre klassifisereren og til testing.

### Fremgangsmåte
1. Les hver fil og identifiser innholdet
2. Utled temaord fra veiledningsteksten (5-10 per fil)
3. Utled konsepter fra forskriftskrav og veiledning (3-8 per fil)
4. Kartlegg kryssreferanser (§-refs i teksten)
5. Skriv 2-3 brukerscenarier basert på paragrafens innhold
6. Oppdater frontmatter og sett status: structured

### Prioritering
1. TEK17 kap. 12-15 (nylig lagt til, mangler metadata)
2. SAK10 kap. 4 (søknadsplikt — høyest brukertrafikk)
3. SAK10 kap. 5, 8 (søknad, ferdigattest)
4. Resten av SAK10 og TEK17

### Suksesskriterier
- [ ] Alle ~237 forskriftsfiler har status: structured
- [ ] Alle filer har minst 5 temaord og 3 konsepter
- [ ] Kryssreferanser kartlagt for alle filer
- [ ] classifier.py oppdatert til å bruke temaord i matching
- [ ] Benchmark recall ≥ 77% (ingen regresjon)

---

## OPPGAVE 4 (BAKGRUNN): Andre rettskilder

Disse er lavere prioritet enn oppgave 1-3, men bør ikke glemmes:

### Prop. 115 L (2024-2025) — 48 endrede PBL-paragrafer
Nyeste lovendring (vedtatt juni 2025). Helt fraværende.
Kilde: regjeringen.no. Status: Ikke startet.

### KDD Lovkommentar plandelen — ~150 §§
Gratis kommentarutgave. Infrastruktur klar (fetch_lovkommentar.py).
Blokkert av proxy i cloud-miljø.

### Nye KDD-uttalelser 2024-2025 — est. 30-60 stk
### Nye Sivilombudet 2024-2025 — est. 20-40 stk

---

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| scripts/build_hypergraph.py | split_veiledning_41() — mønster for splitting |
| byggsok/hypergraph_query.py | Guidance-injeksjon (allerede generalisert) |
| data/veileder/sak10/ | 101 veiledningsfiler |
| data/veileder/tek17/ | 133 veiledningsfiler (komplett) |
| data/incoming/dibk-tek17/ | 133 rå incoming-filer (komplett etter sesjon 20) |
| data/incoming/dibk-sak10/ | 101 rå incoming-filer (verifisering gjenstår) |
| data/lovdata_cache/ | Forskriftstekst med bokstav-struktur |
| data/tek17_struktur.yaml | Alle 133 TEK17-§§ med titler |

## Lessons learned (sesjon 15-19)

1. **Veiledning MÅ splittes per bokstav** for §§ med bokstav-struktur
2. **Graf-traversering > keyword-matching** for å finne guidance
3. **Guidance-injeksjon** løser leveranse (etter gap-cutoff)
4. **Sub-node expansion** nødvendig for graf-traversering
5. **Sjekk veiledningsfilen, ikke forskriftsteksten** for struktur
6. **Dekningsgap først, splitting etterpå** — ingen vits å splitte
   filer som ikke eksisterer. Fyll hullene i kap. 12-15 først.
```
