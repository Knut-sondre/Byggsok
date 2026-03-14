#!/usr/bin/env python3
"""
Gold doc refresh: screening tool for benchmark maintenance.

For each benchmark case, identifies:
1. New candidates — docs in top-10 results but not in gold_docs
2. Missing gold — gold_docs that never appear in search results
3. Eckhoff sources in graph but not in results

Run after graph enrichment to find gold doc update candidates.

Usage:
    python scripts/refresh_gold_docs.py
    python scripts/refresh_gold_docs.py --case 0
    python scripts/refresh_gold_docs.py --summary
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


# Eckhoff source types of interest (non-KDD types that are often missing)
ECKHOFF_TYPES = {"court_ruling", "preparatory_work", "circular"}


def get_eckhoff_sources(hq: HypergraphQuery, section_ids: list[str]) -> list[dict]:
    """Find Eckhoff-level sources in the graph for given sections."""
    sources = []
    seen = set()
    for sec_id in section_ids:
        for edge in hq._edges_by_section.get(sec_id, []):
            doc_id = edge["document"]
            if doc_id in seen:
                continue
            seen.add(doc_id)
            node = hq.node(doc_id)
            if not node:
                continue
            doc_type = node.get("type", "")
            if doc_type in ECKHOFF_TYPES:
                sources.append({
                    "id": doc_id,
                    "type": doc_type,
                    "label": node.get("label", "")[:80],
                })
    return sources


def refresh_report(
    cases: list[dict],
    hq: HypergraphQuery,
    case_idx: int | None = None,
    summary_only: bool = False,
):
    """Run refresh analysis for benchmark cases."""
    if case_idx is not None:
        cases = [cases[case_idx]]
        start = case_idx
    else:
        start = 0

    total_new = 0
    total_missing = 0
    total_eckhoff_missing = 0
    cases_with_issues = 0

    print(f"\n{'=' * 90}")
    print(f"  GOLD DOC REFRESH REPORT: {len(cases)} cases")
    print(f"{'=' * 90}")

    for i, case in enumerate(cases):
        idx = start + i
        gold_ids = set(case["gold_docs"])

        if not case.get("sections") and not case.get("keywords"):
            if not summary_only:
                print(f"\n  Case {idx}: HOPPET OVER — ingen sections/keywords")
            continue

        # Run search
        results = hq.resolve_question_broad(
            case["sections"],
            case["themes"] or None,
            keywords=case["keywords"],
            limit=15,
            top_n_full_content=0,
        )

        result_ids = {r["id"].replace("_", "-") for r in results}
        gold_dedup = {g.replace("_", "-") for g in gold_ids}

        # 1. New candidates (in results but not gold)
        new_candidates = []
        for r in results[:10]:
            rid = r["id"].replace("_", "-")
            if rid not in gold_dedup:
                node = hq.node(r["id"])
                doc_type = node.get("type", "?") if node else "?"
                new_candidates.append({
                    "id": r["id"],
                    "type": doc_type,
                    "label": r.get("label", "")[:80],
                    "score": r.get("relevance_score", 0),
                    "rank": results.index(r) + 1,
                })

        # 2. Missing gold docs (gold but never found)
        missing_gold = []
        for gid in sorted(gold_ids):
            gid_norm = gid.replace("_", "-")
            if gid_norm not in result_ids:
                node = hq.node(gid) or hq.node(gid.replace("-", "_"))
                label = node.get("label", "")[:80] if node else "(not in graph)"
                doc_type = node.get("type", "?") if node else "?"
                missing_gold.append({
                    "id": gid,
                    "type": doc_type,
                    "label": label,
                })

        # 3. Eckhoff sources in graph but not in results
        eckhoff_in_graph = get_eckhoff_sources(hq, case["sections"])
        eckhoff_missing = [
            e for e in eckhoff_in_graph
            if e["id"].replace("_", "-") not in result_ids
        ]

        has_issues = bool(missing_gold or eckhoff_missing)
        if has_issues:
            cases_with_issues += 1

        total_new += len(new_candidates)
        total_missing += len(missing_gold)
        total_eckhoff_missing += len(eckhoff_missing)

        if summary_only:
            continue

        # Print report for this case
        sparse = case.get("sparse", False)
        sparse_tag = " [SPARSE]" if sparse else ""
        print(f"\n  {'─' * 86}")
        print(f"  Case {idx}: {case['question'][:70]}{sparse_tag}")
        print(f"  {case['description']}")
        print(f"  Gold: {len(gold_ids)} | Found: "
              f"{len(gold_dedup & result_ids)}/{len(gold_dedup)}")
        print(f"  {'─' * 86}")

        if missing_gold:
            print(f"\n  MANGLENDE GOLD DOCS ({len(missing_gold)}):")
            for d in missing_gold:
                print(f"    ! [{d['type']}] {d['id']}")
                print(f"      {d['label']}")

        if eckhoff_missing:
            print(f"\n  ECKHOFF-KILDER I GRAF MEN IKKE I RESULTATER ({len(eckhoff_missing)}):")
            for d in eckhoff_missing:
                print(f"    ~ [{d['type']}] {d['id']}")
                print(f"      {d['label']}")

        if new_candidates:
            print(f"\n  NYE KANDIDATER i topp-10 ({len(new_candidates)}):")
            for d in new_candidates[:5]:
                print(f"    ? [{d['type']}] {d['id']}  "
                      f"rank={d['rank']} score={d['score']}")
                print(f"      {d['label']}")

        if not missing_gold and not eckhoff_missing:
            print(f"  ✓ Ingen problemer funnet")

    # Summary
    print(f"\n{'=' * 90}")
    print(f"  OPPSUMMERING")
    print(f"{'=' * 90}")
    print(f"  Cases med issues:           {cases_with_issues}/{len(cases)}")
    print(f"  Manglende gold docs:        {total_missing}")
    print(f"  Eckhoff-kilder usynlige:    {total_eckhoff_missing}")
    print(f"  Nye kandidater i topp-10:   {total_new}")
    print(f"{'=' * 90}\n")


def main():
    parser = argparse.ArgumentParser(description="Gold doc refresh report")
    parser.add_argument("--case", type=int, default=None,
                        help="Kjør kun en spesifikk case (0-indeksert)")
    parser.add_argument("--summary", action="store_true",
                        help="Vis bare oppsummering, ikke per-case detaljer")
    args = parser.parse_args()

    hq = HypergraphQuery()
    refresh_report(ALL_CASES, hq, case_idx=args.case, summary_only=args.summary)


if __name__ == "__main__":
    main()
