# AGENTS.md

## Current handoff (2026-07-30)

The project has been renamed and standardized as `steam-review-scraper`.

- Current version: `1.1.0` (release tag `v1.1.0`)
- Version source: `steam_review_scraper_version.py`
- Changelog: `CHANGELOG.md`
- Public/product name: `steam-review-scraper`
- Python modules use underscores because Python import names cannot contain hyphens:
  - `steam_review_scraper_core.py`
  - `steam_review_scraper_gui.py`
  - `steam_review_scraper_cli.py`
- Tests: `test_steam_review_scraper.py`
- PyInstaller specs:
  - `steam-review-scraper.spec`
  - `steam-review-scraper-cli.spec`
- Windows outputs:
  - `dist/steam-review-scraper.exe`
  - `dist/steam-review-scraper-cli.exe`
- GitHub Release assets:
  - `steam-review-scraper-vX.Y.Z.exe`
  - `steam-review-scraper-cli-vX.Y.Z.exe`
  - `SHA256SUMS.txt`
- Icon source: `steam-review-scraper.png`
- Windows executable icon: `steam-review-scraper.ico`
- User config: `steam-review-scraper-config.json`
- Default export name: `steam-review-scraper-{app_id}.{xlsx|csv|json}`
- `README.md` is bilingual Chinese/English and ready for a public repository.
- Legacy `scraper_config.json` is still accepted for migration compatibility.

Latest verification:

- `python test_steam_review_scraper.py`: 19 offline tests passed; 1 optional Steam network smoke test skipped by default.
- Both renamed PyInstaller builds succeeded.
- The packaged CLI successfully fetched one App ID 730 review and exported/read back Excel.
- The packaged GUI launched with the window title `steam-review-scraper`.
- GitHub Actions now provide CI, scheduled Steam network testing, and one-click releases from `main`.

GitHub release setup:

1. `.gitignore`, pinned dependency files, the MIT license, and all GitHub Actions workflows are present locally.
2. The preferred release path is **Actions → Build and publish release → Run workflow**, with `main` selected.
3. The release workflow reads `steam_review_scraper_version.py`, validates the version, extracts the matching bilingual section from `CHANGELOG.md`, runs tests, builds both Windows executables, renames them with the `v{version}` suffix, generates SHA-256 checksums, creates the matching tag, attests the artifacts, and publishes the GitHub Release with the changelog section as its description.
4. Release assets contain the two versioned executables and `SHA256SUMS.txt`; do not recreate the duplicate Windows x64 ZIP or custom labels that hide filenames.
5. Directly pushing a matching version tag such as `v1.1.0` remains supported.
6. Never reuse, move, or overwrite an existing release tag. Increase the project version and update `CHANGELOG.md` before the next release.
7. Do not commit `build/`, `dist/`, `reviews/`, `__pycache__/`, `.claude/`, or `steam-review-scraper-config.json`.

## Project overview

`steam-review-scraper` is a Python Steam review scraper with two user-facing interfaces:
- `steam_review_scraper_gui.py` — GUI version with tkinter
- `steam_review_scraper_cli.py` — CLI entry point (thin wrapper)

Both share `steam_review_scraper_core.py` as the single source of truth for API/processing logic.

## Running

```bash
# GUI version
python steam_review_scraper_gui.py

# CLI mode (headless)
python steam_review_scraper_cli.py --app-id 730 --max-reviews 100 -l schinese -o reviews.xlsx

# Or use the CLI .exe (built with console=True):
steam-review-scraper-cli.exe --app-id 730 --max-reviews 100 --quiet
```

## Dependencies

`requests`, `pandas`, `openpyxl` (Excel support). Install via:

```bash
pip install requests pandas openpyxl
```

## Architecture

### Key Functions (`steam_review_scraper_core.py`)

| Function | Purpose |
|----------|---------|
| `get_steam_reviews()` | Core scraper - handles pagination, retry, progress callbacks |
| `get_game_name()` | Lookup game name by App ID via Steam API |
| `search_games()` | Fuzzy search games by name via Steam storesearch API |
| `get_review_count()` | Get total review count for a game |
| `estimate_time()` | Calculate estimated scrape time based on settings |
| `save_reviews()` | Export to Excel/CSV/JSON with proper encoding |
| `clean_review_content()` | Strip null bytes and control characters from review text |

### SteamReviewApp Class Structure

```
SteamReviewApp
├── __init__()          # Setup root, log queue, stop event
├── _build_ui()         # All widget creation
├── _load_config()      # Load from steam-review-scraper-config.json
├── _save_config()      # Save to steam-review-scraper-config.json
├── _start_scrape()     # Entry point for scraping
├── _scrape_game()      # Single game scrape logic
├── _scrape_single_thread()   # Thread wrapper for single game
├── _batch_scrape_thread()    # Thread wrapper for batch mode
├── _lookup_game()      # Query game info + review count
├── _search_game()      # Fuzzy search by name
├── _stop_scrape()      # Set stop_event to cancel
├── _preview_data()     # Show data in Treeview popup
└── _poll_log_queue()   # Timer-based log queue consumer
```

### Threading Model

- **Main thread**: tkinter event loop
- **Scrape threads**: `_scrape_single_thread`, `_batch_scrape_thread`, `_search_game_thread`, `_lookup_game_thread`
- **Communication**: `log_queue` (Queue), `root.after()` for GUI updates
- **Cancellation**: `stop_event` (threading.Event) checked each loop iteration

## API Details

### Review API
```
GET https://store.steampowered.com/appreviews/{app_id}?json=1
Parameters:
  - filter: recent|updated|all|funny|votes
  - language: schinese|english|...|all
  - review_type: all|positive|negative
  - purchase_type: all|steam|non_steam
  - num_per_page: 1-100 (hard limit)
  - day_range: seconds (9223372036854775807 = all time)
  - cursor: '*' for first page, use returned cursor for next
Response: { success: 1, reviews: [...], query_summary: { total_reviews: N } }
```

### Game Name API
```
GET https://store.steampowered.com/api/appdetails?appids={app_id}
Response: { "app_id": { success: true, data: { name: "..." } } }
```

### Game Search API
```
GET https://store.steampowered.com/api/storesearch/?term={query}&l=schinese&cc=CN
Response: { total: N, items: [{ id: 526870, name: "幸福工厂" }, ...] }
```

### Review Count API
```
GET https://store.steampowered.com/appreviews/{app_id}?json=1
Parameters: same as review API but num_per_page=1
Response: query_summary.total_reviews = total count
```

## GUI version features

- Simplified Chinese and English display languages with in-app switching
- Proxy support (HTTP/HTTPS and SOCKS5): auto-detect Windows system proxy or manual input
- Language multi-select: all 30+ Steam languages, with quick-select buttons (全选/全不选/常用)
- "所有语言" checkbox: disables individual language checkboxes, uses API's native all-languages mode
- Review type (positive/negative/all), purchase type, filter type, sort direction, day range
- Sort direction: newest-first or oldest-first
- Auto-save: automatically saves to specified directory after scraping (no manual save button)
- Game name search: type game name to search, select from popup to auto-fill App ID
- URL App ID: paste Steam store URL (e.g. `https://store.steampowered.com/app/3669570/`) to auto-extract App ID
- Batch scraping: select .txt file with one App ID or URL per line, scrapes all sequentially
- Request settings: per_page (1-100), interval, jitter, retry_count, retry_interval
- Estimated time: queries review counts per selected language, calculates total pages × interval
- Column selection: choose which fields to scrape (作者ID, 评测内容, etc.)
- Real-time progress bar: shows percentage based on actual review count vs total expected
- Config persistence: saves settings to `steam-review-scraper-config.json`
- Preview window for scraped data (up to 200 rows)
- Stop button to cancel mid-scrape

## Config File Format (steam-review-scraper-config.json)

```json
{
  "proxy": "http://127.0.0.1:7890",
  "all_languages": false,
  "languages": ["schinese", "english"],
  "review_type": "全部",
  "purchase_type": "全部",
  "filter_type": "按发布时间",
  "sort_direction": "从最新开始",
  "day_range": "全部",
  "format": "Excel (.xlsx)",
  "save_dir": "C:\\Users\\...",
  "limit": "0",
  "per_page": "100",
  "interval": "5",
  "jitter": "3",
  "retry_count": "3",
  "retry_interval": "60",
  "batch_file": "",
  "selected_fields": ["作者ID", "评测内容", "好评/差评"]
}
```

## Gotchas

- `num_per_page` API hard limit is 100 — GUI Spinbox allows up to 100
- Estimated time for multi-language: queries each language's review count separately, sums pages
- "所有语言" mode: single API call, estimated time uses total_reviews directly (no multiplication)
- Large scrapes (1000+ reviews) will take 15+ minutes due to rate limiting
- CSV uses `utf_8_sig` encoding (BOM) to ensure Chinese characters display correctly in Excel
- Console version uses `input()` — cannot be run non-interactively without modification
- Multi-language scraping: API only accepts single language per request; GUI loops through selected languages and merges results
- Default request settings: interval=5s, jitter=3s, retry_count=3, retry_interval=60s
- Game search API returns Chinese game names by default (l=schinese, cc=CN)
- Internal fields (`作者ID`, `发布日期`) are always included for dedup even if user deselects them

## Error Handling Patterns

```python
# Exception hierarchy in get_steam_reviews():
requests.exceptions.Timeout → log + retry
requests.exceptions.ConnectionError → log + retry
requests.exceptions.ProxyError → log + retry
Exception (generic) → log + retry

# Each tracks consecutive_failures counter
# Resets to 0 on successful response
# Stops after exceeding retry_count
```

## Development conventions

- Follow Semantic Versioning. Update `steam_review_scraper_version.py` and `CHANGELOG.md` together for every release.
- Every user-visible change must be recorded in `CHANGELOG.md` under the target version before publishing.
- Every release section in `CHANGELOG.md` must contain both Chinese and English notes; the release workflow extracts that exact section for the GitHub Release description.
- Automatically update the project version whenever implementing a user-visible change after a release: use a patch bump for backward-compatible fixes, a minor bump for backward-compatible features, and a major bump for breaking changes.
- Documentation-only, CI-only, test-only, and internal development changes do not normally require a version bump.
- If the current version has not been released yet, keep new changes under that version unless the user explicitly requests a different release boundary.
- Release tags must exactly match `v{__version__}`; the release workflow rejects mismatches.
- For a one-click release, first push the intended release commit to `main` and wait for CI, then run **Build and publish release** manually from the Actions page with `main` selected.
- The one-click workflow must remain restricted to `main`; it automatically creates the version tag only after tests, packaging, checksum generation, and artifact attestation succeed.
- GitHub Release assets must use the names `steam-review-scraper-vX.Y.Z.exe` and `steam-review-scraper-cli-vX.Y.Z.exe`; local PyInstaller outputs keep their unversioned names.
- The About-tab update checker uses GitHub's latest-release API through `get_latest_github_release()` and must keep network work off the tkinter main thread.
- If the intended version tag already exists on another commit, stop and increase the project version. Never force-update a release tag.
- **每次修改 GUI 代码后必须重新打包 .exe**，否则用户拿到的还是旧版本
- GUI 打包: `pyinstaller "steam-review-scraper.spec"`
- CLI 打包: `pyinstaller "steam-review-scraper-cli.spec"`
- 图标转换 (Pillow): `python -c "from PIL import Image; img=Image.open('steam-review-scraper.png').resize((1024,1024),Image.Resampling.LANCZOS); img.save('steam-review-scraper.ico',format='ICO',sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])"`
- `steam-review-scraper.png` is the editable project and tkinter window icon; `steam-review-scraper.ico` is generated from it for both Windows executables.
- .exe 输出目录: `dist/`
- 测试时用 App ID 730 (CS2) 验证抓取功能是否正常
- 所有测试通过后再打包，避免浪费时间
- 中文界面，中文变量名用于输出列（如 '作者ID', '好评/差评'）
- 代理设置保存在 config 中，下次启动自动加载
- Windows 编码问题: 所有 print 输出前确保 `sys.stdout.reconfigure(encoding='utf-8')`
- Thread safety: use `self.root.after(0, lambda: ...)` to update GUI from threads
- Log updates: use `self._log()` which puts messages in queue, polled by timer

## File structure

```
steam_review_scraper_core.py   # 核心模块（共享逻辑）
steam_review_scraper_gui.py    # GUI 版本（界面）
steam_review_scraper_cli.py    # CLI 版本（入口）
steam_review_scraper_version.py # 版本号唯一来源
CHANGELOG.md               # 版本更新记录
steam-review-scraper.png       # 项目图标源文件和 tkinter 窗口图标
steam-review-scraper.ico       # 由 PNG 生成的 Windows 可执行文件图标
steam-review-scraper-config.json # 用户配置（自动生成）
dist/                     # 打包后的 .exe 文件
build/                    # PyInstaller 构建缓存
```

## Common Development Tasks

### Add new output column
1. Add field name to `all_fields` list in `_build_ui()` (line ~515)
2. Add extraction logic in `get_steam_reviews()` (line ~238-265)
3. Add to `selected_fields` default list

### Add new API endpoint
1. Create function at module level (e.g., `def get_new_data(...)`)
2. Follow pattern: accept `proxy` param, handle exceptions, return None on failure
3. Add GUI button/callback in `_build_ui()` and corresponding method

### Add new filter option
1. Add to constants dict (e.g., `FILTER_TYPES`, `REVIEW_TYPES`)
2. Add Combobox in `_build_ui()`
3. Add `_get_*_key()` method to convert display name to API value

## Testing

```bash
# 运行功能测试 (每次改完代码后必须运行)
python test_steam_review_scraper.py
```

### 测试覆盖范围

| 模块 | 测试项 |
|------|--------|
| `extract_app_id` | URL 解析、纯数字、空字符串 |
| `estimate_time` | 各种数量级的时间估算 |
| `clean_review_content` | null 字节和控制符清除 |
| `save_reviews` | Excel/CSV/JSON 三种格式保存 |
| `get_game_name` | 有效 ID 查询、无效 ID 返回 None |
| `search_games` | 游戏名搜索、无结果返回空列表 |
| `get_review_count` | 评测数量查询 |
| `get_steam_reviews` | 核心抓取、字段选择 |

### 测试注意事项
- 测试使用 App ID 730 (CS2) 验证 API 连通性
- 每次测试约需 30 秒（API 间隔）
- 测试失败时会返回 exit code 1，可用于 CI 脚本
