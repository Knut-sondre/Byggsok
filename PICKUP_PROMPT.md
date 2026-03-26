# Pickup-prompt: Sesjon 36 - Eckhoff-retrieval forbedret, forarbeid-splitting oppskrift

Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

```
Vi jobber med Byggsok - en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 15-31)

### DiBK-veiledninger integrert (sesjon 15-17)
200 DiBK-veiledningsfiler (101 SAK10 + 99 TEK17) integrert som
guidance-noder i hypergrafen. 925 kryssreferanse-kanter.
classify_source_priority() avgjør når forskrift er primærkilde.

### SAK10 §4-1 bokstav-splitting (sesjon 18)
- Forskriften splittet i 7 bokstav-subseksjoner (a-f + gen)
- 80 dokumenter klassifisert til bokstav via mapping-fil
- Veiledningen splittet i 21 per-bokstav dokumentnoder
- Guidance-injeksjon i resolve_question_broad()

### Generalisert splitting for 24+ paragrafer (sesjon 19-25)
- Generalisert _BOKSTAV_CONFIGS-system i build_hypergraph.py
- 24 bokstav-mapping-filer (14 SAK10, 9 TEK17, 1 PBL)
- ~50 parent_id-entries i _BOKSTAV_CONFIGS
- 299 av 491 DiBK guidance-noder splittet (61%)

### §13-5 konsolidert + Fase 4-6 splitting ferdig (sesjon 23-26)
172 veiledningsnoder -> 22 noder. 38 paragrafer splittet totalt.
42 utflatede tabeller konvertert til markdown pipe-format.

### Metadata-berikelse veiledning - AVKLART (sesjon 26-27)
Analyse viste at ekstra frontmatter-felt (summary, concepts, topics,
law_sections, llm_enriched) IKKE påvirker søkekvalitet for veiledning.
Hypergrafen bruker `related` for kobling, og regex-deteksjon fanger
themes/concepts fra body-tekst. Feltene ble fjernet fra 200 veiledningsfiler.
Minimal standard: id, type, title, short_title, source_url, source_name,
date, status, related.

### Metadata-berikelse Fase 2B+2C (sesjon 28)
83 filer beriket med `law_sections`, `concepts`, datofikser:
- **54 rettspraksis**: `related` -> `law_sections` (ratio decidendi §§),
  `concepts` ekstrahert fra conclusions/body, 13 year-only datoer fikset
- **8 forarbeider**: §-refs -> `law_sections`, dok-refs i `related`,
  `concepts` lagt til
- **21 rundskriv**: §-refs -> `law_sections`, `concepts` lagt til
- **Bugfix**: build_hypergraph.py leser nå `law_sections` + `related`
  for rettspraksis/forarbeider/rundskriv (linje 1225-1228)
- Script: `scripts/enrich_metadata_2bc.py`

**NB:** For rettspraksis/forarbeider/rundskriv er `law_sections`-splitting
reelt nyttig - i motsetning til veiledning. Bugfixen i build_hypergraph.py
sikrer at feltet faktisk brukes for grafkobling.

### Dokumentklassifisering av 87 gen->bokstav (sesjon 29)
- 87 docs reklassifisert fra [gen] til spesifikke bokstaver i 6 target-filer
- classify_gen_to_bokstav.py med tiered keywords (strong/normal/weak)
- Manuell verifisering av edge cases (hr-2022-234-a, DiBK-veiledninger)
- Eckhoff 3.52→3.46 (forventet presisjon-vs-bredde trade-off)

### Veiledning-integrasjon fikset (sesjon 32)
**Kritisk bug fikset:** All kode refererte `data/veileder/` som ikke eksisterte.
Faktisk sti: `data/veiledning/SAK10/` og `data/veiledning/Tek-17/`.
Resultat: 0 guidance-noder ble bygget, `read_section_texts()` returnerte
aldri veiledning. Alt er nå fikset:

- **classifier.py**: `_load_guidance_text()` bruker ny `_veiledning_path()`
  helper med sti-mapping. Støtter både single-file og folder-format.
  `_extract_veiledning_body()` fjerner `## Bestemmelse`-blokken.
- **build_hypergraph.py**: Ny `process_veiledning()` erstatter de to
  broken split-funksjonene. Skanner `_index.yaml`, håndterer begge formater.
  580 guidance-noder bygget (315 SAK10 + 265 TEK17).
- **incoming/dibk-sak10/ og incoming/dibk-tek17/**: Kan slettes — alt
  innhold er dekket av `data/veiledning/`.

### Nåværende nøkkeltall
- Noder: 2330, Hyperkanter: 1461, Paragraph index: 795
- Guidance-noder: 580 (315 SAK10 + 265 TEK17)
- Forarbeider: 9 (inkl. Prop. 115 L)
- Eckhoff snittdybde: 3.25
- §§ med ≥3 kildetyper: 302 (61.8%)
- Veiledning dekker: 277 §§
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

### Kart- og planforskriften strukturert (sesjon 34)
Hele kart- og planforskriften (FOR-2025-01-20-52) konvertert til
strukturert YAML i `data/forskrift/kart-og-planforskriften/`:
- `forskrift.md`: Hovedtekst §§ 1-14, YAML-frontmatter med 15 law_sections
- `vedlegg-I.yaml`: Arealformål reguleringsplan (§ 12-5), 6 hovedformål, ~227 formål
- `vedlegg-II.yaml`: Arealformål kommuneplan (§ 11-7), 6 hovedformål (grovere)
- `vedlegg-III.yaml`: Hensynssoner (§ 11-8/§ 12-6), 9 kategorier inkl. 7a
- `vedlegg-IV.yaml`: Stedfesting bestemmelser reguleringsplan (§ 12-7), 34 betegnelser
- `vedlegg-V.yaml`: Stedfesting bestemmelser kommuneplan (§ 11-9–11-11), 8 betegnelser
- `vedlegg-VI.yaml`: Arealsoner regional plan (§ 8-1), 6 kategorier
- `vedlegg-VII.yaml`: Faresoner/sikringssoner regional plan (§ 8-1), 3 kategorier
Inkluderer endringer fra FOR-2025-06-23-1258 og FOR-2026-01-22-67.
Alle YAML-filer validert programmatisk.

### P7 integrasjon ferdig (sesjon 35)
`_load_arealformaal()` implementert i `classifier.py`:
- Leser vedlegg I/II/III fra YAML automatisk i `read_section_texts()`
- § 12-5 → vedlegg I (reguleringsplan, ~7k tegn detaljert, ~430 tegn kort)
- § 11-7 → vedlegg II (kommuneplan)
- § 11-8/§ 12-6 → vedlegg III (hensynssoner)
- `include_arealformaal=True` som default, kan slås av
- `detailed=True/False` for full hierarki vs bare hovedformålsnavn
- Cacher YAML-filer etter første lesing

### Eckhoff-retrieval forbedret (sesjon 36)
Recall 84.2% → 86.9% (+2.7%, netto +11 gold docs) via tre endringer:
1. **Text-søk cache utvidet** til court_ruling, preparatory_work, circular
   (IKKE preparatory_work_compiled — 135 filer flommer resultater)
2. **Parent Eckhoff-injeksjon** — når bokstav-noder klassifiseres,
   søk foreldrens kanter etter forarbeider/rettspraksis for
   Eckhoff-diversitetsinjeksjon (fallback-pool, påvirker ikke rangering)
3. **Fjernet skadelig parent-ekspansjon** i graftraversering som ga
   -5% regresjon (brede §§ med 175+ docs flommet alle kanaler)

Prop. 64 L (hyblifisering) finnes nå på rang 14 for bruksendrings-spørsmål.
Permanent fix: splitt compiled forarbeider til bokstav-filer (se P12).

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
- Eckhoff 3.52->3.46 (forventet presisjon-vs-bredde trade-off)

### Veiledningsfiler restrukturert - FERDIG (sesjon 30)
Alle 234 DiBK-veiledningsenheter (101 SAK10 + 133 TEK17) splittet og
reformatert med ny filstruktur. Verifisert mot hypergraph.json.

**SAK10:** 22 undermapper (236 sub-filer) + 79 enkeltfiler = 315 md-filer
**TEK17:** 16 undermapper (148 sub-filer) + 117 enkeltfiler = 265 md-filer
**Totalt:** 580 md-filer, alle verifisert mot 546 hypergraf-noder

#### Nytt filformat: _meta.yaml + rene innholdsfiler

Full per-fil frontmatter (295 tegn, 13 linjer) ga absurd overhead - 12%
av nodene hadde frontmatter lengre enn innhold. Løsning:

**Splittede paragrafer (undermapper):**
```
sak10-4-1/
├── _meta.yaml     <- felles metadata (6 linjer)
├── intro.md       <- rent innhold, ingen frontmatter
├── a.md
├── b.md
├── ledd2-4.md     <- sammenslått ledd2+3+4
└── ...
```

_meta.yaml:
```yaml
id_prefix: dibk-veil-sak10-4-1
parent: sak10-4-1
source_url: https://www.dibk.no/regelverk/sak/2/4/4-1
source_name: DiBK
date: '2026-03-18'
status: gjeldende
```

Sub-fil (a.md) - rent innhold:
```markdown
## Bestemmelse

> a. Frittliggende bygning på bebygd eiendom som ikke skal brukes til
> beboelse, og som verken har et samlet bruksareal (BRA) eller bebygd
> areal (BYA) på over 50 m². [...]

## Veiledning

Bestemmelsen gjelder unntak fra søknad for frittliggende bygning. [...]
```

ID-konvensjon: `id_prefix` + `-` + filnavn uten `.md`.
Altså `a.md` -> `dibk-veil-sak10-4-1-a`.

**Usplittede paragrafer (enkeltfiler):** Beholder inline frontmatter:
```markdown
---
id: dibk-veil-sak10-1-1
parent: sak10-1-1
source_url: 'https://www.dibk.no/regelverk/sak/2/1/1-1'
source_name: DiBK
date: '2026-03-18'
status: gjeldende
---

## Veiledning

[innhold]
```

#### Hypergraf-spesifikke tilpasninger

Hypergrafen er fasit for noder og nøkler. Splitting-scriptet håndterer:

| Paragraf | Tilpasning |
|----------|-----------|
| §4-1 | ledd2+3+4 sammenslått til `ledd2-4.md`. Bokstav e/f bruker `e1`-`e5`, `f1`-`f10` (uten bindestrek) |
| §10-1 | Bokstav a-d har flate nøkler (`a.md`), ikke `ledd1-a.md` |
| §11-1 | "Ledd2 andre punktum" foldet inn i `ledd2.md`. "Bestemmelsen" foldet inn i `ledd3.md` |
| §12-2 | m og n har flate nøkler (`m.md`, `n.md`), ikke `ledd1-m.md` |
| §13-5 | 48 markører -> 22 noder: `intro`, `a`-`r` (fagområder), `soker`, `utforende`, `kontrollerende`. Bokstav s-t foldet inn i `utforende.md` |
| §11-3 | "Andre og tredje ledd" -> `ledd2-3.md` |

#### Filer produsert (ligger i Cowork-mappen, skal kopieres inn)

Splittede filer ligger i:
- `Claude AI/Claude code - Hypergraf lover/dibk-sak10-v6/` (SAK10)
- `Claude AI/Claude code - Hypergraf lover/dibk-tek17/` (TEK17)

Disse skal erstatte `data/veileder/sak10/` og `data/veileder/tek17/`
i repoet. `data/incoming/` beholdes uendret som master-kilde.

### NYE RETTSKILDER lastet opp til GitHub (sesjon 31)

To nye rettskilder er lastet opp til `data/incoming/` på GitHub:

#### 1. KDD Lovkommentar til plandelen (kap 1-15 + 19)
- **Sti:** `data/incoming/kommentar-plandelen/`
- **Innhold:** 106 filer - 16 kapittel-undermapper + _index.yaml
- **Dekker:** PBL §§ 1-1 til 15-3 + §§ 19-1 til 19-4 (95 paragrafer)
- **Kilde:** KDD lovkommentar H-2522-B (2022)
- **Filstruktur:**
  ```
  kommentar-plandelen/
  ├── _index.yaml              <- komplett index med sections/split_files
  ├── kap-01-fellesbestemmelser/
  │   ├── innledning.md
  │   ├── §1-01-lovens-formaal.md
  │   ├── §1-02-lovens-virkeomraade.md
  │   └── ...
  ├── kap-11-kommuneplan/      <- 18 §§
  ├── kap-12-reguleringsplan/  <- 17 §§
  └── ...
  ```
- **Index (`_index.yaml`):** Inneholder per kapittel: pbl_chapter,
  title, sections-array, filnavn, split_dir, og split_files med
  section-nummer og tittel for hver fil
- **MANGLER:** Ingen frontmatter/tagging i selve md-filene.
  Filene er ren tekst uten `law_sections`, `related`, `concepts`
  eller andre metadata-felt. Bare _index.yaml har strukturert info.

#### 2. Prop. 115 L (2024-2025)
- **Sti:** `data/incoming/prop-115-l-2024-2025.md` (full fil, allerede på GitHub)
- **Status:** Full fil HAR frontmatter med `summary`, `law_sections` (48 §§),
  `document_type`, `parliament_session` etc. Denne er allerede tagget.
- **Sammendrag (fra frontmatter):** Proposisjonen innfører nye virkemidler
  for fortetting og transformasjon, grunneierfinansiering av infrastruktur
  (nytt kap 12 A), ny hensynssone § 11-8 a, matrikkelomforming,
  reviderte utbyggingsavtaler §§ 17-1 til 17-7, ny § 16-5 a om
  grunneiers ekspropriasjonsrett. Vedtatt 16. juni 2025, i kraft 1. juli 2025.
- **law_sections dekker:** pbl-1-3, 4-2, 6-4, 11-8, 11-8a, 11-9, 11-10,
  12-1, 12-7, 12-14, 12A-1 til 12A-13, 16-2, 16-5a, 17-1 til 17-7,
  18-1, 18-13, 19-1, 19-2, 20-1, 20-4, 20-5, + matrikkellova §§
- **Splittede filer:** Finnes lokalt i Cowork under
  `Claude AI/Claude code - Hypergraf lover/prop-115-l/`
  (12 kapittel-filer + _index.yaml), men er IKKE lastet opp til GitHub ennå
- **NB: Sammendraget og taggingen bør kontrolleres nærmere** - verifiser
  at law_sections er komplett og at sammendraget er presist. Proposisjonen
  er stor og kompleks, og det kan mangle §-referanser.

---

## GJENSTÅENDE OPPGAVER (samlet prioritetsliste)

### ~~P1. L12: Seksjonstiering i overlap-scoring~~ ✅ FERDIG

Implementert vektet overlap: core 1.5×, hierarchy 1.0×, sub-nodes 1.0×,
signal 0.5×. Passeres via `section_categories` fra `resolve_question_broad()`.

### P2. Tagging av nye rettskilder — KOMPLETT OPPSKRIFT

> **Se `tasks/tagging-oppskrift.md`** for den fullstendige oppskriften
> som dekker alle 6 kildetyper med frontmatter-skjeletter, kodeendringer,
> og kvalitetskrav.

Oppskriften dekker:

| Del | Kilde | Antall | Status |
|-----|-------|--------|--------|
| A | KDD QA (eksisterende) | 704 | Har frontmatter — trenger QA |
| B | Lovkommentar plandelen | 105 | ✅ Integrert via classifier (kontekst-berikelse) |
| C | Nye KDD 2024-2025 | ~50-100 | Må hentes + tagges |
| D | Nye Sivilombudet | ~20-40 | Må hentes + tagges |
| E | Prop. 115 L | 1 | Flytt + verifiser |
| F | DiBK-veiledning | ~237 | Må hentes + tagges |

#### Frontmatter-skriving

Se `tasks/tagging-oppskrift.md` → «Hvordan frontmatter skrives korrekt»
for tre metoder (ny fil, oppdatering, manuell). Nøkkelverktøy:
- **Nye filer**: `scripts/conversion_utils.py:write_structured_file()`
- **Oppdatering**: `yaml.dump()` med `_parse_frontmatter()` → oppdater → skriv
- **Validering**: `scripts/build_hypergraph.py:_parse_frontmatter()`
- **Feltstandard**: `data/FRONTMATTER_TEMPLATES.md`

#### ~~Kodeendringer for lovkommentar~~ ✅ FERDIG (annen tilnærming)

Lovkommentar er integrert som kontekst-berikelse via `classifier.py`
(`_load_commentary_text()` + `include_commentary`-parameter), IKKE som
hypergraf-noder. Koblet direkte til lovbestemmelsen som tolkes.

#### KDD QA-instruksjoner (Del A — manuell behandling)

For **manuell kvalitetssikring** av KDD-filer (f.eks. i en separat
Claude Code-sesjon med lokale filer), bruk oppskriften i
`tasks/tagging-oppskrift.md` Del A. Den dekker 11 kvalitetspunkter:
question_summary, conclusion_summary, conclusions, topics (lukket
taksonomi), law_sections (kun PBL/SAK10/TEK17), bokstav-presisering,
SAK10/TEK17-refs, status, related (dokumentrefs, IKKE §-refs),
dato, og fjerning av short_title.

**Kjente feilmønstre i eksisterende filer:**
- `question_summary` = første setning av body (ikke faktisk spørsmål)
- `conclusions` = fotnoter/sitater (ikke rettslige konklusjoner)
- `related` = §-referanser istedenfor dokumentreferanser
- `law_sections` = fvl § 35 feilmerket som `pbl-35`

#### 2B. Kontrollere tagging av Prop. 115 L

Den fulle filen (`data/incoming/prop-115-l-2024-2025.md`) har allerede
frontmatter med `summary` og `law_sections` (48 §§). Men dette bør
kontrolleres nærmere:

**Kontrollpunkter:**
1. Verifiser at `law_sections` er komplett - spesielt nye §§ (kap 12 A)
2. Sjekk at sammendraget er presist
3. Vurder om splittede kap-filer skal lastes opp til GitHub
4. Eventuelt legg til `concepts` og `related`

### ~~P3. Full LLM-gjennomgang av 627 KDD-docs~~ ✅ FERDIG

LLM-gjennomgang utført. §-refs, kvalitetskontroll, bokstav-klassifisering,
konsepter, kryssfelt-identifisering og oppsummering hentet ut.

### ~~P4. Oppdater build_hypergraph.py for ny filstruktur~~ ✅ FERDIG

Sesjon 32-33:
1. **Veiledning-integrasjon** (sesjon 32): Sti-bug fikset, 580 guidance-noder.
2. **Prop. 115 L** (sesjon 33): Kopiert til `data/forarbeider/`. 9 forarbeider,
   40 PBL-§§ koblet (kap 11, 12, 12A, 17, 19).
3. **Cleanup** (sesjon 33): Fjernet `_VEILEDNING_SPLIT_CONFIGS` (~1000 linjer)
   og 6 relaterte funksjoner. Alle 35 seksjoner har folder-format.
4. **Lovkommentar**: Holdes utenfor hypergrafen — brukes som kontekst via
   `classifier.py` (`_load_commentary_text()`) kun når tilhørende § er
   klassifisert. Ikke relevant som selvstendig søkeresultat.

### P5. Kryssreferanse-kanter + rettsinstitutt-ekspansjon

Parse "jf. §"-refs fra lovtekst → nye kanter. Lag tabell over
rettsinstitutt-par (§12-7↔kap.17, §31-2↔§31-3↔§32-3).

### P6. Embedding-evaluering

Verifiser Channel 5 kvalitet for norsk jus. Se instrukser over.

### P7. Dokumentklassifisering til bokstaver

Delvis ferdig (sesjon 29). 87 av 204 docs reklassifisert.
Gjenstår: 501 gen-docs i 39 mapping-filer.

### P8. Hyperkanter for sub-noder

Sub-noder er kun i paragraph_index, ikke i hyperedges.

### P9. Andre rettskilder

- Nye KDD-uttalelser 2024-2025 - est. 30-60 stk
- Nye Sivilombudet 2024-2025 - est. 20-40 stk
- Se `tasks/tagging-oppskrift.md` Del C og D for frontmatter-skjelett og kvalitetskrav

### P10. Kart- og planforskriften — underformål-definisjoner [NY]

Kart- og planforskriften (vedlegg I+II) definerer den **uttømmende listen av
underformål** for reguleringsplan og kommuneplan. Uten denne mangler systemet
presise definisjoner — avgjørende for arealformål, bruksendring og dispensasjon.

**Arkitekturbeslutning:** Kontekst-berikelse via `classifier.py`, IKKE
hypergraf-noder. Samme mønster som lovkommentar og DiBK-veiledning — tredje
type kontekst-berikelse:

| Berikelse | Trigger-§§ | Funksjon i classifier.py |
|---|---|---|
| Lovkommentar | PBL plandel-§§ | `_load_commentary_text()` |
| DiBK-veiledning | SAK10/TEK17-§§ | `_load_guidance_text()` |
| **Arealformål** | **§ 12-5, § 11-7** | **`_load_arealformaal()`** (ny) |

**Dataformat:** Strukturert YAML (hierarkiske data, ikke prosa).
**Endelig plassering:** `data/forskrift/kart-og-planforskriften/vedlegg-I.yaml` etc.

**Progressiv disclosure:**
- § 12-5/§ 11-7 klassifisert → alle 6 hovedformål med underformål (~2000 tegn)
- § 19-2 + arealformål-tema → kun hovedformål-listen (~300 tegn)

**Implementeringssteg:**
1. Manuell kopiering vedlegg I+II+III fra Lovdata → YAML
2. Ny `_load_arealformaal()` i `classifier.py`
3. Hook inn i `read_section_texts()` — trigger på § 12-5/§ 11-7
4. Test med arealformål-spørsmål

**Kilde:** [Lovdata — forskrift 2025-01-20-52](https://lovdata.no/dokument/SF/forskrift/2025-01-20-52)
**Se:** TASKS.md → Rettskildeinnhenting → Prioritet 7 (full detalj)

---

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| tasks/tagging-oppskrift.md | Komplett tagging-oppskrift for alle 6 kildetyper (NY) |
| scripts/build_hypergraph.py | _BOKSTAV_CONFIGS + generalisert splitting (MÅ OPPDATERES) |
| scripts/enrich_metadata_2bc.py | Metadata-berikelse for rettspraksis/forarbeider/rundskriv |
| byggsok/hypergraph_query.py | Guidance-injeksjon + parent Eckhoff-injeksjon (sesjon 36) |
| byggsok/classifier.py | _load_guidance_text() + read_section_texts() (MÅ OPPDATERES) |
| data/FRONTMATTER_TEMPLATES.md | Frontmatter-standard for alle dokumenttyper |
| data/incoming/dibk-sak10/ | 101 rå veiledningsfiler (MASTER) |
| data/incoming/dibk-tek17/ | 133 rå veiledningsfiler (MASTER) |
| data/incoming/kommentar-plandelen/ | 106 KDD lovkommentar-filer (NY, UTAGGET) |
| data/incoming/prop-115-l-2024-2025.md | Prop. 115 L full fil (TAGGET, bør kontrolleres) |
| data/veileder/sak10/ | SAK10 veiledning (SKAL ERSTATTES med ny struktur) |
| data/veileder/tek17/ | TEK17 veiledning (SKAL ERSTATTES med ny struktur) |
| data/*_bokstav_mapping.yaml | 18 mapping-filer for dok->bokstav |
| data/lovdata_cache/ | Forskriftstekst med bokstav-struktur |

## Nåværende nøkkeltall
- Noder: 2330, Hyperkanter: 1461, Paragraph index: 795
- Guidance-noder: 580 (315 SAK10 + 265 TEK17)
- Forarbeider: 9 (inkl. Prop. 115 L)
- Eckhoff snittdybde: 3.25
- §§ med >=3 kildetyper: 302 (61.8%)
- Bokstav-mapping: 329 spesifikke, 501 gen (39 filer)
- Broad benchmark recall: **86.9%** (353/406 gold docs, sesjon 36)

### Forventet effekt av nye rettskilder
- Lovkommentar plandelen: +95 paragrafer med ny kildetype (lovkommentar),
  dekker PBL kap 1-15 + 19. Gir ny Eckhoff-kildetype for plandelen
  som i dag nesten bare har lovtekst og forskrift
- Prop. 115 L: +1 forarbeid med koblinger til endrede §§. Viktig
  for kap 11, 12, 19 (kommuneplan, reguleringsplan, dispensasjon)

### P11. Evaluér section-balanced injection [NY — PRIORITERT]

Section-balanced injection i `resolve_question_broad()` (linje ~2366-2401)
kan kaste ut høyt-scorende dokumenter (KDD, rettspraksis, etc.) for å
gjøre plass til lavt-scorende dokumenter fra underrepresenterte §§.

**Bakgrunn:** Logikken krever ≥3 docs per § i `balance_sections`. Hvis
en § har <3 treff i toppen, injiseres lavt-rangerte kandidater — og
de lavest-scorende topp-dokumentene kastes ut (uavhengig av type).
Etter fiksen i sesjon X er `balance_sections` begrenset til
`section_ids + hierarchy_added` (3-6 §§), men logikken kan fortsatt
skade resultatene.

**Problemet er dokumenttype-agnostisk:** Alle typer (KDD, rettspraksis,
rundskriv, veiledning) er like utsatt. En høyt-scoret KDD-uttalelse kan
kastes for en lavt-scoret DiBK-veiledning.

**Oppgave:** Kjør forbedringsloopen (eksperiment-syklusen) for å måle
om vi får bedre treff på gold docs med justert/fjernet balanseringslogikk:

1. Mål baseline: `python tests/test_broad_benchmark.py` — noter recall
   og rangering av gold docs
2. **Eksperiment A**: Fjern section-balanced injection helt
   (`disable_injection`-lignende) → mål recall
3. **Eksperiment B**: Senk `_MIN_PER_SECTION` fra 3 til 1 → mål recall
4. **Eksperiment C**: Behold injeksjon men ALDRI kast ut docs med
   score > median → mål recall
5. Sammenlign alle tre mot baseline → velg beste variant
6. Verifiser med Eckhoff-benchmark: `python scripts/eckhoff_judge.py`

**Hypotese:** Balanseringslogikken ble designet for å sikre bredde,
men Eckhoff-diversitetsinjeksjonen (linje ~2403-2440) håndterer allerede
bredde på kildetypnivå. Section-balansering kan være overflødig og
skadelig.

### P12. Splitt compiled forarbeider til bokstav-nivå [NY — MANUELL OPPGAVE]

Compiled forarbeider (f.eks. `forarbeid-pbl-20-1`) er koblet til
foreldreparagrafen (`lov:pbl§20-1`) men inneholder bokstav-spesifikt
innhold (hyblifisering → bokstav d, hovedombygging → bokstav n). Når
brukeren søker på en spesifikk bokstav (f.eks. `lov:pbl§20-1-d`),
finner ikke graftraversering disse forarbeidene.

**Løst midlertidig** med parent Eckhoff-injeksjon (sesjon 36), men
splitting til bokstav-filer er den rene, permanente løsningen.

**Oppskrift for manuell splitting (gjøres av Claude i chatten):**

1. **Identifiser kandidater** — finn compiled forarbeider koblet til
   §§ med bokstav-subnoder:
   ```bash
   python3 -c "
   from byggsok.hypergraph_query import HypergraphQuery
   hg = HypergraphQuery()
   for node in hg._nodes_by_type.get('preparatory_work_compiled', []):
       edge = hg._edges_by_doc.get(node['id'])
       if not edge: continue
       for sec in edge.get('sections', []):
           sec_id = sec['id'] if isinstance(sec, dict) else sec
           sec_node = hg._nodes_by_id.get(sec_id, {})
           subs = sec_node.get('sub_nodes', [])
           if len(subs) > 3 and sec_id == f'lov:{node[\"id\"].split(\"forarbeid-\")[1].replace(\"-\",\"§\",1)}':
               print(f'{node[\"id\"]} → {sec_id} ({len(subs)} bokstaver)')
   "
   ```
   Kandidater er filer der forarbeidet handler OM paragrafen den er
   koblet til (f.eks. `forarbeid-pbl-20-1` → `lov:pbl§20-1`), IKKE
   filer som bare refererer til den.

2. **Les filen og identifiser bokstav-seksjoner** — for hver kandidat:
   ```bash
   cat data/forarbeider/per-paragraf/pbl-20-1.md
   ```
   Se etter overskrifter/innhold som handler om spesifikke bokstaver.
   F.eks. i `pbl-20-1.md`:
   - Hyblifisering/bruksendring → bokstav **d** (linje 148-174)
   - Hovedombygging → bokstav **n** (linje 66-146)
   - Generelle tolkningsbidrag → **gen** (resten)

3. **Opprett bokstav-filer** — splitt innholdet:
   ```
   data/forarbeider/per-paragraf/pbl-20-1-d.md  ← hyblifisering
   data/forarbeider/per-paragraf/pbl-20-1-n.md  ← hovedombygging
   data/forarbeider/per-paragraf/pbl-20-1.md    ← beholder generelt
   ```
   Hver bokstav-fil får frontmatter med `section: pbl§20-1-d` (ikke
   bare `pbl§20-1`). Kopier `sources:`-listen fra originalen, men ta
   bare med de kildene som faktisk omtaler det bokstav-spesifikke.

4. **Frontmatter-mal for bokstav-fil:**
   ```yaml
   ---
   id: forarbeid-pbl-20-1-d
   type: forarbeid-kompilert
   section: pbl§20-1-d
   title: "Forarbeider til PBL § 20-1 bokstav d - Bruksendring"
   sources:
     - id: prop-64-l-2020-2021
       short_title: "Prop. 64 L (2020-2021)"
       date: "2021-03-19"
       document_type: prop-l
       t_count: 4
   ---
   ```

5. **Oppdater build_hypergraph.py** — `process_forarbeider_compiled()`
   må gjenkjenne bokstav-seksjoner (`pbl§20-1-d`) og koble til riktig
   sub-node. Sannsynligvis fungerer dette allerede hvis `section:`
   i frontmatter matcher en eksisterende sub-node ID.

6. **Rebuild og verifiser:**
   ```bash
   python scripts/build_hypergraph.py
   python3 -c "
   from byggsok.hypergraph_query import HypergraphQuery
   hg = HypergraphQuery()
   # Sjekk at ny node finnes under riktig bokstav
   for e in hg._edges_by_section.get('lov:pbl§20-1-d', []):
       if 'forarbeid' in e['document']:
           print(f'FUNNET: {e[\"document\"]}')
   "
   python tests/test_broad_benchmark.py  # recall skal ikke gå ned
   ```

7. **Fjern duplikat-innhold fra originalen** — etter splitting, fjern
   de bokstav-spesifikke seksjonene fra `pbl-20-1.md` så innholdet
   ikke finnes to steder.

**Prioriterte filer å splitte:**
| Fil | § | Bokstaver med eget innhold |
|-----|---|---------------------------|
| `pbl-20-1.md` | §20-1 (15 bokstaver) | d (bruksendring), n (hovedombygging) |
| `sak10-4-1.md` | §4-1 (7 bokstaver) | Sjekk — trolig a-f spesifikt |

**NB:** De fleste compiled forarbeider trenger IKKE splitting — de
handler om én spesifikk § og har ikke bokstav-differensiert innhold.
Start med `pbl-20-1.md` som er den tydeligste kandidaten.

## Lessons learned (sesjon 15-36)

1. Veiledning kan måtte splittes per bokstav for §§ med bokstav-struktur
2. Graf-traversering > keyword-matching for å finne guidance
3. Guidance-injeksjon løser leveranse (etter gap-cutoff)
4. Sub-node expansion kan være nødvendig for graf-traversering
5. Dekningsgap først, splitting etterpå - fyll hull før splitting
6. For granulær splitting gir støy - Hold ~5-30 noder per §
7. Dokumentklassifisering er like viktig som splitting
8. Konteksttap-terskel: ~10k tegn - Prioriter splitting av de største
9. build_hypergraph.py må lese BÅDE `law_sections` og `related`
10. Metadata-felt for veiledning påvirker ikke søk - men for rettspraksis/forarbeider/rundskriv er `law_sections` reelt nyttig
11. Incoming er master-kilden - `data/incoming/` har den komplette rå-kilden
12. Kildefiler bør matche hypergrafens granularitet
13. _meta.yaml > per-fil frontmatter for sub-noder
14. _index.yaml er verdifull for nye kilder - Gir strukturert mapping mellom filer og paragrafer uten å kreve frontmatter i hver fil. Kan brukes av build_hypergraph.py som alternativ til per-fil frontmatter.
15. Utvidelse av text-search cache til preparatory_work_compiled flommer resultater — 135 filer matcher for bredt på keywords. Ekskluder compiled fra cache/text-search.
16. Parent-ekspansjon i graftraversering er farlig — brede §§ (f.eks. §20-1 med 175 docs) flommer alle kanaler. Bruk heller Eckhoff-injeksjon med parent-pool for målrettet tilgang.
17. Data-nivå splitting > kode-hacks — å splitte forarbeider til bokstav-filer er enklere og mer robust enn parent-expansion, cache-utvidelser, eller injection-pool i koden.
```
