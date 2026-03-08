"""Benchmark harness: runs a strategy against all questions and collects metrics.

Usage:
    from scripts.eval.harness import run_benchmark
    result = run_benchmark("current")
"""

from __future__ import annotations

import json
import logging
import statistics
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path

from scripts.eval.question_bank import BenchmarkQuestion, get_all_questions
from scripts.eval.strategies import STRATEGIES, apply_strategy, Strategy
from scripts.eval import metrics

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
RESULTS_DIR = REPO_ROOT / "results"


@dataclass
class DocResult:
    """Metrics for a single document extraction."""
    doc_id: str
    tier: str
    chars: int = 0
    conclusion_capture: float = 0.0
    has_ground_truth: bool = False
    topic_coverage: float = 0.0
    section_ref_coverage: float = 0.0
    reasoning_chain: float = 0.0
    info_density: float = 0.0
    conclusion_marker: bool = False


@dataclass
class QuestionResult:
    """Aggregated metrics for one question."""
    question_id: str
    question_text: str
    question_type: str
    difficulty: str
    total_docs: int = 0
    tier2_docs: list[DocResult] = field(default_factory=list)
    tier3_docs: list[DocResult] = field(default_factory=list)
    gold_doc_recall: float = 0.0

    # Averages across tiers
    avg_conclusion_capture: float = 0.0
    avg_topic_coverage: float = 0.0
    avg_info_density: float = 0.0


@dataclass
class RoundResult:
    """Full benchmark result for one strategy run."""
    strategy: str
    strategy_description: str
    params: dict = field(default_factory=dict)
    timestamp: str = ""
    duration_seconds: float = 0.0
    n_questions: int = 0
    per_question: list[QuestionResult] = field(default_factory=list)

    # Aggregate metrics
    avg_conclusion_capture: float = 0.0
    avg_topic_coverage: float = 0.0
    avg_info_density: float = 0.0
    avg_reasoning_chain: float = 0.0
    avg_section_ref_coverage: float = 0.0

    # Per-tier
    tier2_avg_conclusion_capture: float = 0.0
    tier2_avg_topic_coverage: float = 0.0
    tier3_avg_conclusion_capture: float = 0.0
    tier3_avg_topic_coverage: float = 0.0

    # Per question type
    per_type: dict = field(default_factory=dict)
    per_difficulty: dict = field(default_factory=dict)

    # Failure analysis
    worst_5: list = field(default_factory=list)


def _safe_mean(values: list[float]) -> float:
    """Mean of values, filtering out -1.0 (no ground truth)."""
    filtered = [v for v in values if v >= 0]
    return statistics.mean(filtered) if filtered else 0.0


def run_benchmark(
    strategy_name: str,
    questions: list[BenchmarkQuestion] | None = None,
    output_path: Path | None = None,
) -> RoundResult:
    """Run a strategy against all questions and collect metrics."""
    from byggsok.hypergraph_query import HypergraphQuery

    strategy = STRATEGIES[strategy_name]
    questions = questions or get_all_questions()

    hq = HypergraphQuery()
    start = time.time()

    result = RoundResult(
        strategy=strategy_name,
        strategy_description=strategy.description,
        params={
            "tier2_budget": strategy.tier2_budget,
            "tier3_budget": strategy.tier3_budget,
            "context_sentences": strategy.context_sentences,
            "tier2_fn": strategy.tier2_fn,
            "tier3_fn": strategy.tier3_fn,
        },
        timestamp=time.strftime("%Y-%m-%dT%H:%M:%S"),
        n_questions=len(questions),
    )

    all_cc, all_tc, all_id, all_rc, all_src = [], [], [], [], []
    tier2_cc, tier2_tc, tier3_cc, tier3_tc = [], [], [], []

    for q in questions:
        # Get ranked results (shared across all strategies)
        ranked = hq.resolve_question_with_feedback(
            q.sections,
            q.themes or None,
            keywords=q.keywords,
            top_n_full_content=5,
            mid_n_snippets=5,
        )

        qr = QuestionResult(
            question_id=q.id,
            question_text=q.question,
            question_type=q.question_type,
            difficulty=q.difficulty,
            total_docs=len(ranked),
        )

        # Gold doc recall
        if q.gold_doc_ids:
            found = sum(1 for g in q.gold_doc_ids
                        if any(r["id"] == g for r in ranked))
            qr.gold_doc_recall = found / len(q.gold_doc_ids)

        # Process Tier 2 (indices 5-9) and Tier 3 (indices 10-14)
        for tier_name, start_idx, end_idx in [("tier2", 5, 10), ("tier3", 10, 15)]:
            for i in range(start_idx, min(end_idx, len(ranked))):
                r = ranked[i]
                full_text = hq.read_full_content(r["id"])

                if full_text:
                    extracted = apply_strategy(
                        strategy, tier_name, full_text,
                        section_ids=q.sections,
                        keywords=q.keywords,
                        question=q.question,
                    )
                else:
                    extracted = ""

                m = metrics.compute_all_metrics(
                    extracted, r["id"], full_text or "",
                    q.expected_topics, q.keywords, hq,
                )

                dr = DocResult(
                    doc_id=r["id"],
                    tier=tier_name,
                    chars=m["chars"],
                    conclusion_capture=m["conclusion_capture"],
                    has_ground_truth=m["has_ground_truth"],
                    topic_coverage=m["topic_coverage"],
                    section_ref_coverage=m["section_ref_coverage"],
                    reasoning_chain=m["reasoning_chain"],
                    info_density=m["info_density"],
                    conclusion_marker=m["conclusion_marker"],
                )

                if tier_name == "tier2":
                    qr.tier2_docs.append(dr)
                    tier2_cc.append(m["conclusion_capture"])
                    tier2_tc.append(m["topic_coverage"])
                else:
                    qr.tier3_docs.append(dr)
                    tier3_cc.append(m["conclusion_capture"])
                    tier3_tc.append(m["topic_coverage"])

                all_cc.append(m["conclusion_capture"])
                all_tc.append(m["topic_coverage"])
                all_id.append(m["info_density"])
                all_rc.append(m["reasoning_chain"])
                all_src.append(m["section_ref_coverage"])

        # Per-question averages
        q_cc = [d.conclusion_capture for d in qr.tier2_docs + qr.tier3_docs]
        qr.avg_conclusion_capture = _safe_mean(q_cc)
        q_tc = [d.topic_coverage for d in qr.tier2_docs + qr.tier3_docs]
        qr.avg_topic_coverage = statistics.mean(q_tc) if q_tc else 0.0
        q_id = [d.info_density for d in qr.tier2_docs + qr.tier3_docs]
        qr.avg_info_density = statistics.mean(q_id) if q_id else 0.0

        result.per_question.append(qr)

    # Global aggregates
    result.avg_conclusion_capture = _safe_mean(all_cc)
    result.avg_topic_coverage = statistics.mean(all_tc) if all_tc else 0.0
    result.avg_info_density = statistics.mean(all_id) if all_id else 0.0
    result.avg_reasoning_chain = statistics.mean(all_rc) if all_rc else 0.0
    result.avg_section_ref_coverage = statistics.mean(all_src) if all_src else 0.0

    result.tier2_avg_conclusion_capture = _safe_mean(tier2_cc)
    result.tier2_avg_topic_coverage = statistics.mean(tier2_tc) if tier2_tc else 0.0
    result.tier3_avg_conclusion_capture = _safe_mean(tier3_cc)
    result.tier3_avg_topic_coverage = statistics.mean(tier3_tc) if tier3_tc else 0.0

    # Per question type / difficulty
    for grouping, attr in [("per_type", "question_type"), ("per_difficulty", "difficulty")]:
        groups: dict[str, list[float]] = {}
        for qr in result.per_question:
            key = getattr(qr, attr)
            groups.setdefault(key, []).append(qr.avg_conclusion_capture)
        setattr(result, grouping, {k: _safe_mean(v) for k, v in groups.items()})

    # Worst 5 questions
    sorted_qs = sorted(result.per_question, key=lambda q: q.avg_conclusion_capture)
    result.worst_5 = [
        {"id": q.question_id, "text": q.question_text, "cc": q.avg_conclusion_capture}
        for q in sorted_qs[:5]
    ]

    result.duration_seconds = round(time.time() - start, 2)

    # Save to JSON
    if output_path is None:
        RESULTS_DIR.mkdir(exist_ok=True)
        output_path = RESULTS_DIR / f"{strategy_name}_{time.strftime('%Y%m%d_%H%M%S')}.json"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(asdict(result), f, indent=2, ensure_ascii=False, default=str)

    logger.info("Saved results to %s", output_path)
    return result
