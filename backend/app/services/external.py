"""
文件说明：外围市场实时数据服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import os  # 导入依赖模块或业务对象，供后续代码使用。
import random  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。
import time  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime, time as dt_time, timedelta, timezone  # 导入依赖模块或业务对象，供后续代码使用。
from io import StringIO  # 导入依赖模块或业务对象，供后续代码使用。
from threading import Lock  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Any  # 导入依赖模块或业务对象，供后续代码使用。
from urllib.parse import urlparse  # 导入依赖模块或业务对象，供后续代码使用。

import akshare as ak  # 导入依赖模块或业务对象，供后续代码使用。
import pandas as pd  # 导入依赖模块或业务对象，供后续代码使用。
import requests  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, select  # 导入依赖模块或业务对象，供后续代码使用。

try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
    import py_mini_racer  # 导入依赖模块或业务对象，供后续代码使用。
    from akshare.stock.cons import js_hash_text  # 导入依赖模块或业务对象，供后续代码使用。
except Exception:  # pragma: no cover - optional dependency path
    py_mini_racer = None # 设置 py_mini_racer，保存后续处理需要使用的值。
    js_hash_text = "" # 设置 js_hash_text，保存后续处理需要使用的值。

from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import ExternalWindSnapshot  # 导入依赖模块或业务对象，供后续代码使用。
from app.services.newsnow import fetch_feed  # 导入依赖模块或业务对象，供后续代码使用。
from app.utils.date_utils import get_next_trade_day, is_trade_day, resolve_date  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("service.external") # 设置 logger，保存后续处理需要使用的值。


def _env_int(name: str, default: int) -> int:  # 定义 _env_int 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return int(str(os.getenv(name, str(default))).strip())  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。


def _env_float(name: str, default: float) -> float:  # 定义 _env_float 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return float(str(os.getenv(name, str(default))).strip())  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。

US_INDEX_SPECS: tuple[tuple[str, str], ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    (".INX", "标普500"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    (".IXIC", "纳斯达克"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    (".DJI", "道琼斯"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
US_FAMOUS_SECTOR_SPECS: tuple[tuple[str, str], ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("科技类", "科技"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("金融类", "金融"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("医药食品类", "医药食品"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("媒体类", "媒体"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("汽车能源类", "汽车能源"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("制造零售类", "制造零售"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
HEADLINE_SOURCE_IDS: tuple[str, ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "wallstreetcn-quick", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "jin10", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "mktnews-flash", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)

US_SECTOR_TOP_N = 5 # 设置 US_SECTOR_TOP_N，保存后续处理需要使用的值。
US_INDUSTRY_TOP_N = 5 # 设置 US_INDUSTRY_TOP_N，保存后续处理需要使用的值。
US_STOCK_TOP_N = 5 # 设置 US_STOCK_TOP_N，保存后续处理需要使用的值。
US_THEME_TOP_N = 5 # 设置 US_THEME_TOP_N，保存后续处理需要使用的值。
US_STOCK_MAX_ABS_PCT = 80.0 # 设置 US_STOCK_MAX_ABS_PCT，保存后续处理需要使用的值。
US_REASON_MAX_CHARS = 260 # 设置 US_REASON_MAX_CHARS，保存后续处理需要使用的值。
HEADLINE_LIMIT = 8 # 设置 HEADLINE_LIMIT，保存后续处理需要使用的值。

EXTERNAL_CACHE_TTL_SECONDS = 120 # 设置 EXTERNAL_CACHE_TTL_SECONDS，保存后续处理需要使用的值。
EXTERNAL_REFRESH_INTERVAL_SECONDS = 3600 # 设置 EXTERNAL_REFRESH_INTERVAL_SECONDS，保存后续处理需要使用的值。
US_COLLECTION_START = dt_time(hour=21, minute=0)  # 北京时间 21:00 后（覆盖美股夜盘）
FINAL_REFRESH_START = dt_time(hour=5, minute=0)   # 北京时间 05:00 后视作收盘后阶段
AUCTION_CUTOFF = dt_time(hour=9, minute=25)        # A 股集合竞价截止前
A_SHARE_CLOSE_CUTOFF = dt_time(hour=15, minute=5) # 设置 A_SHARE_CLOSE_CUTOFF，保存后续处理需要使用的值。
BEIJING_TZ = timezone(timedelta(hours=8)) # 设置 BEIJING_TZ，保存后续处理需要使用的值。
_TIME_FMT = "%Y-%m-%d %H:%M:%S" # 设置 _TIME_FMT，保存后续处理需要使用的值。
AK_MIN_INTERVAL_SECONDS = 1.25 # 设置 AK_MIN_INTERVAL_SECONDS，保存后续处理需要使用的值。
AK_MAX_RETRIES = 2 # 设置 AK_MAX_RETRIES，保存后续处理需要使用的值。
AK_RETRY_BASE_SECONDS = 1.2 # 设置 AK_RETRY_BASE_SECONDS，保存后续处理需要使用的值。
US_MOVER_SOURCE = "sina" # 设置 US_MOVER_SOURCE，保存后续处理需要使用的值。
US_MARKET_BOARD_SOURCE = "tradingview" # 设置 US_MARKET_BOARD_SOURCE，保存后续处理需要使用的值。
TRADINGVIEW_SECTOR_URL = "https://www.tradingview.com/markets/stocks-usa/sectorandindustry-sector/" # 设置 TRADINGVIEW_SECTOR_URL，保存后续处理需要使用的值。
TRADINGVIEW_INDUSTRY_URL = "https://www.tradingview.com/markets/stocks-usa/sectorandindustry-industry/" # 设置 TRADINGVIEW_INDUSTRY_URL，保存后续处理需要使用的值。
TRADINGVIEW_TIMEOUT_SECONDS = max(10, _env_int("TRADINGVIEW_TIMEOUT_SECONDS", 18)) # 设置 TRADINGVIEW_TIMEOUT_SECONDS，保存后续处理需要使用的值。
TRADINGVIEW_CONNECT_TIMEOUT_SECONDS = max(3, _env_int("TRADINGVIEW_CONNECT_TIMEOUT_SECONDS", 8)) # 设置 TRADINGVIEW_CONNECT_TIMEOUT_SECONDS，保存后续处理需要使用的值。
TRADINGVIEW_READ_TIMEOUT_SECONDS = max(6, _env_int("TRADINGVIEW_READ_TIMEOUT_SECONDS", TRADINGVIEW_TIMEOUT_SECONDS)) # 设置 TRADINGVIEW_READ_TIMEOUT_SECONDS，保存后续处理需要使用的值。
TRADINGVIEW_MAX_RETRIES = min(4, max(1, _env_int("TRADINGVIEW_MAX_RETRIES", 3))) # 设置 TRADINGVIEW_MAX_RETRIES，保存后续处理需要使用的值。
TRADINGVIEW_RETRY_BASE_SECONDS = max(1, _env_int("TRADINGVIEW_RETRY_BASE_SECONDS", 2)) # 设置 TRADINGVIEW_RETRY_BASE_SECONDS，保存后续处理需要使用的值。
TRADINGVIEW_HEADERS = { # 设置 TRADINGVIEW_HEADERS，保存后续处理需要使用的值。
    "User-Agent": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ),
    "Accept-Language": "en-US,en;q=0.9", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
SINA_API_URL_TEMPLATE = ( # 设置 SINA_API_URL_TEMPLATE，保存后续处理需要使用的值。
    "https://stock.finance.sina.com.cn/usstock/api/jsonp.php/" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "IO.XSRV2.CallbackList[{token}]/{service}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
SINA_PAGE_SIZE = 20 # 设置 SINA_PAGE_SIZE，保存后续处理需要使用的值。
SINA_REQUEST_TIMEOUT_SECONDS = 12 # 设置 SINA_REQUEST_TIMEOUT_SECONDS，保存后续处理需要使用的值。
SINA_STOCK_SCAN_MAX_PAGES = 18 # 设置 SINA_STOCK_SCAN_MAX_PAGES，保存后续处理需要使用的值。
SINA_THEME_SCAN_MAX_PAGES = 10 # 设置 SINA_THEME_SCAN_MAX_PAGES，保存后续处理需要使用的值。
SINA_STOCK_MIN_MKTCAP = 300_000_000 # 设置 SINA_STOCK_MIN_MKTCAP，保存后续处理需要使用的值。
SINA_STOCK_MIN_VOLUME = 100_000 # 设置 SINA_STOCK_MIN_VOLUME，保存后续处理需要使用的值。
SINA_STOCK_MIN_PRICE = 0.5 # 设置 SINA_STOCK_MIN_PRICE，保存后续处理需要使用的值。
SINA_STOCK_MAX_ABS_PCT = 40.0 # 设置 SINA_STOCK_MAX_ABS_PCT，保存后续处理需要使用的值。
SINA_STOCK_SUFFIX_FILTER: tuple[str, ...] = ("W", "U", "R") # 执行当前语句，完成该位置对应的数据处理或流程控制。
SINA_MARKETS: tuple[str, ...] = ("NASDAQ", "NYSE") # 执行当前语句，完成该位置对应的数据处理或流程控制。
LONGCAT_REASON_ENABLED = str(os.getenv("LONGCAT_REASON_ENABLED", "true")).strip().lower() in { # 设置 LONGCAT_REASON_ENABLED，保存后续处理需要使用的值。
    "1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "true", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "yes", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "on", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
LONGCAT_API_KEY = str(os.getenv("LONGCAT_API_KEY", "")).strip() # 设置 LONGCAT_API_KEY，保存后续处理需要使用的值。
LONGCAT_BASE_URL = str(os.getenv("LONGCAT_BASE_URL", "https://api.longcat.chat")).rstrip("/") # 设置 LONGCAT_BASE_URL，保存后续处理需要使用的值。
LONGCAT_MODEL = ( # 设置 LONGCAT_MODEL，保存后续处理需要使用的值。
    str(os.getenv("LONGCAT_MODEL", "LongCat-Flash-Thinking-2601")).strip() # 调用这行代码对应的处理能力，推进当前业务流程。
    or "LongCat-Flash-Thinking-2601" # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
LONGCAT_TIMEOUT_SECONDS = max(20, _env_int("LONGCAT_TIMEOUT_SECONDS", 90)) # 设置 LONGCAT_TIMEOUT_SECONDS，保存后续处理需要使用的值。
LONGCAT_CONNECT_TIMEOUT_SECONDS = max(3, _env_int("LONGCAT_CONNECT_TIMEOUT_SECONDS", 10)) # 设置 LONGCAT_CONNECT_TIMEOUT_SECONDS，保存后续处理需要使用的值。
LONGCAT_READ_TIMEOUT_SECONDS = max(10, _env_int("LONGCAT_READ_TIMEOUT_SECONDS", LONGCAT_TIMEOUT_SECONDS)) # 设置 LONGCAT_READ_TIMEOUT_SECONDS，保存后续处理需要使用的值。
LONGCAT_MAX_RETRIES = min(5, max(1, _env_int("LONGCAT_MAX_RETRIES", 3))) # 设置 LONGCAT_MAX_RETRIES，保存后续处理需要使用的值。
LONGCAT_RETRY_BASE_SECONDS = max(1, _env_int("LONGCAT_RETRY_BASE_SECONDS", 2)) # 设置 LONGCAT_RETRY_BASE_SECONDS，保存后续处理需要使用的值。
LONGCAT_STREAM_MIN_MAX_TOKENS = max(2000, _env_int("LONGCAT_STREAM_MIN_MAX_TOKENS", 4000)) # 设置 LONGCAT_STREAM_MIN_MAX_TOKENS，保存后续处理需要使用的值。
LONGCAT_MAX_HEADLINES = max(4, _env_int("LONGCAT_MAX_HEADLINES", 8)) # 设置 LONGCAT_MAX_HEADLINES，保存后续处理需要使用的值。
LONGCAT_MAX_STOCKS = max(4, _env_int("LONGCAT_MAX_STOCKS", 8)) # 设置 LONGCAT_MAX_STOCKS，保存后续处理需要使用的值。
LONGCAT_MAX_SECTORS = max(3, _env_int("LONGCAT_MAX_SECTORS", 6)) # 设置 LONGCAT_MAX_SECTORS，保存后续处理需要使用的值。
LONGCAT_MAX_TOKENS = max(1000, _env_int("LONGCAT_MAX_TOKENS", 3200)) # 设置 LONGCAT_MAX_TOKENS，保存后续处理需要使用的值。
LONGCAT_MIN_CONFIDENCE = min(1.0, max(0.0, _env_int("LONGCAT_MIN_CONFIDENCE_PERCENT", 55) / 100.0)) # 设置 LONGCAT_MIN_CONFIDENCE，保存后续处理需要使用的值。
US_CLOSE_REPORT_ENABLED = str(os.getenv("US_CLOSE_REPORT_ENABLED", "true")).strip().lower() in { # 设置 US_CLOSE_REPORT_ENABLED，保存后续处理需要使用的值。
    "1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "true", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "yes", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "on", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
# Note: TAVILY_* values are loaded at module import time; restart/reload required after .env change.
TAVILY_API_KEY = str(os.getenv("TAVILY_API_KEY", "")).strip() # 设置 TAVILY_API_KEY，保存后续处理需要使用的值。
TAVILY_BASE_URL = str(os.getenv("TAVILY_BASE_URL", "https://api.tavily.com")).rstrip("/") # 设置 TAVILY_BASE_URL，保存后续处理需要使用的值。
TAVILY_TIMEOUT_SECONDS = max(10, _env_int("TAVILY_TIMEOUT_SECONDS", 18)) # 设置 TAVILY_TIMEOUT_SECONDS，保存后续处理需要使用的值。
TAVILY_CONNECT_TIMEOUT_SECONDS = max(3, _env_int("TAVILY_CONNECT_TIMEOUT_SECONDS", 8)) # 设置 TAVILY_CONNECT_TIMEOUT_SECONDS，保存后续处理需要使用的值。
TAVILY_READ_TIMEOUT_SECONDS = max(6, _env_int("TAVILY_READ_TIMEOUT_SECONDS", TAVILY_TIMEOUT_SECONDS)) # 设置 TAVILY_READ_TIMEOUT_SECONDS，保存后续处理需要使用的值。
TAVILY_MAX_RETRIES = min(5, max(1, _env_int("TAVILY_MAX_RETRIES", 3))) # 设置 TAVILY_MAX_RETRIES，保存后续处理需要使用的值。
TAVILY_RETRY_BASE_SECONDS = max(1, _env_int("TAVILY_RETRY_BASE_SECONDS", 2)) # 设置 TAVILY_RETRY_BASE_SECONDS，保存后续处理需要使用的值。
TAVILY_SEARCH_DEPTH = str(os.getenv("TAVILY_SEARCH_DEPTH", "advanced")).strip().lower() or "advanced" # 设置 TAVILY_SEARCH_DEPTH，保存后续处理需要使用的值。
TAVILY_INCLUDE_RAW_CONTENT = str(os.getenv("TAVILY_INCLUDE_RAW_CONTENT", "true")).strip().lower() in { # 设置 TAVILY_INCLUDE_RAW_CONTENT，保存后续处理需要使用的值。
    "1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "true", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "yes", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "on", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
TAVILY_MAX_RESULTS_PER_QUERY = min(20, max(3, _env_int("TAVILY_MAX_RESULTS_PER_QUERY", 8))) # 设置 TAVILY_MAX_RESULTS_PER_QUERY，保存后续处理需要使用的值。
TAVILY_MAX_EVIDENCE = min(60, max(6, _env_int("TAVILY_MAX_EVIDENCE", 24))) # 设置 TAVILY_MAX_EVIDENCE，保存后续处理需要使用的值。
TAVILY_CLOSE_REPORT_SEARCH_DEPTH = ( # 设置 TAVILY_CLOSE_REPORT_SEARCH_DEPTH，保存后续处理需要使用的值。
    str(os.getenv("TAVILY_CLOSE_REPORT_SEARCH_DEPTH", "basic")).strip().lower() or "basic" # 调用这行代码对应的处理能力，推进当前业务流程。
)
TAVILY_CLOSE_REPORT_FALLBACK_DEPTH = ( # 设置 TAVILY_CLOSE_REPORT_FALLBACK_DEPTH，保存后续处理需要使用的值。
    str(os.getenv("TAVILY_CLOSE_REPORT_FALLBACK_DEPTH", TAVILY_SEARCH_DEPTH)).strip().lower() # 调用这行代码对应的处理能力，推进当前业务流程。
    or TAVILY_SEARCH_DEPTH # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
TAVILY_CLOSE_REPORT_INCLUDE_RAW_CONTENT = str( # 设置 TAVILY_CLOSE_REPORT_INCLUDE_RAW_CONTENT，保存后续处理需要使用的值。
    os.getenv("TAVILY_CLOSE_REPORT_INCLUDE_RAW_CONTENT", "false") # 调用这行代码对应的处理能力，推进当前业务流程。
).strip().lower() in { # 调用这行代码对应的处理能力，推进当前业务流程。
    "1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "true", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "yes", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "on", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
TAVILY_CLOSE_REPORT_MAX_RESULTS = min( # 设置 TAVILY_CLOSE_REPORT_MAX_RESULTS，保存后续处理需要使用的值。
    TAVILY_MAX_RESULTS_PER_QUERY, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max(2, _env_int("TAVILY_CLOSE_REPORT_MAX_RESULTS", 4)), # 调用这行代码对应的处理能力，推进当前业务流程。
)
TAVILY_CLOSE_REPORT_SCORE_THRESHOLD = min( # 设置 TAVILY_CLOSE_REPORT_SCORE_THRESHOLD，保存后续处理需要使用的值。
    1.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max(0.0, _env_float("TAVILY_CLOSE_REPORT_SCORE_THRESHOLD", 0.7)), # 调用这行代码对应的处理能力，推进当前业务流程。
)
TAVILY_FINANCE_INCLUDE_DOMAINS: tuple[str, ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "reuters.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "bloomberg.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "cnbc.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "finance.yahoo.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "marketwatch.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
TAVILY_CHINA_ASSET_INCLUDE_DOMAINS: tuple[str, ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "reuters.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "bloomberg.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "cnbc.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "finance.yahoo.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "wsj.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
LONGCAT_REPORT_MAX_TOKENS = max(2000, _env_int("LONGCAT_REPORT_MAX_TOKENS", 12000)) # 设置 LONGCAT_REPORT_MAX_TOKENS，保存后续处理需要使用的值。
LONGCAT_REPORT_PER_SOURCE_MAX_CHARS = max(2000, _env_int("LONGCAT_REPORT_PER_SOURCE_MAX_CHARS", 32000)) # 设置 LONGCAT_REPORT_PER_SOURCE_MAX_CHARS，保存后续处理需要使用的值。
LONGCAT_REPORT_TOTAL_EVIDENCE_MAX_CHARS = max( # 设置 LONGCAT_REPORT_TOTAL_EVIDENCE_MAX_CHARS，保存后续处理需要使用的值。
    LONGCAT_REPORT_PER_SOURCE_MAX_CHARS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _env_int("LONGCAT_REPORT_TOTAL_EVIDENCE_MAX_CHARS", 220000), # 调用这行代码对应的处理能力，推进当前业务流程。
)
US_CLOSE_REPORT_QUERY_PLAN_MAX_TOKENS = max(600, _env_int("US_CLOSE_REPORT_QUERY_PLAN_MAX_TOKENS", 1400)) # 设置 US_CLOSE_REPORT_QUERY_PLAN_MAX_TOKENS，保存后续处理需要使用的值。
US_CLOSE_REPORT_MAX_QUERIES = min(8, max(4, _env_int("US_CLOSE_REPORT_MAX_QUERIES", 7))) # 设置 US_CLOSE_REPORT_MAX_QUERIES，保存后续处理需要使用的值。
US_CLOSE_REPORT_MAX_MACRO_QUERIES = 2 # 设置 US_CLOSE_REPORT_MAX_MACRO_QUERIES，保存后续处理需要使用的值。
US_CLOSE_REPORT_MAX_SECTOR_QUERIES = 2 # 设置 US_CLOSE_REPORT_MAX_SECTOR_QUERIES，保存后续处理需要使用的值。
US_CLOSE_REPORT_MAX_STOCK_QUERIES = 2 # 设置 US_CLOSE_REPORT_MAX_STOCK_QUERIES，保存后续处理需要使用的值。
US_CLOSE_REPORT_MAX_CHINA_ASSET_QUERIES = 1 # 设置 US_CLOSE_REPORT_MAX_CHINA_ASSET_QUERIES，保存后续处理需要使用的值。

US_THEME_KEYWORDS: dict[str, tuple[str, ...]] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "智能驾驶": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "autonomous driving", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "self-driving", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "self driving", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "robotaxi", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "adas", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "lidar", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "autopilot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "自动驾驶", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "智能驾驶", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "辅助驾驶", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "智驾", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ),
    "脑机接口": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "brain-computer", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "brain computer", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "bci", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "neuralink", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "neurotech", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "brain chip", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "脑机接口", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "神经接口", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "脑科学", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "神经科学", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ),
    "CPO/光通信": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "cpo", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "co-packaged optics", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "co packaged optics", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "silicon photonics", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "optical interconnect", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "optical module", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "infiniband", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "光通信", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "光模块", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "硅光", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ),
    "机器人": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "robot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "robotics", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "humanoid", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "automation", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "industrial robot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "service robot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "机器人", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "人形", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "机械臂", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "自动化", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ),
    "商业航天": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "space", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "satellite", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "rocket", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "launch", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "orbital", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "starlink", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "commercial space", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "航天", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "卫星", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "火箭", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "太空", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ),
}
US_THEME_TICKER_HINTS: dict[str, set[str]] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "智能驾驶": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "TSLA", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "MBLY", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "RIVN", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "LCID", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "LAZR", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "HSAI", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "INVZ", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "NIO", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "XPEV", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "LI", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "UBER", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "LYFT", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "脑机接口": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "ABT", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "BSX", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "MDT", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "PRAX", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "NXTP", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "CPO/光通信": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "ANET", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "AVGO", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "MRVL", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "LITE", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "COHR", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "AAOI", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "CIEN", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "FN", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "FNSR", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "INFN", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "GLW", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "机器人": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "SYM", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "SERV", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "ISRG", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "ROK", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "PATH", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "IRBT", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "TER", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "ABB", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "商业航天": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "RKLB", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "LUNR", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "ASTS", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "SPCE", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "PL", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "GSAT", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "SATS", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "IRDM", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "MNTS", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "RDW", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "BKSY", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
}

_cache_payload: dict[str, dict[str, Any]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
_cache_expire_at: dict[str, float] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
_cache_lock = asyncio.Lock() # 设置 _cache_lock，保存后续处理需要使用的值。
_ak_throttle_lock = Lock() # 设置 _ak_throttle_lock，保存后续处理需要使用的值。
_ak_last_request_at = 0.0 # 设置 _ak_last_request_at，保存后续处理需要使用的值。
_sina_js_lock = Lock() # 设置 _sina_js_lock，保存后续处理需要使用的值。
_sina_js_engine = None # 设置 _sina_js_engine，保存后续处理需要使用的值。
_legacy_cleanup_lock = Lock() # 设置 _legacy_cleanup_lock，保存后续处理需要使用的值。
_legacy_snapshots_cleaned = False # 设置 _legacy_snapshots_cleaned，保存后续处理需要使用的值。
_close_report_jobs_lock = Lock() # 设置 _close_report_jobs_lock，保存后续处理需要使用的值。
_close_report_jobs_inflight: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。

VIEW_MODE_REVIEW = "review" # 设置 VIEW_MODE_REVIEW，保存后续处理需要使用的值。
VIEW_MODE_PREP = "prep" # 设置 VIEW_MODE_PREP，保存后续处理需要使用的值。


def _now_bj() -> datetime:  # 定义 _now_bj 函数，把这段可复用处理逻辑集中封装。
    return datetime.now(BEIJING_TZ)  # 返回当前函数的处理结果或页面要渲染的结构。


def _status_from_num(value: float) -> str:  # 定义 _status_from_num 函数，把这段可复用处理逻辑集中封装。
    if value > 0:  # 判断 value > 0，决定是否进入这个处理分支。
        return "up"  # 返回当前函数的处理结果或页面要渲染的结构。
    if value < 0:  # 判断 value < 0，决定是否进入这个处理分支。
        return "down"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "flat"  # 返回当前函数的处理结果或页面要渲染的结构。


def _safe_float(value: Any, default: float = 0.0) -> float:  # 定义 _safe_float 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        num = float(value) # 设置 num，保存后续处理需要使用的值。
    except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。
    if pd.isna(num):  # 判断 pd.isna(num)，决定是否进入这个处理分支。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。
    return num  # 返回当前函数的处理结果或页面要渲染的结构。


def _fmt_signed(value: float, digits: int = 2, suffix: str = "") -> str:  # 定义 _fmt_signed 函数，把这段可复用处理逻辑集中封装。
    return f"{value:+.{digits}f}{suffix}"  # 返回当前函数的处理结果或页面要渲染的结构。


def _trim_text(value: str, *, max_chars: int = US_REASON_MAX_CHARS) -> str:  # 定义 _trim_text 函数，把这段可复用处理逻辑集中封装。
    text = " ".join(str(value or "").split()) # 设置 text，保存后续处理需要使用的值。
    if len(text) <= max_chars:  # 判断 len(text) <= max_chars，决定是否进入这个处理分支。
        return text  # 返回当前函数的处理结果或页面要渲染的结构。
    return f"{text[: max_chars - 1]}…"  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_ticker(code: Any) -> str:  # 定义 _extract_ticker 函数，把这段可复用处理逻辑集中封装。
    text = str(code or "").strip().upper() # 设置 text，保存后续处理需要使用的值。
    if not text:  # 判断 not text，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    if "." in text:  # 判断 "." in text，决定是否进入这个处理分支。
        return text.split(".")[-1].strip().upper()  # 返回当前函数的处理结果或页面要渲染的结构。
    return text  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_datetime(value: str) -> datetime | None:  # 定义 _parse_datetime 函数，把这段可复用处理逻辑集中封装。
    if not value:  # 判断 not value，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return datetime.strptime(value, _TIME_FMT).replace(tzinfo=BEIJING_TZ)  # 返回当前函数的处理结果或页面要渲染的结构。
    except ValueError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。


def _match_themes_for_stock(*, name: str, ticker: str, sector: str, reason: str) -> list[str]:  # 定义 _match_themes_for_stock 函数，把这段可复用处理逻辑集中封装。
    text = f"{name} {ticker} {sector} {reason}".lower() # 设置 text，保存后续处理需要使用的值。
    normalized_ticker = ticker.strip().upper() # 设置 normalized_ticker，保存后续处理需要使用的值。
    hit: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。

    for theme, tickers in US_THEME_TICKER_HINTS.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
        if normalized_ticker and normalized_ticker in tickers:  # 判断 normalized_ticker and normalized_ticker in tickers，决定是否进入这个处理分支。
            hit.add(theme) # 调用这行代码对应的处理能力，推进当前业务流程。

    for theme, keywords in US_THEME_KEYWORDS.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
        if any(keyword in text for keyword in keywords):  # 判断 any(keyword in text for keyword in keywords)，决定是否进入这个处理分支。
            hit.add(theme) # 调用这行代码对应的处理能力，推进当前业务流程。

    return sorted(hit)  # 返回当前函数的处理结果或页面要渲染的结构。


def _ak_call(func, *, tag: str):  # 定义 _ak_call 函数，把这段可复用处理逻辑集中封装。
    global _ak_last_request_at # 执行当前语句，完成该位置对应的数据处理或流程控制。
    last_error: Exception | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。

    for attempt in range(AK_MAX_RETRIES + 1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        with _ak_throttle_lock: # 打开上下文资源，并在代码块结束后自动清理。
            now = time.time() # 设置 now，保存后续处理需要使用的值。
            wait_seconds = AK_MIN_INTERVAL_SECONDS - (now - _ak_last_request_at) # 设置 wait_seconds，保存后续处理需要使用的值。
            if wait_seconds > 0:  # 判断 wait_seconds > 0，决定是否进入这个处理分支。
                time.sleep(wait_seconds + random.uniform(0.05, 0.25)) # 调用这行代码对应的处理能力，推进当前业务流程。
            _ak_last_request_at = time.time() # 设置 _ak_last_request_at，保存后续处理需要使用的值。

        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            return func()  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            last_error = exc # 设置 last_error，保存后续处理需要使用的值。
            if attempt >= AK_MAX_RETRIES:  # 判断 attempt >= AK_MAX_RETRIES，决定是否进入这个处理分支。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
            backoff = (attempt + 1) * AK_RETRY_BASE_SECONDS + random.uniform(0.1, 0.4) # 设置 backoff，保存后续处理需要使用的值。
            logger.warning("ak call retry tag=%s attempt=%s error=%s", tag, attempt + 1, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            time.sleep(backoff) # 调用这行代码对应的处理能力，推进当前业务流程。

    if last_error is not None:  # 判断 last_error is not None，决定是否进入这个处理分支。
        raise last_error  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    raise RuntimeError(f"ak call failed without exception: {tag}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。


def _empty_movers_payload() -> dict[str, list[dict[str, Any]]]:  # 定义 _empty_movers_payload 函数，把这段可复用处理逻辑集中封装。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "us_sector_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_stock_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_stock_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_theme_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_theme_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _safe_int(value: Any, default: int = 0) -> int:  # 定义 _safe_int 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return int(float(value))  # 返回当前函数的处理结果或页面要渲染的结构。
    except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_market_text(value: Any) -> str:  # 定义 _normalize_market_text 函数，把这段可复用处理逻辑集中封装。
    text = str(value or "") # 设置 text，保存后续处理需要使用的值。
    return " ".join(text.replace("\xa0", " ").replace("\u202f", " ").split()).strip()  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_market_label(value: Any) -> str:  # 定义 _normalize_market_label 函数，把这段可复用处理逻辑集中封装。
    text = _normalize_market_text(value) # 设置 text，保存后续处理需要使用的值。
    if text and text == text.lower():  # 判断 text and text == text.lower()，决定是否进入这个处理分支。
        return text.title()  # 返回当前函数的处理结果或页面要渲染的结构。
    return text  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_signed_percent_text(value: Any) -> float:  # 定义 _parse_signed_percent_text 函数，把这段可复用处理逻辑集中封装。
    text = _normalize_market_text(value).replace("−", "-").replace("%", "") # 设置 text，保存后续处理需要使用的值。
    match = re.search(r"[-+]?\d+(?:\.\d+)?", text) # 设置 match，保存后续处理需要使用的值。
    if not match:  # 判断 not match，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
    return round(_safe_float(match.group(0), 0.0), 2)  # 返回当前函数的处理结果或页面要渲染的结构。


def _pick_table_column(columns: list[str], *candidates: str) -> str:  # 定义 _pick_table_column 函数，把这段可复用处理逻辑集中封装。
    normalized = {col: _normalize_market_text(col).lower() for col in columns} # 设置 normalized，保存后续处理需要使用的值。
    for candidate in candidates:  # 遍历数据集合，逐项执行同一套处理逻辑。
        target = _normalize_market_text(candidate).lower() # 设置 target，保存后续处理需要使用的值。
        for col, current in normalized.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
            if current == target:  # 判断 current == target，决定是否进入这个处理分支。
                return col  # 返回当前函数的处理结果或页面要渲染的结构。
    for candidate in candidates:  # 遍历数据集合，逐项执行同一套处理逻辑。
        target = _normalize_market_text(candidate).lower() # 设置 target，保存后续处理需要使用的值。
        for col, current in normalized.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
            if target in current:  # 判断 target in current，决定是否进入这个处理分支。
                return col  # 返回当前函数的处理结果或页面要渲染的结构。
    raise KeyError(f"missing table column candidates={candidates!r} columns={columns!r}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。


def _fetch_market_board_html(url: str, *, tag: str) -> str:  # 定义 _fetch_market_board_html 函数，把这段可复用处理逻辑集中封装。
    last_error: Exception | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for attempt in range(TRADINGVIEW_MAX_RETRIES + 1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            response = requests.get( # 设置 response，保存后续处理需要使用的值。
                url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers=TRADINGVIEW_HEADERS, # 设置 headers，保存后续处理需要使用的值。
                timeout=(TRADINGVIEW_CONNECT_TIMEOUT_SECONDS, TRADINGVIEW_READ_TIMEOUT_SECONDS), # 设置 timeout，保存后续处理需要使用的值。
            )
            response.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。
            return response.text  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            last_error = exc # 设置 last_error，保存后续处理需要使用的值。
            if attempt >= TRADINGVIEW_MAX_RETRIES:  # 判断 attempt >= TRADINGVIEW_MAX_RETRIES，决定是否进入这个处理分支。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
            backoff = (attempt + 1) * TRADINGVIEW_RETRY_BASE_SECONDS + random.uniform(0.1, 0.4) # 设置 backoff，保存后续处理需要使用的值。
            logger.warning("market board fetch retry tag=%s attempt=%s error=%s", tag, attempt + 1, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            time.sleep(backoff) # 调用这行代码对应的处理能力，推进当前业务流程。
    if last_error is not None:  # 判断 last_error is not None，决定是否进入这个处理分支。
        raise last_error  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    raise RuntimeError(f"market board fetch failed without exception: {tag}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。


def _load_tradingview_table(url: str, *, tag: str, label_column: str) -> pd.DataFrame:  # 定义 _load_tradingview_table 函数，把这段可复用处理逻辑集中封装。
    html = _fetch_market_board_html(url, tag=tag) # 设置 html，保存后续处理需要使用的值。
    tables = pd.read_html(StringIO(html)) # 设置 tables，保存后续处理需要使用的值。
    if not tables:  # 判断 not tables，决定是否进入这个处理分支。
        raise ValueError(f"no html table found for {tag}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    for table in tables:  # 遍历数据集合，逐项执行同一套处理逻辑。
        columns = [_normalize_market_text(col) for col in list(table.columns)] # 设置 columns，保存后续处理需要使用的值。
        normalized = [col.lower() for col in columns] # 设置 normalized，保存后续处理需要使用的值。
        if label_column.lower() in normalized and any("change" in col for col in normalized):  # 判断 label_column.lower() in normalized and any("change" in col for col in normalized)，决定是否进入这个处理分支。
            work = table.copy() # 设置 work，保存后续处理需要使用的值。
            work.columns = columns # 执行当前语句，完成该位置对应的数据处理或流程控制。
            return work  # 返回当前函数的处理结果或页面要渲染的结构。
    work = tables[0].copy() # 设置 work，保存后续处理需要使用的值。
    work.columns = [_normalize_market_text(col) for col in list(work.columns)] # 调用这行代码对应的处理能力，推进当前业务流程。
    return work  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_tradingview_sector_snapshot() -> dict[str, list[dict[str, Any]]]:  # 定义 _build_tradingview_sector_snapshot 函数，把这段可复用处理逻辑集中封装。
    df = _load_tradingview_table( # 设置 df，保存后续处理需要使用的值。
        TRADINGVIEW_SECTOR_URL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        tag="tradingview_sector_table", # 设置 tag，保存后续处理需要使用的值。
        label_column="Sector", # 设置 label_column，保存后续处理需要使用的值。
    )
    columns = list(df.columns) # 设置 columns，保存后续处理需要使用的值。
    sector_col = _pick_table_column(columns, "Sector") # 设置 sector_col，保存后续处理需要使用的值。
    change_col = _pick_table_column(columns, "Change %") # 设置 change_col，保存后续处理需要使用的值。
    market_cap_col = _pick_table_column(columns, "Market cap") # 设置 market_cap_col，保存后续处理需要使用的值。
    volume_col = _pick_table_column(columns, "Volume") # 设置 volume_col，保存后续处理需要使用的值。
    industries_col = _pick_table_column(columns, "Industries") # 设置 industries_col，保存后续处理需要使用的值。
    stocks_col = _pick_table_column(columns, "Stocks") # 设置 stocks_col，保存后续处理需要使用的值。

    rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for _, row in df.iterrows():  # 遍历数据集合，逐项执行同一套处理逻辑。
        sector = _normalize_market_label(row.get(sector_col)) # 设置 sector，保存后续处理需要使用的值。
        if not sector:  # 判断 not sector，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "sector": sector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "change_pct": _parse_signed_percent_text(row.get(change_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "sample_size": _safe_int(row.get(stocks_col), 0), # 调用这行代码对应的处理能力，推进当前业务流程。
                "leader_name": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_ticker": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_change_pct": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "market_cap": _normalize_market_text(row.get(market_cap_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "volume": _normalize_market_text(row.get(volume_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "industries": _safe_int(row.get(industries_col), 0), # 调用这行代码对应的处理能力，推进当前业务流程。
                "stocks": _safe_int(row.get(stocks_col), 0), # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source_name": US_MARKET_BOARD_SOURCE, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source_url": TRADINGVIEW_SECTOR_URL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )

    winners = sorted((item for item in rows if item["change_pct"] > 0), key=lambda item: item["change_pct"], reverse=True)[ # 设置 winners，保存后续处理需要使用的值。
        :US_SECTOR_TOP_N # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ]
    losers = sorted((item for item in rows if item["change_pct"] < 0), key=lambda item: item["change_pct"])[ # 设置 losers，保存后续处理需要使用的值。
        :US_SECTOR_TOP_N # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ]
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "us_sector_winners": winners, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_losers": losers, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _build_tradingview_industry_snapshot() -> dict[str, list[dict[str, Any]]]:  # 定义 _build_tradingview_industry_snapshot 函数，把这段可复用处理逻辑集中封装。
    df = _load_tradingview_table( # 设置 df，保存后续处理需要使用的值。
        TRADINGVIEW_INDUSTRY_URL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        tag="tradingview_industry_table", # 设置 tag，保存后续处理需要使用的值。
        label_column="Industry", # 设置 label_column，保存后续处理需要使用的值。
    )
    columns = list(df.columns) # 设置 columns，保存后续处理需要使用的值。
    industry_col = _pick_table_column(columns, "Industry") # 设置 industry_col，保存后续处理需要使用的值。
    sector_col = _pick_table_column(columns, "Sector") # 设置 sector_col，保存后续处理需要使用的值。
    change_col = _pick_table_column(columns, "Change %") # 设置 change_col，保存后续处理需要使用的值。
    market_cap_col = _pick_table_column(columns, "Market cap") # 设置 market_cap_col，保存后续处理需要使用的值。
    volume_col = _pick_table_column(columns, "Volume") # 设置 volume_col，保存后续处理需要使用的值。
    stocks_col = _pick_table_column(columns, "Stocks") # 设置 stocks_col，保存后续处理需要使用的值。

    rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for _, row in df.iterrows():  # 遍历数据集合，逐项执行同一套处理逻辑。
        industry = _normalize_market_label(row.get(industry_col)) # 设置 industry，保存后续处理需要使用的值。
        if not industry:  # 判断 not industry，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "industry": industry, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "sector": _normalize_market_label(row.get(sector_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "change_pct": _parse_signed_percent_text(row.get(change_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "market_cap": _normalize_market_text(row.get(market_cap_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "volume": _normalize_market_text(row.get(volume_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "stock_count": _safe_int(row.get(stocks_col), 0), # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source_name": US_MARKET_BOARD_SOURCE, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source_url": TRADINGVIEW_INDUSTRY_URL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )

    winners = sorted((item for item in rows if item["change_pct"] > 0), key=lambda item: item["change_pct"], reverse=True)[ # 设置 winners，保存后续处理需要使用的值。
        :US_INDUSTRY_TOP_N # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ]
    losers = sorted((item for item in rows if item["change_pct"] < 0), key=lambda item: item["change_pct"])[ # 设置 losers，保存后续处理需要使用的值。
        :US_INDUSTRY_TOP_N # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ]
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "us_industry_winners": winners, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_losers": losers, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _fetch_us_market_board_snapshot() -> dict[str, Any]:  # 定义 _fetch_us_market_board_snapshot 函数，把这段可复用处理逻辑集中封装。
    payload = { # 设置 payload，保存后续处理需要使用的值。
        "market_board_source": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    have_rows = False # 设置 have_rows，保存后续处理需要使用的值。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        sector_payload = _build_tradingview_sector_snapshot() # 设置 sector_payload，保存后续处理需要使用的值。
        payload.update(sector_payload) # 调用这行代码对应的处理能力，推进当前业务流程。
        have_rows = have_rows or bool(sector_payload.get("us_sector_winners") or sector_payload.get("us_sector_losers")) # 设置 have_rows，保存后续处理需要使用的值。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("fetch tradingview sector snapshot failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        industry_payload = _build_tradingview_industry_snapshot() # 设置 industry_payload，保存后续处理需要使用的值。
        payload.update(industry_payload) # 调用这行代码对应的处理能力，推进当前业务流程。
        have_rows = have_rows or bool( # 设置 have_rows，保存后续处理需要使用的值。
            industry_payload.get("us_industry_winners") or industry_payload.get("us_industry_losers") # 调用这行代码对应的处理能力，推进当前业务流程。
        )
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("fetch tradingview industry snapshot failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。

    if have_rows:  # 判断 have_rows，决定是否进入这个处理分支。
        payload["market_board_source"] = US_MARKET_BOARD_SOURCE # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return payload  # 返回当前函数的处理结果或页面要渲染的结构。


def _new_sina_js_engine():  # 定义 _new_sina_js_engine 函数，把这段可复用处理逻辑集中封装。
    if py_mini_racer is None or not js_hash_text:  # 判断 py_mini_racer is None or not js_hash_text，决定是否进入这个处理分支。
        raise RuntimeError("py_mini_racer or js_hash_text is unavailable")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    engine = py_mini_racer.MiniRacer() # 设置 engine，保存后续处理需要使用的值。
    engine.eval(js_hash_text) # 调用这行代码对应的处理能力，推进当前业务流程。
    return engine  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_sina_token(service: str, params: dict[str, str]) -> str:  # 定义 _build_sina_token 函数，把这段可复用处理逻辑集中封装。
    global _sina_js_engine # 执行当前语句，完成该位置对应的数据处理或流程控制。
    query = ( # 设置 query，保存后续处理需要使用的值。
        f"{service}?page={params.get('page', '1')}" # 调用这行代码对应的处理能力，推进当前业务流程。
        f"&num={params.get('num', str(SINA_PAGE_SIZE))}" # 调用这行代码对应的处理能力，推进当前业务流程。
        f"&sort={params.get('sort', '')}" # 调用这行代码对应的处理能力，推进当前业务流程。
        f"&asc={params.get('asc', '0')}" # 调用这行代码对应的处理能力，推进当前业务流程。
        f"&market={params.get('market', '')}" # 调用这行代码对应的处理能力，推进当前业务流程。
        f"&id={params.get('id', '')}" # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    if "type" in params:  # 判断 "type" in params，决定是否进入这个处理分支。
        query += f"&type={params.get('type', '')}" # 调用这行代码对应的处理能力，推进当前业务流程。

    with _sina_js_lock: # 打开上下文资源，并在代码块结束后自动清理。
        if _sina_js_engine is None:  # 判断 _sina_js_engine is None，决定是否进入这个处理分支。
            _sina_js_engine = _new_sina_js_engine() # 设置 _sina_js_engine，保存后续处理需要使用的值。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            return str(_sina_js_engine.call("d", query))  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            _sina_js_engine = _new_sina_js_engine() # 设置 _sina_js_engine，保存后续处理需要使用的值。
            return str(_sina_js_engine.call("d", query))  # 返回当前函数的处理结果或页面要渲染的结构。


def _sina_jsonp_call(service: str, params: dict[str, str]) -> dict[str, Any]:  # 定义 _sina_jsonp_call 函数，把这段可复用处理逻辑集中封装。
    token = _build_sina_token(service, params) # 设置 token，保存后续处理需要使用的值。
    url = SINA_API_URL_TEMPLATE.format(token=token, service=service) # 设置 url，保存后续处理需要使用的值。
    response = requests.get(url, params=params, timeout=SINA_REQUEST_TIMEOUT_SECONDS) # 设置 response，保存后续处理需要使用的值。
    response.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。
    text = response.text # 设置 text，保存后续处理需要使用的值。

    start = text.find("({") # 设置 start，保存后续处理需要使用的值。
    if start < 0:  # 判断 start < 0，决定是否进入这个处理分支。
        start = text.find("(") # 设置 start，保存后续处理需要使用的值。
    end = text.rfind(");") # 设置 end，保存后续处理需要使用的值。
    if end < 0:  # 判断 end < 0，决定是否进入这个处理分支。
        end = text.rfind(")") # 设置 end，保存后续处理需要使用的值。
    if start < 0 or end <= start:  # 判断 start < 0 or end <= start，决定是否进入这个处理分支。
        raise ValueError(f"invalid jsonp payload for service={service}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    payload = json.loads(text[start + 1 : end]) # 设置 payload，保存后续处理需要使用的值。
    if not isinstance(payload, dict):  # 判断 not isinstance(payload, dict)，决定是否进入这个处理分支。
        raise ValueError(f"unexpected payload type for service={service}: {type(payload)!r}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    return payload  # 返回当前函数的处理结果或页面要渲染的结构。


def _fetch_sina_stock_page(*, page: int, sort: str, asc: str) -> list[dict[str, Any]]:  # 定义 _fetch_sina_stock_page 函数，把这段可复用处理逻辑集中封装。
    params = { # 设置 params，保存后续处理需要使用的值。
        "page": str(page), # 调用这行代码对应的处理能力，推进当前业务流程。
        "num": str(SINA_PAGE_SIZE), # 调用这行代码对应的处理能力，推进当前业务流程。
        "sort": sort, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "asc": asc, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "market": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "id": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    payload = _ak_call( # 设置 payload，保存后续处理需要使用的值。
        lambda: _sina_jsonp_call("US_CategoryService.getList", params), # 调用这行代码对应的处理能力，推进当前业务流程。
        tag=f"sina_getList_{sort}_{asc}_p{page}", # 设置 tag，保存后续处理需要使用的值。
    )
    rows = payload.get("data", []) # 设置 rows，保存后续处理需要使用的值。
    return rows if isinstance(rows, list) else []  # 返回当前函数的处理结果或页面要渲染的结构。


def _fetch_sina_sector_page(*, page: int, market: str, sort: str = "percent", asc: str = "0") -> list[dict[str, Any]]:  # 定义 _fetch_sina_sector_page 函数，把这段可复用处理逻辑集中封装。
    params = { # 设置 params，保存后续处理需要使用的值。
        "page": str(page), # 调用这行代码对应的处理能力，推进当前业务流程。
        "num": str(SINA_PAGE_SIZE), # 调用这行代码对应的处理能力，推进当前业务流程。
        "sort": sort, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "asc": asc, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "market": market, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "id": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "type": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    payload = _ak_call( # 设置 payload，保存后续处理需要使用的值。
        lambda: _sina_jsonp_call("US_CategoryService.getBkInsHq", params), # 调用这行代码对应的处理能力，推进当前业务流程。
        tag=f"sina_getBkInsHq_{market}_{sort}_{asc}_p{page}", # 设置 tag，保存后续处理需要使用的值。
    )
    rows = payload.get("data", []) # 设置 rows，保存后续处理需要使用的值。
    return rows if isinstance(rows, list) else []  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_filtered_sina_ticker(ticker: str) -> bool:  # 定义 _is_filtered_sina_ticker 函数，把这段可复用处理逻辑集中封装。
    return len(ticker) >= 5 and ticker.endswith(SINA_STOCK_SUFFIX_FILTER)  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_sina_stock_row(  # 定义 _normalize_sina_stock_row 函数，把这段可复用处理逻辑集中封装。
    row: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    strict_quality: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any] | None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ticker = _extract_ticker(row.get("symbol")) # 设置 ticker，保存后续处理需要使用的值。
    name = str(row.get("cname") or row.get("name") or "").strip() # 设置 name，保存后续处理需要使用的值。
    sector = str(row.get("category") or "").strip() # 设置 sector，保存后续处理需要使用的值。
    price = round(_safe_float(row.get("price")), 4) # 设置 price，保存后续处理需要使用的值。
    change_pct = round(_safe_float(row.get("chg")), 2) # 设置 change_pct，保存后续处理需要使用的值。
    volume = _safe_float(row.get("volume")) # 设置 volume，保存后续处理需要使用的值。
    mktcap = _safe_float(row.get("mktcap")) # 设置 mktcap，保存后续处理需要使用的值。

    if not ticker or not name:  # 判断 not ticker or not name，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    if abs(change_pct) > US_STOCK_MAX_ABS_PCT:  # 判断 abs(change_pct) > US_STOCK_MAX_ABS_PCT，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    if strict_quality:  # 判断 strict_quality，决定是否进入这个处理分支。
        if not sector:  # 判断 not sector，决定是否进入这个处理分支。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。
        if mktcap < SINA_STOCK_MIN_MKTCAP or volume < SINA_STOCK_MIN_VOLUME:  # 判断 mktcap < SINA_STOCK_MIN_MKTCAP or volume < SINA_STOCK_MIN_VOLUME，决定是否进入这个处理分支。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。
        if price < SINA_STOCK_MIN_PRICE:  # 判断 price < SINA_STOCK_MIN_PRICE，决定是否进入这个处理分支。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。
        if abs(change_pct) > SINA_STOCK_MAX_ABS_PCT:  # 判断 abs(change_pct) > SINA_STOCK_MAX_ABS_PCT，决定是否进入这个处理分支。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。
        if _is_filtered_sina_ticker(ticker):  # 判断 _is_filtered_sina_ticker(ticker)，决定是否进入这个处理分支。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。
    elif not sector:  # 判断 not sector，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "name": name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "ticker": ticker, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "sector": sector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "price": price, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "change_pct": change_pct, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "volume": volume, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "mktcap": mktcap, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "reason": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "themes": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _collect_sina_stock_candidates(  # 定义 _collect_sina_stock_candidates 函数，把这段可复用处理逻辑集中封装。
    *,
    asc: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    strict_quality: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[dict[str, Any]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    picked: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for page in range(1, SINA_STOCK_SCAN_MAX_PAGES + 1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        rows = _fetch_sina_stock_page(page=page, sort="chg", asc=asc) # 设置 rows，保存后续处理需要使用的值。
        if not rows:  # 判断 not rows，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            stock = _normalize_sina_stock_row(row, strict_quality=strict_quality) # 设置 stock，保存后续处理需要使用的值。
            if stock is None:  # 判断 stock is None，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ticker = str(stock["ticker"]) # 设置 ticker，保存后续处理需要使用的值。
            if ticker in seen:  # 判断 ticker in seen，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            change = _safe_float(stock.get("change_pct")) # 设置 change，保存后续处理需要使用的值。
            if asc == "0" and change <= 0:  # 判断 asc == "0" and change <= 0，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if asc == "1" and change >= 0:  # 判断 asc == "1" and change >= 0，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            picked.append(stock) # 调用这行代码对应的处理能力，推进当前业务流程。
            seen.add(ticker) # 调用这行代码对应的处理能力，推进当前业务流程。
            if len(picked) >= limit:  # 判断 len(picked) >= limit，决定是否进入这个处理分支。
                return picked  # 返回当前函数的处理结果或页面要渲染的结构。
    return picked  # 返回当前函数的处理结果或页面要渲染的结构。


def _collect_sina_theme_universe() -> list[dict[str, Any]]:  # 定义 _collect_sina_theme_universe 函数，把这段可复用处理逻辑集中封装。
    picked: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for page in range(1, SINA_THEME_SCAN_MAX_PAGES + 1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        rows = _fetch_sina_stock_page(page=page, sort="mktcap", asc="0") # 设置 rows，保存后续处理需要使用的值。
        if not rows:  # 判断 not rows，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            stock = _normalize_sina_stock_row(row, strict_quality=False) # 设置 stock，保存后续处理需要使用的值。
            if stock is None:  # 判断 stock is None，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if _safe_float(stock.get("mktcap")) < SINA_STOCK_MIN_MKTCAP:  # 判断 _safe_float(stock.get("mktcap")) < SINA_STOCK_MIN_MKTCAP，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ticker = str(stock["ticker"]) # 设置 ticker，保存后续处理需要使用的值。
            if ticker in seen:  # 判断 ticker in seen，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            seen.add(ticker) # 调用这行代码对应的处理能力，推进当前业务流程。
            picked.append(stock) # 调用这行代码对应的处理能力，推进当前业务流程。
    return picked  # 返回当前函数的处理结果或页面要渲染的结构。


def _collect_sina_sector_entries() -> list[dict[str, Any]]:  # 定义 _collect_sina_sector_entries 函数，把这段可复用处理逻辑集中封装。
    entries: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[tuple[str, str]] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for market in SINA_MARKETS:  # 遍历数据集合，逐项执行同一套处理逻辑。
        for page in range(1, SINA_THEME_SCAN_MAX_PAGES + 1):  # 遍历数据集合，逐项执行同一套处理逻辑。
            rows = _fetch_sina_sector_page(page=page, market=market) # 设置 rows，保存后续处理需要使用的值。
            if not rows:  # 判断 not rows，决定是否进入这个处理分支。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
                category_id = str(row.get("id") or "").strip() # 设置 category_id，保存后续处理需要使用的值。
                category = str(row.get("category_cn") or "").strip() # 设置 category，保存后续处理需要使用的值。
                if not category_id or not category:  # 判断 not category_id or not category，决定是否进入这个处理分支。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                key = (market, category_id) # 设置 key，保存后续处理需要使用的值。
                if key in seen:  # 判断 key in seen，决定是否进入这个处理分支。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                seen.add(key) # 调用这行代码对应的处理能力，推进当前业务流程。
                entries.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                    {
                        "category_id": category_id, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "category": category, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "market": market, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "change_pct": round(_safe_float(row.get("percent")) * 100, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "sample_size": max(_safe_int(row.get("total_company")), 0), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "mktcap": max(_safe_float(row.get("mktcap")), 0.0), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "leader_name": str(row.get("lead_cname") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "leader_ticker": _extract_ticker(row.get("lead_shares")), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "leader_change_pct": round(_safe_float(row.get("increase")), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "laggard_name": str(row.get("led_cname") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "laggard_ticker": _extract_ticker(row.get("led_shares")), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "laggard_change_pct": round(_safe_float(row.get("dropercent")), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                    }
                )
            if len(rows) < SINA_PAGE_SIZE:  # 判断 len(rows) < SINA_PAGE_SIZE，决定是否进入这个处理分支。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return entries  # 返回当前函数的处理结果或页面要渲染的结构。


def _fetch_us_sector_and_stock_movers_sina(headlines: list[str]) -> dict[str, list[dict[str, Any]]]:  # 定义 _fetch_us_sector_and_stock_movers_sina 函数，把这段可复用处理逻辑集中封装。
    _ = headlines  # Keep arg for stable call signature; intraday no longer builds reasons.

    winners = _collect_sina_stock_candidates(asc="0", limit=US_STOCK_TOP_N, strict_quality=True) # 设置 winners，保存后续处理需要使用的值。
    losers = _collect_sina_stock_candidates(asc="1", limit=US_STOCK_TOP_N, strict_quality=True) # 设置 losers，保存后续处理需要使用的值。

    if len(winners) < US_STOCK_TOP_N:  # 判断 len(winners) < US_STOCK_TOP_N，决定是否进入这个处理分支。
        relaxed = _collect_sina_stock_candidates(asc="0", limit=US_STOCK_TOP_N * 2, strict_quality=False) # 设置 relaxed，保存后续处理需要使用的值。
        existing = {str(item["ticker"]) for item in winners} # 设置 existing，保存后续处理需要使用的值。
        for stock in relaxed:  # 遍历数据集合，逐项执行同一套处理逻辑。
            ticker = str(stock["ticker"]) # 设置 ticker，保存后续处理需要使用的值。
            if ticker in existing or _safe_float(stock.get("change_pct")) <= 0:  # 判断 ticker in existing or _safe_float(stock.get("change_pct")) <= 0，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            winners.append(stock) # 调用这行代码对应的处理能力，推进当前业务流程。
            existing.add(ticker) # 调用这行代码对应的处理能力，推进当前业务流程。
            if len(winners) >= US_STOCK_TOP_N:  # 判断 len(winners) >= US_STOCK_TOP_N，决定是否进入这个处理分支。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。

    if len(losers) < US_STOCK_TOP_N:  # 判断 len(losers) < US_STOCK_TOP_N，决定是否进入这个处理分支。
        relaxed = _collect_sina_stock_candidates(asc="1", limit=US_STOCK_TOP_N * 2, strict_quality=False) # 设置 relaxed，保存后续处理需要使用的值。
        existing = {str(item["ticker"]) for item in losers} # 设置 existing，保存后续处理需要使用的值。
        for stock in relaxed:  # 遍历数据集合，逐项执行同一套处理逻辑。
            ticker = str(stock["ticker"]) # 设置 ticker，保存后续处理需要使用的值。
            if ticker in existing or _safe_float(stock.get("change_pct")) >= 0:  # 判断 ticker in existing or _safe_float(stock.get("change_pct")) >= 0，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            losers.append(stock) # 调用这行代码对应的处理能力，推进当前业务流程。
            existing.add(ticker) # 调用这行代码对应的处理能力，推进当前业务流程。
            if len(losers) >= US_STOCK_TOP_N:  # 判断 len(losers) >= US_STOCK_TOP_N，决定是否进入这个处理分支。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。

    stock_winners = winners[:US_STOCK_TOP_N] # 设置 stock_winners，保存后续处理需要使用的值。
    stock_losers = losers[:US_STOCK_TOP_N] # 设置 stock_losers，保存后续处理需要使用的值。
    for stock in stock_winners + stock_losers:  # 遍历数据集合，逐项执行同一套处理逻辑。
        ticker = str(stock.get("ticker") or "") # 设置 ticker，保存后续处理需要使用的值。
        stock["reason"] = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        stock["themes"] = _match_themes_for_stock( # 调用这行代码对应的处理能力，推进当前业务流程。
            name=str(stock.get("name") or ""), # 设置 name，保存后续处理需要使用的值。
            ticker=ticker, # 设置 ticker，保存后续处理需要使用的值。
            sector=str(stock.get("sector") or ""), # 设置 sector，保存后续处理需要使用的值。
            reason="", # 设置 reason，保存后续处理需要使用的值。
        )

    sector_entries = _collect_sina_sector_entries() # 设置 sector_entries，保存后续处理需要使用的值。
    if not sector_entries and not (stock_winners or stock_losers):  # 判断 not sector_entries and not (stock_winners or stock_losers)，决定是否进入这个处理分支。
        return _empty_movers_payload()  # 返回当前函数的处理结果或页面要渲染的结构。

    grouped: dict[str, list[dict[str, Any]]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for entry in sector_entries:  # 遍历数据集合，逐项执行同一套处理逻辑。
        grouped.setdefault(str(entry["category_id"]), []).append(entry) # 调用这行代码对应的处理能力，推进当前业务流程。

    sector_stats: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for _, entries in grouped.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
        if not entries:  # 判断 not entries，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        total_weight = sum(max(_safe_float(item.get("mktcap")), 1.0) for item in entries) # 设置 total_weight，保存后续处理需要使用的值。
        weighted_change = ( # 设置 weighted_change，保存后续处理需要使用的值。
            sum(_safe_float(item.get("change_pct")) * max(_safe_float(item.get("mktcap")), 1.0) for item in entries) # 调用这行代码对应的处理能力，推进当前业务流程。
            / total_weight # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if total_weight > 0  # 判断 total_weight > 0，决定是否进入这个处理分支。
            else 0.0  # 处理上一个条件不成立时的备用逻辑。
        )
        category_name = str(entries[0].get("category") or "") # 设置 category_name，保存后续处理需要使用的值。
        sample_size = sum(max(_safe_int(item.get("sample_size")), 0) for item in entries) # 设置 sample_size，保存后续处理需要使用的值。
        if weighted_change >= 0:  # 判断 weighted_change >= 0，决定是否进入这个处理分支。
            driver = max(entries, key=lambda item: _safe_float(item.get("leader_change_pct"))) # 设置 driver，保存后续处理需要使用的值。
            driver_name = str(driver.get("leader_name") or "") # 设置 driver_name，保存后续处理需要使用的值。
            driver_ticker = str(driver.get("leader_ticker") or "") # 设置 driver_ticker，保存后续处理需要使用的值。
            driver_change = round(_safe_float(driver.get("leader_change_pct")), 2) # 设置 driver_change，保存后续处理需要使用的值。
        else:  # 处理上一个条件不成立时的备用逻辑。
            driver = min(entries, key=lambda item: _safe_float(item.get("laggard_change_pct"))) # 设置 driver，保存后续处理需要使用的值。
            driver_name = str(driver.get("laggard_name") or "") # 设置 driver_name，保存后续处理需要使用的值。
            driver_ticker = str(driver.get("laggard_ticker") or "") # 设置 driver_ticker，保存后续处理需要使用的值。
            driver_change = round(_safe_float(driver.get("laggard_change_pct")), 2) # 设置 driver_change，保存后续处理需要使用的值。

        sector_stats.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "sector": category_name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "change_pct": round(weighted_change, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                "sample_size": sample_size, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_name": driver_name or category_name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_ticker": driver_ticker, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_change_pct": driver_change, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )

    sector_winners = sorted( # 设置 sector_winners，保存后续处理需要使用的值。
        (item for item in sector_stats if item["change_pct"] > 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        key=lambda item: item["change_pct"], # 设置 key，保存后续处理需要使用的值。
        reverse=True, # 设置 reverse，保存后续处理需要使用的值。
    )[:US_SECTOR_TOP_N] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector_losers = sorted( # 设置 sector_losers，保存后续处理需要使用的值。
        (item for item in sector_stats if item["change_pct"] < 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        key=lambda item: item["change_pct"], # 设置 key，保存后续处理需要使用的值。
    )[:US_SECTOR_TOP_N] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    theme_pool: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen_theme_tickers: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for item in stock_winners + stock_losers + _collect_sina_theme_universe():  # 遍历数据集合，逐项执行同一套处理逻辑。
        ticker = str(item.get("ticker") or "") # 设置 ticker，保存后续处理需要使用的值。
        if not ticker or ticker in seen_theme_tickers:  # 判断 not ticker or ticker in seen_theme_tickers，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen_theme_tickers.add(ticker) # 调用这行代码对应的处理能力，推进当前业务流程。
        theme_pool.append(item) # 调用这行代码对应的处理能力，推进当前业务流程。

    theme_buckets: dict[str, list[dict[str, Any]]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for stock in theme_pool:  # 遍历数据集合，逐项执行同一套处理逻辑。
        name = str(stock.get("name") or "") # 设置 name，保存后续处理需要使用的值。
        ticker = str(stock.get("ticker") or "") # 设置 ticker，保存后续处理需要使用的值。
        sector = str(stock.get("sector") or "") # 设置 sector，保存后续处理需要使用的值。
        change_pct = round(_safe_float(stock.get("change_pct")), 2) # 设置 change_pct，保存后续处理需要使用的值。
        themes = _match_themes_for_stock(name=name, ticker=ticker, sector=sector, reason="") # 设置 themes，保存后续处理需要使用的值。
        if not themes:  # 判断 not themes，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        entry = { # 设置 entry，保存后续处理需要使用的值。
            "name": name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "ticker": ticker, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "sector": sector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "change_pct": change_pct, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
        for theme in themes:  # 遍历数据集合，逐项执行同一套处理逻辑。
            theme_buckets.setdefault(theme, []).append(entry) # 调用这行代码对应的处理能力，推进当前业务流程。

    theme_stats: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for theme, entries in theme_buckets.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
        if not entries:  # 判断 not entries，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        avg_change = round(sum(item["change_pct"] for item in entries) / len(entries), 2) # 设置 avg_change，保存后续处理需要使用的值。
        leader = max(entries, key=lambda item: item["change_pct"]) if avg_change >= 0 else min( # 设置 leader，保存后续处理需要使用的值。
            entries, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            key=lambda item: item["change_pct"], # 设置 key，保存后续处理需要使用的值。
        )
        theme_stats.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "theme": theme, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "change_pct": avg_change, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "stock_count": len(entries), # 调用这行代码对应的处理能力，推进当前业务流程。
                "leader_name": str(leader.get("name") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "leader_ticker": str(leader.get("ticker") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "leader_change_pct": round(_safe_float(leader.get("change_pct")), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )

    theme_winners = sorted( # 设置 theme_winners，保存后续处理需要使用的值。
        (item for item in theme_stats if item["change_pct"] > 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        key=lambda item: item["change_pct"], # 设置 key，保存后续处理需要使用的值。
        reverse=True, # 设置 reverse，保存后续处理需要使用的值。
    )[:US_THEME_TOP_N] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_losers = sorted( # 设置 theme_losers，保存后续处理需要使用的值。
        (item for item in theme_stats if item["change_pct"] < 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        key=lambda item: item["change_pct"], # 设置 key，保存后续处理需要使用的值。
    )[:US_THEME_TOP_N] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    def _to_public_stock(item: dict[str, Any]) -> dict[str, Any]:  # 定义 _to_public_stock 函数，把这段可复用处理逻辑集中封装。
        return {  # 返回当前函数的处理结果或页面要渲染的结构。
            "name": str(item.get("name") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            "ticker": str(item.get("ticker") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            "sector": str(item.get("sector") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            "price": round(_safe_float(item.get("price")), 4), # 调用这行代码对应的处理能力，推进当前业务流程。
            "change_pct": round(_safe_float(item.get("change_pct")), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
            "reason": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "themes": list(item.get("themes") or []), # 调用这行代码对应的处理能力，推进当前业务流程。
        }

    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "us_sector_winners": sector_winners, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_losers": sector_losers, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_stock_winners": [_to_public_stock(item) for item in stock_winners], # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_stock_losers": [_to_public_stock(item) for item in stock_losers], # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_theme_winners": theme_winners, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_theme_losers": theme_losers, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _in_collection_window(now_bj: datetime) -> bool:  # 定义 _in_collection_window 函数，把这段可复用处理逻辑集中封装。
    clock = now_bj.time() # 设置 clock，保存后续处理需要使用的值。
    return clock >= US_COLLECTION_START or clock < AUCTION_CUTOFF  # 返回当前函数的处理结果或页面要渲染的结构。


def _in_final_window(now_bj: datetime) -> bool:  # 定义 _in_final_window 函数，把这段可复用处理逻辑集中封装。
    clock = now_bj.time() # 设置 clock，保存后续处理需要使用的值。
    return FINAL_REFRESH_START <= clock < AUCTION_CUTOFF  # 返回当前函数的处理结果或页面要渲染的结构。


def _current_trade_date() -> str:  # 定义 _current_trade_date 函数，把这段可复用处理逻辑集中封装。
    today_str = _now_bj().strftime("%Y-%m-%d") # 设置 today_str，保存后续处理需要使用的值。
    _, actual = resolve_date(today_str) # 调用这行代码对应的处理能力，推进当前业务流程。
    return actual  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_view_mode(view_mode: str | None) -> str:  # 定义 _normalize_view_mode 函数，把这段可复用处理逻辑集中封装。
    normalized = str(view_mode or VIEW_MODE_REVIEW).strip().lower() # 设置 normalized，保存后续处理需要使用的值。
    if normalized == VIEW_MODE_PREP:  # 判断 normalized == VIEW_MODE_PREP，决定是否进入这个处理分支。
        return VIEW_MODE_PREP  # 返回当前函数的处理结果或页面要渲染的结构。
    return VIEW_MODE_REVIEW  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_live_today_request(requested_date: str | None) -> bool:  # 定义 _is_live_today_request 函数，把这段可复用处理逻辑集中封装。
    now_bj = _now_bj() # 设置 now_bj，保存后续处理需要使用的值。
    if not requested_date or requested_date == "today":  # 判断 not requested_date or requested_date == "today"，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。

    raw = str(requested_date).strip() # 设置 raw，保存后续处理需要使用的值。
    if not raw:  # 判断 not raw，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。

    return raw == now_bj.strftime("%Y-%m-%d")  # 返回当前函数的处理结果或页面要渲染的结构。


def _resolve_latest_closed_trade_date(now_bj: datetime) -> str:  # 定义 _resolve_latest_closed_trade_date 函数，把这段可复用处理逻辑集中封装。
    today = now_bj.strftime("%Y-%m-%d") # 设置 today，保存后续处理需要使用的值。
    if is_trade_day(today) and now_bj.time() >= A_SHARE_CLOSE_CUTOFF:  # 判断 is_trade_day(today) and now_bj.time() >= A_SHARE_CLOSE_CUTOFF，决定是否进入这个处理分支。
        return today  # 返回当前函数的处理结果或页面要渲染的结构。

    _, actual = resolve_date(today) # 调用这行代码对应的处理能力，推进当前业务流程。
    if actual == today and is_trade_day(today):  # 判断 actual == today and is_trade_day(today)，决定是否进入这个处理分支。
        return get_prev_trade_day(today)  # 返回当前函数的处理结果或页面要渲染的结构。
    return actual  # 返回当前函数的处理结果或页面要渲染的结构。


def _resolve_live_prep_trade_date(now_bj: datetime) -> str:  # 定义 _resolve_live_prep_trade_date 函数，把这段可复用处理逻辑集中封装。
    today = now_bj.strftime("%Y-%m-%d") # 设置 today，保存后续处理需要使用的值。
    if is_trade_day(today) and now_bj.time() < AUCTION_CUTOFF:  # 判断 is_trade_day(today) and now_bj.time() < AUCTION_CUTOFF，决定是否进入这个处理分支。
        return today  # 返回当前函数的处理结果或页面要渲染的结构。

    latest_closed = _resolve_latest_closed_trade_date(now_bj) # 设置 latest_closed，保存后续处理需要使用的值。
    return get_next_trade_day(latest_closed)  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_reference_meta(  # 定义 _build_reference_meta 函数，把这段可复用处理逻辑集中封装。
    *,
    view_mode: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    target_trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    finalized: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    now_bj: datetime, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[str, str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if view_mode == VIEW_MODE_REVIEW:  # 判断 view_mode == VIEW_MODE_REVIEW，决定是否进入这个处理分支。
        return "archive", "澶嶇洏褰掓。"  # 返回当前函数的处理结果或页面要渲染的结构。

    live_target = _resolve_live_prep_trade_date(now_bj) # 设置 live_target，保存后续处理需要使用的值。
    if target_trade_date != live_target:  # 判断 target_trade_date != live_target，决定是否进入这个处理分支。
        return "archive", "鍘嗗彶棰勫褰掓。"  # 返回当前函数的处理结果或页面要渲染的结构。
    if finalized:  # 判断 finalized，决定是否进入这个处理分支。
        return "us_close_final", "缇庤偂鏀剁洏瀹氱"  # 返回当前函数的处理结果或页面要渲染的结构。
    if _in_collection_window(now_bj):  # 判断 _in_collection_window(now_bj)，决定是否进入这个处理分支。
        return "us_live", "缇庤偂鐩樹腑婊氬姩"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "previous_us_close", "上一美股交易日"  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_requested_trade_date(requested_date: str | None, *, view_mode: str) -> str:  # 定义 _normalize_requested_trade_date 函数，把这段可复用处理逻辑集中封装。
    now_bj = _now_bj() # 设置 now_bj，保存后续处理需要使用的值。
    if _is_live_today_request(requested_date):  # 判断 _is_live_today_request(requested_date)，决定是否进入这个处理分支。
        if view_mode == VIEW_MODE_PREP:  # 判断 view_mode == VIEW_MODE_PREP，决定是否进入这个处理分支。
            return _resolve_live_prep_trade_date(now_bj)  # 返回当前函数的处理结果或页面要渲染的结构。
        return _resolve_latest_closed_trade_date(now_bj)  # 返回当前函数的处理结果或页面要渲染的结构。

    raw = str(requested_date).strip() # 设置 raw，保存后续处理需要使用的值。
    _, actual = resolve_date(raw) # 调用这行代码对应的处理能力，推进当前业务流程。
    if view_mode == VIEW_MODE_PREP:  # 判断 view_mode == VIEW_MODE_PREP，决定是否进入这个处理分支。
        return get_next_trade_day(actual)  # 返回当前函数的处理结果或页面要渲染的结构。
    return actual  # 返回当前函数的处理结果或页面要渲染的结构。


def _resolve_refresh_target_trade_date(now_bj: datetime) -> str:  # 定义 _resolve_refresh_target_trade_date 函数，把这段可复用处理逻辑集中封装。
    return _resolve_live_prep_trade_date(now_bj)  # 返回当前函数的处理结果或页面要渲染的结构。


def _empty_payload(  # 定义 _empty_payload 函数，把这段可复用处理逻辑集中封装。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    finalized: bool = False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    view_mode: str = VIEW_MODE_REVIEW, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reference_phase: str = "archive", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reference_label: str = "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "as_of": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "trade_date": trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "view_mode": view_mode, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "reference_phase": reference_phase, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "reference_label": reference_label, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "finalized": finalized, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "final_sync_at": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report_generated_at": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report_us_trade_date": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report_sources": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "mover_source": US_MOVER_SOURCE, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "market_board_source": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_indices": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "rates": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "fx": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "headlines": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_stock_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_stock_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_theme_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_theme_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _with_payload_meta(  # 定义 _with_payload_meta 函数，把这段可复用处理逻辑集中封装。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    finalized: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    view_mode: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reference_phase: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reference_label: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    merged = _empty_payload( # 设置 merged，保存后续处理需要使用的值。
        trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        finalized=finalized, # 设置 finalized，保存后续处理需要使用的值。
        view_mode=view_mode, # 设置 view_mode，保存后续处理需要使用的值。
        reference_phase=reference_phase, # 设置 reference_phase，保存后续处理需要使用的值。
        reference_label=reference_label, # 设置 reference_label，保存后续处理需要使用的值。
    )
    merged.update(payload or {}) # 调用这行代码对应的处理能力，推进当前业务流程。
    merged["trade_date"] = trade_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
    merged["view_mode"] = view_mode # 执行当前语句，完成该位置对应的数据处理或流程控制。
    merged["reference_phase"] = reference_phase # 执行当前语句，完成该位置对应的数据处理或流程控制。
    merged["reference_label"] = reference_label # 执行当前语句，完成该位置对应的数据处理或流程控制。
    merged["finalized"] = bool(finalized) # 调用这行代码对应的处理能力，推进当前业务流程。
    merged["mover_source"] = US_MOVER_SOURCE # 执行当前语句，完成该位置对应的数据处理或流程控制。
    merged["market_board_source"] = str(merged.get("market_board_source") or "").strip() # 调用这行代码对应的处理能力，推进当前业务流程。
    _strip_mover_reasons(merged) # 调用这行代码对应的处理能力，推进当前业务流程。
    _repair_external_payload_text(merged) # 调用这行代码对应的处理能力，推进当前业务流程。
    if finalized and not str(merged.get("final_sync_at") or "").strip():  # 判断 finalized and not str(merged.get("final_sync_at") or "").strip()，决定是否进入这个处理分支。
        merged["final_sync_at"] = str(merged.get("as_of") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
    return merged  # 返回当前函数的处理结果或页面要渲染的结构。


def _strip_mover_reasons(payload: dict[str, Any]) -> None:  # 定义 _strip_mover_reasons 函数，把这段可复用处理逻辑集中封装。
    for key in (  # 遍历数据集合，逐项执行同一套处理逻辑。
        "us_sector_winners", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_losers", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_stock_winners", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_stock_losers", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_theme_winners", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_theme_losers", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        rows = payload.get(key) # 设置 rows，保存后续处理需要使用的值。
        if not isinstance(rows, list):  # 判断 not isinstance(rows, list)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            if isinstance(row, dict) and "reason" in row:  # 判断 isinstance(row, dict) and "reason" in row，决定是否进入这个处理分支。
                row["reason"] = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


def _repair_external_payload_text(payload: dict[str, Any]) -> None:  # 定义 _repair_external_payload_text 函数，把这段可复用处理逻辑集中封装。
    report_text = str(payload.get("us_close_report") or "") # 设置 report_text，保存后续处理需要使用的值。
    if report_text:  # 判断 report_text，决定是否进入这个处理分支。
        payload["us_close_report"] = _repair_utf8_mojibake(report_text) # 调用这行代码对应的处理能力，推进当前业务流程。

    sources = payload.get("us_close_report_sources") # 设置 sources，保存后续处理需要使用的值。
    if not isinstance(sources, list):  # 判断 not isinstance(sources, list)，决定是否进入这个处理分支。
        return # 返回计算或组装后的结果，交给调用方继续使用。
    fixed_sources: list[Any] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item in sources:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if not isinstance(item, dict):  # 判断 not isinstance(item, dict)，决定是否进入这个处理分支。
            fixed_sources.append(item) # 调用这行代码对应的处理能力，推进当前业务流程。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        fixed = dict(item) # 设置 fixed，保存后续处理需要使用的值。
        for field in ("title", "source", "query", "snippet"):  # 遍历数据集合，逐项执行同一套处理逻辑。
            if field in fixed:  # 判断 field in fixed，决定是否进入这个处理分支。
                fixed[field] = _repair_utf8_mojibake(str(fixed.get(field) or "")) # 调用这行代码对应的处理能力，推进当前业务流程。
        fixed_sources.append(fixed) # 调用这行代码对应的处理能力，推进当前业务流程。
    payload["us_close_report_sources"] = fixed_sources # 执行当前语句，完成该位置对应的数据处理或流程控制。


def _load_snapshot(trade_date: str) -> tuple[ExternalWindSnapshot | None, dict[str, Any] | None]:  # 定义 _load_snapshot 函数，把这段可复用处理逻辑集中封装。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        row = session.get(ExternalWindSnapshot, trade_date) # 设置 row，保存后续处理需要使用的值。
        if row is None:  # 判断 row is None，决定是否进入这个处理分支。
            return None, None  # 返回当前函数的处理结果或页面要渲染的结构。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            payload = json.loads(row.payload) if row.payload else {} # 设置 payload，保存后续处理需要使用的值。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("decode external wind snapshot failed date=%s error=%s", trade_date, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            return row, None  # 返回当前函数的处理结果或页面要渲染的结构。
        return row, payload if isinstance(payload, dict) else {}  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_sina_snapshot_payload(payload: dict[str, Any] | None) -> bool:  # 定义 _is_sina_snapshot_payload 函数，把这段可复用处理逻辑集中封装。
    if not isinstance(payload, dict):  # 判断 not isinstance(payload, dict)，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    return str(payload.get("mover_source") or "").strip().lower() == US_MOVER_SOURCE  # 返回当前函数的处理结果或页面要渲染的结构。


def _cleanup_legacy_snapshots_once() -> None:  # 定义 _cleanup_legacy_snapshots_once 函数，把这段可复用处理逻辑集中封装。
    global _legacy_snapshots_cleaned # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if _legacy_snapshots_cleaned:  # 判断 _legacy_snapshots_cleaned，决定是否进入这个处理分支。
        return # 返回计算或组装后的结果，交给调用方继续使用。

    with _legacy_cleanup_lock: # 打开上下文资源，并在代码块结束后自动清理。
        if _legacy_snapshots_cleaned:  # 判断 _legacy_snapshots_cleaned，决定是否进入这个处理分支。
            return # 返回计算或组装后的结果，交给调用方继续使用。

        removed = 0 # 设置 removed，保存后续处理需要使用的值。
        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            rows = session.exec(select(ExternalWindSnapshot)).all()  # 执行数据库查询，读取后续接口或计算需要的数据。
            for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
                payload: dict[str, Any] | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
                try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                    payload = json.loads(row.payload) if row.payload else {} # 设置 payload，保存后续处理需要使用的值。
                except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                    payload = None # 设置 payload，保存后续处理需要使用的值。
                if _is_sina_snapshot_payload(payload):  # 判断 _is_sina_snapshot_payload(payload)，决定是否进入这个处理分支。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                session.delete(row) # 调用这行代码对应的处理能力，推进当前业务流程。
                removed += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。

            if removed > 0:  # 判断 removed > 0，决定是否进入这个处理分支。
                session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
                logger.info("external wind cleanup removed legacy snapshots=%s", removed)  # 记录运行日志，用于观察流程状态和排查问题。

        _legacy_snapshots_cleaned = True # 设置 _legacy_snapshots_cleaned，保存后续处理需要使用的值。


def _persist_snapshot(*, trade_date: str, payload: dict[str, Any], finalized: bool) -> None:  # 定义 _persist_snapshot 函数，把这段可复用处理逻辑集中封装。
    now_str = _now_bj().strftime(_TIME_FMT) # 设置 now_str，保存后续处理需要使用的值。
    _repair_external_payload_text(payload) # 调用这行代码对应的处理能力，推进当前业务流程。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        row = session.get(ExternalWindSnapshot, trade_date) # 设置 row，保存后续处理需要使用的值。
        if row is None:  # 判断 row is None，决定是否进入这个处理分支。
            row = ExternalWindSnapshot(trade_date=trade_date) # 设置 row，保存后续处理需要使用的值。
        row.as_of = str(payload.get("as_of") or now_str) # 调用这行代码对应的处理能力，推进当前业务流程。
        row.payload = json.dumps(payload, ensure_ascii=False) # 调用这行代码对应的处理能力，推进当前业务流程。
        row.finalized = bool(finalized) # 调用这行代码对应的处理能力，推进当前业务流程。
        row.updated_at = now_str # 执行当前语句，完成该位置对应的数据处理或流程控制。
        session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。
        session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。


def _fallback_stock_reason(*, name: str, change_pct: float) -> str:  # 定义 _fallback_stock_reason 函数，把这段可复用处理逻辑集中封装。
    if change_pct >= 0:  # 判断 change_pct >= 0，决定是否进入这个处理分支。
        return (  # 返回当前函数的处理结果或页面要渲染的结构。
            f"{name}昨夜上涨{change_pct:+.2f}%。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "催化: 未检索到24小时内可核验直接消息。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "信息时间: 无。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
    return (  # 返回当前函数的处理结果或页面要渲染的结构。
        f"{name}昨夜下跌{change_pct:+.2f}%。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "催化: 未检索到24小时内可核验直接消息。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "信息时间: 无。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )


def _build_reason_map_from_headlines(  # 定义 _build_reason_map_from_headlines 函数，把这段可复用处理逻辑集中封装。
    headlines: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stock_rows: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reasons: dict[str, str] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not headlines or not stock_rows:  # 判断 not headlines or not stock_rows，决定是否进入这个处理分支。
        return reasons  # 返回当前函数的处理结果或页面要渲染的结构。

    for row in stock_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        ticker = str(row.get("ticker") or "").upper() # 设置 ticker，保存后续处理需要使用的值。
        name = str(row.get("name") or "").strip() # 设置 name，保存后续处理需要使用的值。
        if not ticker and not name:  # 判断 not ticker and not name，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for title in headlines:  # 遍历数据集合，逐项执行同一套处理逻辑。
            text = str(title or "").strip() # 设置 text，保存后续处理需要使用的值。
            if not text:  # 判断 not text，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            upper = text.upper() # 设置 upper，保存后续处理需要使用的值。
            if ticker and ticker in upper:  # 判断 ticker and ticker in upper，决定是否进入这个处理分支。
                reasons[ticker] = _trim_text(text) # 调用这行代码对应的处理能力，推进当前业务流程。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if name and len(name) >= 2 and name in text:  # 判断 name and len(name) >= 2 and name in text，决定是否进入这个处理分支。
                reasons[ticker] = _trim_text(text) # 调用这行代码对应的处理能力，推进当前业务流程。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return reasons  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_json_payload(text: str) -> dict[str, Any]:  # 定义 _extract_json_payload 函数，把这段可复用处理逻辑集中封装。
    raw = str(text or "").strip() # 设置 raw，保存后续处理需要使用的值。
    if not raw:  # 判断 not raw，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        parsed = json.loads(raw) # 设置 parsed，保存后续处理需要使用的值。
        if isinstance(parsed, dict):  # 判断 isinstance(parsed, dict)，决定是否进入这个处理分支。
            return parsed  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        pass # 执行当前语句，完成该位置对应的数据处理或流程控制。

    match = re.search(r"\{[\s\S]*\}", raw) # 设置 match，保存后续处理需要使用的值。
    if not match:  # 判断 not match，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        parsed = json.loads(match.group(0)) # 设置 parsed，保存后续处理需要使用的值。
        return parsed if isinstance(parsed, dict) else {}  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_reason_text(value: Any) -> str:  # 定义 _normalize_reason_text 函数，把这段可复用处理逻辑集中封装。
    text = _trim_text(str(value or "").strip(), max_chars=US_REASON_MAX_CHARS) # 设置 text，保存后续处理需要使用的值。
    if not text:  # 判断 not text，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    normalized = " ".join(text.split()) # 设置 normalized，保存后续处理需要使用的值。
    if normalized in {"无", "无明确原因", "未知", "n/a", "none"}:  # 判断 normalized in {"无", "无明确原因", "未知", "n/a", "none"}，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    return normalized  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_evidence_ids(value: Any, *, max_id: int) -> list[int]:  # 定义 _parse_evidence_ids 函数，把这段可复用处理逻辑集中封装。
    if max_id <= 0:  # 判断 max_id <= 0，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    raw_items: list[Any] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if isinstance(value, list):  # 判断 isinstance(value, list)，决定是否进入这个处理分支。
        raw_items = value # 设置 raw_items，保存后续处理需要使用的值。
    elif isinstance(value, str):  # 判断 isinstance(value, str)，决定是否进入这个处理分支。
        raw_items = re.findall(r"\d+", value) # 设置 raw_items，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        raw_items = [] # 设置 raw_items，保存后续处理需要使用的值。

    output: list[int] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item in raw_items:  # 遍历数据集合，逐项执行同一套处理逻辑。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            idx = int(str(item).strip()) # 设置 idx，保存后续处理需要使用的值。
        except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if idx < 1 or idx > max_id or idx in output:  # 判断 idx < 1 or idx > max_id or idx in output，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        output.append(idx) # 调用这行代码对应的处理能力，推进当前业务流程。
        if len(output) >= 5:  # 判断 len(output) >= 5，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return output  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_confidence(value: Any) -> float:  # 定义 _normalize_confidence 函数，把这段可复用处理逻辑集中封装。
    conf = _safe_float(value, default=0.0) # 设置 conf，保存后续处理需要使用的值。
    if conf > 1.0:  # 判断 conf > 1.0，决定是否进入这个处理分支。
        conf = conf / 100.0 # 设置 conf，保存后续处理需要使用的值。
    return max(0.0, min(conf, 1.0))  # 返回当前函数的处理结果或页面要渲染的结构。


def _looks_generic_reason(text: str) -> bool:  # 定义 _looks_generic_reason 函数，把这段可复用处理逻辑集中封装。
    reason = str(text or "").strip() # 设置 reason，保存后续处理需要使用的值。
    if not reason:  # 判断 not reason，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    if "主因：" in reason and "外因：" in reason:  # 判断 "主因：" in reason and "外因：" in reason，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    generic_keywords = ( # 设置 generic_keywords，保存后续处理需要使用的值。
        "市场情绪", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "资金流入", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "资金回流", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "板块轮动", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "风险偏好", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "技术性反弹", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "获利回吐", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    concrete_keywords = ( # 设置 concrete_keywords，保存后续处理需要使用的值。
        "财报", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "业绩", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "指引", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "订单", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "销量", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "回购", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "分红", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "并购", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "产品", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "政策", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "利率", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "通胀", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "油价", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "汇率", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "关税", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "评级", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "快讯#", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "证据", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    generic_hits = sum(1 for key in generic_keywords if key in reason) # 设置 generic_hits，保存后续处理需要使用的值。
    concrete_hits = sum(1 for key in concrete_keywords if key in reason) # 设置 concrete_hits，保存后续处理需要使用的值。
    return generic_hits >= 2 and concrete_hits == 0 and len(reason) < 80  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_reason_from_longcat_row(row: Any, *, max_headline_id: int) -> str:  # 定义 _extract_reason_from_longcat_row 函数，把这段可复用处理逻辑集中封装。
    if not isinstance(row, dict):  # 判断 not isinstance(row, dict)，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    reason = _normalize_reason_text(row.get("reason")) # 设置 reason，保存后续处理需要使用的值。
    catalyst = _normalize_reason_text(row.get("catalyst") or row.get("trigger") or row.get("driver")) # 设置 catalyst，保存后续处理需要使用的值。
    info_time = _trim_text(str(row.get("info_time") or row.get("event_time") or row.get("news_time") or "").strip(), max_chars=48) # 设置 info_time，保存后续处理需要使用的值。
    source = _trim_text(str(row.get("source") or row.get("source_name") or row.get("news_source") or "").strip(), max_chars=64) # 设置 source，保存后续处理需要使用的值。
    if not reason and catalyst:  # 判断 not reason and catalyst，决定是否进入这个处理分支。
        reason = catalyst # 设置 reason，保存后续处理需要使用的值。
    if not reason:  # 判断 not reason，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。

    confidence = _normalize_confidence(row.get("confidence")) # 设置 confidence，保存后续处理需要使用的值。
    evidence_ids = _parse_evidence_ids( # 设置 evidence_ids，保存后续处理需要使用的值。
        row.get("evidence_headline_ids") or row.get("evidence_ids") or row.get("evidence"), # 调用这行代码对应的处理能力，推进当前业务流程。
        max_id=max_headline_id, # 设置 max_id，保存后续处理需要使用的值。
    )

    explicit_no_evidence = "当前输入快讯未出现直接证据" in reason # 设置 explicit_no_evidence，保存后续处理需要使用的值。
    has_timely_meta = bool(info_time or source) # 设置 has_timely_meta，保存后续处理需要使用的值。
    if not evidence_ids and not explicit_no_evidence and not has_timely_meta:  # 判断 not evidence_ids and not explicit_no_evidence and not has_timely_meta，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    if confidence > 0 and confidence < LONGCAT_MIN_CONFIDENCE and not evidence_ids and not explicit_no_evidence:  # 判断 confidence > 0 and confidence < LONGCAT_MIN_CONFIDENCE and not evidence_ids and not explicit_no_evidence，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    if _looks_generic_reason(reason) and not evidence_ids and not explicit_no_evidence:  # 判断 _looks_generic_reason(reason) and not evidence_ids and not explicit_no_evidence，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。

    meta_parts: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if catalyst and catalyst != reason:  # 判断 catalyst and catalyst != reason，决定是否进入这个处理分支。
        meta_parts.append(f"催化:{catalyst}") # 调用这行代码对应的处理能力，推进当前业务流程。
    if info_time:  # 判断 info_time，决定是否进入这个处理分支。
        meta_parts.append(f"信息时间:{info_time}") # 调用这行代码对应的处理能力，推进当前业务流程。
    elif explicit_no_evidence:  # 判断 explicit_no_evidence，决定是否进入这个处理分支。
        meta_parts.append("信息时间:未检索到24h直接催化") # 调用这行代码对应的处理能力，推进当前业务流程。
    if source:  # 判断 source，决定是否进入这个处理分支。
        meta_parts.append(f"来源:{source}") # 调用这行代码对应的处理能力，推进当前业务流程。
    if evidence_ids:  # 判断 evidence_ids，决定是否进入这个处理分支。
        evidence_mark = ",".join(str(idx) for idx in evidence_ids) # 设置 evidence_mark，保存后续处理需要使用的值。
        meta_parts.append(f"证据快讯#{evidence_mark}") # 调用这行代码对应的处理能力，推进当前业务流程。
    if meta_parts:  # 判断 meta_parts，决定是否进入这个处理分支。
        reason = _trim_text(f"{reason}（{';'.join(meta_parts)}）", max_chars=US_REASON_MAX_CHARS) # 设置 reason，保存后续处理需要使用的值。
    return reason  # 返回当前函数的处理结果或页面要渲染的结构。


def _append_longcat_text_chunks(value: Any, chunks: list[str]) -> None:  # 定义 _append_longcat_text_chunks 函数，把这段可复用处理逻辑集中封装。
    if isinstance(value, str):  # 判断 isinstance(value, str)，决定是否进入这个处理分支。
        if value:  # 判断 value，决定是否进入这个处理分支。
            chunks.append(value) # 调用这行代码对应的处理能力，推进当前业务流程。
        return # 返回计算或组装后的结果，交给调用方继续使用。
    if isinstance(value, list):  # 判断 isinstance(value, list)，决定是否进入这个处理分支。
        for item in value:  # 遍历数据集合，逐项执行同一套处理逻辑。
            if isinstance(item, str):  # 判断 isinstance(item, str)，决定是否进入这个处理分支。
                if item:  # 判断 item，决定是否进入这个处理分支。
                    chunks.append(item) # 调用这行代码对应的处理能力，推进当前业务流程。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if isinstance(item, dict):  # 判断 isinstance(item, dict)，决定是否进入这个处理分支。
                text = str(item.get("text") or item.get("content") or "").strip() # 设置 text，保存后续处理需要使用的值。
                if text:  # 判断 text，决定是否进入这个处理分支。
                    chunks.append(text) # 调用这行代码对应的处理能力，推进当前业务流程。
        return # 返回计算或组装后的结果，交给调用方继续使用。
    if isinstance(value, dict):  # 判断 isinstance(value, dict)，决定是否进入这个处理分支。
        text = str(value.get("text") or value.get("content") or "").strip() # 设置 text，保存后续处理需要使用的值。
        if text:  # 判断 text，决定是否进入这个处理分支。
            chunks.append(text) # 调用这行代码对应的处理能力，推进当前业务流程。


def _repair_utf8_mojibake(text: str) -> str:  # 定义 _repair_utf8_mojibake 函数，把这段可复用处理逻辑集中封装。
    value = str(text or "") # 设置 value，保存后续处理需要使用的值。
    if not value:  # 判断 not value，决定是否进入这个处理分支。
        return value  # 返回当前函数的处理结果或页面要渲染的结构。
    if not any(0x80 <= ord(ch) <= 0xFF for ch in value):  # 判断 not any(0x80 <= ord(ch) <= 0xFF for ch in value)，决定是否进入这个处理分支。
        return value  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        repaired = value.encode("latin1").decode("utf-8") # 设置 repaired，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return value  # 返回当前函数的处理结果或页面要渲染的结构。
    original_cjk = sum(1 for ch in value if "\u4e00" <= ch <= "\u9fff") # 设置 original_cjk，保存后续处理需要使用的值。
    repaired_cjk = sum(1 for ch in repaired if "\u4e00" <= ch <= "\u9fff") # 设置 repaired_cjk，保存后续处理需要使用的值。
    if repaired_cjk > original_cjk:  # 判断 repaired_cjk > original_cjk，决定是否进入这个处理分支。
        return repaired  # 返回当前函数的处理结果或页面要渲染的结构。
    return value  # 返回当前函数的处理结果或页面要渲染的结构。


def _longcat_retry_delay_seconds(attempt: int, *, retry_after: str | None = None) -> float:  # 定义 _longcat_retry_delay_seconds 函数，把这段可复用处理逻辑集中封装。
    retry_delay = 0.0 # 设置 retry_delay，保存后续处理需要使用的值。
    if retry_after:  # 判断 retry_after，决定是否进入这个处理分支。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            retry_delay = float(str(retry_after).strip()) # 设置 retry_delay，保存后续处理需要使用的值。
        except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            retry_delay = 0.0 # 设置 retry_delay，保存后续处理需要使用的值。
    if retry_delay > 0:  # 判断 retry_delay > 0，决定是否进入这个处理分支。
        return min(30.0, retry_delay)  # 返回当前函数的处理结果或页面要渲染的结构。
    base_delay = LONGCAT_RETRY_BASE_SECONDS * (2 ** max(0, attempt - 1)) # 设置 base_delay，保存后续处理需要使用的值。
    jitter = random.uniform(0.0, 0.8) # 设置 jitter，保存后续处理需要使用的值。
    return min(30.0, base_delay + jitter)  # 返回当前函数的处理结果或页面要渲染的结构。


def _should_stream_longcat(payload: dict[str, Any], *, prefer_stream: bool) -> bool:  # 定义 _should_stream_longcat 函数，把这段可复用处理逻辑集中封装。
    if prefer_stream:  # 判断 prefer_stream，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return int(payload.get("max_tokens") or 0) >= LONGCAT_STREAM_MIN_MAX_TOKENS  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。


def _read_longcat_stream_payload(response: requests.Response) -> dict[str, Any]:  # 定义 _read_longcat_stream_payload 函数，把这段可复用处理逻辑集中封装。
    content_chunks: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reasoning_chunks: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    meta: dict[str, Any] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    done_seen = False # 设置 done_seen，保存后续处理需要使用的值。

    for raw_line in response.iter_lines(decode_unicode=False):  # 遍历数据集合，逐项执行同一套处理逻辑。
        if isinstance(raw_line, bytes):  # 判断 isinstance(raw_line, bytes)，决定是否进入这个处理分支。
            try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                line = raw_line.decode("utf-8").strip() # 设置 line，保存后续处理需要使用的值。
            except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                encoding = str(response.encoding or "utf-8").strip() or "utf-8" # 设置 encoding，保存后续处理需要使用的值。
                line = raw_line.decode(encoding, errors="replace").strip() # 设置 line，保存后续处理需要使用的值。
        else:  # 处理上一个条件不成立时的备用逻辑。
            line = str(raw_line or "").strip() # 设置 line，保存后续处理需要使用的值。
        if not line:  # 判断 not line，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if line.startswith(":"):  # 判断 line.startswith(":")，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if line.startswith("data:"):  # 判断 line.startswith("data:")，决定是否进入这个处理分支。
            line = line[5:].strip() # 设置 line，保存后续处理需要使用的值。
        if not line:  # 判断 not line，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if line == "[DONE]":  # 判断 line == "[DONE]"，决定是否进入这个处理分支。
            done_seen = True # 设置 done_seen，保存后续处理需要使用的值。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            chunk = json.loads(line) # 设置 chunk，保存后续处理需要使用的值。
        except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if not isinstance(chunk, dict):  # 判断 not isinstance(chunk, dict)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for key in ("id", "model", "created"):  # 遍历数据集合，逐项执行同一套处理逻辑。
            if key in chunk and key not in meta:  # 判断 key in chunk and key not in meta，决定是否进入这个处理分支。
                meta[key] = chunk.get(key) # 调用这行代码对应的处理能力，推进当前业务流程。

        choices = chunk.get("choices") # 设置 choices，保存后续处理需要使用的值。
        if not isinstance(choices, list):  # 判断 not isinstance(choices, list)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for choice in choices:  # 遍历数据集合，逐项执行同一套处理逻辑。
            if not isinstance(choice, dict):  # 判断 not isinstance(choice, dict)，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for container_key in ("delta", "message"):  # 遍历数据集合，逐项执行同一套处理逻辑。
                container = choice.get(container_key) # 设置 container，保存后续处理需要使用的值。
                if not isinstance(container, dict):  # 判断 not isinstance(container, dict)，决定是否进入这个处理分支。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                _append_longcat_text_chunks(container.get("content"), content_chunks) # 调用这行代码对应的处理能力，推进当前业务流程。
                _append_longcat_text_chunks(container.get("reasoning_content"), reasoning_chunks) # 调用这行代码对应的处理能力，推进当前业务流程。
                _append_longcat_text_chunks(container.get("reasoning"), reasoning_chunks) # 调用这行代码对应的处理能力，推进当前业务流程。

    message: dict[str, Any] = {"content": _repair_utf8_mojibake("".join(content_chunks).strip())} # 调用这行代码对应的处理能力，推进当前业务流程。
    reasoning_text = _repair_utf8_mojibake("".join(reasoning_chunks).strip()) # 设置 reasoning_text，保存后续处理需要使用的值。
    if reasoning_text:  # 判断 reasoning_text，决定是否进入这个处理分支。
        message["reasoning_content"] = reasoning_text # 执行当前语句，完成该位置对应的数据处理或流程控制。

    payload: dict[str, Any] = {"choices": [{"message": message}]} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload.update(meta) # 调用这行代码对应的处理能力，推进当前业务流程。
    payload["_stream_done"] = done_seen # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return payload  # 返回当前函数的处理结果或页面要渲染的结构。


def _call_longcat_chat(payload: dict[str, Any], *, prefer_stream: bool = False) -> dict[str, Any]:  # 定义 _call_longcat_chat 函数，把这段可复用处理逻辑集中封装。
    base = LONGCAT_BASE_URL.rstrip("/") # 设置 base，保存后续处理需要使用的值。
    candidates = [ # 设置 candidates，保存后续处理需要使用的值。
        f"{base}/openai/v1/chat/completions", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        f"{base}/openai/native/chat/completions", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        f"{base}/v1/chat/completions", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ]
    headers = { # 设置 headers，保存后续处理需要使用的值。
        "Authorization": f"Bearer {LONGCAT_API_KEY}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Content-Type": "application/json", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    use_stream = _should_stream_longcat(payload, prefer_stream=prefer_stream) # 设置 use_stream，保存后续处理需要使用的值。
    request_payload = dict(payload) # 设置 request_payload，保存后续处理需要使用的值。
    if use_stream:  # 判断 use_stream，决定是否进入这个处理分支。
        headers["Accept"] = "text/event-stream" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        request_payload["stream"] = True # 执行当前语句，完成该位置对应的数据处理或流程控制。

    last_error: Exception | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for url in candidates:  # 遍历数据集合，逐项执行同一套处理逻辑。
        for attempt in range(1, LONGCAT_MAX_RETRIES + 1):  # 遍历数据集合，逐项执行同一套处理逻辑。
            response: requests.Response | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
            try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                response = requests.post( # 设置 response，保存后续处理需要使用的值。
                    url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    headers=headers, # 设置 headers，保存后续处理需要使用的值。
                    json=request_payload, # 设置 json，保存后续处理需要使用的值。
                    timeout=(LONGCAT_CONNECT_TIMEOUT_SECONDS, LONGCAT_READ_TIMEOUT_SECONDS), # 设置 timeout，保存后续处理需要使用的值。
                    stream=use_stream, # 设置 stream，保存后续处理需要使用的值。
                )
                if response.status_code in {404, 405}:  # 判断 response.status_code in {404, 405}，决定是否进入这个处理分支。
                    logger.warning("longcat endpoint not supported url=%s status=%s", url, response.status_code)  # 记录运行日志，用于观察流程状态和排查问题。
                    break # 执行当前语句，完成该位置对应的数据处理或流程控制。
                if response.status_code == 429 and attempt < LONGCAT_MAX_RETRIES:  # 判断 response.status_code == 429 and attempt < LONGCAT_MAX_RETRIES，决定是否进入这个处理分支。
                    delay = _longcat_retry_delay_seconds( # 设置 delay，保存后续处理需要使用的值。
                        attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        retry_after=response.headers.get("Retry-After"), # 设置 retry_after，保存后续处理需要使用的值。
                    )
                    logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                        "longcat rate limited url=%s attempt=%s/%s delay=%.1fs", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        LONGCAT_MAX_RETRIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        delay, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    )
                    time.sleep(delay) # 调用这行代码对应的处理能力，推进当前业务流程。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                response.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。
                content_type = str(response.headers.get("Content-Type") or "").lower() # 设置 content_type，保存后续处理需要使用的值。
                if use_stream and "text/event-stream" in content_type:  # 判断 use_stream and "text/event-stream" in content_type，决定是否进入这个处理分支。
                    data = _read_longcat_stream_payload(response) # 设置 data，保存后续处理需要使用的值。
                    if not bool(data.get("_stream_done")):  # 判断 not bool(data.get("_stream_done"))，决定是否进入这个处理分支。
                        raise RuntimeError("longcat stream incomplete")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
                else:  # 处理上一个条件不成立时的备用逻辑。
                    data = response.json() # 设置 data，保存后续处理需要使用的值。
                return data if isinstance(data, dict) else {}  # 返回当前函数的处理结果或页面要渲染的结构。
            except (requests.exceptions.ConnectTimeout, requests.exceptions.ReadTimeout, requests.exceptions.ConnectionError) as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                last_error = exc # 设置 last_error，保存后续处理需要使用的值。
                if attempt < LONGCAT_MAX_RETRIES:  # 判断 attempt < LONGCAT_MAX_RETRIES，决定是否进入这个处理分支。
                    delay = _longcat_retry_delay_seconds(attempt) # 设置 delay，保存后续处理需要使用的值。
                    logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                        "longcat transient failure url=%s attempt=%s/%s delay=%.1fs error=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        LONGCAT_MAX_RETRIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        delay, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        exc, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    )
                    time.sleep(delay) # 调用这行代码对应的处理能力，推进当前业务流程。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                logger.warning("longcat endpoint call failed url=%s error=%s", url, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            except requests.exceptions.HTTPError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                last_error = exc # 设置 last_error，保存后续处理需要使用的值。
                status_code = exc.response.status_code if exc.response is not None else None # 设置 status_code，保存后续处理需要使用的值。
                if status_code in {404, 405}:  # 判断 status_code in {404, 405}，决定是否进入这个处理分支。
                    logger.warning("longcat endpoint not supported url=%s status=%s", url, status_code)  # 记录运行日志，用于观察流程状态和排查问题。
                    break # 执行当前语句，完成该位置对应的数据处理或流程控制。
                if status_code == 429 and attempt < LONGCAT_MAX_RETRIES:  # 判断 status_code == 429 and attempt < LONGCAT_MAX_RETRIES，决定是否进入这个处理分支。
                    retry_after = exc.response.headers.get("Retry-After") if exc.response is not None else None # 设置 retry_after，保存后续处理需要使用的值。
                    delay = _longcat_retry_delay_seconds(attempt, retry_after=retry_after) # 设置 delay，保存后续处理需要使用的值。
                    logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                        "longcat rate limited url=%s attempt=%s/%s delay=%.1fs", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        LONGCAT_MAX_RETRIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        delay, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    )
                    time.sleep(delay) # 调用这行代码对应的处理能力，推进当前业务流程。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                logger.warning("longcat endpoint call failed url=%s status=%s error=%s", url, status_code, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                last_error = exc # 设置 last_error，保存后续处理需要使用的值。
                logger.warning("longcat endpoint call failed url=%s error=%s", url, exc)  # 记录运行日志，用于观察流程状态和排查问题。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
            finally:  # 无论成功还是失败都执行这里的收尾逻辑。
                if response is not None:  # 判断 response is not None，决定是否进入这个处理分支。
                    response.close() # 调用这行代码对应的处理能力，推进当前业务流程。

    if last_error is not None:  # 判断 last_error is not None，决定是否进入这个处理分支。
        raise last_error  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    raise RuntimeError("longcat endpoint is unavailable")  # 主动抛出异常，中止当前流程并把错误交给上层处理。


def _build_reason_maps_with_longcat(  # 定义 _build_reason_maps_with_longcat 函数，把这段可复用处理逻辑集中封装。
    *,
    headlines: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stock_rows: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector_rows: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[dict[str, str], dict[str, str]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not LONGCAT_REASON_ENABLED:  # 判断 not LONGCAT_REASON_ENABLED，决定是否进入这个处理分支。
        return {}, {}  # 返回当前函数的处理结果或页面要渲染的结构。
    if not LONGCAT_API_KEY:  # 判断 not LONGCAT_API_KEY，决定是否进入这个处理分支。
        return {}, {}  # 返回当前函数的处理结果或页面要渲染的结构。
    if not stock_rows and not sector_rows:  # 判断 not stock_rows and not sector_rows，决定是否进入这个处理分支。
        return {}, {}  # 返回当前函数的处理结果或页面要渲染的结构。

    stocks_payload = [ # 设置 stocks_payload，保存后续处理需要使用的值。
        {
            "ticker": str(item.get("ticker") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            "name": str(item.get("name") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            "sector": str(item.get("sector") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            "change_pct": round(_safe_float(item.get("change_pct")), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
        }
        for item in stock_rows[:LONGCAT_MAX_STOCKS]  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]
    sectors_payload = [ # 设置 sectors_payload，保存后续处理需要使用的值。
        {
            "sector": str(item.get("sector") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            "change_pct": round(_safe_float(item.get("change_pct")), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
            "leader_name": str(item.get("leader_name") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            "leader_ticker": str(item.get("leader_ticker") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        }
        for item in sector_rows[:LONGCAT_MAX_SECTORS]  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]
    valid_stock_tickers = { # 设置 valid_stock_tickers，保存后续处理需要使用的值。
        str(item.get("ticker") or "").strip().upper() # 调用这行代码对应的处理能力，推进当前业务流程。
        for item in stocks_payload  # 遍历数据集合，逐项执行同一套处理逻辑。
        if str(item.get("ticker") or "").strip()  # 判断 str(item.get("ticker") or "").strip()，决定是否进入这个处理分支。
    }
    valid_sectors = { # 设置 valid_sectors，保存后续处理需要使用的值。
        str(item.get("sector") or "").strip() # 调用这行代码对应的处理能力，推进当前业务流程。
        for item in sectors_payload  # 遍历数据集合，逐项执行同一套处理逻辑。
        if str(item.get("sector") or "").strip()  # 判断 str(item.get("sector") or "").strip()，决定是否进入这个处理分支。
    }
    headline_texts = [str(item or "").strip() for item in headlines[:LONGCAT_MAX_HEADLINES] if str(item or "").strip()] # 设置 headline_texts，保存后续处理需要使用的值。
    headlines_payload = [{"id": idx + 1, "title": text} for idx, text in enumerate(headline_texts)] # 设置 headlines_payload，保存后续处理需要使用的值。
    max_headline_id = len(headlines_payload) # 设置 max_headline_id，保存后续处理需要使用的值。

    system_prompt = ( # 设置 system_prompt，保存后续处理需要使用的值。
        "你是美股催化快讯研究员。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "请优先通过网络搜索近24小时公开财经信息，为每个输入标的给出最新、可核验的涨跌催化。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "输出要短，不要长篇解释。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "必须给出信息时间和催化原因；禁止编造。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    user_payload = { # 设置 user_payload，保存后续处理需要使用的值。
        "task": "为每个输入标的给出最新催化，重点回答类似“OMC为什么大涨6.70%”的问题", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "rules": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "必须输出 JSON 对象，禁止输出 markdown。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "ticker 与 sector 字段必须逐字复用输入值。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "stock_reasons 必须覆盖 input.required_stock_tickers 中全部 ticker，且不得新增任何 ticker。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "sector_reasons 必须覆盖 input.required_sectors 中全部 sector，且不得新增任何 sector。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "每条 reason 控制在 20-60 字，直接回答“为何涨/跌”。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "每条必须返回 catalyst（催化原因）、info_time（信息时间）、source（来源）。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "信息时间优先给到具体时分和时区，如 2026-02-19 08:30 ET；若只能拿到日期也要返回日期。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "若无24小时内直接证据，reason 中必须写“当前输入快讯未出现直接证据”，并把 catalyst 写为“未检索到24小时内直接催化”。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "禁止输出空泛话术，如仅“市场情绪”“资金流入”。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "若有输入 headlines 证据，可返回 evidence_headline_ids（1-based）。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ],
        "output_schema": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "stock_reasons": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {
                    "ticker": "OMC", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "reason": "因某催化预期改善而上涨", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "catalyst": "具体催化事件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "info_time": "2026-02-19 08:30 ET", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "source": "Reuters", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "confidence": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "evidence_headline_ids": [1] # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            ],
            "sector_reasons": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {
                    "sector": "半导体", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "reason": "受某行业催化影响走强", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "catalyst": "具体行业催化", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "info_time": "2026-02-19 09:10 ET", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "source": "Bloomberg", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "confidence": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "evidence_headline_ids": [2] # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            ],
        },
        "input": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "headlines": headlines_payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "stocks": stocks_payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "sectors": sectors_payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "required_stock_tickers": sorted(valid_stock_tickers), # 调用这行代码对应的处理能力，推进当前业务流程。
            "required_sectors": sorted(valid_sectors), # 调用这行代码对应的处理能力，推进当前业务流程。
        },
    }

    req_payload = { # 设置 req_payload，保存后续处理需要使用的值。
        "model": LONGCAT_MODEL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "temperature": 0.05, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "max_tokens": LONGCAT_MAX_TOKENS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "messages": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {"role": "system", "content": system_prompt}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)}, # 调用这行代码对应的处理能力，推进当前业务流程。
        ],
    }

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = _call_longcat_chat(req_payload) # 设置 payload，保存后续处理需要使用的值。
        message = payload.get("choices", [{}])[0].get("message", {}) # 设置 message，保存后续处理需要使用的值。
        content = str(message.get("content", "") or "") # 设置 content，保存后续处理需要使用的值。
        if not content.strip():  # 判断 not content.strip()，决定是否进入这个处理分支。
            reasoning_content = str(message.get("reasoning_content", "") or "") # 设置 reasoning_content，保存后续处理需要使用的值。
            if '"stock_reasons"' in reasoning_content or '"sector_reasons"' in reasoning_content:  # 判断 '"stock_reasons"' in reasoning_content or '"sector_reasons"' in reasoning_content，决定是否进入这个处理分支。
                content = reasoning_content # 设置 content，保存后续处理需要使用的值。
        parsed = _extract_json_payload(content) # 设置 parsed，保存后续处理需要使用的值。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("longcat reason generation failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return {}, {}  # 返回当前函数的处理结果或页面要渲染的结构。

    stock_reason_map: dict[str, str] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector_reason_map: dict[str, str] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。

    for row in parsed.get("stock_reasons", []) if isinstance(parsed.get("stock_reasons"), list) else []:  # 遍历数据集合，逐项执行同一套处理逻辑。
        ticker = _extract_ticker(row.get("ticker")) # 设置 ticker，保存后续处理需要使用的值。
        reason = _extract_reason_from_longcat_row(row, max_headline_id=max_headline_id) # 设置 reason，保存后续处理需要使用的值。
        if ticker and ticker in valid_stock_tickers and reason:  # 判断 ticker and ticker in valid_stock_tickers and reason，决定是否进入这个处理分支。
            stock_reason_map[ticker] = reason # 执行当前语句，完成该位置对应的数据处理或流程控制。

    for row in parsed.get("sector_reasons", []) if isinstance(parsed.get("sector_reasons"), list) else []:  # 遍历数据集合，逐项执行同一套处理逻辑。
        sector = str(row.get("sector") or "").strip() # 设置 sector，保存后续处理需要使用的值。
        reason = _extract_reason_from_longcat_row(row, max_headline_id=max_headline_id) # 设置 reason，保存后续处理需要使用的值。
        if sector and sector in valid_sectors and reason:  # 判断 sector and sector in valid_sectors and reason，决定是否进入这个处理分支。
            sector_reason_map[sector] = reason # 执行当前语句，完成该位置对应的数据处理或流程控制。

    if not stock_reason_map and content:  # 判断 not stock_reason_map and content，决定是否进入这个处理分支。
        for match in re.finditer(  # 遍历数据集合，逐项执行同一套处理逻辑。
            r'\{[^{}]*"ticker"\s*:\s*"([^"]+)"[^{}]*"reason"\s*:\s*"([^"]*)"', # 执行当前语句，完成该位置对应的数据处理或流程控制。
            content, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            flags=re.IGNORECASE | re.DOTALL, # 设置 flags，保存后续处理需要使用的值。
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ticker = _extract_ticker(match.group(1)) # 设置 ticker，保存后续处理需要使用的值。
            reason = _normalize_reason_text(match.group(2)) # 设置 reason，保存后续处理需要使用的值。
            if ticker and ticker in valid_stock_tickers and reason and not _looks_generic_reason(reason):  # 判断 ticker and ticker in valid_stock_tickers and reason and not _looks_generic_reason(reason)，决定是否进入这个处理分支。
                stock_reason_map[ticker] = reason # 执行当前语句，完成该位置对应的数据处理或流程控制。

    if not sector_reason_map and content:  # 判断 not sector_reason_map and content，决定是否进入这个处理分支。
        for match in re.finditer(  # 遍历数据集合，逐项执行同一套处理逻辑。
            r'\{[^{}]*"sector"\s*:\s*"([^"]+)"[^{}]*"reason"\s*:\s*"([^"]*)"', # 执行当前语句，完成该位置对应的数据处理或流程控制。
            content, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            flags=re.IGNORECASE | re.DOTALL, # 设置 flags，保存后续处理需要使用的值。
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            sector = str(match.group(1) or "").strip() # 设置 sector，保存后续处理需要使用的值。
            reason = _normalize_reason_text(match.group(2)) # 设置 reason，保存后续处理需要使用的值。
            if sector and sector in valid_sectors and reason and not _looks_generic_reason(reason):  # 判断 sector and sector in valid_sectors and reason and not _looks_generic_reason(reason)，决定是否进入这个处理分支。
                sector_reason_map[sector] = reason # 执行当前语句，完成该位置对应的数据处理或流程控制。

    missing_stock_tickers = sorted(valid_stock_tickers - set(stock_reason_map.keys())) # 设置 missing_stock_tickers，保存后续处理需要使用的值。
    missing_sector_names = sorted(valid_sectors - set(sector_reason_map.keys())) # 设置 missing_sector_names，保存后续处理需要使用的值。
    if missing_stock_tickers or missing_sector_names:  # 判断 missing_stock_tickers or missing_sector_names，决定是否进入这个处理分支。
        retry_stocks = [item for item in stocks_payload if str(item.get("ticker") or "").strip().upper() in missing_stock_tickers] # 设置 retry_stocks，保存后续处理需要使用的值。
        retry_sectors = [item for item in sectors_payload if str(item.get("sector") or "").strip() in missing_sector_names] # 设置 retry_sectors，保存后续处理需要使用的值。
        retry_user_payload = { # 设置 retry_user_payload，保存后续处理需要使用的值。
            "task": "补齐缺失的涨跌原因，只能返回缺失标的", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "rules": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "必须输出 JSON 对象，禁止输出 markdown。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "stock_reasons 只能包含 input.required_stock_tickers，必须全部覆盖且不得新增。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "sector_reasons 只能包含 input.required_sectors，必须全部覆盖且不得新增。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "每条必须返回 reason、catalyst、info_time、source。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason 控制在 20-60 字。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "证据不足时必须明确写“当前输入快讯未出现直接证据”，并写明未检索到24小时内直接催化。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ],
            "output_schema": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "stock_reasons": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    {
                        "ticker": "OMC", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "reason": "因某催化预期改善而上涨", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "catalyst": "具体催化事件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "info_time": "2026-02-19 08:30 ET", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "source": "Reuters", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "confidence": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "evidence_headline_ids": [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    }
                ],
                "sector_reasons": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    {
                        "sector": "半导体", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "reason": "受某行业催化影响走强", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "catalyst": "具体行业催化", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "info_time": "2026-02-19 09:10 ET", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "source": "Bloomberg", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "confidence": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "evidence_headline_ids": [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    }
                ],
            },
            "input": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "headlines": headlines_payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "stocks": retry_stocks, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "sectors": retry_sectors, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "required_stock_tickers": missing_stock_tickers, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "required_sectors": missing_sector_names, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
        }
        retry_req_payload = { # 设置 retry_req_payload，保存后续处理需要使用的值。
            "model": LONGCAT_MODEL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "temperature": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "max_tokens": LONGCAT_MAX_TOKENS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "messages": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {"role": "system", "content": system_prompt}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {"role": "user", "content": json.dumps(retry_user_payload, ensure_ascii=False)}, # 调用这行代码对应的处理能力，推进当前业务流程。
            ],
        }

        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            retry_payload = _call_longcat_chat(retry_req_payload) # 设置 retry_payload，保存后续处理需要使用的值。
            retry_message = retry_payload.get("choices", [{}])[0].get("message", {}) # 设置 retry_message，保存后续处理需要使用的值。
            retry_content = str(retry_message.get("content", "") or "") # 设置 retry_content，保存后续处理需要使用的值。
            if not retry_content.strip():  # 判断 not retry_content.strip()，决定是否进入这个处理分支。
                retry_reasoning = str(retry_message.get("reasoning_content", "") or "") # 设置 retry_reasoning，保存后续处理需要使用的值。
                if '"stock_reasons"' in retry_reasoning or '"sector_reasons"' in retry_reasoning:  # 判断 '"stock_reasons"' in retry_reasoning or '"sector_reasons"' in retry_reasoning，决定是否进入这个处理分支。
                    retry_content = retry_reasoning # 设置 retry_content，保存后续处理需要使用的值。
            retry_parsed = _extract_json_payload(retry_content) # 设置 retry_parsed，保存后续处理需要使用的值。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("longcat retry reason generation failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。
            retry_parsed = {} # 设置 retry_parsed，保存后续处理需要使用的值。
            retry_content = "" # 设置 retry_content，保存后续处理需要使用的值。

        for row in (  # 遍历数据集合，逐项执行同一套处理逻辑。
            retry_parsed.get("stock_reasons", []) # 调用这行代码对应的处理能力，推进当前业务流程。
            if isinstance(retry_parsed.get("stock_reasons"), list)  # 判断 isinstance(retry_parsed.get("stock_reasons"), list)，决定是否进入这个处理分支。
            else []  # 处理上一个条件不成立时的备用逻辑。
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ticker = _extract_ticker(row.get("ticker")) # 设置 ticker，保存后续处理需要使用的值。
            reason = _extract_reason_from_longcat_row(row, max_headline_id=max_headline_id) # 设置 reason，保存后续处理需要使用的值。
            if ticker and ticker in missing_stock_tickers and reason:  # 判断 ticker and ticker in missing_stock_tickers and reason，决定是否进入这个处理分支。
                stock_reason_map[ticker] = reason # 执行当前语句，完成该位置对应的数据处理或流程控制。

        for row in (  # 遍历数据集合，逐项执行同一套处理逻辑。
            retry_parsed.get("sector_reasons", []) # 调用这行代码对应的处理能力，推进当前业务流程。
            if isinstance(retry_parsed.get("sector_reasons"), list)  # 判断 isinstance(retry_parsed.get("sector_reasons"), list)，决定是否进入这个处理分支。
            else []  # 处理上一个条件不成立时的备用逻辑。
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            sector = str(row.get("sector") or "").strip() # 设置 sector，保存后续处理需要使用的值。
            reason = _extract_reason_from_longcat_row(row, max_headline_id=max_headline_id) # 设置 reason，保存后续处理需要使用的值。
            if sector and sector in missing_sector_names and reason:  # 判断 sector and sector in missing_sector_names and reason，决定是否进入这个处理分支。
                sector_reason_map[sector] = reason # 执行当前语句，完成该位置对应的数据处理或流程控制。

        if retry_content and (missing_stock_tickers or missing_sector_names):  # 判断 retry_content and (missing_stock_tickers or missing_sector_names)，决定是否进入这个处理分支。
            for match in re.finditer(  # 遍历数据集合，逐项执行同一套处理逻辑。
                r'\{[^{}]*"ticker"\s*:\s*"([^"]+)"[^{}]*"reason"\s*:\s*"([^"]*)"', # 执行当前语句，完成该位置对应的数据处理或流程控制。
                retry_content, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                flags=re.IGNORECASE | re.DOTALL, # 设置 flags，保存后续处理需要使用的值。
            ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
                ticker = _extract_ticker(match.group(1)) # 设置 ticker，保存后续处理需要使用的值。
                reason = _normalize_reason_text(match.group(2)) # 设置 reason，保存后续处理需要使用的值。
                if ticker and ticker in missing_stock_tickers and reason and not _looks_generic_reason(reason):  # 判断 ticker and ticker in missing_stock_tickers and reason and not _looks_generic_reason(reason)，决定是否进入这个处理分支。
                    stock_reason_map[ticker] = reason # 执行当前语句，完成该位置对应的数据处理或流程控制。

            for match in re.finditer(  # 遍历数据集合，逐项执行同一套处理逻辑。
                r'\{[^{}]*"sector"\s*:\s*"([^"]+)"[^{}]*"reason"\s*:\s*"([^"]*)"', # 执行当前语句，完成该位置对应的数据处理或流程控制。
                retry_content, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                flags=re.IGNORECASE | re.DOTALL, # 设置 flags，保存后续处理需要使用的值。
            ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
                sector = str(match.group(1) or "").strip() # 设置 sector，保存后续处理需要使用的值。
                reason = _normalize_reason_text(match.group(2)) # 设置 reason，保存后续处理需要使用的值。
                if sector and sector in missing_sector_names and reason and not _looks_generic_reason(reason):  # 判断 sector and sector in missing_sector_names and reason and not _looks_generic_reason(reason)，决定是否进入这个处理分支。
                    sector_reason_map[sector] = reason # 执行当前语句，完成该位置对应的数据处理或流程控制。

    return stock_reason_map, sector_reason_map  # 返回当前函数的处理结果或页面要渲染的结构。


def _fetch_us_sector_and_stock_movers(headlines: list[str]) -> dict[str, list[dict[str, Any]]]:  # 定义 _fetch_us_sector_and_stock_movers 函数，把这段可复用处理逻辑集中封装。
    frames: list[pd.DataFrame] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for source_sector, display_sector in US_FAMOUS_SECTOR_SPECS:  # 遍历数据集合，逐项执行同一套处理逻辑。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            df = _ak_call( # 设置 df，保存后续处理需要使用的值。
                lambda: ak.stock_us_famous_spot_em(symbol=source_sector), # 调用这行代码对应的处理能力，推进当前业务流程。
                tag=f"us_famous_{source_sector}", # 设置 tag，保存后续处理需要使用的值。
            )
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("fetch us famous sector failed sector=%s error=%s", source_sector, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if df is None or df.empty:  # 判断 df is None or df.empty，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

        work = df.copy() # 设置 work，保存后续处理需要使用的值。
        work["板块"] = display_sector # 执行当前语句，完成该位置对应的数据处理或流程控制。
        work["ticker"] = work["代码"].map(_extract_ticker) # 调用这行代码对应的处理能力，推进当前业务流程。
        for col in ("最新价", "涨跌幅", "涨跌额", "成交额", "成交量", "总市值"):  # 遍历数据集合，逐项执行同一套处理逻辑。
            if col in work.columns:  # 判断 col in work.columns，决定是否进入这个处理分支。
                work[col] = pd.to_numeric(work[col], errors="coerce") # 调用这行代码对应的处理能力，推进当前业务流程。

        work["名称"] = work["名称"].astype(str).str.strip() # 调用这行代码对应的处理能力，推进当前业务流程。
        work = work.dropna(subset=["涨跌幅"]) # 设置 work，保存后续处理需要使用的值。
        work = work[ # 设置 work，保存后续处理需要使用的值。
            (work["名称"] != "") # 执行当前语句，完成该位置对应的数据处理或流程控制。
            & (work["ticker"] != "") # 执行当前语句，完成该位置对应的数据处理或流程控制。
            & work["涨跌幅"].between(-US_STOCK_MAX_ABS_PCT, US_STOCK_MAX_ABS_PCT) # 调用这行代码对应的处理能力，推进当前业务流程。
        ]
        if work.empty:  # 判断 work.empty，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        frames.append(work) # 调用这行代码对应的处理能力，推进当前业务流程。

    if not frames:  # 判断 not frames，决定是否进入这个处理分支。
        return {  # 返回当前函数的处理结果或页面要渲染的结构。
            "us_sector_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_sector_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_stock_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_stock_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_theme_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_theme_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }

    all_stocks = pd.concat(frames, ignore_index=True) # 设置 all_stocks，保存后续处理需要使用的值。
    if "成交额" not in all_stocks.columns:  # 判断 "成交额" not in all_stocks.columns，决定是否进入这个处理分支。
        all_stocks["成交额"] = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。

    winners_df = ( # 设置 winners_df，保存后续处理需要使用的值。
        all_stocks[all_stocks["涨跌幅"] > 0] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        .sort_values(by=["涨跌幅", "成交额"], ascending=[False, False]) # 调用这行代码对应的处理能力，推进当前业务流程。
        .head(US_STOCK_TOP_N) # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    losers_df = ( # 设置 losers_df，保存后续处理需要使用的值。
        all_stocks[all_stocks["涨跌幅"] < 0] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        .sort_values(by=["涨跌幅", "成交额"], ascending=[True, False]) # 调用这行代码对应的处理能力，推进当前业务流程。
        .head(US_STOCK_TOP_N) # 调用这行代码对应的处理能力，推进当前业务流程。
    )

    def _stock_row_to_payload(row: pd.Series) -> dict[str, Any]:  # 定义 _stock_row_to_payload 函数，把这段可复用处理逻辑集中封装。
        name = str(row.get("名称") or "") # 设置 name，保存后续处理需要使用的值。
        ticker = str(row.get("ticker") or "") # 设置 ticker，保存后续处理需要使用的值。
        sector = str(row.get("板块") or "") # 设置 sector，保存后续处理需要使用的值。
        return {  # 返回当前函数的处理结果或页面要渲染的结构。
            "name": name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "ticker": ticker, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "sector": sector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "price": round(_safe_float(row.get("最新价")), 4), # 调用这行代码对应的处理能力，推进当前业务流程。
            "change_pct": round(_safe_float(row.get("涨跌幅")), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
            "reason": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "themes": _match_themes_for_stock( # 调用这行代码对应的处理能力，推进当前业务流程。
                name=name, # 设置 name，保存后续处理需要使用的值。
                ticker=ticker, # 设置 ticker，保存后续处理需要使用的值。
                sector=sector, # 设置 sector，保存后续处理需要使用的值。
                reason="", # 设置 reason，保存后续处理需要使用的值。
            ),
        }

    stock_winners = [_stock_row_to_payload(row) for _, row in winners_df.iterrows()] # 设置 stock_winners，保存后续处理需要使用的值。
    stock_losers = [_stock_row_to_payload(row) for _, row in losers_df.iterrows()] # 设置 stock_losers，保存后续处理需要使用的值。
    stock_reason_map = _build_reason_map_from_headlines(headlines, stock_winners + stock_losers) # 设置 stock_reason_map，保存后续处理需要使用的值。

    for stock in stock_winners + stock_losers:  # 遍历数据集合，逐项执行同一套处理逻辑。
        ticker = str(stock.get("ticker") or "") # 设置 ticker，保存后续处理需要使用的值。
        if ticker in stock_reason_map:  # 判断 ticker in stock_reason_map，决定是否进入这个处理分支。
            stock["reason"] = stock_reason_map[ticker] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        else:  # 处理上一个条件不成立时的备用逻辑。
            stock["reason"] = _fallback_stock_reason( # 调用这行代码对应的处理能力，推进当前业务流程。
                name=str(stock.get("name") or ticker), # 设置 name，保存后续处理需要使用的值。
                change_pct=_safe_float(stock.get("change_pct")), # 设置 change_pct，保存后续处理需要使用的值。
            )
        stock["themes"] = _match_themes_for_stock( # 调用这行代码对应的处理能力，推进当前业务流程。
            name=str(stock.get("name") or ""), # 设置 name，保存后续处理需要使用的值。
            ticker=ticker, # 设置 ticker，保存后续处理需要使用的值。
            sector=str(stock.get("sector") or ""), # 设置 sector，保存后续处理需要使用的值。
            reason=str(stock.get("reason") or ""), # 设置 reason，保存后续处理需要使用的值。
        )

    sector_stats: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stock_reason_lookup = {str(item["ticker"]): str(item["reason"]) for item in stock_winners + stock_losers} # 设置 stock_reason_lookup，保存后续处理需要使用的值。
    for sector, group in all_stocks.groupby("板块"):  # 遍历数据集合，逐项执行同一套处理逻辑。
        mean_pct = _safe_float(group["涨跌幅"].mean()) # 设置 mean_pct，保存后续处理需要使用的值。
        if group.empty:  # 判断 group.empty，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        leader = group.loc[group["涨跌幅"].idxmax()] # 设置 leader，保存后续处理需要使用的值。
        laggard = group.loc[group["涨跌幅"].idxmin()] # 设置 laggard，保存后续处理需要使用的值。
        driver = leader if mean_pct >= 0 else laggard # 设置 driver，保存后续处理需要使用的值。
        driver_ticker = str(driver.get("ticker") or "") # 设置 driver_ticker，保存后续处理需要使用的值。
        driver_name = str(driver.get("名称") or driver_ticker) # 设置 driver_name，保存后续处理需要使用的值。
        driver_change = round(_safe_float(driver.get("涨跌幅")), 2) # 设置 driver_change，保存后续处理需要使用的值。
        driver_reason = stock_reason_lookup.get(driver_ticker) or _fallback_stock_reason( # 设置 driver_reason，保存后续处理需要使用的值。
            name=driver_name, # 设置 name，保存后续处理需要使用的值。
            change_pct=driver_change, # 设置 change_pct，保存后续处理需要使用的值。
        )
        sector_stats.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "sector": str(sector), # 调用这行代码对应的处理能力，推进当前业务流程。
                "change_pct": round(mean_pct, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                "sample_size": int(len(group)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "leader_name": driver_name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_ticker": driver_ticker, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_change_pct": driver_change, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason": _trim_text( # 调用这行代码对应的处理能力，推进当前业务流程。
                    f"龙头{driver_name}({driver_ticker}) {driver_change:+.2f}%：{driver_reason}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                ),
            }
        )

    sector_winners = sorted( # 设置 sector_winners，保存后续处理需要使用的值。
        (item for item in sector_stats if item["change_pct"] > 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        key=lambda item: item["change_pct"], # 设置 key，保存后续处理需要使用的值。
        reverse=True, # 设置 reverse，保存后续处理需要使用的值。
    )[:US_SECTOR_TOP_N] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector_losers = sorted( # 设置 sector_losers，保存后续处理需要使用的值。
        (item for item in sector_stats if item["change_pct"] < 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        key=lambda item: item["change_pct"], # 设置 key，保存后续处理需要使用的值。
    )[:US_SECTOR_TOP_N] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    theme_buckets: dict[str, list[dict[str, Any]]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for _, row in all_stocks.iterrows():  # 遍历数据集合，逐项执行同一套处理逻辑。
        name = str(row.get("名称") or "") # 设置 name，保存后续处理需要使用的值。
        ticker = str(row.get("ticker") or "") # 设置 ticker，保存后续处理需要使用的值。
        sector = str(row.get("板块") or "") # 设置 sector，保存后续处理需要使用的值。
        change_pct = round(_safe_float(row.get("涨跌幅")), 2) # 设置 change_pct，保存后续处理需要使用的值。
        reason = stock_reason_map.get(ticker, "") # 设置 reason，保存后续处理需要使用的值。
        themes = _match_themes_for_stock( # 设置 themes，保存后续处理需要使用的值。
            name=name, # 设置 name，保存后续处理需要使用的值。
            ticker=ticker, # 设置 ticker，保存后续处理需要使用的值。
            sector=sector, # 设置 sector，保存后续处理需要使用的值。
            reason=reason, # 设置 reason，保存后续处理需要使用的值。
        )
        if not themes:  # 判断 not themes，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        entry = { # 设置 entry，保存后续处理需要使用的值。
            "name": name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "ticker": ticker, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "sector": sector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "change_pct": change_pct, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "reason": reason, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
        for theme in themes:  # 遍历数据集合，逐项执行同一套处理逻辑。
            theme_buckets.setdefault(theme, []).append(entry) # 调用这行代码对应的处理能力，推进当前业务流程。

    theme_stats: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for theme, entries in theme_buckets.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
        if not entries:  # 判断 not entries，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        avg_change = round(sum(item["change_pct"] for item in entries) / len(entries), 2) # 设置 avg_change，保存后续处理需要使用的值。
        leader = max(entries, key=lambda item: item["change_pct"]) if avg_change >= 0 else min( # 设置 leader，保存后续处理需要使用的值。
            entries, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            key=lambda item: item["change_pct"], # 设置 key，保存后续处理需要使用的值。
        )
        leader_reason = str(leader.get("reason") or "").strip() or _fallback_stock_reason( # 设置 leader_reason，保存后续处理需要使用的值。
            name=str(leader.get("name") or leader.get("ticker") or ""), # 设置 name，保存后续处理需要使用的值。
            change_pct=_safe_float(leader.get("change_pct")), # 设置 change_pct，保存后续处理需要使用的值。
        )
        theme_stats.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "theme": theme, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "change_pct": avg_change, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "stock_count": len(entries), # 调用这行代码对应的处理能力，推进当前业务流程。
                "leader_name": str(leader.get("name") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "leader_ticker": str(leader.get("ticker") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "leader_change_pct": round(_safe_float(leader.get("change_pct")), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason": _trim_text(leader_reason), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )

    theme_winners = sorted( # 设置 theme_winners，保存后续处理需要使用的值。
        (item for item in theme_stats if item["change_pct"] > 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        key=lambda item: item["change_pct"], # 设置 key，保存后续处理需要使用的值。
        reverse=True, # 设置 reverse，保存后续处理需要使用的值。
    )[:US_THEME_TOP_N] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_losers = sorted( # 设置 theme_losers，保存后续处理需要使用的值。
        (item for item in theme_stats if item["change_pct"] < 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        key=lambda item: item["change_pct"], # 设置 key，保存后续处理需要使用的值。
    )[:US_THEME_TOP_N] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "us_sector_winners": sector_winners, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_losers": sector_losers, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_stock_winners": stock_winners, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_stock_losers": stock_losers, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_theme_winners": theme_winners, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_theme_losers": theme_losers, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _fetch_us_sector_and_stock_movers_with_source(  # 定义 _fetch_us_sector_and_stock_movers_with_source 函数，把这段可复用处理逻辑集中封装。
    headlines: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, list[dict[str, Any]]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return _fetch_us_sector_and_stock_movers_sina(headlines=headlines)  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("fetch us movers with sina failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return _empty_movers_payload()  # 返回当前函数的处理结果或页面要渲染的结构。


def _fetch_us_indices() -> list[dict[str, str]]:  # 定义 _fetch_us_indices 函数，把这段可复用处理逻辑集中封装。
    rows: list[dict[str, str]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for symbol, label in US_INDEX_SPECS:  # 遍历数据集合，逐项执行同一套处理逻辑。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            df = _ak_call(lambda: ak.index_us_stock_sina(symbol=symbol), tag=f"us_index_{symbol}") # 设置 df，保存后续处理需要使用的值。
            if df is None or len(df) < 2:  # 判断 df is None or len(df) < 2，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            latest = df.iloc[-1] # 设置 latest，保存后续处理需要使用的值。
            previous = df.iloc[-2] # 设置 previous，保存后续处理需要使用的值。
            close = _safe_float(latest.get("close")) # 设置 close，保存后续处理需要使用的值。
            prev_close = _safe_float(previous.get("close")) # 设置 prev_close，保存后续处理需要使用的值。
            if prev_close == 0:  # 判断 prev_close == 0，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            pct = (close / prev_close - 1.0) * 100 # 设置 pct，保存后续处理需要使用的值。
            rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                {
                    "name": label, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "value": f"{close:.2f}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "change": _fmt_signed(pct, 2, "%"), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "status": _status_from_num(pct), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "updated_at": str(latest.get("date") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                }
            )
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("fetch us index failed symbol=%s error=%s", symbol, exc)  # 记录运行日志，用于观察流程状态和排查问题。
    return rows  # 返回当前函数的处理结果或页面要渲染的结构。


def _fetch_rates() -> list[dict[str, str]]:  # 定义 _fetch_rates 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        df = _ak_call(ak.bond_zh_us_rate, tag="bond_zh_us_rate") # 设置 df，保存后续处理需要使用的值。
        if df is None or len(df) < 2:  # 判断 df is None or len(df) < 2，决定是否进入这个处理分支。
            return []  # 返回当前函数的处理结果或页面要渲染的结构。

        date_series = pd.to_datetime(df.get("日期"), errors="coerce") # 设置 date_series，保存后续处理需要使用的值。
        cn_series = pd.to_numeric(df.get("中国国债收益率10年"), errors="coerce") # 设置 cn_series，保存后续处理需要使用的值。
        us_series = pd.to_numeric(df.get("美国国债收益率10年"), errors="coerce") # 设置 us_series，保存后续处理需要使用的值。
        spread_series = cn_series - us_series # 设置 spread_series，保存后续处理需要使用的值。

        def _latest_two(  # 定义 _latest_two 函数，把这段可复用处理逻辑集中封装。
            series: pd.Series, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            *,
            min_abs: float | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ) -> tuple[float, float, str] | None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
            valid = series.dropna() # 设置 valid，保存后续处理需要使用的值。
            if min_abs is not None:  # 判断 min_abs is not None，决定是否进入这个处理分支。
                valid = valid[valid.abs() >= min_abs] # 设置 valid，保存后续处理需要使用的值。
            if len(valid) < 2:  # 判断 len(valid) < 2，决定是否进入这个处理分支。
                return None  # 返回当前函数的处理结果或页面要渲染的结构。
            latest_idx = valid.index[-1] # 设置 latest_idx，保存后续处理需要使用的值。
            prev_idx = valid.index[-2] # 设置 prev_idx，保存后续处理需要使用的值。
            updated_at = "" # 设置 updated_at，保存后续处理需要使用的值。
            if latest_idx in date_series.index:  # 判断 latest_idx in date_series.index，决定是否进入这个处理分支。
                stamp = date_series.loc[latest_idx] # 设置 stamp，保存后续处理需要使用的值。
                if not pd.isna(stamp):  # 判断 not pd.isna(stamp)，决定是否进入这个处理分支。
                    updated_at = str(stamp.date()) # 设置 updated_at，保存后续处理需要使用的值。
            return (  # 返回当前函数的处理结果或页面要渲染的结构。
                float(valid.loc[latest_idx]), # 调用这行代码对应的处理能力，推进当前业务流程。
                float(valid.loc[prev_idx]), # 调用这行代码对应的处理能力，推进当前业务流程。
                updated_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )

        cn_pair = _latest_two(cn_series, min_abs=0.01) # 设置 cn_pair，保存后续处理需要使用的值。
        us_pair = _latest_two(us_series, min_abs=0.01) # 设置 us_pair，保存后续处理需要使用的值。
        spread_pair = _latest_two(spread_series) # 设置 spread_pair，保存后续处理需要使用的值。
        if not cn_pair or not us_pair or not spread_pair:  # 判断 not cn_pair or not us_pair or not spread_pair，决定是否进入这个处理分支。
            return []  # 返回当前函数的处理结果或页面要渲染的结构。

        cn10, prev_cn10, cn_updated_at = cn_pair # 执行当前语句，完成该位置对应的数据处理或流程控制。
        us10, prev_us10, us_updated_at = us_pair # 执行当前语句，完成该位置对应的数据处理或流程控制。
        spread, prev_spread, spread_updated_at = spread_pair # 执行当前语句，完成该位置对应的数据处理或流程控制。

        def _mk_item(name: str, value: float, prev: float, updated_at: str) -> dict[str, str]:  # 定义 _mk_item 函数，把这段可复用处理逻辑集中封装。
            delta_bp = (value - prev) * 100 # 设置 delta_bp，保存后续处理需要使用的值。
            return {  # 返回当前函数的处理结果或页面要渲染的结构。
                "name": name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "value": f"{value:.2f}%", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "change": f"较昨{_fmt_signed(delta_bp, 1, 'bp')}", # 调用这行代码对应的处理能力，推进当前业务流程。
                "status": _status_from_num(delta_bp), # 调用这行代码对应的处理能力，推进当前业务流程。
                "updated_at": updated_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }

        return [  # 返回当前函数的处理结果或页面要渲染的结构。
            _mk_item("中国10Y", cn10, prev_cn10, cn_updated_at), # 调用这行代码对应的处理能力，推进当前业务流程。
            _mk_item("美国10Y", us10, prev_us10, us_updated_at), # 调用这行代码对应的处理能力，推进当前业务流程。
            _mk_item("中美10Y利差", spread, prev_spread, spread_updated_at), # 调用这行代码对应的处理能力，推进当前业务流程。
        ]
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("fetch rates failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。


def _fetch_fx() -> list[dict[str, str]]:  # 定义 _fetch_fx 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        df = _ak_call(ak.currency_boc_safe, tag="currency_boc_safe") # 设置 df，保存后续处理需要使用的值。
        if df is None or len(df) < 2:  # 判断 df is None or len(df) < 2，决定是否进入这个处理分支。
            return []  # 返回当前函数的处理结果或页面要渲染的结构。
        latest = df.iloc[-1] # 设置 latest，保存后续处理需要使用的值。
        previous = df.iloc[-2] # 设置 previous，保存后续处理需要使用的值。

        usd = _safe_float(latest.get("美元")) / 100 # 设置 usd，保存后续处理需要使用的值。
        prev_usd = _safe_float(previous.get("美元")) / 100 # 设置 prev_usd，保存后续处理需要使用的值。
        if prev_usd <= 0:  # 判断 prev_usd <= 0，决定是否进入这个处理分支。
            return []  # 返回当前函数的处理结果或页面要渲染的结构。

        delta = usd - prev_usd # 设置 delta，保存后续处理需要使用的值。
        pct = (usd / prev_usd - 1.0) * 100 # 设置 pct，保存后续处理需要使用的值。
        updated_at = str(latest.get("日期") or "") # 设置 updated_at，保存后续处理需要使用的值。
        return [  # 返回当前函数的处理结果或页面要渲染的结构。
            {
                "name": "美元/人民币中间价", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "value": f"{usd:.4f}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "change": f"较昨{_fmt_signed(delta, 4)} ({_fmt_signed(pct, 2, '%')})", # 调用这行代码对应的处理能力，推进当前业务流程。
                "status": _status_from_num(delta), # 调用这行代码对应的处理能力，推进当前业务流程。
                "updated_at": updated_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        ]
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("fetch fx failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。


def _collect_external_signals_sync(headlines: list[str]) -> dict[str, Any]:  # 定义 _collect_external_signals_sync 函数，把这段可复用处理逻辑集中封装。
    market_boards = _fetch_us_market_board_snapshot() # 设置 market_boards，保存后续处理需要使用的值。
    movers = _fetch_us_sector_and_stock_movers_with_source(headlines=headlines) # 设置 movers，保存后续处理需要使用的值。
    _strip_mover_reasons(movers) # 调用这行代码对应的处理能力，推进当前业务流程。
    sector_winners = market_boards.get("us_sector_winners") or movers.get("us_sector_winners") or [] # 设置 sector_winners，保存后续处理需要使用的值。
    sector_losers = market_boards.get("us_sector_losers") or movers.get("us_sector_losers") or [] # 设置 sector_losers，保存后续处理需要使用的值。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "as_of": _now_bj().strftime(_TIME_FMT), # 调用这行代码对应的处理能力，推进当前业务流程。
        "mover_source": US_MOVER_SOURCE, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "market_board_source": str(market_boards.get("market_board_source") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_indices": _fetch_us_indices(), # 调用这行代码对应的处理能力，推进当前业务流程。
        "rates": _fetch_rates(), # 调用这行代码对应的处理能力，推进当前业务流程。
        "fx": _fetch_fx(), # 调用这行代码对应的处理能力，推进当前业务流程。
        "headlines": headlines, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_winners": sector_winners, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_losers": sector_losers, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_winners": market_boards.get("us_industry_winners") or [], # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_industry_losers": market_boards.get("us_industry_losers") or [], # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_stock_winners": movers.get("us_stock_winners") or [], # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_stock_losers": movers.get("us_stock_losers") or [], # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_theme_winners": movers.get("us_theme_winners") or [], # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_theme_losers": movers.get("us_theme_losers") or [], # 调用这行代码对应的处理能力，推进当前业务流程。
    }


def _extract_domain(url: str) -> str:  # 定义 _extract_domain 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        host = urlparse(url).netloc.strip().lower() # 设置 host，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    return host[4:] if host.startswith("www.") else host  # 返回当前函数的处理结果或页面要渲染的结构。


def _resolve_us_trade_date_for_report(now_bj: datetime) -> str:  # 定义 _resolve_us_trade_date_for_report 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        from zoneinfo import ZoneInfo  # 导入依赖模块或业务对象，供后续代码使用。

        return now_bj.astimezone(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        # Fallback approximation for environments without IANA tzdata.
        return (now_bj - timedelta(hours=13)).strftime("%Y-%m-%d")  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_date_only(value: Any) -> str:  # 定义 _extract_date_only 函数，把这段可复用处理逻辑集中封装。
    text = str(value or "").strip() # 设置 text，保存后续处理需要使用的值。
    match = re.search(r"\d{4}-\d{2}-\d{2}", text) # 设置 match，保存后续处理需要使用的值。
    return match.group(0) if match else ""  # 返回当前函数的处理结果或页面要渲染的结构。


def _resolve_us_trade_date_from_payload(*, payload: dict[str, Any], now_bj: datetime) -> str:  # 定义 _resolve_us_trade_date_from_payload 函数，把这段可复用处理逻辑集中封装。
    existing = _extract_date_only(payload.get("us_close_report_us_trade_date")) # 设置 existing，保存后续处理需要使用的值。
    if existing:  # 判断 existing，决定是否进入这个处理分支。
        return existing  # 返回当前函数的处理结果或页面要渲染的结构。

    dates: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item in payload.get("us_indices", []) or []:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if not isinstance(item, dict):  # 判断 not isinstance(item, dict)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        date_text = _extract_date_only(item.get("updated_at") or item.get("updatedAt")) # 设置 date_text，保存后续处理需要使用的值。
        if date_text:  # 判断 date_text，决定是否进入这个处理分支。
            dates.append(date_text) # 调用这行代码对应的处理能力，推进当前业务流程。

    if dates:  # 判断 dates，决定是否进入这个处理分支。
        counts: dict[str, int] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for date_text in dates:  # 遍历数据集合，逐项执行同一套处理逻辑。
            counts[date_text] = counts.get(date_text, 0) + 1 # 调用这行代码对应的处理能力，推进当前业务流程。
        return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[0][0]  # 返回当前函数的处理结果或页面要渲染的结构。

    return _resolve_us_trade_date_for_report(now_bj)  # 返回当前函数的处理结果或页面要渲染的结构。


def _pick_report_tickers(payload: dict[str, Any], limit: int = 8) -> list[str]:  # 定义 _pick_report_tickers 函数，把这段可复用处理逻辑集中封装。
    tickers: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for key in ("us_stock_winners", "us_stock_losers"):  # 遍历数据集合，逐项执行同一套处理逻辑。
        rows = payload.get(key, []) # 设置 rows，保存后续处理需要使用的值。
        if not isinstance(rows, list):  # 判断 not isinstance(rows, list)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            ticker = _extract_ticker((row or {}).get("ticker") if isinstance(row, dict) else "") # 设置 ticker，保存后续处理需要使用的值。
            if not ticker or ticker in tickers:  # 判断 not ticker or ticker in tickers，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            tickers.append(ticker) # 调用这行代码对应的处理能力，推进当前业务流程。
            if len(tickers) >= limit:  # 判断 len(tickers) >= limit，决定是否进入这个处理分支。
                return tickers  # 返回当前函数的处理结果或页面要渲染的结构。
    return tickers  # 返回当前函数的处理结果或页面要渲染的结构。


def _pick_report_labels(payload: dict[str, Any], *, keys: tuple[str, ...], field: str, limit: int = 4) -> list[str]:  # 定义 _pick_report_labels 函数，把这段可复用处理逻辑集中封装。
    labels: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for key in keys:  # 遍历数据集合，逐项执行同一套处理逻辑。
        rows = payload.get(key, []) # 设置 rows，保存后续处理需要使用的值。
        if not isinstance(rows, list):  # 判断 not isinstance(rows, list)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            if not isinstance(row, dict):  # 判断 not isinstance(row, dict)，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            label = str(row.get(field) or "").strip() # 设置 label，保存后续处理需要使用的值。
            if not label or label in labels:  # 判断 not label or label in labels，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            labels.append(label) # 调用这行代码对应的处理能力，推进当前业务流程。
            if len(labels) >= limit:  # 判断 len(labels) >= limit，决定是否进入这个处理分支。
                return labels  # 返回当前函数的处理结果或页面要渲染的结构。
    return labels  # 返回当前函数的处理结果或页面要渲染的结构。


def _pick_report_stock_names(payload: dict[str, Any], limit: int = 6) -> list[str]:  # 定义 _pick_report_stock_names 函数，把这段可复用处理逻辑集中封装。
    names: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for key in ("us_stock_winners", "us_stock_losers"):  # 遍历数据集合，逐项执行同一套处理逻辑。
        rows = payload.get(key, []) # 设置 rows，保存后续处理需要使用的值。
        if not isinstance(rows, list):  # 判断 not isinstance(rows, list)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            if not isinstance(row, dict):  # 判断 not isinstance(row, dict)，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            label = str(row.get("name") or "").strip() # 设置 label，保存后续处理需要使用的值。
            if not label or label in names:  # 判断 not label or label in names，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            names.append(label) # 调用这行代码对应的处理能力，推进当前业务流程。
            if len(names) >= limit:  # 判断 len(names) >= limit，决定是否进入这个处理分支。
                return names  # 返回当前函数的处理结果或页面要渲染的结构。
    return names  # 返回当前函数的处理结果或页面要渲染的结构。


def _quote_search_term(value: Any) -> str:  # 定义 _quote_search_term 函数，把这段可复用处理逻辑集中封装。
    text = " ".join(str(value or "").split()).strip() # 设置 text，保存后续处理需要使用的值。
    if not text:  # 判断 not text，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    if '"' in text:  # 判断 '"' in text，决定是否进入这个处理分支。
        text = text.replace('"', "") # 设置 text，保存后续处理需要使用的值。
    if " " in text or "," in text or "/" in text:  # 判断 " " in text or "," in text or "/" in text，决定是否进入这个处理分支。
        return f'"{text}"'  # 返回当前函数的处理结果或页面要渲染的结构。
    return text  # 返回当前函数的处理结果或页面要渲染的结构。


def _pick_close_report_row(payload: dict[str, Any], key: str) -> dict[str, Any] | None:  # 定义 _pick_close_report_row 函数，把这段可复用处理逻辑集中封装。
    rows = payload.get(key, []) # 设置 rows，保存后续处理需要使用的值。
    if not isinstance(rows, list):  # 判断 not isinstance(rows, list)，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if isinstance(row, dict):  # 判断 isinstance(row, dict)，决定是否进入这个处理分支。
            return row  # 返回当前函数的处理结果或页面要渲染的结构。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


def _theme_search_terms(label: str, *, limit: int = 2) -> list[str]:  # 定义 _theme_search_terms 函数，把这段可复用处理逻辑集中封装。
    terms: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    raw_label = str(label or "").strip() # 设置 raw_label，保存后续处理需要使用的值。
    lower_label = raw_label.lower() # 设置 lower_label，保存后续处理需要使用的值。

    if raw_label and re.search(r"[A-Za-z]", raw_label):  # 判断 raw_label and re.search(r"[A-Za-z]", raw_label)，决定是否进入这个处理分支。
        quoted = _quote_search_term(raw_label) # 设置 quoted，保存后续处理需要使用的值。
        terms.append(quoted) # 调用这行代码对应的处理能力，推进当前业务流程。
        seen.add(quoted.lower()) # 调用这行代码对应的处理能力，推进当前业务流程。

    for theme, keywords in US_THEME_KEYWORDS.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
        theme_text = str(theme or "").strip() # 设置 theme_text，保存后续处理需要使用的值。
        theme_lower = theme_text.lower() # 设置 theme_lower，保存后续处理需要使用的值。
        matched = False # 设置 matched，保存后续处理需要使用的值。
        if raw_label and (raw_label == theme_text or raw_label in theme_text or theme_text in raw_label):  # 判断 raw_label and (raw_label == theme_text or raw_label in theme_text or theme_text in raw_label)，决定是否进入这个处理分支。
            matched = True # 设置 matched，保存后续处理需要使用的值。
        elif raw_label and any(lower_label in str(keyword).lower() for keyword in keywords):  # 判断 raw_label and any(lower_label in str(keyword).lower() for keyword in keywords)，决定是否进入这个处理分支。
            matched = True # 设置 matched，保存后续处理需要使用的值。
        elif theme_lower and theme_lower in lower_label:  # 判断 theme_lower and theme_lower in lower_label，决定是否进入这个处理分支。
            matched = True # 设置 matched，保存后续处理需要使用的值。
        if not matched:  # 判断 not matched，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for keyword in keywords:  # 遍历数据集合，逐项执行同一套处理逻辑。
            token = str(keyword or "").strip() # 设置 token，保存后续处理需要使用的值。
            if not token or not re.search(r"[A-Za-z]", token):  # 判断 not token or not re.search(r"[A-Za-z]", token)，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            quoted = _quote_search_term(token) # 设置 quoted，保存后续处理需要使用的值。
            if quoted.lower() in seen:  # 判断 quoted.lower() in seen，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            terms.append(quoted) # 调用这行代码对应的处理能力，推进当前业务流程。
            seen.add(quoted.lower()) # 调用这行代码对应的处理能力，推进当前业务流程。
            if len(terms) >= limit:  # 判断 len(terms) >= limit，决定是否进入这个处理分支。
                return terms  # 返回当前函数的处理结果或页面要渲染的结构。

    if not terms and raw_label:  # 判断 not terms and raw_label，决定是否进入这个处理分支。
        terms.append(_quote_search_term(raw_label)) # 调用这行代码对应的处理能力，推进当前业务流程。
    return terms[:limit]  # 返回当前函数的处理结果或页面要渲染的结构。


def _compose_search_terms(*values: Any, limit: int = 4) -> list[str]:  # 定义 _compose_search_terms 函数，把这段可复用处理逻辑集中封装。
    terms: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for value in values:  # 遍历数据集合，逐项执行同一套处理逻辑。
        text = _quote_search_term(value) # 设置 text，保存后续处理需要使用的值。
        if not text:  # 判断 not text，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        lowered = text.lower() # 设置 lowered，保存后续处理需要使用的值。
        if lowered in seen:  # 判断 lowered in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(lowered) # 调用这行代码对应的处理能力，推进当前业务流程。
        terms.append(text) # 调用这行代码对应的处理能力，推进当前业务流程。
        if len(terms) >= limit:  # 判断 len(terms) >= limit，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return terms  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_theme_focus_query(*, report_date: str, row: dict[str, Any], positive: bool) -> str:  # 定义 _build_theme_focus_query 函数，把这段可复用处理逻辑集中封装。
    label = str(row.get("theme") or row.get("sector") or "").strip() # 设置 label，保存后续处理需要使用的值。
    leader_name = str(row.get("leader_name") or row.get("leaderName") or "").strip() # 设置 leader_name，保存后续处理需要使用的值。
    leader_ticker = _extract_ticker(row.get("leader_ticker") or row.get("leaderTicker") or "") # 设置 leader_ticker，保存后续处理需要使用的值。
    terms = _compose_search_terms( # 设置 terms，保存后续处理需要使用的值。
        *_theme_search_terms(label, limit=2),
        leader_ticker, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        leader_name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        limit=4, # 设置 limit，保存后续处理需要使用的值。
    )
    suffix = "catalyst demand outlook" if positive else "selloff weakness downgrade demand" # 设置 suffix，保存后续处理需要使用的值。
    return " ".join(part for part in ["US market close", report_date, *terms, suffix] if part)  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_stock_focus_query(*, report_date: str, row: dict[str, Any], positive: bool) -> str:  # 定义 _build_stock_focus_query 函数，把这段可复用处理逻辑集中封装。
    ticker = _extract_ticker(row.get("ticker") or "") # 设置 ticker，保存后续处理需要使用的值。
    name = str(row.get("name") or "").strip() # 设置 name，保存后续处理需要使用的值。
    sector = str(row.get("sector") or "").strip() # 设置 sector，保存后续处理需要使用的值。
    terms = _compose_search_terms( # 设置 terms，保存后续处理需要使用的值。
        ticker, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        *_theme_search_terms(sector, limit=1),
        limit=3, # 设置 limit，保存后续处理需要使用的值。
    )
    suffix = "why moved earnings guidance order demand" if positive else "why fell downgrade miss guidance demand" # 设置 suffix，保存后续处理需要使用的值。
    return " ".join(part for part in ["US stock close", report_date, *terms, suffix] if part)  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_close_report_snapshot(payload: dict[str, Any]) -> dict[str, Any]:  # 定义 _build_close_report_snapshot 函数，把这段可复用处理逻辑集中封装。
    def _pick_rows(key: str, *, limit: int, fields: tuple[str, ...]) -> list[dict[str, Any]]:  # 定义 _pick_rows 函数，把这段可复用处理逻辑集中封装。
        rows = payload.get(key, []) # 设置 rows，保存后续处理需要使用的值。
        if not isinstance(rows, list):  # 判断 not isinstance(rows, list)，决定是否进入这个处理分支。
            return []  # 返回当前函数的处理结果或页面要渲染的结构。
        picked: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for row in rows[:limit]:  # 遍历数据集合，逐项执行同一套处理逻辑。
            if not isinstance(row, dict):  # 判断 not isinstance(row, dict)，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            item = {field: row.get(field) for field in fields if field in row} # 设置 item，保存后续处理需要使用的值。
            if item:  # 判断 item，决定是否进入这个处理分支。
                picked.append(item) # 调用这行代码对应的处理能力，推进当前业务流程。
        return picked  # 返回当前函数的处理结果或页面要渲染的结构。

    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "mover_source": str(payload.get("mover_source") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "market_board_source": str(payload.get("market_board_source") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "indices": _pick_rows( # 调用这行代码对应的处理能力，推进当前业务流程。
            "us_indices", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            limit=3, # 设置 limit，保存后续处理需要使用的值。
            fields=("name", "value", "change", "status", "updated_at"), # 设置 fields，保存后续处理需要使用的值。
        ),
        "rates": _pick_rows( # 调用这行代码对应的处理能力，推进当前业务流程。
            "rates", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            limit=3, # 设置 limit，保存后续处理需要使用的值。
            fields=("name", "value", "change", "status", "updated_at"), # 设置 fields，保存后续处理需要使用的值。
        ),
        "fx": _pick_rows( # 调用这行代码对应的处理能力，推进当前业务流程。
            "fx", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            limit=2, # 设置 limit，保存后续处理需要使用的值。
            fields=("name", "value", "change", "status", "updated_at"), # 设置 fields，保存后续处理需要使用的值。
        ),
        "sector_winners": _pick_rows( # 调用这行代码对应的处理能力，推进当前业务流程。
            "us_sector_winners", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            limit=5, # 设置 limit，保存后续处理需要使用的值。
            fields=( # 设置 fields，保存后续处理需要使用的值。
                "sector", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "change_pct", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "sample_size", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_name", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_ticker", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_change_pct", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "market_cap", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "volume", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "industries", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "stocks", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
        ),
        "sector_losers": _pick_rows( # 调用这行代码对应的处理能力，推进当前业务流程。
            "us_sector_losers", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            limit=5, # 设置 limit，保存后续处理需要使用的值。
            fields=( # 设置 fields，保存后续处理需要使用的值。
                "sector", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "change_pct", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "sample_size", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_name", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_ticker", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_change_pct", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "market_cap", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "volume", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "industries", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "stocks", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
        ),
        "industry_winners": _pick_rows( # 调用这行代码对应的处理能力，推进当前业务流程。
            "us_industry_winners", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            limit=5, # 设置 limit，保存后续处理需要使用的值。
            fields=("industry", "sector", "change_pct", "market_cap", "volume", "stock_count"), # 设置 fields，保存后续处理需要使用的值。
        ),
        "industry_losers": _pick_rows( # 调用这行代码对应的处理能力，推进当前业务流程。
            "us_industry_losers", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            limit=5, # 设置 limit，保存后续处理需要使用的值。
            fields=("industry", "sector", "change_pct", "market_cap", "volume", "stock_count"), # 设置 fields，保存后续处理需要使用的值。
        ),
        "theme_winners": _pick_rows( # 调用这行代码对应的处理能力，推进当前业务流程。
            "us_theme_winners", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            limit=3, # 设置 limit，保存后续处理需要使用的值。
            fields=("theme", "change_pct", "stock_count", "leader_name", "leader_ticker", "leader_change_pct"), # 设置 fields，保存后续处理需要使用的值。
        ),
        "theme_losers": _pick_rows( # 调用这行代码对应的处理能力，推进当前业务流程。
            "us_theme_losers", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            limit=3, # 设置 limit，保存后续处理需要使用的值。
            fields=("theme", "change_pct", "stock_count", "leader_name", "leader_ticker", "leader_change_pct"), # 设置 fields，保存后续处理需要使用的值。
        ),
        "stock_winners": _pick_rows( # 调用这行代码对应的处理能力，推进当前业务流程。
            "us_stock_winners", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            limit=5, # 设置 limit，保存后续处理需要使用的值。
            fields=("name", "ticker", "sector", "price", "change_pct", "themes"), # 设置 fields，保存后续处理需要使用的值。
        ),
        "stock_losers": _pick_rows( # 调用这行代码对应的处理能力，推进当前业务流程。
            "us_stock_losers", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            limit=5, # 设置 limit，保存后续处理需要使用的值。
            fields=("name", "ticker", "sector", "price", "change_pct", "themes"), # 设置 fields，保存后续处理需要使用的值。
        ),
    }


def _default_close_report_query_plan(*, report_date: str, trade_date: str, payload: dict[str, Any]) -> list[dict[str, str]]:  # 定义 _default_close_report_query_plan 函数，把这段可复用处理逻辑集中封装。
    theme_up = _pick_close_report_row(payload, "us_theme_winners") # 设置 theme_up，保存后续处理需要使用的值。
    theme_dn = _pick_close_report_row(payload, "us_theme_losers") # 设置 theme_dn，保存后续处理需要使用的值。
    sector_up = _pick_close_report_row(payload, "us_sector_winners") # 设置 sector_up，保存后续处理需要使用的值。
    sector_dn = _pick_close_report_row(payload, "us_sector_losers") # 设置 sector_dn，保存后续处理需要使用的值。
    industry_up = _pick_close_report_row(payload, "us_industry_winners") # 设置 industry_up，保存后续处理需要使用的值。
    industry_dn = _pick_close_report_row(payload, "us_industry_losers") # 设置 industry_dn，保存后续处理需要使用的值。
    stock_up = _pick_close_report_row(payload, "us_stock_winners") # 设置 stock_up，保存后续处理需要使用的值。
    stock_dn = _pick_close_report_row(payload, "us_stock_losers") # 设置 stock_dn，保存后续处理需要使用的值。

    queries: list[dict[str, str]] = [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
        {
            "bucket": "macro", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "purpose": "Identify the main overnight drivers for next A-share open.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "query": f"US market close {report_date} S&P 500 Nasdaq Treasury yield dollar oil drivers", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        {
            "bucket": "china_asset", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "purpose": "Check signals most directly mapped to China assets and A-share risk appetite.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "query": f"China ADR offshore yuan US market close {report_date} risk appetite drivers", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
    ]

    if sector_up:  # 判断 sector_up，决定是否进入这个处理分支。
        sector_term = _quote_search_term(sector_up.get("sector")) # 设置 sector_term，保存后续处理需要使用的值。
        related_industry = _quote_search_term(industry_up.get("industry")) if industry_up else "" # 设置 related_industry，保存后续处理需要使用的值。
        sector_query = f"US sector performance close {report_date} {sector_term} catalyst drivers" # 设置 sector_query，保存后续处理需要使用的值。
        if related_industry:  # 判断 related_industry，决定是否进入这个处理分支。
            sector_query = f"{sector_query} {related_industry}" # 设置 sector_query，保存后续处理需要使用的值。
        queries.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "bucket": "sector", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "purpose": "Find the strongest overnight winning US sector catalyst for next A-share mapping.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "query": sector_query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )
    elif theme_up:  # 判断 theme_up，决定是否进入这个处理分支。
        queries.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "bucket": "sector", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "purpose": "Find the strongest overnight positive theme that can map into A-share sectors.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "query": _build_theme_focus_query(report_date=report_date, row=theme_up, positive=True), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )

    if sector_dn:  # 判断 sector_dn，决定是否进入这个处理分支。
        sector_term = _quote_search_term(sector_dn.get("sector")) # 设置 sector_term，保存后续处理需要使用的值。
        related_industry = _quote_search_term(industry_dn.get("industry")) if industry_dn else "" # 设置 related_industry，保存后续处理需要使用的值。
        sector_query = f"US sector performance close {report_date} {sector_term} selloff weakness drivers" # 设置 sector_query，保存后续处理需要使用的值。
        if related_industry:  # 判断 related_industry，决定是否进入这个处理分支。
            sector_query = f"{sector_query} {related_industry}" # 设置 sector_query，保存后续处理需要使用的值。
        queries.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "bucket": "sector", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "purpose": "Find the weakest overnight US sector and the driver that may pressure next A-share mapping.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "query": sector_query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )
    elif theme_dn:  # 判断 theme_dn，决定是否进入这个处理分支。
        queries.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "bucket": "sector", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "purpose": "Find the clearest overnight negative theme that may pressure A-share mapping.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "query": _build_theme_focus_query(report_date=report_date, row=theme_dn, positive=False), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )

    if stock_up:  # 判断 stock_up，决定是否进入这个处理分支。
        queries.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "bucket": "stock", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "purpose": "Explain the strongest overnight positive stock move that matters for A-share mapping.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "query": _build_stock_focus_query(report_date=report_date, row=stock_up, positive=True), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )

    if stock_dn:  # 判断 stock_dn，决定是否进入这个处理分支。
        queries.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "bucket": "stock", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "purpose": "Explain the strongest overnight negative stock move that may pressure A-share mapping.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "query": _build_stock_focus_query(report_date=report_date, row=stock_dn, positive=False), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )

    deduped: list[dict[str, str]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    bucket_limits = { # 设置 bucket_limits，保存后续处理需要使用的值。
        "macro": US_CLOSE_REPORT_MAX_MACRO_QUERIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "sector": US_CLOSE_REPORT_MAX_SECTOR_QUERIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "stock": US_CLOSE_REPORT_MAX_STOCK_QUERIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "china_asset": US_CLOSE_REPORT_MAX_CHINA_ASSET_QUERIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    for item in queries:  # 遍历数据集合，逐项执行同一套处理逻辑。
        query = " ".join(str(item.get("query") or "").split()) # 设置 query，保存后续处理需要使用的值。
        bucket = str(item.get("bucket") or "macro").strip().lower() # 设置 bucket，保存后续处理需要使用的值。
        purpose = " ".join(str(item.get("purpose") or "").split()) # 设置 purpose，保存后续处理需要使用的值。
        if not query:  # 判断 not query，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if bucket not in bucket_limits:  # 判断 bucket not in bucket_limits，决定是否进入这个处理分支。
            bucket = "macro" # 设置 bucket，保存后续处理需要使用的值。
        norm = query.lower() # 设置 norm，保存后续处理需要使用的值。
        if norm in seen:  # 判断 norm in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if bucket_limits[bucket] <= 0:  # 判断 bucket_limits[bucket] <= 0，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        bucket_limits[bucket] -= 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(norm) # 调用这行代码对应的处理能力，推进当前业务流程。
        deduped.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "bucket": bucket, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "purpose": purpose or "Default close report query.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "query": query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )
        if len(deduped) >= US_CLOSE_REPORT_MAX_QUERIES:  # 判断 len(deduped) >= US_CLOSE_REPORT_MAX_QUERIES，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return deduped  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_tavily_row(row: Any, *, query: str) -> dict[str, Any] | None:  # 定义 _normalize_tavily_row 函数，把这段可复用处理逻辑集中封装。
    if not isinstance(row, dict):  # 判断 not isinstance(row, dict)，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    title = str(row.get("title") or "").strip() # 设置 title，保存后续处理需要使用的值。
    url = str(row.get("url") or "").strip() # 设置 url，保存后续处理需要使用的值。
    if not title or not url:  # 判断 not title or not url，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    content = str(row.get("content") or row.get("snippet") or "").strip() # 设置 content，保存后续处理需要使用的值。
    raw_content = str(row.get("raw_content") or row.get("rawContent") or "").strip() # 设置 raw_content，保存后续处理需要使用的值。
    source = str(row.get("source") or row.get("site_name") or "").strip() or _extract_domain(url) # 设置 source，保存后续处理需要使用的值。
    published_at = str( # 设置 published_at，保存后续处理需要使用的值。
        row.get("published_date") # 调用这行代码对应的处理能力，推进当前业务流程。
        or row.get("publishedDate") # 调用这行代码对应的处理能力，推进当前业务流程。
        or row.get("published_at") # 调用这行代码对应的处理能力，推进当前业务流程。
        or row.get("date") # 调用这行代码对应的处理能力，推进当前业务流程。
        or "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ).strip() # 调用这行代码对应的处理能力，推进当前业务流程。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "query": query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "title": title, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "url": url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "source": source, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "published_at": published_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "snippet": _trim_text(content or raw_content, max_chars=1200), # 调用这行代码对应的处理能力，推进当前业务流程。
        "content": content, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "raw_content": raw_content, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "score": _safe_float(row.get("score"), 0.0), # 调用这行代码对应的处理能力，推进当前业务流程。
    }


def _tavily_topic_for_bucket(bucket: str) -> str:  # 定义 _tavily_topic_for_bucket 函数，把这段可复用处理逻辑集中封装。
    normalized = str(bucket or "").strip().lower() # 设置 normalized，保存后续处理需要使用的值。
    if normalized == "china_asset":  # 判断 normalized == "china_asset"，决定是否进入这个处理分支。
        return "news"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "finance"  # 返回当前函数的处理结果或页面要渲染的结构。


def _tavily_domains_for_bucket(bucket: str) -> tuple[str, ...]:  # 定义 _tavily_domains_for_bucket 函数，把这段可复用处理逻辑集中封装。
    normalized = str(bucket or "").strip().lower() # 设置 normalized，保存后续处理需要使用的值。
    if normalized == "china_asset":  # 判断 normalized == "china_asset"，决定是否进入这个处理分支。
        return TAVILY_CHINA_ASSET_INCLUDE_DOMAINS  # 返回当前函数的处理结果或页面要渲染的结构。
    return TAVILY_FINANCE_INCLUDE_DOMAINS  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_tavily_request_payloads(  # 定义 _build_tavily_request_payloads 函数，把这段可复用处理逻辑集中封装。
    *,
    query: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    bucket: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    report_date: str | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[dict[str, Any]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    topic = _tavily_topic_for_bucket(bucket) # 设置 topic，保存后续处理需要使用的值。
    include_domains = list(_tavily_domains_for_bucket(bucket)) # 设置 include_domains，保存后续处理需要使用的值。
    depth_primary = TAVILY_CLOSE_REPORT_SEARCH_DEPTH # 设置 depth_primary，保存后续处理需要使用的值。
    depth_fallback = TAVILY_CLOSE_REPORT_FALLBACK_DEPTH or depth_primary # 设置 depth_fallback，保存后续处理需要使用的值。
    payload_base = { # 设置 payload_base，保存后续处理需要使用的值。
        "query": query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "topic": topic, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "search_depth": depth_primary, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "max_results": TAVILY_CLOSE_REPORT_MAX_RESULTS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "include_answer": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "include_raw_content": TAVILY_CLOSE_REPORT_INCLUDE_RAW_CONTENT, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }

    payloads: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    focused = dict(payload_base) # 设置 focused，保存后续处理需要使用的值。
    if include_domains:  # 判断 include_domains，决定是否进入这个处理分支。
        focused["include_domains"] = include_domains # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if report_date:  # 判断 report_date，决定是否进入这个处理分支。
        focused["start_date"] = report_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
        focused["end_date"] = report_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payloads.append(focused) # 调用这行代码对应的处理能力，推进当前业务流程。

    relaxed = dict(payload_base) # 设置 relaxed，保存后续处理需要使用的值。
    payloads.append(relaxed) # 调用这行代码对应的处理能力，推进当前业务流程。

    if depth_fallback and depth_fallback != depth_primary:  # 判断 depth_fallback and depth_fallback != depth_primary，决定是否进入这个处理分支。
        fallback = dict(relaxed) # 设置 fallback，保存后续处理需要使用的值。
        fallback["search_depth"] = depth_fallback # 执行当前语句，完成该位置对应的数据处理或流程控制。
        payloads.append(fallback) # 调用这行代码对应的处理能力，推进当前业务流程。

    return payloads  # 返回当前函数的处理结果或页面要渲染的结构。


def _tavily_retry_delay_seconds(attempt: int, *, retry_after: str | None = None) -> float:  # 定义 _tavily_retry_delay_seconds 函数，把这段可复用处理逻辑集中封装。
    retry_delay = 0.0 # 设置 retry_delay，保存后续处理需要使用的值。
    if retry_after:  # 判断 retry_after，决定是否进入这个处理分支。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            retry_delay = float(str(retry_after).strip()) # 设置 retry_delay，保存后续处理需要使用的值。
        except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            retry_delay = 0.0 # 设置 retry_delay，保存后续处理需要使用的值。
    if retry_delay > 0:  # 判断 retry_delay > 0，决定是否进入这个处理分支。
        return min(30.0, retry_delay)  # 返回当前函数的处理结果或页面要渲染的结构。
    base_delay = TAVILY_RETRY_BASE_SECONDS * (2 ** max(0, attempt - 1)) # 设置 base_delay，保存后续处理需要使用的值。
    jitter = random.uniform(0.0, 0.8) # 设置 jitter，保存后续处理需要使用的值。
    return min(30.0, base_delay + jitter)  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_close_report_query_rows(value: Any) -> list[dict[str, str]]:  # 定义 _normalize_close_report_query_rows 函数，把这段可复用处理逻辑集中封装。
    if not isinstance(value, list):  # 判断 not isinstance(value, list)，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。

    bucket_limits = { # 设置 bucket_limits，保存后续处理需要使用的值。
        "macro": US_CLOSE_REPORT_MAX_MACRO_QUERIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "sector": US_CLOSE_REPORT_MAX_SECTOR_QUERIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "stock": US_CLOSE_REPORT_MAX_STOCK_QUERIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "china_asset": US_CLOSE_REPORT_MAX_CHINA_ASSET_QUERIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    normalized_rows: list[dict[str, str]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。

    for item in value:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if isinstance(item, dict):  # 判断 isinstance(item, dict)，决定是否进入这个处理分支。
            query = " ".join(str(item.get("query") or "").split()) # 设置 query，保存后续处理需要使用的值。
            bucket = str(item.get("bucket") or "macro").strip().lower().replace("-", "_") # 设置 bucket，保存后续处理需要使用的值。
            purpose = " ".join(str(item.get("purpose") or "").split()) # 设置 purpose，保存后续处理需要使用的值。
        else:  # 处理上一个条件不成立时的备用逻辑。
            query = " ".join(str(item or "").split()) # 设置 query，保存后续处理需要使用的值。
            bucket = "macro" # 设置 bucket，保存后续处理需要使用的值。
            purpose = "" # 设置 purpose，保存后续处理需要使用的值。

        if not query or len(query) < 12:  # 判断 not query or len(query) < 12，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if bucket == "theme":  # 判断 bucket == "theme"，决定是否进入这个处理分支。
            bucket = "sector" # 设置 bucket，保存后续处理需要使用的值。
        if bucket not in bucket_limits:  # 判断 bucket not in bucket_limits，决定是否进入这个处理分支。
            bucket = "macro" # 设置 bucket，保存后续处理需要使用的值。
        norm = query.lower() # 设置 norm，保存后续处理需要使用的值。
        if norm in seen:  # 判断 norm in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if bucket_limits[bucket] <= 0:  # 判断 bucket_limits[bucket] <= 0，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        bucket_limits[bucket] -= 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(norm) # 调用这行代码对应的处理能力，推进当前业务流程。
        normalized_rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "query": query[:180], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "bucket": bucket, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "purpose": purpose[:160], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )
        if len(normalized_rows) >= US_CLOSE_REPORT_MAX_QUERIES:  # 判断 len(normalized_rows) >= US_CLOSE_REPORT_MAX_QUERIES，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。

    return normalized_rows  # 返回当前函数的处理结果或页面要渲染的结构。


def _plan_close_report_queries_with_longcat(  # 定义 _plan_close_report_queries_with_longcat 函数，把这段可复用处理逻辑集中封装。
    *,
    report_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[dict[str, str]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fallback_queries = _default_close_report_query_plan( # 设置 fallback_queries，保存后续处理需要使用的值。
        report_date=report_date, # 设置 report_date，保存后续处理需要使用的值。
        trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
        payload=payload, # 设置 payload，保存后续处理需要使用的值。
    )
    if not LONGCAT_API_KEY:  # 判断 not LONGCAT_API_KEY，决定是否进入这个处理分支。
        return fallback_queries  # 返回当前函数的处理结果或页面要渲染的结构。

    snapshot = _build_close_report_snapshot(payload) # 设置 snapshot，保存后续处理需要使用的值。
    system_prompt = ( # 设置 system_prompt，保存后续处理需要使用的值。
        "You are planning web searches for a US close to next A-share mapping report. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Do not write the report yet. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "You only receive structured market facts, not raw headlines. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Return JSON only." # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    user_payload = { # 设置 user_payload，保存后续处理需要使用的值。
        "task": "Plan the minimum set of high-value web queries for a next A-share mapping report.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "constraints": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
            f"Return at most {US_CLOSE_REPORT_MAX_QUERIES} queries.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "Prefer English search queries because the source market is US equities.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "Use the structured snapshot only. Do not assume you already know the news.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "Aim for this mix when possible: 2 macro, 2 sector/theme, 2 leader stock, 1 China asset.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "Every query must be specific, searchable, and directly useful for A-share mapping.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "Avoid duplicate wording or generic broad searches.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "If evidence is already clear from the snapshot, reduce the number of queries instead of filling the quota.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ],
        "output_schema": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "queries": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {
                    "query": "string", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "bucket": "macro|sector|stock|china_asset", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "purpose": "why this query is worth the budget", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            ]
        },
        "input": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "a_share_trade_date": trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_trade_date": report_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "snapshot": snapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
    }
    req_payload = { # 设置 req_payload，保存后续处理需要使用的值。
        "model": LONGCAT_MODEL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "temperature": 0.05, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "max_tokens": US_CLOSE_REPORT_QUERY_PLAN_MAX_TOKENS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "messages": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {"role": "system", "content": system_prompt}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)}, # 调用这行代码对应的处理能力，推进当前业务流程。
        ],
    }

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        longcat_payload = _call_longcat_chat(req_payload) # 设置 longcat_payload，保存后续处理需要使用的值。
        content = _extract_longcat_content(longcat_payload) # 设置 content，保存后续处理需要使用的值。
        parsed = _extract_json_payload(content) # 设置 parsed，保存后续处理需要使用的值。
        queries = _normalize_close_report_query_rows(parsed.get("queries")) # 设置 queries，保存后续处理需要使用的值。
        if queries:  # 判断 queries，决定是否进入这个处理分支。
            return queries  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("us close report longcat query planning failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。

    return fallback_queries  # 返回当前函数的处理结果或页面要渲染的结构。


def _search_tavily_news(  # 定义 _search_tavily_news 函数，把这段可复用处理逻辑集中封装。
    query: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    bucket: str = "macro", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    report_date: str | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[dict[str, Any]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not TAVILY_API_KEY:  # 判断 not TAVILY_API_KEY，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    endpoint = f"{TAVILY_BASE_URL}/search" # 设置 endpoint，保存后续处理需要使用的值。
    headers = { # 设置 headers，保存后续处理需要使用的值。
        "Authorization": f"Bearer {TAVILY_API_KEY}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Content-Type": "application/json", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    candidate_payloads = _build_tavily_request_payloads( # 设置 candidate_payloads，保存后续处理需要使用的值。
        query=query, # 设置 query，保存后续处理需要使用的值。
        bucket=bucket, # 设置 bucket，保存后续处理需要使用的值。
        report_date=report_date, # 设置 report_date，保存后续处理需要使用的值。
    )

    data: dict[str, Any] | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    last_error: Exception | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for req_payload in candidate_payloads:  # 遍历数据集合，逐项执行同一套处理逻辑。
        for attempt in range(1, TAVILY_MAX_RETRIES + 1):  # 遍历数据集合，逐项执行同一套处理逻辑。
            response: requests.Response | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
            try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                response = requests.post( # 设置 response，保存后续处理需要使用的值。
                    endpoint, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    headers=headers, # 设置 headers，保存后续处理需要使用的值。
                    json=req_payload, # 设置 json，保存后续处理需要使用的值。
                    timeout=(TAVILY_CONNECT_TIMEOUT_SECONDS, TAVILY_READ_TIMEOUT_SECONDS), # 设置 timeout，保存后续处理需要使用的值。
                )
                if response.status_code == 429 and attempt < TAVILY_MAX_RETRIES:  # 判断 response.status_code == 429 and attempt < TAVILY_MAX_RETRIES，决定是否进入这个处理分支。
                    delay = _tavily_retry_delay_seconds( # 设置 delay，保存后续处理需要使用的值。
                        attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        retry_after=response.headers.get("Retry-After"), # 设置 retry_after，保存后续处理需要使用的值。
                    )
                    logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                        "tavily rate limited query=%s attempt=%s/%s delay=%.1fs", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        TAVILY_MAX_RETRIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        delay, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    )
                    time.sleep(delay) # 调用这行代码对应的处理能力，推进当前业务流程。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                response.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。
                raw = response.json() # 设置 raw，保存后续处理需要使用的值。
                data = raw if isinstance(raw, dict) else {} # 设置 data，保存后续处理需要使用的值。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
            except (requests.exceptions.ConnectTimeout, requests.exceptions.ReadTimeout, requests.exceptions.ConnectionError) as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                last_error = exc # 设置 last_error，保存后续处理需要使用的值。
                if attempt < TAVILY_MAX_RETRIES:  # 判断 attempt < TAVILY_MAX_RETRIES，决定是否进入这个处理分支。
                    delay = _tavily_retry_delay_seconds(attempt) # 设置 delay，保存后续处理需要使用的值。
                    logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                        "tavily transient failure query=%s attempt=%s/%s delay=%.1fs error=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        TAVILY_MAX_RETRIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        delay, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        exc, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    )
                    time.sleep(delay) # 调用这行代码对应的处理能力，推进当前业务流程。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            except requests.exceptions.HTTPError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                last_error = exc # 设置 last_error，保存后续处理需要使用的值。
                status_code = exc.response.status_code if exc.response is not None else None # 设置 status_code，保存后续处理需要使用的值。
                if status_code == 429 and attempt < TAVILY_MAX_RETRIES:  # 判断 status_code == 429 and attempt < TAVILY_MAX_RETRIES，决定是否进入这个处理分支。
                    retry_after = exc.response.headers.get("Retry-After") if exc.response is not None else None # 设置 retry_after，保存后续处理需要使用的值。
                    delay = _tavily_retry_delay_seconds(attempt, retry_after=retry_after) # 设置 delay，保存后续处理需要使用的值。
                    logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                        "tavily rate limited query=%s attempt=%s/%s delay=%.1fs", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        TAVILY_MAX_RETRIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        delay, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    )
                    time.sleep(delay) # 调用这行代码对应的处理能力，推进当前业务流程。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
            except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                last_error = exc # 设置 last_error，保存后续处理需要使用的值。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
            finally:  # 无论成功还是失败都执行这里的收尾逻辑。
                if response is not None:  # 判断 response is not None，决定是否进入这个处理分支。
                    response.close() # 调用这行代码对应的处理能力，推进当前业务流程。
        if data is not None:  # 判断 data is not None，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。

    if data is None:  # 判断 data is None，决定是否进入这个处理分支。
        logger.warning("tavily search failed query=%s error=%s", query, last_error)  # 记录运行日志，用于观察流程状态和排查问题。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。

    raw_rows = data.get("results", []) if isinstance(data, dict) else [] # 设置 raw_rows，保存后续处理需要使用的值。
    if not isinstance(raw_rows, list):  # 判断 not isinstance(raw_rows, list)，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for raw in raw_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        parsed = _normalize_tavily_row(raw, query=query) # 设置 parsed，保存后续处理需要使用的值。
        if parsed is not None:  # 判断 parsed is not None，决定是否进入这个处理分支。
            rows.append(parsed) # 调用这行代码对应的处理能力，推进当前业务流程。
    strong_rows = [ # 设置 strong_rows，保存后续处理需要使用的值。
        row # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for row in rows  # 遍历数据集合，逐项执行同一套处理逻辑。
        if _safe_float(row.get("score"), 0.0) >= TAVILY_CLOSE_REPORT_SCORE_THRESHOLD  # 判断 _safe_float(row.get("score"), 0.0) >= TAVILY_CLOSE_REPORT_SCORE_THRESHOLD，决定是否进入这个处理分支。
    ]
    if strong_rows:  # 判断 strong_rows，决定是否进入这个处理分支。
        return strong_rows  # 返回当前函数的处理结果或页面要渲染的结构。
    return rows  # 返回当前函数的处理结果或页面要渲染的结构。


def _collect_tavily_evidence_for_close_report(  # 定义 _collect_tavily_evidence_for_close_report 函数，把这段可复用处理逻辑集中封装。
    *,
    report_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    queries = _plan_close_report_queries_with_longcat( # 设置 queries，保存后续处理需要使用的值。
        report_date=report_date, # 设置 report_date，保存后续处理需要使用的值。
        trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
        payload=payload, # 设置 payload，保存后续处理需要使用的值。
    )
    merged: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen_url: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    if not queries:  # 判断 not queries，决定是否进入这个处理分支。
        return merged, []  # 返回当前函数的处理结果或页面要渲染的结构。

    for item in queries:  # 遍历数据集合，逐项执行同一套处理逻辑。
        query = str(item.get("query") or "").strip() # 设置 query，保存后续处理需要使用的值。
        bucket = str(item.get("bucket") or "").strip().lower() # 设置 bucket，保存后续处理需要使用的值。
        purpose = str(item.get("purpose") or "").strip() # 设置 purpose，保存后续处理需要使用的值。
        if not query:  # 判断 not query，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for row in _search_tavily_news(query, bucket=bucket, report_date=report_date):  # 遍历数据集合，逐项执行同一套处理逻辑。
            url = str(row.get("url") or "").strip() # 设置 url，保存后续处理需要使用的值。
            if not url or url in seen_url:  # 判断 not url or url in seen_url，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            seen_url.add(url) # 调用这行代码对应的处理能力，推进当前业务流程。
            row["bucket"] = bucket # 执行当前语句，完成该位置对应的数据处理或流程控制。
            row["purpose"] = purpose # 执行当前语句，完成该位置对应的数据处理或流程控制。
            merged.append(row) # 调用这行代码对应的处理能力，推进当前业务流程。

    merged.sort(key=lambda item: _safe_float(item.get("score"), 0.0), reverse=True) # 调用这行代码对应的处理能力，推进当前业务流程。
    return merged[:TAVILY_MAX_EVIDENCE], queries  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_longcat_content(payload: dict[str, Any]) -> str:  # 定义 _extract_longcat_content 函数，把这段可复用处理逻辑集中封装。
    if not isinstance(payload, dict):  # 判断 not isinstance(payload, dict)，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    choices = payload.get("choices") # 设置 choices，保存后续处理需要使用的值。
    if not isinstance(choices, list) or not choices:  # 判断 not isinstance(choices, list) or not choices，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    message = choices[0].get("message", {}) if isinstance(choices[0], dict) else {} # 设置 message，保存后续处理需要使用的值。
    content = message.get("content", "") if isinstance(message, dict) else "" # 设置 content，保存后续处理需要使用的值。
    if isinstance(content, str):  # 判断 isinstance(content, str)，决定是否进入这个处理分支。
        return _repair_utf8_mojibake(content.strip())  # 返回当前函数的处理结果或页面要渲染的结构。
    if isinstance(content, list):  # 判断 isinstance(content, list)，决定是否进入这个处理分支。
        chunks: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for item in content:  # 遍历数据集合，逐项执行同一套处理逻辑。
            if isinstance(item, dict):  # 判断 isinstance(item, dict)，决定是否进入这个处理分支。
                txt = str(item.get("text") or "").strip() # 设置 txt，保存后续处理需要使用的值。
                if txt:  # 判断 txt，决定是否进入这个处理分支。
                    chunks.append(txt) # 调用这行代码对应的处理能力，推进当前业务流程。
        if chunks:  # 判断 chunks，决定是否进入这个处理分支。
            return _repair_utf8_mojibake("\n".join(chunks).strip())  # 返回当前函数的处理结果或页面要渲染的结构。
    reasoning = _repair_utf8_mojibake(str(message.get("reasoning_content", "") or "").strip()) if isinstance(message, dict) else "" # 设置 reasoning，保存后续处理需要使用的值。
    return reasoning  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_signed_pct_text(value: Any) -> float:  # 定义 _parse_signed_pct_text 函数，把这段可复用处理逻辑集中封装。
    match = re.search(r"([+-]?\d+(?:\.\d+)?)%", str(value or "")) # 设置 match，保存后续处理需要使用的值。
    if not match:  # 判断 not match，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
    return _safe_float(match.group(1), 0.0)  # 返回当前函数的处理结果或页面要渲染的结构。


def _pick_close_report_evidence_ids(  # 定义 _pick_close_report_evidence_ids 函数，把这段可复用处理逻辑集中封装。
    evidence: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    buckets: tuple[str, ...], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit: int = 2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[int]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    picked: list[int] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[int] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    bucket_set = {str(bucket).strip().lower() for bucket in buckets} # 设置 bucket_set，保存后续处理需要使用的值。
    for idx, row in enumerate(evidence, start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        if not isinstance(row, dict):  # 判断 not isinstance(row, dict)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        bucket = str(row.get("bucket") or "").strip().lower() # 设置 bucket，保存后续处理需要使用的值。
        if bucket in bucket_set and idx not in seen:  # 判断 bucket in bucket_set and idx not in seen，决定是否进入这个处理分支。
            picked.append(idx) # 调用这行代码对应的处理能力，推进当前业务流程。
            seen.add(idx) # 调用这行代码对应的处理能力，推进当前业务流程。
        if len(picked) >= limit:  # 判断 len(picked) >= limit，决定是否进入这个处理分支。
            return picked  # 返回当前函数的处理结果或页面要渲染的结构。
    for idx, _row in enumerate(evidence, start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        if idx in seen:  # 判断 idx in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        picked.append(idx) # 调用这行代码对应的处理能力，推进当前业务流程。
        seen.add(idx) # 调用这行代码对应的处理能力，推进当前业务流程。
        if len(picked) >= limit:  # 判断 len(picked) >= limit，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return picked  # 返回当前函数的处理结果或页面要渲染的结构。


def _format_close_report_evidence(ids: list[int]) -> str:  # 定义 _format_close_report_evidence 函数，把这段可复用处理逻辑集中封装。
    if not ids:  # 判断 not ids，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    labels = ",".join(f"#{item}" for item in ids[:3]) # 设置 labels，保存后续处理需要使用的值。
    return f" [{labels}]"  # 返回当前函数的处理结果或页面要渲染的结构。


def _map_us_label_to_a_share_chain(label: str) -> str:  # 定义 _map_us_label_to_a_share_chain 函数，把这段可复用处理逻辑集中封装。
    text = str(label or "").strip() # 设置 text，保存后续处理需要使用的值。
    lower = text.lower() # 设置 lower，保存后续处理需要使用的值。
    if "cpo" in lower or "光通信" in text or "光模块" in text:  # 判断 "cpo" in lower or "光通信" in text or "光模块" in text，决定是否进入这个处理分支。
        return "光模块、CPO、交换芯片"  # 返回当前函数的处理结果或页面要渲染的结构。
    if "半导体" in text or "semiconductor" in lower:  # 判断 "半导体" in text or "semiconductor" in lower，决定是否进入这个处理分支。
        return "算力芯片、封装测试、半导体设备材料"  # 返回当前函数的处理结果或页面要渲染的结构。
    if "智能驾驶" in text or "自动驾驶" in text or "robotaxi" in lower or "tsla" in lower:  # 判断 "智能驾驶" in text or "自动驾驶" in text or "robotaxi" in lower or "tsla" in lower，决定是否进入这个处理分支。
        return "智驾、激光雷达、域控制器、线控底盘"  # 返回当前函数的处理结果或页面要渲染的结构。
    if "机器人" in text or "robot" in lower:  # 判断 "机器人" in text or "robot" in lower，决定是否进入这个处理分支。
        return "减速器、丝杠、伺服、控制器"  # 返回当前函数的处理结果或页面要渲染的结构。
    if "商业航天" in text or "航天" in text or "space" in lower or "satellite" in lower:  # 判断 "商业航天" in text or "航天" in text or "space" in lower or "satellite" in lower，决定是否进入这个处理分支。
        return "卫星互联网、火箭制造、地面设备"  # 返回当前函数的处理结果或页面要渲染的结构。
    if "ai" in lower or "软件" in text or "software" in lower:  # 判断 "ai" in lower or "软件" in text or "software" in lower，决定是否进入这个处理分支。
        return "AI应用、算力服务、软件平台"  # 返回当前函数的处理结果或页面要渲染的结构。
    if "生物" in text or "制药" in text or "pharma" in lower or "biotech" in lower:  # 判断 "生物" in text or "制药" in text or "pharma" in lower or "biotech" in lower，决定是否进入这个处理分支。
        return "创新药、CXO、医疗服务"  # 返回当前函数的处理结果或页面要渲染的结构。
    if "农业" in text or "agri" in lower:  # 判断 "农业" in text or "agri" in lower，决定是否进入这个处理分支。
        return "种业、农化、农机"  # 返回当前函数的处理结果或页面要渲染的结构。
    if "石油" in text or "油" in text or "energy" in lower or "oil" in lower:  # 判断 "石油" in text or "油" in text or "energy" in lower or "oil" in lower，决定是否进入这个处理分支。
        return "油气、煤化工、资源品"  # 返回当前函数的处理结果或页面要渲染的结构。
    if "国防" in text or "defense" in lower:  # 判断 "国防" in text or "defense" in lower，决定是否进入这个处理分支。
        return "军工装备、材料、电子元件"  # 返回当前函数的处理结果或页面要渲染的结构。
    if "中国资产" in text or "china" in lower or "adr" in lower or "yuan" in lower:  # 判断 "中国资产" in text or "china" in lower or "adr" in lower or "yuan" in lower，决定是否进入这个处理分支。
        return "中概互联、人民币资产、北向偏好"  # 返回当前函数的处理结果或页面要渲染的结构。
    return f"{text}相关A股链条"  # 返回当前函数的处理结果或页面要渲染的结构。


def _format_pct_change(value: Any) -> str:  # 定义 _format_pct_change 函数，把这段可复用处理逻辑集中封装。
    number = _safe_float(value, 0.0) # 设置 number，保存后续处理需要使用的值。
    return f"{number:+.2f}%"  # 返回当前函数的处理结果或页面要渲染的结构。


def _pick_mapping_rows(payload: dict[str, Any], positive: bool) -> list[dict[str, Any]]:  # 定义 _pick_mapping_rows 函数，把这段可复用处理逻辑集中封装。
    theme_key = "us_theme_winners" if positive else "us_theme_losers" # 设置 theme_key，保存后续处理需要使用的值。
    sector_key = "us_sector_winners" if positive else "us_sector_losers" # 设置 sector_key，保存后续处理需要使用的值。
    rows = payload.get(theme_key, []) or [] # 设置 rows，保存后续处理需要使用的值。
    if isinstance(rows, list) and rows:  # 判断 isinstance(rows, list) and rows，决定是否进入这个处理分支。
        return [row for row in rows if isinstance(row, dict)][:3 if positive else 2]  # 返回当前函数的处理结果或页面要渲染的结构。
    rows = payload.get(sector_key, []) or [] # 设置 rows，保存后续处理需要使用的值。
    if isinstance(rows, list):  # 判断 isinstance(rows, list)，决定是否进入这个处理分支。
        return [row for row in rows if isinstance(row, dict)][:3 if positive else 2]  # 返回当前函数的处理结果或页面要渲染的结构。
    return []  # 返回当前函数的处理结果或页面要渲染的结构。


def _fallback_us_close_report(  # 定义 _fallback_us_close_report 函数，把这段可复用处理逻辑集中封装。
    *,
    report_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    evidence: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    indices = payload.get("us_indices", []) or [] # 设置 indices，保存后续处理需要使用的值。
    rates = payload.get("rates", []) or [] # 设置 rates，保存后续处理需要使用的值。
    fx_rows = payload.get("fx", []) or [] # 设置 fx_rows，保存后续处理需要使用的值。
    pos_rows = _pick_mapping_rows(payload, True) # 设置 pos_rows，保存后续处理需要使用的值。
    neg_rows = _pick_mapping_rows(payload, False) # 设置 neg_rows，保存后续处理需要使用的值。
    stock_winners = [row for row in (payload.get("us_stock_winners", []) or []) if isinstance(row, dict)] # 设置 stock_winners，保存后续处理需要使用的值。
    stock_losers = [row for row in (payload.get("us_stock_losers", []) or []) if isinstance(row, dict)] # 设置 stock_losers，保存后续处理需要使用的值。

    up_count = sum(1 for row in indices if str((row or {}).get("status") or "") == "up") # 调用这行代码对应的处理能力，推进当前业务流程。
    down_count = sum(1 for row in indices if str((row or {}).get("status") or "") == "down") # 调用这行代码对应的处理能力，推进当前业务流程。
    us10y = next((row for row in rates if "美债10Y" in str((row or {}).get("name") or "")), None) # 从利率数据中找出美债10年期收益率，用来判断外部利率压力。
    usd_cny = fx_rows[0] if fx_rows else None # 设置 usd_cny，保存后续处理需要使用的值。

    macro_ids = _pick_close_report_evidence_ids(evidence, buckets=("macro",), limit=2) # 设置 macro_ids，保存后续处理需要使用的值。
    sector_ids = _pick_close_report_evidence_ids(evidence, buckets=("sector",), limit=2) # 设置 sector_ids，保存后续处理需要使用的值。
    stock_ids = _pick_close_report_evidence_ids(evidence, buckets=("stock",), limit=2) # 设置 stock_ids，保存后续处理需要使用的值。
    china_ids = _pick_close_report_evidence_ids(evidence, buckets=("china_asset",), limit=2) # 设置 china_ids，保存后续处理需要使用的值。

    if down_count > up_count and str((us10y or {}).get("status") or "") == "up":  # 判断 down_count > up_count and str((us10y or {}).get("status") or "") == "up"，决定是否进入这个处理分支。
        macro_text = "美股回落且美债收益率上行，外部宏观压力偏大，A股开盘需要防御风险偏好收缩"
    elif up_count > down_count and str((us10y or {}).get("status") or "") != "up":  # 判断 up_count > down_count and str((us10y or {}).get("status") or "") != "up"，决定是否进入这个处理分支。
        macro_text = "美股上涨且美债收益率未明显上行，外部风险偏暖，有利于A股开盘情绪修复"
    else:  # 处理上一个条件不成立时的备用逻辑。
        macro_text = "美股与利率信号分化，外部线索不一致，A股开盘更需要观察国内主线承接"

    macro_lines = [f"- {macro_text}{_format_close_report_evidence(macro_ids)}"] # 设置 macro_lines，保存后续处理需要使用的值。
    if us10y is not None:  # 判断 us10y is not None，决定是否进入这个处理分支。
        macro_lines.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            f"- 美债10Y 收于 {str(us10y.get('value') or '--')}，变化 {str(us10y.get('change') or '--')}，" # 组装美债收益率描述，用来说明利率对A股风险偏好的影响。
            f"它会影响A股成长风格和外资风险偏好{_format_close_report_evidence(macro_ids)}"
        )

    positive_lines: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for row in pos_rows[:3]:  # 遍历数据集合，逐项执行同一套处理逻辑。
        label = str(row.get("theme") or row.get("sector") or "").strip() # 设置 label，保存后续处理需要使用的值。
        leader_name = str(row.get("leader_name") or row.get("leaderName") or "").strip() # 设置 leader_name，保存后续处理需要使用的值。
        leader_ticker = str(row.get("leader_ticker") or row.get("leaderTicker") or "").strip() # 设置 leader_ticker，保存后续处理需要使用的值。
        leader_change = row.get("leader_change_pct") or row.get("leaderChangePct") or row.get("change_pct") or 0.0 # 设置 leader_change，保存后续处理需要使用的值。
        chain = _map_us_label_to_a_share_chain(label) # 设置 chain，保存后续处理需要使用的值。
        positive_lines.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            f"- {label} 在美股表现偏强，代表个股 {leader_name}({leader_ticker}) {_format_pct_change(leader_change)}，"
            f"A股可关注 {chain} 相关方向是否承接资金风险偏好"
            f"{_format_close_report_evidence(sector_ids)}" # 调用这行代码对应的处理能力，推进当前业务流程。
        )
    if not positive_lines:  # 判断 not positive_lines，决定是否进入这个处理分支。
        positive_lines.append(f"- 暂未发现清晰的美股领涨映射，A股正向方向先观察量能和主线延续{_format_close_report_evidence(sector_ids)}")

    negative_lines: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for row in neg_rows[:2]:  # 遍历数据集合，逐项执行同一套处理逻辑。
        label = str(row.get("theme") or row.get("sector") or "").strip() # 设置 label，保存后续处理需要使用的值。
        leader_name = str(row.get("leader_name") or row.get("leaderName") or "").strip() # 设置 leader_name，保存后续处理需要使用的值。
        leader_ticker = str(row.get("leader_ticker") or row.get("leaderTicker") or "").strip() # 设置 leader_ticker，保存后续处理需要使用的值。
        leader_change = row.get("leader_change_pct") or row.get("leaderChangePct") or row.get("change_pct") or 0.0 # 设置 leader_change，保存后续处理需要使用的值。
        chain = _map_us_label_to_a_share_chain(label) # 设置 chain，保存后续处理需要使用的值。
        negative_lines.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            f"- {label} 在美股表现偏弱，代表个股 {leader_name}({leader_ticker}) {_format_pct_change(leader_change)}，"
            f"A股相关 {chain} 方向需要留意开盘抛压和高位兑现"
            f"{_format_close_report_evidence(sector_ids)}" # 调用这行代码对应的处理能力，推进当前业务流程。
        )
    if not negative_lines:  # 判断 not negative_lines，决定是否进入这个处理分支。
        negative_lines.append(f"- 暂未发现清晰的美股领跌映射，A股风险方向重点观察高位股承接{_format_close_report_evidence(sector_ids)}")

    leader_lines: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_candidates = stock_winners[:1] + stock_losers[:1] # 设置 leader_candidates，保存后续处理需要使用的值。
    for row in leader_candidates:  # 遍历数据集合，逐项执行同一套处理逻辑。
        name = str(row.get("name") or "").strip() # 设置 name，保存后续处理需要使用的值。
        ticker = str(row.get("ticker") or "").strip() # 设置 ticker，保存后续处理需要使用的值。
        sector = str(row.get("sector") or "").strip() # 设置 sector，保存后续处理需要使用的值。
        themes = row.get("themes") or [] # 设置 themes，保存后续处理需要使用的值。
        label = " / ".join(str(item).strip() for item in themes if str(item).strip()) or sector # 设置 label，保存后续处理需要使用的值。
        chain = _map_us_label_to_a_share_chain(label or sector or name) # 设置 chain，保存后续处理需要使用的值。
        leader_lines.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            f"- {name}({ticker}) 隔夜波动 {_format_pct_change(row.get('change_pct'))}，" # 组装美股个股波动摘要，帮助映射到A股相关方向。
            f"对应 {chain} 方向，适合观察A股同类题材的竞价反馈"
            f"{_format_close_report_evidence(stock_ids)}" # 调用这行代码对应的处理能力，推进当前业务流程。
        )
    if not leader_lines:  # 判断 not leader_lines，决定是否进入这个处理分支。
        leader_lines.append(f"- 暂无足够强的美股个股线索，优先等待A股自身主线确认{_format_close_report_evidence(stock_ids)}")

    china_lines: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if usd_cny is not None:  # 判断 usd_cny is not None，决定是否进入这个处理分支。
        china_lines.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            f"- 离岸人民币 {str(usd_cny.get('name') or '美元/人民币')} 报 {str(usd_cny.get('value') or '--')}，" # 组装人民币汇率提示，说明汇率对A股开盘情绪的影响。
            f"变化 {str(usd_cny.get('change') or '--')}，会影响A股外资和权重资产开盘情绪"
            f"{_format_close_report_evidence(china_ids)}" # 调用这行代码对应的处理能力，推进当前业务流程。
        )
    else:  # 处理上一个条件不成立时的备用逻辑。
        china_lines.append(f"- 暂无明确人民币或中国资产线索，A股开盘更多依赖国内消息和盘前量能{_format_close_report_evidence(china_ids)}")

    watch_lines: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    first_positive = str((pos_rows[0] or {}).get("theme") or (pos_rows[0] or {}).get("sector") or "").strip() if pos_rows else "" # 设置 first_positive，保存后续处理需要使用的值。
    first_negative = str((neg_rows[0] or {}).get("theme") or (neg_rows[0] or {}).get("sector") or "").strip() if neg_rows else "" # 设置 first_negative，保存后续处理需要使用的值。
    if first_positive:  # 判断 first_positive，决定是否进入这个处理分支。
        watch_lines.append(f"- 看 {first_positive} 方向能否在A股竞价阶段获得资金确认")
    if first_negative:  # 判断 first_negative，决定是否进入这个处理分支。
        watch_lines.append(f"- 看 {first_negative} 方向是否出现低开修复或继续承压")
    watch_lines.append("- 若外围线索与A股主线冲突，以A股开盘量能和核心股反馈为准")

    lines = [ # 设置 lines，保存后续处理需要使用的值。
        f"## 美股收盘到A股开盘映射（{report_date}）",
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "> LongCat 未返回完整报告，以下为系统根据固定快照和证据自动生成的保底版本。",
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## 美股宏观线索",
        *macro_lines,
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## A股正向映射", # 定义报告中的正向映射章节标题。
        *positive_lines,
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## A股风险映射", # 定义报告中的风险映射章节标题。
        *negative_lines,
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## 美股个股线索",
        *leader_lines,
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## 人民币与中国资产",
        *china_lines,
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## 开盘观察", # 定义报告中的开盘观察章节标题。
        *watch_lines,
    ]
    return "\n".join(lines).strip()  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_fallback_us_close_report_payload(  # 定义 _build_fallback_us_close_report_payload 函数，把这段可复用处理逻辑集中封装。
    *,
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    evidence: list[dict[str, Any]] | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    now_bj = _now_bj() # 设置 now_bj，保存后续处理需要使用的值。
    report_date = _resolve_us_trade_date_from_payload(payload=payload, now_bj=now_bj) # 设置 report_date，保存后续处理需要使用的值。
    rows = [item for item in (evidence or []) if isinstance(item, dict)] # 设置 rows，保存后续处理需要使用的值。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "us_close_report": _fallback_us_close_report( # 调用这行代码对应的处理能力，推进当前业务流程。
            report_date=report_date, # 设置 report_date，保存后续处理需要使用的值。
            payload=payload, # 设置 payload，保存后续处理需要使用的值。
            evidence=rows, # 设置 evidence，保存后续处理需要使用的值。
        ),
        "us_close_report_generated_at": now_bj.strftime(_TIME_FMT), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_close_report_us_trade_date": report_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report_sources": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {
                "title": str(item.get("title") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "url": str(item.get("url") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "source": str(item.get("source") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "published_at": str(item.get("published_at") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
            for item in rows  # 遍历数据集合，逐项执行同一套处理逻辑。
        ],
    }


def _build_longcat_evidence_payload(evidence: list[dict[str, Any]]) -> list[dict[str, Any]]:  # 定义 _build_longcat_evidence_payload 函数，把这段可复用处理逻辑集中封装。
    built: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    total_chars = 0 # 设置 total_chars，保存后续处理需要使用的值。

    for idx, item in enumerate(evidence, start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        title = str(item.get("title") or "") # 设置 title，保存后续处理需要使用的值。
        url = str(item.get("url") or "") # 设置 url，保存后续处理需要使用的值。
        source = str(item.get("source") or "") # 设置 source，保存后续处理需要使用的值。
        published_at = str(item.get("published_at") or "") # 设置 published_at，保存后续处理需要使用的值。
        query = str(item.get("query") or "") # 设置 query，保存后续处理需要使用的值。
        snippet = str(item.get("snippet") or "") # 设置 snippet，保存后续处理需要使用的值。
        content = str(item.get("content") or "") # 设置 content，保存后续处理需要使用的值。
        raw_content = str(item.get("raw_content") or "") # 设置 raw_content，保存后续处理需要使用的值。

        primary_text = raw_content or content or snippet # 设置 primary_text，保存后续处理需要使用的值。
        if not primary_text:  # 判断 not primary_text，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

        remaining = LONGCAT_REPORT_TOTAL_EVIDENCE_MAX_CHARS - total_chars # 设置 remaining，保存后续处理需要使用的值。
        if remaining <= 0:  # 判断 remaining <= 0，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。

        per_source_cap = min(LONGCAT_REPORT_PER_SOURCE_MAX_CHARS, remaining) # 设置 per_source_cap，保存后续处理需要使用的值。
        if len(primary_text) > per_source_cap:  # 判断 len(primary_text) > per_source_cap，决定是否进入这个处理分支。
            primary_text = primary_text[:per_source_cap] # 设置 primary_text，保存后续处理需要使用的值。

        total_chars += len(primary_text) # 调用这行代码对应的处理能力，推进当前业务流程。
        built.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "id": idx, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "title": title, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source": source, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "published_at": published_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "url": url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "query": query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "snippet": snippet, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "full_text": primary_text, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )

    return built  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_fallback_us_close_report_payload(  # 定义 _build_fallback_us_close_report_payload 函数，把这段可复用处理逻辑集中封装。
    *,
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    evidence: list[dict[str, Any]] | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    now_bj = _now_bj() # 设置 now_bj，保存后续处理需要使用的值。
    report_date = _resolve_us_trade_date_from_payload(payload=payload, now_bj=now_bj) # 设置 report_date，保存后续处理需要使用的值。
    rows = [item for item in (evidence or []) if isinstance(item, dict)] # 设置 rows，保存后续处理需要使用的值。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "us_close_report": _fallback_us_close_report( # 调用这行代码对应的处理能力，推进当前业务流程。
            report_date=report_date, # 设置 report_date，保存后续处理需要使用的值。
            payload=payload, # 设置 payload，保存后续处理需要使用的值。
            evidence=rows, # 设置 evidence，保存后续处理需要使用的值。
        ),
        "us_close_report_generated_at": now_bj.strftime(_TIME_FMT), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_close_report_us_trade_date": report_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report_sources": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {
                "title": str(item.get("title") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "url": str(item.get("url") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "source": str(item.get("source") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "published_at": str(item.get("published_at") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
            for item in rows  # 遍历数据集合，逐项执行同一套处理逻辑。
        ],
    }


def _is_complete_close_report_text(text: str) -> bool:  # 定义 _is_complete_close_report_text 函数，把这段可复用处理逻辑集中封装。
    value = _repair_utf8_mojibake(str(text or "").strip()) # 设置 value，保存后续处理需要使用的值。
    if len(value) < 200:  # 判断 len(value) < 200，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    required_sections = ( # 设置 required_sections，保存后续处理需要使用的值。
        "美股宏观线索",
        "A股正向映射",
        "A股风险映射",
        "美股个股线索",
        "人民币与中国资产",
        "开盘观察",
    )
    hits = sum(1 for item in required_sections if item in value) # 设置 hits，保存后续处理需要使用的值。
    return hits >= 6  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_us_close_report_payload(  # 定义 _build_us_close_report_payload 函数，把这段可复用处理逻辑集中封装。
    *,
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    report_empty = { # 设置 report_empty，保存后续处理需要使用的值。
        "us_close_report": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report_generated_at": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report_us_trade_date": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report_sources": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    if not US_CLOSE_REPORT_ENABLED:  # 判断 not US_CLOSE_REPORT_ENABLED，决定是否进入这个处理分支。
        return report_empty  # 返回当前函数的处理结果或页面要渲染的结构。
    if not TAVILY_API_KEY:  # 判断 not TAVILY_API_KEY，决定是否进入这个处理分支。
        logger.info("us close report fallback: missing TAVILY_API_KEY")  # 记录运行日志，用于观察流程状态和排查问题。
        return _build_fallback_us_close_report_payload(  # 返回当前函数的处理结果或页面要渲染的结构。
            trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
            payload=payload, # 设置 payload，保存后续处理需要使用的值。
            evidence=[], # 设置 evidence，保存后续处理需要使用的值。
        )

    now_bj = _now_bj() # 设置 now_bj，保存后续处理需要使用的值。
    report_date = _resolve_us_trade_date_from_payload(payload=payload, now_bj=now_bj) # 设置 report_date，保存后续处理需要使用的值。
    evidence, query_plan = _collect_tavily_evidence_for_close_report( # 调用这行代码对应的处理能力，推进当前业务流程。
        report_date=report_date, # 设置 report_date，保存后续处理需要使用的值。
        trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
        payload=payload, # 设置 payload，保存后续处理需要使用的值。
    )
    if not evidence:  # 判断 not evidence，决定是否进入这个处理分支。
        logger.warning("us close report fallback without evidence report_date=%s", report_date)  # 记录运行日志，用于观察流程状态和排查问题。
        return _build_fallback_us_close_report_payload(  # 返回当前函数的处理结果或页面要渲染的结构。
            trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
            payload=payload, # 设置 payload，保存后续处理需要使用的值。
            evidence=[], # 设置 evidence，保存后续处理需要使用的值。
        )

    sources = [ # 设置 sources，保存后续处理需要使用的值。
        {
            "title": str(item.get("title") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            "url": str(item.get("url") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            "source": str(item.get("source") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            "published_at": str(item.get("published_at") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        }
        for item in evidence  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]

    if not LONGCAT_API_KEY:  # 判断 not LONGCAT_API_KEY，决定是否进入这个处理分支。
        return _build_fallback_us_close_report_payload(  # 返回当前函数的处理结果或页面要渲染的结构。
            trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
            payload=payload, # 设置 payload，保存后续处理需要使用的值。
            evidence=evidence, # 设置 evidence，保存后续处理需要使用的值。
        )

    snapshot = _build_close_report_snapshot(payload) # 设置 snapshot，保存后续处理需要使用的值。
    evidence_payload = _build_longcat_evidence_payload(evidence) # 设置 evidence_payload，保存后续处理需要使用的值。
    if not evidence_payload:  # 判断 not evidence_payload，决定是否进入这个处理分支。
        logger.warning("us close report fallback: evidence text empty report_date=%s", report_date)  # 记录运行日志，用于观察流程状态和排查问题。
        return _build_fallback_us_close_report_payload(  # 返回当前函数的处理结果或页面要渲染的结构。
            trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
            payload=payload, # 设置 payload，保存后续处理需要使用的值。
            evidence=evidence, # 设置 evidence，保存后续处理需要使用的值。
        )

    system_prompt = ( # 设置 system_prompt，保存后续处理需要使用的值。
        "You are a cross-market strategist writing a US close to next A-share mapping report. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "You must rely only on the provided structured snapshot and searched evidence. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Do not invent catalysts, sectors, companies, or market narratives. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Start with a concise recap of the prior US session, then explain the next A-share open. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Output concise Chinese Markdown." # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    user_payload = { # 设置 user_payload，保存后续处理需要使用的值。
        "task": "Generate a next A-share mapping report from the latest US close.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "rules": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "Write in Chinese.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "Do not use or mention any pre-supplied overseas flash headlines.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "Every actionable conclusion must carry evidence ids such as [#1,#3].", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "Begin with a factual yesterday-US-market recap, then transition to A-share mapping.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "Explicitly mention the strongest sectors, weakest sectors, strongest industries, and weakest industries from the fixed snapshot.", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "If evidence is weak, explicitly say 证据不足 and lower the certainty.", # 要求模型在证据不足时降低结论确定性，避免编造。
            "Do not give investment advice, target prices, or certainty language such as 必涨/确定.", # 限制模型输出投资建议和确定性表述。
            "Use exactly these sections: 美股宏观线索, A股正向映射, A股风险映射, 美股个股线索, 人民币与中国资产, 开盘观察.",
            "In A股正向映射 give at most 3 directions. In A股风险映射 give at most 2 directions.", # 控制映射方向数量，避免报告过长。
            "Each mapping item must include 催化因素, A股方向 and 证据编号.", # 要求每条映射都带上原因、方向和证据。
            "In A股正向映射 and A股风险映射 explain what likely drove the move using the searched evidence.",
        ],
        "input": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "a_share_trade_date": trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_trade_date": report_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "snapshot": snapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "query_plan": query_plan, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "evidence": evidence_payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
    }

    req_payload = { # 设置 req_payload，保存后续处理需要使用的值。
        "model": LONGCAT_MODEL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "temperature": 0.05, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "max_tokens": LONGCAT_REPORT_MAX_TOKENS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "messages": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {"role": "system", "content": system_prompt}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)}, # 调用这行代码对应的处理能力，推进当前业务流程。
        ],
    }

    report_text = "" # 设置 report_text，保存后续处理需要使用的值。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        longcat_payload = _call_longcat_chat(req_payload, prefer_stream=True) # 设置 longcat_payload，保存后续处理需要使用的值。
        report_text = _extract_longcat_content(longcat_payload) # 设置 report_text，保存后续处理需要使用的值。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("us close report longcat failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。

    if not report_text or not _is_complete_close_report_text(report_text):  # 判断 not report_text or not _is_complete_close_report_text(report_text)，决定是否进入这个处理分支。
        if report_text:  # 判断 report_text，决定是否进入这个处理分支。
            logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                "us close report longcat returned incomplete content report_date=%s length=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                report_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                len(report_text), # 调用这行代码对应的处理能力，推进当前业务流程。
            )
        return _build_fallback_us_close_report_payload(  # 返回当前函数的处理结果或页面要渲染的结构。
            trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
            payload=payload, # 设置 payload，保存后续处理需要使用的值。
            evidence=evidence, # 设置 evidence，保存后续处理需要使用的值。
        )

    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "us_close_report": report_text[:12000], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report_generated_at": now_bj.strftime(_TIME_FMT), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_close_report_us_trade_date": report_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report_sources": sources, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


async def _fetch_headlines(limit: int = HEADLINE_LIMIT) -> list[str]:  # 定义 _fetch_headlines 函数，把这段可复用处理逻辑集中封装。
    for source_id in HEADLINE_SOURCE_IDS:  # 遍历数据集合，逐项执行同一套处理逻辑。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            feed = await fetch_feed(source_id=source_id, count=limit) # 设置 feed，保存后续处理需要使用的值。
            titles = [str(item.get("title") or "").strip() for item in feed.get("items", [])] # 设置 titles，保存后续处理需要使用的值。
            cleaned = [title for title in titles if title] # 设置 cleaned，保存后续处理需要使用的值。
            if cleaned:  # 判断 cleaned，决定是否进入这个处理分支。
                return cleaned[:limit]  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("fetch external headlines failed source=%s error=%s", source_id, exc)  # 记录运行日志，用于观察流程状态和排查问题。
    return []  # 返回当前函数的处理结果或页面要渲染的结构。


def _should_refresh_snapshot(  # 定义 _should_refresh_snapshot 函数，把这段可复用处理逻辑集中封装。
    *,
    row: ExternalWindSnapshot | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    now_bj: datetime, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    force: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[bool, bool]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    final_now = _in_final_window(now_bj) # 设置 final_now，保存后续处理需要使用的值。
    if force:  # 判断 force，决定是否进入这个处理分支。
        return True, final_now  # 返回当前函数的处理结果或页面要渲染的结构。
    if row is None:  # 判断 row is None，决定是否进入这个处理分支。
        return True, final_now  # 返回当前函数的处理结果或页面要渲染的结构。

    if final_now and not bool(row.finalized):  # 判断 final_now and not bool(row.finalized)，决定是否进入这个处理分支。
        return True, True  # 返回当前函数的处理结果或页面要渲染的结构。

    if not _in_collection_window(now_bj):  # 判断 not _in_collection_window(now_bj)，决定是否进入这个处理分支。
        return False, bool(row.finalized)  # 返回当前函数的处理结果或页面要渲染的结构。

    last_dt = _parse_datetime(row.updated_at) # 设置 last_dt，保存后续处理需要使用的值。
    if last_dt is None:  # 判断 last_dt is None，决定是否进入这个处理分支。
        return True, final_now  # 返回当前函数的处理结果或页面要渲染的结构。
    elapsed = (now_bj - last_dt).total_seconds() # 设置 elapsed，保存后续处理需要使用的值。
    if elapsed >= EXTERNAL_REFRESH_INTERVAL_SECONDS:  # 判断 elapsed >= EXTERNAL_REFRESH_INTERVAL_SECONDS，决定是否进入这个处理分支。
        return True, final_now  # 返回当前函数的处理结果或页面要渲染的结构。
    return False, bool(row.finalized)  # 返回当前函数的处理结果或页面要渲染的结构。


async def _refresh_and_persist_snapshot(  # 定义 _refresh_and_persist_snapshot 函数，把这段可复用处理逻辑集中封装。
    *,
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    finalize: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    view_mode: str = VIEW_MODE_PREP, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    headlines = await _fetch_headlines(limit=HEADLINE_LIMIT) # 设置 headlines，保存后续处理需要使用的值。
    payload = await asyncio.to_thread(_collect_external_signals_sync, headlines) # 设置 payload，保存后续处理需要使用的值。
    if finalize:  # 判断 finalize，决定是否进入这个处理分支。
        report_payload = await asyncio.to_thread( # 设置 report_payload，保存后续处理需要使用的值。
            _build_us_close_report_payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
            payload=payload, # 设置 payload，保存后续处理需要使用的值。
        )
        payload.update(report_payload) # 调用这行代码对应的处理能力，推进当前业务流程。
    now_bj = _now_bj() # 设置 now_bj，保存后续处理需要使用的值。
    reference_phase, reference_label = _build_reference_meta( # 调用这行代码对应的处理能力，推进当前业务流程。
        view_mode=view_mode, # 设置 view_mode，保存后续处理需要使用的值。
        target_trade_date=trade_date, # 设置 target_trade_date，保存后续处理需要使用的值。
        finalized=finalize, # 设置 finalized，保存后续处理需要使用的值。
        now_bj=now_bj, # 设置 now_bj，保存后续处理需要使用的值。
    )
    merged = _with_payload_meta( # 设置 merged，保存后续处理需要使用的值。
        payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
        finalized=finalize, # 设置 finalized，保存后续处理需要使用的值。
        view_mode=view_mode, # 设置 view_mode，保存后续处理需要使用的值。
        reference_phase=reference_phase, # 设置 reference_phase，保存后续处理需要使用的值。
        reference_label=reference_label, # 设置 reference_label，保存后续处理需要使用的值。
    )
    if finalize:  # 判断 finalize，决定是否进入这个处理分支。
        merged["final_sync_at"] = str(merged.get("as_of") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
    _persist_snapshot(trade_date=trade_date, payload=merged, finalized=finalize) # 调用这行代码对应的处理能力，推进当前业务流程。
    return merged  # 返回当前函数的处理结果或页面要渲染的结构。


def _cache_get(trade_date: str) -> dict[str, Any] | None:  # 定义 _cache_get 函数，把这段可复用处理逻辑集中封装。
    now = time.time() # 设置 now，保存后续处理需要使用的值。
    expire = _cache_expire_at.get(trade_date, 0.0) # 设置 expire，保存后续处理需要使用的值。
    if now < expire and trade_date in _cache_payload:  # 判断 now < expire and trade_date in _cache_payload，决定是否进入这个处理分支。
        payload = _cache_payload[trade_date] # 设置 payload，保存后续处理需要使用的值。
        if _is_sina_snapshot_payload(payload):  # 判断 _is_sina_snapshot_payload(payload)，决定是否进入这个处理分支。
            return payload  # 返回当前函数的处理结果或页面要渲染的结构。
        _cache_payload.pop(trade_date, None) # 调用这行代码对应的处理能力，推进当前业务流程。
        _cache_expire_at.pop(trade_date, None) # 调用这行代码对应的处理能力，推进当前业务流程。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


def _cache_set(trade_date: str, payload: dict[str, Any]) -> None:  # 定义 _cache_set 函数，把这段可复用处理逻辑集中封装。
    _cache_payload[trade_date] = payload # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _cache_expire_at[trade_date] = time.time() + EXTERNAL_CACHE_TTL_SECONDS # 调用这行代码对应的处理能力，推进当前业务流程。


async def _maybe_materialize_close_report(  # 定义 _maybe_materialize_close_report 函数，把这段可复用处理逻辑集中封装。
    *,
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    finalized: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    view_mode: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reference_phase: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not isinstance(payload, dict):  # 判断 not isinstance(payload, dict)，决定是否进入这个处理分支。
        return payload  # 返回当前函数的处理结果或页面要渲染的结构。
    if str(payload.get("us_close_report") or "").strip():  # 判断 str(payload.get("us_close_report") or "").strip()，决定是否进入这个处理分支。
        return payload  # 返回当前函数的处理结果或页面要渲染的结构。
    if not payload.get("us_indices"):  # 判断 not payload.get("us_indices")，决定是否进入这个处理分支。
        return payload  # 返回当前函数的处理结果或页面要渲染的结构。

    merged = dict(payload) # 设置 merged，保存后续处理需要使用的值。
    merged.update( # 调用这行代码对应的处理能力，推进当前业务流程。
        _build_fallback_us_close_report_payload( # 调用这行代码对应的处理能力，推进当前业务流程。
            trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
            payload=payload, # 设置 payload，保存后续处理需要使用的值。
            evidence=[], # 设置 evidence，保存后续处理需要使用的值。
        )
    )
    _persist_snapshot(trade_date=trade_date, payload=merged, finalized=finalized) # 调用这行代码对应的处理能力，推进当前业务流程。
    _cache_set(trade_date, merged) # 调用这行代码对应的处理能力，推进当前业务流程。

    if not TAVILY_API_KEY:  # 判断 not TAVILY_API_KEY，决定是否进入这个处理分支。
        return merged  # 返回当前函数的处理结果或页面要渲染的结构。
    if finalized:  # 判断 finalized，决定是否进入这个处理分支。
        should_generate = True # 设置 should_generate，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        should_generate = view_mode == VIEW_MODE_PREP and reference_phase == "previous_us_close" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not should_generate:  # 判断 not should_generate，决定是否进入这个处理分支。
        return merged  # 返回当前函数的处理结果或页面要渲染的结构。

    with _close_report_jobs_lock: # 打开上下文资源，并在代码块结束后自动清理。
        if trade_date in _close_report_jobs_inflight:  # 判断 trade_date in _close_report_jobs_inflight，决定是否进入这个处理分支。
            return merged  # 返回当前函数的处理结果或页面要渲染的结构。
        _close_report_jobs_inflight.add(trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。

    snapshot_payload = dict(merged) # 设置 snapshot_payload，保存后续处理需要使用的值。

    async def _runner() -> None:  # 定义 _runner 函数，把这段可复用处理逻辑集中封装。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            report_payload = await asyncio.to_thread( # 设置 report_payload，保存后续处理需要使用的值。
                _build_us_close_report_payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
                payload=snapshot_payload, # 设置 payload，保存后续处理需要使用的值。
            )
            if not str(report_payload.get("us_close_report") or "").strip():  # 判断 not str(report_payload.get("us_close_report") or "").strip()，决定是否进入这个处理分支。
                return # 返回计算或组装后的结果，交给调用方继续使用。
            merged = dict(snapshot_payload) # 设置 merged，保存后续处理需要使用的值。
            merged.update(report_payload) # 调用这行代码对应的处理能力，推进当前业务流程。
            _persist_snapshot(trade_date=trade_date, payload=merged, finalized=finalized) # 调用这行代码对应的处理能力，推进当前业务流程。
            _cache_set(trade_date, merged) # 调用这行代码对应的处理能力，推进当前业务流程。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("materialize close report failed date=%s error=%s", trade_date, exc)  # 记录运行日志，用于观察流程状态和排查问题。
        finally:  # 无论成功还是失败都执行这里的收尾逻辑。
            with _close_report_jobs_lock: # 打开上下文资源，并在代码块结束后自动清理。
                _close_report_jobs_inflight.discard(trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        asyncio.create_task(_runner()) # 调用这行代码对应的处理能力，推进当前业务流程。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        with _close_report_jobs_lock: # 打开上下文资源，并在代码块结束后自动清理。
            _close_report_jobs_inflight.discard(trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        return merged  # 返回当前函数的处理结果或页面要渲染的结构。
    return merged  # 返回当前函数的处理结果或页面要渲染的结构。


async def get_external_wind(  # 定义 get_external_wind 函数，把这段可复用处理逻辑集中封装。
    *,
    requested_date: str | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    force: bool = False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    view_mode: str | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Get external market signals.

    Storage strategy: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    - One row per A-share trade date, always overwritten by latest capture. # 执行当前语句，完成该位置对应的数据处理或流程控制。
    - Historical queries only read stored data. # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """
    _cleanup_legacy_snapshots_once() # 调用这行代码对应的处理能力，推进当前业务流程。

    now_bj = _now_bj() # 设置 now_bj，保存后续处理需要使用的值。
    resolved_view_mode = _normalize_view_mode(view_mode) # 设置 resolved_view_mode，保存后续处理需要使用的值。
    target_trade_date = _normalize_requested_trade_date( # 设置 target_trade_date，保存后续处理需要使用的值。
        requested_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        view_mode=resolved_view_mode, # 设置 view_mode，保存后续处理需要使用的值。
    )
    live_prep_target = _resolve_live_prep_trade_date(now_bj) # 设置 live_prep_target，保存后续处理需要使用的值。
    history_mode = resolved_view_mode == VIEW_MODE_REVIEW or target_trade_date != live_prep_target # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reference_phase, reference_label = _build_reference_meta( # 调用这行代码对应的处理能力，推进当前业务流程。
        view_mode=resolved_view_mode, # 设置 view_mode，保存后续处理需要使用的值。
        target_trade_date=target_trade_date, # 设置 target_trade_date，保存后续处理需要使用的值。
        finalized=False, # 设置 finalized，保存后续处理需要使用的值。
        now_bj=now_bj, # 设置 now_bj，保存后续处理需要使用的值。
    )

    if history_mode:  # 判断 history_mode，决定是否进入这个处理分支。
        row, payload = _load_snapshot(target_trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        if payload is None or not _is_sina_snapshot_payload(payload):  # 判断 payload is None or not _is_sina_snapshot_payload(payload)，决定是否进入这个处理分支。
            return _empty_payload(  # 返回当前函数的处理结果或页面要渲染的结构。
                target_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                finalized=True, # 设置 finalized，保存后续处理需要使用的值。
                view_mode=resolved_view_mode, # 设置 view_mode，保存后续处理需要使用的值。
                reference_phase=reference_phase, # 设置 reference_phase，保存后续处理需要使用的值。
                reference_label=reference_label, # 设置 reference_label，保存后续处理需要使用的值。
            )
        merged = _with_payload_meta( # 设置 merged，保存后续处理需要使用的值。
            payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            trade_date=target_trade_date, # 设置 trade_date，保存后续处理需要使用的值。
            finalized=bool(row.finalized) if row else True, # 设置 finalized，保存后续处理需要使用的值。
            view_mode=resolved_view_mode, # 设置 view_mode，保存后续处理需要使用的值。
            reference_phase=reference_phase, # 设置 reference_phase，保存后续处理需要使用的值。
            reference_label=reference_label, # 设置 reference_label，保存后续处理需要使用的值。
        )
        return await _maybe_materialize_close_report(  # 返回当前函数的处理结果或页面要渲染的结构。
            trade_date=target_trade_date, # 设置 trade_date，保存后续处理需要使用的值。
            payload=merged, # 设置 payload，保存后续处理需要使用的值。
            finalized=bool(row.finalized) if row else True, # 设置 finalized，保存后续处理需要使用的值。
            view_mode=resolved_view_mode, # 设置 view_mode，保存后续处理需要使用的值。
            reference_phase=reference_phase, # 设置 reference_phase，保存后续处理需要使用的值。
        )

    async with _cache_lock: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if not force:  # 判断 not force，决定是否进入这个处理分支。
            cached = _cache_get(target_trade_date) # 设置 cached，保存后续处理需要使用的值。
            if cached is not None:  # 判断 cached is not None，决定是否进入这个处理分支。
                cached_finalized = bool(cached.get("finalized")) if isinstance(cached, dict) else False # 设置 cached_finalized，保存后续处理需要使用的值。
                cached_phase, cached_label = _build_reference_meta( # 调用这行代码对应的处理能力，推进当前业务流程。
                    view_mode=resolved_view_mode, # 设置 view_mode，保存后续处理需要使用的值。
                    target_trade_date=target_trade_date, # 设置 target_trade_date，保存后续处理需要使用的值。
                    finalized=cached_finalized, # 设置 finalized，保存后续处理需要使用的值。
                    now_bj=now_bj, # 设置 now_bj，保存后续处理需要使用的值。
                )
                merged = _with_payload_meta( # 设置 merged，保存后续处理需要使用的值。
                    cached, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    trade_date=target_trade_date, # 设置 trade_date，保存后续处理需要使用的值。
                    finalized=cached_finalized, # 设置 finalized，保存后续处理需要使用的值。
                    view_mode=resolved_view_mode, # 设置 view_mode，保存后续处理需要使用的值。
                    reference_phase=cached_phase, # 设置 reference_phase，保存后续处理需要使用的值。
                    reference_label=cached_label, # 设置 reference_label，保存后续处理需要使用的值。
                )
                merged = await _maybe_materialize_close_report( # 设置 merged，保存后续处理需要使用的值。
                    trade_date=target_trade_date, # 设置 trade_date，保存后续处理需要使用的值。
                    payload=merged, # 设置 payload，保存后续处理需要使用的值。
                    finalized=cached_finalized, # 设置 finalized，保存后续处理需要使用的值。
                    view_mode=resolved_view_mode, # 设置 view_mode，保存后续处理需要使用的值。
                    reference_phase=cached_phase, # 设置 reference_phase，保存后续处理需要使用的值。
                )
                _cache_set(target_trade_date, merged) # 调用这行代码对应的处理能力，推进当前业务流程。
                return merged  # 返回当前函数的处理结果或页面要渲染的结构。

        row, payload = _load_snapshot(target_trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        payload_valid = _is_sina_snapshot_payload(payload) # 设置 payload_valid，保存后续处理需要使用的值。
        if payload is not None and not payload_valid:  # 判断 payload is not None and not payload_valid，决定是否进入这个处理分支。
            payload = None # 设置 payload，保存后续处理需要使用的值。
            row = None # 设置 row，保存后续处理需要使用的值。

        should_refresh, finalize_flag = _should_refresh_snapshot( # 调用这行代码对应的处理能力，推进当前业务流程。
            row=row, # 设置 row，保存后续处理需要使用的值。
            now_bj=now_bj, # 设置 now_bj，保存后续处理需要使用的值。
            force=force, # 设置 force，保存后续处理需要使用的值。
        )

        if not should_refresh and payload is not None:  # 判断 not should_refresh and payload is not None，决定是否进入这个处理分支。
            payload_finalized = bool(row.finalized) if row else False # 设置 payload_finalized，保存后续处理需要使用的值。
            payload_phase, payload_label = _build_reference_meta( # 调用这行代码对应的处理能力，推进当前业务流程。
                view_mode=resolved_view_mode, # 设置 view_mode，保存后续处理需要使用的值。
                target_trade_date=target_trade_date, # 设置 target_trade_date，保存后续处理需要使用的值。
                finalized=payload_finalized, # 设置 finalized，保存后续处理需要使用的值。
                now_bj=now_bj, # 设置 now_bj，保存后续处理需要使用的值。
            )
            merged = _with_payload_meta( # 设置 merged，保存后续处理需要使用的值。
                payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                trade_date=target_trade_date, # 设置 trade_date，保存后续处理需要使用的值。
                finalized=payload_finalized, # 设置 finalized，保存后续处理需要使用的值。
                view_mode=resolved_view_mode, # 设置 view_mode，保存后续处理需要使用的值。
                reference_phase=payload_phase, # 设置 reference_phase，保存后续处理需要使用的值。
                reference_label=payload_label, # 设置 reference_label，保存后续处理需要使用的值。
            )
            merged = await _maybe_materialize_close_report( # 设置 merged，保存后续处理需要使用的值。
                trade_date=target_trade_date, # 设置 trade_date，保存后续处理需要使用的值。
                payload=merged, # 设置 payload，保存后续处理需要使用的值。
                finalized=payload_finalized, # 设置 finalized，保存后续处理需要使用的值。
                view_mode=resolved_view_mode, # 设置 view_mode，保存后续处理需要使用的值。
                reference_phase=payload_phase, # 设置 reference_phase，保存后续处理需要使用的值。
            )
            _cache_set(target_trade_date, merged) # 调用这行代码对应的处理能力，推进当前业务流程。
            return merged  # 返回当前函数的处理结果或页面要渲染的结构。

        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            merged = await _refresh_and_persist_snapshot( # 设置 merged，保存后续处理需要使用的值。
                trade_date=target_trade_date, # 设置 trade_date，保存后续处理需要使用的值。
                finalize=finalize_flag, # 设置 finalize，保存后续处理需要使用的值。
                view_mode=resolved_view_mode, # 设置 view_mode，保存后续处理需要使用的值。
            )
            merged = await _maybe_materialize_close_report( # 设置 merged，保存后续处理需要使用的值。
                trade_date=target_trade_date, # 设置 trade_date，保存后续处理需要使用的值。
                payload=merged, # 设置 payload，保存后续处理需要使用的值。
                finalized=bool(merged.get("finalized")), # 设置 finalized，保存后续处理需要使用的值。
                view_mode=resolved_view_mode, # 设置 view_mode，保存后续处理需要使用的值。
                reference_phase=str(merged.get("reference_phase") or reference_phase), # 设置 reference_phase，保存后续处理需要使用的值。
            )
            _cache_set(target_trade_date, merged) # 调用这行代码对应的处理能力，推进当前业务流程。
            return _with_payload_meta(  # 返回当前函数的处理结果或页面要渲染的结构。
                merged, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                trade_date=target_trade_date, # 设置 trade_date，保存后续处理需要使用的值。
                finalized=bool(merged.get("finalized")), # 设置 finalized，保存后续处理需要使用的值。
                view_mode=resolved_view_mode, # 设置 view_mode，保存后续处理需要使用的值。
                reference_phase=str(merged.get("reference_phase") or reference_phase), # 设置 reference_phase，保存后续处理需要使用的值。
                reference_label=str(merged.get("reference_label") or reference_label), # 设置 reference_label，保存后续处理需要使用的值。
            )
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("refresh external wind failed date=%s error=%s", target_trade_date, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            if payload is not None and _is_sina_snapshot_payload(payload):  # 判断 payload is not None and _is_sina_snapshot_payload(payload)，决定是否进入这个处理分支。
                payload_finalized = bool(row.finalized) if row else False # 设置 payload_finalized，保存后续处理需要使用的值。
                payload_phase, payload_label = _build_reference_meta( # 调用这行代码对应的处理能力，推进当前业务流程。
                    view_mode=resolved_view_mode, # 设置 view_mode，保存后续处理需要使用的值。
                    target_trade_date=target_trade_date, # 设置 target_trade_date，保存后续处理需要使用的值。
                    finalized=payload_finalized, # 设置 finalized，保存后续处理需要使用的值。
                    now_bj=now_bj, # 设置 now_bj，保存后续处理需要使用的值。
                )
                merged = _with_payload_meta( # 设置 merged，保存后续处理需要使用的值。
                    payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    trade_date=target_trade_date, # 设置 trade_date，保存后续处理需要使用的值。
                    finalized=payload_finalized, # 设置 finalized，保存后续处理需要使用的值。
                    view_mode=resolved_view_mode, # 设置 view_mode，保存后续处理需要使用的值。
                    reference_phase=payload_phase, # 设置 reference_phase，保存后续处理需要使用的值。
                    reference_label=payload_label, # 设置 reference_label，保存后续处理需要使用的值。
                )
                merged = await _maybe_materialize_close_report( # 设置 merged，保存后续处理需要使用的值。
                    trade_date=target_trade_date, # 设置 trade_date，保存后续处理需要使用的值。
                    payload=merged, # 设置 payload，保存后续处理需要使用的值。
                    finalized=payload_finalized, # 设置 finalized，保存后续处理需要使用的值。
                    view_mode=resolved_view_mode, # 设置 view_mode，保存后续处理需要使用的值。
                    reference_phase=payload_phase, # 设置 reference_phase，保存后续处理需要使用的值。
                )
                _cache_set(target_trade_date, merged) # 调用这行代码对应的处理能力，推进当前业务流程。
                return merged  # 返回当前函数的处理结果或页面要渲染的结构。
            fallback = _empty_payload( # 设置 fallback，保存后续处理需要使用的值。
                target_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                finalized=False, # 设置 finalized，保存后续处理需要使用的值。
                view_mode=resolved_view_mode, # 设置 view_mode，保存后续处理需要使用的值。
                reference_phase=reference_phase, # 设置 reference_phase，保存后续处理需要使用的值。
                reference_label=reference_label, # 设置 reference_label，保存后续处理需要使用的值。
            )
            _cache_set(target_trade_date, fallback) # 调用这行代码对应的处理能力，推进当前业务流程。
            return fallback  # 返回当前函数的处理结果或页面要渲染的结构。


async def refresh_external_wind_for_cycle_if_needed() -> dict[str, Any] | None:  # 定义 refresh_external_wind_for_cycle_if_needed 函数，把这段可复用处理逻辑集中封装。
    """Hourly refresh driver for background loop.

    Window: from US open (Beijing night) to A-share auction cutoff. # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """
    now_bj = _now_bj() # 设置 now_bj，保存后续处理需要使用的值。
    if not _in_collection_window(now_bj):  # 判断 not _in_collection_window(now_bj)，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    trade_date = _resolve_refresh_target_trade_date(now_bj) # 设置 trade_date，保存后续处理需要使用的值。
    if not trade_date:  # 判断 not trade_date，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    if not is_trade_day(trade_date):  # 判断 not is_trade_day(trade_date)，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    return await get_external_wind(  # 返回当前函数的处理结果或页面要渲染的结构。
        requested_date=trade_date, # 设置 requested_date，保存后续处理需要使用的值。
        force=False, # 设置 force，保存后续处理需要使用的值。
        view_mode=VIEW_MODE_PREP, # 设置 view_mode，保存后续处理需要使用的值。
    )
