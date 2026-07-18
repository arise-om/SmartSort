"""
main.py — SmartSort Entry Point (Milestone 2)
==============================================

Purpose:
    Top-level orchestration script. Wires modules together and drives
    the program flow. Contains zero business logic of its own.

Milestone 2 Scope:
    - Detect the Downloads folder
    - Display a clean success or failure message
    - Exit with the appropriate status code

    The organizer pipeline will be wired in during Milestone 5 (Move Files).

Design Decisions:
    - _print_success() and _print_failure() are deliberately separate
      from the detector. The detector produces data; main.py handles display.
    - Stack traces are NEVER shown to the user. They go to the log file.
    - SystemExit(1) on error so scripts and CI detect failure via exit code.
    - The detection failure message shows the reason and points to the log,
      matching professional CLI tool conventions (e.g. git, npm, cargo).

Usage:
    python main.py

Output (success):
    --------------------------------------------------
      SmartSort v0.1.0  -  Downloads Organizer
    --------------------------------------------------

      + Downloads folder detected

      /home/username/Downloads

Output (failure):
    --------------------------------------------------
      SmartSort v0.1.0  -  Downloads Organizer
    --------------------------------------------------

      x Unable to locate Downloads folder.

      Reason:
      <clear explanation>

      See logs/smartsort.log for details.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running directly without `pip install -e .`
sys.path.insert(0, str(Path(__file__).parent / "src"))

from smartsort.config import APP_NAME, APP_VERSION  # noqa: E402
from smartsort.detector import DownloadsDetector  # noqa: E402
from smartsort.exceptions import DownloadsFolderError  # noqa: E402
from smartsort.logging_config import get_logger  # noqa: E402

log = get_logger(__name__)

# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

_DIVIDER = "─" * 50


def main() -> None:
    """
    Primary entry point for SmartSort.

    Milestone 2 flow:
        1. Print startup banner
        2. Detect the Downloads folder
        3. Display result (success or failure)
        4. Exit cleanly (code 0) or with error (code 1)
    """
    _print_banner()

    log.info("%s v%s started.", APP_NAME, APP_VERSION)

    try:
        detector = DownloadsDetector()
        downloads_path = detector.detect()
    except DownloadsFolderError as exc:
        _print_failure(exc)
        log.error("Startup aborted: %s", exc)
        sys.exit(1)

    _print_success(downloads_path)


# ---------------------------------------------------------------------------
# Display Helpers
# ---------------------------------------------------------------------------


def _print_banner() -> None:
    """Print the application startup banner."""
    print(f"\n{_DIVIDER}")
    print(f"  {APP_NAME} v{APP_VERSION}  \u2014  Downloads Organizer")
    print(_DIVIDER)


def _print_success(path: Path) -> None:
    """
    Display the successful detection result.

    Format:
        (blank line)
          ✓  Downloads folder detected
        (blank line)
          /home/username/Downloads
        (blank line)

    Args:
        path: The validated Downloads folder path.
    """
    print(f"\n  \u2713  Downloads folder detected\n")
    print(f"  {path}\n")
    log.info("Detection successful: %s", path)


def _print_failure(exc: DownloadsFolderError) -> None:
    """
    Display a user-friendly detection failure message.

    Never shows a stack trace. The exception message is written for
    end-users; technical detail is in the log file.

    Format:
        (blank line)
          ✗  Unable to locate Downloads folder.
        (blank line)
          Reason:
          <exception message>
        (blank line)
          See logs/smartsort.log for details.
        (blank line)

    Args:
        exc: The DownloadsFolderError that was raised.
    """
    print(f"\n  \u2717  Unable to locate Downloads folder.\n")
    print(f"  Reason:")

    # Indent each line of the (potentially multi-line) exception message.
    for line in str(exc).splitlines():
        print(f"  {line}")

    print(f"\n  See logs/smartsort.log for details.\n")


# ---------------------------------------------------------------------------
# Guard
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    main()
