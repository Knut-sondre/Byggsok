#!/usr/bin/env python3
"""
Deep gold doc review — runs MULTIPLE search strategies per case to find
documents that the standard resolve_question_broad() might miss.

Strategies:
1. Standard resolve_question_broad() (baseline)
2. Direct text search with alternative keyword combinations
3. Graph traversal: all docs linked to each classified section
4. Per-section search: search each section individually
5. Source type gap analysis: check which Eckhoff source types are missing

Output: candidates ranked by how many strategies found them,
        filtered to only show docs NOT already in gold_docs.
"""

from __future__ import annotations
import sys
import re
import json
from pathlib import Path
from collections import defaultdict

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tests"))

from byggsok.hypergraph_query import HypergraphQuery, _expand_keywords
from test_broad_benchmark import ALL_CASES


# Source types in Eckhoff order
ECKHOFF_TYPES = [
    "law_text", "regulation_text", "preparatory_work",
    "preparatory_work_compiled", "court_ruling", "document",
    "circular", "guidance",
]


def get_section_docs(hq: HypergraphQuery, section_id: str) -> list[str]:
    """Get all document IDs linked to a section via paragraph index."""
    return list(hq._paragraph_index.get(section_id, []))


def text_search_docs(hq: HypergraphQuery, keywords: list[str], max_results: int = 30) -> list[dict]:
    """Run text search with individual keywords and combinations."""
    all_results = {}

    # Search each keyword individually
    for kw in keywords:
        try:
            results = hq.search(text=kw)
            for r in results[:max_results]:
                rid = r["id"]
                if rid not in all_results:
                    all_results[rid] = {"id": rid, "matched_kw": set()}
                all_results[rid]["matched_kw"].add(kw)
        except Exception:
            pass

    # Search pairs of keywords
    for i in range(len(keywords)):
        for j in range(i + 1, len(keywords)):
            combo = f"{keywords[i]} {keywords[j]}"
            try:
                # Simple combined text search - find docs matching both
                r1 = {r["id"] for r in hq.search(text=keywords[i])}
                r2 = {r["id"] for r in hq.search(text=keywords[j])}
                both = r1 & r2
                for rid in both:
                    if rid not in all_results:
                        all_results[rid] = {"id": rid, "matched_kw": set()}
                    all_results[rid]["matched_kw"].add(keywords[i])
                    all_results[rid]["matched_kw"].add(keywords[j])
            except Exception:
                pass

    return list(all_results.values())


def analyze_case_deep(hq: HypergraphQuery, case: dict, case_idx: int) -> dict:
    """Deep analysis of one case using multiple search strategies."""
    sections = case.get("sections", [])
    themes = case.get("themes", [])
    keywords = case.get("keywords", [])
    gold_ids = list(case.get("gold_docs", []))
    gold_norm = {gid.replace("_", "-") for gid in gold_ids}

    # Track candidates: doc_id -> {strategies, score, type, label, ...}
    candidates = defaultdict(lambda: {
        "strategies": set(),
        "strategy_details": {},
        "type": "?",
        "label": "",
        "sections_linked": set(),
    })

    # ── Strategy 1: Standard broad search ──
    try:
        broad_results = hq.resolve_question_broad(
            sections, themes or None,
            keywords=keywords, limit=20,
            top_n_full_content=10,
        )
        for rank, r in enumerate(broad_results, 1):
            rid = r["id"]
            c = candidates[rid]
            c["strategies"].add("broad")
            c["strategy_details"]["broad"] = {"rank": rank, "score": r.get("relevance_score", 0)}
            c["label"] = r.get("label", "")
            node = hq.node(rid)
            if node:
                c["type"] = node.get("type", "?")
            c["content_snippet"] = (r.get("full_content") or r.get("text_snippet") or "")[:300]
    except Exception as e:
        broad_results = []

    # ── Strategy 2: Extended keyword text search ──
    expanded_kw = _expand_keywords(keywords) if keywords else []
    # Also add section numbers as search terms
    section_nums = []
    for s in sections:
        m = re.search(r'§\s*(\d+[-–]\d+(?:-[a-z])?)', s)
        if m:
            section_nums.append("§ " + m.group(1))
            section_nums.append(m.group(1))

    all_search_kw = list(set(expanded_kw + section_nums))
    text_results = text_search_docs(hq, all_search_kw)
    for tr in text_results:
        rid = tr["id"]
        n_kw = len(tr["matched_kw"])
        if n_kw >= 2:  # At least 2 keyword matches
            c = candidates[rid]
            c["strategies"].add("text_search")
            c["strategy_details"]["text_search"] = {
                "matched_keywords": list(tr["matched_kw"]),
                "n_keywords": n_kw,
            }
            if not c["label"]:
                node = hq.node(rid)
                if node:
                    c["label"] = node.get("label", "")
                    c["type"] = node.get("type", "?")

    # ── Strategy 3: Direct graph traversal per section ──
    for sec_id in sections:
        doc_ids = get_section_docs(hq, sec_id)
        # Also try normalized versions
        alt_id = sec_id.replace("-", "_")
        doc_ids += get_section_docs(hq, alt_id)

        for did in set(doc_ids):
            c = candidates[did]
            c["strategies"].add("graph_direct")
            c["sections_linked"].add(sec_id)
            if "graph_direct" not in c["strategy_details"]:
                c["strategy_details"]["graph_direct"] = {"sections": []}
            c["strategy_details"]["graph_direct"]["sections"].append(sec_id)
            if not c["label"]:
                node = hq.node(did)
                if node:
                    c["label"] = node.get("label", "")
                    c["type"] = node.get("type", "?")

    # ── Strategy 4: Search for all source types connected to sections ──
    # Look specifically for underrepresented Eckhoff types
    for sec_id in sections:
        edges = hq._edges_by_section.get(sec_id, [])
        for edge in edges:
            did = edge.get("document", "")
            node = hq.node(did)
            if node:
                ntype = node.get("type", "")
                c = candidates[did]
                c["strategies"].add("eckhoff_scan")
                c["type"] = ntype
                c["label"] = node.get("label", "")
                c["strategy_details"]["eckhoff_scan"] = {"type": ntype}

    # ── Strategy 5: Check for forarbeider/rettspraksis/rundskriv linked to sections ──
    valuable_types = {"court_ruling", "preparatory_work", "preparatory_work_compiled", "circular"}
    for ntype in valuable_types:
        for node in hq._nodes_by_type.get(ntype, []):
            node_id = node["id"]
            node_edge = hq._edges_by_doc.get(node_id, {})
            node_sections = set()
            for s in node_edge.get("sections", []):
                sid = s["id"] if isinstance(s, dict) else s
                node_sections.add(sid)

            # Check overlap with case sections
            overlap = node_sections & set(sections)
            if overlap:
                c = candidates[node_id]
                c["strategies"].add("eckhoff_type_scan")
                c["type"] = ntype
                c["label"] = node.get("label", "")
                c["sections_linked"] = c["sections_linked"] | overlap
                c["strategy_details"]["eckhoff_type_scan"] = {
                    "type": ntype,
                    "overlapping_sections": list(overlap),
                }

    # ── Filter and rank ──
    # Remove gold docs from candidates
    filtered = {}
    for rid, info in candidates.items():
        rid_norm = rid.replace("_", "-")
        if rid_norm not in gold_norm:
            # Enrich with node info if missing
            if info["type"] == "?" or not info["label"]:
                node = hq.node(rid)
                if node:
                    info["type"] = node.get("type", "?")
                    info["label"] = node.get("label", "")
            filtered[rid] = info

    # Score: number of strategies that found it, with bonus for valuable types
    def candidate_score(info):
        n_strategies = len(info["strategies"])
        type_bonus = 0.5 if info["type"] in valuable_types else 0
        broad_bonus = 0
        if "broad" in info["strategy_details"]:
            broad_rank = info["strategy_details"]["broad"]["rank"]
            broad_bonus = max(0, (20 - broad_rank)) / 20  # Higher rank = more bonus
        return n_strategies + type_bonus + broad_bonus

    # Sort by composite score
    ranked = sorted(filtered.items(), key=lambda x: -candidate_score(x[1]))

    # Determine which Eckhoff types are in gold docs
    gold_types = set()
    for gid in gold_ids:
        node = hq.node(gid) or hq.node(gid.replace("-", "_")) or hq.node(gid.replace("_", "-"))
        if node:
            gold_types.add(node.get("type", "?"))

    # Eckhoff types NOT in gold docs
    missing_types = valuable_types - gold_types

    # Get gold doc info
    gold_info = []
    for gid in gold_ids:
        node = hq.node(gid) or hq.node(gid.replace("-", "_")) or hq.node(gid.replace("_", "-"))
        # Check if found in broad results
        broad_rank = None
        for rank, r in enumerate(broad_results, 1):
            if r["id"].replace("_", "-") == gid.replace("_", "-"):
                broad_rank = rank
                break
        gold_info.append({
            "id": gid,
            "type": node.get("type", "?") if node else "MISSING",
            "label": (node.get("label", "") if node else "")[:80],
            "broad_rank": broad_rank,
        })

    return {
        "case_idx": case_idx,
        "question": case.get("question", "")[:100],
        "description": case.get("description", "")[:60],
        "sections": sections,
        "n_gold": len(gold_ids),
        "gold_info": gold_info,
        "gold_types": sorted(gold_types),
        "missing_eckhoff_types": sorted(missing_types),
        "top_candidates": [
            {
                "id": rid,
                "n_strategies": len(info["strategies"]),
                "strategies": sorted(info["strategies"]),
                "type": info["type"],
                "label": info["label"][:120],
                "score": round(candidate_score(info), 2),
                "snippet": info.get("content_snippet", "")[:200],
                "broad_rank": info["strategy_details"].get("broad", {}).get("rank"),
                "broad_score": info["strategy_details"].get("broad", {}).get("score"),
            }
            for rid, info in ranked[:15]
        ],
    }


def print_report(results: list[dict]):
    """Print compact report focusing on actionable candidates."""
    print(f"\n{'='*90}")
    print(f"DEEP GOLD DOC REVIEW: {len(results)} cases analyzed")
    print(f"{'='*90}\n")

    actionable_count = 0

    for r in results:
        idx = r["case_idx"]
        top = r["top_candidates"]
        missing = r["missing_eckhoff_types"]

        # Filter to interesting candidates: found by 3+ strategies, or
        # valuable Eckhoff type found by 2+ strategies
        interesting = [c for c in top if (
            c["n_strategies"] >= 3 or
            (c["n_strategies"] >= 2 and c["type"] in {"court_ruling", "preparatory_work", "preparatory_work_compiled", "circular"}) or
            (c["broad_rank"] and c["broad_rank"] <= 5 and c["n_strategies"] >= 2)
        )]

        if not interesting and not missing:
            continue

        actionable_count += 1
        print(f"### Case {idx}: {r['question']}")
        print(f"    {r['description']} | §§: {', '.join(r['sections'])}")
        print(f"    Gold ({r['n_gold']}): types={r['gold_types']}")

        # Show gold doc ranks
        for g in r["gold_info"]:
            rank_str = f"broad_rank={g['broad_rank']}" if g['broad_rank'] else "NOT IN RESULTS"
            print(f"      - [{g['type']}] {g['id']} ({rank_str}) — {g['label']}")

        if missing:
            print(f"    MISSING Eckhoff types: {', '.join(missing)}")

        if interesting:
            print(f"    TOP CANDIDATES ({len(interesting)}):")
            for c in interesting[:8]:
                broad_str = f"broad#{c['broad_rank']}(s={c['broad_score']})" if c['broad_rank'] else ""
                print(f"      [{c['score']:.1f}] [{c['type']}] {c['id']} — {c['n_strategies']} strategies {broad_str}")
                print(f"            {c['label']}")
                if c['snippet']:
                    snippet = c['snippet'].replace('\n', ' ')[:150]
                    print(f"            > {snippet}...")
        print()

    print(f"\n{'='*90}")
    print(f"ACTIONABLE: {actionable_count} cases with potential improvements")
    print(f"{'='*90}")


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--range", type=str, help="Case range (e.g. 0-25)")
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

    results = []
    for i in indices:
        if i >= len(ALL_CASES):
            continue
        print(f"  Analyzing case {i:3d}/{indices[-1]}...", file=sys.stderr)
        result = analyze_case_deep(hq, ALL_CASES[i], i)
        results.append(result)

    print_report(results)


if __name__ == "__main__":
    main()
