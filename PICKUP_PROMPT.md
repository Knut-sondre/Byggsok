# Pickup-prompt: Veiledning-splitting for SAK10 §4-1 (Sesjon 18)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 15-18)

### Sesjon 15-17: DiBK-veiledninger + forskrift-primær kontekststyring

200 DiBK-veiledningsfiler integrert. 925 kryssreferanse-kanter.
classify_source_priority() avgjør når SAK10/TEK17 er primærkilde.
Eckhoff snittdybde: 3.52 (fra 2.69).

### Sesjon 18: Bokstav-splitting av SAK10 §4-1

SAK10 §4-1 er splittet i bokstav-subseksjoner (a–f + gen) i hypergrafen.
80 dokumenter er klassifisert og koblet til riktige bokstav-sub-noder.
Generalisert _BOKSTAV_CONFIGS-system i build_hypergraph.py, erstatter
hardkodet §20-1-logikk. Keyword-boost i resolve_question_broad()
generalisert for alle seksjoner med sub_nodes.

**Problem identifisert**: Keyword-matching er for svak for
veiledningsleveranse. 3 av 4 testspørsmål matchet ingen bokstav.
DiBK-veiledningen (52k tegn) er truncated til 3k i graf-noden og
5k via read_section_texts(). Bokstav-spesifikk veiledning når aldri
LLM-konteksten.

---

## NESTE OPPGAVE: Splitt §4-1 veiledning i per-bokstav dokumentnoder

### Problemet

`data/veileder/sak10/sak10-4-1.md` er 52k tegn. I dag lages én
graf-node `data:dibk-veil-sak10-4-1` med 3k tegn text_snippet.
`read_section_texts()` leverer maks 5k tegn — kun innledningen.
Veiledning for spesifikke bokstaver (a-f) kommer aldri inn i kontekst.

### Løsningen

Splitt veiledningsfilen i per-bokstav dokumentnoder i hypergrafen.
Nodene kobles til sine respektive bokstav-sub-noder. Graf-traversering
finner dem automatisk — ingen endring i klassifiseringspipeline.

### Nye noder (18 stk)

| Node-ID | Kobles til | Linjer | ~Tegn |
|---------|-----------|--------|-------|
| data:dibk-veil-sak10-4-1-intro | lov:sak10§4-1 | 10-87 | ~13k |
| data:dibk-veil-sak10-4-1-a | lov:sak10§4-1-a | 88-217 | ~5.4k |
| data:dibk-veil-sak10-4-1-b | lov:sak10§4-1-b | 218-251 | ~2.6k |
| data:dibk-veil-sak10-4-1-c | lov:sak10§4-1-c | 252-258 | ~0.8k |
| data:dibk-veil-sak10-4-1-d | lov:sak10§4-1-d | 259-298 | ~2.6k |
| data:dibk-veil-sak10-4-1-e1 | lov:sak10§4-1-e | 300-311 | ~1.5k |
| data:dibk-veil-sak10-4-1-e2 | lov:sak10§4-1-e | 312-336 | ~2.5k |
| data:dibk-veil-sak10-4-1-e3 | lov:sak10§4-1-e | 338-376 | ~4k |
| data:dibk-veil-sak10-4-1-e4 | lov:sak10§4-1-e | 378-407 | ~3k |
| data:dibk-veil-sak10-4-1-e5 | lov:sak10§4-1-e | 408-425 | ~2k |
| data:dibk-veil-sak10-4-1-f1 | lov:sak10§4-1-f | 426-445 | ~1.5k |
| data:dibk-veil-sak10-4-1-f2 | lov:sak10§4-1-f | 446-456 | ~0.8k |
| data:dibk-veil-sak10-4-1-f3 | lov:sak10§4-1-f | 458-466 | ~0.7k |
| data:dibk-veil-sak10-4-1-f4 | lov:sak10§4-1-f | 468-476 | ~0.7k |
| data:dibk-veil-sak10-4-1-f5 | lov:sak10§4-1-f | 478-510 | ~2.5k |
| data:dibk-veil-sak10-4-1-f6 | lov:sak10§4-1-f | 512-518 | ~0.5k |
| data:dibk-veil-sak10-4-1-f7 | lov:sak10§4-1-f | 520-538 | ~1.5k |
| data:dibk-veil-sak10-4-1-f8 | lov:sak10§4-1-f | 540-544 | ~0.5k |
| data:dibk-veil-sak10-4-1-f9 | lov:sak10§4-1-f | 546-552 | ~0.5k |
| data:dibk-veil-sak10-4-1-f10 | lov:sak10§4-1-f | 554-563 | ~0.7k |

Linjer 564-667 er "Veiledning til andre/tredje/fjerde ledd"
(meldingsplikt etc.) — kobles til lov:sak10§4-1 (parent).

### Sub-items innhold

**Bokstav e — Mindre tiltak i eksisterende byggverk:**
- e1: Ikke-bærende vegg innenfor branncelle/lydområde
- e2: Reparasjon av bygningstekniske installasjoner
- e3: Installering/endring/reparasjon av våtrom
- e4: Enkle installasjoner (solenergianlegg, vann/avløp)
- e5: Installering/endring/reparasjon av ildsted

**Bokstav f — Mindre tiltak utendørs:**
- f1: Levegg ≤ 1,8m / ≤ 10m (≥ 1,0m fra nabogrense)
- f2: Levegg ≤ 1,8m / ≤ 5m (inntil nabogrense)
- f3: Innhegning mot veg ≤ 1,5m
- f4: Skilt/reklameinnretning ≤ 3,0 m²
- f5: Antenne/parabolantenne/småcellebasestasjon
- f6: Forstøtningsmur (≤ 1,0m + 1m avstand ELLER ≤ 1,5m + 4m avstand)
- f7: Fylling/planering av terreng
- f8: Graving for kabler
- f9: Lokal drenering, rør-/ledningsbrudd
- f10: Intern veg og biloppstillingsplasser

### Implementasjon

#### Steg 1: Oppdater build_hypergraph.py

Legg til funksjon `_split_veiledning_41()` som:
1. Leser `data/veileder/sak10/sak10-4-1.md`
2. Parser innholdet i seksjoner basert på bokstav-markører i teksten:
   - Linje som starter med "a. Frittliggende" → start bokstav a
   - Linje som starter med "b. Tilbygg" → start bokstav b
   - osv. for c, d, e, f
   - Innen e og f: nummererte items "1. ", "2. " etc.
3. Erstatter den eksisterende noden `data:dibk-veil-sak10-4-1` med
   18-20 mindre noder
4. Kobler hver node til riktig bokstav-sub-node via hyperkant
5. Intro-noden + ledd 2-4-noden kobles til parent lov:sak10§4-1

**Splitting-strategi**: Bruk regex på kildefilen. Markørene er
tydelige: "a. Frittliggende bygning", "b. Tilbygg",
"c. Frittliggende byggverk", "d. Terrasser", "e. Følgende",
"f. Følgende". Innen e/f: "1. ikke-bærende", "2. reparasjon", etc.

**Node-metadata**: Hver node får:
- type: "guidance"
- label: "DiBK veiledning til SAK10 §4-1 bokstav X: [kort beskrivelse]"
- text_snippet: full tekst for den seksjonen (de fleste er < 5k tegn)
- content_path: peker til original fil
- source_url: https://www.dibk.no/regelverk/sak/2/4/4-1

#### Steg 2: Oppdater bokstav-mapping

Legg til de nye veiledning-IDene i `data/sak10_4_1_bokstav_mapping.yaml`
slik at de kobles korrekt.

#### Steg 3: Rebuild + verifiser

1. python scripts/build_hypergraph.py
2. python scripts/diagnose_hypergraph.py
3. Verifiser at nye noder finnes i hypergraph.json
4. Test: "Kan jeg bygge garasje uten å søke?" → skal finne
   data:dibk-veil-sak10-4-1-a via graf-traversering
5. Test: "Trenger jeg søknad for levegg?" → skal finne
   data:dibk-veil-sak10-4-1-f1 eller f2

### Arkitekturgevinst

- Veiledning leveres via **graf-traversering**, ikke keyword-matching
- Ingen endring i classifier.py — bokstav-sub-noder boostes allerede
- Ingen endring i read_section_texts() — dette er supplementkilde
- Riktig bokstav-veiledning (~1-5k tegn) erstatter truncated 3k blob
- resolve_question_broad() finner veiledning som "tier 1 full_content"

### Nøkkelfiler

| Fil | Endring |
|-----|---------|
| scripts/build_hypergraph.py | Ny _split_veiledning_41() + oppdater process_data_tree |
| data/sak10_4_1_bokstav_mapping.yaml | Legg til veiledning-noder |
| data/veileder/sak10/sak10-4-1.md | Uendret (leses og splittes runtime) |
| byggsok/classifier.py | Uendret |
| byggsok/hypergraph_query.py | Uendret |

---

## Øvrige oppgaver (prioritert)

### 1. Hent manglende TEK17-veiledningsfiler [LAVT ARBEID]
34 TEK17-filer mangler (kap. 12-15).

### 2. Hent Prop. 115 L (2024-2025) [LAVT ARBEID, HØY IMPACT]
48 endrede PBL-§§. Kritisk for gjeldende rett.

### 3. Hent KDD Lovkommentar plandelen [LAVT-MIDDELS ARBEID]
~150 plandel-§§.

### 4. Veiledning-splitting for andre store filer [MIDDELS ARBEID]
Etter §4-1: vurder SAK10 §4-3, §13-5 (101k tegn!), TEK17 store filer.

### 5. Nye KDD/Sivilombudet-uttalelser 2024-2025 [LAVT ARBEID]

---

## Lessons learned (sesjon 15-18)

1. **Veiledning er forskriftskontekst** — men MÅ splittes per bokstav
   for §§ med bokstav-struktur, ellers truncates den viktigste delen bort.
2. **Keyword-matching er for svak alene** — 3/4 testspørsmål matchet
   ingen bokstav. Graf-traversering fra bokstav-noder er mer robust.
3. **Per-bokstav veiledningsnoder løser leveranseproblemet** —
   resolve_question_broad() finner dem via graf, ikke keywords.
4. **Bokstav e og f har intern nummerert struktur** — Split disse i
   sub-items (e1-e5, f1-f10) for presis matching.
5. **classify_source_priority() funker** — korrekt identifiserer
   SAK10/TEK17 som primærkilde for forskrifts-spørsmål.
```
