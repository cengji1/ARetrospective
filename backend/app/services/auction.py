"""
文件说明：集合竞价业务服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import math  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。
import time  # 导入依赖模块或业务对象，供后续代码使用。
from dataclasses import dataclass, field  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime, time as dt_time  # 导入依赖模块或业务对象，供后续代码使用。
from decimal import Decimal, ROUND_HALF_UP  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Any, Callable  # 导入依赖模块或业务对象，供后续代码使用。

import akshare as ak  # 导入依赖模块或业务对象，供后续代码使用。
import pandas as pd  # 导入依赖模块或业务对象，供后续代码使用。
import requests  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, select  # 导入依赖模块或业务对象，供后续代码使用。

from app import config as app_config  # 导入依赖模块或业务对象，供后续代码使用。
from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.responses import (  # 导入依赖模块或业务对象，供后续代码使用。
    AuctionOverviewResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    AuctionPoolSummaryResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    AuctionSectorRowResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    AuctionSnapshotResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    AuctionStockRowResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.models.tables import AuctionSnapshotCache, DailyFried, DailyLimitUp, TradeCalendar  # 导入依赖模块或业务对象，供后续代码使用。
from app.utils.date_utils import (  # 导入依赖模块或业务对象，供后续代码使用。
    get_next_trade_day, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    get_prev_trade_day, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    is_intraday_session_window, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    is_trade_day, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    resolve_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)

logger = logging.getLogger("service.auction") # 设置 logger，保存后续处理需要使用的值。

TAG_LIMIT_UP = "yesterday_limitup" # 设置 TAG_LIMIT_UP，保存后续处理需要使用的值。
TAG_FIRED = "yesterday_fried" # 设置 TAG_FIRED，保存后续处理需要使用的值。
TAG_BROKEN = "yesterday_broken" # 设置 TAG_BROKEN，保存后续处理需要使用的值。
TAG_PRIORITY: tuple[str, ...] = (TAG_LIMIT_UP, TAG_FIRED, TAG_BROKEN) # 执行当前语句，完成该位置对应的数据处理或流程控制。
TAG_LABELS: dict[str, str] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
    TAG_LIMIT_UP: "昨日涨停", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    TAG_FIRED: "昨日涨停炸板", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    TAG_BROKEN: "昨日断板", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
DEFAULT_SECTOR_NAME = "其他" # 设置 DEFAULT_SECTOR_NAME，保存后续处理需要使用的值。
GARBLED_DEFAULT_SECTOR = "其他" # 设置 GARBLED_DEFAULT_SECTOR，保存后续处理需要使用的值。

CN_CODE = "\u4ee3\u7801" # 设置 CN_CODE，保存后续处理需要使用的值。
CN_NAME = "\u540d\u79f0" # 设置 CN_NAME，保存后续处理需要使用的值。
CN_LAST = "\u6700\u65b0\u4ef7" # 设置 CN_LAST，保存后续处理需要使用的值。
CN_PCT = "\u6da8\u8dcc\u5e45" # 设置 CN_PCT，保存后续处理需要使用的值。
CN_OPEN = "\u4eca\u5f00" # 设置 CN_OPEN，保存后续处理需要使用的值。
CN_HIGH = "\u6700\u9ad8" # 设置 CN_HIGH，保存后续处理需要使用的值。
CN_PRE_CLOSE = "\u6628\u6536" # 设置 CN_PRE_CLOSE，保存后续处理需要使用的值。
CN_TURNOVER = "\u6362\u624b\u7387" # 设置 CN_TURNOVER，保存后续处理需要使用的值。
CN_AMOUNT = "\u6210\u4ea4\u989d" # 设置 CN_AMOUNT，保存后续处理需要使用的值。
CN_VOLUME = "\u6210\u4ea4\u91cf" # 设置 CN_VOLUME，保存后续处理需要使用的值。
CN_TIME = "\u65f6\u95f4" # 设置 CN_TIME，保存后续处理需要使用的值。
CN_CLOSE = "\u6536\u76d8" # 设置 CN_CLOSE，保存后续处理需要使用的值。

CACHE_MODE_LIVE = "live" # 设置 CACHE_MODE_LIVE，保存后续处理需要使用的值。
CACHE_MODE_PREP = "prep" # 设置 CACHE_MODE_PREP，保存后续处理需要使用的值。
TX_DAILY_URL = "https://proxy.finance.qq.com/ifzqgtimg/appstock/app/newfqkline/get" # 设置 TX_DAILY_URL，保存后续处理需要使用的值。
TX_HEADERS = { # 设置 TX_HEADERS，保存后续处理需要使用的值。
    "User-Agent": "Mozilla/5.0", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "Referer": "https://gu.qq.com/", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
SINA_HQ_URL = "https://hq.sinajs.cn/list=" # 设置 SINA_HQ_URL，保存后续处理需要使用的值。
SINA_HQ_HEADERS = { # 设置 SINA_HQ_HEADERS，保存后续处理需要使用的值。
    "User-Agent": "Mozilla/5.0", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "Referer": "https://finance.sina.com.cn/", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
_live_refresh_lock = asyncio.Lock() # 设置 _live_refresh_lock，保存后续处理需要使用的值。


@dataclass # 给下面的函数或类添加框架约定的额外能力。
class _PoolCandidate:  # 定义 _PoolCandidate 类，用来描述数据模型、配置或业务对象。
    code: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    tags: set[str] = field(default_factory=set) # 调用这行代码对应的处理能力，推进当前业务流程。
    yesterday_board: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    float_val: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    concepts: list[str] = field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    reason: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


@dataclass # 给下面的函数或类添加框架约定的额外能力。
class _SpotQuote:  # 定义 _SpotQuote 类，用来描述数据模型、配置或业务对象。
    latest_price: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    pct_change: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    open_price: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    high_price: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    pre_close: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    turnover: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    amount: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    volume: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。


def _safe_float(value: Any, default: float = 0.0) -> float:  # 定义 _safe_float 函数，把这段可复用处理逻辑集中封装。
    if value is None:  # 判断 value is None，决定是否进入这个处理分支。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        parsed = float(value) # 设置 parsed，保存后续处理需要使用的值。
    except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。
    if math.isnan(parsed) or math.isinf(parsed):  # 判断 math.isnan(parsed) or math.isinf(parsed)，决定是否进入这个处理分支。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。
    return parsed  # 返回当前函数的处理结果或页面要渲染的结构。


def _avg(values: list[float]) -> float:  # 定义 _avg 函数，把这段可复用处理逻辑集中封装。
    if not values:  # 判断 not values，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
    return round(sum(values) / len(values), 2)  # 返回当前函数的处理结果或页面要渲染的结构。


def _find_col(df: pd.DataFrame, candidates: list[str]) -> str | None:  # 定义 _find_col 函数，把这段可复用处理逻辑集中封装。
    for name in candidates:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if name in df.columns:  # 判断 name in df.columns，决定是否进入这个处理分支。
            return name  # 返回当前函数的处理结果或页面要渲染的结构。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


def _call_akshare_with_retries(  # 定义 _call_akshare_with_retries 函数，把这段可复用处理逻辑集中封装。
    fetcher: Callable[[], Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    retries: int = 3, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    retry_sleep: float = 0.35, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> Any: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    last_exc: Exception | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for attempt in range(1, max(1, retries) + 1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            return fetcher()  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            last_exc = exc # 设置 last_exc，保存后续处理需要使用的值。
            if attempt < retries:  # 判断 attempt < retries，决定是否进入这个处理分支。
                time.sleep(retry_sleep * attempt) # 调用这行代码对应的处理能力，推进当前业务流程。
    if last_exc is not None:  # 判断 last_exc is not None，决定是否进入这个处理分支。
        raise last_exc  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


def _fetch_live_spot_dataframe() -> pd.DataFrame:  # 定义 _fetch_live_spot_dataframe 函数，把这段可复用处理逻辑集中封装。
    providers: tuple[tuple[str, Callable[[], Any], int], ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ("sina", ak.stock_zh_a_spot, 1), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ("eastmoney", ak.stock_zh_a_spot_em, 2), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    last_exc: Exception | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for provider_name, fetcher, retries in providers:  # 遍历数据集合，逐项执行同一套处理逻辑。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            df = _call_akshare_with_retries(fetcher, retries=retries) # 设置 df，保存后续处理需要使用的值。
            if isinstance(df, pd.DataFrame) and not df.empty:  # 判断 isinstance(df, pd.DataFrame) and not df.empty，决定是否进入这个处理分支。
                if provider_name != "sina":  # 判断 provider_name != "sina"，决定是否进入这个处理分支。
                    logger.info("auction spot provider switched provider=%s", provider_name)  # 记录运行日志，用于观察流程状态和排查问题。
                return df  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            last_exc = exc # 设置 last_exc，保存后续处理需要使用的值。
            logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                "auction spot provider failed provider=%s error=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                provider_name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                exc, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
    if last_exc is not None:  # 判断 last_exc is not None，决定是否进入这个处理分支。
        raise last_exc  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    return pd.DataFrame()  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_symbol(raw_code: str) -> str:  # 定义 _normalize_symbol 函数，把这段可复用处理逻辑集中封装。
    code = (raw_code or "").strip().lower() # 设置 code，保存后续处理需要使用的值。
    if code.startswith(("sh", "sz", "bj")):  # 判断 code.startswith(("sh", "sz", "bj"))，决定是否进入这个处理分支。
        code = code[2:] # 设置 code，保存后续处理需要使用的值。
    if not code.isdigit() or len(code) < 6:  # 判断 not code.isdigit() or len(code) < 6，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    return code[-6:]  # 返回当前函数的处理结果或页面要渲染的结构。


def _to_market_symbol(code: str) -> str:  # 定义 _to_market_symbol 函数，把这段可复用处理逻辑集中封装。
    normalized = _normalize_symbol(code) # 设置 normalized，保存后续处理需要使用的值。
    if not normalized:  # 判断 not normalized，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    if normalized.startswith(("4", "8")):  # 判断 normalized.startswith(("4", "8"))，决定是否进入这个处理分支。
        return f"bj{normalized}"  # 返回当前函数的处理结果或页面要渲染的结构。
    if normalized.startswith(("5", "6", "9")):  # 判断 normalized.startswith(("5", "6", "9"))，决定是否进入这个处理分支。
        return f"sh{normalized}"  # 返回当前函数的处理结果或页面要渲染的结构。
    return f"sz{normalized}"  # 返回当前函数的处理结果或页面要渲染的结构。


def _limit_pct_for_code(code: str) -> float:  # 定义 _limit_pct_for_code 函数，把这段可复用处理逻辑集中封装。
    if code.startswith(("300", "301", "688")):  # 判断 code.startswith(("300", "301", "688"))，决定是否进入这个处理分支。
        return 20.0  # 返回当前函数的处理结果或页面要渲染的结构。
    if code.startswith(("4", "8")):  # 判断 code.startswith(("4", "8"))，决定是否进入这个处理分支。
        return 30.0  # 返回当前函数的处理结果或页面要渲染的结构。
    return 10.0  # 返回当前函数的处理结果或页面要渲染的结构。


def _round_price(value: float) -> float:  # 定义 _round_price 函数，把这段可复用处理逻辑集中封装。
    if value <= 0:  # 判断 value <= 0，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
    return float(  # 返回当前函数的处理结果或页面要渲染的结构。
        Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) # 调用这行代码对应的处理能力，推进当前业务流程。
    )


def _parse_snapshot_time(value: str) -> datetime | None:  # 定义 _parse_snapshot_time 函数，把这段可复用处理逻辑集中封装。
    if not value:  # 判断 not value，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")  # 返回当前函数的处理结果或页面要渲染的结构。
    except ValueError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_snapshot_stale(snapshot_time: str) -> bool:  # 定义 _is_snapshot_stale 函数，把这段可复用处理逻辑集中封装。
    ts = _parse_snapshot_time(snapshot_time) # 设置 ts，保存后续处理需要使用的值。
    if ts is None:  # 判断 ts is None，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    age_seconds = (datetime.now() - ts).total_seconds() # 设置 age_seconds，保存后续处理需要使用的值。
    return age_seconds > app_config.INTRADAY_CACHE_TTL_SECONDS  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_preopen_window(now: datetime | None = None) -> bool:  # 定义 _is_preopen_window 函数，把这段可复用处理逻辑集中封装。
    current = now or datetime.now() # 设置 current，保存后续处理需要使用的值。
    return current.time() < dt_time(hour=9, minute=15)  # 返回当前函数的处理结果或页面要渲染的结构。


def _needs_today_cache_refresh(  # 定义 _needs_today_cache_refresh 函数，把这段可复用处理逻辑集中封装。
    snapshot: AuctionSnapshotResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    is_today: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market_open: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    is_preopen: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> bool: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if snapshot is None or not is_today:  # 判断 snapshot is None or not is_today，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    available_quote_count = int(snapshot.overview.available_quote_count or 0) # 设置 available_quote_count，保存后续处理需要使用的值。
    if is_preopen and available_quote_count > 0:  # 判断 is_preopen and available_quote_count > 0，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    if market_open and available_quote_count <= 0:  # 判断 market_open and available_quote_count <= 0，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    return False  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_concepts(raw: str) -> list[str]:  # 定义 _parse_concepts 函数，把这段可复用处理逻辑集中封装。
    if not raw:  # 判断 not raw，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        parsed = json.loads(raw) # 设置 parsed，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    if not isinstance(parsed, list):  # 判断 not isinstance(parsed, list)，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    return [str(item).strip() for item in parsed if str(item).strip()]  # 返回当前函数的处理结果或页面要渲染的结构。


def _pick_primary_tag(tags: set[str]) -> str:  # 定义 _pick_primary_tag 函数，把这段可复用处理逻辑集中封装。
    for tag in TAG_PRIORITY:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if tag in tags:  # 判断 tag in tags，决定是否进入这个处理分支。
            return tag  # 返回当前函数的处理结果或页面要渲染的结构。
    return TAG_BROKEN  # 返回当前函数的处理结果或页面要渲染的结构。


def _candidate_sort_key(item: _PoolCandidate) -> tuple[int, int, str]:  # 定义 _candidate_sort_key 函数，把这段可复用处理逻辑集中封装。
    primary = _pick_primary_tag(item.tags) # 设置 primary，保存后续处理需要使用的值。
    tag_rank = TAG_PRIORITY.index(primary) if primary in TAG_PRIORITY else len(TAG_PRIORITY) # 设置 tag_rank，保存后续处理需要使用的值。
    return tag_rank, -int(item.yesterday_board), item.code  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_sector_name(raw: str) -> str:  # 定义 _normalize_sector_name 函数，把这段可复用处理逻辑集中封装。
    value = (raw or "").strip() # 设置 value，保存后续处理需要使用的值。
    if not value or value == GARBLED_DEFAULT_SECTOR:  # 判断 not value or value == GARBLED_DEFAULT_SECTOR，决定是否进入这个处理分支。
        return DEFAULT_SECTOR_NAME  # 返回当前函数的处理结果或页面要渲染的结构。
    return value  # 返回当前函数的处理结果或页面要渲染的结构。


def _upsert_candidate(  # 定义 _upsert_candidate 函数，把这段可复用处理逻辑集中封装。
    pool: dict[str, _PoolCandidate], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    tag: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    board: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    float_val: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    concepts: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reason: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    normalized = _normalize_symbol(code) # 设置 normalized，保存后续处理需要使用的值。
    if not normalized:  # 判断 not normalized，决定是否进入这个处理分支。
        return # 返回计算或组装后的结果，交给调用方继续使用。

    item = pool.get(normalized) # 设置 item，保存后续处理需要使用的值。
    if item is None:  # 判断 item is None，决定是否进入这个处理分支。
        item = _PoolCandidate(code=normalized) # 设置 item，保存后续处理需要使用的值。
        pool[normalized] = item # 执行当前语句，完成该位置对应的数据处理或流程控制。

    clean_name = (name or "").strip() # 设置 clean_name，保存后续处理需要使用的值。
    if clean_name and (not item.name or item.name == item.code):  # 判断 clean_name and (not item.name or item.name == item.code)，决定是否进入这个处理分支。
        item.name = clean_name # 执行当前语句，完成该位置对应的数据处理或流程控制。

    item.tags.add(tag) # 调用这行代码对应的处理能力，推进当前业务流程。
    item.yesterday_board = max(item.yesterday_board, int(board or 0)) # 调用这行代码对应的处理能力，推进当前业务流程。
    item.float_val = max(float(item.float_val or 0.0), float(float_val or 0.0)) # 调用这行代码对应的处理能力，推进当前业务流程。
    if concepts and not item.concepts:  # 判断 concepts and not item.concepts，决定是否进入这个处理分支。
        item.concepts = concepts # 执行当前语句，完成该位置对应的数据处理或流程控制。

    clean_reason = (reason or "").strip() # 设置 clean_reason，保存后续处理需要使用的值。
    if clean_reason and not item.reason:  # 判断 clean_reason and not item.reason，决定是否进入这个处理分支。
        item.reason = clean_reason # 执行当前语句，完成该位置对应的数据处理或流程控制。


def _build_candidate_pool(  # 定义 _build_candidate_pool 函数，把这段可复用处理逻辑集中封装。
    *,
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    prev_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    prev_prev_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[list[_PoolCandidate], list[AuctionPoolSummaryResponse]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    pool: dict[str, _PoolCandidate] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。

    limit_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DailyLimitUp).where(DailyLimitUp.date == prev_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    fried_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DailyFried).where(DailyFried.date == prev_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    prev_prev_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DailyLimitUp).where(  # 执行数据库查询，读取后续接口或计算需要的数据。
            DailyLimitUp.date == prev_prev_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            DailyLimitUp.board >= 2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    prev_limit_codes = { # 设置 prev_limit_codes，保存后续处理需要使用的值。
        _normalize_symbol(row.code) # 调用这行代码对应的处理能力，推进当前业务流程。
        for row in limit_rows  # 遍历数据集合，逐项执行同一套处理逻辑。
        if _normalize_symbol(row.code)  # 判断 _normalize_symbol(row.code)，决定是否进入这个处理分支。
    }

    for row in limit_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        _upsert_candidate( # 调用这行代码对应的处理能力，推进当前业务流程。
            pool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            code=row.code, # 设置 code，保存后续处理需要使用的值。
            name=row.name, # 设置 name，保存后续处理需要使用的值。
            tag=TAG_LIMIT_UP, # 设置 tag，保存后续处理需要使用的值。
            board=row.board, # 设置 board，保存后续处理需要使用的值。
            float_val=row.float_val, # 设置 float_val，保存后续处理需要使用的值。
            concepts=_parse_concepts(row.concepts), # 设置 concepts，保存后续处理需要使用的值。
            reason=row.reason, # 设置 reason，保存后续处理需要使用的值。
        )

    for row in fried_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        _upsert_candidate( # 调用这行代码对应的处理能力，推进当前业务流程。
            pool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            code=row.code, # 设置 code，保存后续处理需要使用的值。
            name=row.name, # 设置 name，保存后续处理需要使用的值。
            tag=TAG_FIRED, # 设置 tag，保存后续处理需要使用的值。
            board=row.board, # 设置 board，保存后续处理需要使用的值。
            float_val=row.float_val, # 设置 float_val，保存后续处理需要使用的值。
            concepts=_parse_concepts(row.concepts), # 设置 concepts，保存后续处理需要使用的值。
            reason=row.reason, # 设置 reason，保存后续处理需要使用的值。
        )

    for row in prev_prev_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        normalized = _normalize_symbol(row.code) # 设置 normalized，保存后续处理需要使用的值。
        if not normalized or normalized in prev_limit_codes:  # 判断 not normalized or normalized in prev_limit_codes，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        _upsert_candidate( # 调用这行代码对应的处理能力，推进当前业务流程。
            pool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            code=row.code, # 设置 code，保存后续处理需要使用的值。
            name=row.name, # 设置 name，保存后续处理需要使用的值。
            tag=TAG_BROKEN, # 设置 tag，保存后续处理需要使用的值。
            board=row.board, # 设置 board，保存后续处理需要使用的值。
            float_val=row.float_val, # 设置 float_val，保存后续处理需要使用的值。
            concepts=_parse_concepts(row.concepts), # 设置 concepts，保存后续处理需要使用的值。
            reason=row.reason, # 设置 reason，保存后续处理需要使用的值。
        )

    ordered = sorted(pool.values(), key=_candidate_sort_key) # 设置 ordered，保存后续处理需要使用的值。
    summaries = [ # 设置 summaries，保存后续处理需要使用的值。
        AuctionPoolSummaryResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
            tag=tag, # 设置 tag，保存后续处理需要使用的值。
            label=TAG_LABELS[tag], # 设置 label，保存后续处理需要使用的值。
            count=sum(1 for item in ordered if tag in item.tags), # 设置 count，保存后续处理需要使用的值。
        )
        for tag in TAG_PRIORITY  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]
    return ordered, summaries  # 返回当前函数的处理结果或页面要渲染的结构。


def _fetch_spot_quote_map() -> dict[str, _SpotQuote]:  # 定义 _fetch_spot_quote_map 函数，把这段可复用处理逻辑集中封装。
    spot_df = _fetch_live_spot_dataframe() # 设置 spot_df，保存后续处理需要使用的值。
    if spot_df is None or spot_df.empty:  # 判断 spot_df is None or spot_df.empty，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    code_col = _find_col(spot_df, [CN_CODE, "code"]) # 设置 code_col，保存后续处理需要使用的值。
    last_col = _find_col(spot_df, [CN_LAST, "latest", "price"]) # 设置 last_col，保存后续处理需要使用的值。
    pct_col = _find_col(spot_df, [CN_PCT, "pct_chg"]) # 设置 pct_col，保存后续处理需要使用的值。
    open_col = _find_col(spot_df, [CN_OPEN, "open"]) # 设置 open_col，保存后续处理需要使用的值。
    high_col = _find_col(spot_df, [CN_HIGH, "high"]) # 设置 high_col，保存后续处理需要使用的值。
    pre_col = _find_col(spot_df, [CN_PRE_CLOSE, "pre_close"]) # 设置 pre_col，保存后续处理需要使用的值。
    turnover_col = _find_col(spot_df, [CN_TURNOVER, "turnover"]) # 设置 turnover_col，保存后续处理需要使用的值。
    amount_col = _find_col(spot_df, [CN_AMOUNT, "amount"]) # 设置 amount_col，保存后续处理需要使用的值。
    volume_col = _find_col(spot_df, [CN_VOLUME, "volume"]) # 设置 volume_col，保存后续处理需要使用的值。

    if not code_col or not last_col or not pre_col:  # 判断 not code_col or not last_col or not pre_col，决定是否进入这个处理分支。
        logger.warning("auction spot columns unexpected: %s", list(spot_df.columns))  # 记录运行日志，用于观察流程状态和排查问题。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    quote_map: dict[str, _SpotQuote] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for _, row in spot_df.iterrows():  # 遍历数据集合，逐项执行同一套处理逻辑。
        code = _normalize_symbol(str(row.get(code_col, ""))) # 设置 code，保存后续处理需要使用的值。
        if not code:  # 判断 not code，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

        pre_close = _safe_float(row.get(pre_col)) # 设置 pre_close，保存后续处理需要使用的值。
        latest_price = _safe_float(row.get(last_col)) # 设置 latest_price，保存后续处理需要使用的值。
        open_price = _safe_float(row.get(open_col)) if open_col else 0.0 # 设置 open_price，保存后续处理需要使用的值。
        high_price = _safe_float(row.get(high_col)) if high_col else 0.0 # 设置 high_price，保存后续处理需要使用的值。
        pct_change = _safe_float( # 设置 pct_change，保存后续处理需要使用的值。
            row.get(pct_col), # 调用这行代码对应的处理能力，推进当前业务流程。
            ((latest_price / pre_close) - 1) * 100.0 if pre_close > 0 else 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        turnover = _safe_float(row.get(turnover_col)) if turnover_col else 0.0 # 设置 turnover，保存后续处理需要使用的值。
        amount = _safe_float(row.get(amount_col)) if amount_col else 0.0 # 设置 amount，保存后续处理需要使用的值。
        volume = _safe_float(row.get(volume_col)) if volume_col else 0.0 # 设置 volume，保存后续处理需要使用的值。

        quote_map[code] = _SpotQuote( # 调用这行代码对应的处理能力，推进当前业务流程。
            latest_price=round(latest_price, 2), # 设置 latest_price，保存后续处理需要使用的值。
            pct_change=round(pct_change, 2), # 设置 pct_change，保存后续处理需要使用的值。
            open_price=round(open_price, 2), # 设置 open_price，保存后续处理需要使用的值。
            high_price=round(high_price, 2), # 设置 high_price，保存后续处理需要使用的值。
            pre_close=round(pre_close, 2), # 设置 pre_close，保存后续处理需要使用的值。
            turnover=round(turnover, 2), # 设置 turnover，保存后续处理需要使用的值。
            amount=round(amount, 2), # 设置 amount，保存后续处理需要使用的值。
            volume=round(volume, 2), # 设置 volume，保存后续处理需要使用的值。
        )

    return quote_map  # 返回当前函数的处理结果或页面要渲染的结构。


def _fetch_targeted_sina_quote_map(codes: list[str]) -> dict[str, _SpotQuote]:  # 定义 _fetch_targeted_sina_quote_map 函数，把这段可复用处理逻辑集中封装。
    quote_map: dict[str, _SpotQuote] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    symbols = [symbol for code in codes if (symbol := _to_market_symbol(code))] # 设置 symbols，保存后续处理需要使用的值。
    if not symbols:  # 判断 not symbols，决定是否进入这个处理分支。
        return quote_map  # 返回当前函数的处理结果或页面要渲染的结构。

    for start in range(0, len(symbols), 80):  # 遍历数据集合，逐项执行同一套处理逻辑。
        chunk = symbols[start : start + 80] # 设置 chunk，保存后续处理需要使用的值。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            response = requests.get( # 设置 response，保存后续处理需要使用的值。
                SINA_HQ_URL + ",".join(chunk), # 调用这行代码对应的处理能力，推进当前业务流程。
                headers=SINA_HQ_HEADERS, # 设置 headers，保存后续处理需要使用的值。
                timeout=15, # 设置 timeout，保存后续处理需要使用的值。
                proxies={"http": "", "https": ""}, # 设置 proxies，保存后续处理需要使用的值。
            )
            response.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。
            response.encoding = "gbk" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                "auction targeted sina quote fetch failed batch=%s error=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                len(chunk), # 调用这行代码对应的处理能力，推进当前业务流程。
                exc, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

        for raw_line in response.text.splitlines():  # 遍历数据集合，逐项执行同一套处理逻辑。
            line = raw_line.strip() # 设置 line，保存后续处理需要使用的值。
            if not line:  # 判断 not line，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            match = re.match(r'var hq_str_(?P<symbol>[a-z]{2}\d{6})="(?P<body>.*)";', line) # 设置 match，保存后续处理需要使用的值。
            if not match:  # 判断 not match，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            symbol = match.group("symbol") # 设置 symbol，保存后续处理需要使用的值。
            body = match.group("body") # 设置 body，保存后续处理需要使用的值。
            if not body:  # 判断 not body，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            parts = body.split(",") # 设置 parts，保存后续处理需要使用的值。
            if len(parts) < 10:  # 判断 len(parts) < 10，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            code = _normalize_symbol(symbol) # 设置 code，保存后续处理需要使用的值。
            if not code:  # 判断 not code，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            open_price = _safe_float(parts[1]) # 设置 open_price，保存后续处理需要使用的值。
            pre_close = _safe_float(parts[2]) # 设置 pre_close，保存后续处理需要使用的值。
            latest_price = _safe_float(parts[3], open_price or pre_close) # 设置 latest_price，保存后续处理需要使用的值。
            high_price = _safe_float(parts[4], max(open_price, latest_price)) # 设置 high_price，保存后续处理需要使用的值。
            volume = _safe_float(parts[8]) # 设置 volume，保存后续处理需要使用的值。
            amount = _safe_float(parts[9]) # 设置 amount，保存后续处理需要使用的值。
            pct_change = ( # 设置 pct_change，保存后续处理需要使用的值。
                ((latest_price / pre_close) - 1) * 100.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
                if pre_close > 0 and latest_price > 0  # 判断 pre_close > 0 and latest_price > 0，决定是否进入这个处理分支。
                else 0.0  # 处理上一个条件不成立时的备用逻辑。
            )

            quote_map[code] = _SpotQuote( # 调用这行代码对应的处理能力，推进当前业务流程。
                latest_price=round(latest_price, 2), # 设置 latest_price，保存后续处理需要使用的值。
                pct_change=round(pct_change, 2), # 设置 pct_change，保存后续处理需要使用的值。
                open_price=round(open_price, 2), # 设置 open_price，保存后续处理需要使用的值。
                high_price=round(high_price, 2), # 设置 high_price，保存后续处理需要使用的值。
                pre_close=round(pre_close, 2), # 设置 pre_close，保存后续处理需要使用的值。
                turnover=0.0, # 设置 turnover，保存后续处理需要使用的值。
                amount=round(amount, 2), # 设置 amount，保存后续处理需要使用的值。
                volume=round(volume, 2), # 设置 volume，保存后续处理需要使用的值。
            )

    if quote_map:  # 判断 quote_map，决定是否进入这个处理分支。
        logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
            "auction spot provider switched provider=sina_hq_targeted success=%s total=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            len(quote_map), # 调用这行代码对应的处理能力，推进当前业务流程。
            len(symbols), # 调用这行代码对应的处理能力，推进当前业务流程。
        )
    return quote_map  # 返回当前函数的处理结果或页面要渲染的结构。


def _fetch_historical_quote(  # 定义 _fetch_historical_quote 函数，把这段可复用处理逻辑集中封装。
    *,
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    prev_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> _SpotQuote | None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    symbol = _to_market_symbol(code) # 设置 symbol，保存后续处理需要使用的值。
    if not symbol:  # 判断 not symbol，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    start_date = prev_date.replace("-", "") # 设置 start_date，保存后续处理需要使用的值。
    end_date = trade_date.replace("-", "") # 设置 end_date，保存后续处理需要使用的值。

    start_year = int(start_date[:4]) # 设置 start_year，保存后续处理需要使用的值。
    end_year = int(end_date[:4]) + 1 # 设置 end_year，保存后续处理需要使用的值。

    def _request_rows() -> list[list[Any]]:  # 定义 _request_rows 函数，把这段可复用处理逻辑集中封装。
        response = requests.get( # 设置 response，保存后续处理需要使用的值。
            TX_DAILY_URL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            params={ # 设置 params，保存后续处理需要使用的值。
                "_var": f"kline_day{start_year}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "param": f"{symbol},day,{start_year}-01-01,{end_year}-12-31,640,", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "r": f"{time.time():.12f}", # 调用这行代码对应的处理能力，推进当前业务流程。
            },
            headers=TX_HEADERS, # 设置 headers，保存后续处理需要使用的值。
            timeout=20, # 设置 timeout，保存后续处理需要使用的值。
        )
        response.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。
        text = response.text # 设置 text，保存后续处理需要使用的值。
        marker = text.find("={") # 设置 marker，保存后续处理需要使用的值。
        if marker < 0:  # 判断 marker < 0，决定是否进入这个处理分支。
            raise ValueError(f"unexpected tx daily payload for {symbol}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
        payload = text[marker + 1 :] # 设置 payload，保存后续处理需要使用的值。
        parsed = json.loads(payload) # 设置 parsed，保存后续处理需要使用的值。
        series = parsed.get("data", {}).get(symbol, {}) # 设置 series，保存后续处理需要使用的值。
        rows = series.get("day") or series.get("qfqday") or series.get("hfqday") or [] # 设置 rows，保存后续处理需要使用的值。
        if not isinstance(rows, list):  # 判断 not isinstance(rows, list)，决定是否进入这个处理分支。
            return []  # 返回当前函数的处理结果或页面要渲染的结构。
        return rows  # 返回当前函数的处理结果或页面要渲染的结构。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        rows = _call_akshare_with_retries(_request_rows, retries=4, retry_sleep=0.8) or [] # 设置 rows，保存后续处理需要使用的值。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.debug(  # 记录运行日志，用于观察流程状态和排查问题。
            "auction historical quote fetch failed code=%s date=%s error=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            code, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            exc, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    if not rows:  # 判断 not rows，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    target_idx = -1 # 设置 target_idx，保存后续处理需要使用的值。
    for idx, row in enumerate(rows):  # 遍历数据集合，逐项执行同一套处理逻辑。
        if not isinstance(row, list) or len(row) < 9:  # 判断 not isinstance(row, list) or len(row) < 9，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if str(row[0]) == trade_date:  # 判断 str(row[0]) == trade_date，决定是否进入这个处理分支。
            target_idx = idx # 设置 target_idx，保存后续处理需要使用的值。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。

    if target_idx <= 0:  # 判断 target_idx <= 0，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    target_row = rows[target_idx] # 设置 target_row，保存后续处理需要使用的值。
    prev_row = rows[target_idx - 1] # 设置 prev_row，保存后续处理需要使用的值。

    close_price = _safe_float(target_row[2]) # 设置 close_price，保存后续处理需要使用的值。
    open_price = _safe_float(target_row[1], close_price) # 设置 open_price，保存后续处理需要使用的值。
    high_price = _safe_float(target_row[3], max(open_price, close_price)) # 设置 high_price，保存后续处理需要使用的值。
    volume = _safe_float(target_row[5]) * 100.0 # 设置 volume，保存后续处理需要使用的值。
    turnover = _safe_float(target_row[7]) # 设置 turnover，保存后续处理需要使用的值。
    amount = _safe_float(target_row[8]) * 10000.0 # 设置 amount，保存后续处理需要使用的值。
    prev_close = _safe_float(prev_row[2]) # 设置 prev_close，保存后续处理需要使用的值。

    pct_change = ( # 设置 pct_change，保存后续处理需要使用的值。
        ((close_price / prev_close) - 1) * 100.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if close_price > 0 and prev_close > 0  # 判断 close_price > 0 and prev_close > 0，决定是否进入这个处理分支。
        else 0.0  # 处理上一个条件不成立时的备用逻辑。
    )

    return _SpotQuote(  # 返回当前函数的处理结果或页面要渲染的结构。
        latest_price=round(close_price, 2), # 设置 latest_price，保存后续处理需要使用的值。
        pct_change=round(pct_change, 2), # 设置 pct_change，保存后续处理需要使用的值。
        open_price=round(open_price, 2), # 设置 open_price，保存后续处理需要使用的值。
        high_price=round(high_price, 2), # 设置 high_price，保存后续处理需要使用的值。
        pre_close=round(prev_close, 2), # 设置 pre_close，保存后续处理需要使用的值。
        turnover=round(turnover, 2), # 设置 turnover，保存后续处理需要使用的值。
        amount=round(amount, 2), # 设置 amount，保存后续处理需要使用的值。
        volume=round(volume, 2), # 设置 volume，保存后续处理需要使用的值。
    )


def _fetch_historical_quote_map(  # 定义 _fetch_historical_quote_map 函数，把这段可复用处理逻辑集中封装。
    *,
    codes: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    prev_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, _SpotQuote]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    quote_map: dict[str, _SpotQuote] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for code in codes:  # 遍历数据集合，逐项执行同一套处理逻辑。
        quote = _fetch_historical_quote( # 设置 quote，保存后续处理需要使用的值。
            code=code, # 设置 code，保存后续处理需要使用的值。
            trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
            prev_date=prev_date, # 设置 prev_date，保存后续处理需要使用的值。
        )
        if quote is not None:  # 判断 quote is not None，决定是否进入这个处理分支。
            quote_map[code] = quote # 执行当前语句，完成该位置对应的数据处理或流程控制。
        time.sleep(0.05) # 调用这行代码对应的处理能力，推进当前业务流程。

    logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
        "auction historical quote fetch date=%s success=%s total=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        len(quote_map), # 调用这行代码对应的处理能力，推进当前业务流程。
        len(codes), # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    return quote_map  # 返回当前函数的处理结果或页面要渲染的结构。


def _fetch_auction_metrics(  # 定义 _fetch_auction_metrics 函数，把这段可复用处理逻辑集中封装。
    *,
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_up_price: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    pre_close: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, float | str | bool]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        df = _call_akshare_with_retries( # 设置 df，保存后续处理需要使用的值。
            lambda: ak.stock_zh_a_hist_pre_min_em( # 调用这行代码对应的处理能力，推进当前业务流程。
                symbol=code, # 设置 symbol，保存后续处理需要使用的值。
                start_time="09:15:00", # 设置 start_time，保存后续处理需要使用的值。
                end_time="09:30:00", # 设置 end_time，保存后续处理需要使用的值。
            )
        )
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.debug("auction pre-min fetch failed code=%s error=%s", code, exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    if df is None or df.empty:  # 判断 df is None or df.empty，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    time_col = _find_col(df, [CN_TIME, "time"]) # 设置 time_col，保存后续处理需要使用的值。
    close_col = _find_col(df, [CN_CLOSE, CN_LAST, "close"]) # 设置 close_col，保存后续处理需要使用的值。
    amount_col = _find_col(df, [CN_AMOUNT, "amount"]) # 设置 amount_col，保存后续处理需要使用的值。
    volume_col = _find_col(df, [CN_VOLUME, "volume"]) # 设置 volume_col，保存后续处理需要使用的值。
    if not time_col or not close_col:  # 判断 not time_col or not close_col，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    work = df.copy() # 设置 work，保存后续处理需要使用的值。
    work["__ts"] = pd.to_datetime(work[time_col], errors="coerce") # 调用这行代码对应的处理能力，推进当前业务流程。
    work = work.dropna(subset=["__ts"]) # 设置 work，保存后续处理需要使用的值。
    if work.empty:  # 判断 work.empty，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    same_day = work[work["__ts"].dt.strftime("%Y-%m-%d") == trade_date] # 调用这行代码对应的处理能力，推进当前业务流程。
    if not same_day.empty:  # 判断 not same_day.empty，决定是否进入这个处理分支。
        work = same_day # 设置 work，保存后续处理需要使用的值。

    work["__amount"] = work[amount_col].map(_safe_float) if amount_col else 0.0 # 调用这行代码对应的处理能力，推进当前业务流程。
    work["__volume"] = work[volume_col].map(_safe_float) if volume_col else 0.0 # 调用这行代码对应的处理能力，推进当前业务流程。
    work["__price"] = work[close_col].map(_safe_float) # 调用这行代码对应的处理能力，推进当前业务流程。

    auction_window = work[ # 设置 auction_window，保存后续处理需要使用的值。
        work["__ts"].dt.strftime("%H:%M").isin({"09:24", "09:25", "09:26", "09:27"}) # 调用这行代码对应的处理能力，推进当前业务流程。
    ]
    source = auction_window if not auction_window.empty else work.tail(5) # 设置 source，保存后续处理需要使用的值。
    if source.empty:  # 判断 source.empty，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    def _pick_time_row(hhmm: str) -> pd.Series | None:  # 定义 _pick_time_row 函数，把这段可复用处理逻辑集中封装。
        by_minute = work[work["__ts"].dt.strftime("%H:%M") == hhmm] # 调用这行代码对应的处理能力，推进当前业务流程。
        if not by_minute.empty:  # 判断 not by_minute.empty，决定是否进入这个处理分支。
            return by_minute.loc[by_minute["__amount"].idxmax()]  # 返回当前函数的处理结果或页面要渲染的结构。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            target = pd.to_datetime(f"{trade_date} {hhmm}:00") # 设置 target，保存后续处理需要使用的值。
        except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。
        if pd.isna(target):  # 判断 pd.isna(target)，决定是否进入这个处理分支。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。
        nearest_idx = (work["__ts"] - target).abs().idxmin() # 设置 nearest_idx，保存后续处理需要使用的值。
        return work.loc[nearest_idx]  # 返回当前函数的处理结果或页面要渲染的结构。

    picked = source.loc[source["__amount"].idxmax()] # 设置 picked，保存后续处理需要使用的值。
    auction_price = _safe_float(picked.get("__price")) # 设置 auction_price，保存后续处理需要使用的值。
    auction_amount = _safe_float(picked.get("__amount")) # 设置 auction_amount，保存后续处理需要使用的值。
    auction_volume = _safe_float(picked.get("__volume")) # 设置 auction_volume，保存后续处理需要使用的值。
    auction_time = picked["__ts"].strftime("%H:%M") # 设置 auction_time，保存后续处理需要使用的值。
    auction_at_limit = bool( # 设置 auction_at_limit，保存后续处理需要使用的值。
        limit_up_price > 0 and auction_price >= (limit_up_price * 0.999) # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    def _build_point_metrics(hhmm: str, key: str) -> dict[str, float]:  # 定义 _build_point_metrics 函数，把这段可复用处理逻辑集中封装。
        row = _pick_time_row(hhmm) # 设置 row，保存后续处理需要使用的值。
        if row is None:  # 判断 row is None，决定是否进入这个处理分支。
            return {  # 返回当前函数的处理结果或页面要渲染的结构。
                f"pct_{key}": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                f"seal_amount_{key}": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        price = _safe_float(row.get("__price")) # 设置 price，保存后续处理需要使用的值。
        amount = _safe_float(row.get("__amount")) # 设置 amount，保存后续处理需要使用的值。
        pct = ( # 设置 pct，保存后续处理需要使用的值。
            ((price / pre_close) - 1) * 100.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if pre_close > 0 and price > 0  # 判断 pre_close > 0 and price > 0，决定是否进入这个处理分支。
            else 0.0  # 处理上一个条件不成立时的备用逻辑。
        )
        at_limit = bool(limit_up_price > 0 and price >= (limit_up_price * 0.999)) # 设置 at_limit，保存后续处理需要使用的值。
        # Public pre-open feed does not provide historical queue depth; use成交额 as proxy.
        seal_amount = amount if at_limit else 0.0 # 设置 seal_amount，保存后续处理需要使用的值。
        return {  # 返回当前函数的处理结果或页面要渲染的结构。
            f"pct_{key}": round(pct, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
            f"seal_amount_{key}": round(seal_amount, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
        }

    point_0915 = _build_point_metrics("09:15", "0915") # 设置 point_0915，保存后续处理需要使用的值。
    point_0920 = _build_point_metrics("09:20", "0920") # 设置 point_0920，保存后续处理需要使用的值。
    point_0925 = _build_point_metrics("09:25", "0925") # 设置 point_0925，保存后续处理需要使用的值。

    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "auction_price": round(auction_price, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
        "auction_amount": round(auction_amount, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
        "auction_volume": round(auction_volume, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
        "auction_time": auction_time, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "auction_at_limit": auction_at_limit, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        **point_0915,
        **point_0920,
        **point_0925,
    }


def _fetch_batch_auction_metrics(  # 定义 _fetch_batch_auction_metrics 函数，把这段可复用处理逻辑集中封装。
    *,
    codes: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    quote_map: dict[str, _SpotQuote], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, dict[str, float | str | bool]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    metrics_map: dict[str, dict[str, float | str | bool]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for code in codes:  # 遍历数据集合，逐项执行同一套处理逻辑。
        quote = quote_map.get(code) # 设置 quote，保存后续处理需要使用的值。
        if quote is None or quote.pre_close <= 0:  # 判断 quote is None or quote.pre_close <= 0，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        limit_price = _round_price( # 设置 limit_price，保存后续处理需要使用的值。
            quote.pre_close * (1 + (_limit_pct_for_code(code) / 100.0)) # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        metrics = _fetch_auction_metrics( # 设置 metrics，保存后续处理需要使用的值。
            code=code, # 设置 code，保存后续处理需要使用的值。
            limit_up_price=limit_price, # 设置 limit_up_price，保存后续处理需要使用的值。
            pre_close=float(quote.pre_close), # 设置 pre_close，保存后续处理需要使用的值。
            trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
        )
        if metrics:  # 判断 metrics，决定是否进入这个处理分支。
            metrics_map[code] = metrics # 执行当前语句，完成该位置对应的数据处理或流程控制。
        time.sleep(0.12) # 调用这行代码对应的处理能力，推进当前业务流程。
    return metrics_map  # 返回当前函数的处理结果或页面要渲染的结构。


def _pick_signal(*, has_quote: bool, open_pct: float, auction_at_limit: bool) -> str:  # 定义 _pick_signal 函数，把这段可复用处理逻辑集中封装。
    if not has_quote:  # 判断 not has_quote，决定是否进入这个处理分支。
        return "待开盘"  # 返回当前函数的处理结果或页面要渲染的结构。
    if auction_at_limit:  # 判断 auction_at_limit，决定是否进入这个处理分支。
        return "竞价涨停"  # 返回当前函数的处理结果或页面要渲染的结构。
    if open_pct >= 7:  # 判断 open_pct >= 7，决定是否进入这个处理分支。
        return "竞价强势"  # 返回当前函数的处理结果或页面要渲染的结构。
    if open_pct >= 3:  # 判断 open_pct >= 3，决定是否进入这个处理分支。
        return "高开"  # 返回当前函数的处理结果或页面要渲染的结构。
    if open_pct <= -3:  # 判断 open_pct <= -3，决定是否进入这个处理分支。
        return "低开走弱"  # 返回当前函数的处理结果或页面要渲染的结构。
    if abs(open_pct) <= 0.5:  # 判断 abs(open_pct) <= 0.5，决定是否进入这个处理分支。
        return "平开"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "普通开盘"  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_sector_rows(stocks: list[AuctionStockRowResponse]) -> list[AuctionSectorRowResponse]:  # 定义 _build_sector_rows 函数，把这段可复用处理逻辑集中封装。
    grouped: dict[str, list[AuctionStockRowResponse]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for row in stocks:  # 遍历数据集合，逐项执行同一套处理逻辑。
        sector = _normalize_sector_name(row.sector) # 设置 sector，保存后续处理需要使用的值。
        grouped.setdefault(sector, []).append(row) # 调用这行代码对应的处理能力，推进当前业务流程。

    sector_rows: list[AuctionSectorRowResponse] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for sector, rows in grouped.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
        available = [row for row in rows if row.previous_close > 0] # 设置 available，保存后续处理需要使用的值。
        metric_rows = [row for row in rows if row.auction_amount > 0] # 设置 metric_rows，保存后续处理需要使用的值。
        leader = max( # 设置 leader，保存后续处理需要使用的值。
            rows, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            key=lambda row: (row.open_pct, row.latest_pct, row.auction_amount), # 设置 key，保存后续处理需要使用的值。
            default=None, # 设置 default，保存后续处理需要使用的值。
        )

        sector_rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            AuctionSectorRowResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
                sector=sector, # 设置 sector，保存后续处理需要使用的值。
                stock_count=len(rows), # 设置 stock_count，保存后续处理需要使用的值。
                limit_open_count=sum(1 for row in rows if row.auction_at_limit), # 设置 limit_open_count，保存后续处理需要使用的值。
                hit_limit_count=sum(1 for row in rows if row.hit_limit_up), # 设置 hit_limit_count，保存后续处理需要使用的值。
                strong_open_count=sum(1 for row in rows if row.open_pct >= 5.0), # 设置 strong_open_count，保存后续处理需要使用的值。
                avg_open_pct=_avg([row.open_pct for row in available]), # 设置 avg_open_pct，保存后续处理需要使用的值。
                avg_latest_pct=_avg([row.latest_pct for row in available]), # 设置 avg_latest_pct，保存后续处理需要使用的值。
                avg_auction_amount=_avg([row.auction_amount for row in metric_rows]), # 设置 avg_auction_amount，保存后续处理需要使用的值。
                leader_code=leader.code if leader else "", # 设置 leader_code，保存后续处理需要使用的值。
                leader_name=leader.name if leader else "", # 设置 leader_name，保存后续处理需要使用的值。
                leader_open_pct=round(float(leader.open_pct), 2) if leader else 0.0, # 设置 leader_open_pct，保存后续处理需要使用的值。
            )
        )

    sector_rows.sort( # 调用这行代码对应的处理能力，推进当前业务流程。
        key=lambda row: ( # 设置 key，保存后续处理需要使用的值。
            -row.stock_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            -row.avg_open_pct, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            -row.limit_open_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            row.sector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
    )
    return sector_rows  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_overview(  # 定义 _build_overview 函数，把这段可复用处理逻辑集中封装。
    stocks: list[AuctionStockRowResponse], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    auction_metrics_available: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_metrics_status: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_metrics_message: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> AuctionOverviewResponse: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    available = [row for row in stocks if row.previous_close > 0] # 设置 available，保存后续处理需要使用的值。
    metric_rows = [row for row in stocks if row.auction_amount > 0] # 设置 metric_rows，保存后续处理需要使用的值。
    max_metric = max(metric_rows, key=lambda row: row.auction_amount, default=None) # 设置 max_metric，保存后续处理需要使用的值。

    return AuctionOverviewResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        total_stocks=len(stocks), # 设置 total_stocks，保存后续处理需要使用的值。
        available_quote_count=len(available), # 设置 available_quote_count，保存后续处理需要使用的值。
        auction_metric_count=len(metric_rows), # 设置 auction_metric_count，保存后续处理需要使用的值。
        auction_metrics_available=auction_metrics_available, # 设置 auction_metrics_available，保存后续处理需要使用的值。
        auction_metrics_status=auction_metrics_status, # 设置 auction_metrics_status，保存后续处理需要使用的值。
        auction_metrics_message=auction_metrics_message, # 设置 auction_metrics_message，保存后续处理需要使用的值。
        limit_open_count=sum(1 for row in stocks if row.auction_at_limit), # 设置 limit_open_count，保存后续处理需要使用的值。
        hit_limit_count=sum(1 for row in stocks if row.hit_limit_up), # 设置 hit_limit_count，保存后续处理需要使用的值。
        strong_open_count=sum(1 for row in available if row.open_pct >= 5.0), # 设置 strong_open_count，保存后续处理需要使用的值。
        up_open_count=sum(1 for row in available if row.open_pct > 0.5), # 设置 up_open_count，保存后续处理需要使用的值。
        flat_open_count=sum(1 for row in available if abs(row.open_pct) <= 0.5), # 设置 flat_open_count，保存后续处理需要使用的值。
        down_open_count=sum(1 for row in available if row.open_pct < -0.5), # 设置 down_open_count，保存后续处理需要使用的值。
        avg_open_pct=_avg([row.open_pct for row in available]), # 设置 avg_open_pct，保存后续处理需要使用的值。
        avg_latest_pct=_avg([row.latest_pct for row in available]), # 设置 avg_latest_pct，保存后续处理需要使用的值。
        max_auction_amount=round(float(max_metric.auction_amount), 2) if max_metric else 0.0, # 设置 max_auction_amount，保存后续处理需要使用的值。
        max_auction_code=max_metric.code if max_metric else "", # 设置 max_auction_code，保存后续处理需要使用的值。
        max_auction_name=max_metric.name if max_metric else "", # 设置 max_auction_name，保存后续处理需要使用的值。
    )


def _cache_mode(prep_mode: bool) -> str:  # 定义 _cache_mode 函数，把这段可复用处理逻辑集中封装。
    return CACHE_MODE_PREP if prep_mode else CACHE_MODE_LIVE  # 返回当前函数的处理结果或页面要渲染的结构。


def _resolve_adjacent_trade_dates(session: Session, date: str) -> tuple[str, str]:  # 定义 _resolve_adjacent_trade_dates 函数，把这段可复用处理逻辑集中封装。
    row = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(TradeCalendar.pre_date, TradeCalendar.next_date).where(TradeCalendar.date == date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).first() # 调用这行代码对应的处理能力，推进当前业务流程。
    if row:  # 判断 row，决定是否进入这个处理分支。
        prev_date, next_date = row # 执行当前语句，完成该位置对应的数据处理或流程控制。
    else:  # 处理上一个条件不成立时的备用逻辑。
        prev_date, next_date = "", "" # 执行当前语句，完成该位置对应的数据处理或流程控制。

    resolved_prev = str(prev_date or "").strip() or get_prev_trade_day(date) # 设置 resolved_prev，保存后续处理需要使用的值。
    resolved_next = str(next_date or "").strip() or get_next_trade_day(date) # 设置 resolved_next，保存后续处理需要使用的值。
    return resolved_prev, resolved_next  # 返回当前函数的处理结果或页面要渲染的结构。


def _resolve_target_dates(  # 定义 _resolve_target_dates 函数，把这段可复用处理逻辑集中封装。
    requested_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    prep_mode: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[str, str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    req_date, actual_date = resolve_date(requested_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    if prep_mode:  # 判断 prep_mode，决定是否进入这个处理分支。
        # Prep mode: target the next trade day.
        _, actual_date = _resolve_adjacent_trade_dates(session, actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        req_date = actual_date # 设置 req_date，保存后续处理需要使用的值。
    return req_date, actual_date  # 返回当前函数的处理结果或页面要渲染的结构。


def _read_cached_snapshot(  # 定义 _read_cached_snapshot 函数，把这段可复用处理逻辑集中封装。
    *,
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    mode: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    requested_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[AuctionSnapshotCache | None, AuctionSnapshotResponse | None]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    row = session.get(AuctionSnapshotCache, (date, mode)) # 设置 row，保存后续处理需要使用的值。
    if row is None or not row.payload:  # 判断 row is None or not row.payload，决定是否进入这个处理分支。
        return row, None  # 返回当前函数的处理结果或页面要渲染的结构。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = json.loads(row.payload) # 设置 payload，保存后续处理需要使用的值。
        snapshot = AuctionSnapshotResponse.model_validate(payload) # 设置 snapshot，保存后续处理需要使用的值。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("auction cache decode failed date=%s mode=%s error=%s", date, mode, exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return row, None  # 返回当前函数的处理结果或页面要渲染的结构。

    snapshot.requested_date = requested_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
    snapshot.actual_date = date # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for summary in snapshot.pool_summaries:  # 遍历数据集合，逐项执行同一套处理逻辑。
        summary.label = TAG_LABELS.get(summary.tag, summary.label or "") # 调用这行代码对应的处理能力，推进当前业务流程。
    for stock in snapshot.stocks:  # 遍历数据集合，逐项执行同一套处理逻辑。
        stock.sector = _normalize_sector_name(stock.sector) # 调用这行代码对应的处理能力，推进当前业务流程。
    for sector in snapshot.sectors:  # 遍历数据集合，逐项执行同一套处理逻辑。
        sector.sector = _normalize_sector_name(sector.sector) # 调用这行代码对应的处理能力，推进当前业务流程。
    if (  # 判断 (，决定是否进入这个处理分支。
        int(snapshot.overview.available_quote_count or 0) > 0 # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(snapshot.overview.auction_metric_count or 0) <= 0 # 调用这行代码对应的处理能力，推进当前业务流程。
        and not snapshot.overview.auction_metrics_message # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        snapshot.overview.auction_metrics_available = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
        snapshot.overview.auction_metrics_status = "unavailable" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        snapshot.overview.auction_metrics_message = "盘前竞价数据源暂不可用" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return row, snapshot  # 返回当前函数的处理结果或页面要渲染的结构。


def _persist_cached_snapshot(  # 定义 _persist_cached_snapshot 函数，把这段可复用处理逻辑集中封装。
    *,
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    mode: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    snapshot: AuctionSnapshotResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    row = session.get(AuctionSnapshotCache, (date, mode)) # 设置 row，保存后续处理需要使用的值。
    if row is None:  # 判断 row is None，决定是否进入这个处理分支。
        row = AuctionSnapshotCache(date=date, mode=mode) # 设置 row，保存后续处理需要使用的值。

    row.snapshot_time = snapshot.snapshot_time # 执行当前语句，完成该位置对应的数据处理或流程控制。
    row.payload = json.dumps(snapshot.model_dump(mode="json"), ensure_ascii=False) # 调用这行代码对应的处理能力，推进当前业务流程。
    row.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S") # 调用这行代码对应的处理能力，推进当前业务流程。
    session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。
    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。


async def _build_auction_snapshot_uncached(  # 定义 _build_auction_snapshot_uncached 函数，把这段可复用处理逻辑集中封装。
    *,
    requested_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    force: bool = False,  # reserved for future cache invalidation
    auction_metric_limit: int = 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    prep_mode: bool = False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> AuctionSnapshotResponse: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    del force # 执行当前语句，完成该位置对应的数据处理或流程控制。

    req_date, actual_date = _resolve_target_dates(requested_date, prep_mode, session) # 调用这行代码对应的处理能力，推进当前业务流程。
    prev_date, _ = _resolve_adjacent_trade_dates(session, actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    prev_prev_date, _ = _resolve_adjacent_trade_dates(session, prev_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    snapshot_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S") # 设置 snapshot_time，保存后续处理需要使用的值。

    candidates, pool_summaries = _build_candidate_pool( # 调用这行代码对应的处理能力，推进当前业务流程。
        session=session, # 设置 session，保存后续处理需要使用的值。
        prev_date=prev_date, # 设置 prev_date，保存后续处理需要使用的值。
        prev_prev_date=prev_prev_date, # 设置 prev_prev_date，保存后续处理需要使用的值。
    )

    today = datetime.now().strftime("%Y-%m-%d") # 设置 today，保存后续处理需要使用的值。
    is_today = actual_date == today # 执行当前语句，完成该位置对应的数据处理或流程控制。
    latest_trade_date = today if is_trade_day(today) else get_prev_trade_day(today) # 设置 latest_trade_date，保存后续处理需要使用的值。
    market_open = is_today and is_trade_day(today) and is_intraday_session_window() # 设置 market_open，保存后续处理需要使用的值。
    is_preopen = is_today and is_trade_day(today) and _is_preopen_window() # 设置 is_preopen，保存后续处理需要使用的值。

    quote_map: dict[str, _SpotQuote] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if market_open:  # 判断 market_open，决定是否进入这个处理分支。
        candidate_codes = [item.code for item in candidates] # 设置 candidate_codes，保存后续处理需要使用的值。
        if candidate_codes:  # 判断 candidate_codes，决定是否进入这个处理分支。
            try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                quote_map = await asyncio.to_thread( # 设置 quote_map，保存后续处理需要使用的值。
                    _fetch_targeted_sina_quote_map, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    candidate_codes, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                )
            except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                    "auction targeted quote fetch failed date=%s error=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    actual_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    exc, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                )
        if not quote_map:  # 判断 not quote_map，决定是否进入这个处理分支。
            try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                quote_map = await asyncio.to_thread(_fetch_spot_quote_map) # 设置 quote_map，保存后续处理需要使用的值。
            except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                logger.warning("auction spot fetch failed date=%s error=%s", actual_date, exc)  # 记录运行日志，用于观察流程状态和排查问题。
    elif candidates and ((not is_today and actual_date <= latest_trade_date) or (is_today and not is_preopen)):  # 判断 candidates and ((not is_today and actual_date <= latest_trade_date) or (is_today and not is_preopen))，决定是否进入这个处理分支。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            quote_map = await asyncio.to_thread( # 设置 quote_map，保存后续处理需要使用的值。
                _fetch_historical_quote_map, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                codes=[item.code for item in candidates], # 设置 codes，保存后续处理需要使用的值。
                trade_date=actual_date, # 设置 trade_date，保存后续处理需要使用的值。
                prev_date=prev_date, # 设置 prev_date，保存后续处理需要使用的值。
            )
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("auction historical quote fetch failed date=%s error=%s", actual_date, exc)  # 记录运行日志，用于观察流程状态和排查问题。

    metrics_map: dict[str, dict[str, float | str | bool]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_metrics_available = False # 设置 auction_metrics_available，保存后续处理需要使用的值。
    auction_metrics_status = "disabled" # 设置 auction_metrics_status，保存后续处理需要使用的值。
    auction_metrics_message = "" # 设置 auction_metrics_message，保存后续处理需要使用的值。
    if quote_map and auction_metric_limit > 0 and candidates:  # 判断 quote_map and auction_metric_limit > 0 and candidates，决定是否进入这个处理分支。
        limit = max(0, min(int(auction_metric_limit), 200)) # 设置 limit，保存后续处理需要使用的值。
        target_codes = [item.code for item in candidates[:limit]] # 设置 target_codes，保存后续处理需要使用的值。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            metrics_map = await asyncio.to_thread( # 设置 metrics_map，保存后续处理需要使用的值。
                _fetch_batch_auction_metrics, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                codes=target_codes, # 设置 codes，保存后续处理需要使用的值。
                quote_map=quote_map, # 设置 quote_map，保存后续处理需要使用的值。
                trade_date=actual_date, # 设置 trade_date，保存后续处理需要使用的值。
            )
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("auction pre-min batch failed date=%s error=%s", actual_date, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            auction_metrics_status = "unavailable" # 设置 auction_metrics_status，保存后续处理需要使用的值。
            auction_metrics_message = "盘前竞价数据源暂不可用" # 设置 auction_metrics_message，保存后续处理需要使用的值。

        if metrics_map:  # 判断 metrics_map，决定是否进入这个处理分支。
            auction_metrics_available = True # 设置 auction_metrics_available，保存后续处理需要使用的值。
            auction_metrics_status = "available" # 设置 auction_metrics_status，保存后续处理需要使用的值。
            auction_metrics_message = "" # 设置 auction_metrics_message，保存后续处理需要使用的值。
        elif auction_metrics_status != "unavailable":  # 判断 auction_metrics_status != "unavailable"，决定是否进入这个处理分支。
            auction_metrics_status = "unavailable" # 设置 auction_metrics_status，保存后续处理需要使用的值。
            auction_metrics_message = "盘前竞价数据源暂不可用" # 设置 auction_metrics_message，保存后续处理需要使用的值。
    elif auction_metric_limit <= 0:  # 判断 auction_metric_limit <= 0，决定是否进入这个处理分支。
        auction_metrics_status = "disabled" # 设置 auction_metrics_status，保存后续处理需要使用的值。
        auction_metrics_message = "未请求竞价指标" # 设置 auction_metrics_message，保存后续处理需要使用的值。
    elif not quote_map:  # 判断 not quote_map，决定是否进入这个处理分支。
        auction_metrics_status = "unavailable" # 设置 auction_metrics_status，保存后续处理需要使用的值。
        auction_metrics_message = "缺少行情基准，未计算竞价指标" # 设置 auction_metrics_message，保存后续处理需要使用的值。
    elif not candidates:  # 判断 not candidates，决定是否进入这个处理分支。
        auction_metrics_status = "disabled" # 设置 auction_metrics_status，保存后续处理需要使用的值。
        auction_metrics_message = "当前无候选股票" # 设置 auction_metrics_message，保存后续处理需要使用的值。

    rows: list[AuctionStockRowResponse] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item in candidates:  # 遍历数据集合，逐项执行同一套处理逻辑。
        quote = quote_map.get(item.code) # 设置 quote，保存后续处理需要使用的值。
        has_quote = bool(quote and quote.pre_close > 0) # 设置 has_quote，保存后续处理需要使用的值。
        pre_close = float(quote.pre_close) if quote else 0.0 # 设置 pre_close，保存后续处理需要使用的值。
        open_price = float(quote.open_price) if quote else 0.0 # 设置 open_price，保存后续处理需要使用的值。
        latest_price = float(quote.latest_price) if quote else 0.0 # 设置 latest_price，保存后续处理需要使用的值。
        latest_pct = float(quote.pct_change) if quote else 0.0 # 设置 latest_pct，保存后续处理需要使用的值。
        high_price = float(quote.high_price) if quote else 0.0 # 设置 high_price，保存后续处理需要使用的值。
        turnover = float(quote.turnover) if quote else 0.0 # 设置 turnover，保存后续处理需要使用的值。
        live_amount = float(quote.amount) if quote else 0.0 # 设置 live_amount，保存后续处理需要使用的值。
        volume = float(quote.volume) if quote else 0.0 # 设置 volume，保存后续处理需要使用的值。

        if turnover <= 0 and item.float_val > 0 and volume > 0 and latest_price > 0:  # 判断 turnover <= 0 and item.float_val > 0 and volume > 0 and latest_price > 0，决定是否进入这个处理分支。
            turnover = (volume * latest_price / float(item.float_val)) * 100.0 # 设置 turnover，保存后续处理需要使用的值。

        open_pct = ( # 设置 open_pct，保存后续处理需要使用的值。
            ((open_price / pre_close) - 1) * 100.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if pre_close > 0 and open_price > 0  # 判断 pre_close > 0 and open_price > 0，决定是否进入这个处理分支。
            else 0.0  # 处理上一个条件不成立时的备用逻辑。
        )
        limit_pct = _limit_pct_for_code(item.code) # 设置 limit_pct，保存后续处理需要使用的值。
        limit_up_price = ( # 设置 limit_up_price，保存后续处理需要使用的值。
            _round_price(pre_close * (1 + (limit_pct / 100.0))) # 调用这行代码对应的处理能力，推进当前业务流程。
            if pre_close > 0  # 判断 pre_close > 0，决定是否进入这个处理分支。
            else 0.0  # 处理上一个条件不成立时的备用逻辑。
        )
        auction_at_limit = bool( # 设置 auction_at_limit，保存后续处理需要使用的值。
            open_price > 0 and limit_up_price > 0 and open_price >= (limit_up_price * 0.999) # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        hit_limit_up = bool( # 设置 hit_limit_up，保存后续处理需要使用的值。
            high_price > 0 and limit_up_price > 0 and high_price >= (limit_up_price * 0.999) # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )

        metrics = metrics_map.get(item.code, {}) # 设置 metrics，保存后续处理需要使用的值。
        auction_price = _safe_float(metrics.get("auction_price"), open_price) # 设置 auction_price，保存后续处理需要使用的值。
        auction_amount = _safe_float(metrics.get("auction_amount")) # 设置 auction_amount，保存后续处理需要使用的值。
        auction_volume = _safe_float(metrics.get("auction_volume")) # 设置 auction_volume，保存后续处理需要使用的值。
        auction_time = str(metrics.get("auction_time") or ("09:25" if open_price > 0 else "")) # 设置 auction_time，保存后续处理需要使用的值。
        pct_0915 = _safe_float(metrics.get("pct_0915")) # 设置 pct_0915，保存后续处理需要使用的值。
        pct_0920 = _safe_float(metrics.get("pct_0920")) # 设置 pct_0920，保存后续处理需要使用的值。
        pct_0925 = _safe_float(metrics.get("pct_0925")) # 设置 pct_0925，保存后续处理需要使用的值。
        seal_amount_0915 = _safe_float(metrics.get("seal_amount_0915")) # 设置 seal_amount_0915，保存后续处理需要使用的值。
        seal_amount_0920 = _safe_float(metrics.get("seal_amount_0920")) # 设置 seal_amount_0920，保存后续处理需要使用的值。
        seal_amount_0925 = _safe_float(metrics.get("seal_amount_0925")) # 设置 seal_amount_0925，保存后续处理需要使用的值。

        sorted_tags = [tag for tag in TAG_PRIORITY if tag in item.tags] # 设置 sorted_tags，保存后续处理需要使用的值。
        primary_tag = sorted_tags[0] if sorted_tags else TAG_BROKEN # 设置 primary_tag，保存后续处理需要使用的值。
        signal = _pick_signal( # 设置 signal，保存后续处理需要使用的值。
            has_quote=has_quote, # 设置 has_quote，保存后续处理需要使用的值。
            open_pct=open_pct, # 设置 open_pct，保存后续处理需要使用的值。
            auction_at_limit=auction_at_limit, # 设置 auction_at_limit，保存后续处理需要使用的值。
        )

        rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            AuctionStockRowResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
                code=item.code, # 设置 code，保存后续处理需要使用的值。
                name=item.name or item.code, # 设置 name，保存后续处理需要使用的值。
                pool_tags=sorted_tags, # 设置 pool_tags，保存后续处理需要使用的值。
                primary_pool_tag=primary_tag, # 设置 primary_pool_tag，保存后续处理需要使用的值。
                sector=_normalize_sector_name(item.concepts[0] if item.concepts else DEFAULT_SECTOR_NAME), # 设置 sector，保存后续处理需要使用的值。
                float_val=round(float(item.float_val or 0.0), 2), # 设置 float_val，保存后续处理需要使用的值。
                yesterday_board=item.yesterday_board, # 设置 yesterday_board，保存后续处理需要使用的值。
                previous_close=round(pre_close, 2), # 设置 previous_close，保存后续处理需要使用的值。
                open_price=round(open_price, 2), # 设置 open_price，保存后续处理需要使用的值。
                open_pct=round(open_pct, 2), # 设置 open_pct，保存后续处理需要使用的值。
                latest_price=round(latest_price, 2), # 设置 latest_price，保存后续处理需要使用的值。
                latest_pct=round(latest_pct, 2), # 设置 latest_pct，保存后续处理需要使用的值。
                sector_auction_pct=0.0, # 设置 sector_auction_pct，保存后续处理需要使用的值。
                limit_up_price=round(limit_up_price, 2), # 设置 limit_up_price，保存后续处理需要使用的值。
                auction_price=round(auction_price, 2), # 设置 auction_price，保存后续处理需要使用的值。
                auction_amount=round(auction_amount, 2), # 设置 auction_amount，保存后续处理需要使用的值。
                auction_volume=round(auction_volume, 2), # 设置 auction_volume，保存后续处理需要使用的值。
                auction_time=auction_time, # 设置 auction_time，保存后续处理需要使用的值。
                pct_0915=round(pct_0915, 2), # 设置 pct_0915，保存后续处理需要使用的值。
                pct_0920=round(pct_0920, 2), # 设置 pct_0920，保存后续处理需要使用的值。
                pct_0925=round(pct_0925, 2), # 设置 pct_0925，保存后续处理需要使用的值。
                seal_amount_0915=round(seal_amount_0915, 2), # 设置 seal_amount_0915，保存后续处理需要使用的值。
                seal_amount_0920=round(seal_amount_0920, 2), # 设置 seal_amount_0920，保存后续处理需要使用的值。
                seal_amount_0925=round(seal_amount_0925, 2), # 设置 seal_amount_0925，保存后续处理需要使用的值。
                auction_at_limit=auction_at_limit, # 设置 auction_at_limit，保存后续处理需要使用的值。
                hit_limit_up=hit_limit_up, # 设置 hit_limit_up，保存后续处理需要使用的值。
                live_amount=round(live_amount, 2), # 设置 live_amount，保存后续处理需要使用的值。
                turnover=round(turnover, 2), # 设置 turnover，保存后续处理需要使用的值。
                reason=item.reason, # 设置 reason，保存后续处理需要使用的值。
                signal=signal, # 设置 signal，保存后续处理需要使用的值。
            )
        )

    overview = _build_overview( # 设置 overview，保存后续处理需要使用的值。
        rows, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        auction_metrics_available=auction_metrics_available, # 设置 auction_metrics_available，保存后续处理需要使用的值。
        auction_metrics_status=auction_metrics_status, # 设置 auction_metrics_status，保存后续处理需要使用的值。
        auction_metrics_message=auction_metrics_message, # 设置 auction_metrics_message，保存后续处理需要使用的值。
    )
    sectors = _build_sector_rows(rows) # 设置 sectors，保存后续处理需要使用的值。
    sector_avg_map = {item.sector: item.avg_open_pct for item in sectors} # 设置 sector_avg_map，保存后续处理需要使用的值。
    for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        row.sector_auction_pct = round(float(sector_avg_map.get(row.sector, 0.0)), 2) # 调用这行代码对应的处理能力，推进当前业务流程。
    stale = (not is_today) or (not market_open) or (is_today and not quote_map) # 设置 stale，保存后续处理需要使用的值。

    return AuctionSnapshotResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        requested_date=req_date, # 设置 requested_date，保存后续处理需要使用的值。
        actual_date=actual_date, # 设置 actual_date，保存后续处理需要使用的值。
        previous_trade_date=prev_date, # 设置 previous_trade_date，保存后续处理需要使用的值。
        previous_previous_trade_date=prev_prev_date, # 设置 previous_previous_trade_date，保存后续处理需要使用的值。
        snapshot_time=snapshot_time, # 设置 snapshot_time，保存后续处理需要使用的值。
        market_open=market_open, # 设置 market_open，保存后续处理需要使用的值。
        stale=stale, # 设置 stale，保存后续处理需要使用的值。
        pool_summaries=pool_summaries, # 设置 pool_summaries，保存后续处理需要使用的值。
        overview=overview, # 设置 overview，保存后续处理需要使用的值。
        stocks=rows, # 设置 stocks，保存后续处理需要使用的值。
        sectors=sectors, # 设置 sectors，保存后续处理需要使用的值。
    )


async def build_auction_snapshot(  # 定义 build_auction_snapshot 函数，把这段可复用处理逻辑集中封装。
    *,
    requested_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    force: bool = False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_metric_limit: int = 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    prep_mode: bool = False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> AuctionSnapshotResponse: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    req_date, actual_date = _resolve_target_dates(requested_date, prep_mode, session) # 调用这行代码对应的处理能力，推进当前业务流程。
    mode = _cache_mode(prep_mode) # 设置 mode，保存后续处理需要使用的值。

    today = datetime.now().strftime("%Y-%m-%d") # 设置 today，保存后续处理需要使用的值。
    is_today = actual_date == today # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market_open = is_today and is_trade_day(today) and is_intraday_session_window() # 设置 market_open，保存后续处理需要使用的值。
    is_preopen = is_today and is_trade_day(today) and _is_preopen_window() # 设置 is_preopen，保存后续处理需要使用的值。

    cache_row, cached_snapshot = _read_cached_snapshot( # 调用这行代码对应的处理能力，推进当前业务流程。
        session=session, # 设置 session，保存后续处理需要使用的值。
        date=actual_date, # 设置 date，保存后续处理需要使用的值。
        mode=mode, # 设置 mode，保存后续处理需要使用的值。
        requested_date=req_date, # 设置 requested_date，保存后续处理需要使用的值。
    )
    stale_cache = bool(cache_row and _is_snapshot_stale(cache_row.snapshot_time)) # 设置 stale_cache，保存后续处理需要使用的值。
    needs_today_phase_refresh = _needs_today_cache_refresh( # 设置 needs_today_phase_refresh，保存后续处理需要使用的值。
        cached_snapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        is_today=is_today, # 设置 is_today，保存后续处理需要使用的值。
        market_open=market_open, # 设置 market_open，保存后续处理需要使用的值。
        is_preopen=is_preopen, # 设置 is_preopen，保存后续处理需要使用的值。
    )

    should_refresh = force # 设置 should_refresh，保存后续处理需要使用的值。
    if not should_refresh and cached_snapshot is None:  # 判断 not should_refresh and cached_snapshot is None，决定是否进入这个处理分支。
        should_refresh = True # 设置 should_refresh，保存后续处理需要使用的值。
    if not should_refresh and needs_today_phase_refresh:  # 判断 not should_refresh and needs_today_phase_refresh，决定是否进入这个处理分支。
        should_refresh = True # 设置 should_refresh，保存后续处理需要使用的值。
    if not should_refresh and is_today and market_open and stale_cache:  # 判断 not should_refresh and is_today and market_open and stale_cache，决定是否进入这个处理分支。
        should_refresh = True # 设置 should_refresh，保存后续处理需要使用的值。

    if should_refresh:  # 判断 should_refresh，决定是否进入这个处理分支。
        async with _live_refresh_lock: # 执行当前语句，完成该位置对应的数据处理或流程控制。
            cache_row, cached_snapshot = _read_cached_snapshot( # 调用这行代码对应的处理能力，推进当前业务流程。
                session=session, # 设置 session，保存后续处理需要使用的值。
                date=actual_date, # 设置 date，保存后续处理需要使用的值。
                mode=mode, # 设置 mode，保存后续处理需要使用的值。
                requested_date=req_date, # 设置 requested_date，保存后续处理需要使用的值。
            )
            stale_cache = bool(cache_row and _is_snapshot_stale(cache_row.snapshot_time)) # 设置 stale_cache，保存后续处理需要使用的值。
            needs_today_phase_refresh = _needs_today_cache_refresh( # 设置 needs_today_phase_refresh，保存后续处理需要使用的值。
                cached_snapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                is_today=is_today, # 设置 is_today，保存后续处理需要使用的值。
                market_open=market_open, # 设置 market_open，保存后续处理需要使用的值。
                is_preopen=is_preopen, # 设置 is_preopen，保存后续处理需要使用的值。
            )
            if (  # 判断 (，决定是否进入这个处理分支。
                not force # 执行当前语句，完成该位置对应的数据处理或流程控制。
                and cached_snapshot is not None # 执行当前语句，完成该位置对应的数据处理或流程控制。
                and not needs_today_phase_refresh # 执行当前语句，完成该位置对应的数据处理或流程控制。
                and (not is_today or not market_open or not stale_cache) # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
                return cached_snapshot  # 返回当前函数的处理结果或页面要渲染的结构。

            fresh_snapshot = await _build_auction_snapshot_uncached( # 设置 fresh_snapshot，保存后续处理需要使用的值。
                requested_date=requested_date, # 设置 requested_date，保存后续处理需要使用的值。
                session=session, # 设置 session，保存后续处理需要使用的值。
                force=False, # 设置 force，保存后续处理需要使用的值。
                auction_metric_limit=auction_metric_limit, # 设置 auction_metric_limit，保存后续处理需要使用的值。
                prep_mode=prep_mode, # 设置 prep_mode，保存后续处理需要使用的值。
            )
            cached_quote_count = ( # 设置 cached_quote_count，保存后续处理需要使用的值。
                int(cached_snapshot.overview.available_quote_count or 0) # 调用这行代码对应的处理能力，推进当前业务流程。
                if cached_snapshot is not None  # 判断 cached_snapshot is not None，决定是否进入这个处理分支。
                else 0  # 处理上一个条件不成立时的备用逻辑。
            )
            fresh_quote_count = int(fresh_snapshot.overview.available_quote_count or 0) # 设置 fresh_quote_count，保存后续处理需要使用的值。
            if (  # 判断 (，决定是否进入这个处理分支。
                is_today # 执行当前语句，完成该位置对应的数据处理或流程控制。
                and market_open # 执行当前语句，完成该位置对应的数据处理或流程控制。
                and fresh_quote_count <= 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
                and cached_snapshot is not None # 执行当前语句，完成该位置对应的数据处理或流程控制。
                and cached_quote_count > 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
                logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                    "auction live refresh empty, keep cached snapshot date=%s cached_quotes=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    actual_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    cached_quote_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                )
                return cached_snapshot  # 返回当前函数的处理结果或页面要渲染的结构。
            _persist_cached_snapshot( # 调用这行代码对应的处理能力，推进当前业务流程。
                session=session, # 设置 session，保存后续处理需要使用的值。
                date=actual_date, # 设置 date，保存后续处理需要使用的值。
                mode=mode, # 设置 mode，保存后续处理需要使用的值。
                snapshot=fresh_snapshot, # 设置 snapshot，保存后续处理需要使用的值。
            )
            return fresh_snapshot  # 返回当前函数的处理结果或页面要渲染的结构。

    if cached_snapshot is not None:  # 判断 cached_snapshot is not None，决定是否进入这个处理分支。
        return cached_snapshot  # 返回当前函数的处理结果或页面要渲染的结构。

    fresh_snapshot = await _build_auction_snapshot_uncached( # 设置 fresh_snapshot，保存后续处理需要使用的值。
        requested_date=requested_date, # 设置 requested_date，保存后续处理需要使用的值。
        session=session, # 设置 session，保存后续处理需要使用的值。
        force=False, # 设置 force，保存后续处理需要使用的值。
        auction_metric_limit=auction_metric_limit, # 设置 auction_metric_limit，保存后续处理需要使用的值。
        prep_mode=prep_mode, # 设置 prep_mode，保存后续处理需要使用的值。
    )
    _persist_cached_snapshot( # 调用这行代码对应的处理能力，推进当前业务流程。
        session=session, # 设置 session，保存后续处理需要使用的值。
        date=actual_date, # 设置 date，保存后续处理需要使用的值。
        mode=mode, # 设置 mode，保存后续处理需要使用的值。
        snapshot=fresh_snapshot, # 设置 snapshot，保存后续处理需要使用的值。
    )
    return fresh_snapshot  # 返回当前函数的处理结果或页面要渲染的结构。


async def refresh_today_auction_snapshot_if_needed() -> AuctionSnapshotResponse | None:  # 定义 refresh_today_auction_snapshot_if_needed 函数，把这段可复用处理逻辑集中封装。
    today = datetime.now().strftime("%Y-%m-%d") # 设置 today，保存后续处理需要使用的值。
    if not is_trade_day(today):  # 判断 not is_trade_day(today)，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    if not is_intraday_session_window():  # 判断 not is_intraday_session_window()，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        return await build_auction_snapshot(  # 返回当前函数的处理结果或页面要渲染的结构。
            requested_date=today, # 设置 requested_date，保存后续处理需要使用的值。
            session=session, # 设置 session，保存后续处理需要使用的值。
            force=False, # 设置 force，保存后续处理需要使用的值。
            prep_mode=False, # 设置 prep_mode，保存后续处理需要使用的值。
        )


async def refresh_auction_snapshots_for_date(  # 定义 refresh_auction_snapshots_for_date 函数，把这段可复用处理逻辑集中封装。
    *,
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    include_prep: bool = True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    live_metric_limit: int = 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, AuctionSnapshotResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Force-refresh and persist auction snapshots for a trade date."""
    snapshots: dict[str, AuctionSnapshotResponse] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        live_snapshot = await build_auction_snapshot( # 设置 live_snapshot，保存后续处理需要使用的值。
            requested_date=date, # 设置 requested_date，保存后续处理需要使用的值。
            session=session, # 设置 session，保存后续处理需要使用的值。
            force=True, # 设置 force，保存后续处理需要使用的值。
            auction_metric_limit=max(0, min(int(live_metric_limit), 200)), # 设置 auction_metric_limit，保存后续处理需要使用的值。
            prep_mode=False, # 设置 prep_mode，保存后续处理需要使用的值。
        )
        snapshots[CACHE_MODE_LIVE] = live_snapshot # 执行当前语句，完成该位置对应的数据处理或流程控制。

        if include_prep:  # 判断 include_prep，决定是否进入这个处理分支。
            prep_snapshot = await build_auction_snapshot( # 设置 prep_snapshot，保存后续处理需要使用的值。
                requested_date=date, # 设置 requested_date，保存后续处理需要使用的值。
                session=session, # 设置 session，保存后续处理需要使用的值。
                force=True, # 设置 force，保存后续处理需要使用的值。
                auction_metric_limit=0, # 设置 auction_metric_limit，保存后续处理需要使用的值。
                prep_mode=True, # 设置 prep_mode，保存后续处理需要使用的值。
            )
            snapshots[CACHE_MODE_PREP] = prep_snapshot # 执行当前语句，完成该位置对应的数据处理或流程控制。

    return snapshots  # 返回当前函数的处理结果或页面要渲染的结构。
