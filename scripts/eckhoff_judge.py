#!/usr/bin/env python3
"""
Eckhoff-evaluering: deterministisk scoring med før/etter dokument-diff.

Scorer kildegrunnlaget fra resolve_question_broad() etter Eckhoffs
rettskildehierarki og viser hvilke dokumenter som er nye/fjernet
sammenlignet med baseline. Claude Code leser diffen og vurderer
semantisk relevans — ingen API-nøkkel trengs.

Bruk:
    python scripts/eckhoff_judge.py                  # Kjør + vis delta
    python scripts/eckhoff_judge.py --set-baseline   # Lagre ny baseline
    python scripts/eckhoff_judge.py --case 15        # Kjør én case
    python scripts/eckhoff_judge.py --diff-only      # Bare dokument-diff
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tests"))

from byggsok.hypergraph_query import HypergraphQuery
from test_broad_benchmark import ALL_CASES

BASELINE_PATH = REPO_ROOT / "results" / "eckhoff_baseline.json"

# ── Eckhoff source type mapping ──

ECKHOFF_LEVEL = {
    "law_text":         (1, "Lovtekst",            3),
    "regulation_text":  (2, "Forskrift",            3),
    "preparatory_work": (3, "Forarbeid",            3),
    "court_ruling":     (4, "Rettspraksis",         3),
    "document":         (5, "Forvaltningspraksis",  2),
    "circular":         (6, "Rundskriv",            1),
}


# ── Scoring ──

def score_case(results: list[dict], gold_docs: list[str]) -> dict:
    """Compute deterministic Eckhoff metrics for one case."""

    # Source types present
    types_present = set()
    for r in results:
        t = r.get("type", "")
        if t in ECKHOFF_LEVEL:
            types_present.add(t)

    source_type_count = len(types_present)

    # Breadth: min(types, 4) normalized to 0-3
    breadth = min(source_type_count, 4) * 3.0 / 4.0

    # Depth: max Eckhoff weight among present types
    depth = max((ECKHOFF_LEVEL[t][2] for t in types_present), default=0)

    # Top-5 diversity: unique source types in top 5
    top5_types = set()
    for r in results[:5]:
        t = r.get("type", "")
        if t in ECKHOFF_LEVEL:
            top5_types.add(t)
    top5_diversity = len(top5_types)
    top5_diversity_norm = min(top5_diversity, 4) * 3.0 / 4.0

    # Eckhoff composite score
    eckhoff_score = (breadth + depth + top5_diversity_norm) / 3.0

    # Recall (reuse dedup logic from benchmark)
    result_dedup = {r["id"].replace("_", "-") for r in results}
    gold_dedup = {g.replace("_", "-") for g in gold_docs}
    found = gold_dedup & result_dedup
    recall = len(found) / len(gold_dedup) if gold_dedup else 1.0

    # Per-document metadata for diff
    doc_details = []
    for r in results:
        t = r.get("type", "unknown")
        eckhoff_label = ECKHOFF_LEVEL.get(t, (0, t, 0))[1]
        doc_details.append({
            "id": r["id"],
            "type": t,
            "eckhoff_label": eckhoff_label,
            "label": r.get("label", ""),
            "score": r.get("relevance_score", 0),
            "matched_sections": r.get("matched_sections", []),
        })

    return {
        "source_types": source_type_count,
        "breadth": round(breadth, 2),
        "depth": depth,
        "top5_diversity": top5_diversity,
        "top5_diversity_norm": round(top5_diversity_norm, 2),
        "eckhoff_score": round(eckhoff_score, 2),
        "recall": round(recall, 2),
        "gold_found": len(found),
        "gold_total": len(gold_dedup),
        "docs": doc_details,
    }


# ── Diff ──

def compute_diff(current_docs: list[dict], baseline_docs: list[dict]) -> dict:
    """Compare current vs baseline documents for one case."""
    curr_ids = {d["id"].replace("_", "-") for d in current_docs}
    base_ids = {d["id"].replace("_", "-") for d in baseline_docs}

    base_by_id = {d["id"].replace("_", "-"): d for d in baseline_docs}
    curr_by_id = {d["id"].replace("_", "-"): d for d in current_docs}

    added = []
    for did in sorted(curr_ids - base_ids):
        d = curr_by_id[did]
        added.append(d)

    removed = []
    for did in sorted(base_ids - curr_ids):
        d = base_by_id[did]
        removed.append(d)

    kept = []
    for did in sorted(curr_ids & base_ids):
        c = curr_by_id[did]
        b = base_by_id[did]
        kept.append({
            "id": c["id"],
            "type": c.get("type", ""),
            "eckhoff_label": c.get("eckhoff_label", ""),
            "label": c.get("label", ""),
            "score_before": b.get("score", 0),
            "score_after": c.get("score", 0),
        })

    return {"added": added, "removed": removed, "kept": kept}


def print_diff(case_idx: int, case: dict, current: dict, baseline: dict | None):
    """Print document diff for one case."""
    q = case["question"][:70]
    desc = case["description"]
    cs = current["eckhoff_score"]
    cr = current["recall"]

    if baseline:
        bs = baseline["eckhoff_score"]
        br = baseline["recall"]
        delta_s = cs - bs
        delta_r = cr - br
        sign_s = "+" if delta_s >= 0 else ""
        sign_r = "+" if delta_r >= 0 else ""
        print(f"\n  Case {case_idx}: {q}")
        print(f"  {desc}")
        print(f"  Eckhoff: {bs:.2f} -> {cs:.2f} ({sign_s}{delta_s:.2f})  "
              f"Recall: {br:.2f} -> {cr:.2f} ({sign_r}{delta_r:.2f})")

        diff = compute_diff(current["docs"], baseline["docs"])

        if diff["added"]:
            print(f"\n  NYE dokumenter (ikke i baseline):")
            for d in diff["added"]:
                secs = ", ".join(d.get("matched_sections", [])[:3])
                print(f"    + [{d['eckhoff_label']}] {d['id']}")
                print(f"      \"{d['label'][:80]}\"")
                if secs:
                    print(f"      Matched: {secs}")

        if diff["removed"]:
            print(f"\n  FJERNET (var i baseline):")
            for d in diff["removed"]:
                secs = ", ".join(d.get("matched_sections", [])[:3])
                print(f"    - [{d['eckhoff_label']}] {d['id']}")
                print(f"      \"{d['label'][:80]}\"")
                if secs:
                    print(f"      Matched: {secs}")

        if diff["kept"]:
            print(f"\n  BEHOLDT ({len(diff['kept'])} dokumenter):")
            for d in diff["kept"]:
                sc_b = d["score_before"]
                sc_a = d["score_after"]
                delta = sc_a - sc_b
                sign = "+" if delta >= 0 else ""
                print(f"    [{d['eckhoff_label']}] {d['id'][:50]} "
                      f"score {sc_b}->{sc_a} ({sign}{delta})")
    else:
        print(f"\n  Case {case_idx}: {q}")
        print(f"  {desc}")
        print(f"  Eckhoff: {cs:.2f}  Recall: {cr:.2f} "
              f"({current['gold_found']}/{current['gold_total']})")
        print(f"  Kildetyper: {current['source_types']}  "
              f"Topp-5 diversitet: {current['top5_diversity']}")
        print(f"  Dokumenter:")
        for i, d in enumerate(current["docs"][:10]):
            secs = ", ".join(d.get("matched_sections", [])[:3])
            print(f"    {i+1}. [{d['eckhoff_label']}] {d['id']}")
            print(f"       \"{d['label'][:80]}\"  score={d['score']}")
            if secs:
                print(f"       Matched: {secs}")


# ── Main ──

def run(case_idx: int | None = None, set_baseline: bool = False,
        diff_only: bool = False):
    """Run Eckhoff evaluation."""
    hq = HypergraphQuery()

    # Load baseline
    baseline_data = None
    if BASELINE_PATH.exists():
        baseline_data = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))

    cases = ALL_CASES
    start = 0
    if case_idx is not None:
        cases = [ALL_CASES[case_idx]]
        start = case_idx

    print(f"\n{'=' * 90}")
    print(f"  ECKHOFF-EVALUERING: {len(cases)} cases")
    if baseline_data:
        print(f"  Baseline: {BASELINE_PATH.name} ({len(baseline_data.get('cases', {}))} cases)")
    else:
        print(f"  Ingen baseline — dette blir forste maling")
    print(f"{'=' * 90}")

    all_results = {}
    agg = {"eckhoff": 0, "breadth": 0, "depth": 0, "top5": 0, "recall": 0}
    agg_base = {"eckhoff": 0, "breadth": 0, "depth": 0, "top5": 0, "recall": 0}
    n_cases = 0
    n_base_matched = 0

    for i, case in enumerate(cases):
        idx = start + i
        gold_ids = list(case["gold_docs"])

        # Verify gold docs exist
        existing = []
        for gid in gold_ids:
            if hq.node(gid) or hq.node(gid.replace("-", "_")):
                existing.append(gid)
        gold_ids = existing

        # Run search
        results = hq.resolve_question_broad(
            case["sections"],
            case["themes"] or None,
            keywords=case["keywords"],
            limit=15,
            top_n_full_content=0,
        )

        scored = score_case(results, gold_ids)
        all_results[str(idx)] = scored

        # Get baseline for this case
        base_case = None
        if baseline_data and str(idx) in baseline_data.get("cases", {}):
            base_case = baseline_data["cases"][str(idx)]

        # Print diff
        print_diff(idx, case, scored, base_case)

        # Aggregate
        n_cases += 1
        agg["eckhoff"] += scored["eckhoff_score"]
        agg["breadth"] += scored["breadth"]
        agg["depth"] += scored["depth"]
        agg["top5"] += scored["top5_diversity_norm"]
        agg["recall"] += scored["recall"]

        if base_case:
            n_base_matched += 1
            agg_base["eckhoff"] += base_case["eckhoff_score"]
            agg_base["breadth"] += base_case["breadth"]
            agg_base["depth"] += base_case["depth"]
            agg_base["top5"] += base_case["top5_diversity_norm"]
            agg_base["recall"] += base_case["recall"]

    # Summary
    if n_cases > 0:
        print(f"\n{'=' * 90}")
        print(f"  AGGREGERT ({n_cases} cases)")
        print(f"{'=' * 90}")

        has_baseline = n_base_matched > 0

        header = f"  {'Metrikk':<20}"
        if has_baseline:
            header += f"{'Baseline':>10} {'Current':>10} {'Delta':>10}"
        else:
            header += f"{'Current':>10}"
        print(header)
        print(f"  {'-' * (60 if has_baseline else 30)}")

        for key, label in [("eckhoff", "eckhoff_score"),
                           ("breadth", "breadth"),
                           ("depth", "depth"),
                           ("top5", "top5_diversity"),
                           ("recall", "recall")]:
            curr_avg = agg[key] / n_cases
            if has_baseline:
                base_avg = agg_base[key] / n_base_matched
                delta = curr_avg - base_avg
                sign = "+" if delta >= 0 else ""
                marker = "ok" if delta >= 0 else "REGRESJON"
                print(f"  {label:<20} {base_avg:>10.2f} {curr_avg:>10.2f} "
                      f"{sign}{delta:>9.2f}  {marker}")
            else:
                print(f"  {label:<20} {curr_avg:>10.2f}")

    # Save baseline
    if set_baseline:
        BASELINE_PATH.parent.mkdir(parents=True, exist_ok=True)
        payload = {"cases": all_results}
        BASELINE_PATH.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print(f"\n  Baseline lagret: {BASELINE_PATH}")


def main():
    parser = argparse.ArgumentParser(description="Eckhoff-evaluering")
    parser.add_argument("--set-baseline", action="store_true",
                        help="Lagre resultater som ny baseline")
    parser.add_argument("--case", type=int, default=None,
                        help="Kjor kun en spesifikk case (0-indeksert)")
    parser.add_argument("--diff-only", action="store_true",
                        help="Bare vis dokument-diff (krever baseline)")
    args = parser.parse_args()
    run(case_idx=args.case, set_baseline=args.set_baseline,
        diff_only=args.diff_only)


if __name__ == "__main__":
    main()
