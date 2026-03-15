#!/usr/bin/env python3
"""
Compare search results between two git revisions.

Runs 10 difficult "ansvarlig søker" questions against both versions
and produces a structured comparison report.

Usage:
    python scripts/compare_branches.py [--old COMMIT] [--new COMMIT]

Default: old=a606824 (earliest), new=HEAD
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import textwrap
from pathlib import Path

# 10 difficult questions for ansvarlig søker (responsible applicant)
QUESTIONS: list[dict[str, str | list[str]]] = [
    {
        "id": "Q01",
        "question": "Hva er ansvarlig søkers plikter ved avvik mellom rammetillatelse og igangsettingstillatelse?",
        "sections": ["lov:pbl§21-4", "lov:pbl§23-4", "lov:sak10§12-2"],
        "themes": ["ansvarsrett", "soknadsplikt"],
        "keywords": ["ansvarlig søker", "rammetillatelse", "igangsettingstillatelse", "avvik"],
    },
    {
        "id": "Q02",
        "question": "Kan ansvarlig søker trekke seg fra et prosjekt etter at tillatelse er gitt, og hva skjer da?",
        "sections": ["lov:pbl§23-4", "lov:sak10§12-1", "lov:sak10§12-2"],
        "themes": ["ansvarsrett"],
        "keywords": ["ansvarlig søker", "trekke seg", "fratredelse", "ansvarsrett"],
    },
    {
        "id": "Q03",
        "question": "Hvilke krav gjelder for ansvarlig søkers samordningsplikt mellom de ansvarlige foretakene i et byggeprosjekt?",
        "sections": ["lov:pbl§23-4", "lov:sak10§12-2"],
        "themes": ["ansvarsrett"],
        "keywords": ["samordning", "ansvarlig søker", "foretak", "koordinering"],
    },
    {
        "id": "Q04",
        "question": "Hva er reglene for søknad om ferdigattest når det oppdages ulovlige avvik under sluttkontrollen?",
        "sections": ["lov:pbl§21-10", "lov:pbl§23-4", "lov:sak10§8-1"],
        "themes": ["ansvarsrett", "ulovlighetsoppfoelging"],
        "keywords": ["ferdigattest", "avvik", "sluttkontroll", "ulovlig", "ansvarlig søker"],
    },
    {
        "id": "Q05",
        "question": "Hvordan skal ansvarlig søker håndtere nabovarsling ved tiltak som berører flere eiendommer og reguleringsformål?",
        "sections": ["lov:pbl§21-3", "lov:pbl§23-4", "lov:pbl§12-4"],
        "themes": ["nabovarsling", "reguleringsplan"],
        "keywords": ["nabovarsel", "ansvarlig søker", "reguleringsformål", "flere eiendommer"],
    },
    {
        "id": "Q06",
        "question": "Hvilket ansvar har ansvarlig søker for å dokumentere at tiltaket oppfyller TEK17 krav til universell utforming?",
        "sections": ["lov:pbl§23-4", "lov:pbl§29-3", "lov:tek17§12-1"],
        "themes": ["ansvarsrett", "universell-utforming"],
        "keywords": ["universell utforming", "dokumentasjon", "ansvarlig søker", "TEK17"],
    },
    {
        "id": "Q07",
        "question": "Hva er konsekvensene for ansvarlig søker ved mangelfull gjennomføringsplan etter SAK10?",
        "sections": ["lov:sak10§12-2", "lov:sak10§5-3", "lov:pbl§23-4"],
        "themes": ["ansvarsrett"],
        "keywords": ["gjennomføringsplan", "mangelfull", "ansvarlig søker", "SAK10", "konsekvenser"],
    },
    {
        "id": "Q08",
        "question": "Kan kommunen kreve at ansvarlig søker innhenter uavhengig kontroll, og i hvilke tilfeller?",
        "sections": ["lov:pbl§24-1", "lov:pbl§24-2", "lov:sak10§14-2"],
        "themes": ["uavhengig-kontroll", "ansvarsrett"],
        "keywords": ["uavhengig kontroll", "kommunen", "ansvarlig søker", "krav"],
    },
    {
        "id": "Q09",
        "question": "Hvordan skal ansvarlig søker forholde seg til dispensasjonssøknad for tiltak i LNF-område med strandsone?",
        "sections": ["lov:pbl§19-2", "lov:pbl§1-8", "lov:pbl§23-4"],
        "themes": ["dispensasjon", "strandsone"],
        "keywords": ["dispensasjon", "LNF", "strandsone", "ansvarlig søker", "byggeforbudet"],
    },
    {
        "id": "Q10",
        "question": "Hva er ansvarlig søkers rolle og ansvar ved bruksendring fra næring til bolig etter PBL § 20-1?",
        "sections": ["lov:pbl§20-1", "lov:pbl§23-4", "lov:pbl§31-2"],
        "themes": ["bruksendring", "ansvarsrett"],
        "keywords": ["bruksendring", "næring", "bolig", "ansvarlig søker", "§ 20-1"],
    },
]


def run_query_at_commit(commit: str, question: dict) -> dict:
    """Run a single query using the code at a specific commit."""
    script = textwrap.dedent(f"""\
        import sys, json
        sys.path.insert(0, '.')
        from byggsok.hypergraph_query import HypergraphQuery
        hq = HypergraphQuery()
        results = hq.resolve_question_broad(
            {json.dumps(question['sections'])},
            {json.dumps(question.get('themes'))},
            keywords={json.dumps(question.get('keywords'))},
            limit=15,
        )
        output = []
        for r in results:
            output.append({{
                'id': r.get('id', ''),
                'label': r.get('label', ''),
                'type': r.get('type', ''),
                'relevance_score': r.get('relevance_score', 0),
                'matched_sections': r.get('matched_sections', []),
            }})
        print(json.dumps(output, ensure_ascii=False))
    """)

    result = subprocess.run(
        ["git", "stash"],
        capture_output=True,
        text=True,
    )

    # Checkout the target commit's code files only
    code_files = [
        "byggsok/hypergraph_query.py",
        "byggsok/classifier.py",
        "byggsok/__init__.py",
    ]

    # Save current versions
    saved = {}
    for f in code_files:
        p = Path(f)
        if p.exists():
            saved[f] = p.read_text()

    try:
        # Checkout code from target commit
        for f in code_files:
            subprocess.run(
                ["git", "show", f"{commit}:{f}"],
                capture_output=True,
                text=True,
            )
            result = subprocess.run(
                ["git", "show", f"{commit}:{f}"],
                capture_output=True,
                text=True,
            )
            if result.returncode == 0:
                Path(f).write_text(result.stdout)

        # Run the query
        proc = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            timeout=60,
        )

        if proc.returncode != 0:
            return {"error": proc.stderr[:500], "results": []}

        return {"results": json.loads(proc.stdout)}

    except Exception as e:
        return {"error": str(e), "results": []}

    finally:
        # Restore original code
        for f, content in saved.items():
            Path(f).write_text(content)


def run_query_simple(question: dict) -> dict:
    """Run a query using current code in-process."""
    try:
        sys.path.insert(0, '.')
        # Force reimport
        import importlib
        import byggsok.hypergraph_query
        importlib.reload(byggsok.hypergraph_query)
        from byggsok.hypergraph_query import HypergraphQuery

        hq = HypergraphQuery()
        results = hq.resolve_question_broad(
            question['sections'],
            question.get('themes'),
            keywords=question.get('keywords'),
            limit=15,
        )
        output = []
        for r in results:
            output.append({
                'id': r.get('id', ''),
                'label': r.get('label', ''),
                'type': r.get('type', ''),
                'relevance_score': r.get('relevance_score', 0),
                'matched_sections': r.get('matched_sections', []),
            })
        return {"results": output}
    except Exception as e:
        return {"error": str(e), "results": []}


def run_query_subprocess(commit: str | None, question: dict) -> dict:
    """Run a query in a subprocess, optionally at a specific commit."""
    script = textwrap.dedent(f"""\
import sys, json
sys.path.insert(0, '.')
from byggsok.hypergraph_query import HypergraphQuery
hq = HypergraphQuery()
results = hq.resolve_question_broad(
    {json.dumps(question['sections'])},
    {json.dumps(question.get('themes'))},
    keywords={json.dumps(question.get('keywords'))},
    limit=15,
)
output = []
for r in results:
    output.append({{
        'id': r.get('id', ''),
        'label': r.get('label', ''),
        'type': r.get('type', ''),
        'relevance_score': r.get('relevance_score', 0),
        'matched_sections': r.get('matched_sections', []),
    }})
print(json.dumps(output, ensure_ascii=False))
""")

    proc = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        timeout=120,
    )

    if proc.returncode != 0:
        return {"error": proc.stderr[:500], "results": []}

    try:
        return {"results": json.loads(proc.stdout)}
    except json.JSONDecodeError:
        return {"error": f"JSON decode error: {proc.stdout[:200]}", "results": []}


def compare_results(old_results: list, new_results: list) -> dict:
    """Compare two sets of results."""
    old_ids = [r['id'] for r in old_results]
    new_ids = [r['id'] for r in new_results]

    old_set = set(old_ids)
    new_set = set(new_ids)

    # Type diversity
    old_types = set(r['type'] for r in old_results)
    new_types = set(r['type'] for r in new_results)

    # Score stats
    old_scores = [r['relevance_score'] for r in old_results]
    new_scores = [r['relevance_score'] for r in new_results]

    return {
        "old_count": len(old_results),
        "new_count": len(new_results),
        "only_in_old": sorted(old_set - new_set),
        "only_in_new": sorted(new_set - old_set),
        "in_both": sorted(old_set & new_set),
        "overlap_pct": round(100 * len(old_set & new_set) / max(len(old_set | new_set), 1), 1),
        "old_types": sorted(old_types),
        "new_types": sorted(new_types),
        "old_avg_score": round(sum(old_scores) / max(len(old_scores), 1), 1),
        "new_avg_score": round(sum(new_scores) / max(len(new_scores), 1), 1),
        "old_top3_ids": old_ids[:3],
        "new_top3_ids": new_ids[:3],
    }


def format_report(all_comparisons: list[dict]) -> str:
    """Format a markdown comparison report."""
    lines = [
        "# Sammenligning: Ansvarlig søker — 10 vanskelige spørsmål",
        "",
        "Sammenligning av søkeresultater mellom gammel og ny versjon av hypergrafen.",
        "",
    ]

    # Summary table
    lines.append("## Oppsummering")
    lines.append("")
    lines.append("| # | Spørsmål (kort) | Overlap % | Gamle typer | Nye typer | Gml. score | Ny score |")
    lines.append("|---|----------------|-----------|-------------|----------|------------|----------|")

    for comp in all_comparisons:
        q = comp["question"]
        c = comp["comparison"]
        short_q = q["question"][:50] + "..." if len(q["question"]) > 50 else q["question"]
        lines.append(
            f"| {q['id']} | {short_q} | {c['overlap_pct']}% "
            f"| {len(c['old_types'])} | {len(c['new_types'])} "
            f"| {c['old_avg_score']} | {c['new_avg_score']} |"
        )

    lines.append("")

    # Aggregate stats
    overlaps = [c["comparison"]["overlap_pct"] for c in all_comparisons]
    old_type_counts = [len(c["comparison"]["old_types"]) for c in all_comparisons]
    new_type_counts = [len(c["comparison"]["new_types"]) for c in all_comparisons]
    old_scores = [c["comparison"]["old_avg_score"] for c in all_comparisons]
    new_scores = [c["comparison"]["new_avg_score"] for c in all_comparisons]

    lines.append("## Aggregerte metrikker")
    lines.append("")
    lines.append(f"- **Gjennomsnittlig overlap**: {round(sum(overlaps)/len(overlaps), 1)}%")
    lines.append(f"- **Gjennomsnittlig kildetyper (gammel)**: {round(sum(old_type_counts)/len(old_type_counts), 1)}")
    lines.append(f"- **Gjennomsnittlig kildetyper (ny)**: {round(sum(new_type_counts)/len(new_type_counts), 1)}")
    lines.append(f"- **Gjennomsnittlig score (gammel)**: {round(sum(old_scores)/len(old_scores), 1)}")
    lines.append(f"- **Gjennomsnittlig score (ny)**: {round(sum(new_scores)/len(new_scores), 1)}")
    lines.append("")

    # Detail per question
    lines.append("## Detaljert sammenligning")
    lines.append("")

    for comp in all_comparisons:
        q = comp["question"]
        c = comp["comparison"]
        lines.append(f"### {q['id']}: {q['question']}")
        lines.append("")
        lines.append(f"**Klassifiserte §§**: {', '.join(q['sections'])}")
        lines.append(f"**Temaer**: {', '.join(q.get('themes', []))}")
        lines.append("")

        lines.append(f"**Overlap**: {c['overlap_pct']}% ({len(c['in_both'])} felles av {c['old_count']+c['new_count']-len(c['in_both'])} unike)")
        lines.append("")

        if c["only_in_new"]:
            lines.append(f"**Nye funn** (kun i ny versjon):")
            for doc_id in c["only_in_new"]:
                # Find label
                new_r = [r for r in comp["new_results"] if r["id"] == doc_id]
                label = new_r[0]["label"][:80] if new_r else ""
                typ = new_r[0].get("type", "") if new_r else ""
                lines.append(f"  - `{doc_id}` ({typ}) — {label}")
            lines.append("")

        if c["only_in_old"]:
            lines.append(f"**Mistet** (kun i gammel versjon):")
            for doc_id in c["only_in_old"]:
                old_r = [r for r in comp["old_results"] if r["id"] == doc_id]
                label = old_r[0]["label"][:80] if old_r else ""
                typ = old_r[0].get("type", "") if old_r else ""
                lines.append(f"  - `{doc_id}` ({typ}) — {label}")
            lines.append("")

        lines.append("**Topp 3 (gammel)**:")
        for doc_id in c["old_top3_ids"]:
            old_r = [r for r in comp["old_results"] if r["id"] == doc_id]
            if old_r:
                lines.append(f"  1. `{doc_id}` (score={old_r[0]['relevance_score']}, {old_r[0].get('type','')})")
        lines.append("")

        lines.append("**Topp 3 (ny)**:")
        for doc_id in c["new_top3_ids"]:
            new_r = [r for r in comp["new_results"] if r["id"] == doc_id]
            if new_r:
                lines.append(f"  1. `{doc_id}` (score={new_r[0]['relevance_score']}, {new_r[0].get('type','')})")
        lines.append("")

        # Source type comparison
        lines.append(f"**Kildetyper (gammel)**: {', '.join(c['old_types'])}")
        lines.append(f"**Kildetyper (ny)**: {', '.join(c['new_types'])}")
        lines.append("")
        lines.append("---")
        lines.append("")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Compare search results between git revisions")
    parser.add_argument("--old", default="a606824", help="Old commit (default: earliest)")
    parser.add_argument("--new", default="HEAD", help="New commit (default: HEAD)")
    parser.add_argument("--output", default="research/compare_branches_report.md", help="Output file")
    args = parser.parse_args()

    print(f"Comparing: {args.old} vs {args.new}")
    print(f"Running {len(QUESTIONS)} questions...\n")

    all_comparisons = []

    for q in QUESTIONS:
        print(f"  {q['id']}: {q['question'][:60]}...")

        # Run against current (new) version in-process
        new_result = run_query_simple(q)

        all_comparisons.append({
            "question": q,
            "new_results": new_result.get("results", []),
            "old_results": [],  # Will be filled by old version
            "comparison": {},
        })

    # Now save current code, checkout old, run queries, restore
    print(f"\nNow running against old version ({args.old})...")

    # Save current code files
    code_files = [
        "byggsok/hypergraph_query.py",
        "byggsok/classifier.py",
        "byggsok/__init__.py",
    ]
    saved_code = {}
    for f in code_files:
        p = Path(f)
        if p.exists():
            saved_code[f] = p.read_text()

    # Also check if hypergraph.json differs
    saved_hypergraph = None

    try:
        # Checkout old code + hypergraph
        for f in code_files + ["hypergraph.json"]:
            result = subprocess.run(
                ["git", "show", f"{args.old}:{f}"],
                capture_output=True,
                text=True,
            )
            if result.returncode == 0:
                if f == "hypergraph.json":
                    saved_hypergraph = Path(f).read_text()
                Path(f).write_text(result.stdout)
                print(f"  Checked out {f} from {args.old}")

        # Run queries against old version
        for i, q in enumerate(QUESTIONS):
            print(f"  {q['id']}: running...")
            old_result = run_query_subprocess(args.old, q)
            all_comparisons[i]["old_results"] = old_result.get("results", [])
            if "error" in old_result:
                print(f"    ERROR: {old_result['error'][:100]}")

    finally:
        # Restore current code
        for f, content in saved_code.items():
            Path(f).write_text(content)
            print(f"  Restored {f}")
        if saved_hypergraph:
            Path("hypergraph.json").write_text(saved_hypergraph)
            print("  Restored hypergraph.json")

    # Compute comparisons
    for comp in all_comparisons:
        comp["comparison"] = compare_results(
            comp["old_results"],
            comp["new_results"],
        )

    # Generate report
    report = format_report(all_comparisons)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report)
    print(f"\nReport written to {output_path}")

    # Also write raw JSON
    json_path = output_path.with_suffix(".json")
    json_data = []
    for comp in all_comparisons:
        json_data.append({
            "question": comp["question"],
            "old_results": comp["old_results"],
            "new_results": comp["new_results"],
            "comparison": comp["comparison"],
        })
    json_path.write_text(json.dumps(json_data, ensure_ascii=False, indent=2))
    print(f"Raw data written to {json_path}")

    # Print summary
    print("\n" + "=" * 60)
    overlaps = [c["comparison"]["overlap_pct"] for c in all_comparisons]
    print(f"Gjennomsnittlig overlap: {round(sum(overlaps)/len(overlaps), 1)}%")

    old_type_avg = sum(len(c["comparison"]["old_types"]) for c in all_comparisons) / len(all_comparisons)
    new_type_avg = sum(len(c["comparison"]["new_types"]) for c in all_comparisons) / len(all_comparisons)
    print(f"Kildetyper snitt: {old_type_avg:.1f} (gammel) → {new_type_avg:.1f} (ny)")

    old_score_avg = sum(c["comparison"]["old_avg_score"] for c in all_comparisons) / len(all_comparisons)
    new_score_avg = sum(c["comparison"]["new_avg_score"] for c in all_comparisons) / len(all_comparisons)
    print(f"Score snitt: {old_score_avg:.1f} (gammel) → {new_score_avg:.1f} (ny)")


if __name__ == "__main__":
    main()
