# PBL to KDD Converter - Bruksveiledning

## Oversikt

Scriptet `convert_pbl_to_kdd.py` konverterer alle PBL tolkningsuttalelser (~300 filer) fra det enkle markdown-formatet i `tolkningsuttalelser/pbl/` til det strukturerte KDD-formatet med YAML frontmatter i `data/tolkningsuttalelser/kdd/`.

## Hva scriptet gjør

1. **Leser tema-mapping** fra `generate_index.py` (370 tema-mappinger)
2. **For hver PBL-fil**:
   - Leser tittel, kilde-URL, referanse fra header
   - Leser hele brødteksten
   - Kaller Claude API (Sonnet 3.5) for å generere:
     - `summary`: 1-3 setning oppsummering
     - `question_summary`: Spørsmålet som tas stilling til
     - `conclusion_summary`: Departementets konklusjon
   - Lagrer som YAML frontmatter + markdown til `data/tolkningsuttalelser/kdd/{tema}/{år}-{referanse}.md`

## Forutsetninger

### Krav

- Python 3.7+
- anthropic >= 0.7.0
- pyyaml >= 6.0

```bash
pip install anthropic pyyaml
```

### API-nøkkel

Du må ha en gyldig Claude API-nøkkel fra Anthropic:

```bash
export ANTHROPIC_API_KEY='sk-ant-...'
```

## Kjøring

### Test med første 10 filer (anbefalt først)

```bash
cd /home/user/Byggsok
python3 convert_pbl_to_kdd.py --limit 10
```

### Full konvertering av alle filer

```bash
cd /home/user/Byggsok
python3 convert_pbl_to_kdd.py
```

### Forventet kjøretime

- **10 filer**: ~2-3 minutter
- **50 filer**: ~10-15 minutter
- **100 filer**: ~20-30 minutter
- **300 filer**: ~60-90 minutter (med rate limiting)

## Output-struktur

Hver konvertert fil lagres som:
```
data/tolkningsuttalelser/kdd/{tema}/{år}-{referanse}.md
```

Eksempel:
- Fil: `tolkningsuttalelser/pbl/10_2102-3.md`
- Output: `data/tolkningsuttalelser/kdd/avstand-spesialtiltak/2010-10_2102-3.md`

## Eksempel på output

```yaml
---
id: kdd-2010-10_2102-3
type: tolkningsuttalelse
title: § 31-2 - Om tiltak på eksisterende bebyggelse
short_title: Om tiltak på eksisterende bebyggelse
summary: >
  KDD klargjør hvilke materielle/tekniske krav i bygningslovgivningen som gjelder
  ved bruksendring og arbeid på eksisterende byggverk.
topics:
- avstand-spesialtiltak
source_url: https://www.regjeringen.no/no/dokumenter/-31-2-forste-ledd-forste-punktum/id656927/
source_name: KDD
date: 2010
last_verified: "2026-02-23"
status: gjeldende
issuer: KDD
case_reference: 10/2102-3
question_summary: >
  Hvilke materielle og tekniske krav i bygningslovgivningen gjelder ved bruksendring
  og arbeid på eksisterende byggverk?
conclusion_summary: >
  Kravene gjelder kun for søknadspliktige tiltak etter PBL § 20-1.
law_sections: []
related: []
---

[Original brødtekst fortsetter her...]
```

## Tema-fordeling

Det er 26 ulike temaer som filene grupperes etter. De 15 største kategoriene er:

| Tema | Antall filer |
|------|-------------|
| saksbehandling | 40 |
| soknadsplikt | 32 |
| infrastruktur-tilknytning | 28 |
| ulovlighetsoppfoelging | 21 |
| avstand-hovedregel | 17 |
| bruksendring | 16 |
| avstand-spesialtiltak | 13 |
| bortfall-av-tillatelse | 13 |
| frittliggende-smaabygg | 13 |
| midlertidige-tiltak | 11 |
| fradeling | 11 |
| nabosamtykke-plassering | 11 |
| ansvarsrett | 10 |
| eksisterende-byggverk | 10 |
| unntak-soknadsplikt | 8 |

**Total**: ~370 filer fordelt på 26 temaer

## Feilhåndtering

Scriptet håndterer:
- **Filer ikke i THEME_MAP**: Hoppes over (ingen tema mapping)
- **API-feil**: Retry med eksponentiell backoff (maks 3 forsøk)
- **Rate limiting**: Automatisk venting
- **Dårlige API-respons**: Logging av warning

Alle errors/warnings logges i output-sammendraget.

## CLI-argumenter

```bash
python3 convert_pbl_to_kdd.py --limit 10
```

- `--limit N`: Begrens antall filer som prosesseres (for testing)

## Output fra scriptet

Etter kjøring vises:
- Progresjonsstatus for hver fil: `[X/Y] Converting filename -> theme/...`
- Sammendrag:
  - Antall konvertert/skipet/errors
  - Fordeling per tema
  - Eventuelle feil og warnings

## Eksempel-kjøring

```
======================================================================
PBL to KDD Converter
======================================================================

Found 300 PBL files to process
Theme map has 370 entries

[1/300] Converting 08_2303-11.md -> ulovlighetsoppfoelging/...
         ✓ Converted successfully
[2/300] Converting 10_2102-3.md -> avstand-spesialtiltak/...
         ✓ Converted successfully
[3/300] Converting 10_2664-2.md -> avstand-hovedregel/...
         ✓ Converted successfully
...

======================================================================
Conversion Summary
======================================================================

Successfully converted: 300
Skipped: 0
Errors: 0

Theme distribution:
  saksbehandling: 40
  soknadsplikt: 32
  infrastruktur-tilknytning: 28
  ...
```

## Tekniske detaljer

### Filformat for PBL-filer

```markdown
# § XX-X - Tittel

**Kilde:** https://www.regjeringen.no/no/dokumenter/.../
**Referanse:** YY/XXXX-X

---

[Brødtekst]
```

### Referanseformat

Referanser følger mønsteret: `YY/XXXX-N`
- `YY`: År (08-25 blir 2008-2025)
- `XXXX`: Løpenummer
- `N`: Versjonnummer

## Troubleshooting

### "ANTHROPIC_API_KEY environment variable not set!"

Sett API-nøkkelen:
```bash
export ANTHROPIC_API_KEY='sk-ant-...'
```

### Script finner ikke filer

Sjekk at du er i riktig mappe:
```bash
cd /home/user/Byggsok
```

### "Could not find THEME_MAP in generate_index.py"

Sjekk at `generate_index.py` eksisterer og har `THEME_MAP` definert.

### Rate limiting / API errors

Scriptet har built-in retry-logikk med eksponentiell backoff. Kjør på nytt om det blir stopp.

### Output-filer ikke opprettet

Sjekk at `data/tolkningsuttalelser/kdd/` eksisterer og er skrivbar:
```bash
mkdir -p /home/user/Byggsok/data/tolkningsuttalelser/kdd
```

## Neste steg

Etter konvertering kan du:

1. **Validere output**: Sjekk at alle filer ble opprettet i riktig struktur
   ```bash
   ls -la data/tolkningsuttalelser/kdd/*/
   ```
2. **Stemmekontroll**: Spot-check noen filer for kvalitet
   ```bash
   head -40 data/tolkningsuttalelser/kdd/avstand-spesialtiltak/2010-10_2102-3.md
   ```
3. **Tell konverterte filer**:
   ```bash
   find data/tolkningsuttalelser/kdd -name "*.md" | wc -l
   ```
4. **Indexering**: Kjør `generate_index.py` på nytt hvis du vil oppdatere indeksen
5. **Commit til git**: `git add data/tolkningsuttalelser/kdd/ && git commit -m "Convert PBL to KDD format"`

## Script-arkitektur

```python
PBLConverter class:
├── extract_theme_map()           # Leser THEME_MAP fra generate_index.py
├── extract_file_metadata()       # Henter tittel, kilde, referanse
├── extract_body_text()           # Henter brødteksten
├── extract_year_from_reference() # Parser året fra referanse
├── generate_summaries_with_claude() # Kaller Claude API
├── create_frontmatter()          # Bygger YAML frontmatter
└── convert_file()                # Konverterer en enkelt fil
```

## Ytelsestips

- Første kjøring tar lengst tid (oppvarmning av API)
- Alle filer cachetes ikke - hver kjøring er uavhengig
- Scriptet bruker `claude-opus-4-6` modellen (beste balanse mellom hastighet og kvalitet)
- Rate limiting er satt til 0.5 sekunder mellom filer

---

Laget: 2026-02-23
Siste oppdatering: 2026-02-23
