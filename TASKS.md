# Parallelle oppgaver for Byggsok

> Generert: 2026-02-21
> Hver oppgave er selvforsynt og kan kjøres i en separat Claude Code-samtale.
> Kopier den relevante oppgaveblokken inn som prompt.

---

## Oppgave A: Utvid konseptbiblioteket + multi-tema

**Branch:** `claude/concepts-multitheme-<SESSION_ID>`
**Avhengigheter:** Ingen (kan kjøres helt uavhengig)
**Filer som endres:**
- `scripts/build_hypergraph.py`
- `tolkningsuttalelser/pbl/_index.yaml`
- `tolkningsuttalelser/SAK10/_index.yaml`

### Kontekst

Byggsok er en norsk byggesaksgraf (hypergraph). Prosjektet ligger i `/home/user/Byggsok/`.

`scripts/build_hypergraph.py` bygger en `hypergraph.json` fra tolkningsuttalelser og Sivilombudet-uttalelser.

### Deloppgave A1: Utvid KNOWN_CONCEPTS (linje 33-95)

Legg til manglende konsepter i `KNOWN_CONCEPTS`-dictionaryen i `build_hypergraph.py`. Disse mangler i dag:

```python
# Disse skal legges til i KNOWN_CONCEPTS:
"tiltaksbegrep": r"\btiltaksbegrepet?\b",
"kommuneplan": r"\bkommuneplan(?:en|ens?)?\b",
"reguleringsplan": r"\breguleringsplan(?:en|er)?\b",  # finnes som del av plankrav, men bør være eget konsept
"tillatelse": r"\btillatelse(?:n|r)?\b",
"rammetillatelse": r"\brammetillatelse(?:n|r)?\b",
"igangsettingstillatelse": r"\bigangsettingstillatelse(?:n|r)?\b",
"forhandskonferanse": r"\bforhåndskonferanse(?:n|r)?\b",
"refusjon": r"\brefusjon(?:en|er|skrav)?\b",
"seksjonering": r"\bseksjonering(?:en)?\b",
"universell-utforming": r"\buniversell\s+utforming\b",
"tilgjengelighet": r"\btilgjengelighet(?:en|skrav)?\b",
"parkering": r"\bparkering(?:en|splass|snorm|skrav)?\b",
"uteoppholdsareal": r"\buteoppholdsareal(?:et|ene)?\b",
"byggegrense": r"\bbyggegrense(?:n|r)?\b",
"tomtegrense": r"\btomtegrense(?:n|r)?\b",
```

Pass på at regex-mønstrene ikke overlapper eller skaper falske treff. Sjekk at `reguleringsplan` ikke konflikter med eksisterende `plankrav`-konseptet (de bør leve side om side).

### Deloppgave A2: Multi-tema per dokument

I dag har hvert dokument i `_index.yaml` kun ett tema:
```yaml
18_1639-3:
  title: "§ 20-1 d) - Korttidsutleie..."
  theme: bruksendring
```

Endre til at `themes` (flertall) støttes som en liste:
```yaml
18_1639-3:
  title: "§ 20-1 d) - Korttidsutleie..."
  themes:
    - bruksendring
    - soknadsplikt
    - eksisterende-byggverk
```

**I `build_hypergraph.py`:**
1. I `process_source()` (ca. linje 283-389): Les `themes` (liste) ELLER `theme` (streng, bakoverkompatibelt). Konverter streng til liste.
2. Opprett tema-noder for alle temaer, ikke bare én.
3. Legg alle tema-IDer inn i hyperkantens `themes`-liste (linje 376-388).
4. I `process_sivilombudet()` (linje 709-851): Allerede støtter multi-tema via `_infer_themes()`, men sørg for at `theme`-feltet på noden er en liste (ikke bare første element).

**I `_index.yaml`-filene:**
- Ikke konverter alle filer nå — det er et manuelt arbeid. Men sørg for at koden håndterer BEGGE formater.
- Oppgrader 5-10 åpenbare tilfeller i `tolkningsuttalelser/pbl/_index.yaml` der du kan identifisere at dokumentet berører flere temaer basert på tittelen.

### Validering

Kjør `python scripts/build_hypergraph.py` etter endring og verifiser:
1. Ingen feilmeldinger
2. `hypergraph.json` genereres med oppdatert konseptantall og tema-tildeling
3. Dokumenter med multi-tema har korrekte `themes`-lister i hyperkantene

---

## Oppgave B: Fulltekstsøk + relevansvekting

**Branch:** `claude/fulltext-relevance-<SESSION_ID>`
**Avhengigheter:** Ingen
**Filer som endres:**
- `scripts/build_hypergraph.py`
- NY: `scripts/hypergraph_query.py`

### Kontekst

Byggsok har i dag INGEN `hypergraph_query.py` — den må opprettes. Forskningsdokumentet `research/07_hypergraf-forbedringer.md` beskriver behovet.

Hypergrafen (`hypergraph.json`) inneholder noder (dokumenter, lovparagrafer, temaer, begreper, kapitler) og hyperkanter som kobler dem.

### Deloppgave B1: Bygg fulltekstindeks ved build-tid

I `build_hypergraph.py`, legg til et `text_snippet`-felt på alle dokumentnoder:

1. **For tolkningsuttalelser** (`process_source()`, ca. linje 283-389):
   Markdown-teksten leses allerede (variabelen `text`). Lagre en renset versjon:
   ```python
   # Fjern markdown-formatering, behold ren tekst
   clean_text = re.sub(r'[#*_\[\]()>`]', '', text)
   clean_text = re.sub(r'\s+', ' ', clean_text).strip()
   nodes[doc_id]["text_snippet"] = clean_text[:3000]
   ```

2. **For Sivilombudet** (`process_sivilombudet()`, ca. linje 709-851):
   Fullteksten finnes i `u["full_tekst"]` fra JSON-filen. Lagre tilsvarende.

### Deloppgave B2: Opprett `scripts/hypergraph_query.py`

Lag et query-modul som laster `hypergraph.json` og tilbyr:

```python
class HypergraphQuery:
    def __init__(self, path="hypergraph.json"):
        """Last hypergraph.json og bygg interne indekser."""

    def search(self, text=None, theme=None, concept=None, law=None,
               section=None, source=None, limit=20) -> list[dict]:
        """Søk i dokumenter. Filtrene kan kombineres (AND-logikk).
        text: Søk i label + text_snippet
        theme: Filtrer på tema-ID
        concept: Filtrer på begrep-ID
        law: Filtrer på lovkilde (pbl, sak10, sivilombudet)
        section: Filtrer på lovparagraf (f.eks. "20-1")
        """

    def lookup_section(self, section: str) -> dict:
        """Hent all info om en lovparagraf.
        Returnerer: lovtekst-node, tilknyttede dokumenter, temaer, kapittel."""

    def related_documents(self, doc_id: str, limit=10) -> list[dict]:
        """Finn relaterte dokumenter basert på delte paragrafer og konsepter.
        Bruk TF-IDF-vekting: sjeldne paragrafer veier mer."""

    def themes(self) -> list[dict]:
        """List alle temaer med antall dokumenter per tema."""

    def stats(self) -> dict:
        """Returner statistikk fra hypergrafen."""
```

### Deloppgave B3: TF-IDF-vekting i `related_documents()`

```python
def related_documents(self, doc_id: str, limit=10) -> list[dict]:
    own_edge = self._edge_by_doc.get(doc_id)
    if not own_edge:
        return []

    candidates = {}  # doc_id -> score
    own_sections = set(own_edge.get("sections", []))

    for sec_id in own_sections:
        doc_count = len(self._paragraph_index.get(sec_id, []))
        idf = 1.0 / max(doc_count, 1)  # sjeldne paragrafer veier mer
        for other_doc_id in self._paragraph_index.get(sec_id, []):
            if other_doc_id != doc_id:
                candidates[other_doc_id] = candidates.get(other_doc_id, 0) + idf

    # Bonus for delte konsepter
    own_concepts = set(own_edge.get("concepts", []))
    for edge in self._hyperedges:
        other_doc = edge["document"]
        if other_doc != doc_id:
            shared = own_concepts & set(edge.get("concepts", []))
            if shared:
                candidates[other_doc] = candidates.get(other_doc, 0) + len(shared) * 0.1

    sorted_candidates = sorted(candidates.items(), key=lambda x: -x[1])
    return [{"id": doc_id, "score": score, **self._nodes[doc_id]}
            for doc_id, score in sorted_candidates[:limit]
            if doc_id in self._nodes]
```

### Validering

1. Kjør `python scripts/build_hypergraph.py` — verifiser at `text_snippet` finnes i dokumentnodene
2. Test query-modulet:
   ```python
   from scripts.hypergraph_query import HypergraphQuery
   hg = HypergraphQuery()

   # Fulltekstsøk
   results = hg.search(text="korttidsutleie")
   assert len(results) > 0

   # Paragrafoppslag
   info = hg.lookup_section("20-1")
   assert info is not None

   # Relaterte dokumenter med vekting
   related = hg.related_documents("dok:18_1639-3")
   assert len(related) > 0
   ```

---

## Oppgave C: Forbedre kryssreferanser + fantom-noder

**Branch:** `claude/crossref-improvement-<SESSION_ID>`
**Avhengigheter:** Ingen
**Filer som endres:**
- `scripts/build_hypergraph.py`

### Kontekst

I `build_hypergraph.py` finnes funksjoner for kryssreferanser:
- `extract_cross_refs(text, own_ref)` — linje 230-248: Ekstraherer saksnummer fra tekst
- `build_ref_lookup(all_files_def)` — linje 394-416: Bygger oppslagstabell referanse→fil-ID
- `resolve_cross_references(hyperedges, ref_lookup, nodes)` — linje 419-445: Løser opp referanser

**Problemet:** ~49% av kryssreferanser er uløste (130 av 251).

### Deloppgave C1: Utvid matching-logikken

I `build_ref_lookup()` (linje 394-416), legg til:

1. **Normalisering**: Konverter bindestrek/understrek og fjern ledende nuller
   ```python
   # Normaliser "16/05378" til "16/5378" og "16_5378" til "16/5378"
   normalized = ref.replace("_", "/").lstrip("0")
   ```

2. **Prefix-matching**: Hvis "16/5378-2" ikke matcher, prøv "16/5378" (uten suffiks)
   — dette gjøres allerede i `resolve_cross_references`, men dobbeltsjekk logikken.

3. **Årstall-normalisering**: "2016/5378" bør matche "16/5378"
   ```python
   if "/" in ref and len(ref.split("/")[0]) == 4:
       short_year = ref[2:]  # "2016/5378" -> "16/5378"
       lookup[short_year] = file_id
   ```

### Deloppgave C2: Fantom-noder for uløste referanser

I `resolve_cross_references()` (linje 419-445), lag fantom-noder:

```python
# Etter at oppløsning er forsøkt:
if file_id is None:
    phantom_id = f"dok:missing:{raw_ref.replace('/', '-')}"
    if phantom_id not in nodes:
        nodes[phantom_id] = {
            "id": phantom_id,
            "type": "document",
            "status": "missing",
            "reference": raw_ref,
            "label": f"[Mangler] Sak {raw_ref}",
        }
    new_refs.append(phantom_id)
    unresolved += 1
```

### Deloppgave C3: Logg uløste referanser

Skriv en rapport ved build-tid:

```python
# I build_hypergraph() etter resolve_cross_references():
unresolved_refs = []
for edge in hyperedges:
    for ref in edge.get("cross_references", []):
        if ref.startswith("ref:") or ref.startswith("dok:missing:"):
            unresolved_refs.append({
                "from_document": edge["document"],
                "raw_reference": ref,
            })

if unresolved_refs:
    report_path = BASE_DIR / "unresolved_references.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(unresolved_refs, f, ensure_ascii=False, indent=2)
    print(f"  Wrote {len(unresolved_refs)} unresolved references to {report_path.name}")
```

### Validering

Kjør `python scripts/build_hypergraph.py` og verifiser:
1. Antall resolved kryssreferanser har økt (fra 121)
2. Fantom-noder finnes i `hypergraph.json` med `"status": "missing"`
3. `unresolved_references.json` er generert med nyttig kontekst

---

## Oppgave D: Typede relasjoner i hyperkantene

**Branch:** `claude/typed-relations-<SESSION_ID>`
**Avhengigheter:** Ingen (men bør merges etter A/B/C for å unngå konflikter)
**Filer som endres:**
- `scripts/build_hypergraph.py`
- `data/KATEGORISERING.md` (referanse)

### Kontekst

`KATEGORISERING.md` definerer 7 relasjonstyper:

| Type | Beskrivelse |
|------|-------------|
| `hjemmel` | Forskrift er hjemlet i lovparagraf |
| `utfyller` | Forskrift utfyller/detaljerer lov |
| `veileder` | Veiledning til forskriftsbestemmelse |
| `tolker` | Tolkningsuttalelse om bestemmelse |
| `forarbeid-til` | Forarbeid drøfter bestemmelse |
| `endret-ved` | Bestemmelse endret ved lov/forskrift |
| `relatert` | Generell tematisk sammenheng |

I dag er hyperkantene utype — `sections` er bare en flat liste av IDs.

### Endring

Endre `sections`-feltet i hyperkantene fra:
```json
"sections": ["lov:pbl§20-1", "lov:pbl§31-2"]
```
til:
```json
"sections": [
  {"id": "lov:pbl§20-1", "relation": "tolker"},
  {"id": "lov:pbl§31-2", "relation": "tolker"}
]
```

**Regler for automatisk relasjonstype:**
- Dokumenter fra `pbl` og `sak10` (tolkningsuttalelser) → `"tolker"`
- Dokumenter fra `sivilombudet` → `"tolker"` (de tolker også lovbestemmelser)
- Kryssreferanser mellom SAK10§ og PBL§ → `"utfyller"` (SAK10 utfyller PBL)
- TEK17-referanser → `"utfyller"` (TEK utfyller PBL)
- Fallback: `"relatert"`

**I `build_hypergraph.py`:**

1. I `process_source()` — endre hyperkant-bygging (linje 374-388):
   ```python
   sections_typed = []
   for sec_id in sorted(all_section_ids):
       if sec_id.startswith("lov:sak10") or sec_id.startswith("lov:tek17"):
           relation = "utfyller"
       else:
           relation = "tolker"
       sections_typed.append({"id": sec_id, "relation": relation})

   hyperedge = {
       "id": f"he:{file_id}",
       "document": doc_id,
       "sections": sections_typed,  # NY: typet
       ...
   }
   ```

2. Tilsvarende i `process_sivilombudet()`.

3. Oppdater `build_paragraph_index()` (linje 448-465) til å håndtere det nye formatet:
   ```python
   for sec in edge.get("sections", []):
       sec_id = sec["id"] if isinstance(sec, dict) else sec
       ...
   ```

### Validering

Kjør `python scripts/build_hypergraph.py` og verifiser:
1. Alle `sections` i hyperkanter er nå objekter med `id` og `relation`
2. `paragraph_index` fungerer fortsatt korrekt
3. Ingen feilmeldinger

---

## Oppgave E: Integrer `data/`-treet i hypergrafen

**Branch:** `claude/integrate-data-tree-<SESSION_ID>`
**Avhengigheter:** Ideelt etter D (typede relasjoner), men kan gjøres uavhengig
**Filer som endres:**
- `scripts/build_hypergraph.py`

### Kontekst

`data/`-mappen inneholder 28 strukturerte innholdsfiler som i dag er HELT SEPARATE fra hypergrafen:

```
data/
├── lov/pbl/*.md           → Lovtekster (7 filer)
├── lov/nml/*.md           → Naturmangfoldloven (1 fil)
├── forskrift/tek17/*.md   → Forskriftstekst (2 filer)
├── forskrift/sak10/*.md   → Forskriftstekst (1 fil)
├── forarbeider/*.md       → Forarbeider (2 filer)
├── rundskriv/*.md         → Rundskriv (2 filer)
├── tolkningsuttalelser/kdd/**/*.md → Strukturerte tolkningsuttalelser (8 filer)
```

Hver fil har YAML frontmatter med felter: `id`, `type`, `title`, `short_title`, `summary`, `topics`, `source_name`, `date`, `status`, `related`.

Hver mappe har en `_index.yaml` som lister alle filer med metadata.

### Implementasjon

Legg til en ny funksjon `process_data_tree(nodes, hyperedges)` som:

1. Leser `_index.yaml`-filer i `data/lov/pbl/`, `data/forskrift/tek17/`, etc.
2. For hver fil:
   - Les markdown + frontmatter
   - Opprett node med type basert på kilde:
     - `data/lov/**` → `type: "law_text"`
     - `data/forskrift/**` → `type: "regulation_text"`
     - `data/forarbeider/**` → `type: "preparatory_work"`
     - `data/rundskriv/**` → `type: "circular"`
     - `data/tolkningsuttalelser/**` → `type: "document"` (men med `law_source: "kdd"`)
   - Ekstraher paragraf-referanser fra teksten
   - Bruk `related`-feltet fra frontmatter til å lage typede koblinger
3. Kall fra `build_hypergraph()` i main-flyten (linje 854-967)

### Viktig: Frontmatter-parsing

Filene bruker standard YAML frontmatter:
```markdown
---
id: pbl-kap19
type: lov
title: "Plan- og bygningsloven kapittel 19 – Dispensasjon"
related:
  - id: tek17-11-2
    type: utfyller
  - id: ot-prp-32
    type: forarbeid-til
---
# Innhold her
```

Bruk:
```python
import yaml

def parse_frontmatter(text):
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            meta = yaml.safe_load(parts[1])
            body = parts[2].strip()
            return meta, body
    return {}, text
```

### Validering

Kjør `python scripts/build_hypergraph.py` og verifiser:
1. Nye node-typer (`law_text`, `regulation_text`, etc.) finnes i output
2. Noder fra `data/`-treet er koblet til eksisterende paragraf-noder
3. Stats viser nye kildetyper

---

## Rekkefølge og avhengigheter

```
Oppgave A (konsepter + multi-tema)     ──┐
Oppgave B (fulltekstsøk + query)       ──┤── Uavhengige, kan kjøres parallelt
Oppgave C (kryssreferanser)            ──┤
Oppgave D (typede relasjoner)          ──┘
                                          │
                                          ▼
Oppgave E (data/-treet)                ──── Bør merges sist (bygger på D)
```

Etter alle er ferdig: Merge alle brancher til main, kjør `build_hypergraph.py` for endelig validering.

---

## Felles regler for alle oppgaver

1. **Les filene først** — Les `build_hypergraph.py` og relevante filer FØR du gjør endringer
2. **Minimale endringer** — Ikke refaktorer eksisterende kode som fungerer
3. **Kjør build** — `python scripts/build_hypergraph.py` etter hver endring
4. **Commit og push** — Commit med beskrivende meldinger på norsk, push til angitt branch
5. **Ikke endre andres filer** — Hold deg til filene spesifisert for din oppgave
6. **Bevare bakoverkompatibilitet** — Eksisterende funksjonalitet skal fortsatt fungere
