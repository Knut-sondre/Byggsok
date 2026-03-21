#!/usr/bin/env python3
"""
Eksperiment: Test ulike scoring-parametere i resolve_question_broad.

Tester:
1. Eckhoff source-type boost verdier
2. RRF k-parameter
3. Score-formel multipliers (overlap*X + relation*Y + theme*Z)
4. RELATION_WEIGHT-verdier
5. Sub-node boost/demotion faktorer

Usage:
    python scripts/experiment_scoring_params.py
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tests"))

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
            limit=25, disable_injection=disable_injection,
        )

        result_ids = [hq._dedup_key(r["id"]) for r in results]
        gold_dedup = {hq._dedup_key(g) for g in gold_docs}

        found = sum(1 for g in gold_dedup if g in set(result_ids))
        total_recall += found / len(gold_dedup) if gold_dedup else 0

        best_rank = None
        for g in gold_dedup:
            if g in result_ids:
                rank = result_ids.index(g) + 1
                if best_rank is None or rank < best_rank:
                    best_rank = rank
        total_mrr += 1.0 / best_rank if best_rank else 0

        types_found = set()
        for r in results[:15]:
            rtype = r.get("type", "document")
            if rtype in _RETURNABLE_TYPES:
                types_found.add(rtype)
        total_eckhoff += len(types_found) / len(_RETURNABLE_TYPES)

        top15_ids = set(result_ids[:15])
        breadth_found = sum(1 for g in gold_dedup if g in top15_ids)
        total_breadth += breadth_found / len(gold_dedup) if gold_dedup else 0

        n_cases += 1

    return {
        "eckhoff_score": total_eckhoff / n_cases if n_cases else 0,
        "recall": total_recall / n_cases if n_cases else 0,
        "mrr": total_mrr / n_cases if n_cases else 0,
        "breadth": total_breadth / n_cases if n_cases else 0,
        "n_cases": n_cases,
    }


def run_experiments():
    import byggsok.hypergraph_query as hq_module
    from byggsok.search import rrf_fuse
    from test_broad_benchmark import ALL_CASES

    print(f"Kjører scoring-parameter-eksperimenter over {len(ALL_CASES)} cases\n")

    hq = hq_module.HypergraphQuery()

    # ── Baseline ──
    print("=" * 90)
    print("BASELINE")
    print("=" * 90)
    t0 = time.time()
    baseline = compute_metrics(hq, ALL_CASES)
    elapsed = time.time() - t0
    print(f"  eck={baseline['eckhoff_score']:.3f} rec={baseline['recall']:.3f} "
          f"mrr={baseline['mrr']:.3f} brd={baseline['breadth']:.3f} ({elapsed:.0f}s)\n")

    all_results = [{"config": "BASELINE", **baseline}]

    # ── 1. Score formula multipliers ──
    # Current: overlap*3 + relation_score*2 + theme_score*5
    print("=" * 90)
    print("SCORE FORMULA (overlap*A + relation*B + theme*C)")
    print("=" * 90)

    formula_configs = [
        ("o4/r2/t5", 4, 2, 5),
        ("o5/r2/t5", 5, 2, 5),
        ("o3/r3/t5", 3, 3, 5),
        ("o3/r1/t5", 3, 1, 5),
        ("o3/r2/t7", 3, 2, 7),
        ("o3/r2/t3", 3, 2, 3),
        ("o5/r3/t5", 5, 3, 5),
        ("o3/r2/t10", 3, 2, 10),
        ("o2/r2/t5", 2, 2, 5),
        ("o1/r2/t5", 1, 2, 5),
    ]

    # Read the current source to find the formula line
    src_path = Path(hq_module.__file__)
    original_source = src_path.read_text()

    for name, o_mult, r_mult, t_mult in formula_configs:
        # Patch the formula
        patched = original_source.replace(
            'entry["overlap"] * 3\n                + entry["relation_score"] * 2\n                + entry["theme_score"] * 5',
            f'entry["overlap"] * {o_mult}\n                + entry["relation_score"] * {r_mult}\n                + entry["theme_score"] * {t_mult}',
        )
        src_path.write_text(patched)

        # Reload module
        import importlib
        importlib.reload(hq_module)
        hq2 = hq_module.HypergraphQuery()

        t0 = time.time()
        metrics = compute_metrics(hq2, ALL_CASES)
        elapsed = time.time() - t0

        de = metrics['eckhoff_score'] - baseline['eckhoff_score']
        dr = metrics['recall'] - baseline['recall']
        dm = metrics['mrr'] - baseline['mrr']
        db = metrics['breadth'] - baseline['breadth']

        print(f"  {name:<20} eck={metrics['eckhoff_score']:.3f}({de:+.3f}) "
              f"rec={metrics['recall']:.3f}({dr:+.3f}) "
              f"mrr={metrics['mrr']:.3f}({dm:+.3f}) "
              f"brd={metrics['breadth']:.3f}({db:+.3f}) ({elapsed:.0f}s)")

        all_results.append({"config": f"formula_{name}", **metrics})

    # Restore original
    src_path.write_text(original_source)
    import importlib
    importlib.reload(hq_module)

    # ── 2. Eckhoff boost values ──
    print("\n" + "=" * 90)
    print("ECKHOFF SOURCE-TYPE BOOST")
    print("=" * 90)

    eckhoff_configs = [
        ("boost_0", {"court_ruling": 0.0, "preparatory_work": 0.0, "circular": 0.0}),
        ("boost_half", {"court_ruling": 0.006, "preparatory_work": 0.006, "circular": 0.004}),
        ("boost_double", {"court_ruling": 0.024, "preparatory_work": 0.024, "circular": 0.016}),
        ("boost_triple", {"court_ruling": 0.036, "preparatory_work": 0.036, "circular": 0.024}),
        ("boost_court_high", {"court_ruling": 0.030, "preparatory_work": 0.012, "circular": 0.008}),
        ("boost_prep_high", {"court_ruling": 0.012, "preparatory_work": 0.030, "circular": 0.008}),
        ("boost_all_equal", {"court_ruling": 0.015, "preparatory_work": 0.015, "circular": 0.015}),
    ]

    for name, boosts in eckhoff_configs:
        # Patch via source replacement
        src = original_source
        src = src.replace(
            '"court_ruling": 0.012',
            f'"court_ruling": {boosts["court_ruling"]}'
        )
        src = src.replace(
            '"preparatory_work": 0.012',
            f'"preparatory_work": {boosts["preparatory_work"]}'
        )
        src = src.replace(
            '"circular": 0.008',
            f'"circular": {boosts["circular"]}'
        )
        src_path.write_text(src)
        importlib.reload(hq_module)
        hq2 = hq_module.HypergraphQuery()

        t0 = time.time()
        metrics = compute_metrics(hq2, ALL_CASES)
        elapsed = time.time() - t0

        de = metrics['eckhoff_score'] - baseline['eckhoff_score']
        dr = metrics['recall'] - baseline['recall']
        dm = metrics['mrr'] - baseline['mrr']
        db = metrics['breadth'] - baseline['breadth']

        print(f"  {name:<20} eck={metrics['eckhoff_score']:.3f}({de:+.3f}) "
              f"rec={metrics['recall']:.3f}({dr:+.3f}) "
              f"mrr={metrics['mrr']:.3f}({dm:+.3f}) "
              f"brd={metrics['breadth']:.3f}({db:+.3f}) ({elapsed:.0f}s)")

        all_results.append({"config": f"eckhoff_{name}", **metrics})

    # Restore
    src_path.write_text(original_source)
    importlib.reload(hq_module)

    # ── 3. RELATION_WEIGHT ──
    print("\n" + "=" * 90)
    print("RELATION_WEIGHT")
    print("=" * 90)

    relation_configs = [
        # (name, tolker, hjemmel, utfyller, veileder, anvender, refererer, forarbeid-til)
        ("rel_baseline", 2, 2.5, 1, 1, 2.5, 0, 2.5),
        ("rel_tolker3", 3, 2.5, 1, 1, 2.5, 0, 2.5),
        ("rel_tolker1", 1, 2.5, 1, 1, 2.5, 0, 2.5),
        ("rel_utfyller2", 2, 2.5, 2, 1, 2.5, 0, 2.5),
        ("rel_anvender1.5", 2, 2.5, 1, 1, 1.5, 0, 2.5),
        ("rel_forarbeid3.5", 2, 2.5, 1, 1, 2.5, 0, 3.5),
        ("rel_hjemmel3.5", 2, 3.5, 1, 1, 2.5, 0, 2.5),
        ("rel_all_equal", 2, 2, 2, 2, 2, 0, 2),
        ("rel_high_diff", 3, 3, 1, 0.5, 3, 0, 3),
        ("rel_veileder2", 2, 2.5, 1, 2, 2.5, 0, 2.5),
    ]

    for name, tolker, hjemmel, utfyller, veileder, anvender, refererer, forarbeid_til in relation_configs:
        src = original_source
        # Replace the RELATION_WEIGHT dict
        old_rw = '''RELATION_WEIGHT = {
            "tolker": 2,
            "hjemmel": 2.5,
            "utfyller": 1,
            "veileder": 1,
            "anvender": 2.5,
            "refererer": 0,
            "forarbeid-til": 2.5,
        }'''
        new_rw = f'''RELATION_WEIGHT = {{
            "tolker": {tolker},
            "hjemmel": {hjemmel},
            "utfyller": {utfyller},
            "veileder": {veileder},
            "anvender": {anvender},
            "refererer": {refererer},
            "forarbeid-til": {forarbeid_til},
        }}'''
        src = src.replace(old_rw, new_rw)
        src_path.write_text(src)
        importlib.reload(hq_module)
        hq2 = hq_module.HypergraphQuery()

        t0 = time.time()
        metrics = compute_metrics(hq2, ALL_CASES)
        elapsed = time.time() - t0

        de = metrics['eckhoff_score'] - baseline['eckhoff_score']
        dr = metrics['recall'] - baseline['recall']
        dm = metrics['mrr'] - baseline['mrr']
        db = metrics['breadth'] - baseline['breadth']

        print(f"  {name:<20} eck={metrics['eckhoff_score']:.3f}({de:+.3f}) "
              f"rec={metrics['recall']:.3f}({dr:+.3f}) "
              f"mrr={metrics['mrr']:.3f}({dm:+.3f}) "
              f"brd={metrics['breadth']:.3f}({db:+.3f}) ({elapsed:.0f}s)")

        all_results.append({"config": f"rel_{name}", **metrics})

    # Restore
    src_path.write_text(original_source)
    importlib.reload(hq_module)

    # ── 4. Sub-node boost/demotion ──
    print("\n" + "=" * 90)
    print("SUB-NODE BOOST/DEMOTION")
    print("=" * 90)

    subnode_configs = [
        ("sn_no_boost", "1.0", "1.0"),  # Disable sub-node boost
        ("sn_mild", "1.15", "0.90"),
        ("sn_strong", "1.50", "0.60"),
        ("sn_very_strong", "2.0", "0.50"),
        ("sn_boost_only", "1.25", "1.0"),  # No demotion
        ("sn_demote_only", "1.0", "0.80"),  # No boost
    ]

    for name, boost, demote in subnode_configs:
        src = original_source
        src = src.replace(
            'fused_scores[dk] *= 1.25',
            f'fused_scores[dk] *= {boost}'
        )
        src = src.replace(
            'fused_scores[dk] *= 0.80',
            f'fused_scores[dk] *= {demote}'
        )
        src_path.write_text(src)
        importlib.reload(hq_module)
        hq2 = hq_module.HypergraphQuery()

        t0 = time.time()
        metrics = compute_metrics(hq2, ALL_CASES)
        elapsed = time.time() - t0

        de = metrics['eckhoff_score'] - baseline['eckhoff_score']
        dr = metrics['recall'] - baseline['recall']
        dm = metrics['mrr'] - baseline['mrr']
        db = metrics['breadth'] - baseline['breadth']

        print(f"  {name:<20} eck={metrics['eckhoff_score']:.3f}({de:+.3f}) "
              f"rec={metrics['recall']:.3f}({dr:+.3f}) "
              f"mrr={metrics['mrr']:.3f}({dm:+.3f}) "
              f"brd={metrics['breadth']:.3f}({db:+.3f}) ({elapsed:.0f}s)")

        all_results.append({"config": f"subnode_{name}", **metrics})

    # Restore
    src_path.write_text(original_source)
    importlib.reload(hq_module)

    # ── 5. RRF k-parameter ──
    print("\n" + "=" * 90)
    print("RRF K-PARAMETER")
    print("=" * 90)

    rrf_configs = [
        ("k20", 20),
        ("k40", 40),
        ("k80", 80),
        ("k100", 100),
        ("k10", 10),
    ]

    for name, k_val in rrf_configs:
        src = original_source
        src = src.replace(
            'fused_scores = rrf_fuse(*rank_lists, k=60)',
            f'fused_scores = rrf_fuse(*rank_lists, k={k_val})'
        )
        src_path.write_text(src)
        importlib.reload(hq_module)
        hq2 = hq_module.HypergraphQuery()

        t0 = time.time()
        metrics = compute_metrics(hq2, ALL_CASES)
        elapsed = time.time() - t0

        de = metrics['eckhoff_score'] - baseline['eckhoff_score']
        dr = metrics['recall'] - baseline['recall']
        dm = metrics['mrr'] - baseline['mrr']
        db = metrics['breadth'] - baseline['breadth']

        print(f"  {name:<20} eck={metrics['eckhoff_score']:.3f}({de:+.3f}) "
              f"rec={metrics['recall']:.3f}({dr:+.3f}) "
              f"mrr={metrics['mrr']:.3f}({dm:+.3f}) "
              f"brd={metrics['breadth']:.3f}({db:+.3f}) ({elapsed:.0f}s)")

        all_results.append({"config": f"rrf_{name}", **metrics})

    # Final restore
    src_path.write_text(original_source)
    importlib.reload(hq_module)

    # ── Grand Summary ──
    print("\n" + "=" * 90)
    print("GRAND SUMMARY — TOPP 10 KONFIGURASJONER")
    print("=" * 90)

    # Sort by composite score
    for r in all_results:
        r["composite"] = (
            r["recall"] * 3 + r["eckhoff_score"] * 2
            + r["mrr"] * 1 + r["breadth"] * 1
        )

    ranked = sorted(all_results, key=lambda r: r["composite"], reverse=True)
    print(f"{'#':>3} {'Config':<30} {'eck':>7} {'rec':>7} {'mrr':>7} {'brd':>7} {'comp':>7}")
    print("-" * 75)
    for i, r in enumerate(ranked[:10], 1):
        de = r['eckhoff_score'] - baseline['eckhoff_score']
        dr = r['recall'] - baseline['recall']
        marker = " ★" if (de >= 0 and dr >= 0) else ""
        print(f"{i:>3} {r['config']:<30} {r['eckhoff_score']:>7.3f} "
              f"{r['recall']:>7.3f} {r['mrr']:>7.3f} {r['breadth']:>7.3f} "
              f"{r['composite']:>7.3f}{marker}")

    # Worst 5
    print(f"\n{'BUNN 5 KONFIGURASJONER':}")
    for i, r in enumerate(ranked[-5:], len(ranked)-4):
        print(f"{i:>3} {r['config']:<30} {r['eckhoff_score']:>7.3f} "
              f"{r['recall']:>7.3f} {r['mrr']:>7.3f} {r['breadth']:>7.3f} "
              f"{r['composite']:>7.3f}")

    # Save all
    output_path = REPO_ROOT / "results" / "scoring_params_experiment.json"
    output_path.parent.mkdir(exist_ok=True)
    json.dump({
        "baseline": baseline,
        "results": all_results,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    }, output_path.open("w"), indent=2, ensure_ascii=False)
    print(f"\nResultater lagret til {output_path}")


if __name__ == "__main__":
    run_experiments()
