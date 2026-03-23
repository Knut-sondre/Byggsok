#!/usr/bin/env python3
"""
Gold doc review tool — viser dokumentinnhold for manuell vurdering.

For hver case med issues:
1. Viser spørsmålet og beskrivelsen
2. Viser eksisterende gold docs med titler + eksistens-status
3. Viser topp-10 kandidater med titler, score, og text_snippet
4. Lar reviewer ta beslutning om add/keep/remove

Usage:
    python scripts/review_gold_docs.py                    # Alle cases med issues
    python scripts/review_gold_docs.py --case 0           # Én spesifikk case
    python scripts/review_gold_docs.py --range 0-9        # Cases 0-9
    python scripts/review_gold_docs.py --output review.md # Skriv til markdown-fil
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tests"))

from byggsok.hypergraph_query import HypergraphQuery
from test_broad_benchmark import ALL_CASES


def get_node_info(hq: HypergraphQuery, doc_id: str) -> dict:
    """Get node info, trying alternate ID forms."""
    node = hq.node(doc_id)
    if not node:
        node = hq.node(doc_id.replace("-", "_"))
    if not node:
        node = hq.node(doc_id.replace("_", "-"))
    if not node:
        return {"exists": False, "type": "?", "label": "(NOT IN GRAPH)", "snippet": ""}

    return {
        "exists": True,
        "type": node.get("type", "?"),
        "label": node.get("label", ""),
        "snippet": (node.get("text_snippet") or "")[:300],
    }


def review_case(hq: HypergraphQuery, case: dict, case_idx: int, out) -> dict:
    """Print review info for one case."""
    question = case.get("question", "")
    description = case.get("description", "")
    sections = case.get("sections", [])
    themes = case.get("themes", [])
    gold_ids = list(case.get("gold_docs", []))

    out.write(f"\n{'=' * 90}\n")
    out.write(f"## Case {case_idx}: {question}\n")
    out.write(f"**Beskrivelse:** {description}\n")
    out.write(f"**Seksjoner:** {', '.join(sections)}\n")
    out.write(f"**Temaer:** {', '.join(themes) if themes else '(ingen)'}\n\n")

    # Current gold docs
    out.write(f"### Nåværende gold docs ({len(gold_ids)}):\n\n")
    for gid in gold_ids:
        info = get_node_info(hq, gid)
        status = "OK" if info["exists"] else "MANGLER"
        out.write(f"  [{status}] `{gid}`\n")
        out.write(f"    Type: {info['type']} | {info['label']}\n")
        if info["snippet"]:
            out.write(f"    Snippet: {info['snippet'][:200]}\n")
        out.write(f"\n")

    # Run search
    results = []
    try:
        results = hq.resolve_question_broad(
            sections, themes or None,
            keywords=case.get("keywords", []),
            limit=15,
            top_n_full_content=5,
        )
    except Exception as e:
        out.write(f"  SEARCH ERROR: {e}\n")

    # Top-10 results with relevance info
    gold_norm = {gid.replace("_", "-") for gid in gold_ids}

    out.write(f"### Søkeresultater (topp 10):\n\n")
    for rank, r in enumerate(results[:10], 1):
        rid = r["id"]
        rid_norm = rid.replace("_", "-")
        is_gold = rid_norm in gold_norm
        score = r.get("relevance_score", 0)
        node = hq.node(rid)
        doc_type = node.get("type", "?") if node else "?"
        label = r.get("label", "")

        marker = "GOLD" if is_gold else "NEW "
        out.write(f"  {rank:2d}. [{marker}] score={score:3d} [{doc_type}] `{rid}`\n")
        out.write(f"      {label}\n")

        # Show snippet for non-gold docs (these are the candidates)
        if not is_gold:
            content = r.get("full_content") or r.get("text_snippet") or ""
            if content:
                # Show first 300 chars of content
                snippet = content[:300].replace("\n", " ").strip()
                out.write(f"      Innhold: {snippet}...\n")
        out.write(f"\n")

    # Missing gold docs
    result_ids_norm = {r["id"].replace("_", "-") for r in results}
    missing = [gid for gid in gold_ids
               if gid.replace("_", "-") not in result_ids_norm
               and get_node_info(hq, gid)["exists"]]
    dead = [gid for gid in gold_ids if not get_node_info(hq, gid)["exists"]]

    if dead:
        out.write(f"### Døde gold docs (fjern):\n")
        for gid in dead:
            out.write(f"  FJERN: `{gid}` — finnes ikke i grafen\n")
        out.write(f"\n")

    if missing:
        out.write(f"### Retrieval gaps ({len(missing)} gold docs søk ikke finner):\n")
        for gid in missing:
            info = get_node_info(hq, gid)
            out.write(f"  GAP: `{gid}` — {info['label']}\n")
        out.write(f"\n")

    out.write(f"### Vurdering:\n")
    out.write(f"  Fjern:  []\n")
    out.write(f"  Behold: [alle eksisterende som finnes i graf]\n")
    out.write(f"  Legg til: []\n\n")

    return {
        "dead": dead,
        "missing": missing,
        "n_gold": len(gold_ids),
        "n_results": len(results),
    }


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Review gold docs")
    parser.add_argument("--case", type=int, help="Review single case")
    parser.add_argument("--range", type=str, help="Review range (e.g. 0-9)")
    parser.add_argument("--output", "-o", type=str, help="Write to file instead of stdout")
    parser.add_argument("--issues-only", action="store_true", default=True,
                        help="Only show cases with issues (default)")
    parser.add_argument("--all", action="store_true", help="Show all cases")
    args = parser.parse_args()

    hq = HypergraphQuery()

    if args.case is not None:
        indices = [args.case]
    elif args.range:
        start, end = args.range.split("-")
        indices = list(range(int(start), int(end) + 1))
    else:
        indices = list(range(len(ALL_CASES)))

    out = open(args.output, "w") if args.output else sys.stdout

    out.write(f"# Gold Doc Review — {len(indices)} cases\n\n")

    stats = {"dead": 0, "gaps": 0, "reviewed": 0}

    for i in indices:
        if i >= len(ALL_CASES):
            continue
        case = ALL_CASES[i]
        result = review_case(hq, case, i, out)
        stats["dead"] += len(result["dead"])
        stats["gaps"] += len(result["missing"])
        stats["reviewed"] += 1

    out.write(f"\n{'=' * 90}\n")
    out.write(f"# Oppsummering\n")
    out.write(f"Cases reviewed: {stats['reviewed']}\n")
    out.write(f"Dead gold docs: {stats['dead']}\n")
    out.write(f"Retrieval gaps: {stats['gaps']}\n")

    if args.output:
        out.close()
        print(f"Review written to {args.output}")


if __name__ == "__main__":
    main()
