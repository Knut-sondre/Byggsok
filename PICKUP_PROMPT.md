# Pickup-prompt: §20-1 Videre forbedring (Sesjon 14)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 13)

### §20-1 reklassifisering — gen → spesifikk bokstav

1. **16 gen-docs reklassifisert** til spesifikke bokstaver (a-n).
   Gen-only gikk fra 49 → 33. Commit: `77bb2cd`.

2. **3 feil-klassifiseringer korrigert** basert på faktisk lovtekst:
   - kdd-2014-14-6652-2: f→d (bruksendring er bokstav d)
   - kdd-2017-17-1539-2: g→k (terrenginngrep er bokstav k)
   - kdd-2022-22-6880-2: f→d (bruksendring eksisterende bygning)
   Commit: `e3865de`.

3. **Viktig funn — PICKUP_PROMPT hadde feil bokstavdefinisjoner.**
   d, f, g, k var alle feil. Korrigert (se under).

4. **54 rettspraksis har 0 hyperkanter** — de finnes i paragraph_index
   men har ingen graf-kanter, selv om frontmatter har `related`-felt.
   Build-scriptet oppretter ikke kanter fra disse. Viktig for videre arbeid.

Branch: `claude/rewrite-pickup-prompt-20-1-GKLgn`

### Nåværende metrikker

| Metrikk | Verdi |
|---------|-------|
| eckhoff_score | ~0.678 |
| recall | ~0.988 |
| breadth | ~0.806 |
| mrr | ~0.772 |

---

## KORREKTE §20-1 bokstavdefinisjoner (fra lovtekst)

**VIKTIG**: Bruk ALLTID disse definisjonene. Tidligere sesjoner hadde
feil definisjoner for d, f, g og k.

| Bokstav | Tiltakstype |
|---------|-------------|
| a | oppføring, tilbygging, påbygging, underbygging av bygning, konstruksjon eller anlegg |
| b | vesentlig endring eller vesentlig reparasjon av tiltak som nevnt under a |
| c | fasadeendring |
| d | bruksendring eller vesentlig utvidelse eller vesentlig endring av tidligere drift |
| e | riving av tiltak som nevnt under a |
| f | oppføring, endring eller reparasjon av bygningstekniske installasjoner |
| g | oppdeling eller sammenføyning av bruksenheter i boliger, annen ombygging som medfører fravikelse fra bolig |
| h | oppføring av innhegning mot veg |
| i | plassering av skilt- og reklameinnretninger |
| j | plassering av midlertidige bygninger, konstruksjoner eller anlegg |
| k | vesentlig terrenginngrep |
| l | anlegg av veg, parkeringsplass og landingsplass |
| m | opprettelse av ny grunneiendom, ny anleggseiendom eller nytt jordsameie, opprettelse av ny festegrunn for bortfeste som kan gjelde i mer enn 10 år, eller arealoverføring |
| n | vesentlig endring av bygning, konstruksjon eller anlegg slik at det i det vesentlige blir som et nytt tiltak (hovedombygging) |
| gen | Behold KUN for docs som genuint handler om §20-1 søknadspliktsystemet generelt (prosedyre, prosess, ikke tiltak) |

### For bokstav a: sub-nivåer

| Sub-nivå | Beskrivelse |
|----------|-------------|
| a:oppforing | Ny oppføring av bygning |
| a:tilbygg | Tilbygging, påbygging, underbygging |
| a:konstruksjon | Konstruksjon (bru, mur, dam etc.) |
| a:anlegg | Anlegg (vei, kai etc.) |
| a:plassering | Plassering av bygning/konstruksjon |

---

## OPPGAVER (prioritert rekkefølge)

### 1. Rettspraksis-kanter fra frontmatter [HØY PRIORITET]

54 rettspraksis-noder har 0 hyperkanter. De finnes i `_paragraph_index`
men mangler graf-kanter. Frontmatter har `related`-felt (f.eks.
`related: [pbl-20-1, pbl-20-2]`) som ikke brukes av `build_hypergraph.py`.

**Oppgave:** Utvid `build_hypergraph.py` til å opprette `tolker`/`anvender`-
hyperkanter fra rettspraksis `related`-felt. Forventet: 58→100+ §§ med
rettspraksis-dekning.

**Metode:**
1. Finn hvor rettspraksis-noder opprettes i `build_hypergraph.py`
2. Parse `related`-felt → opprett hyperkanter til `lov:pbl§X-Y`
3. Rebuild og mål: Eckhoff-dybde og rettspraksis-dekning bør øke

### 2. Gjenstående gen-docs (33 stk)

Det gjenstår 33 gen-only docs. Mange av disse er genuint generelle
(ot-prp-45, prop-99-l, rundskriv). Mål: ~15-20 gen, ikke 0.

### Metode for videre reklassifisering

For HVER gen-only doc:

1. **Les dokumentets innhold** (tittel, summary, conclusions, body)
2. **Identifiser tiltakstypen** ut fra tabellen over
3. **For bokstav a**: velg sub-nivå
4. **Oppdater** `data/pbl_20_1_bokstav_mapping.yaml`
5. **Rebuild og mål** — ingen endring uten positiv/nøytral metrikk

### Klassifiseringsregler

- Et dokument kan ha **flere bokstaver** (f.eks. [d, j])
- Fokuser på **hva tiltaket ER**, ikke konsekvenser/håndhevelse
- Rundskriv og forarbeider om §20-1-systemet generelt = `gen`
- HR-dommer og KDD om konkret tiltak = ALLTID spesifikk bokstav
- **Les dokumentet først** — ikke gjett fra ID alene

---

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| `data/pbl_20_1_bokstav_mapping.yaml` | Doc → bokstav mapping (173 docs) |
| `scripts/build_hypergraph.py` | `inject_bokstav_subnodes()` linje ~1946 |
| `byggsok/hypergraph_query.py` | Sub-node boosting linje ~2149 |
| `tests/test_broad_benchmark.py` | 103 cases med gold docs |
| `scripts/eckhoff_judge.py` | Evaluering |
| `tasks/lessons.md` | Se §20-1 lessons (2026-03-15) |

## Lessons learned (sesjon 13)

1. **Verifiser bokstavdefinisjoner mot faktisk lovtekst** — ikke stol
   på hukommelse eller tidligere prompts. Les PBL §20-1 direkte.
2. **Goodhart-effekt**: Optimering mot benchmark kan skjule feil
   definisjoner. Hvis «korrekt» reklassifisering gir regresjon,
   sjekk om definisjonene dine er riktige, ikke bare gold docs.
3. **Mål etter HVER batch** — ikke samle opp mange endringer.
4. **Rettspraksis-kanter mangler** — 54 dommer uten hyperkanter er
   et strukturelt problem som bør fikses i build_hypergraph.py.
```
