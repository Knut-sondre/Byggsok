# Pickup Prompt — Byggsok

> Lim inn denne prompten i starten av en ny Claude Code-sesjon for å
> gjenoppta arbeid på Byggsok-repositoriet. Den gir tilstrekkelig
> kontekst til å jobbe produktivt uten å lese hele kodebasen først.

---

## Hva er Byggsok?

Byggsok er en **hypergraf over norsk byggesakslovgivning**. Den kobler
tolkningsuttalelser, lovtekster, forskrifter, forarbeider, rundskriv,
rettspraksis og sivilombudet-uttalelser til paragrafer i:

- **PBL** — Plan- og bygningsloven (252 §§)
- **SAK10** — Byggesaksforskriften (104 §§)
- **TEK17** — Byggteknisk forskrift (133 §§)

Hypergrafen har **1 460 noder**, **927 hyperkanter**, **627 dokumenter**
og **489 lovparagrafer** (477 med full lovtekst).

## Rask orientering

### Nøkkelfiler

| Fil | Formål |
|-----|--------|
| `CLAUDE.md` | **Les denne først.** AI-retningslinjer, spørsmålsruting, konvensjoner |
| `TASKS.md` | Oppgaveoversikt med status (P0–P19) |
| `tasks/todo.md` | Aktiv implementeringsplan med checkboxes |
| `tasks/lessons.md` | Feil som er gjort og lært av — les for å unngå gjentakelse |
| `hypergraph.json` | Den genererte hypergrafen (~2.9 MB) |
| `byggsok/classifier.py` | Trestegs-klassifisering av spørsmål → §§ |
| `byggsok/hypergraph_query.py` | Query-lag: `resolve_question_broad()`, `lookup_document()` |
| `byggsok/cli.py` | CLI-grensesnitt (`section`, `ask`, `theme`, `search`, `doc`) |
| `scripts/build_hypergraph.py` | Bygger `hypergraph.json` fra alle kilder |

### Mappestruktur (forenklet)

```
Byggsok/
├── byggsok/              # Python-pakke (classifier, query, cli)
├── data/                 # Strukturert innhold
│   ├── lovdata_cache/    # Autoritativ lovtekst (JSON fra Lovdata API)
│   ├── lov/              # PBL, NML lovtekst-kapitler (Markdown)
│   ├── forskrift/        # SAK10, TEK17 veiledningstekster
│   ├── tolkningsuttalelser/kdd/  # 368 KDD-uttalelser (frontmatter + MD)
│   ├── rettspraksis/     # 54 dommer
│   ├── rundskriv/        # 21 rundskriv
│   └── forarbeider/      # 7 proposisjoner
├── tolkningsuttalelser/  # Rå tolkningsuttalelser (pbl, SAK10, sivilombudet)
├── scripts/              # Bygg- og vedlikeholdsskript
├── research/             # Research-rapporter og prompts
└── tasks/                # Oppgaveplanlegging og læringslogg
```

## Git-oppsett

**Hovedbranch:** `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

> Det finnes ingen `master` eller `main`. All merge og PR-er bruker
> denne branchen som base. Sjekk alltid `git branch -r` før merge.

## Spørsmålsruting — essensielt mønster

Når en bruker stiller byggesaksspørsmål, bruk **trestegs-klassifisering**
direkte i hovedkonteksten (aldri i subagent):

```
1. build_chapter_context()  →  Velg 3-5 kapitler
2. build_section_detail()   →  Velg 1-8 paragrafer
3. read_section_texts()     →  Les lovteksten
4. resolve_question_broad() →  Hent dokumenter (5-15 stk, tier-inndelt)
```

**Viktig:** Print ALT innhold fra `resolve_question_broad()` — ikke kast
tier-data. Totalkostnad er ~5-14k tokens, godt innenfor kontekstvinduet.
Se `CLAUDE.md` § «Spørsmålsruting» for komplett kodeeksempel.

## Kjente fallgruver

Disse feilene er gjort og dokumentert i `tasks/lessons.md`:

1. **Ikke bruk subagenter for spørsmålsoppslag.** Output (~81k tokens)
   overskrider 25k token-grensen og alt arbeid kastes.

2. **Ikke kast innhold til fordel for metadata-only.** Tier-inndelingen
   i `resolve_question_broad()` er allerede beriket og begrenset.
   Bruk alt innhold direkte.

3. **Sjekk metodenavn med `dir()` eller `grep` først.** Metoden heter
   `lookup_document()`, ikke `get_document()`.

## Aktive oppgaver

Sjekk `TASKS.md` for full status. Hovedkategorier:

| Status | Oppgaver |
|--------|----------|
| Ferdig | P0 (lovtekster), P1 (refaktorering), P9 (SAK10), P10-P13, P16, P18 |
| Åpen | P2 (skriptkonsolidering), P3 (docs), P5 (kanttyper), P14 (plandelen) |
| Åpen | P15 (tematisering), P17 (nye temaer), P19 (TEK17-strategi) |
| Ikke startet | P7 (evaluering), P8 (MCP-server) |

Sjekk også `tasks/todo.md` for pågående implementeringsplaner.

## Vanlige kommandoer

```bash
# Bygg hypergrafen på nytt etter dataendringer
python scripts/build_hypergraph.py

# Kjør CLI
python -m byggsok.cli stats          # Statistikk
python -m byggsok.cli section 29-4   # Vis paragraf
python -m byggsok.cli doc 24_797     # Vis dokument
python -m byggsok.cli gaps           # Paragrafer uten dokumenter

# Verifiser lovtekster mot Lovdata
python scripts/verify_law_texts.py
```

## Konvensjoner

- **Kode:** Engelsk variabelnavn, norsk brukervendt output
- **Node-IDer:** `lov:pbl§29-4`, `dok:data:kdd-2024-24-797`, `tema:dispensasjon`
- **Relasjonstyper:** hjemmel, utfyller, veileder, tolker, forarbeid-til, endret-ved, relatert
- **Commits:** Norsk, beskrivende, forklarer *hvorfor*
- **Filformat:** Markdown med YAML-frontmatter

## Sjekkliste for oppstart

1. Les `CLAUDE.md` (komplett kontekst og regler)
2. Les `tasks/lessons.md` (unngå kjente feil)
3. Sjekk `tasks/todo.md` for pågående arbeid
4. Sjekk `TASKS.md` for oppgaveoversikt
5. Verifiser branch: `git branch --show-current`
6. Start arbeidet
