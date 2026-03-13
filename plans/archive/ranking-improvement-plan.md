# Vurdering av ranking-forbedring

> Gjennomgang av planen i `docs/ranking-forbedring.md` med tradeoffs,
> alternativer og konkrete forbedringer.

## Overordnet vurdering

**Diagnosen er utmerket.** Planen identifiserer korrekt at kjerneproblemet er
flat scoring innenfor strukturelle tiers. Med 105 av 148 dokumenter på score
16 for §29-4 er topp-8-utvalget tilfeldig. Dette er den viktigste svakheten
i systemet.

**Den foreslåtte løsningen er fundamentalt riktig** — vektet keyword-matching
er riktig førstetrekk. Men det er noen konkrete forbedringer og ett alternativt
perspektiv som bør vurderes.

---

## Konkrete forbedringer til planen

### 1. Bruk `text_snippet` i stedet for full_text ved scoring

Planen foreslår å bygge opp full-text cache (~0.3s, leser 627 filer) for å
score keywords mot fulltekst. Men `text_snippet` (snitt 2714 tegn) er **allerede
i hypergrafen** og lastes ved oppstart.

**Hvorfor dette er bedre:**
- Null ekstra I/O-kostnad — dataen er allerede i minnet
- 2700 tegn er nok til å fange essensen av dokumentet
- Full-text (5k-30k tegn) gir bare mer støy — et keyword-treff i 30k tegn
  er nesten meningsløst
- Unngår den nåværende latensstraffen ved første søk

**Foreslått endring:**
```python
label = doc_node.get("label", "")
snippet = doc_node.get("text_snippet", "")

label_hits = sum(1 for p in keyword_patterns if p.search(label))
snippet_hits = sum(1 for p in keyword_patterns if p.search(snippet))

content_score = (label_hits * 5) + (snippet_hits * 1)
score += content_score
```

Label-treff veies ×5 (ikke ×3 som i planen) fordi label er ~104 tegn i snitt —
et treff der er ekstremt sterkt signal. Snippet-treff trenger ikke
lengde-normalisering fordi snippets allerede er rimelig lik størrelse (2-3k tegn).

**Tradeoff:** Vi mister treff som kun finnes i full-text utover snippet. Men:
- Snippets fanger de viktigste 2700 tegnene
- Et keyword-treff som kun finnes dypt i fullteksten er uansett et svakt signal
- Gevinsten (0.3s spart, enklere kode) er større enn tapet

### 2. Erstatt fast 50%-cutoff med gap-deteksjon

Planens forslag om 50%-cutoff (`score >= top_score * 0.5`) er en magisk
konstant som kan fjerne relevante dokumenter eller beholde for mange, avhengig
av score-distribusjonen.

**Bedre: Naturlig gap-deteksjon**
```python
# Finn det største relative score-droppet mellom påfølgende resultater
scores = [r["relevance_score"] for r in sorted_results]
max_gap_idx = 0
max_gap_ratio = 0
for i in range(1, min(len(scores), 15)):
    if scores[i-1] > 0:
        gap_ratio = (scores[i-1] - scores[i]) / scores[i-1]
        if gap_ratio > max_gap_ratio and gap_ratio > 0.3:
            max_gap_ratio = gap_ratio
            max_gap_idx = i

# Kutt ved det naturlige gapet, men behold minimum 5 og maks 15
cutoff_idx = max(5, min(max_gap_idx or 15, 15))
results = sorted_results[:cutoff_idx]
```

**Fordel:** Tilpasser seg automatisk til score-distribusjonen. Hvis det er et
klart kluster av 7 høyt-scorende dokumenter med et stort dropp til #8, kutter
vi der — uavhengig av om #8 er 45% eller 55% av toppscoren.

**Tradeoff:** Noe mer kompleks logikk. Men den er deterministisk, testbar, og
gir mer intuitive resultater enn en fast prosentgrense.

### 3. Reduser tier-størrelser mer aggressivt

Planen foreslår å gå fra 8+6+9=23 til 5+5+5=15. Gitt prinsippet om
"akkurat så mange tokens som nødvendig", bør vi vurdere enda strammere:

| Tier | Planen | Mitt forslag | Begrunnelse |
|------|--------|-------------|-------------|
| Tier 1 (full) | 5 | 3-5 (dynamisk) | Gap-deteksjon bestemmer |
| Tier 2 (snippet) | 5 | 5 | text_snippet (2.7k tegn) er allerede i hypergraf |
| Tier 3 (label) | 5 | 5 | Bare label + metadata, nesten gratis |
| **Totalt** | **15** | **10-15** | |

**Token-estimat med mitt forslag:**

| Scenario | Nåværende | Planen | Mitt forslag |
|----------|-----------|--------|-------------|
| Spesifikt (1§) | 25k | 12-15k | 8-12k |
| Middels (2-3§) | 33k | 15-20k | 12-16k |
| Bredt (4-5§) | 43k | 20-25k | 15-20k |

**Key insight:** Tier 2 trenger ikke `extended_snippet` (les 6000 tegn fra fil).
`text_snippet` på 2700 tegn er allerede i hypergrafen og er nok til å forstå
om et dokument er relevant. Spar disk-I/O og tokens.

### 4. Fase 3 (summary-matching) bør vurderes annerledes

Planen merker summary-matching som "valgfritt tillegg" med 10% effekt. Jeg
er uenig i begge deler:

**Question_summary er potensielt det sterkeste signalet**, men den nåværende
planen legger den inn som runtime frontmatter-lesing (800ms for 627 filer).

**Bedre tilnærming:** Legg `question_summary` inn i hypergrafen ved byggetid.
- Endring i `build_hypergraph.py`: Les frontmatter, filtrer ut "Vi viser til"-
  mønster, legg gode summaries inn som et felt på document nodes
- Øker `hypergraph.json` med ~30-40KB (neglisjerbart på 2.9MB)
- Null runtime-kostnad
- Kan brukes direkte i scoring uten noen lazy cache

Men — og dette er viktig — dette er en byggetids-endring, ikke en
spørretids-endring. Hør under en egen oppgave, ikke Fase 1-3.

### 5. Keyword-kvalitet er den egentlige flaskehalsen

Planen fokuserer på å **vekte** keywords bedre. Men det svakeste leddet er
**kvaliteten** på keywords som sendes inn.

Eksempel: Spørsmålet "kan jeg sette opp noe nær tomtegrensa" gir kanskje
keywords `["sette", "opp", "nær", "tomtegrensa"]`. Dokumentet "Måling av
avstand til nabogrense" matcher på null av disse.

**Foreslått tillegg:** Enkel synonym-ekspansjon for juridiske begreper:
```python
LEGAL_SYNONYMS = {
    "tomtegrense": ["nabogrense", "grense"],
    "nabogrense": ["tomtegrense", "grense"],
    "bygge": ["oppføre", "tiltak"],
    "garasje": ["frittliggende", "småhus"],
    "søke": ["søknadsplikt", "søknad"],
    # ... 20-30 par
}

def expand_keywords(keywords: list[str]) -> list[str]:
    expanded = list(keywords)
    for kw in keywords:
        for syn in LEGAL_SYNONYMS.get(kw.lower(), []):
            if syn not in expanded:
                expanded.append(syn)
    return expanded
```

**Tradeoff:** Vedlikeholdskostnad (synonym-listen må kurateres). Men listen er
kort (~30 entries), stabil (juridisk terminologi endres sjelden), og gir
betydelig bedre recall uten å øke token-bruk.

---

## Vurdering av alternative løsninger

### Embeddings (Alternativ A) — **Overkill, vent**

For 627 dokumenter er embeddings som å bruke en bulldozer for å plante en
blomst. Keyword-matching med proper vekting gir 90%+ av gevinsten.

Men: Hvis synonym-problemet (tomtegrense ≠ nabogrense) viser seg å være
systematisk og synonym-listen ikke skalerer, er en lokal embedding-modell
(`all-MiniLM-L6-v2`) et godt neste steg. Kan pre-beregne embeddings for
627 labels — tar <1 sekund og null runtime-kostnad per spørsmål.

**Min anbefaling:** Vent. Evaluer først om vektet scoring + synonymer løser
problemet. Embeddings er Plan B, ikke Plan A.

### LLM re-ranking (Alternativ B) — **Elegant men unødvendig**

Passer for et produkt med betalende kunder. Passer ikke for et system
designet uten API-nøkkel. Dessuten: brukerne av Byggsok ER allerede en LLM
(Claude Code). Claude Code kan selv re-rangere de 10-15 resultatene basert
på labels og snippets. Å legge til enda et LLM-steg er redundant.

### Tema-klynger (Alternativ C) — **Feil tidspunkt**

Krever kurasjon av ~500 paragrafer. Høy initialkostnad, rigid struktur.
Hypergrafen har allerede tema-tagging (66.5% dekning). Bedre å forbedre
det vi har enn å bygge parallell infrastruktur.

### BM25 (Alternativ D) — **Interessant men neppe nødvendig**

BM25 med norsk stemming ville gi god tekstrangering. Men:
- Ny avhengighet
- Norsk stemming krever ytterligere avhengighet (nltk/snowball)
- For 627 dokumenter er enkel keyword-matching tilstrekkelig
- Vi har grafstruktur som BM25 ignorerer

**Unntak:** Hvis vi skalerer til >5000 dokumenter, er BM25 riktig valg.
For dagens korpusstørrelse er det overkill.

---

## Anbefalt implementeringsrekkefølge

### Steg 1: Vektet label/snippet-scoring (størst effekt, minst risiko)

Endre `resolve_question_ranked()`:
- Label-treff × 5
- Snippet-treff × 1 (bruk `text_snippet` som allerede er i hypergrafen)
- Ingen full-text cache nødvendig for scoring

**Estimert endring:** ~20 linjer i `hypergraph_query.py`
**Estimert effekt:** 60-70% av total forbedring

### Steg 2: Adaptiv resultatstørrelse (størst token-besparelse)

Implementer *samtidig* med steg 1 (de er uavhengige endringer):
- Gap-basert cutoff i stedet for fast 50%
- Tier 1: 3-5 dokumenter med full innhold (maks 8k tegn/doc)
- Tier 2: 5 dokumenter med text_snippet (allerede i hypergrafen, gratis)
- Tier 3: 5 dokumenter med bare label + metadata
- Maks 15 dokumenter totalt

**Estimert endring:** ~30 linjer i `enrich_with_full_content()` + `resolve_question_with_feedback()`
**Estimert effekt:** 50% token-reduksjon (fra 25-43k til 8-20k)

### Steg 3: Synonym-ekspansjon (bedre recall, lav kostnad)

Legg til enkel synonym-tabell for juridiske begreper.
~30 entries, innebygd i `hypergraph_query.py`.

**Estimert endring:** ~20 linjer + synonym-dict
**Estimert effekt:** 10-15% bedre recall for omskrevne spørsmål

### Fremtidig (kun hvis nødvendig)

- Legg question_summary i hypergrafen (byggetids-endring)
- Embedding-basert scoring (kun hvis synonymer ikke skalerer)

---

## Hva vi IKKE bør gjøre

1. **Ikke les full-text ved scoring-tid.** Text_snippet er nok.
2. **Ikke bruk embeddings nå.** 627 dokumenter er for lite til å rettferdiggjøre
   kompleksiteten.
3. **Ikke bygg BM25-indeks.** Enkel keyword-matching med riktig vekting er
   tilstrekkelig for dette korpuset.
4. **Ikke bruk fast prosentbasert cutoff.** Gap-deteksjon tilpasser seg bedre.
5. **Ikke legg til summary-matching som runtime frontmatter-lesing.** Enten
   legg det i hypergrafen ved byggetid, eller dropp det.

---

## Oppsummering

| Dimensjon | Planens forslag | Min anbefaling |
|-----------|----------------|----------------|
| Keyword-vekting | label ×3, full_text normalisert | label ×5, text_snippet ×1 |
| Scoring-kilde | Full-text cache (0.3s) | text_snippet (allerede i RAM) |
| Cutoff-metode | Fast 50% av toppscore | Gap-deteksjon med min 5, maks 15 |
| Tier-størrelser | 5+5+5=15 | 3-5+5+5=10-15 (dynamisk) |
| Synonymer | Ikke nevnt | Enkel synonym-tabell (~30 entries) |
| Summary-matching | Runtime frontmatter-lesing | Nei nå — evt. byggetids-endring |
| Content cap | 12k/3k per doc | 8k/2.7k per doc (snippet er nok for tier 2) |

**Kjerneprinsipp:** Vi ønsker å finne relevant juridisk innhold med *akkurat
så mange tokens som nødvendig*. Det betyr: bedre presisjon i toppen (vektet
scoring), færre dokumenter totalt (gap-cutoff), og mindre innhold per dokument
(text_snippet i stedet for extended_snippet).
