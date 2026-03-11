#!/usr/bin/env python3
"""
Query layer for the Byggsok hypergraph.

Loads hypergraph.json and provides traversal, lookup and filtering
across all node types: law sections, documents, themes, concepts,
chapters and cross-references.

Usage:
    from byggsok.hypergraph_query import HypergraphQuery
    hg = HypergraphQuery()
    results = hg.lookup_section("29-4")
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any


DEFAULT_HYPERGRAPH = Path(__file__).resolve().parent.parent / "hypergraph.json"

# Tier 1 content extraction: head+conclusion for long documents.
# Section markers that typically introduce the legal conclusion or decision.
_CONCLUSION_MARKERS = re.compile(
    r"^#{1,4}\s*(?:konklusjon|oppsummering|departementets\s+vurdering"
    r"|ombudets\s+uttalelse|sammenfattende\s+vurdering|sammenfatning"
    r"|resultat|avslutning|vedtak)\b",
    re.IGNORECASE | re.MULTILINE,
)
_TIER1_HEAD_RATIO = 0.6  # 60% head, up to 40% conclusion/tail
_TIER1_SEP = "\n\n[...]\n\n"

# Synonym table for common legal terms in Norwegian building law.
# Improves keyword recall when questions use different words than documents.
LEGAL_SYNONYMS: dict[str, list[str]] = {
    "tomtegrense": ["nabogrense", "grense"],
    "nabogrense": ["tomtegrense", "grense"],
    "bygge": ["oppføre", "tiltak", "oppføring"],
    "oppføre": ["bygge", "tiltak", "oppføring"],
    "garasje": ["frittliggende", "småhus"],
    "søke": ["søknadsplikt", "søknad"],
    "søknad": ["søknadsplikt", "søke"],
    "søknadsplikt": ["søknad", "søke"],
    "dispensasjon": ["unntak", "fravikelse"],
    "unntak": ["dispensasjon", "fravikelse"],
    "avstand": ["avstandskrav", "avstandsbestemmelse"],
    "avstandskrav": ["avstand", "avstandsbestemmelse"],
    "høyde": ["gesimshøyde", "mønehøyde", "byggehøyde"],
    "gesimshøyde": ["høyde", "mønehøyde"],
    "mønehøyde": ["høyde", "gesimshøyde"],
    "tilbygg": ["påbygg", "utvidelse"],
    "påbygg": ["tilbygg", "utvidelse"],
    "ferdigattest": ["brukstillatelse", "sluttkontroll"],
    "brukstillatelse": ["ferdigattest", "midlertidig brukstillatelse"],
    "ansvarsrett": ["ansvar", "sentral godkjenning"],
    "ulovlig": ["ulovlighet", "ulovlighetsoppfølging"],
    "reguleringsplan": ["detaljregulering", "regulering"],
    "bruksendring": ["bruksformål", "omregulering"],
    "rivning": ["rive", "riving"],
    "rive": ["rivning", "riving"],
    "strandsone": ["100-metersbeltet", "byggeforbud sjø"],
    "rekkefølgekrav": ["rekkefølgebestemmelse"],
    "tilsyn": ["tilsynsmyndighet", "kontroll"],
}


def _expand_keywords(keywords: list[str]) -> list[str]:
    """Expand keywords with legal synonyms for better recall."""
    expanded = list(keywords)
    for kw in keywords:
        kw_lower = kw.lower()
        for synonym in LEGAL_SYNONYMS.get(kw_lower, []):
            if synonym not in expanded and synonym.lower() not in {k.lower() for k in expanded}:
                expanded.append(synonym)
    return expanded


class HypergraphQuery:
    """In-memory query engine over the Byggsok regulatory hypergraph."""

    def __init__(self, path: Path | str | None = None):
        path = Path(path) if path else DEFAULT_HYPERGRAPH
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self._raw = data
        self.stats: dict = data.get("stats", {})

        # Index nodes by id and by type
        self._nodes_by_id: dict[str, dict] = {}
        self._nodes_by_type: dict[str, list[dict]] = {}
        for node in data.get("nodes", []):
            self._nodes_by_id[node["id"]] = node
            self._nodes_by_type.setdefault(node["type"], []).append(node)

        # Index hyperedges by document id
        self._edges_by_doc: dict[str, dict] = {}
        # Index hyperedges by section id
        self._edges_by_section: dict[str, list[dict]] = {}
        # Index hyperedges by theme id
        self._edges_by_theme: dict[str, list[dict]] = {}
        # Index hyperedges by concept id
        self._edges_by_concept: dict[str, list[dict]] = {}

        for edge in data.get("hyperedges", []):
            self._edges_by_doc[edge["document"]] = edge
            for sec in edge.get("sections", []):
                # Handle typed sections (dict with "id" key) and flat strings
                sec_id = sec["id"] if isinstance(sec, dict) else sec
                self._edges_by_section.setdefault(sec_id, []).append(edge)
            for theme in edge.get("themes", []):
                self._edges_by_theme.setdefault(theme, []).append(edge)
            for concept in edge.get("concepts", []):
                self._edges_by_concept.setdefault(concept, []).append(edge)

        # Paragraph index (section id -> list of document ids)
        self._paragraph_index: dict[str, list[str]] = data.get("paragraph_index", {})

        # Lazy full-text search index (doc_id → full clean text).
        # Built on first keyword search to avoid startup cost.
        self._search_text_cache: dict[str, str] | None = None

        # Lazy BM25 index with Norwegian stemming.
        # Built on first bm25_search() call.
        self._bm25_index: Any = None
        self._tokenizer: Any = None

        # Lazy embedding index for semantic search.
        # Loaded from cache on first embedding_search() call.
        self._embedding_index: Any = None

        # Reverse index: reference string → document node ID.
        # Enables lookup of legacy PBL IDs (e.g. "08_2303-11") that now
        # live as KDD docs (e.g. "dok:data:kdd-2008-08-2303-11").
        self._ref_to_doc_id: dict[str, str] = {}
        for node in self._nodes_by_type.get("document", []):
            ref = node.get("reference", "")
            if ref:
                self._ref_to_doc_id[ref] = node["id"]
                # Also index normalized forms: 08/2303-11 → 08_2303-11
                self._ref_to_doc_id[ref.replace("/", "_")] = node["id"]

    # ---- Node access ----

    def node(self, node_id: str) -> dict | None:
        """Get a node by its full ID (e.g. 'lov:pbl§29-4')."""
        return self._nodes_by_id.get(node_id)

    def nodes_of_type(self, node_type: str) -> list[dict]:
        """Get all nodes of a given type."""
        return self._nodes_by_type.get(node_type, [])

    # ---- Section lookups ----

    def _resolve_section_id(self, section: str) -> str:
        """Normalise a section reference to a full node ID.

        Accepts:
            "29-4"          -> "lov:pbl§29-4"
            "pbl§29-4"      -> "lov:pbl§29-4"
            "lov:pbl§29-4"  -> "lov:pbl§29-4"
            "sak10§4-1"     -> "lov:sak10§4-1"
            "tek17§6-4"     -> "lov:tek17§6-4"
        """
        if section.startswith("lov:"):
            return section
        if "§" in section:
            return f"lov:{section}"
        # Bare section number — default to pbl
        return f"lov:pbl§{section}"

    def lookup_section(self, section: str) -> dict | None:
        """Look up a law section node.

        Returns the section node enriched with related data:
        - documents: list of document nodes referencing this section
        - chapter: the parent chapter node
        - themes: themes covering this section (via documents)
        - concepts: concepts found in documents about this section
        """
        node_id = self._resolve_section_id(section)
        node = self._nodes_by_id.get(node_id)
        if not node or node["type"] != "law_section":
            return None

        result = dict(node)

        # Find documents via paragraph index
        doc_ids = self._paragraph_index.get(node_id, [])
        result["documents"] = [self._nodes_by_id[d] for d in doc_ids if d in self._nodes_by_id]

        # Parent chapter
        if "chapter" in node:
            result["chapter_node"] = self._nodes_by_id.get(node["chapter"])

        # Themes and concepts from edges that reference this section
        edges = self._edges_by_section.get(node_id, [])
        theme_ids = set()
        concept_ids = set()
        for edge in edges:
            theme_ids.update(edge.get("themes", []))
            concept_ids.update(edge.get("concepts", []))

        # Merge node-level detected themes/concepts (from fulltext enrichment)
        for dt in node.get("detected_themes", []):
            tid = f"tema:{dt}" if not dt.startswith("tema:") else dt
            theme_ids.add(tid)
        for dc in node.get("detected_concepts", []):
            cid = dc if dc.startswith("begrep:") else f"begrep:{dc}"
            concept_ids.add(cid)

        result["themes"] = [self._nodes_by_id[t] for t in sorted(theme_ids) if t in self._nodes_by_id]
        result["concepts"] = [self._nodes_by_id[c] for c in sorted(concept_ids) if c in self._nodes_by_id]

        return result

    def sections_for_law(self, law: str = "pbl") -> list[dict]:
        """Get all sections for a given law, sorted by section number."""
        sections = [n for n in self._nodes_by_type.get("law_section", []) if n.get("law") == law]
        return sorted(sections, key=lambda n: _section_sort_key(n["section"]))

    # ---- Document lookups ----

    def lookup_document(self, doc_id: str) -> dict | None:
        """Look up a document by its full ID or reference code.

        Returns the document node enriched with:
        - sections: law section nodes this document references
        - theme_node: full theme node
        - concepts: concept nodes found in this document
        - cross_references: resolved cross-referenced document nodes

        Supports legacy PBL IDs (e.g. "08_2303-11") by falling back to
        a reference-based reverse lookup when the direct ID is not found.
        """
        doc_id = self._resolve_doc_id(doc_id) or doc_id
        node = self._nodes_by_id.get(doc_id)
        if not node or node["type"] != "document":
            return None

        result = dict(node)
        edge = self._edges_by_doc.get(doc_id, {})

        # Sections (handle typed dicts and flat strings)
        raw_sections = edge.get("sections", [])
        section_ids = [s["id"] if isinstance(s, dict) else s for s in raw_sections]
        result["sections"] = [self._nodes_by_id[s] for s in section_ids if s in self._nodes_by_id]

        # Theme
        theme_ids = edge.get("themes", [])
        result["theme_nodes"] = [self._nodes_by_id[t] for t in theme_ids if t in self._nodes_by_id]

        # Concepts
        concept_ids = edge.get("concepts", [])
        result["concepts"] = [self._nodes_by_id[c] for c in concept_ids if c in self._nodes_by_id]

        # Cross-references (resolved ones)
        xrefs = edge.get("cross_references", [])
        resolved = []
        unresolved = []
        for xr in xrefs:
            if xr.startswith("dok:") and xr in self._nodes_by_id:
                resolved.append(self._nodes_by_id[xr])
            else:
                unresolved.append(xr)
        result["cross_references_resolved"] = resolved
        result["cross_references_unresolved"] = unresolved

        return result

    def documents_for_theme(self, theme: str) -> list[dict]:
        """Get all documents tagged with a given theme.

        Accepts: "dispensasjon", "tema:dispensasjon"
        """
        if not theme.startswith("tema:"):
            theme = f"tema:{theme}"
        edges = self._edges_by_theme.get(theme, [])
        docs = []
        for edge in edges:
            doc = self._nodes_by_id.get(edge["document"])
            if doc:
                docs.append(doc)
        return sorted(docs, key=lambda d: d.get("date") or d.get("year") or "", reverse=True)

    def documents_for_concept(self, concept: str) -> list[dict]:
        """Get all documents mentioning a given concept.

        Accepts: "dispensasjon", "begrep:dispensasjon"
        """
        if not concept.startswith("begrep:"):
            concept = f"begrep:{concept}"
        edges = self._edges_by_concept.get(concept, [])
        docs = []
        for edge in edges:
            doc = self._nodes_by_id.get(edge["document"])
            if doc:
                docs.append(doc)
        return sorted(docs, key=lambda d: d.get("date") or d.get("year") or "", reverse=True)

    # ---- Theme lookups ----

    def themes(self) -> list[dict]:
        """List all themes."""
        return self._nodes_by_type.get("theme", [])

    def lookup_theme(self, theme: str) -> dict | None:
        """Look up a theme and return it with associated documents and sections."""
        if not theme.startswith("tema:"):
            theme = f"tema:{theme}"
        node = self._nodes_by_id.get(theme)
        if not node:
            return None

        result = dict(node)
        docs = self.documents_for_theme(theme)
        result["documents"] = docs
        result["document_count"] = len(docs)

        # Collect sections from edge-based theme links
        section_ids = set()
        for edge in self._edges_by_theme.get(theme, []):
            for s in edge.get("sections", []):
                section_ids.add(s["id"] if isinstance(s, dict) else s)

        # Also include sections with this theme via fulltext detection
        theme_bare = theme.replace("tema:", "")
        for node_item in self._nodes_by_type.get("law_section", []):
            if theme_bare in node_item.get("detected_themes", []):
                section_ids.add(node_item["id"])

        result["sections"] = [
            self._nodes_by_id[s] for s in sorted(section_ids) if s in self._nodes_by_id
        ]

        return result

    # ---- Chapter lookups ----

    def chapters_for_law(self, law: str = "pbl") -> list[dict]:
        """Get all chapters for a given law, sorted by chapter number."""
        chapters = [n for n in self._nodes_by_type.get("chapter", []) if n.get("law") == law]
        return sorted(chapters, key=lambda n: n.get("chapter", 0))

    def lookup_chapter(self, chapter_id: str) -> dict | None:
        """Look up a chapter and return with sections and document counts."""
        if not chapter_id.startswith("kap:"):
            chapter_id = f"kap:{chapter_id}"
        node = self._nodes_by_id.get(chapter_id)
        if not node or node["type"] != "chapter":
            return None

        result = dict(node)
        section_nodes = []
        total_docs = 0
        for sec_id in node.get("sections", []):
            sec = self._nodes_by_id.get(sec_id)
            if sec:
                doc_count = len(self._paragraph_index.get(sec_id, []))
                section_with_count = dict(sec)
                section_with_count["document_count"] = doc_count
                section_nodes.append(section_with_count)
                total_docs += doc_count
        result["section_nodes"] = sorted(section_nodes, key=lambda s: _section_sort_key(s["section"]))
        result["total_documents"] = total_docs

        return result

    @staticmethod
    def _dedup_key(doc_id: str) -> str:
        """Normalise a document ID for deduplication.

        Maps variant IDs that differ only by '-' vs '_' separators
        to the same canonical key (all underscores replaced with hyphens).
        """
        return doc_id.replace("_", "-")

    @staticmethod
    def _section_patterns(section_ids: list[str]) -> list[re.Pattern]:
        """Extract paragraph-number regex patterns from section IDs.

        Used by resolve_question_broad() to find documents that *mention*
        classified paragraphs in their text body, even if they are not
        linked via hyperedges.

        'lov:pbl§30-5' → matches '§ 30-5', '§30-5' in document text.
        """
        patterns = []
        for sid in section_ids:
            m = re.match(r"lov:(?:pbl|sak10|tek17)§(.+)", sid)
            if m:
                para_num = m.group(1)
                patterns.append(
                    re.compile(r"§\s*" + re.escape(para_num) + r"\b", re.IGNORECASE)
                )
        return patterns

    # ---- Cross-reference traversal ----

    def _resolve_doc_id(self, doc_id: str) -> str | None:
        """Resolve a document ID to a valid node ID in the hypergraph.

        Handles: full IDs, bare IDs, dok:data: prefix, and legacy PBL IDs
        via case_reference reverse lookup.
        """
        if not doc_id.startswith("dok:"):
            doc_id = f"dok:{doc_id}"
        if doc_id in self._nodes_by_id:
            return doc_id
        # Try dok:data: prefix
        if not doc_id.startswith("dok:data:"):
            candidate = f"dok:data:{doc_id[4:]}"
            if candidate in self._nodes_by_id:
                return candidate
        # Try reference-based lookup (legacy PBL IDs)
        raw = doc_id[4:] if doc_id.startswith("dok:") else doc_id
        resolved = self._ref_to_doc_id.get(raw) or self._ref_to_doc_id.get(raw.replace("_", "/"))
        if resolved and resolved in self._nodes_by_id:
            return resolved
        return None

    def related_documents(self, doc_id: str, limit: int = 20) -> list[dict]:
        """Find documents related to a given document.

        Uses TF-IDF-like weighting: rare section references count more
        than common ones (e.g. § 31-6 in 3 docs > § 1-1 in 40 docs).
        """
        doc_id = self._resolve_doc_id(doc_id) or doc_id
        edge = self._edges_by_doc.get(doc_id)
        if not edge:
            return []

        raw_secs = edge.get("sections", [])
        own_sections = set(s["id"] if isinstance(s, dict) else s for s in raw_secs)
        candidates: dict[str, float] = {}

        for sec_id in own_sections:
            doc_count = len(self._paragraph_index.get(sec_id, []))
            idf = 1.0 / max(doc_count, 1)
            for other_edge in self._edges_by_section.get(sec_id, []):
                other_doc = other_edge["document"]
                if other_doc != doc_id:
                    candidates[other_doc] = candidates.get(other_doc, 0) + idf

        # Bonus for shared concepts
        own_concepts = set(edge.get("concepts", []))
        for other_edge in self._raw.get("hyperedges", []):
            other_doc = other_edge["document"]
            if other_doc != doc_id and other_doc in candidates:
                shared = own_concepts & set(other_edge.get("concepts", []))
                if shared:
                    candidates[other_doc] += len(shared) * 0.1

        related = []
        for other_id, score in sorted(candidates.items(), key=lambda x: -x[1]):
            doc = self._nodes_by_id.get(other_id)
            if doc:
                entry = dict(doc)
                entry["relevance_score"] = round(score, 3)
                related.append(entry)
            if len(related) >= limit:
                break
        return related

    # ---- Source material lookups (law texts, regulations, preparatory works, circulars) ----

    def lookup_source(self, source_id: str) -> dict | None:
        """Look up a source material node (law text, regulation, preparatory work, circular).

        Accepts IDs like 'data:pbl-kap19', 'pbl-kap19', etc.
        Returns the node enriched with linked sections/chapters and concepts.
        """
        if not source_id.startswith("data:"):
            source_id = f"data:{source_id}"
        node = self._nodes_by_id.get(source_id)
        if not node or node["type"] not in (
            "law_text", "regulation_text", "preparatory_work", "circular",
            "guidance", "topic_guide",
        ):
            return None

        result = dict(node)
        edge = self._edges_by_doc.get(source_id, {})

        # Linked sections/chapters
        raw_sections = edge.get("sections", [])
        linked = []
        for s in raw_sections:
            sec_id = s["id"] if isinstance(s, dict) else s
            sec_node = self._nodes_by_id.get(sec_id)
            if sec_node:
                entry = dict(sec_node)
                entry["relation"] = s.get("relation", "relatert") if isinstance(s, dict) else "relatert"
                linked.append(entry)
        result["linked_sections"] = linked

        # Concepts
        concept_ids = edge.get("concepts", [])
        result["concepts"] = [self._nodes_by_id[c] for c in concept_ids if c in self._nodes_by_id]

        return result

    def sources_of_type(self, node_type: str) -> list[dict]:
        """Get all source material nodes of a given type.

        Valid types: law_text, regulation_text, preparatory_work, circular
        """
        return self._nodes_by_type.get(node_type, [])

    # ---- Search text index ----

    def _build_search_text_cache(self) -> dict[str, str]:
        """Build a full-text search index by reading all content files.

        Reads each document's source file via content_path and stores the
        cleaned full text for keyword matching.  Called lazily on first
        keyword search (~0.3 s for 627 files).
        """
        base = Path(__file__).resolve().parent.parent
        cache: dict[str, str] = {}
        for node in self._nodes_by_type.get("document", []):
            content_path = node.get("content_path")
            if not content_path:
                continue
            fp = base / content_path
            if not fp.exists():
                continue
            raw = fp.read_text(encoding="utf-8")
            clean = re.sub(r'[#*_\[\]()>`]', '', raw)
            clean = re.sub(r'\s+', ' ', clean).strip()
            cache[node["id"]] = clean
        return cache

    def _get_search_text(self, node: dict) -> str:
        """Return the full searchable text for a document node.

        Uses cached full content when available, falls back to
        text_snippet for nodes without content_path.
        """
        if self._search_text_cache is None:
            self._search_text_cache = self._build_search_text_cache()
        return self._search_text_cache.get(node["id"], node.get("text_snippet", ""))

    # ---- BM25 search index ----

    def _ensure_bm25_index(self) -> None:
        """Build the BM25 index lazily on first use (~0.5s for 627 docs)."""
        if self._bm25_index is not None:
            return

        from byggsok.search import BM25Index, NorwegianTokenizer

        logger = logging.getLogger(__name__)
        self._tokenizer = NorwegianTokenizer()
        self._bm25_index = BM25Index(self._tokenizer)

        # Build corpus: label repeated 3× for boosting + snippet + full text
        docs: list[tuple[str, str]] = []
        for node in self._nodes_by_type.get("document", []):
            label = node.get("label", "")
            snippet = node.get("text_snippet", "")
            full_text = self._get_search_text(node)
            # Label repetition gives BM25 a natural term-frequency boost
            # for label terms without manual field weights.
            text = f"{label} {label} {label} {snippet} {full_text}"
            docs.append((node["id"], text))
        self._bm25_index.build(docs)
        logger.info("BM25-indeks bygget: %d dokumenter", self._bm25_index.size)

    def bm25_search(
        self, query: str, top_k: int = 50
    ) -> list[tuple[str, float]]:
        """Search documents using BM25 with Norwegian stemming.

        Args:
            query: Natural language search query.
            top_k: Max results to return.

        Returns:
            List of (doc_id, bm25_score) pairs sorted by score descending.
        """
        self._ensure_bm25_index()
        assert self._bm25_index is not None
        return self._bm25_index.search(query, top_k=top_k)

    # ---- Embedding (semantic) search index ----

    def _ensure_embedding_index(self) -> bool:
        """Load embedding index from cache.  Returns True if available."""
        if self._embedding_index is not None:
            return self._embedding_index.is_loaded

        from byggsok.embeddings import EmbeddingIndex

        self._embedding_index = EmbeddingIndex()
        loaded = self._embedding_index.load_cache()
        if not loaded:
            logging.getLogger(__name__).info(
                "Embedding-cache ikke funnet. Kjør 'python -m byggsok.cli build-embeddings' "
                "for å generere."
            )
        return loaded

    def build_embedding_index(self) -> None:
        """Build and cache the embedding index for all documents.

        Call this once after adding/changing documents.  Subsequent
        queries use the cached embeddings (~50ms load time).
        """
        from byggsok.embeddings import EmbeddingIndex

        idx = EmbeddingIndex()
        docs: list[tuple[str, str]] = []
        for node in self._nodes_by_type.get("document", []):
            label = node.get("label", "")
            snippet = node.get("text_snippet", "")
            # Use label + snippet for embedding (captures title + key content)
            text = f"{label}. {snippet[:1000]}"
            docs.append((node["id"], text))

        # Also embed law sections (full_text)
        for node in self._nodes_by_type.get("law_section", []):
            full_text = node.get("full_text", "")
            if full_text:
                title = node.get("title", "")
                label = node.get("label", "")
                text = f"{label} {title}. {full_text[:1000]}"
                docs.append((node["id"], text))

        idx.build(docs, save=True)
        self._embedding_index = idx

    def embedding_search(
        self, query: str, top_k: int = 50
    ) -> list[tuple[str, float]]:
        """Semantic search using pre-computed embeddings.

        Returns empty list if embeddings are not cached. Use
        build_embedding_index() to generate the cache first.

        Args:
            query: Natural language query.
            top_k: Max results to return.

        Returns:
            List of (doc_id, cosine_similarity) pairs sorted descending.
        """
        if not self._ensure_embedding_index():
            return []
        return self._embedding_index.search(query, top_k=top_k)

    # ---- Full content reading ----

    def read_full_content(self, doc_id: str) -> str | None:
        """Read the full markdown content for a document node.

        Uses the content_path field (relative to repo root) to locate and
        read the source file. Returns None if the document has no
        content_path or the file does not exist.
        """
        doc_id = self._resolve_doc_id(doc_id) or doc_id
        node = self._nodes_by_id.get(doc_id)
        if not node:
            return None

        content_path = node.get("content_path")
        if not content_path:
            return None

        full_path = Path(__file__).resolve().parent.parent / content_path
        if not full_path.exists():
            return None

        return full_path.read_text(encoding="utf-8")

    @staticmethod
    def _smart_tier1(text: str, max_chars: int) -> str:
        """Extract head + conclusion/tail from a long document.

        Strategy:
        1. Look for a conclusion section header (e.g. "## Konklusjon",
           "## Departementets vurdering").  If found, include everything
           from that header to the end as the tail.
        2. If no marker is found, fall back to taking the last 40% of
           the budget from the end of the document.
        3. Head gets 60% of the budget (or whatever remains after the
           conclusion portion).

        This ensures both the legal context (beginning) and the decision
        (end) are always captured.
        """
        if len(text) <= max_chars:
            return text

        sep = _TIER1_SEP
        sep_len = len(sep)
        usable = max_chars - sep_len

        # Try to find the last conclusion marker
        matches = list(_CONCLUSION_MARKERS.finditer(text))
        if matches:
            # Use the last match — closest to the actual conclusion
            conclusion_start = matches[-1].start()
            tail_text = text[conclusion_start:]

            # Cap tail at 40% of budget to leave room for head
            max_tail = int(usable * (1 - _TIER1_HEAD_RATIO))
            if len(tail_text) > max_tail:
                tail_text = tail_text[:max_tail]

            head_budget = usable - len(tail_text)
            head_text = text[:head_budget].rstrip()
            return head_text + sep + tail_text
        else:
            # No marker — use fixed head/tail split
            head_budget = int(usable * _TIER1_HEAD_RATIO)
            tail_budget = usable - head_budget
            head_text = text[:head_budget].rstrip()
            tail_text = text[-tail_budget:].lstrip()
            return head_text + sep + tail_text

    @staticmethod
    def _smart_tier2(text: str, max_chars: int = 3000) -> str:
        """Extract head + conclusion-aware tail for Tier 2 snippets.

        Same algorithm as _smart_tier1 but with a smaller budget (~3k).
        Uses conclusion markers when available, falls back to fixed
        head/tail split.
        """
        if len(text) <= max_chars:
            return text

        sep = _TIER1_SEP
        usable = max_chars - len(sep)

        matches = list(_CONCLUSION_MARKERS.finditer(text))
        if matches:
            conclusion_start = matches[-1].start()
            tail_text = text[conclusion_start:]
            max_tail = int(usable * (1 - _TIER1_HEAD_RATIO))
            if len(tail_text) > max_tail:
                tail_text = tail_text[:max_tail]
            head_budget = usable - len(tail_text)
            return text[:head_budget].rstrip() + sep + tail_text
        else:
            head_budget = int(usable * _TIER1_HEAD_RATIO)
            tail_budget = usable - head_budget
            return text[:head_budget].rstrip() + sep + text[-tail_budget:].lstrip()

    @staticmethod
    def _extract_relevant_passages(
        text: str,
        section_ids: list[str] | None = None,
        keywords: list[str] | None = None,
        max_chars: int = 1500,
        context_chars: int = 200,
    ) -> str | None:
        """Extract passages around § references and/or keyword matches.

        Two-phase extraction with § passages taking priority:
        1. Find passages around literal § references (e.g. "§ 29-4")
        2. Fill remaining budget with passages around keyword matches

        This enables Tier 3 to show *why* a document is relevant
        instead of just metadata.  The keyword fallback ensures
        documents that discuss legal concepts without citing §§
        directly (common in TEK17 documents) still get passages.

        Returns None if neither § nor keyword extraction finds anything.
        """
        if not text or (not section_ids and not keywords):
            return None

        # ── Phase 1: § pattern matching (highest signal) ──
        section_positions: list[tuple[int, int]] = []
        if section_ids:
            patterns = []
            for sid in section_ids:
                m = re.search(r"§(.+)$", sid)
                if m:
                    num = m.group(1)
                    escaped = re.escape(num).replace(r"\-", r"[\-–]")
                    patterns.append(re.compile(r"§\s*" + escaped, re.IGNORECASE))

            for pat in patterns:
                for m in pat.finditer(text):
                    start = max(0, m.start() - context_chars)
                    end = min(len(text), m.end() + context_chars)
                    section_positions.append((start, end))

        # ── Phase 2: Keyword matching (fills remaining budget) ──
        keyword_positions: list[tuple[int, int]] = []
        if keywords:
            expanded = _expand_keywords(keywords)
            kw_patterns = [
                re.compile(re.escape(kw), re.IGNORECASE)
                for kw in expanded
            ]
            for pat in kw_patterns:
                for m in pat.finditer(text):
                    start = max(0, m.start() - context_chars)
                    end = min(len(text), m.end() + context_chars)
                    keyword_positions.append((start, end))

        # ── Merge: § positions first, then non-overlapping keyword positions ──
        if not section_positions and not keyword_positions:
            return None

        # Helper to merge overlapping ranges
        def _merge_ranges(positions: list[tuple[int, int]]) -> list[tuple[int, int]]:
            if not positions:
                return []
            positions.sort()
            merged = [positions[0]]
            for start, end in positions[1:]:
                if start <= merged[-1][1]:
                    merged[-1] = (merged[-1][0], max(merged[-1][1], end))
                else:
                    merged.append((start, end))
            return merged

        # Start with § passages
        merged_sections = _merge_ranges(section_positions)

        # Calculate budget used by § passages
        section_chars = sum(end - start for start, end in merged_sections)

        # Add keyword passages that don't overlap with § passages
        if keyword_positions and section_chars < max_chars:
            merged_kw = _merge_ranges(keyword_positions)
            # Filter out keyword ranges that overlap with section ranges
            filtered_kw = []
            for kw_start, kw_end in merged_kw:
                overlaps = any(
                    kw_start < s_end and kw_end > s_start
                    for s_start, s_end in merged_sections
                )
                if not overlaps:
                    filtered_kw.append((kw_start, kw_end))

            # Combine and re-merge
            all_positions = merged_sections + filtered_kw
        else:
            all_positions = merged_sections

        if not all_positions:
            return None

        all_merged = _merge_ranges(all_positions)

        # ── Extract and join passages within budget ──
        passages = []
        total = 0
        for start, end in all_merged:
            passage = text[start:end].strip()
            if total + len(passage) > max_chars:
                remaining = max_chars - total
                if remaining > 50:
                    passages.append(passage[:remaining] + "…")
                break
            passages.append(passage)
            total += len(passage)

        if not passages:
            return None

        result = " [...] ".join(passages)
        if all_merged[0][0] > 0:
            result = "…" + result
        if all_merged[-1][1] < len(text):
            result = result + "…"
        return result

    def enrich_with_full_content(
        self,
        results: list[dict],
        top_n: int = 5,
        mid_n: int = 5,
        max_content_chars: int = 8000,
        query_section_ids: list[str] | None = None,
        query_keywords: list[str] | None = None,
    ) -> list[dict]:
        """Read full or extended content for top results in tiers.

        Tier 1 (top_n): Full file content, capped at max_content_chars.
            Uses smart head+conclusion extraction for long documents.
        Tier 2 (mid_n): Conclusion-aware snippet (~3k chars) at query time.
            Falls back to pre-built text_snippet if full content unavailable.
        Tier 3 (remaining): Query-aware passage extraction — short excerpts
            around §§ and/or keywords that match the question.

        Args:
            results: Ranked document dicts (must have 'id' field).
            top_n: Number of top results to get full content (default 5).
            mid_n: Number of mid-tier results for smart snippets (default 5).
            max_content_chars: Max chars for Tier 1 full content (default 8000).
            query_section_ids: Section IDs from the classified question.
            query_keywords: Keywords from the question for passage extraction.

        Returns:
            The same list, with entries enriched in-place.
        """
        for i, result in enumerate(results):
            if i < top_n:
                full_text = self.read_full_content(result["id"])
                if full_text:
                    result["full_content"] = self._smart_tier1(
                        full_text, max_content_chars,
                    )
                    result.pop("text_snippet", None)
            elif i < top_n + mid_n:
                # Tier 2: conclusion-aware extraction at query time
                full_text = self.read_full_content(result["id"])
                if full_text:
                    result["text_snippet"] = self._smart_tier2(full_text)
                # else: keep existing text_snippet from hypergraph
            else:
                # Tier 3: query-aware passage extraction (§ + keywords)
                result.pop("text_snippet", None)
                if query_section_ids or query_keywords:
                    full_text = self.read_full_content(result["id"])
                    if full_text:
                        passages = self._extract_relevant_passages(
                            full_text,
                            section_ids=query_section_ids,
                            keywords=query_keywords,
                            max_chars=1500,
                        )
                        if passages:
                            result["relevant_passages"] = passages
        return results

    # ---- Search ----

    def search(
        self,
        *,
        section: str | None = None,
        theme: str | None = None,
        concept: str | None = None,
        law: str | None = None,
        year_from: str | None = None,
        year_to: str | None = None,
        text: str | None = None,
    ) -> list[dict]:
        """Search documents with combined filters.

        All parameters are optional and combined with AND logic.
        """
        # Start with all documents
        candidates = {n["id"]: n for n in self._nodes_by_type.get("document", [])}

        # Filter by section
        if section:
            sec_id = self._resolve_section_id(section)
            doc_ids = set(self._paragraph_index.get(sec_id, []))
            candidates = {k: v for k, v in candidates.items() if k in doc_ids}

        # Filter by theme
        if theme:
            if not theme.startswith("tema:"):
                theme = f"tema:{theme}"
            theme_docs = set()
            for edge in self._edges_by_theme.get(theme, []):
                theme_docs.add(edge["document"])
            candidates = {k: v for k, v in candidates.items() if k in theme_docs}

        # Filter by concept
        if concept:
            if not concept.startswith("begrep:"):
                concept = f"begrep:{concept}"
            concept_docs = set()
            for edge in self._edges_by_concept.get(concept, []):
                concept_docs.add(edge["document"])
            candidates = {k: v for k, v in candidates.items() if k in concept_docs}

        # Filter by law source
        if law:
            candidates = {k: v for k, v in candidates.items() if v.get("law_source") == law}

        # Filter by year range
        if year_from:
            candidates = {k: v for k, v in candidates.items() if (v.get("year") or "") >= year_from}
        if year_to:
            candidates = {k: v for k, v in candidates.items() if (v.get("year") or "") <= year_to}

        # Filter by text in title/label and full content (full-text search)
        if text:
            pattern = re.compile(re.escape(text), re.IGNORECASE)
            candidates = {k: v for k, v in candidates.items()
                          if pattern.search(v.get("label", "") + " " +
                                            self._get_search_text(v))}

        return sorted(candidates.values(), key=lambda d: d.get("date") or d.get("year") or "", reverse=True)

    # ---- Question resolution (LLM-powered) ----

    def resolve_sections(self, section_ids: list[str]) -> list[dict]:
        """Look up pre-classified section IDs in the hypergraph.

        Use this with classifier.classification_context() and
        classifier.parse_classification() when the calling LLM does
        classification directly (e.g. Claude Code without API key).

        Args:
            section_ids: List like ["lov:pbl§20-5", "lov:sak10§4-1"]

        Returns:
            List of enriched section dicts (same as lookup_section).
        """
        import logging
        logger = logging.getLogger(__name__)

        results = []
        for sid in section_ids:
            section = self.lookup_section(sid)
            if section:
                results.append(section)
            else:
                logger.warning("Paragraf %s finnes ikke i hypergrafen", sid)
        return results

    def resolve_question_ranked(
        self,
        section_ids: list[str],
        theme_ids: list[str] | None = None,
        *,
        keywords: list[str] | None = None,
        limit: int = 15,
    ) -> list[dict]:
        """Resolve pre-classified sections + themes to ranked documents.

        Scores each document on three dimensions:
        1. Section overlap — how many classified sections it connects to
        2. Relation type — 'tolker' counts more than 'utfyller'/'refererer'
        3. Theme match — documents tagged with the classified themes rank higher

        Optional keyword supplement: searches document labels and text_snippets
        for keyword matches, adding documents that classification alone might
        miss. Keyword-matched docs get a small bonus (+2 per keyword hit) so
        they appear in results but below structurally-matched documents.

        Falls back to full unranked results if ranking yields no hits.

        Args:
            section_ids: Classified section IDs, e.g. ["lov:pbl§1-8", ...]
            theme_ids: Optional classified theme IDs, e.g. ["strandsone", ...]
            keywords: Optional search terms from the question, e.g. ["lekestue", "platting"]
            limit: Max documents to return (default 15)

        Returns:
            List of document dicts with 'relevance_score' and 'matched_sections',
            sorted by score descending.
        """
        import logging
        logger = logging.getLogger(__name__)

        target_sections = set(section_ids)
        target_themes = set()
        if theme_ids:
            target_themes = {
                t if t.startswith("tema:") else f"tema:{t}"
                for t in theme_ids
            }

        # Relation weights
        RELATION_WEIGHT = {
            "tolker": 3,
            "hjemmel": 2,
            "utfyller": 1,
            "veileder": 1,
            "anvender": 1,
            "refererer": 0,
            "forarbeid-til": 1,
        }

        # Collect candidate documents from all classified sections.
        # Track processed edges per document to avoid double-counting when
        # the same edge is reached via multiple target_sections.
        scored: dict[str, dict] = {}
        seen_edges: dict[str, set] = {}  # doc_id -> set of edge IDs already processed
        for sec_id in target_sections:
            for edge in self._edges_by_section.get(sec_id, []):
                doc_id = edge["document"]
                edge_id = edge.get("id", id(edge))

                if doc_id not in scored:
                    scored[doc_id] = {
                        "overlap": 0,
                        "relation_score": 0,
                        "theme_score": 0,
                        "matched_sections": set(),
                        "edge": edge,
                    }
                    seen_edges[doc_id] = set()

                # Skip if this edge was already processed for this document
                if edge_id in seen_edges[doc_id]:
                    continue
                seen_edges[doc_id].add(edge_id)

                entry = scored[doc_id]

                # 1. Section overlap (accumulate across edges)
                edge_sections = {
                    s["id"] if isinstance(s, dict) else s
                    for s in edge.get("sections", [])
                }
                overlap = target_sections & edge_sections
                entry["matched_sections"].update(overlap)
                entry["overlap"] = len(entry["matched_sections"])

                # 2. Relation type score (sum of weights for matched sections)
                rel_sum = 0
                for s in edge.get("sections", []):
                    s_id = s["id"] if isinstance(s, dict) else s
                    if s_id in target_sections:
                        rel = s.get("relation", "refererer") if isinstance(s, dict) else "refererer"
                        rel_sum += RELATION_WEIGHT.get(rel, 0)
                entry["relation_score"] += rel_sum

                # 3. Theme match (max across edges)
                if target_themes:
                    edge_themes = set(edge.get("themes", []))
                    theme_overlap = len(target_themes & edge_themes)
                    if theme_overlap > entry["theme_score"]:
                        entry["theme_score"] = theme_overlap

        if not scored:
            logger.info("Ingen dokumenter funnet for %s, faller tilbake til resolve_sections", section_ids)
            return self.resolve_sections(section_ids)

        # Compute final score and deduplicate _ vs - ID variants
        results_by_dedup: dict[str, dict] = {}
        for doc_id, entry in scored.items():
            doc_node = self._nodes_by_id.get(doc_id)
            if not doc_node:
                continue

            score = (
                entry["overlap"] * 3
                + entry["relation_score"] * 2
                + entry["theme_score"] * 5
            )

            result = dict(doc_node)
            result["relevance_score"] = score
            result["matched_sections"] = sorted(entry["matched_sections"])

            # Deduplicate: keep the variant with the highest score
            dk = self._dedup_key(doc_id)
            existing = results_by_dedup.get(dk)
            if existing is None or score > existing["relevance_score"]:
                results_by_dedup[dk] = result

        results = list(results_by_dedup.values())

        # ── Keyword supplement with weighted scoring ──
        # Uses label (×5) and text_snippet (×1) for differentiated scoring.
        # Label hits are high-signal (~104 chars avg), snippet hits are weaker
        # (~2700 chars avg). Synonym expansion improves recall for legal terms.
        if keywords:
            expanded_keywords = _expand_keywords(keywords)
            seen_doc_ids = {self._dedup_key(r["id"]) for r in results}
            keyword_patterns = [
                re.compile(re.escape(kw), re.IGNORECASE) for kw in expanded_keywords
            ]
            for doc_node in self._nodes_by_type.get("document", []):
                doc_id = doc_node["id"]
                label = doc_node.get("label", "")
                snippet = doc_node.get("text_snippet", "")

                label_hits = sum(1 for p in keyword_patterns if p.search(label))
                snippet_hits = sum(1 for p in keyword_patterns if p.search(snippet))
                content_score = (label_hits * 5) + (snippet_hits * 1)

                if self._dedup_key(doc_id) in seen_doc_ids:
                    # Already scored via classification — add weighted keyword bonus
                    if content_score > 0:
                        for r in results:
                            if r["id"] == doc_id:
                                r["relevance_score"] += content_score
                                r["keyword_hits"] = label_hits + snippet_hits
                                r["label_hits"] = label_hits
                                break
                    continue

                if content_score > 0:
                    entry = dict(doc_node)
                    entry["relevance_score"] = content_score
                    entry["matched_sections"] = []
                    entry["keyword_hits"] = label_hits + snippet_hits
                    entry["label_hits"] = label_hits
                    entry["keyword_only"] = True
                    results.append(entry)

            logger.info(
                "Keyword-supplement: %d søkeord (%d med synonymer), "
                "%d ekstra dokumenter lagt til",
                len(keywords), len(expanded_keywords),
                sum(1 for r in results if r.get("keyword_only")),
            )

        results.sort(key=lambda d: d["relevance_score"], reverse=True)

        # Fallback: if top results are all low-scoring, include full section results
        if results and results[0]["relevance_score"] <= 2:
            logger.info(
                "Lav score for toppresultat (%d), faller tilbake til fullt søk",
                results[0]["relevance_score"],
            )
            return self.resolve_sections(section_ids)

        top = results[:limit]
        logger.info(
            "Rangerte %d dokumenter for %s (tema: %s), returnerer topp %d (score %d-%d)",
            len(results), section_ids, theme_ids or [],
            len(top),
            top[0]["relevance_score"] if top else 0,
            top[-1]["relevance_score"] if top else 0,
        )
        return top

    def _neighbor_sections(self, section_ids: list[str]) -> list[str]:
        """Find sections in the same chapters as the given sections.

        Returns section IDs from the same chapter(s) that are NOT already
        in the input list. Useful for expanding a search when initial
        classification may have been too narrow.
        """
        input_set = set(section_ids)
        neighbor_ids: list[str] = []

        for sec_id in section_ids:
            node = self._nodes_by_id.get(sec_id)
            if not node or node["type"] != "law_section":
                continue
            chapter_id = node.get("chapter")
            if not chapter_id:
                continue
            chapter_node = self._nodes_by_id.get(chapter_id)
            if not chapter_node:
                continue
            for sibling_id in chapter_node.get("sections", []):
                if sibling_id not in input_set and sibling_id not in neighbor_ids:
                    neighbor_ids.append(sibling_id)

        return neighbor_ids

    @staticmethod
    def _find_gap_cutoff(results: list[dict], min_results: int = 5, max_results: int = 15) -> int:
        """Find the optimal cutoff point using score gap detection.

        Looks for the largest relative score drop between consecutive results.
        A large gap indicates a natural boundary between relevant and less
        relevant documents.

        Args:
            results: Sorted (descending) list of result dicts with 'relevance_score'.
            min_results: Minimum number of results to keep (default 5).
            max_results: Maximum number of results to keep (default 15).

        Returns:
            Index at which to cut the results list.
        """
        if len(results) <= min_results:
            return len(results)

        scores = [r.get("relevance_score", 0) for r in results]
        best_gap_idx = max_results
        best_gap_ratio = 0.0

        for i in range(min_results, min(len(scores), max_results)):
            prev = scores[i - 1]
            if prev > 0:
                gap_ratio = (prev - scores[i]) / prev
                if gap_ratio > best_gap_ratio and gap_ratio > 0.3:
                    best_gap_ratio = gap_ratio
                    best_gap_idx = i

        return min(best_gap_idx, max_results)

    # Deprecated: use resolve_question_broad() instead.
    # Kept for backwards compatibility.
    def resolve_question_with_feedback(
        self,
        section_ids: list[str],
        theme_ids: list[str] | None = None,
        *,
        keywords: list[str] | None = None,
        limit: int = 15,
        score_threshold: int = 5,
        min_structural: int = 3,
        top_n_full_content: int = 5,
        mid_n_snippets: int = 5,
        max_content_chars: int = 8000,
    ) -> list[dict]:
        """Resolve sections + themes to ranked documents with automatic feedback loop.

        First runs resolve_question_ranked(). If results are deemed insufficient
        (low scores, too few structural matches), automatically expands the search
        with neighbor sections and broader keyword matching.

        Uses gap-based cutoff to adaptively size the result set: finds the
        largest relative score drop between consecutive results and cuts there
        (between min 5 and max 15 documents).

        Feedback triggers (any one is sufficient):
        1. Top result score <= score_threshold
        2. Fewer than min_structural non-keyword-only docs in top results
        3. Total results < 3

        Expansion strategies:
        1. Add neighbor sections from the same chapter(s)
        2. Broader keyword search via search(text=...)
        3. Re-run ranked query with expanded sections

        Args:
            section_ids: Classified section IDs
            theme_ids: Optional classified theme IDs
            keywords: Optional search terms from the question
            limit: Max documents to return (default 15)
            score_threshold: Minimum top score to consider "good" (default 5)
            min_structural: Minimum non-keyword-only results needed (default 3)
            top_n_full_content: Full file content for top N results (default 5).
                Set to 0 to disable all enrichment.
            mid_n_snippets: Number of mid-tier results keeping text_snippet (default 5).
            max_content_chars: Max chars for Tier 1 full content (default 8000).

        Returns:
            List of document dicts with 'relevance_score', 'matched_sections',
            'full_content' (for top 5), text_snippet (for next 5),
            and 'feedback_expanded' flag if retry was triggered.
        """
        import logging
        logger = logging.getLogger(__name__)

        # ── Step 1: Initial ranked lookup ──
        initial = self.resolve_question_ranked(
            section_ids, theme_ids, keywords=keywords, limit=limit,
        )

        # ── Step 2: Evaluate quality ──
        if not initial:
            needs_expansion = True
            reason = "ingen resultater"
        else:
            top_score = initial[0].get("relevance_score", 0)
            structural_count = sum(
                1 for r in initial[:limit] if not r.get("keyword_only")
            )
            total = len(initial)

            needs_expansion = False
            reason = ""

            if top_score <= score_threshold:
                needs_expansion = True
                reason = f"lav toppscore ({top_score})"
            elif structural_count < min_structural:
                needs_expansion = True
                reason = f"for få strukturelle treff ({structural_count})"
            elif total < 3:
                needs_expansion = True
                reason = f"for få resultater totalt ({total})"

        if not needs_expansion:
            logger.info(
                "Feedback-loop: resultatene er gode nok, ingen utvidelse nødvendig"
            )
            # Apply gap-based cutoff
            cutoff = self._find_gap_cutoff(initial, min_results=5, max_results=limit)
            initial = initial[:cutoff]
            if top_n_full_content > 0:
                self.enrich_with_full_content(
                    initial, top_n_full_content, mid_n_snippets, max_content_chars,
                    query_section_ids=section_ids,
                    query_keywords=keywords,
                )
            return initial

        # ── Step 3: Expand search ──
        logger.info("Feedback-loop trigget: %s. Utvider søket.", reason)

        # Strategy A: Add neighbor sections from same chapter(s)
        neighbor_ids = self._neighbor_sections(section_ids)
        expanded_sections = list(section_ids) + neighbor_ids[:10]  # cap neighbors

        # Strategy B: Re-run ranked query with expanded sections
        expanded = self.resolve_question_ranked(
            expanded_sections, theme_ids, keywords=keywords, limit=limit * 2,
        )

        # Strategy C: Broader text search with keywords
        keyword_docs: list[dict] = []
        if keywords:
            seen_ids = {self._dedup_key(r["id"]) for r in expanded}
            for kw in keywords:
                for doc in self.search(text=kw):
                    if self._dedup_key(doc["id"]) not in seen_ids:
                        seen_ids.add(self._dedup_key(doc["id"]))
                        entry = dict(doc)
                        entry["relevance_score"] = 1
                        entry["matched_sections"] = []
                        entry["keyword_only"] = True
                        entry["feedback_text_search"] = True
                        keyword_docs.append(entry)

        # ── Step 4: Merge results ──
        # Prefer initial results (they have the original scoring),
        # then expanded, then keyword text-search
        merged_keys: set[str] = set()
        merged: list[dict] = []

        for source in [initial, expanded, keyword_docs]:
            for doc in source:
                dk = self._dedup_key(doc["id"])
                if dk not in merged_keys:
                    merged_keys.add(dk)
                    doc["feedback_expanded"] = True
                    merged.append(doc)

        # Re-sort by score and apply gap-based cutoff
        merged.sort(key=lambda d: d.get("relevance_score", 0), reverse=True)
        cutoff = self._find_gap_cutoff(merged, min_results=5, max_results=limit)
        top = merged[:cutoff]

        if top_n_full_content > 0:
            self.enrich_with_full_content(
                top, top_n_full_content, mid_n_snippets, max_content_chars,
                query_section_ids=section_ids,
                query_keywords=keywords,
            )
        logger.info(
            "Feedback-loop ferdig: %d → %d dokumenter "
            "(initiell: %d, utvidet: %d, tekst-søk: %d). "
            "Årsak: %s",
            len(initial), len(top),
            len(initial), len(expanded), len(keyword_docs),
            reason,
        )
        return top

    def resolve_question_broad(
        self,
        section_ids: list[str],
        theme_ids: list[str] | None = None,
        *,
        keywords: list[str] | None = None,
        limit: int = 15,
        top_n_full_content: int = 5,
        mid_n_snippets: int = 5,
        max_content_chars: int = 8000,
    ) -> list[dict]:
        """Broad search: combines graph traversal, paragraph regex, and BM25.

        Uses four parallel discovery channels fused with Reciprocal Rank
        Fusion (RRF) for robust ranking without manual score calibration:

        1. **Graph traversal** — finds docs linked to classified sections
           via hyperedges (reuses resolve_question_ranked).
        2. **Paragraph-reference text search** — finds docs that MENTION
           the classified paragraphs in their text body, even without
           hyperedge links.
        3. **Keyword text search** — boolean keyword matching with synonym
           expansion (legacy channel, provides exact-match recall).
        4. **BM25 search** — full-text BM25Okapi ranking with Norwegian
           Snowball stemming.  Handles morphological variation (bygge/
           bygget/bygning) and provides TF-IDF-weighted scoring.

        Channels are fused using RRF (k=60), so documents found by
        multiple channels naturally rank highest without requiring
        manually calibrated score weights.

        Args:
            section_ids: Classified section IDs, e.g. ["lov:pbl§30-5", ...]
            theme_ids: Optional classified theme IDs
            keywords: Optional search terms from the question
            limit: Max documents to return (default 15)
            top_n_full_content: Full content for top N results (default 5)
            mid_n_snippets: Mid-tier results keeping text_snippet (default 5)
            max_content_chars: Max chars for Tier 1 full content (default 8000)

        Returns:
            List of document dicts with 'relevance_score', 'graph_score',
            'text_score', 'bm25_score', 'matched_sections', and enriched
            content fields.
        """
        logger = logging.getLogger(__name__)

        from byggsok.search import rrf_fuse

        # ── Channel 1: Graph traversal ──
        graph_results = self.resolve_question_ranked(
            section_ids, theme_ids, keywords=None, limit=999,
        )

        # Collect all doc metadata keyed by dedup key
        doc_meta: dict[str, dict] = {}
        for r in graph_results:
            dk = self._dedup_key(r["id"])
            doc_meta[dk] = {
                "doc": r,
                "graph_score": r.get("relevance_score", 0),
                "text_score": 0,
                "bm25_score": 0.0,
                "matched_sections": r.get("matched_sections", []),
            }

        # Build graph rank list for RRF
        graph_ranked: list[tuple[str, float]] = [
            (self._dedup_key(r["id"]), float(r.get("relevance_score", 0)))
            for r in graph_results
            if r.get("relevance_score", 0) > 0
        ]

        # ── Channels 2+3: Paragraph refs + keyword (legacy boolean) ──
        para_patterns = self._section_patterns(section_ids)
        kw_patterns = [
            re.compile(re.escape(kw), re.IGNORECASE)
            for kw in _expand_keywords(keywords or [])
        ]

        text_ranked: list[tuple[str, float]] = []
        if para_patterns or kw_patterns:
            text_scores: list[tuple[str, float]] = []
            for doc_node in self._nodes_by_type.get("document", []):
                dk = self._dedup_key(doc_node["id"])
                label = doc_node.get("label", "")
                snippet = doc_node.get("text_snippet", "")
                full_text = self._get_search_text(doc_node)

                # Channel 2: Paragraph reference hits
                para_hits = sum(1 for p in para_patterns if p.search(full_text))

                # Channel 3: Keyword hits (differentiated by field)
                kw_label = min(
                    sum(1 for p in kw_patterns if p.search(label)), 2
                )
                kw_snippet = sum(1 for p in kw_patterns if p.search(snippet))
                kw_full = sum(
                    1 for p in kw_patterns
                    if p.search(full_text)
                    and not p.search(label + " " + snippet)
                )

                text_score = (
                    para_hits * 4
                    + kw_label * 3
                    + kw_snippet * 1
                    + kw_full * 2
                )

                if text_score > 0:
                    text_scores.append((dk, float(text_score)))
                    # Ensure doc metadata exists
                    if dk not in doc_meta:
                        doc_meta[dk] = {
                            "doc": dict(doc_node),
                            "graph_score": 0,
                            "text_score": 0,
                            "bm25_score": 0.0,
                            "matched_sections": [],
                        }
                    doc_meta[dk]["text_score"] = text_score

            text_scores.sort(key=lambda x: x[1], reverse=True)
            text_ranked = text_scores

        # ── Channel 4: BM25 with Norwegian stemming ──
        bm25_ranked: list[tuple[str, float]] = []
        if keywords:
            query_str = " ".join(keywords)
            raw_bm25 = self.bm25_search(query_str, top_k=80)
            for doc_id, bm25_score in raw_bm25:
                dk = self._dedup_key(doc_id)
                bm25_ranked.append((dk, bm25_score))
                if dk not in doc_meta:
                    node = self._nodes_by_id.get(doc_id)
                    if node:
                        doc_meta[dk] = {
                            "doc": dict(node),
                            "graph_score": 0,
                            "text_score": 0,
                            "bm25_score": bm25_score,
                            "matched_sections": [],
                        }
                else:
                    doc_meta[dk]["bm25_score"] = bm25_score
            logger.info(
                "BM25-kanal: %d treff for «%s»", len(bm25_ranked), query_str
            )

        # ── Channel 5: Semantic embedding search (if cache available) ──
        embedding_ranked: list[tuple[str, float]] = []
        if keywords:
            query_str = " ".join(keywords)
            raw_emb = self.embedding_search(query_str, top_k=50)
            # Filter to document nodes only (skip law_section embeddings)
            for doc_id, sim in raw_emb:
                dk = self._dedup_key(doc_id)
                node = self._nodes_by_id.get(doc_id)
                if not node or node.get("type") != "document":
                    continue
                embedding_ranked.append((dk, sim))
                if dk not in doc_meta:
                    doc_meta[dk] = {
                        "doc": dict(node),
                        "graph_score": 0,
                        "text_score": 0,
                        "bm25_score": 0.0,
                        "matched_sections": [],
                    }
            if embedding_ranked:
                logger.info(
                    "Embedding-kanal: %d treff for «%s»",
                    len(embedding_ranked), query_str,
                )

        # ── RRF Fusion ──
        # Collect non-empty rank lists for fusion
        rank_lists = [
            rl for rl in
            [graph_ranked, text_ranked, bm25_ranked, embedding_ranked]
            if rl
        ]

        if not rank_lists:
            logger.info("Broad: ingen resultater, faller tilbake til resolve_sections")
            return self.resolve_sections(section_ids)

        fused_scores = rrf_fuse(*rank_lists, k=60)

        # ── Build results ──
        results: list[dict] = []
        for dk, rrf_score in fused_scores.items():
            if dk not in doc_meta:
                continue
            meta = doc_meta[dk]
            doc = meta["doc"]
            doc["relevance_score"] = round(rrf_score * 1000)  # scale for readability
            doc["rrf_score"] = rrf_score
            doc["graph_score"] = meta["graph_score"]
            doc["text_score"] = meta["text_score"]
            doc["bm25_score"] = meta["bm25_score"]
            doc.setdefault("matched_sections", meta.get("matched_sections", []))
            results.append(doc)

        results.sort(key=lambda d: d["relevance_score"], reverse=True)
        cutoff = self._find_gap_cutoff(results, min_results=5, max_results=limit)
        top = results[:cutoff]

        # ── Section-balanced injection ──
        _MIN_PER_SECTION = 3
        if len(section_ids) > 1:
            top_ids = {self._dedup_key(r["id"]) for r in top}
            injected: list[dict] = []
            for sec in section_ids:
                already = sum(
                    1 for r in top
                    if sec in set(r.get("matched_sections", []))
                )
                if already >= _MIN_PER_SECTION:
                    continue
                need = _MIN_PER_SECTION - already
                candidates = [
                    r for r in results
                    if sec in set(r.get("matched_sections", []))
                    and self._dedup_key(r["id"]) not in top_ids
                ]
                for r in candidates[:need]:
                    injected.append(r)
                    top_ids.add(self._dedup_key(r["id"]))
            if injected:
                injected_ids = {self._dedup_key(r["id"]) for r in injected}
                while len(top) + len(injected) > limit:
                    for idx in range(len(top) - 1, -1, -1):
                        if self._dedup_key(top[idx]["id"]) not in injected_ids:
                            top.pop(idx)
                            break
                    else:
                        break
                top = top + injected
                top.sort(key=lambda d: d["relevance_score"], reverse=True)

        if top_n_full_content > 0:
            self.enrich_with_full_content(
                top, top_n_full_content, mid_n_snippets, max_content_chars,
                query_section_ids=section_ids,
                query_keywords=keywords,
            )

        logger.info(
            "Broad: %d graf + %d tekst + %d bm25 → %d unike → %d etter cutoff "
            "(score %d–%d)",
            len(graph_ranked), len(text_ranked), len(bm25_ranked),
            len(doc_meta), len(top),
            top[0]["relevance_score"] if top else 0,
            top[-1]["relevance_score"] if top else 0,
        )
        return top

    def resolve_question(
        self,
        question: str,
        *,
        model: str = "claude-sonnet-4-6-20250514",
        api_key: str | None = None,
    ) -> list[dict]:
        """Resolve a natural-language question to enriched section results.

        Uses Anthropic API for LLM classification. Requires ANTHROPIC_API_KEY.

        For use without API key (e.g. from Claude Code), use:
            1. classifier.classification_context() + theme_context()
            2. Classify the question to sections + themes yourself
            3. classifier.parse_classification() + parse_themes()
            4. hg.resolve_question_ranked(sections, themes)
        """
        from byggsok.classifier import classify

        section_ids = classify(question, model=model, api_key=api_key)
        return self.resolve_sections(section_ids)

    # ---- Coverage analysis ----

    def coverage_gaps(self, law: str = "pbl") -> list[dict]:
        """Find law sections without any tolkningsuttalelser."""
        return [
            n for n in self.sections_for_law(law)
            if not n.get("has_documents", True)
        ]

    def theme_distribution(self) -> dict[str, int]:
        """Count documents per theme."""
        dist = {}
        for theme_id, edges in self._edges_by_theme.items():
            theme_node = self._nodes_by_id.get(theme_id)
            label = theme_node["label"] if theme_node else theme_id
            dist[label] = len(edges)
        return dict(sorted(dist.items(), key=lambda x: -x[1]))

    # ---- Summary / formatting helpers ----

    def summary(self) -> str:
        """Human-readable summary of the hypergraph."""
        s = self.stats
        lines = [
            f"Byggsok Hypergraf",
            f"  Noder:         {s.get('total_nodes', '?')}",
            f"  Dokumenter:    {s.get('documents', '?')}",
            f"  Kapitler:      {s.get('chapters', '?')}",
            f"  Paragrafer:    {s.get('law_sections', '?')} "
            f"({s.get('law_sections_with_documents', '?')} med dokumenter, "
            f"{s.get('law_sections_without_documents', '?')} uten)",
            f"  Temaer:        {s.get('themes', '?')}",
            f"  Begreper:      {s.get('concepts', '?')}",
            f"  Lovtekster:    {s.get('law_texts', 0)}",
            f"  Forskrifter:   {s.get('regulation_texts', 0)}",
            f"  Forarbeider:   {s.get('preparatory_works', 0)}",
            f"  Rundskriv:     {s.get('circulars', 0)}",
            f"  Hyperkanter:   {s.get('hyperedges', '?')}",
            f"  Kryssref:      {s.get('cross_refs_resolved', '?')} løst, "
            f"{s.get('cross_refs_unresolved', '?')} uløst",
        ]
        return "\n".join(lines)


def _section_sort_key(section: str) -> tuple[int, int]:
    """Sort key for section numbers like '29-4', '1-1'."""
    parts = section.split("-")
    try:
        return (int(parts[0]), int(parts[1]) if len(parts) > 1 else 0)
    except ValueError:
        return (999, 999)
