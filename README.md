# steam-review-scraper

<p align="center">
  <img src="steam-review-scraper.png" width="144" alt="steam-review-scraper icon">
</p>

[![CI](https://github.com/jiantoucn/steam-review-scraper/actions/workflows/ci.yml/badge.svg)](https://github.com/jiantoucn/steam-review-scraper/actions/workflows/ci.yml)
[![Steam network smoke test](https://github.com/jiantoucn/steam-review-scraper/actions/workflows/network-smoke.yml/badge.svg)](https://github.com/jiantoucn/steam-review-scraper/actions/workflows/network-smoke.yml)

[中文](#中文) | [English](#english)

一个带有图形界面和命令行界面的 Steam 用户评测抓取工具。支持多语言、筛选、批量任务、代理、增量更新，以及 Excel、CSV 和 JSON 导出。

An unofficial Steam user review scraper with both GUI and CLI interfaces. It supports multiple languages, filters, batch jobs, proxies, incremental updates, and Excel, CSV, or JSON exports.

> [!NOTE]
> 本项目与 Valve 或 Steam 无关联。请合理设置请求间隔，并遵守 Steam 的相关条款。
>
> This project is not affiliated with Valve or Steam. Use reasonable request intervals and follow Steam's applicable terms.

---

## 中文

### 功能

- tkinter 中英双语图形界面，可在软件内切换语言，无需命令行操作
- CLI 支持 `--ui-language zh-CN|en` 切换帮助、日志和错误信息语言
- 根据 App ID、商店链接或游戏名称定位游戏
- 支持 Steam 的 30 多种评测语言
- 支持好评/差评、购买方式、时间范围和排序筛选
- 支持单游戏抓取和文本文件批量任务
- 支持 HTTP、HTTPS 代理及 Windows 系统代理检测
- 支持请求间隔、随机抖动、失败重试和随时停止
- 支持增量更新和中断任务续抓
- 支持选择需要导出的字段
- 自动导出 Excel、CSV 或 JSON
- 提供实时日志、进度和最多 200 行的数据预览
- 可在“关于”页检查 GitHub Releases 中的新版本并前往下载

### 下载

普通用户建议从仓库的 [Releases](../../releases) 页面下载：

当前版本：`v1.1.0`

- `steam-review-scraper-vX.Y.Z.exe`：图形界面版本
- `steam-review-scraper-cli-vX.Y.Z.exe`：命令行版本
- `SHA256SUMS.txt`：发布文件的 SHA-256 校验值

### 从源码运行

需要 Python 3.11 或更高版本。

```bash
python -m pip install -r requirements.txt
```

启动图形界面：

```bash
python steam_review_scraper_gui.py
```

使用命令行抓取 100 条 CS2 简体中文评测：

```bash
python steam_review_scraper_cli.py \
  --app-id 730 \
  --max-reviews 100 \
  --language schinese \
  --output reviews.xlsx
```

也可以直接传入 Steam 商店链接：

```bash
python steam_review_scraper_cli.py \
  --app-id "https://store.steampowered.com/app/730/" \
  --max-reviews 100
```

查看所有命令行参数：

```bash
python steam_review_scraper_cli.py --help
```

### 常用 CLI 示例

仅抓取差评并导出 CSV：

```bash
python steam_review_scraper_cli.py \
  --app-id 730 \
  --review-type negative \
  --format csv \
  --output reviews.csv
```

仅导出指定字段：

```bash
python steam_review_scraper_cli.py \
  --app-id 730 \
  --max-reviews 200 \
  --fields "评测内容,好评/差评,发布日期,点赞数"
```

使用代理：

```bash
python steam_review_scraper_cli.py \
  --app-id 730 \
  --proxy http://127.0.0.1:7890
```

默认输出目录为程序旁边的 `reviews/`，默认文件名格式为：

```text
steam-review-scraper-{app_id}.{xlsx|csv|json}
```

### 测试

默认测试完全离线，不依赖 Steam API：

```bash
python test_steam_review_scraper.py
```

如需额外运行 Steam API 网络冒烟测试：

```powershell
$env:RUN_STEAM_NETWORK_TESTS = "1"
python test_steam_review_scraper.py
```

### 打包

安装固定版本的运行和构建依赖：

```bash
python -m pip install -r requirements-build.txt
```

构建 Windows 图形界面和命令行程序：

```bash
python -m PyInstaller --clean --noconfirm steam-review-scraper.spec
python -m PyInstaller --clean --noconfirm steam-review-scraper-cli.spec
```

构建结果位于 `dist/`。

### 自动化测试与发布

仓库包含三套 GitHub Actions：

- `CI`：每次推送到 `main` 或创建 Pull Request 时，在 Python 3.11、3.12 和 3.13 上运行离线测试。
- `Steam network smoke test`：每周一运行一次，也可以在 Actions 页面手动运行。
- `Build and publish release`：点击一次即可自动读取项目版本、提取对应的中英双语更新日志、创建标签、测试、构建两个 Windows 程序、添加版本号后缀、生成 SHA-256 校验值，并发布到 Releases；也兼容手动推送版本标签。

推荐的一键发布方式：

1. 确认 `main` 分支中的版本号和 `CHANGELOG.md` 已更新并推送。
2. 打开仓库的 **Actions** 页面。
3. 选择 **Build and publish release**。
4. 点击 **Run workflow**，分支保持为 `main`，再次点击绿色的 **Run workflow**。

工作流会自动读取 `steam_review_scraper_version.py`，从 `CHANGELOG.md` 提取同版本的中英双语段落作为 Release 说明，创建相应的版本标签并发布 Release。已有版本不会被覆盖；发布新版本前必须先更新代码版本和 `CHANGELOG.md`。

### 项目结构

```text
steam_review_scraper_core.py    核心 API、处理、导出和 CLI 逻辑
steam_review_scraper_gui.py     tkinter 图形界面
steam_review_scraper_cli.py     CLI 入口
steam_review_scraper_version.py 项目版本号的唯一来源
test_steam_review_scraper.py    离线测试和可选网络测试
steam-review-scraper.spec       GUI PyInstaller 配置
steam-review-scraper-cli.spec   CLI PyInstaller 配置
steam-review-scraper.png        项目图标源文件和软件内窗口图标
steam-review-scraper.ico        由 PNG 生成的 Windows 可执行文件图标
requirements.txt                固定版本的运行依赖
requirements-build.txt          固定版本的打包依赖
CHANGELOG.md                    版本更新记录
.github/workflows/              自动测试、联网测试和发布流程
```

用户设置保存在 `steam-review-scraper-config.json`。该文件可能包含本地路径或代理地址，不建议提交到公开仓库。

### 许可证

本项目使用 [MIT License](LICENSE)。

---

## English

### Features

- Bilingual Simplified Chinese and English tkinter GUI with in-app language switching and no command-line knowledge required
- CLI localization via `--ui-language zh-CN|en` for help, logs, and errors
- Resolve games by App ID, store URL, or game-name search
- Support for more than 30 Steam review languages
- Review type, purchase type, date range, filter, and sort controls
- Single-game and text-file batch jobs
- HTTP and HTTPS proxy support with Windows system proxy detection
- Configurable request interval, jitter, retry policy, and cancellation
- Incremental updates and interrupted-job continuation
- Selectable export fields
- Automatic Excel, CSV, and JSON export
- Live logs, progress reporting, and a preview of up to 200 rows
- Check GitHub Releases for updates from the About tab and open the download page

### Download

Most users should download a prebuilt binary from [Releases](../../releases):

Current version: `v1.1.0`

- `steam-review-scraper-vX.Y.Z.exe`: graphical interface
- `steam-review-scraper-cli-vX.Y.Z.exe`: command-line interface
- `SHA256SUMS.txt`: SHA-256 checksums for the release files

### Run from source

Python 3.11 or newer is required.

```bash
python -m pip install -r requirements.txt
```

Launch the GUI:

```bash
python steam_review_scraper_gui.py
```

Fetch 100 Simplified Chinese reviews for CS2:

```bash
python steam_review_scraper_cli.py \
  --app-id 730 \
  --max-reviews 100 \
  --language schinese \
  --output reviews.xlsx
```

You can also pass a Steam store URL:

```bash
python steam_review_scraper_cli.py \
  --app-id "https://store.steampowered.com/app/730/" \
  --max-reviews 100
```

Show every CLI option:

```bash
python steam_review_scraper_cli.py --help
```

### CLI examples

Export only negative reviews to CSV:

```bash
python steam_review_scraper_cli.py \
  --app-id 730 \
  --review-type negative \
  --format csv \
  --output reviews.csv
```

Export selected fields:

```bash
python steam_review_scraper_cli.py \
  --app-id 730 \
  --max-reviews 200 \
  --fields "评测内容,好评/差评,发布日期,点赞数"
```

Use a proxy:

```bash
python steam_review_scraper_cli.py \
  --app-id 730 \
  --proxy http://127.0.0.1:7890
```

The default output directory is `reviews/` beside the application. Default filenames use:

```text
steam-review-scraper-{app_id}.{xlsx|csv|json}
```

### Tests

The default suite is fully offline:

```bash
python test_steam_review_scraper.py
```

To include the optional Steam API smoke test:

```powershell
$env:RUN_STEAM_NETWORK_TESTS = "1"
python test_steam_review_scraper.py
```

### Build

Install the pinned runtime and build dependencies:

```bash
python -m pip install -r requirements-build.txt
```

Build both Windows applications:

```bash
python -m PyInstaller --clean --noconfirm steam-review-scraper.spec
python -m PyInstaller --clean --noconfirm steam-review-scraper-cli.spec
```

Build outputs are written to `dist/`.

### Automated testing and releases

The repository includes three GitHub Actions workflows:

- `CI` runs the offline suite on Python 3.11, 3.12, and 3.13 for pushes to `main` and pull requests.
- `Steam network smoke test` runs every Monday and can also be started manually.
- `Build and publish release` is a one-click workflow that reads the project version, extracts its bilingual changelog section, creates the tag, tests and builds both Windows applications, adds version suffixes, generates SHA-256 checksums, and publishes a Release. Pushing a version tag manually remains supported.

Recommended one-click release:

1. Ensure the version and `CHANGELOG.md` on `main` are updated and pushed.
2. Open the repository's **Actions** page.
3. Select **Build and publish release**.
4. Click **Run workflow**, keep `main` selected, and click the green **Run workflow** button.

The workflow reads `steam_review_scraper_version.py`, uses the matching bilingual section from `CHANGELOG.md` as the Release description, creates the matching version tag, and publishes the Release. Existing releases are not overwritten; update the project version and `CHANGELOG.md` before publishing another version.

### Project layout

```text
steam_review_scraper_core.py    Shared API, processing, export, and CLI logic
steam_review_scraper_gui.py     tkinter GUI
steam_review_scraper_cli.py     CLI entry point
steam_review_scraper_version.py Single source of truth for the project version
test_steam_review_scraper.py    Offline tests and optional network smoke test
steam-review-scraper.spec       GUI PyInstaller configuration
steam-review-scraper-cli.spec   CLI PyInstaller configuration
steam-review-scraper.png        Project icon source and in-app window icon
steam-review-scraper.ico        Windows executable icon generated from the PNG
requirements.txt                Pinned runtime dependencies
requirements-build.txt          Pinned packaging dependencies
CHANGELOG.md                    Release history
.github/workflows/              CI, network smoke test, and release workflows
```

User settings are stored in `steam-review-scraper-config.json`. It may contain local paths or proxy addresses and should not be committed to a public repository.

### Contributing

Issues and pull requests are welcome. Please run the offline test suite before submitting changes.

### License

This project is licensed under the [MIT License](LICENSE).
