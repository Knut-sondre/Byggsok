#!/usr/bin/env python3
"""Evaluering av embedding-modellens kvalitet for norsk juridisk tekst.

Tester om paraphrase-multilingual-MiniLM-L12-v2 fanger semantisk
likhet mellom norsk-juridiske begreper og formuleringer.

Tre testkategorier:
1. Synonym-par: Begreper som betyr (nesten) det samme
2. Parafrase-par: Samme juridiske konsept, forskjellig formulering
3. Negativ-par: Begreper som IKKE bør matche (forventet lav score)

Terskel-kriterier:
- Synonym-par snitt > 0.5 = akseptabel, > 0.7 = god
- Negativ-par snitt < 0.3 = god separasjon
- Delta (synonym_snitt - negativ_snitt) > 0.3 = brukbar diskriminering
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

import numpy as np

# ── Testkategorier ────────────────────────────────────────────────

# Kategori 1: Synonym-par (begreper med lik/overlappende betydning)
SYNONYM_PAIRS: list[tuple[str, str]] = [
    # Byggesak - søknadsplikt og unntak
    ("søknadsplikt", "meldeplikt"),
    ("unntak fra søknadsplikt", "fritatt fra søknad"),
    ("søknadspliktig tiltak", "tiltak som krever søknad"),
    ("ansvarsrett", "godkjenning av foretak"),
    ("tiltakshaver", "byggherre"),
    ("ansvarlig søker", "SØK"),
    ("ansvarlig prosjekterende", "PRO"),
    ("uavhengig kontroll", "tredjepartskontroll"),
    ("ferdigattest", "sluttdokumentasjon"),
    ("midlertidig brukstillatelse", "brukstillatelse"),
    ("rammetillatelse", "prinsippgodkjenning"),
    ("igangsettingstillatelse", "IG-tillatelse"),
    # Dispensasjon
    ("dispensasjon", "unntak fra plan"),
    ("dispensasjon fra reguleringsplan", "fravikelse fra arealplan"),
    ("vesentlig tilsidesettelse", "grunnleggende hindring"),
    ("fordeler og ulemper", "interesseavveining"),
    # Plan
    ("reguleringsplan", "detaljplan"),
    ("kommuneplan", "overordnet arealplan"),
    ("arealformål", "reguleringsformål"),
    ("hensynssone", "faresone"),
    ("rekkefølgekrav", "rekkefølgebestemmelse"),
    ("utbyggingsavtale", "avtale om infrastruktur"),
    ("plankrav", "reguleringsplankrav"),
    ("planbestemmelse", "reguleringsbestemmelse"),
    # Eiendom og naboforhold
    ("avstand til nabogrense", "4-metersregelen"),
    ("nabovarsel", "varsel til naboer"),
    ("nabomerknader", "naboprotester"),
    ("grunnflate", "bebygd areal"),
    ("utnyttingsgrad", "grad av utnytting"),
    ("bruksareal", "BRA"),
    # Tekniske krav
    ("brannsikkerhet", "brannkrav"),
    ("energikrav", "energieffektivitet"),
    ("universell utforming", "tilgjengelighet"),
    ("boenhet", "selvstendig bolig"),
    ("tilbygg", "påbygg"),
    ("garasje", "carport"),
    # Strandsonevern
    ("strandsonen", "100-metersbeltet"),
    ("byggeforbud i strandsonen", "forbud mot tiltak ved sjøen"),
    # Ulovlighetsoppfølging
    ("ulovlig tiltak", "ulovlig byggearbeid"),
    ("pålegg om retting", "rettingsvedtak"),
    ("tvangsmulkt", "løpende tvangsmulkt"),
    ("overtredelsesgebyr", "sanksjonsgebyr"),
    # Eksisterende bygg
    ("bruksendring", "omregulering av bruk"),
    ("hovedombygging", "totalrenovering"),
    ("vesentlig endring", "betydelig ombygging"),
    # Forvaltningsrett
    ("forhåndsvarsel", "varsel før vedtak"),
    ("klage på vedtak", "forvaltningsklage"),
    ("sakskostnader", "dekning av utgifter"),
    ("ekspropriasjon", "tvangserverv"),
    ("innløsning", "tvungen overtakelse"),
]

# Kategori 2: Parafrase-par (samme juridiske konsept, annen formulering)
PARAPHRASE_PAIRS: list[tuple[str, str]] = [
    (
        "Kan jeg bygge garasje uten å søke kommunen?",
        "Er det søknadsplikt for oppføring av garasje?",
    ),
    (
        "Hvor nært naboen kan jeg bygge?",
        "Hva er avstandskravet til nabogrense etter plan- og bygningsloven?",
    ),
    (
        "Hva skjer hvis jeg bygger uten tillatelse?",
        "Konsekvenser av ulovlig byggearbeid etter PBL kapittel 32",
    ),
    (
        "Kan kommunen gi dispensasjon fra reguleringsplanen?",
        "Vilkår for å fravike arealplan etter PBL § 19-2",
    ),
    (
        "Hvor stort tilbygg kan jeg sette opp selv?",
        "Tiltak uten ansvarsrett - størrelsesbegrensning for tilbygg",
    ),
    (
        "Trenger jeg uavhengig kontroll?",
        "Når er det krav om tredjepartskontroll etter SAK10?",
    ),
    (
        "Hva er tidsfristen for kommunens saksbehandling?",
        "Saksbehandlingsfrister etter SAK10 kapittel 7",
    ),
    (
        "Kan jeg bruke huset før jeg får ferdigattest?",
        "Vilkår for midlertidig brukstillatelse",
    ),
    (
        "Hva er reglene for bygging i strandsonen?",
        "Byggeforbud i 100-metersbeltet langs sjøen",
    ),
    (
        "Må naboen varsles før jeg bygger?",
        "Krav til nabovarsling ved byggesøknad",
    ),
    (
        "Hva er forskjellen mellom rammetillatelse og igangsettingstillatelse?",
        "To-trinns søknadsbehandling i byggesaker",
    ),
    (
        "Kan jeg endre bruken av garasjen til hybel?",
        "Bruksendring fra garasje til boenhet - søknadsplikt",
    ),
    (
        "Kommunen brukte for lang tid på søknaden min",
        "Oversittelse av saksbehandlingsfrist - rettsvirkning",
    ),
    (
        "Må jeg ha arkitekt for å søke om tilbygg?",
        "Krav til ansvarlig prosjekterende for mindre tiltak",
    ),
    (
        "Naboen har bygget for nært grensen min",
        "Avstandskrav til nabogrense - § 29-4",
    ),
]

# Kategori 3: Negativ-par (bør IKKE matche — ulike juridiske temaer)
NEGATIVE_PAIRS: list[tuple[str, str]] = [
    ("dispensasjon fra reguleringsplan", "brannsikkerhet i tunneler"),
    ("søknadsplikt garasje", "energikrav passivhus"),
    ("avstand nabogrense", "kommuneplanens arealdel"),
    ("ferdigattest", "strandsoneforvaltning"),
    ("ulovlighetsoppfølging", "universell utforming"),
    ("rekkefølgekrav", "brannteknisk prosjektering"),
    ("tvangsmulkt", "ventilasjonskrav"),
    ("midlertidig brukstillatelse", "ekspropriasjon"),
    ("rammetillatelse", "radonsperre"),
    ("nabovarsel", "energimerking"),
    ("plankrav", "lydklasser"),
    ("utbyggingsavtale", "takkonstruksjon"),
    ("klage på vedtak", "fuktsikring"),
    ("bruksendring til bolig", "jordskifte"),
    ("byggetillatelse", "fiskerett"),
    ("garasje uten søknad", "skogbruk og hogst"),
    ("pålegg om retting", "konsesjon for vannkraft"),
    ("ansvarsrett foretak", "oppmåling av eiendom"),
    ("tilbygg på enebolig", "veglovens bestemmelser"),
    ("tiltakshaver ansvar", "kulturminneloven"),
]


def compute_similarities(
    model, pairs: list[tuple[str, str]]
) -> list[float]:
    """Compute cosine similarity for each pair using the model."""
    texts_a = [a for a, _ in pairs]
    texts_b = [b for _, b in pairs]

    emb_a = model.encode(texts_a, normalize_embeddings=True, show_progress_bar=False)
    emb_b = model.encode(texts_b, normalize_embeddings=True, show_progress_bar=False)

    # Cosine sim via dot product (normalized)
    sims = np.sum(emb_a * emb_b, axis=1)
    return sims.tolist()


def print_pair_results(
    pairs: list[tuple[str, str]], sims: list[float], label: str
) -> None:
    """Print each pair with its similarity score."""
    print(f"\n{'='*70}")
    print(f"  {label} ({len(pairs)} par)")
    print(f"{'='*70}")

    for (a, b), sim in sorted(zip(pairs, sims), key=lambda x: x[1]):
        marker = ""
        if label.startswith("Synonym") or label.startswith("Parafrase"):
            if sim < 0.3:
                marker = " ❌ DÅRLIG"
            elif sim < 0.5:
                marker = " ⚠️  SVAK"
        elif label.startswith("Negativ"):
            if sim > 0.5:
                marker = " ❌ FOR HØY"
            elif sim > 0.3:
                marker = " ⚠️  HØY"
        # Truncate long strings for display
        a_short = (a[:40] + "...") if len(a) > 43 else a
        b_short = (b[:40] + "...") if len(b) > 43 else b
        print(f"  {sim:+.3f}  {a_short:<44s} ↔ {b_short}{marker}")

    avg = statistics.mean(sims)
    med = statistics.median(sims)
    lo = min(sims)
    hi = max(sims)
    print(f"\n  Snitt: {avg:.3f}  Median: {med:.3f}  Min: {lo:.3f}  Max: {hi:.3f}")


def main():
    from sentence_transformers import SentenceTransformer

    model_name = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    print(f"Laster modell: {model_name}")
    t0 = time.time()
    model = SentenceTransformer(model_name)
    print(f"Modell lastet på {time.time() - t0:.1f}s")

    # ── Beregn similarity ──
    t0 = time.time()
    syn_sims = compute_similarities(model, SYNONYM_PAIRS)
    para_sims = compute_similarities(model, PARAPHRASE_PAIRS)
    neg_sims = compute_similarities(model, NEGATIVE_PAIRS)
    print(f"Embeddings beregnet på {time.time() - t0:.1f}s")

    # ── Print detaljerte resultater ──
    print_pair_results(SYNONYM_PAIRS, syn_sims, "Synonym-par")
    print_pair_results(PARAPHRASE_PAIRS, para_sims, "Parafrase-par")
    print_pair_results(NEGATIVE_PAIRS, neg_sims, "Negativ-par")

    # ── Oppsummering ──
    syn_avg = statistics.mean(syn_sims)
    para_avg = statistics.mean(para_sims)
    neg_avg = statistics.mean(neg_sims)
    delta_syn = syn_avg - neg_avg
    delta_para = para_avg - neg_avg

    print(f"\n{'='*70}")
    print(f"  OPPSUMMERING — {model_name}")
    print(f"{'='*70}")
    print(f"  Synonym-par      snitt: {syn_avg:.3f}  (mål: >0.50 akseptabel, >0.70 god)")
    print(f"  Parafrase-par    snitt: {para_avg:.3f}  (mål: >0.50 akseptabel, >0.70 god)")
    print(f"  Negativ-par      snitt: {neg_avg:.3f}  (mål: <0.30 god separasjon)")
    print(f"  Delta synonym:   {delta_syn:.3f}  (mål: >0.30 brukbar diskriminering)")
    print(f"  Delta parafrase: {delta_para:.3f}  (mål: >0.30 brukbar diskriminering)")
    print()

    # ── Vurdering ──
    problems = []
    if syn_avg < 0.40:
        problems.append("Synonym-snitt for lavt (<0.40) — modellen fanger ikke norsk juridisk synonymi")
    if para_avg < 0.40:
        problems.append("Parafrase-snitt for lavt (<0.40) — modellen fanger ikke norsk juridiske omformuleringer")
    if neg_avg > 0.40:
        problems.append("Negativ-snitt for høyt (>0.40) — dårlig diskriminering mellom ulike temaer")
    if delta_syn < 0.20:
        problems.append("Delta for lav (<0.20) — modellen skiller ikke mellom like og ulike begreper")

    # Count weak/bad pairs
    syn_bad = sum(1 for s in syn_sims if s < 0.3)
    syn_weak = sum(1 for s in syn_sims if 0.3 <= s < 0.5)
    neg_bad = sum(1 for s in neg_sims if s > 0.5)

    if syn_bad > len(syn_sims) * 0.2:
        problems.append(f"{syn_bad}/{len(syn_sims)} synonym-par under 0.30 — alvorlig")
    if neg_bad > len(neg_sims) * 0.2:
        problems.append(f"{neg_bad}/{len(neg_sims)} negativ-par over 0.50 — dårlig separasjon")

    if problems:
        print("  PROBLEMER:")
        for p in problems:
            print(f"    - {p}")
        print()

    # Overall verdict
    if syn_avg >= 0.70 and neg_avg <= 0.25 and delta_syn >= 0.40:
        verdict = "GOD — modellen fungerer godt for norsk juridisk tekst"
    elif syn_avg >= 0.50 and neg_avg <= 0.35 and delta_syn >= 0.25:
        verdict = "AKSEPTABEL — modellen fungerer, men har hull. Vurder supplement"
    elif syn_avg >= 0.40 and delta_syn >= 0.15:
        verdict = "MARGINAL — modellen har noe nytte, men bør supplementeres eller byttes"
    else:
        verdict = "UTILSTREKKELIG — vurder modellbytte (multilingual-e5-large, norbert2)"
    print(f"  VERDICT: {verdict}")
    print()

    # ── Eksporter resultater som JSON ──
    results = {
        "model": model_name,
        "synonym_pairs": {
            "count": len(SYNONYM_PAIRS),
            "mean": round(syn_avg, 4),
            "median": round(statistics.median(syn_sims), 4),
            "min": round(min(syn_sims), 4),
            "max": round(max(syn_sims), 4),
            "below_030": syn_bad,
            "below_050": syn_bad + syn_weak,
        },
        "paraphrase_pairs": {
            "count": len(PARAPHRASE_PAIRS),
            "mean": round(para_avg, 4),
            "median": round(statistics.median(para_sims), 4),
            "min": round(min(para_sims), 4),
            "max": round(max(para_sims), 4),
        },
        "negative_pairs": {
            "count": len(NEGATIVE_PAIRS),
            "mean": round(neg_avg, 4),
            "median": round(statistics.median(neg_sims), 4),
            "min": round(min(neg_sims), 4),
            "max": round(max(neg_sims), 4),
            "above_050": neg_bad,
        },
        "delta_synonym_neg": round(delta_syn, 4),
        "delta_paraphrase_neg": round(delta_para, 4),
        "verdict": verdict,
        "problems": problems,
    }

    out_path = Path(__file__).resolve().parent.parent / "research" / "embedding-evaluering.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"  Resultater lagret til: {out_path}")

    # Exit code: 0 if acceptable, 1 if problems
    sys.exit(0 if not problems else 1)


if __name__ == "__main__":
    main()
