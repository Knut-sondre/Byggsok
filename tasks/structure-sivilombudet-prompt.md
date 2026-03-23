# Prompt: Strukturering av sivilombudet-uttalelser

> Oppgaven har to deler:
> 1. **Steg 1 (script)**: Kjør i denne sesjonen — mekaniske fikser
> 2. **Steg 2 (manuell)**: Kjør i nye sesjoner — 53 filer med tom `related`

---

## Steg 1: Mekaniske fikser (script)

Kjør dette scriptet FØRST. Det fikser alt som ikke krever lesing av teksten:

```bash
python3 -c "
import glob, yaml, re

TOPIC_REPLACEMENTS = {
    'gebyr': ['saksbehandling'],
    'innsigelse': ['reguleringsplan', 'plankrav'],
    'nabovarsling': ['saksbehandling', 'soknadsplikt'],
    'innlosning': ['reguleringsplan', 'fradeling'],
    'utbyggingsavtale': ['rekkefolgekrav', 'infrastruktur-tilknytning'],
    'atkomst': ['infrastruktur-tilknytning'],
    'frittliggende-smaabygg': ['unntak-soknadsplikt'],
    'landbruk': ['arealformaal'],
    'uteoppholdsareal': ['reguleringsplan'],
    # estetikk krever manuell vurdering — hoppes over her
}

FIELD_ORDER = [
    'id', 'type', 'title',
    'summary', 'question_summary', 'conclusion_summary',
    'topics', 'concepts',
    'source_url', 'source_name', 'date', 'last_verified',
    'status', 'issuer', 'case_reference',
    'law_sections', 'llm_enriched', 'related', 'conclusions',
]

def rewrite_frontmatter(fm):
    changed = False

    # 1. Fjern short_title
    if 'short_title' in fm:
        del fm['short_title']
        changed = True

    # 2. Erstatt ugyldige topics
    topics = fm.get('topics') or []
    new_topics = []
    for t in topics:
        if t in TOPIC_REPLACEMENTS:
            for replacement in TOPIC_REPLACEMENTS[t]:
                if replacement not in new_topics:
                    new_topics.append(replacement)
            changed = True
        else:
            if t not in new_topics:
                new_topics.append(t)
    if new_topics != topics:
        fm['topics'] = new_topics
        changed = True

    return changed

def ordered_dump(fm):
    lines = []
    for key in FIELD_ORDER:
        if key not in fm:
            continue
        val = fm[key]
        if isinstance(val, list):
            if not val:
                lines.append(f'{key}: []')
            elif key == 'conclusions':
                lines.append(f'{key}:')
                for item in val:
                    # Multi-line YAML string
                    item_str = str(item)
                    if len(item_str) > 80 or '\\n' in item_str:
                        wrapped = item_str.replace('\\n', '\n')
                        first_line = wrapped[:70] if len(wrapped) > 70 else wrapped
                        rest = wrapped[70:] if len(wrapped) > 70 else ''
                        lines.append(f'  - \"{item_str}\"')
                    else:
                        lines.append(f'  - \"{item_str}\"')
            else:
                lines.append(f'{key}:')
                for item in val:
                    lines.append(f'  - {item}')
        elif isinstance(val, bool):
            lines.append(f'{key}: {str(val).lower()}')
        elif isinstance(val, str):
            if '\\n' in val or ':' in val or '\"' in val or len(val) > 80:
                lines.append(f'{key}: >')
                for para_line in val.strip().split('\\n'):
                    lines.append(f'  {para_line.strip()}')
            else:
                lines.append(f'{key}: {val}')
        else:
            lines.append(f'{key}: {val}')
    # Add any keys not in FIELD_ORDER
    for key in fm:
        if key not in FIELD_ORDER:
            lines.append(f'{key}: {fm[key]}')
    return '\\n'.join(lines)

files = sorted(glob.glob('data/tolkningsuttalelser/sivilombudet/*.md'))
stats = {'short_title_removed': 0, 'topics_fixed': 0, 'total': 0}

for f in files:
    with open(f) as fh:
        content = fh.read()
    m = re.match(r'^---\n(.*?)\n---\n(.*)', content, re.DOTALL)
    if not m:
        continue

    fm = yaml.safe_load(m.group(1))
    body = m.group(2)

    had_short = 'short_title' in fm
    old_topics = list(fm.get('topics') or [])

    changed = rewrite_frontmatter(fm)

    if changed:
        if had_short and 'short_title' not in fm:
            stats['short_title_removed'] += 1
        if old_topics != (fm.get('topics') or []):
            stats['topics_fixed'] += 1
        stats['total'] += 1

        # Rewrite using yaml.dump to preserve structure
        new_fm = yaml.dump(fm, allow_unicode=True, default_flow_style=False, sort_keys=False)
        new_content = f'---\n{new_fm}---\n{body}'
        with open(f, 'w') as fh:
            fh.write(new_content)

print(f'Filer endret: {stats[\"total\"]}')
print(f'short_title fjernet: {stats[\"short_title_removed\"]}')
print(f'Topics fikset: {stats[\"topics_fixed\"]}')
"
```

**Etter scriptet**: Verifiser YAML-syntaks og commit:

```bash
# Verifiser
python3 -c "
import glob, yaml, re
errors = 0
for f in sorted(glob.glob('data/tolkningsuttalelser/sivilombudet/*.md')):
    with open(f) as fh: content = fh.read()
    m = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
    if m:
        try: yaml.safe_load(m.group(1))
        except Exception as e: print(f'YAML ERROR: {f}: {e}'); errors += 1
print(f'{errors} errors')
"

# Sjekk ugyldige topics
python3 -c "
import glob, yaml, re
valid = {'ansvarsrett','arealformaal','avstand-hovedregel','avstand-spesialtiltak','bortfall-av-tillatelse','bruksendring','dispensasjon','eksisterende-byggverk','ferdigattest','fradeling','grad-av-utnytting','hensynssone','hovedombygging','igangsettingstillatelse','infrastruktur-tilknytning','kommuneplan','konsekvensutredning','medvirkning','midlertidig-brukstillatelse','midlertidig-forbud','midlertidige-tiltak','naturfare','overgangsbestemmelser','plankrav','rammetillatelse','reguleringsplan','rekkefolgekrav','saksbehandling','soknadsplikt','statlig-planlegging','strandsone','tilsyn','tiltaksklasse','ulovlighetsoppfoelging','universell-utforming','unntak-soknadsplikt'}
for f in sorted(glob.glob('data/tolkningsuttalelser/sivilombudet/*.md')):
    with open(f) as fh: content = fh.read()
    m = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
    if m:
        front = yaml.safe_load(m.group(1))
        for t in (front.get('topics') or []):
            if t not in valid:
                print(f'  {t} i {f.split(\"/\")[-1]}')
"

# Rebuild hypergraf og commit
python3 scripts/build_hypergraph.py
git add data/tolkningsuttalelser/sivilombudet/ hypergraph.json
git commit -m "Mekanisk opprydding sivilombudet: fjern short_title, fiks ugyldige topics"
```

---

## Steg 2: Manuell gjennomgang — kun 53 filer med tom `related`

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.
> Kjør som batches à 15-20 filer per sesjon (~3 sesjoner totalt).

### Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md for full kontekst.

## Oppgave: Fyll ut `related` for 53 sivilombudet-filer

53 filer i `data/tolkningsuttalelser/sivilombudet/` har `related: []`.
Du skal lese hver fil og fylle ut `related` med de §§ Sivilombudet
faktisk ANVENDER som rettsgrunnlag (ratio decidendi).

### Viktig: Les og vurder selv — ikke bruk API

Du er en LLM. Les dokumentene med Read-verktøyet og gjør vurderingene
direkte. **Ikke kall Anthropic API.**

### Finn filene

```bash
python3 -c "
import glob, yaml, re
for f in sorted(glob.glob('data/tolkningsuttalelser/sivilombudet/*.md')):
    with open(f) as fh: content = fh.read()
    m = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
    if m:
        front = yaml.safe_load(m.group(1))
        if not (front.get('related') or []):
            print(f)
"
```

### Bakgrunn

Sivilombudet-uttalelser skiller seg fra KDD-uttalelser:

1. **Dobbelt fokus**: De drøfter nesten alltid BÅDE prosessuelle spørsmål
   (fvl. §§ 11a, 17, 34) OG materielle spørsmål (PBL-§§). `related`
   skal kun inneholde PBL/SAK10/TEK17-§§, IKKE forvaltningsloven.

2. **Lange tekster**: Den juridiske kjernen finnes i avsnittet
   «Ombudsmannens/Sivilombudets syn på saken». Les dette grundig.
   Saksfakta og bakgrunn kan skummes.

3. **Eldre saker**: Noen filer refererer til PBL 1985-paragrafer
   (f.eks. `pbl-93`). Bruk disse som de er i related — ikke konverter
   til PBL 2008 med mindre du er 100% sikker.

### Slik vurderer du `related`

**related** = de §§ Sivilombudet faktisk TOLKER eller ANVENDER.

Eksempel på RIKTIG related:
- Saken drøfter om kommunen har overholdt § 32-1 → `pbl-32-1` inn
- Saken tolker dispensasjonsvilkårene i § 19-2 → `pbl-19-2` inn
- Saken vurderer saksbehandlingsfrist i § 21-7 → `pbl-21-7` inn

Eksempel på FEIL related:
- § nevnes kun som bakgrunn/kontekst → skal IKKE inn
- fvl. § 17 eller § 34 → skal IKKE inn (forvaltningsloven, ikke PBL)
- Saken handler egentlig om sanitærreglement, ikke PBL → kan ha tom related

**Format**: `pbl-XX-X` (uten `lov:` prefix). SAK10: `sak10-X-X`.

**Ikke kopier blindt fra `law_sections`** — det feltet er bredere.

Noen filer kan ha tom related med god grunn (saken handler f.eks. primært
om forvaltningsloven eller sanitærreglement). I så fall: behold tom og
noter hvorfor.

### Per fil — fremgangsmåte

1. Les frontmatter (første 40-50 linjer) — noter `law_sections`
2. Les «Ombudsmannens syn på saken» — identifiser §§ som faktisk anvendes
3. Fyll ut `related` med Edit — kun ratio decidendi §§
4. Sjekk om topics er korrekte mens du er inne i filen (bonus)

### Etter batchen

```bash
# Sjekk gjenstående tomme related
python3 -c "
import glob, yaml, re
count = 0
for f in sorted(glob.glob('data/tolkningsuttalelser/sivilombudet/*.md')):
    with open(f) as fh: content = fh.read()
    m = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
    if m:
        front = yaml.safe_load(m.group(1))
        if not (front.get('related') or []):
            count += 1
            print(f)
print(f'Gjenstår: {count}')
"

# Rebuild og commit
python3 scripts/build_hypergraph.py
git add data/tolkningsuttalelser/sivilombudet/ hypergraph.json
git commit -m 'Fyll ut related for sivilombudet-batch N (M filer)'
```

### Sikkerhetsregler

- **Ikke endre `id`, `type`, `source_url`, `date`, `case_reference`**
- **Ikke endre brødteksten** (innholdet etter `---`)
- **Ikke endre `law_sections`** — dette trenger egen audit
- **Ikke endre `conclusions`** — de er allerede gode (verifisert i stikkprøve)
- **PBL 1985-refs**: Bruk som de er. Feil mapping er verre enn gammel ref.
```

---

## Status (oppdatert 2026-03-23)

### Steg 1: Mekaniske fikser ✅ FERDIG
- `short_title` fjernet fra alle 259 filer
- Ugyldige topics erstattet (38 filer)

### Steg 2: Manuell gjennomgang av `related` ✅ FERDIG
- 38 av 53 filer fikk `related` utfylt i tidligere sesjoner
- 15 gjenstående filer gjennomgått 2026-03-23 — **alle er genuint ikke-PBL-saker**:
  - 2007-1345: Viltloven (fellingstillatelse hjort)
  - 2008-2300: Tollregulering (erstatning for ugyldig vedtak)
  - 2008-961: Industrikonsesjonsloven (gruvedrift, samiske rettigheter)
  - 2009-535: Lotteriloven (tilbakekall av godkjenning)
  - 2009-717: Eigedomsskattelova (takseringsmetoder)
  - 2010-1516: Generell forvaltningsrett (misligheter Halden kommune)
  - 2011-1327: Naturmangfoldloven (reinsperregjerde)
  - 2011-1789: Matrikkelloven (oppmålingsgebyr)
  - 2013-3031: Forsøksloven (snøscooterløyper)
  - 2016-2083: Folkehelseloven (lydnivå utested)
  - 2020-1978: Sanitærreglement (vannledningsbrudd, PBL feilaktig sitert av kommune)
  - 2021-2848: Offentleglova (saksbehandlingstid innsynsklager)
  - 2021-659: Forvaltningsloven (saksbehandlingstid klagenemnd)
  - 2022-3926: Konsesjonsloven (sameie landbrukseiendom)
  - 2022-4668: Forvaltningsloven (utestengelse fra ishall)

Alle 15 har `related: []` med god grunn — ingen PBL/SAK10/TEK17-bestemmelser anvendes.

## Nøkkeltall (endelig)

| Felt | Status |
|------|--------|
| Totalt filer | 259 |
| Med utfylt `related` | 244 (94%) |
| Med tom `related` (korrekt) | 15 (genuint ikke-PBL) |
| Ugyldige topics | 0 (alle fikset) |
| `short_title` | 0 (alle fjernet) |
| Conclusions | Gode (verifisert 5/5) |
| Summary-felter | Gode (verifisert 5/5) |

## Hva som IKKE gjøres (og hvorfor)

| Oppgave | Hvorfor droppe |
|---------|---------------|
| Gjennomgå alle 259 conclusions | Stikkprøve 5/5 viste at alle er generaliserbare rettsregler |
| Gjennomgå alle 244 utfylte related | Stikkprøve 3/3 viste korrekte §§ |
| Gjennomgå alle summary-felter | Stikkprøve 5/5 viste god kvalitet |
| Fjerne eller endre concepts | Brukes aktivt av hypergrafen |
