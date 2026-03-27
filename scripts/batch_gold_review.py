#!/usr/bin/env python3
"""
Batch gold doc review — identifiserer actionable endringer.

For hver case: kjør søk, sammenlign med gold docs, og rapport:
- NEW kandidater i topp-10 med høy score
- GOLD docs som ikke finnes i søkeresultatene (gaps)
- DEAD gold docs (finnes ikke i graf)

Output: kompakt rapport med bare cases som har forbedringsmuligheter.
"""

from __future__ import annotations
import sys
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tests"))

from byggsok.hypergraph_query import HypergraphQuery
from test_broad_benchmark import ALL_CASES


def analyze_case(hq: HypergraphQuery, case: dict, case_idx: int) -> dict | None:
    """Analyze one case and return actionable info, or None if no changes needed."""
    sections = case.get("sections", [])
    themes = case.get("themes", [])
    gold_ids = list(case.get("gold_docs", []))
    gold_norm = {gid.replace("_", "-") for gid in gold_ids}

    # Check for dead gold docs
    dead = []
    for gid in gold_ids:
        node = hq.node(gid) or hq.node(gid.replace("-", "_")) or hq.node(gid.replace("_", "-"))
        if not node:
            dead.append(gid)

    # Run search
    try:
        results = hq.resolve_question_broad(
            sections, themes or None,
            keywords=case.get("keywords", []),
            limit=15,
            top_n_full_content=5,
        )
    except Exception as e:
        return {"case_idx": case_idx, "error": str(e)}

    result_ids_norm = {r["id"].replace("_", "-") for r in results}

    # Find gold docs not in results (gaps)
    gaps = []
    for gid in gold_ids:
        if gid not in dead and gid.replace("_", "-") not in result_ids_norm:
            node = hq.node(gid) or hq.node(gid.replace("-", "_"))
            label = node.get("label", "") if node else ""
            gaps.append({"id": gid, "label": label[:100]})

    # Find NEW candidates in top-10
    new_candidates = []
    for rank, r in enumerate(results[:10], 1):
        rid = r["id"]
        rid_norm = rid.replace("_", "-")
        if rid_norm not in gold_norm:
            node = hq.node(rid)
            doc_type = node.get("type", "?") if node else "?"
            score = r.get("relevance_score", 0)
            label = r.get("label", "")[:120]
            # Get short content summary
            content = r.get("full_content") or r.get("text_snippet") or ""
            snippet = content[:200].replace("\n", " ").strip() if content else ""
            new_candidates.append({
                "rank": rank,
                "id": rid,
                "score": score,
                "type": doc_type,
                "label": label,
                "snippet": snippet,
            })

    # Gold docs that ARE found, with their rank
    gold_found = []
    for rank, r in enumerate(results[:15], 1):
        rid_norm = r["id"].replace("_", "-")
        if rid_norm in gold_norm:
            gold_found.append({
                "id": r["id"],
                "rank": rank,
                "score": r.get("relevance_score", 0),
            })

    if not dead and not new_candidates:
        return None  # No actionable changes

    return {
        "case_idx": case_idx,
        "question": case.get("question", "")[:80],
        "description": case.get("description", "")[:60],
        "sections": sections,
        "n_gold": len(gold_ids),
        "dead": dead,
        "gaps": gaps,
        "gold_found": gold_found,
        "new_candidates": new_candidates,
    }


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--range", type=str, help="Case range (e.g. 0-12)")
    parser.add_argument("--case", type=int, help="Single case")
    args = parser.parse_args()

    hq = HypergraphQuery()

    if args.case is not None:
        indices = [args.case]
    elif args.range:
        start, end = args.range.split("-")
        indices = list(range(int(start), int(end) + 1))
    else:
        indices = list(range(len(ALL_CASES)))

    actionable = []
    for i in indices:
        if i >= len(ALL_CASES):
            continue
        result = analyze_case(hq, ALL_CASES[i], i)
        if result:
            actionable.append(result)
        # Progress indicator
        print(f"  Case {i:3d}/{indices[-1]}: {'ACTION' if result else 'ok'}", file=sys.stderr)

    # Print compact report
    print(f"\n{'='*80}")
    print(f"GOLD DOC REVIEW: {len(actionable)} cases med forbedringsmuligheter av {len(indices)} analysert")
    print(f"{'='*80}\n")

    for a in actionable:
        if "error" in a:
            print(f"### Case {a['case_idx']}: ERROR — {a['error']}")
            continue

        idx = a["case_idx"]
        print(f"### Case {idx}: {a['question']}")
        print(f"    {a['description']} | Seksjoner: {', '.join(a['sections'])} | Gold: {a['n_gold']}")

        if a["dead"]:
            for d in a["dead"]:
                print(f"    DEAD: {d}")

        if a["gold_found"]:
            found_str = ", ".join(f"#{g['rank']}(s={g['score']})" for g in a["gold_found"])
            print(f"    FOUND gold: {found_str}")

        if a["gaps"]:
            for g in a["gaps"]:
                print(f"    GAP: {g['id']} — {g['label']}")

        if a["new_candidates"]:
            print(f"    NEW candidates:")
            for c in a["new_candidates"]:
                print(f"      #{c['rank']} [s={c['score']:3d}] [{c['type']}] {c['id']}")
                print(f"         {c['label']}")
                if c['snippet']:
                    print(f"         > {c['snippet'][:150]}...")
        print()


if __name__ == "__main__":
    main()
