# Plan: Oppsplitting av forarbeider til §-nivå

> **Status**: Planlagt
> **Testfil**: `data/incoming/prop-115-l-2024-2025.md`
> **Mål**: Splitt monolittiske forarbeid-filer til per-§-filer for presis grafkobling og bedre retrieval

## Bakgrunn

### Problemet

Forarbeider ligger som monolittiske filer (opptil 1351 linjer, 70+ §§ per fil).
Dette gir:
1. **Upresise grafkanter** — én node koblet til 70+ §§ via én hyperkant
2. **Dårlig retrieval** — `resolve_question_broad()` returnerer hele proposisjonen (~30k tegn) når brukeren trengte drøftelsen av én § (~1500 tegn)
3. **Støy i rangering** — nesten ethvert byggesaksspørsmål treffer Ot.prp. 45 via graftraversering

### Designvalg

Etter diskusjon ble vi enige om:
- **Fil-splitting** (ikke programmatisk splitting i kode) — gir kuratert metadata per §
- **Minimal frontmatter** for korte filer (<6000 tegn brødtekst)
- **Utvidet frontmatter** (summary + conclusions) for lange filer (≥6000 tegn)
- **Fellesdel** (`_felles.md`) beholder overordnet bakgrunn og arves av §-filer
- **Md-format** er klart enklest å splitte fra (godt strukturert med `## §`-overskrifter)

## Steg-for-steg plan

### Steg 0: Forberedelse — forstå eksisterende kode

Les disse filene for å forstå touch points:

| Fil | Hva du trenger å forstå |
|-----|------------------------|
| `scripts/build_hypergraph.py` linje 1203-1355 | `process_data_tree()` — scanner `data/forarbeider/` rekursivt med `rglob("*.md")`, lager noder og hyperkanter |
| `scripts/build_hypergraph.py` linje 1166-1199 | `_resolve_related_to_section_ids()` — konverterer `pbl-20-5` til `lov:pbl§20-5` |
| `scripts/build_hypergraph.py` linje 1112-1163 | `_extract_document_section_refs()` — parser §-referanser fra brødtekst |
| `scripts/build_hypergraph.py` linje 1266-1267 | Forarbeid-spesifikk: `relation = "forarbeid-til"` |
| `scripts/build_hypergraph.py` linje 1296-1300 | Forarbeid-spesifikke felter: `document_type`, `parliament_session` |
| `byggsok/hypergraph_query.py` | Hvordan `content_path` brukes til å lese innhold ved query-tid |

**Nøkkelinnsikt:** `process_data_tree()` bruker allerede `rglob("*.md")`, så filer i undermapper
(f.eks. `data/forarbeider/prop-115-l-2024-2025/pbl-11-8a.md`) blir automatisk oppdaget.
Det betyr at **ingen endring i directory-scanning er nødvendig**.

### Steg 1: Definer schema for de to filtypene

#### 1a. Fellesdel (`_felles.md`)

Beholder proposisjonens identitet og overordnede metadata. Får alltid full frontmatter.

```yaml
---
id: prop-115-l-2024-2025                # Beholder original ID
type: forarbeid
subtype: fellesdel
title: >
  Prop. 115 L (2024-2025) — Nye virkemidler ved fortetting og transformasjon
short_title: Prop. 115 L (2024-2025)
document_type: prop-l
parliament_session: 2024-2025
summary: >
  Proposisjonen innfører nye virkemidler for fortetting og transformasjon...
chapters:                                # Erstatter law_sections for fellesdel
  - pbl-kap11
  - pbl-kap12
  - pbl-kap12A
  - pbl-kap17
topics:
  - fortetting
  - transformasjon
  - grunneierfinansiering
  - utbyggingsavtaler
conclusions:
  - >
    Ny § 11-8 a innfører et samlet virkemiddel for felles planlegging...
related:
  - ot-prp-45-2007-2008
  - prop-99-l-2013-2014
source_url: 'https://www.regjeringen.no/...'
source_name: Regjeringen
date: '2025-04-11'
status: gjeldende
---
```

**Innhold:** Bakgrunn, overordnede mål, utredningsgrunnlag, forkastede alternativer —
alt som ikke hører til én spesifikk §.

#### 1b. Kort paragrafmerknad (<6000 tegn brødtekst)

Minimal frontmatter. Metadata arves fra `_felles.md` via `parent_proposition`.

```yaml
---
id: prop-115-l-2024-2025-pbl-12A-5
type: forarbeid
subtype: paragrafmerknad
parent_proposition: prop-115-l-2024-2025
law_sections:
  - pbl-12A-5
cross_references:
  - pbl-12A-2
  - pbl-12A-4
topics:
  - grunneierfinansiering
  - kostnadsbidrag
---
```

**ID-konvensjon:** `{parent_proposition}-{law_section}`, f.eks. `prop-115-l-2024-2025-pbl-12A-5`.
For filer som dekker flere §§: `{parent_proposition}-pbl-17-1-17-3`.

#### 1c. Lang paragrafmerknad (≥6000 tegn brødtekst)

Legg til `summary` og `conclusions`:

```yaml
---
id: prop-115-l-2024-2025-pbl-11-8a
type: forarbeid
subtype: paragrafmerknad
parent_proposition: prop-115-l-2024-2025
law_sections:
  - pbl-11-8a
cross_references:
  - pbl-11-8
  - pbl-12-8
  - pbl-12-11
topics:
  - hensynssone
  - omradeutvikling
  - fortetting
summary: >
  Ny § 11-8 a samler virkemidlene for fortetting, transformasjon og fornyelse.
  Gir tre hovedverktøy: bestemmelser, retningslinjer og områdeutviklingsstrategi.
conclusions:
  - >
    Områdeutviklingsstrategien er IKKE juridisk bindende men har operasjonell
    virkning: private planforslag i strid med strategien avvises.
---
```

### Steg 2: Splitt testfilen manuelt

Bruk `data/incoming/prop-115-l-2024-2025.md` som kilde.

#### 2a. Opprett mappestruktur

```
data/forarbeider/prop-115-l-2024-2025/
├── _felles.md
├── pbl-11-8a.md          # § 11-8 a — lang, ~3500 tegn
├── pbl-11-9.md           # § 11-9 — kort
├── pbl-12-1.md           # § 12-1 — kort
├── pbl-12-7.md           # § 12-7 — kort
├── pbl-12-14.md          # § 12-14 — kort
├── pbl-12A-1-12A-4.md    # §§ 12 A-1 til 12 A-4 — drøftes samlet
├── pbl-12A-5.md          # § 12 A-5 — urimelig tyngende
├── pbl-12A-6-12A-12.md   # §§ 12 A-6 til 12 A-12 — korte merknader
├── pbl-12A-13.md         # § 12 A-13 — frivillig flytting
├── pbl-16-2.md           # § 16-2
├── pbl-16-5a.md          # § 16-5 a — ekspropriasjon
├── pbl-17-1-17-7.md      # Kap. 17 utbyggingsavtaler — drøftes samlet
├── pbl-19-1-19-2.md      # §§ 19-1 og 19-2 — korte endringer
├── pbl-33-1.md           # § 33-1 — arkeologikostnader
└── matrikkel.md          # Matrikkellova-endringene (§§ 15 a mfl.)
```

**Viktig:** §§ som drøftes samlet i proposisjonen forblir i én fil (f.eks. kap. 17).
Ikke splitt kunstig det departementet behandler som én helhet.

#### 2b. Splittingsregler

Md-filen har et godt overskriftshierarki som gjør splitting enkel:
- `##` er §-nivå splittepunkter (f.eks. `## § 11-8 a`, `## Kapittel 12 A`)
- `###` er underseksjoner innenfor hver § (f.eks. `### Gjeldende rett`, `### Ny bestemmelse`)

Konkret for `prop-115-l-2024-2025.md`:

| `##`-overskrift | Splitt til |
|----------------|-----------|
| `## Bakgrunn` | `_felles.md` |
| `## § 11-8 a - Nye virkemidler...` | `pbl-11-8a.md` |
| `## Kapittel 12 A - Grunneierfinansiering` | `pbl-12A-1-12A-12.md` (samlet) |
| `## § 12 A-13 - Flytting...` | `pbl-12A-13.md` |
| `## § 16-5 a - Grunneiers ekspropriasjonsrett` | `pbl-16-5a.md` |
| `## Matrikkelomforming` | `matrikkel.md` |
| `## Utbyggingsavtaler (revidert kapittel 17)` | `pbl-17-1-17-7.md` |
| `## Andre lovforslag` | Splittes videre på `###`-nivå |
| `## Oversikt over endrede bestemmelser` | `_felles.md` (appendiks) |
| `## Økonomiske og administrative konsekvenser` | `_felles.md` (appendiks) |

**OBS:** `## Andre lovforslag` samler mange korte §-endringer som `###`-underseksjoner.
Disse er typisk 4-8 linjer hver. To valg:
- **A)** Samle alle i én fil `diverse-endringer.md` med alle §§ i `law_sections`
- **B)** Splitt på `###`-nivå til individuelle filer

Anbefaling: **A** for §§ med <500 tegn tekst, **B** for §§ med mer innhold.

Generelle regler:
1. Innhold FØR første `## §`-overskrift → `_felles.md`
2. Hver `##`-seksjon → egen fil (eller slås sammen med neste hvis de hører sammen)
3. Overskriften beholdes som `# §`-overskrift i den nye filen
4. `cross_references`: les teksten og finn `§ X-Y`-referanser → legg i frontmatter
5. `topics`: velg fra eksisterende temaer i `KDD_TOPIC_TO_THEME` (se build_hypergraph.py linje 703-768)

#### 2c. Kvalitetskontroll per fil

- [ ] Innholdet handler faktisk om §§ listet i `law_sections`
- [ ] `topics` matcher innholdet, ikke tilfeldige overskrifter
- [ ] `cross_references` inneholder kun §§ som faktisk drøftes/nevnes
- [ ] Ingen innhold fra andre §§ har "lekket inn"
- [ ] Overskrift er konsistent: `# § X-Y — Tittel`
- [ ] Kort fil (<6000 tegn) har ikke summary/conclusions
- [ ] Lang fil (≥6000 tegn) har summary og conclusions

### Steg 3: Tilpass build_hypergraph.py

Minimale endringer — eksisterende kode håndterer det meste allerede.

#### 3a. Arv av metadata fra parent_proposition

I `process_data_tree()`, etter at en fil med `subtype: paragrafmerknad` er lest:

```python
# Etter linje ~1224, legg til arving av parent-metadata:
if fm.get("subtype") == "paragrafmerknad":
    parent_id = fm.get("parent_proposition", "")
    if parent_id and parent_id in parent_metadata_cache:
        parent = parent_metadata_cache[parent_id]
        # Arv felter som ikke er satt i filen selv
        if not fm.get("source_url"):
            fm["source_url"] = parent.get("source_url", "")
        if not fm.get("date"):
            fm["date"] = parent.get("date", "")
        if not fm.get("document_type"):
            fm["document_type"] = parent.get("document_type", "")
        if not fm.get("parliament_session"):
            fm["parliament_session"] = parent.get("parliament_session", "")
```

**Implementasjonsstrategi:** To-pass scanning.
- Pass 1: Scan alle filer, bygg `parent_metadata_cache` fra `subtype: fellesdel`-filer
- Pass 2: Prosesser alle filer normalt, med arving for `paragrafmerknad`

Alternativt (enklere): Sorter filene slik at `_felles.md` alltid prosesseres først
(den ligger alfabetisk først pga. `_`-prefix).

#### 3b. Generer tittel programmatisk

Hvis `title` mangler i frontmatter, generer den fra `parent_proposition` + `law_sections`:

```python
if not title and fm.get("parent_proposition") and fm.get("law_sections"):
    parent_title = parent_metadata_cache.get(fm["parent_proposition"], {}).get("short_title", "")
    sections = fm["law_sections"]
    section_str = ", ".join(f"§ {s.split('-', 1)[1]}" for s in sections)
    title = f"{parent_title} — {section_str}"
```

#### 3c. Fellesdel med `chapters` istedenfor `law_sections`

Fellesdelen bruker `chapters` (kapittelnivå) istedenfor `law_sections`.
`_resolve_related_to_section_ids()` håndterer allerede `pbl-kap11` → `kap:pbl-11`.
Men sjekk at `chapters`-feltet leses — det kan kreve en liten endring:

```python
# I process_data_tree(), der law_sections leses:
law_section_refs = fm.get("law_sections", []) or []
chapter_refs = fm.get("chapters", []) or []  # NY
all_refs = list(law_section_refs) + list(chapter_refs) + [r for r in related_refs if ...]
```

### Steg 4: Bygg og verifiser

```bash
# 1. Rebuild hypergraf
python scripts/build_hypergraph.py

# 2. Sjekk at nodene ble opprettet
python -c "
import json
with open('hypergraph.json') as f:
    hg = json.load(f)
nodes = [n for n in hg['nodes'] if 'prop-115' in n['id']]
print(f'Noder: {len(nodes)}')
for n in nodes:
    print(f'  {n[\"id\"]} ({n[\"type\"]})')
"

# 3. Sjekk at kanter er presise (få §§ per node)
python -c "
import json
with open('hypergraph.json') as f:
    hg = json.load(f)
for he in hg['hyperedges']:
    if 'prop-115' in he['id']:
        secs = [s['id'] for s in he.get('sections', [])]
        print(f'{he[\"id\"]}: {len(secs)} seksjoner → {secs[:5]}...')
"

# 4. Kjør diagnose
python scripts/diagnose_hypergraph.py

# 5. Kjør benchmark
python tests/test_broad_benchmark.py
```

**Forventet resultat:**
- Mange noder (10-15) istedenfor 1 for prop-115
- Hver node koblet til 1-5 §§ istedenfor 48
- Eckhoff-dybde bør forbli lik eller øke (flere §§ med forarbeid-kobling)
- Recall i benchmark bør forbli lik eller øke

### Steg 5: Håndter gammel monolittisk fil

Tre alternativer:

| Alternativ | Fordel | Ulempe |
|-----------|--------|--------|
| A: Slett den | Rent | Mister git-historikk for innholdet |
| B: Flytt til `archive/` | Bevarer historikk | Rot |
| C: Behold som `_original.md` i mappen | Lett å sammenligne | Blir prosessert som node |

**Anbefaling:** Alternativ A — slett. Git-historikk bevarer innholdet uansett.
For `data/forarbeider/prop-115-l-2024-2025.md` (den monolittiske): slett den
når den oppsplittede versjonen er verifisert.

### Steg 6: Oppdater _index.yaml

```yaml
documents:
  # Erstatt gammel enkeltfil-entry:
  - id: prop-115-l-2024-2025
    title: "Prop. 115 L (2024-2025) — Fortetting, transformasjon, grunneierfinansiering"
    directory: prop-115-l-2024-2025/     # NY: peker til mappe, ikke fil
    status: ferdig
    format: split                         # NY: indikerer oppdelt format
    covers:
      - pbl-kap11
      - pbl-kap12
      - pbl-kap12A
      - pbl-kap17
    topics:
      - fortetting
      - grunneierfinansiering
      - utbyggingsavtaler
```

## Teststrategi

### Test 1: Splitting-kvalitet (manuell)

For hver opprettet §-fil:
1. Les innholdet — handler det om riktig §?
2. Sjekk `topics` mot faktisk innhold
3. Sjekk `cross_references` mot §-referanser i teksten
4. Ingen innhold fra andre §§ lekket inn

### Test 2: Hypergraf-integritet (automatisk)

```bash
python scripts/build_hypergraph.py && python scripts/diagnose_hypergraph.py
```

Sammenlign før/etter:
- Antall noder (bør øke med ~10-14)
- Antall hyperkanter (bør øke med ~10-14)
- Eckhoff-dybde (bør forbli ≥3.24 eller øke)
- Orphaned §§ (bør ikke øke)

### Test 3: Retrieval-kvalitet (benchmark)

```bash
python tests/test_broad_benchmark.py
```

Recall bør forbli ≥72% (broad) og ≥80% (ranked).
Ideelt: forbedring fordi §-presise noder rangeres høyere.

### Test 4: Spørsmålstest

Still 2-3 spørsmål som treffer prop-115-innhold:
1. "Hva er grunneierfinansiering?" → bør treffe § 12 A-filer, ikke hele prop.
2. "Kan utbyggingsavtaler dekke skoler?" → bør treffe kap. 17-filen
3. "Hva er en områdeutviklingsstrategi?" → bør treffe § 11-8 a-filen

Verifiser at `full_content` i resultatet er den spesifikke §-drøftelsen,
ikke 30k tegn proposisjonstekst.

## Skalering til øvrige proposisjoner

Etter at pilot-splitting av prop-115 er verifisert:

| Proposisjon | §§ | Prioritet | Kompleksitet |
|------------|-----|----------|--------------|
| ot-prp-32-2007-2008-dispensasjon | 4 | Høy (mye brukt) | Lav |
| prop-99-l-2013-2014 | ~30 | Høy | Middels |
| ot-prp-45-2007-2008 | ~70 | Høy (størst) | Høy |
| prop-169-l-2020-2021 | ~10 | Middels | Lav |
| prop-64-l-2020-2021 | ~5 | Middels | Lav |
| prop-110-l-2016-2017 | ~15 | Middels | Middels |
| prop-122-l-2009-2010 | ~20 | Lav | Middels |
| ot-prp-32-2007-2008-plandelen | ~80 | Lav (dekkes av lovkommentar) | Høy |

**Ot.prp. 45 er den viktigste** men også den mest komplekse (70+ §§).
Start med dispensasjons-proposisjonen (4 §§) som oppvarmingsøvelse etter pilot.

## Kildeformat: Txt vs Md vs PDF

### Testfiler tilgjengelige

| Fil | Format | Størrelse | Proposisjon |
|-----|--------|-----------|-------------|
| `data/incoming/prop-115-l-2024-2025.md` | Md (AI-sammendrag) | 40 KB, 565 linjer | Prop. 115 L (2024-2025) |
| `data/incoming/Ot.prp. nr. 32 (2007-2008).txt` | Txt (PDF-konvertert) | 1.4 MB, 31k linjer | Ot.prp. 32 (2007-2008) |
| `data/incoming/Ot.prp. nr. 32 (2007-2008).pdf` | PDF (original) | 2 MB | Ot.prp. 32 (2007-2008) |

### Vurdering av txt-filen (Ot.prp. 32)

**Splittepunkter:** Spesialmerknadene (kap. 6) har konsistente overskrifter:
```
Merknader til § 1-1 Lovens formål       (linje 18169)
Merknader til § 1-2 Lovens virkeområde  (linje 18388)
...
Merknader til § 19-4 Dispensasjonsmyndigheten (linje 26404)
```

~80 individuelle §-merknader med regex `^Merknader? til § \d+-\d+`.
**Helt pålitelige splittepunkter.**

**Problemer med txt:**
- Ingen markdown-overskrifter — flat tekst
- Kolonne-linjebrytinger: ord er delt med `­` og linjeskift midt i setninger
- Krever opprydding av linjebrytinger (kan gjøres programmatisk)

**Proposisjonens struktur:**
- Kap. 1-4: Bakgrunn, problemstillinger, utenlandsk rett (→ `_felles.md`)
- Kap. 5: Generelle merknader per kapittel med gjeldende rett + departementets vurdering
- **Kap. 6: Spesialmerknader per § — dette er gull for splitting**
- Kap. 7: Økonomiske konsekvenser (→ `_felles.md`)

### Anbefaling for pilottest

**Test begge formater:**
1. **Prop. 115 L (md)** — allerede godt strukturert med `##`-hierarki.
   Splitt manuelt på `##`-overskrifter. Raskest å komme i gang med.
2. **Ot.prp. 32 (txt)** — krever et lite parse-script for kap. 6-merknadene.
   Mer verdi (80 §§ vs 48), men mer arbeid.

Start med prop-115 (md) som proof-of-concept, deretter automatiser
txt-parsing for Ot.prp. 32.

## Åpne spørsmål

1. **Automatisering av splitting?** For txt-format kan et script parse
   `Merknader til §`-overskrifter og generere filer automatisk.
   For md-format kan `##`-overskrifter brukes. Hybrid: script for
   filstruktur + innhold, manuell review av frontmatter (topics,
   cross_references).

2. **Kap. 5 vs kap. 6 i Ot.prp. 32?** Kap. 5 har generelle merknader
   per kapittel (gjeldende rett, departementets vurdering) — dette er
   verdifullt kontekst men på kapittelnivå, ikke §-nivå. Kap. 6 har
   de presise §-merknadene. Anbefaling: kap. 5 → `_felles.md` eller
   per-kapittel-filer, kap. 6 → per-§-filer.

3. **Matrikkellova-§§ i prop-115?** Proposisjonen endrer 8 §§ i matrikkellova.
   Disse er utenfor PBL-hypergrafen. Anbefaling: samle dem i én fil
   (`matrikkel.md`) med `law_sections: [matrl-15a, ...]` — de får ikke
   grafkoblinger uansett (ingen matrikkellova-noder i grafen).

---

*Opprettet: 2026-03-22*
