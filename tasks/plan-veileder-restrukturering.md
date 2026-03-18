# Plan: Restrukturering av veiledningsfiler → fil-per-sub-node

## Kontekst

Veiledningsfilene i `data/veileder/sak10/` og `data/veileder/tek17/` er monolittiske
(f.eks. sak10-4-1.md = 670 linjer) med bestemmelsestekst og veiledning blandet uten
markering. Hypergrafen splitter disse ved build-time via regex i `build_hypergraph.py`,
men kildefilene er ustrukturerte. Tre problemer:

1. Ingen maskinelt skille mellom bestemmelse og veiledning
2. Bokstavene mangler markdown-overskrifter
3. Kildefilene matcher ikke hypergrafens sub-node-struktur (1:N)

**Kilde:** `data/incoming/dibk-sak10/` (101 filer) og `data/incoming/dibk-tek17/`
(133 filer) er den komplette rå-kilden. `data/veileder/` er en ufullstendig kopi:
- TEK17: **34 filer mangler** i veileder (kap. 12-15) som finnes i incoming
- SAK10: Identisk antall, kun frontmatter-forskjell (1 body-diff: sak10-11-3.md)
- Brødteksten er ellers identisk mellom incoming og veileder

**Strategi:** Incoming er master-kilden. Eksisterende veileder-filer slettes og
erstattes med ny strukturert output fra splitter-scriptet. De 34 manglende TEK17-
filene flyttes over i samme prosess — ingen separat kopiering nødvendig.

## Komplett liste: Paragrafer som skal splittes til undermapper

**38 paragrafer** med ≥2 guidance-noder i hypergrafen → splittes til én fil per node.
**162 paragrafer** med 1 node → beholdes som enkeltfil (men får bestemmelse/veiledning-markering).
**34 TEK17-paragrafer** mangler helt i veileder → kopieres fra incoming med ny frontmatter.

### SAK10 — 22 paragrafer → 236 filer

| # | Paragraf | Noder | Linjer | Strategi | Sub-nøkler |
|---|----------|-------|--------|----------|------------|
| 1 | §2-1 | 4 | 100 | bokstav | a, b, c, intro |
| 2 | §3-1 | 6 | 119 | bokstav | a, b, c, d, e, intro |
| 3 | §3-2 | 5 | 74 | ledd | intro, ledd1, ledd2, ledd2-a, ledd2-b |
| 4 | §4-1 | 21 | 666 | ledd+bokstav | intro, a-d, e1-e5, f1-f10, ledd2-4 (sammenslått) |
| 5 | §4-2 | 5 | 92 | ledd+bokstav | a, b, c, intro, ledd2 |
| 6 | §4-3 | 17 | 196 | ledd+bokstav | intro, ledd1, a-h, ledd2, ledd2-a/b/c/d, ledd3, ledd4 |
| 7 | §5-4 | 26 | 232 | ledd | intro, ledd1-2, ledd3-a til ledd3-q (17), ledd4, ledd4-a til ledd4-e |
| 8 | §6-3 | 4 | 70 | ledd+bokstav | a, b, intro, ledd1 |
| 9 | §6-4 | 12 | 148 | ledd+bokstav | a-i, intro, ledd1, ledd2 |
| 10 | §7-1 | 7 | 106 | bokstav | a-f, intro |
| 11 | §7-2 | 8 | 92 | ledd | intro, ledd1-ledd7 |
| 12 | §8-1 | 7 | 206 | ledd | intro, ledd1-ledd6 |
| 13 | §10-1 | 15 | 210 | ledd+bokstav | intro, ledd1, a-d, ledd2, ledd2-a til ledd2-h |
| 14 | §11-1 | 4 | 106 | ledd | intro, ledd1-ledd3 |
| 15 | §11-3 | 3 | 150 | ledd | intro, ledd1, ledd2-3 |
| 16 | §12-2 | 15 | 136 | bokstav | intro, a-l, m, n |
| 17 | §12-3 | 11 | 118 | bokstav | a-j, intro |
| 18 | §13-5 | 22 | 1909 | bokstav (merge_keys) | a-r, intro, soker, utforende, kontrollerende |
| 19 | §13-6 | 6 | 132 | ledd | intro, ledd1-ledd5 |
| 20 | §14-2 | 5 | 120 | ledd | intro, ledd1-ledd4 |
| 21 | §16-1 | 30 | 244 | bokstav+nr | intro, ledd1, a + a-nr1/2/3, b + b-nr1/2/3, c + c-nr1/2/3, d + d-nr1/2, e + e-nr1/2/3, f + f-nr1/2, g + g-nr1/2, h, ledd2, ledd3 |
| 22 | §19-3 | 3 | 74 | ledd | intro, ledd1, ledd2 |

### TEK17 — 16 paragrafer → 148 filer

| # | Paragraf | Noder | Linjer | Strategi | Sub-nøkler |
|---|----------|-------|--------|----------|------------|
| 1 | §1-2 | 10 | 171 | ledd | intro, ledd1-ledd9 |
| 2 | §1-3 | 15 | 220 | ledd+bokstav | a-n, intro |
| 3 | §2-2 | 5 | 164 | ledd | intro, ledd1-ledd4 |
| 4 | §5-4 | 5 | 154 | ledd | ledd1, ledd2, ledd2-a/b/c |
| 5 | §7-2 | 8 | 179 | ledd | intro, ledd1-5, ledd5-a, ledd5-b |
| 6 | §7-3 | 6 | 284 | ledd | intro, ledd1-3, ledd3-a, ledd3-b |
| 7 | §7-4 | 6 | 164 | ledd+bokstav | a, b, ledd1-ledd4 |
| 8 | §11-6 | 7 | 157 | ledd | ledd1-ledd7 |
| 9 | §11-8 | 20 | 468 | **headers** | A-T (a-generelt, b-branncellebegrensende..., etc.) |
| 10 | §11-9 | 9 | 179 | **headers** | A-F + intro, ledd1, ledd2 |
| 11 | §11-12 | 11 | 285 | ledd+bokstav | a-c, intro, ledd1-5, ledd2-a/b |
| 12 | §11-13 | 7 | 205 | ledd | ledd1-ledd7 |
| 13 | §11-14 | 7 | 162 | ledd | ledd1-ledd7 |
| 14 | §11-17 | 9 | 208 | **headers** | A-E + intro, ledd1-ledd3 |
| 15 | §12-6 | 13 | 190 | ledd | ledd1-6 med sub-bokstaver (ledd5-a/b, ledd6-b til ledd6-g) |
| 16 | §15-8 | 10 | 204 | ledd | ledd1-5, ledd4-a til ledd4-f |

### TEK17 — 34 paragrafer mangler (kun i incoming)

Disse finnes i `data/incoming/dibk-tek17/` men ikke i `data/veileder/tek17/`:

§12-12, §12-13, §12-14, §12-15, §12-16, §12-17, §12-18,
§13-1 til §13-16, §14-1 til §14-5, §15-1 til §15-6

→ Kopieres med ny frontmatter og bestemmelse/veiledning-markering.

### Usplittede paragrafer (1 node → enkeltfil)

- SAK10: **79 paragrafer** (beholder som enkeltstående .md-filer)
- TEK17: **83 paragrafer** (beholder som enkeltstående .md-filer)

### Totaloversikt

| Type | SAK10 | TEK17 | Sum |
|------|-------|-------|-----|
| Undermapper (splittet) | 236 filer | 148 filer | **384** |
| Enkeltfiler (usplittet) | 79 | 83 | **162** |
| Nye fra incoming | 0 | 34 | **34** |
| **Totalt** | **315** | **265** | **580** |

## Pilot-kandidater (5 stk — dekker alle strategier)

| # | Fil | Linjer | Strategi | Hvorfor |
|---|-----|--------|----------|---------|
| 1 | **sak10-4-1** | 670 | veil_headers + bokstav | Største, mest komplekse SAK10-fil. 21 sub-noder. Bokstaver a-f med undernummerering (e nr. 1-5, f nr. 1-10). Ledd 2-4. |
| 2 | **sak10-4-3** | 311 | veil_headers + ledd-bokstav | Har `Veiledning til første ledd bokstav a` (med ledd-prefix). 8 bokstaver (a-h) + 2 ledd. Annen variant enn §4-1. |
| 3 | **tek17-11-8** | 289 | headers (A/B/C/D) | Bruker `## A. Generelt`, `## B. ...` markdown-overskrifter. Tester header_filter-strategien. |
| 4 | **tek17-7-2** | 184 | veil_headers + ledd | Splittes på "Veiledning til første ledd", "annet ledd" etc. Inneholder tabeller med sikkerhetsklasser. |
| 5 | **tek17-1-2** | 176 | veil_headers + bokstav i ledd | Bokstaver (a-g) innenfor ledd. Tester om bokstav-innenfor-ledd håndteres riktig. |

Disse 5 dekker:
- Alle 3 strategier (veil_headers, headers, ledd-bokstav-kombo)
- Begge forskrifter (SAK10 + TEK17)
- Stor fil (670 linjer) og mellomstor (176-311)
- Bokstav-splitting, ledd-splitting, og header-filter-splitting

---

## Implementasjonsplan

### Steg 0: Forstå bestemmelsestekst-kilden

Bestemmelsesteksten finnes i to kilder:
- **`data/lovdata_cache/sak10_sections.json`** — Autoritativ Lovdata-tekst
- **Inline i veiledningsfilen** — DiBKs kopi (kan avvike marginalt)

**Beslutning:** Bruk `lovdata_cache` for blockquote-bestemmelsen. Den er autoritativ
og allerede strukturert per paragraf/ledd/bokstav.

### Steg 1: Skriv splitter-script — PILOT på 5 paragrafer

**Fil:** `scripts/split_veileder_files.py`

**Input:** `data/incoming/dibk-{law}/{law}-{section}.md` (rå kilde)
**Output:** `data/veileder/{law}/{section}/` (ny mappestruktur)

**Algoritme per paragraf:**

```
1. Les incoming-fil → fjern frontmatter → brødtekst
2. Kjør boundary detection:
   - veil_headers: _find_veil_boundaries() regex
   - headers: _find_header_boundaries() med filter
3. For hver seksjon (intro, a, b, ledd2, etc.):
   a. Ekstraher bestemmelsestekst fra lovdata_cache (autorative)
   b. Ekstraher veiledningstekst fra incoming-fil (boundary → next boundary)
   c. Generer frontmatter:
      - id: dibk-veil-{law}-{section}-{key}
      - type: veiledning
      - title: fra _BOKSTAV_CONFIGS labels eller auto-generert
      - parent: {law}-{section}
      - source_url: fra incoming frontmatter
      - source_name: DiBK
      - date: nåværende dato
      - status: gjeldende
      - related: [{law}-{section}]
   d. Skriv fil med ## Bestemmelse > blockquote + ## Veiledning
4. Skriv _index.md for innledende veiledning
5. Verifiser: antall filer == antall sub-noder i hypergrafen
```

**Grensedetetering — gjenbruk fra build_hypergraph.py:**
- `_find_veil_boundaries()` (linje 3826-3904) — regex for "Veiledning til..."
- `_find_header_boundaries()` (linje 4772-4816) — markdown header detection
- `_LEDD_MAP` (linje 3819-3823) — "første"→1, "andre"→2, etc.

**Ny logikk som trengs:**
- Ekstraher bestemmelsestekst: Tekst mellom start av bokstav (`a. Frittliggende...`)
  og start av veiledning (`Veiledning til bokstav a`). Mønsteret er:
  ```
  [bokstav]. [bestemmelsestekst]     ← bestemmelse (kan gå over flere linjer)
  \n
  Veiledning til [bokstav/ledd]      ← veiledning starter
  ```
- Bestemmelsestekst for ledd: Tekst mellom leddmarkør (`(2) For byggverk...`)
  og tilhørende `Veiledning til annet ledd`

### Steg 2: Manuell verifisering av pilot

For hver av de 5 pilot-paragrafene:
1. Diff antall filer mot antall sub-noder i hypergrafen
2. Sjekk at bestemmelsestekst i blockquote matcher lovdata_cache
3. Sjekk at veiledningstekst er komplett (ingen tekst mistet)
4. Sjekk at grenser er riktige (veiledning til bokstav b inneholder ikke tekst fra c)

### Steg 3: Oppdater build_hypergraph.py

**Endringer:**
- `split_veiledning_generalized()`: Sjekk først om undermappe finnes
  (`data/veileder/{law}/{section}/`). Hvis ja → les direkte fra filer.
  Hvis nei → fallback til nåværende regex-parsing.
- `content_path`: Pek til spesifikk fil (`data/veileder/sak10/4-1/sak10-4-1-a.md`)
- Behold regex-fallback inntil ALLE filer er splittet

**Filer som endres:**
- `scripts/build_hypergraph.py` — linje ~4634-4769 (`split_veiledning_generalized`)

### Steg 4: Oppdater classifier.py

**Endringer:**
- `_load_guidance_text()` (linje 585-626): Prøv undermappe-fil først, fallback til monolittisk fil
- `_find_guidance_section()` (linje 521-582): Kan fjernes når alle filer er splittet

**Filer som endres:**
- `byggsok/classifier.py` — `_load_guidance_text()`, `_find_guidance_section()`

### Steg 5: Verifisering

```bash
# 1. Rebuild hypergraf
python scripts/build_hypergraph.py

# 2. Sammenlign node-IDer (skal være identiske)
python3 -c "
import json
old = json.load(open('hypergraph.json.bak'))
new = json.load(open('hypergraph.json'))
old_ids = {n['id'] for n in old['nodes'].values() if n.get('type') == 'guidance'}
new_ids = {n['id'] for n in new['nodes'].values() if n.get('type') == 'guidance'}
print(f'Old: {len(old_ids)}, New: {len(new_ids)}')
print(f'Missing: {old_ids - new_ids}')
print(f'Added: {new_ids - old_ids}')
"

# 3. Benchmark — null regresjon
python scripts/eckhoff_judge.py

# 4. Classifier-test
python3 -c "
from byggsok.classifier import read_section_texts
text = read_section_texts(['lov:sak10§4-1'], include_guidance=True)
print(text[:500])
assert 'DiBK veiledning' in text
"
```

### Steg 6: Skaler til alle paragrafer

Når piloten er verifisert:

**6a. Splittede paragrafer (42 stk):**
1. Kjør splitter-script på alle 42 paragrafer (incoming → veileder undermapper)
2. Slett de gamle monolittiske filene i veileder/

**6b. Usplittede paragrafer (resterende ~192 filer):**
1. Kjør script som kopierer fra incoming → veileder med:
   - Ny frontmatter (id, type, title, short_title, source_name, date, status, related)
   - `## Bestemmelse` + blockquote + `## Veiledning`-markering
   - Inkluderer de 34 TEK17-filene som manglet (kap. 12-15)
2. Disse forblir som enkeltstående filer (ikke undermapper)

**6c. Verifisering:**
1. Rebuild hypergraf → sammenlign node-IDer
2. Kjør benchmark → null regresjon
3. Fjern regex-fallback i build_hypergraph.py

### Steg 7: Opprydding

- Slett alle gamle monolittiske filer i `data/veileder/` som er erstattet
- Verifiser at `data/veileder/` er komplett: 101 SAK10 + 133 TEK17 = 234 enheter
- Oppdater PICKUP_PROMPT.md, TASKS.md, lessons.md
- Commit og push

---

## Ny filstruktur — mal

### Splittet paragraf (sub-noder)

```
data/veileder/sak10/sak10-4-1/
├── _index.md                    ← innledende veiledning (intro)
├── sak10-4-1-ledd1.md           ← veiledning til første ledd
├── sak10-4-1-a.md               ← bokstav a
├── sak10-4-1-b.md               ← bokstav b
├── ...
├── sak10-4-1-ledd2.md           ← andre ledd
├── sak10-4-1-ledd3.md           ← tredje ledd
└── sak10-4-1-ledd4.md           ← fjerde ledd
```

### Intern filstruktur

```markdown
---
id: dibk-veil-sak10-4-1-a
type: veiledning
title: "DiBK veiledning SAK10 § 4-1 bokstav a — Frittliggende bygning ≤ 50 m²"
short_title: "SAK10 § 4-1 bokstav a"
parent: sak10-4-1
source_url: 'https://www.dibk.no/regelverk/sak/2/4/4-1'
source_name: DiBK
date: '2026-03-18'
status: gjeldende
related:
- sak10-4-1
---

## Bestemmelse

> a. Frittliggende bygning på bebygd eiendom som ikke skal brukes til
> beboelse, og som verken har et samlet bruksareal (BRA) eller bebygd
> areal (BYA) på over 50 m². Mønehøyden skal ikke være over 4,0 m og
> gesimshøyde ikke over 3,0 m. [...]

## Veiledning

Bestemmelsen gjelder unntak fra søknad for frittliggende bygning.
Tiltakshaver har ansvar for nødvendige avklaringer [...]

### Begrensninger på størrelse og høyde

Arealgrensen på 50m2 er gitt for at unntaket [...]
```

### Usplittet paragraf (beholder som-er, men oppdatert markering)

```markdown
---
id: dibk-veil-sak10-1-1
type: veiledning
...
---

## Bestemmelse

> § 1-1. Formål [...]

## Veiledning

Forskriften skal bidra til [...]
```

---

## Kritiske filer

| Fil | Rolle | Endring |
|-----|-------|---------|
| `data/incoming/dibk-sak10/*.md` | Rå kilde (INPUT) | Leses, endres ikke |
| `data/incoming/dibk-tek17/*.md` | Rå kilde (INPUT) | Leses, endres ikke |
| `data/lovdata_cache/sak10_sections.json` | Bestemmelsestekst (INPUT) | Leses, endres ikke |
| `data/lovdata_cache/tek17_sections.json` | Bestemmelsestekst (INPUT) | Leses, endres ikke |
| `scripts/split_veileder_files.py` | Splitter-script (NY) | Opprettes |
| `data/veileder/sak10/{section}/` | Splittet output (NY) | Opprettes per paragraf |
| `data/veileder/tek17/{section}/` | Splittet output (NY) | Opprettes per paragraf |
| `scripts/build_hypergraph.py` | Hypergraf-bygging | Les fra undermappe eller fallback |
| `byggsok/classifier.py` | Guidance-loading | Les fra undermappe-fil direkte |

## Gjenbrukbar kode fra build_hypergraph.py

| Funksjon | Linje | Gjenbruk |
|----------|-------|----------|
| `_find_veil_boundaries()` | 3826-3904 | Boundary detection for veil_headers |
| `_find_header_boundaries()` | 4772-4816 | Boundary detection for headers strategy |
| `_LEDD_MAP` | 3819-3823 | Ordenstall → tall mapping |
| `_VEILEDNING_SPLIT_CONFIGS` | 3913-4606 | Komplett config for alle 42 paragrafer |
| `_BOKSTAV_CONFIGS` labels | 2958-3394 | Labels for sub-noder (titler) |
