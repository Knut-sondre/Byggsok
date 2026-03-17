# Plan: SAK10/TEK17 oppdeling etter ledd og bokstav

> **Status**: Planlagt
> **Branch**: `claude/plan-sak-10-breakdown-Mhyxl`
> **Dato**: 2026-03-17

---

## 1. Problemstilling

### Hva skjer i dag

Når en bruker spør f.eks. *"Trenger jeg ferdigattest for garasje?"* (→ SAK10 §8-1):

1. Klassifisereren returnerer `lov:sak10§8-1` (hele paragrafen)
2. `read_section_texts()` laster hele §8-1 forskriftstekst (~3-4k tegn)
3. DiBK-veiledningen (25k tegn) trunceres til `guidance_max_chars` (3-5k)
4. Trunceringen tar fra toppen → brukerens spørsmål om bokstav c
   (ferdigattest for riving) ligger kanskje ved posisjon 15k → **aldri vist**

### Konsekvens

Systemet har veiledningen, men leverer den ikke til riktig kontekst.
Brukeren får et generelt svar basert på forskriftsteksten alene, uten
den detaljerte praktiske tolkningen fra DiBK som ofte er det mest
verdifulle for brukeren.

### Referanseimplementasjon: §4-1

SAK10 §4-1 er allerede splittet i bokstav-sub-noder (`lov:sak10§4-1-a`
til `lov:sak10§4-1-f` + `gen`) med 21 per-bokstav guidance-noder.
Dette fungerer godt — spørsmål om garasje treffer bokstav a, og kun
bokstav a's veiledning lastes.

---

## 2. Målbilde

### Brukeropplevelse (etter)

Spørsmål: *"Trenger jeg ferdigattest for garasje?"*

1. Klassifiserer → `lov:sak10§8-1` (eller direkte `lov:sak10§8-1-a`)
2. Sub-node-matching via nøkkelord → bokstav a er mest relevant
3. `read_section_texts()` laster:
   - §8-1 forskriftstekst (hele, ~3k tegn)
   - DiBK-veiledning **kun for bokstav a** (~3-5k tegn)
4. Brukeren får presis veiledning om ferdigstillelse for søknadspliktige tiltak

### Målbare suksesskriterier

| Metrikk | Nåverdi | Mål |
|---------|---------|-----|
| Gjennomsnittlig veiledning-relevans per spørsmål | ~30% (mye irrelevant tekst) | >70% |
| Veilednings-truncering (andel kuttet) | ~80% for store filer | <30% per sub-seksjon |
| Benchmark recall | 77% | ≥77% (ingen regresjon) |
| Eckhoff snittdybde | 3.52 | ≥3.52 |

---

## 3. Arkitekturoversikt

### Tre lag som må endres

```
┌─────────────────────────────────────────────────┐
│  LAG 1: Hypergraf-struktur                      │
│  Nye sub-noder: lov:sak10§X-Y-a, -b, -c, ...   │
│  Nye guidance-noder: data:dibk-veil-sak10-X-Y-a │
│  Dokument → bokstav mapping-filer               │
├─────────────────────────────────────────────────┤
│  LAG 2: Klassifisering og levering              │
│  read_section_texts() sub-node-aware            │
│  _load_guidance_text() per bokstav              │
│  classify_source_priority() uendret             │
├─────────────────────────────────────────────────┤
│  LAG 3: Søk og rangering                        │
│  Sub-node expansion (allerede implementert)     │
│  Bokstav keyword boost (allerede implementert)  │
│  Guidance-injeksjon (allerede implementert)     │
└─────────────────────────────────────────────────┘
```

**Lag 3 er allerede generalisert** fra §4-1 og §20-1-arbeidet.
Hovedarbeidet er i lag 1 (datastruktur) og lag 2 (levering).

---

## 4. Splitting-strategier — detaljert analyse

### 4A. Bokstav-splitting (`a)`, `b)`, `c)`, ...)

**Brukes for:** §4-3, §8-1, §5-4, §10-1, §12-3, §16-1, §11-1

**Mønster i veiledningsfilene:**

```markdown
a) Offentlige veganlegg med tilhørende ...

Veiledning til første ledd bokstav a

Detaljert veiledning her...

b) Vannkraftanlegg og ...
```

**Splitting-strategi:**

1. **Primær regex**: `^[a-z]\)\s+` (bokstav + parentes ved linjestart)
2. **Alternativ regex**: `^[a-z]\.\s+` (bokstav + punktum, brukt i §10-1)
3. **Veilednings-seksjon**: `Veiledning til .* bokstav [a-z]` fanger
   den tilhørende veiledningen og kobler den til riktig bokstav
4. **Generell intro**: Alt FØR første bokstav-match → `intro`-node

**Utfordringer:**

- Noen filer bruker `a)` (§4-3, §8-1, §5-4), andre `a.` (§10-1)
- Veilednings-seksjoner bruker "første ledd", "andre ledd", "tredje ledd"
  → må parse ledd-kontekst for riktig kobling
- Noen bokstaver har sub-struktur (nummererte punkter under seg)

**Løsning — generalisert parser:**

```python
def _split_by_bokstav(text: str, config: dict) -> list[dict]:
    """Split veiledningstekst på bokstav-grenser.

    Config:
        pattern: "paren" | "dot"  (a) vs a.)
        ledd_context: "første" | "andre" | "tredje" | None
        include_veiledning_headers: bool  (fang "Veiledning til..." seksjoner)

    Returns:
        [{"key": "a", "text": "...", "title": "..."}, ...]
    """
```

### ~~4B. Nummer-splitting~~ (UTGÅR)

> **Konklusjon (2026-03-17):** Analyse av TEK17-filene viser at begge
> forskrifter bruker **samme hierarki**: ledd → bokstav → (nummer).
> Nummererte punkter i TEK17 (f.eks. sikkerhetsklasser F1/F2/F3 i §7-2)
> er informasjonsinnhold i tabellform innenfor et ledd — ikke
> hierarkiske strukturpunkter på linje med bokstaver.
>
> Nummer-splitting som egen strategi utgår. Nummererte underpunkter
> innenfor en bokstav beholdes inline i bokstavens tekst-segment
> (som allerede gjøres for §4-1 bokstav e og f).

### 4C. Header-splitting (`## `, `### `, `#### `)

**Brukes for:** TEK17 §11-8 (38 deler), TEK17 §11-17 (16 deler)

**Mønster:**

```markdown
#### Avstand mellom byggverk – veiledning

Tekst her...

#### Brannklasser

Mer tekst...
```

**Splitting-strategi:**

1. **Regex**: `^#{2,4}\s+(.+)$` (markdown headers)
2. **Tittel fra header** brukes direkte som label og nøkkelord-kilde
3. **Hierarki**: `##` > `###` > `####` — split på høyeste relevante nivå

**Utfordring:** Header-nivåer varierer mellom filer. Noen bruker `####`
for hovedseksjoner, andre bruker `##`.

**Løsning:**

```python
def _split_by_headers(text: str, config: dict) -> list[dict]:
    """Split på markdown-headers.

    Config:
        level: int  (2, 3, eller 4 — hvilket header-nivå å splitte på)
        min_section_chars: int  (ignorer for små seksjoner)
    """
```

### 4D. Ledd-splitting (funksjon/rolle-basert)

**Brukes for:** §13-5 (101k — størst fil)

**Mønster — §13-5 spesifikt:**

```markdown
#### Ansvarlig søker, tiltaksklasse 1

Krav og veiledning...

#### a.1 – Arkitekturprosjektering, tiltaksklasse 1

Krav og veiledning...
```

**Struktur:**

```
§13-5
├── Ansvarlig søker (3 tiltaksklasser)
├── Fagområde a: Arkitektur (3 tiltaksklasser)
├── Fagområde b: Veg (3 tiltaksklasser)
├── ... (18 fagområder totalt)
└── Fagområde r: Miljøsanering (3 tiltaksklasser)
```

**Splitting-strategi:**

1. **Nivå 1**: Split på fagområde-bokstav (a–r) → 18+1 noder
2. **Ikke split videre** på tiltaksklasse (1/2/3 hører sammen per fagområde)
3. **Node-ID**: `data:dibk-veil-sak10-13-5-soker`, `data:dibk-veil-sak10-13-5-a`, etc.

**Løsning:**

```python
def _split_by_ledd(text: str, config: dict) -> list[dict]:
    """Split på funksjon/rolle/fagområde.

    Config:
        sections: list[dict]  (eksplisitt definerte seksjonsgrenser)
    """
```

---

## 5. Generalisert splitting-system

### 5.1 Konfigurasjon

Én sentral konfig-liste erstatter per-paragraf funksjoner:

```python
_VEILEDNING_SPLIT_CONFIGS = [
    # Fase 1: Høy brukerverdi
    {
        "file": "data/veileder/sak10/sak10-4-3.md",
        "parent_id": "lov:sak10§4-3",
        "strategy": "bokstav",
        "pattern": "paren",       # a), b), c)
        "bokstaver": "a-h",       # 8 bokstaver
    },
    {
        "file": "data/veileder/sak10/sak10-8-1.md",
        "parent_id": "lov:sak10§8-1",
        "strategy": "bokstav",
        "pattern": "paren",
        "bokstaver": "a-c",       # 3 bokstaver + ledd-veiledning
    },
    {
        "file": "data/veileder/sak10/sak10-5-4.md",
        "parent_id": "lov:sak10§5-4",
        "strategy": "bokstav",
        "pattern": "paren",
        "bokstaver": "a-m",       # 13 bokstaver
    },
    # Fase 2: Middels brukerverdi
    {
        "file": "data/veileder/sak10/sak10-10-1.md",
        "parent_id": "lov:sak10§10-1",
        "strategy": "bokstav",
        "pattern": "dot",         # a., b., c., d.
        "bokstaver": "a-d",
    },
    {
        "file": "data/veileder/sak10/sak10-16-1.md",
        "parent_id": "lov:sak10§16-1",
        "strategy": "bokstav",
        "pattern": "paren",
        "bokstaver": "a-h",
    },
    {
        "file": "data/veileder/sak10/sak10-13-5.md",
        "parent_id": "lov:sak10§13-5",
        "strategy": "ledd",       # Fagområde a-r + søker
        "sections": [
            {"key": "soker", "pattern": r"#### Ansvarlig søker"},
            {"key": "a", "pattern": r"#### a\.\d"},
            # ... etc
        ],
    },
    # Fase 3a: Lavere prioritet SAK10
    {
        "file": "data/veileder/sak10/sak10-12-3.md",
        "parent_id": "lov:sak10§12-3",
        "strategy": "bokstav",
        "pattern": "paren",
        "bokstaver": "a-h",
    },
    {
        "file": "data/veileder/sak10/sak10-11-1.md",
        "parent_id": "lov:sak10§11-1",
        "strategy": "bokstav",
        "pattern": "paren",
        "bokstaver": "a-c",
    },
    # Fase 3b: TEK17 — samme bokstav-parser som SAK10
    {
        "file": "data/veileder/tek17/tek17-1-2.md",
        "parent_id": "lov:tek17§1-2",
        "strategy": "bokstav",
        "pattern": "paren",
        "bokstaver": "a-q",
    },
    {
        "file": "data/veileder/tek17/tek17-11-12.md",
        "parent_id": "lov:tek17§11-12",
        "strategy": "bokstav",
        "pattern": "paren",
        "bokstaver": "a-e",
    },
    {
        "file": "data/veileder/tek17/tek17-12-6.md",
        "parent_id": "lov:tek17§12-6",
        "strategy": "bokstav",
        "pattern": "paren",
        "bokstaver": "a-j",
    },
    {
        "file": "data/veileder/tek17/tek17-1-3.md",
        "parent_id": "lov:tek17§1-3",
        "strategy": "bokstav",
        "pattern": "paren",
        "bokstaver": "a-n",
    },
    # TEK17 unntak — header-splitting (ikke bokstav-struktur)
    {
        "file": "data/veileder/tek17/tek17-11-8.md",
        "parent_id": "lov:tek17§11-8",
        "strategy": "headers",
        "level": 4,
    },
    {
        "file": "data/veileder/tek17/tek17-11-17.md",
        "parent_id": "lov:tek17§11-17",
        "strategy": "headers",
        "level": 4,
    },
]
```

### 5.2 Generalisert split-funksjon

```python
def split_veiledning(config: dict, nodes: dict, edges: dict) -> None:
    """Generalisert veiledning-splitting.

    1. Leser veiledningsfilen
    2. Dispatcher til riktig parser basert på strategy
    3. Oppretter per-seksjon guidance-noder
    4. Oppretter hyperkanter til tilhørende sub-noder
    5. Fjerner den monolittiske guidance-noden
    """
    strategy = config["strategy"]

    if strategy == "bokstav":
        sections = _split_by_bokstav(text, config)
    elif strategy == "headers":
        sections = _split_by_headers(text, config)
    elif strategy == "ledd":
        sections = _split_by_ledd(text, config)

    for section in sections:
        # Opprett guidance-node
        node_id = f"data:dibk-veil-{parent_id_short}-{section['key']}"
        nodes[node_id] = {
            "id": node_id,
            "type": "guidance",
            "label": f"DiBK veiledning {law} §{sec_num} {section['key']}",
            "text_snippet": section["text"][:3000],
            # ...
        }

        # Opprett hyperkant til sub-node
        sub_node_id = f"{parent_id}-{section['key']}"
        edges[f"he:{node_id}"] = {
            "document": node_id,
            "sections": [{"id": sub_node_id, "relation": "veileder"}],
        }
```

### 5.3 Smart guidance-loading i `read_section_texts()`

**Nøkkelendring**: Når en sub-node er klassifisert, last kun den
sub-seksjonens veiledning — ikke hele filen.

```python
def _load_guidance_text(law_id, sec_num, max_chars, *, bokstav=None):
    """Last veiledning, eventuelt filtrert til én bokstav.

    Hvis bokstav er satt:
      1. Sjekk om det finnes splittede guidance-noder i hypergrafen
      2. Hvis ja: last kun den bokstavens tekst-segment
      3. Hvis nei: fall tilbake til full fil med truncering

    Logikk for å finne bokstav-segment i fil:
      - Søk etter "bokstav {letter}" eller "{letter})" i teksten
      - Ekstraher fra match til neste bokstav-grense
      - Returner kun det relevante segmentet
    """
```

**Alternativ (enklere)**: Lagre hvert bokstav-segment som egen fil
ved build-time, slik at `_load_guidance_text()` bare trenger å åpne
riktig fil. F.eks.:

```
data/veileder/sak10/sak10-8-1.md      → original (beholdes)
data/veileder/sak10/split/sak10-8-1-a.md  → bokstav a segment
data/veileder/sak10/split/sak10-8-1-b.md  → bokstav b segment
data/veileder/sak10/split/sak10-8-1-c.md  → bokstav c segment
```

**Anbefaling**: Bruk build-time splitting (generer split-filer ved
`build_hypergraph.py`). Runtime-parsing er skjørt og vanskelig å teste.

---

## 6. Nødvendige sub-noder i hypergrafen

For hver paragraf som splittes trengs:

### 6.1 Law section sub-noder

Opprett `lov:sak10§X-Y-a`, `lov:sak10§X-Y-b`, etc. via
`_BOKSTAV_CONFIGS`. Hver sub-node trenger:

| Felt | Eksempel |
|------|----------|
| `id` | `lov:sak10§8-1-a` |
| `type` | `law_section_sub` |
| `parent` | `lov:sak10§8-1` |
| `bokstav` | `a` |
| `title` | *Kort beskrivelse av bokstav a's innhold* |
| `keywords` | *Nøkkelord fra forskriftstekst og veiledning* |

### 6.2 Titler og nøkkelord — MÅ leses fra lovteksten

**KRITISK** (jf. lessons learned sesjon 15): Ikke gjett bokstav-titler.
Les ALLTID fra `data/lovdata_cache/sak10_sections.json` eller
`read_section_texts()`. Eksempel for §4-3:

```
Les sak10_sections.json → § 4-3 full_text
Parse ut bokstav a-h med tilhørende tekst
Bruk teksten som tittel og nøkkelord-kilde
```

### 6.3 Dokument-til-bokstav mapping

For hver ny paragraf med sub-noder trengs en mapping-fil:

```yaml
# data/sak10_4_3_bokstav_mapping.yaml
dok:data:kdd-2020-20-1234-2:
  - a
  - c
dok:data:kdd-2023-23-5678-4:
  - b
```

**Metode for å opprette mapping:**
1. List alle dokumenter koblet til paragrafen (fra hypergraph.json)
2. Les hvert dokuments innhold eller frontmatter
3. Klassifiser til bokstav basert på innhold (LLM eller manuelt)
4. Opprett mapping-fil

---

## 7. Prioritert implementasjonsrekkefølge

### Fase 0: Infrastruktur (generalisert system)

> **Forenklet**: Kun 3 strategier trengs — bokstav (SAK10+TEK17),
> headers (TEK17 §11-8/§11-17) og ledd (SAK10 §13-5).
> Nummer-splitting utgår som egen strategi.

| # | Oppgave | Estimert arbeid |
|---|---------|-----------------|
| 0.1 | Implementer `_split_by_bokstav()` parser (felles SAK10+TEK17) | Middels |
| 0.2 | Implementer `_split_by_headers()` parser (kun 2 TEK17-filer) | Liten |
| 0.3 | Implementer generalisert `split_veiledning()` dispatcher | Middels |
| 0.4 | Oppdater `_load_guidance_text()` for sub-node-aware loading | Liten |
| 0.5 | Test med §4-1 (verifiser at generalisert system matcher spesialkode) | Liten |

### Fase 1: Høy brukerverdi (3 paragrafer)

| # | Paragraf | Tegn | Bokstaver | Innhold |
|---|----------|------|-----------|---------|
| 1.1 | **SAK10 §4-3** | 27k | a-h | Unntak fra krav i loven |
| 1.2 | **SAK10 §8-1** | 25k | a-c | Ferdigattest |
| 1.3 | **SAK10 §5-4** | 21k | a-m | Søknadsdokumentasjon |

**Per paragraf:**
1. Les forskriftsteksten → ekstraher bokstav-titler og nøkkelord
2. Les veiledningsfilen → verifiser splitting-mønster
3. Opprett split-config entry
4. Opprett bokstav-config entry med labels og keywords
5. Klassifiser dokumenter til bokstav → mapping-fil
6. Rebuild + benchmark → verifiser ingen regresjon

### Fase 2: Middels brukerverdi (5 paragrafer)

| # | Paragraf | Tegn | Strategi | Innhold |
|---|----------|------|----------|---------|
| 2.1 | SAK10 §10-1 | 24k | Bokstav (dot) | Krav til foretakets system |
| 2.2 | SAK10 §16-1 | 28k | Bokstav/Nummer | Gebyrer |
| 2.3 | SAK10 §13-5 | 101k | Ledd/fagområde | Utdanning og praksis |
| 2.4 | SAK10 §12-3 | 11k | Bokstav | Ansvarsrett |
| 2.5 | SAK10 §11-1 | 14k | Bokstav | Tiltaksklasser |

### Fase 3: TEK17 (samme parser som SAK10)

> **Forenklet (2026-03-17):** TEK17 bruker **samme hierarki** som SAK10:
> ledd → bokstav. Den samme `_split_by_bokstav()`-parseren fungerer
> for begge forskrifter. Kun §11-8 og §11-17 trenger header-splitting
> som egen strategi (markdown-overskrifter, ikke bokstav-struktur).

| # | Paragraf | Tegn | Strategi | Merknad |
|---|----------|------|----------|---------|
| 3.1 | TEK17 §1-2 | 11k | Bokstav a-q | Samme parser som SAK10 |
| 3.2 | TEK17 §11-12 | 21k | Bokstav a-e | Samme parser som SAK10 |
| 3.3 | TEK17 §12-6 | 10k | Bokstav a-j | Samme parser som SAK10 |
| 3.4 | TEK17 §1-3 | 13k | Bokstav a-n | Definisjoner, bokstav-struktur |
| 3.5 | TEK17 §7-2 | 14k | Bokstav | Sikkerhetsklasser er tabelldata, ikke hierarki |
| 3.6 | TEK17 §7-3 | 29k | Bokstav | Sikkerhetsklasser er tabelldata, ikke hierarki |
| 3.7 | TEK17 §11-8 | 25k | Headers (38 deler) | Unntak — bruker markdown-overskrifter |
| 3.8 | TEK17 §11-17 | 16k | Headers (16 deler) | Unntak — bruker markdown-overskrifter |

---

## 8. Risikoer og avbøtende tiltak

### Risiko 1: Klassifisereren treffer ikke sub-noder

**Problem:** Klassifisereren (`classifier.py`) returnerer `lov:sak10§8-1`,
ikke `lov:sak10§8-1-a`. Uten sub-node-klassifisering lastes feil guidance.

**Avbøtende tiltak:**
- Sub-node expansion i `resolve_question_broad()` er allerede implementert
- Bokstav keyword boost matcher spørsmålets nøkkelord mot sub-noder
- `read_section_texts()` kan bruke spørsmålets nøkkelord til å velge
  riktig bokstav-veiledning (runtime keyword-matching mot sub-node labels)

### Risiko 2: Veiledning-splitting bryter kontekst

**Problem:** Noen veilednings-seksjoner refererer til hverandre. Splitting
kan miste viktig kontekst.

**Avbøtende tiltak:**
- Behold `intro`-seksjon som alltid inkluderes (generell veiledning)
- Tillat overlap: inkluder siste avsnitt fra forrige seksjon som kontekst
- Test med konkrete brukerspørsmål før merge

### Risiko 3: Dokument-til-bokstav mapping er arbeidsintensiv

**Problem:** Å klassifisere 80+ dokumenter til riktig bokstav krever
innholdslesing.

**Avbøtende tiltak:**
- Bruk LLM-basert klassifisering (som for §4-1)
- Prioriter paragrafer med få dokumenter (§8-1 har ~15, §4-3 har ~20)
- Aksepter `gen` (generell) for dokumenter som dekker flere bokstaver

### Risiko 4: Regex-mønster varierer mellom filer

**Problem:** `a)` vs `a.` vs `a:` — ulike konvensjoner.

**Avbøtende tiltak:**
- Konfig-drevet: hvert fil-entry angir sitt mønster
- Verifiser splittresultat ved build-time (antall seksjoner matcher forventet)
- Fallback til monolittisk node ved feilende splitting

---

## 9. Verifisering og test

### Per-paragraf verifisering

For hver splittet paragraf:

1. **Antall sub-noder** matcher forskriftens bokstav-antall
2. **Hver sub-node har innhold** (ikke tom tekst)
3. **Ingen overlap** mellom sub-noder (tekst-segmenter er disjunkte)
4. **Alle dokumenter er mappet** (ingen orphans)
5. **Benchmark recall ≥ 77%** (ingen regresjon)

### End-to-end test

Lag 3-5 test-spørsmål per splittet paragraf:

```python
# Eksempel for §8-1
test_cases = [
    ("Trenger garasje ferdigattest?", "lov:sak10§8-1-a"),
    ("Kan jeg få midlertidig brukstillatelse?", "lov:sak10§8-1-b"),
    ("Ferdigattest for riving?", "lov:sak10§8-1-c"),
]
```

Verifiser at:
- Klassifisereren treffer riktig paragraf
- Sub-node keyword boost velger riktig bokstav
- Veiledning for riktig bokstav vises i konteksten

---

## 10. Implementasjonsnotater

### Filer som endres

| Fil | Endring |
|-----|---------|
| `scripts/build_hypergraph.py` | Generalisert `split_veiledning()`, nye config-entries |
| `byggsok/classifier.py` | `_load_guidance_text()` sub-node-aware |
| `data/sak10_X_Y_bokstav_mapping.yaml` | Nye mapping-filer (en per paragraf) |
| `data/veileder/sak10/split/` | Eventuelt pre-splittede veiledningsfiler |

### Filer som IKKE endres

| Fil | Grunn |
|-----|-------|
| `byggsok/hypergraph_query.py` | Sub-node expansion allerede generalisert |
| `data/veileder/sak10/*.md` | Original-filer beholdes uendret |
| `data/lovdata_cache/` | Lovtekst-cache berøres ikke |

### Konvensjoner

- **Node-ID for sub-noder**: `lov:sak10§X-Y-{bokstav}` (f.eks. `lov:sak10§8-1-a`)
- **Node-ID for guidance**: `data:dibk-veil-sak10-X-Y-{bokstav}` (f.eks. `data:dibk-veil-sak10-8-1-a`)
- **Mapping-fil**: `data/sak10_X_Y_bokstav_mapping.yaml`
- **Nøkkelord**: Norske, praktiske termer brukere faktisk søker med
- **Labels**: `SAK10 § X-Y bokstav {letter}: {tittel}`
