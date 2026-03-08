"""Strategy registry for content extraction benchmarking.

Each strategy defines how to extract content for Tier 2 and Tier 3 documents.
Strategies can be pure (one approach for both tiers) or hybrid (different
approaches per tier), and support configurable parameters.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from typing import Callable

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from byggsok.hypergraph_query import (
    HypergraphQuery,
    _expand_keywords,
    _CONCLUSION_MARKERS,
    _TIER1_SEP,
    _TIER1_HEAD_RATIO,
)

# Type alias for extraction functions
ExtractFn = Callable[..., str]


@dataclass
class Strategy:
    """A content extraction strategy with per-tier functions and parameters."""
    name: str
    tier2_fn: str          # Name of function to use for Tier 2
    tier3_fn: str          # Name of function to use for Tier 3
    tier2_budget: int = 3000
    tier3_budget: int = 1500
    context_sentences: int = 1  # For KWIC
    description: str = ""


# ── Extraction functions ─────────────────────────────────────────────────

# Sentence boundary for KWIC
_SENT_BOUNDARY = re.compile(r"(?<=[.!?])\s+(?=[A-ZÆØÅ])|(?:\n\s*\n)")
_PARA_SPLIT = re.compile(r"\n\s*\n")


def _split_sentences(text: str) -> list[tuple[int, int, str]]:
    """Split text into (start, end, sentence) tuples."""
    boundaries = [0]
    for m in _SENT_BOUNDARY.finditer(text):
        boundaries.append(m.start())
    boundaries.append(len(text))
    sentences = []
    for i in range(len(boundaries) - 1):
        s, e = boundaries[i], boundaries[i + 1]
        sent = text[s:e].strip()
        if sent:
            sentences.append((s, e, sent))
    return sentences


def extract_current_tier2(
    text: str, budget: int = 3000, **kwargs
) -> str:
    """Current strategy: smart head + conclusion-aware tail."""
    return HypergraphQuery._smart_tier2(text, budget)


def extract_current_tier3(
    text: str,
    section_ids: list[str] | None = None,
    keywords: list[str] | None = None,
    budget: int = 1500,
    **kwargs,
) -> str:
    """Current strategy: §+keyword passage extraction."""
    result = HypergraphQuery._extract_relevant_passages(
        text, section_ids=section_ids, keywords=keywords, max_chars=budget,
    )
    return result or ""


def extract_kwic(
    text: str,
    section_ids: list[str] | None = None,
    keywords: list[str] | None = None,
    budget: int = 3000,
    context_sentences: int = 1,
    **kwargs,
) -> str:
    """KWIC: keyword-in-context with sentence boundaries."""
    if not text:
        return ""

    sentences = _split_sentences(text)
    if not sentences:
        return text[:budget]

    expanded_kw = _expand_keywords(keywords) if keywords else []
    kw_patterns = [re.compile(re.escape(kw), re.IGNORECASE) for kw in expanded_kw]

    section_patterns = []
    if section_ids:
        for sid in section_ids:
            m = re.search(r"§(.+)$", sid)
            if m:
                num = m.group(1)
                escaped = re.escape(num).replace(r"\-", r"[\-–]")
                section_patterns.append(re.compile(r"§\s*" + escaped, re.IGNORECASE))

    sentence_scores: list[float] = []
    for _, _, sent in sentences:
        score = 0.0
        for pat in section_patterns:
            if pat.search(sent):
                score += 5.0
        for pat in kw_patterns:
            if pat.search(sent):
                score += 2.0
        sentence_scores.append(score)

    selected = set()
    for i, score in enumerate(sentence_scores):
        if score > 0:
            for j in range(max(0, i - context_sentences),
                           min(len(sentences), i + context_sentences + 1)):
                selected.add(j)

    if not selected:
        result_parts = []
        total = 0
        for _, _, sent in sentences:
            if total + len(sent) > budget:
                break
            result_parts.append(sent)
            total += len(sent)
        return " ".join(result_parts)

    sorted_selected = sorted(selected)
    result_parts = []
    total = 0
    prev_idx = -2

    for idx in sorted_selected:
        _, _, sent = sentences[idx]
        if total + len(sent) > budget:
            break
        if idx > prev_idx + 1 and result_parts:
            result_parts.append("[...]")
            total += 6
        result_parts.append(sent)
        total += len(sent)
        prev_idx = idx

    return " ".join(result_parts)


def extract_subagent_sim(
    text: str,
    question: str = "",
    section_ids: list[str] | None = None,
    keywords: list[str] | None = None,
    budget: int = 3000,
    **kwargs,
) -> str:
    """Simulated subagent: paragraph-level scoring by question relevance."""
    if not text:
        return ""

    paragraphs = [p.strip() for p in _PARA_SPLIT.split(text) if p.strip()]
    if not paragraphs:
        return text[:budget]

    question_words = set(re.findall(r"\b\w{3,}\b", question.lower())) if question else set()
    expanded_kw = _expand_keywords(keywords) if keywords else []
    kw_set = {kw.lower() for kw in expanded_kw}

    section_patterns = []
    if section_ids:
        for sid in section_ids:
            m = re.search(r"§(.+)$", sid)
            if m:
                num = m.group(1)
                escaped = re.escape(num).replace(r"\-", r"[\-–]")
                section_patterns.append(re.compile(r"§\s*" + escaped, re.IGNORECASE))

    scored = []
    for i, para in enumerate(paragraphs):
        para_lower = para.lower()
        para_words = set(re.findall(r"\b\w{3,}\b", para_lower))

        q_overlap = len(question_words & para_words) / max(len(question_words), 1) if question_words else 0
        kw_hits = sum(1 for kw in kw_set if kw in para_lower)
        kw_density = kw_hits / max(len(kw_set), 1)
        section_hits = sum(1 for p in section_patterns if p.search(para))
        conclusion_bonus = 1.0 if _CONCLUSION_MARKERS.search(para) else 0.0

        score = q_overlap * 3.0 + kw_density * 5.0 + section_hits * 4.0 + conclusion_bonus * 3.0
        scored.append((score, i, para))

    scored.sort(key=lambda x: (-x[0], x[1]))

    selected_indices: list[tuple[int, str | None]] = []
    total_chars = 0
    for score, idx, para in scored:
        if score <= 0:
            break
        if total_chars + len(para) > budget:
            remaining = budget - total_chars
            if remaining > 100:
                selected_indices.append((idx, para[:remaining] + "…"))
                total_chars += remaining
            break
        selected_indices.append((idx, None))
        total_chars += len(para)

    if not selected_indices:
        return text[:budget]

    result_parts = []
    sorted_sel = sorted(selected_indices, key=lambda x: x[0])
    prev_idx = -2
    for idx, partial in sorted_sel:
        if idx > prev_idx + 1 and result_parts:
            result_parts.append("[...]")
        result_parts.append(partial if partial else paragraphs[idx])
        prev_idx = idx

    return "\n\n".join(result_parts)


def extract_conclusion_tier3(
    text: str,
    section_ids: list[str] | None = None,
    keywords: list[str] | None = None,
    budget: int = 1500,
    **kwargs,
) -> str:
    """Conclusion-aware extraction for Tier 3.

    Uses smart head+tail (like Tier 2) but with Tier 3's smaller budget.
    This addresses the key Round 4 finding: Tier 3 CC is only 27% because
    current_tier3 (passage extraction) misses conclusion sections entirely.
    """
    if not text:
        return ""
    return HypergraphQuery._smart_tier2(text, budget)


# ── Function registry ────────────────────────────────────────────────────

EXTRACT_FUNCTIONS = {
    "current_tier2": extract_current_tier2,
    "current_tier3": extract_current_tier3,
    "kwic": extract_kwic,
    "subagent_sim": extract_subagent_sim,
    "conclusion_tier3": extract_conclusion_tier3,
}


def apply_strategy(
    strategy: Strategy,
    tier: str,
    text: str,
    section_ids: list[str] | None = None,
    keywords: list[str] | None = None,
    question: str = "",
) -> str:
    """Apply a strategy's extraction function for a given tier."""
    fn_name = strategy.tier2_fn if tier == "tier2" else strategy.tier3_fn
    fn = EXTRACT_FUNCTIONS[fn_name]
    budget = strategy.tier2_budget if tier == "tier2" else strategy.tier3_budget

    return fn(
        text,
        section_ids=section_ids,
        keywords=keywords,
        question=question,
        budget=budget,
        context_sentences=strategy.context_sentences,
    )


# ── Strategy definitions ─────────────────────────────────────────────────

STRATEGIES: dict[str, Strategy] = {
    # Baselines
    "current": Strategy(
        name="current",
        tier2_fn="current_tier2",
        tier3_fn="current_tier3",
        description="Head+conclusion T2, §+keyword passages T3",
    ),
    "kwic": Strategy(
        name="kwic",
        tier2_fn="kwic",
        tier3_fn="kwic",
        description="KWIC with 1 context sentence for both tiers",
    ),
    "subagent_sim": Strategy(
        name="subagent_sim",
        tier2_fn="subagent_sim",
        tier3_fn="subagent_sim",
        description="Paragraph-level relevance scoring for both tiers",
    ),

    # Hybrids
    "kwic_t2_current_t3": Strategy(
        name="kwic_t2_current_t3",
        tier2_fn="kwic",
        tier3_fn="current_tier3",
        description="KWIC T2 (high density), current passages T3",
    ),
    "current_t2_subagent_t3": Strategy(
        name="current_t2_subagent_t3",
        tier2_fn="current_tier2",
        tier3_fn="subagent_sim",
        description="Head+conclusion T2, subagent paragraphs T3",
    ),
    "subagent_t2_current_t3": Strategy(
        name="subagent_t2_current_t3",
        tier2_fn="subagent_sim",
        tier3_fn="current_tier3",
        description="Subagent paragraphs T2, current passages T3",
    ),
    "kwic_t2_subagent_t3": Strategy(
        name="kwic_t2_subagent_t3",
        tier2_fn="kwic",
        tier3_fn="subagent_sim",
        description="KWIC T2, subagent paragraphs T3",
    ),

    # Parameter variations
    "current_t2_4k": Strategy(
        name="current_t2_4k",
        tier2_fn="current_tier2",
        tier3_fn="current_tier3",
        tier2_budget=4000,
        description="Current with 4k T2 budget",
    ),
    "current_t2_5k": Strategy(
        name="current_t2_5k",
        tier2_fn="current_tier2",
        tier3_fn="current_tier3",
        tier2_budget=5000,
        description="Current with 5k T2 budget",
    ),
    "kwic_ctx0": Strategy(
        name="kwic_ctx0",
        tier2_fn="kwic",
        tier3_fn="kwic",
        context_sentences=0,
        description="KWIC with 0 context sentences (match only)",
    ),
    "kwic_ctx2": Strategy(
        name="kwic_ctx2",
        tier2_fn="kwic",
        tier3_fn="kwic",
        context_sentences=2,
        description="KWIC with 2 context sentences",
    ),

    # Round 4: Error-analysis-driven strategies
    "current_t3_conclusion": Strategy(
        name="current_t3_conclusion",
        tier2_fn="current_tier2",
        tier3_fn="conclusion_tier3",
        description="Current T2 (3k), conclusion-aware T3 (1.5k)",
    ),
    "current_5k_t3_conclusion": Strategy(
        name="current_5k_t3_conclusion",
        tier2_fn="current_tier2",
        tier3_fn="conclusion_tier3",
        tier2_budget=5000,
        tier3_budget=2000,
        description="Current T2 (5k), conclusion-aware T3 (2k)",
    ),
    "current_5k_t3_kwic2": Strategy(
        name="current_5k_t3_kwic2",
        tier2_fn="current_tier2",
        tier3_fn="kwic",
        tier2_budget=5000,
        context_sentences=2,
        description="Current T2 (5k), KWIC ctx2 T3 (1.5k)",
    ),
    "current_5k_t3_2k": Strategy(
        name="current_5k_t3_2k",
        tier2_fn="current_tier2",
        tier3_fn="current_tier3",
        tier2_budget=5000,
        tier3_budget=2000,
        description="Current T2 (5k), current T3 with 2k budget",
    ),
}
