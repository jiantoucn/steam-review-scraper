#!/usr/bin/env python3
"""steam-review-scraper - GUI 界面（tkinter）
依赖 steam_review_scraper_core.py。
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import queue
import os
import sys
import json
import time
import webbrowser
from datetime import datetime

import pandas as pd
import requests

# 从核心模块导入所有公共 API
from steam_review_scraper_core import (
    APP_VERSION, CONFIG_FILE, LEGACY_CONFIG_FILE, OUTPUT_PREFIX, REVIEWS_DIR,
    MAX_REVIEWS_PER_REQUEST, GITHUB_RELEASES_URL,
    LANGUAGES, REVIEW_TYPES, PURCHASE_TYPES, FILTER_TYPES,
    SORT_DIRECTIONS, OUTPUT_FORMATS,
    extract_app_id, get_game_name, search_games, get_review_count,
    estimate_time, get_steam_reviews, save_reviews, validate_per_page,
    get_latest_scrape_date, get_oldest_scrape_date,
    get_system_proxy, get_latest_github_release, compare_versions,
)


class SteamReviewApp:
    def __init__(self, root):
        self.root = root
        self.root.title(f"steam-review-scraper v{APP_VERSION}")
        self.root.geometry("920x780")
        self.root.resizable(True, True)
        self.root.minsize(760, 640)

        self.log_queue = queue.Queue()
        self.stop_event = threading.Event()
        self.is_running = False
        self.df = None
        self.game_name_var = tk.StringVar(value="")
        # 工作线程只读取这些普通布尔值，避免跨线程访问 tkinter Variable。
        self.incremental_enabled = False
        self.resume_enabled = False

        self._configure_styles()
        self._build_ui()
        self._load_config()
        self._poll_log_queue()

    def _configure_styles(self):
        """集中配置颜色和间距，避免依赖第三方主题。"""
        self.colors = {
            'bg': '#f3f5f7',
            'surface': '#ffffff',
            'text': '#17212b',
            'muted': '#65717e',
            'accent': '#1a73e8',
            'accent_active': '#1558b0',
            'danger': '#d14343',
            'danger_active': '#ac3030',
            'success': '#1b7f50',
            'border': '#d9dee5',
            'log_bg': '#111827',
            'log_fg': '#dce4ee',
        }
        self.root.configure(bg=self.colors['bg'])
        style = ttk.Style(self.root)
        # clam 在 Windows 上允许按钮使用自定义颜色，同时仍保持原生 ttk 控件。
        if 'clam' in style.theme_names():
            style.theme_use('clam')
        default_font = ('Microsoft YaHei UI', 10)
        self.root.option_add('*Font', default_font)
        style.configure('.', background=self.colors['bg'], foreground=self.colors['text'])
        style.configure('TFrame', background=self.colors['bg'])
        style.configure('Surface.TFrame', background=self.colors['surface'])
        style.configure('TLabel', background=self.colors['bg'])
        style.configure('Surface.TLabel', background=self.colors['surface'])
        style.configure('Muted.TLabel', foreground=self.colors['muted'])
        style.configure('Surface.Muted.TLabel', background=self.colors['surface'],
                        foreground=self.colors['muted'])
        style.configure('TCheckbutton', background=self.colors['surface'])
        style.map('TCheckbutton', background=[('active', self.colors['surface'])])
        style.configure('Title.TLabel', font=('Microsoft YaHei UI', 18, 'bold'))
        style.configure('Subtitle.TLabel', foreground=self.colors['muted'])
        style.configure('Status.TLabel', font=('Microsoft YaHei UI', 10, 'bold'))
        style.configure('Success.Status.TLabel', foreground=self.colors['success'])
        style.configure('Surface.Success.Status.TLabel', background=self.colors['surface'],
                        foreground=self.colors['success'],
                        font=('Microsoft YaHei UI', 10, 'bold'))
        style.configure('Surface.Error.Status.TLabel', background=self.colors['surface'],
                        foreground=self.colors['danger'],
                        font=('Microsoft YaHei UI', 10, 'bold'))
        style.configure('Error.Status.TLabel', foreground=self.colors['danger'])
        style.configure('TLabelframe', background=self.colors['surface'],
                        bordercolor=self.colors['border'], relief='solid')
        style.configure('TLabelframe.Label', background=self.colors['surface'],
                        font=('Microsoft YaHei UI', 10, 'bold'))
        style.configure('TNotebook', background=self.colors['bg'], borderwidth=0)
        style.configure('TNotebook.Tab', padding=(16, 8), font=('Microsoft YaHei UI', 10))
        style.map('TNotebook.Tab',
                  background=[('selected', self.colors['surface'])],
                  foreground=[('selected', self.colors['accent'])])
        style.configure('TButton', padding=(10, 6))
        style.configure('Accent.TButton', background=self.colors['accent'],
                        foreground='white', font=('Microsoft YaHei UI', 10, 'bold'))
        style.map('Accent.TButton',
                  background=[('active', self.colors['accent_active']),
                              ('disabled', '#9dbfe8')])
        style.configure('Danger.TButton', background=self.colors['danger'],
                        foreground='white')
        style.map('Danger.TButton',
                  background=[('active', self.colors['danger_active']),
                              ('disabled', '#d9a0a0')])
        style.configure('Horizontal.TProgressbar', troughcolor='#dfe6ee',
                        background=self.colors['accent'], borderwidth=0)

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=(18, 14, 18, 16))
        main.pack(fill=tk.BOTH, expand=True)

        header = ttk.Frame(main)
        header.pack(fill=tk.X, pady=(0, 12))
        ttk.Label(header, text="steam-review-scraper", style='Title.TLabel').pack(anchor=tk.W)
        ttk.Label(
            header,
            text="搜索游戏、精细筛选评测，并自动导出为结构化文件",
            style='Subtitle.TLabel'
        ).pack(anchor=tk.W, pady=(2, 0))

        notebook = ttk.Notebook(main)
        notebook.pack(fill=tk.X, pady=(0, 10))
        basic_tab = ttk.Frame(notebook, padding=12, style='Surface.TFrame')
        filter_tab = ttk.Frame(notebook, padding=12, style='Surface.TFrame')
        advanced_tab = ttk.Frame(notebook, padding=12, style='Surface.TFrame')
        fields_tab = ttk.Frame(notebook, padding=12, style='Surface.TFrame')
        about_tab = ttk.Frame(notebook, padding=12, style='Surface.TFrame')
        notebook.add(basic_tab, text=" 任务与输出 ")
        notebook.add(filter_tab, text=" 筛选与语言 ")
        notebook.add(advanced_tab, text=" 请求与代理 ")
        notebook.add(fields_tab, text=" 导出字段 ")
        notebook.add(about_tab, text=" 关于 ")

        basic = ttk.LabelFrame(basic_tab, text="抓取目标", padding=10)
        basic.pack(fill=tk.X, pady=(0, 10))
        basic.columnconfigure(1, weight=1)

        ttk.Label(basic, text="App ID / 游戏名", style='Surface.TLabel').grid(
            row=0, column=0, sticky=tk.W, padx=(0, 8), pady=5)
        self.appid_entry = ttk.Entry(basic)
        self.appid_entry.grid(row=0, column=1, sticky=tk.EW, pady=5)
        self.appid_entry.bind('<FocusOut>', self._extract_appid)
        self.appid_entry.bind('<Return>', self._extract_appid)
        ttk.Button(basic, text="搜索", command=self._search_game).grid(
            row=0, column=2, padx=(8, 4), pady=5)
        ttk.Button(basic, text="查询详情", command=self._lookup_game).grid(
            row=0, column=3, pady=5)
        ttk.Label(basic, textvariable=self.game_name_var,
                  style='Surface.Success.Status.TLabel').grid(
            row=1, column=1, columnspan=3, sticky=tk.W, pady=(0, 4))

        ttk.Label(basic, text="批量文件", style='Surface.TLabel').grid(
            row=2, column=0, sticky=tk.W, padx=(0, 8), pady=5)
        self.batch_file_var = tk.StringVar(value="")
        ttk.Entry(basic, textvariable=self.batch_file_var).grid(
            row=2, column=1, sticky=tk.EW, pady=5)
        ttk.Button(basic, text="选择文件", command=self._browse_batch_file).grid(
            row=2, column=2, padx=(8, 4), pady=5)
        ttk.Button(basic, text="清空", command=self._clear_batch_file).grid(
            row=2, column=3, pady=5)
        ttk.Label(basic, text="文本文件中每行填写一个 App ID 或商店链接",
                  style='Surface.Muted.TLabel').grid(
                      row=3, column=1, columnspan=3, sticky=tk.W)

        options = ttk.LabelFrame(basic_tab, text="数量与输出", padding=10)
        options.pack(fill=tk.X)
        options.columnconfigure(5, weight=1)
        ttk.Label(options, text="抓取数量", style='Surface.TLabel').grid(row=0, column=0, sticky=tk.W)
        self.limit_entry = ttk.Entry(options, width=10)
        self.limit_entry.insert(0, "0")
        self.limit_entry.grid(row=0, column=1, padx=(8, 4), sticky=tk.W)
        ttk.Label(options, text="0 表示全部", style='Surface.Muted.TLabel').grid(
            row=0, column=2, sticky=tk.W)
        ttk.Label(options, text="抓取方向", style='Surface.TLabel').grid(
            row=0, column=3, padx=(22, 0), sticky=tk.W)
        self.sort_dir_var = tk.StringVar(value='从最新开始')
        ttk.Combobox(options, textvariable=self.sort_dir_var, values=list(SORT_DIRECTIONS.values()),
                     state='readonly', width=14).grid(row=0, column=4, padx=(8, 0), sticky=tk.W)

        out_frame = ttk.Frame(options, style='Surface.TFrame')
        out_frame.grid(row=1, column=0, columnspan=6, sticky=tk.EW, pady=(12, 0))
        out_frame.columnconfigure(3, weight=1)
        ttk.Label(out_frame, text="保存格式", style='Surface.TLabel').grid(row=0, column=0, sticky=tk.W)
        self.fmt_var = tk.StringVar(value='Excel (.xlsx)')
        ttk.Combobox(out_frame, textvariable=self.fmt_var, values=list(OUTPUT_FORMATS.values()),
                     state='readonly', width=18).grid(row=0, column=1, padx=(8, 22))
        ttk.Label(out_frame, text="保存位置", style='Surface.TLabel').grid(row=0, column=2, sticky=tk.W)
        self.save_dir_var = tk.StringVar(value=REVIEWS_DIR)
        ttk.Entry(out_frame, textvariable=self.save_dir_var).grid(
            row=0, column=3, padx=8, sticky=tk.EW)
        ttk.Button(out_frame, text="浏览", command=self._browse_dir).grid(row=0, column=4)
        self.incremental_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(out_frame, text="增量更新（只抓取新评测）",
                        variable=self.incremental_var).grid(row=1, column=0, columnspan=2,
                                                           sticky=tk.W, pady=(10, 0))
        self.resume_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(out_frame, text="断点续抓（补全中断任务）",
                        variable=self.resume_var).grid(row=1, column=2, columnspan=3,
                                                      sticky=tk.W, pady=(10, 0))

        filters = ttk.LabelFrame(filter_tab, text="评测筛选", padding=10)
        filters.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(filters, text="排序依据", style='Surface.TLabel').grid(row=0, column=0, sticky=tk.W)
        self.filter_type_var = tk.StringVar(value='按发布时间')
        ttk.Combobox(filters, textvariable=self.filter_type_var, values=list(FILTER_TYPES.values()),
                     state='readonly', width=14).grid(row=0, column=1, padx=(8, 22))
        ttk.Label(filters, text="评价类型", style='Surface.TLabel').grid(row=0, column=2, sticky=tk.W)
        self.review_type_var = tk.StringVar(value='全部')
        ttk.Combobox(filters, textvariable=self.review_type_var, values=list(REVIEW_TYPES.values()),
                     state='readonly', width=12).grid(row=0, column=3, padx=(8, 22))
        ttk.Label(filters, text="购买类型", style='Surface.TLabel').grid(row=0, column=4, sticky=tk.W)
        self.purchase_type_var = tk.StringVar(value='全部')
        ttk.Combobox(filters, textvariable=self.purchase_type_var, values=list(PURCHASE_TYPES.values()),
                     state='readonly', width=18).grid(row=0, column=5, padx=(8, 0))
        ttk.Label(filters, text="时间范围", style='Surface.TLabel').grid(
            row=1, column=0, sticky=tk.W, pady=(10, 0))
        self.day_range_var = tk.StringVar(value='全部')
        ttk.Combobox(filters, textvariable=self.day_range_var,
                     values=['全部', '最近7天', '最近30天', '最近90天', '最近180天', '最近365天'],
                     state='readonly', width=14).grid(row=1, column=1, padx=(8, 22), pady=(10, 0))

        lang_frame = ttk.LabelFrame(filter_tab, text="语言（可多选）", padding=10)
        lang_frame.pack(fill=tk.X)
        lang_btn_row = ttk.Frame(lang_frame, style='Surface.TFrame')
        lang_btn_row.pack(fill=tk.X, pady=(0, 8))
        self.all_lang_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(lang_btn_row, text="所有语言", variable=self.all_lang_var,
                        command=self._on_all_lang_toggle).pack(side=tk.LEFT)
        ttk.Button(lang_btn_row, text="全选", command=self._lang_select_all).pack(side=tk.LEFT, padx=(12, 4))
        ttk.Button(lang_btn_row, text="全不选", command=self._lang_deselect_all).pack(side=tk.LEFT, padx=4)
        ttk.Button(lang_btn_row, text="常用语言", command=self._lang_select_common).pack(side=tk.LEFT, padx=4)

        lang_scroll_canvas = tk.Canvas(
            lang_frame, height=130, highlightthickness=0, bg=self.colors['surface'])
        lang_scroll_canvas.pack(fill=tk.X)
        lang_inner = ttk.Frame(lang_scroll_canvas, style='Surface.TFrame')
        lang_window = lang_scroll_canvas.create_window((0, 0), window=lang_inner, anchor="nw")
        lang_inner.bind("<Configure>", lambda e: lang_scroll_canvas.configure(
            scrollregion=lang_scroll_canvas.bbox("all")))
        lang_scroll_canvas.bind("<Configure>", lambda e: lang_scroll_canvas.itemconfigure(
            lang_window, width=e.width))
        self.lang_vars = {}
        self.lang_checkbuttons = {}
        for index, (key, name) in enumerate((item for item in LANGUAGES.items() if item[0] != 'all')):
            var = tk.BooleanVar(value=False)
            self.lang_vars[key] = var
            cb = ttk.Checkbutton(lang_inner, text=name, variable=var)
            cb.grid(row=index // 6, column=index % 6, sticky=tk.W, padx=(2, 14), pady=3)
            self.lang_checkbuttons[key] = cb
        for column in range(6):
            lang_inner.columnconfigure(column, weight=1)

        req_frame = ttk.LabelFrame(advanced_tab, text="请求节奏", padding=10)
        req_frame.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(req_frame, text="每次请求", style='Surface.TLabel').grid(row=0, column=0, sticky=tk.W)
        self.per_page_var = tk.StringVar(value='100')
        ttk.Spinbox(req_frame, from_=1, to=MAX_REVIEWS_PER_REQUEST, textvariable=self.per_page_var,
                    width=7).grid(row=0, column=1, padx=(8, 4))
        ttk.Label(req_frame, text="条（Steam 上限 100）",
                  style='Surface.Muted.TLabel').grid(row=0, column=2)
        ttk.Label(req_frame, text="请求间隔", style='Surface.TLabel').grid(
            row=0, column=3, padx=(24, 0))
        self.interval_var = tk.StringVar(value='5')
        ttk.Spinbox(req_frame, from_=0.1, to=300, increment=0.5, textvariable=self.interval_var,
                    width=7).grid(row=0, column=4, padx=(8, 4))
        ttk.Label(req_frame, text="秒", style='Surface.TLabel').grid(row=0, column=5)
        ttk.Label(req_frame, text="随机浮动", style='Surface.TLabel').grid(
            row=0, column=6, padx=(24, 0))
        self.jitter_var = tk.StringVar(value='3')
        ttk.Spinbox(req_frame, from_=0, to=60, increment=0.5, textvariable=self.jitter_var,
                    width=7).grid(row=0, column=7, padx=(8, 4))
        ttk.Label(req_frame, text="秒", style='Surface.TLabel').grid(row=0, column=8)
        ttk.Label(req_frame, text="重试次数", style='Surface.TLabel').grid(
            row=1, column=0, sticky=tk.W, pady=(12, 0))
        self.retry_count_var = tk.StringVar(value='3')
        ttk.Spinbox(req_frame, from_=0, to=50, textvariable=self.retry_count_var,
                    width=7).grid(row=1, column=1, padx=(8, 4), pady=(12, 0))
        ttk.Label(req_frame, text="次", style='Surface.TLabel').grid(row=1, column=2, pady=(12, 0))
        ttk.Label(req_frame, text="重试间隔", style='Surface.TLabel').grid(
            row=1, column=3, padx=(24, 0), pady=(12, 0))
        self.retry_interval_var = tk.StringVar(value='60')
        ttk.Spinbox(req_frame, from_=1, to=3600, increment=10,
                    textvariable=self.retry_interval_var, width=7).grid(
                        row=1, column=4, padx=(8, 4), pady=(12, 0))
        ttk.Label(req_frame, text="秒", style='Surface.TLabel').grid(row=1, column=5, pady=(12, 0))

        proxy_frame = ttk.LabelFrame(advanced_tab, text="代理（可选）", padding=10)
        proxy_frame.pack(fill=tk.X)
        proxy_frame.columnconfigure(1, weight=1)
        ttk.Label(proxy_frame, text="代理地址", style='Surface.TLabel').grid(row=0, column=0, sticky=tk.W)
        self.proxy_entry = ttk.Entry(proxy_frame)
        self.proxy_entry.grid(row=0, column=1, padx=8, sticky=tk.EW)
        ttk.Button(proxy_frame, text="检测系统代理", command=self._detect_proxy).grid(row=0, column=2)
        self.proxy_status = ttk.Label(proxy_frame, text="", style='Surface.Muted.TLabel')
        self.proxy_status.grid(row=1, column=1, columnspan=2, sticky=tk.W, pady=(6, 0))

        fields_frame = ttk.LabelFrame(fields_tab, text="选择需要保存的列", padding=10)
        fields_frame.pack(fill=tk.X)
        self.field_vars = {}
        all_fields = [
            '作者ID', '作者游戏时长(小时)', '上次游玩时长(小时)',
            '发布日期', '最后更新', '好评/差评', '点赞数',
            '欢乐数', '评测内容', '评论语言', '是否免费获取'
        ]
        for i, field in enumerate(all_fields):
            var = tk.BooleanVar(value=True)
            self.field_vars[field] = var
            ttk.Checkbutton(fields_frame, text=field, variable=var).grid(
                row=i // 4, column=i % 4, sticky=tk.W, padx=(2, 28), pady=6)
        for column in range(4):
            fields_frame.columnconfigure(column, weight=1)
        ttk.Label(fields_tab, text="作者 ID 和发布日期会在内部用于去重，即使未导出也不会影响结果。",
                  style='Surface.Muted.TLabel').pack(anchor=tk.W, pady=(8, 0))

        about_frame = ttk.LabelFrame(about_tab, text="项目信息", padding=12)
        about_frame.pack(fill=tk.X)
        about_rows = [
            ("名称", "steam-review-scraper"),
            ("版本", f"v{APP_VERSION}"),
            ("开发者", "jiantoucn"),
            ("使用模型", "5.6 Sol、DeepSeek V4、MiMo V2.5 Pro"),
            ("开发软件", "TRAE、Claude Code、Codex"),
            ("许可证", "MIT License"),
            ("项目地址", "github.com/jiantoucn/steam-review-scraper"),
        ]
        for row, (label, value) in enumerate(about_rows):
            ttk.Label(about_frame, text=label, style='Surface.Muted.TLabel').grid(
                row=row, column=0, sticky=tk.NW, padx=(0, 18), pady=4)
            ttk.Label(about_frame, text=value, style='Surface.TLabel').grid(
                row=row, column=1, sticky=tk.W, pady=4)
        about_frame.columnconfigure(1, weight=1)

        update_frame = ttk.LabelFrame(about_tab, text="版本更新", padding=12)
        update_frame.pack(fill=tk.X, pady=(10, 0))
        self.update_status = ttk.Label(
            update_frame,
            text="可检查 GitHub Releases 中的最新版本",
            style='Surface.Muted.TLabel',
        )
        self.update_status.pack(anchor=tk.W, pady=(0, 10))
        update_buttons = ttk.Frame(update_frame, style='Surface.TFrame')
        update_buttons.pack(fill=tk.X)
        self.check_update_btn = ttk.Button(
            update_buttons,
            text="检查更新",
            command=self._check_for_updates,
        )
        self.check_update_btn.pack(side=tk.LEFT)
        self.download_update_btn = ttk.Button(
            update_buttons,
            text="前往下载",
            command=self._open_update_download,
            style='Accent.TButton',
        )
        self.latest_release_url = GITHUB_RELEASES_URL

        btn_frame = ttk.Frame(main)
        btn_frame.pack(fill=tk.X, pady=(0, 8))
        self.start_btn = ttk.Button(btn_frame, text="▶  开始抓取", command=self._start_scrape,
                                    style='Accent.TButton')
        self.start_btn.pack(side=tk.LEFT, padx=(0, 8))
        self.stop_btn = ttk.Button(btn_frame, text="■  停止", command=self._stop_scrape,
                                   state=tk.DISABLED, style='Danger.TButton')
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 8))
        self.preview_btn = ttk.Button(btn_frame, text="预览数据", command=self._preview_data, state=tk.DISABLED)
        self.preview_btn.pack(side=tk.LEFT)

        prog_frame = ttk.Frame(main)
        prog_frame.pack(fill=tk.X, pady=(0, 8))
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(prog_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X, pady=(0, 5))
        self.progress_label = ttk.Label(prog_frame, text="就绪", style='Status.TLabel')
        self.progress_label.pack(anchor=tk.W)

        log_frame = ttk.LabelFrame(main, text="运行日志", padding=6)
        log_frame.pack(fill=tk.BOTH, expand=True)
        self.log_text = tk.Text(
            log_frame, height=8, wrap=tk.WORD, state=tk.DISABLED,
            font=('Consolas', 9), bg=self.colors['log_bg'], fg=self.colors['log_fg'],
            insertbackground='white', relief=tk.FLAT, padx=10, pady=8,
            selectbackground=self.colors['accent'])
        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.pack(fill=tk.BOTH, expand=True)

    def _check_for_updates(self):
        self.check_update_btn.configure(state=tk.DISABLED)
        self.download_update_btn.pack_forget()
        self.update_status.configure(
            text="正在检查最新版本…",
            style='Surface.Muted.TLabel',
        )
        proxy = self.proxy_entry.get().strip() or None
        threading.Thread(
            target=self._check_for_updates_thread,
            args=(proxy,),
            daemon=True,
        ).start()

    def _check_for_updates_thread(self, proxy):
        try:
            release = get_latest_github_release(proxy=proxy)
        except requests.exceptions.Timeout:
            error = "检查超时，请确认网络或代理设置后重试"
            self.root.after(0, lambda: self._finish_update_check(error=error))
        except requests.exceptions.RequestException as exc:
            error = f"检查失败：{exc}"
            self.root.after(0, lambda: self._finish_update_check(error=error))
        except (TypeError, ValueError, KeyError):
            error = "GitHub 返回了无法识别的版本信息"
            self.root.after(0, lambda: self._finish_update_check(error=error))
        else:
            self.root.after(
                0,
                lambda: self._finish_update_check(release=release),
            )

    def _finish_update_check(self, release=None, error=None):
        self.check_update_btn.configure(state=tk.NORMAL)
        if error:
            self.update_status.configure(
                text=error,
                style='Surface.Error.Status.TLabel',
            )
            return

        latest_tag = release['tag_name']
        comparison = compare_versions(latest_tag, APP_VERSION)
        if comparison > 0:
            self.latest_release_url = release['html_url']
            self.update_status.configure(
                text=f"发现新版本 {latest_tag}，当前版本为 v{APP_VERSION}",
                style='Surface.Success.Status.TLabel',
            )
            self.download_update_btn.pack(side=tk.LEFT, padx=(8, 0))
        elif comparison == 0:
            self.update_status.configure(
                text=f"当前已是最新版本 v{APP_VERSION}",
                style='Surface.Success.Status.TLabel',
            )
        else:
            self.update_status.configure(
                text=(
                    f"当前版本 v{APP_VERSION} 高于最新公开版本 {latest_tag}，"
                    "无需更新"
                ),
                style='Surface.Muted.TLabel',
            )

    def _open_update_download(self):
        webbrowser.open(self.latest_release_url)

    def _browse_batch_file(self):
        f = filedialog.askopenfilename(filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")])
        if f:
            self.batch_file_var.set(f)

    def _clear_batch_file(self):
        self.batch_file_var.set("")

    def _on_all_lang_toggle(self):
        if self.all_lang_var.get():
            for var in self.lang_vars.values():
                var.set(False)
            for cb in self.lang_checkbuttons.values():
                cb.configure(state=tk.DISABLED)
        else:
            for cb in self.lang_checkbuttons.values():
                cb.configure(state=tk.NORMAL)

    def _get_selected_langs(self):
        if self.all_lang_var.get():
            return ['all']
        return [k for k, v in self.lang_vars.items() if v.get()]

    def _get_selected_fields(self):
        return [k for k, v in self.field_vars.items() if v.get()]

    def _lang_select_all(self):
        if self.all_lang_var.get():
            return
        for var in self.lang_vars.values():
            var.set(True)

    def _lang_deselect_all(self):
        if self.all_lang_var.get():
            return
        for var in self.lang_vars.values():
            var.set(False)

    def _lang_select_common(self):
        if self.all_lang_var.get():
            return
        common = ['schinese', 'tchinese', 'english', 'japanese', 'koreana']
        for k, var in self.lang_vars.items():
            var.set(k in common)

    def _get_filter_type_key(self):
        val = self.filter_type_var.get()
        for k, v in FILTER_TYPES.items():
            if v == val: return k
        return 'recent'

    def _get_sort_direction_key(self):
        val = self.sort_dir_var.get()
        for k, v in SORT_DIRECTIONS.items():
            if v == val: return k
        return 'desc'

    def _get_day_range(self):
        val = self.day_range_var.get()
        return {'全部': None, '最近7天': 7, '最近30天': 30, '最近90天': 90, '最近180天': 180, '最近365天': 365}.get(val)

    def _get_review_type_key(self):
        val = self.review_type_var.get()
        for k, v in REVIEW_TYPES.items():
            if v == val: return k
        return 'all'

    def _get_purchase_type_key(self):
        val = self.purchase_type_var.get()
        for k, v in PURCHASE_TYPES.items():
            if v == val: return k
        return 'all'

    def _get_fmt_key(self):
        val = self.fmt_var.get()
        for k, v in OUTPUT_FORMATS.items():
            if v == val: return k
        return 'xlsx'

    def _browse_dir(self):
        d = filedialog.askdirectory(initialdir=self.save_dir_var.get())
        if d:
            self.save_dir_var.set(d)

    def _log(self, msg):
        self.log_queue.put(msg)

    def _poll_log_queue(self):
        while not self.log_queue.empty():
            msg = self.log_queue.get_nowait()
            self.log_text.configure(state=tk.NORMAL)
            self.log_text.insert(tk.END, msg + "\n")
            self.log_text.see(tk.END)
            self.log_text.configure(state=tk.DISABLED)
        self.root.after(100, self._poll_log_queue)

    def _update_progress(self, val):
        self.progress_var.set(min(val, 100))
        self.progress_label.configure(
            text=f"正在抓取 · {min(val, 100):.1f}%",
            style='Status.TLabel'
        )

    def _search_game(self):
        query = self.appid_entry.get().strip()
        if not query:
            return
        if query.isdigit():
            self._lookup_game()
            return
        proxy = self.proxy_entry.get().strip() or None
        self.game_name_var.set("搜索中...")
        threading.Thread(target=self._search_game_thread, args=(query, proxy), daemon=True).start()

    def _search_game_thread(self, query, proxy):
        results = search_games(query, proxy)
        if not results:
            self.root.after(0, lambda: self.game_name_var.set("✗ 未找到"))
            return
        self.root.after(0, lambda: self._show_search_results(results))

    def _show_search_results(self, results):
        win = tk.Toplevel(self.root)
        win.title("选择游戏")
        win.geometry("400x300")
        win.resizable(False, False)

        ttk.Label(win, text="双击选择游戏:").pack(pady=5)

        listbox = tk.Listbox(win, width=50, height=15)
        listbox.pack(padx=10, pady=5, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(listbox, orient=tk.VERTICAL, command=listbox.yview)
        listbox.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        for app_id, name in results:
            listbox.insert(tk.END, f"{app_id} - {name}")

        def on_select(event=None):
            sel = listbox.curselection()
            if not sel:
                return
            app_id = results[sel[0]][0]
            self.appid_entry.delete(0, tk.END)
            self.appid_entry.insert(0, app_id)
            win.destroy()
            self._lookup_game()

        listbox.bind('<Double-Button-1>', on_select)

        btn_frame = ttk.Frame(win)
        btn_frame.pack(pady=5)
        ttk.Button(btn_frame, text="确定", command=on_select).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="取消", command=win.destroy).pack(side=tk.LEFT, padx=5)

        self.game_name_var.set("")

    def _lookup_game(self):
        app_id = self.appid_entry.get().strip()
        if not app_id:
            return
        app_id = extract_app_id(app_id)
        proxy = self.proxy_entry.get().strip() or None
        self.game_name_var.set("查询中...")

        try:
            per_page = validate_per_page(self.per_page_var.get())
        except ValueError:
            per_page = 100
        try:
            interval = max(0.1, float(self.interval_var.get()))
        except ValueError:
            interval = 5.0
        selected_langs = self._get_selected_langs()

        threading.Thread(target=self._lookup_game_thread, args=(
            app_id, proxy, per_page, interval, selected_langs), daemon=True).start()

    def _lookup_game_thread(self, app_id, proxy, per_page, interval, selected_langs):
        name = get_game_name(app_id, proxy)
        if not name:
            self.root.after(0, lambda: self.game_name_var.set("✗ 未找到"))
            return

        if selected_langs == ['all']:
            count = get_review_count(app_id, proxy=proxy)
            est = estimate_time(count, per_page, interval, 0, 1)
            if count > 0:
                display = f"✓ {name}  |  {count:,} 条  |  {est}"
            else:
                display = f"✓ {name}"
        else:
            total = 0
            total_pages = 0
            lang_count = len(selected_langs)
            for lang in selected_langs:
                c = get_review_count(app_id, language=lang, proxy=proxy)
                total += c
                total_pages += -(-c // per_page)

            total_seconds = total_pages * interval
            if total_seconds < 60:
                est = f"约 {int(total_seconds)} 秒"
            elif total_seconds < 3600:
                est = f"约 {int(total_seconds // 60)} 分钟"
            else:
                h = int(total_seconds // 3600)
                m = int((total_seconds % 3600) // 60)
                est = f"约 {h} 小时 {m} 分钟"

            if total > 0:
                display = f"✓ {name}  |  {total:,} 条 ({lang_count}种语言)  |  {est}"
            else:
                display = f"✓ {name}"

        self.root.after(0, lambda: self.game_name_var.set(display))

    def _extract_appid(self, event=None):
        current = self.appid_entry.get()
        extracted = extract_app_id(current)
        if extracted != current:
            self.appid_entry.delete(0, tk.END)
            self.appid_entry.insert(0, extracted)

    def _detect_proxy(self):
        proxy = get_system_proxy()
        self.proxy_entry.delete(0, tk.END)
        if proxy:
            self.proxy_entry.insert(0, proxy)
            self.proxy_status.configure(
                text="✓ 已检测到系统代理", style='Surface.Success.Status.TLabel')
        else:
            self.proxy_status.configure(
                text="✗ 未检测到系统代理", style='Surface.Error.Status.TLabel')

    def _validate_inputs(self):
        batch_file = self.batch_file_var.get().strip()
        if batch_file:
            if not os.path.exists(batch_file):
                messagebox.showwarning("提示", "批量文件不存在")
                return None
            return 'batch', None

        app_id = self.appid_entry.get().strip()
        if not app_id:
            messagebox.showwarning("提示", "请输入 App ID 或选择批量文件")
            return None
        app_id = extract_app_id(app_id)
        if not app_id.isdigit():
            messagebox.showwarning("提示", "App ID 必须为数字")
            return None

        limit_str = self.limit_entry.get().strip()
        try:
            limit = int(limit_str) if limit_str else 0
            if limit == 0:
                limit = None
            elif limit < 0:
                messagebox.showwarning("提示", "抓取数量必须 >= 0")
                return None
        except ValueError:
            messagebox.showwarning("提示", "抓取数量必须为数字")
            return None

        return 'single', app_id, limit

    def _get_scraper_params(self):
        try:
            per_page = validate_per_page(self.per_page_var.get())
        except ValueError as exc:
            messagebox.showwarning("请求数量无效", str(exc))
            return None
        try:
            interval = max(0.1, float(self.interval_var.get()))
        except ValueError:
            interval = 5.0
        try:
            jitter = max(0, float(self.jitter_var.get()))
        except ValueError:
            jitter = 3.0
        try:
            retry_count = max(0, int(self.retry_count_var.get()))
        except ValueError:
            retry_count = 3
        try:
            retry_interval = max(1, float(self.retry_interval_var.get()))
        except ValueError:
            retry_interval = 60

        return {
            'per_page': per_page, 'interval': interval,
            'jitter': jitter, 'retry_count': retry_count,
            'retry_interval': retry_interval,
        }

    def _start_scrape(self):
        result = self._validate_inputs()
        if not result:
            return

        selected_langs = self._get_selected_langs()
        if not selected_langs:
            messagebox.showwarning("提示", "请至少选择一种语言")
            return

        params = self._get_scraper_params()
        if params is None:
            return

        self.stop_event.clear()
        self.is_running = True
        self.df = None
        self.incremental_enabled = self.incremental_var.get()
        self.resume_enabled = self.resume_var.get()
        self.start_btn.configure(state=tk.DISABLED)
        self.stop_btn.configure(state=tk.NORMAL)
        self.preview_btn.configure(state=tk.DISABLED)
        self.progress_var.set(0)
        self.progress_label.configure(text="抓取中...")
        self._log(f"{'='*50}")

        proxy = self.proxy_entry.get().strip() or None
        rt = self._get_review_type_key()
        pt = self._get_purchase_type_key()
        ft = self._get_filter_type_key()
        sd = self._get_sort_direction_key()
        dr = self._get_day_range()
        fmt = self._get_fmt_key()
        save_dir = self.save_dir_var.get()
        selected_fields = self._get_selected_fields()

        self._save_config()

        if result[0] == 'batch':
            batch_file = self.batch_file_var.get().strip()
            threading.Thread(target=self._batch_scrape_thread, args=(
                batch_file, selected_langs, rt, pt, ft, sd, dr, proxy,
                fmt, save_dir, params, selected_fields), daemon=True).start()
        else:
            _, app_id, limit = result
            threading.Thread(target=self._scrape_single_thread, args=(
                app_id, limit, selected_langs, rt, pt, ft, sd, dr, proxy,
                fmt, save_dir, params, selected_fields), daemon=True).start()

    def _scrape_single_thread(self, app_id, limit, selected_langs, rt, pt, ft, sd, dr, proxy, fmt, save_dir, params, selected_fields):
        try:
            self._scrape_game(app_id, limit, selected_langs, rt, pt, ft, sd, dr, proxy, fmt, save_dir, params, selected_fields)
            self.root.after(0, lambda: self._on_scrape_done(self.df is not None and len(self.df) or 0))
        except Exception as e:
            self._log(f"[错误] 抓取异常: {type(e).__name__}: {e}")
            self.root.after(0, self._on_scrape_done_error)

    def _batch_scrape_thread(self, batch_file, selected_langs, rt, pt, ft, sd, dr, proxy, fmt, save_dir, params, selected_fields):
        try:
            with open(batch_file, 'r', encoding='utf-8') as f:
                lines = [line.strip() for line in f if line.strip()]

            app_ids = []
            for line in lines:
                aid = extract_app_id(line)
                if aid and aid.isdigit():
                    app_ids.append(aid)
                else:
                    self._log(f"[跳过] 无法识别: {line}")

            if not app_ids:
                self._log("[错误] 批量文件中没有有效的 App ID")
                self.root.after(0, self._on_scrape_done_error)
                return

            self._log(f"[批量] 共 {len(app_ids)} 个游戏待抓取")
            total_ok = 0

            for idx, app_id in enumerate(app_ids):
                if self.stop_event.is_set():
                    self._log("[停止] 用户已取消批量抓取。")
                    break

                self._log(f"\n[批量 {idx+1}/{len(app_ids)}] 开始抓取: {app_id}")
                try:
                    self._scrape_game(app_id, None, selected_langs, rt, pt, ft, sd, dr, proxy, fmt, save_dir, params, selected_fields)
                    count = len(self.df) if self.df is not None else 0
                    total_ok += count
                    self._log(f"[批量 {idx+1}/{len(app_ids)}] {app_id} 完成，共 {count} 条")
                except Exception as e:
                    self._log(f"[批量 {idx+1}/{len(app_ids)}] {app_id} 失败: {type(e).__name__}: {e}")

                if idx < len(app_ids) - 1:
                    self._log(f"[批量] 等待 5 秒后抓取下一个...")
                    time.sleep(5)

            self.root.after(0, lambda: self._on_scrape_done(total_ok))
        except Exception as e:
            self._log(f"[错误] 批量抓取异常: {type(e).__name__}: {e}")
            self.root.after(0, self._on_scrape_done_error)

    def _scrape_game(self, app_id, limit, selected_langs, rt, pt, ft, sd, dr, proxy, fmt, save_dir, params, selected_fields):
        all_dfs = []
        total_langs = len(selected_langs)
        old_df = None
        stop_before_ts = None

        # 增量 / 续抓模式
        resume_mode = False
        if self.incremental_enabled or self.resume_enabled:
            resume_mode = self.resume_enabled
            mode_label = "续抓" if resume_mode else "增量"
            file_name = f"{OUTPUT_PREFIX}-{app_id}.{fmt}"
            output_path = os.path.join(save_dir, file_name)

            # 续抓：不设截止点，全量抓取后靠合并去重
            if not resume_mode:
                stop_before_ts = get_latest_scrape_date(output_path)
                if stop_before_ts is not None:
                    cutoff_str = datetime.fromtimestamp(stop_before_ts).strftime('%Y-%m-%d %H:%M:%S')
                    self._log(f"[增量] 已有数据截止于: {cutoff_str}，只抓取新评测")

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
                    self._log(f"[{mode_label}] 已加载 {len(old_df)} 条旧数据")
                except Exception as e:
                    self._log(f"[警告] 无法加载已有文件: {e}，改为全量抓取")
                    stop_before_ts = None
            else:
                self._log(f"[{mode_label}] 无已有文件，改为全量抓取")

        for i, lang in enumerate(selected_langs):
            if self.stop_event.is_set():
                break

            lang_name = LANGUAGES.get(lang, lang) if lang != 'all' else '所有语言'
            self._log(f"[语言 {i+1}/{total_langs}] {lang_name}")

            total_expected = get_review_count(app_id, language=lang, proxy=proxy)
            if limit and limit < total_expected:
                total_expected = limit
            self._log(f"[语言 {i+1}/{total_langs}] {lang_name}: 预计 {total_expected:,} 条")

            def lang_progress(count, te=total_expected):
                if te and te > 0:
                    pct = min(count / te * 100, 100)
                else:
                    pct = 0
                self.root.after(0, lambda: self._update_progress(pct))

            df, _ = get_steam_reviews(
                app_id, max_reviews=limit, language=lang,
                review_type=rt, purchase_type=pt, filter_type=ft,
                sort_direction=sd, day_range=dr, proxy=proxy,
                per_page=params['per_page'], interval=params['interval'],
                jitter=params['jitter'], retry_count=params['retry_count'],
                retry_interval=params['retry_interval'],
                total_expected=total_expected, selected_fields=selected_fields,
                log_func=self._log, progress_func=lang_progress,
                stop_event=self.stop_event,
                stop_before_timestamp=stop_before_ts
            )

            if not df.empty:
                all_dfs.append(df)
                self._log(f"[语言 {i+1}/{total_langs}] {lang_name}: {len(df)} 条")

        if all_dfs:
            combined = pd.concat(all_dfs, ignore_index=True)
            dedup_cols = [c for c in ['作者ID', '发布日期'] if c in combined.columns]
            if dedup_cols:
                combined = combined.drop_duplicates(subset=dedup_cols, keep='last')

            # 增量合并
            if old_df is not None and not old_df.empty:
                for col in ['发布日期', '最后更新']:
                    if col in old_df.columns and old_df[col].dtype == object:
                        old_df[col] = pd.to_datetime(old_df[col])
                if '作者ID' in old_df.columns:
                    old_df['作者ID'] = old_df['作者ID'].astype(str).str.replace(r'\.0$', '', regex=True)
                if '作者ID' in combined.columns:
                    combined['作者ID'] = combined['作者ID'].astype(str)
                combined = pd.concat([combined, old_df], ignore_index=True)
                for col in ['作者ID', '发布日期', '最后更新']:
                    if col in combined.columns:
                        if col == '作者ID':
                            combined[col] = combined[col].astype(str).str.replace(r'\.0$', '', regex=True)
                        else:
                            combined[col] = pd.to_datetime(combined[col])
                if dedup_cols:
                    combined = combined.drop_duplicates(subset=dedup_cols, keep='first')
                added = len(combined) - len(old_df)
                self._log(f"[{mode_label}] 新增 {max(0, added)} 条，合并后共 {len(combined)} 条")

            if '发布日期' in combined.columns:
                if sd == 'asc':
                    combined = combined.sort_values('发布日期', ascending=True).reset_index(drop=True)
                else:
                    combined = combined.sort_values('发布日期', ascending=False).reset_index(drop=True)
            if limit and len(combined) > limit:
                combined = combined.head(limit)

            keep_cols = [c for c in selected_fields if c in combined.columns]
            if keep_cols:
                combined = combined[keep_cols]

            self.df = combined

            file_name = f"{OUTPUT_PREFIX}-{app_id}.{fmt}"
            file_path = os.path.join(save_dir, file_name)
            os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)
            try:
                save_reviews(combined, file_path, fmt=fmt)
                self._log(f"[保存] {file_path}")
            except Exception as e:
                self._log(f"[错误] 保存失败: {type(e).__name__}: {e}")
        elif old_df is not None and not old_df.empty:
            if resume_mode:
                self._log("[续抓] 未发现更旧的评测，无需续抓")
            else:
                self._log("[增量] 已是最新，无新增评测")
            self.df = pd.DataFrame()
        else:
            self.df = pd.DataFrame()

    def _on_scrape_done(self, count):
        self.is_running = False
        self.start_btn.configure(state=tk.NORMAL)
        self.stop_btn.configure(state=tk.DISABLED)
        if count > 0:
            self.preview_btn.configure(state=tk.NORMAL)
            self.progress_var.set(100)
            self.progress_label.configure(
                text=f"✓ 完成 · 共 {count} 条 · 已自动保存",
                style='Success.Status.TLabel'
            )
        else:
            self.progress_label.configure(text="未获取到新数据", style='Status.TLabel')

    def _on_scrape_done_error(self):
        self.is_running = False
        self.start_btn.configure(state=tk.NORMAL)
        self.stop_btn.configure(state=tk.DISABLED)
        self.progress_label.configure(text="抓取出错，请查看运行日志", style='Error.Status.TLabel')

    def _stop_scrape(self):
        self.stop_event.set()
        self.stop_btn.configure(state=tk.DISABLED)
        self.progress_label.configure(text="正在安全停止…", style='Status.TLabel')
        self._log("[停止] 正在停止...")

    def _preview_data(self):
        if self.df is None or self.df.empty:
            return

        win = tk.Toplevel(self.root)
        win.title(f"数据预览 (共 {len(self.df)} 条)")
        win.geometry("800x400")

        tree = ttk.Treeview(win, columns=list(self.df.columns), show='headings')
        for col in self.df.columns:
            tree.heading(col, text=col)
            if col == '评测内容':
                tree.column(col, width=250, minwidth=100)
            elif col == '作者ID':
                tree.column(col, width=160, minwidth=120)
            else:
                tree.column(col, width=100, minwidth=60)

        vsb = ttk.Scrollbar(win, orient=tk.VERTICAL, command=tree.yview)
        hsb = ttk.Scrollbar(win, orient=tk.HORIZONTAL, command=tree.xview)
        tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        win.grid_rowconfigure(0, weight=1)
        win.grid_columnconfigure(0, weight=1)

        for _, row in self.df.head(200).iterrows():
            values = [str(row[col])[:100] + "..." if len(str(row[col])) > 100 else str(row[col]) for col in self.df.columns]
            tree.insert('', tk.END, values=values)

    def _save_config(self):
        selected_langs = [k for k, v in self.lang_vars.items() if v.get()]
        selected_fields = [k for k, v in self.field_vars.items() if v.get()]
        config = {
            'proxy': self.proxy_entry.get().strip(),
            'all_languages': self.all_lang_var.get(),
            'languages': selected_langs,
            'review_type': self.review_type_var.get(),
            'purchase_type': self.purchase_type_var.get(),
            'filter_type': self.filter_type_var.get(),
            'sort_direction': self.sort_dir_var.get(),
            'day_range': self.day_range_var.get(),
            'format': self.fmt_var.get(),
            'save_dir': self.save_dir_var.get(),
            'limit': self.limit_entry.get().strip(),
            'per_page': self.per_page_var.get(),
            'interval': self.interval_var.get(),
            'jitter': self.jitter_var.get(),
            'retry_count': self.retry_count_var.get(),
            'retry_interval': self.retry_interval_var.get(),
            'batch_file': self.batch_file_var.get(),
            'selected_fields': selected_fields,
            'incremental': self.incremental_var.get(),
            'resume': self.resume_var.get(),
        }
        try:
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _load_config(self):
        config_path = CONFIG_FILE
        if not os.path.exists(config_path) and os.path.exists(LEGACY_CONFIG_FILE):
            config_path = LEGACY_CONFIG_FILE
        if not os.path.exists(config_path):
            return
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            if config.get('proxy'):
                self.proxy_entry.insert(0, config['proxy'])
            if config.get('all_languages'):
                self.all_lang_var.set(True)
                self._on_all_lang_toggle()
            elif config.get('languages'):
                for lk in config['languages']:
                    if lk in self.lang_vars:
                        self.lang_vars[lk].set(True)
            if config.get('review_type'): self.review_type_var.set(config['review_type'])
            if config.get('purchase_type'): self.purchase_type_var.set(config['purchase_type'])
            if config.get('filter_type'): self.filter_type_var.set(config['filter_type'])
            if config.get('sort_direction'): self.sort_dir_var.set(config['sort_direction'])
            if config.get('day_range'): self.day_range_var.set(config['day_range'])
            if config.get('format'): self.fmt_var.set(config['format'])
            if config.get('save_dir') and os.path.isdir(config['save_dir']):
                self.save_dir_var.set(config['save_dir'])
            if config.get('limit'):
                self.limit_entry.delete(0, tk.END)
                self.limit_entry.insert(0, config['limit'])
            if config.get('per_page'): self.per_page_var.set(config['per_page'])
            if config.get('interval'): self.interval_var.set(config['interval'])
            if config.get('jitter'): self.jitter_var.set(config['jitter'])
            if config.get('retry_count'): self.retry_count_var.set(config['retry_count'])
            if config.get('retry_interval'): self.retry_interval_var.set(config['retry_interval'])
            if config.get('batch_file'): self.batch_file_var.set(config['batch_file'])
            if config.get('selected_fields'):
                for field in self.field_vars:
                    self.field_vars[field].set(field in config['selected_fields'])
            if config.get('incremental'):
                self.incremental_var.set(True)
            if config.get('resume'):
                self.resume_var.set(True)
        except Exception:
            pass


if __name__ == '__main__':
    root = tk.Tk()
    app = SteamReviewApp(root)
    root.mainloop()
