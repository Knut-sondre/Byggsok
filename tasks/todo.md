# Systematisk berikelse av hypergrafen

> Oppgave: Koble alle paragrafer til temaer, begreper og dokumenter
> Branch: `claude/framework-application-timing-7zZum`
> Dato: 2026-03-06

## Implementeringsplan

- [x] Legg til THEME_REGEX (34 mønstre) for alle aktive temaer
- [x] Legg til RE_SECTION_RANGE og RE_JF_REF for kryssreferanser
- [x] Implementer `_extract_section_refs()` — §-referanser fra lovtekst
- [x] Implementer `enrich_sections_from_fulltext()` — tema/begrep-tagging + xref-kanter
- [x] Implementer `propagate_chapter_themes()` — kapittel→paragraf tema-arv
- [x] Legg til CROSS_LAW_PBL_SAK10 (15 koblinger) + `enrich_cross_law_refs_pbl_sak10()`
- [x] Utvid CROSS_LAW_SAK10_TEK17 med 8 nye koblinger (totalt 18)
- [x] Integrer alle nye funksjoner i `build_hypergraph()`
- [x] Oppdater `hypergraph_query.py` — merge detected_themes/concepts med edge-baserte
- [x] Fiks `diagnose_hypergraph.py` — robust import av v3.1-spesifikke symboler
- [x] Kjør build + diagnose — verifiser resultater
- [x] Commit + push
- [x] Oppdater CLAUDE.md med nye nøkkeltall
- [ ] Opprett PR

## Resultater

| Metrikk | Før | Etter |
|---------|-----|-------|
| Hyperkanter | 781 | 927 (+146) |
| Tema-tags på noder | 0 | 542 |
| Begrep-tags på noder | 0 | 657 |
| Paragrafer med temaer | 53.6% | 66.5% |
| TEK17 tema-dekning | 27% | 45.1% |
| PBL isolerte | 25.8% | 20.2% |
| SAK10 isolerte | 57.7% | 49.0% |

---

# Smart innholdsekstraksjon for spørsmålsoppslag

> Oppgave: Forbedre tier-basert innholdslevering for `resolve_question_with_feedback()`
> Branch: `claude/implement-todo-item-Pp54b`
> Dato: 2026-03-08

## Bakgrunn

Tier-systemet leverer innhold i tre nivåer: Tier 1 (full, 8k), Tier 2 (snippet, 3k),
Tier 3 (metadata). Analyse viste at konklusjoner ble kuttet (11% dekning på avkuttede
dokumenter) og Tier 3 ga null innhold.

## Implementeringsplan

- [x] Smart Tier 1: head + konklusjonsbevisst tail (8k budsjett)
- [x] Query-aware Tier 3: passasjeekstraksjon rundt §-referanser
- [x] Keyword-fallback for Tier 3 passasjer (§ + søkeord)
- [x] Konklusjonsbevisst Tier 2 (`_smart_tier2`, 3k budsjett)
- [x] Realistisk spørsmålstest (10 byggesaksspørsmål)
- [x] Analyseskript med old-vs-new sammenligning

## Resultater

### Tier 1: Konklusjonsdekning (avkuttede dokumenter >8k)

| Metrikk | Gammel (head-only) | Ny (head+konklusjon) |
|---------|-------------------|---------------------|
| Konklusjonsdekning | 11.1% | **83.3%** |
| §-referansedekning | 62.2% | 63.7% |
| Juridisk term-dekning | 86.3% | 84.4% |

### Tier 3: Passasjeekstraksjon (realistiske spørsmål)

| Metrikk | Kun §-treff | § + keywords |
|---------|-------------|--------------|
| Docs med passasjer | 88% (44/50) | **92% (46/50)** |
| Topic-dekning (med passasjer) | 34.7% | **37.9%** |
| Topic-dekning (totalt) | 30.5% | **34.8%** |

### Tier 2: Konklusjonsbevisst snippet

Oppgradert fra blind head/tail til `_smart_tier2()` med konklusjonsmarkør-
deteksjon ved query-time. Faller tilbake til pre-bygd snippet.

### Per-spørsmål topic-dekning (alle tiers, gjennomsnitt)

| Spørsmål | Dekning |
|----------|---------|
| Avstandskrav nabogrense | 90% |
| Dispensasjon reguleringsplan | 78% |
| Riving ulovlig tilbygg | 62% |
| Strandsone-bygging | 57% |
| Ferdigattest | 51% |
| Garasje søknadsfritt | 48% |
| Midlertidig brukstillatelse | 40% |
| Bruksendring kontor→bolig | 33% |
| Ansvarlig søker bod | 25% |
| Universell utforming | 7% |

## Mulige videre forbedringer

- [ ] Build-time konklusjonsekstraksjon — lagre `conclusion`-felt per node
- [ ] Dynamisk tier-allokering basert på score-gap
- [ ] Per-§ annotering ved build-time
