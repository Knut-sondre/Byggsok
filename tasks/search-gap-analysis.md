# Søkegap-analyse: Systematisk kartlegging av falske negativer

## Problem

Dokumenter som er relevante for et spørsmål blir ikke funnet i første søk,
men finnes i grafen og er korrekt koblet. Brukeren må kjøre bredere søk
eller manuell grep for å finne dem.

## Metode

For hvert brukerspørsmål:
1. Kjør `resolve_question_broad()` med klassifiserte §§
2. Logg de N dokumentene som ble funnet
3. Identifiser dokumenter som *burde* vært funnet (via manuell gjennomgang)
4. Klassifiser rotårsaken til hvert gap

## Rotårsak-taksonomi

| Kode | Årsak | Beskrivelse |
|------|-------|-------------|
| **BRED_§** | Bred paragraf | §12-7 (45 docs), §20-1 (237 docs) — gold doc drukner i mengden |
| **FEIL_TEMA** | Feil primærtema | Dokumentet handler om noe annet, men har en bi-observasjon som er relevant |
| **TYNN_META** | Tynne metadata | court_ruling/forarbeider mangler søkbare keywords i noden |
| **MANGLER** | Ikke i grafen | Dokumentet er ikke indeksert (f.eks. Prop. 115 L) |
| **KRYSS_§** | Kryssproblematikk | Spørsmålet krysser to temaer; dokumentet dekker krysningen men er koblet til bare én § |
| **CUTOFF** | Rett utenfor cutoff | Dokumentet finnes men scorer like under gap-cutoff |
| **INGEN_KANT** | Manglende hyperkant | Dokumentet finnes i grafen men har ingen kant til relevant § |

## Eksperimenter

### Eksperiment 1: Kombinert arealformål og utnyttingsgrad (2026-03-19)

**Spørsmål:** "Hvordan fordeles utnyttingsgrad (BRA) mellom ulike arealformål
i kombinerte reguleringsplaner?"

**Klassifiserte §§:** tek17§5-1, §5-4, §5-5, pbl§12-5, §12-7, §11-7, §11-10

| Dokument | I søk 1? | Graf-rang | Rotårsak | Detaljer |
|----------|----------|-----------|----------|----------|
| HR-2022-718-A | Nei | #44/238, score=23 | **BRED_§** | §12-7 har 45 docs, dommen drukner. BM25/keyword finner den ikke pga tynn metadata. |
| KDD 22/5204-4 | Nei | #92/238, score=17 | **BRED_§ + FEIL_TEMA** | Primært om fradeling (§26-1), men har presist avsnitt om aksessoriske tiltak i kombinerte formål. 13 §§ fortynner. |
| Prop. 115 L (2024-2025) | Nei | N/A | **MANGLER** | Ikke i hypergrafen. Kun i `data/incoming/`. Dekker sentrumsformål. |

---

## Konsoliderte funn (oppdateres løpende)

### Rotårsak-fordeling

| Årsak | Antall | Andel |
|-------|--------|-------|
| BRED_§ | 2 | - |
| FEIL_TEMA | 1 | - |
| MANGLER | 1 | - |

### Hypoteser om systemiske forbedringer

| # | Tiltak | Forventet effekt | Berørte rotårsaker |
|---|--------|------------------|--------------------|
| H1 | **Undernoder for §12-7** (14 numre) | Pool 45→~8 per undernr | BRED_§ |
| H2 | **Indeksere Prop. 115 L** | Ny forarbeid med 48 §§ | MANGLER |
| H3 | **Berike court_ruling med keywords** | BM25 finner dommer | TYNN_META |
| H4 | **Vektet relevans per § i hyperkant** | Primær-§ teller mer | FEIL_TEMA |
| H5 | **Konsept-ekstraksjon** | «aksessorisk tiltak» som søkbart konsept | KRYSS_§ |

### Beslutningsregler

- Tiltak implementeres bare hvis det berører ≥3 gap-tilfeller
- Hvert tiltak testes mot benchmark (recall, MRR, Eckhoff)
- Regresjon = revert
- Konsolidering etter ≥5 eksperimenter
