# Pickup-prompt: Sesjon 41+ — Fase 5.6: QA + taksonomi for kap 7-10, 15-17

Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

```
Vi jobber med Byggsok/prosjektering — TEK17 prosjekteringsassistent.
Les prosjektering/DESIGN_PLAN.md (spesielt Fase 5-seksjonen nederst)
og tasks/qa-results/ (eksisterende QA-dokumenter for kap 11-14).

## Kontekst

Systemet har tre lag:
- Lag 1+2: Deterministisk (hvilke §§ gjelder for et prosjekt) — FERDIG
- Lag 3: LLM-kravresolusjon (konkrete kravverdier) — FERDIG for kap 11-14

Fase 5.2 (krav_type-taksonomi) og 5.4 (chunking) er ferdig.
Taksonomien dekker kun kap 11, 12, 13, 14. De resterende kapitlene
(7, 8, 9, 10, 15, 16, 17) mangler:
  1. QA-dokumenter (seksjon-for-seksjon med kravverdier i YAML)
  2. krav_type-taksonomi (kanoniske navn + aliaser)

## Oppgave: Fase 5.6 — QA + taksonomi for kap 7-10, 15-17

For hvert kapittel (prioritert: 15, 7, 8, 9, 10, 16, 17):

### Steg 1: Les lovtekst + veiledning
```python
from prosjektering.context_loader import ContextLoader
import json
cl = ContextLoader()
with open('data/lovdata_cache/tek17_sections.json') as f:
    data = json.load(f)
sids = [s['number'] for s in data['sections'] if s['number'].startswith('15-')]
context = cl.load_sections(sids)
for sid, ctx in context.items():
    print(f'\n=== §{sid}: {ctx.title} ===')
    print(ctx.lovtekst[:500])
    print('---VEILEDNING---')
    print(ctx.veiledning[:1000])
```

### Steg 2: Lag QA-dokument
Følg formatet i tasks/qa-results/kap14-energi-qa.md:
- Kapitteloversikt med relevante ProjectProfile-felt
- Seksjon-for-seksjon med kravverdier i YAML-blokker
- Hvert krav uttrykkbart som (section_id, krav_type, verdi, enhet)
- Testscenarioer (2-3 stk)
Skriv til tasks/qa-results/kap{N}-{navn}-qa.md

### Steg 3: Utvid taksonomien
Legg til kapittel_N-blokk i prosjektering/krav_type_taksonomi.yaml:
- kanoniske_navn: alle krav_type fra QA-dokumentet
- aliaser: sannsynlige LLM-varianter

### Steg 4: Test
Kjør python3 -m pytest tests/test_e2e.py -v
Verifiser at taksonomien laster korrekt:
```python
from prosjektering.prompts import get_canonical_krav_types
print(get_canonical_krav_types(15))
```

## Datavolumer per kapittel
- Kap 15 (Installasjoner): 15 §§, 91k chars — STØRST, gjør denne først
- Kap 7 (Naturpåkjenninger): 4 §§, 65k chars
- Kap 8 (Uteareal): 10 §§, 45k chars
- Kap 9 (Ytre miljø): 10 §§, 35k chars
- Kap 10 (Konstruksjon): 3 §§, 9k chars — enklest
- Kap 16 (Heiskontroll): 8 §§, 45k chars
- Kap 17 (Klima/livsløp): 1 §, 3k chars — trivielt

## Viktige regler
- Les ALLTID faktisk lovtekst, ikke stol på hukommelse
- Bruk eksakte ProjectProfile-feltnavn (se prosjektering/engine.py)
- Kap 5-6 og 18 er UTENFOR SCOPE (reguleringsplan / overgangsregler)
- Kap 1-4 har ingen kravverdier (kun prosedyrekrav)
- IKKE lag CLI eller andre Fase 5-oppgaver — kun QA + taksonomi

## Branch
Jobb på claude/tek17-phase-5-implementation-QW9cZ
Commit og push etter hvert kapittel.
```
