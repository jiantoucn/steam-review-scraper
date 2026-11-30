#!/usr/bin/env python3
"""steam-review-scraper - 核心模块
包含所有 API 调用、数据处理、CLI 逻辑，不依赖 tkinter。
GUI 和 CLI 入口共享此模块。
"""

import os
import sys
import json
import random
import time
import re
import argparse
import signal
import threading
from datetime import datetime

import requests
import pandas as pd

from steam_review_scraper_version import __version__ as APP_VERSION
from steam_review_scraper_i18n import (
    DEFAULT_LOCALE,
    enum_labels,
    normalize_locale,
    tr,
)

if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

# ---------------------------------------------------------------------------
# 路径常量（兼容 PyInstaller 打包后和源码运行）
# ---------------------------------------------------------------------------
CONFIG_FILE = 'steam-review-scraper-config.json'
LEGACY_CONFIG_FILE = 'scraper_config.json'
OUTPUT_PREFIX = 'steam-review-scraper'
MAX_REVIEWS_PER_REQUEST = 100
STEAM_REVIEWS_API = 'https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/'
STEAM_REVIEW_FILTERS = {'all': 0, 'votes': 0, 'recent': 1, 'updated': 2, 'funny': 3}
STEAM_REVIEW_TYPES = {'all': 0, 'positive': 1, 'negative': 2}
STEAM_PURCHASE_TYPES = {'steam': 0, 'all': 1, 'non_steam': 2}
SECONDS_PER_DAY = 86400
LEGACY_ALL_TIME = 9223372036854775807
GITHUB_REPOSITORY = 'jiantoucn/steam-review-scraper'
GITHUB_RELEASES_URL = f'https://github.com/{GITHUB_REPOSITORY}/releases'
GITHUB_LATEST_RELEASE_API = (
    f'https://api.github.com/repos/{GITHUB_REPOSITORY}/releases/latest'
)

if getattr(sys, 'frozen', False):
    TOOL_DIR = os.path.dirname(sys.executable)
else:
    TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
REVIEWS_DIR = os.path.join(TOOL_DIR, 'reviews')


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------
def get_system_proxy():
    if sys.platform != 'win32':
        return None
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                             r'Software\Microsoft\Windows\CurrentVersion\Internet Settings')
        proxy_enable, _ = winreg.QueryValueEx(key, 'ProxyEnable')
        if not proxy_enable:
            winreg.CloseKey(key)
            return None
        proxy_server, _ = winreg.QueryValueEx(key, 'ProxyServer')
        winreg.CloseKey(key)
        if not proxy_server:
            return None
        if '://' not in proxy_server:
            proxy_server = 'http://' + proxy_server
        return proxy_server
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 常量：API 值 ↔ 中文显示名
# ---------------------------------------------------------------------------
LANGUAGES = enum_labels('languages')
REVIEW_TYPES = enum_labels('review_types')
PURCHASE_TYPES = enum_labels('purchase_types')
FILTER_TYPES = enum_labels('filter_types')
SORT_DIRECTIONS = enum_labels('sort_directions')
OUTPUT_FORMATS = enum_labels('output_formats')

ALL_FIELDS = [
    '作者ID', '作者游戏时长(小时)', '上次游玩时长(小时)',
    '发布日期', '最后更新', '好评/差评', '点赞数',
    '欢乐数', '评测内容', '评论语言', '是否免费获取',
]


# ---------------------------------------------------------------------------
# 核心函数
# ---------------------------------------------------------------------------
def extract_app_id(text):
    if text is None:
        return ''
    text = text.strip()
    match = re.search(r'(?:https?://)?(?:www\.)?store\.steampowered\.com/app/(\d+)', text,
                      flags=re.IGNORECASE)
    if match:
        return match.group(1)
    match = re.search(r'^(\d{3,})$', text)
    if match:
        return match.group(1)
    return text


def parse_semantic_version(value, locale=DEFAULT_LOCALE):
    """Return a comparable (major, minor, patch) tuple for a release version."""
    match = re.fullmatch(
        r'v?(\d+)\.(\d+)\.(\d+)(?:[-+][0-9A-Za-z.-]+)?',
        str(value).strip(),
    )
    if not match:
        raise ValueError(tr(locale, 'invalid_version', value=value))
    return tuple(int(part) for part in match.groups())


def compare_versions(candidate, current, locale=DEFAULT_LOCALE):
    """Compare two semantic versions: 1 newer, 0 equal, -1 older."""
    candidate_version = parse_semantic_version(candidate, locale=locale)
    current_version = parse_semantic_version(current, locale=locale)
    return (candidate_version > current_version) - (
        candidate_version < current_version
    )


def get_latest_github_release(proxy=None, locale=DEFAULT_LOCALE):
    """Fetch and validate the latest public GitHub Release metadata."""
    proxies = {'http': proxy, 'https': proxy} if proxy else None
    response = requests.get(
        GITHUB_LATEST_RELEASE_API,
        headers={
            'Accept': 'application/vnd.github+json',
            'X-GitHub-Api-Version': '2022-11-28',
            'User-Agent': f'steam-review-scraper/{APP_VERSION}',
        },
        timeout=10,
        proxies=proxies,
    )
    response.raise_for_status()
    payload = response.json()
    tag_name = payload.get('tag_name') if isinstance(payload, dict) else None
    html_url = payload.get('html_url') if isinstance(payload, dict) else None
    parse_semantic_version(tag_name, locale=locale)
    if not isinstance(html_url, str) or not html_url.startswith(
        f'https://github.com/{GITHUB_REPOSITORY}/releases/'
    ):
        html_url = GITHUB_RELEASES_URL
    return {'tag_name': tag_name, 'html_url': html_url}


def get_game_name(app_id, proxy=None):
    try:
        url = f"https://store.steampowered.com/api/appdetails?appids={app_id}"
        proxies = {'http': proxy, 'https': proxy} if proxy else None
        resp = requests.get(url, timeout=10, proxies=proxies)
        resp.raise_for_status()
        data = resp.json()
        if data.get(str(app_id), {}).get('success'):
            return data[str(app_id)]['data']['name']
    except Exception:
        pass
    return None


def search_games(query, proxy=None):
    if not str(query or '').strip():
        return []
    try:
        url = "https://store.steampowered.com/api/storesearch/"
        params = {'term': query, 'l': 'schinese', 'cc': 'CN'}
        proxies = {'http': proxy, 'https': proxy} if proxy else None
        resp = requests.get(url, params=params, timeout=10, proxies=proxies)
        resp.raise_for_status()
        data = resp.json()
        return [(str(item['id']), item['name']) for item in data.get('items', [])]
    except Exception:
        return []


def _review_query(app_id, language, review_type, purchase_type, filter_type,
                  day_range, per_page, cursor):
    query = {
        'appid': int(app_id),
        'filter': STEAM_REVIEW_FILTERS[filter_type],
        'languages': [language],
        'review_type': STEAM_REVIEW_TYPES[review_type],
        'purchase_type': STEAM_PURCHASE_TYPES[purchase_type],
        'num_per_page': per_page,
        'cursor': cursor,
    }
    if filter_type in ('all', 'votes'):
        query['day_range'] = 0
    if filter_type == 'votes':
        query['use_review_quality'] = False

    duration = int(day_range or 0)
    if duration > 0 and duration != LEGACY_ALL_TIME:
        # Older CLI callers supplied seconds as a string; the GUI supplies days.
        seconds = duration * SECONDS_PER_DAY
        if isinstance(day_range, str) and duration >= SECONDS_PER_DAY:
            seconds = duration
        end = int(time.time())
        # Steam's day_range applies only to Helpful and can widen automatically.
        query['date_range_start'] = max(0, end - seconds)
        query['date_range_end'] = end
    return query


def _get_review_page(query, proxy, timeout, locale):
    response = requests.get(
        STEAM_REVIEWS_API,
        params={'input_json': json.dumps(query)},
        timeout=timeout,
        proxies={'http': proxy, 'https': proxy} if proxy else None,
        allow_redirects=False,
    )
    if response.status_code == 429:
        raise requests.HTTPError(tr(locale, 'http_rate_limited'))
    if response.status_code == 403:
        raise requests.HTTPError(tr(locale, 'http_forbidden'))
    if response.status_code != 200:
        raise requests.HTTPError(f'HTTP {response.status_code}')

    try:
        payload = response.json()
    except ValueError as exc:
        raise ValueError(tr(locale, 'review_api_invalid_json')) from exc

    page = payload.get('response') if isinstance(payload, dict) else None
    if not isinstance(page, dict) or not page or not isinstance(page.get('reviews', []), list):
        raise ValueError(tr(locale, 'review_api_invalid_response'))
    if page.get('cursor') is not None and not isinstance(page['cursor'], str):
        raise ValueError(tr(locale, 'review_api_invalid_response'))
    return page


def get_review_count(app_id, language='all', review_type='all', purchase_type='all', proxy=None,
                     *, filter_type='recent', day_range=None, locale=DEFAULT_LOCALE):
    """Return the matching review count, or None if the estimate is unavailable."""
    try:
        query = _review_query(app_id, language, review_type, purchase_type, filter_type,
                              day_range, 1, '*')
        page = _get_review_page(query, proxy, timeout=10, locale=locale)
        count = page.get('total_matching')
        if isinstance(count, int) and count >= 0:
            return count
    except (requests.RequestException, ValueError, TypeError, KeyError):
        return None
    return None


def validate_per_page(value, locale=DEFAULT_LOCALE):
    """Return a valid Steam page size or raise a user-facing ValueError."""
    try:
        per_page = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(tr(locale, 'per_page_integer')) from exc
    if not 1 <= per_page <= MAX_REVIEWS_PER_REQUEST:
        raise ValueError(tr(
            locale,
            'per_page_range',
            maximum=MAX_REVIEWS_PER_REQUEST,
        ))
    return per_page


def estimate_time(total_reviews, per_page, interval, jitter,
                  selected_langs_count, locale=DEFAULT_LOCALE):
    if total_reviews <= 0 or per_page <= 0 or selected_langs_count <= 0:
        return tr(locale, 'time_unknown')
    pages = -(-total_reviews // per_page)
    # 抖动的期望值为 0，不应重复计入估算；负间隔按 0 处理。
    total_seconds = pages * max(0, interval) * selected_langs_count
    if total_seconds < 60:
        return tr(locale, 'time_seconds', seconds=int(total_seconds))
    elif total_seconds < 3600:
        return tr(locale, 'time_minutes', minutes=int(total_seconds // 60))
    else:
        hours = int(total_seconds // 3600)
        mins = int((total_seconds % 3600) // 60)
        return tr(
            locale,
            'time_hours_minutes',
            hours=hours,
            minutes=mins,
        )


def get_steam_reviews(app_id, max_reviews=None, language='all',
                      review_type='all', purchase_type='all', filter_type='recent',
                      day_range=None, sort_direction='desc', cursor_start='*',
                      per_page=100, interval=5.0, jitter=3.0,
                      retry_count=3, retry_interval=60,
                      total_expected=None, selected_fields=None,
                      proxy=None, log_func=None, progress_func=None,
                      stop_event=None, stop_before_timestamp=None,
                      locale=DEFAULT_LOCALE):
    def log(msg):
        if log_func:
            log_func(msg)

    if not str(app_id).isdigit():
        raise ValueError(tr(locale, 'invalid_app_id_core'))
    if max_reviews is not None and max_reviews < 0:
        raise ValueError(tr(locale, 'negative_max_reviews'))
    per_page = max(1, min(int(per_page), MAX_REVIEWS_PER_REQUEST))
    interval = max(0.0, float(interval))
    jitter = max(0.0, float(jitter))
    retry_count = max(0, int(retry_count))
    retry_interval = max(0.0, float(retry_interval))

    if selected_fields is None:
        selected_fields = list(ALL_FIELDS)

    internal_fields = list(set(selected_fields) | {'作者ID', '发布日期'})

    query = _review_query(app_id, language, review_type, purchase_type, filter_type,
                          day_range, per_page, cursor_start)
    reviews_data = []
    seen_reviews = set()
    cursor = cursor_start
    seen_cursors = {cursor}
    consecutive_failures = 0

    def wait_or_stopped(seconds):
        """等待时允许 stop_event 立即中断，返回是否已取消。"""
        if stop_event:
            return stop_event.wait(max(0.0, seconds))
        time.sleep(max(0.0, seconds))
        return False

    log(tr(locale, 'log_start', app_id=app_id, language=language))

    while True:
        if stop_event and stop_event.is_set():
            log(tr(locale, 'log_stopped'))
            break

        if max_reviews and len(reviews_data) >= max_reviews:
            log(tr(locale, 'log_target_reached'))
            break

        query['cursor'] = cursor

        try:
            data = _get_review_page(query, proxy, timeout=15, locale=locale)
            reviews = data.get('reviews', [])

            if not reviews:
                log(tr(locale, 'log_no_more_reviews'))
                break

            page_data = []
            page_seen = set()
            reached_cutoff = False
            for review in reviews:
                if not isinstance(review, dict):
                    continue
                created_ts = review.get('timestamp_created')
                if stop_before_timestamp and created_ts is not None and created_ts < stop_before_timestamp:
                    reached_cutoff = True
                    continue

                content = review.get('review', '')
                if not content:
                    content = "[无内容]"

                author = review.get('author') or {}
                dedup_key = review.get('recommendationid')
                if dedup_key is None:
                    dedup_key = (author.get('steamid'), created_ts, content)
                if dedup_key in seen_reviews or dedup_key in page_seen:
                    continue
                page_seen.add(dedup_key)

                review_info = {}
                if '作者ID' in internal_fields:
                    review_info['作者ID'] = str(author.get('steamid', ''))
                if '作者游戏时长(小时)' in internal_fields:
                    review_info['作者游戏时长(小时)'] = round(author.get('playtime_forever', 0) / 60, 1)
                if '上次游玩时长(小时)' in internal_fields:
                    review_info['上次游玩时长(小时)'] = round(author.get('playtime_last_two_weeks', 0) / 60, 1)
                if '发布日期' in internal_fields:
                    review_info['发布日期'] = pd.to_datetime(created_ts, unit='s', errors='coerce')
                if '最后更新' in internal_fields:
                    review_info['最后更新'] = pd.to_datetime(
                        review.get('timestamp_updated'), unit='s', errors='coerce')
                if '好评/差评' in internal_fields:
                    review_info['好评/差评'] = '好评' if review.get('voted_up', False) else '差评'
                if '点赞数' in internal_fields:
                    review_info['点赞数'] = review.get('votes_up', 0)
                if '欢乐数' in internal_fields:
                    review_info['欢乐数'] = review.get('votes_funny', 0)
                if '评测内容' in internal_fields:
                    review_info['评测内容'] = content
                if '评论语言' in internal_fields:
                    review_info['评论语言'] = review.get('language', language)
                if '是否免费获取' in internal_fields:
                    review_info['是否免费获取'] = review.get('received_for_free', False)
                page_data.append(review_info)

                if max_reviews and len(reviews_data) + len(page_data) >= max_reviews:
                    break

            # 一页解析完成后再提交，避免解析异常后重试造成半页重复。
            reviews_data.extend(page_data)
            seen_reviews.update(page_seen)
            consecutive_failures = 0

            if progress_func:
                progress_func(len(reviews_data))

            if reached_cutoff and filter_type == 'recent':
                log(tr(locale, 'log_cutoff_reached'))
                break

            if total_expected and total_expected > 0:
                log(tr(
                    locale,
                    'log_progress_total',
                    count=len(reviews_data),
                    total=total_expected,
                    percent=len(reviews_data) * 100 // total_expected,
                ))
            else:
                log(tr(locale, 'log_progress', count=len(reviews_data)))

            if max_reviews and len(reviews_data) >= max_reviews:
                log(tr(locale, 'log_target_reached'))
                break

            new_cursor = data.get('cursor')
            if not new_cursor or new_cursor in seen_cursors:
                log(tr(locale, 'log_cursor_unchanged'))
                break
            seen_cursors.add(new_cursor)
            cursor = new_cursor

            sleep_time = max(0.0, interval + random.uniform(-jitter, jitter))
            if wait_or_stopped(sleep_time):
                log(tr(locale, 'log_stopped'))
                break

        except requests.exceptions.Timeout:
            consecutive_failures += 1
            log(tr(
                locale, 'log_timeout',
                failures=consecutive_failures, retries=retry_count,
            ))
            if consecutive_failures > retry_count:
                log(tr(locale, 'log_too_many_timeouts'))
                break
            log(tr(locale, 'log_retry_wait', seconds=retry_interval))
            if wait_or_stopped(retry_interval):
                log(tr(locale, 'log_stopped'))
                break

        except requests.exceptions.ProxyError as e:
            consecutive_failures += 1
            log(tr(
                locale, 'log_proxy_error',
                failures=consecutive_failures, retries=retry_count, error=e,
            ))
            if consecutive_failures > retry_count:
                log(tr(locale, 'log_too_many_proxy_errors'))
                break
            log(tr(locale, 'log_retry_wait', seconds=retry_interval))
            if wait_or_stopped(retry_interval):
                log(tr(locale, 'log_stopped'))
                break

        except requests.exceptions.ConnectionError as e:
            consecutive_failures += 1
            log(tr(
                locale, 'log_connection_error',
                failures=consecutive_failures, retries=retry_count, error=e,
            ))
            if consecutive_failures > retry_count:
                log(tr(locale, 'log_too_many_connection_errors'))
                break
            log(tr(locale, 'log_retry_wait', seconds=retry_interval))
            if wait_or_stopped(retry_interval):
                log(tr(locale, 'log_stopped'))
                break

        except Exception as e:
            consecutive_failures += 1
            log(tr(
                locale, 'log_unexpected_error',
                failures=consecutive_failures,
                retries=retry_count,
                error_type=type(e).__name__,
                error=e,
            ))
            if consecutive_failures > retry_count:
                log(tr(locale, 'log_too_many_errors'))
                break
            log(tr(locale, 'log_retry_wait', seconds=retry_interval))
            if wait_or_stopped(retry_interval):
                log(tr(locale, 'log_stopped'))
                break
            continue

    if max_reviews and len(reviews_data) > max_reviews:
        reviews_data = reviews_data[:max_reviews]

    df = pd.DataFrame(reviews_data)
    if not df.empty and '发布日期' in df.columns:
        if sort_direction == 'asc':
            df = df.sort_values('发布日期', ascending=True).reset_index(drop=True)
        else:
            df = df.sort_values('发布日期', ascending=False).reset_index(drop=True)

    return df, cursor


def clean_review_content(df):
    df = df.copy()
    if '评测内容' in df.columns:
        # Excel XML 不允许 C0 控制字符；保留 tab、换行和回车。
        illegal_chars = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f]')
        df['评测内容'] = df['评测内容'].map(
            lambda value: illegal_chars.sub('', value) if isinstance(value, str) else value)
    return df


def save_reviews(df, file_name, fmt='xlsx', locale=DEFAULT_LOCALE):
    fmt = str(fmt).lower().lstrip('.')
    if fmt not in OUTPUT_FORMATS:
        raise ValueError(tr(locale, 'unsupported_output_format', fmt=fmt))
    df = clean_review_content(df)
    if fmt == 'xlsx':
        _save_xlsx_with_formatting(df, file_name)
    elif fmt == 'csv':
        df.to_csv(file_name, index=False, encoding='utf_8_sig')
    elif fmt == 'json':
        df.to_json(file_name, orient='records', force_ascii=False, indent=2)


def _save_xlsx_with_formatting(df, file_path):
    """保存 Excel 并自动调整列宽、日期格式（修复 #### 问题）。"""
    try:
        from openpyxl.utils import get_column_letter
    except ImportError:
        df.to_excel(file_path, index=False)
        return

    date_cols = {'发布日期', '最后更新'}
    df_out = df.copy()
    for col in date_cols & set(df_out.columns):
        dates = pd.to_datetime(df_out[col], errors='coerce')
        df_out[col] = dates.dt.strftime('%Y-%m-%d %H:%M:%S')

    with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
        df_out.to_excel(writer, index=False, sheet_name='Sheet1')
        ws = writer.sheets['Sheet1']

        for col_idx, col_name in enumerate(df_out.columns, 1):
            header_len = len(str(col_name))
            if col_name == '评测内容':
                max_len = max(header_len, 40)
            elif col_name == '作者ID':
                max_len = max(header_len, 20)
            else:
                sample = df_out[col_name].dropna().head(200)
                if len(sample) > 0:
                    max_len = max(header_len, sample.astype(str).str.len().max())
                else:
                    max_len = header_len

            width = min(max_len + 2, 60)
            col_letter = get_column_letter(col_idx)
            ws.column_dimensions[col_letter].width = width


def get_latest_scrape_date(file_path):
    """读取文件中最新日期 → Unix 时间戳（增量模式用）"""
    return _get_extreme_date(file_path, 'max')


def get_oldest_scrape_date(file_path):
    """读取文件中最旧日期 → Unix 时间戳（断点续抓模式用）"""
    return _get_extreme_date(file_path, 'min')


def _get_extreme_date(file_path, mode='max'):
    if not os.path.exists(file_path):
        return None
    try:
        ext = os.path.splitext(file_path)[1].lower()
        if ext in ('.xlsx', '.xls'):
            old = pd.read_excel(file_path)
        elif ext == '.csv':
            old = pd.read_csv(file_path, encoding='utf_8_sig')
        elif ext == '.json':
            old = pd.read_json(file_path, encoding='utf-8')
        else:
            return None

        if old.empty or '发布日期' not in old.columns:
            return None

        try:
            # pandas 2+ 对混合格式需要显式声明，否则会产生警告或漏解析。
            dates = pd.to_datetime(
                old['发布日期'], errors='coerce', format='mixed'
            ).dropna()
        except TypeError:
            # 兼容尚不支持 format='mixed' 的旧版 pandas。
            dates = pd.to_datetime(old['发布日期'], errors='coerce').dropna()
        if dates.empty:
            return None
        target = dates.max() if mode == 'max' else dates.min()
        return int(target.timestamp())
    except Exception:
        return None


# ---------------------------------------------------------------------------
# CLI 入口
# ---------------------------------------------------------------------------
def _get_requested_cli_locale(argv):
    """Read --ui-language early so argparse help can use that language."""
    for index, argument in enumerate(argv):
        if argument.startswith('--ui-language='):
            return normalize_locale(argument.split('=', 1)[1])
        if argument == '--ui-language' and index + 1 < len(argv):
            return normalize_locale(argv[index + 1])
    return DEFAULT_LOCALE


def run_cli(argv=None):
    """Headless CLI entry point. 无 GUI 依赖。"""
    if sys.platform == 'win32':
        try:
            os.system('chcp 65001 > nul')
        except Exception:
            pass

    cli_args = list(sys.argv[1:] if argv is None else argv)
    locale = _get_requested_cli_locale(cli_args)
    parser = argparse.ArgumentParser(
        description=tr(locale, 'cli_description'),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=tr(locale, 'cli_example'),
    )

    parser.add_argument('--version', action='version',
                        version=f'steam-review-scraper {APP_VERSION}')
    parser.add_argument('--ui-language', choices=['zh-CN', 'en'],
                        default=locale, help=tr(locale, 'cli_help_ui_language'))
    parser.add_argument('--app-id', '-a', type=str, required=True,
                        help=tr(locale, 'cli_help_app_id'))
    parser.add_argument('--max-reviews', '-n', type=int, default=0,
                        help=tr(locale, 'cli_help_max_reviews'))
    parser.add_argument('--output', '-o', type=str, default=None,
                        help=tr(locale, 'cli_help_output'))
    parser.add_argument('--format', '-f', type=str, default='xlsx',
                        choices=['xlsx', 'csv', 'json'],
                        help=tr(locale, 'cli_help_format'))
    parser.add_argument('--language', '-l', type=str, default='all',
                        help=tr(locale, 'cli_help_language'))
    parser.add_argument('--review-type', type=str, default='all',
                        choices=['all', 'positive', 'negative'],
                        help=tr(locale, 'cli_help_review_type'))
    parser.add_argument('--purchase-type', type=str, default='all',
                        choices=['all', 'steam', 'non_steam'],
                        help=tr(locale, 'cli_help_purchase_type'))
    parser.add_argument('--filter', type=str, default='recent',
                        choices=['recent', 'updated', 'all', 'funny', 'votes'],
                        help=tr(locale, 'cli_help_filter'))
    parser.add_argument('--day-range', type=int, default=None,
                        help=tr(locale, 'cli_help_day_range'))
    parser.add_argument('--sort', type=str, default='desc',
                        choices=['desc', 'asc'], help=tr(locale, 'cli_help_sort'))
    parser.add_argument('--per-page', type=int, default=100,
                        help=tr(locale, 'cli_help_per_page'))
    parser.add_argument('--interval', type=float, default=5.0,
                        help=tr(locale, 'cli_help_interval'))
    parser.add_argument('--jitter', type=float, default=3.0,
                        help=tr(locale, 'cli_help_jitter'))
    parser.add_argument('--retry-count', type=int, default=3,
                        help=tr(locale, 'cli_help_retry_count'))
    parser.add_argument('--retry-interval', type=float, default=60.0,
                        help=tr(locale, 'cli_help_retry_interval'))
    parser.add_argument('--proxy', type=str, default=None,
                        help=tr(locale, 'cli_help_proxy'))
    parser.add_argument('--fields', type=str, default=None,
                        help=tr(locale, 'cli_help_fields'))
    parser.add_argument('--config', '-c', type=str, default=None,
                        help=tr(locale, 'cli_help_config'))
    parser.add_argument('--quiet', '-q', action='store_true',
                        help=tr(locale, 'cli_help_quiet'))
    parser.add_argument('--incremental', '-i', action='store_true',
                        help=tr(locale, 'cli_help_incremental'))
    parser.add_argument('--resume', '-r', action='store_true',
                        help=tr(locale, 'cli_help_resume'))

    args = parser.parse_args(cli_args)
    locale = normalize_locale(args.ui_language)

    # --resume 和 --incremental 互斥
    if args.incremental and args.resume:
        print(tr(locale, 'cli_modes_mutually_exclusive'), file=sys.stderr)
        sys.exit(2)

    # --- 从配置文件加载默认值 ---
    if args.config:
        try:
            with open(args.config, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            for k, v in REVIEW_TYPES.items():
                if v == cfg.get('review_type'):
                    args.review_type = k; break
            for k, v in PURCHASE_TYPES.items():
                if v == cfg.get('purchase_type'):
                    args.purchase_type = k; break
            filter_label = cfg.get('filter_type')
            if filter_label in ('按点赞数', 'Helpful votes'):
                args.filter = 'votes'
            else:
                for key, label in FILTER_TYPES.items():
                    if label == filter_label:
                        args.filter = key
                        break
            for k, v in SORT_DIRECTIONS.items():
                if v == cfg.get('sort_direction'):
                    args.sort = k; break
            if not args.proxy and cfg.get('proxy'):
                args.proxy = cfg['proxy']
            if args.fields is None and cfg.get('selected_fields'):
                args.fields = ','.join(cfg['selected_fields'])
        except Exception as e:
            print(tr(locale, 'cli_config_failed', error=e), file=sys.stderr)
            sys.exit(2)

    # --- 解析 App ID ---
    app_id = extract_app_id(args.app_id)
    if not app_id or not app_id.isdigit():
        print(tr(locale, 'cli_invalid_app_id', value=args.app_id), file=sys.stderr)
        sys.exit(2)

    # --- 解析字段 ---
    selected_fields = None
    if args.fields:
        selected_fields = [f.strip() for f in args.fields.split(',') if f.strip()]
        unknown = [f for f in selected_fields if f not in ALL_FIELDS]
        if unknown:
            print(tr(
                locale, 'cli_unknown_fields', fields=', '.join(unknown)
            ), file=sys.stderr)

    # --- 设置参数 ---
    limit = args.max_reviews if args.max_reviews > 0 else None
    try:
        per_page = validate_per_page(args.per_page, locale=locale)
    except ValueError as exc:
        parser.error(str(exc))
    day_range = args.day_range

    def log(msg):
        if not args.quiet:
            ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            print(f"[{ts}] {msg}", flush=True)

    # --- 确定输出路径和格式 ---
    fmt = args.format
    if args.output:
        output_path = args.output
        if os.path.isdir(output_path):
            output_path = os.path.join(
                output_path, f"{OUTPUT_PREFIX}-{app_id}.{fmt}"
            )
        else:
            ext = os.path.splitext(output_path)[1].lower().lstrip('.')
            if ext in ('xlsx', 'xls'):
                fmt = 'xlsx'
            elif ext == 'csv':
                fmt = 'csv'
            elif ext == 'json':
                fmt = 'json'
    else:
        output_path = os.path.join(
            REVIEWS_DIR, f"{OUTPUT_PREFIX}-{app_id}.{fmt}"
        )

    # --- 增量 / 续抓模式 ---
    old_df = None
    stop_before_ts = None
    resume_mode = False

    if args.incremental or args.resume:
        mode_label = tr(
            locale, 'mode_resume' if args.resume else 'mode_incremental'
        )
        resume_mode = args.resume
        log(tr(locale, 'cli_check_existing', mode=mode_label))

        # 续抓模式：不设截止点，全量抓取后靠合并去重
        if not args.resume:
            stop_before_ts = get_latest_scrape_date(output_path)
            if stop_before_ts is not None:
                cutoff_str = datetime.fromtimestamp(stop_before_ts).strftime('%Y-%m-%d %H:%M:%S')
                log(tr(
                    locale, 'cli_incremental_cutoff', cutoff=cutoff_str
                ))

        # 加载已有数据
        if os.path.exists(output_path):
            try:
                ext_load = os.path.splitext(output_path)[1].lower()
                if ext_load in ('.xlsx', '.xls'):
                    old_df = pd.read_excel(output_path)
                elif ext_load == '.csv':
                    old_df = pd.read_csv(output_path, encoding='utf_8_sig')
                elif ext_load == '.json':
                    old_df = pd.read_json(output_path, encoding='utf-8')
                old_count = len(old_df)
                old_oldest = str(pd.to_datetime(old_df['发布日期']).min())[:19] if not old_df.empty and '发布日期' in old_df.columns else '?'
                log(tr(
                    locale, 'cli_loaded_existing',
                    mode=mode_label, count=old_count, oldest=old_oldest,
                ))
            except Exception as e:
                log(tr(locale, 'cli_load_existing_failed', error=e))
                old_df = None
        else:
            log(tr(locale, 'cli_no_existing', mode=mode_label))

    # --- 信号处理 ---
    stop_event = threading.Event()
    def signal_handler(sig, frame):
        print("\n" + tr(locale, 'cli_stopping'), flush=True)
        stop_event.set()
    signal.signal(signal.SIGINT, signal_handler)

    # --- 开始抓取 ---
    log(tr(locale, 'log_start', app_id=app_id, language=args.language))
    df, cursor = get_steam_reviews(
        app_id, max_reviews=limit, language=args.language,
        review_type=args.review_type, purchase_type=args.purchase_type,
        filter_type=args.filter, day_range=day_range,
        sort_direction=args.sort, per_page=per_page,
        interval=args.interval, jitter=args.jitter,
        retry_count=args.retry_count, retry_interval=args.retry_interval,
        selected_fields=selected_fields,
        proxy=args.proxy, log_func=log, stop_event=stop_event,
        stop_before_timestamp=stop_before_ts, locale=locale,
    )

    # --- 增量合并 ---
    if df is not None and not df.empty and old_df is not None and not old_df.empty:
        # Excel 存作者ID为数字(float)，API 返回字符串 → 统一转字符串再去重
        for col in ['发布日期', '最后更新']:
            if col in old_df.columns and old_df[col].dtype == object:
                old_df[col] = pd.to_datetime(old_df[col])
        if '作者ID' in old_df.columns:
            old_df['作者ID'] = old_df['作者ID'].astype(str).str.replace(r'\.0$', '', regex=True)
        if '作者ID' in df.columns:
            df['作者ID'] = df['作者ID'].astype(str)
        combined = pd.concat([df, old_df], ignore_index=True)
        for col in ['作者ID', '发布日期', '最后更新']:
            if col in combined.columns:
                if col == '作者ID':
                    combined[col] = combined[col].astype(str).str.replace(r'\.0$', '', regex=True)
                else:
                    combined[col] = pd.to_datetime(combined[col])
        dedup_cols = [c for c in ['作者ID', '发布日期'] if c in combined.columns]
        if dedup_cols:
            combined = combined.drop_duplicates(subset=dedup_cols, keep='first')
        if '发布日期' in combined.columns:
            if args.sort == 'asc':
                combined = combined.sort_values('发布日期', ascending=True).reset_index(drop=True)
            else:
                combined = combined.sort_values('发布日期', ascending=False).reset_index(drop=True)
        if limit and len(combined) > limit:
            combined = combined.head(limit)
        df = combined
        added = len(df) - len(old_df)
        log(tr(
            locale, 'cli_merged',
            mode=mode_label, added=max(0, added), total=len(df),
        ))
    elif df is not None and not df.empty and old_df is not None and old_df.empty:
        pass
    elif (df is None or df.empty) and old_df is not None and not old_df.empty:
        if resume_mode:
            print(tr(locale, 'cli_no_older'), flush=True)
        else:
            print(tr(locale, 'cli_no_new'), flush=True)
        sys.exit(0)

    if df is not None and not df.empty:
        out_dir = os.path.dirname(os.path.abspath(output_path))
        os.makedirs(out_dir, exist_ok=True)
        try:
            save_reviews(df, output_path, fmt=fmt, locale=locale)
            msg = tr(
                locale, 'cli_saved',
                count=len(df), path=os.path.abspath(output_path),
            )
            print(msg, flush=True)
            sys.exit(0)
        except Exception as e:
            print(tr(
                locale, 'cli_save_failed',
                error_type=type(e).__name__, error=e,
            ), file=sys.stderr, flush=True)
            sys.exit(1)
    else:
        print(tr(locale, 'cli_no_data'), file=sys.stderr, flush=True)
        sys.exit(1)
