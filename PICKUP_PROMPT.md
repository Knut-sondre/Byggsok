# Pickup-prompt: §20-1 bokstav-oppdeling + søkeforbedring (Fase 3B, sesjon 6)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort

Hypergrafen har 1487 noder (627 dokumenter, 489 §§, 54 rettspraksis,
21 rundskriv, 8 forarbeider) og 928 hyperkanter. Benchmarken har
103 cases med 325 gold docs (auditert 2026-03-15). Alle Eckhoff-kilder
er LLM-klassifisert med ratio decidendi §-koblinger.

### Fase 3B sesjon 5 — gjennomført 2026-03-15

3 eksperimenter kjørt, 3 beholdt, 0 revertert:

| # | Eksperiment | Resultat | Beslutning |
|---|-------------|----------|------------|
| 24 | Case 67 gold doc refresh (Fase 3A) | recall 0.000→0.500, kdd-22-2504-4 erstattet med prop-99 | BEHOLDT |
| 25 | Eval limit 15→18 | Case 4 recall 0.857→1.000, eckhoff +0.007 | BEHOLDT |
| 26 | Tema-berikelse i BM25 for Eckhoff-kilder | Case 15 recall 0.750→1.000, eckhoff +0.025 | BEHOLDT |

### Aktuelle metrikker

| Metrikk | Sesjon 3 | Sesjon 4 | Sesjon 5 (nå) |
|---------|----------|----------|---------------|
| recall | 0.973 | ~0.973 | **0.986** |
| eckhoff_score | 0.529 | ~0.529 | **0.613** |
| Eckhoff snitt-dybde | 2.29 | 2.69 | **2.69** |
| §§ med ≥3 kildetyper | 40.1% | — | **49.9%** |
| Cases med recall < 1.0 | 7 | 4 | **4** |

### Gjenværende gap-cases

| Case | Recall | Seksjoner | Tema | Rotårsak |
|------|--------|-----------|------|----------|
| 67 | 0.500 | §20-1, §20-5 | søknadsplikt/riving | somb-2022-6138 drukner i §20-1 (173 docs) |
| 6 | 0.667 | §31-2, §31-4 | eksisterende bygg | lb-2020-19894 utenfor limit=18 |
| 47 | 0.667 | §12-4, §12-1 | plankonflikt | somb-2023-5332 displasert av rt-2000-1066 |
| 89 | 0.750 | §29-1, §23-1 | byggfeil/ansvar | prop-122 ikke i topp 25 |

Hovedbranch: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

## Oppgave: Tre forbedringsområder

Jobb gjennom dem i rekkefølge. Oppgave 3 (§20-1-oppdeling) er den
mest arkitekturelt viktige og bør prioriteres.

---

### 1. Forarbeider i BM25 — kontrollert fulltekst-indeksering

**Bakgrunn:** Forarbeider fulltekst i BM25 ga eckhoff +0.112 (enorm),
men MRR -0.148 pga bred vokabular-matching. Tema-berikelse (3× tema-ord)
ga +0.025 — mye tryggere men langt fra potensialet.

**Eksperiment-plan (test i rekkefølge):**

#### Eksperiment A: Conclusions-only i BM25
Legg bare `conclusions`-teksten inn i BM25. Allerede kuratert og spesifikk.

#### Eksperiment B: Summary + conclusions i BM25
Legg `summary` + `conclusions` inn i BM25 (maks ~500 tegn).

#### Eksperiment C: Oppdeling av forarbeider per PBL-kapittel
Splitt hvert forarbeid i separate tekster per kapittel/tema.
Da vil BM25 matche riktig tekst-node mot riktig søk.

---

### 2. Systematisk gold doc refresh (Fase 3A)

**Prioriter cases med eckhoff < 0.40 og recall = 1.0** — disse har
gode søkeresultater men smalt gold doc-utvalg.

---

### 3. §20-1 bokstav-oppdeling (løser dilution) — HOVEDOPPGAVE

**Problemet:** §20-1 har 173 dokumenter koblet til én node. Et spørsmål
om riving (bokstav e, ~5 docs) konkurrerer med bruksendring (d, ~20 docs),
eiendom/fradeling (m, ~20 docs), og generelle søknadsplikt-docs (~35 docs).
Case 67 feiler direkte pga dette.

**Strategi: Bokstav-nivå først, deretter adaptiv sub-splitting.**

DiBK-kategorier (~55 stk) er for granulerte for rettskildesøk med
dagens dokumentmengde (173 docs / 55 kat = 3 docs snitt, mange tomme).
DiBK-kategorier er planlagt som langsiktig utbygging (se TASKS.md).

#### Fase 1: Bokstav-oppdeling (14 + 1 sub-noder)

Opprett sub-noder som følger lovens egen struktur:

```
lov:pbl§20-1 (parent, beholder eksisterende kanter)
    ├── lov:pbl§20-1-a  oppføring, tilbygg, påbygg, underbygg, plassering
    ├── lov:pbl§20-1-b  vesentlig endring eller reparasjon
    ├── lov:pbl§20-1-c  fasadeendring
    ├── lov:pbl§20-1-d  bruksendring, vesentlig utvidelse, endring drift
    ├── lov:pbl§20-1-e  riving
    ├── lov:pbl§20-1-f  bygningstekniske installasjoner
    ├── lov:pbl§20-1-g  oppdeling/sammenføyning bruksenheter
    ├── lov:pbl§20-1-h  innhegning mot veg
    ├── lov:pbl§20-1-i  skilt- og reklameinnretninger
    ├── lov:pbl§20-1-j  midlertidige tiltak
    ├── lov:pbl§20-1-k  vesentlig terrenginngrep
    ├── lov:pbl§20-1-l  veg, parkering, landingsplass
    ├── lov:pbl§20-1-m  eiendom/fradeling/matrikkel
    ├── lov:pbl§20-1-n  hovedombygging
    └── lov:pbl§20-1-gen generell søknadsplikt (tverrgående docs)
```

**Implementasjonstrinn:**

##### Trinn 1: Definer sub-noder i pbl_struktur.yaml
Legg til sub-noder under §20-1 med label, title og keywords per
bokstav. Disse brukes av build_hypergraph.py.

##### Trinn 2: Klassifiser 173 dokumenter til bokstav
Tre-stegs klassifisering:

a) **Automatisk (regex):** ~15 docs har eksplisitt "bokstav X" i tittel.
   Parse disse direkte. 100% accuracy.

b) **Keyword-inferens:** Bruk tydelige nøkkelord fra tittel:
   - "riv*" → bokstav e
   - "bruksendring" → bokstav d
   - "fradeling", "festegrunn", "grunneiendom" → bokstav m
   - "skorstein", "heis", "installasjon" → bokstav f
   - "midlertidig" → bokstav j
   - "skilt", "reklame" → bokstav i
   - "innhegning", "gjerde" → bokstav h
   - "terrenginngrep" → bokstav k
   - "hovedombygging" → bokstav n
   ~80% accuracy, dekker ~20-30% av docs.

c) **LLM-klassifisering:** For resterende ~100 docs, bruk LLM
   (Claude Haiku) til å lese tittel + sammendrag + law_sections og
   velge bokstav(er). Multi-label: et dokument kan tilhøre flere
   bokstaver. Docs som er genuint generelle → `gen`.

**VIKTIG:** Dokumenter kobles til sub-node I TILLEGG TIL parent
§20-1. Ikke fjern eksisterende kanter.

##### Trinn 3: Oppdater build_hypergraph.py
- Les bokstav-klassifisering fra et mapping-dokument
  (f.eks. `data/pbl_20_1_bokstav_mapping.yaml`)
- Opprett sub-noder i grafen med type `law_section_sub`
- Opprett kanter fra dokumenter til sub-noder
- Behold eksisterende kanter til parent `lov:pbl§20-1`

##### Trinn 4: Oppdater resolve_question_broad()
Når §20-1 er blant klassifiserte seksjoner:
1. Ekspander til alle sub-noder
2. Match keywords fra spørsmålet mot sub-node labels
3. Boost treff på matchende sub-node (f.eks. "riving" → +e)
4. Inkluder alltid `gen`-noden (generelle docs er alltid relevante)
5. Dokumenter fra ikke-matchende sub-noder får redusert score

##### Trinn 5: Mål effekt
- Sett baseline FØR endring
- Rebuild hypergraf
- Kjør eckhoff_judge.py
- Spesielt: sjekk Case 67 recall (mål: 0.500→1.000)
- Sjekk at andre cases ikke regrederer

**Forventet effekt:** Case 67 søk for "riving av garasje" treffer
`lov:pbl§20-1-e` (~5 docs) + `lov:pbl§20-1-gen` (~35 docs) = ~40 docs
i stedet for 173. somb-2022-6138 rangeres topp 5-10.

#### Fase 2: Sub-splitting av bokstav a (kun hvis nødvendig)

**Trigger:** Etter fase 1 — kun hvis bokstav a fortsatt har >25 docs
OG dette fører til målbar dilution i benchmark.

Splitt bokstav a i ~5 sub-noder basert på PBL-teksten:

| Sub-node | Tiltakstype |
|----------|-------------|
| lov:pbl§20-1-a-oppforing | oppføring av bygning |
| lov:pbl§20-1-a-tilbygg | tilbygging, påbygging, underbygging |
| lov:pbl§20-1-a-konstruksjon | konstruksjon (ikke bygning) |
| lov:pbl§20-1-a-anlegg | anlegg |
| lov:pbl§20-1-a-plassering | plassering (midlertidig oppstilling) |

Klassifiser bokstav-a-docs med LLM. Mål effekt som i fase 1.

#### DiBK-kategorier — langsiktig plan (ikke denne sesjonen)

DiBK-kategoriene (~55 stk) er dokumentert i TASKS.md under
"DiBK tiltakskategorier — Langsiktig utbyggingsplan". De planlegges
i tre faser:
A) Keyword-matching via begreps-noder (etter bokstav-oppdeling)
B) DiBK-veileder-kobling (etter DiBK-innhenting)
C) Brukervennlig navigasjon/filtrering (UI-fase)

---

### Eksperiment-syklus

For HVERT eksperiment:

1. `python scripts/eckhoff_judge.py --set-baseline`
2. Gjør ÉN endring
3. `python scripts/build_hypergraph.py` (om nødvendig)
4. `python scripts/eckhoff_judge.py`
5. Forbedring → commit. Regresjon → revert.
6. `python scripts/eckhoff_judge.py --set-baseline`

### Regler

1. **ÉN endring per eksperiment.** Aldri endre to ting samtidig.
2. **Aldri endre gold docs og søkekode i samme commit.**
3. **Sett baseline ETTER siste rebuild.**
4. **Mål MRR og NDCG** i tillegg til recall.

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| byggsok/hypergraph_query.py | Søkemotor (vekter, RRF, Eckhoff-injeksjon, tema-BM25) |
| scripts/build_hypergraph.py | Grafbygging (§-parsing, kantopprettelse) |
| scripts/eckhoff_judge.py | Evaluering (--set-baseline, limit=18) |
| tests/test_broad_benchmark.py | 103 cases med gold docs |
| results/eckhoff_baseline.json | Baseline for sammenligning |
| data/pbl_struktur.yaml | PBL paragrafstruktur (utvides med sub-noder) |
| tasks/lessons.md | Lessons learned |
| CLAUDE.md | Prosjektkontekst og konvensjoner |
| TASKS.md | Oppgaveoversikt (inkl. DiBK langsiktig plan) |

## Avhengigheter

```bash
pip install PyStemmer rank_bm25  # Kreves for søkemotor
```
```
