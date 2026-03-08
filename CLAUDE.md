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

1. **Klassifiser ALLTID først — bruk totrinns-klassifisering.**
   Du (Claude Code) er allerede en LLM og kan klassifisere direkte.
   Ingen API-nøkkel trengs. Bruk totrinns-workflowen for bedre presisjon:

   ```python
   from byggsok.classifier import (
       build_chapter_context, build_section_fulltext_context,
       parse_classification, parse_themes, theme_context,
   )
   from byggsok.hypergraph_query import HypergraphQuery

   # Steg 1: Hent kapittelliste (~2.7k tokens) og identifiser 1-5 kapitler
   chapter_ctx = build_chapter_context()
   themes = theme_context()
   # Les chapter_ctx og velg kapitler: ["pbl-20", "sak10-4", "pbl-29"]

   # Steg 2: Hent full lovtekst for valgte kapitler (~3-10k tokens)
   section_ctx = build_section_fulltext_context(["pbl-20", "sak10-4"])
   # Les section_ctx med full lovtekst og velg 1-5 paragrafer

   # Steg 3: Valider og slå opp med feedback-loop
   section_ids = parse_classification('["lov:pbl§20-5", "lov:sak10§4-1"]')
   theme_ids = parse_themes('["strandsone", "soknadsplikt"]')
   hg = HypergraphQuery()
   results = hg.resolve_question_with_feedback(
       section_ids, theme_ids,
       keywords=["nøkkelord", "fra", "spørsmålet"],
   )
   ```

   **Hvorfor totrinns?** Steg 2 gir LLM-en tilgang til full lovtekst
   (~3-10k tokens) i stedet for bare paragraftitler. Dette fanger opp
   implisitte koblinger som titler alene ikke avslører.

   Rangeringen scorer dokumenter på fire dimensjoner:
   - **Paragraf-overlapp** — treff på flere klassifiserte §§ scorer høyere
   - **Relasjonstype** — dokumenter som *tolker* en § scorer høyere enn de
     som bare *refererer* til den
   - **Tema-match** — dokumenter tagget med klassifisert tema scorer høyere
   - **Keyword-relevans** — label-treff ×5, snippet-treff ×1, med
     synonym-ekspansjon for juridiske begreper

   **Adaptiv resultatstørrelse:** Gap-basert cutoff finner naturlige
   score-dropp og returnerer 5-15 dokumenter. Tre tiers:
   - Tier 1 (topp 5): Full innhold (maks 8k tegn/doc)
   - Tier 2 (neste 5): text_snippet (~2.7k tegn)
   - Tier 3 (neste 5): Bare label + metadata

   **Automatisk feedback-loop:** Hvis resultatene er svake (lav score, få
   strukturelle treff, eller få resultater totalt), utvides søket automatisk:
   - Naboparafer fra samme kapittel legges til
   - Bredere keyword-søk via `search(text=...)`
   - Resultater merges og re-rangeres

   Faller automatisk tilbake til fullt søk hvis rangeringen gir tomme resultater.

   **Alternativt (med API-nøkkel):** `hg.resolve_question(question)` kaller
   Haiku via Anthropic API. Krever `ANTHROPIC_API_KEY`.

2. **Bruk resultatene.** Hvert dokument har `relevance_score` og
   `matched_sections`. Baser svaret på de 3-5 høyest rangerte.

3. **Print ALT innhold fra resolve_question_with_feedback().**
   Funksjonen returnerer tier-inndelte resultater (~5-14k tokens totalt):
   - Tier 1 (topp 5): full_content (maks 8k tegn/doc)
   - Tier 2 (neste 5): text_snippet (~3k tegn/doc)
   - Tier 3 (siste 5): bare metadata

   Print alt i én operasjon — **ikke kast innhold**:

   ```bash
   python3 -c "
   from byggsok.hypergraph_query import HypergraphQuery
   hq = HypergraphQuery()
   results = hq.resolve_question_with_feedback(...)
   for i, r in enumerate(results):
       print(f'\n--- {i+1}. [score={r.get(\"relevance_score\",0)}] {r[\"id\"]} ---')
       print(r.get('label',''))
       content = r.get('full_content') or r.get('text_snippet') or ''
       if content:
           print(content)
   "
   ```

   Dette koster ~5-14k tokens — uproblematisk for hovedkonteksten.
   Tier 2-snippets inneholder ofte nøkkelinformasjon som går tapt
   om man bare printer metadata.

4. **IKKE bruk subagenter for spørsmålsoppslag.** Resultatene fra
   `resolve_question_with_feedback()` er for store for subagent-output
   (~25k token-grense). Kjør alltid oppslaget direkte med Bash i
   hovedkonteksten. Hvis du likevel må bruke en subagent, print bare
   metadata (ID + score + label) og les enkeltdokumenter etterpå med
   `hq.read_full_content(doc_id)` eller `hq.lookup_document(doc_id)`.

5. **Ikke hopp over klassifiseringen.** Direkte keyword-søk (`hg.search()`)
   gir for bred treffmengde og mangler juridisk forståelse. Klassifiseringen
   forstår sammensatte spørsmål ("garasje i strandsonen uten å søke" →
   pbl§1-8 + pbl§20-5 + sak10§4-1 + tema:strandsone + tema:unntak-soknadsplikt).

6. **Fallback.** Hvis klassifiseringen returnerer tom liste,
   bruk `hg.search(text=...)` som reserve. Feedback-loopen i
   `resolve_question_with_feedback()` håndterer dette automatisk.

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
