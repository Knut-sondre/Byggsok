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

## 2026-03-13: Rundskriv §-parsing ga recall-regresjon

**Problem:** Utvidet `_extract_document_section_refs()` til rundskriv
(i tillegg til rettspraksis og forarbeider) ga -0.033 recall.

**Årsak:** 5 nye §-koblinger fra 2 rundskriv dyttet gold docs ut av
topp-15. Rundskriv har brede §-referanser som matcher mange paragrafer,
noe som gir mange lavkvalitets-koblinger.

**Løsning:** Revertert. Rundskriv behandles allerede i `process_data_tree`
med `related`-felt i frontmatter.

**Regel:** Ikke alle kildetyper tåler aggressiv §-parsing fra tekst.
Rettspraksis og forarbeider har presise §-referanser. Rundskriv har
brede referanser som gir støy.

## 2026-03-13: Flat Eckhoff-boost gir recall-regresjon

**Problem:** Enhver økning av Eckhoff source-type boost (court_ruling,
preparatory_work) gir recall-regresjon fordi court rulings/forarbeider
fortrenger KDD gold docs fra topp-15.

**Årsak:** Flat boost behandler alle court rulings likt — presise og
irrelevante. En marginalt matchende HR-dom får like mye boost som en
direkte relevant.

**Løsning:** Confidence-gated boost: boost × (antall kanaler / 2).
Dokumenter bekreftet av 3+ kanaler (graf + BM25 + keyword) får 150%
boost, mens de funnet av bare 1 kanal får 50%. Dette lar presise
HR-dommer stige uten å fortrenge relevante KDD-dokumenter.

**Regel:** Bruk multi-kanal bekreftelse som kvalitetssignal. Et
dokument funnet av mange uavhengige kanaler er nesten garantert
relevant.

## 2026-03-13: Baseline-drift ved eckhoff_judge

**Problem:** eckhoff_judge.py viste recall-regresjon (-0.017) selv
uten endringer — fordi baseline ble satt med én tilstand av
hypergraph.json og evaluering kjørte med en annen.

**Løsning:** Sett alltid baseline ETTER siste rebuild, og evaluer
umiddelbart etter. Sett ny baseline før hvert eksperiment.

**Regel:** `--set-baseline` skal alltid kjøres som siste steg etter
en commit. Neste eksperiment starter med fresh baseline.

## 2026-03-13: KDD §-parsing allerede implementert

**Problem:** Vurderte å legge til §-parsing for KDD-dokumenter, men
`process_kdd_source()` i build_hypergraph.py kaller allerede
`extract_paragraphs()`, `extract_sak10()` og `extract_tek()` på
body-tekst. Gir 9.45x flere seksjonskoblinger enn bare frontmatter.

**Regel:** Les eksisterende kode før du implementerer. KDD har annen
prosesseringspipeline enn rettspraksis/forarbeider.
