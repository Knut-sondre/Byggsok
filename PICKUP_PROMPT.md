# Pickup-prompt: Kryssreferanse-resolusjon (fase 2H)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort

Alle fase 2-oppgaver t.o.m. 2G er ferdig:

| Fase | Beskrivelse | Status |
|------|-------------|--------|
| 2a | §-parsing rettspraksis/forarbeider | ✅ Ferdig |
| 2b | Confidence-gated Eckhoff boost | ✅ Ferdig |
| 2c | BM25 post-cutoff re-ranking | ✅ Ferdig |
| 2d | Gold doc refresh | ✅ Ferdig |
| 2e | Relation weights rebalansert | ✅ Ferdig |
| 2f | LLM-klassifisering 82 Eckhoff-kilder | ✅ Ferdig |
| 2g | Sivilombudet-berikelse (33→13 frakoblet) | ✅ Ferdig |

Aktuelle metrikker (2026-03-14):

| Metrikk | Verdi |
|---------|-------|
| eckhoff_score | 0.497 |
| recall | 0.959 |
| Eckhoff snitt-dybde | 2.29 |
| §§ med ≥3 kildetyper | 38.9% (190/489) |
| Broad recall | 96% |
| Sivilombudet med lovkobling | 246/259 (95%) |

Fase 2G (sivilombudet-berikelse) fikset:
- Lagt til `PBL_1985_TO_2008`-mapping i `build_hypergraph.py` (26 §-mappinger)
- Fallback i `_kdd_law_section_to_node_id()` for PBL-1985-referanser
- Manuelt fikset `somb-2011-1906` (naust i strandsonen)
- 33 → 13 frakoblede sivilombudet-kanter (de 13 gjenstående er genuint ikke-PBL)

Branch for denne sesjonen: `claude/phase-2b-implementation-ClwYY`
Hovedbranch: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

## Neste oppgave: Kryssreferanse-resolusjon (fase 2H)

53 §§ har `jf. §`-referanser i lovteksten (`full_text`) som ikke er
koblet som kanter i grafen. Disse kryssreferansene er lovgivers egne
«se også»-lenker mellom paragrafer — og representerer direkte relevante
sammenhenger for spørsmålsoppslag.

### Fremgangsmåte

1. Parse `full_text` på alle law_section-noder for mønstre som:
   - `jf. § X-Y`
   - `jf. §§ X-Y og X-Z`
   - `etter § X-Y`
   - `i § X-Y`
2. Valider at mål-§§ er gyldige seksjoner i grafen
3. Opprett nye hyperkanter med relasjon `kryssreferanse`
   (eller legg til i eksisterende hyperedge for §)
4. Rebuild og mål Eckhoff-delta

### Forventet effekt

- 53 §§ med ubrukede kryssreferanser → nye kanter i grafen
- Bedre graf-traversering: spørsmål om § X kan nå nå § Y via lovtekst-lenker
- Mulig Eckhoff-forbedring for §§ som er «nedstrøms» i kryssref-nettverket

### Nøkkelfiler

- `scripts/build_hypergraph.py` — legg til kryssref-parsing her
- `scripts/diagnose_hypergraph.py` — mål effekt
- `data/lovdata_cache/pbl_sections.json` etc. — kilde for full_text

## Alternativ neste oppgave: DiBK-veiledere

DiBK-veiledere mangler helt (0 dokumenter). Se `research/05_dibk_veiledninger.md`.
Høy praktisk nytteverdi — men krever avklaring av scraping-tilgang.
```
