# Audit-prompt: Kontroll av sivilombudet-klassifisering

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Oppgave: Kvalitetskontroll av sivilombudet-klassifisering

Batch 2 (259 sivilombudet-filer) er klassifisert og committet.
Gjennomfør en strukturert kvalitetskontroll og reparer feil.

### Kjente problemer å fikse

**Problem 1: 41 filer mangler `conclusions:`-felt**

Disse filene ble klassifisert uten at `conclusions:` ble lagt til
i frontmatter. Kjør dette for å se listen:

```python
import glob, re
files = sorted(glob.glob('data/tolkningsuttalelser/sivilombudet/**/*.md', recursive=True))
for f in files:
    with open(f) as fh: content = fh.read()
    m = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
    if m and not re.search(r'^conclusions:', m.group(1), re.MULTILINE):
        print(f)
```

For hver fil: les innholdet, utled 1-3 rettslige konklusjoner fra
dokumentets tekst, og skriv dem inn som `conclusions:`-lista i
frontmatter (etter `related:`-feltet).

Format:
```yaml
conclusions:
- Første rettslige konklusjon som generell regel.
- Andre konklusjon om fremgangsmåte eller vilkår.
```

### Kontrollspørsmål å sjekke (stikkprøve)

Trekk ut 15 tilfeldig valgte filer og svar på disse for hver:

1. **related-format**: Er referansene på formen `pbl-19-2`, `sak10-3-1`
   (ikke `lov:pbl§19-2` eller andre varianter)?

2. **related-relevans**: Stemmer §§ med dokumentets faktiske innhold?
   Sjekk at det ikke er feil-koblinger (f.eks. at en sak om nabovarsel
   ikke er koblet til dispensasjons-§§ alene).

3. **topics-dekning**: Er alle relevante temaer fra `THEME_REGEX` og
   `KNOWN_CONCEPTS` (se `scripts/build_hypergraph.py`) tatt med?

4. **conclusions-kvalitet**: Er konklusjonene generaliserbare regler
   (ikke bare oppsummering av saksfakta)?

5. **llm_enriched: true**: Er feltet til stede i alle filer?

### Kontrollmetode

```bash
# Trekk 15 tilfeldige filer
python3 -c "
import glob, random
files = glob.glob('data/tolkningsuttalelser/sivilombudet/**/*.md', recursive=True)
sample = random.sample(files, 15)
for f in sample: print(f)
"
```

Les 3 filer fra hvert temaundermappe for bredde:
- dispensasjon/
- saksbehandling/
- avstand-hovedregel/
- soknadsplikt/
- ett av de andre

### Statistikk å verifisere

Etter reparasjoner, kjør:

```bash
python3 -c "
import glob, re
files = glob.glob('data/tolkningsuttalelser/sivilombudet/**/*.md', recursive=True)
with_related = sum(1 for f in files if (lambda c: bool(re.search(r'^related:\n- ', c, re.MULTILINE)))(open(f).read()))
with_conclusions = sum(1 for f in files if (lambda c: bool(re.search(r'^conclusions:', c, re.MULTILINE)))(open(f).read()))
with_llm = sum(1 for f in files if 'llm_enriched: true' in open(f).read())
print(f'Totalt: {len(files)}')
print(f'Med related (ikke tom): {with_related}')
print(f'Med conclusions: {with_conclusions}')
print(f'Med llm_enriched: {with_llm}')
"
```

Forventede verdier:
- related (ikke tom): ~245 (14 har legitimt tom related pga ikke-PBL-innhold)
- conclusions: 259 (alle skal ha dette)
- llm_enriched: 259 (alle)

### Etter reparasjoner

```bash
python3 scripts/build_hypergraph.py
python3 scripts/eckhoff_judge.py --diff-only
```

Commit med beskrivende melding og push til `claude/batch-2-pickup-prompt-hhaXt`.

### Neste steg etter audit

Batch 3: KDD-tolkningsuttalelser uten koblinger (~563 filer).
Kjør med `scripts/classify_documents.py --type kdd --write` i
parallelle agent-batches på 20 filer av gangen.
```
