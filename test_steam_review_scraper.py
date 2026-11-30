"""steam-review-scraper 测试。

默认全部离线运行；设置 RUN_STEAM_NETWORK_TESTS=1 可额外验证 Steam API 连通性。
"""
import json
import io
import os
import runpy
import string
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import pandas as pd
import requests

from steam_review_scraper_version import __version__
from steam_review_scraper_core import (
    clean_review_content,
    compare_versions,
    estimate_time,
    extract_app_id,
    get_game_name,
    get_latest_github_release,
    get_latest_scrape_date,
    get_oldest_scrape_date,
    get_review_count,
    get_steam_reviews,
    save_reviews,
    search_games,
    parse_semantic_version,
    run_cli,
    validate_per_page,
)
from steam_review_scraper_i18n import (
    ENUM_LABELS,
    FIELD_LABELS,
    SUPPORTED_LOCALES,
    TRANSLATIONS,
    enum_labels,
    field_labels,
    normalize_locale,
    tr,
)


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code
        self.encoding = None

    def json(self):
        return self.payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


def steam_review_page(page):
    return FakeResponse({"response": page})


def make_review(review_id, steam_id, timestamp, text="测试", **overrides):
    review = {
        "recommendationid": str(review_id),
        "author": {
            "steamid": str(steam_id),
            "playtime_forever": 125,
            "playtime_last_two_weeks": 30,
        },
        "timestamp_created": timestamp,
        "timestamp_updated": timestamp,
        "voted_up": True,
        "votes_up": 2,
        "votes_funny": 1,
        "review": text,
        "language": "schinese",
        "received_for_free": False,
    }
    review.update(overrides)
    return review


class CoreOfflineTests(unittest.TestCase):
    def test_i18n_catalogs_are_complete_and_keep_canonical_fields(self):
        self.assertEqual(normalize_locale("en_US"), "en")
        self.assertEqual(normalize_locale("zh_Hans"), "zh-CN")
        self.assertEqual(normalize_locale("unsupported"), "zh-CN")
        self.assertEqual(set(TRANSLATIONS["zh-CN"]), set(TRANSLATIONS["en"]))

        formatter = string.Formatter()
        for key in TRANSLATIONS["zh-CN"]:
            placeholders = []
            for locale in SUPPORTED_LOCALES:
                placeholders.append({
                    field_name
                    for _, field_name, _, _ in formatter.parse(
                        TRANSLATIONS[locale][key]
                    )
                    if field_name
                })
            self.assertEqual(
                placeholders[0], placeholders[1],
                f"placeholder mismatch for {key}",
            )

        for group, localized in ENUM_LABELS.items():
            self.assertEqual(
                set(localized["zh-CN"]),
                set(localized["en"]),
                group,
            )
        self.assertEqual(set(FIELD_LABELS["zh-CN"]), set(FIELD_LABELS["en"]))
        self.assertEqual(field_labels("en")["评测内容"], "Review")
        self.assertEqual(enum_labels("sort_directions", "en")["desc"], "Newest first")
        self.assertEqual(tr("en", "time_seconds", seconds=5), "About 5 seconds")

    def test_english_core_messages_and_cli_help(self):
        self.assertEqual(
            estimate_time(100, 100, 5, 0, 1, locale="en"),
            "About 5 seconds",
        )
        with self.assertRaisesRegex(ValueError, "between 1 and 100"):
            validate_per_page(1000, locale="en")
        with self.assertRaisesRegex(ValueError, "digits only"):
            get_steam_reviews("not-an-id", locale="en")

        output = io.StringIO()
        with self.assertRaises(SystemExit) as exit_context:
            with redirect_stdout(output):
                run_cli(["--ui-language", "en", "--help"])
        self.assertEqual(exit_context.exception.code, 0)
        help_text = output.getvalue()
        self.assertIn("Steam App ID or Steam store URL", help_text)
        self.assertIn("Example:", help_text)

    @patch("steam_review_scraper_core.requests.get")
    def test_english_scraper_log_messages(self, mock_get):
        mock_get.return_value = steam_review_page({
            "reviews": [],
            "cursor": None,
        })
        messages = []
        frame, _ = get_steam_reviews(
            "730", interval=0, log_func=messages.append, locale="en"
        )
        self.assertTrue(frame.empty)
        self.assertTrue(messages[0].startswith("[Start]"))
        self.assertIn("No more reviews", messages[-1])

    @patch("steam_review_scraper_core.requests.get")
    def test_cli_legacy_filter_config_paginates_and_exports(self, mock_get):
        mock_get.side_effect = [
            steam_review_page({"reviews": [make_review(1, 11, 300)], "cursor": "next"}),
            steam_review_page({"reviews": [make_review(2, 22, 200)]}),
        ]
        with tempfile.TemporaryDirectory() as directory:
            config = os.path.join(directory, "old-config.json")
            output = os.path.join(directory, "reviews.csv")
            entry = os.path.join(os.path.dirname(__file__), "steam_review_scraper_cli.py")
            with open(config, "w", encoding="utf-8") as handle:
                json.dump({"filter_type": "按点赞数"}, handle)
            argv = [
                entry, "--app-id", "4703050", "--config", config, "--output", output,
                "--max-reviews", "2", "--per-page", "1", "--day-range", "7",
                "--interval", "0", "--jitter", "0", "--quiet",
            ]
            with patch("sys.argv", argv), patch("steam_review_scraper_core.signal.signal"):
                with redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as result:
                    runpy.run_path(entry, run_name="__main__")
            self.assertEqual(result.exception.code, 0)
            self.assertEqual(pd.read_csv(output, encoding="utf-8-sig")["作者ID"].tolist(), [11, 22])

        queries = [json.loads(call.kwargs["params"]["input_json"]) for call in mock_get.call_args_list]
        self.assertEqual([query["cursor"] for query in queries], ["*", "next"])
        for query in queries:
            self.assertEqual(query["filter"], 0)
            self.assertIs(query["use_review_quality"], False)
            self.assertEqual(query["date_range_end"] - query["date_range_start"], 7 * 86400)

    def test_version_is_semantic_version(self):
        self.assertRegex(__version__, r"^\d+\.\d+\.\d+$")

    def test_semantic_version_comparison(self):
        self.assertEqual(parse_semantic_version("v1.0.1"), (1, 0, 1))
        self.assertEqual(compare_versions("v1.0.1", "1.0.0"), 1)
        self.assertEqual(compare_versions("1.0.0", "v1.0.0"), 0)
        self.assertEqual(compare_versions("0.9.9", "1.0.0"), -1)
        with self.assertRaises(ValueError):
            parse_semantic_version("latest")

    @patch("steam_review_scraper_core.requests.get")
    def test_latest_github_release_metadata(self, mock_get):
        mock_get.return_value = FakeResponse({
            "tag_name": "v1.0.1",
            "html_url": (
                "https://github.com/jiantoucn/steam-review-scraper/"
                "releases/tag/v1.0.1"
            ),
        })
        release = get_latest_github_release(proxy="http://127.0.0.1:7890")
        self.assertEqual(release["tag_name"], "v1.0.1")
        self.assertTrue(release["html_url"].endswith("/v1.0.1"))
        _, kwargs = mock_get.call_args
        self.assertEqual(kwargs["timeout"], 10)
        self.assertEqual(
            kwargs["proxies"],
            {
                "http": "http://127.0.0.1:7890",
                "https": "http://127.0.0.1:7890",
            },
        )
        self.assertIn("User-Agent", kwargs["headers"])

        mock_get.return_value = FakeResponse({"tag_name": "not-a-version"})
        with self.assertRaises(ValueError):
            get_latest_github_release()

    def test_extract_app_id(self):
        self.assertEqual(extract_app_id("730"), "730")
        self.assertEqual(
            extract_app_id(" HTTPS://STORE.STEAMPOWERED.COM/app/3669570/name/ "),
            "3669570",
        )
        self.assertEqual(extract_app_id(None), "")
        self.assertEqual(extract_app_id("游戏名"), "游戏名")

    def test_estimate_time_and_invalid_inputs(self):
        self.assertEqual(estimate_time(0, 100, 5, 3, 1), "未知")
        self.assertEqual(estimate_time(10, 0, 5, 3, 1), "未知")
        self.assertIn("秒", estimate_time(100, 100, 5, 999, 1))
        self.assertIn("分钟", estimate_time(1000, 100, 5, 3, 2))

    def test_validate_per_page_enforces_steam_limit(self):
        self.assertEqual(validate_per_page("100"), 100)
        self.assertEqual(validate_per_page(1), 1)
        for invalid in (0, 101, 1000, "abc", None):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    validate_per_page(invalid)

    def test_clean_review_content_is_complete_and_non_mutating(self):
        original = pd.DataFrame({"评测内容": ["a\x00\x01\x0bb\n\t", None]})
        cleaned = clean_review_content(original)
        self.assertEqual(cleaned.iloc[0, 0], "ab\n\t")
        self.assertTrue(pd.isna(cleaned.iloc[1, 0]))
        self.assertIn("\x00", original.iloc[0, 0])

    def test_save_all_formats_and_reject_unknown(self):
        frame = pd.DataFrame({
            "作者ID": ["123"],
            "发布日期": ["2024-01-02 03:04:05"],
            "评测内容": ["测\x01试"],
        })
        with tempfile.TemporaryDirectory() as directory:
            xlsx = os.path.join(directory, "reviews.xlsx")
            csv = os.path.join(directory, "reviews.csv")
            json_path = os.path.join(directory, "reviews.json")
            save_reviews(frame, xlsx, "xlsx")
            save_reviews(frame, csv, ".CSV")
            save_reviews(frame, json_path, "json")
            self.assertTrue(os.path.exists(xlsx))
            with open(csv, "rb") as handle:
                self.assertEqual(handle.read(3), b"\xef\xbb\xbf")
            with open(json_path, encoding="utf-8") as handle:
                self.assertEqual(json.load(handle)[0]["评测内容"], "测试")
            with self.assertRaises(ValueError):
                save_reviews(frame, os.path.join(directory, "bad.txt"), "txt")

    @patch("steam_review_scraper_core.requests.get")
    def test_lookup_helpers_validate_http_and_payload(self, mock_get):
        mock_get.side_effect = [
            FakeResponse({"730": {"success": True, "data": {"name": "CS2"}}}),
            FakeResponse({"items": [{"id": 730, "name": "CS2"}]}),
            FakeResponse({}, status_code=500),
        ]
        self.assertEqual(get_game_name("730"), "CS2")
        self.assertEqual(search_games("CS2"), [("730", "CS2")])
        self.assertIsNone(get_game_name("730"))
        self.assertEqual(search_games("  "), [])

    @patch("steam_review_scraper_core.requests.get")
    def test_review_count_uses_matching_total_and_distinguishes_failure(self, mock_get):
        mock_get.side_effect = [
            steam_review_page({"total_matching": 4, "query_summary": {"total_reviews": 53}}),
            steam_review_page({"total_matching": 0}),
            FakeResponse({}, status_code=500),
        ]
        now = 1796000000
        with patch("steam_review_scraper_core.time.time", return_value=now):
            count = get_review_count(
                "4703050", language="japanese", review_type="negative",
                purchase_type="non_steam", filter_type="updated", day_range=7,
            )
        self.assertEqual(count, 4)
        request = mock_get.call_args
        self.assertEqual(request.args[0], "https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/")
        self.assertEqual(json.loads(request.kwargs["params"]["input_json"]), {
            "appid": 4703050, "languages": ["japanese"], "review_type": 2,
            "purchase_type": 2, "filter": 2, "date_range_start": now - 7 * 86400,
            "date_range_end": now, "num_per_page": 1, "cursor": "*",
        })
        self.assertEqual(get_review_count("4703050"), 0)
        self.assertIsNone(get_review_count("4703050"))

    @patch("steam_review_scraper_core.requests.get")
    def test_http_200_html_reports_a_review_api_error(self, mock_get):
        response = requests.Response()
        response.status_code = 200
        response._content = b"<html>Steam</html>"
        mock_get.return_value = response
        logs = []
        frame, _ = get_steam_reviews(
            "730", retry_count=0, log_func=logs.append, locale="en",
        )
        self.assertTrue(frame.empty)
        self.assertTrue(any("non-JSON content (HTTP 200)" in line for line in logs))
        self.assertFalse(any("No more reviews" in line for line in logs))

    @patch("steam_review_scraper_core.requests.get")
    def test_pagination_deduplicates_and_stops_without_extra_sleep(self, mock_get):
        first = {
            "reviews": [
                make_review(1, 11, 300),
                make_review(2, 22, 200),
            ],
            "cursor": "page+2/=",
        }
        second = {
            "reviews": [
                make_review(2, 22, 200),
                make_review(3, 33, 100),
            ],
            "cursor": "page-3",
        }
        mock_get.side_effect = [steam_review_page(first), steam_review_page(second)]
        progress = []
        frame, cursor = get_steam_reviews(
            "730",
            max_reviews=3,
            interval=0,
            jitter=0,
            progress_func=progress.append,
        )
        self.assertEqual(len(frame), 3)
        self.assertEqual(frame["作者ID"].tolist(), ["11", "22", "33"])
        self.assertEqual(cursor, "page+2/=")
        self.assertEqual(progress, [2, 3])
        self.assertEqual(mock_get.call_count, 2)
        queries = [json.loads(call.kwargs["params"]["input_json"]) for call in mock_get.call_args_list]
        self.assertEqual([query["cursor"] for query in queries], ["*", "page+2/="])
        self.assertEqual(queries[0]["languages"], ["all"])
        self.assertEqual(queries[0]["purchase_type"], 1)

    @patch("steam_review_scraper_core.requests.get")
    def test_failed_page_does_not_poison_dedup_state(self, mock_get):
        bad = make_review(2, 22, 200)
        bad["author"]["playtime_forever"] = "invalid"
        good_second = make_review(2, 22, 200)
        payload_bad = {
            "reviews": [make_review(1, 11, 300), bad],
            "cursor": "page-2",
        }
        payload_retry = {
            "reviews": [make_review(1, 11, 300), good_second],
            "cursor": None,
        }
        mock_get.side_effect = [
            steam_review_page(payload_bad),
            steam_review_page(payload_retry),
        ]
        frame, _ = get_steam_reviews(
            "730", interval=0, retry_interval=0, retry_count=1
        )
        self.assertEqual(frame["作者ID"].tolist(), ["11", "22"])

    @patch("steam_review_scraper_core.requests.get")
    def test_missing_optional_fields_do_not_retry_page(self, mock_get):
        payload = {
            "reviews": [{
                "recommendationid": "1",
                "author": {},
                "timestamp_created": None,
                "review": "",
            }],
            "cursor": None,
        }
        mock_get.return_value = steam_review_page(payload)
        frame, _ = get_steam_reviews("730", interval=0, retry_count=0)
        self.assertEqual(len(frame), 1)
        self.assertEqual(frame.iloc[0]["作者ID"], "")
        self.assertEqual(frame.iloc[0]["评测内容"], "[无内容]")
        self.assertTrue(pd.isna(frame.iloc[0]["发布日期"]))
        self.assertEqual(mock_get.call_count, 1)

    @patch("steam_review_scraper_core.requests.get")
    def test_cutoff_excludes_old_rows(self, mock_get):
        mock_get.return_value = steam_review_page({
            "reviews": [
                make_review(1, 11, 300),
                make_review(2, 22, 199),
            ],
            "cursor": "unused",
        })
        frame, _ = get_steam_reviews(
            "730", interval=0, stop_before_timestamp=200
        )
        self.assertEqual(frame["作者ID"].tolist(), ["11"])

    @patch("steam_review_scraper_core.requests.get")
    def test_cutoff_does_not_stop_non_chronological_pagination(self, mock_get):
        mock_get.side_effect = [
            steam_review_page({"reviews": [make_review(1, 11, 199)], "cursor": "next"}),
            steam_review_page({"reviews": [make_review(2, 22, 300)]}),
        ]
        frame, _ = get_steam_reviews(
            "730", filter_type="updated", interval=0, stop_before_timestamp=200,
        )
        self.assertEqual(frame["作者ID"].tolist(), ["22"])

    def test_retry_wait_is_interruptible(self):
        stopped = threading.Event()

        def timeout_then_cancel(*args, **kwargs):
            threading.Timer(0.02, stopped.set).start()
            raise requests.Timeout()

        started = time.monotonic()
        with patch("steam_review_scraper_core.requests.get", side_effect=timeout_then_cancel):
            frame, _ = get_steam_reviews(
                "730",
                retry_count=3,
                retry_interval=10,
                stop_event=stopped,
            )
        self.assertTrue(frame.empty)
        self.assertLess(time.monotonic() - started, 1)

    def test_extreme_dates_ignore_invalid_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "dates.csv")
            pd.DataFrame({
                "发布日期": ["invalid", "2024-01-01", "2024-01-03"]
            }).to_csv(path, index=False, encoding="utf_8_sig")
            self.assertLess(
                get_oldest_scrape_date(path),
                get_latest_scrape_date(path),
            )

    def test_invalid_scrape_arguments(self):
        with self.assertRaises(ValueError):
            get_steam_reviews("not-an-id")
        with self.assertRaises(ValueError):
            get_steam_reviews("730", max_reviews=-1)


@unittest.skipUnless(
    os.environ.get("RUN_STEAM_NETWORK_TESTS") == "1",
    "设置 RUN_STEAM_NETWORK_TESTS=1 才运行网络冒烟测试",
)
class SteamNetworkSmokeTests(unittest.TestCase):
    def test_api_smoke(self):
        self.assertIn("Counter", get_game_name("730") or "")
        self.assertTrue(search_games("CS2"))
        self.assertGreater(get_review_count("730", language="schinese") or 0, 0)
        frame, _ = get_steam_reviews(
            "730", max_reviews=1, language="schinese", interval=0
        )
        self.assertEqual(len(frame), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
