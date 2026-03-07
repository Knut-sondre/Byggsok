# Forbedring av rankeringssystemet i Byggsok

> Analyse av nåværende rankeringssystem, identifiserte problemer, og foreslåtte løsninger.

## 1. Problembeskrivelse

### 1.1 Kjerneproblemet: Flat scoring

Rankeringssystemet i `resolve_question_ranked()` scorer dokumenter basert på
**strukturelle egenskaper** fra hypergrafen:

```
score = (paragraf_overlapp × 3) + (relasjonstype × 2) + (tema_match × 5) + keyword_bonus
```

Problemet er at dokumenter med samme strukturelle profil scorer **identisk**.
For eksempel har §29-4 hele **105 dokumenter** med relasjon `tolker` — alle
disse får nøyaktig samme score (typisk 16).

### 1.2 Konsekvens: Tilfeldig topp-rangering

Når 105 av 148 dokumenter scorer likt, blir utvalget av de 8 som får
full innholdsgjengivelse (Tier 1) **vilkårlig**. For spørsmålet
"avstand til nabogrense" kan systemet like gjerne returnere:

- "Flytebrygger og avstandskrav" (perifert)
- "Avstandsbestemmelser for telemaster" (irrelevant)

…som det kan returnere:

- "Måling av avstand til nabogrense" (perfekt treff)
- "Hvor nær nabogrensen et tiltak kan plasseres" (perfekt treff)

### 1.3 For mye kontekst

Systemet returnerer alltid **23 dokumenter** uavhengig av spørsmålets
spesifisitet:

| Tier | Antall | Innhold | Typisk størrelse |
|------|--------|---------|-----------------|
| Tier 1 | 8 | Full tekst | ~3-15k tegn/doc |
| Tier 2 | 6 | Utvidet snippet | ~5k tegn/doc |
| Tier 3 | 9 | Kort snippet | ~2.7k tegn/doc |
| **Totalt** | **23** | | **25-43k tokens** |

CLAUDE.md instruerer om å "lese de 3-5 høyest rangerte" — men når de
høyest rangerte er tilfeldig valgt, og det finnes 23 resultater å
sortere gjennom, overbelastes modellen med irrelevant kontekst.

### 1.4 Keyword-bonus er for svak

Eksisterende keyword-matching gir **+1 per treff** mot `label + fulltekst`,
men:

1. **Label og fulltekst vektes likt** — et treff i en 100-tegns label
   (sterk signal) teller like mye som et treff i en 30 000-tegns fulltekst
   (svak signal).
2. **Bonusen er neglisjerbar** — +1 til +3 på en basescore på 14+ endrer
   ikke rekkefølgen mellom dokumenter i samme strukturelle tier.
3. **Ingen lengde-normalisering** — store dokumenter matcher flere keywords
   bare fordi de inneholder mer tekst, ikke fordi de er mer relevante.

---

## 2. Tilgjengelige data for forbedring

Hypergrafen og frontmatter inneholder flere felter som ikke brukes i
scoringen i dag:

| Felt | Dekning | Snittlengde | Allerede i hypergraf? | Kvalitet |
|------|---------|-------------|----------------------|----------|
| `label` | 100% | 104 tegn | Ja | Høy — kort, beskrivende |
| `text_snippet` | 100% | 2714 tegn | Ja | Medium — utdrag av innhold |
| `summary` | 96% (frontmatter) / 12% (hypergraf) | 254 tegn | Delvis | Varierer — ofte "KDD uttaler seg om: [tittel]" |
| `question_summary` | 59% (frontmatter) | ~120 tegn | Nei | Ujevn — noen gode, mange bare "Vi viser til..." |
| `conclusion_summary` | 59% (frontmatter) | ~97 tegn | Nei | Medium — faktisk konklusjon |

### Hva er `question_summary`?

I frontmatter ser det slik ut:

```yaml
question_summary: >-
  Gjelder avstandskravet i pbl. § 29-4 for påbygg over eksisterende bygning
  som ligger nærmere nabogrensen enn 4 meter?
```

Når dette feltet er **godt** (ca. 40% av tilfellene), er det et ekstremt
sterkt relevanssignal — det fanger essensen av hva dokumentet handler om.

Men mange (~20%) inneholder bare brevets åpningslinje:

```yaml
question_summary: >-
  Vi viser til e-post av 14. mars 2019
```

Disse gir null verdi for matching.

---

## 3. Foreslått løsning: Vektet innholds-scoring

### 3.1 Hovedprinsipp

Legg til en **innholdsrelevans-score** som supplement til den eksisterende
strukturelle scoringen. Strukturell score finner riktig *kategori*
(riktige paragrafer og temaer). Innholdsscore rangerer *innenfor* kategorien.

### 3.2 Endring 1: Vektet keyword-matching

**Nåværende kode** (forenklet):

```python
searchable = label + " " + full_text
kw_hits = sum(1 for p in keyword_patterns if p.search(searchable))
score += kw_hits  # +1 per treff
```

**Foreslått endring:**

```python
label = doc_node.get("label", "")
label_hits = sum(1 for p in keyword_patterns if p.search(label))

full_text = self._get_search_text(doc_node)
text_hits = sum(1 for p in keyword_patterns if p.search(full_text))

# Normaliser fulltekst-treff for lengde
# Et treff i 3000 tegn er sterkere signal enn et treff i 30000 tegn
text_density = text_hits / max(len(full_text) / 3000, 1)

content_score = (label_hits * 3) + text_density
score += content_score
```

**Effekt med eksempel** ("avstand nabogrense", 4 søketermer):

| Dokument | Label-treff | Tekst-treff | Nå (+) | Nytt (+) |
|----------|------------|------------|--------|---------|
| "Måling av avstand til nabogrense" | 3 | 4 | +4 | +10.2 |
| "Flytebrygger og avstandskrav" | 0 | 2 | +2 | +0.8 |
| "Telemaster og avstandsbestemmelser" | 0 | 1 | +1 | +0.3 |

**Fra neglisjerbar bonus til reell differensiering.**

### 3.3 Endring 2: Summary-matching (valgfritt tillegg)

Der `question_summary` eller `conclusion_summary` finnes og er meningsfull,
bruk dem som ekstra matchingfelt:

```python
qs = get_question_summary(doc_id)  # Fra cache eller hypergraf
if qs and not qs.startswith("Vi viser til"):  # Filtrer ut åpningslinjer
    qs_hits = sum(1 for p in keyword_patterns if p.search(qs))
    content_score += qs_hits * 4  # Høy vekt — kort, fokusert felt
```

### 3.4 Endring 3: Adaptiv tier-allokering

I stedet for fast 8+6+9, bruk score-distribusjon:

```python
top_score = results[0]["relevance_score"]
cutoff = top_score * 0.5

# Fjern dokumenter som scorer under 50% av toppscoren
results = [r for r in results if r["relevance_score"] >= cutoff]

# Maks 15 dokumenter totalt
# Tier 1: topp 5 (full innhold, maks 12k tegn/doc)
# Tier 2: neste 5 (utvidet snippet, maks 3k tegn)
# Tier 3: neste 5 (bare label + metadata)
```

### 3.5 Endring 4: Per-dokument innholdscap

Uavhengig av tier-allokering, sett en øvre grense per dokument:

```python
MAX_TIER1_CHARS = 12_000  # ~3000 tokens
MAX_TIER2_CHARS = 3_000   # ~750 tokens
```

Dette forhindrer at et enkelt stort dokument (f.eks. 30k tegn) dominerer
hele token-budsjettet.

---

## 4. Simulert effekt

For spørsmålet "avstand til nabogrense" med §29-4 (148 docs):

### Nåværende system

```
Score 16: ████████████████████████████ 105 docs  (alle "tolker")
Score 14: █████████                     35 docs  (alle "utfyller")
Score 12: ███                            8 docs  (øvrige)
```

De 8 Tier 1-dokumentene er tilfeldig valgt blant 105 like.

### Etter foreslått endring

```
Score 31: █         1 doc   "Dispensasjon fra avstandsregelen"
Score 27: █         1 doc   "Hvor nær nabogrensen et tiltak kan plasseres"
Score 26: █         1 doc   "Tiltak unntatt søknadsplikt og avstand"
Score 23: █         1 doc   "Avstandskrav 'bestemt i plan'"
Score 21: █         1 doc   "Tidsfrist for søknad om avstand"
Score 20: ██        2 docs  avstandskrav + påbygg
Score 18: ███       3 docs  støttemur, dispensasjon
Score 15: ██████    6 docs  diverse avstand
Score 13: ████      4 docs  fritt skjønn, parkering
Score 0-12: ████████████████ ~128 docs  (fjernes av cutoff)
```

**Reell rangering** — topp 5 handler om nabogrense-avstand, ikke telemaster.

### Token-budsjett

| Scenario | Nå | Etter |
|----------|-----|-------|
| Spesifikt (1§, klart tema) | 25k tokens | 12-15k tokens |
| Middels (2-3§) | 33k tokens | 15-20k tokens |
| Bredt (4-5§) | 43k tokens | 20-25k tokens |

---

## 5. Tradeoffs

### 5.1 Fordeler

- **Dramatisk bedre presisjon** — topp-5 vil faktisk handle om spørsmålet
- **Halverer token-budsjett** — modellen får mindre, men bedre kontekst
- **Minimal infrastruktur-endring** — label er allerede i hypergrafen
- **Ingen nye avhengigheter** — rent Python, ingen embedding-modell
- **Bakoverkompatibel** — strukturell score bevares, innholdsscore legges til

### 5.2 Ulemper og risiko

| Risiko | Beskrivelse | Mitigering |
|--------|-------------|-----------|
| **Keyword-bias** | Dokumenter som bruker andre ord for samme konsept rangeres lavere | Keyword-listen fra klassifiseringen bør inkludere synonymer |
| **Label-kvalitet** | Ikke alle labels er like beskrivende — noen er bare "§ 29-4 - Dep. besvarer henvendelse" | Bruker text_snippet som fallback |
| **Question_summary-kvalitet** | ~20% er ubrukelige åpningslinjer | Filtrer ut "Vi viser til"-mønster |
| **Lengde-normalisering** | Korte dokumenter kan overnormaliseres | Sett minimum-lengde (3000 tegn) for normalisering |
| **Cutoff kan fjerne relevante** | 50%-cutoff kan fjerne docs som er relevante men bruker annen terminologi | Behold minimum 10 resultater uansett cutoff |
| **Raskere, men grunnere** | Med færre Tier 1-docs kan vi misse nyanser | Øk snippet-lengde i Tier 2 for å kompensere |

### 5.3 Hva vi MISTER

- **Serendipity** — med 23 docs kan modellen finne uventet relevante
  dokumenter. Med 15 (og cutoff) minsker sjansen for dette.
- **Bredde** — for komplekse juridiske spørsmål der flere perspektiver
  er viktige, kan en strammere ranking fjerne nyttige vinklinger.

---

## 6. Alternative løsninger

### 6.1 Alternativ A: Embeddings-basert re-ranking

**Konsept:** Generer vektorembeddings for hvert dokument (fra summary/label).
Ved spørsmål, generer embedding for spørsmålet og ranger etter cosine
similarity.

```
Spørsmål → embedding → cosine similarity mot alle doc-embeddings → rangering
```

**Fordeler:**
- Semantisk matching — fanger synonymer og omskrivninger
- "Avstand til tomtegrense" matcher "nabogrense" selv om ordene er ulike
- State-of-the-art for information retrieval

**Ulemper:**
- Krever embedding-modell (API-kall eller lokal modell)
- Ny avhengighet (sentence-transformers, openai, etc.)
- Pre-compute + lagring av 709 vektorer
- Latenstillegg per spørsmål
- Overkill for 709 dokumenter?

**Vurdering:** Best mulig kvalitet, men bryter med systemets prinsipp om å
fungere uten API-nøkler. Kan vurderes som fremtidig forbedring med en lokal
modell (f.eks. `all-MiniLM-L6-v2`).

### 6.2 Alternativ B: LLM re-ranking (to-stegs)

**Konsept:** Bruk strukturell scoring til å finne 15-20 kandidater.
Send labels/summaries til en liten LLM (Haiku) som re-rangerer dem.

```
Steg 1: Strukturell scoring → 20 kandidater
Steg 2: Haiku("Ranger disse dokumentene etter relevans for: {spørsmål}")
Steg 3: Full innhold for topp 5
```

**Fordeler:**
- Beste mulige rangeringskvalitet
- LLM forstår juridisk kontekst og synonymer
- Kan vurdere relevans på et nivå keyword-matching ikke kan

**Ulemper:**
- API-kostnad per spørsmål (~0.01-0.02 USD)
- Latens (+1-2 sekunder)
- Krever ANTHROPIC_API_KEY (systemet er designet for å fungere uten)
- Feilmodus: Haiku kan misforstå juridisk terminologi

**Vurdering:** Elegant, men passer bedre som valgfri premium-funksjon.
Kan tilbys som alternativ scoring-strategi bak et flagg.

### 6.3 Alternativ C: Pre-beregnede tema-klynger

**Konsept:** Klynger dokumenter innenfor hver paragraf etter undertema.
F.eks. under §29-4:

```yaml
§29-4:
  klynger:
    - tema: "avstand nabogrense"
      docs: [doc1, doc3, doc5, doc7]
    - tema: "høyde gesims"
      docs: [doc2, doc4, doc8]
    - tema: "flytebrygger"
      docs: [doc6, doc9]
```

Ved spørsmål, match mot klyngenavn → hent bare relevante docs.

**Fordeler:**
- Ekstremt presis filtrering
- Ingen runtime-kostnad (klyngene er pre-beregnet)
- Lett å inspisere og korrigere manuelt

**Ulemper:**
- Krever manuell/LLM-kurasjon av klynger for alle 489 paragrafer
- Vedlikeholdskostnad når nye dokumenter legges til
- Rigid — nye spørsmålstyper krever nye klynger

**Vurdering:** God langsiktig løsning, men høy initialkostnad.
Kan kombineres med anbefalt løsning.

### 6.4 Alternativ D: BM25 (klassisk IR)

**Konsept:** Implementer BM25-scoring (TF-IDF-variant) over dokumentkorpuset.

```python
from rank_bm25 import BM25Okapi

corpus = [doc["label"] + " " + doc["text_snippet"] for doc in docs]
bm25 = BM25Okapi([c.split() for c in corpus])
scores = bm25.get_scores(query.split())
```

**Fordeler:**
- Industristandard for tekstrelevans
- Håndterer ordfrekvens og dokumentlengde automatisk
- Enkel implementering med `rank-bm25`-pakke

**Ulemper:**
- Ny avhengighet
- Norsk språk krever stemming/lemmatisering for best resultat
- Ignorerer grafstrukturen vi allerede har

**Vurdering:** God for rent tekst-retrieval, men vi har allerede noe bedre —
en kuratert hypergraf med relasjoner. BM25 som supplement til strukturell
score kan fungere godt.

---

## 7. Sammenligningstabell

| Løsning | Kvalitet | Kompleksitet | Avhengigheter | Latens | Vedlikehold |
|---------|----------|-------------|---------------|--------|-------------|
| **Vektet keywords (anbefalt)** | God | Lav | Ingen | 0ms | Lav |
| + Summary-matching | Bedre | Lav-medium | Ingen | 0-900ms | Lav |
| Embeddings (A) | Meget god | Medium | embedding-modell | +200ms | Medium |
| LLM re-ranking (B) | Best | Medium | API-nøkkel | +1500ms | Lav |
| Tema-klynger (C) | Meget god | Høy (initialt) | Ingen | 0ms | Høy |
| BM25 (D) | God | Lav | rank-bm25 | +50ms | Lav |

---

## 8. Anbefaling

**Implementer i denne rekkefølgen:**

### Fase 1: Vektet keyword-matching (størst effekt, minst arbeid)

Endre `resolve_question_ranked()` til å vekte label-treff ×5 og snippet-treff
×1. Bruker `text_snippet` (allerede i hypergrafen) i stedet for full-text
cache — null ekstra I/O-kostnad.

*Estimert effekt: 60-70% av total forbedring.*

### Fase 2: Adaptiv tier-allokering + gap-deteksjon

Reduser fra 23 til maks 15 dokumenter. Bruk gap-basert cutoff (finn det
største relative score-droppet) i stedet for fast prosentgrense. Nye tier-
størrelser: 5 (full innhold, maks 8k tegn) + 5 (text_snippet) + 5 (label).

*Estimert effekt: 50% token-reduksjon.*

### Fase 3: Synonym-ekspansjon

Enkel synonym-tabell (~30 entries) for vanlige juridiske begreper. Forbedrer
recall når spørsmål bruker andre ord enn dokumentene (tomtegrense → nabogrense).

*Estimert effekt: 10-15% bedre recall.*

### Fremtidig: Vurder embeddings eller LLM re-ranking

Kun hvis synonym-ekspansjon viser seg utilstrekkelig for semantisk matching.
Evaluer en lokal embedding-modell (`all-MiniLM-L6-v2`) eller valgfri
Haiku-reranking.

---

## 9. Implementert løsning

> Implementert 2026-03-07. Se `plans/ranking-improvement-plan.md` for
> detaljert vurdering av tradeoffs.

### Endringer i `hypergraph_query.py`

1. **Vektet keyword-scoring**: Label-treff ×5, text_snippet-treff ×1.
   Bruker data som allerede er i hypergrafen — ingen full-text cache.

2. **Gap-basert cutoff** (`_find_gap_cutoff()`): Finner det største relative
   score-droppet mellom påfølgende resultater og kutter der (min 5, maks 15).

3. **Synonym-ekspansjon** (`_expand_keywords()`, `LEGAL_SYNONYMS`): ~30
   synonym-par for juridiske begreper. "avstand" → "avstandskrav",
   "avstandsbestemmelse"; "nabogrense" → "tomtegrense", "grense".

4. **Nye tier-størrelser**: Tier 1 (5 docs, full innhold maks 8k tegn),
   Tier 2 (5 docs, text_snippet), Tier 3 (5 docs, bare label+metadata).

### Resultater

For "avstand til nabogrense" (§29-4, 148 docs):

| Metrikk | Før | Etter |
|---------|-----|-------|
| Topp-score variasjon | Alle 105 på 16 | 28-38 (differensiert) |
| Token-bruk | ~25k | ~15k |
| Topp-5 relevans | Tilfeldig | Alle handler om avstand/nabogrense |

Kjerneproblemet er ikke at vi mangler data — det er at vi ikke **bruker**
dataen vi allerede har. Label-feltet, som er 100% tilgjengelig og allerede
i hypergrafen, er et sterkt relevanssignal som i dag vektes likt med
30 000-tegns fulltekst. Ved å bare endre vektingen i eksisterende
keyword-logikk går vi fra tilfeldig utvalg til reell rangering, uten nye
avhengigheter eller infrastruktur-endringer.
