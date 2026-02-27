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

### Dekningsanalyse — 222 av 489 seksjoner (45%) uten tema/konsept

| Lov | Orphan-seksjoner | Andel | Mest kritiske gap |
|-----|:---:|:---:|-------------------|
| PBL | 65 | 25.8% | Planprosedyrer (§11-12–14), ekspropriasjon (§15-1–6), forvaltningsrett (§1-9) |
| SAK10 | 60 | 57.7% | Definisjoner (§1-1–3), kvalitetssikring (§10), sertifisering (§13), kontroll (§14) |
| TEK17 | 97 | 72.9% | Brannsikkerhet (§11-5–16), sikkerhet (§10), tilgjengelighet (§12), energi (§14) |

TEK17 er verst — nesten 3/4 av alle tekniske forskriftsbestemmelser har null
tema-tilknytning. Hele kapittel 11 (brannsikkerhet, 15 paragrafer) er usynlig
for temabasert navigering.

### Manglende kritiske temaer

| Manglende tema | Antall orphan-§§ med nøkkelord | Brukergruppe |
|----------------|:---:|----------------|
| brannsikkerhet | 13 | Alle |
| universell-utforming | 16 | Alle |
| tiltaksklasser | 13 | Ansvarlig søker, byggesaksbehandler |
| energikrav | 11 | Alle |
| rammetillatelse | 1+ | Ansvarlig søker, eiendomsinvestor |

### Overbelastet tema: "saksbehandling"

`tema:saksbehandling` er tagget i 395 av 627 dokumenter (63%) men dekker bare
192 seksjoner. Temaet er for bredt — alt fra kommunal saksbehandling til
statlig klage til tidsfrister.

### Persona-dekning

| Persona | Relevante §§ | Med temaer | Dekning |
|---------|:---:|:---:|:---:|
| Ansvarlig søker | ~58 | 31 | 53% |
| Byggesaksbehandler | ~78 | 35 | 44% |
| Eiendomsinvestor | ~87 | 64 | 73% |

Byggesaksbehandlere har dårligst dekning — spesielt planprosedyrer (§11-12–18)
og sentral godkjenning (§12-16–17, §22-1) mangler temaer helt.

---

## Løsningsstrategi

### Fase 1: Berik klassifikator-kontekst (HØY effekt, lav risiko)

**Mål**: Gi klassifisereren mer enn bare titler å jobbe med.

#### 1a. Legg til nøkkelord-annotering per seksjon i strukturfilene

Legg til et valgfritt `keywords`-felt i YAML-strukturfilene:

```yaml
"1-7":
  title: Felles behandling av plan- og byggesak
  keywords: [rammetillatelse, rammesøknad, parallellbehandling, reguleringsplan, plansak]
```

**Prioritert annoterings-omfang (ca. 80 seksjoner):**
- ~30 PBL-seksjoner med abstrakte titler (kap 1, 11-12, 15-18, 20-23)
- ~25 SAK10-seksjoner (kap 1, 6, 10-14)
- ~25 TEK17-seksjoner (kap 10-14)

Nøkkelord genereres automatisk fra `full_text` med script, deretter manuell
kuratering for de viktigste. Fokus på fagterminologi som ikke fremgår av tittelen.

#### 1b. Utvid classifier.py til å inkludere nøkkelord

Endre `build_section_list()` til å vise:
```
  pbl § 1-7: Felles behandling av plan- og byggesak [rammetillatelse, parallellbehandling, reguleringsplan]
```

Estimert token-økning: ~500-1000 tokens (fra 7000 til ~8000). Godt innenfor Haiku-vinduet.

#### 1c. Legg til konsept-tag i seksjonslisten

For seksjoner med tilknyttede konsepter (via hyperkanter), append automatisk
de 2-3 viktigste konseptene i seksjonslisten. Gjelder de 262 seksjonene som
allerede har hyperkant-koblinger.

### Fase 2: To-trinns retrieval (MIDDELS effekt, middels risiko)

**Mål**: Bruk konsept-søk som supplement til LLM-klassifisering.

#### 2a. Konsept-ekstraksjon fra spørsmål

Ny funksjon i `classifier.py`:

```python
def extract_concepts(question: str, concepts: list[str]) -> list[str]:
    """Finn konsepter nevnt i spørsmålet via enkel keyword-matching."""
```

Matcher ord i spørsmålet mot de 82 konseptnavnene.
"rammesøknad" → `begrep:rammetillatelse`.
Inkluder synonymtabell: rammesøknad→rammetillatelse, garasjebod→garasje, osv.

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

### Fase 3: Direkte tema/konsept-kobling for isolerte seksjoner (MIDDELS effekt, lav risiko)

**Mål**: Gi de 222 seksjonene uten dokumenter minimum en tema-tilknytning.

#### 3a. Automatisk tema-inferens fra full_text

Script som analyserer `full_text` for alle 222 isolerte seksjoner og foreslår
1-3 temaer basert på nøkkelord-matching mot de 34+ eksisterende temaene.

Eksempler på automatisk matching:
- TEK17 §11-5 "Brannceller" → `tema:brannsikkerhet`
- PBL §31-13 "Forskrift med krav om universell utforming" → `tema:universell-utforming`
- SAK10 §14-2 "Obligatoriske krav om uavhengig kontroll" → `tema:tilsyn`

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

### Fase 4: Nye temaer og tema-splitting (MIDDELS effekt, lav risiko)

#### 4a. Nye temaer for viktige manglende områder

| Nytt tema | Seksjoner | Prioritet |
|-----------|-----------|-----------|
| `tema:brannsikkerhet` | TEK17 §11-5–§11-16, PBL §28-9, SAK10 §17-3 | Kritisk |
| `tema:universell-utforming` | PBL §1-1, §29-3, §31-13; TEK17 §1-1, §12-* | Kritisk |
| `tema:tiltaksklasser` | SAK10 §1-2, §9-1–§9-3, §11-4; PBL §21-4, §22-1 | Kritisk |
| `tema:energikrav` | TEK17 §14-1–§14-6; PBL §27-5, §29-5 | Høy |
| `tema:parallellbehandling` | PBL §1-7, §12-15 | Middels |

#### 4b. Splitting av "saksbehandling"

Erstatt det overbelastede `tema:saksbehandling` med mer presise undertemaer:

- `tema:saksbehandling-kommunal` — kommunens behandling av søknader
- `tema:saksbehandling-klage` — klageprosedyrer og omgjøring
- `tema:saksbehandling-tidsfrist` — frister og bortfall
- `tema:saksbehandling-statlig` — statlig/sentral godkjenning

---

## Implementeringsrekkefølge

| # | Oppgave | Effekt | Risiko | Filer |
|---|---------|--------|--------|-------|
| 1 | Script: generer keywords fra full_text | Høy | Lav | `scripts/generate_keywords.py` |
| 2 | Keyword-annotering i YAML (~80 stk) | Høy | Lav | `data/*_struktur.yaml` |
| 3 | Utvid `build_section_list()` med nøkkelord | Høy | Lav | `byggsok/classifier.py` |
| 4 | Konsept-ekstraksjon fra spørsmål | Middels | Lav | `byggsok/classifier.py` |
| 5 | Konsept→seksjon-lookup | Middels | Lav | `byggsok/hypergraph_query.py` |
| 6 | Merge i `resolve_question()` | Høy | Middels | `byggsok/hypergraph_query.py` |
| 7 | Nye temaer (5 stk) i build_hypergraph | Middels | Lav | `scripts/build_hypergraph.py` |
| 8 | Splitting av tema:saksbehandling | Middels | Middels | `scripts/build_hypergraph.py` |
| 9 | Direkte tema/konsept for isolerte §§ | Middels | Lav | `scripts/build_hypergraph.py` |
| 10 | Rebuild hypergraf og oppdater statistikk | — | Lav | `hypergraph.json`, `CLAUDE.md` |

## Verifikasjon

Test med disse spørsmålene som har kjente gaps:

1. "Er det mulig å omsøke rammesøknad for et tiltak før reguleringsplan er godkjent?"
   → Skal returnere § 1-7 + § 21-2 + § 12-15 + sak10§6-4
2. "Hvilke krav gjelder for tiltaksklasse 3?"
   → Skal returnere SAK10 §9-1, §9-2, §9-3, §11-4
3. "Hva er kravene til brannsikkerhet i bolighus?"
   → Skal returnere TEK17 §11-2, §11-5, §11-8, §11-12
4. "Kan kommunen kreve opparbeidelse av uteoppholdsareal?"
   → Skal returnere § 17-2
5. "Hva kreves for universell utforming av nye boliger?"
   → Skal returnere PBL §29-3 + TEK17 §12-* seksjoner
6. "Hvilke energikrav gjelder for nybygg?"
   → Skal returnere TEK17 §14-1 + §14-2

## Risiko og avveininger

- **Token-kostnad**: Fase 1 øker prompt med ~1000 tokens. Neglisjerbart.
- **Falske positiver**: Konsept-matching (fase 2) kan gi for mange treff.
  Mitigering: maks 2 ekstra seksjoner fra konsept-lookup.
- **Vedlikehold**: Nøkkelord i YAML krever vedlikehold ved lovendringer.
  Mitigering: Generer automatisk fra full_text, manuell kuratering for viktigste.
- **Tema-splitting**: Endring av tema:saksbehandling påvirker 395 dokumenter.
  Mitigering: Behold opprinnelig som alias, legg til underkategorier gradvis.
- **Backward-compat**: Alle endringer er additive. Eksisterende API bevares.
