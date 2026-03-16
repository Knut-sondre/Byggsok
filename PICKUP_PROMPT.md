# Pickup-prompt: Forskrift-primær kontekststyring (Sesjon 17)

> Kopier teksten under og lim inn som første melding i en ny Claude Code-sesjon.

---

## Prompt

```
Vi jobber med Byggsok — en hypergraf over norsk byggesakslovgivning.
Les CLAUDE.md og TASKS.md for full kontekst.

## Hva er gjort (sesjon 15-17)

### DiBK-veiledninger integrert i hypergrafen (sesjon 15-16)

200 DiBK-veiledningsfiler (101 SAK10 + 99 TEK17) er konvertert fra
data/incoming/ til data/veileder/ og integrert i hypergrafen som
ny kildetype "guidance". Veiledning lastes som del av forskriftsteksten
via `read_section_texts(include_guidance=True)` — ikke som separat
søkeresultat.

### §-referanse-parsing og tema-ekstraksjon for veiledning (sesjon 17)

Veiledningsfiler får nå §-referanse-parsing fra brødtekst og
tema-ekstraksjon, likt rettspraksis og forarbeider.

Resultat: 925 nye kryssreferanse-kanter fra 196 veiledningsfiler.
Veiledning-dekning: 249 → 407 §§ (+158).

### Forskrift-primær kontekststyring (sesjon 17)

Ny `classify_source_priority()` i classifier.py avgjør automatisk
når SAK10/TEK17 er primærkilden. Når forskrift er primær:
- Veiledning får 5000 tegn/§ (vs 3000 standard)
- Forskriftstekst + veiledning dominerer konteksten
- KDD-uttalelser er supplement, ikke hovedkilde

### Eckhoff-løft (kumulativt)

| Metrikk | Sesjon 14 | Sesjon 16 | Sesjon 17 |
|---------|-----------|-----------|-----------|
| Eckhoff snittdybde | 2.69 | 3.20 | **3.52** |
| §§ med ≥3 kildetyper | 49.9% | 59.5% | **66.5%** |
| §§ med 0 kildetyper | 35 | 7 | **4** |
| Veiledning-dekning | 0 §§ | 249 §§ | **407 §§** |
| Isolerte §§ | — | 56 (11.5%) | **44 (9.0%)** |

---

## OPPGAVER (prioritert rekkefølge)

### 1. Hent manglende TEK17-veiledningsfiler [LAVT ARBEID]

34 TEK17-filer mangler fra incoming (kap. 12-15 delvis):
- tek17-12-12 til tek17-12-18 (7 filer)
- tek17-13-1 til tek17-13-16 (16 filer)
- tek17-14-1 til tek17-14-5 (5 filer)
- tek17-15-1 til tek17-15-6 (6 filer)

### 2. Hent Prop. 115 L (2024-2025) [LAVT ARBEID, HØY IMPACT]

Nyeste lovendring i PBL, vedtatt juni 2025. 48 endrede paragrafer.
Kritisk for gjeldende rett.

### 3. Hent KDD Lovkommentar til plandelen [LAVT-MIDDELS ARBEID]

Gratis kommentarutgave fra KDD (2022), dekker alle ~150 plandel-§§.

### 4. Bokstav-splitting for store veiledningsfiler [MIDDELS ARBEID]

Noen veiledningsfiler er svært store (SAK10 § 13-5: 101k tegn).
Bokstav-splitting kan redusere med 96% for målrettet oppslag.
Ikke blokkerende — guidance_max_chars begrenser allerede.

### 5. Nye KDD/Sivilombudet-uttalelser 2024-2025 [LAVT ARBEID]

Estimert 50-100 nye uttalelser totalt.

---

## Arkitekturvalg: Veiledning

- **Veiledning som forskriftskontekst**: Lastes via
  `read_section_texts(include_guidance=True)`, ikke som separat dokument
- **classify_source_priority()**: Avgjør når forskrift er primær
- **Kun graf-traversering i søk**: Guidance er utelatt fra
  `_SEARCHABLE_TYPES`, `_BM25_TYPES`, `_EMB_TYPES`
- **Eckhoff-nivå**: guidance teller som eget Eckhoff-nivå i diagnose
- **Ingen Eckhoff-boost/injeksjon**: Guidance er IKKE i `_ECKHOFF_BOOST`
- **§-ref parsing**: Veiledning inkludert i body §-ref parsing (925 kanter)
- **Tema-ekstraksjon**: Veiledning inkludert i tema-ekstraksjon

---

## Nøkkelfiler

| Fil | Innhold |
|-----|---------|
| `byggsok/classifier.py` | Trestegs-klassifisering + classify_source_priority() |
| `data/veileder/sak10/` | 101 strukturerte SAK10-veiledninger |
| `data/veileder/tek17/` | 99 strukturerte TEK17-veiledninger |
| `scripts/build_hypergraph.py` | Bygger hypergraf (inkl. veiledning §-ref + tema) |
| `scripts/diagnose_hypergraph.py` | Eckhoff-metrikker (inkl. guidance-nivå) |

## Lessons learned (sesjon 15-17)

1. **Veiledning er forskriftskontekst, ikke separat dokument** — DiBK-
   veiledning bør presenteres som del av forskriftsteksten, ikke som
   selvstendig søkeresultat. Den er bare relevant i kontekst av sin §.
2. **§-ref parsing gir store gevinster** — 925 nye kanter fra 196
   veiledningsfiler løftet Eckhoff fra 3.20 til 3.52 og dekning
   fra 249 til 407 §§.
3. **Forskrift-primær kontekststyring er viktig** — Når spørsmålet
   handler om det SAK10/TEK17 regulerer, bør forskrift + veiledning
   dominere. KDD-uttalelser er da supplement.
4. **TEK17 er IKKE relevant bare fordi PBL § 29-4 nevnes** — § 29-4
   handler om plassering/avstand. TEK17 er kun relevant for tekniske
   krav (f.eks. brannmotstand mellom bygg).
5. **Prop. 115 L mangler fortsatt** — 48 PBL-§§ endret juni 2025,
   kritisk for korrekte svar om gjeldende rett.
```
