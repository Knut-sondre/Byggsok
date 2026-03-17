# Pickup-prompt: Veiledning-splitting for lange forskrifter (Sesjon 19)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 15-18)

### DiBK-veiledninger integrert (sesjon 15-17)
200 DiBK-veiledningsfiler (101 SAK10 + 99 TEK17) integrert.
925 kryssreferanse-kanter. classify_source_priority() avgjør når
forskrift er primærkilde. Eckhoff snittdybde: 3.52.

### SAK10 §4-1 bokstav-splitting (sesjon 18)
- Forskriften splittet i 7 bokstav-subseksjoner (a–f + gen)
- 80 dokumenter klassifisert til bokstav via mapping-fil
- Generalisert _BOKSTAV_CONFIGS system i build_hypergraph.py
- **Veiledningen splittet i 21 per-bokstav dokumentnoder:**
  - intro, a, b, c, d, e1-e5, f1-f10, ledd2-4
  - Bokstav e: 5 sub-items (vegg, reparasjon, våtrom, installasjon, ildsted)
  - Bokstav f: 10 sub-items (levegg, innhegning, skilt, antenne, etc.)
- **Guidance-injeksjon i resolve_question_broad():**
  - Sub-node expansion inkluderer bokstav-IDer i graf-traversering
  - Injiserer de 3 mest relevante veiledningsnodene i resultater
  - Keyword-matching styrer valg: garasje→a, terrasse→d, levegg→f1/f2
  - text_snippet bevares for guidance i tier 3
- Benchmark: 77% recall, Eckhoff 3.52 (uendret)

### Arkitektur for veiledning-splitting
Mønsteret fra §4-1 kan gjenbrukes:
1. `split_veiledning_41()` i build_hypergraph.py parser veiledningsfilen
2. Erstatter én stor node med N mindre, hver koblet til riktig sub-node
3. Guidance-injeksjon finner dem via graf-traversering
4. Ingen endring i classifier.py — alt skjer i grafen

---

## NESTE OPPGAVE: Veiledning-splitting for resten av TEK17/SAK10

### Problemet
Kun SAK10 §4-1 har veiledning splittet i per-bokstav noder.
Mange andre veiledningsfiler er 20-100k tegn og trunceres til 3k
i hypergrafen. Bokstav-spesifikk veiledning når aldri LLM-konteksten.

### Analyse: Hva bør splittes?

Selve forskriftsteksten er kort (kun 6 av 237 §§ > 3k tegn), men
veiledningsfilene er enorme. Her er de 15 største:

| # | Veiledning | Tegn | Struktur | Bokstaver/seksjoner | Brukerverdi |
|---|-----------|------|----------|-------------------|-------------|
| 1 | SAK10 §13-5 | 101k | Ledd (4 funksjoner) | søker/proj./utf./kontr. | Middels (godkjenningsområder) |
| 2 | SAK10 §4-1 | 52k | Bokstav+nummer | 21 noder | ✅ FERDIG |
| 3 | TEK17 §7-3 | 29k | Nummer (3 sikkerhetsklasser) | S1/S2/S3 | Middels (skred) |
| 4 | SAK10 §16-1 | 28k | Nummer (21 stk i tiers) | 3 gebyr-tiers | Middels (overtredelsesgebyr) |
| 5 | SAK10 §4-3 | 27k | Bokstav (12 stk) | a-l | **HØY** (unntak fra krav) |
| 6 | TEK17 §11-8 | 25k | Headers (38 stk) | 38 deler | Middels (brannceller) |
| 7 | SAK10 §8-1 | 25k | Bokstav (5 stk) | a-e | HØY (ferdigattest) |
| 8 | SAK10 §10-1 | 24k | Bokstav (a-d + a-h) | 1.ledd a-d, 2.ledd a-h | Middels (kvalitetssikring) |
| 9 | SAK10 §5-4 | 21k | Bokstav (13 stk) | a-m | HØY (søknadsdokumentasjon) |
| 10 | TEK17 §11-12 | 21k | Bokstav (5 stk) | a-e | Middels (brann/rømning) |
| 11 | TEK17 §11-17 | 16k | Headers (16 stk) | 16 deler | Lav (brannmannskap) |
| 12 | SAK10 §11-1 | 14k | Flat+bokstav | 3 deler | Middels (kvalifikasjonskrav) |
| 13 | TEK17 §1-2 | 11k | Bokstav (17 stk) | a-q | Middels (forskrifts anvendelse) |
| 14 | SAK10 §12-3 | 11k | Bokstav (8 stk) | a-h | Middels (prosjekterendes ansvar) |
| 15 | TEK17 §12-6 | 10k | Bokstav (10 stk) | a-j | Middels (kommunikasjonsvei) |
| 16 | TEK17 §7-2 | 14k | Nummer (3 sikkerhetsklasser) | S1/S2/S3 | Middels (flom) |
| 17 | TEK17 §1-3 | 13k | Nummer (29 definisjoner) | 3 grupper | Middels (definisjoner) |

### Fire splitting-strategier

**Strategi A: Bokstav-splitting (som §4-1)**
For §§ med bokstav-struktur i forskriften OG veiledningen.
Parser "a. ", "b. " etc. som splittgrenser.
Gjelder: SAK10 §4-3, §8-1, §5-4, §10-1, §12-3, §11-1
          TEK17 §11-12, §1-2, §12-6

**Strategi B: Nummer-splitting**
For §§ med nummererte punkter (1., 2., 3. ...) som primærstruktur.
Parser "1. ", "2. " etc. som splittgrenser. Brukes også som
sekundærstruktur inne i bokstaver (som §4-1 e nr. 1-5, f nr. 1-10).
Gjelder som primærstruktur:
  SAK10 §16-1 (21 nummererte gebyr-punkter i tiers)
  TEK17 §1-3 (29 definisjoner i 3 grupper)
  TEK17 §7-3 (3 sikkerhetsklasser for skred)
  TEK17 §7-2 (3 sikkerhetsklasser for flom)
Gjelder som sekundærstruktur (inne i bokstav):
  SAK10 §4-1 bokstav e (nr. 1-5), f (nr. 1-10) ← allerede implementert

**Strategi C: Header-splitting**
For TEK17-§§ med ## headers i veiledningen.
Parser "## " som splittgrenser.
Gjelder: TEK17 §11-8, §11-17

**Strategi D: Ledd-splitting**
For §§ med tydelig ledd-struktur der hvert ledd dekker en funksjon.
Parser "Sentral godkjenning ... funksjonen X" som splittgrenser.
Gjelder: SAK10 §13-5 (4 funksjoner: søker, prosjekterende,
utførende, kontrollerende — hver med fagområde-lister)

### Foreslått prioritering

**Fase 1: Høy brukerverdi + bokstav-struktur (3 stk)**

1. **SAK10 §4-3** (27k, 12 bokstaver) — Unntak fra krav i pbl.
   Direkte relatert til §4-1 (hva du slipper å følge vs hva du
   slipper å søke om). Svært vanlige brukerspørsmål.

2. **SAK10 §8-1** (25k, 5 bokstaver) — Ferdigattest.
   "Hva trenger jeg for ferdigattest?" er et vanlig spørsmål.

3. **SAK10 §5-4** (21k, 13 bokstaver) — Søknadsdokumentasjon.
   "Hva må søknaden inneholde?" er et kjernebrukerspørsmål.

**Fase 2: Middels brukerverdi + alle strategier (8 stk)**

4. **SAK10 §10-1** (24k, bokstav a-d + a-h) — Kvalitetssikring
5. **SAK10 §16-1** (28k, nummer 21 stk) — Overtredelsesgebyr
6. **SAK10 §13-5** (101k, ledd per funksjon) — Godkjenningsområder
7. **TEK17 §11-12** (21k, bokstav a-e) — Brann/rømning
8. **TEK17 §7-3** (29k, nummer S1/S2/S3) — Sikkerhet mot skred
9. **TEK17 §7-2** (14k, nummer S1/S2/S3) — Sikkerhet mot flom
10. **TEK17 §1-3** (13k, nummer 29 definisjoner) — Definisjoner
11. **TEK17 §11-8** (25k, headers 38 stk) — Brannceller

**Fase 3: Lavere prioritet (5 stk)**

12-16. TEK17 §1-2, §11-17, §12-6, SAK10 §12-3, §11-1

### Implementasjonsplan

For HVER fil i fase 1-2:

**Steg 1: Kartlegg struktur**
Les veiledningsfilen og identifiser splittgrenser:
- Bokstav: "a. ", "b. " i forskriftsteksten + "Veiledning til bokstav X"
- Nummer: "1. ", "2. " innenfor bokstaver (som §4-1 e/f)
- Headers: "## " / "### " i veiledningen

**Steg 2: Implementer splitting-funksjon**
Lag `split_veiledning_{section}()` etter mønster fra `split_veiledning_41()`:
- Parser veiledningsfilen i seksjoner
- Erstatter én node med N mindre noder
- Kobler hver node til riktig §-sub-node
- Kjører ETTER inject_bokstav_subnodes()

**Steg 3: Opprett bokstav-sub-noder (hvis ikke finnes)**
Mange av disse §§ har IKKE bokstav-sub-noder i hypergrafen enda.
Trenger ny _BOKSTAV_CONFIGS entry med:
- Bokstav-labels og keywords
- Mapping-fil for eksisterende dokumenter

**Steg 4: Rebuild + test**
- python scripts/build_hypergraph.py
- python scripts/diagnose_hypergraph.py
- Test: "Hva trenger jeg for ferdigattest?" → bør finne §8-1 veiledning
- Test: "Hva må søknaden inneholde?" → bør finne §5-4 veiledning

### Generalisering av splitting-kode

I stedet for én funksjon per §, lag et generalisert system:

```python
_VEILEDNING_SPLIT_CONFIGS = [
    {
        "file": "data/veileder/sak10/sak10-4-1.md",
        "parent_id": "lov:sak10§4-1",
        "strategy": "bokstav_nummer",  # bokstav med nummererte sub-items
        "bokstav_patterns": {...},
        "nummer_patterns": {"e": [...], "f": [...]},
    },
    {
        "file": "data/veileder/sak10/sak10-4-3.md",
        "parent_id": "lov:sak10§4-3",
        "strategy": "bokstav",  # ren bokstav-splitting
    },
    {
        "file": "data/veileder/sak10/sak10-10-1.md",
        "parent_id": "lov:sak10§10-1",
        "strategy": "bokstav_ledd",  # bokstav per ledd (1.ledd a-d, 2.ledd a-h)
    },
    {
        "file": "data/veileder/sak10/sak10-13-5.md",
        "parent_id": "lov:sak10§13-5",
        "strategy": "ledd",  # split per funksjon-ledd (søker/proj./utf./kontr.)
        "ledd_patterns": [
            ("soker", r"funksjonen søker"),
            ("prosjekterende", r"funksjonen prosjekterende"),
            ("utforende", r"funksjonen utførende"),
            ("kontrollerende", r"funksjonen.*kontrollerende"),
        ],
    },
    {
        "file": "data/veileder/tek17/tek17-1-3.md",
        "parent_id": "lov:tek17§1-3",
        "strategy": "nummer",  # nummererte definisjoner (29 stk)
    },
    {
        "file": "data/veileder/tek17/tek17-7-3.md",
        "parent_id": "lov:tek17§7-3",
        "strategy": "nummer",  # 3 sikkerhetsklasser S1/S2/S3
    },
    {
        "file": "data/veileder/tek17/tek17-7-2.md",
        "parent_id": "lov:tek17§7-2",
        "strategy": "nummer",  # 3 sikkerhetsklasser for flom
    },
    {
        "file": "data/veileder/sak10/sak10-16-1.md",
        "parent_id": "lov:sak10§16-1",
        "strategy": "nummer",  # 21 gebyr-punkter i tiers
    },
    {
        "file": "data/veileder/tek17/tek17-11-8.md",
        "parent_id": "lov:tek17§11-8",
        "strategy": "headers",  # 38 header-seksjoner
    },
]
```

Generalisert `split_veiledning()` som dispatcher til riktig
parsing-strategi basert på config. Unngår copy-paste av
`split_veiledning_41()`-logikken.

### Avhengigheter

- Guidance-injeksjon i hypergraph_query.py er allerede generalisert
  (fungerer for alle seksjoner med sub_nodes)
- Sub-node expansion i resolve_question_broad() er generalisert
- Eneste nødvendige endring PER seksjon:
  1. Ny _BOKSTAV_CONFIGS entry (hvis sub-noder mangler)
  2. Ny _VEILEDNING_SPLIT_CONFIGS entry
  3. Evt. mapping-fil for eksisterende dokumenter

### Suksesskriterier

- [ ] Fase 1: §4-3, §8-1, §5-4 veiledning splittet og verifisert
- [ ] Benchmark recall ≥ 77% (ingen regresjon)
- [ ] Eckhoff snittdybde ≥ 3.52 (ingen regresjon)
- [ ] "Hva trenger jeg for ferdigattest?" → §8-1 veiledning i resultater
- [ ] "Hva må søknaden inneholde?" → §5-4 veiledning i resultater
- [ ] Generalisert splitting-system (config-drevet, ikke copy-paste)

---

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| scripts/build_hypergraph.py | split_veiledning_41() — mønster for splitting |
| byggsok/hypergraph_query.py | Guidance-injeksjon (allerede generalisert) |
| data/veileder/sak10/ | 101 veiledningsfiler |
| data/veileder/tek17/ | 99 veiledningsfiler |
| data/lovdata_cache/ | Forskriftstekst med bokstav-struktur |

## Lessons learned (sesjon 15-18)

1. **Veiledning er forskriftskontekst** — men MÅ splittes per bokstav
   for §§ med bokstav-struktur, ellers truncates den viktigste delen bort.
2. **Keyword-matching er for svak alene** — 3/4 testspørsmål matchet
   ingen bokstav. Graf-traversering fra bokstav-noder er mer robust.
3. **Guidance-injeksjon løser leveranseproblemet** — injiserer de mest
   relevante veiledningsnodene etter gap-cutoff.
4. **Sub-node expansion er nødvendig** — uten den finner graf-traversering
   ikke dokumenter koblet til bokstav-sub-noder.
5. **Generalisering > copy-paste** — §4-1 ble implementert spesifikt,
   men mønsteret bør generaliseres for 10+ veiledningsfiler.
6. **Sjekk alltid veiledningsfilen, ikke bare forskriftsteksten** —
   §10-1 har bokstav a-d + a-h i veiledningen selv om forskriften
   er kort. §13-5 (101k) har tydelig ledd-struktur per funksjon
   (søker/prosjekterende/utførende/kontrollerende). Subagent-analyse
   feilklassifiserte begge som "flat" fordi den bare målte
   forskriftsteksten (2k/1.6k tegn), ikke veiledningsfilen.
```
