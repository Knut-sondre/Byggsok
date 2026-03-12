# Lessons Learned

## 2026-03-07: Subagent output-overflow ved spørsmålsoppslag

**Problem:** En subagent kjørt i bakgrunnen for å klassifisere og slå opp
i hypergrafen produserte ~81k tokens output. Read-verktøyet har 25k
token-grense, så resultatene ble aldri lest. Alt arbeid måtte gjøres på nytt.

**Årsak:** `resolve_question_with_feedback()` returnerer 23 dokumenter med
full innhold (~35-45k tokens). Serialisert som JSON blir dette for stort.

**Løsning:**
1. Fjernet duplisert `text_snippet` når `full_content`/`extended_snippet` finnes (~20% reduksjon)
2. Oppdatert CLAUDE.md med regel: **ikke bruk subagenter for spørsmålsoppslag**
3. Anbefalt mønster: kjør oppslaget direkte i hovedkonteksten, print bare metadata først, les enkeltdokumenter ved behov

**Tilleggsfeil i samme sesjon:**
- Antok `get_document()` — riktig metode er `lookup_document()`
- Glemte påkrevd `prompt`-parameter ved agent-resumption

**Regel:** Alltid les kildekoden (`dir()` eller `grep`) før du antar metodenavn.

## 2026-03-07: Metadata-only-mønsteret kastet relevant innhold

**Problem:** Ved spørsmål om hybel vs. boenhet ble nøkkeldokumentet
KDD 23/2587-2 (de tre kumulative vilkårene i SAK10 § 2-2) oversett.
Dokumentet lå på plass #8 i resultatlisten med en text_snippet på 3000 tegn,
men print-loopen kastet alt innhold og beholdt bare ID + score + label.

**Årsak:** CLAUDE.md-instruksen fra subagent-overflow-fiksen ble
feiltolket som generell regel. Metadata-only-mønsteret var en workaround
for subagent-begrensninger (~25k token-grense), men ble brukt i
hovedkonteksten der det ikke var nødvendig. Total innhold var ~12 600
tokens — uproblematisk for hovedkonteksten.

**Løsning:** Oppdatert CLAUDE.md med to distinkte mønstre:
1. **Hovedkontekst:** Print alt innhold (full_content + text_snippet).
   Koster ~5-14k tokens, godt innenfor kontekstvinduet.
2. **Subagent-kontekst:** Metadata-only som workaround (uendret).

**Regel:** Ikke kast innhold som allerede er tier-inndelt og beriket.
`resolve_question_with_feedback()` har innebygd begrensning (8k per doc,
max 15 docs, gap-basert cutoff). Bruk innholdet direkte.

## 2026-03-12: Flat §§-liste gir feilklassifisering (~40% treff)

**Problem:** `classification_context()` returnerte alle 489 §§-titler (~5000 tok).
Titler som "Felles behandling av plan- og byggesak" (§1-7) og "Generelle
bestemmelser" (§11-9) er for vage — LLM mister kritiske §§.

**Eksempler:** "Kan rammesøknad behandles før reg.plan?" → mister §1-7
(lovtekst sier "rammetillatelse kan følge reguleringsplanforslaget").
"Nybygg på kommuneplan?" → mister §11-9 (inneholder plankrav-regelen)
og §12-1 sin "vesentlige virkninger"-bestemmelse.

**Testet 4 strategier:** Flat liste (40%), tostegs (100%), hybrid enstegs (60%),
kuratert enstegs (60%). Store kapitler (Kap 11: 18§§, Kap 12: 18§§)
krever steg 2 for oppløsning — enstegs kan ikke velge mellom §§ uten titler.

**Løsning:** Trestegs klassifisering i `classifier.py` (`bbd6bfa`):
1. `build_chapter_context()` — kuraterte kapitler med nøkkelord (~1175 tok)
2. `build_section_detail(chapters)` — alle §§ med titler+refs (~500-800 tok)
3. `read_section_texts(section_ids)` — full lovtekst (~1000-2000 tok)

Totalt ~2800-3500 tok (under 5000-tak). Lovtekst-lesing gjør keyword-engineering
overflødig — LLM ser juridisk substans direkte.

**Regel:** Klassifisering trenger lovens hierarki (Del→Kap→§) og lovtekst,
ikke bare titler. Kryss-del-spørsmål (plan+byggesak) fungerer fordi alle
3 lover vises i steg 1.

---

## Kravregister (akkumulert)

Sjekkliste ved arkitekturmigrering:

1. Bruk Del → Kap → § hierarki, ikke flat liste
2. LLM må kunne lese lovtekst, ikke bare titler
3. Håndter PBL + SAK10 + TEK17 samtidig (kryss-lovverk)
4. Klassifisering ≤5000 tokens
5. Tre søkekanaler: graf + §-referanser + keyword (additiv scoring)
6. Gap-basert cutoff (30%) med 5-15 dokumenter
7. Tier-system: full (T1), snippet (T2), metadata (T3)
8. Ikke bruk subagenter for oppslag (>25k token-grense)
9. Ikke kast tier-innhold — print alt i hovedkontekst
10. Konklusjonsbevisst ekstraksjon (head+tail)
