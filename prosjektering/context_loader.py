"""
Context loader for Lag 3 (AI requirement resolution).

Given a list of TEK17 section IDs, loads the relevant context material
for downstream LLM prompting:

    - Lovtekst (from data/lovdata_cache/tek17_sections.json)
    - Veiledning markdown (from data/veiledning/Tek-17/)
    - Tabeller (extracted from veiledning)

The loader handles two layouts used by the DiBK veiledning dataset:

    1. A single file:     tek17-12-5.md
    2. A split directory: tek17-11-8/{intro,ledd1,a,b,c,...}.md

For directory layouts, files are ordered so that:

    - intro
    - ledd-files (ledd1, ledd2, ledd1-a, ledd2-b, ...)
    - bokstav-files (a, b, c, ...)

and files that contain tables or the "Preaksepterte ytelser" heading
are bubbled to the front. This ensures that when the downstream prompt
has a limited token budget, the most authoritative content is included
first.

This module has ZERO runtime dependency on the Anthropic SDK — it is
pure file I/O so that `TEK17Engine.evaluate()` can run offline without
--with-requirements.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Iterable

_ROOT = Path(__file__).resolve().parent.parent
_LOVDATA_PATH = _ROOT / "data" / "lovdata_cache" / "tek17_sections.json"
_VEILEDNING_DIR = _ROOT / "data" / "veiledning" / "Tek-17"

# Markers that indicate "Preaksepterte ytelser" or table content —
# used to prioritise files within a split directory.
_PRIORITY_MARKERS = (
    "preaksepterte ytelser",
    "tabell",
    "| ",  # markdown table pipe
)


@dataclass
class SectionContext:
    """Loaded context for a single TEK17 section."""

    section_id: str
    title: str = ""
    lovtekst: str = ""
    veiledning: str = ""
    tabeller: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)

    def is_empty(self) -> bool:
        return not (self.lovtekst or self.veiledning or self.tabeller)


class ContextLoader:
    """Loads lovtekst + veiledning context for a set of TEK17 sections."""

    def __init__(
        self,
        lovdata_path: Path | str | None = None,
        veiledning_dir: Path | str | None = None,
    ) -> None:
        self._lovdata_path = Path(lovdata_path) if lovdata_path else _LOVDATA_PATH
        self._veiledning_dir = (
            Path(veiledning_dir) if veiledning_dir else _VEILEDNING_DIR
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def load_sections(
        self, section_ids: Iterable[str]
    ) -> dict[str, SectionContext]:
        """Load lovtekst + veiledning for every section ID.

        Parameters
        ----------
        section_ids : iterable of str
            Section identifiers in the form ``"11-8"`` or ``"§11-8"`` —
            the leading ``§`` is stripped automatically.

        Returns
        -------
        dict[str, SectionContext]
            Mapping from the normalised section ID to its context.
        """
        lovtekst_index = self._load_lovtekst_index()
        result: dict[str, SectionContext] = {}

        for raw_id in section_ids:
            sec_id = self._normalise_section_id(raw_id)
            if sec_id in result:
                continue
            ctx = SectionContext(section_id=sec_id)

            lovdata = lovtekst_index.get(sec_id)
            if lovdata:
                ctx.title = lovdata.get("title", "")
                ctx.lovtekst = lovdata.get("full_text") or "\n".join(
                    lovdata.get("paragraphs", [])
                )

            veiledning_text, tabeller, sources = self._load_veiledning(sec_id)
            ctx.veiledning = veiledning_text
            ctx.tabeller = tabeller
            ctx.sources = sources

            result[sec_id] = ctx

        return result

    def section_paths(self, section_id: str) -> list[Path]:
        """Return all veiledning paths for a section (file and/or dir contents)."""
        sec_id = self._normalise_section_id(section_id)
        return self._collect_veiledning_paths(sec_id)

    # ------------------------------------------------------------------
    # Lovtekst
    # ------------------------------------------------------------------

    @lru_cache(maxsize=1)
    def _load_lovtekst_index(self) -> dict[str, dict]:
        if not self._lovdata_path.exists():
            return {}
        with open(self._lovdata_path, encoding="utf-8") as f:
            data = json.load(f)
        sections = data.get("sections", [])
        return {s["number"]: s for s in sections if "number" in s}

    # ------------------------------------------------------------------
    # Veiledning
    # ------------------------------------------------------------------

    def _load_veiledning(
        self, section_id: str
    ) -> tuple[str, list[str], list[str]]:
        """Read all veiledning files for a section and extract tables."""
        paths = self._collect_veiledning_paths(section_id)
        if not paths:
            return "", [], []

        ordered = self._prioritise(paths)
        chunks: list[str] = []
        tabeller: list[str] = []
        sources: list[str] = []

        for path in ordered:
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if not text.strip():
                continue
            rel = str(path.relative_to(self._veiledning_dir))
            sources.append(rel)
            body = _strip_yaml_frontmatter(text)
            chunks.append(f"# {rel}\n{body}".rstrip())
            tabeller.extend(_extract_tables(body))

        return "\n\n".join(chunks), tabeller, sources

    def _collect_veiledning_paths(self, section_id: str) -> list[Path]:
        """Find all markdown files associated with a section."""
        stem = f"tek17-{section_id}"

        single_file = self._veiledning_dir / f"{stem}.md"
        dir_path = self._veiledning_dir / stem

        paths: list[Path] = []
        if single_file.is_file():
            paths.append(single_file)
        if dir_path.is_dir():
            for child in sorted(dir_path.iterdir()):
                if child.suffix == ".md" and child.is_file():
                    paths.append(child)
        return paths

    def _prioritise(self, paths: list[Path]) -> list[Path]:
        """Sort files so that tables / preaksepterte-ytelser come first.

        Secondary ordering (within each priority bucket):

            0. intro
            1. leddN / leddN-b files (numeric sort)
            2. single letter files (a, b, c, ...)
            3. everything else
        """

        def rank(path: Path) -> tuple[int, int, int, str]:
            name = path.stem
            try:
                content = path.read_text(encoding="utf-8").lower()
            except (OSError, UnicodeDecodeError):
                content = ""
            prio = 0 if any(m in content for m in _PRIORITY_MARKERS) else 1

            if name == "intro":
                sub_bucket, sub_idx = 0, 0
            elif name.startswith("ledd"):
                sub_bucket, sub_idx = 1, _ledd_sort_key(name)
            elif len(name) == 1 and name.isalpha():
                sub_bucket, sub_idx = 2, ord(name)
            else:
                sub_bucket, sub_idx = 3, 0

            return (prio, sub_bucket, sub_idx, name)

        return sorted(paths, key=rank)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _normalise_section_id(section_id: str) -> str:
        sid = section_id.strip()
        sid = sid.lstrip("§").strip()
        if sid.lower().startswith("tek17-"):
            sid = sid[len("tek17-"):]
        if sid.lower().startswith("tek17"):
            sid = sid[len("tek17"):].lstrip(" -§")
        return sid


# ----------------------------------------------------------------------
# Module-level helpers
# ----------------------------------------------------------------------

_LEDD_RE = re.compile(r"ledd(\d+)(?:-([a-z]))?")


def _ledd_sort_key(stem: str) -> int:
    """Sort key for files like ledd1, ledd2, ledd1-a, ledd2-b."""
    m = _LEDD_RE.match(stem)
    if not m:
        return 9999
    n = int(m.group(1))
    letter = m.group(2)
    return n * 100 + (ord(letter) - ord("a") + 1 if letter else 0)


def _strip_yaml_frontmatter(text: str) -> str:
    """Strip leading '---\\n...\\n---' YAML frontmatter block, if present."""
    if not text.startswith("---"):
        return text
    end = text.find("\n---", 3)
    if end == -1:
        return text
    return text[end + 4:].lstrip("\n")


_TABLE_LINE_RE = re.compile(r"^\s*\|.*\|\s*$")


def _extract_tables(text: str) -> list[str]:
    """Extract markdown pipe tables from text. One contiguous block per entry."""
    tables: list[str] = []
    current: list[str] = []
    for line in text.splitlines():
        if _TABLE_LINE_RE.match(line):
            current.append(line)
        else:
            if len(current) >= 2:
                tables.append("\n".join(current))
            current = []
    if len(current) >= 2:
        tables.append("\n".join(current))
    return tables
