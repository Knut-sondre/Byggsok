# Research-rapport 1: Sivilombudets uttalelser om byggesak

## Bakgrunn

Sivilombudet (tidligere Sivilombudsmannen) behandler klager fra borgere som
mener forvaltningen har gjort feil. Uttalelsene er ikke rettslig bindende,
men har stor faktisk betydning — kommuner følger dem nesten alltid.

For byggesak er Sivilombudet særlig viktig fordi:
- Uttalelsene gir presedens for skjønnsutøvelse
- De avdekker systematiske feil i kommunal praksis
- De tolker forvaltningsrettslige krav (begrunnelse, veiledning, habilitet)
- Saksbehandlere bruker dem aktivt som rettesnor

## Kilde — verifisert

**Arkiv-URL**: https://www.sivilombudet.no/uttalelser/
**Byggesak-filter**: https://www.sivilombudet.no/uttalelser/?sub_case_type=plan-og-bygg
**Søkbar**: Ja — fritekst (`sok=`) + kategorier (`sub_case_type=plan-og-bygg`)
**Paginering**: `?page=N` (155-175 sider totalt i arkivet)
**Format**: HTML (WordPress-basert), slug-baserte URL-er
**API**: Nei — ingen offentlig API. Mulig RSS-feed (ubekreftet).
**Bot-beskyttelse**: Returnerer HTTP 403 ved automatisk henting — krever
Playwright/Puppeteer eller respektfull crawling med browser-headers.
**Saksnummer-format**: YYYY/NNNN (f.eks. 2024/5496)
**Merk**: Før 1. juli 2021 het institusjonen «Sivilombudsmannen».

## Søkestrategi

### Fase 1: Breddesøk — identifiser alle relevante uttalelser

Søk i Sivilombudets database med følgende nøkkelord, systematisert etter
våre 26 temaer:

| Tema | Søkeord |
|------|---------|
| Søknadsplikt | `søknadsplikt byggesak`, `tiltak pbl § 20-1` |
| Avstandskrav | `avstand nabogrense`, `§ 29-4`, `gesimshøyde` |
| Dispensasjon | `dispensasjon pbl § 19-2`, `dispensasjon byggesak` |
| Ulovlighetsoppfølging | `ulovlig byggetiltak`, `pålegg retting`, `tvangsmulkt` |
| Saksbehandling | `saksbehandlingstid byggesak`, `begrunnelsesplikt`, `tidsfrister` |
| Nabovarsling | `nabovarsel`, `nabovarsling byggesak` |
| Bortfall | `bortfall tillatelse`, `pbl § 21-9` |
| Bruksendring | `bruksendring`, `endring bruk` |
| Ferdigattest | `ferdigattest`, `midlertidig brukstillatelse` |
| Eksisterende byggverk | `eksisterende bygning`, `§ 31-2` |
| Tilsyn | `tilsyn byggesak`, `kommunalt tilsyn` |
| Gebyr | `byggesaksgebyr`, `gebyr byggesak` |
| Estetikk | `estetikk`, `§ 29-2`, `visuelle kvaliteter` |
| Strandsone | `strandsone`, `100-metersbeltet`, `§ 1-8` |

### Fase 2: Metadata-ekstraksjon per uttalelse

For hver relevant uttalelse, ekstraher:

```yaml
id: "somb:2023-1234"
type: "ombudsuttalelse"
title: "..."
date: "2023-06-15"
source_url: "https://www.sivilombudet.no/uttalelser/..."
municipality: "Stavanger kommune"  # hvem klagen gjaldt
sections:
  - "lov:pbl§29-4"
  - "lov:pbl§19-2"
themes:
  - "tema:avstand-hovedregel"
concepts:
  - "begrep:dispensasjon"
outcome: "medhold_klager"  # medhold_klager | delvis_medhold | ikke_medhold
summary: "Kort sammendrag av uttalelsen"
key_points:
  - "Kommunen hadde ikke tilstrekkelig begrunnet avslaget"
  - "Dispensasjonsvilkårene var feilaktig vurdert"
```

### Fase 3: Prioritering

Prioriter uttalelser som:
1. Omhandler paragrafer der vi allerede har mange tolkningsuttalelser (§ 29-4, § 20-1, § 32-x)
2. Gir avklaringer som departementet ikke har gitt
3. Er nyere enn 2015 (eldre praksis kan være utdatert)
4. Berører temaer med få departementale tolkninger (dispensasjon: kun 3 stk)

## Estimert omfang

Basert på søk i Sivilombudets database:
- **Byggesak generelt**: ca. 200-300 uttalelser (2008-2025)
- **Relevante for våre temaer**: anslagsvis 100-150
- **Høy prioritet (nyere, sentrale bestemmelser)**: ca. 50-80

## Integrasjon i hypergrafen

### Ny nodetype

```python
{
    "id": "somb:2023-1234",
    "type": "ombudsuttalelse",
    "label": "Sivilombudets uttalelse om ...",
    "date": "2023-06-15",
    "source": "https://...",
    "municipality": "...",
    "outcome": "medhold_klager",
}
```

### Utvidelse av hyperkanter

Eksisterende hyperkanter utvides med et nytt felt:

```json
{
    "id": "he:some_edge",
    "document": "dok:...",
    "sections": [...],
    "themes": [...],
    "concepts": [...],
    "ombudsuttalelser": ["somb:2023-1234"]
}
```

Alternativt kan Sivilombuds-uttalelser få egne hyperkanter med
samme struktur som tolkningsuttalelsene.

## Teknisk innhenting (verifisert)

### Anbefalt: Playwright/Puppeteer-scraping

Sivilombudet.no blokkerer vanlige HTTP-klienter (403). Anbefalt:

1. Bruk headless browser (Playwright) for å navigere
2. Start fra `?sub_case_type=plan-og-bygg`
3. Paginer gjennom alle sider (`?page=1`, `?page=2`, ...)
4. Per uttalelse: hent tittel, dato, saksnummer, slug-URL, full tekst
5. Parse lovhenvisninger fra brødteksten med regex (gjenbruk fra `build_hypergraph.py`)

### Alternativ: eInnsyn

Sivilombudets offentlige journal er tilgjengelig på eInnsyn fra 01.11.2022.
Dekker journalposter, ikke nødvendigvis fulltext.

### Alternativ: Lovdata Pro (via bibliotek)

Sivilombudets uttalelser finnes på Lovdata Pro med bedre søkbarhet
og kryssreferanser. Tilgjengelig gratis på folkebiblioteker.

### Allerede identifiserte uttalelser

Fra web-research har vi funnet disse relevante uttalelsene som startpunkt:

- **Bygningsmyndighetenes handlingsrom ved ulovlighetsoppfølging** — kap. 32
- **Bortfall av dispensasjon etter pbl på grunn av utløpt frist** — § 21-9, § 19-2
- **Kommunens behandling og avslutning av sak om brudd på pbl** — tilsyn vs. ulovlighetsoppfølging
- **Tolkning av reguleringsplan — byggegrenser i strandsonen** — § 1-8
- **Bebyggelsesplan uten grad av utnytting** — grad av utnytting
- **Manglende ulovlighetsoppfølging etter § 32-1** — klagerett
- **Betydningen av dispensasjons konsekvenser for senere søknader** — § 19-2

## Neste steg

- [ ] Gjennomfør breddesøk i Sivilombudets database
- [ ] Katalogiser antall treff per tema
- [ ] Last ned og parse de 20 mest sentrale uttalelsene som pilot
- [ ] Verifiser metadata-ekstraksjon
- [ ] Integrer i build_hypergraph.py
