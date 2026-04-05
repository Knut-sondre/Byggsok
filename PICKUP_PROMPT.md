# Pickup-prompt: Sesjon 39+ — P6 embedding-evaluering fase 1 ferdig

Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

```
Vi jobber med Byggsok - en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 40)

### Gold docs-evaluering med bokstav-IDer ✅ FERDIG
- Rotårsaksanalyse: 77% av gold doc-misser skyldes ranking/cutoff
  på brede §§, ikke klassifiseringsfeil
- 6 benchmark-cases forbedret med bokstav-undernoder i seksjonslister
- Case 1: 25%→75%, Case 10: 67%→100%, Case 19: 50%→75%,
  Case 65: 50%→75%, Case 67: 67%→100%
- **Broad recall: 85%→86%, Ranked recall: 69%→71%**
- Identifisert to nye oppgaver: P13 (§19-2 splitting) og P14 (§-parsing)

## Hva er gjort (sesjon 39)

### P6: Embedding-evaluering — fase 1 ✅ FERDIG
- Evaluert tre embedding-modeller mot norsk juridisk tekst
- **MiniLM-L12-v2 vant** — vurdering: AKSEPTABEL, delta 0.316
- E5-large: UTILSTREKKELIG. E5-base: UTILSTREKKELIG
- `DEFAULT_MODEL` i `embeddings.py` satt tilbake til MiniLM med tomme prefixer
- Resultater: `research/embedding-evaluering.json`
- Dokumentasjon: `research/embedding-evaluering.md`
- **Fase 2-3 gjenstår**: bygge embeddings-cache + kjøre 93-case benchmark
  (krever lokal HuggingFace-modelltilgang)

## Hva er gjort (sesjon 38)

### Gold doc deep review ✅ FERDIG
- 55 verifiserte gold docs lagt til fra deep search-gjennomgang
- Merget via PR #210
- Gold docs totalt: 472 (opp fra 417)

### Parameter sweep-analyse (sesjon 38)
- Sub-node boost/demote har null effekt på gold docs — fjernet
- Parameter sweep for resolve_question_broad() dokumentert
- Merget via PR #211

### P5: Kryssreferanse-kanter ✅ FERDIG
- Kryssreferanse-ekspansjon implementert i `_expand_with_cross_refs()`
- 212 §§ i bidireksjonell kryssref-indeks (fra 146 law_cross_reference-kanter)
- 9 rettsinstitutt-grupper med 28 §§ i `data/rettsinstitutt_par.yaml`
- Integrert i `resolve_question_broad()` med 0.7× vekt (mellom hierarchy og signal)
- **Benchmark: Recall 83%→85% (+2%), P@5 43%→50% (+7%)**

## Hva er gjort (sesjon 15-37)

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

### Metadata-berikelse (sesjon 26-28)
- 83 filer beriket: 54 rettspraksis, 8 forarbeider, 21 rundskriv

### Dokumentklassifisering gen->bokstav (sesjon 29, 35-36) ✅ FERDIG
- ~117 docs reklassifisert (87 auto + 30 manuelt)
- Gjenværende ~175 gen-docs er legitimt generelle

### Veiledning-integrasjon fikset (sesjon 32)
580 guidance-noder (315 SAK10 + 265 TEK17).

### Kart- og planforskriften + arealformål (sesjon 34-35)
YAML-struktur + _load_arealformaal() i classifier.py.

### Gold doc-oppdateringer (sesjon 37-38) ✅ FERDIG
- Runde 1: 11 nye gold docs (batch 1-8, 103 cases gjennomgått)
- Runde 2 (deep review): 55 nye gold docs (5 søkestrategier)
- Totalt: 472 gold docs verifisert i graf

### Nåværende nøkkeltall
- Noder: 2478, Hyperkanter: 1609, Paragraph index: 806
- Guidance-noder: 580 (315 SAK10 + 265 TEK17)
- Forarbeider: 9 (inkl. Prop. 115 L)
- Eckhoff snittdybde: ~3.26
- §§ med ≥3 kildetyper: ~303 (62%)
- Veiledning dekker: 277 §§
- Gold docs: 472
- Bokstav-klassifisering: ~360 spesifikke, ~175 legitimt gen (39 filer)

---

## GJENSTÅENDE OPPGAVER (prioritert)

### P13. §19-2 undernoder (bokstav-splitting)
§19-2 (dispensasjon) har 166 docs og ingen undernoder — nest største
kandidatpool etter §20-1. Splitte i undernoder vil forbedre recall
for 11 benchmark-cases som bruker §19-2 (flere med <80% recall).

### P14. §-parsing av rettspraksis og forarbeider
17 gold doc-misser skyldes manglende grafkoblinger (Pattern 2).
54 dommer og 7 proposisjoner har §-referanser i tekst som ikke
er parsede til hyperkanter. Parsing → nye kanter → bedre recall.

### ~~P5. Kryssreferanse-kanter + rettsinstitutt-ekspansjon~~ ✅ FERDIG
Recall 83%→85%, P@5 43%→50%. 212 §§ i kryssref-indeks, 9 rettsinstitutt-grupper.

### ~~P6. Embedding-evaluering~~ ✅ FERDIG
Alle 3 faser ferdig. MiniLM valgt (delta 0.316), E5 forkastet.
103-case benchmark: embeddings **skader** recall (-2pp) og P@5 (-3pp).
Channel 5 deaktivert (`disable_embeddings=True`). De 5 andre kanalene
gir 85% recall alene. Se `research/embedding-evaluering.md`.

### P8. Hyperkanter for sub-noder
Sub-noder er kun i paragraph_index, ikke i hyperedges.
0 hyperkanter refererer sub-noder — koblinger kun via paragraph_index.

### P9. Andre rettskilder
- Nye KDD-uttalelser 2024-2025 (~30-60 stk)
- Nye Sivilombudet 2024-2025 (~20-40 stk)
- Se `tasks/tagging-oppskrift.md` for frontmatter-skjelett

### ~~P12. Undersøk eksterne GitHub-ressurser~~ ✅ FERDIG
Research utført (sesjon 39). Ingen repo gir transformativ verdi.
Beste funn: DiBK tilsynsapp-sjekklister (strukturerte hjemmel-refs, men TEK10),
E5-large som embedding-kandidat for P6. Full rapport: `research/github-repo-undersokelse.md`.

### ~~P11. Evaluér section-balanced injection~~ ✅ EVALUERT
Eksperiment kjørt (sesjon 38). _MIN_PER_SECTION = 0/1/2/3 over 103 cases.
Resultat: +0.3pp recall med min=3, kun 4 cases påvirket (3 hjelpt, 1 skadet).
**Beholdes uendret** — marginal nytte, men netto positivt sikkerhetsnett.
Se `research/retrieval-gap-analyse.md` og `scripts/experiment_section_balanced.py`.

### P2. Tagging av nye rettskilder
Se `tasks/tagging-oppskrift.md` for komplett oppskrift.

---

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| scripts/build_hypergraph.py | _BOKSTAV_CONFIGS + generalisert splitting |
| byggsok/hypergraph_query.py | Guidance-injeksjon, Eckhoff-diversitet |
| byggsok/classifier.py | _load_guidance_text(), _load_arealformaal() |
| data/*_bokstav_mapping.yaml | 39 mapping-filer for dok->bokstav |
| tests/test_broad_benchmark.py | 103 benchmark-cases |
| scripts/verify_gold_docs.py | Verifiser at alle gold docs finnes i graf |
| research/retrieval-gap-analyse.md | Eksperiment-logg for retrieval-kvalitet |

## Lessons learned (sesjon 35-38)

15. **Substans-vurdering > keyword-matching for bokstav-klassifisering.**
16. **De fleste gen-docs er legitimt generelle.**
17. **Parallelle subagenter for dokumentlesing fungerer godt.**
18. **Generelle proposisjoner er ikke gode gold docs.**
19. **5-strategi deep search finner kandidater som standard broad miss.**
20. **Sub-node boost/demote har null effekt.** Parameter sweep viste at
    boost/demote for sub-noder ikke påvirker gold doc recall. Fjernet.
21. **Brede §§ drukner relevante docs.** §20-1 (178 docs) og §4-1 (83 docs)
    skaper for stor kandidatpool. Bokstav-IDer (§20-1-d: 28 docs) løser dette.
22. **Legg til bokstav-ID *sammen med* bred §.** Å erstatte §20-1 med §20-1-d
    mister bredde. Å legge til begge gir boost uten tap.
```
