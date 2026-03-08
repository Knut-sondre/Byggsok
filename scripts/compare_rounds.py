#!/usr/bin/env python3
"""Compare benchmark results from multiple strategy runs.

Usage:
    python scripts/compare_rounds.py results/current_*.json results/kwic_*.json
    python scripts/compare_rounds.py results/  # all JSON files in directory
"""

import argparse
import json
import sys
from pathlib import Path


def load_results(paths: list[Path]) -> list[dict]:
    """Load result JSON files."""
    results = []
    for p in paths:
        if p.is_dir():
            results.extend(
                json.loads(f.read_text()) for f in sorted(p.glob("*.json"))
            )
        elif p.suffix == ".json":
            results.append(json.loads(p.read_text()))
    return results


def print_comparison(results: list[dict]):
    """Print side-by-side comparison of strategies."""
    n = len(results)
    if n < 2:
        print("Need at least 2 result files to compare.")
        return

    names = [r["strategy"] for r in results]
    cw = max(len(name) for name in names) + 2

    print("=" * 90)
    print(f"STRATEGY COMPARISON ({n} strategies, {results[0]['n_questions']} questions)")
    print("=" * 90)

    # Primary metric
    print("\n  PRIMARY METRIC: conclusion_capture")
    best_cc = max(r["avg_conclusion_capture"] for r in results)
    for r in results:
        cc = r["avg_conclusion_capture"]
        marker = " <- best" if cc == best_cc and cc > 0 else ""
        print(f"    {r['strategy'].ljust(cw)} {cc:>6.1%}{marker}")

    # Secondary metrics table
    metrics_keys = [
        ("avg_topic_coverage", "Topic coverage"),
        ("avg_info_density", "Info density"),
        ("avg_reasoning_chain", "Reasoning chain"),
        ("avg_section_ref_coverage", "§-ref coverage"),
    ]

    print("\n  SECONDARY METRICS:")
    header = "    " + "Metric".ljust(25) + "".join(r["strategy"].rjust(cw) for r in results)
    print(header)
    print("    " + "-" * (25 + cw * n))

    for key, label in metrics_keys:
        vals = [r.get(key, 0) for r in results]
        best_val = max(vals)
        row = "    " + label.ljust(25)
        for v in vals:
            marker = "*" if v == best_val and v > 0 else " "
            if key == "avg_info_density":
                row += f"{v:>{cw-1}.2f}{marker}"
            else:
                row += f"{v:>{cw-1}.1%}{marker}"
        print(row)

    # Per-tier breakdown
    print("\n  PER TIER:")
    for tier in ["tier2", "tier3"]:
        print(f"\n    {tier.upper()}:")
        for metric, label in [
            (f"{tier}_avg_conclusion_capture", "Conclusion capture"),
            (f"{tier}_avg_topic_coverage", "Topic coverage"),
        ]:
            vals = [r.get(metric, 0) for r in results]
            best_val = max(vals)
            row = "      " + label.ljust(23)
            for v in vals:
                marker = "*" if v == best_val and v > 0 else " "
                row += f"{v:>{cw-1}.1%}{marker}"
            print(row)

    # Per question type
    all_types = set()
    for r in results:
        all_types.update(r.get("per_type", {}).keys())

    if all_types:
        print("\n  PER QUESTION TYPE (conclusion_capture):")
        for qtype in sorted(all_types):
            vals = [r.get("per_type", {}).get(qtype, 0) for r in results]
            best_val = max(vals)
            row = "    " + qtype.ljust(25)
            for v in vals:
                marker = "*" if v == best_val and v > 0 else " "
                row += f"{v:>{cw-1}.1%}{marker}"
            print(row)

    # Per difficulty
    all_diffs = set()
    for r in results:
        all_diffs.update(r.get("per_difficulty", {}).keys())

    if all_diffs:
        print("\n  PER DIFFICULTY (conclusion_capture):")
        for diff in ["easy", "medium", "hard"]:
            if diff not in all_diffs:
                continue
            vals = [r.get("per_difficulty", {}).get(diff, 0) for r in results]
            best_val = max(vals)
            row = "    " + diff.ljust(25)
            for v in vals:
                marker = "*" if v == best_val and v > 0 else " "
                row += f"{v:>{cw-1}.1%}{marker}"
            print(row)

    # Head-to-head: per-question winners
    if n >= 2:
        print("\n  HEAD-TO-HEAD: per-question winner (conclusion_capture)")
        q_scores = {}
        for r in results:
            s = r["strategy"]
            q_scores[s] = {}
            for qr in r["per_question"]:
                q_scores[s][qr["question_id"]] = qr["avg_conclusion_capture"]

        all_qids = list(q_scores[results[0]["strategy"]].keys())
        wins = {r["strategy"]: 0 for r in results}
        ties = 0

        for qid in all_qids:
            scores = {s: q_scores[s].get(qid, 0) for s in wins}
            max_s = max(scores.values())
            winners = [s for s, v in scores.items() if v == max_s]
            if len(winners) == len(wins):
                ties += 1
            else:
                for winner in winners:
                    wins[winner] += 1 / len(winners)

        total = len(all_qids)
        for s in wins:
            print(f"    {s.ljust(cw)} wins: {wins[s]:5.1f}/{total} ({wins[s]/total:.0%})")
        print(f"    {'Ties'.ljust(cw)}       {ties:3d}/{total} ({ties/total:.0%})")

    # Worst questions per strategy
    print("\n  WORST 5 PER STRATEGY:")
    for r in results:
        print(f"\n    {r['strategy']}:")
        for w5 in r.get("worst_5", [])[:5]:
            print(f"      {w5['id']:25s} cc={w5['cc']:.1%}  {w5['text'][:50]}")

    # Duration
    print("\n  TIMING:")
    for r in results:
        print(f"    {r['strategy'].ljust(cw)} {r.get('duration_seconds', 0):.1f}s")


def main():
    parser = argparse.ArgumentParser(description="Compare benchmark results")
    parser.add_argument("paths", nargs="+", type=Path, help="Result JSON files or directory")
    args = parser.parse_args()

    results = load_results(args.paths)
    if not results:
        print("No result files found.")
        sys.exit(1)

    print_comparison(results)


if __name__ == "__main__":
    main()
