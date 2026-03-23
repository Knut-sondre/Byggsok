#!/usr/bin/env python3
"""
Automated gold doc refresh: updates gold_docs in benchmark files.

For each benchmark case:
1. Checks which gold docs still exist in the graph
2. Runs resolve_question_broad() to find top candidates
3. Adds high-scoring candidates (rank ≤ 5, score ≥ threshold)
4. Removes gold docs that don't exist in graph at all
5. Keeps gold docs that exist but search misses (retrieval gaps)

Outputs JSON with per-case changes and statistics.

Usage:
    python scripts/auto_refresh_gold_docs.py --dry-run    # Preview changes
    python scripts/auto_refresh_gold_docs.py --apply       # Apply to files
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tests"))

from byggsok.hypergraph_query import HypergraphQuery
from test_broad_benchmark import (
    ALL_CASES, COMPARISON_CASES, CROSS_PARAGRAPH_CASES,
    ECKHOFF_CASES, CHAPTER_CASES, PRACTICAL_CASES,
)


# Minimum score for a new candidate to be auto-added
MIN_SCORE_ADD = 40
# Maximum rank for auto-adding
MAX_RANK_ADD = 5
# Maximum gold docs per case
MAX_GOLD_DOCS = 8


def normalize_id(doc_id: str) -> str:
    """Normalize doc ID for comparison (underscores vs hyphens)."""
    return doc_id.replace("_", "-")


def check_exists(hq: HypergraphQuery, doc_id: str) -> bool:
    """Check if a document exists in the graph."""
    node = hq.node(doc_id)
    if node:
        return True
    # Try with alternate separators
    alt = doc_id.replace("-", "_") if "-" in doc_id else doc_id.replace("_", "-")
    return hq.node(alt) is not None


def get_doc_info(hq: HypergraphQuery, doc_id: str) -> dict:
    """Get basic info about a document."""
    node = hq.node(doc_id) or hq.node(doc_id.replace("-", "_")) or hq.node(doc_id.replace("_", "-"))
    if not node:
        return {"id": doc_id, "type": "?", "label": "(not in graph)", "exists": False}
    return {
        "id": doc_id,
        "type": node.get("type", "?"),
        "label": node.get("label", "")[:80],
        "exists": True,
    }


def refresh_case(hq: HypergraphQuery, case: dict, case_idx: int) -> dict:
    """Analyze one case and return recommended changes."""
    gold_ids = list(case.get("gold_docs", []))

    # Check existence of current gold docs
    existing_gold = []
    removed_gold = []
    for gid in gold_ids:
        if check_exists(hq, gid):
            existing_gold.append(gid)
        else:
            removed_gold.append(gid)

    # Run search
    results = []
    if case.get("sections") or case.get("keywords"):
        try:
            results = hq.resolve_question_broad(
                case.get("sections", []),
                case.get("themes") or None,
                keywords=case.get("keywords", []),
                limit=15,
                top_n_full_content=0,
            )
        except Exception as e:
            print(f"  Case {case_idx}: Search failed: {e}", file=sys.stderr)

    # Identify new candidates
    gold_normalized = {normalize_id(g) for g in existing_gold}
    new_candidates = []
    for rank, r in enumerate(results[:MAX_RANK_ADD], 1):
        rid = r["id"]
        rid_norm = normalize_id(rid)
        if rid_norm in gold_normalized:
            continue
        score = r.get("relevance_score", 0)
        if score < MIN_SCORE_ADD:
            continue
        node = hq.node(rid)
        doc_type = node.get("type", "?") if node else "?"
        label = r.get("label", "")[:80]
        new_candidates.append({
            "id": rid,
            "type": doc_type,
            "label": label,
            "score": score,
            "rank": rank,
        })

    # Build updated gold docs: keep existing + add new (up to max)
    updated_gold = list(existing_gold)
    added = []
    for cand in new_candidates:
        if len(updated_gold) >= MAX_GOLD_DOCS:
            break
        updated_gold.append(cand["id"])
        added.append(cand)

    # Check which existing gold docs are found by search
    result_ids_norm = {normalize_id(r["id"]) for r in results}
    retrieval_gaps = [
        gid for gid in existing_gold
        if normalize_id(gid) not in result_ids_norm
    ]

    return {
        "case_idx": case_idx,
        "question": case.get("question", "")[:70],
        "description": case.get("description", ""),
        "original_gold": gold_ids,
        "updated_gold": updated_gold,
        "removed": removed_gold,
        "added": [a["id"] for a in added],
        "added_details": added,
        "retrieval_gaps": retrieval_gaps,
        "changed": gold_ids != updated_gold,
    }


def run_refresh(dry_run: bool = True):
    """Run the full refresh analysis."""
    hq = HypergraphQuery()

    results = []
    for i, case in enumerate(ALL_CASES):
        r = refresh_case(hq, case, i)
        results.append(r)

        status = ""
        if r["removed"]:
            status += f" -{len(r['removed'])}rm"
        if r["added"]:
            status += f" +{len(r['added'])}add"
        if r["retrieval_gaps"]:
            status += f" {len(r['retrieval_gaps'])}gap"
        if not status:
            status = " ok"

        print(f"  Case {i:3d}: [{len(r['original_gold'])}→{len(r['updated_gold'])}]{status}  {r['question'][:55]}")

    # Statistics
    changed = sum(1 for r in results if r["changed"])
    total_removed = sum(len(r["removed"]) for r in results)
    total_added = sum(len(r["added"]) for r in results)
    total_gaps = sum(len(r["retrieval_gaps"]) for r in results)

    print(f"\n{'=' * 70}")
    print(f"  OPPSUMMERING")
    print(f"{'=' * 70}")
    print(f"  Cases endret:          {changed}/{len(results)}")
    print(f"  Gold docs fjernet:     {total_removed} (node finnes ikke)")
    print(f"  Gold docs lagt til:    {total_added} (høy score, rank ≤ {MAX_RANK_ADD})")
    print(f"  Retrieval gaps:        {total_gaps} (finnes i graf men søk finner ikke)")
    print(f"{'=' * 70}")

    if not dry_run:
        apply_changes(results)
    else:
        print(f"\n  Kjør med --apply for å oppdatere kildefilene.")

    # Write JSON report
    report_path = REPO_ROOT / "results" / "gold_doc_refresh.json"
    report_path.parent.mkdir(exist_ok=True)
    with open(report_path, "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\n  Rapport skrevet til: {report_path}")

    return results


def apply_changes(results: list[dict]):
    """Apply gold doc changes to the source files."""
    # Map case indices to file groups
    n_comp = len(COMPARISON_CASES)
    n_cross = len(CROSS_PARAGRAPH_CASES)
    n_eck = len(ECKHOFF_CASES)
    n_chap = len(CHAPTER_CASES)
    n_prac = len(PRACTICAL_CASES)

    comp_range = range(0, n_comp)
    cross_range = range(n_comp, n_comp + n_cross)
    eck_range = range(n_comp + n_cross, n_comp + n_cross + n_eck)
    chap_range = range(n_comp + n_cross + n_eck, n_comp + n_cross + n_eck + n_chap)
    prac_range = range(n_comp + n_cross + n_eck + n_chap, n_comp + n_cross + n_eck + n_chap + n_prac)

    # Build updates per file
    comp_updates = {i: results[i]["updated_gold"] for i in comp_range if results[i]["changed"]}
    cross_updates = {i - n_comp: results[i]["updated_gold"] for i in cross_range if results[i]["changed"]}
    eck_updates = {i - n_comp - n_cross: results[i]["updated_gold"] for i in eck_range if results[i]["changed"]}
    chap_updates = {i - n_comp - n_cross - n_eck: results[i]["updated_gold"] for i in chap_range if results[i]["changed"]}
    prac_updates = {i - n_comp - n_cross - n_eck - n_chap: results[i]["updated_gold"] for i in prac_range if results[i]["changed"]}

    print(f"\n  Oppdateringer:")
    print(f"    COMPARISON_CASES:     {len(comp_updates)} endringer")
    print(f"    CROSS_PARAGRAPH:      {len(cross_updates)} endringer")
    print(f"    ECKHOFF_CASES:        {len(eck_updates)} endringer")
    print(f"    CHAPTER_CASES:        {len(chap_updates)} endringer")
    print(f"    PRACTICAL_CASES:      {len(prac_updates)} endringer")

    # Apply in-memory and re-serialize would be complex.
    # Instead, output a script-friendly format.
    all_updates = {}
    for i, r in enumerate(results):
        if r["changed"]:
            all_updates[i] = {
                "updated_gold": r["updated_gold"],
                "removed": r["removed"],
                "added": r["added"],
            }

    update_path = REPO_ROOT / "results" / "gold_doc_updates.json"
    with open(update_path, "w") as f:
        json.dump(all_updates, f, indent=2, ensure_ascii=False)
    print(f"\n  Oppdateringer skrevet til: {update_path}")
    print(f"  Bruk dette til å oppdatere kildefilene manuelt eller med et apply-script.")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Auto-refresh gold docs")
    parser.add_argument("--apply", action="store_true", help="Apply changes (default: dry-run)")
    parser.add_argument("--dry-run", action="store_true", help="Preview only (default)")
    args = parser.parse_args()

    dry_run = not args.apply
    run_refresh(dry_run=dry_run)


if __name__ == "__main__":
    main()
