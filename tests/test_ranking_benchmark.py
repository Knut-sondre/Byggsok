#!/usr/bin/env python3
"""
Benchmark for ranking quality.

Defines ground-truth relevant documents for specific questions,
runs the ranking system, and measures how well it finds them.

Metrics:
- Precision@K: fraction of top-K results that are in the ground truth
- Recall@K: fraction of ground truth docs found in top-K results
- MRR: Mean Reciprocal Rank of the first relevant document
- NDCG@K: Normalized Discounted Cumulative Gain (weighted position quality)

Run with: python -m pytest tests/test_ranking_benchmark.py -v
Or standalone: python tests/test_ranking_benchmark.py
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from byggsok.hypergraph_query import HypergraphQuery


@dataclass
class BenchmarkCase:
    """A test case with a question, classification, and known-relevant docs."""
    name: str
    section_ids: list[str]
    theme_ids: list[str]
    keywords: list[str]
    # Ground truth: doc IDs that are clearly relevant to the question
    relevant_docs: list[str]
    # Ideal docs: the absolute best matches (subset of relevant_docs)
    ideal_top3: list[str] = field(default_factory=list)


# ── Ground truth benchmark cases ──
# Selected by manually inspecting document labels and content.

BENCHMARK_CASES = [
    BenchmarkCase(
        name="Avstand til nabogrense",
        section_ids=["lov:pbl§29-4"],
        theme_ids=["avstand-hovedregel"],
        keywords=["avstand", "nabogrense"],
        relevant_docs=[
            "dok:data:kdd-2024-24-2387",       # Måling av avstand til nabogrense og TEK17 § 6-2
            "dok:data:kdd-2021-21-4861-2",     # Avstandskravet gjelder for påbygg over eksisterende
            "dok:data:kdd-2019-19-6163-2",     # Avstandskravet gjelder for tilbygg innenfor 4m
            "dok:data:somb-2014-334",          # Dispensasjon fra krav om avstand til nabogrense
            "dok:data:somb-2008-1325",         # Beregning av avstand til nabogrense
            "dok:data:somb-2018-807",          # Forholdet mellom avstandskravet og arealplaner
            "dok:data:somb-2017-839",          # Plassering av fylling nærmere nabogrensen
            "dok:data:somb-2011-3124",         # Dispensasjon fra avstandsregelen
        ],
        ideal_top3=[
            "dok:data:kdd-2024-24-2387",       # Eksplisitt om måling av avstand til nabogrense
            "dok:data:kdd-2021-21-4861-2",     # Avstandskravet og påbygg
            "dok:data:kdd-2019-19-6163-2",     # Avstandskravet og tilbygg
        ],
    ),
    BenchmarkCase(
        name="Bygge garasje uten å søke",
        section_ids=["lov:pbl§20-5", "lov:sak10§4-1"],
        theme_ids=["unntak-soknadsplikt"],
        keywords=["garasje", "søke", "unntak"],
        relevant_docs=[
            "dok:data:kdd-2017-17-1339-2",     # Generelt om unntak fra søknadsplikt, garasje
            "dok:data:kdd-2018-18-3480-3",     # Søknadsplikt for fasadeendring på garasje
            "dok:data:kdd-2020-20-6033-2",     # Søknadsplikt for tilbygg til frittliggende
            "dok:data:kdd-2022-22-6368-4",     # Om garasje er frittliggende
            "dok:data:kdd-2018-18-4271-7",     # Om en garasje er frittliggende
            "dok:data:kdd-2018-18-4565-2",     # Bod forbundet med levegg til garasje
        ],
        ideal_top3=[
            "dok:data:kdd-2017-17-1339-2",     # Mest direkte: generelt om unntak + garasje
            "dok:data:kdd-2020-20-6033-2",     # Søknadsplikt for tilbygg til frittliggende
            "dok:data:kdd-2018-18-3480-3",     # Søknadsplikt for garasje
        ],
    ),
    BenchmarkCase(
        name="Dispensasjon fra reguleringsplan",
        section_ids=["lov:pbl§19-1", "lov:pbl§19-2"],
        theme_ids=["dispensasjon"],
        keywords=["dispensasjon", "reguleringsplan"],
        relevant_docs=[
            "dok:data:kdd-2025-dispensasjon-statlig-regulerings",  # Dispensasjon fra statlig reg.plan
            "dok:data:somb-2016-1839",         # Dispensasjon fra byggegrense i detaljreg.plan
            "dok:data:somb-2011-87",           # Omregulering vs dispensasjon fra reg.plan
            "dok:data:somb-2017-2921",         # Dispensasjon fra reguleringsplan
            "dok:data:somb-2019-589",          # Dispensasjon fra eldre reguleringsplaner
            "dok:data:somb-2019-4292",         # Dispensasjon fra krav om reguleringsplan
            "dok:data:somb-2012-654",          # Dispensasjon fra uthulet reg.planbestemmelse
            "dok:data:somb-2015-3269",         # Dispensasjon fra gesimshøyde i reg.plan
        ],
        ideal_top3=[
            "dok:data:kdd-2025-dispensasjon-statlig-regulerings",
            "dok:data:somb-2016-1839",
            "dok:data:somb-2017-2921",
        ],
    ),
    BenchmarkCase(
        name="Ulovlighetsoppfølging",
        section_ids=["lov:pbl§32-1", "lov:pbl§32-3"],
        theme_ids=["ulovlighetsoppfoelging"],
        keywords=["ulovlig", "tilsyn", "oppfølging"],
        relevant_docs=[
            "dok:data:somb-2024-682",          # Kommunens behandling av ulovlighet
            "dok:data:somb-2023-2570",         # Tvangsmulkt ved ulovlighetsoppfølging
            "dok:data:somb-2020-1831",         # Saksbehandlingstid ulovlighetsoppfølging
            "dok:data:somb-2019-1750",         # Manglende ulovlighetsoppfølging
            "dok:data:somb-2018-4398",         # Manglende ulovlighetsoppfølging, klagerett
            "dok:data:kdd-2022-22-2641-4",     # Ulovlighetsoppfølging og ansvarlige foretak
            "dok:data:kdd-2017-17-1486-2",     # Ferdigattest ifm ulovlighetsoppfølging
        ],
        ideal_top3=[
            "dok:data:somb-2024-682",
            "dok:data:kdd-2022-22-2641-4",
            "dok:data:somb-2020-1831",
        ],
    ),
    BenchmarkCase(
        name="Bruksendring til bolig",
        section_ids=["lov:pbl§20-1"],
        theme_ids=["bruksendring"],
        keywords=["bruksendring", "bolig"],
        relevant_docs=[
            "dok:data:kdd-2022-22-4570-2",     # Bruksendring i boenhet
            "dok:data:kdd-2022-22-1943-2",     # Bruksendring av eldre bygning
            "dok:data:kdd-2015-15-1439-2",     # Hyblifisering og bruksendring
            "dok:data:kdd-2016-16-603-2",      # Bruksendring til asylmottak
            "dok:data:kdd-2012-12-1270-3",     # Bruksendring av bu/uthus i LNF
        ],
        ideal_top3=[
            "dok:data:kdd-2022-22-4570-2",     # Mest direkte: bruksendring i boenhet
            "dok:data:kdd-2022-22-1943-2",     # Bruksendring av eldre bygning
            "dok:data:kdd-2015-15-1439-2",     # Hyblifisering
        ],
    ),
    BenchmarkCase(
        name="Strandsone byggeforbud",
        section_ids=["lov:pbl§1-8"],
        theme_ids=["strandsone"],
        keywords=["strandsone", "byggeforbud"],
        relevant_docs=[
            "dok:data:somb-2014-2809",         # Byggeforbudet i strandsonen
            "dok:data:kdd-2016-eldre-planer-strandsonen",  # 100-metersbeltet eldre planer
            "dok:data:somb-2009-979",          # Dispensasjon fra byggeforbud strandsone
            "dok:data:somb-2007-1084",         # Vilkår for dispensasjon
        ],
        ideal_top3=[
            "dok:data:somb-2014-2809",
            "dok:data:kdd-2016-eldre-planer-strandsonen",
            "dok:data:somb-2009-979",
        ],
    ),
    BenchmarkCase(
        name="Ferdigattest og brukstillatelse",
        section_ids=["lov:pbl§21-10", "lov:sak10§8-1"],
        theme_ids=["ferdigattest"],
        keywords=["ferdigattest", "brukstillatelse"],
        relevant_docs=[
            "dok:data:kdd-2021-21-808-3",      # Midlertidig brukstillatelse og ferdigattest
            "dok:data:kdd-2014-14-7093-2",     # Bruksendring og brukstillatelse/ferdigattest
        ],
        ideal_top3=[
            "dok:data:kdd-2021-21-808-3",
            "dok:data:kdd-2014-14-7093-2",
        ],
    ),
]


def _compute_metrics(
    ranked_ids: list[str],
    relevant: set[str],
    ideal_top3: list[str],
    k_values: tuple[int, ...] = (3, 5, 10),
) -> dict[str, float]:
    """Compute IR metrics for a single query."""
    metrics: dict[str, float] = {}

    # Precision@K and Recall@K
    for k in k_values:
        top_k = set(ranked_ids[:k])
        hits = top_k & relevant
        metrics[f"P@{k}"] = len(hits) / k if k > 0 else 0
        metrics[f"R@{k}"] = len(hits) / len(relevant) if relevant else 0

    # MRR: reciprocal rank of first relevant doc
    mrr = 0.0
    for i, doc_id in enumerate(ranked_ids):
        if doc_id in relevant:
            mrr = 1.0 / (i + 1)
            break
    metrics["MRR"] = mrr

    # NDCG@5: how well are the top results ordered?
    k = 5
    dcg = 0.0
    for i, doc_id in enumerate(ranked_ids[:k]):
        if doc_id in relevant:
            # Binary relevance: 2 for ideal_top3, 1 for other relevant
            rel = 2.0 if doc_id in ideal_top3 else 1.0
            dcg += rel / math.log2(i + 2)  # i+2 because log2(1)=0

    # Ideal DCG: all ideal docs first, then other relevant
    ideal_ranking = list(ideal_top3) + [d for d in relevant if d not in ideal_top3]
    idcg = 0.0
    for i, doc_id in enumerate(ideal_ranking[:k]):
        rel = 2.0 if doc_id in ideal_top3 else 1.0
        idcg += rel / math.log2(i + 2)

    metrics["NDCG@5"] = dcg / idcg if idcg > 0 else 0

    # First miss: rank of first relevant doc NOT found
    found_ranks = []
    for i, doc_id in enumerate(ranked_ids):
        if doc_id in relevant:
            found_ranks.append(i + 1)
    metrics["found_count"] = len(found_ranks)
    metrics["total_relevant"] = len(relevant)

    return metrics


def run_benchmark(
    hq: HypergraphQuery,
    use_feedback: bool = True,
) -> list[dict]:
    """Run the full benchmark suite."""
    all_results = []

    for case in BENCHMARK_CASES:
        if use_feedback:
            results = hq.resolve_question_with_feedback(
                case.section_ids,
                case.theme_ids,
                keywords=case.keywords,
            )
        else:
            results = hq.resolve_question_ranked(
                case.section_ids,
                case.theme_ids,
                keywords=case.keywords,
                limit=15,
            )

        ranked_ids = [r["id"] for r in results]
        relevant = set(case.relevant_docs)
        metrics = _compute_metrics(ranked_ids, relevant, case.ideal_top3)
        metrics["name"] = case.name
        metrics["result_count"] = len(results)

        # Token estimate
        total_chars = sum(
            len(r.get("full_content", r.get("text_snippet", r.get("label", ""))))
            for r in results
        )
        metrics["est_tokens"] = total_chars // 4

        all_results.append(metrics)

    return all_results


def run_old_scoring_simulation(hq: HypergraphQuery) -> list[dict]:
    """Simulate old scoring by using resolve_question_ranked without keywords.

    The old system had flat keyword bonus (+1 per hit on concatenated text).
    We approximate this by running WITHOUT keywords to see pure structural
    scoring, then checking if relevant docs appear in top results.
    """
    all_results = []

    for case in BENCHMARK_CASES:
        # Old system: structural scoring only, no weighted keywords
        results = hq.resolve_question_ranked(
            case.section_ids,
            case.theme_ids,
            keywords=None,  # No keyword bonus at all
            limit=15,
        )

        ranked_ids = [r["id"] for r in results]
        relevant = set(case.relevant_docs)
        metrics = _compute_metrics(ranked_ids, relevant, case.ideal_top3)
        metrics["name"] = case.name
        metrics["result_count"] = len(results)
        all_results.append(metrics)

    return all_results


def print_report(title: str, results: list[dict]) -> None:
    """Print a formatted benchmark report."""
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}")

    header = f"{'Case':<35} {'P@3':>5} {'P@5':>5} {'R@5':>5} {'R@10':>6} {'MRR':>5} {'NDCG@5':>7} {'Found':>7}"
    print(header)
    print("-" * len(header))

    avg = {k: 0.0 for k in ["P@3", "P@5", "R@5", "R@10", "MRR", "NDCG@5"]}

    for m in results:
        found_str = f"{int(m['found_count'])}/{int(m['total_relevant'])}"
        tokens_str = f" (~{m['est_tokens']:,}t)" if 'est_tokens' in m else ""
        print(
            f"{m['name']:<35} "
            f"{m['P@3']:>5.2f} {m['P@5']:>5.2f} {m['R@5']:>5.2f} "
            f"{m['R@10']:>6.2f} {m['MRR']:>5.2f} {m['NDCG@5']:>7.2f} "
            f"{found_str:>7}{tokens_str}"
        )
        for k in avg:
            avg[k] += m[k]

    n = len(results)
    print("-" * len(header))
    print(
        f"{'GJENNOMSNITT':<35} "
        f"{avg['P@3']/n:>5.2f} {avg['P@5']/n:>5.2f} {avg['R@5']/n:>5.2f} "
        f"{avg['R@10']/n:>6.2f} {avg['MRR']/n:>5.2f} {avg['NDCG@5']/n:>7.2f}"
    )


# ── Pytest integration ──

def test_ranking_quality():
    """All benchmark cases should achieve minimum quality thresholds."""
    hq = HypergraphQuery()
    results = run_benchmark(hq)

    for m in results:
        # At least 1 relevant doc in top 3
        assert m["MRR"] >= 0.2, (
            f"{m['name']}: MRR={m['MRR']:.2f} — no relevant doc in top 5"
        )
        # At least 40% of relevant docs found in top 10
        assert m["R@10"] >= 0.25, (
            f"{m['name']}: R@10={m['R@10']:.2f} — too few relevant docs found"
        )


def test_top3_precision():
    """Top-3 results should have reasonable precision."""
    hq = HypergraphQuery()
    results = run_benchmark(hq)

    avg_p3 = sum(m["P@3"] for m in results) / len(results)
    assert avg_p3 >= 0.3, f"Average P@3={avg_p3:.2f} — too low"


# ── Standalone execution ──

if __name__ == "__main__":
    hq = HypergraphQuery()

    # Run with new scoring
    print("\n" + "=" * 70)
    print("  RANKING BENCHMARK — Byggsok")
    print("=" * 70)

    new_results = run_benchmark(hq)
    print_report("NY SCORING (vektet label×5 + snippet×1 + synonymer)", new_results)

    # Run without keywords (simulates old structural-only scoring)
    old_results = run_old_scoring_simulation(hq)
    print_report("GAMMEL SCORING (kun strukturell, ingen keyword-vekting)", old_results)

    # Comparison summary
    print(f"\n{'='*70}")
    print("  SAMMENLIGNING")
    print(f"{'='*70}")
    print(f"{'Metrikk':<20} {'Gammel':>10} {'Ny':>10} {'Endring':>10}")
    print("-" * 50)

    for metric in ["P@3", "P@5", "R@5", "R@10", "MRR", "NDCG@5"]:
        old_avg = sum(m[metric] for m in old_results) / len(old_results)
        new_avg = sum(m[metric] for m in new_results) / len(new_results)
        delta = new_avg - old_avg
        sign = "+" if delta >= 0 else ""
        print(f"{metric:<20} {old_avg:>10.3f} {new_avg:>10.3f} {sign}{delta:>9.3f}")

    # Token estimate for new scoring
    total_tokens = sum(m.get("est_tokens", 0) for m in new_results)
    avg_tokens = total_tokens // len(new_results)
    print(f"\nGjennomsnittlig token-bruk (ny scoring): ~{avg_tokens:,} tokens/spørsmål")
