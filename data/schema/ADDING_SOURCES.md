# Oppskrift: Legge til nye rettskilder i Byggsok

> Steg-for-steg for alle kildetyper. Les denne **før** du legger til
> dokumenter — den dekker format, plassering, relasjoner og verifisering.

## Innhold

1. [Oversikt: Kildetyper og mapper](#1-oversikt)
2. [KDD tolkningsuttalelser](#2-kdd-tolkningsuttalelser)
3. [Sivilombudet-uttalelser](#3-sivilombudet-uttalelser)
4. [Rettspraksis (dommer)](#4-rettspraksis)
5. [Forarbeider (proposisjoner)](#5-forarbeider)
6. [Rundskriv](#6-rundskriv)
7. [Lovtekst og forskrift](#7-lovtekst-og-forskrift)
8. [Etter du har lagt til: Rebuild og verifisering](#8-rebuild-og-verifisering)
9. [Vanlige feil](#9-vanlige-feil)
10. [Referanse: Relasjonstyper og temaer](#10-referanse)

---

## 1. Oversikt

### Kildetyper og hvor de ligger

| Kildetype | `type:` i frontmatter | Node-type i graf | Mappe | Relasjon |
|-----------|----------------------|------------------|-------|----------|
| KDD-uttalelse | `tolkningsuttalelse` | `document` | `data/tolkningsuttalelser/kdd/` | `tolker` |
| Sivilombudet | `tolkningsuttalelse` | `document` | `data/tolkningsuttalelser/sivilombudet/` | `tolker` |
| Rettspraksis | `rettspraksis` | `court_ruling` | `data/rettspraksis/` | `anvender` |
| Forarbeider | `forarbeid` | `preparatory_work` | `data/forarbeider/` | `forarbeid-til` |
| Rundskriv | `rundskriv` | `circular` | `data/rundskriv/` | `veileder` |
| Lovtekst | `lov` | `law_text` | `data/lov/pbl/` | `hjemmel` |
| Forskrift | `forskrift` | `regulation_text` | `data/forskrift/tek17/` el. `sak10/` | `utfyller` |

### Hva skjer under rebuild?

`scripts/build_hypergraph.py` gjør følgende med hver `.md`-fil:

1. Parser YAML-frontmatter
2. Oppretter en **node** i grafen (med ID `data:{id}`)
3. Leser `related:`-feltet → oppretter **hyperkanter** til §§
4. For rettspraksis/forarbeider: parser §-referanser fra brødtekst automatisk
5. Trekker ut konsepter og temaer fra tekst og frontmatter
6. Genererer `text_snippet` for søkeindeksering

---

## 2. KDD tolkningsuttalelser

### Plassering

```
data/tolkningsuttalelser/kdd/{tema}/{årstall}-{saksnr}.md
```

Eksempel: `data/tolkningsuttalelser/kdd/dispensasjon/2024-24-1234-2.md`

### Minimal frontmatter

```yaml
---
id: kdd-2024-24-1234-2
type: tolkningsuttalelse
title: § 19-2 - Om dispensasjon fra byggegrense i reguleringsplan
short_title: KDD om dispensasjon fra byggegrense
summary: >
  Departementet uttaler at dispensasjon fra byggegrense krever at
  hensynene bak planen ikke blir vesentlig tilsidesatt.
topics:
  - dispensasjon
source_url: https://www.regjeringen.no/no/dokumenter/.../id1234567/
source_name: KDD
date: '2024-06-15'
last_verified: '2026-03-15'
status: gjeldende
issuer: KDD
case_reference: '24/1234-2'
question_summary: >
  Kan kommunen gi dispensasjon fra byggegrense i reguleringsplan
  for tilbygg?
conclusion_summary: >
  Dispensasjon kan bare gis dersom hensynene bak bestemmelsen ikke
  blir vesentlig tilsidesatt. Privatrettslige fordeler (arealgevinst)
  er ikke relevante fordeler i lovens forstand.
law_sections:
  - pbl-19-2
related:
  - pbl-19-2
conclusions:
  - Privatrettslige fordeler er ikke relevante fordeler etter pbl. § 19-2
  - Hensynene bak byggegrensen (estetikk, sol, utsyn) ble vesentlig tilsidesatt
---
```

### Brødtekst

```markdown
# § 19-2 - Om dispensasjon fra byggegrense i reguleringsplan

> **Kilde:** [regjeringen.no](https://www.regjeringen.no/...)
> **Referanse:** 24/1234-2

## Spørsmål

Vi viser til henvendelse av ...

## Departementets vurdering

...

## Konklusjon

...
```

### Sjekkliste

- [ ] `id` er unikt og følger mønsteret `kdd-{årstall}-{saksnr}`
- [ ] `law_sections` har minst én § (dette er påkrevd for tolkningsuttalelser)
- [ ] `related` peker til samme §§ som `law_sections`
- [ ] `topics` bruker eksisterende tema-IDer (se [seksjon 10](#10-referanse))
- [ ] `conclusions` har 1-3 korte juridiske funn
- [ ] Filen ligger i riktig tema-mappe

---

## 3. Sivilombudet-uttalelser

### Plassering

```
data/tolkningsuttalelser/sivilombudet/{tema}/{årstall}-{saksnr}.md
```

### Frontmatter

Identisk med KDD, men med disse forskjellene:

```yaml
issuer: Sivilombudet
source_name: Sivilombudet
source_url: https://www.sivilombudet.no/uttalelser/...
```

### Viktig

Sivilombudet-uttalelser har ofte `concepts:`-felt som beriker grafen:

```yaml
concepts:
  - forvaltningsrett
  - rammetillatelse
  - bortfall-tillatelse
```

---

## 4. Rettspraksis

### Plassering

```
data/rettspraksis/{referanse-id}.md
```

Eksempel: `data/rettspraksis/hr-2024-1567-a.md`

### Frontmatter

```yaml
---
id: hr-2024-1567-a
type: rettspraksis
title: Vik Ørland Eiendom — ansvarlig utførendes erstatningsansvar
short_title: HR-2024-1567-A
court: Høyesterett
reference: HR-2024-1567-A
date: '2024-09-20'
result: domfellelse
dissent: false
summary: >
  Ansvarlig utførende ble erstatningsansvarlig overfor boligkjøpere
  for manglende brannisolering. Presiserer terskelen fra Bori-serien.
topics:
  - ansvarsrett
  - brannsikkerhet
source_url: https://lovdata.no/dokument/HRSIV/avgjorelse/hr-2024-1567-a
source_name: Lovdata
last_verified: '2026-03-15'
status: gjeldende
related:
  - pbl-23-6
  - pbl-23-1
conclusions:
  - Ansvarlig utførende har selvstendig erstatningsansvar overfor tredjemann
  - Terskelen er alminnelig uaktsomhet ved brudd på grunnleggende sikkerhetskrav
---
```

### Brødtekst

```markdown
# HR-2024-1567-A — Vik Ørland Eiendom

> **Domstol:** Høyesterett | **Dato:** 2024-09-20 | **Resultat:** Domfellelse
>
> **Referanse:** [HR-2024-1567-A](https://lovdata.no/...)

## Berørte bestemmelser

- pbl. § 23-6
- pbl. § 23-1

## Sammendrag (ratio decidendi)

...

## Temaer

- Ansvarsrett
- Brannsikkerhet
```

### Viktig for rettspraksis

- §-referanser i brødteksten parses **automatisk** av `build_hypergraph.py`
- Du trenger altså ikke liste opp alle §§ i `related:` — skriv dem i teksten
  med formatet `§ 23-4` eller `pbl. § 23-4`, og de plukkes opp
- `related:` bør ha de **viktigste** §§ (1-3 stk), automatisk parsing legger til resten
- Bruk `court:` med verdier: `Høyesterett`, `Lagmannsrett`, `Tingrett`
- ID-konvensjon: `hr-2024-1567-a` (Høyesterett), `lb-2022-20040` (Borgarting),
  `lg-2023-37886` (Gulating)

---

## 5. Forarbeider

### Plassering

```
data/forarbeider/{dokument-id}.md
```

Eksempel: `data/forarbeider/prop-169-l-2020-2021.md`

### Frontmatter

```yaml
---
id: prop-169-l-2020-2021
type: forarbeid
title: >
  Prop. 169 L (2020-2021) — Endringer i plan- og bygningsloven
  (hjemmel for forskrift om parkeringsareal og nye regler om
  overvannsbehandling)
short_title: Prop. 169 L (2020-2021)
summary: >
  Proposisjonen endret dispensasjonsbestemmelsen (§ 19-2) ved å fjerne
  vilkårshjemmelen i fjerde ledd og klargjøre ordlyden i andre ledd.
  Også ny hjemmel for parkeringsforskrift og overvannshåndtering.
document_type: prop-l
parliament_session: 2020-2021
topics:
  - dispensasjon
  - infrastruktur-tilknytning
  - overgangsbestemmelser
source_url: https://www.regjeringen.no/no/dokumenter/prop.-169-l-20202021/id2856786/
source_name: Regjeringen
date: '2021-04-16'
last_verified: '2026-03-15'
status: gjeldende
related:
  - pbl-19-1
  - pbl-19-2
  - pbl-27-2
conclusions:
  - § 19-2 fjerde ledd (plikt til å vurdere vilkår) oppheves
  - «etter en samlet vurdering» fjernes fra § 19-2 andre ledd
  - Ny parkeringshjemmel i § 28-8
---
```

### Viktig for forarbeider

- `document_type:` er påkrevd. Gyldige verdier: `ot-prp`, `prop-l`, `nou`, `innst-o`, `innst-l`
- §-referanser i brødteksten parses **automatisk** (som rettspraksis)
- `related:` bør ha de **viktigste** §§ — typisk de som endres av proposisjonen
- `conclusions:` bør ha de viktigste lovgiverkonklusjonene — disse indekseres i BM25
- Forarbeider kobles til kapitler via `related:` (f.eks. `pbl-kap19`), og
  kapittel→§ ekspansjon sørger for at alle §§ i kapitlet finner forarbeidet

### Kapittel-heading format

For at `enrich_with_full_content()` skal fungere med B+C-strategi (hente
konklusjoner per §), bruk `### § 19-2 —`-headings i brødteksten:

```markdown
### § 19-2 — Dispensasjonsvilkår

Departementet foreslo å klargjøre ordlyden...
```

---

## 6. Rundskriv

### Plassering

```
data/rundskriv/{rundskriv-id}.md
```

Eksempel: `data/rundskriv/h-2-14-innsigelse.md`

### Frontmatter

```yaml
---
id: h-2-14-innsigelse
type: rundskriv
title: Rundskriv H-2/14 — Retningslinjer for innsigelse i plansaker
short_title: H-2/14 Innsigelse
summary: >
  Rundskrivet gir retningslinjer for bruk av innsigelse etter
  plan- og bygningsloven, og klargjør terskelen for når statlige og
  regionale myndigheter bør fremme innsigelse til kommunale planer.
topics:
  - medvirkning
  - reguleringsplan
  - kommuneplan
source_url: https://www.regjeringen.no/no/dokumenter/...
source_name: Regjeringen
date: '2014-02-17'
last_verified: '2026-03-15'
status: gjeldende
related:
  - pbl-5-4
  - pbl-5-5
  - pbl-5-6
  - pbl-11-16
  - pbl-12-13
conclusions:
  - Innsigelse bør kun fremmes ved nasjonale eller vesentlige regionale interesser
  - Tidlig dialog og planforum bør uttømmes før innsigelse vurderes
---
```

---

## 7. Lovtekst og forskrift

### Når oppdateres lovtekst?

Lovtekst oppdateres når Lovdata publiserer endringer — typisk etter
Stortingsvedtak. Forskriftstekst oppdateres tilsvarende.

### Plassering

```
data/lov/pbl/kap{nr}-{tittel}.md        # PBL-kapitler
data/forskrift/tek17/kap{nr}-{tittel}.md  # TEK17-kapitler
data/forskrift/sak10/kap{nr}-{tittel}.md  # SAK10-kapitler
```

### Frontmatter for lovtekst

```yaml
---
id: pbl-kap20
type: lov
title: Søknadsplikt
short_title: pbl. kap. 20
summary: >
  Kapittel 20 regulerer hvilke tiltak som krever søknad og tillatelse,
  unntak fra søknadsplikt, og tiltakshavers ansvar.
law_reference: pbl-kap20
chapter: "20"
topics:
  - soknadsplikt
  - unntak-soknadsplikt
  - bruksendring
source_url: https://lovdata.no/dokument/NL/lov/2008-06-27-71/KAPITTEL_6-1
source_name: Lovdata
date: '2024-01-01'
last_verified: '2026-03-15'
status: gjeldende
effective_date: '2024-01-01'
amendment_history: >
  Sist endret ved lov ... (i kraft ..., jf. Prop. ...)
related:
  - sak10-kap2
  - sak10-kap3
  - sak10-kap4
---
```

### Forskriftstekst

Identisk format, men med `type: forskrift`.

### Oppdateringsprosedyre for lovtekst

1. Sjekk Lovdata for gjeldende tekst
2. Oppdater innholdet i eksisterende kapittel-fil
3. Oppdater `date:`, `effective_date:`, `amendment_history:`
4. Oppdater også `data/lovdata_cache/{lov}_sections.json` (autoritativ §-kilde)
5. Oppdater `data/{lov}_struktur.yaml` hvis nye §§ er lagt til/fjernet
6. Rebuild hypergrafen

### Lovdata-cache

Filene i `data/lovdata_cache/` er den autoritative kilden for paragraflisten:

```
data/lovdata_cache/pbl_sections.json    # 247 PBL-paragrafer
data/lovdata_cache/sak10_sections.json  # 104 SAK10-paragrafer
data/lovdata_cache/tek17_sections.json  # 133 TEK17-paragrafer
```

Disse brukes av `classifier.py` for å validere §-IDer. Hvis en ny § legges
til i loven, **må** den inn her også.

### Strukturfiler

```
data/pbl_struktur.yaml   # Kapittel- og §-hierarki for PBL
data/sak10_struktur.yaml  # SAK10
data/tek17_struktur.yaml   # TEK17
```

Disse definerer kapittel→§-relasjoner og brukes av klassifisereren.
Oppdater disse ved nye §§ eller omstruktureringer.

---

## 8. Rebuild og verifisering

### Steg 1: Rebuild hypergrafen

```bash
python scripts/build_hypergraph.py
```

Sjekk output for:
- Antall noder og kanter (bør øke)
- Eventuelle feilmeldinger om ugyldig frontmatter
- `text_ref_stats` — viser automatisk-parsede §-referanser

### Steg 2: Kjør diagnostikk

```bash
python scripts/diagnose_hypergraph.py
```

Sjekk:
- `eckhoff_avg_depth` — bør øke eller holde seg stabil
- `orphaned_pct` — bør synke (færre §§ uten kilder)
- At de nye dokumentene dukker opp under riktige §§

### Steg 3: Kjør benchmark

```bash
python tests/test_broad_benchmark.py
```

Sjekk:
- `recall` — bør holde seg stabil eller øke
- `gold_doc_findability` — bør holde seg stabil
- Ingen regresjon i eksisterende benchmark-cases

### Steg 4: Test med et relevant spørsmål

```bash
python3 -c "
from byggsok.hypergraph_query import HypergraphQuery
hq = HypergraphQuery()
r = hq.resolve_question_broad(
    ['lov:pbl§19-2'],  # §§ som det nye dokumentet handler om
    keywords=['dispensasjon', 'byggegrense'],
    limit=10,
)
for x in r:
    print(f'{x[\"id\"]:40} score={x[\"relevance_score\"]:3} type={x[\"type\"]}')"
```

Sjekk at det nye dokumentet dukker opp i resultatene.

### Steg 5: Commit

```bash
git add data/... hypergraph.json
git commit -m "Legg til [kildetype]: [kort beskrivelse]"
```

---

## 9. Vanlige feil

| Feil | Symptom | Løsning |
|------|---------|---------|
| Mangler `related:` | Dokumentet dukker ikke opp i søk | Legg til §-referanser i `related:` |
| Feil i `id:` | Build feiler eller duplikater | Bruk lowercase, bindestreker, globalt unikt |
| Feil `type:` | Dokumentet ignoreres av build | Bruk nøyaktig: `tolkningsuttalelse`, `rettspraksis`, `forarbeid`, `rundskriv`, `lov`, `forskrift` |
| Feil tema-ID | Dokumentet faller utenfor tematisk søk | Bruk eksisterende temaer (se seksjon 10) |
| Mangler `law_sections:` | Tolkningsuttalelse uten §-kobling | Påkrevd for tolkningsuttalelser — legg til minst én |
| Mangler `conclusions:` | BM25 finner ikke forarbeid | Viktig for forarbeider — legg til 3-10 konklusjoner |
| §-format feil i tekst | Auto-parsing finner ikke referanser | Bruk `§ 19-2` eller `pbl. § 19-2` (med mellomrom etter §) |
| Fil i feil mappe | Feil type-klassifisering | KDD → `tolkningsuttalelser/kdd/`, dommer → `rettspraksis/` |

---

## 10. Referanse

### Relasjonstyper og vekter

| Relasjon | Brukes for | Vekt i rangering |
|----------|-----------|-----------------|
| `tolker` | KDD/Sivilombudet → §§ | 2.0 |
| `hjemmel` | Lovtekst → §§ | 2.5 |
| `utfyller` | Forskrift → §§ | 1.0 (3.0 ved hierarki-ekspansjon) |
| `anvender` | Rettspraksis → §§ | 2.5 |
| `forarbeid-til` | Forarbeider → §§ | 2.5 |
| `veileder` | Rundskriv → §§ | 1.0 |
| `relatert` | Fallback | 0.0 |

### Eckhoff-boost i søkeranking

Dokumenter av høyere rettskildenivå får automatisk RRF-boost:

| Kildetype | Boost |
|-----------|-------|
| `court_ruling` (rettspraksis) | +0.012 |
| `preparatory_work` (forarbeider) | +0.012 |
| `circular` (rundskriv) | +0.008 |
| `document` (KDD/Sivilombudet) | +0.000 (baseline) |

### Gyldige temaer

Disse tema-IDene brukes i `topics:`-feltet:

```
ansvarsrett              arealformaal             avstand-hovedregel
avstand-spesialtiltak    bortfall-av-tillatelse   bruksendring
dispensasjon             eksisterende-byggverk    ferdigattest
fradeling                grad-av-utnytting        hensynssone
hovedombygging           igangsettingstillatelse  infrastruktur-tilknytning
kommuneplan              konsekvensutredning      medvirkning
midlertidig-brukstillatelse  midlertidig-forbud  midlertidige-tiltak
naturfare                overgangsbestemmelser    plankrav
rammetillatelse          reguleringsplan          rekkefolgekrav
saksbehandling           soknadsplikt             statlig-planlegging
strandsone               tilsyn                   tiltaksklasse
ulovlighetsoppfoelging   universell-utforming     unntak-soknadsplikt
```

### ID-konvensjoner

| Kildetype | Mønster | Eksempel |
|-----------|---------|----------|
| KDD | `kdd-{årstall}-{saksnr}` | `kdd-2024-24-1234-2` |
| Sivilombudet | `somb-{årstall}-{saksnr}` | `somb-2023-4567` |
| Høyesterett | `hr-{årstall}-{nr}-a` | `hr-2020-312-a` |
| Lagmannsrett | `l{b/g/e/f}-{årstall}-{nr}` | `lb-2022-20040` |
| Ot.prp. | `ot-prp-{nr}-{sesjon}` | `ot-prp-45-2007-2008` |
| Prop. L | `prop-{nr}-l-{sesjon}` | `prop-169-l-2020-2021` |
| Rundskriv | `{serie}-{nr}-{årstall}` | `h-2-14-innsigelse` |
| Lovkapittel | `pbl-kap{nr}` | `pbl-kap19` |
| Forskrift-kap | `tek17-kap{nr}` | `tek17-kap12` |

---

## Relaterte filer

| Fil | Beskrivelse |
|-----|-------------|
| `data/schema/README.md` | Teknisk skjema for frontmatter |
| `data/schema/frontmatter.schema.json` | JSON Schema for validering |
| `data/KATEGORISERING.md` | Rettskildehierarki og kildetypeoversikt |
| `CONVERSION_GUIDE.md` | Konvertering fra ustrukturert til strukturert KDD |
| `scripts/build_hypergraph.py` | Bygge-pipeline (kode) |
| `scripts/diagnose_hypergraph.py` | Diagnostikk og metrikker |
| `tests/test_broad_benchmark.py` | Benchmark for søkekvalitet |
