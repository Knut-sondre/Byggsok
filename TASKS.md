# Byggsok — Oppgaveoversikt

> Sist oppdatert: 2026-03-21 (sesjon 32)
> Formål: Konsolidert oversikt over alle aktive oppgaver.
> Erstatter tidligere separate filer i `tasks/` (arkivert).

---

## Aktiv hovedsatsing: Autoresearch-loopen

> **Mål**: Optimalisere systemets evne til å finne juridisk presise
> kilder fra alle nivåer i Eckhoffs rettskildehierarki.
> **Metode**: Mål → forbedring → rebuild → mål delta → behold/forkast.
> **Sikkerhet**: Eksperimenter kjører på `autoresearch/*`-branch,
> aldri på hovedbranch. Merge kun via PR.

### Primærmetrikker

| Metrikk | Baseline (2026-03-13) | Etter LLM-klass. | Integrert (2026-03-14) | Sesjon 5 | Sesjon 8 | Sesjon 10 | Sesjon 11 | Sesjon 13 | Sesjon 19 (nå) | Mål |
|---------|----------------------|-------------------|------------------------|----------|----------|-----------|----------|----------------|----------------|-----|
| Eckhoff snitt-dybde per § | **2.29** | **2.28** | **2.29** | **2.69** | **2.69** | **2.69** | **2.69** | **2.69** | **3.52** | ≥4.0 |
| §§ med ≥3 kildetyper | **40.1%** | **38.9%** | **38.9%** | **49.9%** | **49.9%** | **49.9%** | **49.9%** | **49.9%** | **66.5%** | ≥75% |
| eckhoff_score (judge) | **0.289** | **0.501** | **0.489** | **0.613** | **0.659** | **0.656** | **0.670** | **0.677** | **0.677** | ≥0.40 |
| recall (judge) | **0.758** | **0.964** | **0.976** | **0.986** | **0.992** | **0.987** | **0.985** | **0.985** | **0.985** | ≥0.85 |
| breadth | — | — | — | — | **0.791** | **0.782** | **0.794** | **0.801** | **0.801** | — |
| mrr | — | — | — | — | **0.668** | **0.711** | **0.767** | **0.772** | **0.772** | — |
| B+C body-dekning | — | — | — | — | — | **84%** (196/233 §§) | **84%+** (Prop 99L fikset) | **84%+** | **84%+** | ≥95% |

> **Merk (2026-03-17, sesjon 19):** DiBK-veiledninger integrert (200 filer, 101 SAK10 + 99 TEK17).
> Eckhoff snittdybde 2.69→3.52, §§ med ≥3 kildetyper 49.9%→66.5%.
> SAK10 §4-1 bokstav-splittet (21 per-bokstav guidance-noder).
> 34 TEK17-veiledningsfiler mangler (kap. 13 helt, kap. 14 helt, deler av kap. 12+15).

### Eckhoff-dekning per kildenivå

| Rettskildenivå | Type | Antall | §§ dekket | Status |
|----------------|------|--------|-----------|--------|
| 1. Lovtekst | `law_text` | 36 | 265 | OK (via kap-ekspansjon) |
| 2. Forskriftstekst | `regulation_text` | 36 | 275 | OK (via kap-ekspansjon) |
| 3. Forarbeider | `preparatory_work` | 9 | 73+ | ✅ LLM-klassifisert + Prop. 115 L integrert |
| 4. Rettspraksis | `court_ruling` | 54 | 77 | ✅ LLM-klassifisert (ratio decidendi §§) |
| 5. Forvaltningspraksis | `document` | 368 | ~301 | Bra |
| 6. Sivilombudet | `document` | 259 | ~246 | ✅ 95% dekning (13 frakoblet, alle ikke-PBL) |
| 7. Rundskriv | `circular` | 21 | 124 | ✅ LLM-klassifisert med presise §§ |
| 8. DiBK-veiledere | `guidance` | 580 | 277 | ✅ 580 noder (315 SAK10 + 265 TEK17), full dekning |

### Implementeringsstatus

| Fase | Beskrivelse | Status |
|------|-------------|--------|
| 0 | Eckhoff-metrikker i diagnose | ✅ Ferdig |
| 1 | Eckhoff-vekting + diversitetsinjeksjon i RRF | ✅ Ferdig |
| 2a | §-parsing for rettspraksis/forarbeider | ✅ Ferdig (+32 koblinger) |
| 2b | Confidence-gated Eckhoff boost | ✅ Ferdig |
| 2c | BM25 post-cutoff re-ranking | ✅ Ferdig (recall +0.017, MRR +0.093) |
| 2d | Oppdater benchmark gold docs (HR/forarbeider) | ✅ Ferdig (12/20 cases oppdatert) |
| 2e | Juster relation weights (anvender→1.8, forarbeid-til→2) | ✅ Allerede implementert |
| 2f | LLM-klassifisering av 82 Eckhoff-kilder | ✅ Ferdig (eckhoff +0.193, recall +0.266) |
| 2g | Sivilombudet-berikelse (42 frakoblet) | ✅ Ferdig (33→13 frakoblet, 95% dekning) |
| 3a | Gold doc refresh (Fase 3A) | ✅ Ferdig (22 forarbeider gold docs i 21 cases, sesjon 11) |
| 3b | Søkeforbedringsloop (Fase 3B) | **Pågår** (sesjon 1-11 ferdig, eckhoff 0.529→0.670, recall 0.973→0.985) |
| 3c | §20-1 bokstav-oppdeling | ✅ Ferdig (15 sub-noder, 173 docs mappet, boost/demotion) |
| 3d | §20-1 reklassifisering gen→spesifikk | ✅ Ferdig (49→33 gen-only, 6 korreksjoner, sesjon 13) |
| 3e | Rettspraksis-kanter fra frontmatter | ✅ Ferdig (54 dommer, snitt 4.2 §§/dom, 0 uten kanter) |
| 3f | DiBK-veiledninger integrert | ✅ Ferdig (200 filer, 925 kryssrefs, Eckhoff 2.69→3.52) |
| 3g | §4-1 bokstav-splitting + guidance-injeksjon | ✅ Ferdig (21 noder, sub-node expansion) |
| 3h | TEK17 veiledning kap. 12-15 dekning | ✅ Ferdig (34 filer kopiert, verifisert) |
| 3i | Veiledning-splitting for lange filer | ✅ Fase 4-6 ferdig (38 §§, 356/546 guidance splittet) |
| 4 | Verifisering og merge | Gjenstår |

### Fase 3j: Restrukturering av veiledningsfiler → fil-per-sub-node ✅ FERDIG

**Status:** Ferdig (sesjon 30: filrestrukturering, sesjon 32: integrasjon)

Veiledningsfiler restrukturert til `data/veiledning/SAK10/` og
`data/veiledning/Tek-17/` med to formater: single-file (196 filer) og
folder-format (38 undermapper med 384 sub-filer). Totalt 580 md-filer.

Sesjon 32: `classifier.py` og `build_hypergraph.py` oppdatert til å
lese fra ny filstruktur. Sti-bug fikset (`data/veileder/` → `data/veiledning/`).
`process_veiledning()` erstatter de broken split-funksjonene.
580 guidance-noder bygget, veiledning dekker 277 §§.

Sesjon 33: Fjernet ~1000 linjer redundant `_VEILEDNING_SPLIT_CONFIGS`
og relatert kode. Alle 35 seksjoner har folder-format — runtime-splitting
er ikke lenger nødvendig.

### P4: Integrer Prop. 115 L + cleanup ✅ FERDIG

**Status:** Ferdig (sesjon 33)

1. Prop. 115 L (2024-2025) kopiert til `data/forarbeider/`. 9 forarbeider
   totalt, koblet til 40 PBL-§§ (kap 11, 12, 12A, 17, 19).
2. `_VEILEDNING_SPLIT_CONFIGS` og ~1000 linjer relatert kode fjernet.
   Alle 35 seksjoner hadde folder-format — runtime-splitting unødvendig.
3. Lovkommentar holdes utenfor hypergrafen — brukes kun som
   kontekst-berikelse via `classifier.py` når tilhørende § er klassifisert.
4. Eckhoff: 3.25 (opp fra 3.24), ≥3 kildetyper: 302/61.8% (opp fra 299/61.1%).

### P6: Embedding-evaluering ✅ FERDIG

**Status:** Alle 3 faser ferdig. Embeddings deaktivert — netto negativ effekt.

**Fase 1: Modellsammenligning ✅**

| Modell | Delta | Verdict |
|--------|-------|---------|
| MiniLM | 0.316 | AKSEPTABEL |
| E5-large | 0.068 | UTILSTREKKELIG |
| E5-base | 0.054 | UTILSTREKKELIG |

E5-modellene feiler uavhengig av prefix-konfigurasjon (asymmetrisk re-test bekreftet).

**Fase 2: Embeddings-cache ✅** — 1073 docs cachet med MiniLM (15 sek).

**Fase 3: Benchmark ✅** — Channel 5 skader recall (-2pp) og P@5 (-3pp).

| Metrikk | Med embedding | Uten embedding | Delta |
|---------|---------------|----------------|-------|
| Recall | 83% | **85%** | -2pp |
| P@5 | 47% | **50%** | -3pp |

**Beslutning:** `disable_embeddings=True` som default. De 5 andre kanalene
(graf, paragraf-refs, keywords, BM25, hierarki) gir 85% recall alene.
Embeddings-kode beholdes for fremtidig bruk med bedre norsk modell.

Se `research/embedding-evaluering.md` for full rapport.

### Fase 3k: Retrieval-forbedringer fra gap-analyse [DELVIS FERDIG]

**Status:** 3k-1 og 3k-2 ferdig, 3k-3 og 3k-4 gjenstår
**Analyse:** `research/retrieval-gap-analyse.md`

Systematisk gjennomgang av 5 retrieval-gap-cases avdekket tre
problemklasser. Prioriterte tiltak:

#### 3k-1. L12: Seksjonstiering i overlap-scoring ✅ FERDIG

Implementert vektet overlap i `resolve_question_ranked()`:
- Core (brukerens §§): 1.5×, hierarchy: 1.0×, sub-nodes: 1.0×, signal: 0.5×
- `section_categories` dict passeres fra `resolve_question_broad()`
- Graceful fallback til enkel overlap-telling uten kategorier

**Krav:**
- [x] Implementer seksjonstiering i `resolve_question_ranked()`
- [x] Kjør benchmark (`eckhoff_judge.py`) — verifiser ingen regresjon
- [x] Kjør de 5 gap-analyse-casene manuelt — verifiser forbedring
- [x] Monitorér over 3-5 nye brukerspørsmål — logg til gap-analyse

#### 3k-2. Full LLM-gjennomgang av 627 KDD-docs ✅ FERDIG

LLM-gjennomgang av KDD-docs er utført. Henter ut §-refs, kvalitetskontroll,
bokstav-klassifisering, konsepter, kryssfelt-identifisering og oppsummering.

**Krav:**
- [x] Skriv berikelsesscript (`scripts/enrich_kdd_llm.py`)
- [x] Pilotkjør på 20 docs — verifiser alle 6 felter manuelt
- [x] Juster prompt basert på pilot
- [x] Full kjøring på 627 docs → skriv oppdaterte tags til frontmatter
- [x] Rebuild hypergraf → benchmark → verifiser forbedring
- [x] Mål: nye kanter per doc/§ (varsle hvis §20-1 > +50 nye)

#### 3k-3. L10+L11: Kryssreferanse-kanter + rettsinstitutt-ekspansjon

**Problem (R10+R12):** Paragrafer som juridisk samspiller mangler kanter.
§31-2↔§31-3↔§32-3 (intra-lovs), §12-7→kap.17 (inter-institutt).

**Fix:** Bruk lovtekstens "jf. §"-referanser + en kort tabell over
rettsinstitutt-par til automatisk §-ekspansjon.

- [ ] Parse "jf. §"-refs fra lovtekst → nye kanter (delvis ferdig i 2H)
- [ ] Lag rettsinstitutt-par-tabell (10-15 par)
- [ ] Implementer ekspansjon i klassifiseringen
- [ ] Benchmark

**Forventet effekt:** Middels (Case 4, 5)

#### 3k-4. Embedding-evaluering [DELVIS FERDIG → se P6]

**Problem:** Channel 5 (embedding-søk) er implementert men kvaliteten
for norsk juridisk tekst er uverifisert. Kan potensielt løse R1
(vokabularmismatch) uten multi-query.

- [x] Modellsammenligning: MiniLM AKSEPTABEL (delta 0.316), E5-large/base UTILSTREKKELIG
- [ ] Lag 50-100 synonym-par for norsk jus (friområde↔fellesareal etc.)
- [ ] Beregn cosine-similarity per par med MiniLM (fase 2-3 krever lokal modell)
- [ ] Dokumenter resultater i research/

**Forventet effekt:** Avhenger av resultat — kan eliminere behov for L1

#### 3k-5. Embedding fine-tuning for norsk byggesaksjuss [Avhenger av 3k-4]

**Problem:** Ferdig multilingual modell kan ha begrenset forståelse av
norsk juridisk fagspråk. Fine-tuning kan forbedre Channel 5 vesentlig.

**Forutsetninger og risiko (research/09_embedding-finetuning.md):**
- §-kobling ≠ semantisk relevans (største risiko: falske positiver i treningsdata)
- Syntetiske spørsmål kan avvike fra ekte brukerspørsmål
- 103 benchmark-cases er lite for statistisk styrke
- Ground truth er kurert av oss, ikke verifisert av jurister

**Anbefalt tilnærming:** Generer treningsdata fra *dokumentinnhold*
(ikke §-kobling). Les hvert dokument → generer 3-5 spørsmål som
akkurat det dokumentet besvarer. ~627 docs × 3 = ~1900 par.

- [ ] **Fase 0:** Kjør baseline med ferdig modell først (3k-4)
- [ ] **Fase 1:** Syntetisk datagenerering (~2000 par fra dokumentinnhold)
- [ ] **Fase 2:** Fine-tune med sentence-transformers + MultipleNegativesRankingLoss
- [ ] **Fase 3:** Integrasjon i Channel 5, mål recall-delta

**Avhengighet:** 3k-4 (baseline) må kjøres først. HuggingFace-tilgang.
**Estimert innsats:** ~4-6 dager totalt
**Forventet effekt:** Middels — Channel 5 er 1 av 6 RRF-kanaler.
Verdien avhenger av baseline-resultatene.
**Detaljert analyse:** `research/09_embedding-finetuning.md`

### Fase 2: Dekningsgap-lukking (prioritert)

#### 2A. Rettspraksis §-parsing ✅ FERDIG

Implementert `_extract_document_section_refs()` i build_hypergraph.py.
Parser §-refs fra body-tekst i rettspraksis og forarbeider.
Resultat: 32 nye seksjonskoblinger fra 9 dokumenter (3 rettspraksis, 6 forarbeider).

#### 2B. Forarbeider §-parsing ✅ FERDIG

Inkludert i 2A. Ot.prp. 45 (2007-2008) fikk +14 nye §-koblinger.

#### 2C. BM25 post-cutoff re-ranking ✅ FERDIG

Implementert i `resolve_question_broad()`. Etter gap-cutoff og
Eckhoff-injeksjoner, re-ranker «document»-type med BM25-bonus
(maks +4 poeng). Eckhoff-prioriterte typer (court_ruling,
preparatory_work, circular) er unntatt for å bevare diversitet.

Resultat: recall +0.017, MRR +0.093, eckhoff -0.005 (nøytralt).

#### 2D. Gold doc-oppdatering ✅ FERDIG

Oppdatert 12 av 20 benchmark-cases med HR-dommer, forarbeider og
rundskriv som gold docs. Benchmarken måler nå «finner du de beste
juridiske kildene» ikke bare «finner du riktige KDD-docs».

Lagt til: 5 rettspraksis, 3 forarbeider, 4 rundskriv.
8 cases uendret (ingen relevante Eckhoff-kilder tilgjengelig).

**Nøkkelinnsikt**: De fleste nye gold docs (HR/forarbeider) finnes
IKKE i søkeresultatene pga lav relasjonsvekt (anvender=1 vs tolker=3).
Dette motiverer direkte oppgave 2E.

#### 2E. Juster relation weights ✅ ALLEREDE IMPLEMENTERT

Vekter er allerede justert i `hypergraph_query.py` linje 1235-1243:
- `anvender` = 1.8 (rettspraksis, opp fra 1)
- `forarbeid-til` = 2 (forarbeider, opp fra 1)
- `tolker` = 2 (KDD, ned fra 3)
- `hjemmel` = 2.5 (lovtekst)

#### 2F. LLM-klassifisering av 82 Eckhoff-kilder ✅ FERDIG

5 parallelle agenter klassifiserte frontmatter for 82 kilder:
- 54 rettspraksis: ratio decidendi §-koblinger
- 7 forarbeider: kapittelrefs → spesifikke §§
- 21 rundskriv: PBL 1985 → PBL 2008 mapping, veilednings-§§

Nytt felt: `conclusions` (1-3 rettslige konklusjoner per dokument).
Oppdatert felt: `related` (svake koblinger → presise §§).

Resultat: eckhoff_score 0.308→0.501, recall 0.698→0.964.
Kontrollsjekk: 82/82 validert, 3 minor fikser (topics + kap-ref).

#### 2G. Sivilombudet-berikelse ✅ FERDIG

33 av 259 sivilombudet-uttalelser var frakoblet. Fikset 2026-03-14:
- Lagt til `PBL_1985_TO_2008`-mapping i `build_hypergraph.py` (26 §-mappinger)
- Utvidet `_kdd_law_section_to_node_id()` med PBL-1985 fallback
- Manuelt fikset `somb-2011-1906` (naust i strandsonen → pbl-1-8, pbl-19-2)

Resultat: 33 → 13 frakoblet, 246/259 (95%) med lovkobling.
De gjenstående 13 er genuint ikke-PBL-saker (naturforvaltning, motorvogn,
eiendomsskatt osv.) og er korrekt uten PBL-tilknytning.

#### 3E. Rettspraksis-kanter fra frontmatter ✅ FERDIG

Alle 54 rettspraksis-noder har hyperkanter via `process_data_tree()`.
Frontmatter `related`-felt resolves til `lov:pbl§X-Y` via
`_resolve_related_to_section_ids()`. Snitt 4.2 seksjoner per dom.
Ingen rettspraksis med 0 kanter (verifisert sesjon 15).

#### 2H. Kryssreferanse-resolusjon ✅ FERDIG

146 `law_cross_reference`-kanter opprettet i `enrich_sections_from_fulltext()`.
Parser §-refs (inkl. jf. §, SAK10, TEK17) fra lovtekst-noder.
Implementert i build_hypergraph.py linje 2228-2244.

#### 2I. Tema-konsistens [Lav prioritet]

110 §§ er foreldreløse (ingen dokumenter). Diagnosen har tema-forslag
klare for disse.

### Fase 3: Tofase-loop med gold doc co-evolusjon

> **Nøkkelinnsikt (2026-03-13):** Gold docs som er frosne gir
> Goodhart-effekt — loopen optimaliserer for å finne de *samme*
> dokumentene bedre, ikke for å finne *bedre* dokumenter. Loopen
> trenger to faser som alternerer.

#### Fase A: Gold doc refresh (etter grafberikelse)

```
1. Kjør søk for alle 20 benchmark-cases
2. Identifiser nye kandidater i topp-10 som ikke er gold docs
3. Vurder relevans (LLM eller manuelt) for kandidater
4. Oppdater gold docs der nye kilder er mer presise
5. Sett ny eckhoff baseline
6. Commit benchmark-endringer SEPARAT
```

**Triggere for Fase A:**
- Nye kildetyper lagt til i graf (f.eks. DiBK-veiledere)
- >50 nye kanter i hypergraf
- eckhoff_score platå i 3+ Phase B-iterasjoner
- Nye dokumenttyper dukker konsistent opp i topp-5

**Gold doc-prinsipper:**
- Gold docs representerer *ideelt* svar, ikke hva søket faktisk finner
- Inkluder kilder fra flere Eckhoff-nivåer der de finnes
- Gold docs som ALDRI finnes er verdifulle: de avdekker søke-gap
- «gold_doc_findability» = ny metrikk: andel gold docs som dukker opp

#### Fase B: Søkeoptimalisering (fast benchmark)

```
1. Gjør ÉN endring (vekter, scoring, kanter)
2. Rebuild hypergraf om nødvendig
3. python scripts/eckhoff_judge.py → mål mot baseline
4. Forbedret? Commit. Regresjon? Revert.
5. Sett ny baseline etter commit
```

**Regler:**
- Aldri endre gold docs og søkekode i samme commit
- Mål søkeendringer mot GJELDENDE benchmark
- Attributér forbedringer til én variabel om gangen

#### Manuell kjøring (før automatisering)

```bash
# ── Fase A: Gold doc refresh ──
python scripts/eckhoff_judge.py                    # Se hva søket finner
# Vurder: Finnes bedre kilder blant resultatene?
# Oppdater gold docs i tests/test_*_benchmark.py
python scripts/eckhoff_judge.py --set-baseline     # Ny baseline
git commit -m "Oppdater gold docs"

# ── Fase B: Søkeoptimalisering ──
# Gjør endring i hypergraph_query.py eller build_hypergraph.py
python scripts/build_hypergraph.py                 # Rebuild om nødvendig
python scripts/eckhoff_judge.py                    # Mål delta
# Forbedret → commit. Regresjon → revert.
python scripts/eckhoff_judge.py --set-baseline     # Oppdater baseline
```

#### Eksperiment-loop ✅ IMPLEMENTERT

`scripts/experiment_loop.py` med 13 guardrails fra `tasks/lessons.md`:

```bash
experiment_loop.py measure       # Vis metrikker
experiment_loop.py baseline      # Sett baseline
experiment_loop.py check         # Mål delta, advarer ved regresjon
experiment_loop.py cycle "desc"  # Full cycle: check + log + anbefaling
experiment_loop.py rebuild       # Rebuild + ny baseline (guardrail: baseline-after-rebuild)
experiment_loop.py status        # Branch, baseline, logg-oversikt
experiment_loop.py guardrails    # Vis alle 13 guardrails med kilder
experiment_loop.py history       # Siste eksperimenter fra results.jsonl
experiment_loop.py triggers      # Sjekk Fase A-triggere (platå, nye kanter)
```

Guardrails inkluderer: branch-sikkerhet, baseline-drift-forebygging,
BM25-regresjonsvern, Goodhart-deteksjon, ratio decidendi-krav,
og separasjon av gold doc/søkeendringer.

---

## Rettskildeinnhenting — Nye kilder (2026-03-15)

> **Analyse:** `research/rettskilder-analyse-2026-03-15.md`
> **Innhentingsprompter:** `data/incoming/INNHENTINGSPROMPTER.md`
> **Rå data:** `data/incoming/{kilde}/`
>
> Workflow: Hent rå data → `data/incoming/` → strukturer → `data/` → rebuild hypergraf

### Prioritet 1: Prop. 115 L (2024-2025) [Lavt arbeid, høy impact]

Nyeste lovendring i PBL, vedtatt juni 2025. Endrer 48 paragrafer
(fortetting, transformasjon, grunneierfinansiering). Helt fraværende.

- **Kilde:** regjeringen.no (HTML, velstrukturert)
- **Endelig plassering:** `data/forarbeider/`
- **Status:** Ikke startet
- **Impact:** +48 §§ med oppdaterte forarbeider for gjeldende rett

### Prioritet 2: KDD Lovkommentar plandelen ✅ FERDIG

Gratis kommentarutgave fra KDD (2022) som dekker alle ~150 plandel-§§.
Syntetiserer forarbeider, rettspraksis og tolkningsuttalelser.

- **Kilde:** regjeringen.no (HTML, kapittelvis)
- **Endelig plassering:** `data/lovkommentar/` (105 filer)
- **Status:** ✅ Integrert som kontekst-berikelse via `classifier.py`
  (`_load_commentary_text()` + `include_commentary`-parameter).
  Koblet direkte til lovbestemmelsen som tolkes — trenger ikke
  hypergraf-indeksering. 17 kapitler (PBL kap 0-15 + 19).
- **Impact:** PBL plandel-§§ får rik lovkommentar ved spørsmålsruting

### Prioritet 3: Nye KDD-uttalelser 2024-2025 [Lavt arbeid]

Estimert 30-60 nye tolkningsuttalelser vi mangler.
Dekker bl.a. § 19-2, §§ 27-1/27-2, § 12-14.

- **Kilde:** regjeringen.no (kjent format)
- **Endelig plassering:** `data/tolkningsuttalelser/kdd/{tema}/`
- **Status:** Ikke startet
- **Impact:** +30-60 dokumenter, oppdatert PBL-dekning

### Prioritet 4: Nye Sivilombudet 2024-2025 [Lavt arbeid]

Estimert 20-40 nye uttalelser om dispensasjon, ulovlighetsoppfølging,
reguleringsplantolkning.

- **Kilde:** sivilombudet.no (kjent format)
- **Endelig plassering:** `data/tolkningsuttalelser/sivilombudet/`
- **Status:** Ikke startet
- **Impact:** +20-40 dokumenter

### Prioritet 5: DiBK veiledning TEK17 ✅ FERDIG

DiBK publiserer offisiell veiledning for alle 133 TEK17-paragrafer.

- **Kilde:** dibk.no (HTML, forutsigbar URL) eller PDF via regjeringen.no
- **Endelig plassering:** `data/veileder/tek17/`
- **Status:** ✅ 133/133 filer integrert. 34 manglende filer kopiert fra
  kontrollsjekk og verifisert byte-for-byte (sesjon 20).
- **Impact:** TEK17 guidance 100% komplett

### Prioritet 6: DiBK veiledning SAK10 ✅ FERDIG

Samme som TEK17, men for byggesaksforskriften.

- **Kilde:** dibk.no (HTML) eller PDF
- **Endelig plassering:** `data/veileder/sak10/`
- **Status:** ✅ 101/104 filer integrert og verifisert (sesjon 21).
  Kontrollsjekk: alle 101 filer identiske (kun CRLF-forskjell).
  3 mangler (§1-5 fartøy, §14-9/§14-10 opphevet) — forventet.
  Effektivt 100% komplett.

### Prioritet 7: Kart- og planforskriften (underformål) [Middels arbeid, høy impact]

Kart- og planforskriften (vedlegg I og II) definerer den **uttømmende listen
av underformål** som kan brukes i reguleringsplan og kommuneplan. Uten denne
mangler systemet presise grenser mellom underformål — som er avgjørende for
spørsmål om bruksendring, dispensasjon og arealformål.

- **Kilde:** Lovdata: [Forskrift 2025-01-20-52](https://lovdata.no/dokument/SF/forskrift/2025-01-20-52)
  - [Vedlegg I — Arealformål i reguleringsplan](https://lovdata.no/dokument/SF/forskrift/2025-01-20-52/vedleggI)
  - [Vedlegg II — Arealformål i kommuneplanens arealdel](https://lovdata.no/dokument/SF/forskrift/2025-01-20-52/KAPITTEL_7)
  - [Vedlegg III — Hensynssoner](https://lovdata.no/dokument/SF/forskrift/2025-01-20-52/KAPITTEL_8)
  - Veiledning: [regjeringen.no](https://www.regjeringen.no/no/dokumenter/veiledning-til-forskrift-om-kart-stedfestet-informasjon-arealformal-og-digitalt-planregister/id2628439/)
- **Endelig plassering:** `data/forskrift/kart-og-planforskriften/` (YAML-filer, ikke markdown)
- **Status:** ✅ Ferdig. YAML-data (sesjon 34) + integrasjon (sesjon 35).
  8 YAML-filer med vedlegg I–VII. `_load_arealformaal()` implementert i
  `classifier.py` med hook i `read_section_texts()`. Trigges automatisk
  for § 12-5 (vedlegg I), § 11-7 (vedlegg II), § 11-8/§ 12-6 (vedlegg III).
  Støtter detailed/brief modus. Default `include_arealformaal=True`.
- **Impact:** Presise underformål-definisjoner for alle arealformål-spørsmål

#### Arkitekturbeslutning: Kontekst-berikelse, IKKE hypergraf-noder

Kart- og planforskriften er **referansedata som utfyller § 12-5 og § 11-7**,
ikke selvstendige dokumenter man søker etter. Ingen bruker spør "hva sier
kart- og planforskriften?" — de spør "kan jeg bruke tomten til kontor?" og
trenger da § 12-5 + underformål-definisjonen.

**Integrasjonsmønster:** Samme som lovkommentar og DiBK-veiledning — tredje
type kontekst-berikelse i `classifier.py`:

| Berikelse | Trigger-§§ | Kilde | Mønster |
|---|---|---|---|
| Lovkommentar | PBL plandel-§§ | `data/lovkommentar/` | `_load_commentary_text()` |
| DiBK-veiledning | SAK10/TEK17-§§ | `data/veiledning/` | `_load_guidance_text()` |
| **Arealformål** | **§ 12-5, § 11-7** | `data/forskrift/kart-og-planforskriften/` | **`_load_arealformaal()`** (ny) |

**Hva dette IKKE trenger:**
- Ingen nye noder i hypergrafen
- Ingen nye hyperkanter
- Ingen endring i `build_hypergraph.py`
- Ingen endring i søkelogikk

**Dataformat:** Strukturert YAML (ikke markdown) — underformålene er
hierarkiske data, ikke prosa:

```yaml
# data/forskrift/kart-og-planforskriften/vedlegg-I.yaml
hjemmel: pbl-12-5
type: arealformål_reguleringsplan
formål:
  1_bebyggelse_og_anlegg:
    navn: Bebyggelse og anlegg
    underformål:
      - id: boligbebyggelse
        beskrivelse: "Alle former for permanent helårs boligbebyggelse..."
      - id: sentrumsformål
        beskrivelse: "Forretninger, tjenesteyting, bolig, kontor, hotell..."
      - id: næringsbebyggelse
        beskrivelse: "Industri, håndverk, lager og øvrig næring"
  # ... 6 hovedformål totalt
kombinasjonsformål:  # Vedlegg I bokstav A
  - [boligbebyggelse, næringsbebyggelse]
  # ...
```

**Progressiv disclosure — to nivåer:**

| Klassifisert § | Hva inkluderes | Estimert størrelse |
|---|---|---|
| § 12-5 eller § 11-7 | Alle 6 hovedformål med underformål | ~2000 tegn |
| § 19-2 + arealformål-tema | Kun hovedformål-listen (uten detaljer) | ~300 tegn |

**Implementeringssteg:**
1. Manuell kopiering av vedlegg I+II+III fra Lovdata → YAML-filer
2. Ny `_load_arealformaal()` i `classifier.py`
3. Hook inn i `read_section_texts()` — trigges når § 12-5/§ 11-7 er klassifisert
4. Test med arealformål-spørsmål

**Lovhjemler for kobling (brukes i trigger-logikk, ikke graf-tagging):**

| Trigger | PBL-hjemmel | Kontekst |
|---|---|---|
| Primær | **§ 12-5** (arealformål reguleringsplan) | Vedlegg I |
| Primær | **§ 11-7** (arealformål kommuneplan) | Vedlegg II |
| Sekundær | **§ 11-8**, **§ 12-6** (hensynssoner) | Vedlegg III |
| Indirekte | § 19-2 (dispensasjon), § 20-1 d (bruksendring) | Kort formålsliste |

**Viktig kontekst:**
- «Næringsbebyggelse» er en restekategori: industri, håndverk, lager, og
  øvrig næring som ikke er eget formål. Kontor faller inn under
  «næringsbebyggelse» eller «sentrumsformål» avhengig av kontekst.
- Forskriften er ny (fastsatt 20.01.2025, i kraft 01.07.2025). Den erstatter
  den gamle forskriften fra 2009. Sjekk om det er endringer i underformål.
- Vedlegg I bokstav A definerer **kombinasjonsformål** (f.eks. bolig+næring).
- Lovdata blokkerer web-fetch — innhenting krever manuell kopiering.

### Prioritet 8: Undersøk eksterne GitHub-ressurser [Research] ✅ FERDIG

Research utført 2026-04-03. Full rapport: `research/github-repo-undersokelse.md`.

**Konklusjon:** Ingen repo gir transformativ verdi. Inkrementelle funn:

1. **DiBK tilsynsapp-sjekklister** (Apache 2.0) — mest konkret data med
   strukturerte hjemmel-referanser til TEK10/PBL/SAK10. Men dormant (2018)
   og bruker TEK10 (ikke TEK17). Kan bli ny kildetype med TEK10→TEK17-mapping.
2. **E5-large embedding-modell** (fra lovdata-legal-ai) — sterk kandidat for
   P6 embedding-evaluering. XLM-RoBERTa-basert, god norsk dekning.
3. **DiBK veiviser-utfall** — DiBKs autoritative tolkninger i JSON, men
   §-referanser er implisitte (bakt inn som terskelverdier), høy integrasjonsinnsats.
4. **cloveras/lovdata2** — nedlastingspipeline for Lovdata API. Nyttig som
   referanse for fremtidig automatisering, men vår lovdata_cache har bedre struktur.

- **Referansefil:** `research/github-ressurser-byggesak-ai.md`
- **Detaljert rapport:** `research/github-repo-undersokelse.md`
- **Impact:** Lav-middels — ingen endrer eksisterende prioritering vesentlig

### Samlet estimert effekt av gjenstående kilder

- **Eckhoff snittdybde:** 3.52 → ~3.7-4.0 (mål: ≥4.0)
- **§§ med ≥3 kildetyper:** 66.5% → ~72-78% (mål: ≥75%)

---

## Metadata-berikelse

### Veiledning (Fase 2A) — ✅ AVKLART (sesjon 27)

Analyse viste at ekstra frontmatter-felt (`summary`, `concepts`, `topics`,
`law_sections`, `llm_enriched`) **ikke påvirker søkekvalitet** for veiledning:

- Hypergrafen bruker `related` (ikke `law_sections`) for §-kobling
- Regex-deteksjon i `_process_directory()` fanger themes/concepts fra body-tekst
- `summary` lagres i node men leses aldri av query engine

Feltene fjernet fra alle 200 veiledningsfiler. Minimal standard beholdt:
`id`, `type`, `title`, `short_title`, `source_url`, `source_name`,
`date`, `status`, `related`.

### Rettspraksis, forarbeider, rundskriv (Fase 2B+2C) — ✅ FERDIG (sesjon 28)

For disse typene er `law_sections` reelt nyttig — splittet fra `related`:

- **54 rettspraksis**: `related` → `law_sections` (ratio decidendi §§),
  `concepts` lagt til, 13 year-only datoer fikset
- **8 forarbeider**: §-refs → `law_sections`, dok-refs → `related`, `concepts` lagt til
- **21 rundskriv**: §-refs → `law_sections`, `concepts` lagt til
- **Bugfix**: `build_hypergraph.py` linje 1225 leser nå `law_sections` + `related`
  (tidligere bare `related`, noe som ga Eckhoff-regresjon 3.46→3.15)
- Script: `scripts/enrich_metadata_2bc.py`

---

## Innholdsutvidelse

### DiBK tiltakskategorier — Langsiktig utbyggingsplan [Middels prioritet]

DiBK bruker ~55 tiltakskategorier i ByggSøk og søknadsskjemaer som er
finere enn PBL § 20-1 sine 14 bokstaver. Eksempler: nybygg_bolig,
tilbygg_under50, bruksendring, riving_helt, anlegg_veg, mikrohus.

Disse kategoriene er verdifulle som **supplement** til bokstav-oppdelingen,
men ikke som erstatning — de er designet for søknadsprosess, ikke
rettskildesøk. Planen har tre faser:

#### Fase A: Keyword-matching i søk [Etter bokstav-oppdeling]

Registrer DiBK-tiltakskategorier som begreps-noder (`begrep:mikrohus`,
`begrep:tilbygg_under50` etc.) med synonymer og kobling til riktig
§ 20-1-bokstav. Når en bruker søker med DiBK-terminologi, matcher
søkemotoren begrepet → bokstav → relevante dokumenter.

**Implementasjon:**
- Legg til ~55 begreps-noder med `maps_to_bokstav`-felt
- Utvid keyword-ekspansjon i `resolve_question_broad()` til å
  inkludere DiBK-synonymer
- Krever: Bokstav-oppdeling av § 20-1 (fase 1 av tiltakstype-oppdelingen)

#### Fase B: DiBK-veileder-kobling [Etter DiBK-innhenting]

Når DiBK-veiledere (~235 nye noder) legges til i grafen, kobles de
til både:
1. Riktig § 20-1-bokstav sub-node
2. Spesifikk DiBK-tiltakskategori som sekundær tag

Dette gir to navigasjonsveier: juridisk (via bokstav) og praktisk
(via tiltakskategori).

**Forutsetter:** DiBK-veiledere er innhentet og strukturert.

#### Fase C: Brukervennlig navigasjon [UI-fase]

I en fremtidig UI kan DiBK-tiltakskategorier brukes som filtre:
- Bruker velger "Nybygg > Bolig" → viser alle kilder for
  nybygg_bolig, inkludert § 20-1a docs, DiBK-veiledere,
  relevante rundskriv og rettspraksis
- Tiltakskategoriene fungerer som brukerens inngangspunkt,
  mens bokstavene fungerer som grafens søkerute

**Full DiBK-kategoriliste (for referanse):**

| Gruppe | Kategorier |
|--------|-----------|
| Nytt bygg | nybygg_bolig, nybygg_over70, nybygg_under70, nybygg_blandet_formal, mikrohus, driftsbygg_over1000, driftsbygg_under1000 |
| Tilbygg/påbygg | tilbygg_over50, tilbygg_under50, pabygg, underbygg, driftsbygg_tilbygg_over1000, driftsbygg_tilbygg_under1000 |
| Fasade/endring | fasadeendring, bruksendring, tilleggsdel_hoveddel, endring_drift, hovedombygging, endring_bygg_annet, endring_driftsbygg_over1000, endring_driftsbygg_under1000 |
| Boenhet | boenhet_oppdeling, boenhet_sammenslaing |
| Riving | riving_helt, riving_under70, riving_tilbygg_under50, riving_driftsbygg_under1000, riving_deler, riving_anlegg |
| Innvendig | innvendig_brannskille, innvendig_lydskille, innvendig_fundamenter, innvendig_barekonstruksjon, innvendig_vatrom |
| Teknisk inst. | tekn_inst_ny, tekn_inst_utvendig, tekn_inst_innvendig, tekn_inst_reparasjon |
| Anlegg | anlegg_veg, anlegg_parkering, anlegg_terreng, anlegg_konstruksjon, endring_anlegg, nytt_va_anlegg, endring_va_anlegg, nytt_off_veianlegg, endring_veianlegg |
| Skilt/reklame | skilt_liten, skilt_stor, skilt_fasade_liten, skilt_fasade_stor |
| Øvrig | innhegning, antenne, midlertidig, mindre_tiltak |
| Eiendom | grunneiendom, anleggseiendom, festegrunn, arealoverfoering |

### PBL plandelen — Rettspraksis [Middels prioritet]

PBL kap. 3-14 (~25% av loven) har nesten ingen rettspraksis.
Viktigst: kap. 11 (kommuneplan, 17 §§) og kap. 12 (reguleringsplan).

- **Mål**: 10-20 nye rettspraksis-noder for plandelen
- **Metode**: Research i Lovdata/domstolene, skriv strukturerte filer
- **Research**: Se `research/03_rettspraksis.md`

### Nye temaer [Lav prioritet]

9 juridiske områder mangler som temaer:
kommuneplan, reguleringsplan, medvirkning, konsekvensutredning,
klage, brannkrav, universell-utforming, energikrav, kvalitetssikring.

### Tematisere utaggede dokumenter [Lav prioritet]

397 dokumenter (29.3%) har 0 temaer. 164 av disse er KDD i «øvrig»-
kategorien. Kan delvis automatiseres via `law_sections` → tema-inferens.

---

## Søk og rangering

### Bokstav-presisjon re-test [Etter sub-node-koblinger er fikset]

Benchmark `tests/test_bokstav_precision.py` viser at presis bokstav-ID
(§20-1-k) slår bred (§20-1) i 4/6 cases (46% vs 33% recall). Men case
2 (garasje) og 4 (riving) taper fordi docs er koblet til parent, ikke
sub-node. Parent-fallback i resolve_question_broad() testet og forkastet
(vinner 0/6, tilfører støy).

- [ ] Fiks hypergraf-koblinger: DiBK §4-1-a → sub-node, riving-docs → §20-1-e
- [ ] Re-kjør `python tests/test_bokstav_precision.py -v`
- [ ] Hvis presis vinner 6/6: fjern statisk `_SECTION_BOKSTAV_HINTS` fra classifier.py
- [ ] Vurder om parent-fallback trengs etter koblings-fiks

### Rettskildehierarki i query-engine [Middels prioritet]

Klassifisereren har hierarki-hint (SAK10/TEK17 → PBL), men
query-engine bruker dem ikke ennå.

Gjenstår:
- [ ] `_expand_with_hierarchy()` i `hypergraph_query.py`
- [ ] Kontekstuell relasjonsvekting (boost `utfyller` for forskrifter)
- [ ] Hierarki-kanal (6. RRF-kanal)
- [ ] Signal-words pre-klassifisering

Detaljert plan: `tasks/archive/plan-database-design.md`

### Innholdsekstraksjon — produksjonskonfigurasjon [Lav prioritet]

Benchmark (5 runder, 19 strategier) anbefaler `conclusion_5k_t3_3k`:
- Tier 2: head+conclusion, 5k budsjett
- Tier 3: conclusion-aware head+tail, 3k budsjett
- CC 68.5% (opp fra 40.0% baseline)

Gjenstår:
- [ ] Implementer `conclusion_5k_t3_3k` som default
- [ ] Build-time konklusjonsekstraksjon (lagre `conclusion`-felt)

---

## Arkitektur og verktøy

### MCP-server [Middels prioritet]

Eksponer `resolve_question()`, `lookup_section()`, `search()` som
MCP-verktøy for direkte bruk fra Claude Code og andre klienter.

### Finere kanttyper [Lav prioritet]

`tolker` er for grov. Bør splittes i:
`presiserer`, `innskrenker`, `utvider`.

### TEK17 Prosjekteringsassistent [Aktiv — ny hovedsatsing]

> **Branch:** `claude/tek17-ai-design-MV1uf`
> **Modul:** `prosjektering/` (separat fra `byggsok/`, se CLAUDE.md)
> **Beslutning:** Egen modul med tre-lags arkitektur. Deler data med
> byggsok men har separat forretningslogikk.

**Mål:** AI-verktøy som tar en tiltaksbeskrivelse og produserer
strukturerte TEK17 sjekkpunkter med konkrete kravverdier.

#### Arkitektur: Tre lag

| Lag | Innhold | Metode | Status |
|-----|---------|--------|--------|
| **1. Profil** | Tiltakstype → §1-2-profil → gjeldende kapitler | YAML, deterministisk | ✅ Ferdig |
| **2. Derivasjon** | Parameterderivering + seksjon-porter (~30 regler) | YAML, deterministisk | ✅ Ferdig |
| **3. Kravresolusjon** | Konkrete kravverdier per gjeldende seksjon | LLM + veiledningsdata | ✅ Ferdig |

#### Implementeringsstatus

| Fase | Beskrivelse | Status |
|------|-------------|--------|
| **Fase 1** | Input-modell + lag 2 slanking | ✅ Ferdig |
| **Fase 1.5** | Kapittelvis verifisering | ✅ Ferdig |
| **Fase 2** | Lag 3 infrastruktur (context_loader, prompts, parser, cache) | ✅ Ferdig |
| **Fase 3** | Lag 3 QA per kapittel (kap 11, 12, 13, 14) | ✅ Ferdig |
| **Fase 4** | E2E testing (10 scenarioer, 25 pytest, 3 Lag 3-tester 100%) | ✅ Ferdig |
| **Fase 5.2** | krav_type-taksonomi + normalisering | ✅ Ferdig |
| **Fase 5.4** | Chunking av store kapitler | ✅ Ferdig |
| **Fase 5.1** | CLI-subkommando | ❌ Gjenstår |
| **Fase 5.3** | Retry + error handling | ❌ Gjenstår |
| **Fase 5.5** | Output-formatering | ❌ Gjenstår |

#### Implementerte filer

| Fil | Rolle | Status |
|-----|-------|--------|
| `prosjektering/__init__.py` | Pakke | ✅ |
| `prosjektering/tek17_profiles.yaml` | Lag 1: 60 tiltakstyper → 8 profiler | ✅ |
| `prosjektering/tek17_applicability.yaml` | Lag 2: 22 porter + 1 kapittelport | ✅ |
| `prosjektering/engine.py` | Evalueringsmotor | ✅ |
| `prosjektering/context_loader.py` | Kontekstlaster: seksjon → veiledning | ✅ |
| `prosjektering/prompts.py` | Prompt-mal + call_lag3 + chunking | ✅ |
| `prosjektering/parser.py` | Output-parser + normalize_krav_type | ✅ |
| `prosjektering/cache.py` | Runtime-cache per kapittel × params | ✅ |
| `prosjektering/krav_type_taksonomi.yaml` | Kanonisk krav_type-taksonomi (kap 11-14) | ✅ |
| `tests/test_e2e.py` | 25 tester (Lag 1+2, normalisering, chunking) | ✅ |

> Se `prosjektering/DESIGN_PLAN.md` for detaljert fase-vurdering.

---

## Husarbeid [Lav prioritet]

- [ ] Flytt 4 nyttige rot-skript til `scripts/`, slett 6 batch-varianter
- [ ] Slå sammen `CONVERSION_GUIDE.md` og `README_CONVERSION.md`

---

## Ferdig arbeid (sammendrag)

| Oppgave | Når |
|---------|-----|
| Lovdata-oppdatering (alle lovtekster) | 2026-02-27 |
| KDD-migrering (627 dokumenter) | 2026-02-25 |
| SAK10 veiledninger (20 kapitler) | 2026-02-24 |
| Sivilombudet (259 uttalelser) | Fase 2 |
| Rettspraksis (54 dommer) | Fase 2 |
| Rundskriv (21) + Forarbeider (7) | 2026-02-25 |
| Krysslov-koblinger (PBL↔SAK10↔TEK17) | 2026-03-06 |
| Tema/begrep-berikelse (542+657 tags) | 2026-03-06 |
| Søkemotor (BM25, stemming, RRF) | 2026-03-12 |
| Eckhoff-metrikker + vekting + injeksjon | 2026-03-13 |
| Kapittel→§ ekspansjon | 2026-03-13 |
| Relation weights rebalansert (anvender 1.8, forarbeid-til 2) | 2026-03-13 |
| LLM-klassifisering av 82 Eckhoff-kilder | 2026-03-14 |
| Fase 3B sesjon 1: rettspraksis §-koblinger + limit-økning | 2026-03-14 |
| Fase 3B sesjon 2-3: multi-section bonus, boost-tuning (nøytralt) | 2026-03-14 |
| Fase 3B sesjon 4: forarbeider direkte §-koblinger (related 81→288, depth 2.29→2.69) | 2026-03-15 |
| Fase 3B sesjon 5: gold doc refresh, limit→18, tema-BM25 (eckhoff 0.529→0.613) | 2026-03-15 |
| Fase 3B sesjon 6: §20-1 bokstav-oppdeling (15 sub-noder, 173 docs, boost/demotion) | 2026-03-15 |
| Fase 3B sesjon 7: §20-1 bokstav a sub-splitting (5 nivå-2 sub-noder) | 2026-03-15 |
| Fase 3B sesjon 8: Forarbeider conclusions i BM25 (eckhoff +0.041), bokstav-reklassifisering | 2026-03-15 |
| Fase 3B sesjon 9: Sammenligning av forarbeider-strategier (A/B/C/B+C), A-strategi revertert | 2026-03-15 |
| Fase 3B sesjon 10: B+C implementert i enrich_with_full_content(), regex-bugfix (+15 passages) | 2026-03-15 |
| Fase 3A+B sesjon 11: Gold doc refresh (22 forarbeider), forarbeid-til 2→2.5, Prop 99L B-dekning | 2026-03-15 |
| DiBK-veiledninger (200 filer, 925 kryssrefs, Eckhoff 2.69→3.52) | 2026-03-17 |
| SAK10 §4-1 bokstav-splitting (21 guidance-noder, guidance-injeksjon) | 2026-03-17 |
| Dokumentklassifisering 87 docs gen→bokstav (6 §§, classify script) | 2026-03-18 |
| Dokumentklassifisering 30 docs gen→bokstav manuelt (11 §§, substans-vurdert) | 2026-03-27 |
| Bokstav-nivå klassifisering i classifier.py (dynamisk hints, benchmark) | 2026-03-18 |
| Evalueringsrammeverk (19 strategier) | 2026-03-08 |

---

## Nøkkeltall

| Metrikk | Verdi |
|---------|-------|
| Noder i hypergraf | 2 473 |
| Hyperkanter | 1 604 |
| Paragraph index entries | 806 |
| Lovparagrafer totalt | 489 (PBL 252, SAK10 104, TEK17 133) |
| Lovparagrafer med full_text | 477 (97.5%) |
| Lovparagrafer med dokumenter | 364 |
| Lovparagrafer med tema-tags | 325 (66.5%) |
| KDD-tolkningsuttalelser | 368 |
| Sivilombudet-uttalelser | 259 |
| Rettspraksis | 54 (HR 20, LG 16, RT 18) |
| Forarbeider | 9 proposisjoner |
| Rundskriv | 21 |
| DiBK-veiledere | 580 noder (315 SAK10, 265 TEK17) |
| Temaer | 53 |
| Eckhoff snitt-dybde | **3.26** |
| §§ med ≥3 kildetyper | **62.0%** (303 av 489) |
| Benchmark recall | **82%** (broad), **71%** (ranked) |
| Bokstav-klassifisering | ~360 spesifikke, ~175 legitimt gen |

---

## Lessons learned

Se `tasks/lessons.md` for detaljerte oppføringer. Nøkkelprinsipper:

1. **Grafen er søkeruten** — Uten grafen: 95% recall, 8% precision.
   Med grafen: 80% recall, 32% precision. Grafen er trakten.

2. **Eckhoff definerer «godt nok»** — En § med bare KDD mangler
   lovgivervilje og domstolstolkning. Mål ≥3 kildetyper per §.

3. **Loopen bygger relasjoner** — Prioritet: (1) Parse §-refs →
   nye kanter, (2) Resolve kap→§, (3) Kryssrefs, (4) Nye dokumenter.

4. **Aldri subagenter for spørsmålsoppslag** — Output > 25k tokens.
   Kjør direkte i hovedkonteksten.

5. **Print ALT tier-innhold** — Ikke kast `full_content`/`text_snippet`.
   Resultatene er allerede budsjett-begrenset (~5-14k tokens).

6. **Gold docs må co-evolvere med grafen** — Frosne gold docs gir
   Goodhart-effekt. Oppdater etter grafberikelse. Skille benchmark-
   endringer fra søkeendringer i separate commits.

7. **Gold docs som aldri finnes avdekker søke-gap** — HR-dommer
   mangler i resultater pga lav relasjonsvekt, ikke pga irrelevans.
   Ikke fjern dem — de motiverer søkeforbedringer.
