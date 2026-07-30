#!/usr/bin/env python3
"""steam-review-scraper - CLI 入口（无 GUI 依赖）
打包时不引入 tkinter，体积更小。
"""
from steam_review_scraper_core import run_cli

if __name__ == '__main__':
    run_cli()
