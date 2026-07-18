"""
smartsort — Automatic Downloads Folder Organizer
=================================================

A production-quality, cross-platform tool for organizing the
user's Downloads folder into categorized sub-folders.

Version:  see __version__
License:  MIT
Homepage: https://github.com/your-username/SmartSort
"""

from __future__ import annotations

__version__ = "0.1.0"
__author__ = "SmartSort Contributors"
__license__ = "MIT"

# Public API — consumers can do:
#   from smartsort import DownloadsDetector
#   from smartsort import DownloadsFolderError
#   from smartsort import Organizer
from smartsort.detector import DownloadsDetector
from smartsort.exceptions import (
    DownloadsFolderError,
    DownloadsFolderNotDirectoryError,
    DownloadsFolderNotFoundError,
    DownloadsFolderPermissionError,
    InvalidHomeDirectoryError,
    SmartSortError,
)
from smartsort.organizer import Organizer, OrganizeResult

__all__ = [
    # Version
    "__version__",
    # Detection
    "DownloadsDetector",
    # Exceptions
    "SmartSortError",
    "DownloadsFolderError",
    "DownloadsFolderNotFoundError",
    "DownloadsFolderNotDirectoryError",
    "DownloadsFolderPermissionError",
    "InvalidHomeDirectoryError",
    # Organizer
    "Organizer",
    "OrganizeResult",
]
