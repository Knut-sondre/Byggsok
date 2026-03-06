# Oppgave: Berik sivilombudet-uttalelser med korrekte lovhenvisninger

> **Branch:** Opprett ny branch fra `claude/claude-md-mlggpmni6yvbnv90-NmAkK`
> **Dato:** 2026-03-06
> **Forutsetning:** Berikelsen fra `claude/framework-application-timing-7zZum` er merget

## Kontekst

Hypergrafen har 259 sivilombudet-uttalelser. Av disse er **42 frakoblet** —
de har ingen kanter til lovparagrafer i hypergrafen. Rotårsaken er todelt:

1. **25 filer** har `law_sections` i frontmatter med **PBL-1985-referanser**
   (gammel lov med enkeltnummererte paragrafer som `pbl-7`, `pbl-70`, `pbl-93`)
   som ikke matcher gjeldende PBL-2008-format (`pbl-19-2`, `pbl-29-4`, `pbl-20-1`).
   `_kdd_law_section_to_node_id()` avviser disse korrekt siden de ikke finnes
   i `pbl_struktur.yaml`.

2. **17 filer** mangler `law_sections`-feltet helt. Noen av disse gjelder
   generell forvaltningsrett (ikke direkte PBL-relevant), mens andre faktisk
   omhandler byggesaker men mangler kobling.

### PBL-1985 → PBL-2008 kartlegging

De gamle paragrafnumrene som forekommer i de 25 filene:

| PBL-1985 | Tema | PBL-2008 ekvivalent |
|----------|------|---------------------|
| § 7 | Dispensasjon | § 19-2 |
| § 14 | Kommuneplan | § 11-1 |
| § 20 | Reguleringsplan | § 12-1 |
| § 25 | Arealformål | § 12-5 |
| § 26 | Bebyggelsesplan | § 12-1 (delvis) |
| § 27-1 | Tilknytning vei | § 27-4 |
| § 27-2 | Tilknytning vann/avløp | § 27-1, § 27-2 |
| § 31 | Krav til eksisterende bygg | § 31-2 |
| § 33 | Gebyr | § 33-1 |
| § 63 | Deling av eiendom | § 26-1 |
| § 66 | Vei og avløp | § 27-1, § 27-4 |
| § 67 | Opparbeidelsesplikt | § 18-1 |
| § 70 | Avstandskrav/plassering | § 29-4 |
| § 74 | Estetikk/utforming | § 29-2 |
| § 84 | Mindre tiltak | § 20-5 |
| § 87 | Eksisterende bygg | § 31-2 |
| § 88 | Vedlikehold | § 31-3 |
| § 93 | Søknadsplikt | § 20-1 |
| § 94 | Søknadsbehandling | § 21-4 |
| § 95 | Ferdigattest | § 21-10 |
| § 96 | Bruksendringstillatelse | § 20-1 d) |
| § 109 | Refusjon | § 18-6 |

> **NB:** Kartleggingen er ikke 1:1 — noen gamle paragrafer dekker bredere/smalere
> enn de nye. Valider mot faktisk innhold i uttalelsen.

### Filer uten `law_sections`

Disse 17 filene mangler feltet helt:

```
data/tolkningsuttalelser/sivilombudet/dispensasjon/somb-2008-1286.md
data/tolkningsuttalelser/sivilombudet/dispensasjon/somb-2010-2378.md
data/tolkningsuttalelser/sivilombudet/diverse/somb-2006-1103.md
data/tolkningsuttalelser/sivilombudet/diverse/somb-2006-1671.md
data/tolkningsuttalelser/sivilombudet/diverse/somb-2006-1940.md
data/tolkningsuttalelser/sivilombudet/diverse/somb-2009-2019.md
data/tolkningsuttalelser/sivilombudet/diverse/somb-2012-1248.md
data/tolkningsuttalelser/sivilombudet/diverse/somb-2013-2778.md
data/tolkningsuttalelser/sivilombudet/diverse/somb-2014-2630.md
data/tolkningsuttalelser/sivilombudet/diverse/somb-2019-3649.md
data/tolkningsuttalelser/sivilombudet/diverse/somb-2020-1050.md
data/tolkningsuttalelser/sivilombudet/gebyr/somb-2012-2823.md
data/tolkningsuttalelser/sivilombudet/nabovarsling/somb-2012-1032.md
data/tolkningsuttalelser/sivilombudet/reguleringsplan/somb-2010-2035.md
data/tolkningsuttalelser/sivilombudet/reguleringsplan/somb-2011-2480.md
data/tolkningsuttalelser/sivilombudet/saksbehandling/somb-2015-2625.md
data/tolkningsuttalelser/sivilombudet/tilsyn/somb-2013-3099.md
```

## Oppgave

### 1. Opprett PBL-1985 → PBL-2008 mapping-tabell

Opprett en mapping i `scripts/build_hypergraph.py`:

```python
PBL_1985_TO_2008 = {
    "7": "19-2",
    "14": "11-1",
    "20": "12-1",
    "25": "12-5",
    "26": "12-1",
    "27-1": "27-4",
    "27-2": "27-1",
    "31": "31-2",
    "33": "33-1",
    "63": "26-1",
    "66": "27-1",
    "67": "18-1",
    "70": "29-4",
    "74": "29-2",
    "84": "20-5",
    "87": "31-2",
    "88": "31-3",
    "93": "20-1",
    "94": "21-4",
    "95": "21-10",
    "96": "20-1",
    "109": "18-6",
}
```

### 2. Utvid `_kdd_law_section_to_node_id()` med PBL-1985-støtte

Endre funksjonen slik at den prøver PBL-1985-mapping som fallback:

```python
def _kdd_law_section_to_node_id(raw: str) -> str | None:
    # ... eksisterende logikk ...

    # Fallback: PBL-1985 single-number format
    if law == "pbl" and not is_valid_section(node_id):
        old_num = sec  # e.g. "7", "70", "93"
        new_sec = PBL_1985_TO_2008.get(old_num)
        if new_sec:
            mapped_id = f"lov:pbl§{new_sec}"
            if is_valid_section(mapped_id):
                return mapped_id
    return None
```

### 3. Berik de 17 filene uten `law_sections`

For hver av de 17 filene:

1. Les `title`, `summary`, `question_summary`, `conclusion_summary`
2. Identifiser relevante PBL/SAK10/TEK17-paragrafer basert på innhold
3. Legg til `law_sections`-felt i frontmatter
4. Noen kan være irrelevante for byggesak — marker disse med `law_sections: []`

**Fremgangsmåte:** Les innholdet i hvert dokument og bruk konteksten
(temamappe, tittel, sammendrag) for å finne riktige paragrafhenvisninger.

Eksempel fra `somb-2008-1286.md` (i `dispensasjon/`-mappen):
- Sannsynligvis gjelder PBL § 19-2 (dispensasjon)
- Les og verifiser manuelt

### 4. Opprett analyseskript for verifisering

Opprett `scripts/analyze_sivilombudet_refs.py`:

```python
"""Analyser sivilombudet-filer for lovhenvisninger og dekningsgrad."""

# Les alle 259 sivilombudet-filer
# Identifiser:
#   - Filer uten law_sections
#   - Filer med PBL-1985-referanser (og foreslå PBL-2008-mapping)
#   - Filer der body-tekst nevner §§ som ikke er i law_sections
#   - Dekningsgrad: % filer koblet til minst én lovparagraf
# Print rapport
```

### 5. Regenerer hypergraph.json og verifiser

- Kjør `python3 scripts/build_hypergraph.py`
- Kjør `python3 scripts/diagnose_hypergraph.py`
- Verifiser at antall frakoblede sivilombudet-dokumenter er redusert

## Leveranser

1. **Oppdater** `scripts/build_hypergraph.py`:
   - Ny `PBL_1985_TO_2008` mapping-dict
   - Utvid `_kdd_law_section_to_node_id()` med fallback
2. **Oppdater** 17 sivilombudet-filer med `law_sections`
3. **Opprett** `scripts/analyze_sivilombudet_refs.py`
4. **Regenerer** `hypergraph.json`
5. **Kjør** `scripts/diagnose_hypergraph.py` for å måle effekt

## Kvalitetskrav

- PBL-1985-mapping skal være verifisert mot lovens innholdsfortegnelse
- Ikke legg til spekulative koblinger — bare der innholdet klart omhandler paragrafen
- De 17 filene uten `law_sections` skal gjennomgås individuelt
- Analyseskriptet skal være gjenkjørbart (lesende, ingen sideeffekter)
- Følg eksisterende kodekonvensjoner (norsk output, engelsk kode)

## Forventet effekt

| Metrikk | Nå | Mål |
|---------|-----|-----|
| Frakoblede sivilombudet-doc | 42 | <10 |
| Sivilombudet med lovkobling | 217 (84%) | 250+ (96%) |
| PBL-1985-referanser løst | 0 | 25 |
| Filer uten law_sections | 17 | 0 |
