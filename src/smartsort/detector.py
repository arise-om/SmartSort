"""
detector.py — SmartSort Downloads Folder Detector
==================================================

Purpose:
    Responsible for one thing only: locating and validating the user's
    Downloads folder across Windows, macOS, and Linux.

Responsibilities:
    - Resolve the home directory
    - Try the OS-standard ~/Downloads path
    - Try the XDG_DOWNLOAD_DIR fallback on Linux
    - Validate that the resolved path exists and is accessible
    - Raise typed exceptions on all failure modes
    - Log every step for auditability

Public Classes:
    DownloadsDetector

Usage:
    from smartsort.detector import DownloadsDetector

    detector = DownloadsDetector()
    downloads = detector.detect()   # → Path("/home/user/Downloads")

Design Decisions:
    - DownloadsDetector is a class (not a module-level function) because:
        1. The home_dir can be injected via the constructor, making the
           class fully testable without patching Path.home() globally.
        2. A class is extensible: future strategies (Windows Registry
           lookup, macOS NSFileManager, custom path override) slot in
           cleanly as additional private methods.
    - Detection and validation are separated (_get_candidate_paths vs
      _validate) to make each step independently testable.
    - On detection failure, the detector collects ALL searched paths
      before raising, so the error message is maximally informative.
    - Logging uses DEBUG for intermediate steps and INFO for the final
      success/failure outcome. This keeps the console clean (INFO+) while
      the file log captures the full trace (DEBUG+).
    - PermissionError from the OS is caught and re-raised as
      DownloadsFolderPermissionError to keep all detection errors under
      the DownloadsFolderError base class.

Future Versions:
    - V4 (GUI): DownloadsDetector can accept a custom path from a picker.
    - V3 (watchdog): Multiple detectors can be composed into a watcher.
"""

from __future__ import annotations

import os
import platform
from pathlib import Path

from smartsort.exceptions import (
    DownloadsFolderError,
    DownloadsFolderNotDirectoryError,
    DownloadsFolderNotFoundError,
    DownloadsFolderPermissionError,
    InvalidHomeDirectoryError,
)
from smartsort.logging_config import get_logger

log = get_logger(__name__)

# The standard folder name used on Windows, macOS, and most Linux setups.
_DOWNLOADS_DIRNAME: str = "Downloads"


class DownloadsDetector:
    """
    Locates and validates the user's Downloads folder.

    Detection strategy (in priority order):
        1. Validate the home directory exists.
        2. Check <home>/Downloads  (standard on all three platforms).
        3. On Linux only: check XDG_DOWNLOAD_DIR from user-dirs.dirs.
        4. If no candidate is found, raise DownloadsFolderNotFoundError.

    Args:
        home_dir: Override the home directory used for detection.
                  Defaults to Path.home(). Primarily useful in tests.

    Example:
        # Default usage
        path = DownloadsDetector().detect()

        # Test-friendly usage (no filesystem patching needed)
        path = DownloadsDetector(home_dir=tmp_path).detect()
    """

    def __init__(self, home_dir: Path | None = None) -> None:
        self._home_dir: Path = home_dir if home_dir is not None else Path.home()

    # ------------------------------------------------------------------
    # Public Interface
    # ------------------------------------------------------------------

    def detect(self) -> Path:
        """
        Locate and return the validated Downloads folder path.

        Returns:
            An absolute, validated Path to the Downloads directory.

        Raises:
            InvalidHomeDirectoryError:          Home directory missing.
            DownloadsFolderNotFoundError:        No Downloads dir found.
            DownloadsFolderNotDirectoryError:    Path exists but is a file.
            DownloadsFolderPermissionError:      Access denied.
        """
        log.debug("Downloads detection started. Home dir: %s", self._home_dir)

        self._validate_home_dir()

        candidate_paths = self._get_candidate_paths()
        searched: list[Path] = []

        for candidate in candidate_paths:
            log.debug("Checking candidate: %s", candidate)

            if candidate.exists():
                return self._validate_candidate(candidate)

            searched.append(candidate)
            log.debug("Not found: %s", candidate)

        # Exhausted all strategies
        log.error(
            "Downloads folder detection failed. Searched: %s",
            ", ".join(str(p) for p in searched),
        )
        raise DownloadsFolderNotFoundError(searched_paths=searched)

    # ------------------------------------------------------------------
    # Private Detection Methods
    # ------------------------------------------------------------------

    def _validate_home_dir(self) -> None:
        """
        Ensure the home directory exists before building any paths from it.

        Raises:
            InvalidHomeDirectoryError: If home_dir is not an existing directory.
        """
        if not self._home_dir.exists() or not self._home_dir.is_dir():
            log.error("Invalid home directory: %s", self._home_dir)
            raise InvalidHomeDirectoryError(home_dir=self._home_dir)
        log.debug("Home directory validated: %s", self._home_dir)

    def _get_candidate_paths(self) -> list[Path]:
        """
        Build an ordered list of paths to check, based on the current OS.

        Always starts with the standard ~/Downloads path.
        On Linux, appends the XDG_DOWNLOAD_DIR path as a fallback.

        Returns:
            Ordered list of candidate Paths to test.
        """
        candidates: list[Path] = [self._home_dir / _DOWNLOADS_DIRNAME]

        if platform.system() == "Linux":
            xdg_path = self._parse_xdg_download_dir()
            if xdg_path is not None and xdg_path != candidates[0]:
                log.debug("XDG fallback path queued: %s", xdg_path)
                candidates.append(xdg_path)

        return candidates

    def _parse_xdg_download_dir(self) -> Path | None:
        """
        Parse ~/.config/user-dirs.dirs to find XDG_DOWNLOAD_DIR.

        The file format is:
            XDG_DOWNLOAD_DIR="$HOME/Downloads"

        Returns:
            A resolved Path if found and parseable, otherwise None.
            Returns None silently on any parse error — the standard
            path will be used instead.
        """
        xdg_config = self._home_dir / ".config" / "user-dirs.dirs"
        if not xdg_config.is_file():
            log.debug("XDG config not found: %s", xdg_config)
            return None

        try:
            for line in xdg_config.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line.startswith("XDG_DOWNLOAD_DIR="):
                    raw_value = line.split("=", 1)[1].strip().strip('"')
                    resolved = raw_value.replace("$HOME", str(self._home_dir))
                    log.debug("XDG_DOWNLOAD_DIR parsed: %s", resolved)
                    return Path(resolved)
        except (OSError, ValueError) as exc:
            log.debug("Failed to parse XDG config: %s", exc)

        return None

    def _validate_candidate(self, path: Path) -> Path:
        """
        Validate that a candidate path is a readable directory.

        Args:
            path: A path that is known to exist (caller already checked).

        Returns:
            The validated path, unchanged.

        Raises:
            DownloadsFolderNotDirectoryError: Path is a file, not a directory.
            DownloadsFolderPermissionError:   Access to the path is denied.
        """
        if not path.is_dir():
            log.error("Path exists but is not a directory: %s", path)
            raise DownloadsFolderNotDirectoryError(path=path)

        if not os.access(path, os.R_OK | os.X_OK):
            log.error("Permission denied: %s", path)
            raise DownloadsFolderPermissionError(path=path)

        log.info("Downloads folder detected: %s", path)
        return path
