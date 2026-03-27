# Oppgave: Manuell vurdering av 55 gold doc-kandidater

## Bakgrunn

Sesjon 37 kjørte en dyp gjennomgang av alle 103 benchmark-cases med 5 søkestrategier:
1. Standard `resolve_question_broad()`
2. Utvidet keyword-tekstsøk med synonymer
3. Direkte graftraversering per seksjon
4. Eckhoff-skanning av alle kildetyper
5. Målrettet søk etter forarbeider/rettspraksis/rundskriv

228 rå kandidater → filtrert ned til **55 kandidater** etter strenge kriterier:
- Kompilerte forarbeider: kun der §-nummeret matcher casens kjerneparagraf
- Rettspraksis: kun top-5 i broad search
- Rundskriv: kun top-5 i broad search
- Generelle proposisjoner (Ot.prp. 45, 32, Prop. 99, 110, 122, etc.) UTELUKKET
- 12 kandidater manuelt ekskludert pga. feil tematisk match

## Nøkkeltall FØR endringer
- Gold docs totalt: 417
- Broad recall: 83%
- P@5: 43%

## Oppgave

Gå gjennom de 55 kandidatene under. For HVER kandidat:
1. Les dokumentets faktiske innhold: `hq.node("doc_id")` + `full_content`
2. Les casens spørsmål og eksisterende gold docs
3. Vurder: **Adresserer dokumentet DIREKTE spørsmålets juridiske tema?**
4. Godkjenn eller avvis med kort begrunnelse

### Verktøy
```bash
# Se case + eksisterende gold docs + kandidat-innhold
python scripts/review_gold_docs.py --case N

# Sjekk at node finnes
python3 -c "from byggsok.hypergraph_query import HypergraphQuery; hq=HypergraphQuery(); print(hq.node('doc_id'))"
```

## Kandidater (55 stk, 48 cases)

### Cases 0-9 (test_methodology_comparison.py)

| Case | Kandidat | Type | Broad# | Begrunnelse |
|------|----------|------|--------|-------------|
| 2 | `data:forarbeid-pbl-27-2` | forarbeid-kompilert | #5 | §27-2 Avløp — casens kjerneparagraf |
| 6 | `data:forarbeid-pbl-31-4` | forarbeid-kompilert | #6 | §31-4 Pålegg om dokumentasjon — casens kjerneparagraf |
| 7 | `data:forarbeid-pbl-28-1` | forarbeid-kompilert | #10 | §28-1 Byggegrunn/miljø — flomfare-casen |
| 8 | `data:forarbeid-pbl-29-4` | forarbeid-kompilert | #4 | §29-4 Plassering/avstand — gjerde-casen |

### Cases 10-19 (CROSS_PARAGRAPH + ECKHOFF)

| Case | Kandidat | Type | Broad# | Begrunnelse |
|------|----------|------|--------|-------------|
| 14 | `data:forarbeid-pbl-21-3` | forarbeid-kompilert | #2 | §21-3 Nabovarsling — nabovarsel-casen |

### Cases 20-51 (CHAPTER_CASES del 1)

| Case | Kandidat | Type | Broad# | Begrunnelse |
|------|----------|------|--------|-------------|
| 21 | `data:forarbeid-pbl-3-3` | forarbeid-kompilert | #7 | §3-3 Kommunen som planmyndighet |
| 29 | `data:rt-1993-278` | rettspraksis | #5 | Kommuneplanens rettsvirkning |
| 35 | `data:h-05-02-utbyggingsavtaler` | rundskriv | #2 | Utbyggingsavtaler — opparbeidelse-casen |
| 36 | `data:forarbeid-pbl-18-1` | forarbeid-kompilert | #2 | §18-1 Opparbeidelse vei/VA |
| 36 | `data:forarbeid-pbl-18-3` | forarbeid-kompilert | #4 | §18-3 Refusjonsberettigede tiltak |
| 37 | `data:forarbeid-pbl-22-1` | forarbeid-kompilert | #7 | §22-1 Godkjenning av foretak |
| 38 | `data:forarbeid-pbl-23-8` | forarbeid-kompilert | #8 | §23-8 Forskrifter om ansvar |
| 41 | `data:forarbeid-pbl-26-1` | forarbeid-kompilert | #1 | §26-1 Fradeling |
| 42 | `data:forarbeid-pbl-33-1` | forarbeid-kompilert | #1 | §33-1 Gebyr |
| 43 | `data:forarbeid-pbl-34-2` | forarbeid-kompilert | #1 | §34-2 Overgangsbestemmelser |
| 43 | `data:forarbeid-pbl-34-4` | forarbeid-kompilert | #3 | §34-4 Ikrafttreden |
| 47 | `data:rt-2003-764` | rettspraksis | #4 | Reguleringsgaranti — erstatning |
| 49 | `data:hr-2020-1869-a` | rettspraksis | #2 | LNF-formål — gård+kafé-casen |

### Cases 52-77 (CHAPTER_CASES del 2 + PRACTICAL_CASES)

| Case | Kandidat | Type | Broad# | Begrunnelse |
|------|----------|------|--------|-------------|
| 54 | `data:forarbeid-pbl-31-1` | forarbeid-kompilert | #6 | §31-1 Vedlikeholdsplikt — bevaring-casen |
| 57 | `data:t-2-09-plandelen` | rundskriv | #3 | Plandelen — reguleringspliktig utbygging |
| 60 | `data:forarbeid-pbl-19-2` | forarbeid-kompilert | #4 | §19-2 Dispensasjon |
| 61 | `data:forarbeid-pbl-19-2` | forarbeid-kompilert | #3 | §19-2 Dispensasjon — verneverdig bygård |
| 63 | `data:rt-2002-209` | rettspraksis | #5 | Sæther-dommen — forholdsmessighet |
| 66 | `dok:data:kdd-2022-22-1943-2` | tolkningsuttalelse | #2 | Bruksendring eldre bygning — kafé-casen |
| 67 | `data:forarbeid-pbl-20-5` | forarbeid-kompilert | #7 | §20-5 Unntak søknadsplikt — rivning |
| 68 | `data:forarbeid-pbl-30-3` | forarbeid-kompilert | #9 | §30-3 Skilt/reklame |
| 71 | `data:forarbeid-pbl-21-4` | forarbeid-kompilert | #1 | §21-4 Behandling av søknad |
| 71 | `data:forarbeid-pbl-21-2` | forarbeid-kompilert | #7 | §21-2 Søknad om tillatelse |
| 72 | `data:forarbeid-pbl-21-4` | forarbeid-kompilert | #9 | §21-4 Behandling av søknad — vilkår |
| 73 | `data:forarbeid-pbl-21-3` | forarbeid-kompilert | #2 | §21-3 Nabovarsling — naboprotester |
| 76 | `data:forarbeid-pbl-1-9` | forarbeid-kompilert | #1 | §1-9 Klage |
| 77 | `data:forarbeid-pbl-1-9` | forarbeid-kompilert | #1 | §1-9 Klage — vedtakets endeilghet |

### Cases 78-102 (PRACTICAL_CASES)

| Case | Kandidat | Type | Broad# | Begrunnelse |
|------|----------|------|--------|-------------|
| 78 | `data:forarbeid-pbl-25-1` | forarbeid-kompilert | #1 | §25-1 Tilsynsplikt — uanmeldt tilsyn |
| 79 | `data:forarbeid-pbl-27-2` | forarbeid-kompilert | #1 | §27-2 Avløp — minirenseanlegg |
| 80 | `data:forarbeid-pbl-18-1` | forarbeid-kompilert | #4 | §18-1 Opparbeidelse — adkomstvei |
| 81 | `data:forarbeid-pbl-27-1` | forarbeid-kompilert | #1 | §27-1 Vannforsyning |
| 81 | `data:forarbeid-pbl-27-2` | forarbeid-kompilert | #2 | §27-2 Avløp |
| 82 | `data:forarbeid-pbl-28-1` | forarbeid-kompilert | #8 | §28-1 Byggegrunn — kvikkleire |
| 82 | `dok:data:kdd-2015-15-3058-7` | tolkningsuttalelse | #2 | Fradeling i farezone §28-1 |
| 83 | `data:forarbeid-pbl-28-4` | forarbeid-kompilert | #3 | §28-4 Sikring — skjemmende eiendom |
| 84 | `data:forarbeid-pbl-29-1` | forarbeid-kompilert | #3 | §29-1 Plassering/høyde — skygging |
| 85 | `data:forarbeid-pbl-29-2` | forarbeid-kompilert | #1 | §29-2 Visuelle kvaliteter |
| 88 | `data:forarbeid-pbl-29-3` | forarbeid-kompilert | #1 | §29-3 Universell utforming |
| 89 | `data:forarbeid-pbl-23-1` | forarbeid-kompilert | #4 | §23-1 Tiltakshavers ansvar — lekkasje |
| 91 | `data:forarbeid-pbl-30-1` | forarbeid-kompilert | #9 | §30-1 Landbruksbygg — fjøs |
| 93 | `dok:data:kdd-2012-12-1270-3` | tolkningsuttalelse | #2 | Bruksendring LNF — hytte til bolig |
| 94 | `data:forarbeid-pbl-31-4` | forarbeid-kompilert | #2 | §31-4 Pålegg utbedring — rekkverk |
| 94 | `data:forarbeid-pbl-31-3` | forarbeid-kompilert | #6 | §31-3 Sikring/istandsetting |
| 95 | `data:forarbeid-pbl-31-4` | forarbeid-kompilert | #2 | §31-4 Pålegg — heis |
| 97 | `data:forarbeid-pbl-31-4` | forarbeid-kompilert | #5 | §31-4 Pålegg — oppussing hytte |
| 98 | `data:forarbeid-pbl-31-5` | forarbeid-kompilert | #1 | §31-5 Avslå riving — falleferdig |
| 98 | `data:forarbeid-pbl-28-4` | forarbeid-kompilert | #2 | §28-4 Sikring — farlig bygning |
| 99 | `data:forarbeid-pbl-31-1` | forarbeid-kompilert | #1 | §31-1 Vedlikeholdsplikt — bevaring |
| 100 | `data:forarbeid-pbl-32-3` | forarbeid-kompilert | #6 | §32-3 Pålegg retting — ulovlig garasje |
| 102 | `data:forarbeid-pbl-32-8` | forarbeid-kompilert | #10 | §32-8 Overtredelsesgebyr — arvet tiltak |

## Fordeling per type
- Kompilerte forarbeider: 46
- Rettspraksis: 4
- Rundskriv: 2
- Tolkningsuttalelser: 3

## Etter godkjenning

```bash
# 1. Legg til godkjente kandidater i test-filene
# (cases 0-9 i test_methodology_comparison.py, resten i test_broad_benchmark.py)

# 2. Verifiser
python scripts/verify_gold_docs.py

# 3. Kjør benchmark
python tests/test_broad_benchmark.py

# 4. Commit og push til claude/update-gold-docs-batch-D7yFr
```

## Verktøy opprettet i denne sesjonen
- `scripts/deep_gold_review.py` — multi-strategi deep search per case
- `scripts/batch_gold_review.py` — kompakt batch-review (fra forrige runde)
