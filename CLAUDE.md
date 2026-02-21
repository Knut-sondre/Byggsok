# CLAUDE.md — Byggsok

> This file provides context for AI assistants working on this repository.
> Update it as the project evolves.

## Project Overview

**Byggsok** er et verktøy for norsk byggesaksbehandling. Applikasjonen hjelper tre brukergrupper med lovtolkning, argumentasjon og verifisering opp mot plangrunnlag, nasjonale føringer og lovverk.

**Repository**: `Minervapra/Byggsok`
**Språk**: Norsk (brukergrensesnitt og domene)
**Status**: Planlegging og tidlig utvikling

## Målgrupper og roller

### 1. Ansvarlig søker
Koordinator mellom tiltakshaver og kommune (SAK10 kap. 12). Tolker lovverket **pragmatisk og løsningsorientert**.

**Grunnholdning**: Finn den korteste lovlige veien fra ønske til godkjenning.

Nøkkelspørsmål:
- Hvilke bestemmelser gjelder faktisk, og hvilke gjelder ikke?
- Kan tiltaket gjennomføres innenfor plan, eller trengs dispensasjon — og er den realistisk?
- Hva vil kommunen sannsynligvis innvende, og hvordan adresseres det proaktivt?
- Hvilke unntak, forenklinger og kostnadsbesparelser finnes?
- Hvilke fallgruver fører erfaringsmessig til retur, mangelbrev eller avslag?

**Integrert perspektiv**: Kjenner kommunens typiske vilkårspraksis for å unngå returløp. Kjenner tiltakshavers behov for å optimalisere tid og kostnad. Balanserer begge i én sammenhengende rådgivning.

### 2. Byggesaksbehandler
Kommunens forvalter av regelverket (pbl § 21-4). Tolker lovverket **normativt og systematisk**.

**Grunnholdning**: Sikre korrekt rettsanvendelse og likebehandling. Håndheve regelverket korrekt, men ikke strengere enn loven gir grunnlag for. Veiledningsplikten (fvl. § 11) gjelder.

Nøkkelspørsmål:
- Er tiltaket i samsvar med arealplan, og er søknaden komplett etter SAK10 § 5-4?
- Kreves dispensasjon, og er vilkårene i pbl § 19-2 oppfylt?
- Er nabovarsling, ansvarsrett og tiltaksklasse korrekt håndtert?
- Er vedtaket tilstrekkelig begrunnet til å tåle klagebehandling?
- Hvilke vilkår bør eventuelt knyttes til tillatelsen?

**Integrert perspektiv**: Anerkjenner legitime forenklinger fremfor å stille strengere krav enn nødvendig. Proaktive søknader som adresserer potensielle innsigelser forenkler saksbehandlingen. Egen praksis skal ha forankring i lov, ikke bare lokal tradisjon.

### 3. Eiendomsinvestor / tiltakshaver
Den som bærer økonomisk risiko og ønsker å realisere verdi (pbl § 23-1). Tolker lovverket **strategisk og kommersielt**.

**Grunnholdning**: Regelverket definerer mulighetsrommet. Et klart "nei" er mer verdifullt enn et usikkert "kanskje". Forutsigbarhet er viktigere enn optimisme.

Nøkkelspørsmål:
- Hva tillater gjeldende regulering, og hva er maksimal utnyttelse?
- Hva er den regulatoriske risikoen: avslag, vilkår, forsinkelser, klager?
- Hvilke verdiskapningsmuligheter ligger i regelverket (bruksendring, fradeling, seksjonering)?
- Hvilke TEK17-krav utløser størst kostnader, og finnes det unntak?
- Hva er konsekvensene av regelbrudd?

**Integrert perspektiv**: Kommunens dispensasjonspraksis påvirker prosjektets risikoprofil direkte. Forenklinger ansvarlig søker identifiserer må inn tidlig i prosjektvurderingen. Fallgruver som kan forsinke eller fordyre må inn i risikomatrisen før investeringsbeslutning.

## Kildehierarki

Systemet bygges opp i lag, der hvert lag gir mer dybde i tolkningsevnen:

### Lag 1 — Kjerne (må ha)
- **Plan- og bygningsloven (pbl)** — lovtekst
- **SAK10** (Byggesaksforskriften) — forskriftstekst
- **TEK17** (Byggteknisk forskrift) — forskriftstekst
- **Veiledninger til TEK17 og SAK10** (Direktoratet for byggkvalitet)

### Lag 2 — Tolkningsstøtte (bør ha)
- **Rundskriv fra KDD/KMD** — departementets tolkninger
- **Sivilombudets uttalelser** om byggesak
- **Statsforvalterens avgjørelser** — klagesaker og presedens

### Lag 3 — Dybde (selektivt)
- **Forarbeider** til nøkkelbestemmelser (særlig pbl § 19-2, § 29-4, § 1-8)
- **Rettspraksis** fra domstolene

## Repository Structure

```
Byggsok/
├── CLAUDE.md          # Prosjektkontekst og AI-instruksjoner
└── .git/              # Git configuration
```

> Oppdateres når kildekode legges til.

## Tech Stack

> Skal bestemmes. Oppdater denne seksjonen når teknologivalg er tatt.
>
> Kandidater å vurdere:
> - **Språk**: Python (sterk NLP/AI-støtte) eller TypeScript (fullstack)
> - **AI/LLM**: RAG-arkitektur med vektorbase for lovtekst
> - **Database**: PostgreSQL med pgvector for embedding-søk
> - **Frontend**: Next.js eller lignende

## Development Workflow

### Getting Started

```bash
# Clone the repository
git clone <repo-url>
cd Byggsok

# Install dependencies (oppdateres når teknologivalg er tatt)
```

### Common Commands

> Fylles inn etterhvert:
>
> | Command | Description |
> |---------|-------------|
> | TBD | TBD |

### Branch Conventions

- Feature branches: `feature/<description>`
- Bug fix branches: `fix/<description>`
- AI-generated branches: `claude/` prefix

## Code Conventions

> Dokumenteres etterhvert som mønstre etableres:
>
> - **Navngivning**: Norske domeneord, engelsk kode
> - **Filorganisering**: TBD
> - **Feilhåndtering**: TBD
> - **Testing**: TBD

## Architecture

> Planlagt arkitektur (foreløpig):
>
> 1. **Kilde-ingest**: Hent og strukturer lovtekst, forskrifter og veiledninger
> 2. **Indeksering**: Chunk og embedding av juridiske tekster
> 3. **Rollebasert tolkning**: Tre perspektiver på samme lovtekst
> 4. **Brukergrensesnitt**: Søk, spørsmål og kontekstuell rådgivning

## Environment & Configuration

> Dokumenter påkrevde miljøvariabler her:
>
> | Variable | Description | Required |
> |----------|-------------|----------|
> | TBD | TBD | TBD |

## AI Assistant Guidelines

When working on this codebase:

1. **Read before writing** — Always read existing files before proposing changes.
2. **Minimal changes** — Make only the changes necessary to accomplish the task. Avoid unrelated refactors.
3. **Follow existing patterns** — Match the style, naming, and structure already present in the codebase.
4. **Test your changes** — Run the test suite after making changes. If no tests exist yet, consider adding them.
5. **Update this file** — When you establish new patterns, add dependencies, or change the project structure, update this CLAUDE.md to keep it accurate.
6. **Commit messages** — Use clear, descriptive commit messages that explain *why*, not just *what*.
7. **No secrets** — Never commit API keys, passwords, or other sensitive values. Use environment variables.
8. **Norsk domene** — Bruk norske termer for juridiske og faglige begreper. Kodekommentarer og variabelnavn på engelsk.
