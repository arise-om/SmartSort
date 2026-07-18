"""
test_utils.py — Unit Tests for smartsort.utils
================================================

Tests the three pure utility functions in isolation.
All tests use only built-ins and pytest — no mocking framework needed
because the functions are side-effect free.

Run with:
    pytest tests/test_utils.py -v
"""

from __future__ import annotations

from pathlib import Path

import pytest

from smartsort.config import Category
from smartsort.utils import get_category, resolve_destination

# ---------------------------------------------------------------------------
# get_category() tests
# ---------------------------------------------------------------------------


class TestGetCategory:
    """Tests for the get_category() file categorization function."""

    # ── Happy path ──────────────────────────────────────────────────────────

    def test_jpg_returns_images(self) -> None:
        assert get_category(Path("photo.jpg")) == Category.IMAGES

    def test_png_returns_images(self) -> None:
        assert get_category(Path("screenshot.png")) == Category.IMAGES

    def test_pdf_returns_pdf(self) -> None:
        assert get_category(Path("report.pdf")) == Category.PDF

    def test_mp3_returns_music(self) -> None:
        assert get_category(Path("song.mp3")) == Category.MUSIC

    def test_mp4_returns_videos(self) -> None:
        assert get_category(Path("movie.mp4")) == Category.VIDEOS

    def test_docx_returns_word(self) -> None:
        assert get_category(Path("resume.docx")) == Category.WORD

    def test_xlsx_returns_spreadsheets(self) -> None:
        assert get_category(Path("budget.xlsx")) == Category.SPREADSHEETS

    def test_zip_returns_archives(self) -> None:
        assert get_category(Path("backup.zip")) == Category.ARCHIVES

    def test_py_returns_code(self) -> None:
        assert get_category(Path("script.py")) == Category.CODE

    def test_epub_returns_ebooks(self) -> None:
        assert get_category(Path("book.epub")) == Category.EBOOKS

    def test_psd_returns_design(self) -> None:
        assert get_category(Path("poster.psd")) == Category.DESIGN

    def test_ttf_returns_fonts(self) -> None:
        assert get_category(Path("font.ttf")) == Category.FONTS

    # ── Case insensitivity ──────────────────────────────────────────────────

    def test_uppercase_extension_is_normalized(self) -> None:
        assert get_category(Path("REPORT.PDF")) == Category.PDF

    def test_mixed_case_extension_is_normalized(self) -> None:
        assert get_category(Path("Photo.JpG")) == Category.IMAGES

    # ── Fallback ────────────────────────────────────────────────────────────

    def test_unknown_extension_returns_other(self) -> None:
        assert get_category(Path("mystery.xyz123")) == Category.OTHER

    def test_no_extension_returns_other(self) -> None:
        assert get_category(Path("Makefile")) == Category.OTHER

    def test_hidden_dotfile_returns_other(self) -> None:
        # .gitignore has no extension after the dot — treated as no extension
        assert get_category(Path(".gitignore")) == Category.OTHER

    # ── Return type ─────────────────────────────────────────────────────────

    def test_returns_category_enum_member(self) -> None:
        result = get_category(Path("photo.jpg"))
        assert isinstance(result, Category)

    def test_category_value_is_usable_as_string(self) -> None:
        """StrEnum members must be usable as plain strings."""
        result = get_category(Path("photo.jpg"))
        assert f"{result}/" == "Images/"


# ---------------------------------------------------------------------------
# resolve_destination() tests
# ---------------------------------------------------------------------------


class TestResolveDestination:
    """Tests for the resolve_destination() collision-avoidance function."""

    def test_returns_original_when_no_conflict(self, tmp_path: Path) -> None:
        result = resolve_destination(tmp_path, "file.txt")
        assert result == tmp_path / "file.txt"

    def test_appends_1_on_first_conflict(self, tmp_path: Path) -> None:
        (tmp_path / "file.txt").touch()
        result = resolve_destination(tmp_path, "file.txt")
        assert result == tmp_path / "file_1.txt"

    def test_appends_2_on_second_conflict(self, tmp_path: Path) -> None:
        (tmp_path / "file.txt").touch()
        (tmp_path / "file_1.txt").touch()
        result = resolve_destination(tmp_path, "file.txt")
        assert result == tmp_path / "file_2.txt"

    def test_preserves_extension(self, tmp_path: Path) -> None:
        (tmp_path / "report.pdf").touch()
        result = resolve_destination(tmp_path, "report.pdf")
        assert result.suffix == ".pdf"
        assert result.name == "report_1.pdf"

    def test_handles_file_with_no_extension(self, tmp_path: Path) -> None:
        (tmp_path / "Makefile").touch()
        result = resolve_destination(tmp_path, "Makefile")
        assert result == tmp_path / "Makefile_1"

    def test_result_does_not_exist(self, tmp_path: Path) -> None:
        """The returned path must not point to an existing file."""
        result = resolve_destination(tmp_path, "new_file.txt")
        assert not result.exists()
