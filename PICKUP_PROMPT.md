# Pickup-prompt: Sesjon 23 — Veiledning-splitting fase 2

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 15-22)

### DiBK-veiledninger integrert (sesjon 15-17)
200 DiBK-veiledningsfiler (101 SAK10 + 99 TEK17) integrert som
guidance-noder i hypergrafen. 925 kryssreferanse-kanter.
classify_source_priority() avgjør når forskrift er primærkilde.

### SAK10 §4-1 bokstav-splitting (sesjon 18)
- Forskriften splittet i 7 bokstav-subseksjoner (a–f + gen)
- 80 dokumenter klassifisert til bokstav via mapping-fil
- Veiledningen splittet i 21 per-bokstav dokumentnoder
- Guidance-injeksjon i resolve_question_broad()

### Generalisert splitting for 18 paragrafer (sesjon 19-22)
- Generalisert _BOKSTAV_CONFIGS-system i build_hypergraph.py
- 178 sub-noder opprettet (PBL 1, SAK10 9, TEK17 8 paragrafer)
- 395 veiledning-noder splittet fra 17 veiledningsfiler
- Mapping-filer opprettet for alle 18 paragrafer
- Benchmark: Broad 72%, Ranked 73%, Eckhoff 3.49

### Nåværende nøkkeltall
- Noder: 2243, Hyperkanter: 1513, Paragraph index: 623
- Guidance-noder: 395 splittet + 182 usplittet = ~577
- Eckhoff snittdybde: 3.49
- §§ med ≥3 kildetyper: 66.1%
- Benchmark: Broad 72%, Ranked 73%

### Gjenstående problemer fra verifisering (sesjon 22)
1. **§13-5 har 172 veiledningsnoder** — for granulært (per fagområde ×
   tiltaksklasse). Bør konsolideres til ~20 noder (per fagområde).
2. **TEK17 sub-noder mangler dokumentklassifisering** — 121 av 169
   sub-noder har kun veiledning, ingen reelle dokumenter.
3. **SAK10 utenom §4-1 har mye `[gen]`** — De fleste dokumenter er
   mappet til `gen` istedenfor spesifikke bokstaver.
4. **0 hyperkanter refererer sub-noder** — Koblinger kun via
   paragraph_index, ikke via edges. Sub-noder usynlige for graftraversering.
5. **72 veiledningsfiler >5k tegn er ikke splittet** — 47% av innholdet
   i disse filene er utilgjengelig pga. trunkering (se analyse under).

---

## OPPGAVE 1A (GJENSTÅENDE): Fikse eksisterende splitting

### §13-5: Konsolider fra 172 → ~20 noder
172 veiledningsnoder (per fagområde × tiltaksklasse) er for granulært.
Mange noder er 77-150 tegn. Konsolider til ~20 noder per fagområde.

### Dokumentklassifisering til bokstaver
De fleste mapping-filer har alle docs mappet til `[gen]`. Prioritert:
1. SAK10 §4-3 (14 docs, alle gen) — Unntak fra krav, høy brukerverdi
2. SAK10 §8-1 (54 docs, mest gen) — Ferdigattest
3. SAK10 §5-4 (15 docs, mest gen) — Søknadsdokumentasjon
4. TEK17 §1-2 (13 docs, alle gen) — Virkeområde
5. TEK17 §7-2/§7-3 (23 docs, alle gen) — Sikkerhetsklasser

### Hyperkanter for sub-noder
Sub-noder er kun i paragraph_index, ikke i hyperedges.
Graftraversering finner dem ikke. Vurder om edges trengs.

---

## OPPGAVE 1B: Veiledning-splitting for ytterligere paragrafer

### Kontekstbudsjett-analyse
Veiledning leveres til LLM via to kanaler:
- `read_section_texts()`: maks 5000 tegn/§ (forskrift-primær)
- `resolve_question_broad()` Tier 1: maks 8000 tegn full_content

Filer >10k tegn mister >50% av innholdet. Splitting løser dette
ved å gi hver sub-node sin egen 3-8k snippet.

72 veiledningsfiler >5k er ikke splittet. Totalt 360k av 676k tegn
tilgjengelig (53%). De 25 filene >10k mister tilsammen 208k tegn.

### Prioritert kandidatliste (rangert etter impact = tapt innhold × doc-antall)

**Fase 4: Høy impact (>10k tegn OG >5 dokumenter)**

| # | § | Tegn | Docs | Tapt | Struktur | Tema |
|---|---|------|------|------|----------|------|
| 1 | sak10§7-1 | 12k | 18 | 7.2k | Bokstav a-f | Tidsfrister |
| 2 | sak10§2-1 | 15.7k | 14 | 10.7k | Headers+bokstav a-c | Bruksendring |
| 3 | sak10§3-1 | 10.6k | 11 | 5.6k | Bokstav a-e | Tiltak uten ansvar |
| 4 | sak10§4-2 | 15.3k | 9 | 10.3k | Bokstav a-c | Unntak midlertidige |
| 5 | sak10§14-2 | 12.6k | 6 | 7.6k | Bokstav a-d | Uavhengig kontroll |
| 6 | tek17§11-6 | 11.5k | 5 | 6.5k | Headers | Rømningsvei |

**Fase 5: Stor fil, få dokumenter (>15k tegn, 0-2 docs)**

| # | § | Tegn | Docs | Tapt | Struktur | Tema |
|---|---|------|------|------|----------|------|
| 7 | tek17§7-4 | 19.6k | 0 | 14.6k | Headers | Brannklasser |
| 8 | sak10§12-2 | 18.5k | 2 | 13.5k | Bokstav | Ansvarlig søker |
| 9 | sak10§6-4 | 17.1k | 2 | 12.1k | Headers | Nabovarsel |
| 10 | sak10§13-6 | 15.7k | 0 | 10.7k | Headers | Godkjenningsområder |

**Fase 6: Middels impact (8-12k, moderat docs)**

| # | § | Tegn | Docs | Tapt | Tema |
|---|---|------|------|------|------|
| 11 | tek17§2-2 | 10.4k | 16 | 5.4k | Dokumentasjon |
| 12 | sak10§6-3 | 9.0k | 16 | 4.0k | Plassering |
| 13 | sak10§3-2 | 8.6k | 12 | 3.6k | Driftsbygning landbruk |
| 14 | sak10§19-3 | 8.3k | 10 | 3.3k | Bevaringsverdige bygg |
| 15 | sak10§11-3 | 8.9k | 4 | 3.9k | Tiltaksklasse 2 |
| 16 | sak10§7-2 | 11.8k | 3 | 6.8k | Beregning av frister |
| 17 | tek17§11-13 | 13.9k | 0 | 8.9k | Brannskille |
| 18 | tek17§11-9 | 13.0k | 0 | 8.0k | Rømning |
| 19 | tek17§11-14 | 12.3k | 0 | 7.3k | Overflater og kledning |
| 20 | tek17§15-8 | 12.7k | 1 | 7.7k | Strøm/installasjoner |

**Spesialtilfelle: tek17§5-4 (9k, 58 docs)**
Bare 9k tegn men 58 tilknyttede dokumenter — viktigste § for grad
av utnytting (BRA/BYA). 14 headers gir presisjon for BRA vs BYA
vs måleverdig areal. Bør splittes pga. svært høy brukerverdi.

### Anbefalt terskel
- **>10k tegn + >5 docs**: Alltid splitte (fase 4, 6 stk)
- **>15k tegn**: Splitte uansett docs (fase 5, 4 stk)
- **8-10k + mange docs**: Case-by-case (tek17§5-4, tek17§2-2, etc.)
- **<8k**: Ikke verdt kompleksiteten — trunkering <40%

### Totalt etter alle faser
- Allerede splittet: 18 paragrafer (395 veiledningsnoder)
- Fase 4-5: +10 paragrafer
- Fase 6: +10 paragrafer (valgfritt)
- **Mål: ~28-38 paragrafer splittet = full dekning av filer >10k**

---

## OPPGAVE 1C (MEDIUM): Fiks gjenværende utflatede tabeller

### Bakgrunn
I sesjon 23-24 ble utflatede tabeller konvertert til markdown pipe-format.
Grundig regex-søk i sesjon 24 identifiserte alle gjenstående tilfeller.
`dibk-TEK17-kontrollsjekk/` verifisert identisk med `dibk-tek17/` og slettet.

### Hva som er fikset
- 15 filer i `data/veileder/tek17/` (sesjon 23): §§ 7-2, 7-3, 9-1,
  11-2, 11-3, 11-4, 11-6, 11-7, 11-8, 11-9, 11-12, 11-13, 16-1, 16-2, 17-1
- 4 høy-prioritet filer (sesjon 24):
  - `data/veileder/tek17/tek17-1-2.md` — 2 tabeller
  - `data/veileder/sak10/sak10-11-3.md` — kvalifikasjonskrav-tabell
  - `data/forskrift/tek17/kap14-energi.md` — 3 tabeller (energirammer + minimumsnivå)
  - `data/forskrift/tek17/kap17-klima-livsloep.md` — bygningsdeler-tabell

### Gjenstående: 23 filer i `data/incoming/dibk-tek17/`
Rådata-filer med utflatede tabeller. Største først:

| Fil | Tabeller | Linjer |
|-----|----------|--------|
| tek17-11-8.md | 4 (branncellebegrensning) | ~740 |
| tek17-11-9.md | 2 (overflater/kledning) | ~330 |
| tek17-11-12.md | 1 (brannalarmkategori) | ~330 |
| tek17-11-2.md | 2 (risikoklasser) | ~315 |
| tek17-7-3.md | 3 (sikkerhetsklasser) | ~320 |
| tek17-11-13.md | 3 (fluktveislengde, trapperom, persontall) | ~270 |
| tek17-11-7.md | 2 (brannseksjon, brannmotstand) | ~190 |
| tek17-1-2.md | 2 (forskriftens anvendelse) | ~185 |
| tek17-11-4.md | 1 (bærende bygningsdeler) | ~170 |
| tek17-11-6.md | 1 (brannvegg) | ~170 |
| tek17-12-17.md | 2 (sikkerhetsnivå) | ~160 |
| tek17-11-3.md | 2 (brannklasser) | ~155 |
| tek17-14-2.md | 2 (energiramme, energitiltak) | ~120 |
| tek17-13-3.md | 2 (personbelastning, avtrekk) | ~110 |
| tek17-16-1.md | 2 (ettersyn heis/rulletrapp) | ~95 |
| tek17-9-1.md | 1 (miljøbelastninger) | ~85 |
| tek17-13-2.md | 1 (avtrekksvolum) | ~82 |
| tek17-14-5.md | 1 (energitiltak laftet) | ~80 |
| tek17-16-2.md | 1 (kvalifikasjonskrav) | ~70 |
| tek17-14-3.md | 1 (minimumsnivå) | ~65 |
| tek17-13-4.md | 1 (operativ temperatur) | ~60 |
| tek17-7-2.md | 1 (sikkerhetsklasser flom) | ~55 |
| tek17-17-1.md | 1 (bygningsdeler) | ~40 |

**Prioritet**: Lav — dette er rådata i incoming/, ikke brukt direkte
av systemet. Fiks kun hvis incoming-filene skal struktureres videre.

---

## OPPGAVE 2: Strukturer alle forskriftsfiler med metadata

### Bakgrunn
Etter at veiledningsfilene er komplett og splitting av
lange filer er gjort, bør forskriftsfiler i
`data/incoming/dibk-sak10/` og `data/incoming/dibk-tek17/` struktureres
med rik metadata for optimal matching mot brukerspørsmål.

### Metadata per fil
Hver fil skal ha YAML-frontmatter med minimum:
temaord (5-10), konsepter (3-8), relaterte_paragrafer, brukerscenarier (2-3).

### Prioritering
1. TEK17 kap. 12-15 (nylig lagt til, mangler metadata)
2. SAK10 kap. 4 (søknadsplikt — høyest brukertrafikk)
3. SAK10 kap. 5, 8 (søknad, ferdigattest)
4. Resten av SAK10 og TEK17

---

## OPPGAVE 3 (BAKGRUNN): Andre rettskilder

### Prop. 115 L (2024-2025) — 48 endrede PBL-paragrafer
Nyeste lovendring (vedtatt juni 2025). Helt fraværende.

### KDD Lovkommentar plandelen — ~150 §§
Gratis kommentarutgave. Blokkert av proxy i cloud-miljø.

### Nye KDD-uttalelser 2024-2025 — est. 30-60 stk
### Nye Sivilombudet 2024-2025 — est. 20-40 stk

---

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| scripts/build_hypergraph.py | _BOKSTAV_CONFIGS + generalisert splitting |
| byggsok/hypergraph_query.py | Guidance-injeksjon (generalisert) |
| byggsok/classifier.py | _load_guidance_text() + read_section_texts() |
| data/veileder/sak10/ | 101 veiledningsfiler |
| data/veileder/tek17/ | 133 veiledningsfiler (komplett) |
| data/*_bokstav_mapping.yaml | 18 mapping-filer for dok→bokstav |
| data/lovdata_cache/ | Forskriftstekst med bokstav-struktur |
| tasks/plan-sak10-breakdown.md | Detaljert plan for splitting |

## Lessons learned (sesjon 15-22)

1. **Veiledning MÅ splittes per bokstav** for §§ med bokstav-struktur
2. **Graf-traversering > keyword-matching** for å finne guidance
3. **Guidance-injeksjon** løser leveranse (etter gap-cutoff)
4. **Sub-node expansion** nødvendig for graf-traversering
5. **Sjekk veiledningsfilen, ikke forskriftsteksten** for struktur
6. **Dekningsgap først, splitting etterpå** — fyll hull før splitting
7. **For granulær splitting gir støy** — §13-5 med 172 noder er
   eksempel. Hold granularitet på ~5-30 noder per §.
8. **Dokumentklassifisering er like viktig som splitting** — Sub-noder
   uten docs er tomme skall. Klassifiser docs til bokstaver etter splitting.
9. **Konteksttap-terskel: ~10k tegn** — Under 10k mister <50%, over
   10k mister >50%. Prioriter splitting av de største filene.
```
