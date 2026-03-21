#!/usr/bin/env python3
"""Tests for lovkommentar integration in read_section_texts().

Validates:
1. Index mapping — correct files mapped to correct sections
2. Content accuracy — commentary matches the requested section
3. Negative cases — no commentary for SAK10, TEK17, or byggesaksdel §§
4. Integration with classification — commentary follows law text
"""

import pytest

from byggsok.classifier import (
    _load_commentary_index,
    _load_commentary_text,
    read_section_texts,
)


# ---------------------------------------------------------------------------
# 1. Index mapping
# ---------------------------------------------------------------------------

class TestCommentaryIndex:
    """Test that _index.yaml is correctly parsed into section→filepath mapping."""

    def test_index_loads_nonempty(self):
        idx = _load_commentary_index()
        assert len(idx) > 0, "Commentary index should not be empty"

    def test_index_covers_known_plandel_sections(self):
        """Key plandel sections should be in the index."""
        idx = _load_commentary_index()
        expected = ["1-1", "1-8", "5-1", "11-5", "12-1", "12-7", "19-2"]
        for sec in expected:
            assert sec in idx, f"§ {sec} should be in commentary index"

    def test_index_excludes_byggesaksdel(self):
        """Byggesaksdel sections (kap 20+) should NOT be in the index."""
        idx = _load_commentary_index()
        byggesaksdel = [s for s in idx if int(s.split("-")[0]) >= 20]
        assert byggesaksdel == [], (
            f"Byggesaksdel sections should not be in plandel commentary: {byggesaksdel}"
        )

    def test_index_paths_point_to_existing_files(self):
        """All mapped files should actually exist on disk."""
        from pathlib import Path

        data_dir = Path(__file__).resolve().parent.parent / "data" / "lovkommentar"
        idx = _load_commentary_index()
        missing = [
            f"{sec} → {path}"
            for sec, path in idx.items()
            if not (data_dir / path).exists()
        ]
        assert missing == [], f"Missing commentary files: {missing}"

    def test_index_section_count(self):
        """Should have ~93 sections (all split plandel §§)."""
        idx = _load_commentary_index()
        assert 85 <= len(idx) <= 110, f"Expected ~93 sections, got {len(idx)}"


# ---------------------------------------------------------------------------
# 2. Content accuracy — commentary matches requested section
# ---------------------------------------------------------------------------

class TestCommentaryContent:
    """Test that loaded commentary text is relevant to the requested section."""

    def test_strandsone_commentary_mentions_100m(self):
        """§ 1-8 (strandsone) commentary should discuss the 100m belt."""
        text = _load_commentary_text("pbl", "1-8")
        assert text, "§ 1-8 should have commentary"
        assert "100" in text, "§ 1-8 commentary should mention 100-meter belt"
        assert "strandsone" in text.lower() or "sjø" in text.lower(), (
            "§ 1-8 commentary should discuss sea/shore"
        )

    def test_dispensasjon_commentary_mentions_vilkaar(self):
        """§ 19-2 (dispensasjon) commentary should discuss conditions."""
        text = _load_commentary_text("pbl", "19-2")
        assert text, "§ 19-2 should have commentary"
        assert "dispensasjon" in text.lower(), (
            "§ 19-2 commentary should discuss dispensation"
        )

    def test_reguleringsplan_commentary(self):
        """§ 12-1 (reguleringsplan) commentary should discuss regulation plans."""
        text = _load_commentary_text("pbl", "12-1")
        assert text, "§ 12-1 should have commentary"
        assert "reguleringsplan" in text.lower(), (
            "§ 12-1 commentary should discuss reguleringsplan"
        )

    def test_kommuneplan_arealdel_commentary(self):
        """§ 11-5 (kommuneplanens arealdel) should discuss arealdel."""
        text = _load_commentary_text("pbl", "11-5")
        assert text, "§ 11-5 should have commentary"
        assert "arealdel" in text.lower(), (
            "§ 11-5 commentary should discuss arealdel"
        )

    def test_commentary_not_empty_string(self):
        """All indexed sections should return non-empty commentary."""
        idx = _load_commentary_index()
        empty = [sec for sec in idx if not _load_commentary_text("pbl", sec)]
        assert empty == [], f"Sections with empty commentary: {empty}"

    def test_commentary_strips_repeated_header(self):
        """Commentary should not start with '## Til § ...' header."""
        text = _load_commentary_text("pbl", "19-2")
        assert not text.startswith("## Til §"), (
            "Commentary should have '## Til §' header stripped"
        )


# ---------------------------------------------------------------------------
# 3. Negative cases — no commentary where it shouldn't be
# ---------------------------------------------------------------------------

class TestCommentaryNegative:
    """Ensure commentary is not returned for non-PBL or byggesaksdel sections."""

    def test_sak10_returns_empty(self):
        text = _load_commentary_text("sak10", "4-1")
        assert text == "", "SAK10 sections should not have lovkommentar"

    def test_tek17_returns_empty(self):
        text = _load_commentary_text("tek17", "12-1")
        assert text == "", "TEK17 sections should not have lovkommentar"

    def test_pbl_byggesaksdel_returns_empty(self):
        """PBL byggesaksdel (kap 20+) should not have plandel commentary."""
        for sec in ["20-1", "21-4", "29-4", "31-2", "32-1"]:
            text = _load_commentary_text("pbl", sec)
            assert text == "", f"PBL § {sec} (byggesaksdel) should not have commentary"

    def test_nonexistent_section_returns_empty(self):
        text = _load_commentary_text("pbl", "99-99")
        assert text == "", "Non-existent section should return empty string"

    def test_empty_law_id_returns_empty(self):
        text = _load_commentary_text("", "1-1")
        assert text == "", "Empty law_id should return empty string"


# ---------------------------------------------------------------------------
# 4. Integration — commentary in read_section_texts()
# ---------------------------------------------------------------------------

class TestReadSectionTextsWithCommentary:
    """Test that include_commentary works correctly in the full pipeline."""

    def test_commentary_appears_after_law_text(self):
        """Commentary should follow the law text, not replace it."""
        result = read_section_texts(
            ["lov:pbl§19-2"],
            include_commentary=True,
            max_chars=50000,
        )
        law_pos = result.find("§ 19-2")
        comment_pos = result.find("— KDD lovkommentar til § 19-2 —")
        assert law_pos >= 0, "Law text should be present"
        assert comment_pos >= 0, "Commentary marker should be present"
        assert comment_pos > law_pos, (
            "Commentary should appear AFTER law text"
        )

    def test_commentary_disabled_by_default(self):
        """Without include_commentary=True, no commentary should appear."""
        result = read_section_texts(
            ["lov:pbl§19-2"],
            max_chars=50000,
        )
        assert "— KDD lovkommentar" not in result, (
            "Commentary should not appear when include_commentary is not set"
        )

    def test_multiple_sections_each_get_commentary(self):
        """Each PBL plandel section should get its own commentary."""
        result = read_section_texts(
            ["lov:pbl§1-8", "lov:pbl§19-2"],
            include_commentary=True,
            max_chars=100000,
        )
        assert "— KDD lovkommentar til § 1-8 —" in result
        assert "— KDD lovkommentar til § 19-2 —" in result

    def test_mixed_sections_only_pbl_gets_commentary(self):
        """SAK10 sections in the same call should not get commentary."""
        result = read_section_texts(
            ["lov:pbl§19-2", "lov:sak10§4-1"],
            include_commentary=True,
            max_chars=100000,
        )
        assert "— KDD lovkommentar til § 19-2 —" in result
        # SAK10 should have no commentary marker
        assert "— KDD lovkommentar til § 4-1 —" not in result

    def test_commentary_and_guidance_coexist(self):
        """Commentary (PBL) and guidance (SAK10) should work together."""
        result = read_section_texts(
            ["lov:pbl§19-2", "lov:sak10§4-1"],
            include_commentary=True,
            include_guidance=True,
            guidance_max_chars=3000,
            max_chars=100000,
        )
        assert "— KDD lovkommentar til § 19-2 —" in result
        # SAK10 may or may not have guidance depending on data availability

    def test_commentary_respects_max_chars(self):
        """Commentary should be truncated when hitting char budget."""
        # Use a very small budget that fits law text but not commentary
        result_small = read_section_texts(
            ["lov:pbl§19-2"],
            include_commentary=True,
            max_chars=2000,
        )
        result_large = read_section_texts(
            ["lov:pbl§19-2"],
            include_commentary=True,
            max_chars=100000,
        )
        # Small result should be shorter (may have truncated or omitted commentary)
        assert len(result_small) <= 2100  # some slack for truncation
        assert len(result_large) > len(result_small)

    def test_byggesaksdel_section_no_commentary_in_output(self):
        """PBL § 29-4 (byggesaksdel) should not produce commentary."""
        result = read_section_texts(
            ["lov:pbl§29-4"],
            include_commentary=True,
            max_chars=50000,
        )
        assert "— KDD lovkommentar" not in result

    def test_commentary_content_is_section_specific(self):
        """§ 1-8 commentary should discuss strandsone, not dispensasjon."""
        result = read_section_texts(
            ["lov:pbl§1-8"],
            include_commentary=True,
            max_chars=50000,
        )
        comment_start = result.find("— KDD lovkommentar til § 1-8 —")
        comment_text = result[comment_start:]
        # Should mention shore/100m (strandsone topic)
        assert "100" in comment_text or "sjø" in comment_text.lower(), (
            "§ 1-8 commentary should be about strandsone, not something else"
        )
