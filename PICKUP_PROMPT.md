# Pickup-prompt: Søkeforbedringsloop (Fase 3B, fortsettelse)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort

Hypergrafen har 1487 noder (627 dokumenter, 489 §§, 54 rettspraksis,
21 rundskriv, 8 forarbeider) og 928 hyperkanter. Benchmarken har
103 cases med 325 gold docs (auditert 2026-03-14). Alle Eckhoff-kilder
er LLM-klassifisert med ratio decidendi §-koblinger.

### Fase 3B sesjon 1 — gjennomført 2026-03-14

6 eksperimenter kjørt, 3 beholdt, 3 revertert:

| # | Eksperiment | Resultat | Beslutning |
|---|-------------|----------|------------|
| 1 | Rettspraksis §-kobling HR-2024-2308-A (§18-1, §18-3) | case 36: 0.75→1.00 | BEHOLDT |
| 2 | Rettspraksis §-kobling HR-2020-312-A (§23-3, §23-8) | case 38: 0.80→1.00 | BEHOLDT |
| 3 | Keywords i graf-kanal | recall -0.057 | REVERTERT |
| 4 | Full-content indeksering for rettspraksis/forarbeider i BM25 | recall -regresjon (alle varianter) | REVERTERT |
| 5 | Multi-section overlap RRF-kanal | recall -0.035 | REVERTERT |
| 6 | max_results 15→18 i resolve_question_broad | case 16+58: +recall, ingen regresjon | BEHOLDT |

### Aktuelle metrikker

| Metrikk | Før sesjon 1 | Etter sesjon 1 | Endring |
|---------|-------------|----------------|---------|
| recall | 0.967 | 0.976 | +0.009 |
| eckhoff_score | ~0.486 | 0.489 | +0.003 |
| MRR | ~0.720 | 0.725 | +0.005 |
| Cases med recall < 1.0 | 10 | 7 | -3 |

Hovedbranch: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

## Oppgave: Søkeforbedringsloop (Fase 3B, fortsettelse)

Fortsett eksperimentene for å forbedre søkemotoren.
Mål: øke recall og eckhoff_score uten å endre gold docs.

### Kjente gap (7 cases med recall < 1.0)

| Case | Recall | Seksjoner | Tema | Rotårsak |
|------|--------|-----------|------|----------|
| 67 | 0.00 | §20-1, §20-5 | søknadsplikt | §20-1 har 237 docs → RRF-dilution. Gold docs drukner. |
| 6 | 0.67 | §31-2, §31-4 | eksisterende byggverk | lb-2020-19894 graf-rank 28, §31-2 for bred |
| 8 | 0.75 | §28-4, §29-4 | avstand | h-8-15 graf-rank 124, §29-4=188 docs |
| 15 | 0.75 | §1-8, §19-2 | dispensasjon/strandsone | ot-prp-32-2007-2008 har BM25-rank 104 (bare 3k chars tekst) |
| 58 | 0.75 | §12-4, §13-1 | reguleringsplan | Flere gold docs utenfor topp-18 |
| 16 | 0.80 | §29-4, §19-2 | avstand/dispensasjon | h-8-15 same problem som case 8 |
| 4 | 0.86 | §1-8, §19-1, §19-2 | strandsone/dispensasjon | ot-prp-32 + flere gold docs utenfor cutoff |

### Viktige funn fra sesjon 1

1. **Brede §§ er hovedproblemet.** §20-1 (237 docs), §29-4 (188 docs),
   §19-2 (181 docs) — gold docs drukner i RRF fordi alle docs på
   disse §§ får omtrent lik graf-score.

2. **Full-content BM25 for rettspraksis/forarbeider gir regresjon.**
   Bredt vokabular i rettskilder matcher mange keywords → fortrenger
   spesifikke KDD gold docs. Alle varianter testet, alle revertert.

3. **Keywords i graf-kanal gir regresjon.** Keyword-only docs uten
   graf-koblinger forurenser graf-kanalen.

4. **Rettspraksis §-audit gir sikker forbedring.** Presise §-koblinger
   i rettspraksis-filer er lavrisiko og ga +recall for case 36 og 38.

5. **_build_search_text_cache() indekserer bare `document`-type.**
   Forarbeider/rettspraksis/rundskriv bruker bare 3000-chars
   text_snippet for BM25, ikke full tekst fra content_path.
   Fiksforsøk ga regresjon — bredt innhold fortrenger KDD.

### Prioriterte eksperimenter for sesjon 2

#### Eksperiment 7: Systematisk rettspraksis §-audit

Sesjon 1 viste at §-koblingsfikser gir sikker recall-forbedring.
Sjekk ALLE 54 rettspraksis-filer for manglende §-koblinger.
Spesielt: dommer som matcher cases med recall < 1.0.

```bash
# Finn rettspraksis som nevner §§ i tekst men mangler i related
python3 -c "
import json, re, glob
for f in sorted(glob.glob('data/rettspraksis/*.md')):
    with open(f) as fh:
        txt = fh.read()
    # Parse related from frontmatter
    related = re.findall(r'- pbl-(\d+-\d+)', txt)
    # Find § refs in body
    body = txt.split('---', 2)[-1] if '---' in txt else txt
    body_refs = set(re.findall(r'§\s*(\d+-\d+)', body))
    missing = body_refs - set(related)
    if missing:
        print(f'{f}: related={related}, body_refs_not_in_related={missing}')
"
```

#### Eksperiment 8: Case 67 — gold doc review (Fase 3A-kandidat)

Case 67 har 0% recall. `kdd-2022-22-2504-4` er koblet til §21-2/§21-4,
IKKE til case-§§ §20-1/§20-5. `somb-2022-6138` er koblet til §20-1
men drukner (rank 134 av 237). Vurder om case 67 trenger Fase 3A
(gold doc refresh) i stedet for søkeoptimalisering.

#### Eksperiment 9: Brede-§ prioritering

For §§ med >100 docs, bør dokumenter som matcher BEGGE case-§§
rangeres høyere enn de som bare matcher én. Implementer som
RRF-bonus for docs som finnes under flere av brukerens §§.

**NB:** Multi-section overlap RRF-kanal ble testet og revertert
i sesjon 1 (-0.035). Prøv i stedet en mildere variant: multiplikativ
bonus i eksisterende graf-kanal (f.eks. score × 1.2 per ekstra §-match).

#### Eksperiment 10: Kryssreferanse-resolusjon

53 §§ har `jf. §`-referanser i lovteksten uten kanter i grafen.
(Fra opprinnelig Eksperiment 1 i sesjon 1, aldri kjørt.)

```bash
# Finn §§ med kryssreferanser
python3 -c "
import json, re
with open('hypergraph.json') as f:
    hg = json.load(f)
for n in hg['nodes']:
    if n.get('type') == 'law_section':
        ft = n.get('full_text', '')
        if 'jf. §' in ft or 'jf §' in ft or 'jfr. §' in ft:
            refs = set(re.findall(r'jf[r]?\.\s*§\s*([\d-]+)', ft))
            if refs:
                print(f'{n[\"id\"]}: {refs}')
"
```

**Implementasjon:** Legg til kanter av type `relatert` fra §→§
basert på `jf. §`-refs i lovteksten i `build_hypergraph.py`.

#### Eksperiment 11: Forarbeider BM25-boost for dispensasjon

`ot-prp-32-2007-2008-dispensasjon` mangler i case 4 og 15.
Forarbeidet har graf-rank 5 men BM25-rank 104 (bare 3k chars).
Problem: full-content-indeksering for alle forarbeider gir
regresjon. Prøv selektiv boost: forarbeider som matcher ≥2
RRF-kanaler får ekstra BM25-bonus.

#### Eksperiment 12: Rundskriv §-koblingsaudit

`h-8-15-avstandskrav` mangler i case 8 og 16. Sjekk om rundskrivet
er koblet til riktige §§ (29-4). Lignende tilnærming som
rettspraksis-audit i eksperiment 7.

### Eksperiment-syklus

For HVERT eksperiment:

1. **Sett baseline FØR endring:**
   ```bash
   python scripts/eckhoff_judge.py --set-baseline
   ```

2. **Gjør ÉN endring** (vekter, scoring, kanter, eller grafbygging)

3. **Rebuild om nødvendig:**
   ```bash
   python scripts/build_hypergraph.py
   ```

4. **Mål delta:**
   ```bash
   python scripts/eckhoff_judge.py
   ```

5. **Beslutning:**
   - Forbedring → commit endringen
   - Regresjon → revert endringen
   - Nøytralt → vurder om det gir bedre Eckhoff-bredde

6. **Sett ny baseline etter commit:**
   ```bash
   python scripts/eckhoff_judge.py --set-baseline
   ```

### Regler

1. **ÉN endring per eksperiment.** Aldri endre to ting samtidig.
2. **Aldri endre gold docs.** Dette er Fase 3B (søkeoptimalisering),
   ikke Fase 3A (gold doc refresh).
3. **Aldri endre gold docs og søkekode i samme commit.**
4. **Sett baseline ETTER siste rebuild** (lessons learned).
5. **Mål NDCG og MRR** i tillegg til recall — recall alene
   skjuler rangeringsforskjeller.
6. **Logg hvert eksperiment** i stdout:

```
=== EKSPERIMENT N: [beskrivelse] ===
Endring: [hva ble gjort]
Filer: [hvilke filer ble endret]
Rebuild: ja/nei
Resultat:
  recall:       0.976 → X.XXX (±X.XXX)
  eckhoff_score: 0.489 → X.XXX (±X.XXX)
  MRR:          0.725 → X.XXX (±X.XXX)
Beslutning: BEHOLD / REVERT
Begrunnelse: [kort]
```

### Etter siste eksperiment

```bash
# Sett endelig baseline
python scripts/eckhoff_judge.py --set-baseline
git add results/eckhoff_baseline.json
git commit -m "Oppdatert baseline etter søkeforbedringsloop sesjon 2"
```

Rapporter til slutt:
- Antall eksperimenter kjørt
- Antall beholdt vs revertert
- Recall-forbedring totalt (fra 0.976)
- eckhoff_score-forbedring totalt (fra 0.489)
- Cases som fikk bedre recall (med detaljer)
- Forslag til Fase 3A (gold doc refresh) for case 67

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| byggsok/hypergraph_query.py | Søkemotor (vekter, RRF, Eckhoff-injeksjon) |
| scripts/build_hypergraph.py | Grafbygging (§-parsing, kantopprettelse) |
| scripts/eckhoff_judge.py | Evaluering (--set-baseline) |
| tests/test_broad_benchmark.py | 103 cases med gold docs (IKKE ENDRE) |
| results/eckhoff_baseline.json | Baseline for sammenligning |
| tasks/lessons.md | Lessons learned (les før du starter) |
| CLAUDE.md | Prosjektkontekst og konvensjoner |
| TASKS.md | Oppgaveoversikt og status |

## Avhengigheter

```bash
pip install PyStemmer rank_bm25  # Kreves for søkemotor
```
```
