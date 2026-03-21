#!/usr/bin/env python3
"""
Eksperiment: Test ulike L12-seksjonstiering-vekter.

Endrer module-level L12_WEIGHTS i hypergraph_query og kjører eckhoff_judge
for hver konfigurasjon. Sammenligner alle metrikker.

Usage:
    python scripts/experiment_l12_weights.py
    python scripts/experiment_l12_weights.py --quick   # Færre konfigurasjoner
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tests"))

# ── Weight configurations to test ──
# Format: (name, {core, hierarchy, subnode, signal, default})
CONFIGS = [
    # Baseline (current)
    ("BASELINE c1.5/h1.0/s1.0/sig0.5",
     {"core": 1.5, "hierarchy": 1.0, "subnode": 1.0, "signal": 0.5, "default": 1.0}),

    # Core boost variations
    ("c2.0/h1.0/s1.0/sig0.5",
     {"core": 2.0, "hierarchy": 1.0, "subnode": 1.0, "signal": 0.5, "default": 1.0}),
    ("c2.5/h1.0/s1.0/sig0.5",
     {"core": 2.5, "hierarchy": 1.0, "subnode": 1.0, "signal": 0.5, "default": 1.0}),
    ("c3.0/h1.0/s1.0/sig0.5",
     {"core": 3.0, "hierarchy": 1.0, "subnode": 1.0, "signal": 0.5, "default": 1.0}),

    # Signal demotion
    ("c1.5/h1.0/s1.0/sig0.25",
     {"core": 1.5, "hierarchy": 1.0, "subnode": 1.0, "signal": 0.25, "default": 1.0}),
    ("c2.0/h1.0/s1.0/sig0.25",
     {"core": 2.0, "hierarchy": 1.0, "subnode": 1.0, "signal": 0.25, "default": 1.0}),
    ("c2.0/h1.0/s1.0/sig0.0",
     {"core": 2.0, "hierarchy": 1.0, "subnode": 1.0, "signal": 0.0, "default": 1.0}),

    # Hierarchy boost
    ("c1.5/h1.5/s1.0/sig0.5",
     {"core": 1.5, "hierarchy": 1.5, "subnode": 1.0, "signal": 0.5, "default": 1.0}),
    ("c2.0/h1.5/s1.0/sig0.5",
     {"core": 2.0, "hierarchy": 1.5, "subnode": 1.0, "signal": 0.5, "default": 1.0}),
    ("c2.0/h1.5/s1.0/sig0.25",
     {"core": 2.0, "hierarchy": 1.5, "subnode": 1.0, "signal": 0.25, "default": 1.0}),

    # Subnode boost
    ("c2.0/h1.0/s1.5/sig0.25",
     {"core": 2.0, "hierarchy": 1.0, "subnode": 1.5, "signal": 0.25, "default": 1.0}),

    # Flat control (no tiering)
    ("FLAT c1.0/h1.0/s1.0/sig1.0",
     {"core": 1.0, "hierarchy": 1.0, "subnode": 1.0, "signal": 1.0, "default": 1.0}),

    # Extreme differentiation
    ("c3.0/h1.0/s1.0/sig0.0",
     {"core": 3.0, "hierarchy": 1.0, "subnode": 1.0, "signal": 0.0, "default": 1.0}),
    ("c2.0/h0.5/s0.5/sig0.0",
     {"core": 2.0, "hierarchy": 0.5, "subnode": 0.5, "signal": 0.0, "default": 1.0}),
]

QUICK_CONFIGS = CONFIGS[:7]  # Baseline + core + signal variations

# ── Eckhoff scoring ──
_RETURNABLE_TYPES = {"preparatory_work", "court_ruling", "document", "circular"}


def compute_metrics(hq, cases, disable_injection=True):
    """Run all cases and compute aggregate metrics."""
    total_recall = 0
    total_mrr = 0
    total_eckhoff = 0
    total_breadth = 0
    n_cases = 0

    for case in cases:
        sections = case["sections"]
        themes = case.get("themes", [])
        keywords = case.get("keywords", [])
        gold_docs = case.get("gold_docs", [])

        if not gold_docs:
            continue

        results = hq.resolve_question_broad(
            sections, themes, keywords=keywords,
            limit=25,
            disable_injection=disable_injection,
        )

        result_ids = [hq._dedup_key(r["id"]) for r in results]
        gold_dedup = {hq._dedup_key(g) for g in gold_docs}

        # Recall
        found = sum(1 for g in gold_dedup if g in set(result_ids))
        case_recall = found / len(gold_dedup) if gold_dedup else 0
        total_recall += case_recall

        # MRR
        best_rank = None
        for g in gold_dedup:
            if g in result_ids:
                rank = result_ids.index(g) + 1
                if best_rank is None or rank < best_rank:
                    best_rank = rank
        mrr = 1.0 / best_rank if best_rank else 0
        total_mrr += mrr

        # Eckhoff score (source type diversity in top 15)
        types_found = set()
        for r in results[:15]:
            rtype = r.get("type", "document")
            if rtype in _RETURNABLE_TYPES:
                types_found.add(rtype)
        eckhoff = len(types_found) / len(_RETURNABLE_TYPES)
        total_eckhoff += eckhoff

        # Breadth (gold docs in top 15)
        top15_ids = set(result_ids[:15])
        breadth_found = sum(1 for g in gold_dedup if g in top15_ids)
        breadth = breadth_found / len(gold_dedup) if gold_dedup else 0
        total_breadth += breadth

        n_cases += 1

    return {
        "eckhoff_score": total_eckhoff / n_cases if n_cases else 0,
        "recall": total_recall / n_cases if n_cases else 0,
        "mrr": total_mrr / n_cases if n_cases else 0,
        "breadth": total_breadth / n_cases if n_cases else 0,
        "n_cases": n_cases,
    }


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true",
                       help="Kjør kun 7 konfigurasjoner")
    args = parser.parse_args()

    configs = QUICK_CONFIGS if args.quick else CONFIGS

    # Import and load
    import byggsok.hypergraph_query as hq_module
    from test_broad_benchmark import ALL_CASES

    print(f"Laster hypergraf og kjører {len(configs)} konfigurasjoner "
          f"over {len(ALL_CASES)} cases...\n")

    all_results = []

    for i, (name, weights) in enumerate(configs):
        # Set weights at module level
        hq_module.L12_WEIGHTS.update(weights)

        # Create fresh HQ instance (weights are read at scoring time, not init)
        if i == 0:
            hq = hq_module.HypergraphQuery()

        t0 = time.time()
        metrics = compute_metrics(hq, ALL_CASES)
        elapsed = time.time() - t0

        metrics["config"] = name
        metrics["weights"] = weights.copy()
        metrics["elapsed"] = round(elapsed, 1)
        all_results.append(metrics)

        print(f"[{i+1:2d}/{len(configs)}] {name:<35} "
              f"eck={metrics['eckhoff_score']:.3f} "
              f"rec={metrics['recall']:.3f} "
              f"mrr={metrics['mrr']:.3f} "
              f"brd={metrics['breadth']:.3f} "
              f"({elapsed:.0f}s)")

    # Restore baseline weights
    hq_module.L12_WEIGHTS.update(
        {"core": 1.5, "hierarchy": 1.0, "subnode": 1.0, "signal": 0.5, "default": 1.0}
    )

    # ── Summary ──
    baseline = all_results[0]
    print(f"\n{'='*85}")
    print(f"{'SAMMENDRAG':^85}")
    print(f"{'='*85}")
    print(f"{'Config':<35} {'eckhoff':>7} {'Δ':>6} {'recall':>7} {'Δ':>6} "
          f"{'mrr':>7} {'Δ':>6} {'breadth':>7} {'Δ':>6}")
    print("-" * 85)

    for r in all_results:
        de = r['eckhoff_score'] - baseline['eckhoff_score']
        dr = r['recall'] - baseline['recall']
        dm = r['mrr'] - baseline['mrr']
        db = r['breadth'] - baseline['breadth']
        winner = " ★" if (de >= 0 and dr >= 0 and dm >= 0 and db >= 0
                         and (de > 0 or dr > 0 or dm > 0)) else ""
        print(f"{r['config']:<35} "
              f"{r['eckhoff_score']:>7.3f} {de:>+6.3f} "
              f"{r['recall']:>7.3f} {dr:>+6.3f} "
              f"{r['mrr']:>7.3f} {dm:>+6.3f} "
              f"{r['breadth']:>7.3f} {db:>+6.3f}{winner}")

    # Composite score: weighted combination
    print(f"\n{'Rangering etter kompositt-score (recall×3 + eckhoff×2 + mrr×1 + breadth×1)':}")
    scored = sorted(all_results, key=lambda r: (
        r['recall'] * 3 + r['eckhoff_score'] * 2 + r['mrr'] * 1 + r['breadth'] * 1
    ), reverse=True)
    for rank, r in enumerate(scored[:5], 1):
        cs = r['recall'] * 3 + r['eckhoff_score'] * 2 + r['mrr'] * 1 + r['breadth'] * 1
        print(f"  {rank}. {r['config']:<35} composite={cs:.3f}")

    # Save
    output_path = REPO_ROOT / "results" / "l12_weight_experiment.json"
    output_path.parent.mkdir(exist_ok=True)
    json.dump({
        "baseline": baseline,
        "results": all_results,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    }, output_path.open("w"), indent=2, ensure_ascii=False)
    print(f"\nResultater lagret til {output_path}")


if __name__ == "__main__":
    main()
