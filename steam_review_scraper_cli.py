#!/usr/bin/env python3
"""steam-review-scraper - bilingual CLI entry point (no GUI dependency).

使用 ``--ui-language zh-CN|en`` 切换命令行帮助与运行消息。
"""
from steam_review_scraper_core import run_cli

if __name__ == '__main__':
    run_cli()
