# Kvalitetssjekk-prompt: TEK17 prosjekteringsverktøy — arkitekturstrategi

Bruk denne prompten i en ny chat (gjerne med Opus) for å få en
uavhengig vurdering av arkitekturstrategien.

---

## Kontekst

Vi bygger et AI-verktøy for prosjektering etter TEK17 (Byggteknisk
forskrift 2017, Norge). Verktøyet skal ta en tiltaksbeskrivelse
(f.eks. "Ny enebolig, 180 m², 2 etasjer") og produsere en
strukturert sjekkpunktliste over hvilke TEK17-krav som gjelder
og hva de konkret krever.

Verktøyet er en SEPARAT modul fra et eksisterende Q&A-system for
byggesak (Byggsok). Det deler underliggende data (lovtekster,
veiledninger) men har egen forretningslogikk.

## Foreslått arkitektur: Tre-lags regelmotor

### Lag 1: Tiltakstype → Applicability-profil (YAML)

DiBK har definert ~60 tiltakstyper (nybygg_bolig, tilbygg_over50,
bruksendring, riving_helt, etc.). Disse mappes til ~8 applicability-
profiler basert på TEK17 §1-2 som definerer unntak:

- **standard** — full TEK17 (nybygg, tilbygg, bruksendring)
- **driftsbygning** — §1-2(1) unntak, delvis kap 8/12/13
- **smaabygg_fritidsbolig** — §1-2(2) unntak, ≤30 m² / fritidsbolig
- **konstruksjon_anlegg** — §1-2(4), kap 8/12/13/14 "så langt det passer"
- **midlertidig_bygning** — §1-2(5)
- **bruksendring_tilleggsdel** — §1-2(8), spesifikke unntak
- **riving** — bare kap 1, 9, 10
- **eiendom** — TEK17 ikke relevant

Output: Hvilke TEK17-kapitler og -seksjoner gjelder (med ledd-presisjon).

### Lag 2: Kapittel-derivasjon (YAML, lettvekt)

Hvert TEK17-kapittel har sin EGEN kategoriseringsakse for å bestemme krav:

| Kapittel | Kategoriseringsakse | Deriveres fra |
|----------|---------------------|---------------|
| 7 Naturpåkjenninger | Fareklasse (F1-F3, S1-S3) | Lokasjon + bygningskritikalitet |
| 9 Ytre miljø | BRA-terskler (300m², 100m²) | Tiltakstype + BRA |
| 10 Konstruksjon | Konsekvensklasse (CC1-3) | Brukskategori + størrelse |
| 11 Brann | Brukskategori → RK → Brannklasse (1-4) | Brukskategori + etasjer + BRA |
| 12 Planløsning | Bygningstype + UU-terskel | Brukskategori + etasjer + boenheter |
| 13 Inneklima | Bygningsbruk (bolig/arbeid) + ROMTYPE | Brukskategori → per rom |
| 14 Energi | 13+ spesifikke bygningskategorier | Egen mapping (≠ brukskategori) |
| 15 Installasjoner | Systemtype + sikkerhetsklasse | Hvilke installasjoner finnes |

YAML-en definerer KUN:
1. Kapittelets kategoriseringsakse og derivasjonslogikk
2. Seksjon-betingelser (gjelder §12-3 heis? betinget av etasjer ≥ 3)
3. Nøkkelverdier per klasse ("BKL1 → R30, EI30")

YAML-en definerer IKKE:
- Rom/komponent-spesifikke krav (det er hundrevis av kombinasjoner)
- Detaljerte tabelloppslag per romtype
- Preaksepterte ytelser for hver bygningsdel

### Lag 3: AI-resolusjon (LLM)

LLM-en tar styringsparameterne fra lag 2 (BKL1, energikategori=småhus)
+ den faktiske TEK17-lovteksten + DiBK-veiledningen (som allerede
finnes i repoet) og resolver rom/komponent-spesifikke krav
interaktivt. F.eks.:

"Gitt brannklasse 1 — hva kreves for trapperom?"
→ LLM leser §11-14 + veiledning → "EI 30 vegger, B-s1,d0 overflater"

## Spørsmål til vurdering

### A. Er tre-lags-delingen riktig?

Er det korrekt å skille mellom:
- Bygningsnivå-kategorisering (YAML, deterministisk)
- Rom/komponent-nivå kravresolusjon (AI, interaktiv)

Eller burde vi prøve å kode mer/mindre i YAML?

### B. Er §1-2-basert profilering tilstrekkelig for lag 1?

§1-2 definerer unntak for spesifikke bygningskategorier. Men gjelder
dette bare for NYE bygninger? Hva med:
- Bruksendring der kravene avhenger av NY bruk (som vi ikke vet ennå)
- Eksisterende bygg der PBL §31-2 begrenser krav
- Sammensatte tiltakstyper ("nybygg bolig + garasje")

### C. Holder den forenklede parameterderivasjonen?

Vi utleder brannklasse fra brukskategori → risikoklasse → brannklasse
via forenklede regler. Men den virkelige §11-3-tabellen er mer
nyansert. Og energikategori-mapping (14 kategorier) passer ikke inn
i brukskategori (6 kategorier). Er forenklingen akseptabel, eller
leder den til systematiske feil?

### D. Hvordan håndtere kapitler som opererer på romnivå?

Kapittel 13 (inneklima) definerer krav PER ROMTYPE:
- Soverom: 26 m³/h per sengeplass
- Kjøkken: avtrekkshette ≥ 108 m³/h
- Bad: 54 m³/h avtrekk
- Generell ventilasjon: 1.2 m³/h per m² BRA

Disse er ikke bygningsnivå-parametre. De avhenger av romprogram.
Bør lag 2 ignorere dette helt (og la lag 3 håndtere det), eller
trenger vi en mellomting?

### E. Tiltaksklasser og dokumentasjonskrav

SAK10 tiltaksklasser (1-3) påvirker hvilke TEK17-krav som trenger
formell dokumentasjon og uavhengig kontroll. Er dette utenfor
scope for TEK17-prosjekteringsverktøyet, eller er det en del av
sjekkpunktet?

### F. Vedlikehold og validering

- TEK17 endres regelmessig. Er YAML + AI-lag lettere å vedlikeholde
  enn en ren kodebasert tilnærming?
- Hvordan validerer vi at systemet gir korrekte resultater?
- Er det risiko for at AI-laget "hallusinerer" krav som ikke finnes?

### G. Alternativstrategier

Finnes det fundamentalt bedre tilnærminger vi ikke har vurdert?
F.eks.:
- Ren LLM med strukturert TEK17-kontekst (ingen YAML-regelmotor)
- Tradisjonell regelmotor (f.eks. Drools/OPA) uten AI
- Hybrid med embeddings og retrieval for kravresolusjon
- Treningsdata-tilnærming (fine-tune på prosjekteringsrapporter)

## Eksisterende data i repoet

- TEK17 lovtekst for alle 133 seksjoner (JSON)
- TEK17 kapittelstruktur (YAML)
- DiBK veiledning med preaksepterte ytelser (~580 guidance-noder)
- KDD tolkningsuttalelser (~368 dokumenter)
- Komplett hypergraf over norsk byggesakslovgivning

## Forventet output

Gi en kritisk vurdering av strategien. Vær spesielt oppmerksom på:
1. Feil antakelser vi har gjort
2. Edge cases som bryter modellen
3. Vedlikeholdsproblemer på sikt
4. Om lag-delingen treffer riktig abstraksjonsnivå
5. Konkrete forslag til forbedring
