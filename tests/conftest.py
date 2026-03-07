"""Shared pytest fixtures for Byggsok tests."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from byggsok.hypergraph_query import HypergraphQuery


@pytest.fixture(scope="session")
def hg() -> HypergraphQuery:
    """Shared HypergraphQuery instance (loaded once per test session)."""
    return HypergraphQuery()
