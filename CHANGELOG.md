# Changelog

All notable changes to SmartSort are documented here.

This project adheres to [Semantic Versioning](https://semver.org/) and
[Conventional Commits](https://www.conventionalcommits.org/).

---

## [Unreleased]

Changes that are staged and ready for the next release.

---

## [0.1.0] — In Development

### Added

- **Project structure** — `src/smartsort/` package layout following Python
  packaging standards, with `pyproject.toml`, `requirements.txt`, `LICENSE`,
  and `.gitignore`.
- **Logging infrastructure** — `logging_config.py` with dual handlers:
  file (DEBUG) and console (WARNING), named child loggers per module.
- **Configuration** — `config.py` with `Category` StrEnum (15 categories,
  96 extensions) and all application constants.
- **Custom exceptions** — `exceptions.py` with a typed hierarchy:
  `SmartSortError → DownloadsFolderError → {NotFound, NotDirectory,
  Permission, InvalidHome}`. Each exception carries the relevant `Path`
  as an attribute for programmatic inspection.
- **Downloads detection** — `detector.py` with `DownloadsDetector` class:
  - Injectable `home_dir` for zero-patch testability
  - Cross-platform: standard `~/Downloads` + Linux XDG fallback
  - Validates existence, is-directory, and read permission
  - Full DEBUG/INFO/ERROR logging at every step
- **Utility helpers** — `utils.py` with `get_category()`,
  `resolve_destination()`, and a thin `get_downloads_folder()` wrapper.
- **Organizer engine** — `organizer.py` with `Organizer` class and
  `OrganizeResult` dataclass (pipeline: validate → scan → move → report).
- **CLI entry point** — `main.py` with clean ✓/✗ formatted output and
  `SystemExit(1)` on fatal errors.
- **Unit and integration tests** — 85 tests across three modules:
  - `test_detector.py` — 42 tests (exception hierarchy, home validation,
    happy path, all failure modes, XDG fallback, logging)
  - `test_organizer.py` — 18 tests
  - `test_utils.py` — 25 tests
  - Total coverage: **98%**
- **CI pipeline** — `.github/workflows/ci.yml` running on
  Ubuntu + Windows + macOS × Python 3.12 + 3.13.
- **Project branding** — `assets/logo.png`, `assets/banner.png`.
- **README** — Banner, badges, Problem/Solution framing, architecture
  overview, detection strategy table, error handling table.

---

## Future Milestones

| Milestone | Feature |
|---|---|
| 3 | File discovery — list all files in Downloads |
| 4 | Extension categorization |
| 5 | Create destination directories |
| 6 | Move files safely |
| 7 | Handle duplicate filenames |
| 8 | Logging and run summary |
| 9 | Testing and documentation |
| 10 | v1.0.0 release |

---

## Version History

| Version | Date | Notes |
|---|---|---|
| 0.1.0 | In Development | Initial project setup and Downloads detection |
