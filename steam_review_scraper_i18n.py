"""Shared user-interface translations for steam-review-scraper.

Business data keeps its existing Chinese column names as a stable internal
schema.  The mappings in this module are presentation-only.
"""

DEFAULT_LOCALE = "zh-CN"
SUPPORTED_LOCALES = ("zh-CN", "en")


TRANSLATIONS = {
    "zh-CN": {
        "invalid_version": "无效的版本号: {value}",
        "per_page_integer": "每次请求数量必须为整数",
        "per_page_range": "每次请求数量必须在 1 到 {maximum} 之间（Steam API 单次上限为 {maximum}）",
        "time_unknown": "未知",
        "time_seconds": "约 {seconds} 秒",
        "time_minutes": "约 {minutes} 分钟",
        "time_hours_minutes": "约 {hours} 小时 {minutes} 分钟",
        "invalid_app_id_core": "app_id 必须是纯数字",
        "negative_max_reviews": "max_reviews 不能为负数",
        "unsupported_output_format": "不支持的输出格式: {fmt}",
        "log_start": "[开始] 抓取游戏 {app_id}，语言: {language}",
        "log_stopped": "[停止] 用户已取消抓取。",
        "log_target_reached": "[完成] 已达到目标数量。",
        "http_rate_limited": "HTTP 429 被限流，请求过于频繁",
        "http_forbidden": "HTTP 403 被拒绝，可能需要代理",
        "review_api_invalid_json": "评测接口返回了非 JSON 内容（HTTP 200）",
        "review_api_invalid_response": "评测接口返回的 JSON 缺少有效的评测响应",
        "log_no_more_reviews": "[完成] 无更多评论。",
        "log_cutoff_reached": "[截止] 已到达已有数据，停止抓取。",
        "log_progress_total": "[进度] 已抓取 {count} / {total} 条 ({percent}%)",
        "log_progress": "[进度] 已抓取 {count} 条",
        "log_cursor_unchanged": "[结束] 游标未更新。",
        "log_timeout": "[错误] 请求超时 ({failures}/{retries})",
        "log_too_many_timeouts": "[错误] 超时次数过多，停止。",
        "log_retry_wait": "[等待] {seconds} 秒后重试...",
        "log_proxy_error": "[错误] 代理错误 ({failures}/{retries}): {error}",
        "log_too_many_proxy_errors": "[错误] 代理错误次数过多，停止。",
        "log_connection_error": "[错误] 连接失败 ({failures}/{retries}): {error}",
        "log_too_many_connection_errors": "[错误] 连接失败次数过多，停止。",
        "log_unexpected_error": "[错误] 异常 ({failures}/{retries}): {error_type}: {error}",
        "log_too_many_errors": "[错误] 失败次数过多，停止。",
        "cli_description": "steam-review-scraper - Steam 评测抓取工具",
        "cli_example": "示例: python steam_review_scraper_cli.py --app-id 730 --max-reviews 100 -l schinese -o reviews.xlsx",
        "cli_help_ui_language": "界面和输出语言 (默认: zh-CN)",
        "cli_help_app_id": "Steam App ID 或 Steam 商店 URL",
        "cli_help_max_reviews": "最大抓取数量 (0=全部，默认: 0)",
        "cli_help_output": "输出文件路径 (默认: steam-review-scraper-{{app_id}}.{{fmt}})",
        "cli_help_format": "输出格式 (默认: xlsx)",
        "cli_help_language": "Steam 语言代码，如 schinese/english/all (默认: all)",
        "cli_help_review_type": "评测类型 (默认: all)",
        "cli_help_purchase_type": "购买类型 (默认: all)",
        "cli_help_filter": "抓取顺序（默认 recent，votes 使用 Steam 的加权有用度）",
        "cli_help_day_range": "时间范围（天），如 7/30/90/180/365 (默认: 全部)",
        "cli_help_sort": "排序方向 (默认: desc)",
        "cli_help_per_page": "每次请求数量 1-100 (默认: 100)",
        "cli_help_interval": "请求间隔秒数 (默认: 5.0)",
        "cli_help_jitter": "间隔浮动秒数 (默认: 3.0)",
        "cli_help_retry_count": "最大重试次数 (默认: 3)",
        "cli_help_retry_interval": "重试间隔秒数 (默认: 60.0)",
        "cli_help_proxy": "代理地址，如 http://127.0.0.1:7890",
        "cli_help_fields": '抓取字段，逗号分隔，如 "评测内容,好评/差评,发布日期" (默认: 全部字段)',
        "cli_help_config": "从配置文件加载默认值 (JSON)",
        "cli_help_quiet": "静默模式：只输出最终结果",
        "cli_help_incremental": "增量更新：只抓取比已有文件新的评测（适合完整数据集快速更新）",
        "cli_help_resume": "断点续抓，重新抓取并与已有文件合并去重",
        "cli_modes_mutually_exclusive": "[错误] --incremental 和 --resume 不能同时使用",
        "cli_config_failed": "[错误] 配置文件加载失败: {error}",
        "cli_invalid_app_id": "[错误] 无效的 App ID: {value}",
        "cli_unknown_fields": "[警告] 未知字段: {fields}",
        "mode_resume": "续抓",
        "mode_incremental": "增量",
        "cli_check_existing": "[{mode}] 检查已有文件...",
        "cli_incremental_cutoff": "[增量] 已有数据截止于: {cutoff}，只抓取此日期之后的新评测",
        "cli_loaded_existing": "[{mode}] 已加载 {count} 条旧数据 (最早: {oldest})",
        "cli_load_existing_failed": "[警告] 无法加载已有文件: {error}，改为全量抓取",
        "cli_no_existing": "[{mode}] 无已有文件，改为全量抓取",
        "cli_stopping": "[停止] 正在停止...",
        "cli_merged": "[{mode}] 新增 {added} 条，合并后共 {total} 条",
        "cli_no_older": "[完成] 未发现更旧的评测，无需续抓。",
        "cli_no_new": "[完成] 已是最新，无新增评测。",
        "cli_saved": "[完成] 共保存 {count} 条评测到文件: {path}",
        "cli_save_failed": "[错误] 保存失败: {error_type}: {error}",
        "cli_no_data": "[失败] 未抓取到任何数据。",
    },
    "en": {
        "invalid_version": "Invalid version: {value}",
        "per_page_integer": "Reviews per request must be an integer",
        "per_page_range": "Reviews per request must be between 1 and {maximum} (Steam API limit: {maximum})",
        "time_unknown": "Unknown",
        "time_seconds": "About {seconds} seconds",
        "time_minutes": "About {minutes} minutes",
        "time_hours_minutes": "About {hours} hours {minutes} minutes",
        "invalid_app_id_core": "app_id must contain digits only",
        "negative_max_reviews": "max_reviews cannot be negative",
        "unsupported_output_format": "Unsupported output format: {fmt}",
        "log_start": "[Start] Scraping game {app_id}, language: {language}",
        "log_stopped": "[Stopped] Scraping was cancelled by the user.",
        "log_target_reached": "[Complete] Target review count reached.",
        "http_rate_limited": "HTTP 429 rate limited; requests are too frequent",
        "http_forbidden": "HTTP 403 forbidden; a proxy may be required",
        "review_api_invalid_json": "The reviews API returned non-JSON content (HTTP 200)",
        "review_api_invalid_response": "The reviews API JSON did not contain a valid review response",
        "log_no_more_reviews": "[Complete] No more reviews.",
        "log_cutoff_reached": "[Cutoff] Existing data reached; stopping.",
        "log_progress_total": "[Progress] Scraped {count} / {total} reviews ({percent}%)",
        "log_progress": "[Progress] Scraped {count} reviews",
        "log_cursor_unchanged": "[End] Pagination cursor did not change.",
        "log_timeout": "[Error] Request timed out ({failures}/{retries})",
        "log_too_many_timeouts": "[Error] Too many timeouts; stopping.",
        "log_retry_wait": "[Waiting] Retrying in {seconds} seconds...",
        "log_proxy_error": "[Error] Proxy error ({failures}/{retries}): {error}",
        "log_too_many_proxy_errors": "[Error] Too many proxy errors; stopping.",
        "log_connection_error": "[Error] Connection failed ({failures}/{retries}): {error}",
        "log_too_many_connection_errors": "[Error] Too many connection failures; stopping.",
        "log_unexpected_error": "[Error] Unexpected error ({failures}/{retries}): {error_type}: {error}",
        "log_too_many_errors": "[Error] Too many failures; stopping.",
        "cli_description": "steam-review-scraper - Steam review scraper",
        "cli_example": "Example: python steam_review_scraper_cli.py --app-id 730 --max-reviews 100 -l english -o reviews.xlsx",
        "cli_help_ui_language": "Interface and output language (default: zh-CN)",
        "cli_help_app_id": "Steam App ID or Steam store URL",
        "cli_help_max_reviews": "Maximum reviews to scrape (0=all, default: 0)",
        "cli_help_output": "Output path (default: steam-review-scraper-{{app_id}}.{{fmt}})",
        "cli_help_format": "Output format (default: xlsx)",
        "cli_help_language": "Steam language code, such as schinese/english/all (default: all)",
        "cli_help_review_type": "Review type (default: all)",
        "cli_help_purchase_type": "Purchase type (default: all)",
        "cli_help_filter": "Fetch order (default: recent, votes uses Steam's weighted helpfulness)",
        "cli_help_day_range": "Time range in days, such as 7/30/90/180/365 (default: all)",
        "cli_help_sort": "Sort direction (default: desc)",
        "cli_help_per_page": "Reviews per request, 1-100 (default: 100)",
        "cli_help_interval": "Request interval in seconds (default: 5.0)",
        "cli_help_jitter": "Interval jitter in seconds (default: 3.0)",
        "cli_help_retry_count": "Maximum retry count (default: 3)",
        "cli_help_retry_interval": "Retry interval in seconds (default: 60.0)",
        "cli_help_proxy": "Proxy URL, such as http://127.0.0.1:7890",
        "cli_help_fields": 'Fields separated by commas, e.g. "评测内容,好评/差评,发布日期" (default: all fields; exported schema remains Chinese)',
        "cli_help_config": "Load defaults from a JSON configuration file",
        "cli_help_quiet": "Quiet mode: print only the final result",
        "cli_help_incremental": "Incremental update: scrape only reviews newer than the existing file",
        "cli_help_resume": "Resume by scraping again and merging with the existing file",
        "cli_modes_mutually_exclusive": "[Error] --incremental and --resume cannot be used together",
        "cli_config_failed": "[Error] Failed to load configuration: {error}",
        "cli_invalid_app_id": "[Error] Invalid App ID: {value}",
        "cli_unknown_fields": "[Warning] Unknown fields: {fields}",
        "mode_resume": "Resume",
        "mode_incremental": "Incremental",
        "cli_check_existing": "[{mode}] Checking the existing file...",
        "cli_incremental_cutoff": "[Incremental] Existing data ends at {cutoff}; scraping only newer reviews",
        "cli_loaded_existing": "[{mode}] Loaded {count} existing reviews (oldest: {oldest})",
        "cli_load_existing_failed": "[Warning] Could not load the existing file: {error}; using a full scrape",
        "cli_no_existing": "[{mode}] No existing file found; using a full scrape",
        "cli_stopping": "[Stopped] Stopping safely...",
        "cli_merged": "[{mode}] Added {added} reviews; {total} total after merging",
        "cli_no_older": "[Complete] No older reviews found; nothing to resume.",
        "cli_no_new": "[Complete] Already up to date; no new reviews.",
        "cli_saved": "[Complete] Saved {count} reviews to: {path}",
        "cli_save_failed": "[Error] Failed to save: {error_type}: {error}",
        "cli_no_data": "[Failed] No reviews were scraped.",
    },
}


ENUM_LABELS = {
    "languages": {
        "zh-CN": {
            "all": "所有语言", "arabic": "阿拉伯语", "bulgarian": "保加利亚语",
            "schinese": "简体中文", "tchinese": "繁体中文", "czech": "捷克语",
            "danish": "丹麦语", "dutch": "荷兰语", "english": "英语",
            "finnish": "芬兰语", "french": "法语", "german": "德语",
            "greek": "希腊语", "hungarian": "匈牙利语", "indonesian": "印尼语",
            "italian": "意大利语", "japanese": "日语", "koreana": "韩语",
            "norwegian": "挪威语", "polish": "波兰语", "portuguese": "葡萄牙语",
            "brazilian": "葡萄牙语(巴西)", "romanian": "罗马尼亚语",
            "russian": "俄语", "spanish": "西班牙语", "latam": "西班牙语(拉美)",
            "swedish": "瑞典语", "thai": "泰语", "turkish": "土耳其语",
            "ukrainian": "乌克兰语", "vietnamese": "越南语",
        },
        "en": {
            "all": "All languages", "arabic": "Arabic", "bulgarian": "Bulgarian",
            "schinese": "Simplified Chinese", "tchinese": "Traditional Chinese",
            "czech": "Czech", "danish": "Danish", "dutch": "Dutch",
            "english": "English", "finnish": "Finnish", "french": "French",
            "german": "German", "greek": "Greek", "hungarian": "Hungarian",
            "indonesian": "Indonesian", "italian": "Italian", "japanese": "Japanese",
            "koreana": "Korean", "norwegian": "Norwegian", "polish": "Polish",
            "portuguese": "Portuguese", "brazilian": "Portuguese (Brazil)",
            "romanian": "Romanian", "russian": "Russian", "spanish": "Spanish",
            "latam": "Spanish (Latin America)", "swedish": "Swedish", "thai": "Thai",
            "turkish": "Turkish", "ukrainian": "Ukrainian", "vietnamese": "Vietnamese",
        },
    },
    "review_types": {
        "zh-CN": {"all": "全部", "positive": "仅好评", "negative": "仅差评"},
        "en": {"all": "All", "positive": "Positive only", "negative": "Negative only"},
    },
    "purchase_types": {
        "zh-CN": {"all": "全部", "steam": "仅 Steam 购买", "non_steam": "仅非 Steam 购买 (如激活码)"},
        "en": {"all": "All", "steam": "Steam purchases only", "non_steam": "Non-Steam purchases only"},
    },
    "filter_types": {
        "zh-CN": {"recent": "按发布时间", "updated": "按更新时间", "all": "综合排序", "funny": "按欢乐数", "votes": "按加权有用度"},
        "en": {"recent": "Posted date", "updated": "Updated date", "all": "Overall", "funny": "Funny votes", "votes": "Weighted helpfulness"},
    },
    "sort_directions": {
        "zh-CN": {"desc": "从最新开始", "asc": "从最早开始"},
        "en": {"desc": "Newest first", "asc": "Oldest first"},
    },
    "output_formats": {
        "zh-CN": {"xlsx": "Excel (.xlsx)", "csv": "CSV (.csv)", "json": "JSON (.json)"},
        "en": {"xlsx": "Excel (.xlsx)", "csv": "CSV (.csv)", "json": "JSON (.json)"},
    },
}


FIELD_LABELS = {
    "zh-CN": {
        "作者ID": "作者ID", "作者游戏时长(小时)": "作者游戏时长(小时)",
        "上次游玩时长(小时)": "上次游玩时长(小时)", "发布日期": "发布日期",
        "最后更新": "最后更新", "好评/差评": "好评/差评", "点赞数": "点赞数",
        "欢乐数": "欢乐数", "评测内容": "评测内容", "评论语言": "评论语言",
        "是否免费获取": "是否免费获取",
    },
    "en": {
        "作者ID": "Author ID", "作者游戏时长(小时)": "Total playtime (hours)",
        "上次游玩时长(小时)": "Recent playtime (hours)", "发布日期": "Posted at",
        "最后更新": "Last updated", "好评/差评": "Recommended",
        "点赞数": "Helpful votes", "欢乐数": "Funny votes",
        "评测内容": "Review", "评论语言": "Review language",
        "是否免费获取": "Received for free",
    },
}


def normalize_locale(locale):
    """Return a supported locale, falling back to Simplified Chinese."""
    if not locale:
        return DEFAULT_LOCALE
    value = str(locale).strip().replace("_", "-").lower()
    if value in {"en", "en-us", "en-gb"}:
        return "en"
    if value in {"zh", "zh-cn", "zh-hans"}:
        return "zh-CN"
    return DEFAULT_LOCALE


def tr(locale, key, **values):
    """Translate and format a message key."""
    selected = normalize_locale(locale)
    template = TRANSLATIONS[selected].get(key, TRANSLATIONS[DEFAULT_LOCALE][key])
    return template.format(**values)


def enum_labels(group, locale=DEFAULT_LOCALE):
    """Return a copy of localized display labels for a stable enum group."""
    return dict(ENUM_LABELS[group][normalize_locale(locale)])


def field_labels(locale=DEFAULT_LOCALE):
    """Return canonical field names mapped to localized display labels."""
    return dict(FIELD_LABELS[normalize_locale(locale)])
