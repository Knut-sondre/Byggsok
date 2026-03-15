#!/usr/bin/env python3
"""
Systematisk sammenligning av fire strategier for forarbeider-innholdsrelevans.

Alternativ A: Per-kapittel BM25-splitting (nåværende implementasjon)
Alternativ B: §-segmentert passage-ekstraksjon fra forarbeidstekst
Alternativ C: Conclusions-mapping (§ → curated conclusion)
Alternativ B+C: Kombinert — conclusions + passage-ekstraksjon

Måler: Gitt et spørsmål om en spesifikk §, hvor relevant er innholdet
vi henter fra forarbeidene?

Metrikker:
1. Innholdspresisjon: Inneholder det returnerte innholdet den riktige §-en?
2. Innholdsfokus: Hvor mye av innholdet er relevant vs. støy?
3. Innholdskvalitet: Er det legislative formål/begrunnelse?
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import yaml


# ── Test cases: query → expected § and chapter ──
# Each case has a question, target sections, and keywords
TEST_CASES = [
    {
        "name": "Søknadsplikt tiltak",
        "sections": ["lov:pbl§20-1"],
        "keywords": ["søknadsplikt", "tiltak", "byggesak"],
        "expected_chapter": "20",
        "forarbeid": "ot-prp-45-2007-2008",
    },
    {
        "name": "Ansvarlig søker",
        "sections": ["lov:pbl§22-3"],
        "keywords": ["ansvarlig", "søker", "foretak"],
        "expected_chapter": "22",
        "forarbeid": "ot-prp-45-2007-2008",
    },
    {
        "name": "Ferdigattest",
        "sections": ["lov:pbl§21-10"],
        "keywords": ["ferdigattest", "midlertidig", "brukstillatelse"],
        "expected_chapter": "21",
        "forarbeid": "ot-prp-45-2007-2008",
    },
    {
        "name": "Tilsyn",
        "sections": ["lov:pbl§25-1"],
        "keywords": ["tilsyn", "kommunalt", "byggesak"],
        "expected_chapter": "25",
        "forarbeid": "ot-prp-45-2007-2008",
    },
    {
        "name": "Ulovlighetsoppfølging",
        "sections": ["lov:pbl§32-1"],
        "keywords": ["ulovlighetsoppfølging", "pålegg", "overtredelse"],
        "expected_chapter": "32",
        "forarbeid": "ot-prp-45-2007-2008",
    },
    {
        "name": "Avstand nabogrense",
        "sections": ["lov:pbl§29-4"],
        "keywords": ["avstand", "nabogrense", "plassering"],
        "expected_chapter": "29",
        "forarbeid": "ot-prp-45-2007-2008",
    },
    {
        "name": "Kontroll",
        "sections": ["lov:pbl§24-1"],
        "keywords": ["kontroll", "uavhengig", "kontrollør"],
        "expected_chapter": "24",
        "forarbeid": "ot-prp-45-2007-2008",
    },
    {
        "name": "Nabovarsling",
        "sections": ["lov:pbl§21-3"],
        "keywords": ["nabovarsel", "nabovarsling", "naboer"],
        "expected_chapter": "21",
        "forarbeid": "ot-prp-45-2007-2008",
    },
    {
        "name": "Reguleringsplan",
        "sections": ["lov:pbl§12-1"],
        "keywords": ["reguleringsplan", "områderegulering", "detaljregulering"],
        "expected_chapter": "12",
        "forarbeid": "ot-prp-32-2007-2008-plandelen",
    },
    {
        "name": "Dispensasjon",
        "sections": ["lov:pbl§19-2"],
        "keywords": ["dispensasjon", "unntak", "vilkår"],
        "expected_chapter": "19",
        "forarbeid": "ot-prp-32-2007-2008-dispensasjon",
    },
    {
        "name": "Konsekvensutredning",
        "sections": ["lov:pbl§4-2"],
        "keywords": ["konsekvensutredning", "planforslag"],
        "expected_chapter": "4",
        "forarbeid": "ot-prp-32-2007-2008-plandelen",
    },
    {
        "name": "Strandsone",
        "sections": ["lov:pbl§1-8"],
        "keywords": ["strandsone", "100-metersbeltet", "byggeforbud"],
        "expected_chapter": "1",
        "forarbeid": "ot-prp-32-2007-2008-plandelen",
    },
]

_RE_SECTION = re.compile(r"§\s*(\d+[-–]\d+)")
_RE_HEADING = re.compile(r"^#{1,4}\s+.*§\s*(\d+[-–]\d+)", re.MULTILINE)


def load_forarbeid(name: str) -> tuple[dict, str]:
    """Load frontmatter and body of a forarbeid file."""
    base = Path(__file__).resolve().parent.parent
    fp = base / "data" / "forarbeider" / f"{name}.md"
    raw = fp.read_text(encoding="utf-8")
    fm_match = re.match(r"^---\n(.*?)\n---\n?(.*)", raw, re.DOTALL)
    if not fm_match:
        raise ValueError(f"No frontmatter in {fp}")
    fm = yaml.safe_load(fm_match.group(1))
    body = fm_match.group(2)
    return fm, body


def extract_section_number(section_id: str) -> str | None:
    """lov:pbl§29-4 → 29-4"""
    m = re.search(r"§(.+)$", section_id)
    return m.group(1) if m else None


# ── Strategy A: Per-chapter BM25 splitting ──
# Returns the chapter-specific conclusions (what BM25 sub-doc contains)
def strategy_a_content(fm: dict, body: str, case: dict) -> str:
    """Return the content a BM25 chapter sub-doc would contain."""
    concs = fm.get("conclusions", [])
    target_ch = case["expected_chapter"]

    # Group conclusions by chapter (same logic as hypergraph_query.py)
    by_chapter: dict[str, list[str]] = {}
    for c in concs:
        cs = str(c)
        refs = re.findall(r"§\s*(\d+)-", cs)
        if refs:
            ch = refs[0]
            by_chapter.setdefault(ch, []).append(cs)
        else:
            by_chapter.setdefault("gen", []).append(cs)

    ch_concs = by_chapter.get(target_ch, [])
    if ch_concs:
        return "\n".join(ch_concs)
    return ""


# ── Strategy B: §-segmentert passage-ekstraksjon ──
# Finds and extracts text around the target § in the body
def strategy_b_content(fm: dict, body: str, case: dict) -> str:
    """Extract passages around the target § from the forarbeid body text."""
    section_nums = []
    for sid in case["sections"]:
        num = extract_section_number(sid)
        if num:
            section_nums.append(num)

    if not section_nums:
        return ""

    # Find § headings and extract the section under them
    passages = []
    for num in section_nums:
        # Look for heading like "### § 20-1" or "## § 20-1"
        escaped = re.escape(num).replace(r"\-", r"[-–]")
        heading_pat = re.compile(
            r"^(#{1,4})\s+.*§\s*" + escaped + r".*$", re.MULTILINE
        )
        for m in heading_pat.finditer(body):
            level = len(m.group(1))  # heading level
            start = m.start()
            # Find next heading of same or higher level
            next_heading = re.compile(
                r"^#{1," + str(level) + r"}\s+", re.MULTILINE
            )
            rest = body[m.end():]
            next_m = next_heading.search(rest)
            if next_m:
                end = m.end() + next_m.start()
            else:
                end = len(body)
            passage = body[start:end].strip()
            passages.append(passage)

    if passages:
        return "\n\n".join(passages)

    # Fallback: find § references in text with context
    for num in section_nums:
        escaped = re.escape(num).replace(r"\-", r"[-–]")
        pat = re.compile(r"§\s*" + escaped, re.IGNORECASE)
        for m in pat.finditer(body):
            ctx_start = max(0, m.start() - 300)
            ctx_end = min(len(body), m.end() + 300)
            passages.append(body[ctx_start:ctx_end].strip())

    return "\n[...]\n".join(passages) if passages else ""


# ── Strategy C: Conclusions-mapping ──
# Maps § → relevant conclusion from frontmatter
def strategy_c_content(fm: dict, body: str, case: dict) -> str:
    """Return conclusions that match the target §."""
    concs = fm.get("conclusions", [])
    section_nums = []
    for sid in case["sections"]:
        num = extract_section_number(sid)
        if num:
            section_nums.append(num)

    if not section_nums:
        return ""

    matching = []
    for c in concs:
        cs = str(c)
        for num in section_nums:
            escaped = re.escape(num).replace(r"\-", "[-–]")
            if re.search(r"§\s*" + escaped, cs):
                matching.append(cs)
                break

    return "\n".join(matching) if matching else ""


# ── Strategy B+C: Combined ──
def strategy_bc_content(fm: dict, body: str, case: dict) -> str:
    """Combine conclusions (C) with passage extraction (B)."""
    c_content = strategy_c_content(fm, body, case)
    b_content = strategy_b_content(fm, body, case)

    parts = []
    if c_content:
        parts.append("=== Departementets konklusjon ===\n" + c_content)
    if b_content:
        parts.append("=== Fra proposisjonsteksten ===\n" + b_content)
    return "\n\n".join(parts)


def score_content(content: str, case: dict) -> dict:
    """Score content quality for a given case."""
    if not content:
        return {
            "has_content": False,
            "char_count": 0,
            "has_target_section": False,
            "target_section_count": 0,
            "other_section_count": 0,
            "focus_ratio": 0.0,
            "has_legislative_intent": False,
            "keyword_hits": 0,
        }

    section_nums = []
    for sid in case["sections"]:
        num = extract_section_number(sid)
        if num:
            section_nums.append(num)

    # Count target § references
    target_count = 0
    for num in section_nums:
        escaped = re.escape(num).replace(r"\-", "[-–]")
        target_count += len(re.findall(r"§\s*" + escaped, content))

    # Count other § references
    all_refs = _RE_SECTION.findall(content)
    other_count = len(all_refs) - target_count

    # Focus ratio: target refs / total refs
    total_refs = target_count + other_count
    focus_ratio = target_count / total_refs if total_refs > 0 else 0.0

    # Legislative intent markers
    intent_markers = [
        "departementet", "foreslår", "hensyn", "formål",
        "vurderer", "mener", "begrunnelse", "intensjon",
        "bakgrunn", "behov", "sikre", "ivareta",
    ]
    intent_hits = sum(
        1 for m in intent_markers if m in content.lower()
    )

    # Keyword hits
    kw_hits = sum(
        1 for kw in case["keywords"]
        if kw.lower() in content.lower()
    )

    return {
        "has_content": True,
        "char_count": len(content),
        "has_target_section": target_count > 0,
        "target_section_count": target_count,
        "other_section_count": other_count,
        "focus_ratio": focus_ratio,
        "has_legislative_intent": intent_hits >= 2,
        "keyword_hits": kw_hits,
    }


def main():
    strategies = {
        "A (BM25-split)": strategy_a_content,
        "B (§-passage)": strategy_b_content,
        "C (conclusions)": strategy_c_content,
        "B+C (combined)": strategy_bc_content,
    }

    # Aggregate scores
    agg = {name: {
        "has_content": 0,
        "has_target": 0,
        "total_chars": 0,
        "focus_sum": 0.0,
        "intent_count": 0,
        "keyword_sum": 0,
        "cases": 0,
    } for name in strategies}

    print("=" * 100)
    print("FORARBEIDER INNHOLDSRELEVANS — STRATEGISAMMENLIGNING")
    print("=" * 100)

    for case in TEST_CASES:
        fm, body = load_forarbeid(case["forarbeid"])
        print(f"\n{'─' * 100}")
        print(f"Case: {case['name']} | §{extract_section_number(case['sections'][0])} | "
              f"Kap {case['expected_chapter']} | {case['forarbeid']}")
        print(f"{'─' * 100}")

        header = f"{'Strategi':<18s} {'Tegn':>6s} {'§-mål':>6s} {'Andre§':>6s} {'Fokus':>6s} {'Intent':>6s} {'KW':>4s}"
        print(header)
        print("-" * len(header))

        for name, func in strategies.items():
            content = func(fm, body, case)
            scores = score_content(content, case)

            a = agg[name]
            a["cases"] += 1
            if scores["has_content"]:
                a["has_content"] += 1
            if scores["has_target_section"]:
                a["has_target"] += 1
            a["total_chars"] += scores["char_count"]
            a["focus_sum"] += scores["focus_ratio"]
            a["intent_count"] += 1 if scores["has_legislative_intent"] else 0
            a["keyword_sum"] += scores["keyword_hits"]

            focus_str = f"{scores['focus_ratio']:.0%}" if scores["has_content"] else "—"
            intent_str = "✓" if scores["has_legislative_intent"] else "✗"
            print(f"{name:<18s} {scores['char_count']:>6d} {scores['target_section_count']:>6d} "
                  f"{scores['other_section_count']:>6d} {focus_str:>6s} {intent_str:>6s} "
                  f"{scores['keyword_hits']:>4d}")

    # ── Summary ──
    print(f"\n{'=' * 100}")
    print("OPPSUMMERING")
    print(f"{'=' * 100}")

    n = len(TEST_CASES)
    header = (f"{'Strategi':<18s} {'Innhold':>8s} {'§-treff':>8s} "
              f"{'Snitt tegn':>10s} {'Snitt fokus':>11s} {'Intent':>8s} {'Snitt KW':>8s}")
    print(header)
    print("-" * len(header))

    for name in strategies:
        a = agg[name]
        content_pct = f"{a['has_content']}/{n}"
        target_pct = f"{a['has_target']}/{n}"
        avg_chars = a["total_chars"] // n if n else 0
        avg_focus = a["focus_sum"] / n if n else 0
        intent_pct = f"{a['intent_count']}/{n}"
        avg_kw = a["keyword_sum"] / n if n else 0
        print(f"{name:<18s} {content_pct:>8s} {target_pct:>8s} "
              f"{avg_chars:>10d} {avg_focus:>10.0%} {intent_pct:>8s} {avg_kw:>8.1f}")

    # ── Content samples for manual inspection ──
    print(f"\n{'=' * 100}")
    print("INNHOLDSEKSEMPLER (Case: Søknadsplikt tiltak, §20-1)")
    print(f"{'=' * 100}")

    sample_case = TEST_CASES[0]
    fm, body = load_forarbeid(sample_case["forarbeid"])
    for name, func in strategies.items():
        content = func(fm, body, sample_case)
        print(f"\n--- {name} ({len(content)} tegn) ---")
        # Show first 500 chars
        if content:
            preview = content[:500]
            if len(content) > 500:
                preview += "\n[... klippet ...]"
            print(preview)
        else:
            print("(ingen innhold)")


if __name__ == "__main__":
    main()
