# Research-rapporter — Utvidelse av kildegrunnlaget

Disse rapportene kartlegger hvordan vi systematisk kan utvide Byggsok-hypergrafen
med kilder fra **Lag 2** (tolkningsstøtte) og **Lag 3** (dybde) i kildehierarkiet.

## Rapportoversikt

| # | Rapport | Kilde | Prioritet |
|---|---------|-------|-----------|
| 1 | [Sivilombudet](01_sivilombudet.md) | Sivilombudets uttalelser om byggesak | Høy |
| 2 | [Statsforvalteren](02_statsforvalteren.md) | Statsforvalterens klagevedtak | Høy |
| 3 | [Rettspraksis](03_rettspraksis.md) | Domstolsavgjørelser (tingrett → Høyesterett) | Middels |
| 4 | [Rundskriv](04_rundskriv.md) | Rundskriv fra KDD/KMD | Høy |
| 5 | [DiBK-veiledninger](05_dibk_veiledninger.md) | Veiledninger til TEK17 og SAK10 | Høy |
| 6 | [Forarbeider](06_forarbeider.md) | Lovforarbeider til nøkkelbestemmelser | Middels |
| 7 | [Hypergraf-forbedringer](07_hypergraf-forbedringer.md) | Forbedringspunkter etter søketest | Middels |
| 8 | [Signal-word-dilution](08_signal-word-dilution.md) | Rangeringsproblem i resolve_question_broad() | Høy |

## Integrasjonsstrategi

Hver ny kildetype blir en ny nodetype i hypergrafen. Eksisterende
hyperkanter utvides til å inkludere de nye nodetypene, slik at en
paragrafoppslag gir et komplett bilde: lovtekst + tolkningsuttalelse +
ombudsuttalelse + rettspraksis + veiledning.
