# Oppgave: Automatisk feedback-loop for dokumentoppslag

## Bakgrunn

Byggsok er en hypergraf over norsk byggesakslovgivning som kobler tolkningsuttalelser, lovtekster og forskrifter til paragrafer i PBL, SAK10 og TEK17. Systemet bruker LLM-klassifisering (Claude Code klassifiserer selv) for å mappe bruker-spørsmål til relevante lovparagrafer, og deretter rangerer dokumenter via en tredimensjonal scoring.

## Nåværende flyt (fungerer, men har en svakhet)

Når et spørsmål stilles:

1. **Klassifisering**: Claude Code leser listen over 489 paragrafer + 36 temaer og identifiserer 1-5 relevante paragrafer og 1-3 temaer
2. **Rangert oppslag**: `resolve_question_ranked(section_ids, theme_ids, keywords=...)` scorer dokumenter:
   ```
   score = paragraf-overlapp × 3 + relasjonstype × 2 + tema-match × 5
   ```
   Plus keyword-supplement som søker i text_snippet/label (+2 per keyword-treff)
3. **LLM leser topp 3-5 dokumenter** og svarer brukeren

### Scoringsdetaljer

- **Paragraf-overlapp**: Hvor mange klassifiserte §§ dokumentet er koblet til (×3)
- **Relasjonstype**: `tolker`=3, `hjemmel`=2, `utfyller/veileder/anvender`=1, `refererer`=0 (×2)
- **Tema-match**: Antall klassifiserte temaer som matcher dokumentets tags (×5)
- **Keyword-bonus**: Søker i text_snippet (3000 tegn) og label-feltet (+2 per treff, +1 for allerede-scorede docs)
- **Keyword-only docs**: Lagt til med `keyword_only: True`, score = `kw_hits × 2`
- **Fallback**: Hvis toppresultat har score ≤ 2, faller tilbake til fullt oppslag via `resolve_sections()`

### Testresultater (10 caser)

| Metode | Recall | Precision@5 | Beste rank |
|--------|--------|-------------|------------|
| Ren grep | 100% | 0% | 64.1 |
| Klassifisering alene | 92% | 55% | 1.4 |
| Kombinert (klass. + keywords) | 98% | 48% | 1.3 |

## Svakheten vi vil fikse

**Det finnes ingen feedback-loop.** Etter at topp-dokumentene er levert til LLM-en, gjøres ingen vurdering av om de faktisk besvarer spørsmålet. Hvis klassifiseringen bommer eller hypergrafen mangler koblinger, får brukeren et dårlig svar uten at systemet prøver bredere.

## Ønsket løsning: Automatisk retry med bredere søk

Implementer en mekanisme der LLM-en (Claude Code) kan vurdere om topp-dokumentene er relevante, og hvis ikke, trigge et bredere søk. Foreslått flyt:

### Steg 1: Første oppslag (eksisterende)
```python
results = hg.resolve_question_ranked(section_ids, theme_ids, keywords=keywords, limit=15)
```

### Steg 2: Relevansvurdering (NYTT)
LLM-en leser topp 3-5 dokumenter og vurderer:
- Besvarer disse dokumentene spørsmålet?
- Er det et gap mellom spørsmålet og det dokumentene handler om?

### Steg 3: Automatisk bredere søk (NYTT, kun hvis steg 2 sier "utilstrekkelig")
Hvis dokumentene er utilstrekkelige:
1. Utvid med flere paragrafer (naboparafer, relaterte kapitler)
2. Søk bredere med keywords via `hg.search(text=...)`
3. Sjekk keyword-only docs som ble filtrert bort av `limit=15`
4. Eventuelt re-klassifiser med mer kontekst

### Viktige designbeslutninger å ta

1. **Hvor bør relevansvurderingen skje?** I Python-koden (automatisk score-basert) eller i LLM-prompten (LLM vurderer selv)?
2. **Hva trigger bredere søk?** Lav score? Få resultater? LLM-vurdering? Kombinasjon?
3. **Hvor bredt skal retry-søket være?** Bare mer keywords? Naboparafer? Fullt `search()`?
4. **Maks antall retries?** 1 retry bør være nok for å unngå token-spiraler.

## Relevante filer

| Fil | Innhold |
|-----|---------|
| `byggsok/hypergraph_query.py` | `resolve_question_ranked()` — hovedmetoden som skal utvides |
| `byggsok/classifier.py` | `classification_context()`, `parse_classification()`, `theme_context()`, `parse_themes()` |
| `tests/test_methodology_comparison.py` | 10 testcaser med gold-standard docs, sammenligner grep/klassifisering/kombinert |
| `tests/test_hard_classification.py` | 8 vanskelige testcaser med hverdagsspråk |
| `tests/test_deep_classification.py` | 3 dype testcaser med indirekte koblinger |
| `tests/test_classification.py` | 15 standard testcaser |
| `CLAUDE.md` | Full prosjektdokumentasjon og spørsmålsruting-workflow |
| `tasks/plan-tema-konsept-integrasjon.md` | Eksisterende plan for fase 1-3 forbedringer (keyword-annotering, konsept-ekstraksjon, tema-inferens) |

## Hva som skal leveres

1. **Implementer feedback-loop** i `resolve_question_ranked()` eller som wrapper-funksjon
2. **Oppdater CLAUDE.md** med den nye flyten slik at fremtidige Claude Code-sesjoner bruker den
3. **Lag tester** som viser at feedback-loopen forbedrer resultatene for caser der førstegangs-oppslaget er utilstrekkelig
4. **Mål forbedringen** med de eksisterende 10 testcasene i `test_methodology_comparison.py`

## Kontekst fra eksisterende plan

Det finnes allerede en plan i `tasks/plan-tema-konsept-integrasjon.md` for videre forbedring:
- **Fase 1** (ikke startet): Keyword-annotering per seksjon i YAML-filer, utvide classifier-kontekst
- **Fase 2** (ikke startet): Konsept-ekstraksjon fra spørsmål + konsept→seksjon-lookup + merge
- **Fase 3** (ikke startet): Direkte tema/konsept-tilknytning for 222 isolerte seksjoner

Feedback-loopen er komplementær til disse fasene — den fikser problemet "hva gjør vi når første forsøk bommer" uavhengig av hvor god klassifiseringen er.

## Prinsipper

- **Minimalt token-forbruk**: Feedback-loopen bør ikke doble token-bruken for caser der første oppslag er godt
- **Ingen nye avhengigheter**: Bruk eksisterende infrastruktur
- **Testbar**: Resultatene skal kunne måles kvantitativt
- **Transparent**: Logg når feedback-loopen trigger bredere søk, slik at det er synlig for debugging
