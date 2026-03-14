# Audit-prompt: Semantisk kvalitetskontroll av sivilombudet-klassifisering

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Oppgave: Semantisk kvalitetskontroll og reparasjon av sivilombudet-klassifisering

Batch 2 (259 sivilombudet-filer) er LLM-klassifisert med topics, related
og conclusions. Du skal nå lese et utvalg av disse filene og vurdere om
klassifiseringen er juridisk korrekt — ikke bare om feltene finnes.

### Viktig: Gjør vurderingen selv — ikke bruk API

Du er allerede en LLM. Les dokumentene direkte med Read-verktøyet og
gjør den semantiske vurderingen selv i denne chatten (eller via subagenter).
**Ikke bruk `classify_documents.py` eller kall Anthropic API** — det er
kostbart og unødvendig når du kan lese og vurdere direkte.

For 41 filer som mangler conclusions: les teksten, skriv conclusions med
Edit-verktøyet. For stikkprøven: les, vurder, reparer — alt i chatten.

### Hva som skal vurderes (semantisk, ikke strukturelt)

For hvert dokument du leser, vurder:

**1. `related:` — Er §§ juridisk korrekte?**
   - Bruker Sivilombudet faktisk disse §§ som rettsgrunnlag (ratio decidendi)?
   - Eller er de bare *nevnt* i forbifarten?
   - Eksempel på feil: en sak om nabovarsling kobles til § 19-1 (dispensasjon)
     bare fordi dispensasjon nevnes én gang i teksten.
   - Eksempel på riktig: § 29-4 er koblet fordi saken AVGJØRES ut fra § 29-4.

**2. `topics:` — Er temaene dekkende og presise?**
   - Mangler relevante temaer som burde vært med?
   - Er det temaer som ikke passer innholdet?
   - Sjekk mot faktisk tema-liste: `python3 -c "from byggsok.classifier import theme_context; print(theme_context())"`

**3. `conclusions:` — Er konklusjonene generaliserbare rettsregler?**
   - GODT: «Dispensasjonsmyndigheten kan ikke delegeres til klageinstansen
     — kommunen må vurdere dette som første instans (§ 19-4).»
   - DÅRLIG: «Ombudsmannen fant at Fylkesmannen ikke hadde adgang til
     å innvilge dispensasjon i denne konkrete saken.»
   - Konklusjonene skal være regler som gjelder GENERELT, ikke
     oppsummering av saksfakta.
   - 41 filer MANGLER conclusions helt — disse må skrives fra bunnen.

**4. Manglende `conclusions:` — 41 filer**
Finn dem slik:
```bash
python3 -c "
import glob, re
files = sorted(glob.glob('data/tolkningsuttalelser/sivilombudet/**/*.md', recursive=True))
for f in files:
    with open(f) as fh: content = fh.read()
    m = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
    if m and not re.search(r'^conclusions:', m.group(1), re.MULTILINE):
        print(f)
" | wc -l
```

### Fremgangsmåte

**Fase 1: Stikkprøve (20 filer)**

Trekk 20 filer fordelt på undermapper:
```bash
python3 -c "
import glob, random, os
by_dir = {}
for f in glob.glob('data/tolkningsuttalelser/sivilombudet/**/*.md', recursive=True):
    d = os.path.dirname(f).split('/')[-1]
    by_dir.setdefault(d, []).append(f)
random.seed(42)
sample = []
for d, files in sorted(by_dir.items()):
    n = max(1, min(3, len(files)//5))
    sample.extend(random.sample(files, min(n, len(files))))
for f in sorted(sample)[:20]: print(f)
"
```

For hver fil:
1. Les hele filen (inkl. hoveddokument-teksten, ikke bare frontmatter)
2. Vurder: Hvilke §§ *anvender* Sivilombudet faktisk? Er `related:` korrekt?
3. Vurder: Er `topics:` dekkende?
4. Vurder: Er `conclusions:` (om det finnes) generaliserbare regler?
5. Noter avvik.

**Fase 2: Reparer alle avvik du finner**

For filer med manglende eller feil klassifisering:
- Skriv presise `conclusions:` (1-3 generaliserbare rettsregler)
- Korriger `related:` hvis §§ ikke stemmer med det Sivilombudet faktisk anvender
- Legg til manglende `topics:`

Bruk Edit-verktøyet direkte — ikke skriv nytt script.

**Fase 3: Reparer alle 41 filer uten `conclusions:`**

Etter stikkprøven, les og reparer alle 41 filene som mangler `conclusions:`.
Les hvert dokuments tekst og utled generaliserbare rettsregler.

### Format for conclusions (eksempel fra en god fil)

```yaml
conclusions:
- Dispensasjonsmyndigheten tilligger kommunen etter § 19-4 — klageinstansen
  kan ikke innvilge dispensasjon som ikke er søkt om og vurdert av kommunen.
- Søknad om dispensasjon må være grunngitt og eksplisitt fremsatt etter § 19-1
  — kommunen har ikke plikt til å vurdere dispensasjon av eget tiltak.
- Klageinstansens kompetanse etter fvl. § 34 begrenses av toinstansprinsippet
  og plan- og bygningslovens særregler om dispensasjonsbehandling.
```

### Etter reparasjoner

```bash
python3 scripts/build_hypergraph.py
python3 scripts/eckhoff_judge.py --diff-only
git add data/tolkningsuttalelser/sivilombudet/ hypergraph.json
git commit -m "Semantisk audit og reparasjon av sivilombudet-batch"
git push -u origin claude/batch-2-pickup-prompt-hhaXt
```

### Neste steg etter audit

Batch 3: KDD-tolkningsuttalelser uten koblinger (~563 filer).
Designet er det samme — parallelle agent-batches à 20 filer.
```
