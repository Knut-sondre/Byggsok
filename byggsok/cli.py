#!/usr/bin/env python3
"""
Command-line interface for querying the Byggsok hypergraph.

Usage:
    python -m byggsok.cli section 29-4
    python -m byggsok.cli theme dispensasjon
    python -m byggsok.cli search --section 29-4 --theme avstand-hovedregel
    python -m byggsok.cli doc 24_797
    python -m byggsok.cli chapter pbl-20
    python -m byggsok.cli related 24_797
    python -m byggsok.cli analyze 19-2
    python -m byggsok.cli analyze --theme dispensasjon
    python -m byggsok.cli gaps
    python -m byggsok.cli stats
"""

from __future__ import annotations

import argparse
import sys
import textwrap

from byggsok.hypergraph_query import HypergraphQuery


def _trunc(text: str, max_len: int = 80) -> str:
    return text[:max_len - 1] + "…" if len(text) > max_len else text


def cmd_section(hg: HypergraphQuery, args: argparse.Namespace) -> None:
    result = hg.lookup_section(args.section)
    if not result:
        print(f"Fant ikke paragraf: {args.section}")
        sys.exit(1)

    print(f"\n  {result['label']}")
    if result.get("title"):
        print(f"  {result['title']}")
    if result.get("chapter_node"):
        ch = result["chapter_node"]
        print(f"  Kapittel: {ch['label']} — {ch['title']}")

    docs = result.get("documents", [])
    print(f"\n  Tolkningsuttalelser ({len(docs)}):")
    for doc in docs:
        year = doc.get("year", "?")
        label = _trunc(doc.get("label", doc["id"]), 70)
        print(f"    [{year}] {label}")

    themes = result.get("themes", [])
    if themes:
        print(f"\n  Temaer:")
        for t in themes:
            print(f"    • {t['label']}")

    concepts = result.get("concepts", [])
    if concepts:
        print(f"\n  Begreper:")
        for c in concepts:
            print(f"    • {c['label']}")
    print()


def cmd_theme(hg: HypergraphQuery, args: argparse.Namespace) -> None:
    result = hg.lookup_theme(args.theme)
    if not result:
        # List all themes
        print("\n  Tilgjengelige temaer:")
        for t in hg.themes():
            tid = t["id"].replace("tema:", "")
            print(f"    {tid:30s} {t['label']}")
        print()
        return

    print(f"\n  {result['label']}")
    if result.get("description"):
        print(f"  {result['description']}")

    docs = result.get("documents", [])
    print(f"\n  Tolkningsuttalelser ({len(docs)}):")
    for doc in docs:
        year = doc.get("year", "?")
        label = _trunc(doc.get("label", doc["id"]), 70)
        print(f"    [{year}] {label}")

    sections = result.get("sections", [])
    if sections:
        print(f"\n  Refererte paragrafer ({len(sections)}):")
        for s in sections:
            title = s.get("title", "")
            print(f"    {s['label']:20s} {title}")
    print()


def cmd_search(hg: HypergraphQuery, args: argparse.Namespace) -> None:
    results = hg.search(
        section=args.section,
        theme=args.theme,
        concept=args.concept,
        law=args.law,
        year_from=args.year_from,
        year_to=args.year_to,
        text=args.text,
    )
    print(f"\n  Søkeresultater ({len(results)} treff):")
    for doc in results:
        year = doc.get("year", "?")
        theme = doc.get("theme", "")
        label = _trunc(doc.get("label", doc["id"]), 60)
        print(f"    [{year}] {theme:25s} {label}")
    print()


def cmd_doc(hg: HypergraphQuery, args: argparse.Namespace) -> None:
    result = hg.lookup_document(args.doc_id)
    if not result:
        print(f"Fant ikke dokument: {args.doc_id}")
        sys.exit(1)

    print(f"\n  {result.get('label', result['id'])}")
    print(f"  Referanse: {result.get('reference', '?')}")
    print(f"  Dato:      {result.get('date', '?')}")
    if result.get("source"):
        print(f"  Kilde:     {result['source']}")

    sections = result.get("sections", [])
    if sections:
        print(f"\n  Refererte paragrafer ({len(sections)}):")
        for s in sections:
            title = s.get("title", "")
            print(f"    {s['label']:20s} {title}")

    themes = result.get("theme_nodes", [])
    if themes:
        print(f"\n  Tema: {', '.join(t['label'] for t in themes)}")

    concepts = result.get("concepts", [])
    if concepts:
        print(f"\n  Begreper:")
        for c in concepts:
            print(f"    • {c['label']}")

    xrefs = result.get("cross_references_resolved", [])
    if xrefs:
        print(f"\n  Kryssreferanser ({len(xrefs)}):")
        for x in xrefs:
            print(f"    → {_trunc(x.get('label', x['id']), 70)}")
    print()


def cmd_chapter(hg: HypergraphQuery, args: argparse.Namespace) -> None:
    result = hg.lookup_chapter(args.chapter)
    if not result:
        print(f"Fant ikke kapittel: {args.chapter}")
        sys.exit(1)

    print(f"\n  {result['label']} — {result['title']}")
    if result.get("part_title"):
        print(f"  Del {result.get('part')}: {result['part_title']}")
    print(f"  Totalt {result['total_documents']} tolkningsuttalelser")

    print(f"\n  Paragrafer:")
    for s in result.get("section_nodes", []):
        doc_count = s.get("document_count", 0)
        title = s.get("title", "")
        marker = f"({doc_count})" if doc_count else "  —"
        print(f"    {s['label']:20s} {marker:>5s}  {title}")
    print()


def cmd_related(hg: HypergraphQuery, args: argparse.Namespace) -> None:
    results = hg.related_documents(args.doc_id)
    if not results:
        print(f"Ingen relaterte dokumenter for: {args.doc_id}")
        return

    print(f"\n  Relaterte dokumenter ({len(results)}):")
    for doc in results:
        score = doc.get("relevance_score", 0)
        year = doc.get("year", "?")
        label = _trunc(doc.get("label", doc["id"]), 60)
        print(f"    [{year}] (score: {score:.3f}) {label}")
    print()


def cmd_gaps(hg: HypergraphQuery, args: argparse.Namespace) -> None:
    law = args.law or "pbl"
    gaps = hg.coverage_gaps(law)
    print(f"\n  Paragrafer uten tolkningsuttalelser ({law}, {len(gaps)} stk):")
    for s in gaps:
        title = s.get("title", "")
        print(f"    {s['label']:20s} {title}")
    print()


def cmd_analyze(hg: HypergraphQuery, args: argparse.Namespace) -> None:
    from byggsok.methodology import EckhoffAnalysis

    ea = EckhoffAnalysis(hg)

    if args.theme:
        result = ea.analyze_theme(args.theme)
    elif args.section:
        result = ea.analyze_section(args.section)
    else:
        print("Oppgi enten paragraf eller --theme")
        sys.exit(1)

    if args.json:
        import json
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        return

    # Human-readable output
    print(f"\n  {result.context}")
    print(f"  {'─' * len(result.context)}")
    print(f"  Metode: Eckhoffs rettskildelære (komplett)")
    print(f"  Kilder: {result.total_sources} dokumenter\n")

    # Warning flags (shown prominently at the top)
    if result.flagging:
        for flag in result.flagging:
            print(f"  ⚠ {flag}")
        print()

    # Discretion type
    if result.discretion:
        print(f"  Skjønnstype: {result.discretion.label_no}")
        print(f"  Prøvingsintensitet: {result.discretion.review_intensity}")
        print(f"  {result.discretion.guidance}")
        print()

    # Legalitetsprinsippet
    if result.legalitet and result.legalitet.is_inngrepshjemmel:
        print(f"  Legalitetsprinsippet: {result.legalitet.description}")
        print(f"  Strenghet: {result.legalitet.severity}")
        print(f"  {result.legalitet.interpretation_rule}")
        print()

    # Source factors
    for factor_id, fg in result.factors.items():
        if fg.coverage == "missing":
            print(f"  {fg.factor.rank}. {fg.factor.label_no:25s}  — ingen kilder")
            continue

        binding = "bindende" if fg.factor.binding else "ikke bindende"
        print(f"  {fg.factor.rank}. {fg.factor.label_no:25s}  ({binding}, {len(fg.sources)} kilder)")
        for src in fg.sources[:5]:  # Show max 5 per factor
            weight_bar = "█" * int(src.practical_weight * 10)
            date_str = src.date[:4] if src.date else "?"
            print(f"      [{date_str}] {weight_bar:10s}  {_trunc(src.label, 55)}")
            print(f"             {src.category.label_no}")
        if len(fg.sources) > 5:
            print(f"      ... og {len(fg.sources) - 5} flere")
        print()

    # Six-step algorithm
    print(f"  Beslutningsalgoritme (Eckhoffs 6 trinn):")
    print(f"  {'─' * 45}")
    for step in result.algorithm_steps:
        status_icon = {"completed": "+", "needs_human": "?", "not_applicable": "-"}
        icon = status_icon.get(step.status, " ")
        print(f"    [{icon}] Trinn {step.step}: {step.label_no}")
        if step.status == "needs_human":
            # Show guidance for steps that need human input
            guidance_lines = textwrap.wrap(step.guidance, width=60)
            for line in guidance_lines:
                print(f"        {line}")
    print()

    # Available interpretation types
    if result.available_interpretations:
        from byggsok.methodology import INTERPRETATION_TYPES
        print(f"  Tilgjengelige tolkningsresultater:")
        for iid in result.available_interpretations:
            itype = INTERPRETATION_TYPES[iid]
            print(f"    - {itype.label_no}")
        print()

    # Confidence
    print(f"  Konfidensgrad: {result.confidence.grade} ({result.confidence.label_no})")
    print(f"  {result.confidence.rationale}")

    # Gaps
    if result.gaps:
        gap_labels = [result.factors[g].factor.label_no for g in result.gaps]
        print(f"\n  Dekningshull: {', '.join(gap_labels)}")

    # Temporal conflicts
    if result.conflicts:
        print(f"\n  Temporale konflikter ({len(result.conflicts)}):")
        for c in result.conflicts:
            print(f"    ! {c.description}")

    # Normative collisions
    if result.collisions:
        from byggsok.methodology import COLLISION_PRINCIPLES
        print(f"\n  Normative kollisjoner ({len(result.collisions)}):")
        for c in result.collisions:
            principle = COLLISION_PRINCIPLES.get(c.principle)
            latin = f" ({principle.latin})" if principle else ""
            print(f"    ! {c.description}{latin}")

    print()


def cmd_stats(hg: HypergraphQuery, _args: argparse.Namespace) -> None:
    print()
    print(hg.summary())

    print("\n  Temafordeling:")
    for theme, count in hg.theme_distribution().items():
        bar = "█" * count
        print(f"    {theme:30s} {count:3d}  {bar}")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="byggsok",
        description="Spør hypergrafen over norsk byggesakslovgivning",
    )
    sub = parser.add_subparsers(dest="command")

    # section
    p = sub.add_parser("section", aliases=["s", "§"], help="Slå opp en paragraf")
    p.add_argument("section", help="Paragrafnummer, f.eks. 29-4 eller sak10§4-1")

    # theme
    p = sub.add_parser("theme", aliases=["t"], help="Vis tema")
    p.add_argument("theme", nargs="?", default=None, help="Tema-ID, f.eks. dispensasjon")

    # search
    p = sub.add_parser("search", aliases=["q"], help="Kombinert søk")
    p.add_argument("--section", "-s", help="Paragraffilter")
    p.add_argument("--theme", "-t", help="Temafilter")
    p.add_argument("--concept", "-c", help="Begrepsfilter")
    p.add_argument("--law", "-l", help="Lovkilde (pbl, sak10)")
    p.add_argument("--year-from", help="Fra år (inklusiv)")
    p.add_argument("--year-to", help="Til år (inklusiv)")
    p.add_argument("--text", help="Fritekst i tittel")

    # doc
    p = sub.add_parser("doc", aliases=["d"], help="Vis dokument")
    p.add_argument("doc_id", help="Dokument-ID, f.eks. 24_797")

    # chapter
    p = sub.add_parser("chapter", aliases=["kap"], help="Vis kapittel")
    p.add_argument("chapter", help="Kapittel-ID, f.eks. pbl-20")

    # related
    p = sub.add_parser("related", aliases=["r"], help="Finn relaterte dokumenter")
    p.add_argument("doc_id", help="Dokument-ID")

    # analyze (Eckhoff methodology)
    p = sub.add_parser("analyze", aliases=["a"], help="Eckhoff-analyse av rettskilder")
    p.add_argument("section", nargs="?", default=None,
                   help="Paragrafnummer, f.eks. 19-2")
    p.add_argument("--theme", "-t", help="Analyser tema i stedet for paragraf")
    p.add_argument("--json", action="store_true",
                   help="Skriv ut som JSON (for maskinlesing)")

    # gaps
    p = sub.add_parser("gaps", help="Vis paragrafer uten tolkningsuttalelser")
    p.add_argument("--law", "-l", default="pbl", help="Lovkilde (standard: pbl)")

    # stats
    sub.add_parser("stats", help="Vis statistikk")

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(0)

    hg = HypergraphQuery()

    commands = {
        "section": cmd_section, "s": cmd_section, "§": cmd_section,
        "theme": cmd_theme, "t": cmd_theme,
        "search": cmd_search, "q": cmd_search,
        "doc": cmd_doc, "d": cmd_doc,
        "chapter": cmd_chapter, "kap": cmd_chapter,
        "related": cmd_related, "r": cmd_related,
        "analyze": cmd_analyze, "a": cmd_analyze,
        "gaps": cmd_gaps,
        "stats": cmd_stats,
    }
    commands[args.command](hg, args)


if __name__ == "__main__":
    main()
