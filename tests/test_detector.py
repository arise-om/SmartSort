"""
test_detector.py — Unit Tests for smartsort.detector
======================================================

Tests the DownloadsDetector class and the custom exception hierarchy
in full isolation from the real filesystem.

Testing strategy:
    - DownloadsDetector accepts an injectable `home_dir` parameter, so
      we never need to patch Path.home() globally. tmp_path provides a
      fresh temp directory for every test.
    - os.access() is patched where permission failures need to be simulated,
      since we cannot reliably revoke directory permissions in a test runner.
    - platform.system() is patched to test Linux-specific XDG behavior
      without needing to run on Linux.
    - All tests are hermetically isolated — no shared state, no cleanup needed.

Run with:
    pytest tests/test_detector.py -v
"""

from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from smartsort.detector import DownloadsDetector
from smartsort.exceptions import (
    DownloadsFolderError,
    DownloadsFolderNotDirectoryError,
    DownloadsFolderNotFoundError,
    DownloadsFolderPermissionError,
    InvalidHomeDirectoryError,
    SmartSortError,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_downloads(home: Path) -> Path:
    """Create a ~/Downloads directory inside a given home and return its path."""
    downloads = home / "Downloads"
    downloads.mkdir()
    return downloads


# ---------------------------------------------------------------------------
# Exception Hierarchy Tests
# ---------------------------------------------------------------------------


class TestExceptionHierarchy:
    """Verify the inheritance chain is correct so callers can use broad catches."""

    def test_smartsort_error_is_base_exception(self) -> None:
        assert issubclass(DownloadsFolderError, SmartSortError)

    def test_not_found_inherits_from_downloads_folder_error(self) -> None:
        assert issubclass(DownloadsFolderNotFoundError, DownloadsFolderError)

    def test_not_directory_inherits_from_downloads_folder_error(self) -> None:
        assert issubclass(DownloadsFolderNotDirectoryError, DownloadsFolderError)

    def test_permission_inherits_from_downloads_folder_error(self) -> None:
        assert issubclass(DownloadsFolderPermissionError, DownloadsFolderError)

    def test_invalid_home_inherits_from_downloads_folder_error(self) -> None:
        assert issubclass(InvalidHomeDirectoryError, DownloadsFolderError)

    def test_all_catchable_as_smartsort_error(self) -> None:
        exceptions = [
            DownloadsFolderNotFoundError(searched_paths=[Path("/tmp/Downloads")]),
            DownloadsFolderNotDirectoryError(path=Path("/tmp/Downloads")),
            DownloadsFolderPermissionError(path=Path("/tmp/Downloads")),
            InvalidHomeDirectoryError(home_dir=Path("/nonexistent")),
        ]
        for exc in exceptions:
            assert isinstance(exc, SmartSortError)


class TestExceptionMessages:
    """Verify that exception messages are informative and contain the relevant paths."""

    def test_not_found_message_contains_searched_paths(self) -> None:
        path = Path("/home/user/Downloads")
        exc = DownloadsFolderNotFoundError(searched_paths=[path])
        assert str(path) in str(exc)

    def test_not_found_stores_searched_paths_attribute(self) -> None:
        paths = [Path("/a/Downloads"), Path("/b/Downloads")]
        exc = DownloadsFolderNotFoundError(searched_paths=paths)
        assert exc.searched_paths == paths

    def test_not_directory_message_contains_path(self) -> None:
        path = Path("/home/user/Downloads")
        exc = DownloadsFolderNotDirectoryError(path=path)
        assert str(path) in str(exc)

    def test_not_directory_stores_path_attribute(self) -> None:
        path = Path("/home/user/Downloads")
        exc = DownloadsFolderNotDirectoryError(path=path)
        assert exc.path == path

    def test_permission_message_contains_path(self) -> None:
        path = Path("/home/user/Downloads")
        exc = DownloadsFolderPermissionError(path=path)
        assert str(path) in str(exc)

    def test_permission_stores_path_attribute(self) -> None:
        path = Path("/home/user/Downloads")
        exc = DownloadsFolderPermissionError(path=path)
        assert exc.path == path

    def test_invalid_home_message_contains_home_path(self) -> None:
        home = Path("/nonexistent/home")
        exc = InvalidHomeDirectoryError(home_dir=home)
        assert str(home) in str(exc)

    def test_invalid_home_stores_home_dir_attribute(self) -> None:
        home = Path("/nonexistent/home")
        exc = InvalidHomeDirectoryError(home_dir=home)
        assert exc.home_dir == home


# ---------------------------------------------------------------------------
# DownloadsDetector — Home Directory Validation
# ---------------------------------------------------------------------------


class TestHomeDirectoryValidation:
    """Tests for _validate_home_dir() — the first gate in detect()."""

    def test_raises_invalid_home_when_home_does_not_exist(self, tmp_path: Path) -> None:
        bad_home = tmp_path / "nonexistent_home"
        detector = DownloadsDetector(home_dir=bad_home)
        with pytest.raises(InvalidHomeDirectoryError) as exc_info:
            detector.detect()
        assert exc_info.value.home_dir == bad_home

    def test_raises_invalid_home_when_home_is_a_file(self, tmp_path: Path) -> None:
        # Create a file where the home dir should be
        fake_home = tmp_path / "home_file"
        fake_home.touch()
        detector = DownloadsDetector(home_dir=fake_home)
        with pytest.raises(InvalidHomeDirectoryError):
            detector.detect()

    def test_error_message_mentions_home_path(self, tmp_path: Path) -> None:
        bad_home = tmp_path / "no_such_dir"
        detector = DownloadsDetector(home_dir=bad_home)
        with pytest.raises(InvalidHomeDirectoryError) as exc_info:
            detector.detect()
        assert str(bad_home) in str(exc_info.value)


# ---------------------------------------------------------------------------
# DownloadsDetector — Successful Detection
# ---------------------------------------------------------------------------


class TestDetectionSuccess:
    """Tests for the happy path — Downloads folder is found and valid."""

    def test_detects_standard_downloads_path(self, tmp_path: Path) -> None:
        downloads = _make_downloads(tmp_path)
        result = DownloadsDetector(home_dir=tmp_path).detect()
        assert result == downloads

    def test_returns_path_object(self, tmp_path: Path) -> None:
        _make_downloads(tmp_path)
        result = DownloadsDetector(home_dir=tmp_path).detect()
        assert isinstance(result, Path)

    def test_returns_absolute_path(self, tmp_path: Path) -> None:
        _make_downloads(tmp_path)
        result = DownloadsDetector(home_dir=tmp_path).detect()
        assert result.is_absolute()

    def test_detected_path_exists(self, tmp_path: Path) -> None:
        _make_downloads(tmp_path)
        result = DownloadsDetector(home_dir=tmp_path).detect()
        assert result.exists()

    def test_detected_path_is_directory(self, tmp_path: Path) -> None:
        _make_downloads(tmp_path)
        result = DownloadsDetector(home_dir=tmp_path).detect()
        assert result.is_dir()

    def test_detected_path_name_is_downloads(self, tmp_path: Path) -> None:
        _make_downloads(tmp_path)
        result = DownloadsDetector(home_dir=tmp_path).detect()
        assert result.name == "Downloads"

    def test_detector_with_default_home_succeeds_on_real_system(self) -> None:
        """Smoke test: the real Downloads folder should be detected on the CI runner."""
        real_downloads = Path.home() / "Downloads"
        if not real_downloads.is_dir():
            pytest.skip("Real Downloads folder not present in this environment.")
        result = DownloadsDetector().detect()
        assert result.is_dir()


# ---------------------------------------------------------------------------
# DownloadsDetector — Detection Failures
# ---------------------------------------------------------------------------


class TestDetectionFailures:
    """Tests for all failure modes."""

    def test_raises_not_found_when_downloads_missing(self, tmp_path: Path) -> None:
        # tmp_path is a valid home dir but has no Downloads subfolder
        with pytest.raises(DownloadsFolderNotFoundError):
            DownloadsDetector(home_dir=tmp_path).detect()

    def test_not_found_error_lists_searched_paths(self, tmp_path: Path) -> None:
        with pytest.raises(DownloadsFolderNotFoundError) as exc_info:
            DownloadsDetector(home_dir=tmp_path).detect()
        assert len(exc_info.value.searched_paths) >= 1
        assert exc_info.value.searched_paths[0] == tmp_path / "Downloads"

    def test_raises_not_directory_when_downloads_is_a_file(
        self, tmp_path: Path
    ) -> None:
        # Create a file at the expected Downloads location
        fake_downloads = tmp_path / "Downloads"
        fake_downloads.touch()

        with pytest.raises(DownloadsFolderNotDirectoryError) as exc_info:
            DownloadsDetector(home_dir=tmp_path).detect()
        assert exc_info.value.path == fake_downloads

    def test_raises_permission_error_when_directory_not_readable(
        self, tmp_path: Path
    ) -> None:
        _make_downloads(tmp_path)
        # Patch os.access to simulate permission denied
        with patch("smartsort.detector.os.access", return_value=False):
            with pytest.raises(DownloadsFolderPermissionError) as exc_info:
                DownloadsDetector(home_dir=tmp_path).detect()
        assert exc_info.value.path == tmp_path / "Downloads"

    def test_not_found_is_catchable_as_downloads_folder_error(
        self, tmp_path: Path
    ) -> None:
        with pytest.raises(DownloadsFolderError):
            DownloadsDetector(home_dir=tmp_path).detect()

    def test_not_found_is_catchable_as_smartsort_error(
        self, tmp_path: Path
    ) -> None:
        with pytest.raises(SmartSortError):
            DownloadsDetector(home_dir=tmp_path).detect()


# ---------------------------------------------------------------------------
# DownloadsDetector — XDG Fallback (Linux-specific)
# ---------------------------------------------------------------------------


class TestXdgFallback:
    """Tests for Linux XDG_DOWNLOAD_DIR fallback behavior."""

    def test_uses_xdg_path_when_standard_missing_on_linux(
        self, tmp_path: Path
    ) -> None:
        """XDG path should be used when ~/Downloads doesn't exist but XDG does."""
        # Create a non-standard downloads location
        xdg_downloads = tmp_path / "xdg_downloads"
        xdg_downloads.mkdir()

        # Write a user-dirs.dirs config pointing at it
        config_dir = tmp_path / ".config"
        config_dir.mkdir()
        (config_dir / "user-dirs.dirs").write_text(
            f'XDG_DOWNLOAD_DIR="{xdg_downloads}"\n',
            encoding="utf-8",
        )

        with patch("smartsort.detector.platform.system", return_value="Linux"):
            result = DownloadsDetector(home_dir=tmp_path).detect()

        assert result == xdg_downloads

    def test_xdg_not_tried_when_standard_path_exists(
        self, tmp_path: Path
    ) -> None:
        """Standard ~/Downloads takes priority over XDG."""
        downloads = _make_downloads(tmp_path)

        xdg_downloads = tmp_path / "xdg_downloads"
        xdg_downloads.mkdir()

        config_dir = tmp_path / ".config"
        config_dir.mkdir()
        (config_dir / "user-dirs.dirs").write_text(
            f'XDG_DOWNLOAD_DIR="{xdg_downloads}"\n',
            encoding="utf-8",
        )

        with patch("smartsort.detector.platform.system", return_value="Linux"):
            result = DownloadsDetector(home_dir=tmp_path).detect()

        assert result == downloads  # Standard path wins

    def test_xdg_not_tried_on_windows(self, tmp_path: Path) -> None:
        """On Windows, XDG fallback should never be attempted."""
        with patch("smartsort.detector.platform.system", return_value="Windows"):
            with pytest.raises(DownloadsFolderNotFoundError) as exc_info:
                DownloadsDetector(home_dir=tmp_path).detect()
        # Only one path searched (no XDG)
        assert len(exc_info.value.searched_paths) == 1

    def test_xdg_not_tried_on_macos(self, tmp_path: Path) -> None:
        """On macOS, XDG fallback should never be attempted."""
        with patch("smartsort.detector.platform.system", return_value="Darwin"):
            with pytest.raises(DownloadsFolderNotFoundError) as exc_info:
                DownloadsDetector(home_dir=tmp_path).detect()
        assert len(exc_info.value.searched_paths) == 1

    def test_xdg_missing_config_does_not_raise(self, tmp_path: Path) -> None:
        """No ~/.config/user-dirs.dirs should silently skip XDG."""
        # No .config directory — should fall through to DownloadsFolderNotFoundError
        with patch("smartsort.detector.platform.system", return_value="Linux"):
            with pytest.raises(DownloadsFolderNotFoundError):
                DownloadsDetector(home_dir=tmp_path).detect()

    def test_xdg_malformed_config_does_not_raise(self, tmp_path: Path) -> None:
        """Corrupt user-dirs.dirs should be skipped without crashing."""
        config_dir = tmp_path / ".config"
        config_dir.mkdir()
        (config_dir / "user-dirs.dirs").write_bytes(b"\xff\xfe malformed binary")

        with patch("smartsort.detector.platform.system", return_value="Linux"):
            with pytest.raises(DownloadsFolderNotFoundError):
                DownloadsDetector(home_dir=tmp_path).detect()

    def test_xdg_uses_home_dir_for_dollar_home_expansion(
        self, tmp_path: Path
    ) -> None:
        """$HOME in user-dirs.dirs should be resolved to the injected home_dir."""
        xdg_downloads = tmp_path / "MyDownloads"
        xdg_downloads.mkdir()

        config_dir = tmp_path / ".config"
        config_dir.mkdir()
        # Use $HOME variable — detector should expand it to tmp_path
        (config_dir / "user-dirs.dirs").write_text(
            'XDG_DOWNLOAD_DIR="$HOME/MyDownloads"\n',
            encoding="utf-8",
        )

        with patch("smartsort.detector.platform.system", return_value="Linux"):
            result = DownloadsDetector(home_dir=tmp_path).detect()

        assert result == xdg_downloads


# ---------------------------------------------------------------------------
# DownloadsDetector — Logging
# ---------------------------------------------------------------------------


class TestDetectionLogging:
    """Verify that the detector logs the right events at the right levels."""

    def test_logs_success_at_info_level(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        _make_downloads(tmp_path)
        import logging

        with caplog.at_level(logging.INFO, logger="SmartSort"):
            DownloadsDetector(home_dir=tmp_path).detect()

        # At least one INFO record should mention the detected path
        info_msgs = [r.message for r in caplog.records if r.levelno == logging.INFO]
        assert any("Downloads" in m for m in info_msgs)

    def test_logs_error_on_not_found(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        import logging

        with caplog.at_level(logging.ERROR, logger="SmartSort"):
            with pytest.raises(DownloadsFolderNotFoundError):
                DownloadsDetector(home_dir=tmp_path).detect()

        error_msgs = [r.message for r in caplog.records if r.levelno == logging.ERROR]
        assert len(error_msgs) >= 1

    def test_logs_error_on_invalid_home(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        import logging

        bad_home = tmp_path / "no_such_dir"
        with caplog.at_level(logging.ERROR, logger="SmartSort"):
            with pytest.raises(InvalidHomeDirectoryError):
                DownloadsDetector(home_dir=bad_home).detect()

        error_msgs = [r.message for r in caplog.records if r.levelno == logging.ERROR]
        assert len(error_msgs) >= 1


# ---------------------------------------------------------------------------
# get_downloads_folder() wrapper (via utils)
# ---------------------------------------------------------------------------


class TestGetDownloadsFolderWrapper:
    """Verify the thin public API wrapper in utils.py behaves correctly."""

    def test_wrapper_returns_path_for_real_system(self) -> None:
        from smartsort.utils import get_downloads_folder

        if not (Path.home() / "Downloads").is_dir():
            pytest.skip("Real Downloads folder not present.")
        result = get_downloads_folder()
        assert isinstance(result, Path)
        assert result.is_dir()

    def test_wrapper_raises_downloads_folder_error_on_failure(
        self, tmp_path: Path
    ) -> None:
        from smartsort.utils import get_downloads_folder

        with patch("smartsort.detector.DownloadsDetector.detect") as mock_detect:
            mock_detect.side_effect = DownloadsFolderNotFoundError(
                searched_paths=[tmp_path / "Downloads"]
            )
            with pytest.raises(DownloadsFolderError):
                get_downloads_folder()
