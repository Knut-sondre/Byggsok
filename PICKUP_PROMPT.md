# Pickup-prompt: Sesjon 37 - Gold doc deep review klar for manuell vurdering

Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

```
Vi jobber med Byggsok - en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 37)

### Gold doc-oppdatering runde 1 (ferdig, committet)
- 11 nye gold docs lagt til etter manuell vurdering (batch 1-8)
- 103 cases gjennomgått med `scripts/batch_gold_review.py`
- 417/417 gold docs verifisert i graf
- Branch: `claude/update-gold-docs-batch-D7yFr`

### Gold doc deep review (VENTER PÅ MANUELL VURDERING)
- 5 søkestrategier kjørt på alle 103 cases via `scripts/deep_gold_review.py`
- 228 rå kandidater → 55 etter streng filtrering
- Flesteparten er kompilerte forarbeider (46 stk) som matcher casens kjerne-§
- Detaljert oppgavebeskrivelse: `tasks/gold-doc-deep-review.md`
- **NESTE STEG: Les `tasks/gold-doc-deep-review.md` og gjør manuell vurdering**

### Nøkkeltall FØR manuell vurdering
- Gold docs totalt: 417
- Broad recall: 83%, P@5: 43%

## Hva er gjort (sesjon 15-36)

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
- Veiledning: ekstra frontmatter-felt hadde NULL effekt — fjernet
- 83 filer beriket: 54 rettspraksis, 8 forarbeider, 21 rundskriv
- Script: `scripts/enrich_metadata_2bc.py`

### Dokumentklassifisering gen->bokstav (sesjon 29, 35-36)
- Sesjon 29: 87 docs reklassifisert via classify_gen_to_bokstav.py
- Sesjon 35-36: **30 docs manuelt reklassifisert** med substans-vurdering
  i 11 mapping-filer (SAK10 §4-1, §2-1, §4-2, §5-4, §6-4, §7-1,
  TEK17 §1-2, §1-3, §7-2, §7-3, PBL §20-1)
- Script: `scripts/enrich_kdd_llm.py` (aldri kjørt, API-nøkkel manglet)
- Alle gjenværende gen-docs (~175 stk) er vurdert og funnet legitimt
  generelle (forarbeider, rundskriv, DiBK-intro, sivilombudet om
  overordnede prosedyrer). **P7 er i praksis ferdig.**

### Veiledning-integrasjon fikset (sesjon 32)
Kritisk sti-bug fikset. 580 guidance-noder (315 SAK10 + 265 TEK17).

### Bokstav-nivå klassifisering i classifier.py (sesjon 30)
Dynamisk bokstav-hints fra hypergraph.json.

### Kart- og planforskriften strukturert (sesjon 34)
Hele kart- og planforskriften konvertert til YAML.
_load_arealformaal() i classifier.py (sesjon 35).

### P7 arealformål integrasjon ferdig (sesjon 35)
`_load_arealformaal()` implementert i `classifier.py`.

### Nåværende nøkkeltall
- Noder: 2473, Hyperkanter: 1604, Paragraph index: 806
- Guidance-noder: 580 (315 SAK10 + 265 TEK17)
- Forarbeider: 9 (inkl. Prop. 115 L)
- Eckhoff snittdybde: 3.26
- §§ med ≥3 kildetyper: 303 (62.0%)
- Veiledning dekker: 277 §§
- Broad recall: 83%, P@5: 43%
- Gold docs: 417 (etter runde 1)
- Bokstav-klassifisering: ~360 spesifikke, ~175 legitimt gen (39 filer)

---

## GJENSTÅENDE OPPGAVER (prioritert)

### ~~P7. Dokumentklassifisering til bokstaver~~ ✅ FERDIG
30 docs reklassifisert i sesjon 35-36 (totalt ~117 med sesjon 29).
Gjenværende ~175 gen-docs er legitimt generelle etter manuell
substans-vurdering.

### P5. Kryssreferanse-kanter + rettsinstitutt-ekspansjon
Parse "jf. §"-refs fra lovtekst → nye kanter. Lag tabell over
rettsinstitutt-par (§12-7↔kap.17, §31-2↔§31-3↔§32-3).

### P6. Embedding-evaluering
Verifiser Channel 5 kvalitet for norsk jus. Lag 50-100 synonym-par,
mål cosine-similarity, dokumenter i research/.

### P8. Hyperkanter for sub-noder
Sub-noder er kun i paragraph_index, ikke i hyperedges.
0 hyperkanter refererer sub-noder — koblinger kun via paragraph_index.

### P9. Andre rettskilder
- Nye KDD-uttalelser 2024-2025 (~30-60 stk)
- Nye Sivilombudet 2024-2025 (~20-40 stk)
- Se `tasks/tagging-oppskrift.md` for frontmatter-skjelett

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
| tasks/gold-doc-deep-review.md | **NESTE OPPGAVE**: 55 kandidater for manuell vurdering |
| scripts/deep_gold_review.py | Multi-strategi deep search per benchmark case |
| scripts/batch_gold_review.py | Kompakt batch-review av gold doc-kandidater |
| scripts/verify_gold_docs.py | Verifiser at alle gold docs finnes i graf |
| tasks/tagging-oppskrift.md | Komplett tagging-oppskrift for alle 6 kildetyper |
| scripts/build_hypergraph.py | _BOKSTAV_CONFIGS + generalisert splitting |
| byggsok/hypergraph_query.py | Guidance-injeksjon, Eckhoff-diversitet |
| byggsok/classifier.py | _load_guidance_text(), _load_arealformaal() |
| data/*_bokstav_mapping.yaml | 39 mapping-filer for dok->bokstav |
| research/retrieval-gap-analyse.md | Eksperiment-logg for retrieval-kvalitet |

## Lessons learned (sesjon 35-37)

15. **Substans-vurdering > keyword-matching for bokstav-klassifisering.**
    Mange dokumenter nevner begreper fra spesifikke bokstaver (f.eks.
    "garasje" i en uttalelse om midlertidige tiltak) uten at dokumentet
    handler om den bokstaven. Bare dokumenter som substansielt drøfter
    temaet i bokstaven skal klassifiseres dit.

16. **De fleste gen-docs er legitimt generelle.** Av ~215 gen-docs i
    batchene var kun ~30 feilklassifisert. Resten var forarbeider,
    rundskriv, DiBK-intro, og sivilombudet-saker om overordnede
    prinsipper (dispensasjon, saksbehandling, klagebehandling) som
    korrekt hører til parent-paragrafen, ikke en spesifikk bokstav.

17. **Parallelle subagenter for dokumentlesing fungerer godt.** Å sende
    5-10 dokumenter til en Explore-subagent for substans-vurdering
    gir god kvalitet og holder hovedkonteksten ren.

18. **Generelle proposisjoner er ikke gode gold docs.** Ot.prp. 45, 32,
    Prop. 99 L, 110 L, 122 L etc. dukker opp som kandidater for nesten
    alle cases fordi de dekker hele loven. De tester ikke om systemet
    finner SPESIFIKKE kilder. Kompilerte forarbeider per § er mye bedre.

19. **5-strategi deep search finner kandidater som standard broad miss.**
    `scripts/deep_gold_review.py` kombinerer broad, keyword-tekst,
    graf-traversering, eckhoff-scan og type-scan. Kandidater funnet av
    3+ strategier er sterke. Men manuell innholdsvurdering er ALLTID
    nødvendig — høy score ≠ relevant innhold.
```
