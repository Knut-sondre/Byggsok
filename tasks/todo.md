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
