"""Run-to-run-stabilitetsmåling.

Kjører samme turnering N ganger med ulike seeds og måler om vinneren
er konsistent. Høy varians = lav confidence = forkast resultatet.

Brukes som Lag 1-metrikk i autoreason-målerammen.

Stabilitetsmetrikker:
- winner_mode_rate: hvor ofte den mest vanlige vinneren forekommer
  (1.0 = alle runs enige, 1/N = ingen enighet)
- set_jaccard_mean: snitt Jaccard-likhet mellom alle par av gold-doc-sett
  (1.0 = identiske sett, 0.0 = disjunkte)
- set_size_variance: varians i sett-størrelse på tvers av runs

Turneringer er deterministisk inputs men LLM-output er stokastisk;
variansen her er et direkte mål på "hvor mye tillit kan vi ha til
ett enkelt run".
"""

from __future__ import annotations

import statistics
from collections import Counter
from dataclasses import dataclass
from typing import Callable


@dataclass
class StabilityReport:
    n_runs: int
    winner_mode: frozenset[str]          # Mest vanlige gold-doc-sett
    winner_mode_count: int
    winner_mode_rate: float              # count / n_runs
    set_jaccard_mean: float
    set_sizes: list[int]
    set_size_mean: float
    set_size_stdev: float
    all_sets: list[frozenset[str]]

    def is_stable(self, mode_rate_threshold: float = 0.67,
                  jaccard_threshold: float = 0.8) -> bool:
        """Default: ≥2/3 runs enige eller ≥0.8 Jaccard-overlapp."""
        return (
            self.winner_mode_rate >= mode_rate_threshold
            or self.set_jaccard_mean >= jaccard_threshold
        )


def _jaccard(a: frozenset, b: frozenset) -> float:
    if not a and not b:
        return 1.0
    union = a | b
    if not union:
        return 1.0
    return len(a & b) / len(union)


def _mean_pairwise_jaccard(sets: list[frozenset]) -> float:
    if len(sets) < 2:
        return 1.0
    pairs = [
        _jaccard(sets[i], sets[j])
        for i in range(len(sets))
        for j in range(i + 1, len(sets))
    ]
    return statistics.mean(pairs)


def measure_stability(
    run_fn: Callable[[int], list[str]],
    n_runs: int = 3,
) -> StabilityReport:
    """Kjør `run_fn(seed)` N ganger og beregn stabilitet.

    `run_fn` mottar en seed og returnerer en liste med dokument-IDer
    (det «vinnende» gold-doc-settet for den runden).
    """
    all_sets: list[frozenset[str]] = []
    for seed in range(n_runs):
        result = run_fn(seed)
        all_sets.append(frozenset(result))

    counter = Counter(all_sets)
    mode_set, mode_count = counter.most_common(1)[0]
    sizes = [len(s) for s in all_sets]

    return StabilityReport(
        n_runs=n_runs,
        winner_mode=mode_set,
        winner_mode_count=mode_count,
        winner_mode_rate=mode_count / n_runs,
        set_jaccard_mean=_mean_pairwise_jaccard(all_sets),
        set_sizes=sizes,
        set_size_mean=statistics.mean(sizes) if sizes else 0.0,
        set_size_stdev=statistics.stdev(sizes) if len(sizes) > 1 else 0.0,
        all_sets=all_sets,
    )


def format_report(report: StabilityReport) -> str:
    """Menneskeleslig oppsummering."""
    lines = [
        f"Stabilitet over {report.n_runs} runs:",
        f"  Mode-rate:      {report.winner_mode_rate:.2f} "
        f"({report.winner_mode_count}/{report.n_runs} enige)",
        f"  Jaccard-mean:   {report.set_jaccard_mean:.3f}",
        f"  Set-size:       mean={report.set_size_mean:.1f} "
        f"stdev={report.set_size_stdev:.2f}",
        f"  Stabil:         {'JA' if report.is_stable() else 'NEI'}",
    ]
    return "\n".join(lines)
