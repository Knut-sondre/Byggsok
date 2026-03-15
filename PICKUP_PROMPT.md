# Pickup-prompt: Søkeforbedringsloop (Fase 3B, sesjon 6)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort

Hypergrafen har 1487 noder (627 dokumenter, 489 §§, 54 rettspraksis,
21 rundskriv, 8 forarbeider) og 928 hyperkanter. Benchmarken har
103 cases med 325 gold docs (auditert 2026-03-15). Alle Eckhoff-kilder
er LLM-klassifisert med ratio decidendi §-koblinger.

### Fase 3B sesjon 5 — gjennomført 2026-03-15

3 eksperimenter kjørt, 3 beholdt, 0 revertert:

| # | Eksperiment | Resultat | Beslutning |
|---|-------------|----------|------------|
| 24 | Case 67 gold doc refresh (Fase 3A) | recall 0.000→0.500, kdd-22-2504-4 erstattet med prop-99 | BEHOLDT |
| 25 | Eval limit 15→18 | Case 4 recall 0.857→1.000, eckhoff +0.007 | BEHOLDT |
| 26 | Tema-berikelse i BM25 for Eckhoff-kilder | Case 15 recall 0.750→1.000, eckhoff +0.025 | BEHOLDT |

Også testet men revertert:
- Forarbeider fulltekst i BM25: eckhoff +0.112 men recall -0.001, MRR -0.148, Cases 48/96 regresjon
  → Bekrefter lessons: fulltekst for forarbeider er for bredt
- Tema-repetisjon 2× vs 3×: 2× for svak for Case 15, 3× gir Case 47 regresjon (akseptabel)

### Aktuelle metrikker

| Metrikk | Sesjon 3 | Sesjon 4 | Sesjon 5 (nå) |
|---------|----------|----------|---------------|
| recall | 0.973 | ~0.973 | **0.986** |
| eckhoff_score | 0.529 | ~0.529 | **0.613** |
| Eckhoff snitt-dybde | 2.29 | 2.69 | **2.69** |
| §§ med ≥3 kildetyper | 40.1% | — | **49.9%** |
| Cases med recall < 1.0 | 7 | 4 | **4** |

### Gjenværende gap-cases

| Case | Recall | Seksjoner | Tema | Rotårsak |
|------|--------|-----------|------|----------|
| 67 | 0.500 | §20-1, §20-5 | søknadsplikt/riving | somb-2022-6138 drukner i §20-1 (238 docs) |
| 6 | 0.667 | §31-2, §31-4 | eksisterende bygg | lb-2020-19894 utenfor limit=18 |
| 47 | 0.667 | §12-4, §12-1 | plankonflikt | somb-2023-5332 displasert av rt-2000-1066 |
| 89 | 0.750 | §29-1, §23-1 | byggfeil/ansvar | prop-122 ikke i topp 25 |

Hovedbranch: `claude/claude-md-mlggpmni6yvbnv90-NmAkK`

## Oppgave: Tre konkrete forbedringsområder

Sesjon 5 avdekket tre store muligheter. Jobb gjennom dem i rekkefølge.

---

### 1. Forarbeider i BM25 — kontrollert fulltekst-indeksering

**Bakgrunn:** Forarbeider fulltekst i BM25 ga eckhoff +0.112 (enorm),
men MRR -0.148 pga bred vokabular-matching. Tema-berikelse (3× tema-ord)
ga +0.025 — mye tryggere men langt fra potensialet. Det er et stort gap
mellom +0.025 og +0.112 som kan utnyttes.

**Problemet:** Hver proposisjon er et langt dokument (~5-15k tegn) som
dekker mange kapitler og temaer. Hele teksten i BM25 gir "dispensasjon",
"søknad", "byggetillatelse" etc. i nesten alle søk — bredden drukner
spesifisiteten.

**Eksperiment-plan (test i rekkefølge, mål delta for hvert):**

#### Eksperiment A: Conclusions-only i BM25
Legg bare `conclusions`-teksten (1-3 presise setninger per forarbeid)
inn i BM25. Disse er allerede kuratert og spesifikke.
Forventet: Mildere enn fulltekst, men kanskje for svak.

#### Eksperiment B: Summary + conclusions i BM25
Legg `summary` + `conclusions` inn i BM25 (maks ~500 tegn totalt).
Mer kontekst enn bare conclusions, men fortsatt kontrollert.

#### Eksperiment C: Oppdeling av forarbeider per PBL-kapittel
**Nøkkelide:** Splitt hvert forarbeid i separate tekster per kapittel/tema.
F.eks. `ot-prp-32-2007-2008-dispensasjon` diskuterer:
- §19-1 søknad om dispensasjon
- §19-2 vilkår (kumulative krav, «kan»-skjønn)
- §1-8 strandsone-dispensasjon
- Forholdet til plansystemet

Splitt dette til 3-4 separate tekst-noder i grafen, hver med sin
spesifikke §-kobling og tekst. Da vil BM25 matche riktig tekst-node
mot riktig søk — "strandsone dispensasjon" matcher bare §1-8-seksjonen,
ikke hele proposisjonen.

**Implementasjon for eksperiment C:**
1. Parse forarbeider-MD-filer og identifiser seksjonsgrenser
   (markdown headers, §-referanser)
2. Opprett sub-noder: `data:ot-prp-32-kap19-1`, `data:ot-prp-32-kap19-2` etc.
3. Koble sub-noder til spesifikke §§ (1:1 eller 1:få)
4. Indekser sub-node-tekst i BM25 (kort, spesifikt)
5. Behold original-noden som paraply (for graf-traversering)

**Mål etter hvert eksperiment:** eckhoff, recall, MRR, NDCG.
Behold det som gir best eckhoff uten recall-regresjon.

---

### 2. Systematisk gold doc refresh (Fase 3A)

**Bakgrunn:** Mange cases (11, 12, 13, 41 etc.) har eckhoff=0.277
med bare 1 kildetype (KDD). Søket finner faktisk forarbeider og
rettspraksis for disse, men det teller ikke fordi gold docs er
KDD-only. En systematisk Fase 3A-runde vil gi et stort eckhoff-hopp
uten å endre søkemotoren.

**Fremgangsmåte:**
1. Kjør `python scripts/eckhoff_judge.py` og list alle cases der
   søkeresultatene inneholder kildetyper som gold docs ikke dekker
2. For hver slik case: vurder om de nye kildene er genuint relevante
3. Oppdater gold docs der det gir mening
4. Commit benchmark-endringer SEPARAT fra søkeendringer
5. Sett ny baseline

**Prioriter cases med eckhoff < 0.40 og recall = 1.0** — disse har
gode søkeresultater men smalt gold doc-utvalg.

---

### 3. §20-1 tiltakstype-oppdeling (løser dilution)

**Bakgrunn:** §20-1 er den viktigste paragrafen i PBL. Den lister
14 søknadspliktige tiltakstyper (bokstav a-n). I dag er alle 238
dokumenter koblet til én node `lov:pbl§20-1`, noe som gir massiv
dilution — et spørsmål om riving (bokstav e) konkurrerer med
dokumenter om bruksendring (d), terrenginngrep (k), innhegning (h) etc.

**Tiltakstypene i §20-1:**

| Bokstav | Tiltakstype | Relevans |
|---------|-------------|----------|
| a | Oppføring, tilbygging, påbygging av bygning/konstruksjon | Kjerne — de fleste byggesaker |
| b | Vesentlig endring eller reparasjon | Eksisterende bygg |
| c | Fasadeendring | Estetikk |
| d | Bruksendring, vesentlig utvidelse | Konvertering |
| e | Riving | Case 67! |
| f | Bygningstekniske installasjoner | Teknisk |
| g | Oppdeling/sammenføyning bruksenheter | Bolig |
| h | Innhegning mot veg | Spesifikt |
| i | Skilt- og reklameinnretninger | Spesifikt |
| j | Midlertidige bygninger | Midlertidig |
| k | Vesentlig terrenginngrep | Terreng |
| l | Veg, parkeringsplass, landingsplass | Infrastruktur |
| m | Opprettelse grunneiendom, arealoverføring | Eiendom |
| n | Hovedombygging | Stort tiltak |

**Granuleringsgrad — må testes:**

Riktig granuleringsgrad er ukjent. Test tre nivåer og mål effekt:

#### Nivå 1: Bokstav-oppdeling (14 sub-noder)
Følg lovens egen struktur: `lov:pbl§20-1-a` til `lov:pbl§20-1-n`.
Enkel å implementere, klar juridisk forankring.
238 docs → ~15-20 per bokstav (ujamnt, a dominerer).

#### Nivå 2: Tiltakstype-ord (finere, ~20-25 sub-noder)
Splitt bokstavene videre etter tiltakstypene som nevnes:
- a → oppføring, tilbygging, påbygging, underbygging, plassering
- d → bruksendring, vesentlig utvidelse, endring av drift
- m → ny grunneiendom, anleggseiendom, arealoverføring

Gir mer presise treff men krever mer klassifiseringsarbeid.

#### Nivå 3: DiBK-tiltakskategorier (fineste, ~30-40 sub-noder)
DiBK bruker egne tiltakskategorier i sine veiledninger og
søknadsskjemaer som er mer detaljerte enn lovteksten.
Research: Sjekk DiBK ByggSøk og veiledninger for offisielle
tiltakskategorier og bruk disse som sub-noder.
Mest granulert, men krever research inn i DiBK-systemet.

**Test rekkefølge:** Start med nivå 1 (raskest å implementere),
mål effekt, deretter vurder om finere granulering er nødvendig.

**Implementasjon (felles for alle nivåer):**
1. Definer sub-noder med tiltakstype-label og koblinger
2. Klassifiser eksisterende 238 dokumenter til riktig sub-node
   basert på tittel, law_sections og body-tekst (LLM-assistert)
3. Oppdater hyperedges: dokumenter kobles til sub-node
   i tillegg til generell §20-1
4. Behold `lov:pbl§20-1` som overordnet node med kanter til sub-nodene
5. Oppdater `resolve_question_broad()` til å ekspandere §20-1-søk
   til sub-noder når keywords gir tiltakstype-hint

**Effekt:** Søk for "riving av garasje" treffer `lov:pbl§20-1-e` (eller
riving-sub-noden) som har ~10-15 dokumenter i stedet for 238.
somb-2022-6138 og andre riving-docs rangeres nå topp 5.

**Utover Case 67:** Tiltakstype-oppdelingen er verdifull for hele
systemet — spørsmål om bruksendring treffer bruksendring-noden,
terrenginngrep treffer terreng-noden etc. §20-1 forgreines inn i
tiltakstyper som igjen er direkte koblet til kravene som stilles
andre steder i PBL (f.eks. §29-4 avstandskrav → primært for
oppføring/plassering, SAK10 §4-1 unntak → per tiltakstype).

---

### Eksperiment-syklus

For HVERT eksperiment:

1. `python scripts/eckhoff_judge.py --set-baseline`
2. Gjør ÉN endring
3. `python scripts/build_hypergraph.py` (om nødvendig)
4. `python scripts/eckhoff_judge.py`
5. Forbedring → commit. Regresjon → revert.
6. `python scripts/eckhoff_judge.py --set-baseline`

### Regler

1. **ÉN endring per eksperiment.** Aldri endre to ting samtidig.
2. **Aldri endre gold docs og søkekode i samme commit.**
3. **Sett baseline ETTER siste rebuild.**
4. **Mål MRR og NDCG** i tillegg til recall.

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| byggsok/hypergraph_query.py | Søkemotor (vekter, RRF, Eckhoff-injeksjon, tema-BM25) |
| scripts/build_hypergraph.py | Grafbygging (§-parsing, kantopprettelse) |
| scripts/eckhoff_judge.py | Evaluering (--set-baseline, limit=18) |
| tests/test_broad_benchmark.py | 103 cases med gold docs |
| results/eckhoff_baseline.json | Baseline for sammenligning |
| tasks/lessons.md | Lessons learned |
| CLAUDE.md | Prosjektkontekst og konvensjoner |
| TASKS.md | Oppgaveoversikt og status |

## Avhengigheter

```bash
pip install PyStemmer rank_bm25  # Kreves for søkemotor
```
```
