"""
exceptions.py — SmartSort Custom Exception Hierarchy
=====================================================

Purpose:
    Defines all custom exceptions used across the SmartSort package.
    Centralizing exceptions in one module makes them easy to import,
    document, and handle consistently across CLI, GUI, and test code.

Hierarchy:
    SmartSortError                   (package base)
    └── DownloadsFolderError         (detection base)
        ├── DownloadsFolderNotFoundError
        ├── DownloadsFolderNotDirectoryError
        ├── DownloadsFolderPermissionError
        └── InvalidHomeDirectoryError

Design Decisions:
    - Every exception stores the relevant Path(s) as instance attributes
      so callers can introspect them programmatically (e.g. for GUI display
      or structured logging) rather than parsing the message string.
    - Exception messages are written for end-users, not developers.
      Technical detail belongs in the log file, not on the terminal.
    - All exceptions inherit from SmartSortError so callers can write a
      single broad except clause when they don't care about the subtype:
          except SmartSortError as exc: ...
    - Explicit `from exc` chaining is used at raise sites to preserve
      the original traceback in the log without exposing it to users.

Future Versions:
    - Additional exception types (e.g. OrganizationError, UndoError)
      will extend SmartSortError following the same pattern.
"""

from __future__ import annotations

from pathlib import Path


# ---------------------------------------------------------------------------
# Base Exceptions
# ---------------------------------------------------------------------------


class SmartSortError(Exception):
    """
    Base class for all SmartSort exceptions.

    Catching this exception handles any error the package may raise,
    making it safe to use in broad fallback handlers.
    """


class DownloadsFolderError(SmartSortError):
    """
    Base class for all Downloads folder detection failures.

    Raised exclusively by DownloadsDetector. Callers that only care
    about detection errors (not other SmartSort errors) can catch this.
    """


# ---------------------------------------------------------------------------
# Specific Detection Exceptions
# ---------------------------------------------------------------------------


class DownloadsFolderNotFoundError(DownloadsFolderError):
    """
    Raised when no Downloads directory can be located after exhausting
    all detection strategies (standard path + XDG fallback on Linux).

    Attributes:
        searched_paths: The list of paths that were checked and not found.

    Example:
        raise DownloadsFolderNotFoundError(
            searched_paths=[Path("/home/user/Downloads")]
        )
    """

    def __init__(self, searched_paths: list[Path]) -> None:
        self.searched_paths: list[Path] = searched_paths
        paths_str = "\n    ".join(str(p) for p in searched_paths)
        super().__init__(
            f"No Downloads directory could be found.\n"
            f"  Searched:\n"
            f"    {paths_str}\n"
            f"  Verify that your Downloads folder exists and try again."
        )


class DownloadsFolderNotDirectoryError(DownloadsFolderError):
    """
    Raised when the detected Downloads path exists on disk but is a
    file rather than a directory.

    This can happen if a file named 'Downloads' was accidentally created
    at the expected location.

    Attributes:
        path: The path that exists but is not a directory.

    Example:
        raise DownloadsFolderNotDirectoryError(path=Path("/home/user/Downloads"))
    """

    def __init__(self, path: Path) -> None:
        self.path: Path = path
        super().__init__(
            f"The path '{path}' exists but is a file, not a directory.\n"
            f"  Please remove or rename the file and create a Downloads folder."
        )


class DownloadsFolderPermissionError(DownloadsFolderError):
    """
    Raised when the Downloads folder exists but cannot be accessed
    due to insufficient filesystem permissions.

    Attributes:
        path: The path that exists but is not readable.

    Example:
        raise DownloadsFolderPermissionError(path=Path("/home/user/Downloads"))
    """

    def __init__(self, path: Path) -> None:
        self.path: Path = path
        super().__init__(
            f"Permission denied when accessing '{path}'.\n"
            f"  Check that your user account has read access to this directory."
        )


class InvalidHomeDirectoryError(DownloadsFolderError):
    """
    Raised when the user's home directory cannot be determined or
    does not exist on disk.

    This is an unusual but important edge case in restricted environments
    such as containers, CI runners, or misconfigured systems.

    Attributes:
        home_dir: The home directory path that was found to be invalid.

    Example:
        raise InvalidHomeDirectoryError(home_dir=Path("/nonexistent"))
    """

    def __init__(self, home_dir: Path) -> None:
        self.home_dir: Path = home_dir
        super().__init__(
            f"The home directory '{home_dir}' does not exist or is inaccessible.\n"
            f"  Ensure your user profile is correctly configured."
        )
