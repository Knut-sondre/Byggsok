# Forbedringspunkter for hypergrafen

> Dato: 2026-02-21
> Kontekst: Etter gjennomføring av Airbnb/korttidsutleie-søket ble det tydelig
> hvilke styrker og svakheter hypergrafen har som søkeverktøy.

---

## Sammendrag

Hypergrafen fungerer godt for **temabasert navigasjon** og **paragrafoppslag**,
men har vesentlige hull når det gjelder kildebredde, fulltekstsøk og
relasjonstyper. Nedenfor er 8 konkrete forbedringspunkter, rangert etter
forventet nytteverdi.

---

## 1. Integrer sivilombudet-uttalelsene i hypergrafen

**Problem:** 261 PBL-relevante sivilombudet-uttalelser ligger i en separat
JSON-fil (`sivilombudet/pbl-uttalelser-fulltekst.json`) med en annen
datastruktur enn hypergrafen. For å søke i dem kreves det ad hoc Python-kode.

**Konsekvens:** Under korttidsutleie-søket måtte vi bruke manuell
strengsøking i en flat JSON-liste i stedet for hypergrafens traverserings-API.
Eventuelle koblinger mellom tolkningsuttalelser og sivilombudet-uttalelser
om samme paragraf er usynlige.

**Løsning:** Utvid `build_hypergraph.py` med en ny kilde:

```python
LAW_SOURCES = [
    {"id": "pbl", "dir": ..., "label": "Plan- og bygningsloven"},
    {"id": "sak10", "dir": ..., "label": "SAK10"},
    {"id": "sivilombudet", "dir": ..., "label": "Sivilombudet"},  # NY
]
```

Konkrete steg:
- Lag en `tolkningsuttalelser/sivilombudet/`-mappe med `_index.yaml`
- Konverter de 261 uttalelsene (eller et prioritert utvalg) til markdown-filer
  med standard frontmatter
- Legg til `law_source: "sivilombudet"` på nodene
- Paragrafreferansene finnes allerede i `pbl_referanser`-feltet i JSON-en —
  bruk disse til å koble mot `lov:pbl§X-Y`-noder

**Estimat:** Middels innsats (konverteringsskript + indexfil). Stor nytte.

---

## 2. Fulltekstsøk i dokumentinnhold

**Problem:** `search(text="korttidsutleie")` søker kun i `label`-feltet
(dokumenttittel). Full tekst i markdown-filene er ikke indeksert.

```python
# hypergraph_query.py linje 358-359 — nåværende implementasjon:
if text:
    pattern = re.compile(re.escape(text), re.IGNORECASE)
    candidates = {k: v for k, v in candidates.items()
                  if pattern.search(v.get("label", ""))}
```

**Konsekvens:** Dokumenter som *omtaler* korttidsutleie i brødteksten men
ikke i tittelen, blir usynlige. For Airbnb-søket traff vi heldigvis fordi
begge relevante dokumenter hadde «korttidsutleie» i tittelen — men dette
er tilfeldighetsavhengig.

**Løsning — to alternativer:**

### A. Enkel: Bygg fulltekstindeks ved build-tid

Utvid `build_hypergraph.py` til å lagre et `text_snippet`-felt per
dokument-node (f.eks. de første 500 ordene, eller hele teksten stripet
for markdown-formatering). Søk deretter i dette feltet:

```python
# I build_hypergraph.py, i process_source():
nodes[doc_id]["text_snippet"] = text[:3000]  # eller hele teksten

# I hypergraph_query.py, search():
if text:
    pattern = re.compile(re.escape(text), re.IGNORECASE)
    candidates = {k: v for k, v in candidates.items()
                  if pattern.search(v.get("label", "") + " " +
                                    v.get("text_snippet", ""))}
```

### B. Avansert: Separat invertert fulltekstindeks

Lag en ordbok `{term: [dok-IDer]}` over alle ord/n-grammer i alle
dokumenter. Gir raskere søk og muliggjør TF-IDF-scoring.

**Anbefaling:** Start med A (enklest, gir umiddelbar verdi), migrer til B
når datamengden vokser.

---

## 3. Typede relasjoner i hyperkantene

**Problem:** Alle koblinger i hypergrafen er utype — et dokument er
«koblet til» en paragraf, men vi vet ikke *hvordan* (tolker den paragrafen?
er den hjemlet i den? endrer den den?).

`KATEGORISERING.md` definerer allerede 7 relasjonstyper:

| Type | Beskrivelse |
|------|-------------|
| `hjemmel` | Forskrift er hjemlet i lovparagraf |
| `utfyller` | Forskrift utfyller/detaljerer lov |
| `veileder` | Veiledning til forskriftsbestemmelse |
| `tolker` | Tolkningsuttalelse om bestemmelse |
| `forarbeid-til` | Forarbeid drøfter bestemmelse |
| `endret-ved` | Bestemmelse endret ved lov/forskrift |
| `relatert` | Generell tematisk sammenheng |

**Konsekvens:** Når `related_documents()` returnerer 15 dokumenter som
«deler paragrafer», kan vi ikke skille mellom en tolkningsuttalelse som
*direkte tolker* § 31-6, et forarbeid som *omtaler* den i forbifarten,
og et rundskriv som gir *praktisk veiledning* om den.

**Løsning:** Legg til et `relation_type`-felt på hver kobling i
hyperkanten:

```json
{
  "id": "he:18_1639-3",
  "document": "dok:18_1639-3",
  "sections": [
    {"id": "lov:pbl§20-1", "relation": "tolker"},
    {"id": "lov:pbl§31-2", "relation": "tolker"}
  ],
  "themes": ["tema:bruksendring"],
  "concepts": ["begrep:bruksendring", "begrep:boenhet"]
}
```

**Estimat:** Middels. Krever oppdatering av build-skriptet og
query-laget, samt (ideelt) merking i `_index.yaml`.

---

## 4. Integrer `data/`-treet i hypergrafen

**Problem:** `data/`-mappen inneholder 28 strukturerte innholdsfiler
(lovtekster, forskrifter, forarbeider, rundskriv) som er *helt separate*
fra hypergrafen. Hypergrafen indekserer kun `tolkningsuttalelser/`-mappen.

**Konsekvens:** Man kan ikke traversere fra en tolkningsuttalelse til
selve lovteksten den tolker, til forarbeidene som drøfter den, og videre
til rundskrivet som veileder om den — alt i én graf.

**Løsning:** Utvid `build_hypergraph.py` til å lese `data/`-treets
`_index.yaml`-filer og opprette noder for:

- **Lovtekster** (`data/lov/pbl/*.md`) → `type: "law_text"`
- **Forskriftstekst** (`data/forskrift/tek17/*.md`) → `type: "regulation_text"`
- **Forarbeider** (`data/forarbeider/*.md`) → `type: "preparatory_work"`
- **Rundskriv** (`data/rundskriv/*.md`) → `type: "circular"`

Og koble dem med typede relasjoner (se punkt 3) til eksisterende
paragrafnoder.

**Resultat:** Man kan gjøre:
```python
hg.lookup_section("19-2")
# → {
#     "lovtekst": "data/lov/pbl/kap19-dispensasjon.md",
#     "tolkningsuttalelser": [9 dokumenter],
#     "forarbeider": ["ot-prp-32", "prop-169-l"],
#     "rundskriv": ["spr-strandsonen", "h-2-14"],
#     "sivilombudet": [X dokumenter]
#   }
```

**Estimat:** Stort, men svært høy verdi. Dette realiserer den «vertikale
kjeden» beskrevet i KATEGORISERING.md.

---

## 5. Forbedre kryssreferanse-oppløsning

**Problem:** 117 av 237 kryssreferanser (49%) er uløste (`ref:XX/YYYY`
som ikke matcher noen `dok:`-node). Dette betyr at nesten halvparten av
de eksplisitte dokumentkoblingene er brutt.

**Årsaker:**
- Referansen peker til et dokument som ikke er indeksert ennå
- Referanseformatet matcher ikke (f.eks. «16/5378» vs «16_5378-3»)
- Referansen peker til eksterne kilder (sivilombudet, rettspraksis)

**Løsning:**
1. **Logg uløste referanser** ved build-tid med nok kontekst til å
   identifisere mønsteret (fra-dokument, rå referanse, kontekst)
2. **Utvid matching-logikken** i `build_ref_lookup()` — f.eks. fuzzy
   matching på saksnummer
3. **Opprett «fantom-noder»** for dokumenter som refereres men ikke
   finnes i datasettet — marker dem som `missing: true` slik at de kan
   prioriteres for innhenting

```python
# Fantom-node for uløst referanse
if file_id is None:
    phantom_id = f"dok:missing:{raw_ref}"
    nodes.setdefault(phantom_id, {
        "id": phantom_id,
        "type": "document",
        "status": "missing",
        "reference": raw_ref,
        "label": f"[Mangler] Sak {raw_ref}",
    })
    new_refs.append(phantom_id)
```

**Estimat:** Liten innsats, middels nytte. Gir bedre innsikt i dekningen.

---

## 6. Multi-tema per dokument

**Problem:** Hver fil i `_index.yaml` tildeles nøyaktig ett tema:

```yaml
18_1639-3:
  title: "§ 20-1 d) - Korttidsutleie..."
  theme: bruksendring       # ← bare ett tema
```

Men mange dokumenter handler om *flere* temaer. Korttidsutleie-dokumentet
berører bruksendring, søknadsplikt, eksisterende byggverk, og
ulovlighetsoppfølging.

**Konsekvens:** Dokumentet er usynlig for temaoppslag på «søknadsplikt»
eller «eksisterende byggverk», selv om det er høyst relevant.

**Løsning:** Endre `theme` fra en streng til en liste:

```yaml
18_1639-3:
  title: "§ 20-1 d) - Korttidsutleie..."
  themes:                               # flertall
    - bruksendring                       # primærtema
    - soknadsplikt
    - eksisterende-byggverk
```

Oppdater `build_hypergraph.py` til å håndtere både `theme` (bakoverkompatibelt)
og `themes` (ny form), og legg alle tema-IDer inn i hyperkantens
`themes`-liste.

**Estimat:** Liten innsats, stor nytte. Enkel skjemaendring.

---

## 7. Relevansvekting i `related_documents()`

**Problem:** `related_documents()` rangerer etter antall delte paragrafer,
men behandler alle paragrafer likt. En delt referanse til § 1-1
(generell formålsbestemmelse som nesten alle dokumenter siterer) veier
like mye som en delt referanse til § 31-6 (spesifikk, sjelden paragraf).

**Løsning:** Innfør TF-IDF-lignende vekting:

```python
def related_documents(self, doc_id: str) -> list[dict]:
    # ...
    for sec_id in own_sections:
        # Invers dokumentfrekvens: sjeldne paragrafer veier mer
        doc_count = len(self._paragraph_index.get(sec_id, []))
        idf = 1.0 / max(doc_count, 1)
        for other_edge in self._edges_by_section.get(sec_id, []):
            other_doc = other_edge["document"]
            if other_doc != doc_id:
                candidates[other_doc] = candidates.get(other_doc, 0) + idf
```

§ 31-6 (referert i 3 dokumenter) gir vekt 0.33, mens § 1-1 (referert i
40 dokumenter) gir vekt 0.025. Dokumenter som deler sjeldne paragrafer
kommer først.

**Estimat:** Liten innsats, middels nytte.

---

## 8. Utvid konseptbiblioteket med domene-spesifikke termer

**Problem:** `KNOWN_CONCEPTS` inneholder 52 hardkodede regex-mønstre.
Viktige begreper som «korttidsutleie», «Airbnb», «plattformutleie»,
«hyblifisering» mangler som egne konsepter (hybel er der, men ikke
hyblifisering som eget begrep).

**Løsning (kortsiktig):** Legg til manglende konsepter:

```python
KNOWN_CONCEPTS.update({
    "korttidsutleie": r"\bkorttidsutleie\b",
    "plattformutleie": r"\bplattformutleie\b",
    "hyblifisering": r"\bhyblifiser(?:ing|t|e)?\b",
    "eierseksjon": r"\beierseksjon(?:en|er|sloven)?\b",
    "tiltaksbegrep": r"\btiltaksbegrepet?\b",
    "arealformaal": r"\barealformål(?:et|ene)?\b",
    "hensynssone": r"\bhensynssone(?:r|n)?\b",
    "kulturminne": r"\bkulturminne(?:r|t|loven|vern)?\b",
})
```

**Løsning (langsiktig):** Flytt konseptlisten ut av Python-koden og inn i
en separat YAML/JSON-fil som kan vedlikeholdes uavhengig. Vurder eventuelt
automatisk konseptekstraksjon med NLP.

**Estimat:** Minimal innsats, umiddelbar nytte.

---

## Prioritert handlingsplan

| # | Tiltak | Innsats | Nytte | Anbefalt fase |
|---|--------|---------|-------|---------------|
| 8 | Utvid konseptbiblioteket | Minimal | Umiddelbar | **Nå** |
| 6 | Multi-tema per dokument | Liten | Stor | **Nå** |
| 2 | Fulltekstsøk (variant A) | Liten | Stor | **Nå** |
| 7 | Relevansvekting | Liten | Middels | **Nå** |
| 5 | Kryssreferanse-oppløsning | Liten | Middels | Neste sprint |
| 1 | Sivilombudet-integrasjon | Middels | Stor | Neste sprint |
| 3 | Typede relasjoner | Middels | Stor | Planlegg nå |
| 4 | Integrer data/-treet | Stor | Svært stor | Neste fase |

De fire første tiltakene kan implementeres med relativt små endringer i
`build_hypergraph.py` og `hypergraph_query.py`, og gir samlet sett en
markant forbedring av søkeopplevelsen.
