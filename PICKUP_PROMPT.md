# Pickup-prompt: LLM-klassifisering av dokumenter for §-kobling

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (siste sesjon)

Fase 2E-2F ferdig — store forbedringer:

- ✅ RELATION_WEIGHT rebalansert (tolker 3→2, anvender 1→1.8, forarbeid-til 1→2)
- ✅ BM25-indeks utvidet til court_ruling, preparatory_work, circular (82 kilder var usynlige)
- ✅ Embedding-søk utvidet til alle Eckhoff-kildetyper
- ✅ 25 nye benchmark-cases for udekte PBL-kapitler (kap 2-35)
- ✅ Gold doc refresh: 24 unfindable docs fjernet, 12 nylig synlige Eckhoff-kilder lagt til
- ✅ Ny baseline satt med eckhoff_judge.py
- ✅ Fjernet død kode (lov/forskrift i RELATION_WEIGHT)
- ✅ refresh_gold_docs.py — nytt verktøy for gold doc vedlikehold
- ✅ findability-metrikk i eckhoff_judge.py

Oppdaterte metrikker:
- recall: 95.3% (var 83.3%)
- findability: 95.3% (var 83.3%)
- MRR: 0.755 (var 0.670)
- eckhoff_score: 0.483 (stabil)
- Broad recall: 98%
- Manglende gold docs: 0 (var 24)

## Neste oppgave: LLM-klassifisering av dokumenter

### Problemet

154 Eckhoff-kilder i grafen er usynlige i søkeresultater pga svake §-koblinger:
- 54 dommer: snitt ~3 koblinger, 1 har 0
- 7 forarbeider: 3 har KUN kapittel-koblinger (0 spesifikke §§)
- 21 rundskriv: 5 har bare 1 kobling

### Løsningen

Bruk Claude Sonnet til å lese alle 82 dokumenter og forbedre frontmatter:
1. `related:` — oppdater med presise §-referanser
2. `topics:` — forbedre med temaer OG begreper (samlet)
3. `conclusions:` — NYTT felt med dokumentets rettslige konklusjoner

Kostnad: ~$2 med Sonnet (med caching ~$0.80). Trivielt.

### Implementer `scripts/classify_documents.py`

Scriptet gjør dette for hvert dokument:
1. Leser full markdown-fil
2. Sender til Sonnet med komplett §-liste som kontekst
3. Parser JSON-respons med sections, topics, conclusions
4. Validerer mot gyldige §§ og temaer
5. Kryss-sjekker mot regex-ekstraksjon
6. Oppdaterer frontmatter (bare med --write)
7. Genererer endringsrapport

#### System-prompt (kritisk for kvalitet)

Prompten må:
- Skille "sentralt relevant" fra "nevnt" (jf. § X-Y ≠ relevant)
- Disambiguere PBL/SAK10/TEK17 ("§ 4-1" kan være 3 lover)
- Forstå dokumenttypens rolle:
  - Rettspraksis: §§ retten ANVENDER i ratio decidendi
  - Forarbeider: §§ lovgiver FORKLARER viljen bak
  - Rundskriv: §§ departementet VEILEDER om
- Inkludere komplett liste over 489 gyldige §§
- Inkludere kombinert liste av 67 temaer + 88 begreper
- Be om 1-3 konklusjoner per dokument

#### Output-format fra Sonnet

```json
{
  "sections": [
    {"id": "pbl-31-2", "relevance": "primary"},
    {"id": "pbl-19-2", "relevance": "secondary"}
  ],
  "chapter_refs": ["pbl-kap31"],
  "topics": ["eksisterende-byggverk", "boenhet", "bruksendring"],
  "conclusions": [
    "Terskelen for bruksendring er lav — enhver endring som skaper behov for myndighetsvurdering er søknadspliktig."
  ],
  "reasoning": "Kort forklaring..."
}
```

#### Merge-strategi

- `related:` — LLM-output ERSTATTER eksisterende (de er ufullstendige)
- Kryss-dokumentreferanser bevares (entries som ot-prp-32-... i related)
- Kapittelreferanser beholdes KUN hvis LLM bekrefter
- `topics:` — merged, valideres mot THEME_REGEX + KNOWN_CONCEPTS
- `conclusions:` — nytt felt, skrives direkte

#### CLI

```bash
python scripts/classify_documents.py                    # Dry-run
python scripts/classify_documents.py --type rettspraksis # Bare dommer
python scripts/classify_documents.py --file data/rettspraksis/hr-2020-1353-a.md
python scripts/classify_documents.py --write             # Skriv
python scripts/classify_documents.py --write --rebuild   # Skriv + rebuild
```

### Eksisterende kode å gjenbruke

| Funksjon | Fil | Brukes til |
|----------|-----|------------|
| build_section_context() | classifier.py:587 | §-kontekst for prompt |
| _load_valid_sections() | build_hypergraph.py:1697 | Validering |
| _extract_document_section_refs() | build_hypergraph.py:1044 | Regex kryss-sjekk |
| _parse_frontmatter() | build_hypergraph.py:809 | Frontmatter-parsing |
| is_valid_section() | build_hypergraph.py:1722 | Validering |
| KNOWN_CONCEPTS | build_hypergraph.py:59 | 88 begreper |
| THEME_REGEX | build_hypergraph.py:161 | 67 temaer |

### Verifisering

```bash
# FØR
python scripts/eckhoff_judge.py --set-baseline

# Kjør klassifisering
python scripts/classify_documents.py --write --rebuild

# ETTER
python scripts/eckhoff_judge.py                  # Mål delta
python tests/test_broad_benchmark.py             # Verifiser recall
python scripts/diagnose_hypergraph.py            # Eckhoff-dybde
python scripts/refresh_gold_docs.py --summary    # Sjekk usynlige kilder
```

Forventet: rettspraksis §-dekning 58→100+ §§, Eckhoff-dybde opp.

### Etter klassifisering: neste batcher

classify_documents.py skal designes for gjenbruk på ALLE dokumenttyper.
Etter batch 1 (rettspraksis+forarbeider+rundskriv), kjør disse i rekkefølge:

#### Batch 2: Sivilombudet — 259 filer, 0 `related:` (KRITISK)

Helt frakoblet fra grafen. Høy verdi som rettskilde (Eckhoff nivå 6).
Alle 259 mangler §-koblinger. Størst impact per fil.

- Katalog: data/tolkningsuttalelser/sivilombudet/ (organisert i underkataloger per tema)
- Frontmatter har `law_sections:` (eldre format) men `related: []` er tom
- Typisk format: id=somb-YYYY-NNNN, type=tolkningsuttalelse
- Dokumenttypens rolle: Sivilombudet KRITISERER forvaltningens §-anvendelse
- Kostnad: ~$6 med Sonnet

#### Batch 3: KDD-tolkningsuttalelser uten koblinger — 563 filer (HØYEST VOLUM)

563 av 704 KDD-filer har tomme `related:`-felt. KDD er den viktigste
kildetypen for praktisk byggesak — departementets tolkninger brukes
direkte av kommunene.

- Katalog: data/tolkningsuttalelser/kdd/ (organisert i underkataloger per tema)
- ~141 filer har allerede koblinger (behold/forbedre)
- Dokumenttypens rolle: Departementet TOLKER §§ på forespørsel
- Kostnad: ~$13 med Sonnet

#### Batch 4: SAK10-tolkningsuttalelser — 27 filer, 0 `related:`

Spesialiserte uttalelser om byggesaksforskriften.

- Katalog: data/tolkningsuttalelser/sak10/
- Dokumenttypens rolle: Departementet TOLKER SAK10-§§

**VIKTIG — klassifiseringsmetode:**
Bruk IKKE Anthropic API / ANTHROPIC_API_KEY. Ingen ekstern API trengs.
Claude Code ER en LLM — bruk agenter (subagenter) til å lese og
klassifisere dokumentene direkte:

1. Start parallelle agenter (f.eks. 3-5 stk med ~5-9 filer hver)
2. Hver agent leser filene, identifiserer primære §§, temaer og
   konklusjoner basert på dokumentinnholdet
3. Agenten returnerer klassifiseringsresultater som JSON
4. Hovedkonteksten validerer mot gyldige §§ og skriver frontmatter

Denne metoden gir semantisk kvalitet (forstår innhold, skiller
primær fra sekundær relevans) uten API-kostnad. Regex-ekstraksjon
alene er IKKE tilstrekkelig — den fanger bare §§ nevnt i tittel,
ikke §§ som er sentralt tema i dokumentets innhold.

#### Totalplan

| Batch | Type | Filer | Metode | Impact |
|-------|------|-------|--------|--------|
| 1 | Rettspraksis + forarbeider + rundskriv | 82 | ✅ API | Moderat |
| 2 | Sivilombudet | 259 | ✅ API | **Høy** |
| 3 | KDD uten koblinger | 703 | ✅ Regex + agenter | **Svært høy** |
| 4 | SAK10-tolkningsuttalelser | 27 | **Agenter** | Moderat |

Etter hver batch: gold doc refresh + benchmark-verifisering.

#### Deretter

1. DiBK-veiledere (mangler helt — må scrapes/importeres først)
2. Ny benchmark-ekspansjon med synliggjorte kilder

## Nøkkelfiler

- byggsok/hypergraph_query.py — 6-kanal søk med RRF
- scripts/build_hypergraph.py — bygger hypergraph.json
- scripts/eckhoff_judge.py — evaluering
- scripts/refresh_gold_docs.py — gold doc screening
- tests/test_broad_benchmark.py — 45 cases benchmark
- tests/test_methodology_comparison.py — 10 COMPARISON_CASES

Start med å implementere scripts/classify_documents.py.
Test på 1 fil per type først, deretter full kjøring.
Designet skal støtte alle 4 batcher uten kodeendringer (bare --type flagg).
```
