# Databasedesign for juridisk kunnskapsbase — Designanalyse

> Status: Under implementering
> Opprettet: 2026-03-11

## Oppsummering

Analysen av Byggsok-hypergrafen viser at **datamodellen er riktig** (hypergraf for n-ære relasjoner),
men **søkekomponentene trenger oppgradering**. Fire forbedringer implementeres:

1. BM25-ranking (erstatter boolsk keyword-match)
2. Norsk stemming (erstatter manuell synonym-tabell)
3. Reciprocal Rank Fusion (erstatter additiv scoring)
4. Vektorembeddings (ny semantisk søkekanal)

Se fullstendig analyse i `/root/.claude/plans/imperative-swimming-seahorse.md`.

## Implementeringsstatus

- [ ] BM25-ranking i tekstsøk
- [ ] Norsk stemming
- [ ] RRF-fusjon
- [ ] Vektorembeddings
- [ ] Evalueringsrammeverk
