"""
test_organizer.py — Integration Tests for smartsort.organizer
==============================================================

Tests the Organizer class end-to-end using pytest's tmp_path fixture,
which provides a fresh temporary directory per test — no cleanup needed.

Run with:
    pytest tests/test_organizer.py -v
"""

from __future__ import annotations

from pathlib import Path

import pytest

from smartsort.organizer import Organizer, OrganizeResult

# ---------------------------------------------------------------------------
# OrganizeResult property tests
# ---------------------------------------------------------------------------


class TestOrganizeResult:
    """Tests for the OrganizeResult dataclass computed properties."""

    def test_total_moved_empty(self) -> None:
        result = OrganizeResult()
        assert result.total_moved == 0

    def test_total_moved_counts_all_categories(self) -> None:
        from smartsort.config import Category

        result = OrganizeResult(
            moved={
                Category.IMAGES: ["a.jpg", "b.png"],
                Category.PDF: ["c.pdf"],
            }
        )
        assert result.total_moved == 3

    def test_total_errors_empty(self) -> None:
        assert OrganizeResult().total_errors == 0

    def test_total_skipped_empty(self) -> None:
        assert OrganizeResult().total_skipped == 0


# ---------------------------------------------------------------------------
# Organizer.run() — validation tests
# ---------------------------------------------------------------------------


class TestOrganizerValidation:
    """Tests that Organizer raises correct exceptions for bad inputs."""

    def test_raises_file_not_found_for_missing_dir(self, tmp_path: Path) -> None:
        bad_path = tmp_path / "nonexistent"
        with pytest.raises(FileNotFoundError, match="not found"):
            Organizer(source_dir=bad_path).run()

    def test_raises_not_a_directory_for_file(self, tmp_path: Path) -> None:
        file_path = tmp_path / "a_file.txt"
        file_path.touch()
        with pytest.raises(NotADirectoryError):
            Organizer(source_dir=file_path).run()


# ---------------------------------------------------------------------------
# Organizer.run() — happy path tests
# ---------------------------------------------------------------------------


class TestOrganizerRun:
    """End-to-end tests for the Organizer pipeline using tmp_path."""

    def test_empty_directory_returns_zero_moved(self, tmp_path: Path) -> None:
        result = Organizer(source_dir=tmp_path).run()
        assert result.total_moved == 0
        assert result.total_errors == 0

    def test_single_image_is_moved_to_images_folder(self, tmp_path: Path) -> None:
        (tmp_path / "photo.jpg").touch()
        result = Organizer(source_dir=tmp_path).run()

        assert result.total_moved == 1
        assert result.total_errors == 0
        assert (tmp_path / "Images" / "photo.jpg").exists()
        assert not (tmp_path / "photo.jpg").exists()

    def test_single_pdf_is_moved_to_pdf_folder(self, tmp_path: Path) -> None:
        (tmp_path / "report.pdf").touch()
        result = Organizer(source_dir=tmp_path).run()

        assert (tmp_path / "PDF" / "report.pdf").exists()

    def test_multiple_categories_are_organized_independently(
        self, tmp_path: Path
    ) -> None:
        files = ["photo.jpg", "report.pdf", "song.mp3", "movie.mp4"]
        for name in files:
            (tmp_path / name).touch()

        result = Organizer(source_dir=tmp_path).run()

        assert result.total_moved == 4
        assert result.total_errors == 0
        assert (tmp_path / "Images" / "photo.jpg").exists()
        assert (tmp_path / "PDF" / "report.pdf").exists()
        assert (tmp_path / "Music" / "song.mp3").exists()
        assert (tmp_path / "Videos" / "movie.mp4").exists()

    def test_unknown_extension_goes_to_other_folder(self, tmp_path: Path) -> None:
        (tmp_path / "mystery.xyz123").touch()
        result = Organizer(source_dir=tmp_path).run()

        assert result.total_moved == 1
        assert (tmp_path / "Other" / "mystery.xyz123").exists()

    def test_hidden_files_are_skipped(self, tmp_path: Path) -> None:
        (tmp_path / ".DS_Store").touch()
        (tmp_path / ".hidden_config").touch()
        result = Organizer(source_dir=tmp_path).run()

        assert result.total_moved == 0

    def test_sub_directories_are_not_moved(self, tmp_path: Path) -> None:
        (tmp_path / "some_folder").mkdir()
        result = Organizer(source_dir=tmp_path).run()

        assert result.total_moved == 0

    def test_category_folder_is_created_automatically(
        self, tmp_path: Path
    ) -> None:
        (tmp_path / "photo.jpg").touch()
        Organizer(source_dir=tmp_path).run()

        assert (tmp_path / "Images").is_dir()

    # ── Duplicate handling ──────────────────────────────────────────────────

    def test_duplicate_filename_gets_numeric_suffix(self, tmp_path: Path) -> None:
        """If the destination file already exists, append _1."""
        (tmp_path / "Images").mkdir()
        (tmp_path / "Images" / "photo.jpg").touch()
        (tmp_path / "photo.jpg").write_bytes(b"new content")

        result = Organizer(source_dir=tmp_path).run()

        assert result.total_moved == 1
        assert (tmp_path / "Images" / "photo_1.jpg").exists()
        # Original in destination must be untouched
        assert (tmp_path / "Images" / "photo.jpg").exists()

    def test_multiple_duplicates_increment_correctly(
        self, tmp_path: Path
    ) -> None:
        (tmp_path / "Images").mkdir()
        (tmp_path / "Images" / "photo.jpg").touch()
        (tmp_path / "Images" / "photo_1.jpg").touch()

        (tmp_path / "photo.jpg").write_bytes(b"third copy")
        result = Organizer(source_dir=tmp_path).run()

        assert (tmp_path / "Images" / "photo_2.jpg").exists()

    # ── Result structure ────────────────────────────────────────────────────

    def test_result_moved_key_is_category_enum(self, tmp_path: Path) -> None:
        from smartsort.config import Category

        (tmp_path / "photo.jpg").touch()
        result = Organizer(source_dir=tmp_path).run()

        keys = list(result.moved.keys())
        assert len(keys) == 1
        assert isinstance(keys[0], Category)
        assert keys[0] == Category.IMAGES

    def test_result_source_dir_is_set(self, tmp_path: Path) -> None:
        result = Organizer(source_dir=tmp_path).run()
        assert result.source_dir == tmp_path
