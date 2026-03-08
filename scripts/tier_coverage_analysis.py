#!/usr/bin/env python3
"""Tier coverage analysis — measures how much relevance each tier captures.

For every document with content_path in the hypergraph, this script
simulates what Tier 1, 2, and 3 would deliver and measures coverage
across six dimensions:

1. Character coverage        — % of full text captured
2. Paragraph (§) reference   — % of legal references captured
3. Conclusion capture        — presence of content from last 20% of document
4. Key legal term density    — % of unique legal terms preserved
5. Section header coverage   — % of markdown headers captured
6. Sentence coverage         — % of full sentences captured

Output: per-document CSV + aggregate statistics + document-type breakdown.
"""

import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

# ---------------------------------------------------------------------------
# Constants matching production code
# ---------------------------------------------------------------------------

TIER1_MAX = 8000
SNIPPET_MAX = 3000
SNIPPET_HEAD = 1500
SNIPPET_TAIL = 1500
SNIPPET_SEP = " [...] "

REPO_ROOT = Path(__file__).resolve().parent.parent

# Legal paragraph pattern: § followed by digits, optional dash-digits
RE_SECTION_REF = re.compile(r"§\s*\d+[\-–]\d+(?:\s*[a-z])?|§\s*\d+")

# Markdown header pattern
RE_HEADER = re.compile(r"^#{1,6}\s+.+", re.MULTILINE)

# Sentence boundary (simplified Norwegian)
RE_SENTENCE = re.compile(r"[^.!?]*[.!?]")

# Key legal terms commonly found in Norwegian building law documents
LEGAL_TERMS = [
    "søknad", "dispensasjon", "tiltak", "vedtak", "klage", "pålegg",
    "tvangsmulkt", "ferdigattest", "igangsettingstillatelse", "rammetillatelse",
    "bruksendring", "rivning", "oppføring", "ansvarsrett", "tiltakshaver",
    "ansvarlig søker", "kontrollerende", "prosjekterende", "utførende",
    "byggetillatelse", "reguleringsplan", "kommuneplan", "strandsone",
    "LNF", "plankrav", "utnyttelsesgrad", "BYA", "BRA", "gesimshøyde",
    "mønehøyde", "avstand", "nabovarsel", "nabomerknader", "midlertidig",
    "brukstillatelse", "overtredelsesgebyr", "ulovlighet", "estetikk",
    "tilgjengelighet", "universell utforming", "brannsikkerhet", "konstruksjon",
    "våtrom", "energikrav", "TEK17", "SAK10", "PBL", "plan- og bygningsloven",
    "forhåndskonferanse", "sentral godkjenning", "tiltaksklasse",
]


# ---------------------------------------------------------------------------
# Snippet simulation
# ---------------------------------------------------------------------------

def smart_snippet(text: str) -> str:
    """Reproduce the smart_snippet logic from build_hypergraph.py."""
    if len(text) <= SNIPPET_MAX:
        return text
    head = text[:SNIPPET_HEAD].rstrip()
    tail = text[-(SNIPPET_MAX - SNIPPET_HEAD - len(SNIPPET_SEP)):].lstrip()
    return head + SNIPPET_SEP + tail


def tier1_content_old(text: str) -> str:
    """OLD Tier 1: simple head truncation."""
    return text[:TIER1_MAX]


# New smart Tier 1: head + conclusion
_CONCLUSION_MARKERS = re.compile(
    r"^#{1,4}\s*(?:konklusjon|oppsummering|departementets\s+vurdering"
    r"|ombudets\s+uttalelse|sammenfattende\s+vurdering|sammenfatning"
    r"|resultat|avslutning|vedtak)\b",
    re.IGNORECASE | re.MULTILINE,
)
_TIER1_HEAD_RATIO = 0.6
_TIER1_SEP = "\n\n[...]\n\n"


def tier1_content_new(text: str) -> str:
    """NEW Tier 1: head + conclusion-aware tail."""
    if len(text) <= TIER1_MAX:
        return text

    sep = _TIER1_SEP
    usable = TIER1_MAX - len(sep)

    matches = list(_CONCLUSION_MARKERS.finditer(text))
    if matches:
        conclusion_start = matches[-1].start()
        tail_text = text[conclusion_start:]
        max_tail = int(usable * (1 - _TIER1_HEAD_RATIO))
        if len(tail_text) > max_tail:
            tail_text = tail_text[:max_tail]
        head_budget = usable - len(tail_text)
        head_text = text[:head_budget].rstrip()
        return head_text + sep + tail_text
    else:
        head_budget = int(usable * _TIER1_HEAD_RATIO)
        tail_budget = usable - head_budget
        head_text = text[:head_budget].rstrip()
        tail_text = text[-tail_budget:].lstrip()
        return head_text + sep + tail_text


def tier2_content(text: str) -> str:
    """Simulate Tier 2: smart snippet."""
    return smart_snippet(text)


def tier3_content(text: str) -> str:
    """Simulate Tier 3: metadata only — no text content."""
    return ""


# ---------------------------------------------------------------------------
# Metrics extraction
# ---------------------------------------------------------------------------

def extract_section_refs(text: str) -> set[str]:
    """Extract all § references from text."""
    return set(RE_SECTION_REF.findall(text))


def extract_headers(text: str) -> list[str]:
    """Extract markdown headers."""
    return RE_HEADER.findall(text)


def extract_sentences(text: str) -> list[str]:
    """Extract sentences."""
    return [s.strip() for s in RE_SENTENCE.findall(text) if len(s.strip()) > 10]


def extract_legal_terms(text: str) -> set[str]:
    """Find which legal terms appear in text."""
    text_lower = text.lower()
    return {t for t in LEGAL_TERMS if t.lower() in text_lower}


def conclusion_zone(text: str) -> str:
    """Return the last 20% of the document (the 'conclusion zone')."""
    start = int(len(text) * 0.8)
    return text[start:]


def measure_coverage(full_text: str, tier_text: str) -> dict:
    """Measure how much of the full document's relevance a tier captures."""
    if not full_text:
        return None

    full_len = len(full_text)
    tier_len = len(tier_text)

    # 1. Character coverage
    char_coverage = tier_len / full_len if full_len > 0 else 1.0

    # 2. § reference coverage
    full_refs = extract_section_refs(full_text)
    tier_refs = extract_section_refs(tier_text)
    ref_coverage = (
        len(tier_refs & full_refs) / len(full_refs)
        if full_refs else 1.0
    )

    # 3. Conclusion capture — what % of the conclusion zone's sentences
    #    appear (substring match) in the tier text
    conc_zone = conclusion_zone(full_text)
    conc_sentences = extract_sentences(conc_zone)
    if conc_sentences:
        conc_hits = sum(1 for s in conc_sentences if s in tier_text)
        conc_coverage = conc_hits / len(conc_sentences)
    else:
        conc_coverage = 1.0

    # 4. Legal term coverage
    full_terms = extract_legal_terms(full_text)
    tier_terms = extract_legal_terms(tier_text)
    term_coverage = (
        len(tier_terms & full_terms) / len(full_terms)
        if full_terms else 1.0
    )

    # 5. Header coverage
    full_headers = extract_headers(full_text)
    if full_headers:
        tier_headers = extract_headers(tier_text)
        header_coverage = len(set(tier_headers) & set(full_headers)) / len(full_headers)
    else:
        header_coverage = 1.0

    # 6. Sentence coverage (full sentences preserved)
    full_sentences = extract_sentences(full_text)
    if full_sentences:
        sent_hits = sum(1 for s in full_sentences if s in tier_text)
        sentence_coverage = sent_hits / len(full_sentences)
    else:
        sentence_coverage = 1.0

    return {
        "char_coverage": round(char_coverage, 4),
        "ref_coverage": round(ref_coverage, 4),
        "conclusion_coverage": round(conc_coverage, 4),
        "term_coverage": round(term_coverage, 4),
        "header_coverage": round(header_coverage, 4),
        "sentence_coverage": round(sentence_coverage, 4),
        "full_chars": full_len,
        "tier_chars": tier_len,
        "num_refs": len(full_refs),
        "num_terms": len(full_terms),
        "num_headers": len(full_headers) if full_headers else 0,
        "num_sentences": len(full_sentences) if full_sentences else 0,
        "conclusion_sentences": len(conc_sentences) if conc_sentences else 0,
    }


# ---------------------------------------------------------------------------
# Main analysis
# ---------------------------------------------------------------------------

def main():
    hg_path = REPO_ROOT / "hypergraph.json"
    with open(hg_path, encoding="utf-8") as f:
        hg = json.load(f)

    nodes = hg.get("nodes", [])
    print(f"Total nodes: {len(nodes)}")

    # Collect documents with content_path
    docs_with_content = []
    for node in nodes:
        cp = node.get("content_path")
        if cp:
            full_path = REPO_ROOT / cp
            if full_path.exists():
                docs_with_content.append((node, full_path))

    print(f"Documents with readable content_path: {len(docs_with_content)}")
    print()

    # Per-tier aggregate collectors — compare old and new Tier 1
    tiers = ["tier1_old", "tier1_new", "tier2", "tier3"]
    tier_metrics = {t: [] for t in tiers}
    type_breakdown = defaultdict(lambda: {t: [] for t in tiers})

    # Size distribution
    size_buckets = {
        "small (≤3k)": (0, 3000),
        "medium (3k–8k)": (3001, 8000),
        "large (8k–15k)": (8001, 15000),
        "very_large (>15k)": (15001, float("inf")),
    }
    bucket_metrics = {
        b: {t: [] for t in tiers}
        for b in size_buckets
    }

    for node, full_path in docs_with_content:
        full_text = full_path.read_text(encoding="utf-8")
        if not full_text.strip():
            continue

        doc_type = node.get("type", "unknown")
        doc_id = node.get("id", "unknown")

        tier_outputs = {
            "tier1_old": tier1_content_old(full_text),
            "tier1_new": tier1_content_new(full_text),
            "tier2": tier2_content(full_text),
            "tier3": tier3_content(full_text),
        }

        for tier_name, tier_text in tier_outputs.items():
            m = measure_coverage(full_text, tier_text)
            if m:
                m["doc_id"] = doc_id
                m["doc_type"] = doc_type
                tier_metrics[tier_name].append(m)
                type_breakdown[doc_type][tier_name].append(m)

                for bname, (lo, hi) in size_buckets.items():
                    if lo <= m["full_chars"] <= hi:
                        bucket_metrics[bname][tier_name].append(m)
                        break

    # ---------------------------------------------------------------------------
    # Print results
    # ---------------------------------------------------------------------------

    def summarize(metrics_list: list[dict], label: str):
        if not metrics_list:
            print(f"  {label}: no data")
            return
        n = len(metrics_list)
        fields = [
            "char_coverage", "ref_coverage", "conclusion_coverage",
            "term_coverage", "header_coverage", "sentence_coverage",
        ]
        print(f"  {label} (n={n}):")
        for f in fields:
            vals = [m[f] for m in metrics_list]
            avg = statistics.mean(vals)
            med = statistics.median(vals)
            p10 = sorted(vals)[max(0, int(n * 0.1))]
            p90 = sorted(vals)[min(n - 1, int(n * 0.9))]
            print(f"    {f:25s}  avg={avg:.1%}  med={med:.1%}  p10={p10:.1%}  p90={p90:.1%}")

    # =========================================================================
    # COMPARISON: OLD TIER 1 vs NEW TIER 1
    # =========================================================================
    print("=" * 80)
    print("OLD vs NEW TIER 1 — AGGREGATE (ALL DOCUMENTS)")
    print("=" * 80)
    for tier in ["tier1_old", "tier1_new", "tier2", "tier3"]:
        print()
        summarize(tier_metrics[tier], tier.upper())

    # Focus on truncated documents (where the change matters)
    print()
    print("=" * 80)
    print("OLD vs NEW TIER 1 — ONLY TRUNCATED DOCS (>8k chars)")
    print("=" * 80)
    for tier in ["tier1_old", "tier1_new"]:
        truncated = [m for m in tier_metrics[tier] if m["full_chars"] > TIER1_MAX]
        if truncated:
            print()
            summarize(truncated, f"{tier.upper()} (n={len(truncated)} truncated)")

    # By size bucket — only show Tier 1 old vs new for large docs
    print()
    print("=" * 80)
    print("OLD vs NEW TIER 1 — BY DOCUMENT SIZE")
    print("=" * 80)
    for bname in ["large (8k–15k)", "very_large (>15k)"]:
        if not bucket_metrics[bname]["tier1_old"]:
            continue
        print(f"\n--- {bname} ---")
        for tier in ["tier1_old", "tier1_new"]:
            summarize(bucket_metrics[bname][tier], tier.upper())

    # Conclusion marker detection rate
    print()
    print("=" * 80)
    print("CONCLUSION MARKER DETECTION")
    print("=" * 80)
    marker_found = 0
    marker_total = 0
    for node, full_path in docs_with_content:
        full_text = full_path.read_text(encoding="utf-8")
        if len(full_text) > TIER1_MAX:
            marker_total += 1
            if _CONCLUSION_MARKERS.search(full_text):
                marker_found += 1
    print(f"  Truncated docs with conclusion markers: {marker_found}/{marker_total}"
          f" ({marker_found/max(marker_total,1):.1%})")
    print(f"  Docs using fixed head/tail fallback: {marker_total - marker_found}")

    # Per-document delta: biggest improvements
    print()
    print("=" * 80)
    print("BIGGEST CONCLUSION IMPROVEMENTS (old → new Tier 1)")
    print("=" * 80)
    old_by_id = {m["doc_id"]: m for m in tier_metrics["tier1_old"]}
    new_by_id = {m["doc_id"]: m for m in tier_metrics["tier1_new"]}
    deltas = []
    for doc_id in old_by_id:
        if doc_id in new_by_id:
            old_c = old_by_id[doc_id]["conclusion_coverage"]
            new_c = new_by_id[doc_id]["conclusion_coverage"]
            if new_c > old_c:
                deltas.append((doc_id, old_c, new_c, new_c - old_c,
                               old_by_id[doc_id]["full_chars"]))
    deltas.sort(key=lambda x: -x[3])
    for doc_id, old_c, new_c, delta, size in deltas[:20]:
        print(f"  {doc_id:50s}  {old_c:.0%} → {new_c:.0%}  (+{delta:.0%})  {size:>6d} chars")


if __name__ == "__main__":
    main()
