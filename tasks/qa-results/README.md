# QA-resultater fra Fase 3

Denne mappen inneholder kvalitetssikringsdokumenter produsert av
claude.ai-sesjoner for TEK17 Lag 3. Hvert dokument er
referansegrunnlaget for AI-kravresolusjon i et kapittel.

## Chat-logg (status for alle utviklingschatter)

📋 Se [`CHAT-LOG.md`](./CHAT-LOG.md) for samlet oversikt over alle
8 chatter (A-H) i implementeringsplanen — hva som er ferdig, hva
som er under arbeid, og hvor leveransene bor.

**Viktig:** Chat A, B, C og D produserer kode som ligger i
`prosjektering/` og `tests/` (kan ikke flyttes uten å bryte imports).
Chat E, F, G produserer QA-dokumenter som havner her. Chat H gir
testinfrastruktur. CHAT-LOG dokumenterer alt med lenker til riktig
plassering.

## Filer i denne mappen

| Fil | Oppgave | Kilde |
|---|---|---|
| `kap11-brann-qa.md` | Fase 3a — Kap 11 Brann QA | Chat E (claude.ai) |
| `kap14-energi-qa.md` | Fase 3b — Kap 14 Energi QA | Chat F (claude.ai) |
| `kap12-13-qa.md` | Fase 3c — Kap 12 Planløsning + Kap 13 Inneklima QA | Chat G (claude.ai) |

## Arbeidsflyt

Disse dokumentene produseres IKKE i Claude Code — de er for
kontekstkrevende (kap 11 har 21 veiledningsfiler bare for §11-8).
Istedenfor:

1. Input-pakker (BRIEFING.md + kapittelpakker) lastes ned fra
   `tasks/qa-packages/`
2. Brukeren starter en ny chat på claude.ai (Sonnet 4.5 eller Opus),
   laster opp filene, og limer inn prompten fra `PROMPTS.md`
3. Resultatet lastes opp hit, enten via GitHub web UI eller en kort
   Claude Code-chat

Full workflow: se `tasks/qa-packages/README.md`.

## Hva brukes disse dokumentene til?

Lag 3 (AI-kravresolusjon) bruker QA-dokumentene som fasit når det
skal svare på konkrete kravverdier som "hva er minimum U-verdi for
yttervegg i en kontorbygning?". Kravverdiene skal kunne parses til
`Requirement`-objekter (se `prosjektering/parser.py`):

```python
Requirement(
    section_id="14-3",
    krav_type="u_verdi_yttervegg",
    verdi="0.22",
    ledd="1",
    enhet="W/(m²K)",
    kilde="TEK17 §14-3(1), tek17-14-3.md",
)
```

Hvis en QA-verdi ikke kan mappes til denne strukturen, må den
omformes før Lag 3 kan bruke den.

## Kvalitetssjekk av nye QA-dokumenter

Når et nytt dokument committes hit, bør det verifiseres mot:

1. **Seksjonsdekning** — Alle §§ i kapittelet behandlet?
2. **Parameternavn** — Eksakte ProjectProfile-feltnavn brukt
   (brannklasse ikke BKL, risikoklasse ikke RK, bra ikke BRA)
3. **prosjekt_kontekst-verdier** — `nybygg` / `hovedombygging` /
   `endring_eksisterende` / `bruksendring` (4 verdier, ikke 3)
4. **Kildesporing** — Hver tabellverdi har `kilde:` som peker til
   paragraf/ledd + veiledningsfil
5. **Requirement-mapping** — Kravverdier kan flattes ut til
   (section_id, krav_type, verdi, ledd, enhet, kilde, note)
6. **Romtype-konsistens** (kap 13) — Matcher romtyper i
   `prosjektering/romprogram.yaml`

Se også `tasks/qa-packages/BRIEFING.md` seksjon 6 for
akseptansekriterier.
