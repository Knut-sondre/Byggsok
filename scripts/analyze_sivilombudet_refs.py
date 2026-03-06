#!/usr/bin/env python3
"""Analyze sivilombudet files for law references and coverage.

Read-only analysis script — no side effects.

Reports:
  - Files with empty law_sections
  - Files with PBL-1985 references (and proposed PBL-2008 mapping)
  - Body-text paragraph refs not present in law_sections
  - Overall coverage: % files linked to at least one law paragraph
"""

from __future__ import annotations

import os
import re
import sys
import yaml
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SIVILOMBUDET_DIR = BASE_DIR / "data" / "tolkningsuttalelser" / "sivilombudet"

# PBL-1985 → PBL-2008 mapping (same as in build_hypergraph.py)
PBL_1985_TO_2008: dict[str, str] = {
    "7": "19-2",
    "14": "11-1",
    "15": "13-1",
    "20": "12-1",
    "23": "12-7",
    "25": "12-5",
    "26": "12-1",
    "27-1": "27-4",
    "27-2": "27-1",
    "30": "28-1",
    "31": "31-2",
    "33": "33-1",
    "63": "26-1",
    "64-c": "17-3",
    "65": "27-1",
    "66": "27-1",
    "67": "18-1",
    "69": "28-7",
    "70": "29-4",
    "74": "29-2",
    "84": "20-5",
    "87": "31-2",
    "88": "31-3",
    "93": "20-1",
    "94": "21-4",
    "95": "21-10",
    "96": "20-1",
    "109": "18-6",
    "113": "32-3",
}

# Regex for PBL-2008 style paragraph refs in body text
RE_PBL_BODY = re.compile(r"§\s*(\d{1,2}-\d{1,2})")


def parse_frontmatter(path: Path) -> tuple[dict | None, str]:
    """Return (frontmatter_dict, body_text) or (None, '') on failure."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return None, ""
    end = text.find("---", 3)
    if end < 0:
        return None, ""
    try:
        fm = yaml.safe_load(text[3:end])
    except yaml.YAMLError:
        return None, ""
    body = text[end + 3:]
    return fm, body


def analyze() -> None:
    files = sorted(SIVILOMBUDET_DIR.rglob("*.md"))
    total = 0
    empty_ls: list[str] = []
    no_ls: list[str] = []
    pbl1985_refs: list[tuple[str, str, str]] = []  # (path, old_ref, mapped)
    body_only_refs: list[tuple[str, list[str]]] = []  # (path, refs_in_body_not_in_fm)
    linked = 0

    for f in files:
        fm, body = parse_frontmatter(f)
        if not fm or fm.get("type") != "tolkningsuttalelse":
            continue
        total += 1

        ls = fm.get("law_sections")
        rel_path = str(f.relative_to(BASE_DIR))

        if ls is None:
            no_ls.append(rel_path)
            continue

        if ls == []:
            empty_ls.append(rel_path)
            continue

        # Track linked files
        has_link = False
        fm_sections: set[str] = set()
        for ref in ls:
            if ref.startswith("pbl-"):
                sec = ref[4:]
                if "-" not in sec:
                    # PBL-1985 reference
                    mapped = PBL_1985_TO_2008.get(sec, "?")
                    pbl1985_refs.append((rel_path, ref, mapped))
                    has_link = True  # will be mapped by build_hypergraph
                    fm_sections.add(mapped)
                else:
                    has_link = True
                    fm_sections.add(sec)
            elif ref.startswith(("sak10-", "tek17-")):
                has_link = True

        if has_link:
            linked += 1

        # Check body text for refs not in frontmatter
        body_refs = set(RE_PBL_BODY.findall(body))
        missing = sorted(body_refs - fm_sections)
        if missing:
            body_only_refs.append((rel_path, missing))

    # --- Report ---
    print("=" * 70)
    print("SIVILOMBUDET LOVHENVISNINGS-ANALYSE")
    print("=" * 70)

    print(f"\nTotalt antall sivilombudet-filer: {total}")
    print(f"Filer koblet til minst én lovparagraf: {linked} ({100*linked//total}%)")
    print(f"Filer med tom law_sections []: {len(empty_ls)}")
    print(f"Filer uten law_sections-felt: {len(no_ls)}")

    if no_ls:
        print(f"\n--- Filer uten law_sections-felt ({len(no_ls)}) ---")
        for p in no_ls:
            print(f"  {p}")

    if empty_ls:
        print(f"\n--- Filer med tom law_sections [] ({len(empty_ls)}) ---")
        for p in empty_ls:
            print(f"  {p}")

    if pbl1985_refs:
        print(f"\n--- PBL-1985-referanser ({len(pbl1985_refs)}) ---")
        for path, old, mapped in pbl1985_refs:
            print(f"  {path}: {old} → pbl-{mapped}")

    if body_only_refs:
        print(f"\n--- §-referanser i brødtekst som mangler i frontmatter ({len(body_only_refs)} filer) ---")
        for path, refs in body_only_refs[:20]:
            print(f"  {path}: {', '.join('§ ' + r for r in refs)}")
        if len(body_only_refs) > 20:
            print(f"  ... og {len(body_only_refs) - 20} filer til")

    frakoblet = len(empty_ls) + len(no_ls) + (total - linked - len(empty_ls) - len(no_ls))
    print(f"\n--- Oppsummering ---")
    print(f"  Frakoblede dokumenter (ingen lovkobling): {total - linked}")
    print(f"  PBL-1985-referanser som vil bli mappet: {len(pbl1985_refs)}")
    print(f"  Dekningsgrad etter mapping: {linked}/{total} = {100*linked//total}%")


if __name__ == "__main__":
    analyze()
