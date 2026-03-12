# Designlogg: Søk og klassifisering

> Register over problemer, analyser og designvalg i søk- og
> klassifiseringssystemet. Oppdateres ved funn og endringer.
> Bruk dette som kravspesifikasjon ved eventuell arkitekturmigrering.

---

## Problem 1: Flate §§-titler gir feilklassifisering

**Dato:** 2026-03-12
**Commit:** `bbd6bfa` (branch `claude/test-pbl-categorization-zVx03`)
**Status:** Løst

### Problemet

Klassifiseringskonteksten var en flat liste med alle 489 §§-titler
(~5000 tokens). LLM-en måtte matche spørsmål mot tittel alene.
Mange titler er for generiske til å disambiguere:

| Paragraf | Tittel | Faktisk innhold |
|----------|--------|-----------------|
| §1-7 | "Felles behandling av plan- og byggesak" | Rammetillatelse kan følge reguleringsplanforslaget |
| §11-9 | "Generelle bestemmelser til kommuneplanens arealdel" | Plankrav: krav om reguleringsplan for visse arealer |
| §12-1 | "Reguleringsplan" | Vesentlige virkninger krever reguleringsplan |
| §31-4 | "Kommunens adgang til å gi helt eller delvis unntak fra krav" | UU-unntak ved tiltak på eksisterende bygg |

### Testede strategier

| Strategi | Tokens | Treffsikkerhet (7 spørsmål) | Problem |
|----------|--------|---------------------------|---------|
| A: Flat §§-liste | ~5000 | ~40% | Vage titler, ingen hierarki |
| B: Tostegs (kapittel → §§) | ~1520 | 100% | Ekstra Bash-kall |
| C: Hybrid enstegs (kap + §-numre) | ~1650 | ~60% | Kan ikke velge mellom §§ uten titler |
| D: Kuraterte kapitler enstegs | ~720 | ~60% | Store kapitler (18§§) mister oppløsning |

**Nøkkelinnsikt:** Strategi D (enstegs kuratert) fungerer for spørsmål
der nøkkel-§§ er annotert i kapittelnøkkelordene (f.eks. strandsone→§1-8),
men feiler for store kapitler som Kap 11 (18§§) og Kap 12 (18§§) der
generiske titler som "Generelle bestemmelser" skjuler kritisk innhold.

### Valgt løsning: Trestegs med lovtekst-lesing

```
Steg 1: Kapitteloversikt med kuraterte nøkkelord (~1175 tok)
  → LLM velger 3-5 kapitler
Steg 2: Berikede §§ for valgte kapitler (~500-800 tok)
  → Titler + kryssreferanser + nøkkelord fra lovtekst
  → LLM velger 1-8 spesifikke §§
Steg 3: Full lovtekst for valgte §§ (~1000-2000 tok)
  → LLM leser juridisk substans, ikke bare titler
```

**Totalt:** ~2800-3500 tokens (under 5000-tak), mot 5000 for den flate listen.

### Hvorfor lovtekst-lesing er bedre enn keyword-engineering

Manuelt kuraterte nøkkelord (som "vesentlige virkninger" for §12-1)
er ikke skalerbare — vi kan ikke forutse hvilke termer som er relevante
for alle mulige spørsmål. Ved å lese selve lovteksten får LLM-en
tilgang til den juridiske substansen automatisk.

### Testresultater

Spørsmål testet med korrekt klassifisering:

1. "Kan rammesøknad behandles før reguleringsplan er godkjent?"
   - Krever: §1-7, §12-15, §12-4, §21-4, §21-7
   - Flat liste mister §1-7 (vag tittel), §12-4, §21-7
   - Trestegs finner alle 5

2. "Vil nybygg av bolig kunne gjøres om det bare er kommuneplan?"
   - Krever: §11-6, §11-7, §11-9, §11-10, §12-1, §20-1
   - Flat liste mister §11-9 (plankrav!) og §11-10
   - Trestegs finner alle 6, inkludert "vesentlige virkninger" i §12-1

3. "Kan jeg bygge garasje i strandsonen uten å søke?"
   - Krever: §1-8, §20-5, §19-2, SAK10 §4-1
   - Begge strategier finner disse (tydelige titler)

4. "Kan kommunen kreve UU ved bruksendring av eksisterende bygg?"
   - Krever: §29-3, §31-2, §31-4, §20-1, TEK17 §12-1
   - Flat liste mister §31-4
   - Trestegs finner alle via steg 2 nøkkelord

5-7. Ytterligere tester (nabovarsel, dispensasjon i strandsone, etc.)

### Krav til fremtidig arkitektur

Enhver ny klassifiseringsarkitektur MÅ:

- [ ] Bruke lovens hierarki (Del → Kapittel → §) — flat liste fungerer ikke
- [ ] Gi tilgang til lovtekst, ikke bare titler
- [ ] Håndtere kryss-del-spørsmål (plandel + byggesaksdel + forskrift)
- [ ] Holde seg under ~5000 tokens for klassifiseringskontekst
- [ ] Fange §§ med generiske titler via kontekstuell informasjon

---

## Problem 2: Keyword-ekstraksjon er ikke systematisk

**Dato:** 2026-03-12
**Status:** Akseptert risiko (løst av lovtekst-lesing)

### Problemet

Steg 2 bruker `_extract_legal_terms()` med en hardkodet liste av
~45 juridiske termer. Termer som ikke er i listen blir ikke fanget.

Eksempel: "større bygge-" ble lagt til manuelt etter at vi oppdaget
at §12-1 inneholder "større bygge- og anleggstiltak" som er kritisk
for plankrav-vurdering.

### Hvorfor dette er akseptabelt

Steg 3 (lovtekst-lesing) kompenserer: LLM-en leser full lovtekst og
finner alle relevante termer uavhengig av keyword-listen. Keyword-
listen i steg 2 er en "hint" for å velge riktige §§, ikke den eneste
informasjonskilden.

### Krav til fremtidig arkitektur

- [ ] Keyword-ekstraksjon bør være automatisk (TF-IDF, NER, eller embedding)
- [ ] Alternativt: lovtekst-lesing gjør keyword-ekstraksjon overflødig

---

## Problem 3: (Plass for fremtidige problemer)

**Dato:**
**Status:**

### Problemet

### Analyse

### Løsning

### Krav til fremtidig arkitektur

---

## Kravregister (akkumulert)

Samlet liste over krav identifisert gjennom alle problemer.
Bruk denne som sjekkliste ved arkitekturmigrering.

### Klassifisering

1. **Hierarkisk kontekst** — bruk Del → Kap → § (ikke flat liste)
2. **Lovtekst-tilgang** — LLM må kunne lese lovtekst, ikke bare titler
3. **Kryss-lovverk** — må håndtere PBL + SAK10 + TEK17 samtidig
4. **Token-budsjett** — klassifisering ≤5000 tokens
5. **Generiske titler** — må disambigueres (nøkkelord, refs, eller lovtekst)

### Søk (resolve_question_broad)

6. **Tre kanaler** — graf-traversering + §-referansesøk + keyword-søk
7. **Additiv scoring** — dokumenter funnet av flere kanaler rangeres høyest
8. **Adaptiv cutoff** — gap-basert (30%) med 5-15 dokumenter
9. **Tier-system** — full innhold (T1), snippet (T2), metadata (T3)
10. **Seksjonsbalanse** — hver klassifisert § bør ha representasjon i resultater

### Operasjonelt

11. **Ikke bruk subagenter** for spørsmålsoppslag (>25k token-grense)
12. **Ikke kast tier-innhold** — print alt i hovedkontekst
13. **Konklusjonsbevisst ekstraksjon** — head+tail for å fange konklusjoner
