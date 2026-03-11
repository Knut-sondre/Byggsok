#!/usr/bin/env python3
"""BM25 search index with Norwegian stemming for Byggsok.

Provides:
- NorwegianTokenizer: tokenization + Snowball stemming for Norwegian
- BM25Index: BM25Okapi search over document corpus
- rrf_fuse(): Reciprocal Rank Fusion for combining ranked lists
"""

from __future__ import annotations

import re
from typing import Any

import Stemmer
from rank_bm25 import BM25Okapi

# Norwegian stop words — common function words that add noise to search.
# Kept minimal to avoid removing legally significant terms.
STOP_WORDS = frozenset({
    "og", "i", "er", "det", "at", "en", "et", "den", "til", "som",
    "på", "de", "for", "med", "av", "har", "fra", "om", "kan",
    "vil", "var", "ikke", "etter", "men", "da", "skal", "bli",
    "ble", "vi", "han", "hun", "dette", "sin", "seg", "eller",
    "så", "når", "nå", "også", "andre", "alle", "mange", "noen",
    "meg", "deg", "oss", "dem", "jeg", "du",
    "hva", "hvor", "hvordan", "hvorfor",
    "denne", "disse", "her", "der", "være", "vært", "blir", "blitt",
    "hadde", "kunne", "ville", "skulle", "måtte", "få", "får",
    "fikk", "gjøre", "gjort", "ha", "hele", "hvis", "ingen",
    "inn", "ut", "opp", "ned", "over", "under", "mellom",
})


class NorwegianTokenizer:
    """Tokenize and stem Norwegian text using Snowball stemmer."""

    def __init__(self):
        self._stemmer = Stemmer.Stemmer("norwegian")

    def tokenize(self, text: str) -> list[str]:
        """Tokenize, lowercase, remove stop words, and stem."""
        tokens = re.findall(r"\b\w+\b", text.lower())
        tokens = [t for t in tokens if t not in STOP_WORDS and len(t) > 1]
        return self._stemmer.stemWords(tokens)

    def tokenize_no_stem(self, text: str) -> list[str]:
        """Tokenize without stemming (for exact-match scenarios)."""
        tokens = re.findall(r"\b\w+\b", text.lower())
        return [t for t in tokens if t not in STOP_WORDS and len(t) > 1]


class BM25Index:
    """BM25Okapi search index over a document corpus.

    Documents are indexed by concatenating label (repeated for boost)
    and text body.  Norwegian stemming is applied at both index and
    query time for morphological normalization.
    """

    def __init__(self, tokenizer: NorwegianTokenizer | None = None):
        self._tokenizer = tokenizer or NorwegianTokenizer()
        self._doc_ids: list[str] = []
        self._index: BM25Okapi | None = None

    def build(self, documents: list[tuple[str, str]]) -> None:
        """Build the index from (doc_id, text) pairs.

        Args:
            documents: List of (doc_id, searchable_text) tuples.
        """
        corpus: list[list[str]] = []
        self._doc_ids = []
        for doc_id, text in documents:
            tokens = self._tokenizer.tokenize(text)
            corpus.append(tokens)
            self._doc_ids.append(doc_id)
        if corpus:
            self._index = BM25Okapi(corpus)

    def search(self, query: str, top_k: int = 50) -> list[tuple[str, float]]:
        """Search the index and return (doc_id, bm25_score) pairs.

        Returns up to top_k results sorted by score descending.
        Only results with score > 0 are returned.
        """
        if not self._index or not self._doc_ids:
            return []
        tokens = self._tokenizer.tokenize(query)
        if not tokens:
            return []
        scores = self._index.get_scores(tokens)
        results = [
            (self._doc_ids[i], float(scores[i]))
            for i in range(len(scores))
            if scores[i] > 0
        ]
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:top_k]

    @property
    def size(self) -> int:
        """Number of indexed documents."""
        return len(self._doc_ids)


def rrf_fuse(
    *rank_lists: list[tuple[str, float]],
    k: int = 60,
) -> dict[str, float]:
    """Reciprocal Rank Fusion — combine multiple ranked result lists.

    Each rank_list is a list of (doc_id, score) tuples, sorted by score
    descending.  The rank position (0-indexed) is derived from the list
    order.

    RRF score for a document is: sum(1 / (k + rank_i)) across all lists
    where the document appears.  k=60 is the standard default from the
    original RRF paper (Cormack et al., 2009).

    Args:
        *rank_lists: Variable number of ranked result lists.
        k: Smoothing constant (default 60).

    Returns:
        Dict mapping doc_id → fused RRF score, suitable for sorting.
    """
    fused: dict[str, float] = {}
    for rank_list in rank_lists:
        for rank, (doc_id, _score) in enumerate(rank_list):
            fused[doc_id] = fused.get(doc_id, 0.0) + 1.0 / (k + rank)
    return fused
