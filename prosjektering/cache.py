"""
Runtime cache for Lag 3 requirement resolution.

Identical (kapittel × parametersett) combinations always produce the
same requirement set. This cache memoises those LLM results to local
JSON so that repeated evaluations do not trigger new API calls.

Storage layout::

    ~/.byggsok/cache/requirements/<hash>.json

Each cache entry is a JSON object::

    {
      "key_hash": "…",
      "chapter": 11,
      "params": {"brannklasse": 2, "risikoklasse": 4, …},
      "created_at": 1712710000.0,
      "ttl_seconds": null,                      // null = never expires
      "requirements": [Requirement.as_dict(), …]
    }

TTL defaults to ``None`` (no expiry). Invalidation is manual — either
bump the YAML files that drive the prompt (which changes the key) or
call ``RequirementCache.clear()`` explicitly.

Pure stdlib. No runtime dependency on the Anthropic SDK.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from prosjektering.parser import Requirement


# ---------------------------------------------------------------------
# Key derivation
# ---------------------------------------------------------------------

# Parameters that actually influence Lag 3 output. Other project fields
# (e.g. "bra" exact value) rarely change the requirement set, but we
# keep a permissive allow-list so callers can opt in parameters per
# kapittel if needed.
_DEFAULT_RELEVANT_PARAMS: tuple[str, ...] = (
    "brukskategori",
    "brannklasse",
    "risikoklasse",
    "konsekvensklasse",
    "etasjer",
    "er_boligblokk",
    "krav_om_heis",
    "er_fritidsbolig",
    "er_frittstaende",
    "offentlig_tilgjengelig",
    "har_boenhet",
    "energikategori",
    "prosjekt_kontekst",
    "har_sprinkler",
)


def make_cache_key(
    chapter: int,
    params: dict[str, Any],
    relevant_params: Iterable[str] | None = None,
) -> str:
    """Derive a stable cache key from (chapter, relevant params)."""
    keys = tuple(relevant_params) if relevant_params else _DEFAULT_RELEVANT_PARAMS
    payload = {k: params.get(k) for k in keys}
    serialised = json.dumps(
        {"chapter": chapter, "params": payload},
        sort_keys=True,
        ensure_ascii=False,
        default=str,
    )
    return hashlib.sha256(serialised.encode("utf-8")).hexdigest()[:16]


# ---------------------------------------------------------------------
# Cache entry
# ---------------------------------------------------------------------


@dataclass
class CacheEntry:
    key_hash: str
    chapter: int
    params: dict[str, Any]
    created_at: float
    ttl_seconds: float | None
    requirements: list[Requirement]

    def is_expired(self, now: float | None = None) -> bool:
        if self.ttl_seconds is None:
            return False
        ref = now if now is not None else time.time()
        return (ref - self.created_at) > self.ttl_seconds

    def to_json(self) -> dict[str, Any]:
        return {
            "key_hash": self.key_hash,
            "chapter": self.chapter,
            "params": self.params,
            "created_at": self.created_at,
            "ttl_seconds": self.ttl_seconds,
            "requirements": [r.as_dict() for r in self.requirements],
        }


# ---------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------


def _default_cache_dir() -> Path:
    override = os.environ.get("BYGGSOK_CACHE_DIR")
    if override:
        return Path(override).expanduser() / "requirements"
    return Path.home() / ".byggsok" / "cache" / "requirements"


class RequirementCache:
    """Local JSON-file cache for Lag 3 requirement results."""

    def __init__(
        self,
        cache_dir: Path | str | None = None,
        default_ttl_seconds: float | None = None,
    ) -> None:
        self._cache_dir = (
            Path(cache_dir).expanduser() if cache_dir else _default_cache_dir()
        )
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        self._default_ttl = default_ttl_seconds

    # -- Core ----------------------------------------------------------

    def get(
        self,
        chapter: int,
        params: dict[str, Any],
        relevant_params: Iterable[str] | None = None,
    ) -> list[Requirement] | None:
        key = make_cache_key(chapter, params, relevant_params)
        path = self._path_for(key)
        if not path.exists():
            return None
        try:
            entry = self._read(path)
        except (OSError, json.JSONDecodeError):
            return None
        if entry.is_expired():
            self._safe_unlink(path)
            return None
        return entry.requirements

    def set(
        self,
        chapter: int,
        params: dict[str, Any],
        requirements: list[Requirement],
        relevant_params: Iterable[str] | None = None,
        ttl_seconds: float | None = None,
    ) -> str:
        key = make_cache_key(chapter, params, relevant_params)
        keys = tuple(relevant_params) if relevant_params else _DEFAULT_RELEVANT_PARAMS
        relevant_snapshot = {k: params.get(k) for k in keys}

        entry = CacheEntry(
            key_hash=key,
            chapter=chapter,
            params=relevant_snapshot,
            created_at=time.time(),
            ttl_seconds=ttl_seconds if ttl_seconds is not None else self._default_ttl,
            requirements=list(requirements),
        )
        path = self._path_for(key)
        tmp = path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(entry.to_json(), f, ensure_ascii=False, indent=2)
        tmp.replace(path)
        return key

    # -- Maintenance --------------------------------------------------

    def clear(self) -> int:
        """Delete every cache entry. Returns count removed."""
        count = 0
        for path in self._cache_dir.glob("*.json"):
            self._safe_unlink(path)
            count += 1
        return count

    def invalidate(
        self,
        chapter: int,
        params: dict[str, Any],
        relevant_params: Iterable[str] | None = None,
    ) -> bool:
        key = make_cache_key(chapter, params, relevant_params)
        path = self._path_for(key)
        if not path.exists():
            return False
        self._safe_unlink(path)
        return True

    def size(self) -> int:
        return sum(1 for _ in self._cache_dir.glob("*.json"))

    @property
    def cache_dir(self) -> Path:
        return self._cache_dir

    # -- Internal -----------------------------------------------------

    def _path_for(self, key_hash: str) -> Path:
        return self._cache_dir / f"{key_hash}.json"

    def _read(self, path: Path) -> CacheEntry:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        reqs = [Requirement(**r) for r in data.get("requirements", [])]
        return CacheEntry(
            key_hash=data["key_hash"],
            chapter=data["chapter"],
            params=data.get("params", {}),
            created_at=data["created_at"],
            ttl_seconds=data.get("ttl_seconds"),
            requirements=reqs,
        )

    @staticmethod
    def _safe_unlink(path: Path) -> None:
        try:
            path.unlink()
        except FileNotFoundError:
            pass
