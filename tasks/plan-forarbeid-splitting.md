# Plan: Oppsplitting av forarbeider til §-nivå

> **Status**: Planlagt
> **Pilot**: Ot.prp. nr. 32 (2007-2008) — plandelen
> **Kildefiler**: `data/incoming/Ot.prp. nr. 32 (2007-2008).txt` + `.pdf`
> **Mål**: Splitt monolittiske forarbeid-filer til per-§-filer for presis grafkobling og bedre retrieval

## Bakgrunn

### Problemet

Forarbeider ligger som monolittiske filer (opptil 1351 linjer, 80+ §§ per fil).
Dette gir:
1. **Upresise grafkanter** — én node koblet til 80+ §§ via én hyperkant
2. **Dårlig retrieval** — `resolve_question_broad()` returnerer hele proposisjonen (~30k tegn) når brukeren trengte drøftelsen av én § (~1500 tegn)
3. **Støy i rangering** — nesten ethvert planspørsmål treffer Ot.prp. 32 via graftraversering

### Designvalg

- **Fil-splitting** (ikke programmatisk splitting i kode) — gir kuratert metadata per §
- **Minimal frontmatter** for korte filer (<6000 tegn brødtekst)
- **Utvidet frontmatter** (summary + conclusions) for lange filer (≥6000 tegn)
- **Fellesdel** (`_felles.md`) beholder overordnet bakgrunn, arves av §-filer

## Kildefiler: Ot.prp. 32 (2007-2008)

### Tilgjengelige filer

| Fil | Format | Størrelse |
|-----|--------|-----------|
| `data/incoming/Ot.prp. nr. 32 (2007-2008).txt` | Txt (PDF-konvertert) | 1.4 MB, 31k linjer |
| `data/incoming/Ot.prp. nr. 32 (2007-2008).pdf` | PDF (original) | 2 MB |

### Eksisterende sammendrag (skal erstattes)

| Fil | Dekning |
|-----|---------|
| `data/forarbeider/ot-prp-32-2007-2008-plandelen.md` | Plandelen kap. 1-18 (~80 §§, 1351 linjer) |
| `data/forarbeider/ot-prp-32-2007-2008-dispensasjon.md` | Dispensasjon kap. 19 (4 §§, 386 linjer) |

### Txt-filens struktur

Proposisjonen har følgende hovedstruktur:

| Kapittel | Linjer (ca.) | Innhold | Splitt til |
|----------|-------------|---------|-----------|
| Kap. 1 | 1-1300 | Innledning og sammendrag | `_felles.md` |
| Kap. 2 | 1300-2500 | Bakgrunn for lovarbeidet | `_felles.md` |
| Kap. 3 | 2500-3700 | Hovedproblemstillinger | `_felles.md` |
| Kap. 4 | 3700-4500 | Utenlandsk rett | `_felles.md` |
| **Kap. 5** | **4500-18160** | **Generelle merknader per kapittel** | **Per-kapittel-filer** |
| **Kap. 6** | **18165-26900** | **Spesialmerknader per §** | **Per-§-filer** |
| Kap. 7 | 26900-30981 | Økonomiske konsekvenser, lovtekst | `_felles.md` (appendiks) |

### Splittepunkter i txt-filen

**Kap. 6 (spesialmerknader)** har konsistente overskrifter — perfekte splittepunkter:
```
Merknader til § 1-1 Lovens formål                        (linje 18169)
Merknader til § 1-2 Lovens virkeområde                   (linje 18388)
Merknader til § 1-3 Tiltak som er unntatt fra loven      (linje 18446)
...
Merknader til § 19-2 Dispensasjonsvedtaket               (linje 26220)
Merknader til § 19-3 Midlertidig dispensasjon             (linje 26395)
Merknader til § 19-4 Dispensasjonsmyndigheten             (linje 26404)
```

Regex: `^Merknader? til § \d+-\d+` — treffer ~80 §-merknader.

**Kap. 5 (generelle merknader)** har kapittelbaserte overskrifter:
```
5.1 Plan- og bygningslovens alminnelige del               (linje 4633)
5.2 Innledende bestemmelser                               (linje ~5200)
...
5.7 Diverse bestemmelser                                  (linje ~17500)
```

Disse inneholder "Gjeldende rett", "Planlovutvalgets forslag", "Høringsinstansenes syn"
og "Departementets vurdering" per lovkapittel. Verdifull kontekst, men på kapittelnivå.

### Txt-kvalitet og opprydding

Txt-filen er konvertert fra PDF og har disse artefaktene:
- **Kolonne-linjebrytinger**: setninger delt midt i ord med `­` (soft hyphen)
- **Sidetall-innslag**: `170 Ot.prp. nr. 32 2007–2008` spredt i teksten
- **Ingen markdown**: flat tekst uten overskriftshierarki
- **Tabeller**: flate, men lite relevante for §-merknader

Opprydding kan gjøres programmatisk (regex for å fjerne sidetall, sammenføye linjer).

## Steg-for-steg plan

### Steg 0: Forstå eksisterende kode

Les disse for å forstå touch points i build-systemet:

| Fil | Linje | Hva |
|-----|-------|-----|
| `scripts/build_hypergraph.py` | 1203-1355 | `process_data_tree()` — scanner `data/forarbeider/` rekursivt med `rglob("*.md")` |
| `scripts/build_hypergraph.py` | 1166-1199 | `_resolve_related_to_section_ids()` — konverterer `pbl-19-2` til `lov:pbl§19-2` |
| `scripts/build_hypergraph.py` | 1112-1163 | `_extract_document_section_refs()` — parser §-refs fra brødtekst |
| `scripts/build_hypergraph.py` | 1266-1267 | `relation = "forarbeid-til"` |
| `scripts/build_hypergraph.py` | 1296-1300 | Forarbeid-spesifikke felter: `document_type`, `parliament_session` |
| `scripts/build_hypergraph.py` | 703-768 | `KDD_TOPIC_TO_THEME` — gyldige topic-verdier |

**Nøkkelinnsikt:** `rglob("*.md")` betyr at filer i undermapper
(f.eks. `data/forarbeider/ot-prp-32-2007-2008/pbl-1-1.md`) oppdages automatisk.
**Ingen endring i directory-scanning er nødvendig.**

### Steg 1: Definer schema

#### 1a. Fellesdel (`_felles.md`)

```yaml
---
id: ot-prp-32-2007-2008-plandelen
type: forarbeid
subtype: fellesdel
title: >
  Ot.prp. nr. 32 (2007-2008) — Plandelen: Bakgrunn og overordnede vurderinger
short_title: Ot.prp. 32 (2007-2008) plandelen
document_type: ot-prp
parliament_session: 2007-2008
summary: >
  Hovedproposisjonen for plandelen av plan- og bygningsloven av 2008.
  Dekker kap. 1-18: fellesbestemmelser, planlegging, medvirkning,
  regional og kommunal planlegging, konsekvensutredninger.
chapters:
  - pbl-kap1
  - pbl-kap3
  - pbl-kap5
  - pbl-kap10
  - pbl-kap11
  - pbl-kap12
  - pbl-kap13
  - pbl-kap14
topics:
  - kommuneplan
  - reguleringsplan
  - strandsone
  - medvirkning
  - planprosess
related:
  - ot-prp-45-2007-2008
source_url: 'https://www.regjeringen.no/no/dokumenter/otprp-nr-32-2007-2008-/id501490/'
source_name: Regjeringen
date: '2008-02-29'
status: gjeldende
---
```

**Innhold:** Kap. 1-4 (bakgrunn, problemstillinger) + kap. 7 (økonomi).
Eventuelt også kap. 5-innledninger som gir kontekst per lovkapittel.

#### 1b. Kort paragrafmerknad (<6000 tegn)

```yaml
---
id: ot-prp-32-2007-2008-pbl-1-1
type: forarbeid
subtype: paragrafmerknad
parent_proposition: ot-prp-32-2007-2008-plandelen
law_sections:
  - pbl-1-1
cross_references:
  - pbl-3-1
topics:
  - planprosess
---
```

#### 1c. Lang paragrafmerknad (≥6000 tegn)

Legg til `summary` og `conclusions`:

```yaml
---
id: ot-prp-32-2007-2008-pbl-19-2
type: forarbeid
subtype: paragrafmerknad
parent_proposition: ot-prp-32-2007-2008-plandelen
law_sections:
  - pbl-19-2
cross_references:
  - pbl-19-1
  - pbl-1-1
  - pbl-1-8
topics:
  - dispensasjon
summary: >
  Departementets merknader til dispensasjonsvedtaket. Erstatter «særlige grunner»
  med kvalifisert interesseovervekt. Kumulative vilkår.
conclusions:
  - >
    Terskelen heves fra alminnelig til kvalifisert interesseovervekt:
    fordelene må være «klart» større enn ulempene.
---
```

### Steg 2: Parse og splitt Ot.prp. 32

#### 2a. Ekstraher tekst fra PDF

```bash
pdftotext -layout proposisjon.pdf raw.txt
```

Bruk ALLTID `-layout` for å bevare kolonnestruktur.

#### 2b. LLM lager splitte-plan (anbefalt)

> **Oppdatert etter pilot (2026-03-22):** Bruk LLM kun for metadata,
> ikke for tekstekstraksjon. Se `data/incoming/SPLITTING_PROMPT.md`.

Send hele merknadkapitlet i én sending til LLM med prompten i
`data/incoming/SPLITTING_PROMPT.md` (typisk 30-80 sider / <60k tokens).
Del kun opp ved 80+ sider. LLM returnerer JSON med:
- `section_id`, `title`, `start_marker`, `law`
- `cross_references`, `topics`
- Eventuelle `_warning`-entries for to-kolonne-korrupsjon

Samle alle JSON-arrays til én fil: `split_plan.json`.

#### 2c. Script splitter teksten

```bash
python scripts/split_forarbeid.py split_plan.json raw.txt \
    data/forarbeider/{PROP_DIR}/ {PROPOSITION_ID}
```

Scriptet (`scripts/split_forarbeid.py`):
1. Finner `start_marker` i kildeteksten (eksakt → fuzzy fallback)
2. Klipper tekst mellom konsekutive markers (verbatim, ingen hallusinering)
3. Skriver .md-filer med frontmatter fra LLM-planen
4. Post-prosesserer: fjerner sidetall, dokumenttitler, whitespace
5. Rapporterer manglende markers, korte/lange seksjoner

**Fordeler over ren regex:** LLM håndterer to-linje overskrifter,
tagger topics/cross_references i én pass, og identifiserer
to-kolonne-soner. Teksten forblir verbatim fra kilden.

#### 2d. Forventet mappestruktur

```
data/forarbeider/ot-prp-32-2007-2008/
├── _felles.md                    # Kap. 1-4, overordnet bakgrunn
├── pbl-1-1.md                    # § 1-1 Lovens formål
├── pbl-1-2.md                    # § 1-2 Lovens virkeområde
├── pbl-1-3.md                    # § 1-3 Tiltak unntatt fra loven
├── pbl-1-4.md                    # § 1-4 Myndighetenes oppgaver
├── pbl-1-5.md                    # § 1-5 Virkninger av planer
├── pbl-1-6.md                    # § 1-6 Tiltak
├── pbl-1-7.md                    # § 1-7 Felles plan- og byggesak
├── pbl-1-8.md                    # § 1-8 Forbud langs sjø og vassdrag
├── pbl-1-9.md                    # § 1-9 Forvaltningsloven og klage
├── pbl-2-1.md                    # § 2-1 Kart og stedfestet info
├── pbl-2-2.md                    # § 2-2 Kommunalt planregister
├── pbl-3-1.md                    # § 3-1 Oppgaver og hensyn
├── ...                           # ~80 §-filer totalt
├── pbl-19-1.md                   # § 19-1 Søknad om dispensasjon
├── pbl-19-2.md                   # § 19-2 Dispensasjonsvedtaket
├── pbl-19-3.md                   # § 19-3 Midlertidig dispensasjon
├── pbl-19-4.md                   # § 19-4 Dispensasjonsmyndigheten
└── pbl-34-1.md                   # § 34-1 Overgangsbestemmelser
```

**Viktig:** §§ som drøftes samlet i teksten forblir i én fil.
Noen §-merknader er svært korte (2-3 setninger) — disse beholdes som
individuelle filer likevel, for presis grafkobling.

#### 2e. Kvalitetskontroll per fil

- [ ] Innholdet handler om §§ listet i `law_sections`
- [ ] `topics` matcher innholdet (bruk `KDD_TOPIC_TO_THEME` for gyldige verdier)
- [ ] `cross_references` inneholder kun §§ som faktisk nevnes i teksten
- [ ] Ingen innhold fra andre §§ har "lekket inn"
- [ ] Overskrift: `# § X-Y — Tittel`
- [ ] Sidetall og PDF-artefakter er fjernet
- [ ] Kolonne-linjebrytinger er sammenføyd
- [ ] Kort fil (<6000 tegn) har ikke summary/conclusions
- [ ] Lang fil (≥6000 tegn) har summary og conclusions

#### 2f. Hva skjer med dispensasjonsfilen?

`ot-prp-32-2007-2008-dispensasjon.md` (386 linjer) dekker §§ 19-1 til 19-4.
Denne er allerede et AI-sammendrag med kuraterte conclusions.

**Valg:**
- **A)** Erstatt med §-filer fra txt-originalen (rikere innhold, men rå tekst)
- **B)** Behold dispensasjonsfilen som den er, og splitt den til 4 filer
- **C)** Bruk txt-originalen for §-filene, men berik med conclusions fra sammendraget

Anbefaling: **C** — vi får originalens dybde + sammendragets kuraterte konklusjoner.

### Steg 3: Tilpass build_hypergraph.py

Minimale endringer — eksisterende kode håndterer det meste.

#### 3a. Arv av metadata fra parent_proposition

```python
# To-pass: først samle fellesdel-metadata, deretter prosesser §-filer
if fm.get("subtype") == "paragrafmerknad":
    parent_id = fm.get("parent_proposition", "")
    if parent_id and parent_id in parent_metadata_cache:
        parent = parent_metadata_cache[parent_id]
        for field in ("source_url", "date", "document_type", "parliament_session"):
            if not fm.get(field):
                fm[field] = parent.get(field, "")
```

#### 3b. Generer tittel programmatisk

```python
if not title and fm.get("parent_proposition") and fm.get("law_sections"):
    parent_title = parent_metadata_cache.get(
        fm["parent_proposition"], {}
    ).get("short_title", "")
    sections = fm["law_sections"]
    section_str = ", ".join(f"§ {s.split('-', 1)[1]}" for s in sections)
    title = f"{parent_title} — {section_str}"
```

#### 3c. Fellesdel med `chapters`

```python
law_section_refs = fm.get("law_sections", []) or []
chapter_refs = fm.get("chapters", []) or []  # NY
all_refs = list(law_section_refs) + list(chapter_refs) + [...]
```

### Steg 4: Bygg og verifiser

```bash
# 1. Rebuild
python scripts/build_hypergraph.py

# 2. Sjekk noder
python -c "
import json
with open('hypergraph.json') as f:
    hg = json.load(f)
nodes = [n for n in hg['nodes'] if 'ot-prp-32' in n['id']]
print(f'Noder: {len(nodes)}')
for n in sorted(nodes, key=lambda x: x['id']):
    print(f'  {n[\"id\"]} ({n[\"type\"]})')
"

# 3. Sjekk kanter (bør være 1-3 §§ per node, ikke 80)
python -c "
import json
with open('hypergraph.json') as f:
    hg = json.load(f)
for he in hg['hyperedges']:
    if 'ot-prp-32' in he['id']:
        secs = [s['id'] for s in he.get('sections', [])]
        print(f'{he[\"id\"]}: {len(secs)} §§')
"

# 4. Diagnose + benchmark
python scripts/diagnose_hypergraph.py
python tests/test_broad_benchmark.py
```

**Forventet resultat:**
- ~80 noder istedenfor 2 (plandelen + dispensasjon)
- Hver node koblet til 1-3 §§
- Eckhoff-dybde ≥3.24 (bør øke — flere §§ får presis forarbeid-kobling)
- Recall ≥72% (broad), ≥80% (ranked)

### Steg 5: Håndter gamle filer

Slett de monolittiske filene etter verifisering:
- `data/forarbeider/ot-prp-32-2007-2008-plandelen.md`
- `data/forarbeider/ot-prp-32-2007-2008-dispensasjon.md`

Git-historikk bevarer innholdet.

### Steg 6: Oppdater _index.yaml

```yaml
documents:
  - id: ot-prp-32-2007-2008
    title: "Ot.prp. nr. 32 (2007-2008) — Plandelen (kap. 1-19)"
    directory: ot-prp-32-2007-2008/
    status: ferdig
    format: split
    covers:
      - pbl-kap1
      - pbl-kap3
      - pbl-kap5
      - pbl-kap10
      - pbl-kap11
      - pbl-kap12
      - pbl-kap13
      - pbl-kap14
      - pbl-kap19
    topics:
      - kommuneplan
      - reguleringsplan
      - dispensasjon
      - strandsone
      - medvirkning
```

## Teststrategi

### Test 1: Splitting-kvalitet (manuell)

For et utvalg §-filer (minst 5):
1. Sammenlign med PDF — er innholdet komplett?
2. Er `topics` og `cross_references` korrekte?
3. Er sidetall og artefakter fjernet?

### Test 2: Hypergraf-integritet

```bash
python scripts/build_hypergraph.py && python scripts/diagnose_hypergraph.py
```

Før/etter:
- Antall noder (bør øke med ~78)
- Eckhoff-dybde (bør øke)
- Orphaned §§ (bør ikke øke)

### Test 3: Retrieval

```bash
python tests/test_broad_benchmark.py
```

### Test 4: Spørsmålstest

1. "Hva er vilkårene for dispensasjon?" → bør treffe § 19-2-filen, ikke hele proposisjonen
2. "Hva er strandsoneforbudet?" → bør treffe § 1-8-filen
3. "Hva er kravene til reguleringsplan?" → bør treffe §§ 12-x-filer

## Skalering etter pilot

| Proposisjon | §§ | Prioritet | Kilde |
|------------|-----|----------|-------|
| **ot-prp-45-2007-2008** | ~70 | Høy | Trenger txt/pdf |
| prop-99-l-2013-2014 | ~30 | Høy | Eksisterende md |
| prop-169-l-2020-2021 | ~10 | Middels | Eksisterende md |
| prop-64-l-2020-2021 | ~5 | Middels | Eksisterende md |
| prop-110-l-2016-2017 | ~15 | Middels | Eksisterende md |
| prop-122-l-2009-2010 | ~20 | Lav | Eksisterende md |
| prop-115-l-2024-2025 | ~48 | Lav | Eksisterende md |

## Åpne spørsmål

1. **Kap. 5 — hva gjør vi med de generelle merknadene?**
   Kap. 5 (linje 4500-18160, ~14k linjer) inneholder verdifull kontekst:
   gjeldende rett, utvalgets forslag, høringsinstansenes syn og
   departementets vurdering — per lovkapittel (5.1 = kap. 1, 5.2 = kap. 2, etc.).
   Tre alternativer:
   - **A)** Inkludere i `_felles.md` (stor fil, men bevarer konteksten)
   - **B)** Splitt til per-kapittel-filer (`kap-1.md`, `kap-11.md`, etc.)
   - **C)** Dropp — kap. 6 (spesialmerknadene) har det viktigste

2. ~~**Automatisering vs manuell?**~~ **Besvart:** LLM-plan + script.
   LLM lager splitte-plan med metadata (JSON), scriptet gjør mekanisk
   splitting. Se `scripts/split_forarbeid.py` + `data/incoming/SPLITTING_PROMPT.md`.

---

*Opprettet: 2026-03-22*
