# Pickup-prompt: §20-1 dokument-reklassifisering til subnoder (Sesjon 13)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 12)

1. **B-dekning 100%** for ot-prp-45 (95%→100%, 4 nye §-headings) og
   ot-prp-32-plandelen (96%→100%, splittet 2 gruppeheadinger til 9 individuelle).

2. **Gap-cases:** Case 6 og 89 nå 1.000 recall. Case 67 (0.500) og 47
   (0.750) har strukturelt problem — gold docs drukner i §20-1 (173 docs).

3. **Anvender-vekt 1.8 → 2.5:** eckhoff +0.007, breadth +0.005.
   Marginal forbedring. Testet 2.0/2.2/2.4/2.5 — 2.5 best på eckhoff.

Branch: `claude/check-b-coverage-ot-prp-fJIoe`

### Nåværende metrikker

| Metrikk | Verdi |
|---------|-------|
| eckhoff_score | 0.676 |
| recall | 0.981 |
| breadth | 0.796 |
| top5_diversity | 0.561 |
| mrr | 0.768 |
| anvender vekt | 2.5 |
| forarbeid-til vekt | 2.5 |

---

## HOVEDOPPGAVE: Reklassifiser §20-1-dokumenter til subnoder

### Problemet

`lov:pbl§20-1` er en **mega-node med 173 dokumenter**. Når søket
traverserer grafen fra §20-1, drukner spesifikke dokumenter i mengden.
Eksempel: `somb-2022-6138` (om riving) finnes i paragraph_index for
§20-1 men dukker ikke opp i topp-30 resultater for case 67.

Bokstav-oppdeling er allerede implementert (sesjon 6) med 15 subnoder:

| Subnode | Bokstav | Docs nå |
|---------|---------|---------|
| §20-1-a | oppføring, tilbygg, konstruksjon | 30 |
| §20-1-a-oppforing | nybygg | 7 |
| §20-1-a-tilbygg | tilbygg/påbygg | 5 |
| §20-1-a-konstruksjon | konstruksjoner/anlegg | 11 |
| §20-1-a-plassering | plassering av bygg | 3 |
| §20-1-a-anlegg | terrenginngrep | 4 |
| §20-1-b | fasadeendring | 3 |
| §20-1-c | bruksendring | 3 |
| §20-1-d | riving | 27 |
| §20-1-e | oppføring av innhegning | 2 |
| §20-1-f | oppdeling/sammenslåing av boenhet | 10 |
| §20-1-g | bygningstekniske installasjoner | 3 |
| §20-1-h | opprettelse av ny grunneiendom | 3 |
| §20-1-i | arealoverføring | 1 |
| §20-1-j | vesentlig terrenginngrep | 19 |
| §20-1-k | anlegg av veg/parkering | 5 |
| §20-1-l | skilt/reklame | 6 |
| §20-1-m | plassering av midlertidige bygg | 29 |
| §20-1-n | endring som kan føre til fare | 2 |
| §20-1-gen | generelt om søknadsplikt | 54 |

Men hoved-noden `lov:pbl§20-1` har fortsatt **173 dokumenter** direkte
koblet. Mange av disse bør flyttes til riktig subnode.

### Metode — MANUELL KLASSIFISERING

**VIKTIG: Denne oppgaven skal gjøres manuelt av Claude Code / agenter.
IKKE bruk API-kall, LLM-scripts eller automatiserte klassifiseringsscripts.**

Claude Code leser hvert dokument (summary, title, law_sections) og
bestemmer hvilken bokstav-subnode det hører til basert på innholdet.

#### Fremgangsmåte:

1. **Hent listen over alle 173 docs koblet til §20-1:**

   ```python
   import json
   with open('hypergraph.json') as f:
       hg = json.load(f)
   docs = hg['paragraph_index'].get('lov:pbl§20-1', [])
   print(f'{len(docs)} docs')
   for d in sorted(docs):
       print(d)
   ```

2. **For hvert dokument, les metadata og klassifiser:**

   For hvert dokument: les title/summary/law_sections fra noden i
   hypergraph.json (eller fra markdown-filen). Bestem hvilken bokstav
   som passer best:

   | Bokstav | Tiltakstype | Nøkkelord |
   |---------|-------------|-----------|
   | a | oppføring, tilbygg, påbygg, underbygg | nybygg, tilbygg, garasje, bod |
   | b | fasadeendring | fasade, vindu, kledning |
   | c | bruksendring | bruksendring, ombygging |
   | d | riving | riving, rive, sanering |
   | e | innhegning mot veg | gjerde, innhegning |
   | f | oppdeling/sammenslåing boenhet | boenhet, hybel, oppdeling |
   | g | bygningstekniske installasjoner | pipe, ildsted, ventilasjon |
   | h | opprettelse av grunneiendom | fradeling, eiendomsdeling |
   | i | arealoverføring | arealoverføring |
   | j | vesentlig terrenginngrep | terreng, fylling, graving |
   | k | veg, parkering, landingsplass | veg, parkering |
   | l | skilt, reklame | skilt, reklame |
   | m | midlertidige bygg | midlertidig, rigg, brakke |
   | n | endring som kan føre til fare | fare, konstruksjon |
   | gen | generelt om søknadsplikt (flere bokstaver, prosess) | søknadsplikt generelt |

   Dokumenter som omhandler **ett spesifikt tiltak** → den bokstaven.
   Dokumenter som omhandler **søknadsplikt generelt** eller **flere
   bokstaver** → `gen`.

3. **Oppdater paragraph_index i build_hypergraph.py:**

   Finn der paragraph_index bygges og legg til logikk som mapper
   dokumenter fra §20-1 til riktig subnode. Alternativt: oppdater
   frontmatter i kildefilene med `pbl-20-1-d` istedenfor `pbl-20-1`.

4. **Oppdater klassifiseringssteget** (classifier.py):

   Når trestegs-klassifiseringen identifiserer §20-1 som relevant,
   bør steg 2 (section detail) vise subnodene og la Claude velge
   riktig bokstav basert på spørsmålet. F.eks. spørsmål om «riving
   av garasje» → `lov:pbl§20-1-d`, ikke `lov:pbl§20-1`.

5. **Verifiser:**

   - Hoved-noden §20-1 bør ha <20 docs (kun de som genuint gjelder
     hele bestemmelsen)
   - Case 67 bør finne `somb-2022-6138` (riving → §20-1-d)
   - Kjør `python scripts/eckhoff_judge.py --no-review` — recall
     skal ikke falle

### Arbeidsmodus

- **Bruk parallelle agenter** til å lese og klassifisere dokumenter
  i batches (f.eks. 20-30 per agent)
- Hver agent rapporterer tilbake: `doc_id → bokstav`
- Hovedkonteksten samler resultatene og gjør oppdateringene
- Sett av ~10 docs som er usikre for manuell vurdering

### Forventet effekt

- §20-1 fra 173 → ~20 docs (gen-kategorien)
- Case 67 recall 0.500 → 1.000 (somb-2022-6138 om riving)
- Bedre presisjon for alle §20-1-relaterte søk
- Eckhoff-score forbedring pga mindre støy

---

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| `hypergraph.json` → `paragraph_index` | §20-1 doc-mapping |
| `scripts/build_hypergraph.py` | Bygger paragraph_index |
| `byggsok/classifier.py` | Trestegs-klassifisering |
| `tests/test_broad_benchmark.py` | 103 cases med gold docs |
| `scripts/eckhoff_judge.py` | Evaluering |

## Regler

1. **Manuell klassifisering** — Claude Code leser og vurderer, ingen API/scripts
2. **Sett baseline** før endringer i søkekode
3. **Separate commits** — data-endringer og søkeendringer i ulike commits
4. **Verifiser** med eckhoff_judge etter endring
5. **Revert ved regresjon** — recall skal ikke falle
```
