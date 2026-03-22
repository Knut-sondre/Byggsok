# Prompt: Splitte-plan for forarbeid-proposisjon

> Brukes i steg 2 av prosess-malen i `tasks/lessons.md`.
> Send hele merknadkapitlet i én sending (<80 sider / ~60k tokens).
> For større proposisjoner (80-150 sider): del i 2-3 sendinger.
> Over 150 sider: del i ~50 siders blokker.
> Frontmatter-spesifikasjon: `tasks/plan-forarbeid-splitting.md` (steg 1b/1c)
> Splitte-script: `scripts/split_forarbeid.py`

## Instruksjoner til LLM

Du får et utdrag fra en norsk lovproposisjon (Ot.prp. eller Prop. L).
Teksten inneholder **paragrafmerknader** — spesialmerknadene til
enkeltparagrafer i loven, typisk fra proposisjonens kapittel om
«Merknader til de enkelte bestemmelser».

### Din oppgave

For **hver paragrafmerknad** du finner i teksten, returner et
JSON-objekt med metadata. Du skal **IKKE** returnere selve brødteksten —
bare informasjon som gjør at et script kan finne og klippe ut teksten.

### Output-format

Returner en JSON-array:

```json
[
  {
    "section_id": "pbl-1-8",
    "title": "Forbud mot tiltak m.v. langs sjø og vassdrag",
    "start_marker": "Bestemmelsen erstatter § 17-2 i dagens lov",
    "law": "pbl",
    "cross_references": ["pbl-1-6", "pbl-11-6", "pbl-12-4", "pbl-19-2"],
    "topics": ["strandsone", "byggeforbud", "vassdrag"]
  },
  {
    "section_id": "pbl-1-9",
    "title": "Forholdet til forvaltningsloven og klage",
    "start_marker": "Bestemmelsen erstatter gjeldende lovs § 15",
    "law": "pbl",
    "cross_references": ["pbl-1-7"],
    "topics": ["klage", "forvaltningsrett"]
  }
]
```

### Feltdefinisjoner

| Felt | Beskrivelse | Eksempel |
|------|-------------|---------|
| `section_id` | `{lov}-{paragraf}` i lowercase | `pbl-19-2`, `sak10-4-1`, `tek17-12-1` |
| `title` | Full paragraftittel, inkludert tekst som brytes over to linjer | `Forbud mot tiltak m.v. langs sjø og vassdrag` |
| `start_marker` | De første 6-10 ordene av brødteksten ETTER overskriften. Må være **verbatim** fra kilden — ikke omformuler. Velg en unik setning som ikke forekommer andre steder i dokumentet. | `Bestemmelsen erstatter § 17-2 i dagens lov` |
| `law` | Hvilken lov paragrafen tilhører | `pbl`, `sak10`, `tek17` |
| `cross_references` | Andre §§ som nevnes eksplisitt i teksten (jf. §, se §, etter §). Format: `{lov}-{paragraf}`. Inkluder bare §§ fra PBL/SAK10/TEK17, ikke fra andre lover. | `["pbl-11-6", "pbl-12-4"]` |
| `topics` | 1-4 tematiske nøkkelord som beskriver paragrafens innhold. Bruk eksisterende temaer fra listen under når mulig. | `["strandsone", "byggeforbud"]` |

### Regler

1. **Paragrafmerknader** begynner typisk med:
   - `Merknader til § X-Y Tittel`
   - `Merknad til § X-Y Tittel`
   - `Til § X-Y` (kortform i noen proposisjoner)

2. **Overskrifter over to linjer**: Hvis tittelen brytes over to linjer
   i kildeteksten, kombiner dem til én tittel.
   Eksempel: `Merknader til § 11-16 Innsigelse og vedtak av\ndepartementet`
   → title: `Innsigelse og vedtak av departementet`

3. **start_marker må være unik**: Velg de første ordene som er
   tilstrekkelig unike til at `text.find(marker)` gir nøyaktig én
   treff i hele dokumentet. Unngå generiske åpninger som «Bestemmelsen
   er ny» hvis flere §§ starter slik — ta med mer tekst.

4. **Ignorer kapittelhenvisninger** som «6.20 Bygningsdel og
   ulovlighetsoppfølging — Fremmes i egen proposisjon». Disse er
   IKKE paragrafmerknader.

5. **Ignorer generelle drøftinger** (proposisjonens kap. 5 e.l.)
   som diskuterer temaer uten å gi spesialmerknad per §.

6. **Underkapitler** (§ 20-1 bokstav a-k): Hvis proposisjonen har
   separate merknader per bokstav, lag separate entries med
   section_id som `pbl-20-1-a`, `pbl-20-1-b` osv.

### Eksisterende temaer i systemet

Bruk disse når de passer (du kan også foreslå nye):

```
soknadsplikt, unntak-soknadsplikt, dispensasjon, strandsone,
reguleringsplan, kommuneplan, avstand, garasje, tilbygg,
bruksendring, nabovarsling, tilgjengelighet, brann, energi,
plankrav, eksisterende-bygg, ulovlighetsoppfolging,
grad-av-utnytting, ferdigattest, tidsfrister, klage,
ansvarsrett, kontroll, tilsyn, konsekvensutredning,
medvirkning, planprosess, arealformaal, hensynssone,
innsigelse, midlertidig-forbud, statlig-planlegging,
refusjon, overgangsbestemmelser, forvaltningsrett,
tiltaksklasser, kvalifikasjonskrav
```

### To-kolonne-varsling

Hvis du oppdager at teksten ser ut til å komme fra en to-kolonne-side
(f.eks. setninger som stopper brått og fortsetter med urelatert tekst),
meld dette som en advarsel:

```json
{
  "_warning": "to-kolonne-korrupsjon",
  "approximate_location": "etter § 14-4, før § 15-1",
  "description": "Teksten ser sammenflettet ut fra to kolonner"
}
```

### Eksempel på input/output

**Input (utdrag):**
```
Merknader til § 1-8 Forbud mot tiltak m.v. langs sjø
og vassdrag
Bestemmelsen erstatter § 17-2 i dagens lov om for-
bud mot bygging og fradeling i 100-metersbeltet
langs sjøen. Bestemmelsene er utvidet til også å
omhandle vassdrag.
[... mer tekst ...]
Merknader § 1-9 Forholdet til forvaltningsloven og klage
Bestemmelsen erstatter gjeldende lovs § 15 første
[... mer tekst ...]
```

**Output:**
```json
[
  {
    "section_id": "pbl-1-8",
    "title": "Forbud mot tiltak m.v. langs sjø og vassdrag",
    "start_marker": "Bestemmelsen erstatter § 17-2 i dagens lov om for-",
    "law": "pbl",
    "cross_references": ["pbl-1-6", "pbl-11-6", "pbl-12-4", "pbl-19-2", "pbl-20-1", "pbl-20-4"],
    "topics": ["strandsone", "byggeforbud", "vassdrag"]
  },
  {
    "section_id": "pbl-1-9",
    "title": "Forholdet til forvaltningsloven og klage",
    "start_marker": "Bestemmelsen erstatter gjeldende lovs § 15 første",
    "law": "pbl",
    "cross_references": ["pbl-1-7"],
    "topics": ["klage", "forvaltningsrett"]
  }
]
```
