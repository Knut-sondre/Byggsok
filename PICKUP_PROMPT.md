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

### Nåværende nøkkeltall
- Noder: 1734, Hyperkanter: 1148, Paragraph index: 510
- Guidance-noder: 220 (herav 21 for §4-1, resten 1-per-seksjon)
- Eckhoff snittdybde: 3.52
- §§ med ≥3 kildetyper: 66.5%
- Benchmark recall: 77%

---

## OPPGAVE 1 (HØYEST PRIORITET): Dekk manglende TEK17-veiledning

### Problemet
34 TEK17-paragrafer mangler veiledningsfiler. To hele kapitler (13, 14)
har NULL dekning. Disse er kritiske tekniske krav (inneklima, energi)
som brukere ofte spør om.

### Manglende filer per kapittel

**Kap. 13: Inneklima og helse — 16 av 16 mangler (100%)**
§13-1 til §13-16. Dekker ventilasjon, termisk, radon, støy, lys,
fukt, våtrom. Svært høy brukerverdi.

Mangler: tek17-13-1.md til tek17-13-16.md

**Kap. 14: Energi — 5 av 5 mangler (100%)**
§14-1 til §14-5. Dekker energikrav, energieffektivitet, energiforsyning.
Høy brukerverdi.

Mangler: tek17-14-1.md til tek17-14-5.md

**Kap. 12: Planløsning — 7 av 18 mangler (38.9%)**
§12-1 til §12-11 finnes. Mangler:
- §12-12 (avfallssystem og kildesortering)
- §12-13 (dør, port og lignende)
- §12-14 (trapp)
- §12-15 (utforming av rekkverk)
- §12-16 (rampe)
- §12-17 (vindu og andre glassfelt)
- §12-18 (skilt, styrings- og betjeningspanel)

**Kap. 15: Installasjoner — 6 av 15 mangler (40%)**
§15-7 til §15-15 finnes. Mangler:
- §15-1 (generelle krav til varme-/kjøleinstallasjoner)
- §15-2 (sentralvarmeinstallasjon)
- §15-3 (røykkanal og skorstein)
- §15-4 (varmepumpe- og kuldeinstallasjon)
- §15-5 (innvendig vanninstallasjon)
- §15-6 (innvendig avløpsinstallasjon)

### SAK10 — nesten komplett (3 mangler)
- §1-5 (fartøy) — sjelden, lav prioritet
- §14-9 og §14-10 — opphevet, irrelevant

### Fremgangsmåte

1. **Hent veiledning fra DiBK (dibk.no)**
   Hver § har veiledning på forutsigbar URL:
   `https://dibk.no/regelverk/byggteknisk-forskrift-tek17/{kap}/{paragraf}`

   Bruk WebFetch eller manuell innhenting. Hvis dibk.no blokkerer (403),
   prøv PDF-alternativ fra regjeringen.no.

2. **Strukturer som markdown med YAML-frontmatter**
   Følg mønsteret i eksisterende filer, f.eks. data/veileder/tek17/tek17-12-1.md:
   ```yaml
   ---
   id: dibk-veil-tek17-13-1
   title: "Veiledning til TEK17 § 13-1"
   law: tek17
   section: "13-1"
   source: dibk.no
   type: guidance
   ---
   ```

3. **Rebuild hypergraf**
   `python scripts/build_hypergraph.py` — plukker opp nye filer automatisk.

4. **Verifiser**
   `python scripts/diagnose_hypergraph.py` — sjekk at TEK17 guidance-dekning
   øker fra 99/133 til 133/133.

### Suksesskriterier
- [ ] Alle 34 manglende TEK17-veiledningsfiler opprettet
- [ ] Kap. 13 (16 filer) og kap. 14 (5 filer) er høyest prioritet
- [ ] Kap. 12 (7 filer) og kap. 15 (6 filer) deretter
- [ ] Rebuild bekrefter 133/133 TEK17 guidance-dekning
- [ ] Eckhoff snittdybde ≥ 3.52 (ingen regresjon)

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

## OPPGAVE 3 (BAKGRUNN): Andre rettskilder

Disse er lavere prioritet enn oppgave 1-2, men bør ikke glemmes:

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
| data/veileder/tek17/ | 99 veiledningsfiler (34 mangler!) |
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
