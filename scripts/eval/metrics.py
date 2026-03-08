"""Metrics for evaluating content extraction strategies.

Each metric function takes extracted text and context, returns a float 0.0-1.0.
The primary metric is `conclusion_capture` which checks if the document's
pre-extracted conclusion_summary appears in the extracted content.
"""

from __future__ import annotations

import re
import yaml
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent

# Sentence boundary for splitting conclusion_summary
_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")

# Conclusion section markers (same as in hypergraph_query.py)
_CONCLUSION_MARKERS = re.compile(
    r"^#{1,4}\s*(?:konklusjon|oppsummering|departementets\s+vurdering"
    r"|ombudets\s+uttalelse|sammenfattende\s+vurdering|sammenfatning"
    r"|resultat|avslutning|vedtak)\b",
    re.IGNORECASE | re.MULTILINE,
)

# Legal reasoning patterns
_REASONING_PATTERNS = [
    re.compile(r"det\s+følger\s+av\s+(?:pbl|sak10|tek17|§)", re.IGNORECASE),
    re.compile(r"etter\s+departementets\s+(?:vurdering|syn|oppfatning)", re.IGNORECASE),
    re.compile(r"dette\s+innebærer\s+at", re.IGNORECASE),
    re.compile(r"(?:jf|jfr|jnf)\.\s*(?:pbl|§)", re.IGNORECASE),
    re.compile(r"(?:kommunen|departementet|ombudet)\s+(?:viser til|mener|legger til grunn)", re.IGNORECASE),
]


# Cache for frontmatter to avoid re-reading files
_frontmatter_cache: dict[str, dict] = {}


def _get_frontmatter(doc_id: str, hq) -> dict:
    """Read YAML frontmatter for a document, with caching."""
    if doc_id in _frontmatter_cache:
        return _frontmatter_cache[doc_id]

    result = {}
    # Find document node in hypergraph
    for node in hq._nodes_by_type.get("document", []):
        if node["id"] == doc_id:
            cp = node.get("content_path")
            if cp:
                fp = REPO_ROOT / cp
                if fp.exists():
                    text = fp.read_text(encoding="utf-8")
                    if text.startswith("---"):
                        end = text.find("---", 3)
                        if end > 0:
                            try:
                                result = yaml.safe_load(text[3:end]) or {}
                            except yaml.YAMLError:
                                pass
            break

    _frontmatter_cache[doc_id] = result
    return result


def conclusion_capture(extracted: str, doc_id: str, hq) -> float:
    """Primary metric: how much of conclusion_summary is in the extracted text.

    Splits conclusion_summary into sentences and checks what fraction
    appear in the extracted content. Returns 0.0-1.0.
    Returns -1.0 if document has no conclusion_summary (excluded from avg).
    """
    if not extracted:
        return 0.0

    fm = _get_frontmatter(doc_id, hq)
    cs = str(fm.get("conclusion_summary", ""))
    if len(cs) < 20:
        return -1.0  # No ground truth available

    # Split into sentences
    sentences = [s.strip() for s in _SENT_SPLIT.split(cs) if len(s.strip()) > 10]
    if not sentences:
        return -1.0

    extracted_lower = extracted.lower()
    found = sum(1 for s in sentences if s.lower() in extracted_lower)
    return found / len(sentences)


def topic_coverage(extracted: str, expected_topics: list[str]) -> float:
    """Fraction of expected topics found in the extracted text."""
    if not extracted or not expected_topics:
        return 0.0
    text_lower = extracted.lower()
    hits = sum(1 for t in expected_topics if t.lower() in text_lower)
    return hits / len(expected_topics)


def section_ref_coverage(extracted: str, full_text: str) -> float:
    """Fraction of §-references in full text that are preserved in extracted."""
    if not extracted or not full_text:
        return 0.0

    pattern = re.compile(r"§\s*[\d]+-[\d]+[a-z]?")
    full_refs = set(pattern.findall(full_text))
    if not full_refs:
        return 1.0  # No refs to lose

    extracted_refs = set(pattern.findall(extracted))
    return len(full_refs & extracted_refs) / len(full_refs)


def reasoning_chain(extracted: str) -> float:
    """Fraction of legal reasoning patterns present in the extracted text."""
    if not extracted:
        return 0.0
    hits = sum(1 for p in _REASONING_PATTERNS if p.search(extracted))
    return hits / len(_REASONING_PATTERNS)


def info_density(
    extracted: str,
    expected_topics: list[str],
    keywords: list[str],
) -> float:
    """Relevant hits per 1000 characters. Higher = more dense content."""
    if not extracted or len(extracted) == 0:
        return 0.0
    text_lower = extracted.lower()
    hits = 0
    for t in expected_topics:
        hits += len(re.findall(re.escape(t.lower()), text_lower))
    for kw in keywords:
        hits += len(re.findall(re.escape(kw.lower()), text_lower))
    return hits / (len(extracted) / 1000)


def conclusion_marker_present(extracted: str) -> bool:
    """Whether a conclusion section marker is present."""
    if not extracted:
        return False
    return bool(_CONCLUSION_MARKERS.search(extracted))


def compute_all_metrics(
    extracted: str,
    doc_id: str,
    full_text: str,
    expected_topics: list[str],
    keywords: list[str],
    hq,
) -> dict:
    """Compute all metrics for a single document extraction."""
    cc = conclusion_capture(extracted, doc_id, hq)
    return {
        "conclusion_capture": cc,
        "has_ground_truth": cc >= 0,
        "topic_coverage": topic_coverage(extracted, expected_topics),
        "section_ref_coverage": section_ref_coverage(extracted, full_text),
        "reasoning_chain": reasoning_chain(extracted),
        "info_density": info_density(extracted, expected_topics, keywords),
        "conclusion_marker": conclusion_marker_present(extracted),
        "chars": len(extracted) if extracted else 0,
    }
