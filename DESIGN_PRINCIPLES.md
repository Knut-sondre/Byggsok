# Designprinsipper — Byggsok

> Arkitekturprinsipper som utfyller CLAUDE.md og lessons.md.
> Kun prinsipper som ikke er dekket andre steder.

## 1. Progressiv avsløring

Last informasjon i trakt — ikke alt på en gang. Hvert steg filtrerer
kandidatpoolen 10-100×. Informasjon som aldri blir relevant, bør
aldri lastes. Kostnaden er ikke bare tokens — det er
oppmerksomhetsdilution.

## 2. U-formet oppmerksomhet

LLM-er har sterkest oppmerksomhet på start og slutt av konteksten.
Midten har høyest risiko for å bli oversett ("lost in the middle").

**Konsekvens:** Når du kutter innhold, behold start og slutt. Midten
kan komprimeres. `_smart_tier1()` splitter derfor i hode (60%) +
konklusjon (40%) med `[...]`-separator.

## 3. Kontekstkollisjon

Juridiske kilder kan motsi hverandre. Når det skjer:

1. **Signaliser motstrid** eksplisitt til brukeren
2. **Prioriter etter Eckhoff:** lov > forskrift > forarbeider >
   rettspraksis > forvaltningspraksis
3. **Dater kildene:** lex posterior ved motstrid på samme nivå

Ikke implementert som automatikk — krever manuell LLM-vurdering.

## 4. Schema-først

Nye datakilder skal ha definert schema (felt, typer, påkrevde
verdier) før innhold legges til. Schema-løs data er ugjenbrukbar
for agenter.

---

*Sist oppdatert: 2026-03-21.*
