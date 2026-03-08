#!/usr/bin/env python3
"""
Compare three content-extraction strategies for Tier 2 and Tier 3:

  A) CURRENT: Smart head+conclusion (Tier 2) + §+keyword passages (Tier 3)
  B) KWIC:    Keyword-in-context with sentence boundaries for both Tier 2+3
  C) SUBAGENT SIMULATION: Simulates what an LLM subagent would "see" by
     extracting the most question-relevant paragraphs. Since we can't call
     an LLM, we use a dense keyword overlap scorer as a proxy.

Measures: topic coverage, conclusion presence, information density, §-refs.
"""

import re
import statistics
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from byggsok.hypergraph_query import (
    HypergraphQuery,
    _expand_keywords,
    _CONCLUSION_MARKERS,
    _TIER1_SEP,
    _TIER1_HEAD_RATIO,
)

# ---------------------------------------------------------------------------
# Test questions (same as test_real_questions.py)
# ---------------------------------------------------------------------------

TEST_QUESTIONS = [
    {
        "question": "Kan jeg bygge garasje uten å søke?",
        "sections": ["lov:pbl§20-5", "lov:sak10§4-1", "lov:pbl§20-1"],
        "themes": ["unntak-soknadsplikt", "soknadsplikt"],
        "keywords": ["garasje", "søknadsfritt", "søknadsplikt"],
        "expected_topics": ["garasje", "søknadsfritt", "tiltak", "unntak"],
    },
    {
        "question": "Hva er avstandskravene til nabogrense for en bygning?",
        "sections": ["lov:pbl§29-4", "lov:pbl§29-4b"],
        "themes": ["avstand-hovedregel"],
        "keywords": ["avstand", "nabogrense", "4 meter"],
        "expected_topics": ["avstand", "nabogrense", "4 meter", "grense"],
    },
    {
        "question": "Hvordan søke om dispensasjon fra reguleringsplan?",
        "sections": ["lov:pbl§19-1", "lov:pbl§19-2", "lov:pbl§19-4"],
        "themes": ["dispensasjon", "reguleringsplan"],
        "keywords": ["dispensasjon", "reguleringsplan", "vesentlig"],
        "expected_topics": ["dispensasjon", "hensynene", "vesentlig", "reguleringsplan"],
    },
    {
        "question": "Når trenger jeg ferdigattest og hva skjer om jeg ikke får det?",
        "sections": ["lov:pbl§21-10", "lov:sak10§8-1", "lov:pbl§32-8"],
        "themes": ["ferdigattest", "ulovlighetsoppfoelging"],
        "keywords": ["ferdigattest", "midlertidig brukstillatelse"],
        "expected_topics": ["ferdigattest", "brukstillatelse", "sluttkontroll"],
    },
    {
        "question": "Kan kommunen kreve riving av ulovlig tilbygg?",
        "sections": ["lov:pbl§32-3", "lov:pbl§32-1", "lov:pbl§32-5"],
        "themes": ["ulovlighetsoppfoelging"],
        "keywords": ["ulovlig", "riving", "tilbygg", "pålegg"],
        "expected_topics": ["ulovlig", "riving", "pålegg", "retting"],
    },
    {
        "question": "Hva er reglene for bygging i strandsonen?",
        "sections": ["lov:pbl§1-8", "lov:pbl§19-2"],
        "themes": ["strandsone", "dispensasjon"],
        "keywords": ["strandsone", "100-metersbeltet", "byggeforbud"],
        "expected_topics": ["strandsone", "100-meter", "byggeforbud", "sjø"],
    },
    {
        "question": "Trenger jeg ansvarlig søker for å bygge en bod?",
        "sections": ["lov:pbl§20-3", "lov:pbl§20-5", "lov:sak10§4-1", "lov:pbl§23-1"],
        "themes": ["ansvarsrett", "unntak-soknadsplikt"],
        "keywords": ["ansvarlig søker", "bod", "frittliggende"],
        "expected_topics": ["ansvarlig", "søker", "bod", "frittliggende"],
    },
    {
        "question": "Hva er kravene til bruksendring fra kontor til bolig?",
        "sections": ["lov:pbl§20-1", "lov:tek17§1-2", "lov:pbl§31-2"],
        "themes": ["bruksendring"],
        "keywords": ["bruksendring", "kontor", "bolig"],
        "expected_topics": ["bruksendring", "boenhet", "bruksformål"],
    },
    {
        "question": "Når kan kommunen gi midlertidig brukstillatelse?",
        "sections": ["lov:pbl§21-10", "lov:sak10§8-1", "lov:sak10§8-2"],
        "themes": ["midlertidig-brukstillatelse", "ferdigattest"],
        "keywords": ["midlertidig brukstillatelse", "gjenstående arbeid"],
        "expected_topics": ["midlertidig", "brukstillatelse", "gjenstående"],
    },
    {
        "question": "Hva er kravene til universell utforming i nye bygg?",
        "sections": ["lov:pbl§29-3", "lov:tek17§12-1", "lov:tek17§12-2"],
        "themes": ["universell-utforming"],
        "keywords": ["universell utforming", "tilgjengelighet"],
        "expected_topics": ["universell", "utforming", "tilgjengelighet"],
    },
]


# ---------------------------------------------------------------------------
# Strategy B: KWIC — Keyword-In-Context with sentence boundaries
# ---------------------------------------------------------------------------

# Sentence boundary: period/question/exclamation followed by whitespace + capital
# or newline (paragraph boundary)
_SENT_BOUNDARY = re.compile(r"(?<=[.!?])\s+(?=[A-ZÆØÅ])|(?:\n\s*\n)")


def _split_sentences(text: str) -> list[tuple[int, int, str]]:
    """Split text into (start, end, sentence) tuples."""
    boundaries = [0]
    for m in _SENT_BOUNDARY.finditer(text):
        boundaries.append(m.start())
    boundaries.append(len(text))

    sentences = []
    for i in range(len(boundaries) - 1):
        s = boundaries[i]
        e = boundaries[i + 1]
        sent = text[s:e].strip()
        if sent:
            sentences.append((s, e, sent))
    return sentences


def kwic_extract(
    text: str,
    keywords: list[str],
    section_ids: list[str] | None = None,
    max_chars: int = 3000,
    context_sentences: int = 1,
) -> str:
    """Extract sentences containing keywords with N context sentences around each.

    Returns keyword-in-context passages up to max_chars budget.
    § patterns and keywords both contribute, with § hits scored higher.
    """
    if not text:
        return ""

    sentences = _split_sentences(text)
    if not sentences:
        return text[:max_chars] if len(text) > max_chars else text

    # Score each sentence
    expanded_kw = _expand_keywords(keywords) if keywords else []
    kw_patterns = [re.compile(re.escape(kw), re.IGNORECASE) for kw in expanded_kw]

    # Build § patterns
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
        # § matches worth 5 points each
        for pat in section_patterns:
            if pat.search(sent):
                score += 5.0
        # keyword matches worth 2 points each
        for pat in kw_patterns:
            if pat.search(sent):
                score += 2.0
        sentence_scores.append(score)

    # Select sentences: any with score > 0, plus context_sentences around them
    selected = set()
    for i, score in enumerate(sentence_scores):
        if score > 0:
            for j in range(max(0, i - context_sentences),
                           min(len(sentences), i + context_sentences + 1)):
                selected.add(j)

    if not selected:
        # Fallback: first sentences up to budget
        result = []
        total = 0
        for _, _, sent in sentences:
            if total + len(sent) > max_chars:
                break
            result.append(sent)
            total += len(sent)
        return " ".join(result)

    # Build output from selected sentences in order, within budget
    sorted_selected = sorted(selected)
    result_parts = []
    total = 0
    prev_idx = -2  # track gaps for [...] markers

    for idx in sorted_selected:
        _, _, sent = sentences[idx]
        if total + len(sent) > max_chars:
            break
        if idx > prev_idx + 1 and result_parts:
            result_parts.append("[...]")
            total += 6
        result_parts.append(sent)
        total += len(sent)
        prev_idx = idx

    return " ".join(result_parts)


# ---------------------------------------------------------------------------
# Strategy C: Simulated subagent — dense keyword overlap scoring per paragraph
# ---------------------------------------------------------------------------

_PARA_SPLIT = re.compile(r"\n\s*\n")


def subagent_simulation(
    text: str,
    question: str,
    keywords: list[str],
    section_ids: list[str] | None = None,
    max_chars: int = 3000,
) -> str:
    """Simulate what a subagent summarizer would extract.

    Since we can't call an LLM, this proxy:
    1. Splits document into paragraphs
    2. Scores each paragraph by dense keyword+question overlap
    3. Selects highest-scoring paragraphs up to budget
    4. Returns them in document order

    This approximates an LLM's ability to identify question-relevant
    paragraphs, which is the core value of the subagent approach.
    """
    if not text:
        return ""

    # Split into paragraphs
    paragraphs = [p.strip() for p in _PARA_SPLIT.split(text) if p.strip()]
    if not paragraphs:
        return text[:max_chars]

    # Build scoring terms from question + keywords + synonyms
    question_words = set(re.findall(r"\b\w{3,}\b", question.lower()))
    expanded_kw = _expand_keywords(keywords) if keywords else []
    kw_set = {kw.lower() for kw in expanded_kw}

    # § patterns
    section_patterns = []
    if section_ids:
        for sid in section_ids:
            m = re.search(r"§(.+)$", sid)
            if m:
                num = m.group(1)
                escaped = re.escape(num).replace(r"\-", r"[\-–]")
                section_patterns.append(re.compile(r"§\s*" + escaped, re.IGNORECASE))

    # Score paragraphs
    scored = []
    for i, para in enumerate(paragraphs):
        para_lower = para.lower()
        para_words = set(re.findall(r"\b\w{3,}\b", para_lower))

        # 1. Question-word overlap (Jaccard-like)
        if question_words:
            q_overlap = len(question_words & para_words) / len(question_words)
        else:
            q_overlap = 0

        # 2. Keyword density
        kw_hits = sum(1 for kw in kw_set if kw in para_lower)
        kw_density = kw_hits / max(len(kw_set), 1)

        # 3. § reference hits
        section_hits = sum(1 for p in section_patterns if p.search(para))

        # 4. Conclusion marker bonus
        conclusion_bonus = 1.0 if _CONCLUSION_MARKERS.search(para) else 0.0

        # Combined score
        score = (
            q_overlap * 3.0
            + kw_density * 5.0
            + section_hits * 4.0
            + conclusion_bonus * 3.0
        )

        scored.append((score, i, para))

    # Sort by score descending, then select top paragraphs within budget
    scored.sort(key=lambda x: (-x[0], x[1]))

    selected_indices = set()
    total_chars = 0
    for score, idx, para in scored:
        if score <= 0:
            break
        if total_chars + len(para) > max_chars:
            # Try to fit partial
            remaining = max_chars - total_chars
            if remaining > 100:
                selected_indices.add((idx, para[:remaining] + "…"))
                total_chars += remaining
            break
        selected_indices.add((idx, None))  # None = use full para
        total_chars += len(para)

    if not selected_indices:
        return text[:max_chars]

    # Output in document order
    result_parts = []
    sorted_sel = sorted(selected_indices, key=lambda x: x[0])
    prev_idx = -2
    for idx, partial in sorted_sel:
        if idx > prev_idx + 1 and result_parts:
            result_parts.append("[...]")
        result_parts.append(partial if partial else paragraphs[idx])
        prev_idx = idx

    return "\n\n".join(result_parts)


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------

def count_topic_hits(text: str, topics: list[str]) -> int:
    if not text:
        return 0
    text_lower = text.lower()
    return sum(1 for t in topics if t.lower() in text_lower)


def has_conclusion(text: str) -> bool:
    if not text:
        return False
    return bool(_CONCLUSION_MARKERS.search(text))


def count_section_refs(text: str) -> int:
    return len(set(re.findall(r"§\s*[\d]+-[\d]+[a-z]?", text)))


def info_density(text: str, topics: list[str], keywords: list[str]) -> float:
    """Relevant content per 1000 chars. Higher = more dense."""
    if not text or len(text) == 0:
        return 0.0
    text_lower = text.lower()
    hits = 0
    for t in topics:
        hits += len(re.findall(re.escape(t.lower()), text_lower))
    for kw in keywords:
        hits += len(re.findall(re.escape(kw.lower()), text_lower))
    return hits / (len(text) / 1000)


# ---------------------------------------------------------------------------
# Main comparison
# ---------------------------------------------------------------------------

def main():
    hq = HypergraphQuery()

    print("=" * 100)
    print("STRATEGY COMPARISON: Current vs KWIC vs Subagent-simulation")
    print("=" * 100)

    # Collect per-strategy, per-tier, per-question metrics
    # strategies: A=current, B=KWIC, C=subagent_sim
    strategy_names = ["A:Current", "B:KWIC", "C:SubagentSim"]
    tier_names = ["tier2", "tier3"]

    # {strategy: {tier: [metrics_dicts]}}
    all_metrics = {s: {t: [] for t in tier_names} for s in strategy_names}

    for qi, q in enumerate(TEST_QUESTIONS):
        print(f"\n{'─' * 100}")
        print(f"Q{qi+1}: {q['question']}")

        # Get ranked results (without enrichment — we'll apply our own)
        results = hq.resolve_question_with_feedback(
            q["sections"], q["themes"], keywords=q["keywords"],
            top_n_full_content=5, mid_n_snippets=5,
        )

        if not results:
            print("  No results")
            continue

        # Process Tier 2 (indices 5-9) and Tier 3 (indices 10-14)
        for tier_name, start_idx, end_idx in [("tier2", 5, 10), ("tier3", 10, 15)]:
            budget = 3000 if tier_name == "tier2" else 1500

            for i in range(start_idx, min(end_idx, len(results))):
                r = results[i]
                doc_id = r["id"]
                full_text = hq.read_full_content(doc_id)

                if not full_text:
                    # No content file — all strategies get the same fallback
                    for s in strategy_names:
                        all_metrics[s][tier_name].append({
                            "doc_id": doc_id,
                            "topic_cov": 0, "topic_total": len(q["expected_topics"]),
                            "has_concl": False, "section_refs": 0,
                            "chars": 0, "density": 0.0,
                            "question_idx": qi,
                        })
                    continue

                # ── Strategy A: Current implementation ──
                if tier_name == "tier2":
                    a_text = hq._smart_tier2(full_text, budget)
                else:
                    a_text = hq._extract_relevant_passages(
                        full_text, section_ids=q["sections"],
                        keywords=q["keywords"], max_chars=budget,
                    ) or ""

                # ── Strategy B: KWIC ──
                b_text = kwic_extract(
                    full_text, q["keywords"],
                    section_ids=q["sections"], max_chars=budget,
                    context_sentences=1,
                )

                # ── Strategy C: Subagent simulation ──
                c_text = subagent_simulation(
                    full_text, q["question"], q["keywords"],
                    section_ids=q["sections"], max_chars=budget,
                )

                for s, text in zip(strategy_names, [a_text, b_text, c_text]):
                    topics = count_topic_hits(text, q["expected_topics"])
                    all_metrics[s][tier_name].append({
                        "doc_id": doc_id,
                        "topic_cov": topics,
                        "topic_total": len(q["expected_topics"]),
                        "has_concl": has_conclusion(text),
                        "section_refs": count_section_refs(text),
                        "chars": len(text),
                        "density": info_density(text, q["expected_topics"], q["keywords"]),
                        "question_idx": qi,
                    })

        # Per-question mini-report
        print(f"  {'Strategy':<18} {'Tier':<6} {'TopicCov':>9} {'Concl%':>7} {'§refs':>6} {'Chars':>6} {'Density':>8}")
        for tier in tier_names:
            for s in strategy_names:
                docs = [d for d in all_metrics[s][tier] if d["question_idx"] == qi]
                if not docs:
                    continue
                avg_tc = statistics.mean(d["topic_cov"] / max(d["topic_total"], 1) for d in docs)
                concl_pct = sum(1 for d in docs if d["has_concl"]) / len(docs)
                avg_refs = statistics.mean(d["section_refs"] for d in docs)
                avg_chars = statistics.mean(d["chars"] for d in docs)
                avg_dens = statistics.mean(d["density"] for d in docs)
                print(f"  {s:<18} {tier:<6} {avg_tc:>8.0%} {concl_pct:>6.0%} {avg_refs:>6.1f} {avg_chars:>6.0f} {avg_dens:>8.2f}")

    # =========================================================================
    # Aggregate comparison
    # =========================================================================
    print(f"\n{'=' * 100}")
    print("AGGREGATE COMPARISON (all 10 questions)")
    print("=" * 100)

    print(f"\n  {'Strategy':<18} {'Tier':<6} {'N':>4} {'TopicCov':>9} {'Concl%':>7} "
          f"{'§refs':>6} {'AvgChars':>9} {'Density':>8} {'HasContent':>11}")

    for tier in tier_names:
        for s in strategy_names:
            docs = all_metrics[s][tier]
            if not docs:
                continue
            n = len(docs)
            avg_tc = statistics.mean(d["topic_cov"] / max(d["topic_total"], 1) for d in docs)
            concl_pct = sum(1 for d in docs if d["has_concl"]) / n
            avg_refs = statistics.mean(d["section_refs"] for d in docs)
            avg_chars = statistics.mean(d["chars"] for d in docs)
            avg_dens = statistics.mean(d["density"] for d in docs)
            has_content = sum(1 for d in docs if d["chars"] > 0)
            print(
                f"  {s:<18} {tier:<6} {n:>4} {avg_tc:>8.1%} {concl_pct:>6.1%} "
                f"{avg_refs:>6.1f} {avg_chars:>9.0f} {avg_dens:>8.2f} "
                f"{has_content}/{n}"
            )
        print()

    # =========================================================================
    # Head-to-head: which strategy wins per document?
    # =========================================================================
    print(f"\n{'=' * 100}")
    print("HEAD-TO-HEAD: Which strategy has highest topic coverage per doc?")
    print("=" * 100)

    for tier in tier_names:
        wins = {s: 0 for s in strategy_names}
        ties = 0
        total = 0

        a_docs = all_metrics["A:Current"][tier]
        b_docs = all_metrics["B:KWIC"][tier]
        c_docs = all_metrics["C:SubagentSim"][tier]

        for a, b, c in zip(a_docs, b_docs, c_docs):
            total += 1
            scores = {
                "A:Current": a["topic_cov"],
                "B:KWIC": b["topic_cov"],
                "C:SubagentSim": c["topic_cov"],
            }
            max_score = max(scores.values())
            winners = [s for s, v in scores.items() if v == max_score]
            if len(winners) == len(strategy_names):
                ties += 1
            else:
                for w in winners:
                    wins[w] += 1 / len(winners)  # split credit for ties

        print(f"\n  {tier.upper()} (n={total}):")
        for s in strategy_names:
            print(f"    {s:<18} wins: {wins[s]:5.1f} ({wins[s]/max(total,1):.0%})")
        print(f"    {'Ties':<18}       {ties:5d} ({ties/max(total,1):.0%})")

    # =========================================================================
    # Information density comparison
    # =========================================================================
    print(f"\n{'=' * 100}")
    print("INFORMATION DENSITY: relevant hits per 1000 chars")
    print("=" * 100)

    for tier in tier_names:
        print(f"\n  {tier.upper()}:")
        for s in strategy_names:
            docs = [d for d in all_metrics[s][tier] if d["chars"] > 0]
            if not docs:
                print(f"    {s:<18} no docs with content")
                continue
            avg_dens = statistics.mean(d["density"] for d in docs)
            med_dens = statistics.median(d["density"] for d in docs)
            print(f"    {s:<18} mean={avg_dens:.2f}  median={med_dens:.2f}  (n={len(docs)})")

    # =========================================================================
    # Qualitative: show one example per tier for comparison
    # =========================================================================
    print(f"\n{'=' * 100}")
    print("EXAMPLE: Q3 (dispensasjon) — first Tier 2 and Tier 3 doc")
    print("=" * 100)

    q = TEST_QUESTIONS[2]  # dispensasjon
    results = hq.resolve_question_with_feedback(
        q["sections"], q["themes"], keywords=q["keywords"],
    )

    for tier_label, idx in [("TIER 2 (doc #6)", 5), ("TIER 3 (doc #11)", 10)]:
        if idx >= len(results):
            continue
        r = results[idx]
        full_text = hq.read_full_content(r["id"])
        if not full_text:
            continue

        budget = 3000 if "2" in tier_label else 1500
        a_text = (hq._smart_tier2(full_text, budget) if "2" in tier_label
                  else hq._extract_relevant_passages(
                      full_text, section_ids=q["sections"],
                      keywords=q["keywords"], max_chars=budget) or "")
        b_text = kwic_extract(full_text, q["keywords"],
                              section_ids=q["sections"], max_chars=budget)
        c_text = subagent_simulation(full_text, q["question"], q["keywords"],
                                     section_ids=q["sections"], max_chars=budget)

        print(f"\n  ── {tier_label}: {r['id']} ──")
        print(f"  Full text: {len(full_text)} chars")
        for label, text in [("A:Current", a_text), ("B:KWIC", b_text), ("C:SubagentSim", c_text)]:
            tc = count_topic_hits(text, q["expected_topics"])
            refs = count_section_refs(text)
            concl = has_conclusion(text)
            dens = info_density(text, q["expected_topics"], q["keywords"])
            print(f"\n  [{label}] chars={len(text)} topics={tc}/{len(q['expected_topics'])} "
                  f"§refs={refs} concl={concl} density={dens:.2f}")
            # Show first 300 chars
            preview = text[:300].replace("\n", " ")
            print(f"    Preview: {preview}...")


if __name__ == "__main__":
    main()
