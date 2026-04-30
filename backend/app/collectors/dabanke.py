"""
文件说明：大板客页面增强信息采集器。
作用：负责从外部数据源抓取或解析原始数据，供同步流程写入数据库。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import random  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。
from dataclasses import dataclass  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime  # 导入依赖模块或业务对象，供后续代码使用。
from io import StringIO  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Any  # 导入依赖模块或业务对象，供后续代码使用。

import httpx  # 导入依赖模块或业务对象，供后续代码使用。
import pandas as pd  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, select  # 导入依赖模块或业务对象，供后续代码使用。

from app.config import BASE_DIR, DABANKE_COOKIE_HEADER  # 导入依赖模块或业务对象，供后续代码使用。
from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import DailyFried, DailyLimitUp  # 导入依赖模块或业务对象，供后续代码使用。
from app.services.chart_snapshot_store import upsert_chart_snapshot_record  # 导入依赖模块或业务对象，供后续代码使用。
from app.utils.date_utils import get_last_sync_date, get_prev_trade_day, is_trade_day  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("collector.dabanke") # 设置 logger，保存后续处理需要使用的值。

DABANKE_BASE = "https://dabanke.com" # 设置 DABANKE_BASE，保存后续处理需要使用的值。
INDEX_URL_PATTERN = DABANKE_BASE + "/index-{date_nodash}.html" # 设置 INDEX_URL_PATTERN，保存后续处理需要使用的值。
STOCK_URL_PATTERN = DABANKE_BASE + "/gupiao-{code}.html" # 设置 STOCK_URL_PATTERN，保存后续处理需要使用的值。
HANGQING_URL_PATTERN = DABANKE_BASE + "/hangqing-{code}.html" # 设置 HANGQING_URL_PATTERN，保存后续处理需要使用的值。

REQUEST_HEADERS = { # 设置 REQUEST_HEADERS，保存后续处理需要使用的值。
    "User-Agent": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "AppleWebKit/537.36 (KHTML, like Gecko) " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Chrome/121.0.0.0 Safari/537.36" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
if DABANKE_COOKIE_HEADER:  # 判断 DABANKE_COOKIE_HEADER，决定是否进入这个处理分支。
    REQUEST_HEADERS["Cookie"] = DABANKE_COOKIE_HEADER # 执行当前语句，完成该位置对应的数据处理或流程控制。

IMAGE_HEADERS = { # 设置 IMAGE_HEADERS，保存后续处理需要使用的值。
    "User-Agent": REQUEST_HEADERS["User-Agent"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "Referer": DABANKE_BASE + "/", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}

CHART_SNAPSHOT_DIR = BASE_DIR / "data" / "charts" # 设置 CHART_SNAPSHOT_DIR，保存后续处理需要使用的值。
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$") # 设置 DATE_PATTERN，保存后续处理需要使用的值。
CODE_PATTERN = re.compile(r"^\d{6}$") # 设置 CODE_PATTERN，保存后续处理需要使用的值。
STOCK_LINK_PATTERN = re.compile(r"/gupiao-(\d{6})\.html", re.IGNORECASE) # 设置 STOCK_LINK_PATTERN，保存后续处理需要使用的值。
IMAGE_LINK_PATTERN = re.compile(r'https?://[^"\'\s>]*GetPic\.aspx[^"\'\s>]*', re.IGNORECASE) # 设置 IMAGE_LINK_PATTERN，保存后续处理需要使用的值。
SECTOR_PATTERN = re.compile(r"股票TS码:[^<]*?板块:\s*([^<]+)\s*<a", re.IGNORECASE) # 设置 SECTOR_PATTERN，保存后续处理需要使用的值。

MAX_RETRY = 3 # 设置 MAX_RETRY，保存后续处理需要使用的值。


@dataclass(slots=True) # 给下面的函数或类添加框架约定的额外能力。
class DabankeStockInfo:  # 定义 DabankeStockInfo 类，用来描述数据模型、配置或业务对象。
    code: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_url: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector_tags: list[str] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    event: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reason: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    first_time: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    chart_urls: dict[str, str] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    chart_trade_date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。


def _clean_text(value: Any) -> str:  # 定义 _clean_text 函数，把这段可复用处理逻辑集中封装。
    text = str(value or "") # 设置 text，保存后续处理需要使用的值。
    text = text.replace("\xa0", " ").replace("&nbsp;", " ") # 设置 text，保存后续处理需要使用的值。
    return " ".join(text.split())  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_code(raw_code: str) -> str:  # 定义 _normalize_code 函数，把这段可复用处理逻辑集中封装。
    digits = re.sub(r"\D", "", str(raw_code or "")) # 设置 digits，保存后续处理需要使用的值。
    if len(digits) >= 6:  # 判断 len(digits) >= 6，决定是否进入这个处理分支。
        return digits[-6:]  # 返回当前函数的处理结果或页面要渲染的结构。
    return digits  # 返回当前函数的处理结果或页面要渲染的结构。


def _market_prefix(code: str) -> str:  # 定义 _market_prefix 函数，把这段可复用处理逻辑集中封装。
    if code.startswith(("8", "4", "92")):  # 判断 code.startswith(("8", "4", "92"))，决定是否进入这个处理分支。
        return "bj"  # 返回当前函数的处理结果或页面要渲染的结构。
    if code.startswith(("6", "9")):  # 判断 code.startswith(("6", "9"))，决定是否进入这个处理分支。
        return "sh"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "sz"  # 返回当前函数的处理结果或页面要渲染的结构。


def _snapshot_path(date: str, code: str, chart_type: str) -> Path:  # 定义 _snapshot_path 函数，把这段可复用处理逻辑集中封装。
    return CHART_SNAPSHOT_DIR / date / f"{_market_prefix(code)}{code}_{chart_type}.gif"  # 返回当前函数的处理结果或页面要渲染的结构。


def _meta_path(path: Path) -> Path:  # 定义 _meta_path 函数，把这段可复用处理逻辑集中封装。
    return path.with_suffix(path.suffix + ".meta.json")  # 返回当前函数的处理结果或页面要渲染的结构。


def _write_meta(path: Path, trade_date: str, source: str) -> None:  # 定义 _write_meta 函数，把这段可复用处理逻辑集中封装。
    payload = { # 设置 payload，保存后续处理需要使用的值。
        "tradeDate": trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "source": source, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "savedAt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), # 调用这行代码对应的处理能力，推进当前业务流程。
    }
    _meta_path(path).write_text( # 调用这行代码对应的处理能力，推进当前业务流程。
        json.dumps(payload, ensure_ascii=False), # 调用这行代码对应的处理能力，推进当前业务流程。
        encoding="utf-8", # 设置 encoding，保存后续处理需要使用的值。
    )


def _read_meta(path: Path) -> dict | None:  # 定义 _read_meta 函数，把这段可复用处理逻辑集中封装。
    meta = _meta_path(path) # 设置 meta，保存后续处理需要使用的值。
    if not meta.exists():  # 判断 not meta.exists()，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return json.loads(meta.read_text(encoding="utf-8"))  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。


def _latest_fetchable_trade_date() -> str:  # 定义 _latest_fetchable_trade_date 函数，把这段可复用处理逻辑集中封装。
    today = datetime.now().strftime("%Y-%m-%d") # 设置 today，保存后续处理需要使用的值。
    if is_trade_day(today):  # 判断 is_trade_day(today)，决定是否进入这个处理分支。
        return today  # 返回当前函数的处理结果或页面要渲染的结构。
    prev_trade_day = get_prev_trade_day(today) # 设置 prev_trade_day，保存后续处理需要使用的值。
    if prev_trade_day != today:  # 判断 prev_trade_day != today，决定是否进入这个处理分支。
        return prev_trade_day  # 返回当前函数的处理结果或页面要渲染的结构。
    last_sync_date = get_last_sync_date() # 设置 last_sync_date，保存后续处理需要使用的值。
    if last_sync_date and DATE_PATTERN.match(last_sync_date):  # 判断 last_sync_date and DATE_PATTERN.match(last_sync_date)，决定是否进入这个处理分支。
        return last_sync_date  # 返回当前函数的处理结果或页面要渲染的结构。
    return today  # 返回当前函数的处理结果或页面要渲染的结构。


def _remove_snapshot(path: Path) -> None:  # 定义 _remove_snapshot 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        path.unlink(missing_ok=True) # 调用这行代码对应的处理能力，推进当前业务流程。
        _meta_path(path).unlink(missing_ok=True) # 调用这行代码对应的处理能力，推进当前业务流程。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        pass # 执行当前语句，完成该位置对应的数据处理或流程控制。


def _normalize_time(raw_time: Any) -> str:  # 定义 _normalize_time 函数，把这段可复用处理逻辑集中封装。
    text = _clean_text(raw_time) # 设置 text，保存后续处理需要使用的值。
    if not text:  # 判断 not text，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    if ":" in text:  # 判断 ":" in text，决定是否进入这个处理分支。
        parts = text.split(":") # 设置 parts，保存后续处理需要使用的值。
        return f"{parts[0].zfill(2)}:{parts[1].zfill(2)}"  # 返回当前函数的处理结果或页面要渲染的结构。
    if text.isdigit() and len(text) >= 4:  # 判断 text.isdigit() and len(text) >= 4，决定是否进入这个处理分支。
        text = text.zfill(6) # 设置 text，保存后续处理需要使用的值。
        return f"{text[:2]}:{text[2:4]}"  # 返回当前函数的处理结果或页面要渲染的结构。
    return text  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_sector_tags(html: str) -> list[str]:  # 定义 _extract_sector_tags 函数，把这段可复用处理逻辑集中封装。
    match = SECTOR_PATTERN.search(html) # 设置 match，保存后续处理需要使用的值。
    if not match:  # 判断 not match，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    raw_path = _clean_text(match.group(1)) # 设置 raw_path，保存后续处理需要使用的值。
    if not raw_path:  # 判断 not raw_path，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    parts = re.split(r"[-/→>]+", raw_path) # 设置 parts，保存后续处理需要使用的值。
    dedup: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for part in parts:  # 遍历数据集合，逐项执行同一套处理逻辑。
        cleaned = _clean_text(part) # 设置 cleaned，保存后续处理需要使用的值。
        if cleaned and cleaned not in dedup:  # 判断 cleaned and cleaned not in dedup，决定是否进入这个处理分支。
            dedup.append(cleaned) # 调用这行代码对应的处理能力，推进当前业务流程。
    return dedup[:10]  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_chart_urls(html: str) -> dict[str, str]:  # 定义 _extract_chart_urls 函数，把这段可复用处理逻辑集中封装。
    urls = IMAGE_LINK_PATTERN.findall(html) # 设置 urls，保存后续处理需要使用的值。
    if not urls:  # 判断 not urls，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    chart_urls: dict[str, str] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for url in urls:  # 遍历数据集合，逐项执行同一套处理逻辑。
        lower = url.lower() # 设置 lower，保存后续处理需要使用的值。
        if "klinepic" in lower or "imagetype=kxl" in lower:  # 判断 "klinepic" in lower or "imagetype=kxl" in lower，决定是否进入这个处理分支。
            chart_urls["daily"] = url # 执行当前语句，完成该位置对应的数据处理或流程控制。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if "webquotepic" in lower or "imagetype=r" in lower:  # 判断 "webquotepic" in lower or "imagetype=r" in lower，决定是否进入这个处理分支。
            chart_urls["min"] = url # 执行当前语句，完成该位置对应的数据处理或流程控制。

    # Fallback by appearance order when host rule misses.
    for url in urls:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if "daily" not in chart_urls:  # 判断 "daily" not in chart_urls，决定是否进入这个处理分支。
            chart_urls["daily"] = url # 执行当前语句，完成该位置对应的数据处理或流程控制。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if "min" not in chart_urls:  # 判断 "min" not in chart_urls，决定是否进入这个处理分支。
            chart_urls["min"] = url # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if "daily" in chart_urls and "min" in chart_urls:  # 判断 "daily" in chart_urls and "min" in chart_urls，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。

    return chart_urls  # 返回当前函数的处理结果或页面要渲染的结构。


def _pick_limitup_row(table: pd.DataFrame, date: str) -> pd.Series | None:  # 定义 _pick_limitup_row 函数，把这段可复用处理逻辑集中封装。
    columns = [str(col).strip() for col in table.columns] # 设置 columns，保存后续处理需要使用的值。
    if not {"日期", "事件", "原因"}.issubset(columns):  # 判断 not {"日期", "事件", "原因"}.issubset(columns)，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    data = table.copy() # 设置 data，保存后续处理需要使用的值。
    data["日期"] = pd.to_datetime(data["日期"], errors="coerce").dt.strftime("%Y-%m-%d").fillna( # 调用这行代码对应的处理能力，推进当前业务流程。
        data["日期"].astype(str).str.strip() # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    data["事件"] = data["事件"].astype(str).str.strip() # 调用这行代码对应的处理能力，推进当前业务流程。

    same_day = data[data["日期"] == date] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not same_day.empty:  # 判断 not same_day.empty，决定是否进入这个处理分支。
        same_day_limit = same_day[same_day["事件"].str.contains("涨停", na=False)] # 设置 same_day_limit，保存后续处理需要使用的值。
        if not same_day_limit.empty:  # 判断 not same_day_limit.empty，决定是否进入这个处理分支。
            return same_day_limit.iloc[0]  # 返回当前函数的处理结果或页面要渲染的结构。
        return same_day.iloc[0]  # 返回当前函数的处理结果或页面要渲染的结构。

    any_limit = data[data["事件"].str.contains("涨停", na=False)] # 设置 any_limit，保存后续处理需要使用的值。
    if not any_limit.empty:  # 判断 not any_limit.empty，决定是否进入这个处理分支。
        return any_limit.iloc[0]  # 返回当前函数的处理结果或页面要渲染的结构。

    if data.empty:  # 判断 data.empty，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    return data.iloc[0]  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_reason_table(html: str) -> pd.DataFrame | None:  # 定义 _extract_reason_table 函数，把这段可复用处理逻辑集中封装。
    """Extract stock detail reason table with 日期/事件/原因 columns."""
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        tables = pd.read_html(StringIO(html)) # 设置 tables，保存后续处理需要使用的值。
    except ValueError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.debug(f"[dabanke] read_html failed: {exc}")  # 记录运行日志，用于观察流程状态和排查问题。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    for table in tables:  # 遍历数据集合，逐项执行同一套处理逻辑。
        columns = {str(col).strip() for col in table.columns} # 设置 columns，保存后续处理需要使用的值。
        if {"日期", "事件", "原因"}.issubset(columns):  # 判断 {"日期", "事件", "原因"}.issubset(columns)，决定是否进入这个处理分支。
            return table  # 返回当前函数的处理结果或页面要渲染的结构。

    return None  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_chart_trade_date_from_reason_table(table: pd.DataFrame | None) -> str:  # 定义 _extract_chart_trade_date_from_reason_table 函数，把这段可复用处理逻辑集中封装。
    if table is None or table.empty:  # 判断 table is None or table.empty，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。

    columns = [str(col).strip() for col in table.columns] # 设置 columns，保存后续处理需要使用的值。
    if "日期" not in columns:  # 判断 "日期" not in columns，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    value = str(table.iloc[0].get("日期", "")).strip() # 设置 value，保存后续处理需要使用的值。
    if not value:  # 判断 not value，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return pd.to_datetime(value).strftime("%Y-%m-%d")  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return value  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_reason_data_from_table(  # 定义 _extract_reason_data_from_table 函数，把这段可复用处理逻辑集中封装。
    table: pd.DataFrame | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[str, str, str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Return (event, reason, first_time) for the requested date."""
    if table is None:  # 判断 table is None，决定是否进入这个处理分支。
        return "", "", ""  # 返回当前函数的处理结果或页面要渲染的结构。

    row = _pick_limitup_row(table, date) # 设置 row，保存后续处理需要使用的值。
    if row is None:  # 判断 row is None，决定是否进入这个处理分支。
        return "", "", ""  # 返回当前函数的处理结果或页面要渲染的结构。

    event = _clean_text(row.get("事件", "")) # 设置 event，保存后续处理需要使用的值。
    reason = _clean_text(row.get("原因", "")) # 设置 reason，保存后续处理需要使用的值。
    first_time = _normalize_time(row.get("时间", "")) # 设置 first_time，保存后续处理需要使用的值。
    return event, reason, first_time  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_latest_quote_date_from_hangqing_html(html: str) -> str:  # 定义 _extract_latest_quote_date_from_hangqing_html 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        tables = pd.read_html(StringIO(html)) # 设置 tables，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    if not tables:  # 判断 not tables，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    table = tables[0] # 设置 table，保存后续处理需要使用的值。
    date_col = next((str(col).strip() for col in table.columns if str(col).strip() == "日期"), "") # 调用这行代码对应的处理能力，推进当前业务流程。
    if not date_col or table.empty:  # 判断 not date_col or table.empty，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    value = str(table.iloc[0].get(date_col, "")).strip() # 设置 value，保存后续处理需要使用的值。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return pd.to_datetime(value).strftime("%Y-%m-%d")  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return value  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_stock_page(  # 定义 _parse_stock_page 函数，把这段可复用处理逻辑集中封装。
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_url: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    html: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> DabankeStockInfo: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reason_table = _extract_reason_table(html) # 设置 reason_table，保存后续处理需要使用的值。
    event, reason, first_time = _extract_reason_data_from_table(reason_table, date) # 调用这行代码对应的处理能力，推进当前业务流程。
    sector_tags = _extract_sector_tags(html) # 设置 sector_tags，保存后续处理需要使用的值。
    chart_urls = _extract_chart_urls(html) # 设置 chart_urls，保存后续处理需要使用的值。
    chart_trade_date = _extract_chart_trade_date_from_reason_table(reason_table) # 设置 chart_trade_date，保存后续处理需要使用的值。
    return DabankeStockInfo(  # 返回当前函数的处理结果或页面要渲染的结构。
        code=code, # 设置 code，保存后续处理需要使用的值。
        source_url=source_url, # 设置 source_url，保存后续处理需要使用的值。
        sector_tags=sector_tags, # 设置 sector_tags，保存后续处理需要使用的值。
        event=event, # 设置 event，保存后续处理需要使用的值。
        reason=reason, # 设置 reason，保存后续处理需要使用的值。
        first_time=first_time, # 设置 first_time，保存后续处理需要使用的值。
        chart_urls=chart_urls, # 设置 chart_urls，保存后续处理需要使用的值。
        chart_trade_date=chart_trade_date, # 设置 chart_trade_date，保存后续处理需要使用的值。
    )


def _merge_concepts(existing_json: str, sector_tags: list[str]) -> str:  # 定义 _merge_concepts 函数，把这段可复用处理逻辑集中封装。
    values: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    for tag in sector_tags:  # 遍历数据集合，逐项执行同一套处理逻辑。
        cleaned = _clean_text(tag) # 设置 cleaned，保存后续处理需要使用的值。
        if cleaned and cleaned not in values:  # 判断 cleaned and cleaned not in values，决定是否进入这个处理分支。
            values.append(cleaned) # 调用这行代码对应的处理能力，推进当前业务流程。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        existing = json.loads(existing_json or "[]") # 设置 existing，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        existing = [] # 设置 existing，保存后续处理需要使用的值。
    if not isinstance(existing, list):  # 判断 not isinstance(existing, list)，决定是否进入这个处理分支。
        existing = [] # 设置 existing，保存后续处理需要使用的值。

    for tag in existing:  # 遍历数据集合，逐项执行同一套处理逻辑。
        cleaned = _clean_text(tag) # 设置 cleaned，保存后续处理需要使用的值。
        if cleaned and cleaned not in values:  # 判断 cleaned and cleaned not in values，决定是否进入这个处理分支。
            values.append(cleaned) # 调用这行代码对应的处理能力，推进当前业务流程。

    return json.dumps(values[:10], ensure_ascii=False)  # 返回当前函数的处理结果或页面要渲染的结构。


async def _fetch_text(client: httpx.AsyncClient, url: str) -> str | None:  # 定义 _fetch_text 函数，把这段可复用处理逻辑集中封装。
    for attempt in range(MAX_RETRY):  # 遍历数据集合，逐项执行同一套处理逻辑。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            response = await client.get(url, headers=REQUEST_HEADERS) # 设置 response，保存后续处理需要使用的值。
            if response.status_code == 404:  # 判断 response.status_code == 404，决定是否进入这个处理分支。
                return None  # 返回当前函数的处理结果或页面要渲染的结构。
            if response.status_code in {403, 429}:  # 判断 response.status_code in {403, 429}，决定是否进入这个处理分支。
                raise RuntimeError(f"blocked:{response.status_code}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
            response.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。
            return response.text  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            if attempt == MAX_RETRY - 1:  # 判断 attempt == MAX_RETRY - 1，决定是否进入这个处理分支。
                logger.warning(f"[dabanke] fetch failed url={url} err={exc}")  # 记录运行日志，用于观察流程状态和排查问题。
                return None  # 返回当前函数的处理结果或页面要渲染的结构。
            await asyncio.sleep((1.2 ** attempt) + random.uniform(0.2, 0.8))  # 等待异步任务完成，再继续执行后面的逻辑。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


async def _download_chart(  # 定义 _download_chart 函数，把这段可复用处理逻辑集中封装。
    client: httpx.AsyncClient, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    url: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    path: Path, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    referer: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source: str = "dabanke", # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> bool: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if path.exists() and path.stat().st_size > 0:  # 判断 path.exists() and path.stat().st_size > 0，决定是否进入这个处理分支。
        meta = _read_meta(path) # 设置 meta，保存后续处理需要使用的值。
        if meta and meta.get("tradeDate") == trade_date:  # 判断 meta and meta.get("tradeDate") == trade_date，决定是否进入这个处理分支。
            return True  # 返回当前函数的处理结果或页面要渲染的结构。
        # stale/unknown snapshot: allow re-download with correct metadata
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            path.unlink(missing_ok=True) # 调用这行代码对应的处理能力，推进当前业务流程。
            _meta_path(path).unlink(missing_ok=True) # 调用这行代码对应的处理能力，推进当前业务流程。
        except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            pass # 执行当前语句，完成该位置对应的数据处理或流程控制。

    headers = dict(IMAGE_HEADERS) # 设置 headers，保存后续处理需要使用的值。
    headers["Referer"] = referer # 执行当前语句，完成该位置对应的数据处理或流程控制。

    for attempt in range(MAX_RETRY):  # 遍历数据集合，逐项执行同一套处理逻辑。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            response = await client.get(url, headers=headers) # 设置 response，保存后续处理需要使用的值。
            if response.status_code == 404:  # 判断 response.status_code == 404，决定是否进入这个处理分支。
                return False  # 返回当前函数的处理结果或页面要渲染的结构。
            if response.status_code in {403, 429}:  # 判断 response.status_code in {403, 429}，决定是否进入这个处理分支。
                raise RuntimeError(f"blocked:{response.status_code}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
            response.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。

            content_type = response.headers.get("content-type", "").lower() # 设置 content_type，保存后续处理需要使用的值。
            if "image" not in content_type:  # 判断 "image" not in content_type，决定是否进入这个处理分支。
                raise RuntimeError(f"invalid_content_type:{content_type}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
            if not response.content:  # 判断 not response.content，决定是否进入这个处理分支。
                raise RuntimeError("empty_image")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

            path.parent.mkdir(parents=True, exist_ok=True) # 调用这行代码对应的处理能力，推进当前业务流程。
            path.write_bytes(response.content) # 调用这行代码对应的处理能力，推进当前业务流程。
            _write_meta(path, trade_date=trade_date, source=source) # 调用这行代码对应的处理能力，推进当前业务流程。
            stem = path.stem  # e.g. sh600000_daily
            parts = stem.split("_") # 设置 parts，保存后续处理需要使用的值。
            chart_type = parts[-1] if parts else "" # 设置 chart_type，保存后续处理需要使用的值。
            symbol = parts[0] if parts else "" # 设置 symbol，保存后续处理需要使用的值。
            code = re.sub(r"^(sh|sz|bj)", "", symbol, flags=re.IGNORECASE) # 设置 code，保存后续处理需要使用的值。
            date = path.parent.name # 设置 date，保存后续处理需要使用的值。
            if DATE_PATTERN.match(date) and CODE_PATTERN.match(code) and chart_type in {"min", "daily"}:  # 判断 DATE_PATTERN.match(date) and CODE_PATTERN.match(code) and chart_type in {"min", "daily"}，决定是否进入这个处理分支。
                upsert_chart_snapshot_record( # 调用这行代码对应的处理能力，推进当前业务流程。
                    date=date, # 设置 date，保存后续处理需要使用的值。
                    code=code, # 设置 code，保存后续处理需要使用的值。
                    chart_type=chart_type, # 设置 chart_type，保存后续处理需要使用的值。
                    path=path, # 设置 path，保存后续处理需要使用的值。
                    source=source, # 设置 source，保存后续处理需要使用的值。
                    trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
                )
            return True  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            if attempt == MAX_RETRY - 1:  # 判断 attempt == MAX_RETRY - 1，决定是否进入这个处理分支。
                logger.warning(f"[dabanke] image fetch failed url={url} err={exc}")  # 记录运行日志，用于观察流程状态和排查问题。
                return False  # 返回当前函数的处理结果或页面要渲染的结构。
            await asyncio.sleep((1.3 ** attempt) + random.uniform(0.2, 0.8))  # 等待异步任务完成，再继续执行后面的逻辑。
    return False  # 返回当前函数的处理结果或页面要渲染的结构。


async def _fetch_index_codes(client: httpx.AsyncClient, date: str) -> set[str]:  # 定义 _fetch_index_codes 函数，把这段可复用处理逻辑集中封装。
    url = INDEX_URL_PATTERN.format(date_nodash=date.replace("-", "")) # 设置 url，保存后续处理需要使用的值。
    html = await _fetch_text(client, url) # 设置 html，保存后续处理需要使用的值。
    if not html:  # 判断 not html，决定是否进入这个处理分支。
        return set()  # 返回当前函数的处理结果或页面要渲染的结构。
    return set(STOCK_LINK_PATTERN.findall(html))  # 返回当前函数的处理结果或页面要渲染的结构。


async def _fetch_latest_quote_date(  # 定义 _fetch_latest_quote_date 函数，把这段可复用处理逻辑集中封装。
    client: httpx.AsyncClient, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    url = HANGQING_URL_PATTERN.format(code=code) # 设置 url，保存后续处理需要使用的值。
    html = await _fetch_text(client, url) # 设置 html，保存后续处理需要使用的值。
    if not html:  # 判断 not html，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    return _extract_latest_quote_date_from_hangqing_html(html)  # 返回当前函数的处理结果或页面要渲染的结构。


def _apply_db_updates(date: str, stock_infos: list[DabankeStockInfo]) -> int:  # 定义 _apply_db_updates 函数，把这段可复用处理逻辑集中封装。
    if not stock_infos:  # 判断 not stock_infos，决定是否进入这个处理分支。
        return 0  # 返回当前函数的处理结果或页面要渲染的结构。

    by_code = {item.code: item for item in stock_infos} # 设置 by_code，保存后续处理需要使用的值。
    updated = 0 # 设置 updated，保存后续处理需要使用的值。

    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        limitup_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyLimitUp).where(DailyLimitUp.date == date)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
        fried_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyFried).where(DailyFried.date == date)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

        limitup_map = {row.code: row for row in limitup_rows} # 设置 limitup_map，保存后续处理需要使用的值。
        fried_map = {row.code: row for row in fried_rows} # 设置 fried_map，保存后续处理需要使用的值。

        for code, info in by_code.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
            row = limitup_map.get(code) # 设置 row，保存后续处理需要使用的值。
            if row is not None:  # 判断 row is not None，决定是否进入这个处理分支。
                changed = False # 设置 changed，保存后续处理需要使用的值。
                if info.sector_tags:  # 判断 info.sector_tags，决定是否进入这个处理分支。
                    merged = _merge_concepts(row.concepts, info.sector_tags) # 设置 merged，保存后续处理需要使用的值。
                    if merged != row.concepts:  # 判断 merged != row.concepts，决定是否进入这个处理分支。
                        row.concepts = merged # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        changed = True # 设置 changed，保存后续处理需要使用的值。

                if info.reason:  # 判断 info.reason，决定是否进入这个处理分支。
                    reason_text = ( # 设置 reason_text，保存后续处理需要使用的值。
                        f"{info.event} | {info.reason}" if info.event else info.reason # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    )
                    if reason_text != row.reason:  # 判断 reason_text != row.reason，决定是否进入这个处理分支。
                        row.reason = reason_text # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        changed = True # 设置 changed，保存后续处理需要使用的值。

                if info.first_time and info.first_time != row.first_time:  # 判断 info.first_time and info.first_time != row.first_time，决定是否进入这个处理分支。
                    row.first_time = info.first_time # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    changed = True # 设置 changed，保存后续处理需要使用的值。

                if changed:  # 判断 changed，决定是否进入这个处理分支。
                    session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。
                    updated += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。

            fried = fried_map.get(code) # 设置 fried，保存后续处理需要使用的值。
            if fried is not None:  # 判断 fried is not None，决定是否进入这个处理分支。
                changed = False # 设置 changed，保存后续处理需要使用的值。
                if info.sector_tags:  # 判断 info.sector_tags，决定是否进入这个处理分支。
                    merged = _merge_concepts(fried.concepts, info.sector_tags) # 设置 merged，保存后续处理需要使用的值。
                    if merged != fried.concepts:  # 判断 merged != fried.concepts，决定是否进入这个处理分支。
                        fried.concepts = merged # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        changed = True # 设置 changed，保存后续处理需要使用的值。

                    sector_reason = info.sector_tags[-1] # 设置 sector_reason，保存后续处理需要使用的值。
                    if sector_reason != fried.reason:  # 判断 sector_reason != fried.reason，决定是否进入这个处理分支。
                        fried.reason = sector_reason # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        changed = True # 设置 changed，保存后续处理需要使用的值。

                if changed:  # 判断 changed，决定是否进入这个处理分支。
                    session.add(fried)  # 把数据对象加入数据库会话，准备后续提交保存。
                    updated += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。

        if updated > 0:  # 判断 updated > 0，决定是否进入这个处理分支。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

    return updated  # 返回当前函数的处理结果或页面要渲染的结构。


async def _collect_for_codes(  # 定义 _collect_for_codes 函数，把这段可复用处理逻辑集中封装。
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    codes: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    update_db: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    required_chart_type: str | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[int, int]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not codes:  # 判断 not codes，决定是否进入这个处理分支。
        return 0, 0  # 返回当前函数的处理结果或页面要渲染的结构。

    chart_saved = 0 # 设置 chart_saved，保存后续处理需要使用的值。
    parsed_infos: list[DabankeStockInfo] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    async with httpx.AsyncClient(timeout=12.0, follow_redirects=True) as client: # 调用这行代码对应的处理能力，推进当前业务流程。
        date_codes = await _fetch_index_codes(client, date) # 设置 date_codes，保存后续处理需要使用的值。
        target_codes = [code for code in codes if not date_codes or code in date_codes] # 设置 target_codes，保存后续处理需要使用的值。

        for index, code in enumerate(target_codes):  # 遍历数据集合，逐项执行同一套处理逻辑。
            url = STOCK_URL_PATTERN.format(code=code) # 设置 url，保存后续处理需要使用的值。
            html = await _fetch_text(client, url) # 设置 html，保存后续处理需要使用的值。
            if not html:  # 判断 not html，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            info = _parse_stock_page( # 设置 info，保存后续处理需要使用的值。
                code=code, # 设置 code，保存后续处理需要使用的值。
                date=date, # 设置 date，保存后续处理需要使用的值。
                source_url=url, # 设置 source_url，保存后续处理需要使用的值。
                html=html, # 设置 html，保存后续处理需要使用的值。
            )
            if not info.chart_trade_date:  # 判断 not info.chart_trade_date，决定是否进入这个处理分支。
                info.chart_trade_date = await _fetch_latest_quote_date(client, code) # 等待异步调用完成，再继续处理返回数据。
            parsed_infos.append(info) # 调用这行代码对应的处理能力，推进当前业务流程。

            chart_items = ( # 设置 chart_items，保存后续处理需要使用的值。
                [(required_chart_type, info.chart_urls.get(required_chart_type))] # 调用这行代码对应的处理能力，推进当前业务流程。
                if required_chart_type  # 判断 required_chart_type，决定是否进入这个处理分支。
                else list(info.chart_urls.items())  # 处理上一个条件不成立时的备用逻辑。
            )
            allow_chart_download = bool( # 设置 allow_chart_download，保存后续处理需要使用的值。
                info.chart_trade_date and info.chart_trade_date == date # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
            if not allow_chart_download and chart_items:  # 判断 not allow_chart_download and chart_items，决定是否进入这个处理分支。
                logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
                    f"[dabanke] skip chart download code={code} request={date} latest={info.chart_trade_date or 'unknown'}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                )

            for chart_type, image_url in chart_items:  # 遍历数据集合，逐项执行同一套处理逻辑。
                if chart_type not in {"min", "daily"} or not image_url:  # 判断 chart_type not in {"min", "daily"} or not image_url，决定是否进入这个处理分支。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                if not allow_chart_download:  # 判断 not allow_chart_download，决定是否进入这个处理分支。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                chart_path = _snapshot_path(date, code, chart_type) # 设置 chart_path，保存后续处理需要使用的值。
                saved = await _download_chart( # 设置 saved，保存后续处理需要使用的值。
                    client=client, # 设置 client，保存后续处理需要使用的值。
                    url=image_url, # 设置 url，保存后续处理需要使用的值。
                    path=chart_path, # 设置 path，保存后续处理需要使用的值。
                    referer=info.source_url, # 设置 referer，保存后续处理需要使用的值。
                    trade_date=info.chart_trade_date, # 设置 trade_date，保存后续处理需要使用的值。
                )
                if saved:  # 判断 saved，决定是否进入这个处理分支。
                    chart_saved += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
                await asyncio.sleep(random.uniform(0.25, 0.6))  # 等待异步任务完成，再继续执行后面的逻辑。

            if index + 1 < len(target_codes):  # 判断 index + 1 < len(target_codes)，决定是否进入这个处理分支。
                await asyncio.sleep(random.uniform(0.6, 1.4))  # 等待异步任务完成，再继续执行后面的逻辑。

    db_updated = _apply_db_updates(date, parsed_infos) if update_db else 0 # 设置 db_updated，保存后续处理需要使用的值。
    return chart_saved, db_updated  # 返回当前函数的处理结果或页面要渲染的结构。


async def ensure_dabanke_chart(date: str, code: str, chart_type: str) -> bool:  # 定义 ensure_dabanke_chart 函数，把这段可复用处理逻辑集中封装。
    """Best-effort chart backfill for one stock/date."""
    normalized_date = str(date or "").strip() # 设置 normalized_date，保存后续处理需要使用的值。
    normalized_code = _normalize_code(code) # 设置 normalized_code，保存后续处理需要使用的值。
    if (  # 判断 (，决定是否进入这个处理分支。
        chart_type not in {"min", "daily"} # 执行当前语句，完成该位置对应的数据处理或流程控制。
        or not DATE_PATTERN.match(normalized_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        or not CODE_PATTERN.match(normalized_code) # 调用这行代码对应的处理能力，推进当前业务流程。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    chart_path = _snapshot_path(normalized_date, normalized_code, chart_type) # 设置 chart_path，保存后续处理需要使用的值。
    if chart_path.exists() and chart_path.stat().st_size > 0:  # 判断 chart_path.exists() and chart_path.stat().st_size > 0，决定是否进入这个处理分支。
        meta = _read_meta(chart_path) # 设置 meta，保存后续处理需要使用的值。
        if meta and meta.get("tradeDate") == normalized_date:  # 判断 meta and meta.get("tradeDate") == normalized_date，决定是否进入这个处理分支。
            return True  # 返回当前函数的处理结果或页面要渲染的结构。
        _remove_snapshot(chart_path) # 调用这行代码对应的处理能力，推进当前业务流程。

    chart_saved, _ = await _collect_for_codes( # 等待异步调用完成，再继续处理返回数据。
        date=normalized_date, # 设置 date，保存后续处理需要使用的值。
        codes=[normalized_code], # 设置 codes，保存后续处理需要使用的值。
        update_db=False, # 设置 update_db，保存后续处理需要使用的值。
        required_chart_type=chart_type, # 设置 required_chart_type，保存后续处理需要使用的值。
    )
    if chart_saved > 0:  # 判断 chart_saved > 0，决定是否进入这个处理分支。
        meta = _read_meta(chart_path) # 设置 meta，保存后续处理需要使用的值。
        return bool(  # 返回当前函数的处理结果或页面要渲染的结构。
            chart_path.exists() # 调用这行代码对应的处理能力，推进当前业务流程。
            and chart_path.stat().st_size > 0 # 调用这行代码对应的处理能力，推进当前业务流程。
            and meta # 执行当前语句，完成该位置对应的数据处理或流程控制。
            and meta.get("tradeDate") == normalized_date # 调用这行代码对应的处理能力，推进当前业务流程。
        )
    meta = _read_meta(chart_path) # 设置 meta，保存后续处理需要使用的值。
    return bool(  # 返回当前函数的处理结果或页面要渲染的结构。
        chart_path.exists() # 调用这行代码对应的处理能力，推进当前业务流程。
        and chart_path.stat().st_size > 0 # 调用这行代码对应的处理能力，推进当前业务流程。
        and meta # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and meta.get("tradeDate") == normalized_date # 调用这行代码对应的处理能力，推进当前业务流程。
    )


async def collect_dabanke_data(date: str) -> int:  # 定义 collect_dabanke_data 函数，把这段可复用处理逻辑集中封装。
    """Enrich daily limit-up/fried data + backfill chart snapshots from dabanke."""
    normalized_date = str(date or "").strip() # 设置 normalized_date，保存后续处理需要使用的值。
    if not DATE_PATTERN.match(normalized_date):  # 判断 not DATE_PATTERN.match(normalized_date)，决定是否进入这个处理分支。
        logger.warning(f"[dabanke] invalid date={date}")  # 记录运行日志，用于观察流程状态和排查问题。
        return 0  # 返回当前函数的处理结果或页面要渲染的结构。
    latest_date = _latest_fetchable_trade_date() # 设置 latest_date，保存后续处理需要使用的值。
    if normalized_date > latest_date:  # 判断 normalized_date > latest_date，决定是否进入这个处理分支。
        logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
            f"[dabanke] skip future date={normalized_date} latest_fetchable={latest_date}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        return 0  # 返回当前函数的处理结果或页面要渲染的结构。

    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        limit_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyLimitUp.code).where(DailyLimitUp.date == normalized_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
        fried_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyFried.code).where(DailyFried.date == normalized_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    codes = sorted( # 设置 codes，保存后续处理需要使用的值。
        {
            code # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for code in (_normalize_code(item) for item in [*limit_rows, *fried_rows])  # 遍历数据集合，逐项执行同一套处理逻辑。
            if CODE_PATTERN.match(code)  # 判断 CODE_PATTERN.match(code)，决定是否进入这个处理分支。
        }
    )
    if not codes:  # 判断 not codes，决定是否进入这个处理分支。
        logger.info(f"[dabanke] no targets date={normalized_date}")  # 记录运行日志，用于观察流程状态和排查问题。
        return 0  # 返回当前函数的处理结果或页面要渲染的结构。

    logger.info(f"[dabanke] start enrich date={normalized_date} codes={len(codes)}")  # 记录运行日志，用于观察流程状态和排查问题。
    chart_saved, db_updated = await _collect_for_codes( # 等待异步调用完成，再继续处理返回数据。
        date=normalized_date, # 设置 date，保存后续处理需要使用的值。
        codes=codes, # 设置 codes，保存后续处理需要使用的值。
        update_db=True, # 设置 update_db，保存后续处理需要使用的值。
    )
    logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
        f"[dabanke] done date={normalized_date} chart_saved={chart_saved} db_updated={db_updated}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    return chart_saved + db_updated  # 返回当前函数的处理结果或页面要渲染的结构。
