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

3. **Ingen temaer/konsepter i prompt** — De 36 temaene og 93 konseptene er usynlige
   for klassifikatoren. De brukes kun som etterpåklokskap etter at seksjoner er valgt.

### Systemisk gap

| Komponent | Bruker temaer? | Bruker konsepter? | Problem |
|-----------|:---:|:---:|---------|
| `classifier.py` | Nei | Nei | Kjerneproblemet |
| `resolve_question()` | Nei (ranking) | Nei (ranking) | Bare enrichment |
| `search()` | Ja (filter) | Ja (filter) | Krever manuelt flagg |
| `lookup_section()` | Ja | Ja | Bare enrichment |

### Dekningsanalyse — 222 av 489 seksjoner (45%) uten tema/konsept

222 seksjoner har null dokumenter koblet til seg, og dermed null temaer og
null konsepter. Disse er fullstendig usynlige for temabasert navigering.

| Lov | Orphan-seksjoner | Andel | Mest kritiske gap |
|-----|:---:|:---:|-------------------|
| PBL | 65 | 25.8% | Planprosedyrer (§11-12–14), ekspropriasjon (§15-1–6), forvaltningsrett (§1-9) |
| SAK10 | 60 | 57.7% | Definisjoner (§1-1–3), kvalitetssikring (§10), sertifisering (§13), kontroll (§14) |
| TEK17 | 97 | 72.9% | Brannsikkerhet (§11-5–16), sikkerhet (§10), tilgjengelighet (§12), energi (§14) |

### Overbelastet tema: "saksbehandling"

`tema:saksbehandling` er tagget i 405 av 627 dokumenter (65%) og kobler til
203 av 489 seksjoner. Temaet er for bredt til å gi verdi som navigasjonskategori.

### Nåværende tema/konsept-kvalitet

**Temaer (36 stk, etter v3.1):** Fungerer som navigasjonskategorier.
24 tidligere konsepter absorbert til temaer, 7 temaer fjernet, 9 nye
temaer lagt til. Ingen duplikater mellom tema og konsept.

**Konsepter (93 stk, etter v3.1):** Fungerer som søketermer via regex-matching
i dokumenttekst. 33 nye konsepter lagt til, 2 fjernet (villrein, sakskostnader),
24 absorbert til temaer. Noen er fortsatt brede (begrep:tillatelse,
begrep:forvaltningsrett).

---

## FASE 0: Revidert tema- og konseptliste (VIKTIGST — gjøres først)

> Designprinsipp: **Temaer** er NAVIGASJONSKATEGORIER — det brukeren vil utforske.
> **Konsepter** er SØKETERMER — presise fagord som matcher i lovtekst og
> tolkningsuttalelser.

### 0a. Revidert temaliste

#### Eksisterende temaer — BEHOLDES (34)

Alle 34 eksisterende temaer beholdes. Selv lavvolum-temaer som `innlosning`
og `konsekvensutredning` representerer reelle juridiske kategorier.

#### Nye temaer — TIER 1: Kritisk (7 stk, legges til umiddelbart)

| # | Nytt tema | Begrunnelse | Primær-§§ | Persona |
|---|-----------|-------------|-----------|---------|
| 35 | `tema:riving` | Egen tiltakskategori i PBL §20-1 e). Helt annen logikk enn nybygg/endring: nabovarsel, avfallshåndtering, kulturminnevurdering. 13 tolkningsuttalelser i KDD/rivning-mappen. | PBL §20-1e, §20-5, §21-3; SAK10 §5-4 | Alle |
| 36 | `tema:hovedombygging` | Utløser full TEK17-compliance for hele bygget. PBL §31-2. Selvstandig juridisk terskel som genererer mange tolkningsspørsmål. Skiller seg fra det bredere `eksisterende-byggverk`. | PBL §31-2; TEK17 §1-2; SAK10 §2-1 | Alle |
| 37 | `tema:tiltaksklasse` | Grunnleggende SAK10-struktur som styrer ansvarsbelegging, dokumentasjonskrav og kontrollomfang. Tiltaksklasse 1–3 er det første en ansvarlig søker vurderer. | SAK10 §9-1–§9-3, §11-4; PBL §21-4, §22-1 | Ansvarlig søker, Byggesaksbehandler |
| 38 | `tema:brannsikkerhet` | TEK17 kapittel 11 (15 paragrafer) er HELT uten tematilknytning. Livssikkerhet. Gjelder alle byggprosjekter. | TEK17 §11-1–§11-17; PBL §28-9; SAK10 §14-2 | Alle |
| 39 | `tema:universell-utforming` | Lovkrav for alle nye bygg. 28+ seksjoner nevner konseptet. PBL §29-3, TEK17 kap 12. Håndhevingsbestemmelser (§31-12, §31-13) er fullstendig orphaned. | PBL §1-1, §29-3, §31-12, §31-13; TEK17 §1-1, §12-* | Alle |
| 40 | `tema:vedlikehold-vs-tiltak` | DEN klassiske grensedragningen i byggesak. Når blir vedlikehold et søknadspliktig tiltak? Gjennomgangstema i tolkningsuttalelsene. Fanges verken av søknadsplikt eller unntak-søknadsplikt. | PBL §20-1, §20-5, §31-2; SAK10 §2-1, §3-1 | Ansvarlig søker, Byggesaksbehandler |
| 41 | `tema:klage` | Forvaltningsrettslig kjernekategori. 22 tolkningsuttalelser i KDD/klage-mappen. Klagefrist, klagerett, klageinstans, omgjøring. Viktig for alle tre personaer. | PBL §1-9, §27; SAK10 §7-1 | Alle |

#### Nye temaer — TIER 2: Høy prioritet (6 stk)

| # | Nytt tema | Begrunnelse | Primær-§§ | Persona |
|---|-----------|-------------|-----------|---------|
| 42 | `tema:teknisk-installasjon` | Egen tiltakskategori i PBL §20-1 f). Grensedragning vedlikehold/nyinstallasjon er klassisk tolkningsspørsmål (varmepumpe, ventilasjon, heis). | PBL §20-1f; SAK10 §3-1; TEK17 kap 13–14 | Ansvarlig søker |
| 43 | `tema:arealformaal` | Kjernen i planvurderingen. Mismatch mellom faktisk bruk og angitt arealformål er hovedårsaken til dispensasjonssøknader. | PBL §11-7, §12-5; SAK10 §5-4 | Byggesaksbehandler, Eiendomsinvestor |
| 44 | `tema:energikrav` | TEK17 kap 14. Moderne byggkrav med egen forskriftsmessig logikk (energiramme, minstekrav, energiforsyning). | TEK17 §14-1–§14-6; PBL §27-5, §29-5 | Alle |
| 45 | `tema:overgangsbestemmelser` | Eldre planer, utgått lovverk, TEK-generasjoner. Kritisk for tolkning av eldre reguleringsplaner og tiltak på eldre bygg. | PBL §34-2, §34-4; SAK10 §20-1–§20-3; TEK17 §17-1 | Byggesaksbehandler, Eiendomsinvestor |
| 46 | `tema:overvann` | Nytt lovkrav fra 1.1.2024 (pbl §28-10, TEK17 §15-8). Eget rettsområde med egen infrastruktur og beregningsmetodikk. | PBL §28-10; TEK17 §15-8; SAK10 §5-4j | Alle |
| 47 | `tema:kontroll` | Uavhengig tredjepartskontroll (SAK10 kap 14). Distinkt fra tilsyn (som er kommunal overvåking). Obligatorisk for en rekke tiltakstyper. | SAK10 §14-1–§14-7; PBL §24-1, §24-2 | Ansvarlig søker, Byggesaksbehandler |

#### Nye temaer — TIER 3: Bør legges til (3 stk)

| # | Nytt tema | Begrunnelse | Primær-§§ | Persona |
|---|-----------|-------------|-----------|---------|
| 48 | `tema:rammetillatelse` | Distinkt tillatelsestype med egen juridisk regime: gyldighetsperiode, vilkår, relasjon til igangsettingstillatelse. Bruker nevnte "rammesøknad" som manglende elementært begrep. | PBL §21-4; SAK10 §5-3, §6-4 | Ansvarlig søker, Eiendomsinvestor |
| 49 | `tema:igangsettingstillatelse` | Trinn 2 i to-trinns søknadsprosessen. Egne dokumentasjonskrav og forutsetninger. Bruker nevnte "igangsetting" som manglende. | PBL §21-4; SAK10 §5-3, §6-3 | Ansvarlig søker |
| 50 | `tema:midlertidig-brukstillatelse` | Alternativ til ferdigattest med egne vilkår og tidsbegrensning. Bruker nevnte dette spesifikt som manglende elementært konsept. | PBL §21-10 tredje ledd; SAK10 §8-1 | Ansvarlig søker, Byggesaksbehandler |

**Total etter revisjon: 50 temaer** (34 eksisterende + 16 nye)

#### Saksbehandling-splitting (separat fase, etter nye temaer er på plass)

I stedet for umiddelbar splitting av `tema:saksbehandling` (som krever
omtagging av 405 dokumenter), peeler vi gradvis av undertemaer:

- `tema:klage` (ny — Tier 1) tar klage-relaterte dokumenter
- `tema:overgangsbestemmelser` (ny — Tier 2) tar overgangsrelaterte
- `tema:kontroll` (ny — Tier 2) tar kontroll-relaterte

Over tid vil `saksbehandling` naturlig bli smalere når dokumenter tagges
med de nye, mer presise temaene. Full splitting vurderes etter at nye
temaer har stabilisert seg.

---

### 0b. Revidert konseptliste

> **STATUS: FULLFØRT** — v3.1-registeret er implementert i `build_hypergraph.py`.
> Se branch `claude/review-hypergraph-duplicates-SoxEr`.
> Resultat: 36 temaer, 93 konsepter, 0 duplikater mellom tema/konsept.

#### Eksisterende konsepter — STATUS

**82 eksisterende beholdes**, med to unntak:

| Konsept | §§ | Dok | Handling |
|---------|:---:|:---:|----------|
| `begrep:villrein` | 2 | 2 | **FJERN** — For nisje, nesten aldri brukt. Villreinområder er et naturforvaltnings-tema som ikke hører hjemme i byggesak-konsepter. |
| `begrep:sakskostnader` | 1 | 1 | **FJERN** — Forvaltningsrettslig begrep uten byggesaks-spesifikk relevans. |

**Deprioriteres i ranking (men beholdes som regex):**

| Konsept | §§ | Problem |
|---------|:---:|---------|
| `begrep:tillatelse` | 242 | For bredt — matcher 49% av alle seksjoner. Gir null diskriminerende verdi i søk. |
| `begrep:forvaltningsrett` | 183 | For bredt — alt er forvaltningsrett. Gir støy i konseptbasert retrieval. |

#### Nye konsepter — TIER 1: Kritisk (14 stk)

Disse er terskelbegreper og grensedragninger som utløser tolkningstvil
og dermed genererer tolkningsuttalelser. De har HØY verdi for alle tre personaer.

| # | Nytt konsept | Regex | Relevans |
|---|-------------|-------|----------|
| 83 | `begrep:hovedombygging` | `\bhovedomb[yø]gging(?:en)?\b` | Terskel for full TEK17-compliance. PBL §31-2. |
| 84 | `begrep:vedlikehold` | `\bvedlikehold(?:et|sarbeid)?\b` | Grensedragning mot søknadspliktig tiltak. |
| 85 | `begrep:paabygg` | `\bpåbygg(?:et|ing)?\b` | Distinkt fra tilbygg. Vertikal utvidelse. |
| 86 | `begrep:vesentlig-endring` | `\bvesentlig(?:e)?\s+endring\b` | Sentral terskel i søknadspliktvurdering. |
| 87 | `begrep:arealformaal` | `\barealformål(?:et|ene)?\b` | Kjernen i planvurderingen. |
| 88 | `begrep:hensynssone` | `\bhensynssone(?:n|r)?\b` | Gjennomgangsbegrep i hele plansystemet. |
| 89 | `begrep:tiltaksklasse` | `\btiltaksklasse(?:n|r)?\b` | Styrer ansvarsbelegging og kontroll. |
| 90 | `begrep:gjennomfoeringsplan` | `\bgjennomføringsplan(?:en)?\b` | Påkrevd vedlegg i SAK10. |
| 91 | `begrep:baerende-konstruksjon` | `\bbærende\s+konstruksjon(?:er)?\b` | Terskel for søknadsplikt ved innvendig arbeid. |
| 92 | `begrep:brannskille` | `\bbrannskille(?:t|r)?\b\|\\bbranncelle(?:r)?\b` | Terskel for søknadsplikt ved innvendig arbeid. |
| 93 | `begrep:oppholdsrom` | `\boppholdsrom(?:met)?\b` | Grensebegrep mellom hoveddel/tilleggsdel. |
| 94 | `begrep:vaatrom` | `\bvåtrom(?:met)?\b` | Egen tiltakstype. Søknadsplikt-grense. |
| 95 | `begrep:kumulering` | `\bkumul(?:ering|ative|ert)\b` | Kumuleringsprinsippet i søknadsunntak — når flere små tiltak samlet utløser søknadsplikt. |
| 96 | `begrep:moenehoyde` | `\bmønehøyde(?:n)?\b` | Planbestemmelse parallell til gesimshøyde. Mangler mens gesimshøyde finnes. |

#### Nye konsepter — TIER 2: Høy prioritet (12 stk)

Begreper som opptrer hyppig i tolkningsuttalelser og er viktige for
minst to av de tre personaene.

| # | Nytt konsept | Regex | Relevans |
|---|-------------|-------|----------|
| 97 | `begrep:overvann` | `\bovervann(?:shåndtering)?\b` | Nytt kravområde fra 2024. PBL §28-10. |
| 98 | `begrep:avkjoersel` | `\bavkjørsel(?:en|er)?\b` | Infrastruktur, atkomstvurdering. |
| 99 | `begrep:driftsbygg` | `\bdriftsbygg(?:ning)?(?:en|er)?\b` | Egen behandling i LNF-områder. SAK10 §3-2. |
| 100 | `begrep:solceller` | `\bsolcelle(?:r|anlegg|panel)?\b` | Unntaksvurdering. Utbredt tiltak. |
| 101 | `begrep:ildsted` | `\bildsted(?:et|er)?\b` | Unntaksvurdering. Søknadsplikt-grense. |
| 102 | `begrep:varmepumpe` | `\bvarmepumpe(?:n|r)?\b` | Tolkningsspørsmål: utvendig installasjon. |
| 103 | `begrep:radon` | `\bradon(?:tiltak|sikring|konsentrasjon)?\b` | TEK17-krav. Hensynssone. |
| 104 | `begrep:forurenset-grunn` | `\bforurenset\s+grunn\b\|\\bgrunnforurensning\b` | Undersøkelsesplikt. Forurensningsforskriften kap 2. |
| 105 | `begrep:takhoyde` | `\btakhøyde(?:n)?\b` | Krav ved tilleggsdel→hoveddel konvertering. |
| 106 | `begrep:preakseptert-ytelse` | `\bpreakseptert(?:e)?\s+ytelse(?:r)?\b` | DiBK-veiledere, TEK17-tolkningsmetode. |
| 107 | `begrep:tilfluktsrom` | `\btilfluktsrom(?:met)?\b` | DSB-krav ved >1000 m² BRA. |
| 108 | `begrep:flomvei` | `\bflomvei(?:en|er)?\b` | Nytt krav fra 2024 i SAK10 §5-4(j). |

#### Nye konsepter — TIER 3: Middels prioritet (7 stk)

Spesialiserte begreper og meta-juridiske konsepter.

| # | Nytt konsept | Regex | Relevans |
|---|-------------|-------|----------|
| 109 | `begrep:stormflo` | `\bstormflo(?:nivå)?\b` | Distinkt naturfarehensynssone. |
| 110 | `begrep:fjernvarme` | `\bfjernvarme(?:tilknytning)?\b` | Tilknytningsplikt. Infrastruktur. |
| 111 | `begrep:avfallsplan` | `\bavfallsplan(?:en)?\b` | Vurderingstema ved riving/rehabilitering. |
| 112 | `begrep:fredning` | `\bfred(?:et|ning|ede)\b` | Kulturminneloven. Kategori A vernestatus. |
| 113 | `begrep:SEFRAK` | `\bSEFRAK\b` | Kulturminner-register. Registreringsgrunnlag. |
| 114 | `begrep:legalitetsprinsippet` | `\blegalitetsprinsippet\b` | Meta-juridisk. Tolkningsmetodikk, Grl. §113. |
| 115 | `begrep:preakseptert-ytelse` | (allerede i Tier 2) | — |

**Total etter revisjon: 113 konsepter** (82 - 2 fjernet + 33 nye)

---

### 0c. Asymmetrier som rettes opp

| Asymmetri | Nåtilstand | Etter revisjon |
|-----------|-----------|----------------|
| Strandsone er tema, riving er det ikke | `tema:strandsone` ✓, `tema:riving` ✗ | Begge er temaer |
| Gesimshøyde er konsept, mønehøyde er det ikke | `begrep:gesimshojde` ✓, `begrep:moenehoyde` ✗ | Begge er konsepter |
| Brannsikkerhet er konsept men ikke tema | `begrep:brannsikkerhet` ✓, `tema:brannsikkerhet` ✗ | Begge finnes |
| Universell utforming: konsept men ikke tema | `begrep:universell-utforming` ✓, `tema:universell-utforming` ✗ | Begge finnes |
| Vedlikehold er implisitt overalt, aldri eksplisitt | Eksisterer ikke | `begrep:vedlikehold` + `tema:vedlikehold-vs-tiltak` |
| Bærende konstruksjon/brannskille — trigger søknadsplikt men ingen begrep | Eksisterer ikke | Begge som konsepter |

---

## Løsningsstrategi — Faseoversikt

### Fase 0: Revidert tema- og konseptliste ✅ FULLFØRT
Deduplisert register (v3.1) implementert. 24 konsepter absorbert til temaer,
7 temaer fjernet, 33 nye konsepter, 9 nye temaer. Hypergrafen har 1 472 noder,
36 temaer, 93 konsepter, 0 duplikater.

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
de 2-3 viktigste konseptene i seksjonslisten. Gjelder de 267 seksjonene som
allerede har hyperkant-koblinger.

### Fase 2: To-trinns retrieval (MIDDELS effekt, middels risiko)

**Mål**: Bruk konsept-søk som supplement til LLM-klassifisering.

#### 2a. Konsept-ekstraksjon fra spørsmål

Ny funksjon i `classifier.py`:

```python
def extract_concepts(question: str, concepts: list[str]) -> list[str]:
    """Finn konsepter nevnt i spørsmålet via enkel keyword-matching."""
```

Matcher ord i spørsmålet mot de 113 konseptnavnene.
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
1-3 temaer basert på nøkkelord-matching mot de 50 eksisterende temaene.

Eksempler på automatisk matching:
- TEK17 §11-5 "Brannceller" → `tema:brannsikkerhet`
- PBL §31-13 "Forskrift med krav om universell utforming" → `tema:universell-utforming`
- SAK10 §14-2 "Obligatoriske krav om uavhengig kontroll" → `tema:kontroll`

#### 3b. Lagre direkte tema/konsept-tilknytning

Nytt felt i hypergraf-noder:

```json
{
  "id": "lov:pbl§1-7",
  "type": "law_section",
  "direct_themes": ["tema:saksbehandling", "tema:rammetillatelse"],
  "direct_concepts": ["begrep:rammetillatelse", "begrep:reguleringsplan"]
}
```

Disse brukes i `lookup_section()` i tillegg til hyperkant-deriverte temaer.

---

## Implementeringsrekkefølge

| # | Oppgave | Fase | Effekt | Filer |
|---|---------|:---:|--------|-------|
| 1 | ~~Revidere tema-liste (16 nye)~~ | 0 | ✅ | `scripts/build_hypergraph.py` |
| 2 | ~~Revidere konsept-liste (33 nye, 2 fjernet)~~ | 0 | ✅ | `scripts/build_hypergraph.py` |
| 3 | ~~Rebuild hypergraf med nye temaer/konsepter~~ | 0 | ✅ | `hypergraph.json` |
| 4 | Script: generer keywords fra full_text | 1 | Høy | `scripts/generate_keywords.py` |
| 5 | Keyword-annotering i YAML (~80 stk) | 1 | Høy | `data/*_struktur.yaml` |
| 6 | Utvid `build_section_list()` med nøkkelord | 1 | Høy | `byggsok/classifier.py` |
| 7 | Konsept-ekstraksjon fra spørsmål | 2 | Middels | `byggsok/classifier.py` |
| 8 | Konsept→seksjon-lookup | 2 | Middels | `byggsok/hypergraph_query.py` |
| 9 | Merge i `resolve_question()` | 2 | Høy | `byggsok/hypergraph_query.py` |
| 10 | Direkte tema/konsept for isolerte §§ | 3 | Middels | `scripts/build_hypergraph.py` |
| 11 | Rebuild hypergraf og oppdater statistikk | — | — | `hypergraph.json`, `CLAUDE.md` |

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
7. "Er utskifting av bærende vegg søknadspliktig?"
   → Skal returnere PBL §20-1 + konsept-boost fra begrep:baerende-konstruksjon
8. "Hva er grensen mellom vedlikehold og tiltak?"
   → Skal returnere PBL §20-1 + §31-2 via tema:vedlikehold-vs-tiltak
9. "Må jeg søke for å rive en garasje?"
   → Skal returnere PBL §20-1e + §20-5 via tema:riving
10. "Hva er kravene til overvannshåndtering?"
    → Skal returnere PBL §28-10 + TEK17 §15-8 via tema:overvann

## Risiko og avveininger

- **Antall temaer**: 50 temaer for 489 seksjoner (~1:10) er proporsjonalt.
  DiBK organiserer selv byggeforskrifter i ~40-50 temaområder.
- **Token-kostnad**: Fase 1 øker prompt med ~1000 tokens. Neglisjerbart.
- **Falske positiver konsepter**: Noen nye regex-er kan matche for bredt
  (f.eks. "vedlikehold" er et vanlig ord). Mitigering: bruk i ranking, ikke filtrering.
- **Vedlikehold av lister**: Konseptlisten er nå 113 stk — overvei generering
  fra en konfigurasjonsfil heller enn hardkodet i build_hypergraph.py.
- **Backward-compat**: Alle endringer er additive. Eksisterende API bevares.
