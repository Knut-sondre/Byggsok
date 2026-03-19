# Signal-word-dilution i resolve_question_broad()

> Dato: 2026-03-19
> Kontekst: Ved spørsmål om bruksendring næring→bolig i 1930-tallsbygg og
> TEK17-krav/§31-4-unntak, returnerte resolve_question_broad() dokumenter
> om husvogner, knuseverk og lektere istedenfor direkte relevante uttalelser
> om eksisterende byggverk og tekniske krav.

---

## Sammendrag

`resolve_question_broad()` har et systematisk rangeringsproblem der
**signal-word-ekspansjon** og **sub-node-ekspansjon** blåser opp
kandidatpoolen med generiske SAK10-seksjoner. Dokumenter koblet til
mange generiske bestemmelser får kunstig høy score, mens smale,
spesialiserte dokumenter drukner.

Problemet er **ikke** tagging — dokumentene er korrekt tagget med
riktige temaer og seksjoner i hypergrafen. Problemet er algoritmisk.

---

## Rotårsaksanalyse

### Testet scenario

**Spørsmål:** «Ved bruksendring fra næring til bolig i et bygg fra
1930-tallet, hvilke TEK17-krav utløses fullt ut, hvilke kan fravikes
etter § 31-4, og hvem har bevisbyrden for at fravik er forsvarlig?»

**Klassifiserte seksjoner (7 stk):**
- `lov:pbl§31-2`, `lov:pbl§31-4`
- `lov:tek17§1-2`, `lov:tek17§11-1`, `lov:tek17§12-1`, `lov:tek17§13-1`, `lov:tek17§14-1`

**Temaer:** `bruksendring`, `eksisterende-byggverk`

**Keywords:** bruksendring, næring til bolig, TEK17, eksisterende byggverk,
31-4, unntak, forsvarlig, 1930

### Hva som skjedde med søkeseksjonene

7 input-seksjoner ble ekspandert til **51 søkeseksjoner**:

| Ekspansjonstype | Antall | Seksjoner |
|-----------------|--------|-----------|
| Input (klassifisert) | 7 | pbl§31-2, pbl§31-4, tek17§1-2, §11-1, §12-1, §13-1, §14-1 |
| Hierarki-ekspansjon | 1 | sak10§19-3 |
| Signal-words fra keywords | 6 | sak10§2-1, §2-2, §4-1, §4-2, §4-3, + sak10§19-3-gen |
| Sub-node-ekspansjon (tek17§1-2) | 37 | tek17§1-2-gen, -ledd1 ... -ledd9, etc. |

### Problem 1: Signal-word-seksjoner favoriserer generiske dokumenter

Signal-word-ekspansjonen la til SAK10 §§ 2-1, 2-2, 4-1, 4-2, 4-3
basert på keywords som «bruksendring» og «unntak». Disse er **generiske
bestemmelser** som hundrevis av dokumenter er koblet til.

Resultat i grafkanalen (`resolve_question_ranked`):

| Dokument | Overlap | Kjernetreff | Signal-treff | Graph score |
|----------|---------|-------------|--------------|-------------|
| Husvogn (kdd-2017-17-5351-2) | 10 | 2 (§31-2, tek17§1-2) | 5 (sak10§2-1, §2-2, §4-1, §4-2, §19-3) | **90** |
| Knuseverk (kdd-2018-18-1556-2) | 10 | 2 | 5 | **90** |
| Midlertidig (kdd-2014-14-1269-3) | 10 | 2 | 5 | **90** |
| Slokkeanlegg (kdd-2023-23-2527) | 7 | 6 (§31-2, §31-4, tek17§1-2, §11-1, §13-1, §14-1) | 0 | **67** |
| Eldre bygg (kdd-2022-22-1943-2) | 8 | 3 | 3 | **78** |
| Kostnader (kdd-2014-14-6652-2) | 6 | 2 | 2 | **60** |

**Nøkkelinnsikt:** Støydokumentene treffer 5 signal-word-seksjoner
fordi de nevner SAK10 §§ 2-1, 4-1, 4-2 i passasjeform (generelle
søknadsplikt-diskusjoner). Slokkeanlegg-dokumentet treffer 6
*kjerneseksjoner* men 0 signal-word-seksjoner — og taper likevel.

### Problem 2: Sub-node-ekspansjon er for aggressiv

TEK17 § 1-2 ekspanderes til 37 sub-noder (`ledd1`-`ledd9`, `gen`, etc.).
Dokumenter som nevner *hvilket som helst* ledd — f.eks. `ledd5` om
midlertidige bygninger — får treff. Midlertidig-dokumentet treffer
`tek17§1-2-ledd5` (midlertidige bygninger) som er irrelevant for
spørsmålet om næring→bolig.

### Problem 3: Alle seksjonstreff vektes likt

Score-formelen `overlap * 3 + relation_score * 2 + theme_score * 5`
gir like mye for et treff på `sak10§4-2` (signal-word om
anleggsbrakker) som for `pbl§31-4` (kjernen i brukerens spørsmål).

### Tema-matching fungerer, men kompenserer ikke

Slokkeanlegg-dokumentet har tema-overlap 2 (`bruksendring` +
`eksisterende-byggverk`) = +10 poeng. Husvogn har 0. Men +10 poeng
kompenserer ikke for 3 ekstra signal-word-treff × 3 poeng = +9 poeng
pluss relasjonsvekter.

---

## Dokumenter som BURDE vært funnet (men ikke ble)

| # | Dokument | Direkte relevans | Graph score | RRF-rangering |
|---|----------|-----------------|-------------|---------------|
| 1 | KDD 23/2527 — Slokkeanlegg ved boenheter på loft | § 31-2 relevansvurdering, § 31-4 unntak, brannsikkerhet | 67 | Utenfor topp 18 |
| 2 | KDD 23/4274-3 — Underbygging og bruksendring, TEK17 § 1-2(8) | TEK17 § 1-2(8) gjelder IKKE næring→bolig, § 31-4 sikkerhetsventil | 87 | Utenfor topp 18 |
| 3 | KDD 22/1943-2 — Bruksendring av eldre bygning | Eksakt scenario, unntak fra tekniske krav | 78 | Utenfor topp 18 |
| 4 | KDD 14/6652-2 — Uforholdsmessige kostnader § 31-2(4) | Detaljert om forsvarlighetsvurdering, bevisbyrde | 60 | Utenfor topp 18 |
| 5 | KDD 23/4597-2 — Nye dispensasjoner ved bruksendring | Bruksendring hele bygget → alle krav gjelder | 33 | Utenfor topp 18 |
| 6 | KDD 23/2680-2 — Sammenføyning bruksenheter, ny § 31-4 | Bevisbyrde eksplisitt på søker | Topp 18 (plass 11) | Funnet, men rangert lavt |
| 7 | Prop. 64 L (2020-2021) — Forarbeider § 31-2 og § 31-4 | Selve forarbeidet til bestemmelsene | Topp 18 (plass 12) | Funnet, men rangert lavt |

## Dokumenter som BLE funnet (men er støy)

| # | Dokument | Hvorfor irrelevant | Graph score | RRF-rang |
|---|----------|--------------------|-------------|----------|
| 1 | KDD 17/5351-2 — Husvogn på tomt | Midlertidige tiltak, ikke bruksendring | 90 | **#1** |
| 2 | KDD 18/1556-2 — Knuseverk | Midlertidige anlegg | 90 | **#2** |
| 3 | KDD 22/5620-3 — Avvikling av heis | Tilgjengelighet, ikke konvertering | 50 | **#3** |
| 4 | KDD 14/1269-3 — Midlertidig bygning | Generelt om midlertidighet | 90 | **#4** |

---

## Foreslåtte løsninger

### Løsning A: Seksjonstiering (anbefalt)

Innfør distinksjon mellom input-seksjoner og ekspanderte seksjoner
i overlap-scoring:

```python
# Nåværende: alle treff teller likt
overlap * 3

# Foreslått: tier-vektet overlap
tier1_overlap * 3    # Brukerens klassifiserte §§
tier2_overlap * 2    # Hierarki-ekspansjon
tier3_overlap * 1    # Signal-word-seksjoner
tier4_overlap * 1.5  # Sub-node-ekspansjon
```

**Forventet effekt:**
- Slokkeanlegg: 6×3 + 1×1.5 = 19.5 (tier 1 dominerer)
- Husvogn: 2×3 + 5×1 + 1×1.5 = 12.5 (signal-treff teller lite)

### Løsning B: Signal-words som egen RRF-kanal

Flytt signal-word-seksjoner ut av grafkanalen og inn i en **egen
RRF-kanal** med lavere vekt. Grafkanalen bruker kun input-seksjoner
+ hierarki-ekspansjon.

### Løsning C: Begrens sub-node-ekspansjon

Ekspander sub-noder bare for seksjoner som brukeren eksplisitt har
valgt (f.eks. `tek17§1-2-ledd8`), ikke for alle input-seksjoner.

### Løsning D: Tema-boost økning

Øk tema-vekten fra 5 til 8-10, slik at dokumenter med riktig tema
(bruksendring + eksisterende-byggverk) får nok bonus til å overstyre
signal-word-støy.

---

## Workaround (nåværende)

Ved spørsmål om eksisterende byggverk / § 31-2 / § 31-4, supplér
`resolve_question_broad()` med direkte `hq.search(section='31-2')`
og les de mest relevante dokumentene manuelt. Dette ga 7 direkte
relevante kilder som søkemotoren ikke fant.

---

## Testcase for regresjon

Bruk dette som benchmark-case for å verifisere at en fix fungerer:

```python
section_ids = ["lov:pbl§31-2", "lov:pbl§31-4", "lov:tek17§1-2",
               "lov:tek17§12-1", "lov:tek17§11-1", "lov:tek17§13-1",
               "lov:tek17§14-1"]
theme_ids = ["bruksendring", "eksisterende-byggverk"]
keywords = ["bruksendring", "næring til bolig", "TEK17",
            "eksisterende byggverk", "31-4", "unntak", "forsvarlig"]

# Gold docs som MÅ være i topp 10:
gold_docs = [
    "kdd-2023-23-2527",   # Slokkeanlegg loft
    "kdd-2023-23-4274-3", # Underbygging/TEK17 § 1-2(8)
    "kdd-2022-22-1943-2", # Bruksendring eldre bygning
    "kdd-2014-14-6652-2", # Uforholdsmessige kostnader
]
```
