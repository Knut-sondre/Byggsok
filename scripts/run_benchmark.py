#!/usr/bin/env python3
"""CLI for running content extraction benchmarks.

Usage:
    # Run a single strategy
    python scripts/run_benchmark.py current

    # Run all baseline strategies (round 1)
    python scripts/run_benchmark.py --round 1

    # Run all hybrids (round 2)
    python scripts/run_benchmark.py --round 2

    # Run parameter sweep (round 3)
    python scripts/run_benchmark.py --round 3

    # List available strategies
    python scripts/run_benchmark.py --list
"""

import argparse
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from scripts.eval.strategies import STRATEGIES
from scripts.eval.harness import run_benchmark


ROUNDS = {
    1: ["current", "kwic", "subagent_sim"],
    2: ["kwic_t2_current_t3", "current_t2_subagent_t3",
        "subagent_t2_current_t3", "kwic_t2_subagent_t3"],
    3: ["current_t2_4k", "current_t2_5k", "kwic_ctx0", "kwic_ctx2"],
    4: ["current_t3_conclusion", "current_5k_t3_conclusion",
        "current_5k_t3_kwic2", "current_5k_t3_2k"],
    5: ["hybrid_fallback_5k", "merged_5k", "conclusion_5k_t3_3k",
        "subagent_concl_5k"],
}


def main():
    parser = argparse.ArgumentParser(description="Run content extraction benchmarks")
    parser.add_argument("strategy", nargs="?", help="Strategy name to run")
    parser.add_argument("--round", type=int, choices=[1, 2, 3, 4, 5],
                        help="Run all strategies for a given round")
    parser.add_argument("--list", action="store_true", help="List available strategies")
    parser.add_argument("--output-dir", type=str, default=None,
                        help="Override output directory")
    args = parser.parse_args()

    if args.list:
        print("Available strategies:")
        for name, s in STRATEGIES.items():
            round_num = next((r for r, ss in ROUNDS.items() if name in ss), "-")
            print(f"  {name:30s} R{round_num}  {s.description}")
        return

    strategies_to_run = []
    if args.round:
        strategies_to_run = ROUNDS[args.round]
        print(f"Round {args.round}: running {len(strategies_to_run)} strategies")
    elif args.strategy:
        if args.strategy not in STRATEGIES:
            print(f"Unknown strategy: {args.strategy}")
            print(f"Available: {', '.join(STRATEGIES.keys())}")
            sys.exit(1)
        strategies_to_run = [args.strategy]
    else:
        parser.print_help()
        sys.exit(1)

    output_dir = Path(args.output_dir) if args.output_dir else None

    for name in strategies_to_run:
        print(f"\n{'='*70}")
        print(f"Running: {name} — {STRATEGIES[name].description}")
        print(f"{'='*70}")

        out = None
        if output_dir:
            out = output_dir / f"{name}.json"

        t0 = time.time()
        result = run_benchmark(name, output_path=out)
        elapsed = time.time() - t0

        print(f"\n  Duration:              {elapsed:.1f}s")
        print(f"  Questions:             {result.n_questions}")
        print(f"  Conclusion capture:    {result.avg_conclusion_capture:.1%}")
        print(f"    Tier 2:              {result.tier2_avg_conclusion_capture:.1%}")
        print(f"    Tier 3:              {result.tier3_avg_conclusion_capture:.1%}")
        print(f"  Topic coverage:        {result.avg_topic_coverage:.1%}")
        print(f"  Info density:          {result.avg_info_density:.2f}")
        print(f"  Reasoning chain:       {result.avg_reasoning_chain:.1%}")
        print(f"  §-ref coverage:        {result.avg_section_ref_coverage:.1%}")
        print(f"\n  Per type: {result.per_type}")
        print(f"  Per difficulty: {result.per_difficulty}")

    if len(strategies_to_run) > 1:
        print(f"\nDone. Run `python scripts/compare_rounds.py results/*.json` to compare.")


if __name__ == "__main__":
    main()
