# Autoreason pilot-review — Case 17

**Dato**: 2026-04-18
**Branch**: `claude/continue-previous-task-XmJm8`
**Artefakt**: `scripts/autoreason_loop/results/gold_docs/pilot_case_17.json`
**LLM-rolle**: Claude Code (manuell kjøring, alle roller)

## Formål

Fase 1 av autoreason-rulleringen: kjør én turnering manuelt, inspiser
output, avgjør om kvaliteten av rasjonaler og sitater rettferdiggjør
skalering til 5-case kalibrering (Fase 2).

## Case

- **Spørsmål**: «Er det søknadsplikt for å bygge en bod under 15 m² i egen hage?»
- **Sections**: `lov:pbl§20-5`, `lov:sak10§4-1`
- **Gold docs (før)**: 5 dokumenter (3 KDD + 1 forarbeid + 1 KDD)
- **Klassifisering**: Valgt fordi den er i foreslått canary-sett OG har
  tydelige Lag 2-dekningshull (missing=`[circular, guidance]`,
  §-refinement=0).

## Resultater

### Validering

| Sjekk | Resultat |
|-------|----------|
| Alle 4 verbatim-sitater grounded | PASS |
| 4/4 audit-entries valide | PASS |
| Coverage-composite forbedret | PASS (+0.169) |
| Eckhoff-tier forbedret | PASS (+0.250) |
| §-refinement forbedret | PASS (+0.500) |

### Blindet turnering

| Kandidat | Borda | Plass |
|----------|-------|-------|
| AB (synthesis) | 8 | 1 |
| B (adversarial) | 7 | 2 |
| A (incumbent) | 3 | 3 |

Ingen dommer rangerte incumbent først. B tapte på at kdd-2014-14-1518-7
(campingplass-fokus) er perifer til bod-spørsmålet — AB sin mer
konservative merge vant.

### Coverage-delta (Lag 2)

| Metrikk | A | AB | Delta |
|---------|---|------|-------|
| eckhoff_tier_coverage | 0.500 | 0.750 | +0.250 |
| authority_balance_ratio | 0.200 | 0.125 | **-0.075** |
| temporal_recency | 0.700 | 0.700 | 0.000 |
| section_refinement_rate | 0.000 | 0.500 | +0.500 |
| **composite** | **0.350** | **0.519** | **+0.169** |

## Observasjoner

### 1. Grounding-valideringen fungerer — men er kritisk

Alle 4 verbatim-sitater fantes ordrett i kildedokumentene. Men én
ble borderline: `kdd-2014-14-1518-7` sitatet er 82 tegn (over 20-terskelen)
men avkortet midt i setningen («...kan gjelde for»). Hvis jeg hadde
valgt et hallusinert sitat, ville modulen fanget det. **Men modulen
fanger ikke semantisk presisjon** — et ordrett sitat kan fortsatt
være tatt ut av kontekst.

→ **Mitigering for Fase 2**: Krev at sitat er en fullsetning
(ender på `.`, `?`, `!`) ELLER er minst 60 tegn. Legg til i `grounding.py`.

### 2. Authority balance falt — viktig varsel

Å legge til circular (h-1-10) + 2 ekstra KDD skjevstilte balansen mot
lav-tier (-0.075). Composite-gevinsten (+0.169) skjulte dette.

**Dette er en reell Goodhart-risiko**: Hvis autoreason optimiserer
mot composite, kan den over-spekke med enkle KDD-adds som løfter
Eckhoff-tier-dekning *uten* å forbedre juridisk balansering.

→ **Mitigering for Fase 2**: Krev at authority_balance ikke faller
mer enn 0.05 uten eksplisitt begrunnelse fra kritiker.

### 3. Section-refinement ga størst enkeltgevinst

Å legge til `lov:sak10§4-1-a` (frittliggende bygning) doblet
§-refinement-score fra 0.0 til 0.5. Dette er en strukturell endring
som ikke krever noen dokumenttillegg — bare bedre klassifisering.

→ **Observasjon**: Autoreason er særlig effektiv på
klassifiserings-fine-tuning. Foreslår at §-refinement behandles som
egen target (adskilt fra gold-doc-additions), siden det er en billig
og lav-risiko endring som dramatisk forbedrer retrieval-presisjon.

### 4. Dommerpanelet delte seg meningsfullt

De tre dommer-perspektivene (precision/recall/Eckhoff-authority) ga
ikke uniform rangering — B vant recall-dommeren, V1/AB vant de to
andre. Dette er Borda-teorems ideelle case: ingen kandidat er best
på alt, og median-valget er ofte riktig.

Hvis alle tre dommerne gav identisk rangering, ville det vært et
blinding-fail (dommerne samordner) eller meningsløs panel (ingen
tradeoffs). At de delte seg validerer diversitets-prompts.

### 5. Konvergens krever flere iterasjoner

Én iterasjon nådde ikke streak-konvergens (Borda 8-7-3 er ikke en
unanimous A-seier). I full drift ville AB blitt ny A og neste
iterasjon kjørt. For pilot ble dette stoppet etter én iterasjon.

→ **Observasjon for Fase 2**: 3-iter maks for pilot er sannsynligvis
nok — mer enn det indikerer at problemet er for ustrukturert eller
at dommerne er støyete.

## Kostnadsestimat

For automatisert kjøring (Sonnet overalt):
- 1 adversarial call (~3k tokens in, ~2k out): ~$0.04
- 1 synthesis call: ~$0.04
- 3 judge calls: ~$0.06
- **Per iterasjon**: ~$0.14
- **Full run (3 iter maks)**: ~$0.42

For 115 cases × ~$0.40 = ~$46. For canary-ekskludering (95 cases) = ~$38.
Overkommelig for sjelden kjøring.

## Anbefalinger for Fase 2

1. **Skill ut §-refinement som egen target**. Den gir størst enkeltgevinst
   og har minimal risiko (ingen gold-doc-endringer).

2. **Legg til `authority_balance_guard`**: forkast forslag som faller
   mer enn 0.05 uten eksplisitt kritiker-begrunnelse.

3. **Stram grounding-regel**: sitat må være fullsetning eller ≥60 tegn.

4. **Fase 2-batch**: 5 cases med varierende gap-profil. Ikke bare
   Eckhoff-cases; inkluder 1-2 «lette» cases der vi forventer at A
   vinner (sanity-sjekk at autoreason ikke endrer ting uten grunn).

5. **Kjør stabilitet (core/stability.py) på samme case 3× med ulike
   seeds**. Pilot-caset kjørte kun én gang; uten varians-måling vet
   vi ikke om dette var én heldig kjøring.

6. **Mål Fleiss' κ mellom dommerne på batch-nivå**. I pilot så jeg
   bare kvalitativt at de delte seg meningsfullt — trenger kvantitativt
   tall over flere cases for å validere blinding.

## Konklusjon

Pilot validerer premissen: autoreason-mønsteret produserer grundig-
begrunnede, sitat-forankrete forslag som forbedrer måleflatene. Men
pilot avdekket også to risikoer (authority-skjevhet, semantisk
sitat-presisjon) som må lukkes før Fase 2.

**Anbefaling**: Fortsett til Fase 2 med modifikasjonene over.
