#!/usr/bin/env python3
"""Auto-generated classification evaluation set from hypergraph documents.

Uses the 627 existing documents as proxy test cases: each document's label
serves as a proxy question, and its linked sections (from hyperedges) are
the gold-standard answer.

This provides a free, large-scale evaluation of classification accuracy
without manual curation.

Usage:
    # Build the eval set
    python -m scripts.eval.classification_eval build

    # Run evaluation (uses Claude Code as classifier — no API key needed)
    python -m scripts.eval.classification_eval run

    # Show stats about the eval set
    python -m scripts.eval.classification_eval stats
"""

from __future__ import annotations

import json
import logging
import sys
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
EVAL_SET_PATH = REPO_ROOT / "data" / "classification_eval_set.json"


@dataclass
class ClassificationTestCase:
    """A single test case for classification evaluation."""
    doc_id: str
    proxy_question: str           # document label used as question
    gold_sections: list[str]      # sections this doc is linked to
    gold_themes: list[str]        # themes from hyperedge
    relation_types: dict[str, str]  # section_id -> relation type
    source: str                   # kdd, sivilombudet, etc.
    year: int | None = None
    difficulty: str = "unknown"   # inferred from section count


@dataclass
class ClassificationResult:
    """Result from evaluating one test case."""
    doc_id: str
    proxy_question: str
    gold_sections: list[str]
    predicted_sections: list[str]
    gold_themes: list[str]
    predicted_themes: list[str]
    section_precision: float = 0.0
    section_recall: float = 0.0
    section_f1: float = 0.0
    theme_precision: float = 0.0
    theme_recall: float = 0.0
    any_section_hit: bool = False
    chapter_recall: float = 0.0  # did we get the right chapter?


def build_eval_set() -> list[dict]:
    """Build classification evaluation set from hypergraph documents.

    Returns list of test case dicts, one per document with linked sections.
    """
    hg_path = REPO_ROOT / "hypergraph.json"
    with open(hg_path, "r", encoding="utf-8") as f:
        hg = json.load(f)

    # Build node lookup
    nodes_by_id = {n["id"]: n for n in hg["nodes"]}

    # Build test cases from hyperedges
    test_cases: list[dict] = []

    for edge in hg["hyperedges"]:
        doc_id = edge.get("document", "")
        if not doc_id:
            continue

        doc_node = nodes_by_id.get(doc_id, {})
        label = doc_node.get("label", "")
        if not label or len(label) < 10:
            continue

        sections = edge.get("sections", [])
        if not sections:
            continue

        gold_sections = []
        relation_types = {}
        for sec in sections:
            sid = sec["id"] if isinstance(sec, dict) else sec
            rel = sec.get("relation", "unknown") if isinstance(sec, dict) else "unknown"
            gold_sections.append(sid)
            relation_types[sid] = rel

        # Skip documents with too many sections (catch-all docs are noisy)
        if len(gold_sections) > 8:
            continue

        themes = [t.replace("tema:", "") for t in edge.get("themes", [])]

        # Infer difficulty from number of sections
        n_secs = len(gold_sections)
        if n_secs <= 2:
            difficulty = "easy"
        elif n_secs <= 4:
            difficulty = "medium"
        else:
            difficulty = "hard"

        # Determine source from doc_id pattern
        source = doc_node.get("law_source", "unknown")
        if source == "unknown" or not source:
            if "kdd-" in doc_id:
                source = "kdd"
            elif "somb-" in doc_id:
                source = "sivilombudet"
            elif "sak10-" in doc_id:
                source = "kdd"
            elif "rp-" in doc_id or "rettspraksis" in doc_id:
                source = "rettspraksis"
            elif "rundskriv" in doc_id:
                source = "rundskriv"
            elif "forarbeider" in doc_id:
                source = "forarbeider"
            else:
                source = "kdd"  # default for dok:data: nodes

        tc = ClassificationTestCase(
            doc_id=doc_id,
            proxy_question=label,
            gold_sections=gold_sections,
            gold_themes=themes,
            relation_types=relation_types,
            source=source,
            year=doc_node.get("year"),
            difficulty=difficulty,
        )
        test_cases.append(asdict(tc))

    return test_cases


def save_eval_set(test_cases: list[dict] | None = None) -> Path:
    """Build and save the evaluation set to JSON."""
    if test_cases is None:
        test_cases = build_eval_set()

    EVAL_SET_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(EVAL_SET_PATH, "w", encoding="utf-8") as f:
        json.dump(test_cases, f, indent=2, ensure_ascii=False)

    logger.info("Saved %d test cases to %s", len(test_cases), EVAL_SET_PATH)
    return EVAL_SET_PATH


def load_eval_set() -> list[dict]:
    """Load previously saved evaluation set."""
    with open(EVAL_SET_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def compute_classification_metrics(
    gold: list[str],
    predicted: list[str],
) -> dict[str, float]:
    """Compute precision, recall, F1 for section classification."""
    if not gold:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0, "any_hit": False}

    gold_set = set(gold)
    pred_set = set(predicted)

    tp = len(gold_set & pred_set)
    precision = tp / len(pred_set) if pred_set else 0.0
    recall = tp / len(gold_set) if gold_set else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    # Chapter-level recall: did we get the right chapter?
    gold_chapters = {_section_to_chapter(s) for s in gold_set}
    pred_chapters = {_section_to_chapter(s) for s in pred_set}
    ch_hits = len(gold_chapters & pred_chapters)
    chapter_recall = ch_hits / len(gold_chapters) if gold_chapters else 0.0

    return {
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(f1, 3),
        "any_hit": tp > 0,
        "chapter_recall": round(chapter_recall, 3),
    }


def _section_to_chapter(section_id: str) -> str:
    """Convert 'lov:pbl§20-5' to 'pbl-20'."""
    # Strip "lov:" prefix
    s = section_id.replace("lov:", "")
    # "pbl§20-5" → law="pbl", section="20-5"
    if "§" in s:
        law, sec = s.split("§", 1)
        # Chapter = part before first dash: "20-5" → "20"
        ch = sec.split("-")[0] if "-" in sec else sec
        return f"{law}-{ch}"
    return s


def eval_set_stats(test_cases: list[dict]) -> dict:
    """Compute summary statistics for the eval set."""
    from collections import Counter

    n = len(test_cases)
    sources = Counter(tc["source"] for tc in test_cases)
    difficulties = Counter(tc["difficulty"] for tc in test_cases)
    sections_per_tc = [len(tc["gold_sections"]) for tc in test_cases]
    themes_per_tc = [len(tc["gold_themes"]) for tc in test_cases]

    # Coverage: unique sections referenced
    all_sections = set()
    for tc in test_cases:
        all_sections.update(tc["gold_sections"])

    return {
        "total_test_cases": n,
        "unique_sections_covered": len(all_sections),
        "sources": dict(sources),
        "difficulties": dict(difficulties),
        "avg_sections_per_case": round(sum(sections_per_tc) / n, 1) if n else 0,
        "avg_themes_per_case": round(sum(themes_per_tc) / n, 1) if n else 0,
        "max_sections": max(sections_per_tc) if sections_per_tc else 0,
    }


def evaluate_classifier(
    test_cases: list[dict],
    classifier_fn,
    *,
    max_cases: int | None = None,
    verbose: bool = False,
) -> dict:
    """Run classifier against test cases and compute aggregate metrics.

    Args:
        test_cases: List of test case dicts.
        classifier_fn: Callable(question: str) -> list[str] of section IDs.
        max_cases: Limit number of cases (for quick testing).
        verbose: Print per-case results.

    Returns dict with aggregate metrics.
    """
    if max_cases:
        test_cases = test_cases[:max_cases]

    results = []
    total_time = 0.0

    for i, tc in enumerate(test_cases):
        start = time.time()
        predicted = classifier_fn(tc["proxy_question"])
        elapsed = time.time() - start
        total_time += elapsed

        m = compute_classification_metrics(tc["gold_sections"], predicted)

        if verbose:
            hit = "OK" if m["any_hit"] else "MISS"
            print(f"  [{hit}] {tc['doc_id']}: F1={m['f1']:.2f} "
                  f"P={m['precision']:.2f} R={m['recall']:.2f} "
                  f"({len(predicted)} pred, {len(tc['gold_sections'])} gold)")

        results.append({
            "doc_id": tc["doc_id"],
            "f1": m["f1"],
            "precision": m["precision"],
            "recall": m["recall"],
            "any_hit": m["any_hit"],
            "chapter_recall": m["chapter_recall"],
            "n_gold": len(tc["gold_sections"]),
            "n_predicted": len(predicted),
        })

    # Aggregate
    n = len(results)
    avg_f1 = sum(r["f1"] for r in results) / n if n else 0
    avg_precision = sum(r["precision"] for r in results) / n if n else 0
    avg_recall = sum(r["recall"] for r in results) / n if n else 0
    hit_rate = sum(1 for r in results if r["any_hit"]) / n if n else 0
    avg_chapter_recall = sum(r["chapter_recall"] for r in results) / n if n else 0

    return {
        "n_cases": n,
        "avg_f1": round(avg_f1, 3),
        "avg_precision": round(avg_precision, 3),
        "avg_recall": round(avg_recall, 3),
        "hit_rate": round(hit_rate, 3),
        "avg_chapter_recall": round(avg_chapter_recall, 3),
        "total_time_seconds": round(total_time, 1),
        "per_case_results": results,
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    if len(sys.argv) < 2:
        print("Usage: python -m scripts.eval.classification_eval [build|stats]")
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == "build":
        cases = build_eval_set()
        path = save_eval_set(cases)
        stats = eval_set_stats(cases)
        print(f"Built {stats['total_test_cases']} test cases → {path}")
        print(json.dumps(stats, indent=2, ensure_ascii=False))

    elif cmd == "stats":
        cases = load_eval_set()
        stats = eval_set_stats(cases)
        print(json.dumps(stats, indent=2, ensure_ascii=False))

    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)
