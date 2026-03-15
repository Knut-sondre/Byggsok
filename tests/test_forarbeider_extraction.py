"""Test: Sammenlign tre strategier for forarbeider-kontekstekstraksjon.

Alternativ A: Per-kapittel splitting (simulert — måler om conclusions dekker §§)
Alternativ B: §-segmentert passage-ekstraksjon fra fulltekst
Alternativ C: Conclusions-mapping (§ → relevante conclusions)

For hvert benchmark-case med forarbeider gold doc:
  1. Hent casens sections (de §§ brukeren spør om)
  2. Kjør alle tre strategier
  3. Mål: Treffer strategien §§ som casen handler om?
         Hvor mye relevant tekst returneres?
"""
import re
import sys
import yaml
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "tests"))
sys.path.insert(0, str(BASE))

from test_broad_benchmark import ALL_CASES


# ── Helpers ──

def load_forarbeid(doc_id: str) -> tuple[str, list[str]]:
    """Load forarbeid full text and conclusions from YAML frontmatter."""
    # doc_id like "data:prop-64-l-2020-2021"
    file_id = doc_id.replace("data:", "")
    fp = BASE / "data" / "forarbeider" / f"{file_id}.md"
    if not fp.exists():
        return "", []
    raw = fp.read_text(encoding="utf-8")

    # Parse frontmatter
    fm_match = re.match(r'^---\n(.*?)\n---', raw, re.DOTALL)
    conclusions = []
    if fm_match:
        try:
            fm = yaml.safe_load(fm_match.group(1))
            conclusions = fm.get("conclusions", [])
        except Exception:
            pass

    # Get body text (after frontmatter)
    if fm_match:
        body = raw[fm_match.end():]
    else:
        body = raw

    return body.strip(), [str(c) for c in conclusions]


def extract_section_nums(section_ids: list[str]) -> list[str]:
    """Extract § numbers from section IDs like 'lov:pbl§31-2' → ['31-2']."""
    nums = []
    for sid in section_ids:
        m = re.search(r"§(.+)$", sid)
        if m:
            nums.append(m.group(1))
    return nums


def count_section_hits(text: str, section_nums: list[str]) -> dict[str, int]:
    """Count how many times each § number appears in text."""
    hits = {}
    for num in section_nums:
        escaped = re.escape(num).replace(r"\-", r"[\-–]")
        pattern = re.compile(r"§\s*" + escaped, re.IGNORECASE)
        hits[num] = len(pattern.findall(text))
    return hits


# ── Strategy B: §-segmentert passage-ekstraksjon ──

def strategy_b_passages(body: str, section_nums: list[str],
                        max_chars: int = 3000, context: int = 400) -> str:
    """Extract passages from full text around § references."""
    positions = []
    for num in section_nums:
        escaped = re.escape(num).replace(r"\-", r"[\-–]")
        pattern = re.compile(r"§\s*" + escaped, re.IGNORECASE)
        for m in pattern.finditer(body):
            start = max(0, m.start() - context)
            end = min(len(body), m.end() + context)
            positions.append((start, end))

    if not positions:
        return ""

    # Merge overlapping
    positions.sort()
    merged = [positions[0]]
    for s, e in positions[1:]:
        if s <= merged[-1][1] + 50:  # merge if within 50 chars
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))

    # Extract within budget
    passages = []
    total = 0
    for s, e in merged:
        chunk = body[s:e].strip()
        if total + len(chunk) > max_chars:
            remaining = max_chars - total
            if remaining > 100:
                passages.append(chunk[:remaining] + "…")
            break
        passages.append(chunk)
        total += len(chunk)

    return " [...] ".join(passages)


# ── Strategy C: Conclusions-mapping ──

def strategy_c_conclusions(conclusions: list[str],
                           section_nums: list[str]) -> str:
    """Return only conclusions that mention the relevant §§."""
    matched = []
    for conc in conclusions:
        for num in section_nums:
            escaped = re.escape(num).replace(r"\-", r"[\-–]")
            if re.search(r"§\s*" + escaped, conc, re.IGNORECASE):
                matched.append(conc)
                break
    return "\n".join(matched)


# ── Strategy A (simulated): Check if conclusions cover §§ ──

def strategy_a_coverage(conclusions: list[str],
                        section_nums: list[str]) -> dict:
    """Assess if per-§ splitting from conclusions would be feasible."""
    covered = set()
    orphan_conclusions = 0
    for conc in conclusions:
        found_any = False
        for num in section_nums:
            escaped = re.escape(num).replace(r"\-", r"[\-–]")
            if re.search(r"§\s*" + escaped, conc, re.IGNORECASE):
                covered.add(num)
                found_any = True
        if not found_any:
            orphan_conclusions += 1
    return {
        "covered_sections": covered,
        "uncovered_sections": set(section_nums) - covered,
        "total_conclusions": len(conclusions),
        "orphan_conclusions": orphan_conclusions,
    }


# ── Current approach: smart_tier1 head+tail ──

def strategy_current_tier1(body: str, max_chars: int = 3000) -> str:
    """Simulate current _smart_tier1: head 60% + tail 40%."""
    if len(body) <= max_chars:
        return body

    head_budget = int(max_chars * 0.6)
    tail_budget = max_chars - head_budget
    return body[:head_budget] + "\n\n[...]\n\n" + body[-tail_budget:]


# ── Run tests ──

def main():
    # Find cases with forarbeider gold docs
    forarbeid_cases = []
    for i, case in enumerate(ALL_CASES):
        for gd in case.get("gold_docs", []):
            doc_id = gd.replace("dok:", "")
            if doc_id.startswith("data:ot-prp") or doc_id.startswith("data:prop-"):
                forarbeid_cases.append((i, case, doc_id))

    print(f"=== Forarbeider-ekstraksjonstest: {len(forarbeid_cases)} case-doc par ===\n")

    # Aggregated metrics
    totals = {
        "current_section_hits": 0,
        "b_section_hits": 0,
        "c_section_hits": 0,
        "current_chars": 0,
        "b_chars": 0,
        "c_chars": 0,
        "a_covered": 0,
        "a_uncovered": 0,
        "cases_b_better": 0,
        "cases_c_better": 0,
        "cases_current_better": 0,
    }

    for case_idx, case, doc_id in forarbeid_cases:
        section_ids = case.get("sections", [])
        section_nums = extract_section_nums(section_ids)
        body, conclusions = load_forarbeid(doc_id)

        if not body:
            print(f"  Case {case_idx}: SKIP — fil ikke funnet for {doc_id}")
            continue

        # Run strategies
        current = strategy_current_tier1(body)
        b_result = strategy_b_passages(body, section_nums)
        c_result = strategy_c_conclusions(conclusions, section_nums)
        a_info = strategy_a_coverage(conclusions, section_nums)

        # Measure § hits
        current_hits = count_section_hits(current, section_nums)
        b_hits = count_section_hits(b_result, section_nums)
        c_hits = count_section_hits(c_result, section_nums)

        current_total = sum(current_hits.values())
        b_total = sum(b_hits.values())
        c_total = sum(c_hits.values())

        # Determine winner
        best = max(current_total, b_total, c_total)
        winner = []
        if current_total == best:
            winner.append("current")
        if b_total == best:
            winner.append("B")
        if c_total == best:
            winner.append("C")

        if b_total > current_total:
            totals["cases_b_better"] += 1
        if c_total > current_total:
            totals["cases_c_better"] += 1
        if current_total > max(b_total, c_total):
            totals["cases_current_better"] += 1

        totals["current_section_hits"] += current_total
        totals["b_section_hits"] += b_total
        totals["c_section_hits"] += c_total
        totals["current_chars"] += len(current)
        totals["b_chars"] += len(b_result)
        totals["c_chars"] += len(c_result)
        totals["a_covered"] += len(a_info["covered_sections"])
        totals["a_uncovered"] += len(a_info["uncovered_sections"])

        # Print case result
        q_short = case["question"][:70]
        sections_str = ", ".join(f"§{n}" for n in section_nums)
        print(f"  Case {case_idx}: {q_short}…")
        print(f"    §§: {sections_str} | Doc: {doc_id}")
        print(f"    Current (head+tail): {len(current):,} tegn, §-treff: {current_total}"
              f"  {current_hits}")
        print(f"    B (§-passasjer):     {len(b_result):,} tegn, §-treff: {b_total}"
              f"  {b_hits}")
        print(f"    C (conclusions):     {len(c_result):,} tegn, §-treff: {c_total}"
              f"  {c_hits}")
        print(f"    A (coverage):        dekker {len(a_info['covered_sections'])}/{len(section_nums)} §§"
              f" | {a_info['total_conclusions']} conclusions, {a_info['orphan_conclusions']} uten §-ref")
        print(f"    → Vinner: {', '.join(winner)}")
        print()

    # Summary
    n = len(forarbeid_cases)
    print("=" * 70)
    print(f"OPPSUMMERING ({n} case-doc par)")
    print(f"{'':>20} {'Current':>10} {'B (§-pass)':>12} {'C (concl)':>12}")
    print(f"{'§-treff totalt':>20} {totals['current_section_hits']:>10}"
          f" {totals['b_section_hits']:>12} {totals['c_section_hits']:>12}")
    print(f"{'Tegn totalt':>20} {totals['current_chars']:>10,}"
          f" {totals['b_chars']:>12,} {totals['c_chars']:>12,}")
    print(f"{'Tegn/§-treff':>20}"
          f" {totals['current_chars']//max(1,totals['current_section_hits']):>10,}"
          f" {totals['b_chars']//max(1,totals['b_section_hits']):>12,}"
          f" {totals['c_chars']//max(1,totals['c_section_hits']):>12,}")
    print(f"{'Cases bedre':>20} {'—':>10}"
          f" {totals['cases_b_better']:>12}"
          f" {totals['cases_c_better']:>12}")
    print(f"{'Current bedre':>20} {totals['cases_current_better']:>10}")
    print()
    print(f"Alternativ A feasibility: dekker {totals['a_covered']}/{totals['a_covered']+totals['a_uncovered']} §§ fra conclusions")
    print()

    # Efficiency metric: § hits per 1000 chars (signal density)
    cur_density = totals['current_section_hits'] / max(1, totals['current_chars']) * 1000
    b_density = totals['b_section_hits'] / max(1, totals['b_chars']) * 1000
    c_density = totals['c_section_hits'] / max(1, totals['c_chars']) * 1000
    print(f"Signal-tetthet (§-treff per 1000 tegn):")
    print(f"  Current: {cur_density:.2f}")
    print(f"  B:       {b_density:.2f}")
    print(f"  C:       {c_density:.2f}")


if __name__ == "__main__":
    main()
