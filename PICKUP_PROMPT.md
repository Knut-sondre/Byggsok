# Pickup-prompt: Sesjon 31 - Nye rettskilder lastet opp, tagging gjenstår

Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

```
Vi jobber med Byggsok - en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 15-31)

### DiBK-veiledninger integrert (sesjon 15-17)
200 DiBK-veiledningsfiler (101 SAK10 + 99 TEK17) integrert som
guidance-noder i hypergrafen. 925 kryssreferanse-kanter.
classify_source_priority() avgjør når forskrift er primærkilde.

### SAK10 §4-1 bokstav-splitting (sesjon 18)
- Forskriften splittet i 7 bokstav-subseksjoner (a-f + gen)
- 80 dokumenter klassifisert til bokstav via mapping-fil
- Veiledningen splittet i 21 per-bokstav dokumentnoder
- Guidance-injeksjon i resolve_question_broad()

### Generalisert splitting for 24+ paragrafer (sesjon 19-25)
- Generalisert _BOKSTAV_CONFIGS-system i build_hypergraph.py
- 24 bokstav-mapping-filer (14 SAK10, 9 TEK17, 1 PBL)
- ~50 parent_id-entries i _BOKSTAV_CONFIGS
- 299 av 491 DiBK guidance-noder splittet (61%)

### §13-5 konsolidert + Fase 4-6 splitting ferdig (sesjon 23-26)
172 veiledningsnoder -> 22 noder. 38 paragrafer splittet totalt.
42 utflatede tabeller konvertert til markdown pipe-format.

### Metadata-berikelse veiledning - AVKLART (sesjon 26-27)
Analyse viste at ekstra frontmatter-felt (summary, concepts, topics,
law_sections, llm_enriched) IKKE påvirker søkekvalitet for veiledning.
Hypergrafen bruker `related` for kobling, og regex-deteksjon fanger
themes/concepts fra body-tekst. Feltene ble fjernet fra 200 veiledningsfiler.
Minimal standard: id, type, title, short_title, source_url, source_name,
date, status, related.

### Metadata-berikelse Fase 2B+2C (sesjon 28)
83 filer beriket med `law_sections`, `concepts`, datofikser:
- **54 rettspraksis**: `related` -> `law_sections` (ratio decidendi §§),
  `concepts` ekstrahert fra conclusions/body, 13 year-only datoer fikset
- **8 forarbeider**: §-refs -> `law_sections`, dok-refs i `related`,
  `concepts` lagt til
- **21 rundskriv**: §-refs -> `law_sections`, `concepts` lagt til
- **Bugfix**: build_hypergraph.py leser nå `law_sections` + `related`
  for rettspraksis/forarbeider/rundskriv (linje 1225-1228)
- Script: `scripts/enrich_metadata_2bc.py`

**NB:** For rettspraksis/forarbeider/rundskriv er `law_sections`-splitting
reelt nyttig - i motsetning til veiledning. Bugfixen i build_hypergraph.py
sikrer at feltet faktisk brukes for grafkobling.

### Dokumentklassifisering av 87 gen->bokstav (sesjon 29)
- 87 docs reklassifisert fra [gen] til spesifikke bokstaver i 6 target-filer
- classify_gen_to_bokstav.py med tiered keywords (strong/normal/weak)
- Manuell verifisering av edge cases (hr-2022-234-a, DiBK-veiledninger)
- Eckhoff 3.52->3.46 (forventet presisjon-vs-bredde trade-off)

### Veiledningsfiler restrukturert - FERDIG (sesjon 30)
Alle 234 DiBK-veiledningsenheter (101 SAK10 + 133 TEK17) splittet og
reformatert med ny filstruktur. Verifisert mot hypergraph.json.

**SAK10:** 22 undermapper (236 sub-filer) + 79 enkeltfiler = 315 md-filer
**TEK17:** 16 undermapper (148 sub-filer) + 117 enkeltfiler = 265 md-filer
**Totalt:** 580 md-filer, alle verifisert mot 546 hypergraf-noder

#### Nytt filformat: _meta.yaml + rene innholdsfiler

Full per-fil frontmatter (295 tegn, 13 linjer) ga absurd overhead - 12%
av nodene hadde frontmatter lengre enn innhold. Løsning:

**Splittede paragrafer (undermapper):**
```
sak10-4-1/
├── _meta.yaml     <- felles metadata (6 linjer)
├── intro.md       <- rent innhold, ingen frontmatter
├── a.md
├── b.md
├── ledd2-4.md     <- sammenslått ledd2+3+4
└── ...
```

_meta.yaml:
```yaml
id_prefix: dibk-veil-sak10-4-1
parent: sak10-4-1
source_url: https://www.dibk.no/regelverk/sak/2/4/4-1
source_name: DiBK
date: '2026-03-18'
status: gjeldende
```

Sub-fil (a.md) - rent innhold:
```markdown
## Bestemmelse

> a. Frittliggende bygning på bebygd eiendom som ikke skal brukes til
> beboelse, og som verken har et samlet bruksareal (BRA) eller bebygd
> areal (BYA) på over 50 m². [...]

## Veiledning

Bestemmelsen gjelder unntak fra søknad for frittliggende bygning. [...]
```

ID-konvensjon: `id_prefix` + `-` + filnavn uten `.md`.
Altså `a.md` -> `dibk-veil-sak10-4-1-a`.

**Usplittede paragrafer (enkeltfiler):** Beholder inline frontmatter:
```markdown
---
id: dibk-veil-sak10-1-1
parent: sak10-1-1
source_url: 'https://www.dibk.no/regelverk/sak/2/1/1-1'
source_name: DiBK
date: '2026-03-18'
status: gjeldende
---

## Veiledning

[innhold]
```

#### Hypergraf-spesifikke tilpasninger

Hypergrafen er fasit for noder og nøkler. Splitting-scriptet håndterer:

| Paragraf | Tilpasning |
|----------|-----------|
| §4-1 | ledd2+3+4 sammenslått til `ledd2-4.md`. Bokstav e/f bruker `e1`-`e5`, `f1`-`f10` (uten bindestrek) |
| §10-1 | Bokstav a-d har flate nøkler (`a.md`), ikke `ledd1-a.md` |
| §11-1 | "Ledd2 andre punktum" foldet inn i `ledd2.md`. "Bestemmelsen" foldet inn i `ledd3.md` |
| §12-2 | m og n har flate nøkler (`m.md`, `n.md`), ikke `ledd1-m.md` |
| §13-5 | 48 markører -> 22 noder: `intro`, `a`-`r` (fagområder), `soker`, `utforende`, `kontrollerende`. Bokstav s-t foldet inn i `utforende.md` |
| §11-3 | "Andre og tredje ledd" -> `ledd2-3.md` |

#### Filer produsert (ligger i Cowork-mappen, skal kopieres inn)

Splittede filer ligger i:
- `Claude AI/Claude code - Hypergraf lover/dibk-sak10-v6/` (SAK10)
- `Claude AI/Claude code - Hypergraf lover/dibk-tek17/` (TEK17)

Disse skal erstatte `data/veileder/sak10/` og `data/veileder/tek17/`
i repoet. `data/incoming/` beholdes uendret som master-kilde.

### NYE RETTSKILDER lastet opp til GitHub (sesjon 31)

To nye rettskilder er lastet opp til `data/incoming/` på GitHub:

#### 1. KDD Lovkommentar til plandelen (kap 1-15 + 19)
- **Sti:** `data/incoming/kommentar-plandelen/`
- **Innhold:** 106 filer - 16 kapittel-undermapper + _index.yaml
- **Dekker:** PBL §§ 1-1 til 15-3 + §§ 19-1 til 19-4 (95 paragrafer)
- **Kilde:** KDD lovkommentar H-2522-B (2022)
- **Filstruktur:**
  ```
  kommentar-plandelen/
  ├── _index.yaml              <- komplett index med sections/split_files
  ├── kap-01-fellesbestemmelser/
  │   ├── innledning.md
  │   ├── §1-01-lovens-formaal.md
  │   ├── §1-02-lovens-virkeomraade.md
  │   └── ...
  ├── kap-11-kommuneplan/      <- 18 §§
  ├── kap-12-reguleringsplan/  <- 17 §§
  └── ...
  ```
- **Index (`_index.yaml`):** Inneholder per kapittel: pbl_chapter,
  title, sections-array, filnavn, split_dir, og split_files med
  section-nummer og tittel for hver fil
- **MANGLER:** Ingen frontmatter/tagging i selve md-filene.
  Filene er ren tekst uten `law_sections`, `related`, `concepts`
  eller andre metadata-felt. Bare _index.yaml har strukturert info.

#### 2. Prop. 115 L (2024-2025)
- **Sti:** `data/incoming/prop-115-l-2024-2025.md` (full fil, allerede på GitHub)
- **Status:** Full fil HAR frontmatter med `summary`, `law_sections` (48 §§),
  `document_type`, `parliament_session` etc. Denne er allerede tagget.
- **Sammendrag (fra frontmatter):** Proposisjonen innfører nye virkemidler
  for fortetting og transformasjon, grunneierfinansiering av infrastruktur
  (nytt kap 12 A), ny hensynssone § 11-8 a, matrikkelomforming,
  reviderte utbyggingsavtaler §§ 17-1 til 17-7, ny § 16-5 a om
  grunneiers ekspropriasjonsrett. Vedtatt 16. juni 2025, i kraft 1. juli 2025.
- **law_sections dekker:** pbl-1-3, 4-2, 6-4, 11-8, 11-8a, 11-9, 11-10,
  12-1, 12-7, 12-14, 12A-1 til 12A-13, 16-2, 16-5a, 17-1 til 17-7,
  18-1, 18-13, 19-1, 19-2, 20-1, 20-4, 20-5, + matrikkellova §§
- **Splittede filer:** Finnes lokalt i Cowork under
  `Claude AI/Claude code - Hypergraf lover/prop-115-l/`
  (12 kapittel-filer + _index.yaml), men er IKKE lastet opp til GitHub ennå
- **NB: Sammendraget og taggingen bør kontrolleres nærmere** - verifiser
  at law_sections er komplett og at sammendraget er presist. Proposisjonen
  er stor og kompleks, og det kan mangle §-referanser.

---

## GJENSTÅENDE OPPGAVER

### PRIORITET 1: Tagging av nye rettskilder

**Status:** Ikke startet
**Kontekst:** Både lovkommentar-plandelen og Prop. 115 L er lastet opp
som rene tekstfiler uten metadata. For at hypergrafen skal koble dem
til riktige paragrafer trenger de frontmatter.

#### 1A. Tagging av lovkommentar-plandelen (106 filer)

Hver paragraf-fil trenger frontmatter med:
```yaml
---
id: kdd-lovkommentar-{section}     # f.eks. kdd-lovkommentar-12-1
type: lovkommentar
title: "Kommentar til § {X-Y}"
source: lovkommentar-plandelen-2022
law_sections: ["{X-Y}"]            # paragrafnummeret filen dekker
related: []                         # kryssreferanser til andre §§ nevnt i teksten
concepts: []                        # sentrale juridiske begreper
date: "2022"
---
```

**Viktige valg:**
- `law_sections` kan utledes direkte fra _index.yaml (section-feltet)
- `related` krever parsing av teksten for §-referanser til andre paragrafer
- `concepts` krever innholdsanalyse
- Innledningsfiler (innledning.md) kan tagges med hele kapittelet
- Usplittede filer (kap-07, kap-10, kap-13) dekker flere §§

**Foreslått tilnærming:**
1. Script som leser _index.yaml og genererer basis-frontmatter (id, type,
   law_sections) for alle 106 filer
2. Regex-basert ekstraksjon av §-referanser i teksten -> `related`
3. Eventuelt LLM-berikelse for `concepts` (kan vente)

#### 1B. Kontrollere tagging av Prop. 115 L

Den fulle filen (`data/incoming/prop-115-l-2024-2025.md`) har allerede
frontmatter med `summary` og `law_sections` (48 §§). Men dette bør
kontrolleres nærmere:

**Kontrollpunkter:**
1. Verifiser at `law_sections` er komplett - proposisjonen er stor og
   det kan mangle §-referanser, spesielt for nye §§ (kap 12 A)
2. Sjekk at sammendraget er presist og ikke misrepresenterer innholdet
3. Vurder om splittede kap-filer også skal lastes opp til GitHub
   (gir per-kapittel granularitet i hypergrafen)
4. Eventuelt legg til `concepts` og `related` for bedre søkbarhet

### PRIORITET 2: Oppdater build_hypergraph.py for ny filstruktur

**Status:** Ikke startet
**Kontekst:** Veiledningsfilene er splittet (sesjon 30). Nå må
build_hypergraph.py oppdateres til å lese det nye formatet.

#### Hva må endres

1. **Kopier splittede filer inn i repoet:**
   - Erstatt `data/veileder/sak10/` med innholdet fra Cowork-output
   - Erstatt `data/veileder/tek17/` med innholdet fra Cowork-output
   - Behold `data/incoming/` uendret (master-kilde)

2. **Oppdater `build_hypergraph.py` - les fra undermapper:**
   - For splittede paragrafer: Les `_meta.yaml` for metadata, deretter
     en `.md`-fil per sub-node
   - ID utledes fra `id_prefix` + `-` + filnavn: `a.md` -> `{id_prefix}-a`
   - `content_path` peker til spesifikk fil
   - For usplittede: Les inline frontmatter som før
   - **Fjern `split_veiledning_41()`**, `split_veiledning_generalized()`
     og annen veilednings-parsing-logikk - filstrukturen ER splittingen
   - **Fjern `_VEILEDNING_SPLIT_CONFIGS`** - erstattes av filsystemet

3. **Oppdater `classifier.py`:**
   - `_load_guidance_text()` leser direkte fra riktig fil
   - Kan bruke `## Bestemmelse` / `## Veiledning` for å separere

4. **Legg til ny loader for lovkommentar-plandelen:**
   - Les `_index.yaml` for struktur
   - Les individuelle §-filer med frontmatter
   - Opprett `lovkommentar`-noder i hypergrafen
   - Koble til PBL-§§ via `law_sections`

5. **Legg til ny loader for Prop. 115 L:**
   - Les `_index.yaml` for kapittelstruktur
   - Opprett `preparatory_work`-noder
   - Koble til PBL-§§ via `law_sections`

6. **Verifiser:**
   - Rebuild hypergraf -> sammenlign node-IDer og text_snippets
   - Kjør benchmark -> ingen regresjon
   - Sjekk at `read_section_texts(include_guidance=True)` fungerer
   - Sjekk at lovkommentar-noder dukker opp for plandel-§§

### PRIORITET 3: Dokumentklassifisering til bokstaver

Delvis ferdig (sesjon 29). 87 av 204 docs reklassifisert.
Gjenstår: 501 gen-docs i 39 mapping-filer.

### PRIORITET 4: Hyperkanter for sub-noder

Sub-noder er kun i paragraph_index, ikke i hyperedges.

### PRIORITET 5: Andre rettskilder

- Nye KDD-uttalelser 2024-2025 - est. 30-60 stk
- Nye Sivilombudet 2024-2025 - est. 20-40 stk

---

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| scripts/build_hypergraph.py | _BOKSTAV_CONFIGS + generalisert splitting (MÅ OPPDATERES) |
| scripts/enrich_metadata_2bc.py | Metadata-berikelse for rettspraksis/forarbeider/rundskriv |
| byggsok/hypergraph_query.py | Guidance-injeksjon (generalisert) |
| byggsok/classifier.py | _load_guidance_text() + read_section_texts() (MÅ OPPDATERES) |
| data/FRONTMATTER_TEMPLATES.md | Frontmatter-standard for alle dokumenttyper |
| data/incoming/dibk-sak10/ | 101 rå veiledningsfiler (MASTER) |
| data/incoming/dibk-tek17/ | 133 rå veiledningsfiler (MASTER) |
| data/incoming/kommentar-plandelen/ | 106 KDD lovkommentar-filer (NY, UTAGGET) |
| data/incoming/prop-115-l-2024-2025.md | Prop. 115 L full fil (TAGGET, bør kontrolleres) |
| data/veileder/sak10/ | SAK10 veiledning (SKAL ERSTATTES med ny struktur) |
| data/veileder/tek17/ | TEK17 veiledning (SKAL ERSTATTES med ny struktur) |
| data/*_bokstav_mapping.yaml | 18 mapping-filer for dok->bokstav |
| data/lovdata_cache/ | Forskriftstekst med bokstav-struktur |

## Nåværende nøkkeltall
- Noder: 2343, Hyperkanter: 1477, Paragraph index: 780
- Guidance-noder: 546 (315 SAK10 + 231 TEK17), alle med 1:1 fil-mapping
- Eckhoff snittdybde: 3.46
- §§ med >=3 kildetyper: 65.4%
- §§ med 6 kildetyper: 51, med 7 kildetyper: 19
- Bokstav-mapping: 329 spesifikke, 501 gen (39 filer)

### Forventet effekt av nye rettskilder
- Lovkommentar plandelen: +95 paragrafer med ny kildetype (lovkommentar),
  dekker PBL kap 1-15 + 19. Gir ny Eckhoff-kildetype for plandelen
  som i dag nesten bare har lovtekst og forskrift
- Prop. 115 L: +1 forarbeid med koblinger til endrede §§. Viktig
  for kap 11, 12, 19 (kommuneplan, reguleringsplan, dispensasjon)

## Lessons learned (sesjon 15-31)

1. Veiledning kan måtte splittes per bokstav for §§ med bokstav-struktur
2. Graf-traversering > keyword-matching for å finne guidance
3. Guidance-injeksjon løser leveranse (etter gap-cutoff)
4. Sub-node expansion kan være nødvendig for graf-traversering
5. Dekningsgap først, splitting etterpå - fyll hull før splitting
6. For granulær splitting gir støy - Hold ~5-30 noder per §
7. Dokumentklassifisering er like viktig som splitting
8. Konteksttap-terskel: ~10k tegn - Prioriter splitting av de største
9. build_hypergraph.py må lese BÅDE `law_sections` og `related`
10. Metadata-felt for veiledning påvirker ikke søk - men for rettspraksis/forarbeider/rundskriv er `law_sections` reelt nyttig
11. Incoming er master-kilden - `data/incoming/` har den komplette rå-kilden
12. Kildefiler bør matche hypergrafens granularitet
13. _meta.yaml > per-fil frontmatter for sub-noder
14. _index.yaml er verdifull for nye kilder - Gir strukturert mapping mellom filer og paragrafer uten å kreve frontmatter i hver fil. Kan brukes av build_hypergraph.py som alternativ til per-fil frontmatter.
```
