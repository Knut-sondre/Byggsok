# Plan: Bedre tema/konsept-integrasjon i klassifisering og søk

> Oppgave: Gjør temaer og konsepter til førsteklasses borgere i klassifiseringspipelinen
> Branch: `claude/integrate-lovdata-texts-0EV5l`
> Dato: 2026-02-27

## Problemanalyse

### Rotårsak: § 1-7-eksempelet

Bruker spør: *"Er det mulig å omsøke rammesøknad for et tiltak før reguleringsplan er godkjent?"*

**Forventet**: pbl § 1-7 ("Felles behandling av plan- og byggesak") — som eksplisitt sier
"Søknad om rammetillatelse kan følge reguleringsplanforslaget og behandles sammen med planforslaget"

**Fikk**: §§ 12-1, 21-2, 21-4, 12-4 — relevante men ikke kjernebestemmelsen

**Tre samvirkende årsaker:**

1. **Klassifisereren ser bare titler** — "Felles behandling av plan- og byggesak" inneholder
   verken "rammetillatelse", "rammesøknad" eller "reguleringsplan". Haiku må gjette
   basert på abstrakt juss-terminologi.

2. **Ingen konsept-boost** — `begrep:rammetillatelse` er allerede knyttet til § 1-7 via
   hyperkanter, men denne informasjonen brukes ALDRI i klassifiseringen.

3. **Ingen temaer/konsepter i prompt** — De 34 temaene og 82 konseptene er usynlige
   for klassifikatoren. De brukes kun som etterpåklokskap etter at seksjoner er valgt.

### Systemisk gap

| Komponent | Bruker temaer? | Bruker konsepter? | Problem |
|-----------|:---:|:---:|---------|
| `classifier.py` | Nei | Nei | Kjerneproblemet |
| `resolve_question()` | Nei (ranking) | Nei (ranking) | Bare enrichment |
| `search()` | Ja (filter) | Ja (filter) | Krever manuelt flagg |
| `lookup_section()` | Ja | Ja | Bare enrichment |

### Dekningsgap (227 seksjoner har 0 dokumenter → 0 temaer/konsepter)

Mange viktige seksjoner har ingen tolkningsuttalelser koblet til seg, og får
dermed aldri temaer eller konsepter gjennom hyperkant-mekanismen. Disse trenger
*direkte* tema/konsept-kobling til seksjonsnoden.

## Løsningsstrategi

### Fase 1: Berik klassifikator-kontekst (høy effekt, lav risiko)

**Mål**: Gi klassifisereren mer enn bare titler å jobbe med.

#### 1a. Legg til nøkkelord-annotering per seksjon i strukturfilene

Legg til et valgfritt `keywords`-felt i YAML-strukturfilene:

```yaml
"1-7":
  title: Felles behandling av plan- og byggesak
  keywords: [rammetillatelse, rammesøknad, parallellbehandling, reguleringsplan, plansak]
```

- Bare for seksjoner der tittelen er utilstrekkelig (anslagsvis 30-60 stk)
- Nøkkelord hentes fra `full_text` + fagterminologi
- Fokus på de tre brukergruppene: ansvarlig søker, byggesaksbehandler, eiendomsinvestor

#### 1b. Utvid classifier.py til å inkludere nøkkelord

Endre `build_section_list()` til å vise:
```
  pbl § 1-7: Felles behandling av plan- og byggesak [rammetillatelse, parallellbehandling, reguleringsplan]
```

Estimert token-økning: ~500-1000 tokens (fra 7000 til ~8000). Godt innenfor Haiku-vinduet.

#### 1c. Legg til konsept-tag i seksjonslisten

For seksjoner med tilknyttede konsepter (via hyperkanter), append automatisk
de 2-3 viktigste konseptene i seksjonslisten.

### Fase 2: To-trinns retrieval (middels effekt, middels risiko)

**Mål**: Bruk konsept-søk som supplement til LLM-klassifisering.

#### 2a. Konsept-ekstraksjon fra spørsmål

Ny funksjon i `classifier.py`:

```python
def extract_concepts(question: str, concepts: list[str]) -> list[str]:
    """Finn konsepter nevnt i spørsmålet via enkel keyword-matching."""
```

Matcher ord i spørsmålet mot de 82 konseptnavnene. "rammesøknad" → `begrep:rammetillatelse`.

#### 2b. Konsept-basert seksjonslookup

Ny funksjon i `hypergraph_query.py`:

```python
def sections_for_concept(concept_id: str) -> list[str]:
    """Returner alle seksjoner knyttet til et konsept via hyperkanter."""
```

#### 2c. Merge-strategi i resolve_question()

```python
def resolve_question(question):
    # 1. LLM-klassifisering (eksisterende)
    llm_sections = classify(question)

    # 2. Konsept-basert lookup (ny)
    concepts = extract_concepts(question, all_concepts)
    concept_sections = sections_for_concepts(concepts)

    # 3. Merge: LLM-resultater først, deretter konsept-treff som ikke overlapper
    merged = llm_sections + [s for s in concept_sections if s not in llm_sections]
    return merged[:7]  # Maks 7 resultater
```

### Fase 3: Direkte tema/konsept-kobling for isolerte seksjoner (lav effekt, lav risiko)

**Mål**: Gi de 227 seksjonene uten dokumenter minimum en tema-tilknytning.

#### 3a. Automatisk tema-inferens fra full_text

Script som analyserer `full_text` for alle 227 isolerte seksjoner og foreslår
1-3 temaer basert på nøkkelord-matching mot de 34 eksisterende temaene.

#### 3b. Lagre direkte tema/konsept-tilknytning

Nytt felt i hypergraf-noder:

```json
{
  "id": "lov:pbl§1-7",
  "type": "law_section",
  "direct_themes": ["tema:saksbehandling", "tema:plankrav"],
  "direct_concepts": ["begrep:rammetillatelse", "begrep:reguleringsplan"]
}
```

Disse brukes i `lookup_section()` i tillegg til hyperkant-deriverte temaer.

### Fase 4: Nye temaer for viktige manglende områder (lav prioritet)

Vurder å legge til temaer som mangler:
- `tema:parallellbehandling` (plan + byggesak)
- `tema:tiltaksklasser` (tiltaksklasse 1-3)
- `tema:brannsikkerhet`
- `tema:energikrav`
- `tema:universell-utforming`

## Implementeringsrekkefølge

| # | Oppgave | Effekt | Risiko | Filer |
|---|---------|--------|--------|-------|
| 1 | Keyword-annotering i YAML (30-60 stk) | Høy | Lav | `data/*_struktur.yaml` |
| 2 | Utvid `build_section_list()` med nøkkelord | Høy | Lav | `byggsok/classifier.py` |
| 3 | Konsept-ekstraksjon fra spørsmål | Middels | Lav | `byggsok/classifier.py` |
| 4 | Konsept→seksjon-lookup | Middels | Lav | `byggsok/hypergraph_query.py` |
| 5 | Merge i `resolve_question()` | Høy | Middels | `byggsok/hypergraph_query.py` |
| 6 | Direkte tema/konsept for isolerte seksjoner | Lav | Lav | `scripts/build_hypergraph.py` |
| 7 | Nye temaer | Lav | Lav | `scripts/build_hypergraph.py` |

## Verifikasjon

Test med disse spørsmålene som har kjente gaps:

1. "Er det mulig å omsøke rammesøknad for et tiltak før reguleringsplan er godkjent?"
   → Skal returnere § 1-7 + § 21-2 + § 12-15
2. "Hvilke krav gjelder for tiltaksklasse 3?"
   → Skal returnere SAK10 kap 9-11 seksjoner
3. "Hva er kravene til brannsikkerhet i bolighus?"
   → Skal returnere TEK17 kap 11 seksjoner
4. "Kan kommunen kreve opparbeidelse av uteoppholdsareal?"
   → Skal returnere § 17-2

## Risiko og avveininger

- **Token-kostnad**: Fase 1 øker prompt med ~1000 tokens. Neglisjerbart.
- **Falske positiver**: Konsept-matching (fase 2) kan gi for mange treff.
  Mitigering: maks 2 ekstra seksjoner fra konsept-lookup.
- **Vedlikehold**: Nøkkelord i YAML krever manuelt vedlikehold.
  Mitigering: Generer automatisk fra full_text, manuell kuratering for viktigste.
- **Backward-compat**: Alle endringer er additive. Eksisterende API bevares.
