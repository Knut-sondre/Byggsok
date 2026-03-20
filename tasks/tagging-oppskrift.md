# Tagging-oppskrift: Alle kildetyper inn i hypergrafen

> Komplett oppskrift for kvalitetssikring og strukturering av rettskilder.
> Oppdatert: 2026-03-20

## Oversikt

| Del | Kildetype | Antall filer | Status | Frontmatter? |
|-----|-----------|-------------|--------|--------------|
| A | KDD-tolkningsuttalelser (eksisterende) | 704 | Har frontmatter — trenger QA | ✅ Finnes |
| B | Lovkommentar plandelen | 106 | Rå markdown — trenger alt | ❌ Mangler |
| C | Nye KDD-uttalelser 2024-2025 | ~50-100 | Må hentes + tagges | ❌ Mangler |
| D | Nye Sivilombudet-uttalelser | ~20-40 | Må hentes + tagges | ❌ Mangler |
| E | Prop. 115 L (2024-2025) | 1 | I incoming — trenger flytt | ⚠️ Delvis |
| F | DiBK-veiledning SAK10/TEK17 | ~237 | Må hentes + tagges | ❌ Mangler |

## Kodeendringer som trengs FØR tagging

### 1. Ny type i build_hypergraph.py (linje 28-36)

```python
FRONTMATTER_TYPE_TO_NODE_TYPE = {
    "lov": "law_text",
    "forskrift": "regulation_text",
    "forarbeid": "preparatory_work",
    "rundskriv": "circular",
    "veiledning": "guidance",
    "temaveileder": "topic_guide",
    "rettspraksis": "court_ruling",
    "lovkommentar": "legal_commentary",  # NY
}
```

### 2. Ny mappe i DATA_SCAN_DIRS (linje 40-47)

```python
DATA_SCAN_DIRS = [
    DATA_DIR / "lov",
    DATA_DIR / "forskrift",
    DATA_DIR / "forarbeider",
    DATA_DIR / "rundskriv",
    DATA_DIR / "rettspraksis",
    DATA_DIR / "veileder",
    DATA_DIR / "lovkommentar",  # NY
]
```

### 3. Ny relasjon (linje 1244-1257)

```python
elif fm_type == "lovkommentar":
    relation = "tolker"
```

### 4. Opprett målmappe

```bash
mkdir -p data/lovkommentar/plandelen
```

---

## Del A: Kvalitetssikring av eksisterende KDD-filer

**Mål:** Rette opp feil i frontmatter for 704 eksisterende KDD-tolkningsuttalelser.

### Lokasjon
- **Repo:** `data/tolkningsuttalelser/kdd/` (704 filer i 31 undermapper)

### Kjente feilmønstre (fra pilotkjøring)

1. **question_summary** — Ofte bare første setning av body, ikke det faktiske spørsmålet
2. **conclusion_summary** — Ofte "Håper dette ga svar" eller tilfeldig fotnote
3. **conclusions** — Kopierte fotnoter (`[5] Veileder H-2514 B...`), ikke rettslige konklusjoner
4. **topics** — Kan inneholde verdier utenfor taksonomien (`gebyr`, `forvaltningsrett`)
5. **law_sections** — Forveksler fvl § 35 med pbl § 35
6. **related** — Inneholder paragraf-referanser (`pbl-29-4`) istedenfor dokument-referanser

### Oppgaver per fil (11 punkter)

1. **question_summary** — Hva er spørsmålet? 1-2 setninger som fanger kjernen. Ikke første setning av body.
2. **conclusion_summary** — Departementets konklusjon/svar. 2-4 setninger.
3. **conclusions** — Array med 1-3 rettslige konklusjoner. Substansielle juridiske poenger, ikke fotnoter.
4. **topics** — KUN fra godkjent taksonomi (se under).
5. **law_sections** — §§ som drøftes *substansielt*. Format: `pbl-20-1`, `sak10-4-1`, `tek17-11-1`. Kun PBL/SAK10/TEK17. IKKE fvl, nml etc.
6. **Bokstav-presisering** — For brede §§ (`pbl-20-1`, `sak10-4-1` m.fl.): Spesifiser til bokstav hvis mulig (`pbl-20-1-a`).
7. **SAK10/TEK17-referanser** — §-refs i body som mangler i law_sections? Legg til hvis substansielt drøftet.
8. **status** — `gjeldende` med mindre PBL 1985-prinsipp ikke videreføres under PBL 2008.
9. **related** — Dokument-referanser (IKKE paragraf-refs). Format: `ot-prp-45-2007-2008`, `hr-2019-2396-a`, `kdd-2019-19-4726`.
10. **date** — Eksakt dato fra body (f.eks. «01.10.2024» → `2024-10-01`).
11. **short_title** — Fjern feltet.

### Godkjent taksonomi for topics (lukket liste)

```
LNF-omraade, ansvarsrett, arealformaal, avstand-hovedregel,
avstand-spesialtiltak, bortfall-av-tillatelse, brannsikkerhet,
bruksendring, bya, byggetillatelse, dispensasjon,
eksisterende-byggverk, enkeltvedtak, ferdigattest,
fordel-ulempe-vurdering, fradeling,
grad-av-utnytting, hensynssone, hovedombygging,
igangsettingstillatelse, infrastruktur-tilknytning, kommuneplan,
konsekvensutredning, legalitetsprinsippet, medvirkning,
midlertidig-brukstillatelse, midlertidig-forbud,
midlertidige-tiltak, naturfare, overgangsbestemmelser,
overtredelsesgebyr, parkering, plankrav, privatrettslig,
rammetillatelse, refusjon, reguleringsplan, rekkefolgekrav,
saksbehandling, seksjonering, soknadsplikt, statlig-planlegging,
strandsone, terrenginngrep, tilsyn, tiltaksbegrep, tiltaksklasse,
tvangsmulkt, ulovlighetsoppfoelging, universell-utforming,
unntak-soknadsplikt, utbyggingsavtale.
```

**Vanlige feil:** `forvaltningsrett` → bruk `saksbehandling`. `gebyr` → bruk `saksbehandling`.

### Svar-format per fil

```yaml
question_summary: "..."
conclusion_summary: "..."
conclusions:
  - "..."
topics: [...]
law_sections: [...]
related: [...]
date: "YYYY-MM-DD"
status: gjeldende
# Fjern short_title hvis det finnes
```

### Arbeidsflyt

- Behandle i batches (10-20 filer)
- For hver fil: les frontmatter + body → vurder 11 punkter → skriv endringer
- Hold oversikt over fremdrift (behandlet / 704)

---

## Del B: Lovkommentar plandelen — frontmatter fra scratch

**Mål:** Strukturere 106 lovkommentar-filer med frontmatter slik at de kommer inn i hypergrafen.

### Lokasjon
- **Kilde:** `data/incoming/kommentar-plandelen/` (18 kapittel-mapper, 106 filer)
- **Mål:** `data/lovkommentar/plandelen/`

### Nåværende format (ingen frontmatter)

```markdown
## Til § 12-1 Reguleringsplan

### § 12-1 Reguleringsplan

Reguleringsplan er et arealplankart med tilhørende bestemmelser...
```

### Påkrevd frontmatter-skjelett

```yaml
---
id: lovkommentar-pbl-{paragraf}
type: lovkommentar
title: "Lovkommentar til PBL § {paragraf} — {tittel}"
source_name: KDD
source_url: "https://www.regjeringen.no/no/dokumenter/lovkommentar-til-plandelen/..."
date: "2024-01-01"
last_verified: "2026-03-20"
status: gjeldende
law_sections:
  - pbl-{paragraf}
topics:
  - {topic1}
  - {topic2}
related: []
---
```

### Felt-spesifikasjoner

| Felt | Regel | Eksempel |
|------|-------|---------|
| `id` | `lovkommentar-pbl-{§}` | `lovkommentar-pbl-12-1` |
| `type` | Alltid `lovkommentar` | `lovkommentar` |
| `title` | `Lovkommentar til PBL § X-Y — {tittel}` | `Lovkommentar til PBL § 12-1 — Reguleringsplan` |
| `law_sections` | Primær-§ + §§ som drøftes substansielt i teksten | `[pbl-12-1, pbl-12-2, pbl-12-3]` |
| `topics` | Fra godkjent taksonomi (Del A) | `[reguleringsplan, plankrav]` |
| `related` | Dokumenter som nevnes (proposisjoner, dommer) | `[ot-prp-32-2007-2008]` |
| `source_name` | Alltid `KDD` | `KDD` |
| `status` | Alltid `gjeldende` (aktuell kommentarutgave) | `gjeldende` |

### Oppgaver per fil

1. **Parse paragrafnummer** fra filnavnet (`§12-01-reguleringsplan.md` → `pbl-12-1`)
2. **Bestem title** fra overskriften i filen
3. **Identifiser topics** fra innholdet — bruk godkjent taksonomi
4. **Finn kryssreferanser** — §§ nevnt i kommentarteksten → legg til i `law_sections`
5. **Finn dokumentreferanser** — proposisjoner, dommer nevnt → legg til i `related`
6. **Skriv frontmatter-blokk** øverst i filen
7. **Kopier til** `data/lovkommentar/plandelen/`

### Mappestruktur for mål

```
data/lovkommentar/
└── plandelen/
    ├── pbl-1-1-lovens-formaal.md
    ├── pbl-1-2-lovens-virkeomraade.md
    ├── ...
    └── pbl-19-4-dispensasjonsvedtakets-virkning.md
```

---

## Del C: Nye KDD-uttalelser 2024-2025

**Mål:** Hente og tagge nye KDD-uttalelser som ikke allerede finnes i repoet.

### Innhenting
Se `data/incoming/INNHENTINGSPROMPTER.md` for detaljert oppskrift.

### Frontmatter-skjelett (identisk med eksisterende KDD)

```yaml
---
id: kdd-{YYYY}-{saksnr}
type: tolkningsuttalelse
title: "{full tittel}"
summary: "KDD uttaler seg om: ..."
topics:
  - {topic1}
  - {topic2}
source_url: "https://www.regjeringen.no/no/dokumenter/..."
source_name: KDD
date: "{YYYY-MM-DD}"
last_verified: "{YYYY-MM-DD}"
status: gjeldende
issuer: KDD
case_reference: "{YY/NNNN-N}"
question_summary: "{faktisk spørsmål}"
conclusion_summary: "{faktisk konklusjon}"
law_sections:
  - {pbl-XX-Y}
related: []
conclusions:
  - "{rettslig konklusjon 1}"
  - "{rettslig konklusjon 2}"
---
```

### Kvalitetskrav (bruk Del A punkt 1-11)

Nye filer skal tagges med RIKTIG kvalitet fra start — unngå feilene i eksisterende filer:
- `question_summary`: Faktisk spørsmål, ikke første setning
- `conclusion_summary`: Faktisk konklusjon, ikke "Håper dette ga svar"
- `conclusions`: Rettslige poenger, ikke fotnoter
- `topics`: KUN fra godkjent taksonomi
- `law_sections`: Kun PBL/SAK10/TEK17, med bokstav-presisering der mulig
- `related`: Dokumentreferanser, IKKE §-referanser

### Plassering
```
data/tolkningsuttalelser/kdd/{topic-mappe}/{id}.md
```

---

## Del D: Nye Sivilombudet-uttalelser

Identisk med Del C, men:

```yaml
---
id: som-{YYYY}-{saksnr}
type: tolkningsuttalelse
source_name: Sivilombudet
issuer: Sivilombudet
---
```

### Plassering
```
data/tolkningsuttalelser/sivilombudet/{id}.md
```

---

## Del E: Prop. 115 L (2024-2025)

### Status
Filen finnes i `data/incoming/` — må verifiseres og flyttes.

### Sjekkliste
1. Verifiser at frontmatter har `type: forarbeid`
2. Verifiser `law_sections` — denne proposisjonen endrer 48 PBL-§§
3. Legg til alle berørte §§ i `law_sections`
4. Flytt til `data/forarbeider/prop-115-l-2024-2025.md`
5. Rebuild hypergraf

---

## Del F: DiBK-veiledning SAK10/TEK17

**Mål:** Hente DiBK-veiledninger for alle SAK10 (104) og TEK17 (133) paragrafer.

### Frontmatter-skjelett

```yaml
---
id: dibk-veiledning-{lov}-{paragraf}
type: veiledning
title: "DiBK veiledning til {LOV} § {paragraf} — {tittel}"
source_name: DiBK
source_url: "https://dibk.no/regelverk/..."
date: "{YYYY-MM-DD}"
last_verified: "{YYYY-MM-DD}"
status: gjeldende
law_sections:
  - {sak10-X-Y}
topics:
  - {topic}
related: []
---
```

### Viktig
- `type: veiledning` finnes allerede i build_hypergraph.py
- Relasjon blir `veileder` (allerede implementert)
- Ingen kodeendringer nødvendig for denne kildetypen

### Plassering
```
data/veileder/dibk-sak10/sak10-{paragraf}.md
data/veileder/dibk-tek17/tek17-{paragraf}.md
```

---

## Prioritert rekkefølge

1. **Del A** — KDD QA (704 filer) — størst umiddelbar forbedring av eksisterende data
2. **Del B** — Lovkommentar (106 filer) — ny kildetype, krever kodeendring først
3. **Del E** — Prop. 115 L — én fil, raskt ferdig
4. **Del C** — Nye KDD 2024-2025 — utvidelse av eksisterende data
5. **Del F** — DiBK-veiledninger — stort volum, men `veiledning`-type finnes
6. **Del D** — Nye Sivilombudet — lavest prioritet

---

## Verifikasjon etter tagging

Etter at filer er tagget og plassert:

```bash
# 1. Rebuild hypergraf
python scripts/build_hypergraph.py

# 2. Sjekk Eckhoff-metrikker (bør øke)
python scripts/diagnose_hypergraph.py

# 3. Kjør benchmark
python tests/test_broad_benchmark.py

# 4. Stikkprøve — søk etter en § som ble beriket
python -m byggsok.cli section 12-1
```

### Forventede forbedringer

| Metrikk | Baseline | Etter Del A+B | Etter alle |
|---------|----------|---------------|------------|
| eckhoff_avg_depth | 3.52 | ~3.8 | ~4.2 |
| eckhoff_3plus_pct | 66.5% | ~72% | ~80% |
| Noder | 2283 | ~2390 | ~2600 |
