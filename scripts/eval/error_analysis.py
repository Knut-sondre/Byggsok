"""Round 4: Error analysis across all benchmark rounds.

Analyzes per-question and per-document failures across all 11 strategies
from rounds 1-3, identifies patterns, and proposes targeted improvements.

Usage:
    python -m scripts.eval.error_analysis
    python scripts/eval/error_analysis.py
"""

from __future__ import annotations

import json
import statistics
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
RESULTS_DIR = REPO_ROOT / "results"


def load_all_results() -> list[dict]:
    """Load all result JSON files from all rounds."""
    results = []
    for rdir in sorted(RESULTS_DIR.iterdir()):
        if rdir.is_dir():
            for f in sorted(rdir.glob("*.json")):
                results.append(json.loads(f.read_text(encoding="utf-8")))
    return results


def analyze_question_failures(results: list[dict]) -> dict:
    """Find questions that consistently fail across strategies."""
    # Collect per-question CC across all strategies
    q_scores: dict[str, list[tuple[str, float]]] = defaultdict(list)
    q_meta: dict[str, dict] = {}

    for r in results:
        for qr in r["per_question"]:
            qid = qr["question_id"]
            q_scores[qid].append((r["strategy"], qr["avg_conclusion_capture"]))
            if qid not in q_meta:
                q_meta[qid] = {
                    "text": qr["question_text"],
                    "type": qr["question_type"],
                    "difficulty": qr["difficulty"],
                }

    # Classify questions
    consistently_bad = []  # Low CC across ALL strategies
    high_variance = []     # Large spread across strategies
    consistently_good = [] # High CC across all

    for qid, scores in q_scores.items():
        cc_vals = [s for _, s in scores]
        avg = statistics.mean(cc_vals)
        stdev = statistics.stdev(cc_vals) if len(cc_vals) > 1 else 0
        best = max(cc_vals)
        worst = min(cc_vals)
        best_strat = next(s for s, v in scores if v == best)

        entry = {
            "id": qid,
            "avg_cc": round(avg, 3),
            "best_cc": round(best, 3),
            "worst_cc": round(worst, 3),
            "stdev": round(stdev, 3),
            "best_strategy": best_strat,
            **q_meta[qid],
        }

        if avg < 0.15:
            consistently_bad.append(entry)
        elif stdev > 0.15:
            high_variance.append(entry)
        elif avg > 0.6:
            consistently_good.append(entry)

    consistently_bad.sort(key=lambda x: x["avg_cc"])
    high_variance.sort(key=lambda x: -x["stdev"])

    return {
        "consistently_bad": consistently_bad,
        "high_variance": high_variance,
        "consistently_good": consistently_good,
        "all_questions": {
            qid: {
                "avg_cc": round(statistics.mean([s for _, s in scores]), 3),
                "best_cc": round(max(s for _, s in scores), 3),
                "best_strategy": next(s for s, v in scores if v == max(sv for _, sv in scores)),
                **q_meta[qid],
            }
            for qid, scores in q_scores.items()
        },
    }


def analyze_tier_failures(results: list[dict]) -> dict:
    """Analyze failure patterns per tier."""
    tier2_cc = defaultdict(list)  # strategy -> [cc values]
    tier3_cc = defaultdict(list)
    tier2_no_gt = defaultdict(int)  # strategy -> count of docs without ground truth
    tier3_no_gt = defaultdict(int)

    for r in results:
        s = r["strategy"]
        for qr in r["per_question"]:
            for doc in qr.get("tier2_docs", []):
                if doc["has_ground_truth"]:
                    tier2_cc[s].append(doc["conclusion_capture"])
                else:
                    tier2_no_gt[s] += 1
            for doc in qr.get("tier3_docs", []):
                if doc["has_ground_truth"]:
                    tier3_cc[s].append(doc["conclusion_capture"])
                else:
                    tier3_no_gt[s] += 1

    tier2_summary = {}
    tier3_summary = {}

    for s in sorted({r["strategy"] for r in results}):
        t2 = tier2_cc.get(s, [])
        t3 = tier3_cc.get(s, [])
        tier2_summary[s] = {
            "avg_cc": round(statistics.mean(t2), 3) if t2 else 0,
            "n_with_gt": len(t2),
            "n_without_gt": tier2_no_gt.get(s, 0),
            "pct_zero": round(sum(1 for v in t2 if v == 0) / len(t2), 3) if t2 else 0,
        }
        tier3_summary[s] = {
            "avg_cc": round(statistics.mean(t3), 3) if t3 else 0,
            "n_with_gt": len(t3),
            "n_without_gt": tier3_no_gt.get(s, 0),
            "pct_zero": round(sum(1 for v in t3 if v == 0) / len(t3), 3) if t3 else 0,
        }

    return {"tier2": tier2_summary, "tier3": tier3_summary}


def analyze_by_category(results: list[dict]) -> dict:
    """Analyze CC by question type and difficulty across strategies."""
    type_data: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    diff_data: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))

    for r in results:
        s = r["strategy"]
        for qr in r["per_question"]:
            type_data[qr["question_type"]][s].append(qr["avg_conclusion_capture"])
            diff_data[qr["difficulty"]][s].append(qr["avg_conclusion_capture"])

    type_summary = {}
    for qtype, strats in type_data.items():
        type_summary[qtype] = {
            s: round(statistics.mean(vals), 3)
            for s, vals in sorted(strats.items())
        }
        type_summary[qtype]["_best"] = max(type_summary[qtype].items(),
                                            key=lambda x: x[1] if x[0] != "_best" else -1)

    diff_summary = {}
    for diff, strats in diff_data.items():
        diff_summary[diff] = {
            s: round(statistics.mean(vals), 3)
            for s, vals in sorted(strats.items())
        }

    return {"by_type": type_summary, "by_difficulty": diff_summary}


def analyze_ground_truth_gaps(results: list[dict]) -> dict:
    """Identify documents/questions with missing ground truth."""
    # Use first result to check since docs are shared
    r = results[0]
    questions_no_gt = []
    questions_partial_gt = []

    for qr in r["per_question"]:
        all_docs = qr.get("tier2_docs", []) + qr.get("tier3_docs", [])
        n_with_gt = sum(1 for d in all_docs if d["has_ground_truth"])
        n_total = len(all_docs)

        if n_with_gt == 0:
            questions_no_gt.append({
                "id": qr["question_id"],
                "text": qr["question_text"],
                "n_docs": n_total,
            })
        elif n_with_gt < n_total * 0.5:
            questions_partial_gt.append({
                "id": qr["question_id"],
                "text": qr["question_text"],
                "n_with_gt": n_with_gt,
                "n_total": n_total,
                "pct": round(n_with_gt / n_total, 2),
            })

    return {
        "no_ground_truth": questions_no_gt,
        "partial_ground_truth": sorted(questions_partial_gt, key=lambda x: x["pct"]),
    }


def analyze_document_failures(results: list[dict]) -> dict:
    """Find specific documents that consistently fail."""
    doc_scores: dict[str, list[tuple[str, float]]] = defaultdict(list)

    for r in results:
        for qr in r["per_question"]:
            for doc in qr.get("tier2_docs", []) + qr.get("tier3_docs", []):
                if doc["has_ground_truth"]:
                    doc_scores[doc["doc_id"]].append(
                        (r["strategy"], doc["conclusion_capture"])
                    )

    # Find consistently failing docs
    failing_docs = []
    for doc_id, scores in doc_scores.items():
        cc_vals = [s for _, s in scores]
        avg = statistics.mean(cc_vals)
        if avg == 0.0:
            failing_docs.append({
                "doc_id": doc_id,
                "avg_cc": 0.0,
                "n_evaluations": len(scores),
            })
        elif avg < 0.2:
            failing_docs.append({
                "doc_id": doc_id,
                "avg_cc": round(avg, 3),
                "n_evaluations": len(scores),
                "best_cc": round(max(cc_vals), 3),
                "best_strategy": next(s for s, v in scores if v == max(cc_vals)),
            })

    failing_docs.sort(key=lambda x: x["avg_cc"])
    return {"consistently_failing_docs": failing_docs[:20]}


def analyze_strategy_strengths(results: list[dict]) -> dict:
    """Find which strategy is best for which question, identify niches."""
    q_best: dict[str, str] = {}  # qid -> best strategy
    strategy_wins: dict[str, list[str]] = defaultdict(list)

    # Build per-question scores
    q_scores: dict[str, dict[str, float]] = defaultdict(dict)
    for r in results:
        for qr in r["per_question"]:
            q_scores[qr["question_id"]][r["strategy"]] = qr["avg_conclusion_capture"]

    for qid, strats in q_scores.items():
        best_s = max(strats, key=strats.get)
        q_best[qid] = best_s
        strategy_wins[best_s].append(qid)

    return {
        "per_question_best": q_best,
        "strategy_win_counts": {
            s: len(qs) for s, qs in sorted(strategy_wins.items(), key=lambda x: -len(x[1]))
        },
        "strategy_wins": {s: qs for s, qs in strategy_wins.items()},
    }


def generate_recommendations(
    question_analysis: dict,
    tier_analysis: dict,
    category_analysis: dict,
    gt_gaps: dict,
    strength_analysis: dict,
) -> list[dict]:
    """Generate actionable recommendations based on error analysis."""
    recommendations = []

    # 1. Ground truth gaps
    if gt_gaps["no_ground_truth"]:
        recommendations.append({
            "priority": "high",
            "category": "data_quality",
            "finding": f"{len(gt_gaps['no_ground_truth'])} questions have zero ground truth documents",
            "affected_questions": [q["id"] for q in gt_gaps["no_ground_truth"]],
            "action": "Add conclusion_summary frontmatter to documents for these questions",
        })

    # 2. Consistently bad questions
    bad_qs = question_analysis["consistently_bad"]
    if bad_qs:
        recommendations.append({
            "priority": "high",
            "category": "extraction_failure",
            "finding": f"{len(bad_qs)} questions consistently score <15% CC across all strategies",
            "affected_questions": [q["id"] for q in bad_qs],
            "action": "Investigate whether these questions target topics with insufficient corpus coverage",
        })

    # 3. Tier 3 weakness
    t3_data = tier_analysis["tier3"]
    best_t3 = max(t3_data.values(), key=lambda x: x["avg_cc"])
    if best_t3["avg_cc"] < 0.3:
        recommendations.append({
            "priority": "medium",
            "category": "tier3_extraction",
            "finding": f"Best Tier 3 CC is only {best_t3['avg_cc']:.1%} — extraction budget may be too small",
            "action": "Test increased T3 budget (2000-3000 chars) and hybrid T3 with conclusion-aware extraction",
        })

    # 4. High-variance questions — opportunity for adaptive strategy
    hv_qs = question_analysis["high_variance"]
    if hv_qs:
        recommendations.append({
            "priority": "medium",
            "category": "adaptive_strategy",
            "finding": f"{len(hv_qs)} questions have high variance across strategies (>15% stdev)",
            "details": [
                f"{q['id']}: best={q['best_cc']:.0%} ({q['best_strategy']}), worst={q['worst_cc']:.0%}"
                for q in hv_qs[:5]
            ],
            "action": "Build adaptive strategy that selects extraction per question type",
        })

    # 5. Strategy specialization
    wins = strength_analysis["strategy_win_counts"]
    if len(wins) >= 3:
        top3 = list(wins.items())[:3]
        recommendations.append({
            "priority": "medium",
            "category": "strategy_mix",
            "finding": "Multiple strategies have non-overlapping strengths",
            "details": [f"{s}: wins on {n} questions" for s, n in top3],
            "action": "Consider ensemble/voting approach or question-type routing",
        })

    return recommendations


def print_report(results: list[dict]):
    """Print comprehensive error analysis report."""
    print("=" * 80)
    print("ROUND 4: FEILANALYSE (Error Analysis)")
    print(f"Analyzing {len(results)} strategies across {results[0]['n_questions']} questions")
    print("=" * 80)

    q_analysis = analyze_question_failures(results)
    tier_analysis = analyze_tier_failures(results)
    cat_analysis = analyze_by_category(results)
    gt_gaps = analyze_ground_truth_gaps(results)
    doc_failures = analyze_document_failures(results)
    strength = analyze_strategy_strengths(results)

    # 1. Question failure patterns
    print("\n" + "─" * 80)
    print("1. CONSISTENTLY FAILING QUESTIONS (avg CC < 15%)")
    print("─" * 80)
    bad = q_analysis["consistently_bad"]
    if bad:
        for q in bad:
            print(f"  {q['id']:25s} avg={q['avg_cc']:.1%}  best={q['best_cc']:.1%} "
                  f"({q['best_strategy']})  [{q['type']}/{q['difficulty']}]")
            print(f"    {q['text'][:70]}")
    else:
        print("  None — all questions have avg CC >= 15%")

    # 2. High variance questions
    print(f"\n{'─' * 80}")
    print("2. HIGH VARIANCE QUESTIONS (stdev > 15%)")
    print("─" * 80)
    hv = q_analysis["high_variance"]
    if hv:
        for q in hv:
            print(f"  {q['id']:25s} avg={q['avg_cc']:.1%}  stdev={q['stdev']:.1%}  "
                  f"best={q['best_cc']:.1%} ({q['best_strategy']})  "
                  f"worst={q['worst_cc']:.1%}")
    else:
        print("  None")

    # 3. Per question type/difficulty
    print(f"\n{'─' * 80}")
    print("3. CC BY QUESTION TYPE (avg across strategies)")
    print("─" * 80)
    for qtype, strats in cat_analysis["by_type"].items():
        if qtype.startswith("_"):
            continue
        vals = [v for k, v in strats.items() if not k.startswith("_")]
        avg = statistics.mean(vals) if vals else 0
        best_s = max((k for k in strats if not k.startswith("_")), key=strats.get)
        print(f"  {qtype:20s} avg={avg:.1%}  best={strats[best_s]:.1%} ({best_s})")

    print(f"\n  CC BY DIFFICULTY:")
    for diff in ["easy", "medium", "hard"]:
        if diff in cat_analysis["by_difficulty"]:
            strats = cat_analysis["by_difficulty"][diff]
            vals = list(strats.values())
            avg = statistics.mean(vals) if vals else 0
            best_s = max(strats, key=strats.get)
            print(f"  {diff:20s} avg={avg:.1%}  best={strats[best_s]:.1%} ({best_s})")

    # 4. Tier analysis
    print(f"\n{'─' * 80}")
    print("4. TIER ANALYSIS")
    print("─" * 80)
    for tier_name, tier_data in tier_analysis.items():
        print(f"\n  {tier_name.upper()}:")
        for s, data in sorted(tier_data.items(), key=lambda x: -x[1]["avg_cc"]):
            gt_pct = data["n_with_gt"] / (data["n_with_gt"] + data["n_without_gt"]) * 100
            print(f"    {s:30s} CC={data['avg_cc']:.1%}  "
                  f"zero_rate={data['pct_zero']:.0%}  "
                  f"GT={gt_pct:.0f}% ({data['n_with_gt']}/{data['n_with_gt']+data['n_without_gt']})")

    # 5. Ground truth coverage
    print(f"\n{'─' * 80}")
    print("5. GROUND TRUTH GAPS")
    print("─" * 80)
    if gt_gaps["no_ground_truth"]:
        print(f"\n  Questions with NO ground truth ({len(gt_gaps['no_ground_truth'])}):")
        for q in gt_gaps["no_ground_truth"]:
            print(f"    {q['id']:25s} ({q['n_docs']} docs)  {q['text'][:50]}")
    if gt_gaps["partial_ground_truth"]:
        print(f"\n  Questions with PARTIAL ground truth ({len(gt_gaps['partial_ground_truth'])}):")
        for q in gt_gaps["partial_ground_truth"]:
            print(f"    {q['id']:25s} {q['n_with_gt']}/{q['n_total']} "
                  f"({q['pct']:.0%})  {q['text'][:50]}")

    # 6. Strategy strengths
    print(f"\n{'─' * 80}")
    print("6. STRATEGY SPECIALIZATION (which strategy wins which questions)")
    print("─" * 80)
    for s, count in strength["strategy_win_counts"].items():
        qs = strength["strategy_wins"][s]
        print(f"  {s:30s} wins {count:2d} questions: {', '.join(qs)}")

    # 7. Consistently failing documents
    print(f"\n{'─' * 80}")
    print("7. CONSISTENTLY FAILING DOCUMENTS (avg CC < 20%)")
    print("─" * 80)
    for d in doc_failures["consistently_failing_docs"][:10]:
        best_info = f"  best={d.get('best_cc', 0):.0%} ({d.get('best_strategy', 'none')})" if d["avg_cc"] > 0 else ""
        print(f"  {d['doc_id']:45s} CC={d['avg_cc']:.1%}  "
              f"n_evals={d['n_evaluations']}{best_info}")

    # 8. Recommendations
    recs = generate_recommendations(q_analysis, tier_analysis, cat_analysis, gt_gaps, strength)
    print(f"\n{'─' * 80}")
    print("8. RECOMMENDATIONS")
    print("─" * 80)
    for i, rec in enumerate(recs, 1):
        print(f"\n  [{rec['priority'].upper()}] {rec['category']}")
        print(f"  Finding: {rec['finding']}")
        if "affected_questions" in rec:
            print(f"  Affected: {', '.join(rec['affected_questions'])}")
        if "details" in rec:
            for d in rec["details"]:
                print(f"    - {d}")
        print(f"  Action: {rec['action']}")

    return {
        "question_analysis": q_analysis,
        "tier_analysis": tier_analysis,
        "category_analysis": cat_analysis,
        "ground_truth_gaps": gt_gaps,
        "document_failures": doc_failures,
        "strategy_strengths": strength,
        "recommendations": recs,
    }


if __name__ == "__main__":
    results = load_all_results()
    if not results:
        print("No results found. Run benchmarks first.")
    else:
        report = print_report(results)
        # Save report
        out = RESULTS_DIR / "round4_error_analysis.json"
        with open(out, "w") as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)
        print(f"\nSaved report to {out}")
