# Plan: Utvide CROSS_LAW-mappinger

**Status:** Ferdig ✅
**Dato:** 2026-03-06

## Bakgrunn

Hypergrafen hadde to krysslov-mappingtabeller:
- `CROSS_LAW_SAK10_TEK17` — 18 koblinger mellom SAK10 og TEK17
- `CROSS_LAW_PBL_SAK10` — 15 koblinger mellom PBL og SAK10
- **Ingen PBL↔TEK17-mappinger i det hele tatt**

### Problemer identifisert
1. **Manglende PBL↔TEK17**: PBL delegerer tekniske krav til TEK17 (via §29-5 mfl.), men ingen koblinger eksisterte
2. **Ufullstendige PBL↔SAK10**: Viktige koblinger manglet (kap 21, 23, 24, 25, 30, 31)
3. **Ufullstendige SAK10↔TEK17**: Manglet koblinger for unntak (§4-1), plassering (§6-3), kvalitetssikring, ansvar
4. **Bug**: `sak10§6-2 → tek17§3-2` — TEK17 §3-2 eksisterer ikke (kun §3-1)
5. **Nummersammenfall**: Flere koblinger var basert på tilfeldig like paragrafnumre (sak10§11-1↔tek17§11-1, sak10§12-1↔tek17§12-1), ikke reelle juridiske sammenhenger

## Gjennomførte endringer

### 1. Ny PBL↔TEK17-tabell (18 koblinger)

| PBL | TEK17 | Beskrivelse |
|-----|-------|-------------|
| §27-1 | §15-5, §15-7 | Vannforsyning |
| §27-2 | §15-6, §15-8 | Avløp |
| §27-5 | §14-1, §14-4 | Fjernvarme → energi |
| §28-1 | §7-1, §7-2, §7-3, §9-3 | Byggegrunn, sikkerhet |
| §28-7 | §8-1, §8-3 | Ubebygd areal |
| §28-10 | §13-11, §15-8 | Overvann |
| §29-3 | §12-1, §12-2, §12-3, §8-2 | Universell utforming |
| §29-4 | §6-1, §6-2, §6-3, §5-1 | Plassering, høyde, avstand |
| §29-5 | §11-1, §10-1, §13-1, §14-1 | Tekniske krav (delegering) |
| §29-6 | §15-1, §15-2, §15-3 | Tekniske installasjoner |
| §29-7 | §3-1 | Byggevarer |
| §29-8 | §9-5, §9-6, §9-7, §9-8 | Avfallshåndtering |
| §29-9 | §15-12, §15-13, §16-1 | Heis, rulletrapp |
| §29-10 | §9-1, §9-2, §13-1, §17-1 | Miljøkrav |
| §30-4 | §10-1, §10-2 | Varige konstruksjoner |
| §30-5 | §1-2 | Midlertidige bygninger |
| §31-2 | §1-2 | Eksisterende bygg |
| §31-13 | §12-1 | UU eksisterende bygg |

### 2. Utvidet PBL↔SAK10 (15 → 33 koblinger)

Nye koblinger inkluderer:
- §21-1 → §6-1 (forhåndskonferanse)
- §21-3 → §5-2 (nabovarsel)
- §21-7 → §7-1/2/3 (tidsfrister)
- §21-10 → §8-1/2 (ferdigattest)
- §22-2 → §13-6, §22-3 → §13-1/2 (sentral godkjenning)
- §23-2/4/5/6/7 → §12-2/3/4/5 (ansvar)
- §23-8 → §11-1/3 (ansvarsrett)
- §24-2 → §14-6/7/8 (kontroll)
- §25-2 → §15-2 (tilsyn)
- §29-1 → §5-4 (utforming)
- §30-1 → §3-2 (driftsbygninger)
- §31-12 → §19-1/5 (utbedring)
- §32-8 → §16-1/2 (overtredelsesgebyr)

### 3. Utvidet SAK10↔TEK17 (18 → 22 koblinger)

Endringer:
- **Fjernet bug**: `sak10§6-2 → tek17§3-2` (eksisterer ikke)
- **Fjernet nummersammenfall**: `sak10§11-1 → tek17§11-1`, `sak10§12-1 → tek17§12-1/2`, `sak10§6-1 → tek17§3-1`, `sak10§6-2 → tek17§3-1`
- **Utvidet §14-2**: La til `tek17§10-2` (konstruksjon) og `tek17§13-1` (ventilasjon) i tillegg til brann
- **Nye**: §4-1 → kap 5-6 (unntak/måleregler), §5-4 → kap 2, §6-3 → kap 6, §10-1 → §2-1, §12-3 → §2-2, §12-4 → §2-3/4, §19-3 → §1-2

## Resultater (rebuild)

| Metrikk | Før | Etter |
|---------|-----|-------|
| SAK10↔TEK17 koblinger | ~300 | 446 |
| PBL↔SAK10 koblinger | ~1000 | 1683 |
| PBL↔TEK17 koblinger | 0 | 872 |
| Noder | ~1460 | 1467 |
| Hyperkanter | 927 | 927 |
| Phantom nodes fjernet | — | 3 (tek17§17-2, tek17§7-27, tek17§7-28) |
