#!/usr/bin/env python3
"""Re-test E5-modeller med asymmetrisk prefix (query: vs passage:).

Fase 1-testen brukte "query: " på BEGGE sider av synonym/negativ-par.
E5 er trent for asymmetrisk matching — korte query-strenger mappes til
lignende vektorer uansett innhold. Denne testen bruker korrekt
"query: " vs "passage: " for alle par-typer.

Sammenligner også med MiniLM (ingen prefix) som baseline.
"""

from __future__ import annotations

import json
import statistics
import time
from pathlib import Path

import numpy as np

# Import test pairs from main test
from test_embedding_quality import (
    SYNONYM_PAIRS,
    PARAPHRASE_PAIRS,
    NEGATIVE_PAIRS,
    compute_similarities,
)

MODELS = [
    {
        "name": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        "dim": 384,
        "configs": [
            {"label": "MiniLM (no prefix)", "pa": "", "pb": ""},
        ],
    },
    {
        "name": "intfloat/multilingual-e5-large",
        "dim": 1024,
        "configs": [
            {"label": "E5-large symmetric (query:/query:)", "pa": "query: ", "pb": "query: "},
            {"label": "E5-large asymmetric (query:/passage:)", "pa": "query: ", "pb": "passage: "},
            {"label": "E5-large no-prefix", "pa": "", "pb": ""},
        ],
    },
    {
        "name": "intfloat/multilingual-e5-base",
        "dim": 768,
        "configs": [
            {"label": "E5-base symmetric (query:/query:)", "pa": "query: ", "pb": "query: "},
            {"label": "E5-base asymmetric (query:/passage:)", "pa": "query: ", "pb": "passage: "},
            {"label": "E5-base no-prefix", "pa": "", "pb": ""},
        ],
    },
]


def evaluate_config(model, label, pa, pb):
    """Evaluate one prefix configuration."""
    syn_sims = compute_similarities(model, SYNONYM_PAIRS, prefix_a=pa, prefix_b=pb)
    neg_sims = compute_similarities(model, NEGATIVE_PAIRS, prefix_a=pa, prefix_b=pb)
    para_sims = compute_similarities(model, PARAPHRASE_PAIRS, prefix_a=pa, prefix_b=pb)

    syn_avg = statistics.mean(syn_sims)
    neg_avg = statistics.mean(neg_sims)
    para_avg = statistics.mean(para_sims)

    return {
        "label": label,
        "synonym_mean": round(syn_avg, 4),
        "synonym_min": round(min(syn_sims), 4),
        "paraphrase_mean": round(para_avg, 4),
        "negative_mean": round(neg_avg, 4),
        "negative_max": round(max(neg_sims), 4),
        "neg_above_050": sum(1 for s in neg_sims if s > 0.5),
        "delta_syn_neg": round(syn_avg - neg_avg, 4),
        "delta_para_neg": round(para_avg - neg_avg, 4),
    }


def main():
    from sentence_transformers import SentenceTransformer

    all_results = []

    for model_spec in MODELS:
        name = model_spec["name"]
        print(f"\nLaster modell: {name}...")
        t0 = time.time()
        model = SentenceTransformer(name)
        print(f"  Lastet på {time.time() - t0:.1f}s")

        for cfg in model_spec["configs"]:
            print(f"\n  Testing: {cfg['label']}")
            result = evaluate_config(model, cfg["label"], cfg["pa"], cfg["pb"])
            result["model"] = name
            result["dim"] = model_spec["dim"]
            all_results.append(result)

            print(f"    Synonym:   {result['synonym_mean']:.3f} (min {result['synonym_min']:.3f})")
            print(f"    Parafrase: {result['paraphrase_mean']:.3f}")
            print(f"    Negativ:   {result['negative_mean']:.3f} (max {result['negative_max']:.3f}, >{0.5}: {result['neg_above_050']}/20)")
            print(f"    Delta:     {result['delta_syn_neg']:.3f} (syn-neg), {result['delta_para_neg']:.3f} (para-neg)")

        # Free memory
        del model

    # Print comparison table
    print(f"\n{'='*100}")
    print("  SAMMENLIGNING: Alle konfigurasjoner")
    print(f"{'='*100}")
    print(f"  {'Konfigurasjon':<45s} {'Syn':>6s} {'Para':>6s} {'Neg':>6s} {'Δ(s-n)':>7s} {'Δ(p-n)':>7s} {'N>0.5':>6s}")
    print(f"  {'-'*45} {'-'*6} {'-'*6} {'-'*6} {'-'*7} {'-'*7} {'-'*6}")
    for r in all_results:
        print(f"  {r['label']:<45s} {r['synonym_mean']:6.3f} {r['paraphrase_mean']:6.3f} {r['negative_mean']:6.3f} {r['delta_syn_neg']:7.3f} {r['delta_para_neg']:7.3f} {r['neg_above_050']:>6d}")

    # Save results
    out_path = Path(__file__).resolve().parent.parent / "research" / "embedding-asymmetric-test.json"
    with open(out_path, "w") as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)
    print(f"\nResultater lagret til: {out_path}")


if __name__ == "__main__":
    main()
