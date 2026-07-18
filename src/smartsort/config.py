"""
config.py — SmartSort Configuration Module
==========================================

Compatibility Note:
    StrEnum is used for the Category enum. It is built into Python 3.11+.
    For Python 3.10 compatibility, a transparent shim is applied below.
    When the project drops 3.10 support, remove the try/except and keep
    only `from enum import StrEnum`.

Purpose:
    Central source of truth for all static configuration.
    No business logic lives here — only constants, enums, and mappings.

Responsibilities:
    - Define the Category enum (strongly-typed folder names)
    - Define the file-extension-to-category mapping
    - Store application-level constants (app name, version, log filename)

Design Decisions:
    - Category uses StrEnum (Python 3.11+) so enum members behave as plain
      strings in f-strings, Path() calls, and equality checks — no .value
      needed at call sites. This reduces friction while keeping type safety.
    - EXTENSION_MAP values are Category members, not bare strings. Typos in
      category names become ImportError / AttributeError at startup, not
      silent runtime bugs.
    - APP_VERSION follows Semantic Versioning (semver.org):
        0.x.y = pre-release / development
        1.0.0 = first stable public release
    - Zero imports from within the project — safe to import anywhere.

Future Versions:
    - V2 will add a KEYWORD_MAP dict for content-based classification.
    - V3+ may load this from a user-editable TOML config file at runtime.
"""

from __future__ import annotations

import sys

if sys.version_info >= (3, 11):
    from enum import StrEnum
else:
    # Transparent shim for Python 3.10
    # str mixin ensures all comparison, formatting, and Path() operations
    # work identically to Python 3.11 StrEnum.
    from enum import Enum

    class StrEnum(str, Enum):  # type: ignore[no-redef]
        """Backport of StrEnum for Python 3.10."""

        def __str__(self) -> str:
            return self.value

# ---------------------------------------------------------------------------
# Application Metadata
# ---------------------------------------------------------------------------

APP_NAME: str = "SmartSort"
APP_VERSION: str = "0.1.0"
LOG_FILENAME: str = "smartsort.log"

# ---------------------------------------------------------------------------
# File Categories (Strongly-Typed Enum)
# ---------------------------------------------------------------------------


class Category(StrEnum):
    """
    Represents the destination folder names for each file category.

    Using StrEnum means:
        str(Category.IMAGES) == "Images"    → True
        f"{Category.PDF}/"   == "PDF/"      → True
        Path(Category.MUSIC) == Path("Music") → True

    This eliminates magic strings throughout the codebase while keeping
    the enum values directly usable as folder names without .value.
    """

    IMAGES = "Images"
    VIDEOS = "Videos"
    MUSIC = "Music"
    PDF = "PDF"
    WORD = "Word"
    SPREADSHEETS = "Spreadsheets"
    PRESENTATIONS = "Presentations"
    TEXT = "Text"
    ARCHIVES = "Archives"
    EXECUTABLES = "Executables"
    CODE = "Code"
    FONTS = "Fonts"
    EBOOKS = "Ebooks"
    DESIGN = "Design"
    OTHER = "Other"


# Fallback for any extension not present in EXTENSION_MAP.
FALLBACK_CATEGORY: Category = Category.OTHER

# ---------------------------------------------------------------------------
# Extension → Category Mapping
# ---------------------------------------------------------------------------
# Keys   : lowercase file extensions WITHOUT the leading dot.
# Values : Category enum member (used directly as the folder name).
#
# To add a new extension: add a key → Category.X entry below.
# To rename a folder: change the Category enum value — nothing else changes.
# ---------------------------------------------------------------------------

EXTENSION_MAP: dict[str, Category] = {
    # ── Images ──────────────────────────────────────────────────────────────
    "jpg": Category.IMAGES,
    "jpeg": Category.IMAGES,
    "png": Category.IMAGES,
    "gif": Category.IMAGES,
    "bmp": Category.IMAGES,
    "svg": Category.IMAGES,
    "webp": Category.IMAGES,
    "ico": Category.IMAGES,
    "tiff": Category.IMAGES,
    "tif": Category.IMAGES,
    "heic": Category.IMAGES,
    "raw": Category.IMAGES,

    # ── Videos ──────────────────────────────────────────────────────────────
    "mp4": Category.VIDEOS,
    "mkv": Category.VIDEOS,
    "avi": Category.VIDEOS,
    "mov": Category.VIDEOS,
    "wmv": Category.VIDEOS,
    "flv": Category.VIDEOS,
    "webm": Category.VIDEOS,
    "m4v": Category.VIDEOS,
    "3gp": Category.VIDEOS,

    # ── Music ────────────────────────────────────────────────────────────────
    "mp3": Category.MUSIC,
    "wav": Category.MUSIC,
    "flac": Category.MUSIC,
    "aac": Category.MUSIC,
    "ogg": Category.MUSIC,
    "m4a": Category.MUSIC,
    "wma": Category.MUSIC,
    "opus": Category.MUSIC,
    "aiff": Category.MUSIC,

    # ── PDF ──────────────────────────────────────────────────────────────────
    "pdf": Category.PDF,

    # ── Word ─────────────────────────────────────────────────────────────────
    "doc": Category.WORD,
    "docx": Category.WORD,

    # ── Spreadsheets ─────────────────────────────────────────────────────────
    "xls": Category.SPREADSHEETS,
    "xlsx": Category.SPREADSHEETS,
    "csv": Category.SPREADSHEETS,

    # ── Presentations ────────────────────────────────────────────────────────
    "ppt": Category.PRESENTATIONS,
    "pptx": Category.PRESENTATIONS,

    # ── Plain Text ───────────────────────────────────────────────────────────
    "txt": Category.TEXT,
    "md": Category.TEXT,
    "rst": Category.TEXT,
    "log": Category.TEXT,

    # ── Archives ─────────────────────────────────────────────────────────────
    "zip": Category.ARCHIVES,
    "rar": Category.ARCHIVES,
    "7z": Category.ARCHIVES,
    "tar": Category.ARCHIVES,
    "gz": Category.ARCHIVES,
    "bz2": Category.ARCHIVES,
    "xz": Category.ARCHIVES,
    "iso": Category.ARCHIVES,

    # ── Executables & Installers ─────────────────────────────────────────────
    "exe": Category.EXECUTABLES,
    "msi": Category.EXECUTABLES,
    "dmg": Category.EXECUTABLES,
    "deb": Category.EXECUTABLES,
    "rpm": Category.EXECUTABLES,
    "sh": Category.EXECUTABLES,
    "bat": Category.EXECUTABLES,

    # ── Code & Scripts ───────────────────────────────────────────────────────
    "py": Category.CODE,
    "js": Category.CODE,
    "ts": Category.CODE,
    "html": Category.CODE,
    "css": Category.CODE,
    "json": Category.CODE,
    "xml": Category.CODE,
    "yaml": Category.CODE,
    "yml": Category.CODE,
    "toml": Category.CODE,
    "ini": Category.CODE,
    "cfg": Category.CODE,
    "ipynb": Category.CODE,
    "java": Category.CODE,
    "cpp": Category.CODE,
    "c": Category.CODE,
    "h": Category.CODE,
    "rs": Category.CODE,
    "go": Category.CODE,
    "rb": Category.CODE,
    "php": Category.CODE,
    "sql": Category.CODE,

    # ── Fonts ────────────────────────────────────────────────────────────────
    "ttf": Category.FONTS,
    "otf": Category.FONTS,
    "woff": Category.FONTS,
    "woff2": Category.FONTS,

    # ── E-books ──────────────────────────────────────────────────────────────
    "epub": Category.EBOOKS,
    "mobi": Category.EBOOKS,
    "azw3": Category.EBOOKS,
    "djvu": Category.EBOOKS,

    # ── Design & 3D ──────────────────────────────────────────────────────────
    "stl": Category.DESIGN,
    "obj": Category.DESIGN,
    "blend": Category.DESIGN,
    "ai": Category.DESIGN,
    "psd": Category.DESIGN,
    "sketch": Category.DESIGN,
    "fig": Category.DESIGN,
    "xcf": Category.DESIGN,
}
