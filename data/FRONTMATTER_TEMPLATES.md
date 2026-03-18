# Frontmatter-standarder for Byggsok

> Denne filen definerer obligatoriske og valgfrie frontmatter-felt
> per dokumenttype. Alle nye og oppdaterte filer skal følge disse
> standardene. Build-scriptet (`scripts/build_hypergraph.py`)
> validerer mot disse.
>
> Sist oppdatert: 2026-03-18 (sesjon 26)

---

## Kjernefelt (obligatoriske for ALLE dokumenttyper)

```yaml
id: <unik-id>                # Node-ID i grafen. Format varierer per type.
type: <dokumenttype>          # En av: tolkningsuttalelse, rettspraksis,
                              #   forarbeid, rundskriv, lov, forskrift, veiledning
title: <full tittel>          # Beskrivende tittel. Vises i søkeresultater.
short_title: <kort tittel>    # Kompakt visning (maks 70 tegn).
summary: >                   # 2-4 setninger. Brukes i søk og ranking.
  Kort oppsummering av innholdet.
date: '2024-06-15'           # ALLTID full ISO-dato (YYYY-MM-DD).
                              # Aldri bare årstall. Bruk -01-01 om bare år er kjent.
status: gjeldende             # gjeldende | opphevet | delvis_oppdatert
source_url: <url>             # Lenke til primærkilde (Lovdata, regjeringen.no, DiBK)
source_name: <kilde>          # KDD | Sivilombudet | Lovdata | DiBK | Regjeringen
last_verified: '2026-03-18'  # Sist sjekket mot kilden
```

---

## Koblingsfelter (obligatoriske for alle rettskilder)

```yaml
law_sections:                 # §§ dokumentet DIREKTE tolker/regulerer/veileder.
  - pbl-29-4                  # Primær-kobling. Brukes for graftraversering.
  - sak10-4-1                 # Format: {lov}-{paragraf} (uten §-tegn)
related:                      # §§ som INDIREKTE berøres. Sekundære koblinger.
  - pbl-20-1                  # Brukes for bredere søk, men ikke primær ruting.
topics:                       # Tema-tagger fra de ~35 definerte temaene.
  - dispensasjon               # Se data/temaer.yaml eller diagnose for gyldige verdier.
  - avstand-hovedregel
concepts:                     # Juridiske begreper, nøkkelord, fagtermer.
  - garasje                   # Fri-form, men bruk konsistent terminologi.
  - bruksendring              # Brukes for keyword-søk og BM25-matching.
  - nabosamtykke
```

### Distinksjon: `law_sections` vs `related`

| Felt | Betydning | Eksempel |
|------|-----------|---------|
| `law_sections` | §§ dokumentet **direkte handler om** | En KDD-uttalelse om avstandskrav: `[pbl-29-4]` |
| `related` | §§ som **også nevnes/berøres** | Samme uttalelse nevner søknadsplikt: `[pbl-20-1]` |

**Regel**: Hvis du fjerner en § fra `law_sections`, mister dokumentet sin primærkontekst. Hvis du fjerner en § fra `related`, mister det bare en sekundærreferanse.

---

## Type-spesifikke felt

### Tolkningsuttalelse (KDD og Sivilombudet)

```yaml
type: tolkningsuttalelse
issuer: KDD                   # KDD | Sivilombudet
case_reference: '20/3307-4'  # Saksnummer
conclusions:                  # Hovedkonklusjoner (1-3 stk)
  - >
    Kommunen kan ikke kreve nabosamtykke som vilkår
    for dispensasjon fra avstandskravet.
```

Sivilombudet har i tillegg:
```yaml
question_summary: >           # Hva klager/spørsmål gjaldt
  Om kommunens avslag på byggesøknad var korrekt.
conclusion_summary: >         # Ombudets konklusjon
  Kommunen hadde ikke tilstrekkelig grunnlag.
```

### Rettspraksis

```yaml
type: rettspraksis
court: Høyesterett            # Høyesterett | Lagmannsrett | Rt
reference: HR-2015-1092-A     # Formell sitering
result: opphevet              # opphevet | stadfestet | frifinnelse | erstatning
dissent: false                # Om det var dissens
conclusions:
  - >
    Plankravet i § 12-1 gjelder også for tiltak
    som i seg selv er søknadspliktige.
```

### Forarbeid

```yaml
type: forarbeid
document_type: prop-l         # prop-l | ot-prp | nou | innst
parliament_session: '2016-2017'
conclusions:
  - >
    § 12-14 forenkles slik at reguleringsplaner
    kan oppheves uten full planprosess.
```

### Rundskriv

```yaml
type: rundskriv
conclusions:
  - >
    Opparbeidelseskravet i § 18-1 omfatter
    også private veier som betjener flere eiendommer.
```

### Lov / Forskrift

```yaml
type: lov                     # eller: forskrift
law_reference: pbl-kap1       # Kapittelreferanse
chapter: '1'                  # Kapittelnummer som streng
effective_date: '2009-07-01'  # Ikrafttredelse
amendment_history: >          # Endringshistorikk
  Endret ved lov 2014-06-20 nr 52.
```

### Veiledning (DiBK)

```yaml
type: veiledning
# Kjernefelt + koblingsfelter er tilstrekkelig.
# Veiledning har ikke conclusions — innholdet ER veiledningen.
```

---

## Kvalitetskrav

### Obligatorisk for alle filer

1. **`date`** skal alltid være full ISO-dato (`YYYY-MM-DD`)
2. **`law_sections`** skal inneholde minst 1 § (dokumentet må handle om noe)
3. **`topics`** skal inneholde minst 1 tema
4. **`summary`** skal være 2-4 setninger, beskrive innholdet presist
5. **`source_url`** skal være fungerende lenke til primærkilde

### Valideringsregler

- §-referanser i `law_sections` og `related` valideres mot
  `pbl_struktur.yaml`, `sak10_struktur.yaml`, `tek17_struktur.yaml`
- `topics` valideres mot definerte temaer i hypergrafen
- `date` må matche mønsteret `YYYY-MM-DD`
- `type` må være en av de 7 definerte typene

---

## Berikelsesprosess (LLM-assistert)

Når metadata legges til eller oppdateres med LLM:

```yaml
llm_enriched: true            # Flagg at metadata er LLM-generert
enrichment_version: 1         # Versjon av berikelsesprosessen
```

### Viktige regler for LLM-berikelse

1. **Les ALLTID lovteksten** før du velger `law_sections` og `topics`.
   Bruk `read_section_texts()` eller les fra `data/lov/`/`data/forskrift/`.
2. **Les ALLTID dokumentets body-tekst** for å identifisere §-referanser.
3. **Krysssjekk** at `law_sections` matcher faktiske §-referanser i teksten.
4. **`concepts`** skal være konkrete fagtermer fra dokumentet, ikke abstrakte.
5. **`summary`** skal oppsummere dokumentets *konklusjon/innhold*, ikke bare
   at det handler om et tema.

---

## Metadata-hull per dokumenttype (status 2026-03-18)

| Dokumenttype | Filer | Mangler | Prioritet |
|-------------|-------|---------|-----------|
| Veiledning (TEK17/SAK10) | 200 | `short_title`, `summary`, `topics`, `concepts`, `source_name`, `last_verified`, `status`, `law_sections` | **1 — Start her** |
| Rettspraksis | 54 | `law_sections` (har bare `related`), `concepts`, 13 filer med dato bare som år | 2 |
| Forarbeider | 8 | `law_sections` (har bare `related`), `concepts` | 3 |
| Rundskriv | 21 | `law_sections` (har bare `related`), `concepts` | 4 |
| KDD | 368 | `concepts`, datoformat-variasjon | 5 |
| Sivilombudet | 259 | Best metadata, men review av `concepts`-dekning | 6 |
