#!/usr/bin/env python3
"""Vector embedding index for Byggsok semantic search.

Pre-computes and caches document embeddings using a multilingual
sentence-transformer model.  Supports both build-time generation
(saved to disk as .npy) and lazy runtime loading.

Supports E5-style models that require query/passage prefixes.
Model name and prefix configuration are stored in meta.json
alongside the embeddings cache to ensure consistency.

Usage:
    from byggsok.embeddings import EmbeddingIndex
    idx = EmbeddingIndex()
    idx.build(documents)         # one-time, saves to cache
    results = idx.search(query)  # [(doc_id, similarity), ...]
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)

# Default model — MiniLM-L12-v2, best tested for Norwegian legal text.
# 384-dimensional embeddings, no prefix required.
# Evaluated against E5-large (1024d) and E5-base (768d) — MiniLM won
# with delta 0.316 (synonym-negative separation) vs E5's 0.068.
# E5 models scored UTILSTREKKELIG due to poor discrimination between
# related and unrelated concepts. See research/embedding-evaluering.json.
DEFAULT_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DEFAULT_QUERY_PREFIX = ""
DEFAULT_PASSAGE_PREFIX = ""

# Cache directory for pre-computed embeddings
CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "embeddings_cache"


class EmbeddingIndex:
    """Semantic search index using sentence-transformer embeddings.

    Embeddings are cached to disk after first build, so subsequent
    loads are fast (~50ms for 627 docs).  Rebuilding is only needed
    when documents change.
    """

    def __init__(
        self,
        model_name: str = DEFAULT_MODEL,
        cache_dir: Path | None = None,
        query_prefix: str = DEFAULT_QUERY_PREFIX,
        passage_prefix: str = DEFAULT_PASSAGE_PREFIX,
    ):
        self._model_name = model_name
        self._cache_dir = cache_dir or CACHE_DIR
        self._query_prefix = query_prefix
        self._passage_prefix = passage_prefix
        self._model: Any = None
        self._doc_ids: list[str] = []
        self._embeddings: np.ndarray | None = None

    def _load_model(self) -> Any:
        """Load sentence-transformer model lazily."""
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            logger.info("Laster embedding-modell: %s", self._model_name)
            self._model = SentenceTransformer(self._model_name)
        return self._model

    def build(self, documents: list[tuple[str, str]], save: bool = True) -> None:
        """Build embedding index from (doc_id, text) pairs.

        Args:
            documents: List of (doc_id, searchable_text) tuples.
            save: If True, cache embeddings to disk for fast reload.
        """
        model = self._load_model()
        self._doc_ids = [doc_id for doc_id, _ in documents]
        texts = [self._passage_prefix + text for _, text in documents]

        logger.info("Genererer embeddings for %d dokumenter...", len(texts))
        self._embeddings = model.encode(
            texts,
            show_progress_bar=True,
            normalize_embeddings=True,  # for cosine similarity via dot product
            batch_size=64,
        )
        logger.info(
            "Embeddings generert: shape=%s", self._embeddings.shape
        )

        if save:
            self._save_cache()

    def _save_cache(self) -> None:
        """Save embeddings, doc IDs, and model metadata to disk."""
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        np.save(self._cache_dir / "embeddings.npy", self._embeddings)
        with open(self._cache_dir / "doc_ids.json", "w") as f:
            json.dump(self._doc_ids, f)
        # Save model config so load_cache restores the correct prefixes
        meta = {
            "model_name": self._model_name,
            "query_prefix": self._query_prefix,
            "passage_prefix": self._passage_prefix,
        }
        with open(self._cache_dir / "meta.json", "w") as f:
            json.dump(meta, f, indent=2)
        logger.info("Embeddings cachet til %s", self._cache_dir)

    def load_cache(self) -> bool:
        """Load pre-computed embeddings from disk.

        Returns True if cache was loaded successfully, False otherwise.
        Also restores model name and prefixes from meta.json if present.
        """
        emb_path = self._cache_dir / "embeddings.npy"
        ids_path = self._cache_dir / "doc_ids.json"
        if not emb_path.exists() or not ids_path.exists():
            return False

        self._embeddings = np.load(emb_path)
        with open(ids_path) as f:
            self._doc_ids = json.load(f)

        if len(self._doc_ids) != self._embeddings.shape[0]:
            logger.warning("Cache mismatch: %d IDs vs %d embeddings",
                         len(self._doc_ids), self._embeddings.shape[0])
            self._embeddings = None
            self._doc_ids = []
            return False

        # Restore model config from meta.json
        meta_path = self._cache_dir / "meta.json"
        if meta_path.exists():
            with open(meta_path) as f:
                meta = json.load(f)
            self._model_name = meta.get("model_name", self._model_name)
            self._query_prefix = meta.get("query_prefix", self._query_prefix)
            self._passage_prefix = meta.get("passage_prefix", self._passage_prefix)
            logger.info("Modell-config lastet fra meta.json: %s", self._model_name)

        logger.info("Lastet %d cachet embeddings fra disk", len(self._doc_ids))
        return True

    def search(self, query: str, top_k: int = 50) -> list[tuple[str, float]]:
        """Find documents most similar to the query.

        Args:
            query: Natural language search query.
            top_k: Maximum results to return.

        Returns:
            List of (doc_id, cosine_similarity) pairs, sorted descending.
        """
        if self._embeddings is None or not self._doc_ids:
            return []

        model = self._load_model()
        query_emb = model.encode(
            [self._query_prefix + query], normalize_embeddings=True
        )

        # Cosine similarity via dot product (embeddings are normalized)
        similarities = np.dot(self._embeddings, query_emb.T).flatten()

        # Get top-k indices
        top_indices = np.argsort(similarities)[::-1][:top_k]
        results = [
            (self._doc_ids[i], float(similarities[i]))
            for i in top_indices
            if similarities[i] > 0.0
        ]
        return results

    @property
    def size(self) -> int:
        """Number of indexed documents."""
        return len(self._doc_ids)

    @property
    def is_loaded(self) -> bool:
        """Whether embeddings are available for search."""
        return self._embeddings is not None and len(self._doc_ids) > 0
