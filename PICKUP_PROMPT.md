# Pickup-prompt: Sesjon 28 — Metadata-berikelse fase 2B+2C ferdig

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 15-28)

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

### §13-5 konsolidert + Fase 4-6 splitting ferdig (sesjon 23-26) ✅
172 veiledningsnoder → 22 noder. 38 paragrafer splittet totalt.
42 utflatede tabeller konvertert til markdown pipe-format.

### Metadata-berikelse veiledning — AVKLART (sesjon 26-27)
Analyse viste at ekstra frontmatter-felt (summary, concepts, topics,
law_sections, llm_enriched) IKKE påvirker søkekvalitet for veiledning.
Hypergrafen bruker `related` for kobling, og regex-deteksjon fanger
themes/concepts fra body-tekst. Feltene ble fjernet fra 200 veiledningsfiler.
Minimal standard: id, type, title, short_title, source_url, source_name,
date, status, related.

### Metadata-berikelse Fase 2B+2C (sesjon 28) ✅
83 filer beriket med `law_sections`, `concepts`, datofikser:
- **54 rettspraksis**: `related` → `law_sections` (ratio decidendi §§),
  `concepts` ekstrahert fra conclusions/body, 13 year-only datoer fikset
- **8 forarbeider**: §-refs → `law_sections`, dok-refs i `related`,
  `concepts` lagt til
- **21 rundskriv**: §-refs → `law_sections`, `concepts` lagt til
- **Bugfix**: build_hypergraph.py leser nå `law_sections` + `related`
  for rettspraksis/forarbeider/rundskriv (linje 1225-1228)
- Script: `scripts/enrich_metadata_2bc.py`

**NB:** For rettspraksis/forarbeider/rundskriv er `law_sections`-splitting
reelt nyttig — i motsetning til veiledning. Bugfixen i build_hypergraph.py
sikrer at feltet faktisk brukes for grafkobling.

### Nåværende nøkkeltall
- Noder: 2343, Hyperkanter: 1477, Paragraph index: 780
- Guidance-noder: 356 splittet + 190 usplittet = 546
- Eckhoff snittdybde: 3.46
- §§ med ≥3 kildetyper: 65.4%
- §§ med 6 kildetyper: 51, med 7 kildetyper: 19

### Gjenstående problemer
1. **TEK17 sub-noder mangler dokumentklassifisering** — 121 av 169
   sub-noder har kun veiledning, ingen reelle dokumenter.
2. **SAK10 utenom §4-1 har mye `[gen]`** — De fleste dokumenter er
   mappet til `gen` istedenfor spesifikke bokstaver.
3. **0 hyperkanter refererer sub-noder** — Koblinger kun via
   paragraph_index, ikke via edges.

---

## GJENSTÅENDE OPPGAVER

### Dokumentklassifisering til bokstaver
De fleste mapping-filer har alle docs mappet til `[gen]`. Prioritert:
1. SAK10 §4-3 (18 docs, alle gen) — Unntak fra krav
2. SAK10 §8-1 (52 docs, alle gen) — Ferdigattest
3. SAK10 §5-4 (32 docs, alle gen) — Søknadsdokumentasjon
4. TEK17 §1-2 (55 docs, alle gen) — Virkeområde
5. TEK17 §7-2/§7-3 (47 docs, alle gen) — Sikkerhetsklasser

Totalt 204 dokumenter som trenger LLM-reklassifisering.

### Hyperkanter for sub-noder
Sub-noder er kun i paragraph_index, ikke i hyperedges.

### Andre rettskilder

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
| scripts/enrich_metadata_2bc.py | Metadata-berikelse for rettspraksis/forarbeider/rundskriv |
| byggsok/hypergraph_query.py | Guidance-injeksjon (generalisert) |
| byggsok/classifier.py | _load_guidance_text() + read_section_texts() |
| data/FRONTMATTER_TEMPLATES.md | Frontmatter-standard for alle dokumenttyper |
| data/veileder/sak10/ | 101 veiledningsfiler |
| data/veileder/tek17/ | 133 veiledningsfiler (komplett) |
| data/*_bokstav_mapping.yaml | 18 mapping-filer for dok→bokstav |
| data/lovdata_cache/ | Forskriftstekst med bokstav-struktur |

## Lessons learned (sesjon 15-28)

1. **Veiledning MÅ splittes per bokstav** for §§ med bokstav-struktur
2. **Graf-traversering > keyword-matching** for å finne guidance
3. **Guidance-injeksjon** løser leveranse (etter gap-cutoff)
4. **Sub-node expansion** nødvendig for graf-traversering
5. **Dekningsgap først, splitting etterpå** — fyll hull før splitting
6. **For granulær splitting gir støy** — Hold ~5-30 noder per §
7. **Dokumentklassifisering er like viktig som splitting**
8. **Konteksttap-terskel: ~10k tegn** — Prioriter splitting av de største
9. **build_hypergraph.py må lese BÅDE `law_sections` og `related`** —
   Fase 2B avdekket at process_data_tree() bare leste `related`,
   noe som ga Eckhoff-regresjon (3.46→3.15) til bugfixen ble lagt inn.
10. **Metadata-felt for veiledning påvirker ikke søk** — summary, concepts,
    topics i frontmatter brukes ikke av query engine. Bare `related` teller.
    Men for rettspraksis/forarbeider/rundskriv er `law_sections` reelt nyttig.
```
