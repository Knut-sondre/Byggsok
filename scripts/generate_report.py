#!/usr/bin/env python3
"""Generate comparison report from old and new results."""

import json
from pathlib import Path

QUESTIONS = [
    {"id": "Q01", "question": "Hva er ansvarlig søkers plikter ved avvik mellom rammetillatelse og igangsettingstillatelse?"},
    {"id": "Q02", "question": "Kan ansvarlig søker trekke seg fra et prosjekt etter at tillatelse er gitt, og hva skjer da?"},
    {"id": "Q03", "question": "Hvilke krav gjelder for ansvarlig søkers samordningsplikt mellom de ansvarlige foretakene?"},
    {"id": "Q04", "question": "Hva er reglene for søknad om ferdigattest når det oppdages ulovlige avvik under sluttkontrollen?"},
    {"id": "Q05", "question": "Hvordan skal ansvarlig søker håndtere nabovarsling ved tiltak som berører flere eiendommer?"},
    {"id": "Q06", "question": "Hvilket ansvar har ansvarlig søker for å dokumentere at tiltaket oppfyller TEK17 krav til universell utforming?"},
    {"id": "Q07", "question": "Hva er konsekvensene for ansvarlig søker ved mangelfull gjennomføringsplan etter SAK10?"},
    {"id": "Q08", "question": "Kan kommunen kreve at ansvarlig søker innhenter uavhengig kontroll, og i hvilke tilfeller?"},
    {"id": "Q09", "question": "Hvordan skal ansvarlig søker forholde seg til dispensasjonssøknad for tiltak i LNF-område med strandsone?"},
    {"id": "Q10", "question": "Hva er ansvarlig søkers rolle og ansvar ved bruksendring fra næring til bolig etter PBL § 20-1?"},
]

old_data = json.loads(Path("/tmp/old_results.json").read_text())
new_data = json.loads(Path("/tmp/new_results.json").read_text())

lines = [
    "# Sammenligning av søkeresultater: Ansvarlig søker",
    "",
    "**10 vanskelige spørsmål** testet mot to versjoner av hypergrafen.",
    "",
    "| Versjon | Commit | Dato | Beskrivelse |",
    "|---------|--------|------|-------------|",
    "| **Gammel** | `a606824` | 2026-03-12 | Baseline (før Eckhoff-forbedringer) |",
    "| **Ny** | `HEAD` | 2026-03-15 | Nåværende (etter 50+ PRs med Eckhoff, BM25, diversitetsinjeksjon) |",
    "",
]

# Summary table
lines.append("## Oppsummering per spørsmål")
lines.append("")
lines.append("| # | Spørsmål | Gml | Ny | Overlap | Gml typer | Nye typer | Gml snitt-score | Ny snitt-score |")
lines.append("|---|---------|-----|-----|---------|-----------|----------|-----------------|----------------|")

all_overlaps = []
all_old_types = []
all_new_types = []
all_old_scores = []
all_new_scores = []
all_comparisons = []

for q in QUESTIONS:
    qid = q["id"]
    old_results = old_data.get(qid, [])
    new_results = new_data.get(qid, [])

    old_ids = set(r["id"] for r in old_results)
    new_ids = set(r["id"] for r in new_results)
    overlap = old_ids & new_ids
    union = old_ids | new_ids
    overlap_pct = round(100 * len(overlap) / max(len(union), 1), 1)

    old_types = sorted(set(r["type"] for r in old_results))
    new_types = sorted(set(r["type"] for r in new_results))

    old_scores = [r["relevance_score"] for r in old_results]
    new_scores = [r["relevance_score"] for r in new_results]
    old_avg = round(sum(old_scores) / max(len(old_scores), 1), 1)
    new_avg = round(sum(new_scores) / max(len(new_scores), 1), 1)

    short_q = q["question"][:55] + "..." if len(q["question"]) > 55 else q["question"]

    lines.append(
        f"| {qid} | {short_q} | {len(old_results)} | {len(new_results)} "
        f"| {overlap_pct}% | {len(old_types)} | {len(new_types)} "
        f"| {old_avg} | {new_avg} |"
    )

    all_overlaps.append(overlap_pct)
    all_old_types.append(len(old_types))
    all_new_types.append(len(new_types))
    all_old_scores.append(old_avg)
    all_new_scores.append(new_avg)

    comp = {
        "q": q,
        "old_results": old_results,
        "new_results": new_results,
        "old_ids": old_ids,
        "new_ids": new_ids,
        "overlap": overlap,
        "only_old": sorted(old_ids - new_ids),
        "only_new": sorted(new_ids - old_ids),
        "old_types": old_types,
        "new_types": new_types,
        "old_avg": old_avg,
        "new_avg": new_avg,
        "overlap_pct": overlap_pct,
    }
    all_comparisons.append(comp)

lines.append("")
lines.append("## Aggregerte metrikker")
lines.append("")
lines.append(f"| Metrikk | Gammel | Ny | Endring |")
lines.append(f"|---------|--------|-----|---------|")

avg_overlap = round(sum(all_overlaps) / len(all_overlaps), 1)
avg_old_types = round(sum(all_old_types) / len(all_old_types), 1)
avg_new_types = round(sum(all_new_types) / len(all_new_types), 1)
avg_old_score = round(sum(all_old_scores) / len(all_old_scores), 1)
avg_new_score = round(sum(all_new_scores) / len(all_new_scores), 1)

lines.append(f"| Gjennomsnittlig overlap | — | — | {avg_overlap}% |")
lines.append(f"| Kildetyper (snitt) | {avg_old_types} | {avg_new_types} | {'+' if avg_new_types >= avg_old_types else ''}{round(avg_new_types - avg_old_types, 1)} |")
lines.append(f"| Relevans-score (snitt) | {avg_old_score} | {avg_new_score} | {'+' if avg_new_score >= avg_old_score else ''}{round(avg_new_score - avg_old_score, 1)} |")

# Count total unique source types across all questions
all_old_type_set = set()
all_new_type_set = set()
for c in all_comparisons:
    all_old_type_set.update(c["old_types"])
    all_new_type_set.update(c["new_types"])
lines.append(f"| Unike kildetyper (totalt) | {len(all_old_type_set)} | {len(all_new_type_set)} | {'+' if len(all_new_type_set) >= len(all_old_type_set) else ''}{len(all_new_type_set) - len(all_old_type_set)} |")

lines.append("")

# Eckhoff diversity analysis
lines.append("## Eckhoff-diversitetsanalyse")
lines.append("")
lines.append("Antall spørsmål med minst én kilde av hver type:")
lines.append("")
eckhoff_types = ["document", "court_ruling", "preparatory_work", "circular", "law_text", "regulation_text"]
lines.append("| Kildetype | Gammel | Ny |")
lines.append("|-----------|--------|-----|")
for t in eckhoff_types:
    old_count = sum(1 for c in all_comparisons if t in c["old_types"])
    new_count = sum(1 for c in all_comparisons if t in c["new_types"])
    marker = " ✅" if new_count > old_count else (" ⚠️" if new_count < old_count else "")
    lines.append(f"| {t} | {old_count}/10 | {new_count}/10{marker} |")

lines.append("")

# Detail per question
lines.append("## Detaljert sammenligning per spørsmål")
lines.append("")

for comp in all_comparisons:
    q = comp["q"]
    lines.append(f"### {q['id']}: {q['question']}")
    lines.append("")
    lines.append(f"**Overlap**: {comp['overlap_pct']}% — **Score**: {comp['old_avg']} → {comp['new_avg']}")
    lines.append("")

    # Top 5 old
    lines.append("**Topp 5 (gammel versjon):**")
    lines.append("")
    for i, r in enumerate(comp["old_results"][:5]):
        in_new = "✅" if r["id"] in comp["new_ids"] else "❌"
        lines.append(f"{i+1}. `{r['id']}` — score={r['relevance_score']}, type={r['type']} {in_new}")
        lines.append(f"   *{r['label']}*")
    lines.append("")

    # Top 5 new
    lines.append("**Topp 5 (ny versjon):**")
    lines.append("")
    for i, r in enumerate(comp["new_results"][:5]):
        in_old = "✅" if r["id"] in comp["old_ids"] else "🆕"
        lines.append(f"{i+1}. `{r['id']}` — score={r['relevance_score']}, type={r['type']} {in_old}")
        lines.append(f"   *{r['label']}*")
    lines.append("")

    # New finds
    if comp["only_new"]:
        lines.append(f"**Nye funn ({len(comp['only_new'])} dokumenter kun i ny versjon):**")
        for doc_id in comp["only_new"][:5]:
            nr = [r for r in comp["new_results"] if r["id"] == doc_id]
            if nr:
                lines.append(f"- `{doc_id}` ({nr[0]['type']}) — *{nr[0]['label']}*")
        if len(comp["only_new"]) > 5:
            lines.append(f"- ... og {len(comp['only_new']) - 5} til")
        lines.append("")

    # Lost
    if comp["only_old"]:
        lines.append(f"**Ikke lenger i topp ({len(comp['only_old'])} dokumenter kun i gammel):**")
        for doc_id in comp["only_old"][:5]:
            o = [r for r in comp["old_results"] if r["id"] == doc_id]
            if o:
                lines.append(f"- `{doc_id}` ({o[0]['type']}) — *{o[0]['label']}*")
        if len(comp["only_old"]) > 5:
            lines.append(f"- ... og {len(comp['only_old']) - 5} til")
        lines.append("")

    lines.append("---")
    lines.append("")

report = "\n".join(lines)
Path("research/compare_branches_report.md").parent.mkdir(exist_ok=True)
Path("research/compare_branches_report.md").write_text(report)
print(report)
