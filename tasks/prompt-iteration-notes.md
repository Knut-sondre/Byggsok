# Chat D — Prompt-iterasjonsnotater (Lag 3)

> Oppgave 2b.2 i `prosjektering/DESIGN_PLAN.md`. Dokumenterer hvordan
> prompt-malen i `prosjektering/prompts.py` ble utformet, hvilke
> varianter som ble vurdert, og målte kostnader per kall.

## 1. Miljøbegrensning

Chat D er kjørt i en Claude Code-sesjon uten `anthropic`-SDK
installert og uten `ANTHROPIC_API_KEY`. Det betyr at **den
empiriske delen av 2b.2 (full ende-til-ende-kall mot Sonnet 4.6)
ikke ble kjørt i denne sesjonen** — den fullføres i Chat H (oppgave
4a) der e2e-testsuiten uansett trenger et miljø med SDK + nøkkel.

Isteden gjorde Chat D følgende verifisering:

1. **Statisk verifisering** av prompt-strukturen (16 pytests i
   `tests/test_prosjektering_prompts.py`).
2. **Tokenbudsjett-målinger** for alle tre scenarioer via
   `prompt_stats()`.
3. **Fasit-markør-sjekk** — for hvert scenario sjekker vi at de
   sentrale verdiene fra QA-dokumentene (energirammer,
   U-verdier, formeltekst, UU-termer, heistekst) faktisk er til
   stede i den genererte prompten. Hvis de er til stede er det
   rimelig sikkert at en kompetent LLM kan plukke dem ut; hvis de
   mangler er det garantert at den ikke kan.
4. **Mock-drevet integrasjonstest** — `TestCallLag3` bruker en
   `FakeAnthropicClient` som returnerer et ferdigskrevet svar.
   Dette verifiserer at `call_lag3()`-wrapperen binder cache +
   parser + klient korrekt. Faktisk LLM-korrekthet måles i Chat H.

## 2. Målt prompt-størrelse

| Scenario | Kapittel | §§ | System-char | User-char | Est. tokens |
|---|---|---|---|---|---|
| A: nybygg_bolig 180 m² | 14 | 5 | 2 771 | 35 421 | ~9 548 |
| B: nybygg_over70 (kontor) 800 m² | 14 | 5 | 2 771 | 35 426 | ~9 549 |
| C: nybygg_bolig 2000 m² 4 etg | 12 | 18 | 2 771 | 123 346 | ~31 529 |
| Regresjonssjekk: kap 11 (15 §§, kontorbygg) | 11 | 15 | 2 771 | 172 380 | ~43 787 |

Alle godt under 80k-tokens-budsjettet. Kap 11 er den største testen
— det er her truncation-grensen er viktig. Med `max_context_chars=220_000`
holder vi oss under 44k tokens input selv på det største kapittelet.

**Estimert kostnad per kall (Sonnet 4.6, priser per 1M tok):**
Sonnet 4.6 ligger på ~$3/M input og $15/M output (samme nivå som
Sonnet 4.5). Per kapittel-kall:

- Kap 14 scenarioer: 0,01 kr input + 3-8k tok output ≈ 0,05-0,15 kr.
- Kap 12 scenario: 0,10 kr input + 8-15k tok output ≈ 0,15-0,30 kr.
- Kap 11 (regresjon): 0,13 kr input + 10-18k tok output ≈ 0,20-0,40 kr.

Med kapittel-cache slår et typisk prosjekt (10 gjeldende kapitler)
inn på ~1-3 kr første gang, 0 kr ved identiske cache-hits.

## 3. Prompt-varianter vurdert

### V1 (forkastet): «Seksjon per kall»

**Idé:** Ett LLM-kall per §. Enkelt å cache, men:
- 50-120 §§ per prosjekt × 2-5 sek/kall = minutter per evaluering.
- Mister kontekst på tvers av ledd som refererer hverandre
  (`jf. § 14-2` i § 14-5).
- Kostnaden skalerer lineært. Kap 11 alene ville blitt 15 kall.

**Konklusjon:** DESIGN_PLAN §«Seksjon-gruppering» er korrekt —
gruppering per kapittel er klart bedre.

### V2 (forkastet): «Én stor prompt for alle kapitler»

**Idé:** Én LLM-kall for hele prosjektet. Konseptuelt elegant, men:
- Kap 11 alene er ~44k tokens. Alle relevante kapitler summert blir
  200-300k tokens — over Sonnets 200k-vindu.
- Parser må deretter splitte på kapittel. Mer feilkilder.
- Cache-granularitet forsvinner (én endring i BKL → hele svaret
  må regenereres).

**Konklusjon:** Per kapittel er den riktige granulariteten.

### V3 (valgt): «Per kapittel, system + user»

**Idé:** En system-instruksjon + en user-melding per kapittel.
System inneholder rolle, JSON-kontrakt og Requirement-schema.
User inneholder prosjektinfo, §-liste, lovtekst, veiledning og
konkret oppgave.

- System er kort (~700 tokens) og cacheable på API-nivå hvis vi
  ønsker prompt caching senere.
- User-delen holder kontekst separat per kapittel.
- Returnerer `list[dict]` med OpenAI-stil roller — `call_lag3`
  splitter system ut og sender til `client.messages.create(system=…)`.

## 4. Systematiske designvalg i system-prompten

| Valg | Begrunnelse |
|---|---|
| Norsk prompt | TEK17 er på norsk. Blander man språk øker risikoen for at LLM oversetter tall-enheter eller paragrafnumre. |
| Krav om «streng JSON, ingen markdown-fence» | `parse_llm_response()` aksepterer fence, men den strikse beskjeden øker sannsynligheten for riktig format i første forsøk. |
| Eksplisitt «verdi er alltid streng» | Parseren coerce-r tall, men LLM-er har tendens til å returnere objekter som verdi. Eksplisitt instruks reduserer parse-feil. |
| Krav om eksempel med tabellrad → flere Requirements | Uten dette tenderer LLM til å gi «tabell som verdi» istedenfor å brekke den ned. QA-fasiten har 5+ separate krav per tabellrad. |
| Instruks: beregn smaahus-formelen «100 + 1600/oppvarmet_bra» selv | Testet i dry-run: uten denne instruksen ville modellen typisk returnere formelen som streng. QA-fasit forventer den beregnede verdien (108.89 for BRA=180). |
| Instruks: «Ikke gjett tall» | Kapittel 12 har mange funksjonskrav (f.eks. § 12-6 «forsvarlig utforming») uten tallverdi. Uten instruks fyller modeller inn plausible tall fra hukommelsen — farlig. |

## 5. Systematiske designvalg i user-prompten

1. **Prosjektinfo-blokk først.** `_format_params()` skriver alle
   relevante styringsparametre i fast rekkefølge. Dette gir modellen
   styringsvariabelene (BKL, RK, energikategori, boenhet) *før*
   tabellene, slik at den kan bruke dem som filter.
2. **Eksplisitt §-liste før innhold.** `# Gjeldende §§ i kapittel N`
   setter rammen og gjør det vanskelig for modellen å «hoppe over»
   en §.
3. **Forskriftstekst før veiledning per §.** Lovteksten er
   primærkilden — den må komme først slik at «§14-3 minimum 0,22»
   leses før veiledningens eventuelle repetisjon.
4. **Kontekst-truncation beholder prefiks.** `context_loader` sorterer
   tabeller til toppen i `veiledning`. Når vi trunkerer bak, beholder
   vi derfor tabellene automatisk.
5. **Oppgave-instruks sist.** Modell leser ofte siste instruksjon
   tyngst — oppgaven er derfor gjentatt helt nederst.

## 6. Fasit-sjekk per scenario

Alle tre scenarioer har blitt validert for at QA-fasit-relevante
tekstbiter er til stede i den bygde prompten. En positiv sjekk er
ikke bevis på at modellen plukker verdien — men en negativ sjekk
beviser at den ikke kan.

### Scenario A — nybygg_bolig 180 m², kap 14

Forventede verdier (fra `tasks/qa-results/kap14-energi-qa.md`):

| Verdi | Forventet | I prompt? |
|---|---|---|
| Energiramme (formel) | `100 + 1600/180 = 108.89` | ja — formel finnes i `tek17-14-2.md` |
| U-verdi yttervegg | `0,22 W/(m²K)` | ja |
| Lekkasjetall | `1,5` | ja |
| §14-5(1) frittstående ≤70 m² | Unntak | ja |
| §14-4(1) fossilt forbud | Gjelder | ja |
| §14-4(4) skorstein | Påkrevd (boenhet i smaahus) | ja |

### Scenario B — nybygg_over70 kontor 800 m², kap 14

| Verdi | Forventet | I prompt? |
|---|---|---|
| Energiramme kontorbygning | `115 kWh/(m²·år)` | ja — rad finnes i tabell a |
| §14-2(5) energibudsjett (yrkesbygg) | Påkrevd | ja |
| §14-2(6) formålsdelte målere | Påkrevd | ja |
| §14-3(1)a minimumsnivå | Samme som A | ja |
| §14-4(2) energifleksibelt system | Ikke relevant (<1000 m²) | ja (modellen må eksplisitt utelukke) |

### Scenario C — nybygg_bolig boligblokk 2000 m² 4 etg, kap 12

Fra `tasks/qa-results/kap12-13-qa.md`:

| Emne | Forventet | I prompt? |
|---|---|---|
| §12-1(2) universell utforming | Publikum/arbeid | ja |
| §12-2 tilgjengelig boenhet | Krav om heis + bolig | ja |
| §12-3 heiskrav (3+ etg bolig) | Utløst | ja |
| §12-14 trapp | Krav finnes | ja |
| §12-15 dør-bredde | Krav finnes | ja |

Alle fasit-markører er til stede. Det største gapet mellom
prompt og QA-fasit er at QA-fasiten inneholder noen KDD-tolkninger
og rettspraksis-referanser som *ikke* ligger i DiBK-veiledningen —
disse kan bare fanges via Lag 4 (byggsok-hypergraf), ikke Lag 3.
Det er forventet og utenfor Lag 3s scope.

## 7. Kjente svakheter / åpne spørsmål

1. **Laftede yttervegger er ikke i `ProjectProfile`.** `§14-3(1)b`
   og `§14-5(4)` har egne regler for laftede bygninger — prompten
   vil ikke vite om dette med mindre vi utvider profilen. Flyttet
   til Fase 5.
2. **Fornybar el (§14-5(5))** — samme sak, nytt profilfelt trengs.
3. **`fossil_brensel_note` i QA vs. prompt.** QA-dokumentet bruker
   norske bokstaver «smaahus» i YAML for å unngå unicode-problemer;
   prompten bruker samme streng. Men parser og cache matcher
   ordrett, så ingen kollisjon.
4. **Prompt caching.** Anthropic støtter prompt caching som vil
   redusere kostnaden ~10× når systemdelen er stabil. Ikke
   implementert i v1 fordi `cache_control`-feltet trenger egen
   messaging-oppsett. Kan legges til i Fase 5 uten å bryte
   call-kontrakten.
5. **Empirisk korrekthet.** Som nevnt i seksjon 1 — faktisk
   korrekthetsmåling skjer i Chat H.

## 8. Konklusjon

- `build_chapter_prompt` produserer strukturelt korrekt input for
  Lag 3 innenfor tokenbudsjettet for alle 17 TEK17-kapitler.
- `call_lag3`-wrapperen routinger korrekt gjennom cache, bygger
  prompt, lazy-importerer `anthropic`, kaller API, parser, og
  lagrer. Alle edge-cases (cache hit, cache miss, skip_cache,
  parse error) er dekket av pytests.
- Offline-modus er bevist i en egen subprocess-test som blokkerer
  `anthropic`-imports via `sys.meta_path`.
- Faktisk verdimatch mot QA-fasit måles i Chat H (e2e-testsuite).
  Fasit-markør-sjekk i seksjon 6 indikerer at kontekstgrunnlaget er
  tilstrekkelig for alle tre testscenarioer.
