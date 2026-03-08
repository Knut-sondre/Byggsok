"""Dashboard utilities for benchmark result analysis.

Reusable functions for loading, filtering, and summarizing results.
Used by compare_rounds.py and can be imported for custom analysis.
"""

from __future__ import annotations

import json
from pathlib import Path


RESULTS_DIR = Path(__file__).resolve().parent.parent.parent / "results"


def load_result(path: Path) -> dict:
    """Load a single result JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


def load_all_results(directory: Path | None = None) -> list[dict]:
    """Load all result JSON files from a directory."""
    d = directory or RESULTS_DIR
    return [load_result(f) for f in sorted(d.glob("*.json"))]


def find_best_strategy(results: list[dict], metric: str = "avg_conclusion_capture") -> str:
    """Find the strategy with the highest value for a given metric."""
    return max(results, key=lambda r: r.get(metric, 0))["strategy"]


def get_question_comparison(results: list[dict], question_id: str) -> dict:
    """Get per-strategy metrics for a specific question."""
    comparison = {}
    for r in results:
        for qr in r["per_question"]:
            if qr["question_id"] == question_id:
                comparison[r["strategy"]] = {
                    "conclusion_capture": qr["avg_conclusion_capture"],
                    "topic_coverage": qr["avg_topic_coverage"],
                    "info_density": qr["avg_info_density"],
                    "gold_doc_recall": qr.get("gold_doc_recall", 0),
                }
                break
    return comparison
