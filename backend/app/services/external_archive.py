"""
文件说明：外围市场归档服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import random  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。
import time  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime, time as dt_time, timedelta, timezone  # 导入依赖模块或业务对象，供后续代码使用。
from io import StringIO  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Any  # 导入依赖模块或业务对象，供后续代码使用。
from zoneinfo import ZoneInfo  # 导入依赖模块或业务对象，供后续代码使用。

import akshare as ak  # 导入依赖模块或业务对象，供后续代码使用。
import pandas as pd  # 导入依赖模块或业务对象，供后续代码使用。
import requests  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, select  # 导入依赖模块或业务对象，供后续代码使用。

from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import ExternalWindSnapshot  # 导入依赖模块或业务对象，供后续代码使用。
from app.utils.date_utils import get_next_trade_day, get_prev_trade_day, is_trade_day, resolve_date  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("service.external_archive") # 设置 logger，保存后续处理需要使用的值。

BEIJING_TZ = timezone(timedelta(hours=8)) # 设置 BEIJING_TZ，保存后续处理需要使用的值。
NEW_YORK_TZ = ZoneInfo("America/New_York") # 设置 NEW_YORK_TZ，保存后续处理需要使用的值。
TIME_FMT = "%Y-%m-%d %H:%M:%S" # 设置 TIME_FMT，保存后续处理需要使用的值。
A_SHARE_CLOSE_CUTOFF = dt_time(hour=15, minute=5) # 设置 A_SHARE_CLOSE_CUTOFF，保存后续处理需要使用的值。
TRADINGVIEW_SECTOR_URL = "https://www.tradingview.com/markets/stocks-usa/sectorandindustry-sector/" # 设置 TRADINGVIEW_SECTOR_URL，保存后续处理需要使用的值。
TRADINGVIEW_INDUSTRY_URL = "https://www.tradingview.com/markets/stocks-usa/sectorandindustry-industry/" # 设置 TRADINGVIEW_INDUSTRY_URL，保存后续处理需要使用的值。
TRADINGVIEW_HEADERS = { # 设置 TRADINGVIEW_HEADERS，保存后续处理需要使用的值。
    "User-Agent": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ),
    "Accept-Language": "en-US,en;q=0.9", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
US_INDEX_SPECS: tuple[tuple[str, str], ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    (".INX", "标普500"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    (".IXIC", "纳斯达克"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    (".DJI", "道琼斯"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
A_SHARE_HINTS: tuple[tuple[str, str], ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("technology", "A股科技成长链"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("semiconductor", "A股半导体与先进封装"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("energy", "A股油气与煤化工"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("industrial", "A股高端装备与机器人"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("health care", "A股创新药与医疗器械"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("communication", "A股算力、光模块与运营商"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("financial", "A股券商与金融IT"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("consumer", "A股可选消费和品牌零售"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("real estate", "A股地产链与建材"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("materials", "A股有色、化工与资源品"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("utilities", "A股电力公用事业"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("aerospace", "A股商业航天与军工链"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("software", "A股软件和AI应用"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("internet", "A股互联网平台与营销服务"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("biotechnology", "A股创新药与CXO"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
)

_archive_lock = asyncio.Lock() # 设置 _archive_lock，保存后续处理需要使用的值。
_ak_lock = asyncio.Lock() # 设置 _ak_lock，保存后续处理需要使用的值。
_ak_last_at = 0.0 # 设置 _ak_last_at，保存后续处理需要使用的值。


def _now_bj() -> datetime:  # 定义 _now_bj 函数，把这段可复用处理逻辑集中封装。
    return datetime.now(BEIJING_TZ)  # 返回当前函数的处理结果或页面要渲染的结构。


def _blank_payload(trade_date: str = "") -> dict[str, Any]:  # 定义 _blank_payload 函数，把这段可复用处理逻辑集中封装。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "as_of": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "trade_date": trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "finalized": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "final_sync_at": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report_generated_at": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report_us_trade_date": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report_sources": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "market_board_source": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_indices": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "rates": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "fx": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _safe_float(value: Any, default: float = 0.0) -> float:  # 定义 _safe_float 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return float(value)  # 返回当前函数的处理结果或页面要渲染的结构。
    except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。


def _safe_int(value: Any, default: int = 0) -> int:  # 定义 _safe_int 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return int(float(value))  # 返回当前函数的处理结果或页面要渲染的结构。
    except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。


def _clean_text(value: Any) -> str:  # 定义 _clean_text 函数，把这段可复用处理逻辑集中封装。
    return " ".join(str(value or "").replace("\xa0", " ").replace("\u202f", " ").split()).strip()  # 返回当前函数的处理结果或页面要渲染的结构。


def _market_label(value: Any) -> str:  # 定义 _market_label 函数，把这段可复用处理逻辑集中封装。
    text = _clean_text(value) # 设置 text，保存后续处理需要使用的值。
    return text.title() if text and text == text.lower() else text  # 返回当前函数的处理结果或页面要渲染的结构。


def _status(value: float) -> str:  # 定义 _status 函数，把这段可复用处理逻辑集中封装。
    if value > 0:  # 判断 value > 0，决定是否进入这个处理分支。
        return "up"  # 返回当前函数的处理结果或页面要渲染的结构。
    if value < 0:  # 判断 value < 0，决定是否进入这个处理分支。
        return "down"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "flat"  # 返回当前函数的处理结果或页面要渲染的结构。


def _signed(value: float, digits: int = 2, suffix: str = "") -> str:  # 定义 _signed 函数，把这段可复用处理逻辑集中封装。
    return f"{value:+.{digits}f}{suffix}"  # 返回当前函数的处理结果或页面要渲染的结构。


def _pct_text(value: Any) -> float:  # 定义 _pct_text 函数，把这段可复用处理逻辑集中封装。
    normalized = _clean_text(value).replace("−", "-").replace("%", "") # 设置 normalized，保存后续处理需要使用的值。
    match = re.search(r"[-+]?\d+(?:\.\d+)?", normalized) # 设置 match，保存后续处理需要使用的值。
    return round(_safe_float(match.group(0), 0.0), 2) if match else 0.0  # 返回当前函数的处理结果或页面要渲染的结构。


def _rows(value: Any) -> list[dict[str, Any]]:  # 定义 _rows 函数，把这段可复用处理逻辑集中封装。
    if isinstance(value, list):  # 判断 isinstance(value, list)，决定是否进入这个处理分支。
        return [item for item in value if isinstance(item, dict)]  # 返回当前函数的处理结果或页面要渲染的结构。
    if isinstance(value, dict):  # 判断 isinstance(value, dict)，决定是否进入这个处理分支。
        return [value]  # 返回当前函数的处理结果或页面要渲染的结构。
    return []  # 返回当前函数的处理结果或页面要渲染的结构。


def _repair_text(text: str) -> str:  # 定义 _repair_text 函数，把这段可复用处理逻辑集中封装。
    value = str(text or "") # 设置 value，保存后续处理需要使用的值。
    if not any(0x80 <= ord(ch) <= 0xFF for ch in value):  # 判断 not any(0x80 <= ord(ch) <= 0xFF for ch in value)，决定是否进入这个处理分支。
        return value  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        repaired = value.encode("latin1").decode("utf-8") # 设置 repaired，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return value  # 返回当前函数的处理结果或页面要渲染的结构。
    chinese_before = sum("\u4e00" <= ch <= "\u9fff" for ch in value) # 设置 chinese_before，保存后续处理需要使用的值。
    chinese_after = sum("\u4e00" <= ch <= "\u9fff" for ch in repaired) # 设置 chinese_after，保存后续处理需要使用的值。
    return repaired if chinese_after >= chinese_before else value  # 返回当前函数的处理结果或页面要渲染的结构。


def _repair(value: Any) -> Any:  # 定义 _repair 函数，把这段可复用处理逻辑集中封装。
    if isinstance(value, str):  # 判断 isinstance(value, str)，决定是否进入这个处理分支。
        return _repair_text(value)  # 返回当前函数的处理结果或页面要渲染的结构。
    if isinstance(value, list):  # 判断 isinstance(value, list)，决定是否进入这个处理分支。
        return [_repair(item) for item in value]  # 返回当前函数的处理结果或页面要渲染的结构。
    if isinstance(value, dict):  # 判断 isinstance(value, dict)，决定是否进入这个处理分支。
        return {key: _repair(item) for key, item in value.items()}  # 返回当前函数的处理结果或页面要渲染的结构。
    return value  # 返回当前函数的处理结果或页面要渲染的结构。


def _pick_column(columns: list[str], *candidates: str) -> str:  # 定义 _pick_column 函数，把这段可复用处理逻辑集中封装。
    normalized = {column: _clean_text(column).lower() for column in columns} # 设置 normalized，保存后续处理需要使用的值。
    for candidate in candidates:  # 遍历数据集合，逐项执行同一套处理逻辑。
        target = _clean_text(candidate).lower() # 设置 target，保存后续处理需要使用的值。
        for column, current in normalized.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
            if current == target or target in current:  # 判断 current == target or target in current，决定是否进入这个处理分支。
                return column  # 返回当前函数的处理结果或页面要渲染的结构。
    raise KeyError(f"missing column for {candidates!r}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。


async def _ak_call(func, tag: str):  # 定义 _ak_call 函数，把这段可复用处理逻辑集中封装。
    global _ak_last_at # 执行当前语句，完成该位置对应的数据处理或流程控制。
    last_error: Exception | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for attempt in range(3):  # 遍历数据集合，逐项执行同一套处理逻辑。
        async with _ak_lock: # 执行当前语句，完成该位置对应的数据处理或流程控制。
            wait = 1.2 - (time.time() - _ak_last_at) # 设置 wait，保存后续处理需要使用的值。
            if wait > 0:  # 判断 wait > 0，决定是否进入这个处理分支。
                await asyncio.sleep(wait + random.uniform(0.05, 0.2))  # 等待异步任务完成，再继续执行后面的逻辑。
            _ak_last_at = time.time() # 设置 _ak_last_at，保存后续处理需要使用的值。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            return await asyncio.to_thread(func)  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            last_error = exc # 设置 last_error，保存后续处理需要使用的值。
            if attempt == 2:  # 判断 attempt == 2，决定是否进入这个处理分支。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
            logger.warning("ak retry tag=%s attempt=%s error=%s", tag, attempt + 1, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            await asyncio.sleep((attempt + 1) * 1.2 + random.uniform(0.1, 0.3))  # 等待异步任务完成，再继续执行后面的逻辑。
    raise last_error or RuntimeError(f"ak call failed: {tag}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。


def _fetch_html(url: str, *, tag: str) -> str:  # 定义 _fetch_html 函数，把这段可复用处理逻辑集中封装。
    last_error: Exception | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for attempt in range(4):  # 遍历数据集合，逐项执行同一套处理逻辑。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            response = requests.get(url, headers=TRADINGVIEW_HEADERS, timeout=(8, 18)) # 设置 response，保存后续处理需要使用的值。
            response.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。
            return response.text  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            last_error = exc # 设置 last_error，保存后续处理需要使用的值。
            if attempt == 3:  # 判断 attempt == 3，决定是否进入这个处理分支。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
            logger.warning("market board retry tag=%s attempt=%s error=%s", tag, attempt + 1, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            time.sleep((attempt + 1) * 1.5 + random.uniform(0.1, 0.4)) # 调用这行代码对应的处理能力，推进当前业务流程。
    raise last_error or RuntimeError(f"fetch failed: {tag}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。


def _fetch_table(url: str, *, tag: str, label_column: str) -> pd.DataFrame:  # 定义 _fetch_table 函数，把这段可复用处理逻辑集中封装。
    tables = pd.read_html(StringIO(_fetch_html(url, tag=tag))) # 设置 tables，保存后续处理需要使用的值。
    for table in tables:  # 遍历数据集合，逐项执行同一套处理逻辑。
        columns = [_clean_text(column) for column in list(table.columns)] # 设置 columns，保存后续处理需要使用的值。
        lower_columns = [column.lower() for column in columns] # 设置 lower_columns，保存后续处理需要使用的值。
        if label_column.lower() in lower_columns and any("change" in column for column in lower_columns):  # 判断 label_column.lower() in lower_columns and any("change" in column for column in lower_columns)，决定是否进入这个处理分支。
            work = table.copy() # 设置 work，保存后续处理需要使用的值。
            work.columns = columns # 执行当前语句，完成该位置对应的数据处理或流程控制。
            return work  # 返回当前函数的处理结果或页面要渲染的结构。
    work = tables[0].copy() # 设置 work，保存后续处理需要使用的值。
    work.columns = [_clean_text(column) for column in list(work.columns)] # 调用这行代码对应的处理能力，推进当前业务流程。
    return work  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_sector_rows(df: pd.DataFrame) -> list[dict[str, Any]]:  # 定义 _build_sector_rows 函数，把这段可复用处理逻辑集中封装。
    columns = list(df.columns) # 设置 columns，保存后续处理需要使用的值。
    sector_col = _pick_column(columns, "Sector") # 设置 sector_col，保存后续处理需要使用的值。
    change_col = _pick_column(columns, "Change %", "Change") # 设置 change_col，保存后续处理需要使用的值。
    market_cap_col = _pick_column(columns, "Market cap") # 设置 market_cap_col，保存后续处理需要使用的值。
    volume_col = _pick_column(columns, "Volume") # 设置 volume_col，保存后续处理需要使用的值。
    industries_col = _pick_column(columns, "Industries") # 设置 industries_col，保存后续处理需要使用的值。
    stocks_col = _pick_column(columns, "Stocks") # 设置 stocks_col，保存后续处理需要使用的值。

    rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for _, row in df.iterrows():  # 遍历数据集合，逐项执行同一套处理逻辑。
        sector = _market_label(row.get(sector_col)) # 设置 sector，保存后续处理需要使用的值。
        if not sector:  # 判断 not sector，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "sector": sector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "change_pct": _pct_text(row.get(change_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "sample_size": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_name": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_ticker": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_change_pct": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "market_cap": _clean_text(row.get(market_cap_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "volume": _clean_text(row.get(volume_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "industries": _safe_int(row.get(industries_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "stocks": _safe_int(row.get(stocks_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source_name": "TradingView", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source_url": TRADINGVIEW_SECTOR_URL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )
    return rows  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_industry_rows(df: pd.DataFrame) -> list[dict[str, Any]]:  # 定义 _build_industry_rows 函数，把这段可复用处理逻辑集中封装。
    columns = list(df.columns) # 设置 columns，保存后续处理需要使用的值。
    industry_col = _pick_column(columns, "Industry") # 设置 industry_col，保存后续处理需要使用的值。
    sector_col = _pick_column(columns, "Sector") # 设置 sector_col，保存后续处理需要使用的值。
    change_col = _pick_column(columns, "Change %", "Change") # 设置 change_col，保存后续处理需要使用的值。
    market_cap_col = _pick_column(columns, "Market cap") # 设置 market_cap_col，保存后续处理需要使用的值。
    volume_col = _pick_column(columns, "Volume") # 设置 volume_col，保存后续处理需要使用的值。
    stocks_col = _pick_column(columns, "Stocks") # 设置 stocks_col，保存后续处理需要使用的值。

    rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for _, row in df.iterrows():  # 遍历数据集合，逐项执行同一套处理逻辑。
        industry = _market_label(row.get(industry_col)) # 设置 industry，保存后续处理需要使用的值。
        if not industry:  # 判断 not industry，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "industry": industry, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "sector": _market_label(row.get(sector_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "change_pct": _pct_text(row.get(change_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "market_cap": _clean_text(row.get(market_cap_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "volume": _clean_text(row.get(volume_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "stock_count": _safe_int(row.get(stocks_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source_name": "TradingView", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source_url": TRADINGVIEW_INDUSTRY_URL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )
    return rows  # 返回当前函数的处理结果或页面要渲染的结构。


def _fetch_market_board_snapshot() -> dict[str, Any]:  # 定义 _fetch_market_board_snapshot 函数，把这段可复用处理逻辑集中封装。
    payload = { # 设置 payload，保存后续处理需要使用的值。
        "market_board_source": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        sectors = _build_sector_rows( # 设置 sectors，保存后续处理需要使用的值。
            _fetch_table(TRADINGVIEW_SECTOR_URL, tag="tv_sector", label_column="Sector") # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        payload["us_sector_winners"] = sorted( # 调用这行代码对应的处理能力，推进当前业务流程。
            (item for item in sectors if item["change_pct"] > 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
            key=lambda item: item["change_pct"], # 设置 key，保存后续处理需要使用的值。
            reverse=True, # 设置 reverse，保存后续处理需要使用的值。
        )[:5] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        payload["us_sector_losers"] = sorted( # 调用这行代码对应的处理能力，推进当前业务流程。
            (item for item in sectors if item["change_pct"] < 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
            key=lambda item: item["change_pct"], # 设置 key，保存后续处理需要使用的值。
        )[:5] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("fetch tradingview sectors failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        industries = _build_industry_rows( # 设置 industries，保存后续处理需要使用的值。
            _fetch_table(TRADINGVIEW_INDUSTRY_URL, tag="tv_industry", label_column="Industry") # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        payload["us_industry_winners"] = sorted( # 调用这行代码对应的处理能力，推进当前业务流程。
            (item for item in industries if item["change_pct"] > 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
            key=lambda item: item["change_pct"], # 设置 key，保存后续处理需要使用的值。
            reverse=True, # 设置 reverse，保存后续处理需要使用的值。
        )[:5] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        payload["us_industry_losers"] = sorted( # 调用这行代码对应的处理能力，推进当前业务流程。
            (item for item in industries if item["change_pct"] < 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
            key=lambda item: item["change_pct"], # 设置 key，保存后续处理需要使用的值。
        )[:5] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("fetch tradingview industries failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。

    if (  # 判断 (，决定是否进入这个处理分支。
        payload["us_sector_winners"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        or payload["us_sector_losers"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        or payload["us_industry_winners"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        or payload["us_industry_losers"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        payload["market_board_source"] = "tradingview" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return payload  # 返回当前函数的处理结果或页面要渲染的结构。


async def _fetch_us_indices() -> list[dict[str, Any]]:  # 定义 _fetch_us_indices 函数，把这段可复用处理逻辑集中封装。
    rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for symbol, label in US_INDEX_SPECS:  # 遍历数据集合，逐项执行同一套处理逻辑。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            df = await _ak_call(lambda: ak.index_us_stock_sina(symbol=symbol), f"us_index_{symbol}") # 设置 df，保存后续处理需要使用的值。
            if df is None or len(df) < 2:  # 判断 df is None or len(df) < 2，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            latest = df.iloc[-1] # 设置 latest，保存后续处理需要使用的值。
            previous = df.iloc[-2] # 设置 previous，保存后续处理需要使用的值。
            close = _safe_float(latest.get("close")) # 设置 close，保存后续处理需要使用的值。
            prev_close = _safe_float(previous.get("close")) # 设置 prev_close，保存后续处理需要使用的值。
            if prev_close <= 0:  # 判断 prev_close <= 0，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            pct = (close / prev_close - 1.0) * 100 # 设置 pct，保存后续处理需要使用的值。
            rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                {
                    "name": label, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "value": f"{close:.2f}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "change": _signed(pct, 2, "%"), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "status": _status(pct), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "updated_at": str(latest.get("date") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                }
            )
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("fetch us index failed symbol=%s error=%s", symbol, exc)  # 记录运行日志，用于观察流程状态和排查问题。
    return rows  # 返回当前函数的处理结果或页面要渲染的结构。


async def _fetch_rates() -> list[dict[str, Any]]:  # 定义 _fetch_rates 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        df = await _ak_call(ak.bond_zh_us_rate, "bond_zh_us_rate") # 设置 df，保存后续处理需要使用的值。
        if df is None or len(df) < 2:  # 判断 df is None or len(df) < 2，决定是否进入这个处理分支。
            return []  # 返回当前函数的处理结果或页面要渲染的结构。

        date_col = _pick_column(list(df.columns), "日期") # 设置 date_col，保存后续处理需要使用的值。
        cn10_col = _pick_column(list(df.columns), "中国国债收益率10年") # 设置 cn10_col，保存后续处理需要使用的值。
        us10_col = _pick_column(list(df.columns), "美国国债收益率10年") # 设置 us10_col，保存后续处理需要使用的值。

        dates = pd.to_datetime(df[date_col], errors="coerce") # 设置 dates，保存后续处理需要使用的值。
        cn10_series = pd.to_numeric(df[cn10_col], errors="coerce") # 设置 cn10_series，保存后续处理需要使用的值。
        us10_series = pd.to_numeric(df[us10_col], errors="coerce") # 设置 us10_series，保存后续处理需要使用的值。
        spread_series = cn10_series - us10_series # 设置 spread_series，保存后续处理需要使用的值。

        def latest_pair(series: pd.Series) -> tuple[float, float, str] | None:  # 定义 latest_pair 函数，把这段可复用处理逻辑集中封装。
            valid = series.dropna() # 设置 valid，保存后续处理需要使用的值。
            if len(valid) < 2:  # 判断 len(valid) < 2，决定是否进入这个处理分支。
                return None  # 返回当前函数的处理结果或页面要渲染的结构。
            latest_index = valid.index[-1] # 设置 latest_index，保存后续处理需要使用的值。
            prev_index = valid.index[-2] # 设置 prev_index，保存后续处理需要使用的值。
            stamp = dates.loc[latest_index] if latest_index in dates.index else None # 设置 stamp，保存后续处理需要使用的值。
            stamp_text = ( # 设置 stamp_text，保存后续处理需要使用的值。
                str(stamp.date()) # 调用这行代码对应的处理能力，推进当前业务流程。
                if stamp is not None and not pd.isna(stamp)  # 判断 stamp is not None and not pd.isna(stamp)，决定是否进入这个处理分支。
                else ""  # 处理上一个条件不成立时的备用逻辑。
            )
            return float(valid.loc[latest_index]), float(valid.loc[prev_index]), stamp_text  # 返回当前函数的处理结果或页面要渲染的结构。

        cn_pair = latest_pair(cn10_series) # 设置 cn_pair，保存后续处理需要使用的值。
        us_pair = latest_pair(us10_series) # 设置 us_pair，保存后续处理需要使用的值。
        spread_pair = latest_pair(spread_series) # 设置 spread_pair，保存后续处理需要使用的值。
        if not cn_pair or not us_pair or not spread_pair:  # 判断 not cn_pair or not us_pair or not spread_pair，决定是否进入这个处理分支。
            return []  # 返回当前函数的处理结果或页面要渲染的结构。

        cn10, prev_cn10, cn_stamp = cn_pair # 执行当前语句，完成该位置对应的数据处理或流程控制。
        us10, prev_us10, us_stamp = us_pair # 执行当前语句，完成该位置对应的数据处理或流程控制。
        spread, prev_spread, spread_stamp = spread_pair # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return [  # 返回当前函数的处理结果或页面要渲染的结构。
            {
                "name": "中国10Y", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "value": f"{cn10:.2f}%", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "change": f"较前日{_signed((cn10 - prev_cn10) * 100, 1, 'bp')}", # 调用这行代码对应的处理能力，推进当前业务流程。
                "status": _status(cn10 - prev_cn10), # 调用这行代码对应的处理能力，推进当前业务流程。
                "updated_at": cn_stamp, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
            {
                "name": "美国10Y", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "value": f"{us10:.2f}%", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "change": f"较前日{_signed((us10 - prev_us10) * 100, 1, 'bp')}", # 调用这行代码对应的处理能力，推进当前业务流程。
                "status": _status(us10 - prev_us10), # 调用这行代码对应的处理能力，推进当前业务流程。
                "updated_at": us_stamp, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
            {
                "name": "中美10Y利差", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "value": f"{spread:.2f}%", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "change": f"较前日{_signed((spread - prev_spread) * 100, 1, 'bp')}", # 调用这行代码对应的处理能力，推进当前业务流程。
                "status": _status(spread - prev_spread), # 调用这行代码对应的处理能力，推进当前业务流程。
                "updated_at": spread_stamp, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
        ]
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("fetch rates failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。


async def _fetch_fx() -> list[dict[str, Any]]:  # 定义 _fetch_fx 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        df = await _ak_call(ak.currency_boc_safe, "currency_boc_safe") # 设置 df，保存后续处理需要使用的值。
        if df is None or len(df) < 2:  # 判断 df is None or len(df) < 2，决定是否进入这个处理分支。
            return []  # 返回当前函数的处理结果或页面要渲染的结构。
        columns = list(df.columns) # 设置 columns，保存后续处理需要使用的值。
        date_col = _pick_column(columns, "日期") # 设置 date_col，保存后续处理需要使用的值。
        usd_col = _pick_column(columns, "美元") # 设置 usd_col，保存后续处理需要使用的值。
        latest = df.iloc[-1] # 设置 latest，保存后续处理需要使用的值。
        previous = df.iloc[-2] # 设置 previous，保存后续处理需要使用的值。
        usd = _safe_float(latest.get(usd_col)) / 100 # 设置 usd，保存后续处理需要使用的值。
        prev_usd = _safe_float(previous.get(usd_col)) / 100 # 设置 prev_usd，保存后续处理需要使用的值。
        if prev_usd <= 0:  # 判断 prev_usd <= 0，决定是否进入这个处理分支。
            return []  # 返回当前函数的处理结果或页面要渲染的结构。
        delta = usd - prev_usd # 设置 delta，保存后续处理需要使用的值。
        pct = (usd / prev_usd - 1.0) * 100 # 设置 pct，保存后续处理需要使用的值。
        return [  # 返回当前函数的处理结果或页面要渲染的结构。
            {
                "name": "美元/人民币中间价", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "value": f"{usd:.4f}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "change": f"较前日{_signed(delta, 4)} ({_signed(pct, 2, '%')})", # 调用这行代码对应的处理能力，推进当前业务流程。
                "status": _status(delta), # 调用这行代码对应的处理能力，推进当前业务流程。
                "updated_at": str(latest.get(date_col) or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        ]
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("fetch fx failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。


def _previous_weekday(date_text: str) -> str:  # 定义 _previous_weekday 函数，把这段可复用处理逻辑集中封装。
    current = datetime.strptime(date_text, "%Y-%m-%d") # 设置 current，保存后续处理需要使用的值。
    while True:  # 在条件成立期间持续执行循环处理。
        current -= timedelta(days=1) # 调用这行代码对应的处理能力，推进当前业务流程。
        if current.weekday() < 5:  # 判断 current.weekday() < 5，决定是否进入这个处理分支。
            return current.strftime("%Y-%m-%d")  # 返回当前函数的处理结果或页面要渲染的结构。


def _latest_closed_us_trade_date(now_bj: datetime) -> str:  # 定义 _latest_closed_us_trade_date 函数，把这段可复用处理逻辑集中封装。
    now_ny = now_bj.astimezone(NEW_YORK_TZ) # 设置 now_ny，保存后续处理需要使用的值。
    today_ny = now_ny.strftime("%Y-%m-%d") # 设置 today_ny，保存后续处理需要使用的值。
    if now_ny.weekday() >= 5:  # 判断 now_ny.weekday() >= 5，决定是否进入这个处理分支。
        return _previous_weekday(today_ny)  # 返回当前函数的处理结果或页面要渲染的结构。
    if now_ny.time() >= dt_time(hour=16, minute=0):  # 判断 now_ny.time() >= dt_time(hour=16, minute=0)，决定是否进入这个处理分支。
        return today_ny  # 返回当前函数的处理结果或页面要渲染的结构。
    return _previous_weekday(today_ny)  # 返回当前函数的处理结果或页面要渲染的结构。


def _latest_closed_a_share_trade_date(now_bj: datetime) -> str:  # 定义 _latest_closed_a_share_trade_date 函数，把这段可复用处理逻辑集中封装。
    today = now_bj.strftime("%Y-%m-%d") # 设置 today，保存后续处理需要使用的值。
    if is_trade_day(today) and now_bj.time() >= A_SHARE_CLOSE_CUTOFF:  # 判断 is_trade_day(today) and now_bj.time() >= A_SHARE_CLOSE_CUTOFF，决定是否进入这个处理分支。
        return today  # 返回当前函数的处理结果或页面要渲染的结构。
    requested, actual = resolve_date(today) # 调用这行代码对应的处理能力，推进当前业务流程。
    if actual == requested and is_trade_day(today):  # 判断 actual == requested and is_trade_day(today)，决定是否进入这个处理分支。
        return get_prev_trade_day(today)  # 返回当前函数的处理结果或页面要渲染的结构。
    return actual  # 返回当前函数的处理结果或页面要渲染的结构。


def _explicit_trade_date(requested_date: str | None) -> str | None:  # 定义 _explicit_trade_date 函数，把这段可复用处理逻辑集中封装。
    raw = str(requested_date or "").strip() # 设置 raw，保存后续处理需要使用的值。
    if not raw or raw == "today":  # 判断 not raw or raw == "today"，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    _, actual = resolve_date(raw) # 调用这行代码对应的处理能力，推进当前业务流程。
    return actual  # 返回当前函数的处理结果或页面要渲染的结构。


def _load_snapshot(trade_date: str) -> tuple[ExternalWindSnapshot | None, dict[str, Any] | None]:  # 定义 _load_snapshot 函数，把这段可复用处理逻辑集中封装。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        row = session.get(ExternalWindSnapshot, trade_date) # 设置 row，保存后续处理需要使用的值。
    if row is None:  # 判断 row is None，决定是否进入这个处理分支。
        return None, None  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = json.loads(row.payload) if row.payload else {} # 设置 payload，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        payload = {} # 设置 payload，保存后续处理需要使用的值。
    return row, payload if isinstance(payload, dict) else {}  # 返回当前函数的处理结果或页面要渲染的结构。


def _load_latest_snapshot() -> tuple[ExternalWindSnapshot | None, dict[str, Any] | None]:  # 定义 _load_latest_snapshot 函数，把这段可复用处理逻辑集中封装。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        row = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(ExternalWindSnapshot)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .order_by(ExternalWindSnapshot.trade_date.desc()) # 调用这行代码对应的处理能力，推进当前业务流程。
            .limit(1) # 调用这行代码对应的处理能力，推进当前业务流程。
        ).first() # 调用这行代码对应的处理能力，推进当前业务流程。
    if row is None:  # 判断 row is None，决定是否进入这个处理分支。
        return None, None  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = json.loads(row.payload) if row.payload else {} # 设置 payload，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        payload = {} # 设置 payload，保存后续处理需要使用的值。
    return row, payload if isinstance(payload, dict) else {}  # 返回当前函数的处理结果或页面要渲染的结构。


def _save_snapshot(trade_date: str, payload: dict[str, Any], finalized: bool) -> None:  # 定义 _save_snapshot 函数，把这段可复用处理逻辑集中封装。
    repaired = _repair(payload) # 设置 repaired，保存后续处理需要使用的值。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        row = session.get(ExternalWindSnapshot, trade_date) # 设置 row，保存后续处理需要使用的值。
        if row is None:  # 判断 row is None，决定是否进入这个处理分支。
            row = ExternalWindSnapshot(trade_date=trade_date) # 设置 row，保存后续处理需要使用的值。
        row.as_of = str(repaired.get("as_of") or _now_bj().strftime(TIME_FMT)) # 调用这行代码对应的处理能力，推进当前业务流程。
        row.payload = json.dumps(repaired, ensure_ascii=False) # 调用这行代码对应的处理能力，推进当前业务流程。
        row.finalized = bool(finalized) # 调用这行代码对应的处理能力，推进当前业务流程。
        row.updated_at = _now_bj().strftime(TIME_FMT) # 调用这行代码对应的处理能力，推进当前业务流程。
        session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。
        session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。


def _pick_signal(rows: list[dict[str, Any]], keyword: str) -> dict[str, Any] | None:  # 定义 _pick_signal 函数，把这段可复用处理逻辑集中封装。
    for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if keyword in str(row.get("name") or ""):  # 判断 keyword in str(row.get("name") or "")，决定是否进入这个处理分支。
            return row  # 返回当前函数的处理结果或页面要渲染的结构。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


def _hint_for_mapping(label: str) -> str:  # 定义 _hint_for_mapping 函数，把这段可复用处理逻辑集中封装。
    lowered = str(label or "").lower() # 设置 lowered，保存后续处理需要使用的值。
    for keyword, hint in A_SHARE_HINTS:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if keyword in lowered:  # 判断 keyword in lowered，决定是否进入这个处理分支。
            return hint  # 返回当前函数的处理结果或页面要渲染的结构。
    return f"{label} 对应的A股映射链条"  # 返回当前函数的处理结果或页面要渲染的结构。


def _format_rank(rows: list[dict[str, Any]], *, label_key: str, fallback: str) -> list[str]:  # 定义 _format_rank 函数，把这段可复用处理逻辑集中封装。
    if not rows:  # 判断 not rows，决定是否进入这个处理分支。
        return [fallback]  # 返回当前函数的处理结果或页面要渲染的结构。
    result: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item in rows[:3]:  # 遍历数据集合，逐项执行同一套处理逻辑。
        name = str(item.get(label_key) or "").strip() or "未命名" # 设置 name，保存后续处理需要使用的值。
        change = _safe_float(item.get("change_pct"), 0.0) # 设置 change，保存后续处理需要使用的值。
        result.append(f"- `{name}` {change:+.2f}%") # 调用这行代码对应的处理能力，推进当前业务流程。
    return result  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_source_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:  # 定义 _build_source_rows 函数，把这段可复用处理逻辑集中封装。
    rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if payload.get("market_board_source"):  # 判断 payload.get("market_board_source")，决定是否进入这个处理分支。
        rows.extend( # 调用这行代码对应的处理能力，推进当前业务流程。
            [
                {
                    "title": "TradingView 美股板块快照", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "url": TRADINGVIEW_SECTOR_URL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "source": "TradingView", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "published_at": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                },
                {
                    "title": "TradingView 美股行业快照", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "url": TRADINGVIEW_INDUSTRY_URL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "source": "TradingView", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "published_at": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                },
            ]
        )
    return rows  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_close_report(trade_date: str, us_trade_date: str, payload: dict[str, Any]) -> str:  # 定义 _build_close_report 函数，把这段可复用处理逻辑集中封装。
    us_indices = _rows(payload.get("us_indices")) # 设置 us_indices，保存后续处理需要使用的值。
    rates = _rows(payload.get("rates")) # 设置 rates，保存后续处理需要使用的值。
    fx_rows = _rows(payload.get("fx")) # 设置 fx_rows，保存后续处理需要使用的值。
    sector_winners = _rows(payload.get("us_sector_winners")) # 设置 sector_winners，保存后续处理需要使用的值。
    sector_losers = _rows(payload.get("us_sector_losers")) # 设置 sector_losers，保存后续处理需要使用的值。
    industry_winners = _rows(payload.get("us_industry_winners")) # 设置 industry_winners，保存后续处理需要使用的值。
    industry_losers = _rows(payload.get("us_industry_losers")) # 设置 industry_losers，保存后续处理需要使用的值。

    sp500 = _pick_signal(us_indices, "标普") # 设置 sp500，保存后续处理需要使用的值。
    nasdaq = _pick_signal(us_indices, "纳斯") # 设置 nasdaq，保存后续处理需要使用的值。
    dow = _pick_signal(us_indices, "道琼") # 设置 dow，保存后续处理需要使用的值。
    us10y = _pick_signal(rates, "美国10Y") # 设置 us10y，保存后续处理需要使用的值。
    cnus_spread = _pick_signal(rates, "中美10Y利差") # 设置 cnus_spread，保存后续处理需要使用的值。
    fx_main = fx_rows[0] if fx_rows else None # 设置 fx_main，保存后续处理需要使用的值。

    strongest_sector = sector_winners[0] if sector_winners else None # 设置 strongest_sector，保存后续处理需要使用的值。
    weakest_sector = sector_losers[0] if sector_losers else None # 设置 weakest_sector，保存后续处理需要使用的值。
    strongest_industry = industry_winners[0] if industry_winners else None # 设置 strongest_industry，保存后续处理需要使用的值。
    weakest_industry = industry_losers[0] if industry_losers else None # 设置 weakest_industry，保存后续处理需要使用的值。

    overview_bits = [ # 设置 overview_bits，保存后续处理需要使用的值。
        f"{row.get('name')} {row.get('change')}" # 调用这行代码对应的处理能力，推进当前业务流程。
        for row in (sp500, nasdaq, dow)  # 遍历数据集合，逐项执行同一套处理逻辑。
        if row  # 判断 row，决定是否进入这个处理分支。
    ]
    rate_bits = [ # 设置 rate_bits，保存后续处理需要使用的值。
        f"{row.get('name')} {row.get('value')}（{row.get('change')}）" # 调用这行代码对应的处理能力，推进当前业务流程。
        for row in (us10y, cnus_spread, fx_main)  # 遍历数据集合，逐项执行同一套处理逻辑。
        if row  # 判断 row，决定是否进入这个处理分支。
    ]

    positive_labels = [ # 设置 positive_labels，保存后续处理需要使用的值。
        str((strongest_sector or {}).get("sector") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
        str((strongest_industry or {}).get("industry") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
    ]
    negative_labels = [ # 设置 negative_labels，保存后续处理需要使用的值。
        str((weakest_sector or {}).get("sector") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
        str((weakest_industry or {}).get("industry") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
    ]

    lines = [ # 设置 lines，保存后续处理需要使用的值。
        f"# 隔夜美股至A股映射报告（{trade_date}开盘）", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## 昨夜美股大总结", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        f"- A股交易日：`{trade_date}`；对应美股收盘：`{us_trade_date}`。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        f"- 三大指数：{'；'.join(overview_bits) if overview_bits else '暂未抓到完整指数快照。'}", # 调用这行代码对应的处理能力，推进当前业务流程。
        f"- 利率与汇率：{'；'.join(rate_bits) if rate_bits else '暂未抓到完整利率/汇率快照。'}", # 调用这行代码对应的处理能力，推进当前业务流程。
        (
            f"- 风格最强：`{strongest_sector.get('sector')}` {strongest_sector.get('change_pct', 0):+.2f}%" # 调用这行代码对应的处理能力，推进当前业务流程。
            if strongest_sector  # 判断 strongest_sector，决定是否进入这个处理分支。
            else "- 风格最强：暂无完整板块排名。"  # 处理上一个条件不成立时的备用逻辑。
        ),
        (
            f"- 风格最弱：`{weakest_sector.get('sector')}` {weakest_sector.get('change_pct', 0):+.2f}%" # 调用这行代码对应的处理能力，推进当前业务流程。
            if weakest_sector  # 判断 weakest_sector，决定是否进入这个处理分支。
            else "- 风格最弱：暂无完整板块排名。"  # 处理上一个条件不成立时的备用逻辑。
        ),
        (
            f"- 细分最强：`{strongest_industry.get('industry')}` {strongest_industry.get('change_pct', 0):+.2f}%" # 调用这行代码对应的处理能力，推进当前业务流程。
            if strongest_industry  # 判断 strongest_industry，决定是否进入这个处理分支。
            else "- 细分最强：暂无完整行业排名。"  # 处理上一个条件不成立时的备用逻辑。
        ),
        (
            f"- 细分最弱：`{weakest_industry.get('industry')}` {weakest_industry.get('change_pct', 0):+.2f}%" # 调用这行代码对应的处理能力，推进当前业务流程。
            if weakest_industry  # 判断 weakest_industry，决定是否进入这个处理分支。
            else "- 细分最弱：暂无完整行业排名。"  # 处理上一个条件不成立时的备用逻辑。
        ),
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## 涨幅最好板块", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        *_format_rank(sector_winners, label_key="sector", fallback="- 暂无完整板块上涨快照。"),
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## 跌幅最狠板块", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        *_format_rank(sector_losers, label_key="sector", fallback="- 暂无完整板块下跌快照。"),
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## 涨幅最好行业", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        *_format_rank(industry_winners, label_key="industry", fallback="- 暂无完整行业上涨快照。"),
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## 跌幅最狠行业", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        *_format_rank(industry_losers, label_key="industry", fallback="- 暂无完整行业下跌快照。"),
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## A股正向映射", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        *(
            [
                f"- `{label}` 隔夜表现更强，盘前优先看 `{_hint_for_mapping(label)}` 的竞价强度和开盘承接。" # 调用这行代码对应的处理能力，推进当前业务流程。
                for label in positive_labels  # 遍历数据集合，逐项执行同一套处理逻辑。
                if label  # 判断 label，决定是否进入这个处理分支。
            ]
            or ["- 暂无足够强势方向，盘前以观察竞价强化为主。"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## A股负向映射", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        *(
            [
                f"- `{label}` 隔夜偏弱，需防止 `{_hint_for_mapping(label)}` 出现高开低走或冲高回落。" # 调用这行代码对应的处理能力，推进当前业务流程。
                for label in negative_labels  # 遍历数据集合，逐项执行同一套处理逻辑。
                if label  # 判断 label，决定是否进入这个处理分支。
            ]
            or ["- 暂无明确外围压制主线，重点看A股自身情绪承接。"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## 盘前确认点", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        (
            f"- 优先看 `{strongest_sector.get('sector')}` 对应链条是否出现放量高开和板块扩散。" # 调用这行代码对应的处理能力，推进当前业务流程。
            if strongest_sector  # 判断 strongest_sector，决定是否进入这个处理分支。
            else "- 优先看最强方向是否出现高开扩散。"  # 处理上一个条件不成立时的备用逻辑。
        ),
        (
            f"- 若 `{weakest_sector.get('sector')}` 对应分支继续低开走弱，说明外围压制仍在传导。" # 调用这行代码对应的处理能力，推进当前业务流程。
            if weakest_sector  # 判断 weakest_sector，决定是否进入这个处理分支。
            else "- 同时观察外围最弱方向是否继续拖累相关分支。"  # 处理上一个条件不成立时的备用逻辑。
        ),
        "- 开盘后先看核心标的承接、板块扩散和量能，再决定外围映射是否成立。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ]
    return "\n".join(lines).strip()  # 返回当前函数的处理结果或页面要渲染的结构。


async def _build_payload(trade_date: str, us_trade_date: str) -> dict[str, Any]:  # 定义 _build_payload 函数，把这段可复用处理逻辑集中封装。
    market_board = await asyncio.to_thread(_fetch_market_board_snapshot) # 设置 market_board，保存后续处理需要使用的值。
    payload: dict[str, Any] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "as_of": _now_bj().strftime(TIME_FMT), # 调用这行代码对应的处理能力，推进当前业务流程。
        "market_board_source": str(market_board.get("market_board_source") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_indices": await _fetch_us_indices(), # 等待异步调用完成，再继续处理返回数据。
        "rates": await _fetch_rates(), # 等待异步调用完成，再继续处理返回数据。
        "fx": await _fetch_fx(), # 等待异步调用完成，再继续处理返回数据。
        "us_sector_winners": _rows(market_board.get("us_sector_winners")), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_sector_losers": _rows(market_board.get("us_sector_losers")), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_industry_winners": _rows(market_board.get("us_industry_winners")), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_industry_losers": _rows(market_board.get("us_industry_losers")), # 调用这行代码对应的处理能力，推进当前业务流程。
    }
    payload = _repair(payload) # 设置 payload，保存后续处理需要使用的值。
    payload["us_close_report"] = _build_close_report(trade_date, us_trade_date, payload) # 调用这行代码对应的处理能力，推进当前业务流程。
    payload["us_close_report_generated_at"] = _now_bj().strftime(TIME_FMT) # 调用这行代码对应的处理能力，推进当前业务流程。
    payload["us_close_report_us_trade_date"] = us_trade_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload["us_close_report_sources"] = _build_source_rows(payload) # 调用这行代码对应的处理能力，推进当前业务流程。
    payload["final_sync_at"] = str(payload.get("as_of") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
    return payload  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_payload(trade_date: str, payload: dict[str, Any], *, finalized: bool) -> dict[str, Any]:  # 定义 _normalize_payload 函数，把这段可复用处理逻辑集中封装。
    normalized = dict(_repair(payload or {})) # 设置 normalized，保存后续处理需要使用的值。
    for key in (  # 遍历数据集合，逐项执行同一套处理逻辑。
        "us_indices", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "rates", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "fx", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_winners", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_losers", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_winners", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_losers", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        normalized[key] = _rows(normalized.get(key)) # 调用这行代码对应的处理能力，推进当前业务流程。

    us_trade_date = str(normalized.get("us_close_report_us_trade_date") or "").strip() # 设置 us_trade_date，保存后续处理需要使用的值。
    if not us_trade_date:  # 判断 not us_trade_date，决定是否进入这个处理分支。
        us_trade_date = _previous_weekday(trade_date) # 设置 us_trade_date，保存后续处理需要使用的值。
        normalized["us_close_report_us_trade_date"] = us_trade_date # 执行当前语句，完成该位置对应的数据处理或流程控制。

    report = str(normalized.get("us_close_report") or "").strip() # 设置 report，保存后续处理需要使用的值。
    if not report:  # 判断 not report，决定是否进入这个处理分支。
        normalized["us_close_report"] = _build_close_report(trade_date, us_trade_date, normalized) # 调用这行代码对应的处理能力，推进当前业务流程。
        normalized["us_close_report_generated_at"] = _now_bj().strftime(TIME_FMT) # 调用这行代码对应的处理能力，推进当前业务流程。

    if not normalized.get("us_close_report_sources"):  # 判断 not normalized.get("us_close_report_sources")，决定是否进入这个处理分支。
        normalized["us_close_report_sources"] = _build_source_rows(normalized) # 调用这行代码对应的处理能力，推进当前业务流程。
    if not normalized.get("final_sync_at"):  # 判断 not normalized.get("final_sync_at")，决定是否进入这个处理分支。
        normalized["final_sync_at"] = str(normalized.get("as_of") or "") # 调用这行代码对应的处理能力，推进当前业务流程。

    _save_snapshot(trade_date, normalized, finalized) # 调用这行代码对应的处理能力，推进当前业务流程。
    return normalized  # 返回当前函数的处理结果或页面要渲染的结构。


def _to_response(trade_date: str, payload: dict[str, Any], *, finalized: bool) -> dict[str, Any]:  # 定义 _to_response 函数，把这段可复用处理逻辑集中封装。
    normalized = _normalize_payload(trade_date, payload, finalized=finalized) # 设置 normalized，保存后续处理需要使用的值。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "as_of": str(normalized.get("as_of") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "trade_date": trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "finalized": finalized, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "final_sync_at": str(normalized.get("final_sync_at") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_close_report": str(normalized.get("us_close_report") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_close_report_generated_at": str(normalized.get("us_close_report_generated_at") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_close_report_us_trade_date": str(normalized.get("us_close_report_us_trade_date") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_close_report_sources": list(normalized.get("us_close_report_sources") or []), # 调用这行代码对应的处理能力，推进当前业务流程。
        "market_board_source": str(normalized.get("market_board_source") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_indices": _rows(normalized.get("us_indices")), # 调用这行代码对应的处理能力，推进当前业务流程。
        "rates": _rows(normalized.get("rates")), # 调用这行代码对应的处理能力，推进当前业务流程。
        "fx": _rows(normalized.get("fx")), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_sector_winners": _rows(normalized.get("us_sector_winners")), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_sector_losers": _rows(normalized.get("us_sector_losers")), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_industry_winners": _rows(normalized.get("us_industry_winners")), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_industry_losers": _rows(normalized.get("us_industry_losers")), # 调用这行代码对应的处理能力，推进当前业务流程。
    }


def _latest_expected_trade_date(now_bj: datetime) -> str:  # 定义 _latest_expected_trade_date 函数，把这段可复用处理逻辑集中封装。
    us_trade_date = _latest_closed_us_trade_date(now_bj) # 设置 us_trade_date，保存后续处理需要使用的值。
    return get_next_trade_day(us_trade_date)  # 返回当前函数的处理结果或页面要渲染的结构。


async def _ensure_latest_snapshot(now_bj: datetime) -> str | None:  # 定义 _ensure_latest_snapshot 函数，把这段可复用处理逻辑集中封装。
    trade_date = _latest_expected_trade_date(now_bj) # 设置 trade_date，保存后续处理需要使用的值。
    us_trade_date = _latest_closed_us_trade_date(now_bj) # 设置 us_trade_date，保存后续处理需要使用的值。

    row, payload = _load_snapshot(trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    if row is not None and payload is not None:  # 判断 row is not None and payload is not None，决定是否进入这个处理分支。
        stored_us_trade_date = str(payload.get("us_close_report_us_trade_date") or "") # 设置 stored_us_trade_date，保存后续处理需要使用的值。
        if stored_us_trade_date == us_trade_date and bool(row.finalized):  # 判断 stored_us_trade_date == us_trade_date and bool(row.finalized)，决定是否进入这个处理分支。
            return trade_date  # 返回当前函数的处理结果或页面要渲染的结构。

    async with _archive_lock: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        row, payload = _load_snapshot(trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        if row is not None and payload is not None:  # 判断 row is not None and payload is not None，决定是否进入这个处理分支。
            stored_us_trade_date = str(payload.get("us_close_report_us_trade_date") or "") # 设置 stored_us_trade_date，保存后续处理需要使用的值。
            if stored_us_trade_date == us_trade_date and bool(row.finalized):  # 判断 stored_us_trade_date == us_trade_date and bool(row.finalized)，决定是否进入这个处理分支。
                return trade_date  # 返回当前函数的处理结果或页面要渲染的结构。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            payload = await _build_payload(trade_date, us_trade_date) # 设置 payload，保存后续处理需要使用的值。
            await asyncio.to_thread(_save_snapshot, trade_date, payload, True)  # 等待异步任务完成，再继续执行后面的逻辑。
            return trade_date  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("build external archive failed trade_date=%s error=%s", trade_date, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。


async def get_external_wind(*, requested_date: str | None = None) -> dict[str, Any]:  # 定义 get_external_wind 函数，把这段可复用处理逻辑集中封装。
    explicit_trade_date = _explicit_trade_date(requested_date) # 设置 explicit_trade_date，保存后续处理需要使用的值。
    now_bj = _now_bj() # 设置 now_bj，保存后续处理需要使用的值。

    if explicit_trade_date:  # 判断 explicit_trade_date，决定是否进入这个处理分支。
        row, payload = _load_snapshot(explicit_trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        if payload is not None:  # 判断 payload is not None，决定是否进入这个处理分支。
            return _to_response(explicit_trade_date, payload, finalized=bool(row.finalized) if row else False)  # 返回当前函数的处理结果或页面要渲染的结构。

        if explicit_trade_date == _latest_expected_trade_date(now_bj):  # 判断 explicit_trade_date == _latest_expected_trade_date(now_bj)，决定是否进入这个处理分支。
            latest_trade_date = await _ensure_latest_snapshot(now_bj) # 设置 latest_trade_date，保存后续处理需要使用的值。
            if latest_trade_date == explicit_trade_date:  # 判断 latest_trade_date == explicit_trade_date，决定是否进入这个处理分支。
                row, payload = _load_snapshot(explicit_trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
                if payload is not None:  # 判断 payload is not None，决定是否进入这个处理分支。
                    return _to_response(explicit_trade_date, payload, finalized=bool(row.finalized) if row else True)  # 返回当前函数的处理结果或页面要渲染的结构。

        return _blank_payload(explicit_trade_date)  # 返回当前函数的处理结果或页面要渲染的结构。

    latest_trade_date = await _ensure_latest_snapshot(now_bj) # 设置 latest_trade_date，保存后续处理需要使用的值。
    if latest_trade_date:  # 判断 latest_trade_date，决定是否进入这个处理分支。
        row, payload = _load_snapshot(latest_trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        if payload is not None:  # 判断 payload is not None，决定是否进入这个处理分支。
            return _to_response(latest_trade_date, payload, finalized=bool(row.finalized) if row else True)  # 返回当前函数的处理结果或页面要渲染的结构。

    row, payload = _load_latest_snapshot() # 调用这行代码对应的处理能力，推进当前业务流程。
    if row is not None and payload is not None:  # 判断 row is not None and payload is not None，决定是否进入这个处理分支。
        return _to_response(row.trade_date, payload, finalized=bool(row.finalized))  # 返回当前函数的处理结果或页面要渲染的结构。

    return _blank_payload(_latest_closed_a_share_trade_date(now_bj))  # 返回当前函数的处理结果或页面要渲染的结构。
