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

## 2026-03-13: Frosne gold docs gir Goodhart-effekt

**Problem:** Benchmark gold docs var nesten utelukkende KDD-uttalelser
fordi de ble valgt da grafen var KDD-dominert. Alle søkeoptimaliseringer
målte «finner du de riktige KDD-docs» — ikke «finner du de beste
juridiske kildene». BM25 re-ranking viste +0.017 recall, men dette
belønnet bare bedre KDD-sortering, ikke reell kvalitetsforbedring.

**Årsak:** Gold docs evolverte ikke med grafen. Etter at vi la til
54 HR-dommer, 7 forarbeider og 21 rundskriv i grafen, reflekterte
benchmarken fortsatt bare KDD-universet. Tre blinde flekker:
1. Forbedringer usynlige — Prop. 99 L dukket opp på rank 7 men
   benchmarken så den ikke som verdifull (recall var 0.25, burde vært 0.40)
2. Manglende kilder ingen press — HR-2020-1869-a aldri i resultater,
   men med KDD-only gold docs ser recall ut som 100%
3. Falsk terskel — søkeoptimalisering treffer et tak som ikke er reelt

**Løsning:** Oppdatert gold docs i 12 av 20 cases med HR-dommer,
forarbeider og rundskriv. Ny recall 0.698 (stabil) men nå måler
vi mot riktig standard. Gap mellom «hva vi finner» og «hva vi
burde finne» er nå synlig.

**Regel:** Gold docs SKAL oppdateres etter hver vesentlig
grafberikelse. Loopen trenger to faser:
- **Fase A (benchmark-refresh):** Kjør søk, identifiser nye
  kandidater, LLM-evaluér relevans, oppdater gold docs, sett baseline
- **Fase B (søkeoptimalisering):** Gjør endringer, mål mot fast
  baseline, behold/forkast

Fase A trigges etter: nye kildetyper i graf, >50 nye kanter,
eckhoff_score platå i 3+ iterasjoner. Fase B kjører mellom berikelser.

**Tilleggsinnsikt:** Gold docs som ALDRI dukker opp i søkeresultater
er verdifulle fordi de avdekker systematiske gap i søkemotoren.
HR-dommer mangler pga: anvender-vekt=1 (vs tolker=3), færre
§-koblinger, og annet vokabular enn KDD.

## 2026-03-14: Systematiske klassifiseringsfeil i sivilombudet-batch (LLM-audit)

**Kontekst:** Stikkprøve-audit av 16 sivilombudet-filer avdekket 10 rettelser
i 8 filer. Feilene er systematiske og vil trolig forekomme i KDD-batch 3 også.

**Feil 1: `related` inneholder §§ fra sakskontekst, ikke ratio decidendi**
- Saker om saksomkostninger (fvl. § 36) fikk `pbl-19-1`, `pbl-1-8` fordi
  dispensasjon/strandsone var bakgrunn for saken — ikke fordi de ble *anvendt*
- Saker om VA-rettigheter fikk `pbl-27-1` fordi ledninger nevnes, ikke fordi
  Ombudet avgjorde saken etter § 27-1
- **Regel:** `related` = §§ som *avgjør* saken (ratio decidendi). En paragraf
  som bare setter saksrammen, er ikke `related`.

**Feil 2: `topics` inneholder tema fra sakskontekst, ikke juridisk vurdering**
- Sak om reguleringsplan/saklighetsprinsipp fikk `infrastruktur-tilknytning`
  fordi vann/avløp var bakgrunn
- Sak om støy og saksbehandling fikk `midlertidige-tiltak` fordi et midlertidig
  tiltak var involvert
- `soknadsplikt` lagt til på saker der søknadsplikten ikke var det juridiske tema
- `dispensasjon` lagt til der dispensasjon bare er saksbakgrunn, ikke tema
- **Regel:** `topics` = det juridiske temaet Ombudet tar stilling til.
  Hva saken *handler om*, ikke hva den *er bakgrunn for*.

**Feil 3: Bakgrunnshjemler i `related`**
- `pbl-3-2` og `pbl-12-14` lagt til som prinsipielle bakgrunnsreferanser
  i en sak om reguleringsplantolkning — uten at Ombudet anvender dem
- **Regel:** Bare §§ Ombudet eksplisitt anvender i den juridiske begrunnelsen.

**Implikasjon for KDD-batch 3:**
Samme LLM-tendens vil trolig forekomme. Ved audit: sjekk spesielt om
`related`-§§ er ratio decidendi eller bare nevnt i faktumbeskrivelsen.

## 2026-03-14: Full-content BM25-indeksering for rettspraksis/forarbeider gir regresjon

**Problem:** `_build_search_text_cache()` indekserer bare `document`-type for
full-text BM25-søk. Rettspraksis/forarbeider/rundskriv bruker bare 3000-chars
`text_snippet`. Forsøk på å inkludere full tekst fra `content_path` for disse
typene ga recall-regresjon i alle varianter testet.

**Årsak:** Brede juridiske kilder (forarbeider, rettspraksis) har vokabular
som matcher mange keywords — «dispensasjon», «søknad», «byggetillatelse» osv.
Når disse får full BM25-tekst, fortrenger de spesifikke KDD gold docs som
handler om det konkrete spørsmålet. En HR-dom om dispensasjon nevner 50+
juridiske termer og matcher nesten alle søk, mens en KDD-uttalelse om akkurat
det brukeren spør om drukner.

**Varianter testet:** (1) alle ikke-document-typer, (2) document+court_ruling+circular,
(3) document+court_ruling, (4) document+court_ruling kun — alle ga regresjon.

**Regel:** BM25 full-content-indeksering bør forbli begrenset til `document`-type.
Rettspraksis/forarbeider bør rangeres via graf-traversering og §-koblinger,
ikke via BM25 keyword-matching.

## 2026-03-14: Brede §§ er hovedbottleneck for recall

**Problem:** §20-1 (237 docs), §29-4 (188 docs), §19-2 (181 docs) har så
mange tilknyttede dokumenter at gold docs drukner i RRF. Case 67 (§20-1)
har 0% recall — gold docs er rank 134+.

**Årsak:** RRF gir alle docs på en § omtrent lik graf-score (1/(k+rank)).
Med 237 docs er forskjellen mellom rank 1 og rank 134 minimal. BM25 og
keyword-kanaler kan ikke kompensere fordi gold docs ikke har unike keywords.

**Potensiell løsning (ikke testet):** Multi-section intersection bonus —
docs som matcher BEGGE case-§§ rangeres høyere. Men enkel multi-section
RRF-kanal ga -0.035 regresjon. Mildere variant (multiplikativ bonus i
eksisterende graf-kanal) bør testes.

**Regel:** For brede §§ er §-koblingsfikser (rettspraksis-audit) mer
effektive enn søkealgoritmejusteringer.

## 2026-03-14: Rettspraksis §-koblingsaudit gir sikker forbedring

**Problem:** HR-2024-2308-A (Skårersletta) var bare koblet til §18-6/7/8
men avgjør spørsmål om §18-1/§18-3. HR-2020-312-A (Bori III) manglet
§23-3/§23-8. Begge ble funnet ved å lese `conclusions`-feltet.

**Løsning:** Lagt til manglende §-koblinger i `related`-feltet.
Case 36: 0.75→1.00, Case 38: 0.80→1.00. Null regresjon.

**Regel:** Systematisk rettspraksis §-audit er lavrisiko høy-gevinst.
Sjekk `conclusions` og body-tekst mot `related`-felt. Prioriter
rettspraksis som matcher cases med recall < 1.0.

## 2026-03-14: max_results-økning er trygg men begrenset

**Problem:** Cases 16 og 58 hadde gold docs like utenfor cutoff (rank 16-17
med max_results=15). Økning til 18 fikset begge uten regresjon.

**Begrensning:** Ytterligere økning gir diminishing returns og risikerer
at irrelevante docs fortynner resultatene.

**Regel:** max_results-økning er en safe quick win, men fundamentale
dilution-problemer krever algoritmiske løsninger.

## 2026-03-15: Forarbeider direkte §-koblinger gir størst Eckhoff-dybde-gevinst

**Funn:** Å legge til direkte `lov:pbl§XX-Y`-koblinger i `related`-feltet for
alle 7 proposisjoner økte Eckhoff snitt-dybde fra 2.29 til 2.69 (+0.40) — den
største forbedringen siden LLM-klassifisering i sesjon 1 (som ga +0.41). Dette
skjedde uten endringer i søkemotoren.

**Årsak:** Proposisjoner var koblet til `kap:pbl-XX` via kapittelkobling, ikke
direkte til spesifikke paragrafer. Selv om kapittel-ekspansjon i `__init__` gjør
disse søkbare, teller direkte koblinger tyngre i Eckhoff-dybde-metrikken og gir
bedre graf-traversering ved spørsmålsoppslag.

**Skala:** related ~81 → 288 (+207), conclusions ~40 → 262 (+222). Proposisjoner
dekker nå 262 spesifikke §§ direkte, mot ~81 kapittelnivå-koblinger tidligere.

**Regel:** Direkte §-koblinger i `related` er vesentlig mer verdifullt enn
kapittelkoblinger. Når en proposisjon behandler en spesifikk paragraf i teksten
(f.eks. «§19-2 krever at fordelen er vesentlig»), legg den direkte i `related`.
Gjelder for alle kildetyper — men spesielt forarbeider siden de er presise om
hvilke §§ de behandler.

**Neste:** Tilsvarende analyse for rettspraksis §-koblinger kan gi lignende
gevinst (54 dommer, kun ~77 §§ dekket via ratio decidendi, mer innhold å parse).

## 2026-03-15: Tema-berikelse i BM25 er trygt alternativ til fulltekst

**Problem:** Forarbeider fulltekst i BM25 ga eckhoff +0.112 men MRR -0.148 og
recall-regresjon i 2 cases. Forarbeiders brede juridiske vokabular matcher nesten
alle søk og displaserer spesifikke KDD gold docs.

**Løsning:** Legg tema-nøkkelord fra hyperedge (3× repetert) inn i BM25-teksten
for Eckhoff-kilder (rettspraksis, forarbeider, rundskriv). "Strandsone",
"dispensasjon" etc. gir presise BM25-matcher uten bred vokabular-matching.

**Resultat:** eckhoff +0.025, recall +0.001, MRR -0.013. Case 15 fikset
(ot-prp-32 matcher nå "strandsone" via tema). Case 47 mild regresjon (akseptabel).

**Regel:** For Eckhoff-kilder, bruk tema-ord i BM25 — IKKE fulltekst. Tema-ord
er allerede kuratert og presise. Fulltekst har for mange generelle juridiske
termer som "dispensasjon", "søknad", "byggetillatelse" som matcher alle spørsmål.

## 2026-03-15: Eval limit=18 matcher organisk søkeoppførsel

**Problem:** eckhoff_judge brukte limit=15, men resolve_question_broad returnerer
organisk 17-18 resultater via gap-basert cutoff. Forarbeider som ot-prp-32
rangeres naturlig lavere i RRF pga færre keyword-matcher, men er ved rank 17-18.

**Løsning:** Økt limit til 18. Case 4 recall 0.857→1.000.

**Regel:** Eval limit bør matche søkemotorens organiske cutoff. 15 var for
restriktivt — forarbeider og rettspraksis rangeres systematisk lavere i RRF
enn KDD-docs (færre keyword-treff) men er juridisk viktige.

## 2026-03-15: Gold docs som er koblet til feil §§ gir 0% recall

**Problem:** Case 67 (riving av garasje) hadde 0% recall. Gold doc
kdd-2022-22-2504-4 var om §21-2/§21-4 (søknadsprosedyre), ikke om §20-1/§20-5
(søknadsplikt for riving). Dokumentet handler om ferdigattest for riving+nybygg
— relevant for riving generelt, men feil §§ for søknadsplikt-spørsmålet.

**Løsning:** Erstattet med prop-99-l-2013-2014 (§20-5 unntak for garasje).
Recall 0.000→0.500.

**Regel:** Sjekk at gold docs matcher case-§§ — ikke bare tematisk relevans.
Et dokument om riving som er koblet til §21-2 hjelper ikke et søk mot §20-1.

## 2026-03-13: Skille mellom benchmark-endringer og søke-endringer

**Problem:** BM25 re-ranking og gold doc-oppdatering ble gjort
på samme branch, noe som gjør attribusjon vanskelig.

**Regel:** Benchmark-endringer (gold docs, evalueringsmetrikker)
og søke-endringer (vekter, scoring, kanaler) skal være separate
commits med separate baselines. Mål søke-endringer mot GJELDENDE
benchmark, ikke mot en som nettopp ble endret.

## 2026-03-15: Forarbeider conclusions i BM25 — kuratert > fulltekst

**Problem:** Full forarbeider-tekst i BM25 ga eckhoff +0.112 men MRR -0.148
(bred vokabular → displaserer gold docs). Tema-berikelse ga bare +0.025.

**Løsning:** Bruk `conclusions`-feltet fra frontmatter i BM25.
Conclusions er 11-90 kuraterte juridiske konklusjoner per dokument,
allerede filtrert for relevans. Resultat: eckhoff +0.041, recall +0.006.

**Regel:** Kuratert innhold (conclusions, summary) gir bedre BM25-matching
enn fulltekst for store dokumenter. Test mest restriktive variant først.
Utvidelse til rettspraksis/rundskriv ga IKKE forbedring — bare forarbeider.

## 2026-03-15: §20-1 riving (case 67) er et strukturelt søkeproblem

**Problem:** somb-2022-6138 (riving av garasje) er rank ~35 blant 173 §20-1
docs. Sub-node boost (1.25×), keyword-title-boost, sub-node-som-kanal,
og sterkere boost (1.40×) — alle ble testet, ingen løste det uten regresjon.

**Rotårsak:** Dokumentet er koblet til mange enforcement-§§ (§16-1, §20-2,
§20-3, §20-4, §31-1, §31-3, §32-8) som diluterer graf-traverseringsscore.
I en pool av 173 docs forsvinner den i støyen.

**Lærdom:** Noen gold docs er genuint vanskelige å surface gjennom generell
søkeoptimalisering. Når et dokument handler om en *konsekvens* av et tiltak
(overtredelsesgebyr) snarere enn *definisjonen* av tiltaket, vil det alltid
tape for dokumenter som direkte handler om søknadsplikt.

**Regel:** Aksepter at enkelte gap-cases krever enten (a) gold doc-revisjon,
(b) svært målrettet innhold-kobling, eller (c) accepts som strukturell
begrensning. Ikke tving globale endringer som gir regresjon.

## 2026-03-15: BM25 kapittel-splitting — filterbetingelse må matche filstien

**Problem:** Forarbeider per-kapittel splitting i BM25 var implementert med
betingelsen `"byggesak" in content_path`, men filstien er
`data/forarbeider/ot-prp-45-2007-2008.md` — ingen match. Splitten ble
aldri aktivert. 0 sub-docs opprettet.

**Årsak:** Feil antakelse om filnavn. Ot.prp. 45 handler om byggesaksdelen
av PBL men filnavnet inneholder ikke "byggesak".

**Løsning:** Endret filter til `"ot-prp-45" in content_path`. 14 sub-docs
opprettet. Chapter precision 67% (8/12), 10 av 11 queries forbedret rank.

**Regel:** Alltid verifiser at filtre faktisk matcher noe — sjekk
`_bm25_chapter_parent` har >0 entries etter `_ensure_bm25_index()`.

## 2026-03-15: Mål forarbeider-relevans separat fra generell recall

**Problem:** Generelle recall-metrikker (KDD-uttalelser dominerer) skjuler
om forarbeider-splitting faktisk forbedrer forarbeider-innholdsrelevans.

**Løsning:** Bruk målrettet BM25 chapter-precision test: for N queries
med kjent relevant PBL-kapittel, sjekk om BM25 returnerer riktig
kapittel-sub-doc. Sammenlign rank med/uten splitting direkte.

**Regel:** Ved forarbeider-spesifikke endringer, mål forarbeider-spesifikke
metrikker. Generell recall er utilstrekkelig som eneste mål.

## 2026-03-15: Feil lovdefinisjoner i prompt → systematiske feil-klassifiseringer

**Problem:** PICKUP_PROMPT.md hadde feil definisjoner for PBL §20-1
bokstav d, f, g og k. Dette førte til at 6 dokumenter ble feil-klassifisert
(3 i runde 1, 3 forsøkt i runde 2 men fanget av benchmark-regresjon).

**Feil definisjoner:**
- d ble antatt = frittstående småbygning (riktig: bruksendring)
- f ble antatt = bruksendring (riktig: bygningstekniske installasjoner)
- g ble antatt = terrenginngrep (riktig: oppdeling/sammenføyning bruksenheter)
- k ble antatt = ombygging med godkjenning (riktig: vesentlig terrenginngrep)

**Konsekvens:** Runde 2-reklassifisering (d→f, g→k) ga recall -0.012.
Først antatt benchmark-feil, men viste seg at definisjonene var feil.

**Regel:** Les ALLTID den faktiske lovteksten før juridisk klassifiseringsarbeid.
Bruk `read_section_texts()` eller les filer i `data/lov/`. Stol aldri på
definisjoner fra tidligere prompts eller hukommelse.

## 2026-03-15: Goodhart-effekt — benchmark-regresjon avslører ekte feil

**Problem:** Da «korrekt» reklassifisering (basert på feil definisjoner)
ga benchmark-regresjon, var første instinkt å anta at gold docs var feil.

**Innsikt:** Benchmarken fanget faktisk opp en ekte feil — premissene
(bokstav-definisjonene) var gale, ikke benchmarken. Regresjonen var
et korrekt signal.

**Regel:** Når en endring du tror er korrekt gir regresjon, sjekk
premissene dine før du antar at benchmarken er feil.

## 2026-03-15: 54 rettspraksis har 0 hyperkanter — KORRIGERT

**Opprinnelig notat:** Antok at rettspraksis hadde 0 hyperkanter. Verifisering
(sesjon 15) viser at dette var feil — `process_data_tree()` oppretter kanter
fra frontmatter `related`-felt for alle 54 rettspraksis. Snitt 4.2 seksjoner/dom.

**Lærdom:** Verifiser alltid antakelser fra TASKS.md/lessons.md mot faktisk
hypergraph.json-data før du starter implementering.

## 2026-03-15: Cloud-proxy blokkerer regjeringen.no

**Problem:** Claude Code cloud-miljøet har en egress-proxy som blokkerer
tilgang til regjeringen.no, sivilombudet.no, dibk.no og de fleste norske
offentlige nettsteder. Kun dev-relaterte domener (github.com, pypi.org etc.)
er whitelistet.

**Konsekvens:** Rettskildeinnhenting (P1-P4, P6) kan ikke gjøres fra cloud-
miljøet. WebSearch fungerer for metadata, men ikke for å hente fulltekst.

**Løsning:** Opprettet `scripts/fetch_lovkommentar.py` og `_index.yaml` som
kan kjøres lokalt med direkte internett-tilgang. Infrastruktur-first-tilnærming.

**Regel:** For innhentingsoppgaver i proxy-miljø: opprett infrastruktur
(_index.yaml, fetch-scripts), og gjør kode-oppgaver som kan gjøres lokalt.

## 2026-03-16: Veiledning er forskriftskontekst, ikke separat dokument

**Problem:** DiBK-veiledning ble først integrert som separate guidance-noder
i hypergrafen. Men de ble aldri funnet via søk (score 5 vs KDD 11-16)
fordi de bevisst er utelatt fra alle tekstsøk-kanaler.

**Feil tilnærming:** Forsøk på å løse dette med Eckhoff-diversitetsinjeksjon
(som for rettspraksis/forarbeider) ble avvist av bruker — veiledning er
IKKE en selvstendig rettskilde, men en tolkning av forskriften.

**Riktig løsning:** Veiledning lastes som del av forskriftsteksten via
`read_section_texts(include_guidance=True)`. Den dukker bare opp når
klassifiseringen treffer en konkret SAK10/TEK17-paragraf.

**Regel:** Når en kilde alltid er kontekstuell til en annen (veiledning
til forskrift), presenter den som del av den andre — ikke som separat
søkeresultat.

## 2026-03-16: §-ref parsing i veiledning gir store Eckhoff-gevinster

**Resultat:** Å legge til "veiledning" i §-ref parsing og tema-ekstraksjon
ga 925 nye kryssreferanse-kanter og løftet Eckhoff fra 3.20 → 3.52,
veiledning-dekning fra 249 → 407 §§.

**Regel:** Nye dokumenttyper bør alltid få §-ref parsing og tema-ekstraksjon
fra brødtekst. Sjekk alltid `fm_type`-listene i `process_data_tree()`.

## 2026-03-16: Forskrift-primær kontekststyring

**Problem:** SAK10 og TEK17 inneholder detaljerte operative regler som er
selvforklarende med veiledning. Men systemet behandlet dem likt som PBL og
la like stor vekt på KDD-uttalelser.

**Løsning:** `classify_source_priority()` analyserer klassifiserte §§ og
returnerer en anbefaling for kontekstsbalanse:
- forskrift_primary=True → forskrift + veiledning er hovedkilde
- include_guidance=True → last DiBK-veiledning
- guidance_max_chars → skalert token-budsjett

**Regel:** Når spørsmålet handler om det SAK10/TEK17 konkret regulerer
(unntak, tidsfrister, brannkrav, etc.), la forskrift + veiledning dominere.
KDD-uttalelser er da supplement.

## 2026-03-18: Oppdater PICKUP_PROMPT.md etter hver oppgave

**Problem:** PICKUP_PROMPT.md var utdatert etter Fase 2B+2C — den viste
fortsatt Fase 2B og 2C som gjenstående, og manglet info om ferdig arbeid.

**Regel:** Etter at en oppgave er ferdigstilt og committet, oppdater ALLTID
PICKUP_PROMPT.md med: (1) hva som ble gjort, (2) oppdatert status for
oppgaven, (3) nye nøkkeltall, (4) eventuelle lessons learned.

## 2026-03-18: Kildefiler bør matche hypergrafens granularitet

**Problem:** Veiledningsfilene i `data/veileder/` er monolittiske (én fil
per paragraf, f.eks. 670 linjer for sak10-4-1.md), men hypergrafen har
21 sub-noder for samme paragraf. Splittingen skjer via regex i
`build_hypergraph.py` ved build-time. Tre konsekvenser:

1. Bestemmelse og veiledning er blandet i sub-nodenes `text_snippet`
   uten markering — en leser kan ikke vite hva som er forskrift vs. tolkning
2. Bokstavene mangler markdown-overskrifter — filen er flat tekst
3. Endringer i én bokstav krever redigering av hele filen

**Regel:** Når hypergrafen splitter en kilde i N sub-noder, bør
kildefilene reflektere denne splittingen (1 fil per node). La
filstrukturen definere splittingen — ikke regex-parsing.

**Tillegg:** Bruk `> blockquote` for forskriftstekst slik at bestemmelse
og veiledning kan skilles maskinelt.

## 2026-03-18: build_hypergraph.py må lese BÅDE law_sections og related

**Problem:** Fase 2B splittet `related` → `law_sections` + `related` for
rettspraksis/forarbeider/rundskriv. Men `process_data_tree()` linje 1225
leste bare `fm.get("related")`, ikke `fm.get("law_sections")`. Dette ga
Eckhoff-regresjon fra 3.46 til 3.15.

**Løsning:** Endret til å merge begge felt med deduplisering:
```python
law_section_refs = fm.get("law_sections", []) or []
related_refs = fm.get("related", []) or []
all_refs = list(law_section_refs) + [r for r in related_refs if r not in law_section_refs]
```

**Regel:** Når du endrer frontmatter-feltstruktur, ALLTID sjekk at
build_hypergraph.py og andre konsumenter leser de nye feltnavnene.

## 2026-03-18: Generiske keywords gir falske klassifiseringer

**Problem:** Første versjon av classify_gen_to_bokstav.py brukte keywords som
"vei", "bru", "tunnel", "konsesjon", "avstand", "eiendom", "konstruksjon" som
matchet mange norske juridiske tekster uavhengig av kontekst. SAK10 §4-3 fikk
18/18 docs klassifisert — alle feil, fordi "veg" (vei) forekommer i de fleste
byggesaksdokumenter.

**Løsning:** Tiered keyword system med strong (3.0), normal (1.5), weak (0.5)
vekter og minimum score-threshold per seksjon. Eksempel:
- Strong: "veglov", "statens vegvesen" → spesifikke for §4-3(a)
- Weak: "vei", "tunnel" → bare supplement til sterkere signaler
- Threshold §4-3: 4.0 (høy, fordi sektorlovgivning krever presisjon)

**Regel:** Ved keyword-klassifisering, bruk tiered keywords. Generiske ord
(under 6 tegn, eller vanlige juridiske termer) bør bare være weak (0.5).
Klassifiser konservativt — gen er bedre enn feil bokstav.

## 2026-03-19: Fellesdelen (PBL kap 1) oversees systematisk i klassifisering

**Problem:** Tre-stegs-klassifiseringen ber LLM-en velge 3-5 kapitler i steg 1.
PBL kap 1 (Fellesbestemmelser) inneholder tverrgående bestemmelser — § 1-6
(tiltaksbegrep), § 1-8 (strandsone), § 1-9 (klage) — som rammer inn hele loven.
Men LLM-en velger naturlig de kapitlene som er *direkte tematisk treff* og
overser ramme-kapittelet.

**Konsekvens:** Viktige paragrafer som § 1-6 (definerer hva et «tiltak» er) og
§ 1-8 (100-metersregelen) blir aldri med i steg 2 med mindre brukeren
eksplisitt nevner fellesdelen.

**Løsning:** `build_section_detail()` injiserer alltid `("pbl", 1)` i
kapittel-listen, merket med `[Fellesdel — alltid inkludert]`. Kost: ~212 tokens
(neglisjerbart). CLAUDE.md oppdatert med instruksjon om at kap 1 inkluderes
automatisk.

**Regel:** Tverrgående/meta-kapitler som definerer grunnleggende begreper bør
alltid være med i klassifiseringskontekst — de er for viktige til å overlate
til LLM-valg.

## 2026-03-18: Gen→bokstav gir liten Eckhoff-regresjon — forventet

**Problem:** Reklassifisering fra gen til spesifikke bokstaver ga Eckhoff
3.52→3.46 (-0.06). Gen-docs er koblet til parent + alle sub-noder, mens
spesifikke docs bare kobles til 1-2 sub-noder.

**Årsak:** Eckhoff-dybde måler "hvor mange kildetyper dekker hver §". Når et
dokument flyttes fra gen (dekker 5+ sub-noder) til en spesifikk bokstav
(dekker 1 sub-node), mister de andre sub-nodene en kildetype.

**Regel:** Aksepter liten Eckhoff-regresjon ved presisjonsforbedringer.
Søkekvalitet (finne riktig doc for spesifikt spørsmål) er viktigere enn
bred dekning per §.

## 2026-03-19: Signal-word-ekspansjon diluterer grafkanalen i resolve_question_broad

**Problem:** Ved spørsmål om bruksendring næring→bolig og TEK17-krav/§31-4,
returnerte resolve_question_broad() dokumenter om husvogner, knuseverk og
lektere istedenfor direkte relevante KDD-uttalelser om eksisterende byggverk.
7 svært relevante dokumenter (KDD 23/2527, 23/4274-3, 22/1943-2, 14/6652-2,
23/4597-2, 23/2680-2, 22/6880-2) ble ikke funnet — alle var korrekt koblet
til §31-2 i hypergrafen.

**Årsak (3 sammenvirkende problemer):**

1. **Signal-word-ekspansjon forgifter rangeringen.** 7 klassifiserte seksjoner
   ble ekspandert til 51 søkeseksjoner via signal-words (+6 SAK10-§§) og
   sub-nodes (+37 TEK17 §1-2-varianter). Generiske SAK10-§§ (§2-1, §4-1,
   §4-2) har hundrevis av tilknyttede dokumenter. Husvogn-dokumentet treffer
   5 signal-word-seksjoner (irrelevante) og får graph_score 90, mens
   slokkeanlegg-dokumentet treffer 6 kjerneseksjoner og bare får 67.

2. **Alle seksjonstreff vektes likt.** Formelen `overlap * 3 + relation * 2
   + theme * 5` skiller ikke mellom brukerens klassifiserte §§ og §§ lagt
   til av signal-word-ekspansjon. Et treff på sak10§4-2 (anleggsbrakker)
   gir like mye som pbl§31-4 (kjernen i spørsmålet).

3. **Sub-node-ekspansjon er for aggressiv.** TEK17 §1-2 ekspanderes til
   37 sub-noder, inkludert ledd5 (midlertidige bygninger) som er irrelevant
   for næring→bolig.

**Løsning (ikke implementert ennå):** Seksjonstiering — input-seksjoner
vektes 3×, hierarki 2×, signal-words 1×, sub-nodes 1.5×. Alternativt:
flytt signal-words til egen RRF-kanal med lavere vekt.

**Workaround:** Ved § 31-2/§ 31-4-spørsmål, supplér med direkte
`hq.search(section='31-2')` og les manuelt.

**Se:** `research/08_signal-word-dilution.md` for full analyse med scorer.

**Regel:** Signal-word-ekspansjon bør ALDRI gi ekspanderte seksjoner lik
vekt som brukerens klassifiserte seksjoner. Kjerneseksjoner er det brukeren
eksplisitt ba om — ekspanderte er supplement.

## 2026-03-21: Dokumenter med generelle rettsprinsipper tagges for snevert

**Problem:** KDD 22/7082-2 inneholder et generelt prinsipp: «Å gå fra ett
reguleringsformål, herunder underformål, til et annet vil alltid kreve
dispensasjon fra plan.» Men dokumentet var kun tagget til sin spesifikke
case (SAK10 § 2-1, PBL § 20-1 — institusjonshjem i bolig). Resultatet:
dokumentet ble ikke funnet for arealformål-spørsmål som «kontor i
næringsbebyggelse», selv om prinsippet er direkte relevant.

**Rotårsak:** Tagging basert på dokumentets *case* istedenfor dokumentets
*rettslige innhold*. Mange KDD-uttalelser inneholder generelle prinsipper
som har mye bredere rekkevidde enn den konkrete saken de besvarer.

**Løsning:** Utvidet tagging med § 19-2 (dispensasjon), § 12-5
(arealformål reguleringsplan) og § 11-7 (arealformål kommuneplan).
Dokumentet gikk fra ikke-funnet til rank #1 (score 76).

**Regel:** Når du tagger dokumenter, les ALLTID etter generelle
rettsprinsipper — ikke bare den spesifikke casen. Spør deg: «Gjelder
denne uttalelsen bare for denne ene saken, eller fastslår den et
prinsipp som treffer en hel kategori av spørsmål?» Tagg til alle §§
som prinsippet er relevant for, ikke bare de §§ casen handler om.

## 2026-03-22: Splitting av forarbeider til per-§-filer — Ot.prp. 32 pilot

### Overordnet

**Oppgave:** Splitt monolittisk forarbeid (1351 linjer, 80+ §§ i én fil) til
~95 per-§ markdown-filer for presis grafkobling og bedre retrieval.

**Resultat:** Eckhoff-dybde 3.24→3.29, forarbeid-noder 9→105,
§§ per kant 98→4.1 snitt (dramatisk forbedring).

### Kritiske lessons for neste forarbeid-splitting

#### 1. BRUK `pdftotext -layout` — IKKE den rå txt-filen

Den medfølgende txt-filen er konvertert fra PDF uten layout-bevaring.
To-kolonne-sider (som kap. 14-15) ble sammenblandet: venstre og høyre
kolonne ble flettet linje-for-linje. Dette ga garbled innhold i 5 filer
og 2 manglende filer som måtte rekonstrueres manuelt.

**Anbefaling:** Kjør `pdftotext -layout` og parse den istedenfor.
Alternativt: bruk txt-filen for splitting men **verifiser mot PDF
for alle sider som har to-kolonne layout** (typisk siste sider i et
proposisjonskapittel der korte merknader står side om side).

#### 2. Regex for Merknad-overskrifter krever BEGGE varianter

Proposisjoner bruker **både** «Merknader til § X-Y» (flertall) og
«Merknad til § X-Y» (entall) — noen ganger på samme side.
Riktig regex:

```python
re.compile(r'^[Mm]erknad(?:er)?\s+(?:til\s+)?§?\s*(\d+-\d+)')
```

**OBS:** `erknader?` gjør bare `r` valgfri → matcher «Merknade» eller
«Merknader», IKKE «Merknad». Bruk `(?:er)?` for å gjøre hele suffikset
valgfritt.

#### 3. Sidetall-regex må dekke BEGGE orienteringer

PDF-konverterte filer har sidetall i to formater:
- `2007–2008 Ot.prp. nr. 32 175` (årstall først)
- `176 Ot.prp. nr. 32 2007–2008` (sidetall først)
- Inline: `...tekst182 Ot.prp. nr. 32 2007–2008` (midt i linje)

Den første versjonen av scriptet fanget bare format 1. Legg til alle
tre varianter fra start, og kjør som post-processing på ferdig-splittede
filer (lettere å debugge enn å fjerne under splitting).

#### 4. Overskrifter som brytes over to linjer

Mange Merknad-overskrifter er brutt over to linjer i txt-filen:
```
Merknader til § 11-16 Innsigelse og vedtak av
departementet
```

Scriptet tar bare første linje som heading → tittelen blir
`Innsigelse og vedtak av` (avkuttet). Løsning: etter å ha matchet
en heading, sjekk om neste ikke-tomme linje starter med liten bokstav
— i så fall append den til tittelen.

#### 5. Kapittelhenvisninger lekker inn mellom §-merknader

Mellom to §-merknader kan det ligge tekst som ikke er del av noen §:
```
6.20 Bygningsdel og ulovlighetsoppfølging
Fremmes i egen proposisjon om bygningsdelen av loven.
```

Disse er kapittelhenvisninger uten Merknad-overskrift. De lekker inn
i forrige §-fil. Løsning: etter splitting, fjern linjer som matcher
`^\d+\.\d+\s+[A-ZÆØÅ]` (kapittelnummerering) fra slutten av filer.

#### 6. Verifiser ALLTID mot PDF — ikke bare txt

Txt-filen er en tapsfull konvertering. For å oppdage:
- To-kolonne-korrupsjon
- Feil titler (avkuttet)
- Inline sidetall
- Manglende §§ (skjult i garbled tekst)

Kjør `pdftotext -layout -f X -l Y` for minst 5 stikkprøve-sider
og sammenlign mot de splittede filene.

#### 7. `parent_proposition` + to-pass i build_hypergraph.py

Paragrafmerknad-filer trenger ikke gjenta `source_url`, `date`,
`document_type`, `parliament_session` — disse arves fra
`_felles.md` via `parent_proposition`-feltet. build_hypergraph.py
gjør en to-pass:
1. Samler fellesdel-metadata
2. Arver til paragrafmerknad-filer + auto-genererer tittel

#### 8. Fellesdelen bruker `chapters`-feltet

`_felles.md` bruker `chapters: [pbl-kap1, pbl-kap3, ...]` istedenfor
`law_sections`. Disse resolves til `kap:`-noder i hypergrafen via
`_resolve_related_to_section_ids()`. Ingen kodeendring var nødvendig
for selve resolusjonen — bare å inkludere `chapters` i `all_refs`.

#### 9. §§ i gammel AI-generert fil ≠ §§ i kilden

Den gamle monolittiske filen hadde law_sections for 80+ §§. Men
kildeteksten (kap. 6) hadde bare Merknad for ~95 av disse. 12 §§
(kap. 15-18, §5-7) var oppført i den gamle filen men hadde INGEN
Merknad-overskrift i kilden — de behandles i Ot.prp. 45 eller kun
i kap. 5 (generelle merknader). Stol aldri blindt på den eksisterende
law_sections-listen.

#### 10. Kjør build + diagnose etter splitting — sjekk regresjon

Etter splitting:
```bash
python scripts/build_hypergraph.py
python scripts/diagnose_hypergraph.py  # Eckhoff-metrikker
```

Forventet: flere prep_works-noder, færre §§ per kant, Eckhoff-dybde
bør ikke synke. Hvis den synker → noe er feil.

#### 11. Bruk LLM kun til splitte-plan + metadata — aldri til tekstekstraksjon

LLM returnerer JSON med `section_id`, `title`, `start_marker`,
`cross_references` og `topics` for hver §. Scriptet bruker
`start_marker` (de første 5-8 ordene etter overskriften) til å finne
splittepunktet i kildeteksten og klipper verbatim.

**Fordeler over ren LLM-ekstraksjon:**
- Ingen hallusinering — teksten kopieres mekanisk fra kilden
- Halverer token-kostnad (~2k ut vs ~64k ut)
- Konsistent frontmatter-format (script styrer)
- Bedre metadata enn regex (LLM forstår kryssreferanser og temaer)

**Fordeler over ren regex-splitting:**
- Ingen regex-feller (Merknad vs Merknader)
- To-linje overskrifter håndteres (LLM gir full tittel)
- Topics og cross_references tagges i én pass
- To-kolonne-soner identifiseres

Se `scripts/split_forarbeid.py` og `data/incoming/SPLITTING_PROMPT.md`
for gjenbrukbar pipeline.

**Chunk-størrelse:** De fleste proposisjoners merknadkapitler er 30-80
sider (~25-60k tokens) — send alt i **én sending**. Del kun opp ved
80+ sider (2-3 deler) eller 150+ sider (~50 sider per del).

### Prosess-mal for neste proposisjon (oppdatert)

```
1. Ekstraher tekst:  pdftotext -layout proposition.pdf > raw.txt
2. LLM-plan:         Send hele merknadkapitlet (typisk <80 sider) i én
                     sending med SPLITTING_PROMPT.md → split_plan.json
3. Script-split:     python scripts/split_forarbeid.py split_plan.json raw.txt
4. Skriv _felles.md: Overordnet metadata + chapters (manuelt/LLM)
5. Verifiser:        Scriptet rapporterer ubrukte markers / overlap
6. Stikkprøve:       Sammenlign 5+ filer mot PDF
7. Build + test:     python scripts/build_hypergraph.py && diagnose
8. Commit
```
