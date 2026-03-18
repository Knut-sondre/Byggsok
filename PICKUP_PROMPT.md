# Pickup-prompt: Sesjon 28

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

## GJENSTÅENDE OPPGAVER

### Dokumentklassifisering til bokstaver
De fleste mapping-filer har alle docs mappet til `[gen]`. Prioritert:
1. SAK10 §4-3 (18 docs, alle gen) — Unntak fra krav, høy brukerverdi
2. SAK10 §8-1 (52 docs, alle gen) — Ferdigattest
3. SAK10 §5-4 (32 docs, alle gen) — Søknadsdokumentasjon
4. TEK17 §1-2 (55 docs, alle gen) — Virkeområde
5. TEK17 §7-2/§7-3 (47 docs, alle gen) — Sikkerhetsklasser

Totalt 204 dokumenter som trenger LLM-reklassifisering.

### Andre rettskilder

### Prop. 115 L (2024-2025) — 48 endrede PBL-paragrafer
Nyeste lovendring (vedtatt juni 2025). Helt fraværende.

### KDD Lovkommentar plandelen — ~150 §§
Gratis kommentarutgave. Blokkert av proxy i cloud-miljø.

### Nye KDD-uttalelser 2024-2025 — est. 30-60 stk
### Nye Sivilombudet 2024-2025 — est. 20-40 stk

---

### Metadata-berikelse — AVKLART (sesjon 27)
Analyse viste at feltene summary, concepts, topics, law_sections,
llm_enriched, enrichment_version og last_verified IKKE påvirker søk.
Hypergrafen bruker `related` (ikke `law_sections`) for kobling, og
regex-deteksjon fanger themes/concepts fra body-tekst. Feltene ble
fjernet fra alle 200 veiledningsfiler. Minimal frontmatter-standard:
id, type, title, short_title, source_url, source_name, date, status, related.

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
```
