# 更新日志 / Changelog

`steam-review-scraper` 的所有重要变更都会记录在此文件中。

All notable changes to `steam-review-scraper` are documented in this file.

本项目遵循[语义化版本](https://semver.org/lang/zh-CN/)。

This project follows [Semantic Versioning](https://semver.org/).

## [1.1.3] - 2026-11-30

### 中文

#### 修复

- CLI 兼容旧配置里的「按点赞数」，并在帮助中说明 `--filter votes` 使用 Steam 的加权有用度。
- 更新中英 README 和项目维护说明，补充新版评测接口和 CLI 源码用法。

### English

#### Fixed

- Restored CLI compatibility with legacy Helpful Votes settings and documented Steam's weighted helpfulness sort in CLI help.
- Updated the bilingual README and maintainer notes for the new reviews API and running the CLI from source.

## [1.1.2] - 2026-11-30

### 中文

#### 修复

- 评测计数和分页抓取迁移到 Steamworks 的 GetAppReviews 接口，公开评测可免 API Key 抓取。
- 数量估算使用当前评测筛选条件，并区分查询失败与零条评测。
- 日期范围适用于所有抓取排序。原「按点赞数」选项使用 Steam 的加权有用度排序，界面名称同步调整。
- 旧配置中的无效单次请求数量会恢复为 100 条。

### English

#### Fixed

- Migrated review counts and pagination to the Steamworks GetAppReviews API, which supports public reviews without an API key.
- Review estimates respect the active filters and report lookup failures as unavailable.
- Date ranges apply to all scrape sort modes. The former Helpful Votes option now uses Steam's weighted helpfulness sort and is labeled accordingly.
- Invalid saved page sizes reset to the default of 100 reviews.

## [1.1.1] - 2026-07-30

### 中文

#### 变更

- 后续 GitHub Release 仅提供 GUI 版本，不再打包或发布 CLI 可执行文件。
- Release 资产调整为 `steam-review-scraper-vX.Y.Z.exe` 和 `SHA256SUMS.txt`。

### English

#### Changed

- Future GitHub Releases provide the GUI build only; the CLI executable is no longer packaged or released.
- Release assets are now limited to `steam-review-scraper-vX.Y.Z.exe` and `SHA256SUMS.txt`.

## [1.1.0] - 2026-07-30

### 中文

#### 新增

- 图形界面支持简体中文和 English，可在软件内切换显示语言。
- 命令行版本新增 `--ui-language zh-CN|en`，帮助、日志和错误信息均可切换语言。
- 新增符合 Steam 评测抓取主题的项目图标，并应用到 Windows GUI、CLI 可执行文件和应用窗口。

#### 变更

- GitHub Release 的发布说明现在直接取自当前版本的中英双语更新日志。
- 将 `actions/upload-artifact` 升级到 v6，以使用 Node.js 24 并消除 Node.js 20 弃用警告。

### English

#### Added

- Added Simplified Chinese and English display languages to the graphical interface, switchable from within the application.
- Added `--ui-language zh-CN|en` to the CLI for localized help, logs, and error messages.
- Added a project icon inspired by Steam review collection and applied it to the Windows GUI and CLI executables and application windows.

#### Changed

- GitHub Release descriptions are now taken directly from the current version's bilingual changelog section.
- Upgraded `actions/upload-artifact` to v6 to use Node.js 24 and remove the Node.js 20 deprecation warning.

## [1.0.1] - 2026-07-30

### 中文

#### 新增

- 在“关于”页新增手动检查更新功能。软件会比较当前版本与 GitHub 最新 Release，并在有新版本时显示下载按钮。

#### 变更

- Release 可执行文件改用更清晰的版本化名称：`steam-review-scraper-vX.Y.Z.exe` 和 `steam-review-scraper-cli-vX.Y.Z.exe`。
- GitHub Releases 不再包含重复的 Windows x64 ZIP 包，也不再用自定义标签隐藏真实文件名。

### English

#### Added

- Added a manual update checker to the About tab. It compares the running version with the latest GitHub Release and shows a download button when a newer version is available.

#### Changed

- Release executables now use clear versioned names: `steam-review-scraper-vX.Y.Z.exe` and `steam-review-scraper-cli-vX.Y.Z.exe`.
- Removed the duplicate Windows x64 ZIP package and custom asset labels from GitHub Releases.

## [1.0.0] - 2026-07-30

### 中文

#### 新增

- 提供中文 tkinter 图形界面和独立的无界面 CLI。
- 支持通过 App ID 或商店链接抓取 Steam 用户评测，并使用游标分页。
- 支持游戏名称搜索、游戏信息查询和评测数量估算。
- 支持多语言抓取，以及评测类型、购买方式、时间范围、筛选方式和排序控制。
- 支持 HTTP/HTTPS 代理和 Windows 系统代理检测。
- 支持配置请求间隔、随机抖动、失败重试、任务取消和进度显示。
- 支持单游戏抓取和文本文件批量任务。
- 支持增量更新和中断任务续抓。
- 支持选择导出字段，并导出 Excel、CSV 和 JSON。
- 支持持久化用户配置和软件内数据预览。
- 新增“关于”页，展示项目、版本、开发者、使用模型和开发软件信息。
- 对 Steam API 每次请求最多返回 100 条评测的限制提供明确校验和软件内说明。
- 提供离线自动化测试和可选的 Steam API 联网冒烟测试。
- 使用 PyInstaller 打包 Windows GUI 和 CLI。
- 提供 GitHub Actions 持续集成、定时联网测试、标签发布、SHA-256 校验和构建来源证明。
- 支持从 GitHub Actions 页面一键读取版本、创建标签并发布 Release。

### English

#### Added

- Added a Chinese tkinter GUI and a separate headless CLI.
- Added Steam review collection by App ID or store URL with cursor-based pagination.
- Added game-name search, game lookup, and review-count estimation.
- Added multi-language collection with review, purchase, date-range, filter, and sort controls.
- Added HTTP/HTTPS proxy support and Windows system-proxy detection.
- Added configurable request intervals, jitter, retries, cancellation, and progress reporting.
- Added single-game and text-file batch scraping.
- Added incremental updates and interrupted-job continuation.
- Added selectable output fields and Excel, CSV, and JSON exports.
- Added persistent user configuration and an in-app data preview.
- Added an About tab with project, version, developer, model, and development-tool information.
- Added clear validation and an in-app explanation for Steam's 100-reviews-per-request API limit.
- Added offline automated tests and an optional Steam API network smoke test.
- Added Windows GUI and CLI packaging with PyInstaller.
- Added GitHub Actions for CI, scheduled network testing, tag-driven releases, SHA-256 checksums, and build provenance attestations.
- Added one-click releases from the GitHub Actions page, including automatic version detection and tag creation.

[1.1.2]: https://github.com/jiantoucn/steam-review-scraper/compare/v1.1.1...v1.1.2
[1.1.1]: https://github.com/jiantoucn/steam-review-scraper/compare/v1.1.0...v1.1.1
[1.1.0]: https://github.com/jiantoucn/steam-review-scraper/compare/v1.0.1...v1.1.0
[1.0.1]: https://github.com/jiantoucn/steam-review-scraper/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/jiantoucn/steam-review-scraper/releases/tag/v1.0.0
