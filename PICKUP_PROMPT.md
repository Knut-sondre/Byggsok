# Pickup-prompt: Forarbeider B+C-strategi (Fase 3C, sesjon 10)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort

Hypergrafen har 1507 noder (627 dokumenter, 489 §§, 20 §20-1 sub-noder,
54 rettspraksis, 21 rundskriv, 8 forarbeider) og 928 hyperkanter.
Benchmarken har 103 cases med 325 gold docs (auditert 2026-03-15).
Alle Eckhoff-kilder er LLM-klassifisert med ratio decidendi §-koblinger.

### Fase 3B sesjon 10 — B+C datafundament (ferdig)

Alle 8 forarbeider-filer er manuelt gjennomgått og forbedret:

| Dekning | Antall |
|---------|--------|
| Related §§ totalt | 275 |
| Strategy C (conclusions) | 275/275 (100%) |
| Strategy B (body ### §) | 206/275 (75%) |
| B+C (begge) | 205 |
| C-only (bare conclusion) | 70 (bevisst — indirekte berørte §§) |

Branch: `claude/review-pickup-prompt-PjEWe` (2 commits)

### Fase 3B sesjon 9 — sammenligning av forarbeider-strategier

Fire strategier for forarbeider-innholdsrelevans ble systematisk testet:

| Strategi | Beskrivelse | Fokus | Intent | Snitt tegn |
|----------|-------------|-------|--------|------------|
| A: Per-kapittel BM25-splitting | Splitter conclusions i BM25-sub-docs per PBL-kapittel | **27%** | 9/12 | 1775 |
| B: §-segmentert passage-ekstraksjon | Finner `### § XX-Y`-seksjoner i proposisjonsteksten | **86%** | 6/12 | 1310 |
| C: Conclusions-mapping | Mapper conclusions til spesifikke §§ fra frontmatter | **96%** | 3/12 | 542 |
| **B+C: Kombinert** | Conclusions (C) + passage-ekstraksjon (B) | **88%** | **8/12** | 1920 |

**Konklusjon:** B+C er klart best — 88% fokus (vs 27% for A), 8/12 legislativ
intensjon, og gir *både* kuratert konklusjon og departementets begrunnelse.

**A-strategi er revertert.** Den ga eckhoff +0.016 men bare 27% innholdsfokus.
B+C gir bedre innholdsrelevans uten å forurense BM25-indeksen med virtuelle sub-docs.

Testskript: `scripts/test_forarbeid_strategies.py`

### Aktuelle metrikker (etter A-revert)

| Metrikk | Sesjon 8 | Sesjon 9 (nå) |
|---------|----------|---------------|
| recall | 0.992 | **0.984** |
| eckhoff_score | 0.659 | **0.656** |
| breadth | 0.791 | **0.782** |
| Eckhoff snitt-dybde | 2.69 | **2.69** |

Hovedbranch: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

## Oppgave: Implementer B+C-strategi for forarbeider

B+C påvirker **innholdsekstraksjon** (Tier 1/2/3), IKKE BM25-rangering.
Endringene skal inn i `enrich_with_full_content()` og/eller
`_extract_relevant_passages()` i `byggsok/hypergraph_query.py`.

---

### 1. Implementer Strategi C — Conclusions-mapping

**Hva:** Bygg en mapping `§ → [relevante conclusions]` fra forarbeider-
frontmatter. Når et forarbeid er i søkeresultatene og vi vet hvilke §§
spørsmålet handler om, returnér den §-spesifikke conculsion.

**Hvor:**
- Lazy-load conclusions-mapping i HypergraphQuery (likt _eckhoff_conclusions)
- Parse §-referanser i conclusions-tekst: `§ 20-1 Søknadspliktige tiltak: ...`
- Bygg dict: `{forarbeid_id: {section_num: [conclusion_text]}}`

**Bruk:**
- I `enrich_with_full_content()`, for preparatory_work-noder, inkluder
  matchende conclusions som en `conclusions_for_query`-felt
- Conclusions er korte (200-400 tegn) og svært fokuserte

---

### 2. Implementer Strategi B — §-segmentert passage-ekstraksjon

**Hva:** Forbedre passage-ekstraksjon for forarbeider til å finne og
returnere seksjoner under `### § XX-Y`-overskrifter i proposisjonsteksten.

**Hvor:** I `_extract_relevant_passages()` eller en ny metode
`_extract_forarbeid_section()`.

**Metode:**
1. For forarbeider med `### § XX-Y` overskrifter i body:
   - Finn overskriften som matcher query-§
   - Returner alt innhold fra overskriften til neste overskrift av samme nivå
2. Fallback til eksisterende §-regex-matching med kontekst

**Fordel over nåværende:** Returnerer hele §-seksjonen (300-1500 tegn)
med departementets begrunnelse, sitater fra lovteksten, og kontekst —
ikke bare 200 tegn rundt en §-referanse.

---

### 3. Kombiner B+C i enrich_with_full_content()

**Hva:** For forarbeider i søkeresultater, bygg innhold slik:

```
=== Departementets konklusjon (fra Ot.prp. 45) ===
§ 20-1 Søknadspliktige tiltak: [conclusion fra frontmatter]

=== Fra proposisjonsteksten ===
### § 20-1 — Tiltak som krever søknad og tillatelse
[passage fra body]
```

**Implementering:**
- Tier 1 (topp 5): Full B+C med max 3000 tegn per forarbeid
- Tier 2 (neste 5): Bare C (conclusions, ~200-400 tegn)
- Tier 3 (resten): Bare C (conclusions) som `relevant_passages`

---

### 4. Mål forbedring

**Metrikk 1:** Kjør `scripts/test_forarbeid_strategies.py` — verifiser at
B+C-innhold faktisk brukes i output.

**Metrikk 2:** Kjør `python scripts/eckhoff_judge.py` — mål eckhoff-endring.
B+C endrer innholdsekstraksjon, ikke rangering, så eckhoff bør være stabil
mens innholdskvaliteten forbedres.

**Metrikk 3:** Manuell inspeksjon av 3-4 cases der forarbeider er i topp 5:
- Case 11 (§20-4, ot-prp-45 er gold doc)
- Case 41 (§21-2, ot-prp-45 er gold doc)
- Dispensasjon-case (§19-2, ot-prp-32-dispensasjon)
- Ferdigattest-case (§21-10)

Sjekk: Får brukeren §-spesifikt innhold fra forarbeidet, eller generisk?

---

### Eksperiment-syklus

For HVERT eksperiment:

1. `python scripts/eckhoff_judge.py --set-baseline`
2. Gjør ÉN endring
3. `python scripts/eckhoff_judge.py`
4. Forbedring/nøytralt → commit. Regresjon → revert.

### Regler

1. **ÉN endring per eksperiment.** Aldri endre to ting samtidig.
2. **B+C endrer innholdsekstraksjon, IKKE rangering/BM25.**
3. **Ikke legg til virtuelle sub-docs i BM25** (det var A-strategi).
4. **Conclusions-mapping er et query-time lookup**, ikke en indeks-endring.

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| byggsok/hypergraph_query.py | Søkemotor — `enrich_with_full_content()` (linje ~1088), `_extract_relevant_passages()` (linje ~965), `_smart_tier1/tier2` (linje ~891/937) |
| scripts/test_forarbeid_strategies.py | Sammenligner A/B/C/B+C innholdsrelevans (12 test-cases) |
| scripts/eckhoff_judge.py | Evaluering (--set-baseline, limit=18) |
| tests/test_broad_benchmark.py | 103 cases med gold docs |
| data/forarbeider/ot-prp-45-2007-2008.md | Hovedforarbeid byggesaksdel (78 conclusions, `### §`-overskrifter) |
| data/forarbeider/ot-prp-32-2007-2008-plandelen.md | Hovedforarbeid plandel (90 conclusions, 79 `### §`-overskrifter) |
| tasks/lessons.md | Lessons learned |

## Viktige detaljer om forarbeider-strukturen

**Frontmatter conclusions-felt:**
```yaml
conclusions:
  - "§ 20-1 Søknadspliktige tiltak: Gir en uttømmende liste..."
  - "§ 20-2 Søknad med ansvarsrett: Hovedsøknadsformen..."
```
Hver conclusion starter med `§ XX-Y Tittel:` og gir 1-3 setninger
med departementets begrunnelse.

**Body-struktur:**
```markdown
## Kapittel 20 — Søknadssystemet
### § 20-1 — Tiltak som krever søknad og tillatelse
Departementet videreførte hovedprinsippet om at...
### § 20-2 — Søknad med ansvarsrett
...
```
Hver `### §`-seksjon er 200-1500 tegn med proposisjonsteksten.

**NB:** Noen filer bruker `## §` (ot-prp-32-dispensasjon, prop-64-l).
Parseren MÅ matche både `## §` og `### §` heading-nivåer.

## Avhengigheter

```bash
pip install PyStemmer rank_bm25  # Kreves for søkemotor
```
```
