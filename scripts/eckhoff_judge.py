#!/usr/bin/env python3
"""
Eckhoff-evaluering: deterministisk scoring med før/etter dokument-diff
og semantisk kvalitetsvurdering.

Scorer kildegrunnlaget fra resolve_question_broad() etter Eckhoffs
rettskildehierarki og viser hvilke dokumenter som er nye/fjernet
sammenlignet med baseline.

Semantisk vurdering: Når det finnes endringer vs baseline, laster
scriptet fullt innhold for nye og fjernede dokumenter og printer
en strukturert sammenligning. Claude Code leser dette og vurderer
om endringene gir mer relevant kildegrunnlag for spørsmålet.

VIKTIG: Kjører med disable_injection=True for å måle grafens
organiske evne til å finne diverse kildetyper — ikke
injeksjonsmekanismens output.

Bruk:
    python scripts/eckhoff_judge.py                  # Kjør + vis delta
    python scripts/eckhoff_judge.py --set-baseline   # Lagre ny baseline
    python scripts/eckhoff_judge.py --case 15        # Kjør én case
    python scripts/eckhoff_judge.py --diff-only      # Bare dokument-diff
    python scripts/eckhoff_judge.py --no-review      # Hopp over semantisk vurdering
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tests"))

from byggsok.hypergraph_query import HypergraphQuery
from test_broad_benchmark import ALL_CASES

BASELINE_PATH = REPO_ROOT / "results" / "eckhoff_baseline.json"

# ── Eckhoff source type mapping ──
# (level, display_label, weight)
# Weights reflect Eckhoff hierarchy: binding sources > interpretive sources

ECKHOFF_LEVEL = {
    "law_text":         (1, "Lovtekst",            4),
    "regulation_text":  (2, "Forskrift",            4),
    "preparatory_work": (3, "Forarbeid",            3),
    "court_ruling":     (4, "Rettspraksis",         3),
    "document":         (5, "Forvaltningspraksis",  2),
    "circular":         (6, "Rundskriv",            1),
}

# Types that are actually returned by resolve_question_broad
_RETURNABLE_TYPES = {"preparatory_work", "court_ruling", "document", "circular"}


# ── Scoring ──

def eckhoff_ndcg(results: list[dict], k: int = 10) -> float:
    """NDCG variant that rewards diverse Eckhoff source types early.

    Gives a relevance gain for the first occurrence of each source type,
    weighted by Eckhoff importance, discounted by log2(rank+1).
    """
    seen_types: set[str] = set()
    dcg = 0.0
    for i, r in enumerate(results[:k]):
        t = r.get("type", "")
        if t in ECKHOFF_LEVEL and t not in seen_types:
            seen_types.add(t)
            dcg += ECKHOFF_LEVEL[t][2] / math.log2(i + 2)

    # IDCG: all returnable types at positions 1..N, sorted by weight desc
    returnable_weights = sorted(
        [ECKHOFF_LEVEL[t][2] for t in _RETURNABLE_TYPES],
        reverse=True,
    )
    idcg = sum(w / math.log2(i + 2) for i, w in enumerate(returnable_weights))
    return dcg / idcg if idcg > 0 else 0.0


def score_case(results: list[dict], gold_docs: list[str]) -> dict:
    """Compute deterministic Eckhoff metrics for one case.

    Metrics:
    - breadth: unique Eckhoff source types present (normalized 0-1)
    - top5_diversity: unique source types in top-5 (normalized 0-1)
    - eckhoff_ndcg: position-weighted type diversity (0-1)
    - recall: fraction of gold docs found
    - mrr: mean reciprocal rank of first gold doc
    """

    # Source types present
    types_present = set()
    for r in results:
        t = r.get("type", "")
        if t in ECKHOFF_LEVEL:
            types_present.add(t)

    source_type_count = len(types_present)

    # Breadth: types present / max returnable types
    max_types = len(_RETURNABLE_TYPES)
    breadth = source_type_count / max_types if max_types else 0

    # Top-5 diversity: unique source types in top 5
    top5_types = set()
    for r in results[:5]:
        t = r.get("type", "")
        if t in ECKHOFF_LEVEL:
            top5_types.add(t)
    top5_diversity = len(top5_types) / max_types if max_types else 0

    # Eckhoff-NDCG
    ndcg = eckhoff_ndcg(results, k=10)

    # Composite score: weighted combination
    # NDCG is most important (position-aware diversity),
    # breadth and top5 provide supporting signal
    eckhoff_score = 0.4 * ndcg + 0.3 * top5_diversity + 0.3 * breadth

    # Recall (reuse dedup logic from benchmark)
    result_dedup = {r["id"].replace("_", "-") for r in results}
    gold_dedup = {g.replace("_", "-") for g in gold_docs}
    found = gold_dedup & result_dedup
    recall = len(found) / len(gold_dedup) if gold_dedup else 1.0

    # MRR — reciprocal rank of first gold doc found
    mrr = 0.0
    for i, r in enumerate(results):
        if r["id"].replace("_", "-") in gold_dedup:
            mrr = 1.0 / (i + 1)
            break

    # Findability: fraction of gold docs found in results (any position)
    findability = len(found) / len(gold_dedup) if gold_dedup else 1.0

    # Per-document metadata for diff
    doc_details = []
    for r in results:
        t = r.get("type", "unknown")
        eckhoff_label = ECKHOFF_LEVEL.get(t, (0, t, 0))[1]
        # Include content snippet for semantic review
        snippet = r.get("text_snippet", r.get("label", ""))
        if len(snippet) > 200:
            snippet = snippet[:200] + "..."
        doc_details.append({
            "id": r["id"],
            "type": t,
            "eckhoff_label": eckhoff_label,
            "label": r.get("label", ""),
            "snippet": snippet,
            "score": r.get("relevance_score", 0),
            "matched_sections": r.get("matched_sections", []),
        })

    return {
        "source_types": source_type_count,
        "types_present": sorted(types_present),
        "breadth": round(breadth, 3),
        "top5_diversity": round(top5_diversity, 3),
        "eckhoff_ndcg": round(ndcg, 3),
        "eckhoff_score": round(eckhoff_score, 3),
        "recall": round(recall, 3),
        "mrr": round(mrr, 3),
        "findability": round(findability, 3),
        "gold_found": len(found),
        "gold_total": len(gold_dedup),
        "docs": doc_details,
    }


# ── Diff ──

def compute_diff(current_docs: list[dict], baseline_docs: list[dict]) -> dict:
    """Compare current vs baseline documents for one case."""
    curr_ids = {d["id"].replace("_", "-") for d in current_docs}
    base_ids = {d["id"].replace("_", "-") for d in baseline_docs}

    base_by_id = {d["id"].replace("_", "-"): d for d in baseline_docs}
    curr_by_id = {d["id"].replace("_", "-"): d for d in current_docs}

    added = []
    for did in sorted(curr_ids - base_ids):
        d = curr_by_id[did]
        added.append(d)

    removed = []
    for did in sorted(base_ids - curr_ids):
        d = base_by_id[did]
        removed.append(d)

    kept = []
    for did in sorted(curr_ids & base_ids):
        c = curr_by_id[did]
        b = base_by_id[did]
        kept.append({
            "id": c["id"],
            "type": c.get("type", ""),
            "eckhoff_label": c.get("eckhoff_label", ""),
            "label": c.get("label", ""),
            "score_before": b.get("score", 0),
            "score_after": c.get("score", 0),
        })

    return {"added": added, "removed": removed, "kept": kept}


# ── Semantic review ──

_MAX_CONTENT_CHARS = 1500


def _truncate_content(text: str, max_chars: int = _MAX_CONTENT_CHARS) -> str:
    """Truncate content to max_chars, preferring paragraph boundaries."""
    if len(text) <= max_chars:
        return text
    # Try to cut at last paragraph boundary before limit
    cut = text[:max_chars].rfind("\n\n")
    if cut > max_chars // 2:
        return text[:cut] + "\n[...]"
    return text[:max_chars] + "\n[...]"


def print_semantic_review(
    hq: HypergraphQuery,
    changed_cases: list[dict],
):
    """Print semantic review section for cases with document changes.

    For each changed case, loads full content for added and removed
    documents and presents them in a structured format that Claude Code
    can evaluate for relevance.
    """
    if not changed_cases:
        return

    print(f"\n{'=' * 90}")
    print(f"  SEMANTISK VURDERING: {len(changed_cases)} cases med endringer")
    print(f"  Claude Code: Les innholdet under og vurder om nye dokumenter")
    print(f"  er mer relevante enn fjernede for hvert sporsmal.")
    print(f"{'=' * 90}")

    for entry in changed_cases:
        case_idx = entry["case_idx"]
        case = entry["case"]
        diff = entry["diff"]
        scored = entry["scored"]

        print(f"\n  {'━' * 86}")
        print(f"  CASE {case_idx}: {case['question']}")
        print(f"  Paragrafer: {', '.join(case['sections'])}")
        if case.get("themes"):
            print(f"  Temaer: {', '.join(case['themes'])}")
        print(f"  {'━' * 86}")

        # ── Added documents with full content ──
        if diff["added"]:
            print(f"\n  ┌─ NYE DOKUMENTER ({len(diff['added'])} stk) "
                  f"─────────────────────────────")
            for d in diff["added"]:
                doc_id = d["id"]
                eckhoff_label = d.get("eckhoff_label", d.get("type", "?"))
                label = d.get("label", "")
                secs = ", ".join(d.get("matched_sections", [])[:5])
                score = d.get("score", 0)

                print(f"\n  │ + [{eckhoff_label}] {doc_id}  (score={score})")
                print(f"  │   Tittel: {label}")
                if secs:
                    print(f"  │   Koblet til: {secs}")

                # Load full content
                content = hq.read_full_content(doc_id)
                if content:
                    content = _truncate_content(content)
                    for line in content.split("\n"):
                        print(f"  │   {line}")
                else:
                    snippet = d.get("snippet", "")
                    if snippet:
                        print(f"  │   Snippet: {snippet}")
                    else:
                        print(f"  │   (Intet innhold tilgjengelig)")
            print(f"  └{'─' * 85}")

        # ── Removed documents with full content ──
        if diff["removed"]:
            print(f"\n  ┌─ FJERNEDE DOKUMENTER ({len(diff['removed'])} stk) "
                  f"────────────────────────")
            for d in diff["removed"]:
                doc_id = d["id"]
                eckhoff_label = d.get("eckhoff_label", d.get("type", "?"))
                label = d.get("label", "")
                secs = ", ".join(d.get("matched_sections", [])[:5])
                score = d.get("score", 0)

                print(f"\n  │ - [{eckhoff_label}] {doc_id}  (score={score})")
                print(f"  │   Tittel: {label}")
                if secs:
                    print(f"  │   Var koblet til: {secs}")

                # Load full content
                content = hq.read_full_content(doc_id)
                if content:
                    content = _truncate_content(content)
                    for line in content.split("\n"):
                        print(f"  │   {line}")
                else:
                    snippet = d.get("snippet", "")
                    if snippet:
                        print(f"  │   Snippet: {snippet}")
                    else:
                        print(f"  │   (Intet innhold tilgjengelig)")
            print(f"  └{'─' * 85}")

        # ── Evaluation prompt ──
        n_added = len(diff["added"])
        n_removed = len(diff["removed"])
        print(f"\n  VURDER: Er de {n_added} nye dokumentene mer relevante for")
        print(f"  sporsmalet \"{case['question'][:70]}\"")
        print(f"  enn de {n_removed} fjernede? Gir byttet bedre juridisk grunnlag?")


def print_diff(case_idx: int, case: dict, current: dict, baseline: dict | None,
               diff_only: bool = False):
    """Print document diff for one case."""
    q = case["question"][:70]
    desc = case["description"]
    cs = current["eckhoff_score"]
    cr = current["recall"]

    if baseline:
        bs = baseline["eckhoff_score"]
        br = baseline["recall"]
        delta_s = cs - bs
        delta_r = cr - br
        sign_s = "+" if delta_s >= 0 else ""
        sign_r = "+" if delta_r >= 0 else ""
        print(f"\n  Case {case_idx}: {q}")
        print(f"  {desc}")
        print(f"  Eckhoff: {bs:.3f} -> {cs:.3f} ({sign_s}{delta_s:.3f})  "
              f"Recall: {br:.3f} -> {cr:.3f} ({sign_r}{delta_r:.3f})")
        print(f"  NDCG: {baseline.get('eckhoff_ndcg', '?')} -> {current['eckhoff_ndcg']}  "
              f"MRR: {baseline.get('mrr', '?')} -> {current['mrr']}")
        print(f"  Types: {baseline.get('types_present', '?')} -> {current['types_present']}")

        diff = compute_diff(current["docs"], baseline["docs"])

        if diff["added"]:
            print(f"\n  NYE dokumenter (ikke i baseline):")
            for d in diff["added"]:
                secs = ", ".join(d.get("matched_sections", [])[:3])
                print(f"    + [{d['eckhoff_label']}] {d['id']}")
                print(f"      \"{d['label'][:80]}\"")
                snippet = d.get("snippet", "")
                if snippet and snippet != d.get("label", ""):
                    print(f"      Snippet: \"{snippet[:120]}\"")
                if secs:
                    print(f"      Matched: {secs}")

        if diff["removed"]:
            print(f"\n  FJERNET (var i baseline):")
            for d in diff["removed"]:
                secs = ", ".join(d.get("matched_sections", [])[:3])
                print(f"    - [{d['eckhoff_label']}] {d['id']}")
                print(f"      \"{d['label'][:80]}\"")
                snippet = d.get("snippet", "")
                if snippet and snippet != d.get("label", ""):
                    print(f"      Snippet: \"{snippet[:120]}\"")
                if secs:
                    print(f"      Matched: {secs}")

        if not diff_only and diff["kept"]:
            print(f"\n  BEHOLDT ({len(diff['kept'])} dokumenter):")
            for d in diff["kept"]:
                sc_b = d["score_before"]
                sc_a = d["score_after"]
                delta = sc_a - sc_b
                sign = "+" if delta >= 0 else ""
                print(f"    [{d['eckhoff_label']}] {d['id'][:50]} "
                      f"score {sc_b}->{sc_a} ({sign}{delta})")
    else:
        print(f"\n  Case {case_idx}: {q}")
        print(f"  {desc}")
        print(f"  Eckhoff: {cs:.3f}  NDCG: {current['eckhoff_ndcg']}  "
              f"MRR: {current['mrr']}  "
              f"Recall: {cr:.3f} ({current['gold_found']}/{current['gold_total']})")
        print(f"  Kildetyper ({current['source_types']}): "
              f"{', '.join(current['types_present'])}")
        print(f"  Dokumenter:")
        for i, d in enumerate(current["docs"][:10]):
            secs = ", ".join(d.get("matched_sections", [])[:3])
            snippet_preview = ""
            snippet = d.get("snippet", "")
            if snippet and snippet != d.get("label", ""):
                snippet_preview = f"  «{snippet[:80]}»"
            print(f"    {i+1}. [{d['eckhoff_label']}] {d['id']}")
            print(f"       \"{d['label'][:80]}\"  score={d['score']}"
                  f"{snippet_preview}")
            if secs:
                print(f"       Matched: {secs}")


# ── Main ──

def run(case_idx: int | None = None, set_baseline: bool = False,
        diff_only: bool = False, no_review: bool = False):
    """Run Eckhoff evaluation with disable_injection=True."""
    hq = HypergraphQuery()

    # Load baseline
    baseline_data = None
    if BASELINE_PATH.exists():
        baseline_data = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))

    cases = ALL_CASES
    start = 0
    if case_idx is not None:
        cases = [ALL_CASES[case_idx]]
        start = case_idx

    print(f"\n{'=' * 90}")
    print(f"  ECKHOFF-EVALUERING: {len(cases)} cases (disable_injection=True)")
    if baseline_data:
        print(f"  Baseline: {BASELINE_PATH.name} "
              f"({len(baseline_data.get('cases', {}))} cases)")
    else:
        print(f"  Ingen baseline — dette blir forste maling")
    print(f"{'=' * 90}")

    all_results = {}
    changed_cases = []  # Cases with document changes for semantic review
    metrics = ["eckhoff_score", "eckhoff_ndcg", "breadth", "top5_diversity",
               "recall", "mrr", "findability"]
    agg = {m: 0.0 for m in metrics}
    agg_base = {m: 0.0 for m in metrics}
    n_cases = 0
    n_base_matched = 0

    for i, case in enumerate(cases):
        idx = start + i
        gold_ids = list(case["gold_docs"])

        # Verify gold docs exist — log missing ones
        existing = []
        missing_gold = []
        for gid in gold_ids:
            if hq.node(gid) or hq.node(gid.replace("-", "_")):
                existing.append(gid)
            else:
                missing_gold.append(gid)
        gold_ids = existing

        if missing_gold:
            print(f"\n  Case {idx}: ADVARSEL — gold docs ikke i graf: "
                  f"{', '.join(missing_gold)}")

        # Run search WITHOUT injection — measure organic graph quality
        results = hq.resolve_question_broad(
            case["sections"],
            case["themes"] or None,
            keywords=case["keywords"],
            limit=15,
            top_n_full_content=0,
            disable_injection=True,
        )

        scored = score_case(results, gold_ids)
        all_results[str(idx)] = scored

        # Get baseline for this case
        base_case = None
        if baseline_data and str(idx) in baseline_data.get("cases", {}):
            base_case = baseline_data["cases"][str(idx)]

        # Print diff
        print_diff(idx, case, scored, base_case, diff_only=diff_only)

        # Track changed cases for semantic review
        if base_case:
            diff = compute_diff(scored["docs"], base_case["docs"])
            if diff["added"] or diff["removed"]:
                changed_cases.append({
                    "case_idx": idx,
                    "case": case,
                    "diff": diff,
                    "scored": scored,
                })

        # Aggregate
        n_cases += 1
        for m in metrics:
            agg[m] += scored.get(m, 0)

        if base_case:
            n_base_matched += 1
            for m in metrics:
                agg_base[m] += base_case.get(m, 0)

    # Summary
    if n_cases > 0:
        print(f"\n{'=' * 90}")
        print(f"  AGGREGERT ({n_cases} cases)")
        print(f"{'=' * 90}")

        has_baseline = n_base_matched > 0

        header = f"  {'Metrikk':<20}"
        if has_baseline:
            header += f"{'Baseline':>10} {'Current':>10} {'Delta':>10}"
        else:
            header += f"{'Current':>10}"
        print(header)
        print(f"  {'-' * (60 if has_baseline else 30)}")

        for m in metrics:
            curr_avg = agg[m] / n_cases
            if has_baseline:
                base_avg = agg_base[m] / n_base_matched
                delta = curr_avg - base_avg
                sign = "+" if delta >= 0 else ""
                marker = "ok" if delta >= -0.001 else "REGRESJON"
                print(f"  {m:<20} {base_avg:>10.3f} {curr_avg:>10.3f} "
                      f"{sign}{delta:>9.3f}  {marker}")
            else:
                print(f"  {m:<20} {curr_avg:>10.3f}")

        # Verdict
        if has_baseline:
            curr_eckhoff = agg["eckhoff_score"] / n_cases
            base_eckhoff = agg_base["eckhoff_score"] / n_base_matched
            curr_recall = agg["recall"] / n_cases
            base_recall = agg_base["recall"] / n_base_matched
            eckhoff_delta = curr_eckhoff - base_eckhoff
            recall_delta = curr_recall - base_recall
            if eckhoff_delta < -0.01 or recall_delta < -0.02:
                print(f"\n  VERDICT: REGRESJON — eckhoff {eckhoff_delta:+.3f}, "
                      f"recall {recall_delta:+.3f}")
            elif eckhoff_delta > 0.01 or recall_delta > 0.02:
                print(f"\n  VERDICT: FORBEDRING — eckhoff {eckhoff_delta:+.3f}, "
                      f"recall {recall_delta:+.3f}")
            else:
                print(f"\n  VERDICT: NØYTRAL — eckhoff {eckhoff_delta:+.3f}, "
                      f"recall {recall_delta:+.3f}")

    # Semantic review — load full content for changed documents
    if changed_cases and not no_review:
        print_semantic_review(hq, changed_cases)
    elif changed_cases and no_review:
        print(f"\n  Semantisk vurdering hoppet over (--no-review). "
              f"{len(changed_cases)} cases har endringer.")

    # Save baseline
    if set_baseline:
        BASELINE_PATH.parent.mkdir(parents=True, exist_ok=True)
        payload = {"cases": all_results}
        BASELINE_PATH.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print(f"\n  Baseline lagret: {BASELINE_PATH}")


def main():
    parser = argparse.ArgumentParser(description="Eckhoff-evaluering")
    parser.add_argument("--set-baseline", action="store_true",
                        help="Lagre resultater som ny baseline")
    parser.add_argument("--case", type=int, default=None,
                        help="Kjor kun en spesifikk case (0-indeksert)")
    parser.add_argument("--diff-only", action="store_true",
                        help="Skjul beholdte dokumenter, vis bare nye/fjernede")
    parser.add_argument("--no-review", action="store_true",
                        help="Hopp over semantisk vurdering av endrede dokumenter")
    args = parser.parse_args()
    run(case_idx=args.case, set_baseline=args.set_baseline,
        diff_only=args.diff_only, no_review=args.no_review)


if __name__ == "__main__":
    main()
