# Oppgaveliste — Byggsok

---

## Oppgave 2: Integrer Lovdata-lovtekster i repoet

> Branch: `claude/framework-application-process-bUKoW`
> Dato: 2026-02-27

### Bakgrunn

`fetch_lovdata.py` laster ned og parser lovtekster fra Lovdata Open Data:
- PBL: 247 paragrafer (246 med lovtekst)
- SAK10: 104 paragrafer
- TEK17: 133 paragrafer

Filene havner i `lovdata_cache/` som er gitignored. De må inn i repoet.

Samtidig har `data/lov/pbl/` allerede 35 kapittel-filer med frontmatter,
lovtekst og merknader — men disse er manuelt skrevet og kan være utdaterte.
Lovdata-dataene er autoritative og oppdaterte (hentet direkte fra gjeldende lov).

### Plan

#### Fase 1: Flytt JSON til data/lovtekster/

- [ ] Opprett `data/lovtekster/` som permanent lagringssted
- [ ] Oppdater `fetch_lovdata.py` — endre output-mappe fra `lovdata_cache/` til `data/lovtekster/`
- [ ] Fjern `lovdata_cache/` fra `.gitignore`
- [ ] Legg til `lovdata_cache/` i `.gitignore` som alternativ cache (beholdes for bakoverkompatibilitet)
- [ ] Commit JSON-filene (`pbl_sections.json`, `sak10_sections.json`, `tek17_sections.json`)

#### Fase 2: Oppdater PBL-kapitlene med autoritativ lovtekst

De 35 eksisterende kapitlene i `data/lov/pbl/` har verdifulle merknader.
Strategien er å **oppdatere lovteksten** fra Lovdata men **bevare merknadene**.

- [ ] Lag script `scripts/update_law_chapters.py` som:
  1. Leser `data/lovtekster/pbl_sections.json` (autoritativ kilde)
  2. Leser eksisterende `data/lov/pbl/kap*.md` (har merknader)
  3. For hver paragraf: erstatter lovteksten med Lovdata-versjonen
  4. Beholder `### Merknader`-seksjonene uendret
  5. Beholder frontmatter uendret (oppdaterer bare `last_verified`)
  6. Skriver oppdatert fil
- [ ] Håndter nye paragrafer som finnes i Lovdata men mangler i kapitlene
- [ ] Håndter opphevede paragrafer (markér med *Opphevet*)
- [ ] Kjør scriptet og verifiser diff manuelt (spot-check)
- [ ] Commit oppdaterte kapitler

#### Fase 3: Oppdater SAK10- og TEK17-kapitlene

Samme prosess for forskriftene:

- [ ] Oppdater `data/forskrift/sak10/kap*.md` fra `sak10_sections.json`
- [ ] Oppdater `data/forskrift/tek17/kap*.md` fra `tek17_sections.json`
- [ ] Oppdater `_index.yaml`-filene — sett alle kapitler til `status: ferdig`
- [ ] Commit

#### Fase 4: Oppdater hypergraf-bygget

- [ ] Oppdater `build_hypergraph.py` til å legge `full_text` på lovnoder
  (les fra `data/lovtekster/*.json` eller de oppdaterte markdown-filene)
- [ ] Bygg hypergrafen på nytt: `python scripts/build_hypergraph.py`
- [ ] Verifiser via CLI: `python -m byggsok.cli section 29-4` skal vise lovtekst
- [ ] Commit oppdatert `hypergraph.json`

#### Fase 5: Oppdater CLAUDE.md

- [ ] Oppdater nøkkeltall (lovparagrafer dekket osv.)
- [ ] Dokumenter `data/lovtekster/` i repositorystrukturen
- [ ] Dokumenter `fetch_lovdata.py` → `update_law_chapters.py` flyten

### Designbeslutninger

| Beslutning | Valg | Begrunnelse |
|-----------|-------|------------|
| JSON-plassering | `data/lovtekster/` | Matcher eksisterende `data/`-struktur |
| Merge-strategi | Oppdater lovtekst, behold merknader | Merknadene er kuratert verdi |
| Frontmatter | Behold eksisterende, oppdater `last_verified` | Unngå å miste topics, related |
| Kapittelfiler | Oppdater in-place | Alle 35 PBL-kap finnes allerede |

---

## Oppgave 1: Visuell kunnskapsgraf

> Oppgave: Bygg en interaktiv visuell kunnskapsgraf av hypergraph.json
> Branch: `claude/visual-knowledge-graph-4Vejd`
> Dato: 2026-02-24

## Arkitektur

### Teknologivalg
- **Sigma.js v3** — WebGL-basert grafrendering (høy ytelse for 1400+ noder)
- **graphology** — In-memory grafstruktur
- **ForceAtlas2** — Force-directed layout (web worker)
- **Vanilla JS** — Ingen byggeverktøy nødvendig, CDN-laster biblioteker

### Datakonvertering: Hypergraf → Graf
Hypergrafen har N:M-relasjoner (én hyperkant → flere seksjoner/temaer/begreper).
Sigma.js støtter kun parvise kanter, så vi dekomponerer:

```
Hyperkant he:123 {document: "dok:X", sections: [A, B], themes: [T], concepts: [C]}
  → Kant: dok:X → A (type: tolker)
  → Kant: dok:X → B (type: utfyller)
  → Kant: dok:X → T (type: tema)
  → Kant: dok:X → C (type: begrep)
```

### Nodestrategi
| Nodetype | Farge | Størrelse | Posisjon |
|----------|-------|-----------|----------|
| law_section (PBL) | Blå (#3b82f6) | 6 | Klynge venstre |
| law_section (SAK10) | Grønn (#10b981) | 6 | Klynge topp-høyre |
| law_section (TEK17) | Oransje (#f59e0b) | 6 | Klynge bunn-høyre |
| document | Lilla (#8b5cf6) | 3 | Nær tilknyttede seksjoner |
| chapter | Indigo (#6366f1) | 10 | Sentrum av sine seksjoner |
| theme | Rosa (#ec4899) | 8 | Distribuert |
| concept | Teal (#14b8a6) | 5 | Distribuert |
| court_ruling | Rød (#ef4444) | 5 | Nær tilknyttede seksjoner |
| circular | Amber (#d97706) | 5 | Nær tilknyttede seksjoner |

### Interaktivitet
- [ ] Klikk node → vis detaljer i sidepanel
- [ ] Hover → highlight naboer, dim resten
- [ ] Søkefelt → finn paragrafer, dokumenter, temaer
- [ ] Filter per lov (PBL/SAK10/TEK17)
- [ ] Filter per nodetype
- [ ] Filter per relasjonstype
- [ ] Zoom/pan

## Implementeringsplan

- [x] Planlegg arkitektur
- [ ] Bygg HTML/CSS-skjelett med kontrollpanel
- [ ] Last Sigma.js + graphology fra CDN
- [ ] Konverter hypergraph.json → graphology-graf
- [ ] Implementer ForceAtlas2 layout
- [ ] Legg til node hover/klikk-interaksjon
- [ ] Legg til sidepanel med nodedetaljer
- [ ] Legg til søk og filtrering
- [ ] Test med fullstendig datasett
- [ ] Commit og push
