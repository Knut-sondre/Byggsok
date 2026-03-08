#!/usr/bin/env python3
"""
End-to-end test: realistic legal questions → classification → tier extraction.

Measures how much relevant content each tier captures when real users ask
natural language questions (not § lookups). Tests the full pipeline:
  question → manual classification → resolve_question_with_feedback → tier analysis

Since we don't have an API key, classifications are pre-specified based on
domain knowledge of Norwegian building law.
"""

import json
import re
import statistics
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from byggsok.hypergraph_query import HypergraphQuery

# ---------------------------------------------------------------------------
# Test questions with pre-classified sections, themes, and keywords.
# These represent realistic questions from citizens, architects, lawyers.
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


def count_topic_hits(text: str, topics: list[str]) -> int:
    """Count how many expected topics appear in the text."""
    if not text:
        return 0
    text_lower = text.lower()
    return sum(1 for t in topics if t.lower() in text_lower)


def extract_section_refs(text: str) -> set[str]:
    """Extract § references from text."""
    return set(re.findall(r"§\s*[\d]+-[\d]+[a-z]?", text))


def main():
    hq = HypergraphQuery()

    print("=" * 90)
    print("END-TO-END TEST: REALISTIC QUESTIONS → TIER EXTRACTION")
    print("=" * 90)

    # Aggregate metrics
    all_results = []

    for q in TEST_QUESTIONS:
        print(f"\n{'─' * 90}")
        print(f"Q: {q['question']}")
        print(f"   Sections: {q['sections']}")
        print(f"   Themes: {q['themes']}")
        print(f"   Keywords: {q['keywords']}")

        results = hq.resolve_question_with_feedback(
            q["sections"],
            q["themes"],
            keywords=q["keywords"],
        )

        if not results:
            print("   ⚠ No results!")
            continue

        print(f"   Results: {len(results)} documents")

        # Analyze each tier
        tier_stats = {"tier1": [], "tier2": [], "tier3": []}
        for i, r in enumerate(results):
            score = r.get("relevance_score", 0)
            doc_id = r["id"]
            label = r.get("label", "")[:60]

            # Determine tier and content
            if r.get("full_content"):
                tier = "tier1"
                content = r["full_content"]
            elif r.get("text_snippet"):
                tier = "tier2"
                content = r["text_snippet"]
            elif r.get("relevant_passages"):
                tier = "tier3"
                content = r["relevant_passages"]
            else:
                tier = "tier3"
                content = ""

            topic_hits = count_topic_hits(content, q["expected_topics"])
            topic_total = len(q["expected_topics"])
            section_refs = extract_section_refs(content)
            content_len = len(content)

            tier_stats[tier].append({
                "doc_id": doc_id,
                "score": score,
                "content_len": content_len,
                "topic_hits": topic_hits,
                "topic_total": topic_total,
                "section_refs": len(section_refs),
                "has_passages": bool(r.get("relevant_passages")),
            })

            tag = f"[{tier}]"
            passage_mark = " ←passages" if r.get("relevant_passages") else ""
            print(
                f"   {i+1:2d}. {tag:8s} [score={score:2d}] "
                f"topics={topic_hits}/{topic_total}  "
                f"§refs={len(section_refs):2d}  "
                f"chars={content_len:5d}  "
                f"{doc_id[:40]}{passage_mark}"
            )

        all_results.append({
            "question": q["question"],
            "total_results": len(results),
            "tier_stats": tier_stats,
            "expected_topics": q["expected_topics"],
        })

    # =========================================================================
    # Aggregate analysis
    # =========================================================================
    print(f"\n{'=' * 90}")
    print("AGGREGATE ANALYSIS")
    print("=" * 90)

    # Per-tier topic hit rates
    for tier in ["tier1", "tier2", "tier3"]:
        all_docs = []
        for r in all_results:
            all_docs.extend(r["tier_stats"][tier])

        if not all_docs:
            print(f"\n  {tier.upper()}: no documents")
            continue

        n = len(all_docs)
        avg_topics = statistics.mean(d["topic_hits"] / d["topic_total"] for d in all_docs)
        avg_refs = statistics.mean(d["section_refs"] for d in all_docs)
        avg_chars = statistics.mean(d["content_len"] for d in all_docs)
        with_content = sum(1 for d in all_docs if d["content_len"] > 0)
        with_passages = sum(1 for d in all_docs if d["has_passages"])

        print(f"\n  {tier.upper()} (n={n} docs across {len(all_results)} questions):")
        print(f"    Avg topic coverage:    {avg_topics:.1%}")
        print(f"    Avg § references:      {avg_refs:.1f}")
        print(f"    Avg content chars:     {avg_chars:.0f}")
        print(f"    Docs with content:     {with_content}/{n} ({with_content/n:.0%})")
        if tier == "tier3":
            print(f"    Docs with passages:    {with_passages}/{n} ({with_passages/n:.0%})")

    # Tier 3 with passages vs without
    t3_with = []
    t3_without = []
    for r in all_results:
        for d in r["tier_stats"]["tier3"]:
            if d["has_passages"]:
                t3_with.append(d)
            else:
                t3_without.append(d)

    if t3_with or t3_without:
        print(f"\n  TIER 3 BREAKDOWN:")
        if t3_with:
            avg_topics_w = statistics.mean(d["topic_hits"] / d["topic_total"] for d in t3_with)
            avg_refs_w = statistics.mean(d["section_refs"] for d in t3_with)
            print(f"    With passages (n={len(t3_with)}):    topic={avg_topics_w:.1%}  §refs={avg_refs_w:.1f}")
        if t3_without:
            avg_topics_wo = statistics.mean(d["topic_hits"] / d["topic_total"] for d in t3_without)
            avg_refs_wo = statistics.mean(d["section_refs"] for d in t3_without)
            print(f"    Without passages (n={len(t3_without)}): topic={avg_topics_wo:.1%}  §refs={avg_refs_wo:.1f}")

    # Per-question summary
    print(f"\n{'=' * 90}")
    print("PER-QUESTION SUMMARY")
    print("=" * 90)
    for r in all_results:
        q = r["question"]
        n = r["total_results"]
        t1 = len(r["tier_stats"]["tier1"])
        t2 = len(r["tier_stats"]["tier2"])
        t3 = len(r["tier_stats"]["tier3"])
        t3_passages = sum(1 for d in r["tier_stats"]["tier3"] if d["has_passages"])

        # Overall topic coverage across all tiers
        all_topics = []
        for tier_docs in r["tier_stats"].values():
            for d in tier_docs:
                all_topics.append(d["topic_hits"] / d["topic_total"])
        avg_topic = statistics.mean(all_topics) if all_topics else 0

        print(
            f"  {q[:55]:55s}  n={n:2d}  "
            f"T1={t1} T2={t2} T3={t3} (passages={t3_passages})  "
            f"avg_topic={avg_topic:.0%}"
        )


if __name__ == "__main__":
    main()
