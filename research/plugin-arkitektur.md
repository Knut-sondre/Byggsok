# Byggsok Plugin — Arkitekturplan

> Utarbeidet 2026-04-06. Basert på analyse av
> [anthropics/knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins)
> og Byggsoks eksisterende kodebase.

## Bakgrunn

Anthropic har publisert `knowledge-work-plugins` — et åpen kildekode-rammeverk
for å pakke domenekunnskap som plugins for Claude Cowork og Claude Code.
Pluginene består av markdown-filer (skills, commands) og JSON-konfigurasjon
(MCP-servere), uten kode eller infrastruktur.

Byggsok er allerede en domeneplugin for norsk byggesak i praksis — bare ikke
pakket i dette formatet. Denne planen beskriver hvordan vi pakker Byggsok som
en knowledge-work-plugin.

## Designbeslutninger

### 1. Monorepo — alt i `minervapra/byggsok`

Plugin-filene legges i en `plugin/`-mappe i eksisterende repo.

**Begrunnelse:**
- Kode, data og skills endres ofte sammen (tett kobling)
- Én commit når du endrer kode + skill samtidig
- Hypergrafen og MCP-serveren er alltid i sync
- Benchmark-tester kan verifisere skill + kode sammen
- Ingen synkroniseringsproblemer mellom repoer
- Kan splitte til eget repo senere (fase 3) om nødvendig

### 2. Lokal MCP-server via stdio — ingen hosting

MCP-serveren kjører som en lokal Python-prosess på brukerens maskin.
GitHub er distribusjonsmekanismen — ingen Cloud Run eller annen hosting.

```
Bruker installerer plugin → GitHub → lokalt → stdio → MCP-server
```

Tredjepartstjenester (Gmail, Google Drive) hostes av sine leverandører.

### 3. TEK17 som egen skill

TEK17 har et helt annet kontekstbehov enn PBL-spørsmål (tekniske krav,
veiledning, beregning). Skillen trigges kun når TEK17 faktisk er relevant,
og unngår å fylle konteksten med teknisk forskrift for rene PBL-spørsmål.

### 4. Følgebrev-skill er selvforsynt med eskalering

Følgebrev-skillen har egne kurerte referansefiler (`refs/`) og kaller
Byggsok MCP-verktøy kun ved hull i egen kunnskap. Dette unngår at
hele Eckhoff-pipelinen trigges for hver delproblemstilling i
følgebrevproduksjonen.

## Mappestruktur

```
minervapra/byggsok/
├── byggsok/                         # Python-pakke (UENDRET)
│   ├── classifier.py
│   ├── hypergraph_query.py
│   ├── cli.py
│   └── ...
├── data/                            # Rettskilder (UENDRET)
├── hypergraph.json                  # Grafen (UENDRET)
├── scripts/                         # Build-scripts (UENDRET)
├── tests/                           # Tester (UENDRET)
│
├── server.py                        # NY: MCP-server (FastMCP wrapper)
│
└── plugin/                          # NY: Plugin-mappe
    ├── .claude-plugin/
    │   └── plugin.json              # Plugin-manifest
    ├── .mcp.json                    # MCP-server-konfigurasjon
    │
    ├── skills/
    │   ├── byggesak-oppslag/
    │   │   └── SKILL.md             # Hoved-skill: Eckhoff-pipeline
    │   ├── tek17-vurdering/
    │   │   └── SKILL.md             # TEK17-spesialist
    │   └── folgebrev/
    │       ├── SKILL.md             # Følgebrev-workflow + eskalering
    │       └── refs/                # Kurert referansemateriale
    │           ├── hensynssoner.md
    │           ├── kvikkleire-nve.md
    │           ├── plangrunnlag.md
    │           ├── nabovarsling.md
    │           ├── dispensasjon.md
    │           └── ...
    │
    ├── commands/
    │   ├── byggesak/
    │   │   └── SKILL.md             # /byggsok:byggesak — styrt søknadsflyt
    │   └── rettskildesok/
    │       └── SKILL.md             # /byggsok:rettskildesok — direkte oppslag
    │
    └── README.md
```

## Komponenter

### 1. MCP-server (`server.py`)

Tynn wrapper rundt eksisterende `byggsok/`-pakke via FastMCP.

**Verktøy-kontrakt:**

```python
from fastmcp import FastMCP
mcp = FastMCP("byggsok")

@mcp.tool()
def byggsok_classify(question: str) -> dict:
    """Klassifiser et byggesaksspørsmål til relevante paragrafer og temaer.
    Returnerer section_ids, themes og kildeprioritering."""
    # → classifier.py: build_chapter_context, build_section_detail, etc.
    # Returns: { section_ids: [...], themes: [...], priority: {...} }

@mcp.tool()
def byggsok_lookup(
    section_ids: list[str],
    themes: list[str] = [],
    keywords: list[str] = []
) -> dict:
    """Slå opp rettskilder via Eckhoff-pipeline.
    Returnerer rangerte dokumenter med innhold og metadata."""
    # → hypergraph_query.py: resolve_question_broad()
    # Returns: { results: [{ id, label, score, content, source_type }] }

@mcp.tool()
def byggsok_read_law(
    section_ids: list[str],
    include_guidance: bool = False,
    include_commentary: bool = False,
    max_chars: int = 12000
) -> dict:
    """Les lovtekst og eventuelt veiledning/kommentar for paragrafer."""
    # → classifier.py: read_section_texts()
    # Returns: { text: "..." }

@mcp.tool()
def byggsok_node(node_id: str) -> dict:
    """Hent en enkelt node fra hypergrafen med innhold og kanter."""
    # → hypergraph_query.py: HypergraphQuery.node()
    # Returns: { id, label, type, content, edges: [...] }
```

**Avhengigheter:** `fastmcp`, `pyyaml`

**Kjøring:** Lokalt via stdio — ingen hosting.

### 2. Plugin-manifest (`plugin/.claude-plugin/plugin.json`)

```json
{
  "name": "byggsok",
  "version": "0.1.0",
  "description": "Norsk byggesaksrett — rettskildesøk, lovtekst, følgebrev. Kobler tolkningsuttalelser, forskrifter, forarbeider og rettspraksis til plan- og bygningsloven, SAK10 og TEK17.",
  "author": {
    "name": "Minervapra"
  }
}
```

### 3. MCP-konfigurasjon (`plugin/.mcp.json`)

```json
{
  "mcpServers": {
    "byggsok": {
      "command": "uv",
      "args": ["run", "--with", "fastmcp,pyyaml", "../server.py"]
    },
    "gmail": {
      "type": "http",
      "url": "https://gmail.mcp.claude.com/mcp"
    },
    "google-drive": {
      "type": "http",
      "url": "https://gdrive.mcp.claude.com/mcp"
    }
  }
}
```

- `byggsok` = lokal stdio (kjører server.py)
- `gmail` + `google-drive` = hostet av Google (http)
- `uv` håndterer Python-avhengigheter automatisk

### 4. Skill: `byggesak-oppslag` (hoved)

**Trigger:** Automatisk når brukeren stiller et byggesaksspørsmål.

**Ansvar:** Full Eckhoff-pipeline — klassifisering → §§ → lovtekst →
kildeoppslag → svar med referanser.

**Innhold i SKILL.md:**
- Trestegs-klassifisering (migrert fra CLAUDE.md)
- Kildeprioritering (forskrift-primær vs PBL-primær)
- Referanseformat med 8 dokumenter + lovbestemmelser
- Instruksjoner for å kalle `byggsok_classify`, `byggsok_lookup`,
  `byggsok_read_law` via MCP

### 5. Skill: `tek17-vurdering`

**Trigger:** Automatisk når spørsmålet handler om tekniske krav,
brannsikkerhet, tilgjengelighet, beregning, energikrav, eller
andre TEK17-regulerte tema.

**Innhold i SKILL.md:**
- Når TEK17 er primærkilde (liste fra CLAUDE.md)
- Når TEK17 IKKE er relevant (f.eks. PBL §29-4 avstand)
- Veiledning som hovedkilde sammen med forskriftstekst
- Token-budsjett: guidance_max_chars=5000 per §

### 6. Skill: `folgebrev`

**Trigger:** Automatisk når brukeren ber om følgebrev, nabovarsel,
eller annen søknadsdokumentasjon.

**Ansvar:** Produsere følgebrev basert på kurerte refs + maler,
med eskalering til Byggsok MCP ved behov.

**Eskaleringsprotokoll (bakt inn i SKILL.md):**

```
## Når du SKAL kalle Byggsok MCP

- Brukeren spør om en spesifikk paragraf du ikke har i refs/
- Spørsmålet involverer dispensasjon (PBL §19-2) — alltid oppslag
- Spørsmålet involverer TEK17-krav — alltid oppslag
- Du er usikker på gjeldende rett (lovendringer, ny praksis)

## Når du IKKE skal kalle Byggsok MCP

- Hensynssoner → bruk refs/hensynssoner.md
- Kvikkleire/NVE → bruk refs/kvikkleire-nve.md
- Plangrunnlagsvurdering → bruk refs/plangrunnlag.md
- Standard nabovarsling → bruk refs/nabovarsling.md
- Malproduksjon → bruk maler/
```

### 7. Command: `/byggsok:byggesak`

**Trigger:** Brukeren skriver `/byggsok:byggesak`.

**Styrt flerstegsflyt:**

```
1. Prosjektbeskrivelse — bruker beskriver tiltaket
2. Klassifisering — plugin bestemmer søknadstype og relevante §§
3. Dokumentinnhenting — henter fra Drive (reguleringsplan, situasjonskart)
4. Rettskildevurdering — kaller Byggsok MCP ved behov
5. Produksjon — genererer følgebrev + eventuelt nabovarsel
6. Kvalitetskontroll — sjekker mot refs/ og lovkrav
7. Levering — lagrer til Drive og/eller sender via Gmail
```

Brukeren kan navigere mellom steg ("gå tilbake til steg 2").

### 8. Command: `/byggsok:rettskildesok`

**Trigger:** Brukeren skriver `/byggsok:rettskildesok <spørsmål>`.

Direkte Eckhoff-oppslag uten å gå gjennom søknadsflyt.
Kaller `byggsok_classify` → `byggsok_read_law` → `byggsok_lookup`
og returnerer rangerte kilder med referanser.

## Flytdiagram

```
┌─────────────────────────────────────────────────┐
│  Brukermelding                                  │
└──────────────┬──────────────────────────────────┘
               │
       ┌───────▼────────┐
       │  Claude velger  │
       │  skill/command  │
       └─┬─────┬──────┬─┘
         │     │      │
   ┌─────▼┐ ┌─▼────┐ ┌▼──────────┐
   │bygge-│ │tek17-│ │folgebrev  │   ← Skills (auto-trigger)
   │sak-  │ │vurde-│ │           │
   │oppsl.│ │ring  │ │ refs/     │   ← Kurert materiale
   └──┬───┘ └──┬───┘ │           │
      │        │     │  Trenger  │
      │        │     │  mer?     │
      │        │     └─────┬─────┘
      │        │       NEI │ JA
      │        │        │  │
      │        │        ▼  │
      │        │    Ferdig │
      │        │           │
      ▼        ▼           ▼
   ┌──────────────────────────┐
   │   Byggsok MCP-server     │   ← Verktøykasse (on-demand)
   │                          │
   │ byggsok_classify()       │
   │ byggsok_lookup()         │
   │ byggsok_read_law()       │
   │ byggsok_node()           │
   └────────────┬─────────────┘
                │
        ┌───────▼────────┐
        │ hypergraph.json │   ← Data (uendret)
        │ byggsok/*.py    │
        └────────────────┘
```

## Prosjektkontekst (flersesjonsstøtte)

For `/byggsok:byggesak`-flyten som kan gå over flere sesjoner:

Kommandoen oppretter en `prosjekt.md` (lokalt eller på Drive) med:
- Eiendom (gnr/bnr, adresse)
- Reguleringsplan-referanse
- Søknadstype og relevante §§
- Status i søknadsprosessen (steg 1-7)
- Dokumenter hentet fra Drive

Ved ny sesjon sjekker kommandoen om det finnes en aktiv prosjektfil.

## Faseinndeling

### Fase 1: MCP-server (1 dag)
- [ ] Lag `server.py` med FastMCP-wrapper rundt eksisterende kode
- [ ] Definer 4 verktøy: classify, lookup, read_law, node
- [ ] Test med `claude mcp add` lokalt
- [ ] Verifiser at verktøyene returnerer riktige resultater

### Fase 2: Plugin-struktur (1-2 dager)
- [ ] Lag `plugin/`-mappe med manifest og .mcp.json
- [ ] Skriv `byggesak-oppslag/SKILL.md` (migrert fra CLAUDE.md)
- [ ] Skriv `tek17-vurdering/SKILL.md`
- [ ] Skriv `folgebrev/SKILL.md` med eskaleringsprotokoll
- [ ] Kopier inn følgebrev refs/ fra eksisterende skill
- [ ] Skriv commands: byggesak + rettskildesok
- [ ] Test plugin-installasjon

### Fase 3: Integrasjoner (valgfritt, senere)
- [ ] Google Drive-integrasjon i /byggesak-flyten
- [ ] Gmail-integrasjon for levering
- [ ] Eventuelt: host MCP-server eksternt for enklere distribusjon
- [ ] Eventuelt: publiser plugin/ som eget repo

## Avhengigheter

| Pakke | Versjon | Rolle |
|-------|---------|-------|
| `fastmcp` | ≥2.0 | MCP-server-rammeverk |
| `pyyaml` | eksisterende | YAML-parsing (allerede i bruk) |
| `uv` | brukerens maskin | Avhengighetshåndtering ved installasjon |

## Referanser

- [anthropics/knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins)
- [FastMCP dokumentasjon](https://gofastmcp.com/)
- [Model Context Protocol](https://modelcontextprotocol.io/)
- [MCP JSON-konfigurasjon](https://gofastmcp.com/integrations/mcp-json-configuration)
