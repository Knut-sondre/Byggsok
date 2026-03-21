# Prompt: Strukturering av sivilombudet-uttalelser

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.
> Kjør som batches à 20-30 filer per sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Oppgave: Strukturforbedring av 259 sivilombudet-uttalelser

Filene ligger i `data/tolkningsuttalelser/sivilombudet/`. De har allerede
YAML-frontmatter med `conclusions`, `topics`, `law_sections`, `related`
og `concepts`. Du skal gjennomgå ALLE 259 filer og forbedre kvaliteten.

### Viktig: Les og vurder selv — ikke bruk API

Du er en LLM. Les dokumentene med Read-verktøyet og gjør vurderingene
direkte. **Ikke kall Anthropic API.**

---

## Bakgrunn om Sivilombudet-uttalelser (les dette først)

Sivilombudet-uttalelser skiller seg fra KDD-uttalelser:

1. **Dobbelt fokus**: De drøfter nesten alltid BÅDE prosessuelle spørsmål
   (saksbehandling, begrunnelse, frist, informasjonsplikt) OG materielle
   spørsmål (lovtolkning, vilkårsvurdering, skjønnsutøvelse). 225 av
   259 filer har topic `saksbehandling`. Ikke fjern den — den er nesten
   alltid korrekt. Men sørg for at de materiellrettslige temaene OGSÅ
   er med.

2. **Rettskildevekt**: Sivilombudet er ikke et forvaltningsorgan som KDD.
   Uttalelsene er _anbefalinger_ med stor faktisk betydning. Mange
   uttalelser tvinger forvaltningen til å endre praksis (se «Forvaltningens
   oppfølging»-seksjoner). Conclusions bør reflektere den _generelle
   rettsregelen_ — ikke bare at ombudet «kritiserte» kommunen.

3. **Lange, komplekse tekster**: Mange filer er 15-40 KB med detaljert
   saksgjennomgang. Den juridiske kjernen finnes typisk i avsnittet
   «Ombudsmannens/Sivilombudets syn på saken» — les dette grundig.
   Saksfakta og bakgrunn kan skummes.

4. **Eldre saker (2006-2011)**: 68 filer refererer til PBL 1985-paragrafer
   (f.eks. `pbl-93`, `pbl-95`, `pbl-70`). Disse er markert med
   `law_sections: [pbl-93]`. Ikke endre disse til nye PBL-§§ med mindre
   du er SIKKER på tilsvarende bestemmelse i PBL 2008.

---

## Hva som skal gjøres per fil

### 1. `conclusions` — Kvalitetskontroll (1-4 stk)

Alle 259 filer har allerede conclusions (226 har 3, 33 har 2).
Nåværende kvalitet er generelt god — de fleste er allerede
generaliserbare rettsregler. Vurder likevel:

**a) Er de generaliserbare rettsregler?**

GODT (generell regel):
```yaml
- Kommunen plikter å forfølge alle overtredelser av plan- og bygnings-
  loven — ressursmangel fritar ikke fra plikten etter §§ 1-4 og 32-1.
```

DÅRLIG (saksspesifikk oppsummering):
```yaml
- Tromsø kommune hadde 381 ubehandlede ulovlighetsvarsler og overholdt
  ikke plikten til ulovlighetsoppfølging.
```

De fleste eksisterende conclusions er av den gode typen. Endre bare
de som faktisk er saksspesifikke — ikke reformuler noe som allerede
fungerer.

**b) Fanger de BÅDE prosessuelle og materielle poenger?**

Mange uttalelser drøfter f.eks. dispensasjon (§ 19-2) OG saksbehandling
(begrunnelsesplikt). Da skal conclusions dekke begge:
```yaml
conclusions:
- Dispensasjon fra LNF-formål krever tilstrekkelige opplysninger om
  tiltakets størrelse, høyde og plassering — jo mer inngripende
  bestemmelsen er, jo strengere krav til opplysningsgrunnlag (§ 19-2).
- Forvaltningen kan ikke utsette vurderingen av dispensasjonsvilkårene
  til byggesaksbehandlingen — dispensasjonsvedtaket gjelder kun det
  konkrete tiltaket som er beskrevet.
```

**c) Er antallet riktig?**

- 1 conclusion: Kun for enkle saker med ett rettslig poeng
- 2 conclusions: Typisk prosessuelt + materielt poeng
- 3 conclusions: Standard for saker med flere drøftelser
- 4 conclusions: Kun for komplekse saker med 3+ distinkte rettslige spørsmål

Ikke legg til conclusions bare for å nå 3. Kvalitet > kvantitet.

### 2. `topics` — Korriger ugyldige og legg til manglende

**Gyldige topics** (36 stk — bruk KUN disse):
```
ansvarsrett, arealformaal, avstand-hovedregel, avstand-spesialtiltak,
bortfall-av-tillatelse, bruksendring, dispensasjon, eksisterende-byggverk,
ferdigattest, fradeling, grad-av-utnytting, hensynssone, hovedombygging,
igangsettingstillatelse, infrastruktur-tilknytning, kommuneplan,
konsekvensutredning, medvirkning, midlertidig-brukstillatelse,
midlertidig-forbud, midlertidige-tiltak, naturfare, overgangsbestemmelser,
plankrav, rammetillatelse, reguleringsplan, rekkefolgekrav,
saksbehandling, soknadsplikt, statlig-planlegging, strandsone, tilsyn,
tiltaksklasse, ulovlighetsoppfoelging, universell-utforming,
unntak-soknadsplikt
```

**Ugyldige topics som finnes i filene** — erstatt slik:

| Ugyldig | Erstatning | Antall filer |
|---------|------------|--------------|
| `gebyr` | `saksbehandling` (gebyr er prosessuelt) | 22 |
| `innsigelse` | `reguleringsplan` + `plankrav` | 5 |
| `nabovarsling` | `saksbehandling` + `soknadsplikt` | 4 |
| `innlosning` | `reguleringsplan` + `fradeling` | 3 |
| `utbyggingsavtale` | `rekkefolgekrav` + `infrastruktur-tilknytning` | 1 |
| `estetikk` | `avstand-hovedregel` eller `plankrav` (les saken) | 1 |
| `atkomst` | `infrastruktur-tilknytning` | 1 |
| `frittliggende-smaabygg` | `unntak-soknadsplikt` | 1 |
| `landbruk` | `arealformaal` | 1 |
| `uteoppholdsareal` | `reguleringsplan` | 1 |

Når du erstatter: les alltid saken for å velge riktig erstatning.
Tabellen er veiledende.

### 3. `related` — Gjennomgå ALLE 259 filer

**53 filer har tomt `related: []`** — disse MÅ fylles ut.

**206 filer har utfylt related** — gjennomgå disse også. Sjekk:
- Er §§ korrekte (ratio decidendi, ikke bare nevnt i forbifarten)?
- Mangler det §§ som uttalelsen faktisk ANVENDER som rettsgrunnlag?
- Inneholder den §§ som bare er perifert nevnt?

**Format**: `pbl-XX-X` (uten `lov:` prefix). SAK10: `sak10-X-X`.

**Viktig**: `related` skal inneholde paragrafene som uttalelsen TOLKER
eller ANVENDER. `law_sections` inneholder alle §§ som nevnes i teksten
(bredere). Ikke kopier blindt fra `law_sections` til `related`.

### 4. `summary`, `question_summary`, `conclusion_summary` — Kvalitetssjekk

Sjekk at disse tre feltene er:
- **Presise** — fanger sakens kjerne, ikke for generelle
- **Korrekte** — stemmer med innholdet i uttalelsen
- **Tilstrekkelig informative** — en jurist skal kunne vurdere
  relevansen uten å lese hele dokumentet

Ikke skriv om noe som allerede fungerer. Korriger kun feil eller
vesentlige mangler.

### 5. `concepts` — Behold og kvalitetskontroller

`concepts` brukes aktivt i hypergrafen (concept-noder, søkerangering,
CLI-visning). **Ikke fjern dem.** Sjekk at de er relevante for sakens
innhold. Legg til manglende concepts hvis åpenbart.

### 6. Fjern `short_title`

`short_title` brukes ikke av hypergrafen og er ofte bare en avkuttet
kopi av `title`. Fjern feltet fra alle filer.

---

## Fremgangsmåte

### Batch-strategi

259 filer er for mange for én sesjon. Arbeid i batches à 20-30 filer,
sortert kronologisk:

```bash
# Batch 1: 2006-2008 (de eldste, ofte PBL 1985-refs)
ls data/tolkningsuttalelser/sivilombudet/200[678]*.md | wc -l

# Batch 2: 2009-2011
ls data/tolkningsuttalelser/sivilombudet/20{09,10,11}*.md | wc -l

# ... osv
```

### Per fil

1. **Les frontmatter** (første 55 linjer) — noter eksisterende felter
2. **Les «Ombudsmannens syn på saken»** — dette er den juridiske kjernen
3. **Vurder alle felter**: conclusions, topics, related, summary-felter,
   concepts
4. **Rediger** med Edit — én fil om gangen

### Rekkefølge innad i filen

1. Fjern `short_title`
2. Korriger `topics` (ugyldig → gyldig, legg til manglende)
3. Gjennomgå og korriger `related`
4. Kvalitetskontroller `conclusions`
5. Sjekk summary-feltene
6. Sjekk `concepts`

### Etter hele batchen

```bash
# Verifiser YAML-syntaks
python3 -c "
import glob, yaml, re
for f in sorted(glob.glob('data/tolkningsuttalelser/sivilombudet/*.md')):
    with open(f) as fh: content = fh.read()
    m = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
    if m:
        try: yaml.safe_load(m.group(1))
        except: print(f'YAML ERROR: {f}')
"

# Sjekk at ingen ugyldige topics gjenstår
python3 -c "
import glob, yaml, re, collections
valid = {'ansvarsrett','arealformaal','avstand-hovedregel','avstand-spesialtiltak','bortfall-av-tillatelse','bruksendring','dispensasjon','eksisterende-byggverk','ferdigattest','fradeling','grad-av-utnytting','hensynssone','hovedombygging','igangsettingstillatelse','infrastruktur-tilknytning','kommuneplan','konsekvensutredning','medvirkning','midlertidig-brukstillatelse','midlertidig-forbud','midlertidige-tiltak','naturfare','overgangsbestemmelser','plankrav','rammetillatelse','reguleringsplan','rekkefolgekrav','saksbehandling','soknadsplikt','statlig-planlegging','strandsone','tilsyn','tiltaksklasse','ulovlighetsoppfoelging','universell-utforming','unntak-soknadsplikt'}
for f in sorted(glob.glob('data/tolkningsuttalelser/sivilombudet/*.md')):
    with open(f) as fh: content = fh.read()
    m = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
    if m:
        front = yaml.safe_load(m.group(1))
        for t in (front.get('topics') or []):
            if t not in valid:
                print(f'UGYLDIG: {t} i {f}')
"

# Sjekk at related ikke er tom (skal være 0 etter)
python3 -c "
import glob, yaml, re
for f in sorted(glob.glob('data/tolkningsuttalelser/sivilombudet/*.md')):
    with open(f) as fh: content = fh.read()
    m = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
    if m:
        front = yaml.safe_load(m.group(1))
        if not (front.get('related') or []):
            print(f'TOM related: {f}')
"

# Rebuild og commit
python3 scripts/build_hypergraph.py
git add data/tolkningsuttalelser/sivilombudet/ hypergraph.json
git commit -m "Strukturforbedring sivilombudet-batch N: topics, related, conclusions"
```

---

## Kvalitetskriterier

Etter alle batches skal:

| Metrikk | Krav |
|---------|------|
| Filer med `short_title`-felt | 0 (alle fjernet) |
| Filer med ugyldige topics | 0 |
| Filer med `related: []` | 0 (alle utfylt) |
| Conclusions som er saksspesifikke | <10% (stikkprøve 20 filer) |
| Conclusions per fil | 1-4 (ingen med 0 eller 5+) |
| Related gjennomgått | 259 av 259 (alle) |

## Sikkerhetsregler

- **Ikke endre `id`, `type`, `source_url`, `date`, `case_reference`**
- **Ikke endre brødteksten** (innholdet etter `---`)
- **Ikke fjern eksisterende conclusions** — bare skjerp formuleringen
  eller legg til manglende dimensjoner
- **Ikke endre `law_sections`** — dette feltet er bredere enn `related`
  og trenger egen audit
- **PBL 1985-refs**: Ikke konverter `pbl-93` til `pbl-21-4` o.l.
  med mindre du er 100% sikker. Feil mapping er verre enn gammel ref.
- **Behold `saksbehandling` som topic** — nesten alle sivilombudet-saker
  har en prosessuell dimensjon. Fjern den bare hvis saken utelukkende
  er materielt orientert (svært sjelden).
- **Behold `concepts`** — de brukes aktivt av hypergrafen.
```

---

## Nøkkeltall (baseline før endring)

| Felt | Status |
|------|--------|
| Totalt filer | 259 |
| Med conclusions | 259 (226×3, 33×2) |
| Med `related: []` (tom) | 53 |
| Med `related` (utfylt) | 206 (snitt 2.1 §§) |
| Ugyldige topics | 10 ulike (39 filer totalt) |
| Filer med `concepts` | 259 (beholdes) |
| Filer med `short_title` | 259 (skal fjernes) |
| PBL 1985-refs i `law_sections` | 63 (i filer fra 2006-2011) |
