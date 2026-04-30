"""
文件说明：股票图表快照采集器。
作用：负责从外部数据源抓取或解析原始数据，供同步流程写入数据库。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import hashlib  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import random  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。

import httpx  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, select  # 导入依赖模块或业务对象，供后续代码使用。

from app.config import BASE_DIR  # 导入依赖模块或业务对象，供后续代码使用。
from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import DailyFried, DailyLimitUp, TradeCalendar  # 导入依赖模块或业务对象，供后续代码使用。
from app.services.chart_snapshot_store import (  # 导入依赖模块或业务对象，供后续代码使用。
    get_chart_snapshot_status, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    mark_chart_snapshot_missing, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    should_skip_live_fetch, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    upsert_chart_snapshot_record, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.utils.date_utils import get_last_sync_date, get_prev_trade_day, is_trade_day  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("collector.chart") # 设置 logger，保存后续处理需要使用的值。

CHART_SNAPSHOT_DIR = BASE_DIR / "data" / "charts" # 设置 CHART_SNAPSHOT_DIR，保存后续处理需要使用的值。
CHART_TYPES = {"min", "daily"} # 设置 CHART_TYPES，保存后续处理需要使用的值。
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$") # 设置 DATE_PATTERN，保存后续处理需要使用的值。
CODE_PATTERN = re.compile(r"^\d{6}$") # 设置 CODE_PATTERN，保存后续处理需要使用的值。
CHART_URLS = { # 设置 CHART_URLS，保存后续处理需要使用的值。
    "min": "https://image.sinajs.cn/newchart/min/n/{market}{code}.gif", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "daily": "https://image.sinajs.cn/newchart/daily/n/{market}{code}.gif", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
REQUEST_HEADERS = { # 设置 REQUEST_HEADERS，保存后续处理需要使用的值。
    "User-Agent": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "AppleWebKit/537.36 (KHTML, like Gecko) " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Chrome/121.0.0.0 Safari/537.36" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ),
    "Referer": "https://finance.sina.com.cn/", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}


def _sha256(path: Path) -> str:  # 定义 _sha256 函数，把这段可复用处理逻辑集中封装。
    digest = hashlib.sha256() # 设置 digest，保存后续处理需要使用的值。
    with path.open("rb") as fh: # 打开上下文资源，并在代码块结束后自动清理。
        while True:  # 在条件成立期间持续执行循环处理。
            chunk = fh.read(1024 * 1024) # 设置 chunk，保存后续处理需要使用的值。
            if not chunk:  # 判断 not chunk，决定是否进入这个处理分支。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
            digest.update(chunk) # 调用这行代码对应的处理能力，推进当前业务流程。
    return digest.hexdigest()  # 返回当前函数的处理结果或页面要渲染的结构。


def _today_str() -> str:  # 定义 _today_str 函数，把这段可复用处理逻辑集中封装。
    return datetime.now().strftime("%Y-%m-%d")  # 返回当前函数的处理结果或页面要渲染的结构。


def _latest_fetchable_trade_date() -> str:  # 定义 _latest_fetchable_trade_date 函数，把这段可复用处理逻辑集中封装。
    today = _today_str() # 设置 today，保存后续处理需要使用的值。
    if is_trade_day(today):  # 判断 is_trade_day(today)，决定是否进入这个处理分支。
        return today  # 返回当前函数的处理结果或页面要渲染的结构。
    prev_trade_day = get_prev_trade_day(today) # 设置 prev_trade_day，保存后续处理需要使用的值。
    if prev_trade_day != today:  # 判断 prev_trade_day != today，决定是否进入这个处理分支。
        return prev_trade_day  # 返回当前函数的处理结果或页面要渲染的结构。
    last_sync_date = get_last_sync_date() # 设置 last_sync_date，保存后续处理需要使用的值。
    if last_sync_date and DATE_PATTERN.match(last_sync_date):  # 判断 last_sync_date and DATE_PATTERN.match(last_sync_date)，决定是否进入这个处理分支。
        return last_sync_date  # 返回当前函数的处理结果或页面要渲染的结构。
    return today  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_code(raw_code: str) -> str:  # 定义 _normalize_code 函数，把这段可复用处理逻辑集中封装。
    code = str(raw_code or "").strip() # 设置 code，保存后续处理需要使用的值。
    digits = re.sub(r"\D", "", code) # 设置 digits，保存后续处理需要使用的值。
    if len(digits) >= 6:  # 判断 len(digits) >= 6，决定是否进入这个处理分支。
        return digits[-6:]  # 返回当前函数的处理结果或页面要渲染的结构。
    return code[-6:]  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_target_codes(codes: list[str] | tuple[str, ...]) -> list[str]:  # 定义 _normalize_target_codes 函数，把这段可复用处理逻辑集中封装。
    return sorted(  # 返回当前函数的处理结果或页面要渲染的结构。
        {
            normalized # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for normalized in (_normalize_code(item) for item in codes)  # 遍历数据集合，逐项执行同一套处理逻辑。
            if CODE_PATTERN.match(normalized)  # 判断 CODE_PATTERN.match(normalized)，决定是否进入这个处理分支。
        }
    )


def _load_auction_candidate_codes(date: str) -> list[str]:  # 定义 _load_auction_candidate_codes 函数，把这段可复用处理逻辑集中封装。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        prev_date = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(TradeCalendar.pre_date).where(TradeCalendar.date == date)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).first() or get_prev_trade_day(date) # 调用这行代码对应的处理能力，推进当前业务流程。
        prev_prev_date = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(TradeCalendar.pre_date).where(TradeCalendar.date == prev_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).first() or get_prev_trade_day(prev_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        prev_limit_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyLimitUp.code).where(DailyLimitUp.date == prev_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
        prev_fried_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyFried.code).where(DailyFried.date == prev_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
        prev_prev_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyLimitUp.code).where(  # 执行数据库查询，读取后续接口或计算需要的数据。
                DailyLimitUp.date == prev_prev_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                DailyLimitUp.board >= 2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    return _normalize_target_codes([*prev_limit_rows, *prev_fried_rows, *prev_prev_rows])  # 返回当前函数的处理结果或页面要渲染的结构。


def _market_prefix(code: str) -> str:  # 定义 _market_prefix 函数，把这段可复用处理逻辑集中封装。
    if code.startswith(("8", "4", "92")):  # 判断 code.startswith(("8", "4", "92"))，决定是否进入这个处理分支。
        return "bj"  # 返回当前函数的处理结果或页面要渲染的结构。
    if code.startswith(("6", "9")):  # 判断 code.startswith(("6", "9"))，决定是否进入这个处理分支。
        return "sh"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "sz"  # 返回当前函数的处理结果或页面要渲染的结构。


def _snapshot_path(date: str, code: str, chart_type: str) -> Path:  # 定义 _snapshot_path 函数，把这段可复用处理逻辑集中封装。
    market = _market_prefix(code) # 设置 market，保存后续处理需要使用的值。
    return CHART_SNAPSHOT_DIR / date / f"{market}{code}_{chart_type}.gif"  # 返回当前函数的处理结果或页面要渲染的结构。


def _indexed_snapshot_path(date: str, code: str, chart_type: str) -> Path | None:  # 定义 _indexed_snapshot_path 函数，把这段可复用处理逻辑集中封装。
    status = get_chart_snapshot_status(date=date, code=code, chart_type=chart_type) # 设置 status，保存后续处理需要使用的值。
    if status is None or not status.available:  # 判断 status is None or not status.available，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    raw_file_path = str(status.file_path or "").strip().replace("/", "\\") # 设置 raw_file_path，保存后续处理需要使用的值。
    if not raw_file_path:  # 判断 not raw_file_path，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    candidate = (BASE_DIR / raw_file_path).resolve() # 设置 candidate，保存后续处理需要使用的值。
    if not candidate.exists():  # 判断 not candidate.exists()，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        if candidate.stat().st_size <= 0:  # 判断 candidate.stat().st_size <= 0，决定是否进入这个处理分支。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。
    except OSError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    return candidate  # 返回当前函数的处理结果或页面要渲染的结构。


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


def _remove_snapshot(path: Path) -> None:  # 定义 _remove_snapshot 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        path.unlink(missing_ok=True) # 调用这行代码对应的处理能力，推进当前业务流程。
        _meta_path(path).unlink(missing_ok=True) # 调用这行代码对应的处理能力，推进当前业务流程。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        pass # 执行当前语句，完成该位置对应的数据处理或流程控制。


def _latest_valid_snapshot(  # 定义 _latest_valid_snapshot 函数，把这段可复用处理逻辑集中封装。
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    chart_type: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[str, Path] | None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market = _market_prefix(code) # 设置 market，保存后续处理需要使用的值。
    latest: tuple[str, Path] | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for candidate in CHART_SNAPSHOT_DIR.glob(f"*/{market}{code}_{chart_type}.gif"):  # 遍历数据集合，逐项执行同一套处理逻辑。
        candidate_date = candidate.parent.name # 设置 candidate_date，保存后续处理需要使用的值。
        if not DATE_PATTERN.match(candidate_date):  # 判断 not DATE_PATTERN.match(candidate_date)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if candidate_date <= date:  # 判断 candidate_date <= date，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if not candidate.exists() or candidate.stat().st_size <= 0:  # 判断 not candidate.exists() or candidate.stat().st_size <= 0，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        meta = _read_meta(candidate) # 设置 meta，保存后续处理需要使用的值。
        if not meta or str(meta.get("tradeDate", "")) != candidate_date:  # 判断 not meta or str(meta.get("tradeDate", "")) != candidate_date，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if latest is None or candidate_date > latest[0]:  # 判断 latest is None or candidate_date > latest[0]，决定是否进入这个处理分支。
            latest = (candidate_date, candidate) # 设置 latest，保存后续处理需要使用的值。
    return latest  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_suspicious_duplicate_with_newer(  # 定义 _is_suspicious_duplicate_with_newer 函数，把这段可复用处理逻辑集中封装。
    *,
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    chart_type: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    path: Path, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> bool: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    latest = _latest_valid_snapshot(date, code, chart_type) # 设置 latest，保存后续处理需要使用的值。
    if latest is None:  # 判断 latest is None，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    _, latest_path = latest # 执行当前语句，完成该位置对应的数据处理或流程控制。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return _sha256(path) == _sha256(latest_path)  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。


async def _download_chart(  # 定义 _download_chart 函数，把这段可复用处理逻辑集中封装。
    client: httpx.AsyncClient, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    chart_type: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    source: str = "sina", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    trade_date: str | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> bool: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    url = CHART_URLS[chart_type].format(market=_market_prefix(code), code=code) # 设置 url，保存后续处理需要使用的值。
    path = _snapshot_path(date, code, chart_type) # 设置 path，保存后续处理需要使用的值。
    path.parent.mkdir(parents=True, exist_ok=True) # 调用这行代码对应的处理能力，推进当前业务流程。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        response = await client.get(url, headers=REQUEST_HEADERS) # 设置 response，保存后续处理需要使用的值。
        if response.status_code != 200:  # 判断 response.status_code != 200，决定是否进入这个处理分支。
            logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                f"[chart] download failed status={response.status_code} date={date} code={code} type={chart_type}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
            return False  # 返回当前函数的处理结果或页面要渲染的结构。
        content_type = response.headers.get("content-type", "").lower() # 设置 content_type，保存后续处理需要使用的值。
        if "image" not in content_type:  # 判断 "image" not in content_type，决定是否进入这个处理分支。
            logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                f"[chart] invalid image response date={date} code={code} type={chart_type} ct={content_type}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
            return False  # 返回当前函数的处理结果或页面要渲染的结构。
        if not response.content:  # 判断 not response.content，决定是否进入这个处理分支。
            logger.warning(f"[chart] empty response date={date} code={code} type={chart_type}")  # 记录运行日志，用于观察流程状态和排查问题。
            return False  # 返回当前函数的处理结果或页面要渲染的结构。
        path.write_bytes(response.content) # 调用这行代码对应的处理能力，推进当前业务流程。
        _write_meta(path, trade_date or date, source) # 调用这行代码对应的处理能力，推进当前业务流程。
        upsert_chart_snapshot_record( # 调用这行代码对应的处理能力，推进当前业务流程。
            date=date, # 设置 date，保存后续处理需要使用的值。
            code=code, # 设置 code，保存后续处理需要使用的值。
            chart_type=chart_type, # 设置 chart_type，保存后续处理需要使用的值。
            path=path, # 设置 path，保存后续处理需要使用的值。
            source=source, # 设置 source，保存后续处理需要使用的值。
            trade_date=(trade_date or date), # 设置 trade_date，保存后续处理需要使用的值。
        )
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning(f"[chart] download error date={date} code={code} type={chart_type}: {exc}")  # 记录运行日志，用于观察流程状态和排查问题。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。


async def get_stock_chart_file(  # 定义 get_stock_chart_file 函数，把这段可复用处理逻辑集中封装。
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    chart_type: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    allow_live_fetch: bool = True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> Path | None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Get stock chart file by date and code."""
    normalized = _normalize_code(code) # 设置 normalized，保存后续处理需要使用的值。
    if (  # 判断 (，决定是否进入这个处理分支。
        chart_type not in CHART_TYPES # 执行当前语句，完成该位置对应的数据处理或流程控制。
        or not DATE_PATTERN.match(date) # 调用这行代码对应的处理能力，推进当前业务流程。
        or not CODE_PATTERN.match(normalized) # 调用这行代码对应的处理能力，推进当前业务流程。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    indexed_path = _indexed_snapshot_path(date, normalized, chart_type) # 设置 indexed_path，保存后续处理需要使用的值。
    if indexed_path is not None:  # 判断 indexed_path is not None，决定是否进入这个处理分支。
        return indexed_path  # 返回当前函数的处理结果或页面要渲染的结构。

    path = _snapshot_path(date, normalized, chart_type) # 设置 path，保存后续处理需要使用的值。
    if path.exists() and path.stat().st_size > 0:  # 判断 path.exists() and path.stat().st_size > 0，决定是否进入这个处理分支。
        meta = _read_meta(path) # 设置 meta，保存后续处理需要使用的值。
        if date == _today_str():  # 判断 date == _today_str()，决定是否进入这个处理分支。
            upsert_chart_snapshot_record( # 调用这行代码对应的处理能力，推进当前业务流程。
                date=date, # 设置 date，保存后续处理需要使用的值。
                code=normalized, # 设置 code，保存后续处理需要使用的值。
                chart_type=chart_type, # 设置 chart_type，保存后续处理需要使用的值。
                path=path, # 设置 path，保存后续处理需要使用的值。
                source=str(meta.get("source", "cache")) if meta else "cache", # 设置 source，保存后续处理需要使用的值。
                trade_date=str(meta.get("tradeDate", date)) if meta else date, # 设置 trade_date，保存后续处理需要使用的值。
            )
            return path  # 返回当前函数的处理结果或页面要渲染的结构。
        if meta and meta.get("tradeDate") == date:  # 判断 meta and meta.get("tradeDate") == date，决定是否进入这个处理分支。
            if _is_suspicious_duplicate_with_newer(  # 判断 _is_suspicious_duplicate_with_newer(，决定是否进入这个处理分支。
                date=date, # 设置 date，保存后续处理需要使用的值。
                code=normalized, # 设置 code，保存后续处理需要使用的值。
                chart_type=chart_type, # 设置 chart_type，保存后续处理需要使用的值。
                path=path, # 设置 path，保存后续处理需要使用的值。
            ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
                logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                    "[chart] detected duplicate with newer snapshot, purge stale date=%s code=%s type=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    normalized, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    chart_type, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                )
                _remove_snapshot(path) # 调用这行代码对应的处理能力，推进当前业务流程。
                mark_chart_snapshot_missing( # 调用这行代码对应的处理能力，推进当前业务流程。
                    date=date, # 设置 date，保存后续处理需要使用的值。
                    code=normalized, # 设置 code，保存后续处理需要使用的值。
                    chart_type=chart_type, # 设置 chart_type，保存后续处理需要使用的值。
                    source="duplicate_with_newer", # 设置 source，保存后续处理需要使用的值。
                )
            else:  # 处理上一个条件不成立时的备用逻辑。
                upsert_chart_snapshot_record( # 调用这行代码对应的处理能力，推进当前业务流程。
                    date=date, # 设置 date，保存后续处理需要使用的值。
                    code=normalized, # 设置 code，保存后续处理需要使用的值。
                    chart_type=chart_type, # 设置 chart_type，保存后续处理需要使用的值。
                    path=path, # 设置 path，保存后续处理需要使用的值。
                    source=str(meta.get("source", "cache")), # 设置 source，保存后续处理需要使用的值。
                    trade_date=str(meta.get("tradeDate", date)), # 设置 trade_date，保存后续处理需要使用的值。
                )
                return path  # 返回当前函数的处理结果或页面要渲染的结构。
        # stale historical snapshot from previous versions (no metadata / wrong date)
        if path.exists():  # 判断 path.exists()，决定是否进入这个处理分支。
            _remove_snapshot(path) # 调用这行代码对应的处理能力，推进当前业务流程。
            mark_chart_snapshot_missing( # 调用这行代码对应的处理能力，推进当前业务流程。
                date=date, # 设置 date，保存后续处理需要使用的值。
                code=normalized, # 设置 code，保存后续处理需要使用的值。
                chart_type=chart_type, # 设置 chart_type，保存后续处理需要使用的值。
                source="stale_removed", # 设置 source，保存后续处理需要使用的值。
            )

    if not allow_live_fetch:  # 判断 not allow_live_fetch，决定是否进入这个处理分支。
        mark_chart_snapshot_missing( # 调用这行代码对应的处理能力，推进当前业务流程。
            date=date, # 设置 date，保存后续处理需要使用的值。
            code=normalized, # 设置 code，保存后续处理需要使用的值。
            chart_type=chart_type, # 设置 chart_type，保存后续处理需要使用的值。
            source="live_fetch_disabled", # 设置 source，保存后续处理需要使用的值。
        )
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    latest_fetchable_date = _latest_fetchable_trade_date() # 设置 latest_fetchable_date，保存后续处理需要使用的值。
    if date != latest_fetchable_date:  # 判断 date != latest_fetchable_date，决定是否进入这个处理分支。
        # Historical chart backfill from external source is intentionally disabled.
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    if should_skip_live_fetch(date=date, code=normalized, chart_type=chart_type):  # 判断 should_skip_live_fetch(date=date, code=normalized, chart_type=chart_type)，决定是否进入这个处理分支。
        logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
            "[chart] skip retry for recent missing snapshot date=%s code=%s type=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            normalized, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            chart_type, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    if date == latest_fetchable_date:  # 判断 date == latest_fetchable_date，决定是否进入这个处理分支。
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client: # 调用这行代码对应的处理能力，推进当前业务流程。
            ok = await _download_chart(client, date, normalized, chart_type) # 设置 ok，保存后续处理需要使用的值。
        if ok and path.exists() and path.stat().st_size > 0:  # 判断 ok and path.exists() and path.stat().st_size > 0，决定是否进入这个处理分支。
            return path  # 返回当前函数的处理结果或页面要渲染的结构。

    mark_chart_snapshot_missing( # 调用这行代码对应的处理能力，推进当前业务流程。
        date=date, # 设置 date，保存后续处理需要使用的值。
        code=normalized, # 设置 code，保存后续处理需要使用的值。
        chart_type=chart_type, # 设置 chart_type，保存后续处理需要使用的值。
        source="today_fetch_failed", # 设置 source，保存后续处理需要使用的值。
    )

    return None  # 返回当前函数的处理结果或页面要渲染的结构。


async def collect_stock_chart_snapshots(date: str) -> int:  # 定义 collect_stock_chart_snapshots 函数，把这段可复用处理逻辑集中封装。
    """Collect chart snapshots for review targets on one date."""
    if not DATE_PATTERN.match(date):  # 判断 not DATE_PATTERN.match(date)，决定是否进入这个处理分支。
        logger.warning(f"[chart] invalid date, skip date={date}")  # 记录运行日志，用于观察流程状态和排查问题。
        return 0  # 返回当前函数的处理结果或页面要渲染的结构。

    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        limitup_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyLimitUp.code).where(DailyLimitUp.date == date)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
        fried_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyFried.code).where(DailyFried.date == date)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    auction_codes = _load_auction_candidate_codes(date) # 设置 auction_codes，保存后续处理需要使用的值。
    codes = _normalize_target_codes([*limitup_rows, *fried_rows, *auction_codes]) # 设置 codes，保存后续处理需要使用的值。
    if not codes:  # 判断 not codes，决定是否进入这个处理分支。
        logger.info(f"[chart] no targets date={date}")  # 记录运行日志，用于观察流程状态和排查问题。
        return 0  # 返回当前函数的处理结果或页面要渲染的结构。

    logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
        "[chart] targets date=%s limitup=%s fried=%s auction=%s total=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        len(_normalize_target_codes(limitup_rows)), # 调用这行代码对应的处理能力，推进当前业务流程。
        len(_normalize_target_codes(fried_rows)), # 调用这行代码对应的处理能力，推进当前业务流程。
        len(auction_codes), # 调用这行代码对应的处理能力，推进当前业务流程。
        len(codes), # 调用这行代码对应的处理能力，推进当前业务流程。
    )

    return await collect_stock_chart_snapshots_for_codes(date=date, codes=codes)  # 返回当前函数的处理结果或页面要渲染的结构。


async def collect_stock_chart_snapshots_for_codes(  # 定义 collect_stock_chart_snapshots_for_codes 函数，把这段可复用处理逻辑集中封装。
    *,
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    codes: list[str] | tuple[str, ...], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> int: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Collect chart snapshots for an arbitrary stock list on one date."""
    if not DATE_PATTERN.match(date):  # 判断 not DATE_PATTERN.match(date)，决定是否进入这个处理分支。
        logger.warning(f"[chart] invalid date, skip date={date}")  # 记录运行日志，用于观察流程状态和排查问题。
        return 0  # 返回当前函数的处理结果或页面要渲染的结构。

    normalized_codes = _normalize_target_codes(list(codes)) # 设置 normalized_codes，保存后续处理需要使用的值。
    if not normalized_codes:  # 判断 not normalized_codes，决定是否进入这个处理分支。
        logger.info(f"[chart] no codes date={date}")  # 记录运行日志，用于观察流程状态和排查问题。
        return 0  # 返回当前函数的处理结果或页面要渲染的结构。

    fetchable_date = _latest_fetchable_trade_date() # 设置 fetchable_date，保存后续处理需要使用的值。

    if date != fetchable_date:  # 判断 date != fetchable_date，决定是否进入这个处理分支。
        existing = 0 # 设置 existing，保存后续处理需要使用的值。
        for code in normalized_codes:  # 遍历数据集合，逐项执行同一套处理逻辑。
            for chart_type in CHART_TYPES:  # 遍历数据集合，逐项执行同一套处理逻辑。
                path = _snapshot_path(date, code, chart_type) # 设置 path，保存后续处理需要使用的值。
                if path.exists() and path.stat().st_size > 0:  # 判断 path.exists() and path.stat().st_size > 0，决定是否进入这个处理分支。
                    meta = _read_meta(path) # 设置 meta，保存后续处理需要使用的值。
                    if meta and meta.get("tradeDate") == date:  # 判断 meta and meta.get("tradeDate") == date，决定是否进入这个处理分支。
                        upsert_chart_snapshot_record( # 调用这行代码对应的处理能力，推进当前业务流程。
                            date=date, # 设置 date，保存后续处理需要使用的值。
                            code=code, # 设置 code，保存后续处理需要使用的值。
                            chart_type=chart_type, # 设置 chart_type，保存后续处理需要使用的值。
                            path=path, # 设置 path，保存后续处理需要使用的值。
                            source=str(meta.get("source", "cache")), # 设置 source，保存后续处理需要使用的值。
                            trade_date=str(meta.get("tradeDate", date)), # 设置 trade_date，保存后续处理需要使用的值。
                        )
                        existing += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
            f"[chart] historical date skip live download date={date} existing={existing}/{len(normalized_codes) * 2}" # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        return existing  # 返回当前函数的处理结果或页面要渲染的结构。

    saved = 0 # 设置 saved，保存后续处理需要使用的值。
    async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client: # 调用这行代码对应的处理能力，推进当前业务流程。
        for code in normalized_codes:  # 遍历数据集合，逐项执行同一套处理逻辑。
            for chart_type in ("min", "daily"):  # 遍历数据集合，逐项执行同一套处理逻辑。
                path = _snapshot_path(date, code, chart_type) # 设置 path，保存后续处理需要使用的值。
                if path.exists() and path.stat().st_size > 0:  # 判断 path.exists() and path.stat().st_size > 0，决定是否进入这个处理分支。
                    meta = _read_meta(path) # 设置 meta，保存后续处理需要使用的值。
                    upsert_chart_snapshot_record( # 调用这行代码对应的处理能力，推进当前业务流程。
                        date=date, # 设置 date，保存后续处理需要使用的值。
                        code=code, # 设置 code，保存后续处理需要使用的值。
                        chart_type=chart_type, # 设置 chart_type，保存后续处理需要使用的值。
                        path=path, # 设置 path，保存后续处理需要使用的值。
                        source=str(meta.get("source", "cache")) if meta else "cache", # 设置 source，保存后续处理需要使用的值。
                        trade_date=str(meta.get("tradeDate", date)) if meta else date, # 设置 trade_date，保存后续处理需要使用的值。
                    )
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                if await _download_chart(client, date, code, chart_type):  # 判断 await _download_chart(client, date, code, chart_type)，决定是否进入这个处理分支。
                    saved += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
                await asyncio.sleep(random.uniform(0.25, 0.8))  # 等待异步任务完成，再继续执行后面的逻辑。

    logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
        "[chart] collect done date=%s saved=%s targets=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        saved, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        len(normalized_codes), # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    return saved  # 返回当前函数的处理结果或页面要渲染的结构。
