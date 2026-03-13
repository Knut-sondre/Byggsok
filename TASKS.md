# Byggsok — Oppgaveoversikt

> Sist oppdatert: 2026-03-13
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

| Metrikk | Baseline (2026-03-13) | Etter fase 2 (delvis) | Mål |
|---------|----------------------|----------------------|-----|
| Eckhoff snitt-dybde per § | **2.29** | **2.34** | ≥3.0 |
| §§ med ≥3 kildetyper | **40.1%** (196/489) | **40.7%** (199/489) | ≥55% |
| eckhoff_score (judge) | **0.289** | **0.312** | ≥0.40 |
| recall (judge) | **0.758** | **0.775** | ≥0.85 |

### Eckhoff-dekning per kildenivå

| Rettskildenivå | Type | Antall | §§ dekket | Status |
|----------------|------|--------|-----------|--------|
| 1. Lovtekst | `law_text` | 36 | 265 | OK (via kap-ekspansjon) |
| 2. Forskriftstekst | `regulation_text` | 36 | 275 | OK (via kap-ekspansjon) |
| 3. Forarbeider | `preparatory_work` | 7 | 109 | OK kap-nivå, trenger §-parsing |
| 4. Rettspraksis | `court_ruling` | 54 | 58 | Trenger §-parsing |
| 5. Forvaltningspraksis | `document` | 368 | ~264 | Bra |
| 6. Sivilombudet | `document` | 259 | ~180 | Bra, 42 frakoblet |
| 7. Rundskriv | `circular` | 21 | 111 | Moderat |
| 8. DiBK-veiledere | — | 0 | 0 | Mangler helt |

### Implementeringsstatus

| Fase | Beskrivelse | Status |
|------|-------------|--------|
| 0 | Eckhoff-metrikker i diagnose | ✅ Ferdig |
| 1 | Eckhoff-vekting + diversitetsinjeksjon i RRF | ✅ Ferdig |
| 2a | §-parsing for rettspraksis/forarbeider | ✅ Ferdig (+32 koblinger) |
| 2b | Confidence-gated Eckhoff boost | ✅ Ferdig |
| 2c | **Semantisk relevans i graf-scoring** | **Neste** |
| 2d | Oppdater benchmark gold docs (HR/forarbeider) | Neste |
| 2e | Sivilombudet-berikelse (42 frakoblet) | Gjenstår |
| 3 | Autonom loop-infrastruktur (`experiment_loop.py`) | Gjenstår |
| 4 | Verifisering og merge | Gjenstår |

### Fase 2: Dekningsgap-lukking (prioritert)

#### 2A. Rettspraksis §-parsing ✅ FERDIG

Implementert `_extract_document_section_refs()` i build_hypergraph.py.
Parser §-refs fra body-tekst i rettspraksis og forarbeider.
Resultat: 32 nye seksjonskoblinger fra 9 dokumenter (3 rettspraksis, 6 forarbeider).

#### 2B. Forarbeider §-parsing ✅ FERDIG

Inkludert i 2A. Ot.prp. 45 (2007-2008) fikk +14 nye §-koblinger.

#### 2C-ny. Semantisk relevans i graf-scoring [Høy prioritet — NESTE]

**Kjerneproblemet**: Graf-kanalen belønner tilhørighet (riktig §), ikke
relevans (handler om spørsmålet). KDD scorer 9 per match (tolker:3),
HR-dom scorer 5 (anvender:1). En presis HR-dom som omtaler
problemstillingen direkte er mer verdt enn en generisk KDD-uttalelse
som bare er koblet til samme §.

**Løsning**: BM25-vektet graf-scoring — kombiner strukturell kobling
med tekstlikhet mot spørsmålets keywords.

**Støtteoppgave**: Oppdater benchmark gold docs med relevante HR-dommer
og forarbeider (ikke bare KDD).

#### 2D. Sivilombudet-berikelse [Middels prioritet]

42 av 259 sivilombudet-uttalelser er frakoblet. To årsaker:
- 25 filer med PBL-1985-referanser (gammel lov) → mapping til PBL-2008
- 17 filer mangler `law_sections` helt

Detaljert PBL-1985 → PBL-2008 kartlegging finnes i
`tasks/archive/plan-sivilombudet-berikelse.md`.

- **Mål**: Frakoblede < 10, dekning > 96%
- **Metode**: PBL-1985-mapping i `build_hypergraph.py`, manuell
  gjennomgang av 17 filer

#### 2D. Kryssreferanse-resolusjon [Middels prioritet]

55 §§ har `jf. §`-referanser i lovteksten som ikke er koblet som
kanter i grafen.

- **Metode**: Parse `full_text` for `jf. §`-mønstre → nye kanter
- **Effekt**: Bedre graf-traversering ved spørsmålsoppslag

#### 2E. Tema-konsistens [Lav prioritet]

110 §§ er foreldreløse (ingen dokumenter). Diagnosen har tema-forslag
klare for disse.

### Fase 3: Loop-infrastruktur

Lag `scripts/experiment_loop.py` med:
- `measure()` → Eckhoff-metrikker + diagnose
- `compare()` → delta-beregning
- `log_result()` → append til `results.jsonl`
- Branch-sikkerhet: nekter å kjøre utenfor `autoresearch/*`
- `--max-cycles`, `--dry-run`, `--target`

### Kjøre loopen manuelt (før Fase 3 er ferdig)

```bash
# 1. Mål baseline
python scripts/diagnose_hypergraph.py

# 2. Kjør benchmark
python -m pytest tests/test_broad_benchmark.py -v

# 3. Gjør EN forbedring → rebuild
python scripts/build_hypergraph.py

# 4. Mål delta
python scripts/diagnose_hypergraph.py
python -m pytest tests/test_broad_benchmark.py -v

# 5. Bra? Commit. Dårlig? Revert.
```

---

## Innholdsutvidelse

### DiBK-veiledere [Høy prioritet — mangler helt]

DiBK publiserer offisielle veiledninger for alle TEK17-paragrafer.
Disse er den viktigste manglende kildetypen.

- **Nå**: 0 DiBK-veiledere i grafen
- **Mål**: Veiledninger for TEK17 kap. 1-17
- **Metode**: Web-scraping fra DiBK, strukturering med frontmatter
- **Blocker**: Krever klargjøring av lisens/scraping-tilgang
- **Research**: Se `research/05_dibk_veiledninger.md`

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

### TEK17-strategi [Åpen beslutning]

TEK17 har 133 §§ men kun 30 (22.5%) med dokumenter.
Alternativer: (A) integrer alt her, (B) egen TEK17-graf,
(C) minimal her + egen graf. Uavklart.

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
| Evalueringsrammeverk (19 strategier) | 2026-03-08 |

---

## Nøkkeltall

| Metrikk | Verdi |
|---------|-------|
| Noder i hypergraf | 1 460 |
| Hyperkanter | 927 |
| Lovparagrafer totalt | 489 (PBL 252, SAK10 104, TEK17 133) |
| Lovparagrafer med full_text | 477 (97.5%) |
| Lovparagrafer med dokumenter | 264 (54%) |
| Lovparagrafer med tema-tags | 325 (66.5%) |
| KDD-tolkningsuttalelser | 368 |
| Sivilombudet-uttalelser | 259 |
| Rettspraksis | 54 (HR 20, LG 16, RT 18) |
| Forarbeider | 7 proposisjoner |
| Rundskriv | 21 |
| Temaer | 35 |
| Eckhoff snitt-dybde | 2.29 |
| §§ med ≥3 kildetyper | 196 (40.1%) |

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
