# P4 — Konverteringsplan: SAK10 og sivilombudet → data/

> **Mål:** Konvertere tolkningsuttalelser fra `tolkningsuttalelser/SAK10/` (27 filer)
> og `tolkningsuttalelser/sivilombudet/` (261 filer) til strukturert format med
> YAML-frontmatter under `data/`, etter samme mønster som `data/tolkningsuttalelser/kdd/`.
>
> **Prinsipp:** Rå-filene beholdes som referansemateriale. Hypergrafen peker til de nye
> strukturerte filene i `data/`.

---

## 1. Nåværende format — SAK10 (27 filer)

### _index.yaml
Plassering: `tolkningsuttalelser/SAK10/_index.yaml`

**Themes-seksjon** med 7 temaer, hver med `title`, `description`, `paragraphs`.

**Files-seksjon** med metadata per fil:

| Felt | Eksempel | Kommentar |
|------|----------|-----------|
| `title` | `"§ 12-2 - Ansvarlig søkers samordningsansvar"` | Full tittel |
| `theme` | `ansvarsrett` | Enkelt tema (unntaksvis `themes:` som liste) |
| `reference` | `"16/1609-2"` | Saksnummer/referanse (noen ganger tom `""`) |
| `source` | `https://www.regjeringen.no/...` | URL til regjeringen.no |

### Markdown-filer (id*.md)
Format:
```markdown
# § 12-2 Departementets tolkingsuttalelse - ...

**Kilde:** https://www.regjeringen.no/...
**Referanse:** 16/1609-2

---

[Ren brødtekst, rå HTML-scrape fra regjeringen.no]
[Inneholder ofte støy: "Aktiver Javascript...", "Mottaker:", "Vår referanse:"]
```

**Observasjoner:**
- Ingen YAML-frontmatter — metadata er i inline markdown-format
- Brødteksten er en direkte scrape og inneholder UI-støy fra regjeringen.no
- Noen filer mangler `reference`-feltet
- Filnavn følger regjeringen.no sin id-konvensjon: `id2548448.md`

---

## 2. Nåværende format — Sivilombudet (261 filer)

### _index.yaml
Plassering: `tolkningsuttalelser/sivilombudet/_index.yaml`

**Themes-seksjon** med 15 temaer (dispensasjon, søknadsplikt, unntak-søknadsplikt,
saksbehandling, ulovlighetsoppfølging, avstand-hovedregel, strandsone,
bortfall-av-tillatelse, naturfare, tilsyn, fradeling, estetikk,
infrastruktur-tilknytning, midlertidige-tiltak, gebyr).

**Files-seksjon** med metadata per fil:

| Felt | Eksempel | Kommentar |
|------|----------|-----------|
| `title` | `"Asker kommunes saksbehandlingstid..."` | Lang beskrivende tittel |
| `reference` | `2025/171` | Saksnummer |
| `source` | `https://www.sivilombudet.no/uttalelser/...` | URL til sivilombudet.no |
| `theme`/`themes` | `saksbehandling` eller liste | Kan være enkelt eller fler |

### Markdown-filer (somb_YYYY_NNNN.md)
Format:
```markdown
# [Lang tittel - ofte inkluderer hele sammendraget]

**Saksnummer:** 2006/1631
**Dato:** 24.01.2008
**Kilde:** Sivilombudet
**URL:** https://www.sivilombudet.no/uttalelser/...
**PBL-referanser:** plan- og bygningsloven § 67, ...

---

[Fulltekst av uttalelsen — svært lange dokumenter, opptil 100+ linjer]
```

**Observasjoner:**
- Ingen YAML-frontmatter — metadata er i inline markdown-format
- Dato er tilgjengelig i formatet `DD.MM.YYYY`
- PBL-referanser er ekstrahert som fritekst-strenger
- Temaer er automatisk tildelt via `convert_sivilombudet.py` basert på PBL-referanser
- Uttalelsene er *svært lange* (gjennomsnittlig 5000-10000 ord)
- Filnavn: `somb_YYYY_NNNN.md` basert på saksnummer

---

## 3. Mål-format (KDD-referanse)

Plassering: `data/tolkningsuttalelser/kdd/<tema>/<filnavn>.md`

### YAML-frontmatter-skjema

```yaml
---
id: kdd-2024-24-797                    # Unik ID
type: tolkningsuttalelse                # Fast verdi
title: "Full tittel"                    # Tittel
short_title: "Kort tittel..."          # Forkortet tittel for visning
summary: >                             # Kort sammendrag (2-3 setninger)
  ...
topics:                                # Temakategorier (liste)
  - søknadsplikt
  - dispensasjon
source_url: https://...                # Kildelenke
source_name: KDD                       # Kildeinstitusjon
date: "2024-01-01"                     # Dato (ISO-format)
last_verified: "2026-02-23"            # Sist verifisert
status: gjeldende                      # Status
issuer: KDD                            # Utgiver
case_reference: "24_797"               # Saksnummer/referanse
question_summary: >                    # Kort sammendrag av spørsmålet
  ...
conclusion_summary: >                  # Kort sammendrag av konklusjonen
  ...
law_sections:                          # PBL-seksjoner (strukturert)
  - pbl-20-2
  - pbl-11-6
related: []                            # Relaterte dokumenter
---

# Tittel

> **Merk**: Denne filen er en strukturert gjengivelse...

[Brødtekst]
```

### Mappestruktur
Filene er organisert etter tema i undermapper:
```
data/tolkningsuttalelser/kdd/
├── ansvarsrett/
├── avstand-hovedregel/
├── bruksendring/
├── byggesak/
├── dispensasjon/
└── ...
```

---

## 4. Gap-analyse

### 4.1 SAK10 → mål-format

| Frontmatter-felt | Tilgjengelig i rå? | Kilde | Metode |
|---|---|---|---|
| `id` | ✅ | Filnavn (`id2548448`) | Automatisk: `sak10-{id}` |
| `type` | — | Konstant | `tolkningsuttalelse` |
| `title` | ✅ | `_index.yaml → title` | Direkte mapping |
| `short_title` | ❌ | — | Automatisk: trunkér til ~80 tegn |
| `summary` | ❌ | — | **LLM kreves** eller ekstraher fra brødtekst |
| `topics` | ✅ | `_index.yaml → theme/themes` | Direkte mapping |
| `source_url` | ✅ | `_index.yaml → source` | Direkte mapping |
| `source_name` | — | Konstant | `KDD` (regjeringen.no) |
| `date` | ⚠️ | Kan noen ganger utledes fra referanse | Heuristikk: `16/1609-2` → `2016` |
| `last_verified` | — | Sett til konverteringsdato | Automatisk |
| `status` | — | Anta gjeldende | `gjeldende` |
| `issuer` | — | Konstant | `KDD` |
| `case_reference` | ✅ | `_index.yaml → reference` | Direkte (noen er tomme) |
| `question_summary` | ❌ | — | **LLM kreves** eller heuristikk |
| `conclusion_summary` | ❌ | — | **LLM kreves** eller heuristikk |
| `law_sections` | ⚠️ | Kan parses fra tittel (`§ 12-2`) | Regex-ekstraksjon |
| `related` | ❌ | — | Tom liste initialt |

**Opprydding av brødtekst:** Må fjerne UI-støy fra regjeringen.no-scrape
(«Aktiver Javascript...», «Mottaker:»-blokker osv.).
Eksisterende `clean_text()` i `convert_raw_kdd_to_structured.py` kan gjenbrukes.

### 4.2 Sivilombudet → mål-format

| Frontmatter-felt | Tilgjengelig i rå? | Kilde | Metode |
|---|---|---|---|
| `id` | ✅ | Filnavn (`somb_2006_1631`) | Automatisk: `somb-{filnavn}` |
| `type` | — | Konstant | `tolkningsuttalelse` |
| `title` | ✅ | `_index.yaml → title` / md-overskrift | Direkte mapping |
| `short_title` | ❌ | — | Automatisk: trunkér til ~80 tegn |
| `summary` | ⚠️ | Noen har kort oppsummering i tittelfeltet | **LLM anbefalt** — tekstene er svært lange |
| `topics` | ✅ | `_index.yaml → theme/themes` | Direkte mapping |
| `source_url` | ✅ | `_index.yaml → source` / md URL | Direkte mapping |
| `source_name` | — | Konstant | `Sivilombudet` |
| `date` | ✅ | Markdown: `**Dato:** 24.01.2008` | Parse `DD.MM.YYYY` → ISO |
| `last_verified` | — | Sett til konverteringsdato | Automatisk |
| `status` | — | Anta gjeldende | `gjeldende` |
| `issuer` | — | Konstant | `Sivilombudet` |
| `case_reference` | ✅ | `_index.yaml → reference` / md saksnummer | Direkte mapping |
| `question_summary` | ❌ | — | **LLM kreves** — brødteksten er lang og juridisk |
| `conclusion_summary` | ❌ | — | **LLM kreves** — se etter «Ved avslutningen...» |
| `law_sections` | ✅ | `PBL-referanser`-feltet | Regex + `extract_pbl_sections()` |
| `related` | ❌ | — | Tom liste initialt |

**Spesiell utfordring:** Sivilombudet-uttalelsene er svært lange (5000-10000+ ord).
For `summary`, `question_summary` og `conclusion_summary` er LLM-ekstraksjon
den mest pålitelige metoden. Alternativt kan en heuristisk tilnærming gi delvis
resultat ved å lete etter faste fraser som «Ved avslutningen av saken uttalte jeg:»
og «Ombudsmannen kom til at...».

---

## 5. Konverteringsstrategi

### 5.1 SAK10 (27 filer) — `scripts/convert_sak10_to_structured.py`

**Tilnærming:** Deterministisk skript + valgfri LLM-berikelse.

**Steg 1: Basis-konvertering (uten LLM)**
1. Les `_index.yaml` for metadata (title, theme, reference, source)
2. Les hver `id*.md`, fjern UI-støy med `clean_text()` (gjenbruk fra KDD-skriptet)
3. Ekstraher `date` fra `reference`-feltet (f.eks. `16/1609-2` → `2016`)
4. Ekstraher `law_sections` fra tittel med regex (`§ 12-2` → `sak10-12-2`)
5. Generer `short_title` ved trunkering
6. Sett `summary` = første meningsfulle avsnitt (heuristikk)
7. Sett `question_summary` og `conclusion_summary` = tom streng
8. Skriv til `data/tolkningsuttalelser/sak10/<tema>/<filnavn>.md`

**Steg 2: LLM-berikelse (valgfritt)**
- Kjør Haiku over brødteksten for å generere:
  - `summary` (2-3 setninger)
  - `question_summary` (1 setning)
  - `conclusion_summary` (1 setning)
- Estimert kostnad: ~27 kall × ~2000 tokens = ~54K tokens ≈ $0.01

**Output-struktur:**
```
data/tolkningsuttalelser/sak10/
├── ansvarsrett/
├── bruksendring/
├── fradeling/
├── midlertidige-tiltak/
├── saksbehandling/
├── ulovlighetsoppfoelging/
└── unntak-soknadsplikt/
```

**ID-konvensjon:** `sak10-{regjeringen-id}` (f.eks. `sak10-id2548448`)

**Filnavnkonvensjon:** `{referanse}.md` (f.eks. `16-1609-2.md`), eller
`{id}.md` for filer uten referanse.

### 5.2 Sivilombudet (261 filer) — `scripts/convert_sivilombudet_to_structured.py`

**Tilnærming:** Deterministisk skript + LLM-berikelse (sterkt anbefalt).

**Steg 1: Basis-konvertering (uten LLM)**
1. Les `_index.yaml` for metadata (title, themes, reference, source)
2. Les hver `somb_*.md`, parse inline metadata:
   - `**Dato:** DD.MM.YYYY` → ISO-dato
   - `**Saksnummer:** YYYY/NNNN` → case_reference
   - `**PBL-referanser:**` → law_sections
3. Ekstraher brødtekst (alt etter `---`-skillelinjen)
4. Generer `short_title` ved trunkering
5. Sett `summary` = første avsnitt av brødtekst (heuristikk, lav kvalitet)
6. Skriv til `data/tolkningsuttalelser/sivilombudet/<tema>/<filnavn>.md`

**Steg 2: LLM-berikelse (sterkt anbefalt)**
- Sivilombudet-uttalelsene er svært lange og juridisk komplekse
- Heuristisk ekstraksjon av `summary`/`question_summary`/`conclusion_summary`
  gir lav kvalitet for denne kilden
- Kjør Haiku med instruksjon om å ekstrahere:
  - `summary` (2-3 setninger)
  - `question_summary` (1 setning om hva saken gjaldt)
  - `conclusion_summary` (1 setning om ombudets konklusjon)
- Estimert kostnad: ~261 kall × ~5000 tokens = ~1.3M tokens ≈ $0.33
- **Optimaliseringstips:** Bruk batch-API for å redusere kostnad med 50%

**Output-struktur:**
```
data/tolkningsuttalelser/sivilombudet/
├── avstand-hovedregel/
├── bortfall-av-tillatelse/
├── dispensasjon/
├── estetikk/
├── fradeling/
├── gebyr/
├── infrastruktur-tilknytning/
├── midlertidige-tiltak/
├── naturfare/
├── saksbehandling/
├── soknadsplikt/
├── strandsone/
├── tilsyn/
├── ulovlighetsoppfoelging/
└── unntak-soknadsplikt/
```

**ID-konvensjon:** `somb-{år}-{saksnr}` (f.eks. `somb-2006-1631`)

**Filnavnkonvensjon:** `{saksnummer}.md` (f.eks. `2006-1631.md`)

**Filer med flere temaer:** Plasseres i mappen for det første temaet, med alle
temaer listet i `topics`-feltet. Evt. duplikat-lenker fra andre temamapper
(som for KDD).

---

## 6. Gjenbrukbare komponenter

Fra eksisterende kode kan følgende gjenbrukes:

| Komponent | Kilde | Brukes til |
|---|---|---|
| `clean_text()` | `convert_raw_kdd_to_structured.py` | Fjerne UI-støy |
| `extract_summary()` | `convert_raw_kdd_to_structured.py` | Heuristisk sammendrag |
| `SECTION_TO_THEME` | `convert_sivilombudet.py` | Tema-inferens fra PBL-ref |
| `extract_pbl_sections()` | `convert_sivilombudet.py` | Parse PBL-referanser |
| `parse_dato()` | `convert_sivilombudet.py` | Datokonvertering |

---

## 7. Prioritering og rekkefølge

1. **SAK10 først** (27 filer) — Lavere volum, enklere å validere
2. **Sivilombudet deretter** (261 filer) — Krever mer arbeid med LLM-berikelse
3. **Oppdater build_hypergraph.py** — Les fra de nye `data/`-filene
4. **Valider** — Sjekk at hypergrafen får riktige lenker

---

## 8. Risiko og beslutningspunkter

| Risiko | Konsekvens | Mitigering |
|---|---|---|
| LLM-generert summary er upresis | Feil i hypergrafen | Manuell stikkprøvekontroll |
| Filer med flere temaer → duplikatfiler | Inkonsistens | Én fil per uttalelse, primærtema styrer mappe |
| Tomme `reference`-felt i SAK10 | Manglende case_reference | Bruk regjeringen.no-id som fallback |
| Datoformat varierer | Feil i sortering | Sett til `YYYY-01-01` når kun årstall er kjent |

---

## 9. Sjekkliste for ferdigstillelse

- [ ] Opprett `scripts/convert_sak10_to_structured.py`
- [ ] Opprett `scripts/convert_sivilombudet_to_structured.py`
- [ ] Kjør SAK10-konvertering og valider output (27 filer)
- [ ] Kjør sivilombudet-konvertering og valider output (261 filer)
- [ ] Oppdater `build_hypergraph.py` til å lese fra `data/tolkningsuttalelser/sak10/` og `data/tolkningsuttalelser/sivilombudet/`
- [ ] Kjør `build_hypergraph.py` og verifiser at hypergrafen er komplett
- [ ] Oppdater `CLAUDE.md` med nye stier og nøkkeltall
- [ ] Commit med beskrivende melding

---

**Sist oppdatert:** 2026-02-24
