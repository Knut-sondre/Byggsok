# CLAUDE.md — Byggsok

> Kontekst for AI-assistenter som jobber med dette repositoriet.
> Oppdater denne filen når prosjektet endres.

## Prosjektoversikt

**Byggsok** er en hypergraf over norsk byggesakslovgivning. Systemet kobler
tolkningsuttalelser, lovtekster, forskrifter, forarbeider, rundskriv og
sivilombudet-uttalelser til paragrafer i plan- og bygningsloven (PBL),
Byggesaksforskriften (SAK10) og Byggteknisk forskrift (TEK17).

**Repository**: `Minervapra/Byggsok`

### Nøkkeltall

| Metrikk | Verdi |
|---------|-------|
| Noder i hypergraf | ~1 817 |
| Hyperkanter | ~1 339 |
| Lovparagrafer dekket | 469 (PBL 236, SAK10 100, TEK17 133) |
| Tolkningsuttalelser | ~600 (PBL ~300, Sivilombudet 261, SAK10 27, KDD 9) |
| Rettspraksis | 36 (HR 20, Lagmannsrett 16) |
| Strukturerte innholdsfiler | ~73 |

## Spørsmålsruting — VIKTIG

Når en bruker stiller et spørsmål om byggesak i naturlig språk:

1. **Klassifiser ALLTID først.** Bruk `resolve_question()` eller CLI `ask`
   for å identifisere relevante paragrafer FØR du søker i hypergrafen.

   ```python
   from byggsok.hypergraph_query import HypergraphQuery
   hg = HypergraphQuery()
   results = hg.resolve_question("Kan jeg bygge garasje uten å søke?")
   ```

   Dette kaller classifier.py som sender alle 469 paragraftitler til
   Haiku i ett kall og får tilbake 1-5 rangerte paragraf-IDer.

2. **Bruk resultatene.** Hver paragraf kommer med tilknyttede kilder
   (tolkningsuttalelser, forarbeider, rundskriv, sivilombudet).

3. **Ikke hopp over klassifiseringen.** Direkte keyword-søk (`hg.search()`)
   gir for bred treffmengde og mangler juridisk forståelse. Klassifiseringen
   forstår sammensatte spørsmål ("garasje i strandsonen uten å søke" →
   pbl§1-8 + pbl§20-5 + sak10§4-1).

4. **Fallback.** Hvis klassifiseringen returnerer tom liste (API-feil,
   irrelevant spørsmål), bruk `hg.search(text=...)` som reserve.

**Krever**: `ANTHROPIC_API_KEY` miljøvariabel for LLM-klassifisering.

## Repositorystruktur

```
Byggsok/
├── CLAUDE.md                    # AI-assistentkontekst (denne filen)
├── TASKS.md                     # Oppgaveoversikt og status
├── hypergraph.json              # Generert hypergraf (~2.9 MB)
├── byggsok/                     # Python-pakke
│   ├── classifier.py            # LLM-klassifisering (spørsmål → §§)
│   ├── hypergraph_query.py      # Query-lag over hypergrafen
│   ├── cli.py                   # CLI-grensesnitt
│   ├── __init__.py
│   └── __main__.py
├── scripts/
│   ├── build_hypergraph.py      # Bygger hypergraph.json
│   └── convert_sivilombudet.py  # Konverterer sivilombudet-data
├── data/                        # Strukturert innhold
│   ├── pbl_struktur.yaml        # PBL paragrafstruktur (236 §§)
│   ├── sak10_struktur.yaml      # SAK10 paragrafstruktur (100 §§)
│   ├── tek17_struktur.yaml      # TEK17 paragrafstruktur (133 §§)
│   ├── lov/                     # Lovtekster (pbl, nml)
│   ├── forskrift/               # Forskriftstekster (sak10, tek17)
│   ├── forarbeider/             # Proposisjoner
│   ├── rundskriv/               # Rundskriv
│   ├── rettspraksis/            # Rettspraksis (36 dommer, HR + LG)
│   └── tolkningsuttalelser/kdd/ # Kuraterte KDD-uttalelser
├── tolkningsuttalelser/         # Rå tolkningsuttalelser
│   ├── pbl/                     # ~300 fra regjeringen.no
│   ├── SAK10/                   # 27 stk
│   └── sivilombudet/            # 261 stk
└── research/                    # Research-rapporter
```

## Teknisk stack

| Komponent | Teknologi |
|-----------|-----------|
| Språk | Python 3 |
| Dataformat | JSON (hypergraf), YAML (strukturfiler), Markdown (innhold) |
| LLM | Claude Haiku via Anthropic SDK |
| Avhengigheter | `pyyaml`, `anthropic` |

## CLI-kommandoer

```bash
# Slå opp en paragraf
python -m byggsok.cli section 29-4

# Still et spørsmål (krever ANTHROPIC_API_KEY)
python -m byggsok.cli ask "Kan jeg bygge garasje uten å søke?"

# Vis tema
python -m byggsok.cli theme dispensasjon

# Søk med filtre
python -m byggsok.cli search --section 29-4 --theme avstand-hovedregel

# Vis dokument
python -m byggsok.cli doc 24_797

# Vis kapittel
python -m byggsok.cli chapter pbl-20

# Relaterte dokumenter
python -m byggsok.cli related 24_797

# Paragrafer uten tolkningsuttalelser
python -m byggsok.cli gaps

# Statistikk
python -m byggsok.cli stats
```

## Konvensjoner

- **Språk i kode**: Engelsk (variabelnavn, docstrings). Norsk i brukervendt output.
- **Node-IDer**: `lov:pbl§29-4`, `dok:24_797`, `tema:dispensasjon`, `begrep:garasje`
- **Relasjonstyper**: hjemmel, utfyller, veileder, tolker, forarbeid-til, endret-ved, relatert
- **Filformat**: Markdown med YAML-frontmatter for innholdsfiler
- **Commit-meldinger**: Norsk, beskrivende, forklarer *hvorfor*

## AI-assistentretningslinjer

1. **Les før du skriver** — Les eksisterende filer før du foreslår endringer.
2. **Minimale endringer** — Bare det som trengs for oppgaven.
3. **Følg eksisterende mønstre** — Match stil og struktur i kodebasen.
4. **Klassifiser først** — Ved byggesaksspørsmål, bruk alltid `resolve_question()`.
5. **Oppdater denne filen** — Ved nye mønstre eller avhengigheter.
6. **Ingen hemmeligheter** — Aldri commit API-nøkler. Bruk miljøvariabler.
