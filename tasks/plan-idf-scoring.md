# Plan: Forbedre dokumentgjenfinning med IDF-vekting

## Rotårsaksanalyse

### Hva skjedde
KDD 24/2555 (om «varige synlige spor» som test for midlertidighet) scoret 47 poeng
(graph=33, text=14) og havnet på plass #25 av 626 kandidater. Gap-cutoff på
posisjon 15 kuttet den ut.

### Tre rotårsaker

1. **Ingen IDF-vekting av seksjoner** — pbl§20-1 kobler til 191 hyperkanter.
   Å matche pbl§20-1 er nesten meningsløst som diskriminerende signal, men gir
   identisk score (overlap×3 + relation×2) som en match på pbl§30-5 (kun 23 kanter).
   Resultatet: 40+ dokumenter klumper seg rundt score 33-42.

2. **Duplikate noder** — kdd-2024-24-2555 og kdd-2024-24_2555 eksisterer begge.

3. **Ingen konsept-nivå gjenfinning** — «varige synlige spor» er usynlig for
   søkemotoren.

## Endring 1: IDF-vektet seksjonscoring (høy effekt)

**Fil:** `byggsok/hypergraph_query.py`

Seksjonsoverlapp vektes med `log(total_edges / edges_for_section)`:
- pbl§20-1 (191 kanter): vekt ≈ 1.5 → mindre verdt å matche
- pbl§30-5 (23 kanter):  vekt ≈ 3.6 → mye mer verdt
- pbl§12-1 (89 kanter):  vekt ≈ 2.3

## Endring 2: Tema→seksjon-kobling (moderat effekt)

**Fil:** `byggsok/hypergraph_query.py`

Automatisk utvid section_ids basert på klassifiserte temaer:
`midlertidige-tiltak` → pbl§30-5, `dispensasjon` → pbl§19-2, etc.

## Endring 3: Dedup duplikate noder (datakvalitet)

**Fil:** `scripts/build_hypergraph.py`

## Endring 4: key_holdings-felt (lavere prioritet, krever LLM-batch)
