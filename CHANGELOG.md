# Changelog

All notable changes to `steam-review-scraper` will be documented in this file.

The project follows [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-07-30

### Added

- Chinese tkinter GUI and a separate headless CLI.
- Steam review collection by App ID or store URL with cursor-based pagination.
- Game-name search, game lookup, and review-count estimation.
- Multi-language collection with review, purchase, date-range, filter, and sort controls.
- HTTP/HTTPS proxy support and Windows system-proxy detection.
- Configurable request intervals, jitter, retries, cancellation, and progress reporting.
- Single-game and text-file batch scraping.
- Incremental updates and interrupted-job continuation.
- Selectable output fields and Excel, CSV, and JSON exports.
- Persistent user configuration and an in-app data preview.
- An About tab with project, version, developer, model, and development-tool information.
- Clear validation and an in-app explanation for Steam's 100-reviews-per-request API limit.
- Offline automated tests and an optional Steam API network smoke test.
- Windows GUI and CLI packaging with PyInstaller.
- GitHub Actions for CI, scheduled network testing, tag-driven releases, SHA-256 checksums, and build provenance attestations.
- One-click releases from the GitHub Actions page, including automatic version detection and tag creation.

[1.0.0]: https://github.com/jiantoucn/steam-review-scraper/releases/tag/v1.0.0
