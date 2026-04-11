# QA-pakker for Fase 3 (claude.ai-arbeidsflyt)

Denne mappen inneholder alt du trenger for å gjøre Fase 3 QA-arbeidet
i claude.ai istedenfor Claude Code. Grunnen til at det er nødvendig:
disse oppgavene krever lesing av store mengder veiledningsdata
(særlig kap 11 med 21 filer for § 11-8), noe som er tungvint i
Claude Code-subagenter men enkelt i claude.ai med fil-upload.

## Filer i denne mappen

| Fil | Formål | Størrelse |
|---|---|---|
| `BRIEFING.md` | Selvforsynt kontekst for claude.ai. ProjectProfile-feltnavn, terminologi, output-mal, akseptansekriterier. Last ALLTID opp sammen med kapittelpakken. | ~10 KB |
| `PROMPTS.md` | Alle tre claude.ai-prompter ferdig til copy-paste. Én per QA-oppgave. | ~15 KB |
| `chat-e-kap11-brann.md` | Kapittelpakke: full lovtekst §§ 11-1 til 11-17 + DiBK-veiledning inkl. tek17-11-8/ (21 filer). | ~177 KB |
| `chat-f-kap14-energi.md` | Kapittelpakke: full lovtekst §§ 14-1 til 14-5 + DiBK-veiledning. | ~35 KB |
| `chat-g-kap12-13-uu-inneklima.md` | Kapittelpakke: full lovtekst §§ 12-1 til 12-18 og §§ 13-1 til 13-16 + DiBK-veiledning. | ~189 KB |

## Arbeidsflyt

### Steg 1: Last ned filene fra GitHub

Gå til branchen `claude/review-building-code-chapters-qP1KI` på
GitHub, navigere til `tasks/qa-packages/`, og last ned:

- `BRIEFING.md` (trengs for alle tre)
- Kapittelpakken for den oppgaven du skal gjøre (velg én)

For å laste ned en fil fra GitHub:

1. Åpne filen i GitHub web UI
2. Klikk "Raw" eller nedlastingsknappen øverst til høyre
3. Lagre som samme filnavn lokalt

Du kan gjøre alle tre chatene samtidig (parallelt) hvis du vil.

### Steg 2: Start en ny chat på claude.ai

1. Gå til [claude.ai](https://claude.ai)
2. Start en ny chat (bruk Sonnet 4.5 eller Opus 4 — begge er bra,
   Opus for maksimal tabellnøyaktighet)
3. Klikk bindersikonet og last opp **begge** filene:
   - `BRIEFING.md`
   - kapittelpakke for oppgaven (f.eks. `chat-e-kap11-brann.md`)

### Steg 3: Lim inn prompten

Åpne `PROMPTS.md` og finn seksjonen som matcher oppgaven din
(Chat E, F eller G). Kopier hele promptblokken og lim inn i
claude.ai-sesjonen.

### Steg 4: La claude.ai jobbe

Claude.ai vil produsere et QA-dokument som følger malen i
BRIEFING.md. Dette kan ta flere minutter for kap 11 og kap 12+13
som er store. Hvis svaret blir avbrutt midt i, be om fortsettelse
("fortsett med neste paragraf").

### Steg 5: Last ned resultatet

1. Kopier hele claude.ai-outputen
2. Lagre lokalt som et av disse filnavnene:
   - `kap11-brann-qa.md` (fra Chat E)
   - `kap14-energi-qa.md` (fra Chat F)
   - `kap12-13-qa.md` (fra Chat G)

### Steg 6: Last opp til GitHub

Velg én av disse tre måtene:

**A) GitHub web UI (enklest, ingen git nødvendig)**

1. Gå til `https://github.com/Minervapra/Byggsok/tree/claude/review-building-code-chapters-qP1KI/tasks`
2. Klikk **"Add file" → "Create new file"**
3. Navngi filen `qa-results/kap11-brann-qa.md` (evt. kap14/kap12-13)
4. Lim inn innholdet
5. Commit-melding: `Fase 3a: Kap 11 brann QA (claude.ai)`
   (bytt til 3b/3c for de andre)
6. Velg **"Commit directly to the
   `claude/review-building-code-chapters-qP1KI` branch"**
7. Klikk "Commit new file"

**B) Ny Claude Code-chat (hvis du vil ha hjelp)**

Start en kort Claude Code-chat og lim inn noe slikt:

```
Her er QA-resultatet for Kap 11 fra claude.ai. Lagre det som
tasks/qa-results/kap11-brann-qa.md og commit+push til
claude/review-building-code-chapters-qP1KI.

[lim inn hele QA-dokumentet her]
```

Denne oppgaven er triviell (bare skriv fil, commit, push) og skal
ikke bruke mye kontekst.

**C) Lokalt via git**

```bash
git checkout claude/review-building-code-chapters-qP1KI
git pull
mkdir -p tasks/qa-results
# lagre QA-filene i tasks/qa-results/
git add tasks/qa-results/
git commit -m "Fase 3: QA-resultater fra claude.ai"
git push
```

## Parallell eller sekvensiell kjøring?

De tre chatene (E, F, G) er **helt uavhengige**. Du kan kjøre dem
parallelt i tre nettleserfaner hvis du vil. Rekkefølgen på hvilke
du gjør først spiller ingen rolle.

Kap 14 (Chat F) er den minste og raskeste. Hvis du er usikker på
om arbeidsflyten fungerer, **start med F** som en test — den er
35 KB og tar claude.ai få minutter. Hvis output er brukbart,
kjører du E og G etter samme mønster.

## Hvis noe går galt

Claude.ai kan av og til:

- **Avbryte midt i svaret** — be om "fortsett fra der du stoppet"
- **Hallusinere tabellverdier** — flagg det som tvetydighet og
  gjør manuell sjekk mot veiledningen
- **Bruke feil parameternavn** — be om å erstatte f.eks. "BKL"
  med "brannklasse" gjennom hele dokumentet

Hvis et svar er åpenbart dårlig, start en ny chat med samme filer
men omformuler prompten til å være mer spesifikk om det som gikk galt.

## Regenerering av pakkene

Hvis lovtekst eller veiledning oppdateres i repoet, kan pakkene
bygges på nytt med:

```bash
python3 scripts/build_qa_packages.py
```

Det overskriver `chat-e-*.md`, `chat-f-*.md` og `chat-g-*.md`.
BRIEFING.md og PROMPTS.md påvirkes ikke.
