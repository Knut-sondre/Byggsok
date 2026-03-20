# Tagging-oppskrift: Alle kildetyper inn i hypergrafen

> Komplett oppskrift for kvalitetssikring og strukturering av rettskilder.
> Oppdatert: 2026-03-20

## Referansefiler

| Fil | Rolle |
|-----|-------|
| `data/FRONTMATTER_TEMPLATES.md` | **Definisjon** av alle felt per dokumenttype (obligatoriske + valgfrie) |
| `scripts/conversion_utils.py` | `write_structured_file()` — **kanonisk funksjon** for å skrive frontmatter |
| `scripts/classify_kdd_bulk.py` | `_write_frontmatter()` — enklere variant med `yaml.dump()` |
| `scripts/enrich_metadata_2bc.py` | Eksempel på oppdatering av eksisterende frontmatter |
| `scripts/build_hypergraph.py` | `_parse_frontmatter()` — **parser** som leser frontmatter (linje 810) |

## Hvordan frontmatter skrives korrekt

### Metode 1: `write_structured_file()` (anbefalt for nye filer)

Bruk `scripts/conversion_utils.py:write_structured_file()` for deterministisk
feltrekkefølge og korrekt escaping:

```python
from scripts.conversion_utils import write_structured_file

frontmatter = {
    "id": "kdd-2024-24-1234-2",
    "type": "tolkningsuttalelse",
    "title": "Om søknadsplikt for terrenginngrep",
    "short_title": "Søknadsplikt terrenginngrep",
    "summary": "KDD vurderer om terrenginngrepet utløser søknadsplikt etter pbl § 20-1 bokstav k.",
    "topics": ["soknadsplikt", "terrenginngrep"],
    "concepts": ["terrenginngrep", "vesentlig endring"],
    "source_url": "https://www.regjeringen.no/no/dokumenter/...",
    "source_name": "KDD",
    "date": "2024-10-01",
    "last_verified": "2026-03-20",
    "status": "gjeldende",
    "issuer": "KDD",
    "case_reference": "24/1234-2",
    "law_sections": ["pbl-20-1-k", "sak10-4-1"],
    "related": [],
    "conclusions": ["Terrenginngrep over 3 meter krever søknad."],
}

body = "Vi viser til henvendelse av ..."
write_structured_file(frontmatter, body, Path("data/tolkningsuttalelser/kdd/soknadsplikt/2024-24-1234-2.md"))
```

Funksjonen håndterer:
- Feltrekkefølge (id → type → title → ... → conclusions → ---)
- Quoting av titler med `"`
- Block scalar (`>`) for summary/question_summary/conclusion_summary
- Lister med `- ` for topics/concepts/law_sections/related/conclusions
- Datoer i quotes (`'2024-10-01'`)
- UTF-8 encoding

### Metode 2: `yaml.dump()` (for oppdatering av eksisterende filer)

Bruk denne for å oppdatere felt i filer som allerede har frontmatter:

```python
import yaml
from pathlib import Path

def update_frontmatter(md_path: Path, updates: dict) -> None:
    """Oppdater spesifikke felt i eksisterende frontmatter."""
    content = md_path.read_text(encoding="utf-8")
    if not content.startswith("---"):
        raise ValueError(f"Ingen frontmatter i {md_path}")

    parts = content.split("---", 2)
    fm = yaml.safe_load(parts[1])
    body = parts[2].lstrip("\n")

    fm.update(updates)

    # Fjern felt som skal slettes (verdi = None)
    fm = {k: v for k, v in fm.items() if v is not None}

    fm_yaml = yaml.dump(
        fm,
        allow_unicode=True,
        default_flow_style=False,
        sort_keys=False,
        width=120,
    )
    md_path.write_text(f"---\n{fm_yaml}---\n{body}", encoding="utf-8")


# Eksempel: oppdater question_summary og fjern short_title
update_frontmatter(Path("data/tolkningsuttalelser/kdd/.../fil.md"), {
    "question_summary": "Kan kommunen stille krav om nabosamtykke?",
    "short_title": None,  # Fjernes
})
```

### Metode 3: Manuell redigering (for små batches)

YAML frontmatter følger dette mønsteret:

```yaml
---
id: kdd-2024-24-1234-2
type: tolkningsuttalelse
title: "Tittel med spesialtegn: §, « og »"
summary: >
  Sammendrag over flere linjer. Innrykk med 2 mellomrom
  etter >-markøren. Blank linje avslutter blokken.
topics:
  - soknadsplikt
  - terrenginngrep
law_sections:
  - pbl-20-1-k
date: '2024-10-01'
status: gjeldende
conclusions:
  - "Terrenginngrep over 3 meter krever søknad."
---

Resten av filen er body-tekst i markdown.
```

**Viktige YAML-regler:**
- `---` på egen linje åpner og lukker frontmatter
- Datoer MÅ quotes (`'2024-10-01'`) — ellers tolker YAML de som tall
- Titler med `:`, `#`, `§` etc. MÅ quotes
- Lister: `- verdi` med 2 mellomrom innrykk
- Tom liste: `related: []`
- Block scalar: `>` + innrykk på neste linje(r)
- Ingen tabulatorer — kun mellomrom

### Validering

`build_hypergraph.py:_parse_frontmatter()` (linje 810) er parseren som
leser frontmatter. Den krever minimum `id` og `type`. Test at filen
parses korrekt:

```python
from scripts.build_hypergraph import _parse_frontmatter
fm = _parse_frontmatter(Path("din-fil.md"))
assert fm is not None
assert "id" in fm
assert "type" in fm
```

Se `data/FRONTMATTER_TEMPLATES.md` for komplett feltoversikt per
dokumenttype med obligatoriske vs. valgfrie felt.

---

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
