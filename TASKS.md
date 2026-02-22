# Oppgaver — Byggsok

## Steg 2: LLM-genererte oppsummeringer for tolkningsuttalelser

**Status:** Ikke startet
**Prioritet:** Høy — dette er det som gjør KDD-formatet *faktisk nyttig* for sluttbrukere
**Avhengighet:** Steg 1 er ferdig (587 filer har frontmatter med tomme `summary`/`question_summary`/`conclusion_summary`)

### Beskrivelse

Alle 587 tolkningsuttalelser har nå YAML-frontmatter med 11 av 14 KDD-felt utfylt automatisk.
Tre felt gjenstår og krever LLM-prosessering:

| Felt | Beskrivelse | Maks lengde |
|------|-------------|-------------|
| `summary` | Kort oppsummering (1–3 setninger) for søkeresultater | 500 tegn |
| `question_summary` | Hva ble spurt om? | ~200 tegn |
| `conclusion_summary` | Hva var svaret/konklusjonen? | ~200 tegn |

### Kostnadsestimat

> **OBS: Denne oppgaven koster penger — API-kall til LLM.**

| Modell | Estimert kostnad | Kvalitet |
|--------|-----------------|----------|
| **Haiku** | **$12–29 USD** | God nok for oppsummeringer |
| Sonnet | $88–176 USD | Bedre, men 5–10x dyrere |

- Totalt tekstvolum: ~1.9M tokens input (7.6M tegn)
- Prosesseringstid: ~15–30 min batch
- Manuell spot-check: ~2–4 timer

### Implementeringsplan

1. **Skriv `scripts/generate_summaries.py`** som:
   - Leser alle filer med tom `summary`
   - Sender dokumentinnholdet til Haiku med strukturert prompt
   - Fyller inn `summary`, `question_summary`, `conclusion_summary`
   - Skriver oppdatert frontmatter tilbake
   - Har `--dry-run`, `--model`, `--batch-size`, `--source` flagg
   - Logger resultater for spot-checking

2. **Prompt-design** — strukturert output:
   ```
   Du er en juridisk assistent. Les denne tolkningsuttalelsen og generer:
   1. summary: Kort oppsummering (1-3 setninger, maks 500 tegn)
   2. question_summary: Hva ble spurt om? (1 setning)
   3. conclusion_summary: Hva var svaret? (1 setning)
   Svar på norsk. Vær presis og juridisk korrekt.
   ```

3. **Kjør for PBL først** (300 filer, ~$6–15) som pilot
4. **Spot-check 20–30 resultater** manuelt
5. **Kjør for SAK10 + Sivilombudet** (287 filer)
6. **Oppdater `build_hypergraph.py`** til å lese frontmatter

### Referansemateriale

Se de 9 eksisterende KDD-dokumentene i `data/tolkningsuttalelser/kdd/` for
eksempler på gode oppsummeringer å bruke som few-shot examples i prompten.

---

## Steg 3: Oppdater build_hypergraph.py til å lese frontmatter

**Status:** Ikke startet
**Prioritet:** Medium
**Avhengighet:** Steg 1 (ferdig), ideelt etter Steg 2

### Beskrivelse

`build_hypergraph.py` leser i dag rå markdown og ekstraherer metadata via regex.
Nå som alle filer har YAML-frontmatter, kan scriptet forenkles til å lese
metadata direkte fra frontmatter. Dette fjerner regex-inferens og gir mer
pålitelige resultater.

### Endringer

- Parse frontmatter med `yaml.safe_load()` fra `---` blokker
- Les `law_sections` fra frontmatter istedenfor regex-ekstraksjon
- Les `topics` / themes fra frontmatter
- Les `date`, `title`, `source_url` fra frontmatter
- Behold regex-ekstraksjon som fallback for filer uten frontmatter
