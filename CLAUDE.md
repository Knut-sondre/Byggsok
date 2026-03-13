# CLAUDE.md — Byggsok

> Kontekst for AI-assistenter som jobber med dette repositoriet.
> Oppdater denne filen når prosjektet endres.

## Prosjektoversikt

**Byggsok** er en hypergraf over norsk byggesakslovgivning. Systemet kobler
tolkningsuttalelser, lovtekster, forskrifter, forarbeider, rundskriv og
sivilombudet-uttalelser til paragrafer i plan- og bygningsloven (PBL),
Byggesaksforskriften (SAK10) og Byggteknisk forskrift (TEK17).

**Repository**: `Minervapra/Byggsok`
**Hovedbranch**: `claude/claude-md-mlggpmni6yvbnv90-NmAkK` (ikke `master` eller `main`)

> **VIKTIG:** Dette repositoriet har ingen `master`/`main`-branch.
> All merge og PR-er skal bruke `claude/claude-md-mlggpmni6yvbnv90-NmAkK` som base.
> Sjekk alltid `git branch -r` og `git remote show origin` før merge-operasjoner.

### Nøkkeltall

| Metrikk | Verdi |
|---------|-------|
| Noder i hypergraf | 1 460 |
| Hyperkanter | 927 |
| Lovparagrafer dekket | 489 (PBL 252, SAK10 104, TEK17 133) |
| Lovparagrafer med dokumenter | 264 |
| Lovparagrafer med full_text | 477 (av 489) |
| Lovparagrafer med tema-tags | 325 (66.5%) |
| Lovtekst-filer | 72 (PBL 36, SAK10 18, TEK17 18) |
| Tolkningsuttalelser | 627 (KDD 368, Sivilombudet 259) |
| Rettspraksis | 54 (HR 20, Lagmannsrett 16, RT 18) |
| Forarbeider | 7 proposisjoner |
| Rundskriv | 21 (10 gjeldende, 10 delvis oppdatert, 1 SPR) |
| Temaer | 35 |
| Strukturerte innholdsfiler | ~155 |

## Spørsmålsruting — VIKTIG

Når en bruker stiller et spørsmål om byggesak i naturlig språk:

1. **Trestegs-klassifisering — du gjør det selv.**
   Du (Claude Code) er allerede en LLM og kan klassifisere direkte.
   Ingen API-nøkkel trengs. Bruk dette workflowet (~2800-3500 tokens):

   ```python
   from byggsok.classifier import (
       build_chapter_context, parse_chapters,
       build_section_detail, read_section_texts,
       parse_classification, theme_context, parse_themes,
   )
   from byggsok.hypergraph_query import HypergraphQuery

   # Steg 1: Hent kapitteloversikt (~1175 tokens)
   chapter_ctx = build_chapter_context()
   themes = theme_context()

   # Les chapter_ctx og identifiser:
   #   a) 3-5 relevante kapitler: [("pbl", 1), ("pbl", 12), ("sak10", 4)]
   #   b) 1-3 relevante temaer: ["strandsone", "soknadsplikt"]

   # Steg 2: Hent berikede §§ for valgte kapitler (~500-800 tokens)
   section_detail = build_section_detail([("pbl", 1), ("pbl", 12)])

   # Les section_detail og velg 1-8 spesifikke paragrafer.
   # Hver § vises med tittel, kryssreferanser og nøkkelord.

   # Steg 3: Les full lovtekst for valgte §§ (~1000-2000 tokens)
   law_text = read_section_texts([
       "lov:pbl§1-7", "lov:pbl§12-15", "lov:pbl§12-4"
   ])

   # Les lovteksten — den gir deg den juridiske substansen
   # du trenger for å svare presist.

   # Steg 4: Slå opp i hypergrafen med de klassifiserte §§
   section_ids = parse_classification('["lov:pbl§1-7", "lov:pbl§12-15"]')
   theme_ids = parse_themes('["rammetillatelse", "reguleringsplan"]')
   hg = HypergraphQuery()
   results = hg.resolve_question_broad(
       section_ids, theme_ids,
       keywords=["nøkkelord", "fra", "spørsmålet"],
   )
   ```

   **Steg 1** viser Del → Kap-hierarkiet med kuraterte nøkkelord per
   kapittel. Nøkkelordene disambiguerer kapitler (f.eks. «felles
   plan+byggesak/rammetillatelse(§1-7)» i Kap 1) og lar deg velge
   riktige kapitler på tvers av plandel og byggesaksdel.

   **Steg 2** viser alle §§ i de valgte kapitlene med titler,
   kryssreferanser (§-refs fra lovteksten) og nøkkelord (f.eks.
   «vesentlige virkninger», «plankrav»). Her velger du spesifikke §§.

   **Steg 3** leser selve lovteksten for de valgte §§. Dette gir deg
   juridisk substans — ikke bare titler. Totalt token-budsjett: ≤5000.

   **Steg 4** bruker `resolve_question_broad()` som før, med tre
   parallelle oppdagelseskanaler:

   1. **Graf-traversering** — følger hyperkanter fra klassifiserte §§
   2. **Paragraf-referansesøk** — finner dokumenter som nevner §§ i tekst
   3. **Keyword-tekstsøk** — søker med synonym-ekspansjon

   Scorer er additive. Gap-basert cutoff returnerer 5-15 dokumenter.

2. **Bruk resultatene.** Hvert dokument har `relevance_score` og
   `matched_sections`. Baser svaret på de 3-5 høyest rangerte.
   Du har nå også lovteksten fra steg 3 — bruk den til å gi
   presise juridiske svar.

3. **Print ALT innhold fra resolve_question_broad().**
   Funksjonen returnerer tier-inndelte resultater (~5-14k tokens totalt):
   - Tier 1 (topp 5): full_content (maks 8k tegn/doc)
   - Tier 2 (neste 5): text_snippet (~3k tegn/doc)
   - Tier 3 (siste 5): bare metadata

   Print alt i én operasjon — **ikke kast innhold**:

   ```bash
   python3 -c "
   from byggsok.hypergraph_query import HypergraphQuery
   hq = HypergraphQuery()
   results = hq.resolve_question_broad(...)
   for i, r in enumerate(results):
       print(f'\n--- {i+1}. [score={r.get(\"relevance_score\",0)}] {r[\"id\"]} ---')
       print(r.get('label',''))
       content = r.get('full_content') or r.get('text_snippet') or ''
       if content:
           print(content)
   "
   ```

   Dette koster ~5-14k tokens — uproblematisk for hovedkonteksten.

4. **IKKE bruk subagenter for spørsmålsoppslag.** Resultatene fra
   `resolve_question_broad()` er for store for subagent-output
   (~25k token-grense). Kjør alltid oppslaget direkte med Bash i
   hovedkonteksten.

5. **Ikke hopp over klassifiseringen.** Direkte keyword-søk (`hg.search()`)
   gir for bred treffmengde og mangler juridisk forståelse. Trestegs-
   klassifiseringen forstår sammensatte spørsmål og leser lovteksten.

6. **Fallback.** Hvis klassifiseringen returnerer tom liste,
   bruk `hg.search(text=...)` som reserve. `resolve_question_broad()`
   inkluderer alltid bred tekstsøk og faller tilbake automatisk.

7. **Oppgi ALLTID referanser sammen med svaret.**
   Etter at du har gitt svaret på brukerens spørsmål, legg til en
   strukturert referanseseksjon med:

   **a) De 8 mest relevante dokumentene** (sortert etter score), med:
   - Dokument-ID og tittel/label
   - Relevans-score
   - Direkte lenke (URL fra dokumentets metadata)
   - Kort beskrivelse av hva dokumentet omhandler

   **b) Relevante lovbestemmelser** som er brukt i vurderingen:
   - Paragrafnummer og tittel
   - Kort forklaring av bestemmelsens relevans for spørsmålet

   Formater slik:

   ```
   ### Referanser

   #### Dokumenter
   1. **[score=45]** KDD 22/4570-2 — *Om bruksendring i boenhet*
      [regjeringen.no](https://www.regjeringen.no/...)
   2. ...
   (opptil 8 dokumenter)

   #### Lovbestemmelser
   - **PBL § 20-1** — Søknadspliktige tiltak (relevans: ...)
   - **TEK17 § 1-3** — Definisjon av boenhet (relevans: ...)
   ```

   **VIKTIG:** Aldri utelat referansene. Brukeren trenger disse for å
   verifisere og gå videre med kildene selv.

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
│   ├── build_hypergraph.py      # Bygger hypergraph.json (inkl. fulltext-berikelse)
│   ├── diagnose_hypergraph.py   # Diagnoseverktøy for dekningsgrad
│   ├── update_law_chapters.py   # Oppdaterer kapittel-MD med Lovdata-tekster
│   └── convert_sivilombudet.py  # Konverterer sivilombudet-data
├── data/                        # Strukturert innhold
│   ├── pbl_struktur.yaml        # PBL paragrafstruktur (236 §§)
│   ├── sak10_struktur.yaml      # SAK10 paragrafstruktur (100 §§)
│   ├── tek17_struktur.yaml      # TEK17 paragrafstruktur (133 §§)
│   ├── lovdata_cache/           # Lovdata-seksjoner (autoritativ kilde)
│   │   ├── pbl_sections.json    # 247 PBL-paragrafer fra Lovdata
│   │   ├── sak10_sections.json  # 104 SAK10-paragrafer fra Lovdata
│   │   └── tek17_sections.json  # 133 TEK17-paragrafer fra Lovdata
│   ├── lov/                     # Lovtekster (pbl, nml) — oppdatert fra Lovdata
│   ├── forskrift/               # Forskriftstekster (sak10, tek17) — oppdatert fra Lovdata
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

# Vis dokument (med utdrag)
python -m byggsok.cli doc 24_797

# Vis dokument (fullt innhold)
python -m byggsok.cli doc 24_797 --full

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
- **Node-IDer**: `lov:pbl§29-4`, `dok:data:kdd-2024-24-797`, `tema:dispensasjon`, `begrep:garasje`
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

---

## Workflow Orchestration

### 1. Plan Node Default

- Enter plan mode for any non-trivial task (three or more steps, or involving architectural decisions).
- If something goes wrong, stop and re-plan immediately rather than continuing blindly.
- Use plan mode for verification steps, not just implementation.
- Write detailed specifications upfront to reduce ambiguity.

### 2. Subagent Strategy

- Use subagents liberally to keep the main context window clean.
- Offload research, exploration, and parallel analysis to subagents.
- For complex problems, allocate more compute via subagents.
- Assign one task per subagent to ensure focused execution.

### 3. Self-Improvement Loop

- After any correction from the user, update `tasks/lessons.md` with the relevant pattern.
- Create rules for yourself that prevent repeating the same mistake.
- Iterate on these lessons rigorously until the mistake rate declines.
- Review lessons at the start of each session when relevant to the project.

### 4. Verification Before Done

- Never mark a task complete without proving it works.
- Diff behavior between main and your changes when relevant.
- Ask: "Would a staff engineer approve this?"
- Run tests, check logs, and demonstrate correctness.

### 5. Demand Elegance (Balanced)

- For non-trivial changes, pause and ask whether there is a more elegant solution.
- If a fix feels hacky, implement the solution you would choose knowing everything you now know.
- Do not over-engineer simple or obvious fixes.
- Critically evaluate your own work before presenting it.

### 6. Autonomous Bug Fixing

- When given a bug report, fix it without asking for unnecessary guidance.
- Review logs, errors, and failing tests, then resolve them.
- Avoid requiring context switching from the user.
- Fix failing CI tests proactively.

## Task Management

1. **Plan First** — Write the plan to `tasks/todo.md` with checkable items.
2. **Verify Plan** — Review before starting implementation.
3. **Track Progress** — Mark items complete as you go.
4. **Explain Changes** — Provide a high-level summary at each step.
5. **Document Results** — Add a review section to `tasks/todo.md`.
6. **Capture Lessons** — Update `tasks/lessons.md` after corrections.

## Core Principles

- **Simplicity First** — Make every change as simple as possible. Minimize code impact.
- **No Laziness** — Identify root causes. Avoid temporary fixes. Apply senior developer standards.
- **Minimal Impact** — Touch only what is necessary. Avoid introducing new bugs.

---

## Autoresearch — Autonom Forbedringsloop

> **Status**: Under utvikling
> **Branch**: `autoresearch/hypergraf-forbedring`
> **Base**: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`
> **Inspirert av**: [karpathy/autoresearch](https://github.com/karpathy/autoresearch)
> og [davebcn87/pi-autoresearch](https://github.com/davebcn87/pi-autoresearch)

### Hva er dette?

En autonom eksperiment-loop som iterativt forbedrer hypergrafens
dekningsgrad og søkekvalitet. Mønsteret er:

> Mål baseline → gjør én forbedring → rebuild → mål delta → behold/forkast → gjenta

### Sikkerhetsregler

- **Loopen kjører ALDRI på hovedbranchen.** All eksperimentering skjer
  på `autoresearch/hypergraf-forbedring` eller sub-brancher.
- **Hovedbranchen berøres kun via PR** etter manuell gjennomgang.
- **`git reset --hard`** brukes kun på autoresearch-branchen ved regresjon.
- **`hypergraph.json`** på hovedbranchen forblir uberørt under eksperimentering.

### Primærmetrikker (lavere er bedre)

| Metrikk | Kilde | Baseline |
|---------|-------|----------|
| `orphaned_pct` | `diagnose_hypergraph.py` | 32.1% |
| `sak10_orphaned` | `diagnose_hypergraph.py` | 42 |
| `tek17_orphaned` | `diagnose_hypergraph.py` | 67 |

### Sekundærmetrikker (høyere er bedre)

| Metrikk | Kilde | Baseline |
|---------|-------|----------|
| `avg_recall` | `test_broad_benchmark.py` | ~65% |
| `avg_precision_at_5` | `test_broad_benchmark.py` | TBD |

### Eksperiment-syklus (~1-2 min)

```
1. python scripts/diagnose_hypergraph.py   → baseline JSON
2. Gjør én forbedring (auto-tag, kryssref, kobling)
3. python scripts/build_hypergraph.py      → rebuild
4. python scripts/diagnose_hypergraph.py   → mål delta
5. Forbedret? → git commit. Regresjon? → git reset --hard
6. Logg til results.jsonl (ucommittet)
7. Gjenta
```

### Forbedringstargets (prioritert)

1. **Auto-tematisering** — 110 foreldreløse §§ har tema-forslag klare
2. **Kryssreferanse-resolusjon** — 55 §§ med refs i full_text men ingen kanter
3. **SAK10-dokumentkobling** — 42 foreldreløse, eksisterende docs nevner dem
4. **TEK17-dokumentkobling** — 67 foreldreløse
5. **Benchmark-drevet vektjustering** — recall/P@5 per endring

### Nøkkelfiler

| Fil | Rolle |
|-----|-------|
| `scripts/experiment_loop.py` | Hovedscript for autonom loop |
| `results.jsonl` | Append-only eksperimentlogg (ucommittet) |
| `scripts/diagnose_hypergraph.py` | Metrikk-måling |
| `scripts/build_hypergraph.py` | Rebuild hypergraf |
| `tests/test_broad_benchmark.py` | Søke-benchmark (15 cases) |
| `scripts/eval/harness.py` | Eval-harness for innholdsekstraksjon |
