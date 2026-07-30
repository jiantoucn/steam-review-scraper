# steam-review-scraper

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

- tkinter 中文图形界面，无需命令行操作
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

### 下载

普通用户建议从仓库的 [Releases](../../releases) 页面下载：

- `steam-review-scraper.exe`：图形界面版本
- `steam-review-scraper-cli.exe`：命令行版本

### 从源码运行

需要 Python 3.11 或更高版本。

```bash
python -m pip install requests pandas openpyxl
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

安装 PyInstaller：

```bash
python -m pip install pyinstaller
```

构建 Windows 图形界面和命令行程序：

```bash
python -m PyInstaller --clean --noconfirm steam-review-scraper.spec
python -m PyInstaller --clean --noconfirm steam-review-scraper-cli.spec
```

构建结果位于 `dist/`。

### 项目结构

```text
steam_review_scraper_core.py    核心 API、处理、导出和 CLI 逻辑
steam_review_scraper_gui.py     tkinter 图形界面
steam_review_scraper_cli.py     CLI 入口
test_steam_review_scraper.py    离线测试和可选网络测试
steam-review-scraper.spec       GUI PyInstaller 配置
steam-review-scraper-cli.spec   CLI PyInstaller 配置
steam-review-scraper.ico        Windows 程序图标
```

用户设置保存在 `steam-review-scraper-config.json`。该文件可能包含本地路径或代理地址，不建议提交到公开仓库。

---

## English

### Features

- Chinese tkinter GUI with no command-line knowledge required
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

### Download

Most users should download a prebuilt binary from [Releases](../../releases):

- `steam-review-scraper.exe`: graphical interface
- `steam-review-scraper-cli.exe`: command-line interface

### Run from source

Python 3.11 or newer is required.

```bash
python -m pip install requests pandas openpyxl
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

Install PyInstaller:

```bash
python -m pip install pyinstaller
```

Build both Windows applications:

```bash
python -m PyInstaller --clean --noconfirm steam-review-scraper.spec
python -m PyInstaller --clean --noconfirm steam-review-scraper-cli.spec
```

Build outputs are written to `dist/`.

### Project layout

```text
steam_review_scraper_core.py    Shared API, processing, export, and CLI logic
steam_review_scraper_gui.py     tkinter GUI
steam_review_scraper_cli.py     CLI entry point
test_steam_review_scraper.py    Offline tests and optional network smoke test
steam-review-scraper.spec       GUI PyInstaller configuration
steam-review-scraper-cli.spec   CLI PyInstaller configuration
steam-review-scraper.ico        Windows application icon
```

User settings are stored in `steam-review-scraper-config.json`. It may contain local paths or proxy addresses and should not be committed to a public repository.

### Contributing

Issues and pull requests are welcome. Please run the offline test suite before submitting changes.

### License

No open-source license has been selected yet. Add a license before accepting external contributions or publishing reusable distributions.
