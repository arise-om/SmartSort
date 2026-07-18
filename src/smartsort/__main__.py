"""
__main__.py — Makes the smartsort package directly runnable.

Allows `python -m smartsort` in addition to `python main.py`.
This is the convention for installable Python CLI tools.

Usage:
    python -m smartsort
    smartsort          (after pip install -e .)
"""

from __future__ import annotations

from smartsort.logging_config import get_logger  # noqa: F401

# Import main from the project root's main.py is not ideal for a package.
# The package exposes its own entry point here, keeping it self-contained.


def main() -> None:
    """Package-level entry point (mirrors main.py logic)."""
    import sys
    from pathlib import Path

    # Ensure src/ on path when invoked as `python -m smartsort`
    src_path = Path(__file__).parents[2]
    if str(src_path) not in sys.path:
        sys.path.insert(0, str(src_path))

    # Delegate to the top-level main module
    project_root = Path(__file__).parents[3]
    sys.path.insert(0, str(project_root))

    from main import main as _main  # type: ignore[import]

    _main()


if __name__ == "__main__":
    main()
