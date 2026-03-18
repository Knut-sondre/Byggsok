# Pickup-prompt: Sesjon 27 — Metadata-berikelse

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 15-25)

### DiBK-veiledninger integrert (sesjon 15-17)
200 DiBK-veiledningsfiler (101 SAK10 + 99 TEK17) integrert som
guidance-noder i hypergrafen. 925 kryssreferanse-kanter.
classify_source_priority() avgjør når forskrift er primærkilde.

### SAK10 §4-1 bokstav-splitting (sesjon 18)
- Forskriften splittet i 7 bokstav-subseksjoner (a–f + gen)
- 80 dokumenter klassifisert til bokstav via mapping-fil
- Veiledningen splittet i 21 per-bokstav dokumentnoder
- Guidance-injeksjon i resolve_question_broad()

### Generalisert splitting for 24+ paragrafer (sesjon 19-25)
- Generalisert _BOKSTAV_CONFIGS-system i build_hypergraph.py
- 24 bokstav-mapping-filer (14 SAK10, 9 TEK17, 1 PBL)
- ~50 parent_id-entries i _BOKSTAV_CONFIGS
- 299 av 491 DiBK guidance-noder splittet (61%)
- Mapping-filer opprettet for alle konfigurerte paragrafer

### §13-5 konsolidert (sesjon 23) ✅
172 veiledningsnoder (per fagområde × tiltaksklasse) konsolidert
til 22 noder (13 fagområde + 9 ledd-intro). Commit 80f8fb7.

### Fase 4 splitting ferdig (sesjon 23-25) ✅
Alle 6 høy-impact paragrafer splittet med bokstav-configs:
sak10§7-1, §2-1, §3-1, §4-2, §14-2, tek17§11-6.

### Utflatede tabeller konvertert (sesjon 23-25) ✅
42 filer konvertert til markdown pipe-format.
dibk-TEK17-kontrollsjekk/ verifisert og slettet.

### Fase 5+6 splitting ferdig (sesjon 25-26) ✅
Fase 5: 4 store filer (>15k) splittet: tek17§7-4, sak10§12-2, sak10§6-4, sak10§13-6.
Fase 6: 11 middels filer (8-14k) splittet: tek17§2-2, sak10§6-3, sak10§3-2,
sak10§19-3, sak10§11-3, sak10§7-2, tek17§11-13, §11-9, §11-14, §15-8, §5-4.
Spesialtilfelle tek17§5-4 (58 docs) splittet med bokstav a-c.
Bugfix: _resolve_guidance_target() fikset for ledd-bokstav fallback.

### Nåværende nøkkeltall
- Noder: ~2343, Hyperkanter: ~1477, Paragraph index: ~780
- Guidance-noder: 356 splittet + 190 usplittet = 546
- Eckhoff snittdybde: 3.46
- §§ med ≥3 kildetyper: 65.4%

### Gjenstående problemer
1. ~~§13-5 har 172 veiledningsnoder~~ ✅ FERDIG (→22 noder)
2. **TEK17 sub-noder mangler dokumentklassifisering** — 121 av 169
   sub-noder har kun veiledning, ingen reelle dokumenter.
3. **SAK10 utenom §4-1 har mye `[gen]`** — De fleste dokumenter er
   mappet til `gen` istedenfor spesifikke bokstaver.
4. **0 hyperkanter refererer sub-noder** — Koblinger kun via
   paragraph_index, ikke via edges. Sub-noder usynlige for graftraversering.

---

## OPPGAVE 1A (DELVIS GJORT): Fikse eksisterende splitting

### §13-5: Konsolider fra 172 → ~20 noder ✅ FERDIG
Konsolidert til 22 noder (commit 80f8fb7).

### Dokumentklassifisering til bokstaver — GJENSTÅR
De fleste mapping-filer har alle docs mappet til `[gen]`. Prioritert:
1. SAK10 §4-3 (18 docs, alle gen) — Unntak fra krav, høy brukerverdi
2. SAK10 §8-1 (52 docs, alle gen) — Ferdigattest
3. SAK10 §5-4 (32 docs, alle gen) — Søknadsdokumentasjon
4. TEK17 §1-2 (55 docs, alle gen) — Virkeområde
5. TEK17 §7-2/§7-3 (47 docs, alle gen) — Sikkerhetsklasser

Totalt 204 dokumenter som trenger LLM-reklassifisering.

### Hyperkanter for sub-noder — GJENSTÅR
Sub-noder er kun i paragraph_index, ikke i hyperedges.
Graftraversering finner dem ikke. Vurder om edges trengs.

---

## OPPGAVE 1B (FERDIG): Veiledning-splitting

### Fase 4: Høy impact — ✅ FERDIG (6/6)
Alle splittet: sak10§7-1, §2-1, §3-1, §4-2, §14-2, tek17§11-6.

### Fase 5: Stor fil, få docs — ✅ FERDIG (4/4)

| # | § | Tegn | Docs | Tapt | Struktur | Tema |
|---|---|------|------|------|----------|------|
| 7 | tek17§7-4 | 19.6k | 0 | 14.6k | Ledd+bokstav | Fjellskred/flodbølge |
| 8 | sak10§12-2 | 18.5k | 2 | 13.5k | Bokstav a-n | Ansvarlig søker |
| 9 | sak10§6-4 | 17.1k | 2 | 12.1k | Bokstav a-i | Rammetillatelse |
| 10 | sak10§13-6 | 15.7k | 0 | 10.7k | Bokstav+ledd | Sentral godkjenning |

### Fase 6: Middels impact — ✅ FERDIG (11/11, sesjon 26)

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

**Spesialtilfelle: tek17§5-4 (9k, 58 docs) ✅ SPLITTET**
Splittet med bokstav a-c + ledd1/ledd2 sub-noder. 58 docs i mapping-fil.

### Status oppsummert
- Splittet: 38 paragrafer (356/546 guidance-noder = 65%)
- Fase 4: ✅ FERDIG (6/6)
- Fase 5: ✅ FERDIG (4/4)
- Fase 6: ✅ FERDIG (11/11, inkl. tek17§5-4 special case)
- **Mål: ~28-38 paragrafer splittet = ✅ OPPNÅDD**

---

## OPPGAVE 1C (FERDIG): Utflatede tabeller konvertert ✅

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
- **23 filer i `data/incoming/dibk-tek17/`** (sesjon 25): Alle 23
  gjenstående filer konvertert. 16 filer brukte veileder-body som
  referanse, 7 filer manuelt konvertert (tek17-12-17, tek17-14-2,
  tek17-14-3, tek17-14-5, tek17-13-2, tek17-13-3, tek17-13-4).
  Totalt 340 pipe-tabelllinjer på tvers av alle 23 filer.

---

## OPPGAVE 2: Metadata-berikelse for alle dokumenttyper

> **Standardfil:** `data/FRONTMATTER_TEMPLATES.md`
> **Status:** Oppstartet sesjon 26

### Metadata-hull identifisert (sesjon 26)
- Veiledning (200 filer): bare 6 av 15 felt utfylt — mangler summary, topics, concepts, law_sections m.fl.
- Rettspraksis (54): mangler `law_sections` (kun `related`), `concepts`, 13 datoer bare årstall
- Forarbeider (8): mangler `law_sections`, `concepts`
- Rundskriv (21): mangler `law_sections`, `concepts`
- KDD (368): mangler `concepts`, varierende datoformat
- Sivilombudet (259): best metadata, trenger review

### Prioritert rekkefølge
1. **Fase 2A:** Veiledning TEK17 + SAK10 (200 filer) — START HER
   - Legg til: `short_title`, `summary`, `topics`, `concepts`, `source_name`, `last_verified`, `status`, `law_sections`
   - Prioriter: SAK10 kap. 4 → kap. 5, 8 → TEK17 kap. 11-12 → resten
2. **Fase 2B:** Rettspraksis (54 filer) — splitt `related` → `law_sections` + `related`
3. **Fase 2C:** Forarbeider + Rundskriv (29 filer)
4. **Fase 2D:** KDD + Sivilombudet (627 filer)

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
