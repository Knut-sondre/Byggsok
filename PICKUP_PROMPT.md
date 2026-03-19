# Pickup-prompt: Sesjon 29 — Restrukturering av veiledningsfiler definert

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 15-28)

### DiBK-veiledninger integrert (sesjon 15-17)
200 DiBK-veiledningsfiler (101 SAK10 + 99 TEK17) integrert som
guidance-noder i hypergrafen. 925 kryssreferanse-kanter.
classify_source_priority() avgjør når forskrift er primærkilde.

### SAK10 §4-1 bokstav-splitting (sesjon 18)
- Forskriften splittet i 7 bokstav-subseksjoner (a–f + gen)
- 80 dokumenter klassifisert til bokstav via mapping-fil
- Veiledningen splittet i 21 per-bokstav dokumentnoder
- Guidance-injeksjon i resolve_question_broad()

### Generalisert splitting for 24+ paragrafer (sesjon 19-25)
- Generalisert _BOKSTAV_CONFIGS-system i build_hypergraph.py
- 24 bokstav-mapping-filer (14 SAK10, 9 TEK17, 1 PBL)
- ~50 parent_id-entries i _BOKSTAV_CONFIGS
- 299 av 491 DiBK guidance-noder splittet (61%)

### §13-5 konsolidert + Fase 4-6 splitting ferdig (sesjon 23-26) ✅
172 veiledningsnoder → 22 noder. 38 paragrafer splittet totalt.
42 utflatede tabeller konvertert til markdown pipe-format.

### Metadata-berikelse veiledning — AVKLART (sesjon 26-27)
Analyse viste at ekstra frontmatter-felt (summary, concepts, topics,
law_sections, llm_enriched) IKKE påvirker søkekvalitet for veiledning.
Hypergrafen bruker `related` for kobling, og regex-deteksjon fanger
themes/concepts fra body-tekst. Feltene ble fjernet fra 200 veiledningsfiler.
Minimal standard: id, type, title, short_title, source_url, source_name,
date, status, related.

### Metadata-berikelse Fase 2B+2C (sesjon 28) ✅
83 filer beriket med `law_sections`, `concepts`, datofikser:
- **54 rettspraksis**: `related` → `law_sections` (ratio decidendi §§),
  `concepts` ekstrahert fra conclusions/body, 13 year-only datoer fikset
- **8 forarbeider**: §-refs → `law_sections`, dok-refs i `related`,
  `concepts` lagt til
- **21 rundskriv**: §-refs → `law_sections`, `concepts` lagt til
- **Bugfix**: build_hypergraph.py leser nå `law_sections` + `related`
  for rettspraksis/forarbeider/rundskriv (linje 1225-1228)
- Script: `scripts/enrich_metadata_2bc.py`

**NB:** For rettspraksis/forarbeider/rundskriv er `law_sections`-splitting
reelt nyttig — i motsetning til veiledning. Bugfixen i build_hypergraph.py
sikrer at feltet faktisk brukes for grafkobling.

### Dokumentklassifisering av 87 gen→bokstav (sesjon 29)
- 87 docs reklassifisert fra [gen] til spesifikke bokstaver i 6 target-filer
- classify_gen_to_bokstav.py med tiered keywords (strong/normal/weak)
- Manuell verifisering av edge cases (hr-2022-234-a, DiBK-veiledninger)
- Eckhoff 3.52→3.46 (forventet presisjon-vs-bredde trade-off)

### Nåværende nøkkeltall
- Noder: 2343, Hyperkanter: 1477, Paragraph index: 780
- Guidance-noder: 356 splittet + 190 usplittet = 546
- Eckhoff snittdybde: 3.46
- §§ med ≥3 kildetyper: 65.4%
- §§ med 6 kildetyper: 51, med 7 kildetyper: 19
- Bokstav-mapping: 329 spesifikke, 501 gen (39 filer)

### Bokstav-nivå klassifisering i classifier.py (sesjon 30)
- Dynamisk bokstav-hints fra hypergraph.json (erstatter statisk dict)
- `_valid_section_ids()` inkluderer sub-node IDs (§20-1-k etc.)
- `build_section_detail()` viser bokstav-valg med IDs
- Benchmark: `tests/test_bokstav_precision.py` — 6 cases, 3 strategier
  - Presis (bokstav-ID) vinner 4/6 cases, 46% recall vs bred 33%
  - Parent-fallback vinner 0/6, tilfører støy — revertert
  - Case 2 (garasje) og 4 (riving): bred vinner pga docs koblet til
    parent, ikke sub-node. **RE-TEST NÅR hypergraf-koblinger er fikset**

### Gjenstående problemer
1. **TEK17 sub-noder mangler dokumentklassifisering** — 121 av 169
   sub-noder har kun veiledning, ingen reelle dokumenter.
2. **SAK10 utenom §4-1 har mye `[gen]`** — De fleste dokumenter er
   mappet til `gen` istedenfor spesifikke bokstaver.
3. **0 hyperkanter refererer sub-noder** — Koblinger kun via
   paragraph_index, ikke via edges.
4. **Bokstav-presisjon blokkert av manglende sub-node-koblinger** —
   DiBK-veiledning §4-1-a er koblet til §4-1 (parent), ikke §4-1-a.
   Riving-docs koblet til §20-1, ikke §20-1-e. Når disse fikses,
   re-kjør `python tests/test_bokstav_precision.py -v` for å
   verifisere at presis+parent kan droppes permanent.

### Retrieval-gap-analyse (sesjon 30-31) — NYE OPPGAVER

5 brukerspørsmål testet systematisk. `research/retrieval-gap-analyse.md`
dokumenterer rotårsaker og løsningsforslag. Tre problemklasser:

**Prioriterte tiltak (se TASKS.md Fase 3k):**

1. **L12: Seksjonstiering** — Vekt brukerens §§ 3×, signal-words 1×
   i overlap-scoring. Adresserer R13+R14 (algoritme-dilution).
   **START HER — lav risiko, høy impact.**

2. **LLM-berikelse av 627 KDD-docs** — Kjør Haiku over alle docs,
   hent ut substansielle §-refs, konsepter, kvalitetskontroll.
   Adresserer R7 (undertaging). Kan slås sammen med annen
   full-gjennomgang av dokumentbasen.

3. **Kryssreferanse-kanter + rettsinstitutt-ekspansjon** — Adresserer
   R10+R12. Bruk "jf. §"-refs + rettsinstitutt-par-tabell.

4. **Embedding-evaluering** — Verifiser Channel 5 kvalitet for norsk
   jus. Lag 50-100 synonym-par, mål cosine-similarity. Dokumenter
   i research/. Hvis god: løser R1 uten multi-query. Hvis dårlig:
   vurder modellbytte eller L1 (multi-query).

**Monitorering:** Etter L12-implementering, kjør 3-5 nye brukerspørsmål
og logg til gap-analyse. Verifiser at endringen fungerer i praksis.

#### L12 Implementeringsinstrukser

I `resolve_question_broad()` (linje ~1930-1960) spores allerede tre
kategorier av seksjoner: `section_ids` (input), `hierarchy_added`,
`signal_sections`, `sub_node_expansion`. Disse sendes samlet som
`expanded_ids` til `resolve_question_ranked()`.

**Endring i `resolve_question_ranked()`** (linje ~1564):
Nåværende formel: `overlap * 3 + relation * 2 + theme * 5`
Overlap teller alle seksjoner likt. Endre til vektet overlap:

```python
# Istedenfor: entry["overlap"] = len(entry["matched_sections"])
# Bruk: vektet overlap basert på seksjonskategori
weighted_overlap = 0
for sec in entry["matched_sections"]:
    if sec in core_sections:      # brukerens input-§§
        weighted_overlap += 3.0
    elif sec in hierarchy_set:    # implementerende forskrift
        weighted_overlap += 2.0
    elif sec in signal_set:       # signal-word-ekspandert
        weighted_overlap += 1.0
    elif sec in subnode_set:      # sub-node-ekspandert
        weighted_overlap += 1.5
    else:
        weighted_overlap += 1.0
score = weighted_overlap + entry["relation_score"] * 2 + entry["theme_score"] * 5
```

Krever at `resolve_question_broad()` sender seksjonskategoriene ned
til `resolve_question_ranked()` (ny parameter eller klassevariabel).

**Benchmark-krav:**
1. `python scripts/eckhoff_judge.py` — ingen regresjon vs baseline
2. Case 6 manuelt: slokkeanlegg skal rangeres over husvogn
3. De andre 4 gap-casene: ingen forverring

#### LLM-berikelse + full manuell gjennomgang av 627 KDD-docs

**Nøkkelprinsipp:** Vi kjører LLM over alle 627 filer uansett, så vi
utnytter dette til å hente ut ALT vi trenger i én operasjon. Én prompt,
ett pass, alle filer. Kostnad ~2-3M tokens Haiku (~$2-3).

Script: `scripts/enrich_kdd_llm.py`
Input: Alle 627 KDD-markdown-filer i `data/tolkningsuttalelser/kdd/`
Modell: Claude Haiku

**Prompt per dokument skal hente ut (alt i ett kall):**

1. **Substansielle §-referanser** (L6 — nye `law_sections`):
   Alle PBL/SAK10/TEK17-§§ som dokumentet substansielt diskuterer
   eller tar stilling til. Ignorer §§ bare nevnt i forbifarten.
   Format: `["pbl-19-2", "sak10-4-1"]`

2. **Kvalitetskontroll av eksisterende tagging**:
   Sammenlign LLM-ens §-liste med eksisterende `law_sections` i
   frontmatter. Rapporter:
   - §§ som mangler i frontmatter (LLM fant, men filen mangler)
   - §§ som er feil i frontmatter (filen har, men LLM mener er irrelevant)
   - §§ som er riktige (bekreftelse)

3. **Bokstav-klassifisering** for brede §§:
   For §§ med bokstav-splitting (§20-1, §4-1, §4-3, §8-1 osv.):
   Hvilken spesifikk bokstav handler dokumentet om?
   F.eks. "pbl-20-1-a" (oppføring av bygning) vs "pbl-20-1-k" (terrenginngrep).
   Dette løser de 264 uklassifiserte docs på §4-1-parent.

4. **Konsepter/temaer**: 3-5 juridiske konsepter som dokumentet
   substansielt behandler (f.eks. "passivitet", "forholdsmessighet",
   "bevisbyrde", "planens alder", "uforholdsmessige kostnader")

5. **Kryssfelt-identifisering**: Behandler dokumentet skjæringspunktet
   mellom to eller flere rettsinstitutt? F.eks. unntak+dispensasjon,
   rekkefølgekrav+utbyggingsavtale, bruksendring+tekniske-krav.
   Disse dokumentene er de mest verdifulle for sammensatte spørsmål.

6. **Kort oppsummering** (1-2 setninger): Hva er dokumentets
   hovedkonklusjon? Kan brukes som `summary`-felt for bedre BM25-søk.

**Workflow:**
1. Pilotkjør 20 docs → manuell verifisering av alle 6 felter → juster prompt
2. Full kjøring → generer berikelsesrapport (JSON per fil)
3. Skriv nye/oppdaterte tags til frontmatter
4. Rebuild hypergraf → benchmark → verifiser forbedring
5. Overvåk: antall nye kanter per §. Hvis §20-1 > +50 nye → undersøk

**Gevinst:** Én operasjon løser L6 (undertaging), bokstav-klassifisering
(264 uklassifiserte §4-1-docs), konsept-berikelse, og kryssfelt-tagging
samtidig. Slipper å kjøre separate pass for hvert felt.

#### Embedding-evaluering Instrukser

1. Finn gjeldende embedding-modell i kodebasen (sannsynligvis i
   `hypergraph_query.py` embedding_search-metoden)
2. Lag testfil: `tests/test_embedding_quality.py`
3. Definer 50-100 norsk-juridiske synonym-par:
   - (friområde, fellesareal), (dispensasjon, fravikelse),
     (rekkefølgekrav, utbyggingsavtale), (hevd, passivitet),
     (ekspropriasjon, innløsning), (garasje, uthus), etc.
4. Beregn cosine-similarity per par
5. Resultater: >0.7 snitt = god modell, <0.4 = bytt modell
6. Dokumenter i `research/embedding-evaluering.md`

---

## GJENSTÅENDE OPPGAVER

### PRIORITET 1: Restrukturering av veiledningsfiler → fil-per-sub-node

**Status:** Ikke startet — plan ferdig, pilot-kandidater valgt
**Kontekst:** Sesjon 29 — analyse av sak10-4-1.md avdekket tre
strukturproblemer som undergraver nytteverdien av veiledningsfilene.
**Detaljert plan:** `.claude/plans/parallel-questing-salamander.md`

#### Viktig funn: incoming er master-kilden

`data/incoming/dibk-sak10/` (101 filer) og `data/incoming/dibk-tek17/`
(133 filer) er den komplette rå-kilden. `data/veileder/` er ufullstendig:
- **TEK17: 34 filer mangler** i veileder (kap. 12-15) som finnes i incoming
- SAK10: Identisk antall, kun frontmatter-forskjell
- Brødteksten er identisk mellom incoming og veileder (verifisert)

**Strategi:** Incoming er master. Eksisterende veileder-filer slettes og
erstattes med ny strukturert output. De 34 manglende TEK17-filene inkluderes.

#### Pilot-kandidater (5 stk — start her)

| # | Fil | Strategi | Hvorfor |
|---|-----|----------|---------|
| 1 | sak10-4-1 (670 linjer) | veil_headers + bokstav | Mest kompleks. 21 sub-noder. |
| 2 | sak10-4-3 (311 linjer) | veil_headers + ledd-bokstav | `Veiledning til første ledd bokstav a` |
| 3 | tek17-11-8 (289 linjer) | headers (A/B/C/D) | `## A. Generelt` markdown-overskrifter |
| 4 | tek17-7-2 (184 linjer) | veil_headers + ledd | Tabeller med sikkerhetsklasser |
| 5 | tek17-1-2 (176 linjer) | veil_headers + bokstav-i-ledd | Bokstaver innenfor ledd |

#### Problemet

Veiledningsfilene i `data/veileder/sak10/` og `data/veileder/tek17/`
er store samle-filer (f.eks. `sak10-4-1.md` = 670 linjer) som inneholder
BÅDE forskriftstekst og veiledning for alle bokstaver/ledd i én fil.
Hypergrafen splitter disse ved build-time via regex-parsing i
`build_hypergraph.py`, men kildefilene er ustrukturerte.

**Tre konkrete problemer:**

1. **Ingen skille mellom bestemmelse og veiledning.** Forskriftsteksten
   (f.eks. `a. Frittliggende bygning...`) og veiledningen
   (`Veiledning til bokstav a`) er blandet i samme tekststrøm uten
   noen markering. I sub-nodenes `text_snippet` i hypergrafen er alt
   bare sammenhengende tekst. En leser eller et system kan ikke vite
   hva som er lov/forskrift og hva som er DiBKs tolkning.

2. **Bokstavene mangler overskrifter.** `a.`, `b.`, `c.` osv. starter
   bare som vanlig tekst uten markdown-overskrifter (`###`).
   `Veiledning til bokstav X` er også bare tekst, ikke en overskrift.
   Dette gjør filen umulig å navigere maskinelt.

3. **Kildefilene matcher ikke hypergrafens struktur.** Hypergrafen har
   21 sub-noder for §4-1 (`data:dibk-veil-sak10-4-1-a` osv.), men
   kildefilen er én monolittisk fil. Endringer i én bokstav krever
   redigering av hele filen, og det er ingen 1:1-kobling mellom filer
   og grafnoder.

#### Løsningsforslag: Splitt til én fil per sub-node

Splitt hver monolittisk veiledningsfil til separate filer som
korresponderer med hypergrafens sub-noder:

```
data/veileder/sak10/sak10-4-1.md           ← SLETTES (erstattes)
data/veileder/sak10/sak10-4-1/
├── sak10-4-1-intro.md                      ← innledende veiledning
├── sak10-4-1-ledd1.md                      ← veiledning til første ledd
├── sak10-4-1-a.md                          ← bokstav a
├── sak10-4-1-b.md                          ← bokstav b
├── sak10-4-1-c.md                          ← bokstav c
├── sak10-4-1-d.md                          ← bokstav d
├── sak10-4-1-e1.md ... sak10-4-1-e5.md    ← bokstav e nr. 1-5
├── sak10-4-1-f1.md ... sak10-4-1-f10.md   ← bokstav f nr. 1-10
├── sak10-4-1-ledd2.md                      ← andre ledd
├── sak10-4-1-ledd3.md                      ← tredje ledd
└── sak10-4-1-ledd4.md                      ← fjerde ledd
```

**Hver fil skal ha tydelig intern struktur:**

```markdown
---
id: dibk-veil-sak10-4-1-a
type: veiledning
title: DiBK veiledning SAK10 § 4-1 bokstav a — Frittliggende bygning
parent: sak10-4-1
source_url: 'https://www.dibk.no/regelverk/sak/2/4/4-1'
source_name: DiBK
date: '2026-03-16'
status: gjeldende
related:
- sak10-4-1
---

## Bokstav a — Frittliggende bygning ≤ 50 m²

### Bestemmelse

> a. Frittliggende bygning på bebygd eiendom som ikke skal brukes til
> beboelse, og som verken har et samlet bruksareal (BRA) eller bebygd
> areal (BYA) på over 50 m². [...]

### Veiledning

Bestemmelsen gjelder unntak fra søknad for frittliggende bygning.
Tiltakshaver har ansvar for nødvendige avklaringer [...]

#### Begrensninger på størrelse og høyde
[...]

#### Avstand til nabogrense
[...]
```

**Nøkkelelementer:**
- `> blockquote` for forskriftsteksten → maskinelt skille bestemmelse/veiledning
- Markdown-overskrifter (`##`, `###`) → navigerbar struktur
- `parent`-felt i frontmatter → kobling til hovedparagrafen
- 1:1 fil-til-node → `content_path` peker direkte til riktig fil

#### Omfang

| Forskrift | Paragrafer med splitting | Estimerte filer |
|-----------|-------------------------|-----------------|
| SAK10 | 14 paragrafer | ~180 filer |
| TEK17 | 9 paragrafer | ~120 filer |
| Usplittede (≤1 sub-node) | ~177 filer | 0 (beholder som-er) |
| **Totalt** | **23 paragrafer** | **~300 nye filer** |

Filer som ikke er splittet i hypergrafen (f.eks. `sak10-1-1.md` med
bare én guidance-node) beholdes som-er, men bør få intern
bestemmelse/veiledning-markering (blockquote).

#### Implementasjonsplan

1. **Skriv splitter-script** (`scripts/split_veileder_files.py`):
   - Gjenbruk regex-logikken fra `split_veiledning_41()` og
     `split_veiledning_generalized()` i build_hypergraph.py
   - For hver sub-node: skriv fil med frontmatter + blockquote-bestemmelse
     + veiledning
   - Verifiser at antall filer matcher antall sub-noder i hypergrafen

2. **Oppdater `build_hypergraph.py`**:
   - Les fra undermappe (`sak10-4-1/sak10-4-1-a.md`) istedenfor
     å parse én stor fil med regex
   - Fjern `split_veiledning_41()`, `split_veiledning_generalized()`
     og annen parsing-logikk — filstrukturen ER splittingen
   - `content_path` peker til spesifikk fil

3. **Oppdater `classifier.py`**:
   - `_load_guidance_text()` leser direkte fra riktig fil
   - Kan bruke blockquote til å separere bestemmelse fra veiledning

4. **Verifiser**:
   - Rebuild hypergraf → sammenlign node-IDer og text_snippets
   - Kjør benchmark → ingen regresjon
   - Sjekk at `read_section_texts(include_guidance=True)` fungerer

#### Gevinster

- **Navigerbar kilde**: Én fil per bokstav, lesbar og redigerbar
- **Maskinelt skille**: Blockquote = bestemmelse, resten = veiledning
- **Enklere vedlikehold**: Endre én bokstav uten å redigere 670-linjers fil
- **Konsistens**: Kildefiler og hypergraf-noder er 1:1
- **Eliminerer regex-parsing**: Ingen regex for å finne "Veiledning til"
  — filstrukturen definerer splittingen

### Dokumentklassifisering til bokstaver ✅ Delvis ferdig (sesjon 29)
87 av 204 docs reklassifisert fra [gen] til spesifikke bokstaver:
- SAK10 §4-3: 13 spesifikke (vindkraft→c, reindrift→h, veganlegg→a)
- SAK10 §8-1: 31 spesifikke (ferdigattest→ledd1, brukstillatelse→ledd3)
- SAK10 §5-4: 21 spesifikke (nabovarsling→n, naturfare→g, vann/avløp→j)
- TEK17 §1-2: 20 spesifikke (midlertidige→ledd5, fritidsbolig→ledd2)
- TEK17 §7-2: 0 spesifikke (alle genuint gen — for brede §28-1-docs)
- TEK17 §7-3: 2 spesifikke (kvikkleire→ledd2)

117 docs beholdt som gen (genuint tverrgående eller for brede).
Script: `scripts/classify_gen_to_bokstav.py`
Gjenstår: 501 gen-docs i 39 mapping-filer totalt (inkl. andre §§).

### Hyperkanter for sub-noder
Sub-noder er kun i paragraph_index, ikke i hyperedges.

### Andre rettskilder

### Prop. 115 L (2024-2025) — 48 endrede PBL-paragrafer
Nyeste lovendring (vedtatt juni 2025). Helt fraværende.

### KDD Lovkommentar plandelen — ~150 §§
Gratis kommentarutgave. Blokkert av proxy i cloud-miljø.

### Nye KDD-uttalelser 2024-2025 — est. 30-60 stk
### Nye Sivilombudet 2024-2025 — est. 20-40 stk

---

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| scripts/build_hypergraph.py | _BOKSTAV_CONFIGS + generalisert splitting |
| scripts/enrich_metadata_2bc.py | Metadata-berikelse for rettspraksis/forarbeider/rundskriv |
| byggsok/hypergraph_query.py | Guidance-injeksjon (generalisert) |
| byggsok/classifier.py | _load_guidance_text() + read_section_texts() |
| data/FRONTMATTER_TEMPLATES.md | Frontmatter-standard for alle dokumenttyper |
| data/incoming/dibk-sak10/ | 101 rå veiledningsfiler (MASTER) |
| data/incoming/dibk-tek17/ | 133 rå veiledningsfiler (MASTER) |
| data/veileder/sak10/ | 101 veiledningsfiler (ufullstendig kopi) |
| data/veileder/tek17/ | 99 veiledningsfiler (mangler 34 fra kap. 12-15) |
| data/*_bokstav_mapping.yaml | 18 mapping-filer for dok→bokstav |
| data/lovdata_cache/ | Forskriftstekst med bokstav-struktur |

## Lessons learned (sesjon 15-29)

1. **Veiledning MÅ splittes per bokstav** for §§ med bokstav-struktur
2. **Graf-traversering > keyword-matching** for å finne guidance
3. **Guidance-injeksjon** løser leveranse (etter gap-cutoff)
4. **Sub-node expansion** nødvendig for graf-traversering
5. **Dekningsgap først, splitting etterpå** — fyll hull før splitting
6. **For granulær splitting gir støy** — Hold ~5-30 noder per §
7. **Dokumentklassifisering er like viktig som splitting**
8. **Konteksttap-terskel: ~10k tegn** — Prioriter splitting av de største
9. **build_hypergraph.py må lese BÅDE `law_sections` og `related`** —
   Fase 2B avdekket at process_data_tree() bare leste `related`,
   noe som ga Eckhoff-regresjon (3.46→3.15) til bugfixen ble lagt inn.
10. **Metadata-felt for veiledning påvirker ikke søk** — summary, concepts,
    topics i frontmatter brukes ikke av query engine. Bare `related` teller.
    Men for rettspraksis/forarbeider/rundskriv er `law_sections` reelt nyttig.
11. **Incoming er master-kilden** — `data/incoming/` har den komplette rå-kilden.
    `data/veileder/` er en ufullstendig kopi (TEK17 mangler 34 filer).
    Splitter-scriptet skal lese fra incoming og skrive til veileder.
12. **Kildefiler bør matche hypergrafens granularitet** — Når hypergrafen
    har N sub-noder, bør det finnes N kildefiler. Filstrukturen definerer
    splittingen, ikke regex-parsing.
```
