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

try:
    import yaml
except ImportError:
    yaml = None  # type: ignore[assignment]


DEFAULT_HYPERGRAPH = Path(__file__).resolve().parent.parent / "hypergraph.json"
_HIERARCHY_FILE = Path(__file__).resolve().parent.parent / "data" / "regulation_hierarchy.yaml"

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

        # Build chapter → sections mapping for resolving chapter-level edges.
        # Forarbeider and some law_text/regulation_text nodes are linked to
        # chapters (e.g. "kap:pbl-19") rather than individual sections.
        # We expand these so that _edges_by_section also finds them.
        self._chapter_to_sections: dict[str, list[str]] = {}
        for node in data.get("nodes", []):
            if node.get("type") == "law_section" and node.get("chapter"):
                self._chapter_to_sections.setdefault(
                    node["chapter"], []
                ).append(node["id"])

        for edge in data.get("hyperedges", []):
            self._edges_by_doc[edge["document"]] = edge
            for sec in edge.get("sections", []):
                # Handle typed sections (dict with "id" key) and flat strings
                sec_id = sec["id"] if isinstance(sec, dict) else sec
                self._edges_by_section.setdefault(sec_id, []).append(edge)
                # Expand chapter-level links to member sections
                if sec_id.startswith("kap:"):
                    for member_id in self._chapter_to_sections.get(sec_id, []):
                        self._edges_by_section.setdefault(member_id, []).append(edge)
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

        # Lazy forarbeid B+C conclusions map: node_id → {section_num → conclusion_text}.
        # Built on first enrich_with_full_content() call for preparatory_work nodes.
        self._forarbeid_conclusions_map: dict[str, dict[str, str]] | None = None

        # Lazy hierarchy data — loaded once on first use.
        self._hierarchy: dict | None = None
        self._hierarchy_loaded = False
        # Indexes built from hierarchy: PBL section → implementing regulation sections
        self._pbl_to_reg_sections: dict[str, list[str]] = {}
        # PBL chapter → implementing regulation sections (all sections in reg chapter)
        self._pbl_ch_to_reg_sections: dict[int, list[str]] = {}
        # Set of regulation section IDs that implement a PBL section
        self._implementing_reg_ids: set[str] = set()
        # Signal words from hierarchy chapters: keyword → list of regulation section IDs
        self._signal_word_index: dict[str, list[str]] = {}

    def _ensure_hierarchy(self) -> dict | None:
        """Load and cache the regulation hierarchy YAML.

        Returns the hierarchy dict or None if unavailable.
        Builds all derivative indexes on first call.
        """
        if self._hierarchy_loaded:
            return self._hierarchy
        self._hierarchy_loaded = True

        if yaml is None or not _HIERARCHY_FILE.exists():
            return None

        try:
            with open(_HIERARCHY_FILE, "r", encoding="utf-8") as f:
                self._hierarchy = yaml.safe_load(f)
        except Exception:
            logging.getLogger(__name__).warning(
                "Kunne ikke laste %s", _HIERARCHY_FILE
            )
            return None

        # Build indexes
        for reg_id, reg in self._hierarchy.get("regulations", {}).items():
            # Section-level: PBL § X → [reg § Y, ...]
            for reg_sec, mapping in reg.get("section_implements", {}).items():
                full_reg_id = f"lov:{reg_id}§{reg_sec}"
                self._implementing_reg_ids.add(full_reg_id)
                for pbl_sec in mapping.get("pbl", []):
                    pbl_full = f"lov:pbl§{pbl_sec}"
                    self._pbl_to_reg_sections.setdefault(pbl_full, []).append(
                        full_reg_id
                    )

            # Chapter-level: PBL kap → all sections in that reg chapter
            ch_impl = reg.get("chapter_implements", {})
            for ch_num, ch_map in ch_impl.items():
                # Collect all section IDs in this regulation chapter
                reg_ch_sections = [
                    f"lov:{reg_id}§{sec}"
                    for sec in reg.get("section_implements", {})
                    if sec.split("-")[0] == str(ch_num)
                ]

                for pbl_ch in ch_map.get("pbl_chapters", []):
                    self._pbl_ch_to_reg_sections.setdefault(pbl_ch, []).extend(
                        reg_ch_sections
                    )

                # Signal words index
                for word in ch_map.get("signal_words", []):
                    word_lower = word.lower()
                    self._signal_word_index.setdefault(word_lower, []).extend(
                        reg_ch_sections
                    )

        return self._hierarchy

    def _expand_with_hierarchy(self, section_ids: list[str]) -> list[str]:
        """Expand PBL sections with implementing regulation sections.

        Given classified PBL sections, finds the corresponding SAK10/TEK17
        sections that implement them (using regulation_hierarchy.yaml).

        Direction: lov → forskrift ONLY (never the reverse).
        Deduplicates and preserves original sections at the front.

        Args:
            section_ids: Classified section IDs, e.g. ["lov:pbl§20-5"]

        Returns:
            Expanded list with original sections followed by implementing
            regulation sections, e.g. ["lov:pbl§20-5", "lov:sak10§4-1", ...]
        """
        self._ensure_hierarchy()
        if not self._pbl_to_reg_sections:
            return section_ids

        expanded = list(section_ids)
        seen = set(section_ids)

        for sec_id in section_ids:
            # Only expand PBL sections (lov → forskrift direction)
            if not sec_id.startswith("lov:pbl§"):
                continue

            # Direct section-level mappings
            for reg_sec in self._pbl_to_reg_sections.get(sec_id, []):
                if reg_sec not in seen and reg_sec in self._nodes_by_id:
                    expanded.append(reg_sec)
                    seen.add(reg_sec)

        return expanded

    def _signal_word_sections(self, keywords: list[str]) -> list[str]:
        """Find regulation sections matching signal words from keywords.

        Uses the signal_words index from regulation_hierarchy.yaml to
        identify regulation sections that are relevant based on keyword
        matches, even before full classification.

        Args:
            keywords: Search terms from the user question.

        Returns:
            List of regulation section IDs matching signal words.
        """
        self._ensure_hierarchy()
        if not self._signal_word_index:
            return []

        matched: list[str] = []
        seen: set[str] = set()
        for kw in keywords:
            kw_lower = kw.lower()
            for sec_id in self._signal_word_index.get(kw_lower, []):
                if sec_id not in seen and sec_id in self._nodes_by_id:
                    matched.append(sec_id)
                    seen.add(sec_id)
        return matched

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
        _DOC_TYPES = {"document", "guidance", "court_ruling", "preparatory_work", "circular", "topic_guide"}
        doc_id = self._resolve_doc_id(doc_id) or doc_id
        node = self._nodes_by_id.get(doc_id)
        # Fallback: data-tree docs use "data:" prefix, not "dok:"
        if not node:
            candidate = doc_id.replace("dok:", "data:", 1) if doc_id.startswith("dok:") else f"data:{doc_id}"
            node = self._nodes_by_id.get(candidate)
            if node:
                doc_id = candidate
        if not node or node.get("type") not in _DOC_TYPES:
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
        for node_type in ("document",):
            for node in self._nodes_by_type.get(node_type, []):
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
        # Include all Eckhoff source types so BM25 can find court rulings,
        # preparatory works and circulars — not just KDD/sivilombudet.
        _BM25_TYPES = ("document", "court_ruling", "preparatory_work", "preparatory_work_compiled", "circular")

        # Build doc_id → themes mapping from hyperedges for Eckhoff sources.
        # Themes like "strandsone", "dispensasjon" help BM25 match specific
        # queries without adding full text (which causes broad vocabulary
        # matching and displaces gold docs — see tasks/lessons.md).
        _ECKHOFF_TYPES = {"court_ruling", "preparatory_work", "preparatory_work_compiled", "circular"}

        # Pre-load conclusions from forarbeider source files for BM25.
        # Conclusions are curated legal findings (11-90 per doc) that give
        # precise BM25 matching without the broad vocabulary noise of full text.
        # Note: Tested extending to court_ruling + circular but it was neutral
        # with recall -0.006 — only forarbeider conclusions improve results.
        _eckhoff_conclusions: dict[str, str] = {}
        base_dir = Path(__file__).resolve().parent.parent
        import yaml as _yaml
        for node in self._nodes_by_type.get("preparatory_work", []):
            content_path = node.get("content_path")
            if not content_path:
                continue
            fp = base_dir / content_path
            if not fp.exists():
                continue
            raw = fp.read_text(encoding="utf-8")
            fm_match = re.match(r'^---\n(.*?)\n---', raw, re.DOTALL)
            if not fm_match:
                continue
            try:
                fm = _yaml.safe_load(fm_match.group(1))
                concs = fm.get("conclusions", [])
                if not concs:
                    continue
                _eckhoff_conclusions[node["id"]] = " ".join(str(c) for c in concs)
            except Exception:
                pass

        docs: list[tuple[str, str]] = []
        for node_type in _BM25_TYPES:
            for node in self._nodes_by_type.get(node_type, []):
                nid = node["id"]
                label = node.get("label", "")
                snippet = node.get("text_snippet", "")
                full_text = self._get_search_text(node)

                # Label repetition gives BM25 a natural term-frequency boost
                # for label terms without manual field weights.
                text = f"{label} {label} {label} {snippet} {full_text}"
                # For Eckhoff sources, append conclusions for precise BM25 matching
                if nid in _eckhoff_conclusions:
                    text = f"{text} {_eckhoff_conclusions[nid]}"
                # For Eckhoff sources, append theme keywords to improve
                # BM25 matching on topic-specific queries (e.g. "strandsone")
                if node_type in _ECKHOFF_TYPES:
                    edge = self._edges_by_doc.get(nid)
                    if edge:
                        theme_words = [t.replace("tema:", "").replace("-", " ")
                                       for t in edge.get("themes", [])]
                        if theme_words:
                            # Repeat themes 3× for meaningful TF contribution
                            theme_text = " ".join(theme_words * 3)
                            text = f"{text} {theme_text}"
                docs.append((nid, text))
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
        snap_to_heading: bool = False,
    ) -> str | None:
        """Extract passages around § references and/or keyword matches.

        Two-phase extraction with § passages taking priority:
        1. Find passages around literal § references (e.g. "§ 29-4")
        2. Fill remaining budget with passages around keyword matches

        This enables Tier 3 to show *why* a document is relevant
        instead of just metadata.  The keyword fallback ensures
        documents that discuss legal concepts without citing §§
        directly (common in TEK17 documents) still get passages.

        When snap_to_heading=True, context expands to the nearest
        ## / ### heading boundaries instead of fixed context_chars.
        This preserves complete sections in structured documents
        (e.g. compiled forarbeider with ### T-items).

        Returns None if neither § nor keyword extraction finds anything.
        """
        if not text or (not section_ids and not keywords):
            return None

        # Heading-snap: expand context to nearest ## / ### boundaries
        _snap = None
        if snap_to_heading:
            # Strip YAML frontmatter — it's metadata, not content
            fm_match = re.match(r'^---\n.*?\n---\n', text, re.DOTALL)
            if fm_match:
                text = text[fm_match.end():]
            _h_starts = sorted(
                m.start()
                for m in re.finditer(r'^#{2,3}\s', text, re.MULTILINE)
            )

            def _snap(pos: int) -> tuple[int, int]:
                block_start = 0
                for hs in _h_starts:
                    if hs <= pos:
                        block_start = hs
                    else:
                        return block_start, hs
                return block_start, len(text)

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
                    if _snap:
                        start, end = _snap(m.start())
                    else:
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
                    if _snap:
                        start, end = _snap(m.start())
                    else:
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

    def _load_forarbeid_conclusions_map(self) -> dict[str, dict[str, str]]:
        """Build §-keyed conclusions map for all forarbeider (lazy, cached).

        Returns: {node_id: {section_num: conclusion_text}}
        E.g. {"data:ot-prp-45-2007-2008": {"20-1": "§ 20-1 ...: tekst"}}
        """
        if self._forarbeid_conclusions_map is not None:
            return self._forarbeid_conclusions_map

        result: dict[str, dict[str, str]] = {}
        if yaml is None:
            self._forarbeid_conclusions_map = result
            return result

        base_dir = Path(__file__).resolve().parent.parent
        # Matches "§ 20-1 Title text: conclusion" at start of a conclusion string
        _sec_re = re.compile(
            r'^\s*§\s*([\d]+[a-z]?-[\d]+[a-z]?)\s+[^:]+:\s*(.+)$',
            re.DOTALL | re.MULTILINE,
        )
        for node in self._nodes_by_type.get("preparatory_work", []):
            content_path = node.get("content_path")
            if not content_path:
                continue
            fp = base_dir / content_path
            if not fp.exists():
                continue
            try:
                raw = fp.read_text(encoding="utf-8")
                fm_match = re.match(r'^---\n(.*?)\n---', raw, re.DOTALL)
                if not fm_match:
                    continue
                fm = yaml.safe_load(fm_match.group(1))
                if not isinstance(fm, dict):
                    continue
                concs = fm.get("conclusions", [])
                if not concs:
                    continue
                sec_map: dict[str, str] = {}
                for c in concs:
                    c_str = str(c).strip()
                    m = _sec_re.match(c_str)
                    if m:
                        sec_map[m.group(1)] = c_str
                if sec_map:
                    result[node["id"]] = sec_map
            except Exception:
                pass

        self._forarbeid_conclusions_map = result
        return result

    @staticmethod
    def _extract_forarbeid_section(
        text: str, section_num: str, max_chars: int = 1500
    ) -> str | None:
        """Extract the §-section from a forarbeid body matching section_num.

        Finds headings like "### § 20-1" or "## § 20-1" (including combined
        headings like "### § 20-3 og § 20-4") and returns content until
        the next heading at the same or higher level.

        Returns None if section_num is not found.
        """
        escaped = re.escape(section_num)
        heading_re = re.compile(
            r'^(#{2,3})\s+.*\b' + escaped + r'\b',
            re.MULTILINE,
        )
        m = heading_re.search(text)
        if not m:
            return None

        level = len(m.group(1))
        heading_start = m.start()
        # Find next heading at same or higher level (≤ current # count)
        next_heading_re = re.compile(r'^#{1,' + str(level) + r'}\s', re.MULTILINE)
        next_m = next_heading_re.search(text, m.end())

        if next_m:
            section_text = text[heading_start:next_m.start()].strip()
        else:
            section_text = text[heading_start:].strip()

        if not section_text:
            return None
        if len(section_text) > max_chars:
            section_text = section_text[:max_chars].rstrip() + "…"
        return section_text

    def _build_forarbeid_bc_content(
        self,
        node_id: str,
        full_text: str,
        section_nums: list[str],
        max_chars: int = 3000,
    ) -> str | None:
        """Build B+C formatted content for a forarbeid node (Tier 1).

        Combines Strategy C (§-specific conclusions from frontmatter) and
        Strategy B (§-section passage from body text) for each matched §.
        Returns None if no matched content is found.
        """
        conc_map = self._load_forarbeid_conclusions_map()
        node_concs = conc_map.get(node_id, {})
        node = self._nodes_by_id.get(node_id, {})
        short_title = node.get("short_title") or node.get("label", node_id)

        parts = []
        for snum in section_nums:
            c_text = node_concs.get(snum)
            b_text = self._extract_forarbeid_section(full_text, snum)
            if not c_text and not b_text:
                continue
            section_parts = []
            if c_text:
                section_parts.append(
                    f"=== Departementets konklusjon (fra {short_title}) ===\n{c_text}"
                )
            if b_text:
                section_parts.append(f"=== Fra proposisjonsteksten ===\n{b_text}")
            parts.append("\n\n".join(section_parts))

        if not parts:
            return None
        combined = "\n\n---\n\n".join(parts)
        if len(combined) > max_chars:
            combined = combined[:max_chars].rstrip() + "…"
        return combined

    def _build_forarbeid_c_only(
        self,
        node_id: str,
        section_nums: list[str],
    ) -> str | None:
        """Build C-only (conclusions) content for a forarbeid node (Tier 2/3).

        Returns the matched §-specific conclusions joined by newlines,
        or None if no conclusions are found for the given sections.
        """
        conc_map = self._load_forarbeid_conclusions_map()
        node_concs = conc_map.get(node_id, {})
        lines = [node_concs[snum] for snum in section_nums if snum in node_concs]
        return "\n\n".join(lines) if lines else None

    def enrich_with_full_content(
        self,
        results: list[dict],
        top_n: int = 15,
        mid_n: int = 3,
        max_content_chars: int = 8000,
        query_section_ids: list[str] | None = None,
        query_keywords: list[str] | None = None,
    ) -> list[dict]:
        """Read full or extended content for top results in tiers.

        Tier 1 (top_n): Full file content, capped at max_content_chars.
            For preparatory_work with query_section_ids: B+C format (3k chars),
            §-specific conclusions + body passage. Falls back to smart head+tail.
        Tier 2 (mid_n): Conclusion-aware snippet (~3k chars) at query time.
            For preparatory_work: C-only (§-specific conclusions).
            Falls back to pre-built text_snippet if full content unavailable.
        Tier 3 (remaining): Query-aware passage extraction (§ + keywords).
            For preparatory_work: C-only conclusions as relevant_passages.

        Args:
            results: Ranked document dicts (must have 'id' field).
            top_n: Number of top results to get full content (default 15).
            mid_n: Number of mid-tier results for smart snippets (default 3).
            max_content_chars: Max chars for Tier 1 full content (default 8000).
            query_section_ids: Section IDs from the classified question.
            query_keywords: Keywords from the question for passage extraction.

        Returns:
            The same list, with entries enriched in-place.
        """
        # Pre-extract section numbers for B+C strategy (e.g. "lov:pbl§20-1" → "20-1")
        _section_nums: list[str] = []
        for sid in (query_section_ids or []):
            m = re.search(r'§(.+)$', sid)
            if m:
                _section_nums.append(m.group(1))

        for i, result in enumerate(results):
            is_forarbeid = result.get("type") == "preparatory_work"
            is_compiled_forarbeid = result.get("type") == "preparatory_work_compiled"
            if i < top_n:
                full_text = self.read_full_content(result["id"])
                if full_text:
                    if is_compiled_forarbeid:
                        # Per-§ compiled files: curated per-§ texts (15k budget)
                        # Use heading-snap extraction for large files with keywords
                        _compiled_max = max(max_content_chars, 15000)
                        content = None
                        if query_keywords and len(full_text) > _compiled_max:
                            # Only keywords — section_ids would match frontmatter
                            # (file is already §-specific)
                            content = self._extract_relevant_passages(
                                full_text,
                                keywords=query_keywords,
                                max_chars=_compiled_max,
                                snap_to_heading=True,
                            )
                        if not content:
                            content = self._smart_tier1(full_text, _compiled_max)
                        result["full_content"] = content
                        result.pop("text_snippet", None)
                    elif is_forarbeid and _section_nums:
                        bc = self._build_forarbeid_bc_content(
                            result["id"], full_text, _section_nums, max_chars=3000,
                        )
                        if bc:
                            result["full_content"] = bc
                            result.pop("text_snippet", None)
                        else:
                            result["full_content"] = self._smart_tier1(
                                full_text, max_content_chars,
                            )
                            result.pop("text_snippet", None)
                    else:
                        result["full_content"] = self._smart_tier1(
                            full_text, max_content_chars,
                        )
                        result.pop("text_snippet", None)
            elif i < top_n + mid_n:
                # Tier 2: conclusion-aware extraction at query time
                if is_forarbeid and _section_nums:
                    c_only = self._build_forarbeid_c_only(result["id"], _section_nums)
                    if c_only:
                        result["text_snippet"] = c_only
                    else:
                        full_text = self.read_full_content(result["id"])
                        if full_text:
                            result["text_snippet"] = self._smart_tier2(full_text)
                elif is_compiled_forarbeid and query_keywords:
                    full_text = self.read_full_content(result["id"])
                    if full_text:
                        snippet = self._extract_relevant_passages(
                            full_text,
                            keywords=query_keywords,
                            max_chars=3000,
                            snap_to_heading=True,
                        )
                        result["text_snippet"] = snippet or self._smart_tier2(full_text)
                else:
                    full_text = self.read_full_content(result["id"])
                    if full_text:
                        result["text_snippet"] = self._smart_tier2(full_text)
                # else: keep existing text_snippet from hypergraph
            else:
                # Tier 3: query-aware passage extraction (§ + keywords)
                # Preserve text_snippet for guidance nodes (their content IS the value)
                if result.get("type") != "guidance":
                    result.pop("text_snippet", None)
                if is_forarbeid and _section_nums:
                    c_only = self._build_forarbeid_c_only(result["id"], _section_nums)
                    if c_only:
                        result["relevant_passages"] = c_only
                elif query_section_ids or query_keywords:
                    full_text = self.read_full_content(result["id"])
                    if full_text:
                        passages = self._extract_relevant_passages(
                            full_text,
                            section_ids=None if is_compiled_forarbeid else query_section_ids,
                            keywords=query_keywords,
                            max_chars=1500,
                            snap_to_heading=is_compiled_forarbeid,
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
        section_categories: dict[str, set[str]] | None = None,
    ) -> list[dict]:
        """Resolve pre-classified sections + themes to ranked documents.

        Scores each document on three dimensions:
        1. Section overlap — weighted by section category (L12 tiering)
        2. Relation type — 'tolker' counts more than 'utfyller'/'refererer'
        3. Theme match — documents tagged with the classified themes rank higher

        Section tiering (L12): When section_categories is provided, overlap
        scoring weights sections by how they entered the search set:
        - core (user's input §§): 1.5× (boosted)
        - hierarchy (implementing regulation): 1.0× (baseline)
        - subnode (bokstav-expansion): 1.0× (baseline)
        - signal (signal-word-matched): 0.5× (demoted)
        - unclassified: 1.0× (baseline)
        These weights are multiplied by *3 in the final score formula,
        giving effective contributions of 4.5/3.0/3.0/1.5/3.0 per section.
        Ratio core:signal = 3:1.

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
            section_categories: Optional dict with keys 'core', 'hierarchy',
                'signal', 'subnode' mapping to sets of section IDs. Used for
                weighted overlap scoring (L12 section tiering).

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

        # Relation weights — rebalanced to reduce KDD dominance
        # tolker 3→2: KDD still valuable, but shouldn't dominate over semantic match
        # anvender 1→1.8: Rettspraksis nearly on par with KDD
        # forarbeid-til 1→2: Forarbeider = lovgiverviljen, higher Eckhoff rank than KDD
        # hjemmel 2→2.5: Normative sources (lov/forskrift) are authoritative
        # Note: document type → relation type mapping:
        #   lov (law_text) → hjemmel, forskrift (regulation_text) → utfyller
        RELATION_WEIGHT = {
            "tolker": 2,
            "hjemmel": 2.5,
            "utfyller": 1,
            "veileder": 1,
            "anvender": 2.5,
            "refererer": 0,
            "forarbeid-til": 2.5,
        }

        # Contextual boost: "utfyller" gets weight 3 when the section is
        # an implementing regulation section for a classified PBL section.
        self._ensure_hierarchy()
        hierarchy_expanded_ids = self._implementing_reg_ids & target_sections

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
                #    L12 tiering: weight by section category
                edge_sections = {
                    s["id"] if isinstance(s, dict) else s
                    for s in edge.get("sections", [])
                }
                overlap = target_sections & edge_sections
                entry["matched_sections"].update(overlap)
                # Recompute weighted overlap from full matched set
                # L12 section tiering: weight by how section entered search set
                if section_categories:
                    core = section_categories.get("core", set())
                    hierarchy = section_categories.get("hierarchy", set())
                    subnode = section_categories.get("subnode", set())
                    signal = section_categories.get("signal", set())
                    weighted = 0.0
                    for sec in entry["matched_sections"]:
                        if sec in core:
                            weighted += 1.5
                        elif sec in hierarchy:
                            weighted += 1.0
                        elif sec in subnode:
                            weighted += 1.0
                        elif sec in signal:
                            weighted += 0.5
                        else:
                            weighted += 1.0
                    entry["overlap"] = weighted
                else:
                    entry["overlap"] = len(entry["matched_sections"])

                # 2. Relation type score (sum of weights for matched sections)
                #    Contextual boost: utfyller gets 3 (instead of 1) when
                #    the section is an implementing regulation section.
                rel_sum = 0
                for s in edge.get("sections", []):
                    s_id = s["id"] if isinstance(s, dict) else s
                    if s_id in target_sections:
                        rel = s.get("relation", "refererer") if isinstance(s, dict) else "refererer"
                        weight = RELATION_WEIGHT.get(rel, 0)
                        if rel == "utfyller" and hierarchy_expanded_ids:
                            weight = 3
                        rel_sum += weight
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
    def _find_gap_cutoff(results: list[dict], min_results: int = 5, max_results: int = 20) -> int:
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
        top_n_full_content: int = 15,
        mid_n_snippets: int = 3,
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
            top_n_full_content: Full file content for top N results (default 15).
                Set to 0 to disable all enrichment.
            mid_n_snippets: Number of mid-tier results keeping text_snippet (default 3).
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
        limit: int = 23,
        top_n_full_content: int = 15,
        mid_n_snippets: int = 5,
        max_content_chars: int = 8000,
        disable_injection: bool = False,
    ) -> list[dict]:
        """Broad search: combines graph traversal, paragraph regex, BM25, and hierarchy.

        Uses six parallel discovery channels fused with Reciprocal Rank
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
        5. **Semantic embedding search** — cosine similarity over
           pre-computed document embeddings.
        6. **Hierarchy channel** — when classified PBL sections have
           implementing regulation sections (SAK10/TEK17), documents
           linked to those regulation sections get extra RRF contribution.

        Channels are fused using RRF (k=60), so documents found by
        multiple channels naturally rank highest without requiring
        manually calibrated score weights.

        Args:
            section_ids: Classified section IDs, e.g. ["lov:pbl§30-5", ...]
            theme_ids: Optional classified theme IDs
            keywords: Optional search terms from the question
            limit: Max documents to return (default 15)
            top_n_full_content: Full content for top N results (default 15)
            mid_n_snippets: Mid-tier results keeping text_snippet (default 3)
            max_content_chars: Max chars for Tier 1 full content (default 8000)

        Returns:
            List of document dicts with 'relevance_score', 'graph_score',
            'text_score', 'bm25_score', 'matched_sections', and enriched
            content fields.
        """
        logger = logging.getLogger(__name__)

        from byggsok.search import rrf_fuse

        # ── Hierarchy expansion: PBL → implementing forskrift sections ──
        expanded_ids = self._expand_with_hierarchy(section_ids)
        hierarchy_added = [s for s in expanded_ids if s not in section_ids]
        if hierarchy_added:
            logger.info(
                "Hierarki-ekspansjon: %d PBL-§§ → +%d forskrifts-§§ (%s)",
                len(section_ids), len(hierarchy_added),
                ", ".join(hierarchy_added[:5]),
            )

        # Signal-words pre-routing: add regulation sections matching keywords
        signal_sections: list[str] = []
        if keywords:
            signal_sections = self._signal_word_sections(keywords)
            for ss in signal_sections:
                if ss not in expanded_ids:
                    expanded_ids.append(ss)
            if signal_sections:
                logger.info(
                    "Signal-words: %d ekstra seksjoner fra nøkkelord (%s)",
                    len(signal_sections),
                    ", ".join(signal_sections[:5]),
                )

        # ── Sub-node expansion: include bokstav sub-node IDs for graph traversal ──
        sub_node_expansion: list[str] = []
        for sec_id in list(expanded_ids):
            sec_node = self._nodes_by_id.get(sec_id, {})
            for sub_id in sec_node.get("sub_nodes", []):
                if sub_id not in expanded_ids:
                    sub_node_expansion.append(sub_id)
                    expanded_ids.append(sub_id)
        if sub_node_expansion:
            logger.info(
                "Sub-node expansion: +%d bokstav-noder (%s)",
                len(sub_node_expansion),
                ", ".join(sub_node_expansion[:5]),
            )


        # ── Build section categories for L12 tiering ──
        section_categories = {
            "core": set(section_ids),
            "hierarchy": set(hierarchy_added),
            "signal": set(signal_sections),
            "subnode": set(sub_node_expansion),
        }

        # ── Channel 1: Graph traversal (uses expanded sections) ──
        graph_results = self.resolve_question_ranked(
            expanded_ids, theme_ids, keywords=None, limit=999,
            section_categories=section_categories,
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

        # All searchable node types (documents + other Eckhoff source types)
        _SEARCHABLE_TYPES = ("document", "court_ruling", "preparatory_work", "preparatory_work_compiled", "circular")

        text_ranked: list[tuple[str, float]] = []
        if para_patterns or kw_patterns:
            text_scores: list[tuple[str, float]] = []
            searchable_nodes = [
                n for t in _SEARCHABLE_TYPES
                for n in self._nodes_by_type.get(t, [])
            ]
            for doc_node in searchable_nodes:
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
            # Filter to searchable source types (skip law_section embeddings)
            _EMB_TYPES = {"document", "court_ruling", "preparatory_work", "circular"}
            for doc_id, sim in raw_emb:
                dk = self._dedup_key(doc_id)
                node = self._nodes_by_id.get(doc_id)
                if not node or node.get("type") not in _EMB_TYPES:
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

        # ── Channel 6: Hierarchy — docs from implementing regulation §§ ──
        hierarchy_ranked: list[tuple[str, float]] = []
        if hierarchy_added:
            # Run a separate graph traversal on ONLY the hierarchy-added sections
            hier_results = self.resolve_question_ranked(
                hierarchy_added, theme_ids, keywords=None, limit=999,
            )
            for r in hier_results:
                dk = self._dedup_key(r["id"])
                score = float(r.get("relevance_score", 0))
                if score > 0:
                    hierarchy_ranked.append((dk, score))
                    if dk not in doc_meta:
                        doc_meta[dk] = {
                            "doc": r,
                            "graph_score": 0,
                            "text_score": 0,
                            "bm25_score": 0.0,
                            "matched_sections": r.get("matched_sections", []),
                        }
                    # Merge matched_sections from hierarchy results
                    existing_ms = set(doc_meta[dk].get("matched_sections", []))
                    existing_ms.update(r.get("matched_sections", []))
                    doc_meta[dk]["matched_sections"] = sorted(existing_ms)
            if hierarchy_ranked:
                logger.info(
                    "Hierarki-kanal: %d treff fra %d forskrifts-§§",
                    len(hierarchy_ranked), len(hierarchy_added),
                )

        # ── RRF Fusion ──
        # Collect non-empty rank lists for fusion
        rank_lists = [
            rl for rl in
            [graph_ranked, text_ranked, bm25_ranked, embedding_ranked,
             hierarchy_ranked]
            if rl
        ]

        if not rank_lists:
            logger.info("Broad: ingen resultater, faller tilbake til resolve_sections")
            return self.resolve_sections(section_ids)

        fused_scores = rrf_fuse(*rank_lists, k=60)

        # Count how many channels found each document (for confidence scoring)
        channel_count: dict[str, int] = {}
        for rl in rank_lists:
            seen_in_channel = set()
            for doc_id, _ in rl:
                if doc_id not in seen_in_channel:
                    seen_in_channel.add(doc_id)
                    channel_count[doc_id] = channel_count.get(doc_id, 0) + 1

        # ── Eckhoff source-type boost (confidence-gated) ──
        # Documents from higher Eckhoff-priority sources get an additive
        # RRF bonus, scaled by how many channels found the document.
        # Boost values calibrated to close the ~0.024 RRF gap between
        # KDD documents (high BM25) and rettspraksis/forarbeider (no BM25).
        # With 2 channels (typical for court_ruling): 0.020 * 0.75 = 0.015
        # With 3 channels: 0.020 * 1.0 = 0.020
        _ECKHOFF_BOOST: dict[str, float] = {
            "court_ruling": 0.013,       # Rettspraksis — «meget høy vekt»
            "preparatory_work": 0.013,   # Forarbeider — lovgiverviljen
            "preparatory_work_compiled": 0.013,  # Per-§ kompilerte forarbeider
            "circular": 0.009,           # Rundskriv — praktisk veiledning
            # "document" (KDD/Sivilombudet) gets no boost — baseline
        }
        for dk in fused_scores:
            if dk not in doc_meta:
                continue
            node_type = doc_meta[dk]["doc"].get("type", "")
            base_boost = _ECKHOFF_BOOST.get(node_type, 0.0)
            if base_boost:
                channels = channel_count.get(dk, 1)
                # Scale: 1 channel = 75%, 2 = 100%, 3+ = 125%
                # More generous floor (was 50%) so single-channel
                # rettspraksis still gets meaningful boost.
                confidence = 0.75 + min(channels - 1, 2) * 0.25
                fused_scores[dk] += base_boost * confidence

        # ── Bokstav sub-node boosting (generalized for all sections with sub_nodes) ──
        # For any classified section that has sub_nodes, match keywords against
        # sub-node keywords to boost relevant documents and demote irrelevant ones.
        # Level-2: if a matched sub-node itself has sub_nodes, apply additional boost.
        if keywords:
            kw_lower = {kw.lower() for kw in keywords}
            for parent_section_id in section_ids:
                parent_node = self._nodes_by_id.get(parent_section_id, {})
                sub_node_ids_list = parent_node.get("sub_nodes", [])
                if not sub_node_ids_list:
                    continue

                # Match keywords against sub-node keywords
                matched_subs = set()
                for sub_id in sub_node_ids_list:
                    sub_node = self._nodes_by_id.get(sub_id, {})
                    sub_kws = sub_node.get("keywords", [])
                    bokstav = sub_node.get("bokstav", "")
                    # Always include gen
                    if bokstav == "gen":
                        matched_subs.add(sub_id)
                        continue
                    # Check keyword overlap
                    for skw in sub_kws:
                        if any(skw.lower() in kw or kw in skw.lower() for kw in kw_lower):
                            matched_subs.add(sub_id)
                            break

                if matched_subs and len(matched_subs) < len(sub_node_ids_list):
                    # Build sets of doc dedup-keys per sub-node
                    matched_docs = set()
                    unmatched_only_docs = set()
                    for sub_id in sub_node_ids_list:
                        sub_docs = {
                            self._dedup_key(d)
                            for d in self._paragraph_index.get(sub_id, [])
                        }
                        if sub_id in matched_subs:
                            matched_docs.update(sub_docs)
                        else:
                            unmatched_only_docs.update(sub_docs)
                    unmatched_only_docs -= matched_docs

                    # Boost matched, mildly demote unmatched-only
                    boosted = 0
                    demoted = 0
                    for dk in matched_docs:
                        if dk in fused_scores:
                            fused_scores[dk] *= 1.25
                            boosted += 1
                    for dk in unmatched_only_docs:
                        if dk in fused_scores:
                            fused_scores[dk] *= 0.80
                            demoted += 1

                    logger.info(
                        "%s sub-node boost: %d matched subs, "
                        "%d docs boosted, %d docs demoted",
                        parent_section_id, len(matched_subs), boosted, demoted,
                    )

                # ── Level-2: sub-category boosting within matched sub-nodes ──
                for matched_sub_id in matched_subs:
                    level2_node = self._nodes_by_id.get(matched_sub_id, {})
                    level2_sub_ids = level2_node.get("sub_nodes", [])
                    if not level2_sub_ids:
                        continue

                    matched_l2_subs = set()
                    for l2_sub_id in level2_sub_ids:
                        l2_node = self._nodes_by_id.get(l2_sub_id, {})
                        l2_kws = l2_node.get("keywords", [])
                        for skw in l2_kws:
                            if any(skw.lower() in kw or kw in skw.lower() for kw in kw_lower):
                                matched_l2_subs.add(l2_sub_id)
                                break

                    if matched_l2_subs and len(matched_l2_subs) < len(level2_sub_ids):
                        l2_matched_docs = set()
                        l2_unmatched_docs = set()
                        for l2_sub_id in level2_sub_ids:
                            l2_docs = {
                                self._dedup_key(d)
                                for d in self._paragraph_index.get(l2_sub_id, [])
                            }
                            if l2_sub_id in matched_l2_subs:
                                l2_matched_docs.update(l2_docs)
                            else:
                                l2_unmatched_docs.update(l2_docs)
                        l2_unmatched_docs -= l2_matched_docs

                        l2_boosted = 0
                        l2_demoted = 0
                        for dk in l2_matched_docs:
                            if dk in fused_scores:
                                fused_scores[dk] *= 1.20
                                l2_boosted += 1
                        for dk in l2_unmatched_docs:
                            if dk in fused_scores:
                                fused_scores[dk] *= 0.85
                                l2_demoted += 1

                        logger.info(
                            "%s level-2 boost: %d matched l2-subs, "
                            "%d docs boosted, %d docs demoted",
                            matched_sub_id, len(matched_l2_subs),
                            l2_boosted, l2_demoted,
                        )

        # ── Multi-section overlap bonus ──
        # Documents linked to multiple queried sections via the paragraph index
        # get a mild multiplicative bonus. This helps with broad §§ (>100 docs)
        # by surfacing docs confirmed relevant by multiple §-koblinger.
        # Much milder than an RRF channel — avoids the -0.035 regression from
        # the previous multi-section RRF approach.
        if len(section_ids) > 1:
            # Build dedup-key sets per section from paragraph_index
            sec_dk_sets = {
                sec: {self._dedup_key(d) for d in self._paragraph_index.get(sec, [])}
                for sec in section_ids
            }
            for dk in list(fused_scores.keys()):
                sec_count = sum(1 for dks in sec_dk_sets.values() if dk in dks)
                if sec_count > 1:
                    # Mild bonus: +15% per additional section match
                    fused_scores[dk] *= 1.0 + 0.15 * (sec_count - 1)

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
        # Only balance across core + hierarchy sections, NOT signal-word
        # or sub-node expansions. Balancing 50+ bokstav-noder causes
        # massive injection that displaces high-scoring relevant docs.
        _MIN_PER_SECTION = 3
        balance_sections = section_ids + hierarchy_added if len(section_ids) > 1 else section_ids
        if len(balance_sections) > 1 and not disable_injection:
            top_ids = {self._dedup_key(r["id"]) for r in top}
            injected: list[dict] = []
            for sec in balance_sections:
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

        # ── Eckhoff diversity injection ──
        # Ensure top results include sources from multiple Eckhoff levels.
        # For each missing source type, inject the best candidate.
        # Skipped when disable_injection=True (used by eckhoff_judge.py
        # to measure the graph's organic diversity).
        _ECKHOFF_INJECT_TYPES = {"court_ruling", "preparatory_work", "circular"}
        # preparatory_work_compiled counts as preparatory_work for diversity
        _TYPE_NORMALIZE = {"preparatory_work_compiled": "preparatory_work"}
        top_ids = {self._dedup_key(r["id"]) for r in top}
        top_types_normalized = {
            _TYPE_NORMALIZE.get(r.get("type"), r.get("type")) for r in top
        }
        eckhoff_injected: list[dict] = []
        if not disable_injection:
            for etype in _ECKHOFF_INJECT_TYPES:
                if etype in top_types_normalized:
                    continue
                # Find best candidate of this type from all results.
                # For preparatory_work, also search preparatory_work_compiled.
                _match_types = {etype}
                if etype == "preparatory_work":
                    _match_types.add("preparatory_work_compiled")
                candidates = [
                    r for r in results
                    if r.get("type") in _match_types
                    and self._dedup_key(r["id"]) not in top_ids
                ]
                if candidates:
                    best = candidates[0]  # already sorted by score
                    eckhoff_injected.append(best)
                    top_ids.add(self._dedup_key(best["id"]))
                    logger.info(
                        "Eckhoff-injeksjon: %s → %s (score=%d)",
                        etype, best["id"], best.get("relevance_score", 0),
                    )
        _ECKHOFF_TYPES = {"court_ruling", "preparatory_work", "preparatory_work_compiled", "circular"}
        if eckhoff_injected:
            # Make room by removing lowest-scoring non-injected docs
            while len(top) + len(eckhoff_injected) > limit:
                for idx in range(len(top) - 1, -1, -1):
                    if top[idx].get("type") not in _ECKHOFF_TYPES:
                        top.pop(idx)
                        break
                else:
                    break
            top = top + eckhoff_injected
            top.sort(key=lambda d: d["relevance_score"], reverse=True)

        # ── Guidance injection for bokstav sub-node matches ──
        # When classified sections have bokstav sub-nodes with linked
        # guidance documents, inject the most relevant ones. Guidance
        # nodes rank low in general scoring (only 1 section link,
        # "veileder" relation) but are highly authoritative.
        #
        # Strategy: If keyword-matching identified specific bokstav
        # sub-nodes, inject guidance for those. Otherwise inject the
        # intro/general guidance. Max 3 guidance nodes.
        if not disable_injection:
            guidance_candidates: list[dict] = []
            for sec_id in section_ids:
                sec_node = self._nodes_by_id.get(sec_id, {})
                sub_ids = sec_node.get("sub_nodes", [])
                if not sub_ids:
                    continue

                # Find which sub-nodes were keyword-matched (from boost step)
                kw_matched_subs = set()
                if keywords:
                    kw_lower = {kw.lower() for kw in keywords}
                    for sub_id in sub_ids:
                        sub_node = self._nodes_by_id.get(sub_id, {})
                        for skw in sub_node.get("keywords", []):
                            if any(skw.lower() in kw or kw in skw.lower()
                                   for kw in kw_lower):
                                kw_matched_subs.add(sub_id)
                                break

                # Target sub-nodes: keyword-matched ones, or parent section
                target_subs = kw_matched_subs if kw_matched_subs else set()
                # Also always include parent (for intro guidance)
                search_sections = target_subs | {sec_id}

                # Extract the section's law+number for filtering
                # e.g. "lov:sak10§4-1" → "sak10-4-1"
                sec_key = sec_id.replace("lov:", "").replace("§", "-")

                for search_sec in search_sections:
                    for doc_id in self._paragraph_index.get(search_sec, []):
                        dk = self._dedup_key(doc_id)
                        if dk in top_ids:
                            continue
                        doc_node = self._nodes_by_id.get(doc_id)
                        if not doc_node or doc_node.get("type") != "guidance":
                            continue
                        # Only inject guidance that belongs to this section
                        if sec_key not in doc_id:
                            continue
                        entry = dict(doc_node)
                        score = max(fused_scores.get(dk, 0), 15)
                        # Boost guidance that matches keyword-targeted sub-nodes
                        if search_sec in kw_matched_subs:
                            score = max(score, 20)
                        entry["relevance_score"] = score
                        entry["matched_sections"] = [search_sec]
                        entry["guidance_injected"] = True
                        guidance_candidates.append(entry)
                        top_ids.add(dk)

            if guidance_candidates:
                guidance_candidates.sort(
                    key=lambda d: d["relevance_score"], reverse=True
                )
                guidance_injected = guidance_candidates[:3]
                while len(top) + len(guidance_injected) > limit:
                    for idx in range(len(top) - 1, -1, -1):
                        if (top[idx].get("type") not in _ECKHOFF_TYPES
                                and top[idx].get("type") != "guidance"):
                            top.pop(idx)
                            break
                    else:
                        break
                top = top + guidance_injected
                top.sort(key=lambda d: d["relevance_score"], reverse=True)
                logger.info(
                    "Guidance-injeksjon: %d veiledningsnoder injisert (%s)",
                    len(guidance_injected),
                    ", ".join(g["id"] for g in guidance_injected),
                )

        # ── KDD lovkommentar deterministic injection (bonus — outside limit) ──
        # Lovkommentarer injiseres som BONUS-resultater utover limit.
        # De teller ikke mot limit, slik at de aldri fortrenger gold docs
        # eller andre organiske resultater. De sorteres inn etter score
        # men fjerner ingen eksisterende resultater.
        commentary_bonus: list[dict] = []
        if not disable_injection:
            from byggsok.classifier import (
                _load_commentary_index, _load_commentary_text,
            )

            commentary_index = _load_commentary_index()
            for sec_id in section_ids:
                if "pbl§" not in sec_id:
                    continue
                m = re.search(r"§(\d+-\d+)", sec_id)
                if not m:
                    continue
                sec_num = m.group(1)
                if sec_num not in commentary_index:
                    continue
                doc_id = f"lovkommentar:pbl§{sec_num}"
                if self._dedup_key(doc_id) in top_ids:
                    continue

                # Inherit score from the highest-scoring result that
                # matches the same section — the lovkommentar is the
                # department's authoritative interpretation of that §,
                # so it deserves equal ranking.
                section_score = 0
                for r in top:
                    if sec_id in set(r.get("matched_sections", [])):
                        section_score = max(
                            section_score, r.get("relevance_score", 0),
                        )
                # Fallback: if no matching results, use median of top scores
                if section_score == 0 and top:
                    sorted_scores = sorted(
                        (r.get("relevance_score", 0) for r in top),
                        reverse=True,
                    )
                    section_score = sorted_scores[len(sorted_scores) // 2]

                # Load commentary text as snippet (max 8000 chars)
                commentary_text = _load_commentary_text("pbl", sec_num)
                snippet = commentary_text[:8000] if commentary_text else ""

                commentary_bonus.append({
                    "id": doc_id,
                    "type": "commentary",
                    "label": f"KDD lovkommentar til PBL § {sec_num}",
                    "relevance_score": section_score,
                    "matched_sections": [sec_id],
                    "commentary_injected": True,
                    "bonus": True,
                    "text_snippet": snippet,
                    "url": "https://www.regjeringen.no/no/dokumenter/lovkommentar-til-plandelen-av-plan-og-bygningsloven-2022/id2904210/",
                    "year": 2022,
                })
                logger.info(
                    "Lovkommentar-injeksjon (bonus): %s (score=%d, snippet=%d tegn)",
                    doc_id, section_score, len(snippet),
                )

        # ── Post-cutoff BM25 relevance re-ranking ──
        # After gap cutoff and all injections are done, apply BM25 textual
        # relevance as a tie-breaking re-ranker on the final result set.
        # This differentiates same-§ KDD/somb docs by topical relevance
        # WITHOUT affecting which docs make the cutoff (no recall impact).
        #
        # Only applies to "document" type (KDD/sivilombudet).  Higher
        # Eckhoff-priority types (court_ruling, preparatory_work, circular)
        # are excluded to preserve Eckhoff diversity in top positions.
        _BM25_RERANK_EXEMPT = {"court_ruling", "preparatory_work", "circular"}
        if bm25_ranked and top:
            bm25_by_dk = {dk: s for dk, s in bm25_ranked}
            bm25_max = max(bm25_by_dk.values()) if bm25_by_dk else 1.0
            if bm25_max <= 0:
                bm25_max = 1.0
            for r in top:
                if r.get("type") in _BM25_RERANK_EXEMPT:
                    continue
                dk = self._dedup_key(r["id"])
                bm25_raw = bm25_by_dk.get(dk, 0.0)
                if bm25_raw > 0:
                    bm25_norm = bm25_raw / bm25_max
                    # Small additive bonus that only affects ordering
                    # within the final top-N, not the cutoff boundary.
                    bonus = int(4 * bm25_norm)  # max +4 points
                    r["relevance_score"] += bonus
                    r["bm25_rerank_bonus"] = bonus
            top.sort(key=lambda d: d["relevance_score"], reverse=True)

        # ── Append commentary bonus AFTER all limit-respecting logic ──
        # Commentary docs are appended at the END of the result list,
        # after all organic results. This ensures they never displace
        # gold docs when callers use top[:limit]. They are still
        # available for callers who want them (e.g. for context).
        if commentary_bonus:
            commentary_bonus.sort(
                key=lambda d: d["relevance_score"], reverse=True,
            )
            top = top + commentary_bonus

        if top_n_full_content > 0:
            self.enrich_with_full_content(
                top, top_n_full_content, mid_n_snippets, max_content_chars,
                query_section_ids=section_ids,
                query_keywords=keywords,
            )

        logger.info(
            "Broad: %d graf + %d tekst + %d bm25 + %d hierarki → %d unike → "
            "%d etter cutoff + %d bonus commentary (score %d–%d)",
            len(graph_ranked), len(text_ranked), len(bm25_ranked),
            len(hierarchy_ranked), len(doc_meta), len(top) - len(commentary_bonus),
            len(commentary_bonus),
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
