"""
utils.py — SmartSort Utility Functions
=======================================

Purpose:
    Pure, stateless helper functions used across the project.
    Each function has a single responsibility and is trivially unit-testable.

Responsibilities:
    - Provide a public convenience wrapper for Downloads folder detection
    - Determine the Category of a file from its extension
    - Generate a safe, non-colliding destination filename

Public Functions:
    get_downloads_folder() -> Path
    get_category(file_path: Path) -> Category
    resolve_destination(destination_dir: Path, filename: str) -> Path

Design Decisions:
    - Detection logic lives in detector.py (Single Responsibility).
      get_downloads_folder() here is a thin public API wrapper that
      preserves backward compatibility for callers that don't need to
      configure a custom home directory.
    - resolve_destination() appends a numeric counter (file_1.pdf) rather
      than a timestamp — numeric names are more human-readable and sortable.
    - get_category() returns a Category StrEnum member, not a bare string,
      so callers get type safety and IDE auto-complete.

Future Versions:
    - V6: Add compute_sha256(path: Path) -> str here for duplicate detection.
    - V7: get_category() may call an AI classifier as a fallback.
"""

from __future__ import annotations

from pathlib import Path

from smartsort.config import EXTENSION_MAP, FALLBACK_CATEGORY, Category

# ---------------------------------------------------------------------------
# Downloads Folder Detection (public convenience wrapper)
# ---------------------------------------------------------------------------


def get_downloads_folder() -> Path:
    """
    Locate and return the validated Downloads folder path.

    This is a convenience wrapper around DownloadsDetector().detect().
    Use it when you don't need to inject a custom home directory.

    Returns:
        An absolute, validated Path to the Downloads directory.

    Raises:
        smartsort.exceptions.DownloadsFolderError: Any detection failure.
            See detector.py and exceptions.py for specific subtypes.

    Example:
        from smartsort.utils import get_downloads_folder
        downloads = get_downloads_folder()
    """
    # Lazy import avoids a circular dependency if detector ever imports utils.
    from smartsort.detector import DownloadsDetector

    return DownloadsDetector().detect()


# ---------------------------------------------------------------------------
# File Categorization
# ---------------------------------------------------------------------------


def get_category(file_path: Path) -> Category:
    """
    Determine the destination Category for a given file.

    Performs a case-insensitive lookup of the file extension in EXTENSION_MAP.
    Returns FALLBACK_CATEGORY (Category.OTHER) for unknown or missing
    extensions — never raises, never crashes.

    Args:
        file_path: Path object for the file being categorized.

    Returns:
        A Category enum member representing the destination folder.

    Example:
        >>> get_category(Path("report.PDF"))
        <Category.PDF: 'PDF'>
        >>> get_category(Path("mystery"))
        <Category.OTHER: 'Other'>
    """
    extension = file_path.suffix.lstrip(".").lower()
    return EXTENSION_MAP.get(extension, FALLBACK_CATEGORY)


# ---------------------------------------------------------------------------
# Collision-Safe Destination Resolution
# ---------------------------------------------------------------------------


def resolve_destination(destination_dir: Path, filename: str) -> Path:
    """
    Return a guaranteed non-colliding destination path for a file.

    If 'destination_dir / filename' does not exist, returns it as-is.
    Otherwise appends an incrementing numeric suffix to the stem:
        report.pdf -> report_1.pdf -> report_2.pdf -> ...

    Args:
        destination_dir: The target directory where the file will land.
        filename:        The original filename including extension.

    Returns:
        A Path that does not currently exist in destination_dir.

    Note:
        There is a TOCTOU (Time-Of-Check-Time-Of-Use) window between this
        function returning and the actual file move. For a single-user
        desktop tool this is negligible. Future concurrent versions should
        use atomic rename instead.

    Example:
        >>> resolve_destination(Path("/Downloads/PDF"), "report.pdf")
        PosixPath('/Downloads/PDF/report.pdf')     # if free
        PosixPath('/Downloads/PDF/report_1.pdf')   # if taken
    """
    candidate = destination_dir / filename
    if not candidate.exists():
        return candidate

    stem = Path(filename).stem
    suffix = Path(filename).suffix
    counter = 1

    while True:
        candidate = destination_dir / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1
