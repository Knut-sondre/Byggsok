# Plan: Legg til manglende lovtekster i hypergrafen

> **Mål:** Tette dekningshullene i hypergrafen ved å legge til lovtekster for alle
> PBL-kapitler, fikse regex-feil i build-scriptet, og forbedre lovtekstdekningen
> for SAK10 og TEK17.
>
> **Branch:** `claude/add-missing-laws-hypergraph-g11MZ`
> **Dato:** 2026-02-24

---

## Problemanalyse

### 1. Manglende PBL-lovtekster
PBL har 35 kapitler, men bare **7 lovtekstfiler** finnes i `data/lov/pbl/`:
- kap01, kap19, kap20, kap21, kap29, kap31, kap32

**28 kapitler mangler lovtekst** — dette betyr at halvparten av paragrafnodene
i hypergrafen er tomme skall uten innhold.

Manglende kapitler:
| Del | Kapitler som mangler |
|-----|---------------------|
| **1 – Alminnelig del** | kap02 (Krav om plan/bygg), kap03 (Oppgaver og myndighet) |
| **2 – Plandelen** | kap04 (Generelle utredningskrav), kap05 (Medvirkning), kap06 (Statlige planretningslinjer), kap07 (Statlige arealplaner), kap08 (Regional planstrategi), kap09 (Interkommunalt samarbeid), kap10 (Kommunal planstrategi), kap11 (Kommuneplan), kap12 (Reguleringsplan), kap13 (Midlertidig forbud) |
| **3 – Gjennomføring** | kap14 (Konsekvensutredninger), kap15 (Innløsning/ekspropriasjon), kap16 (Utbyggingsavtaler), kap17 (Opparbeidelsesplikt), kap18 (Refusjon) |
| **4 – Byggesaksdelen** | kap22 (Sentral godkjenning), kap23 (Ansvar og kontroll), kap24 (Kvalitetssikring), kap25 (Tilsyn), kap26 (Ferdigattest), kap27 (Tilknytning), kap28 (Krav til byggegrunn), kap30 (Eksist. bygg dispensasjon) |
| **5 – Håndhevelse** | kap33 (Overtredelsesgebyr), kap34 (Diverse), kap35 (Endring i annet lovverk) |

### 2. Manglende SAK10/TEK17-lovtekster
- **SAK10**: Bare **1 fil** finnes (`kap02-04-soeknadssystemet.md`)
  - 19 av 20 kapitler mangler
- **TEK17**: Bare **2 filer** finnes (`kap05-grad-av-utnytting.md`, `kap11-sikkerhet-ved-brann.md`)
  - 16 av 18 kapitler mangler

### 3. Feilaktige paragrafnoder (regex-problem)
`RE_PARAGRAPH` i build-scriptet matcher `§ XX-X`-mønsteret, men filtrerer ikke
ut referanser til gammel PBL (pbl85), som har helt annet paragrafnummereringssystem
(f.eks. «§ 86», «§ 93»). Dette skaper **~62 ugyldige noder** i hypergrafen
med ID-er som `lov:pbl§86` — paragrafer som ikke finnes i PBL 2008.

---

## Implementeringsplan

### Fase 1: Fikse regex-feil i build-scriptet (lav risiko)

**Steg 1.1: Legg til PBL85-filter i `extract_paragraphs()`**

Problemet: Regex `§\s*(\d{1,2}-\d{1,2})` matcher korrekte PBL-referanser
(f.eks. `§ 29-4`), men `RE_NON_PBL_CONTEXT` fanger ikke opp referanser til
gammel PBL1985. Tekster som nevner «plan- og bygningsloven av 1985 § 86»
skaper falske noder.

Løsning:
- Utvid `RE_NON_PBL_CONTEXT` med mønstre for gammel PBL:
  `pbl\s*(?:85|1985)|plan-\s*og\s*bygningsloven\s*(?:av\s*)?(?:14\.\s*juni\s*)?1985`
- Alternativt: Valider at ekstraherte paragrafnummer faktisk finnes i
  `pbl_struktur.yaml` (whitelist-tilnærming)
- Anbefalt: **Begge** — regex-filter + whitelist-validering

**Steg 1.2: Rebuild og verifiser**
- Kjør `build_hypergraph.py`
- Verifiser at ugyldige noder (§86, §93, etc.) er fjernet
- Verifiser at gyldige noder ikke er berørt

**Estimat:** ~30 min

---

### Fase 2: Legg til manglende PBL-lovtekster (hovedarbeid)

**Steg 2.1: Skriv lovtekst-filer for de 28 manglende kapitlene**

Følg eksakt format fra eksisterende filer (f.eks. `kap01-fellesbestemmelser.md`):
- YAML-frontmatter med alle felter (`id`, `type`, `title`, `short_title`,
  `summary`, `chapter`, `topics`, `source_url`, `date`, `status`, `related`)
- Markdown-innhold med kapitteloverskrift og alle paragrafer
- Lovteksten hentes fra Lovdata (offentlig tilgjengelig)

**Prioriteringsrekkefølge** (etter brukerrelevans for byggesaker):
1. **Høy prioritet** — Byggesaksdelen (kap 22-28, 30, 33-34)
2. **Middels prioritet** — Gjennomføringsdelen (kap 14-18)
3. **Lavere prioritet** — Plandelen (kap 4-13), kap 2-3, kap 35

**Steg 2.2: Rebuild hypergraf**
- Kjør `build_hypergraph.py`
- Verifiser at alle 236 PBL-paragrafer har lovtekst-noder

**Estimat:** Dette er det mest arbeidsintensive steget. Lovteksten for hvert
kapittel må skrives korrekt med alle paragrafer.

---

### Fase 3: Legg til manglende SAK10-lovtekster

**Steg 3.1: Skriv lovtekst-filer for 19 manglende SAK10-kapitler**

Samme format som PBL, men med `type: forskrift` og forskriftsspesifikke felter.
SAK10 har 20 kapitler:
- Kap 1: Generelle bestemmelser
- Kap 2-4: Søknadsplikt og behandling (kap 2-4 allerede delvis dekket)
- Kap 5-6: Rekkefølge, tidsfrister
- Kap 7-9: Tidsfrister, saksbehandling
- Kap 10-11: Kvalifikasjoner
- Kap 12-13: Ansvar, kontroll
- Kap 14-15: Tilsyn
- Kap 16-20: Diverse, overgangsregler

**Estimat:** 19 filer

---

### Fase 4: Legg til manglende TEK17-lovtekster

**Steg 4.1: Skriv lovtekst-filer for 16 manglende TEK17-kapitler**

TEK17 har 18 kapitler:
- Kap 1-4: Generelle bestemmelser, dokumentasjon
- Kap 5: Grad av utnytting (allerede dekket)
- Kap 6-7: Beregnings- og måleregler, tomtearrondement
- Kap 8-9: Uteareal, ytre miljø
- Kap 10-11: Konstruksjonssikkerhet, brann (kap 11 delvis dekket)
- Kap 12-14: Planløsning, miljø, energi
- Kap 15-17: Installasjoner, sikkerhet i bruk
- Kap 18: Ikrafttredelse

**Estimat:** 16 filer

---

### Fase 5: Verifiser og oppdater metadata

**Steg 5.1: Rebuild og kvalitetssjekk**
- Kjør `build_hypergraph.py`
- Verifiser statistikk: alle 469 paragrafer skal ha lovtekst
- Kjør `python -m byggsok.cli gaps` — bør vise mye bedre dekning
- Kjør `python -m byggsok.cli stats` — oppdaterte tall

**Steg 5.2: Oppdater CLAUDE.md og TASKS.md**
- Oppdater nøkkeltall i CLAUDE.md
- Oppdater TASKS.md med status

**Steg 5.3: Commit og push**
- Commit med beskrivende melding
- Push til `claude/add-missing-laws-hypergraph-g11MZ`

---

## Hva planen IKKE dekker

Disse er separate oppgaver (allerede dokumentert i TASKS.md):
- **P1**: Migrere PBL-tolkningsuttalelser fra rå-filer til KDD-format
- **P4**: Konvertere SAK10/sivilombudet til data/-strukturen
- **P5**: Splitte `tolker` i finere kanttyper
- Legge til *nye* tolkningsuttalelser for paragrafer uten dekning

Denne planen fokuserer på **lovtekst** — det vil si at paragrafnodene
får selve lovteksten som innhold, slik at en bruker som slår opp en paragraf
i det minste får se hva paragrafen sier, selv om det ikke finnes
tolkningsuttalelser for den ennå.

---

## Risiko

| Risiko | Konsekvens | Mitigering |
|--------|-----------|------------|
| Lovtekst endres etter at vi skriver den | Utdatert innhold | `date`-felt viser sist verifisert, `status: gjeldende` |
| Feil i lovtekst (skrivefeil, mangler ledd) | Juridisk upålitelig | Verifiser mot Lovdata |
| Regex-fiks fjerner gyldige noder | Tap av koblinger | Kjør diff på før/etter |
| Mange nye filer belaster byggsystemet | Tregere build | Minimal risiko — build er I/O-drevet |

---

## Oppsummering

| Fase | Hva | Filer | Estimert omfang |
|------|-----|-------|----------------|
| 1 | Fiks regex-feil | 1 fil (build_hypergraph.py) | Liten |
| 2 | PBL lovtekster | 28 nye md-filer | Stor |
| 3 | SAK10 lovtekster | 19 nye md-filer | Middels |
| 4 | TEK17 lovtekster | 16 nye md-filer | Middels |
| 5 | Verifiser + oppdater | metadata-filer | Liten |
| **Totalt** | | **~64 nye filer + 1 fix** | |
