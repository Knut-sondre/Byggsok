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

## 2026-03-11: Manglende § 31-2 i klassifisering av spørsmål om eksisterende byggverk

**Problem:** Ved spørsmål om solcellepanel på eksisterende tak og grensen
for relevante krav i konstruksjonssikkerhet, ble PBL § 31-2 ikke inkludert
i klassifiseringen. Tolkningsuttalelsene 22/4185-2 og 22/6880-2 — som
inneholder nøkkelprinsippet «oppfyllelsen av de aktuelle kravene må ha en
påviselig effekt i forhold til formålet med kravet» — ble ikke funnet i
første runde.

**Årsak:** Klassifiseringen fokuserte på TEK17-paragrafer (§ 10-1, § 10-2)
og søknadsplikt (§ 20-1, § 20-5, SAK10 § 4-1), men overså § 31-2 som er
bestemmelsen som regulerer *hvilke krav som gjelder* ved tiltak på
eksisterende byggverk.

**Regel:** Når spørsmålet gjelder tiltak på **eksisterende byggverk**,
skal PBL § 31-2 ALLTID inkluderes i klassifiseringen. Nøkkelord som
utløser dette: «eksisterende», «takkonstruksjon», «relevante krav»,
«grensen for krav», «hvilke krav gjelder». § 31-2 er portbestemmelsen
som avgjør rekkevidden av tekniske krav ved arbeid på eksisterende bygg.
