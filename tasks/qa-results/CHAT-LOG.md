# TEK17 Prosjekteringsassistent — Chat-logg

Samlet status for alle utviklingschatter (A–H) fra implementeringsplanen
i `prosjektering/DESIGN_PLAN.md`. Denne filen er "single source of truth"
for hvilke chatter som er ferdig, hva de leverte, og hvor leveransene bor.

> **NB — Kode vs. QA-dokumenter:** Chat A, B, C, D produserer **kode**
> som ligger i `prosjektering/` og `tests/`. Chat E, F, G produserer
> **QA-dokumenter** som havner her i `tasks/qa-results/`. Chat H
> kombinerer begge. Koden flyttes IKKE — den må ligge der Python
> finner den.

## Statusoversikt

| Chat | Oppgave | Type | Status | Leveranse |
|---|---|---|---|---|
| **A** | L1.1 + L1.2 — Lag 1 cleanup | [KODE] | ✅ Ferdig, merged | `prosjektering/engine.py`, `tek17_profiles.yaml` |
| **B** | 2a + 2c + 2d + 2f — Fase 2 infrastruktur | [KODE] | ✅ Ferdig, merged | `prosjektering/context_loader.py`, `parser.py`, `cache.py`, `engine.py`, `tests/test_prosjektering_fase2.py` |
| **C** | 2e — Romprogram-inferens | [KODE] | ✅ Ferdig, merged | `prosjektering/romprogram.py`, `romprogram.yaml`, `tests/test_romprogram.py` |
| **D** | 2b.1 + 2b.2 — Prompt-mal for Lag 3 | [KODE]+[MANUELL] | ⏳ Ikke startet | `prosjektering/prompts.py` (kommer) |
| **E** | 3a — Kap 11 brann QA | [MANUELL] | 🟡 Utført i claude.ai, venter kvalitetssjekk | `tasks/qa-results/kap11-brann-qa.md` (kommer) |
| **F** | 3b — Kap 14 energi QA | [MANUELL] | 🟡 Utført i claude.ai, venter kvalitetssjekk | `tasks/qa-results/kap14-energi-qa.md` (kommer) |
| **G** | 3c — Kap 12+13 QA | [MANUELL] | 🟡 Utført i claude.ai, venter kvalitetssjekk | `tasks/qa-results/kap12-13-qa.md` (kommer) |
| **H** | 4a — End-to-end testing | [KODE]+[MANUELL] | ⏳ Ikke startet, venter D+E+F+G | `tests/test_e2e.py` (kommer) |

---

## Detaljer per chat

### Chat A — Lag 1 cleanup

**Oppgaveid:** L1.1 + L1.2 (fra DESIGN_PLAN.md oppgavetabell)

**Leveranser:**
- **L1.1 — prosjekt_kontekst-akse (PBL § 31-2):** Introduserer fire
  eksplisitte verdier med juridisk forankring basert på
  KDD-tolkningsuttalelser og Prop. 64 L (2020-2021):
  - `nybygg` — Nytt byggverk, full TEK17
  - `hovedombygging` — § 31-2 1. ledd 2. punktum, full TEK17
    (KDD 19/6163-2: "gjennomgripende endringer så omfattende at
    hele byggverket i det vesentlige blir fornyet")
  - `endring_eksisterende` — Tiltak i eksisterende byggverk som
    ikke er hovedombygging
  - `bruksendring` — § 1-2 (5)
- **L1.2 — Kvalitetssjekk tiltakstype-mapping:** Verifiserte
  skjønnsmessige mappinger i `tek17_profiles.yaml`

**Filer endret i default:**
- `prosjektering/engine.py` — `prosjekt_kontekst: str | None`,
  `er_hovedombygging: bool`, auto-derivation-logikk
- `prosjektering/tek17_profiles.yaml` — `tiltakstype_kontekst_mapping`

**Commits:** `dedb13ec Lag 1 cleanup: prosjekt_kontekst-akse + tiltakstype QA`
**PR:** #238 (claude/lag1-cleanup-Td81Y → default)

---

### Chat B — Fase 2 infrastruktur

**Oppgaveid:** 2a + 2c + 2d + 2f

**Leveranser:**
- **2a ContextLoader:** Mapper seksjon-ID til DiBK-veiledningsfiler.
  Håndterer både enkeltfil (`tek17-12-5.md`) og mapper med
  subseksjoner (`tek17-11-8/{intro,ledd*,a-q}.md`). Prioriterer
  filer med "Preaksepterte ytelser" / "tabell" først.
- **2c Output-parser:** `Requirement`-dataclass og
  `parse_llm_response()` som tolker JSON-svar fra Lag 3-LLM.
  Støtter flere shape-varianter (flat liste, per-seksjon-dict,
  topp-nivå `requirements`-array).
- **2d Runtime-cache:** Cache per `(kapittel × parametersett)`
  med lokal JSON-lagring.
- **2f Offline-modus:** `--with-requirements`-flagg i `engine.py`.
  `EvaluationResult` fikk `requirements_resolved`, `requirements`,
  `requirements_note` slik at Lag 1+2 kan kjøre uten API-tilgang.

**Filer opprettet i default:**
- `prosjektering/context_loader.py`
- `prosjektering/parser.py`
- `prosjektering/cache.py`
- `tests/test_prosjektering_fase2.py`

**Filer endret:**
- `prosjektering/engine.py` — offline-flag, nye `EvaluationResult`-felt

**Commits:** `becb01e8 Fase 2 infrastruktur: kontekstlaster, parser, cache, offline-flag`
**PR:** #236 (claude/fase2-infra-wW1rC → default)

---

### Chat C — Romprogram-inferens

**Oppgaveid:** 2e (2e.1 + 2e.2)

**Leveranser:**
- **2e.1 Kode:** `Rom`- og `Romprogram`-dataclasses.
  `infer_romprogram(tiltakstype, bra, boenheter)` returnerer
  standardrom der alle rom er markert `må_bekreftes=True`.
  `merge_romprogram(inferred, user_provided)` håndterer
  brukeroverstyring.
- **2e.2 Standardrom-definisjon:** `romprogram.yaml` med standard
  rom per tiltakstype (nybygg_bolig, nybygg_over70,
  driftsbygg_under1000, osv.)

**Filer opprettet i default:**
- `prosjektering/romprogram.py`
- `prosjektering/romprogram.yaml`
- `tests/test_romprogram.py`

**Commits:** `dce0db58 Fase 2e: romprogram-inferens med må_bekreftes-markør`
**PR:** #237 (claude/romprogram-inference-EFn62 → default)

---

### Chat D — Prompt-mal for Lag 3 (ikke startet)

**Oppgaveid:** 2b.1 + 2b.2

**Planlagte leveranser:**
- **2b.1 Kode:** `prosjektering/prompts.py` — `build_chapter_prompt()`
  som bygger strukturert prompt med profil, styringsparametre,
  lovtekst og veiledning. Bruker Anthropic Messages API med
  `claude-sonnet-4-6` (beslutning 2).
- **2b.2 Testing:** Manuell iterasjon mot 3-5 seksjoner med
  evaluering av output-kvalitet. Dokumenter funn i
  `tasks/prompt-iteration-notes.md`.

**Avhengigheter:** Chat B (merged ✅). Myk avhengighet til Chat E/F/G
for fasitverdier i testfasen.

**Pickup-prompt:** Se `tasks/qa-packages/PROMPTS.md` (krever
oppdatering for å reflektere at Chat B-klassene nå eksisterer).

---

### Chat E — Kap 11 brann QA (utført, venter sjekk)

**Oppgaveid:** 3a

**Metode:** Utført i claude.ai-sesjon med `BRIEFING.md` +
`chat-e-kap11-brann.md` som input. Se
`tasks/qa-packages/PROMPTS.md` for den brukte prompten.

**Planlagt leveranse:** `tasks/qa-results/kap11-brann-qa.md`

**Status:** 🟡 Dokument produsert av claude.ai, ikke ennå committet
til repoet. Trenger kvalitetssjekk mot:
- Seksjonsdekning (17 paragrafer §11-1 til §11-17)
- Korrekte `prosjekt_kontekst`-verdier (4, ikke 3)
- Parameternavn (brannklasse ikke BKL, risikoklasse ikke RK)
- `kilde:`-felt på tabellverdier
- `Requirement`-mapping (flattbart til parser.py-strukturen)
- `tek17-11-8/` struktur-dokumentasjon

**Sjekk-prompt:** Copy-paste-prompt til claude.ai for sanity-check
finnes i tidligere chat-melding (spør hvis du trenger den igjen).

---

### Chat F — Kap 14 energi QA (utført, venter sjekk)

**Oppgaveid:** 3b

**Metode:** claude.ai-sesjon med `BRIEFING.md` +
`chat-f-kap14-energi.md`.

**Planlagt leveranse:** `tasks/qa-results/kap14-energi-qa.md`

**Status:** 🟡 Dokument produsert, ikke committet. Sjekk spesielt:
- §14-2(1) har ALLE 13 energikategorier
- §14-2(2) alternativ compliance "punktene 1-9" ekstrahert
- §14-3 BEGGE tabeller (normal + laftede)
- §14-5 ledd 4 laftede "punktene 1-5"
- §14-5 ledd 5 fornybar el (+10 kWh/m²)

---

### Chat G — Kap 12+13 QA (utført, venter sjekk)

**Oppgaveid:** 3c

**Metode:** claude.ai-sesjon med `BRIEFING.md` +
`chat-g-kap12-13-uu-inneklima.md`.

**Planlagt leveranse:** `tasks/qa-results/kap12-13-qa.md`

**Status:** 🟡 Dokument produsert, ikke committet. Sjekk spesielt:
- Alle 34 paragrafer dekket (§12-1 til §12-18 + §13-1 til §13-16)
- Kap 12 målkrav (bredder, høyder, stigninger) som YAML
- Kap 13 §13-2 og §13-3 fulle ventilasjonstabeller
- Romtype-taksonomi konsistent med `prosjektering/romprogram.yaml`

---

### Chat H — End-to-end testing (ikke startet)

**Oppgaveid:** 4a

**Planlagte leveranser:**
- **4a.1 Kode:** `tests/test_e2e.py` med 10 testscenarioer
  (5 nybygg, 3 endring, 2 spesial)
- **4a.2 Verifikasjon:** Manuell sammenligning av output mot QA-fasit
  dokumentert i `tasks/qa-results/e2e-verifisering.md`

**Avhengigheter:** Chat D (prompt-mal), Chat E/F/G (QA-fasit)

---

## Hva gjenstår etter Chat H?

Se `prosjektering/DESIGN_PLAN.md` siste seksjon. Kort:

1. **Fase 3 for kap 7-10, 15, 16, 17** — ikke planlagt, vurderes etter
   Fase 4
2. **Fase 5 (ikke formelt i planen):**
   - CLI-integrasjon i `byggsok`-pakken
   - Utvidet output-formatering (JSON, MD, tekst)
   - Brukerdokumentasjon (README for `prosjektering/`)
   - Vedlikeholdsstrategi for Lovdata-oppdateringer
   - Produksjonsklargjøring av Lag 3 (retry, logging, kostnadssporing)
