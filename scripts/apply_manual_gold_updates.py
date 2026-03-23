#!/usr/bin/env python3
"""
Apply manually reviewed gold doc updates.

Each decision has been made by reading the document title/content
and evaluating whether it directly addresses the question's legal issue.

Criteria:
- ADD: document title directly addresses the question's section(s) and topic
- REMOVE: node doesn't exist in graph (dead gold doc)
- SKIP: generic forarbeider (Ot.prp. 45), off-topic docs, too-generic rundskriv
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# ══════════════════════════════════════════════════════════════════
#  MANUAL DECISIONS — each addition reviewed for direct relevance
# ══════════════════════════════════════════════════════════════════

# Gold docs to REMOVE (dead nodes — don't exist in graph)
# Only verified dead doc: dok:data:prop-64-l-2020-2021 (wrong prefix, real ID is data:prop-64-l-2020-2021)
REMOVE = {
    96: ["dok:data:prop-64-l-2020-2021"],  # wrong prefix — fix to data:prop-64-l-2020-2021
}
# Note: We also ADD the corrected ID in ADDITIONS[96]

# Gold docs to ADD — each one manually verified as directly relevant
ADDITIONS = {
    # C0: bortfall av tillatelse (§21-9) — add KDD about §21-9 bortfall
    0: ["dok:data:kdd-2019-19-3602-3"],  # §21-9 - Om bortfall av tillatelse

    # C1: lekestue søknadsplikt (§20-5/SAK10§4-1)
    1: [
        "dok:data:kdd-2017-17-1339-2",  # unntak fra søknadsplikt, garasje, tilbygg, veranda
        "dok:data:kdd-2022-22-6368-4",  # garasje frittliggende SAK10 §4-1
    ],

    # C2: VA-tilknytning (§27-1/27-2/27-3)
    2: [
        "dok:data:kdd-2011-11-312-2",   # §27-1-27-3 VA tilknytning
        "dok:data:kdd-2022-22-5570-2",  # §21-6/§27-1/27-2/27-4 krav til VA
    ],

    # C4: strandsone dispensasjon — lovkommentar §1-8 (max 8 gold, already 7)
    4: ["lovkommentar:pbl§1-8"],

    # C5: tiltaksklasse/ansvarsrett (SAK10 §9-3/§9-4)
    5: [
        "data:prop-122-l-2009-2010",    # forarbeid om ansvarsrett/tiltaksklasser
        "data:hr-2017-1834-a",          # Bori II — ansvarlig utførende
    ],

    # C8: gjerde/avstand (§29-4)
    8: [
        "data:lf-2012-071027",              # plassering byggverk, fritt skjønn §29-4
        "dok:data:kdd-2022-22-6331-4",  # §29-4/SAK§4-1 måling avstand
    ],

    # C13: sesongbaserte midlertidige tiltak (§20-1/§20-5/§30-5)
    13: ["dok:data:sak10-id2960743"],  # §4-2 konstruksjoner på byggeplass

    # C15: strandsone-dispensasjon (§1-8/§19-2) — Eckhoff
    15: [
        "lovkommentar:pbl§1-8",
        "lovkommentar:pbl§19-2",
        "data:la-2019-8060",        # sjøbod strandsone — presedenseffekt
        "data:la-2022-95573",       # etterhåndsgodkjennelse strandsone
    ],

    # C16: avstandskrav dispensasjon (§29-4/§19-2) — Eckhoff
    16: [
        "lovkommentar:pbl§19-2",
        "dok:data:kdd-2022-22-6331-4",  # §29-4 måling avstand frittliggende
        "data:le-2010-201599",          # avstandskrav nabogrense — fritt skjønn
    ],

    # C17: søknadsplikt bod (§20-5/SAK10§4-1) — Eckhoff
    17: ["dok:data:kdd-2017-17-5042-2"],  # §29-4 "lignende mindre tiltak"

    # C18: ulovlighetsoppfølging (§32-1/§32-3) — Eckhoff
    18: [
        "dok:data:kdd-2024-24-183-4",  # §32-3 pålegg ferdigattest
        "dok:data:somb-2017-3924",     # manglende oppfølging ulovlig mur
        "data:rt-2002-209",            # Sæther-dommen — forholdsmessighet
    ],

    # C19: bruksendring kontor→bolig (§20-1/§31-2) — Eckhoff
    19: [
        "dok:data:kdd-2023-23-2680-2",  # §20-1 sammenføyning bruksenheter
        "dok:data:kdd-2014-14-7093-2",  # §20-1 bruksendring/midlertidig brukstillatelse
    ],

    # C20-C24: chapter cases — lovkommentarer for eksakte paragrafer
    20: ["lovkommentar:pbl§2-1", "lovkommentar:pbl§2-3"],
    21: ["lovkommentar:pbl§3-3", "lovkommentar:pbl§3-5"],
    22: ["lovkommentar:pbl§4-2", "lovkommentar:pbl§4-3"],
    23: ["lovkommentar:pbl§5-1", "lovkommentar:pbl§5-4"],
    24: ["lovkommentar:pbl§6-1", "lovkommentar:pbl§6-3"],

    # C26: regional plan (§8-1/§8-5)
    26: [
        "lovkommentar:pbl§8-1",
        "lovkommentar:pbl§8-5",
        "data:prop-169-l-2020-2021",  # forarbeid om regional plan endringer
    ],

    # C27: interkommunalt (§9-1)
    27: ["lovkommentar:pbl§9-1"],

    # C29-C30: kommuneplan og reguleringsplan
    29: ["lovkommentar:pbl§11-6", "lovkommentar:pbl§11-7"],
    30: ["lovkommentar:pbl§12-4", "lovkommentar:pbl§12-7"],

    # C31: midlertidig forbud (§13-1)
    31: [
        "dok:data:somb-2009-196",   # byggesak på eiendom rammet av forbud
        "dok:data:somb-2007-2067",  # behandling i påvente av forbud
    ],

    # C32-C33: KU og ekspropriasjon
    32: ["lovkommentar:pbl§14-1", "lovkommentar:pbl§14-2"],
    33: ["lovkommentar:pbl§15-2", "data:rt-2003-764"],  # reguleringsgaranti

    # C34: utbyggingsavtaler
    34: ["data:hr-2021-2364-a"],  # utbyggingsavtaler bristende forutsetninger

    # C36: refusjon (§18-3/18-4)
    36: [
        "data:h-01-06-opparbeidelse",       # opparbeidingsreglene
        "dok:data:kdd-2023-23-2595-4",  # §§18-3/18-1 refusjonskrav
    ],

    # C38: ansvarsrett (§23-1/24-1)
    38: ["dok:data:sak10-id2668777"],  # §13-5 fratakelse ansvarsrett

    # C40: tilsyn (§25-1/25-2)
    40: ["data:lb-2009-6346"],  # erstatning manglende kontroll

    # C41: fradeling (§20-1/26-1) — after removing dead doc
    41: ["data:prop-115-l-2024-2025"],  # matrikkel/fradeling endringer

    # C43: overgangsbestemmelser (§34-1/34-2)
    43: ["dok:data:somb-2011-2413"],  # overgangsbestemmelsene ved endring

    # C44: ikrafttreden (ingen gold docs)
    44: [
        "data:prop-122-l-2009-2010",    # endringer i pbl byggesaksdelen
        "data:h-6-17-lovendringer",     # ikrafttreden lovendringer
    ],

    # C46-C60: reguleringsplan-cases — lovkommentarer
    46: ["lovkommentar:pbl§12-1"],
    47: ["lovkommentar:pbl§11-6", "lovkommentar:pbl§12-4"],
    48: ["lovkommentar:pbl§1-8"],  # strandsone tilbygg
    49: ["lovkommentar:pbl§11-7", "lovkommentar:pbl§19-2"],  # LNF dispensasjon
    50: ["lovkommentar:pbl§11-7", "lovkommentar:pbl§11-8"],  # framtidig boligområde
    51: ["lovkommentar:pbl§11-5"],  # omregulere LNF
    52: ["lovkommentar:pbl§12-4", "lovkommentar:pbl§19-2"],  # flatt tak dispensasjon
    53: ["lovkommentar:pbl§12-4", "lovkommentar:pbl§15-2"],  # vei gjennom tomt
    54: ["lovkommentar:pbl§12-7"],  # rehabilitere bevart hus
    55: ["lovkommentar:pbl§12-4", "lovkommentar:pbl§12-7"],  # takfarge planbestemmelse
    56: ["lovkommentar:pbl§12-7", "data:prop-115-l-2024-2025"],  # dele tomt + matrikkel
    57: ["lovkommentar:pbl§12-1"],  # 10 eneboliger plankrav
    58: ["lovkommentar:pbl§12-4"],  # gammel plan utbyggingsrett
    59: ["lovkommentar:pbl§19-2", "lovkommentar:pbl§12-7"],  # parkering dispensasjon
    60: ["lovkommentar:pbl§19-2", "lovkommentar:pbl§12-14"],  # dispensasjon flere punkter

    # C62: dispensasjon statsforvalter
    62: ["lovkommentar:pbl§19-2", "lovkommentar:pbl§19-4"],

    # C63: terrasse ulovlig — after removing dead doc
    63: ["lovkommentar:pbl§19-2"],

    # C66: kafé bruksendring
    66: ["dok:data:kdd-2015-15-1439-2"],  # hyblifisering og bruksendring

    # C67: rive garasje
    67: ["dok:data:kdd-2022-22-6368-4"],  # garasje frittliggende SAK10 §4-1

    # C70: støttemur (§29-4)
    70: ["data:le-2015-186577"],  # veranda på støttemur — nytt tiltak §29-4

    # C74: tidsfrister
    74: [
        "dok:data:kdd-2016-16-2572-2",       # §21-7 tidsfrist søknad endring
        "data:h-13-04-tidsfrister-sanksjoner",  # rundskriv tidsfrister
    ],

    # C75: mangelfull søknad
    75: ["dok:data:kdd-2022-22-1354-2"],  # §21-7/SAK10 §7-1/7-2 beregning tid

    # C76-C77: klage
    76: ["lovkommentar:pbl§1-9"],  # klage §1-9
    77: ["lovkommentar:pbl§1-9"],  # klage på vedtak

    # C79: avløp minirenseanlegg
    79: [
        "data:h-01-06-opparbeidelse",     # opparbeidingsreglene
        "dok:data:somb-2018-3058",    # anleggsbidrag avløpsanlegg
        "dok:data:somb-2014-3195",    # krav VA tilknytning
    ],

    # C80: adkomst (§27-4)
    80: ["dok:data:kdd-2020-20-3814-4"],  # §27-4 krav til atkomst

    # C81: privat VA → offentlig
    81: [
        "dok:data:kdd-2011-11-312-2",  # §27-1-27-3 VA tilknytning
        "dok:data:kdd-2022-22-732-2",  # §18-1 VA opparbeiding
    ],

    # C83: skraphaug (§28-2)
    83: ["dok:data:kdd-2013-13-1048-2"],  # §31-3 pålegg sikring/riving

    # C84: skygging nabo (§29-1/29-2)
    84: [
        "dok:data:kdd-2022-22-4185-2",  # §29-1/29-2/29-4 relevante krav tilbygg
        "dok:data:kdd-2017-17-402-8",   # §29-2 omgjøring klagesak
    ],

    # C85: estetikk avslag (§29-1/29-2)
    85: ["dok:data:kdd-2017-17-402-8"],  # §29-2 estetikk

    # C87: anneks brannkrav (§29-4/TEK17§11-6)
    87: ["data:h-8-15-avstandskrav"],  # §29-4 plassering, høyde, avstand

    # C89: lekkasje ansvar (§23-1/24-1)
    89: ["dok:data:kdd-2016-16-1798-2"],  # ansvarsrett selvbygger

    # C96: lovlig da bygd (§31-1) — fix wrong prefix on forarbeid
    96: ["data:prop-64-l-2020-2021"],  # corrected ID (removed dok: prefix)
}


def find_gold_docs_in_file(source: str) -> list[dict]:
    """Find all gold_docs blocks and their positions."""
    pattern = re.compile(
        r'("gold_docs":\s*\[)(.*?)(\],?)',
        re.DOTALL
    )
    blocks = []
    for m in pattern.finditer(source):
        line_start = source.rfind('\n', 0, m.start()) + 1
        indent = ' ' * (m.start() - line_start)
        # Parse existing IDs
        content = m.group(2)
        ids = re.findall(r'"([^"]+)"', content)
        blocks.append({
            'start': m.start(),
            'end': m.end(),
            'indent': indent,
            'ids': ids,
        })
    return blocks


def format_gold_docs(ids: list[str], indent: str) -> str:
    """Format gold_docs list as Python source."""
    if not ids:
        return '"gold_docs": [],'
    inner = indent + "    "
    lines = ['"gold_docs": [']
    for doc_id in ids:
        lines.append(f'{inner}"{doc_id}",')
    lines.append(f'{indent}],')
    return '\n'.join(lines)


def apply_to_file(filepath: Path, case_offset: int, n_cases: int):
    """Apply updates to a single file."""
    source = filepath.read_text()
    blocks = find_gold_docs_in_file(source)

    if len(blocks) < n_cases:
        print(f"  WARNING: Expected {n_cases} blocks, found {len(blocks)} in {filepath.name}")
        n_cases = len(blocks)

    changes = 0
    for i in reversed(range(n_cases)):
        global_idx = case_offset + i
        block = blocks[i]
        current_ids = list(block['ids'])
        new_ids = list(current_ids)

        # Remove dead docs
        if global_idx in REMOVE:
            for rid in REMOVE[global_idx]:
                # Try exact match and normalized variants
                for variant in [rid, rid.replace("-", "_"), rid.replace("_", "-")]:
                    if variant in new_ids:
                        new_ids.remove(variant)

        # Add new docs (max 8 total)
        if global_idx in ADDITIONS:
            for aid in ADDITIONS[global_idx]:
                if aid not in new_ids and len(new_ids) < 8:
                    new_ids.append(aid)

        if new_ids != current_ids:
            new_text = format_gold_docs(new_ids, block['indent'])
            source = source[:block['start']] + new_text + source[block['end']:]
            changes += 1
            delta = len(new_ids) - len(current_ids)
            print(f"  C{global_idx:3d}: {len(current_ids)}→{len(new_ids)} ({delta:+d})")

    filepath.write_text(source)
    print(f"  {filepath.name}: {changes} cases updated")


def main():
    print("Applying manually reviewed gold doc updates...\n")

    # File 1: test_methodology_comparison.py — cases 0-9
    comp_file = REPO_ROOT / "tests" / "test_methodology_comparison.py"
    print(f"--- {comp_file.name} (cases 0-9) ---")
    apply_to_file(comp_file, case_offset=0, n_cases=10)

    # File 2: test_broad_benchmark.py — cases 10-102
    broad_file = REPO_ROOT / "tests" / "test_broad_benchmark.py"
    print(f"\n--- {broad_file.name} (cases 10-102) ---")
    apply_to_file(broad_file, case_offset=10, n_cases=93)

    # Verify files still parse
    print("\nVerifying...")
    sys.path.insert(0, str(REPO_ROOT / "tests"))
    try:
        import importlib
        if "test_methodology_comparison" in sys.modules:
            del sys.modules["test_methodology_comparison"]
        if "test_broad_benchmark" in sys.modules:
            del sys.modules["test_broad_benchmark"]
        from test_methodology_comparison import COMPARISON_CASES
        from test_broad_benchmark import ALL_CASES
        total = sum(len(c.get("gold_docs", [])) for c in ALL_CASES)
        print(f"  ALL_CASES: {len(ALL_CASES)} cases, {total} total gold docs")
        print(f"  COMPARISON_CASES: {len(COMPARISON_CASES)} cases")
    except Exception as e:
        print(f"  ERROR: {e}")
        sys.exit(1)

    # Stats
    total_removed = sum(len(v) for v in REMOVE.values())
    total_added = sum(len(v) for v in ADDITIONS.values())
    print(f"\n  Fjernet: {total_removed} døde gold docs")
    print(f"  Lagt til: {total_added} manuelt vurderte gold docs")
    print(f"  Cases med endringer: {len(set(list(REMOVE.keys()) + list(ADDITIONS.keys())))}")


if __name__ == "__main__":
    main()
