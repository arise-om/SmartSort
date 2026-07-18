"""
organizer.py — SmartSort Core Engine
=====================================

Purpose:
    The heart of SmartSort. Contains the Organizer class which runs the
    complete file organization pipeline from scanning to moving to reporting.

Responsibilities:
    - Accept a source directory to organize
    - Scan for files (skipping sub-directories and hidden files)
    - Categorize each file using utils.get_category()
    - Create destination category folders on demand
    - Move files safely via shutil.move()
    - Collect and return a structured OrganizeResult

Public Classes:
    Organizer
    OrganizeResult

Usage:
    from smartsort.organizer import Organizer
    from smartsort.utils import get_downloads_folder

    result = Organizer(source_dir=get_downloads_folder()).run()
    print(f"Moved {result.total_moved} files.")

Design Decisions:
    - Organizer is a class (not module-level functions) because it holds
      state (source_dir) and produces a result across multiple method calls.
    - OrganizeResult is a dataclass: typed, inspectable, and decoupled from
      display logic. main.py formats it; organizer.py just populates it.
    - Private methods (_scan_files, _process_file, _ensure_folder, _move_file)
      each do exactly one thing — Single Responsibility at the method level.
    - shutil.move() is used over Path.rename() because rename() raises OSError
      on cross-device moves (e.g., Downloads on /tmp, target on /home).
    - Errors do not abort the run — they are logged and collected so the user
      gets a complete picture of what succeeded and what failed.
    - moved dict uses Category as the key (not str) for type safety; since
      Category is a StrEnum, it behaves identically to a plain string at
      formatting time.

Future Versions:
    - V3: run() can be called in a watchdog event handler with no changes.
    - V4: The GUI calls Organizer.run() in a background thread.
    - V5: A list of (src, dst) tuples stored here enables undo.
    - V6: _move_file() extended with SHA-256 pre-check to skip true dupes.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from pathlib import Path

from smartsort.config import Category
from smartsort.logging_config import get_logger
from smartsort.utils import get_category, resolve_destination

log = get_logger(__name__)

# ---------------------------------------------------------------------------
# Result Data Structure
# ---------------------------------------------------------------------------


@dataclass
class OrganizeResult:
    """
    Structured result returned by Organizer.run().

    Attributes:
        moved:      Category → list of filenames successfully moved.
        skipped:    Filenames that were intentionally skipped.
        errors:     (filename, reason) tuples for files that failed.
        source_dir: The directory that was organized.
    """

    moved: dict[Category, list[str]] = field(default_factory=dict)
    skipped: list[str] = field(default_factory=list)
    errors: list[tuple[str, str]] = field(default_factory=list)
    source_dir: Path = field(default_factory=Path)

    @property
    def total_moved(self) -> int:
        """Total number of files successfully moved."""
        return sum(len(files) for files in self.moved.values())

    @property
    def total_skipped(self) -> int:
        """Total number of files intentionally skipped."""
        return len(self.skipped)

    @property
    def total_errors(self) -> int:
        """Total number of files that failed to move."""
        return len(self.errors)


# ---------------------------------------------------------------------------
# Organizer
# ---------------------------------------------------------------------------


class Organizer:
    """
    Orchestrates the complete file organization pipeline.

    Pipeline:
        validate source → scan files → categorize → create folders
        → move files → return OrganizeResult

    Args:
        source_dir: Directory to organize (typically the Downloads folder).

    Example:
        organizer = Organizer(source_dir=Path("/home/user/Downloads"))
        result = organizer.run()
    """

    def __init__(self, source_dir: Path) -> None:
        self._source_dir = source_dir
        log.debug("Organizer initialized. Source: %s", source_dir)

    # ------------------------------------------------------------------
    # Public Interface
    # ------------------------------------------------------------------

    def run(self) -> OrganizeResult:
        """
        Execute the full organization pipeline.

        Returns:
            OrganizeResult with moved, skipped, and error records.

        Raises:
            FileNotFoundError:  If source_dir does not exist.
            NotADirectoryError: If source_dir is a file, not a directory.
            PermissionError:    If source_dir cannot be read.
        """
        self._validate_source()
        result = OrganizeResult(source_dir=self._source_dir)

        files = self._scan_files()
        if not files:
            log.info("No files found in: %s", self._source_dir)
            return result

        log.info("Found %d file(s) to organize.", len(files))

        for file_path in files:
            self._process_file(file_path, result)

        log.info(
            "Done. Moved: %d | Skipped: %d | Errors: %d",
            result.total_moved,
            result.total_skipped,
            result.total_errors,
        )
        return result

    # ------------------------------------------------------------------
    # Private Pipeline Methods
    # ------------------------------------------------------------------

    def _validate_source(self) -> None:
        """Raise early if the source directory is not accessible."""
        if not self._source_dir.exists():
            raise FileNotFoundError(
                f"Source directory not found: {self._source_dir}"
            )
        if not self._source_dir.is_dir():
            raise NotADirectoryError(
                f"Expected a directory, got a file: {self._source_dir}"
            )
        log.debug("Source validated: %s", self._source_dir)

    def _scan_files(self) -> list[Path]:
        """
        Return a sorted list of files in source_dir (non-recursive).

        Excludes:
            - Sub-directories
            - Hidden files (names starting with '.')

        Hidden files are excluded to avoid touching system files like
        .DS_Store (macOS) or Thumbs.db (Windows).

        Returns:
            Sorted list of Path objects for each qualifying file.
        """
        files = [
            entry
            for entry in sorted(self._source_dir.iterdir())
            if entry.is_file() and not entry.name.startswith(".")
        ]
        log.debug("Scanned %d file(s) (hidden excluded).", len(files))
        return files

    def _process_file(self, file_path: Path, result: OrganizeResult) -> None:
        """
        Categorize and move a single file; update result in place.

        Args:
            file_path: The file to process.
            result:    OrganizeResult to update with the outcome.
        """
        category = get_category(file_path)
        destination_dir = self._source_dir / category

        try:
            self._ensure_folder(destination_dir)
            destination = resolve_destination(destination_dir, file_path.name)
            self._move_file(file_path, destination)

            result.moved.setdefault(category, []).append(file_path.name)
            log.info("  ✓ %s  →  %s/", file_path.name, category)

        except (OSError, shutil.Error) as exc:
            result.errors.append((file_path.name, str(exc)))
            log.error("  ✗ Failed to move '%s': %s", file_path.name, exc)

    def _ensure_folder(self, folder: Path) -> None:
        """
        Create a category sub-folder if it does not already exist.

        mkdir(exist_ok=True) is atomic-enough for a single-user tool and
        avoids the check-then-create race condition.

        Args:
            folder: The directory path to create.
        """
        folder.mkdir(parents=True, exist_ok=True)
        log.debug("Folder ready: %s", folder)

    def _move_file(self, source: Path, destination: Path) -> None:
        """
        Move a file using shutil.move() for cross-device compatibility.

        shutil.move() falls back to copy-then-delete when source and
        destination are on different filesystems, unlike Path.rename().

        Args:
            source:      Current location of the file.
            destination: Target location (already collision-resolved).
        """
        shutil.move(str(source), str(destination))
        log.debug("Moved: %s → %s", source.name, destination)
