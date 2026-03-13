# Databasedesign for juridisk kunnskapsbase — Designanalyse

> Status: Under implementering
> Opprettet: 2026-03-11
> Sist oppdatert: 2026-03-12

## Oppsummering

Analysen av Byggsok-hypergrafen viser at **datamodellen er riktig** (hypergraf for n-ære relasjoner),
men **søkekomponentene trenger oppgradering**. Fire forbedringer implementeres:

1. BM25-ranking (erstatter boolsk keyword-match)
2. Norsk stemming (erstatter manuell synonym-tabell)
3. Reciprocal Rank Fusion (erstatter additiv scoring)
4. Vektorembeddings (ny semantisk søkekanal)

Se fullstendig analyse i `/root/.claude/plans/imperative-swimming-seahorse.md`.

## Implementeringsstatus — Søkekomponenter

- [ ] BM25-ranking i tekstsøk
- [ ] Norsk stemming
- [ ] RRF-fusjon
- [ ] Vektorembeddings
- [ ] Evalueringsrammeverk

---

## Rettskildehierarki (PBL → SAK10/TEK17)

> Branch: `claude/legal-database-design-URzRU`
> Opprettet: 2026-03-12

### Problem

Systemet behandler PBL, SAK10 og TEK17 som likeverdige kilder. I virkeligheten er de
hierarkiske: SAK10/TEK17 er forskrifter hjemlet i PBL. Dette fører til at:
- Klassifisereren ikke vet at SAK10 kap. 4 er det operative stedet for unntak fra søknadsplikt
- `utfyller`-relasjonen scorer 3× lavere enn `tolker` (1 vs 3)
- PBL-dokumenter oversvømmer resultater (133 dok i PBL kap. 20 vs 22 i SAK10 kap. 4)

### Implementeringsstatus

#### Fase 1: Datamodell og klassifiserer ✅
- [x] Opprett `data/regulation_hierarchy.yaml` — autoritativ kilde for hierarki
- [x] Komplett kapitteldekning: SAK10 kap. 1-20 → PBL (alle 20 kapitler)
- [x] Komplett kapitteldekning: TEK17 kap. 1-18 → PBL (alle 18 kapitler)
- [x] Kritiske paragrafkoblinger: 35 SAK10 §→PBL § mappinger
- [x] Kritiske paragrafkoblinger: 22 TEK17 §→PBL § mappinger
- [x] Signal_words per kapittel for tidlig routing
- [x] Hierarki-hint i `classifier.py` → `build_chapter_context()` (trestegs steg 1)
- [x] Hierarki-hint i `classifier.py` → `build_section_detail()` (trestegs steg 2)
- [x] Hierarki-hint i `classifier.py` → `build_section_context()` (legacy workflow)

#### Fase 2: Query-engine ⏳
- [ ] Seksjonsekspansjon: `_expand_with_hierarchy()` i `hypergraph_query.py`
- [ ] Kontekstuell relasjonsvekting: boost `utfyller` fra 1→3 for implementerende forskrifter
- [ ] Hierarki-kanal (6. RRF-kanal) i `resolve_question_broad()`
- [ ] Signal-words pre-klassifisering (tidlig routing-hint)

#### Fase 3: Build-pipeline ⏳
- [ ] `inject_hierarchy_edges()` i `scripts/build_hypergraph.py`
- [ ] Embed hierarki i hypergraph.json metadata

#### Fase 4: Verifisering ⏳
- [ ] Testspørsmål: garasje, ansvarlig søker, brann, nabovarsel, gesimshøyde
- [ ] Før/etter sammenligning av ranking

### Gjenstående granulære paragrafkoblinger

Hierarkifilen dekker alle kapitler og de viktigste paragrafene. Følgende
detaljerte paragrafkoblinger kan legges til ved behov for bedre presisjon:

**SAK10 — mangler detaljnivå:**
- §5-5 → PBL §21-2 (Dokumentasjon som skal foreligge i tiltaket)
- §6-3 → PBL §29-4 (Plassering av tiltak)
- §6-6 → PBL §21-5 (Rapportering til andre myndigheter)
- §6-9 → PBL §23-8 (Vedtak om å frata ansvarsrett)
- §7-2 til §7-6 → PBL §21-7/§21-8 (Tidsfrister, beregning, fristforlengelse)
- §8-2 → PBL §21-10 (FDV-dokumentasjon overlevering)
- §9-2 → PBL §23-2 (Krav til foretak)
- §9-4 → PBL §22-3 (Oppdeling i tiltaksklasser)
- §10-2 → PBL §24-1 (Dokumentasjon for kvalitetssikring)
- §11-2 til §11-5 → PBL §23-3 (Utdanningsnivåer, praksiskrav)
- §12-6 → PBL §23-8 (Særskilte bestemmelser om ansvar)
- §13-2 til §13-10 → PBL §22-1 til §22-5 (Sentral godkjenning detaljer)
- §14-3 til §14-8 → PBL §24-1/§24-2 (Kontroll detaljer)
- §15-2, §15-3 → PBL §25-2 (Tilsynsrapporter, tilsynskrav)
- §16-3, §16-4 → PBL §32-8 (Varslingsplikt, innholdskrav)
- §17-1 til §17-10 → PBL §18-1 til §18-12 (Refusjon detaljer)
- §19-1 til §19-6 → PBL §31-4/§31-12 (Bevaringsverdige bygninger detaljer)

**TEK17 — mangler detaljnivå:**
- §1-3 → PBL §29-5 (Definisjoner)
- §5-1, §5-5 til §5-8 → PBL §29-4 (Grad av utnytting detaljer)
- §6-1 → PBL §29-4 (Etasjeantall)
- §7-4 → PBL §28-1 (Fjellskred unntaksbestemmelse)
- §8-2 til §8-10 → PBL §28-7/§29-3 (Uteareal detaljer)
- §9-1 til §9-4, §9-6 til §9-10 → PBL §29-8 (Ytre miljø detaljer)
- §10-2, §10-3 → PBL §29-5 (Konstruksjonssikkerhet detaljer)
- §11-2 til §11-17 → PBL §28-7 (Brann detaljer: risikoklasse, materialer, rømning)
- §12-4 til §12-18 → PBL §29-3 (Planløsning detaljer: dør, trapp, vindu)
- §13-2 til §13-16 → PBL §29-5 (Inneklima detaljer: ventilasjon, fukt, lys)
- §14-2 til §14-5 → PBL §29-5 (Energi detaljer: u-verdi, minimumsnivå)
- §15-1 til §15-8 → PBL §29-5/§29-6 (Installasjoner detaljer)
- §15-10 til §15-15 → PBL §29-9 (Løfteinnretninger detaljer)
- §16-2 til §16-8 → PBL §29-9 (Heiskontroll detaljer)
- §17-1 → PBL §29-8 (Klimagassregnskap)

**Prioritet:** Disse er lavprioritets — kapittelnivå-mapping fanger allerede
den brede tematiske koblingen, og de viktigste «hub»-paragrafene er dekket.
Legg til ved behov basert på testresultater i fase 4.
