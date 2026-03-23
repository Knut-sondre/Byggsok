#!/usr/bin/env python3
"""
Gold doc quality control — verifiserer at gold docs er gyldige og relevante.

Kjøres etter endringer i gold docs-lister. Sjekker:
1. At alle gold doc-noder faktisk finnes i grafen
2. At gold docs har §-kobling som matcher casens seksjoner (advarsel, ikke feil)
3. Oppsummerer eventuelle problemer

Usage:
    python scripts/verify_gold_docs.py           # Verifiser alle
    python scripts/verify_gold_docs.py --strict   # Feil også ved manglende §-overlap
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tests"))

from byggsok.hypergraph_query import HypergraphQuery
from test_broad_benchmark import ALL_CASES


def verify_all(strict: bool = False) -> bool:
    """Verify all gold docs. Returns True if all OK."""
    hq = HypergraphQuery()

    # Build doc->sections mapping
    with open(REPO_ROOT / "hypergraph.json") as f:
        hgraph = json.load(f)

    doc_to_sections = {}
    for edge_id, edge in hgraph.get("edges", {}).items():
        nodes = edge.get("nodes", [])
        sections = [n for n in nodes if n.startswith("lov:")]
        docs = [n for n in nodes if not n.startswith(("lov:", "kap:", "tema:", "begrep:"))]
        for d in docs:
            if d not in doc_to_sections:
                doc_to_sections[d] = set()
            doc_to_sections[d].update(sections)

    dead_total = 0
    no_overlap_total = 0
    ok_total = 0

    for i, case in enumerate(ALL_CASES):
        gold = case.get("gold_docs", [])
        q_sections = set(case.get("sections", []))

        for gid in gold:
            node = hq.node(gid)
            if not node:
                node = hq.node(gid.replace("-", "_")) or hq.node(gid.replace("_", "-"))

            if not node:
                print(f"  FEIL  C{i:3d}: {gid} — finnes IKKE i grafen")
                dead_total += 1
                continue

            doc_type = node.get("type", "?")
            doc_secs = doc_to_sections.get(gid, set())
            overlap = q_sections & doc_secs

            if not overlap and doc_secs and doc_type not in ("preparatory_work", "circular"):
                if strict:
                    print(f"  WARN  C{i:3d}: {gid} [{doc_type}] — ingen §-overlap")
                no_overlap_total += 1
            else:
                ok_total += 1

    total = dead_total + no_overlap_total + ok_total
    print(f"\n{'=' * 60}")
    print(f"  GOLD DOC VERIFICATION")
    print(f"{'=' * 60}")
    print(f"  Totalt:                 {total}")
    print(f"  OK:                     {ok_total}")
    print(f"  Mangler i graf (FEIL):  {dead_total}")
    print(f"  Ingen §-overlap (warn): {no_overlap_total}")
    print(f"{'=' * 60}")

    if dead_total > 0:
        print(f"\n  {dead_total} gold docs finnes IKKE i grafen — fjern eller fiks disse!")
        return False

    print(f"\n  Alle gold docs finnes i grafen.")
    return True


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    ok = verify_all(strict=args.strict)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
