# Oppgave: Utvid CROSS_LAW-mappinger basert på systematisk analyse

> **Branch:** Opprett ny branch fra `claude/claude-md-mlggpmni6yvbnv90-NmAkK`
> **Dato:** 2026-03-06
> **Forutsetning:** Berikelsen fra `claude/framework-application-timing-7zZum` er merget

## Kontekst

Hypergrafen har nå 927 hyperkanter. `build_hypergraph.py` har tre krysslov-
mappinger som legger til strukturelle koblinger mellom lover:

1. **CROSS_LAW_SAK10_TEK17** (18 par) — SAK10 prosedyre → TEK17 teknisk krav
2. **CROSS_LAW_PBL_SAK10** (15 par) — PBL hjemmel → SAK10 utfylling
3. **CROSS_LAW_TEK17_SAK10** (auto-generert revers)

Disse mappingene er håndlagde og ufullstendige. Bare 18 av 104 SAK10-paragrafer
har eksplisitte TEK17-koblinger, og bare 15 PBL-paragrafer har SAK10-koblinger.

## Oppgave

Utvid alle tre CROSS_LAW-mappinger systematisk ved å:

### 1. Analyser lovtekstene for kryssreferanser

Lovtekstene i `data/lovdata_cache/` inneholder eksplisitte referanser mellom
lover. Les disse systematisk:

```python
# Eksempel: SAK10 § 5-4 nevner "byggteknisk forskrift (TEK17) § 9-4"
# → sak10§5-4 bør kobles til tek17§9-4
```

**Fremgangsmåte:**
- Les alle `full_text` fra `data/lovdata_cache/sak10_sections.json`
- Ekstraher TEK17-referanser (bruker RE_TEK fra build_hypergraph.py)
- Sammenlign med eksisterende CROSS_LAW_SAK10_TEK17
- Legg til manglende koblinger

Gjenta for:
- `sak10_sections.json` → TEK17-referanser (SAK10→TEK17)
- `tek17_sections.json` → SAK10-referanser (TEK17→SAK10)
- `pbl_sections.json` → SAK10-referanser (PBL→SAK10)
- `pbl_sections.json` → TEK17-referanser (PBL→TEK17 — dette mangler helt!)
- `sak10_sections.json` → PBL-referanser (SAK10→PBL)

### 2. Analyser forskriftshjemmel-koblinger

SAK10 og TEK17 har hjemmel i PBL. Mange SAK10-paragrafer sier "med hjemmel
i pbl § X-Y". Disse bør kobles strukturelt.

Les `data/forskrift/` Markdown-filene for hjemmelreferanser i frontmatter.

### 3. Analyser eksisterende krysslov-kanter i hypergrafen

520 hyperkanter krysser allerede lovgrenser (391 PBL+SAK10, 106 alle tre,
20 PBL+TEK17, 3 SAK10+TEK17). Analyser hvilke paragraf-par som opptrer
sammen i disse kantene — de som forekommer i 3+ kanter bør legges til
CROSS_LAW-mappingene som strukturelle koblinger.

### 4. Opprett ny PBL↔TEK17 mapping

Det finnes ingen direkte PBL↔TEK17 mapping. PBL har flere paragrafer som
refererer direkte til tekniske krav (f.eks. pbl § 29-5 "Tekniske krav",
pbl § 29-7 "Krav til produkter til byggverk"). Opprett CROSS_LAW_PBL_TEK17.

## Leveranser

1. **Oppdater** `scripts/build_hypergraph.py`:
   - Utvid `CROSS_LAW_SAK10_TEK17` med nye par
   - Utvid `CROSS_LAW_PBL_SAK10` med nye par
   - Ny `CROSS_LAW_PBL_TEK17` mapping + reverse
   - Utvid `enrich_cross_law_refs()` til å bruke PBL↔TEK17

2. **Opprett analyseskript** `scripts/analyze_crosslaw_refs.py`:
   - Leser lovdata_cache og ekstraherer alle krysslov-referanser
   - Sammenligner med eksisterende mappinger
   - Printer foreslåtte nye koblinger for manuell verifisering
   - Kjøres som: `python3 scripts/analyze_crosslaw_refs.py`

3. **Regenerer** `hypergraph.json`

4. **Kjør** `scripts/diagnose_hypergraph.py` for å måle effekt

## Kvalitetskrav

- Alle nye koblinger skal være verifiserbare fra lovtekst
- Ikke legg til spekulative koblinger — bare der lovteksten eksplisitt nevner den andre loven
- Analyser-skriptet skal være gjenkjørbart (lesende, ingen sideeffekter)
- Bruk `is_valid_section()` for å validere alle paragrafnumre
- Følg eksisterende kodekonvensjoner (norsk output, engelsk kode)

## Forventet effekt

| Metrikk | Nå | Mål |
|---------|-----|-----|
| SAK10↔TEK17 manuelle koblinger | 18 | 30-40 |
| PBL↔SAK10 koblinger | 15 | 30-40 |
| PBL↔TEK17 koblinger | 0 | 10-20 |
| Isolerte paragrafer | 194 | <180 |
