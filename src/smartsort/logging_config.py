"""
logging_config.py — SmartSort Logging Configuration
=====================================================

Purpose:
    Provides a configured logger instance for use across all modules.
    Centralizes all logging setup so no other module needs to call
    basicConfig() or set handlers manually.

Responsibilities:
    - Configure file and console log handlers
    - Set log format and level
    - Return a ready-to-use named logger

Public Functions:
    get_logger(name: str) -> logging.Logger

Usage:
    from smartsort.logging_config import get_logger
    log = get_logger(__name__)
    log.info("Starting organizer...")

Design Decisions:
    - Renamed from logger.py to logging_config.py to avoid shadowing
      the standard library's `logging` module in certain import contexts.
    - Named loggers (via __name__) show the source module in every message.
    - FileHandler appends — log history is preserved across runs.
    - Console handler: INFO level (clean runtime output for users).
    - File handler:    DEBUG level (full detail for developers/debugging).
    - The logs/ directory is placed at the project root (three levels up
      from this file: smartsort/ → src/ → project root/).
    - A module-level boolean guard ensures handlers are attached only once,
      even if get_logger() is called from multiple modules.

Future Versions:
    - V3 (watchdog) benefits from this logger with no changes.
    - V4 (GUI) can silence the console handler for a cleaner GUI experience.
"""

from __future__ import annotations

import logging
from pathlib import Path

from smartsort.config import APP_NAME, LOG_FILENAME

# ---------------------------------------------------------------------------
# Internal Constants
# ---------------------------------------------------------------------------

# Project root = src/smartsort/logging_config.py → up 3 levels
_PROJECT_ROOT: Path = Path(__file__).parents[2]
_LOG_DIR: Path = _PROJECT_ROOT / "logs"
_LOG_FORMAT: str = "[%(asctime)s] [%(levelname)-8s] [%(name)s] %(message)s"
_DATE_FORMAT: str = "%Y-%m-%d %H:%M:%S"

# Guard: attach handlers only once, regardless of how many modules call us.
_configured: bool = False


def _setup_root_logger() -> None:
    """
    Configure the SmartSort root logger with file and console handlers.

    Idempotent — safe to call multiple times. Uses a module-level flag
    to ensure handlers are added exactly once.
    """
    global _configured
    if _configured:
        return

    _LOG_DIR.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger(APP_NAME)
    root_logger.setLevel(logging.DEBUG)

    formatter = logging.Formatter(fmt=_LOG_FORMAT, datefmt=_DATE_FORMAT)

    # File handler — DEBUG and above, appending to persist history across runs
    file_handler = logging.FileHandler(
        filename=_LOG_DIR / LOG_FILENAME,
        mode="a",
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # Console handler — WARNING and above only.
    # INFO/DEBUG details go to the log file; the terminal stays clean
    # so that main.py's formatted print() output is not interrupted.
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(formatter)

    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    _configured = True


def get_logger(name: str) -> logging.Logger:
    """
    Return a named child logger under the SmartSort root logger.

    Child loggers (e.g., 'SmartSort.organizer') propagate to the root
    logger, meaning a single handler configuration captures all messages.

    Args:
        name: Typically passed as __name__ from the calling module.
              e.g., 'smartsort.organizer' → logged as 'SmartSort.organizer'

    Returns:
        A configured logging.Logger instance ready for use.

    Example:
        log = get_logger(__name__)
        log.info("File moved successfully.")
    """
    _setup_root_logger()
    child_name = f"{APP_NAME}.{name}" if not name.startswith(APP_NAME) else name
    return logging.getLogger(child_name)
