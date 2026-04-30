"""
文件说明：盘中候选股服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import math  # 导入依赖模块或业务对象，供后续代码使用。
import time  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime  # 导入依赖模块或业务对象，供后续代码使用。
from decimal import Decimal, ROUND_HALF_UP  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Any  # 导入依赖模块或业务对象，供后续代码使用。

import akshare as ak  # 导入依赖模块或业务对象，供后续代码使用。
import pandas as pd  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, delete, select  # 导入依赖模块或业务对象，供后续代码使用。

from app import config as app_config  # 导入依赖模块或业务对象，供后续代码使用。
from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.responses import (  # 导入依赖模块或业务对象，供后续代码使用。
    IntradayAuctionOverviewResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    IntradayCandidateResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    IntradaySnapshotResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.models.tables import IntradayCandidate, IntradaySnapshot  # 导入依赖模块或业务对象，供后续代码使用。
from app.utils.date_utils import (  # 导入依赖模块或业务对象，供后续代码使用。
    is_intraday_session_window, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    is_trade_day, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    resolve_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)

logger = logging.getLogger("service.intraday") # 设置 logger，保存后续处理需要使用的值。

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

_live_refresh_lock = asyncio.Lock() # 设置 _live_refresh_lock，保存后续处理需要使用的值。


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


def _find_col(df: pd.DataFrame, candidates: list[str]) -> str | None:  # 定义 _find_col 函数，把这段可复用处理逻辑集中封装。
    for name in candidates:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if name in df.columns:  # 判断 name in df.columns，决定是否进入这个处理分支。
            return name  # 返回当前函数的处理结果或页面要渲染的结构。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


def _call_akshare_with_retries(  # 定义 _call_akshare_with_retries 函数，把这段可复用处理逻辑集中封装。
    fetcher, # 执行当前语句，完成该位置对应的数据处理或流程控制。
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
    providers = ( # 设置 providers，保存后续处理需要使用的值。
        ("sina", ak.stock_zh_a_spot, 1), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ("eastmoney", ak.stock_zh_a_spot_em, 2), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    last_exc: Exception | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for provider_name, fetcher, retries in providers:  # 遍历数据集合，逐项执行同一套处理逻辑。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            df = _call_akshare_with_retries(fetcher, retries=retries) # 设置 df，保存后续处理需要使用的值。
            if isinstance(df, pd.DataFrame) and not df.empty:  # 判断 isinstance(df, pd.DataFrame) and not df.empty，决定是否进入这个处理分支。
                if provider_name != "sina":  # 判断 provider_name != "sina"，决定是否进入这个处理分支。
                    logger.info("intraday spot provider switched provider=%s", provider_name)  # 记录运行日志，用于观察流程状态和排查问题。
                return df  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            last_exc = exc # 设置 last_exc，保存后续处理需要使用的值。
            logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                "intraday spot provider failed provider=%s error=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                provider_name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                exc, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
    if last_exc is not None:  # 判断 last_exc is not None，决定是否进入这个处理分支。
        raise last_exc  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    return pd.DataFrame()  # 返回当前函数的处理结果或页面要渲染的结构。


def _limit_pct_for_code(code: str) -> float:  # 定义 _limit_pct_for_code 函数，把这段可复用处理逻辑集中封装。
    if code.startswith(("300", "301", "688")):  # 判断 code.startswith(("300", "301", "688"))，决定是否进入这个处理分支。
        return 20.0  # 返回当前函数的处理结果或页面要渲染的结构。
    if code.startswith(("4", "8")):  # 判断 code.startswith(("4", "8"))，决定是否进入这个处理分支。
        return 30.0  # 返回当前函数的处理结果或页面要渲染的结构。
    return 10.0  # 返回当前函数的处理结果或页面要渲染的结构。


def _round_price(value: float) -> float:  # 定义 _round_price 函数，把这段可复用处理逻辑集中封装。
    if value <= 0:  # 判断 value <= 0，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_symbol(raw_code: str) -> str:  # 定义 _normalize_symbol 函数，把这段可复用处理逻辑集中封装。
    code = (raw_code or "").strip().lower() # 设置 code，保存后续处理需要使用的值。
    if code.startswith(("sh", "sz", "bj")):  # 判断 code.startswith(("sh", "sz", "bj"))，决定是否进入这个处理分支。
        code = code[2:] # 设置 code，保存后续处理需要使用的值。
    if not code.isdigit():  # 判断 not code.isdigit()，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    if len(code) < 6:  # 判断 len(code) < 6，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    return code[-6:]  # 返回当前函数的处理结果或页面要渲染的结构。


def _pick_signal(  # 定义 _pick_signal 函数，把这段可复用处理逻辑集中封装。
    *,
    at_limit_now: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    hit_limit_up: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    open_pct: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    distance_to_limit: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_pct: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if at_limit_now:  # 判断 at_limit_now，决定是否进入这个处理分支。
        return "\u5c01\u677f\u4e2d"  # 返回当前函数的处理结果或页面要渲染的结构。
    if hit_limit_up:  # 判断 hit_limit_up，决定是否进入这个处理分支。
        return "\u51b2\u677f\u56de\u843d"  # 返回当前函数的处理结果或页面要渲染的结构。
    if open_pct >= limit_pct - 0.8:  # 判断 open_pct >= limit_pct - 0.8，决定是否进入这个处理分支。
        return "\u7ade\u4ef7\u5f3a\u52bf"  # 返回当前函数的处理结果或页面要渲染的结构。
    if distance_to_limit <= 1:  # 判断 distance_to_limit <= 1，决定是否进入这个处理分支。
        return "\u51c6\u6da8\u505c"  # 返回当前函数的处理结果或页面要渲染的结构。
    if distance_to_limit <= 2.5:  # 判断 distance_to_limit <= 2.5，决定是否进入这个处理分支。
        return "\u8fd1\u7aef\u5019\u9009"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "\u653e\u91cf\u4e0a\u653b"  # 返回当前函数的处理结果或页面要渲染的结构。


def _score_candidate(  # 定义 _score_candidate 函数，把这段可复用处理逻辑集中封装。
    *,
    distance_to_limit: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    open_pct: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    turnover: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    amount: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    hit_limit_up: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    at_limit_now: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_pct: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> float: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    score = 100.0 # 设置 score，保存后续处理需要使用的值。
    score -= min(distance_to_limit * 18.0, 70.0) # 调用这行代码对应的处理能力，推进当前业务流程。
    score += max(min(open_pct, limit_pct), 0.0) * 1.2 # 调用这行代码对应的处理能力，推进当前业务流程。
    score += min(turnover, 30.0) * 0.9 # 调用这行代码对应的处理能力，推进当前业务流程。
    score += min(amount / 1e8, 60.0) * 0.7 # 调用这行代码对应的处理能力，推进当前业务流程。
    if hit_limit_up:  # 判断 hit_limit_up，决定是否进入这个处理分支。
        score += 10.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if at_limit_now:  # 判断 at_limit_now，决定是否进入这个处理分支。
        score += 12.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return round(max(0.0, min(score, 200.0)), 2)  # 返回当前函数的处理结果或页面要渲染的结构。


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


def _empty_response(  # 定义 _empty_response 函数，把这段可复用处理逻辑集中封装。
    requested_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    actual_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    market_open: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stale: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> IntradaySnapshotResponse: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return IntradaySnapshotResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        requested_date=requested_date, # 设置 requested_date，保存后续处理需要使用的值。
        actual_date=actual_date, # 设置 actual_date，保存后续处理需要使用的值。
        snapshot_time="", # 设置 snapshot_time，保存后续处理需要使用的值。
        market_open=market_open, # 设置 market_open，保存后续处理需要使用的值。
        stale=stale, # 设置 stale，保存后续处理需要使用的值。
        candidates=[], # 设置 candidates，保存后续处理需要使用的值。
        auction_overview=IntradayAuctionOverviewResponse(), # 设置 auction_overview，保存后续处理需要使用的值。
    )


def _read_cached(  # 定义 _read_cached 函数，把这段可复用处理逻辑集中封装。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[IntradaySnapshot | None, list[IntradayCandidate]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    meta = session.get(IntradaySnapshot, date) # 设置 meta，保存后续处理需要使用的值。
    rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(IntradayCandidate)  # 执行数据库查询，读取后续接口或计算需要的数据。
        .where(IntradayCandidate.date == date) # 调用这行代码对应的处理能力，推进当前业务流程。
        .order_by( # 调用这行代码对应的处理能力，推进当前业务流程。
            IntradayCandidate.candidate_score.desc(), # 调用这行代码对应的处理能力，推进当前业务流程。
            IntradayCandidate.amount.desc(), # 调用这行代码对应的处理能力，推进当前业务流程。
        )
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    return meta, rows  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_response_from_cache(  # 定义 _build_response_from_cache 函数，把这段可复用处理逻辑集中封装。
    *,
    requested_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    actual_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    meta: IntradaySnapshot | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    rows: list[IntradayCandidate], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market_open: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> IntradaySnapshotResponse: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not meta and not rows:  # 判断 not meta and not rows，决定是否进入这个处理分支。
        return _empty_response(  # 返回当前函数的处理结果或页面要渲染的结构。
            requested_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            actual_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            market_open=market_open, # 设置 market_open，保存后续处理需要使用的值。
            stale=True, # 设置 stale，保存后续处理需要使用的值。
        )

    candidates = [ # 设置 candidates，保存后续处理需要使用的值。
        IntradayCandidateResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
            code=row.code, # 设置 code，保存后续处理需要使用的值。
            name=row.name, # 设置 name，保存后续处理需要使用的值。
            snapshot_time=row.snapshot_time, # 设置 snapshot_time，保存后续处理需要使用的值。
            latest_price=row.latest_price, # 设置 latest_price，保存后续处理需要使用的值。
            pct_change=row.pct_change, # 设置 pct_change，保存后续处理需要使用的值。
            open_pct=row.open_pct, # 设置 open_pct，保存后续处理需要使用的值。
            high_pct=row.high_pct, # 设置 high_pct，保存后续处理需要使用的值。
            turnover=row.turnover, # 设置 turnover，保存后续处理需要使用的值。
            amount=row.amount, # 设置 amount，保存后续处理需要使用的值。
            volume=row.volume, # 设置 volume，保存后续处理需要使用的值。
            limit_up_price=row.limit_up_price, # 设置 limit_up_price，保存后续处理需要使用的值。
            distance_to_limit=row.distance_to_limit, # 设置 distance_to_limit，保存后续处理需要使用的值。
            hit_limit_up=row.hit_limit_up, # 设置 hit_limit_up，保存后续处理需要使用的值。
            candidate_score=row.candidate_score, # 设置 candidate_score，保存后续处理需要使用的值。
            signal=row.signal, # 设置 signal，保存后续处理需要使用的值。
            auction_price=row.auction_price, # 设置 auction_price，保存后续处理需要使用的值。
            auction_amount=row.auction_amount, # 设置 auction_amount，保存后续处理需要使用的值。
            auction_volume=row.auction_volume, # 设置 auction_volume，保存后续处理需要使用的值。
            auction_at_limit=row.auction_at_limit, # 设置 auction_at_limit，保存后续处理需要使用的值。
            auction_time=row.auction_time, # 设置 auction_time，保存后续处理需要使用的值。
        )
        for row in rows  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]

    snapshot_time = meta.snapshot_time if meta else (rows[0].snapshot_time if rows else "") # 设置 snapshot_time，保存后续处理需要使用的值。
    overview = IntradayAuctionOverviewResponse( # 设置 overview，保存后续处理需要使用的值。
        total_candidates=meta.total_candidates if meta else len(rows), # 设置 total_candidates，保存后续处理需要使用的值。
        at_limit_count=meta.at_limit_count if meta else sum(1 for item in rows if item.distance_to_limit <= 0.1), # 设置 at_limit_count，保存后续处理需要使用的值。
        hit_limit_count=meta.hit_limit_count if meta else sum(1 for item in rows if item.hit_limit_up), # 设置 hit_limit_count，保存后续处理需要使用的值。
        auction_limit_count=meta.auction_limit_count if meta else sum(1 for item in rows if item.auction_at_limit), # 设置 auction_limit_count，保存后续处理需要使用的值。
        max_auction_amount=meta.max_auction_amount if meta else 0.0, # 设置 max_auction_amount，保存后续处理需要使用的值。
        max_auction_code=meta.max_auction_code if meta else "", # 设置 max_auction_code，保存后续处理需要使用的值。
        max_auction_name=meta.max_auction_name if meta else "", # 设置 max_auction_name，保存后续处理需要使用的值。
    )

    stale = _is_snapshot_stale(snapshot_time) # 设置 stale，保存后续处理需要使用的值。
    if not market_open:  # 判断 not market_open，决定是否进入这个处理分支。
        stale = stale or actual_date == datetime.now().strftime("%Y-%m-%d") # 调用这行代码对应的处理能力，推进当前业务流程。

    return IntradaySnapshotResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        requested_date=requested_date, # 设置 requested_date，保存后续处理需要使用的值。
        actual_date=actual_date, # 设置 actual_date，保存后续处理需要使用的值。
        snapshot_time=snapshot_time, # 设置 snapshot_time，保存后续处理需要使用的值。
        market_open=market_open, # 设置 market_open，保存后续处理需要使用的值。
        stale=stale, # 设置 stale，保存后续处理需要使用的值。
        candidates=candidates, # 设置 candidates，保存后续处理需要使用的值。
        auction_overview=overview, # 设置 auction_overview，保存后续处理需要使用的值。
    )


def _fetch_auction_metrics(  # 定义 _fetch_auction_metrics 函数，把这段可复用处理逻辑集中封装。
    *,
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_up_price: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, float | str | bool]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        df = ak.stock_zh_a_hist_pre_min_em( # 设置 df，保存后续处理需要使用的值。
            symbol=code, # 设置 symbol，保存后续处理需要使用的值。
            start_time="09:15:00", # 设置 start_time，保存后续处理需要使用的值。
            end_time="09:30:00", # 设置 end_time，保存后续处理需要使用的值。
        )
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.debug("auction fetch failed code=%s error=%s", code, exc)  # 记录运行日志，用于观察流程状态和排查问题。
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

    work["__amount"] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        work[amount_col].map(_safe_float) if amount_col else 0.0 # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    work["__volume"] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        work[volume_col].map(_safe_float) if volume_col else 0.0 # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    work["__price"] = work[close_col].map(_safe_float) # 调用这行代码对应的处理能力，推进当前业务流程。

    if work.empty:  # 判断 work.empty，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    auction_window = work[ # 设置 auction_window，保存后续处理需要使用的值。
        work["__ts"].dt.strftime("%H:%M").isin({"09:24", "09:25", "09:26", "09:27"}) # 调用这行代码对应的处理能力，推进当前业务流程。
    ]
    source = auction_window if not auction_window.empty else work.tail(5) # 设置 source，保存后续处理需要使用的值。
    if source.empty:  # 判断 source.empty，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    picked = source.loc[source["__amount"].idxmax()] # 设置 picked，保存后续处理需要使用的值。
    auction_price = _safe_float(picked.get("__price")) # 设置 auction_price，保存后续处理需要使用的值。
    auction_amount = _safe_float(picked.get("__amount")) # 设置 auction_amount，保存后续处理需要使用的值。
    auction_volume = _safe_float(picked.get("__volume")) # 设置 auction_volume，保存后续处理需要使用的值。
    auction_time = picked["__ts"].strftime("%H:%M") # 设置 auction_time，保存后续处理需要使用的值。
    auction_at_limit = bool( # 设置 auction_at_limit，保存后续处理需要使用的值。
        limit_up_price > 0 and auction_price >= (limit_up_price * 0.999) # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "auction_price": round(auction_price, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
        "auction_amount": round(auction_amount, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
        "auction_volume": round(auction_volume, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
        "auction_at_limit": auction_at_limit, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "auction_time": auction_time, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _collect_live_intraday_sync(  # 定义 _collect_live_intraday_sync 函数，把这段可复用处理逻辑集中封装。
    *,
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    candidate_limit: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[str, bool, list[dict[str, Any]], dict[str, Any]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    snapshot_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S") # 设置 snapshot_time，保存后续处理需要使用的值。
    market_open = is_trade_day(trade_date) and is_intraday_session_window() # 设置 market_open，保存后续处理需要使用的值。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        spot_df = _fetch_live_spot_dataframe() # 设置 spot_df，保存后续处理需要使用的值。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.error("intraday spot fetch failed date=%s error=%s", trade_date, exc)  # 记录运行日志，用于观察流程状态和排查问题。
        raise # 执行当前语句，完成该位置对应的数据处理或流程控制。

    if spot_df is None or spot_df.empty:  # 判断 spot_df is None or spot_df.empty，决定是否进入这个处理分支。
        return snapshot_time, market_open, [], {  # 返回当前函数的处理结果或页面要渲染的结构。
            "total_candidates": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "at_limit_count": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "hit_limit_count": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "auction_limit_count": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "max_auction_amount": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "max_auction_code": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "max_auction_name": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }

    code_col = _find_col(spot_df, [CN_CODE, "code"]) # 设置 code_col，保存后续处理需要使用的值。
    name_col = _find_col(spot_df, [CN_NAME, "name"]) # 设置 name_col，保存后续处理需要使用的值。
    last_col = _find_col(spot_df, [CN_LAST, "latest", "price"]) # 设置 last_col，保存后续处理需要使用的值。
    pct_col = _find_col(spot_df, [CN_PCT, "pct_chg"]) # 设置 pct_col，保存后续处理需要使用的值。
    open_col = _find_col(spot_df, [CN_OPEN, "open"]) # 设置 open_col，保存后续处理需要使用的值。
    high_col = _find_col(spot_df, [CN_HIGH, "high"]) # 设置 high_col，保存后续处理需要使用的值。
    pre_col = _find_col(spot_df, [CN_PRE_CLOSE, "pre_close"]) # 设置 pre_col，保存后续处理需要使用的值。
    turnover_col = _find_col(spot_df, [CN_TURNOVER, "turnover"]) # 设置 turnover_col，保存后续处理需要使用的值。
    amount_col = _find_col(spot_df, [CN_AMOUNT, "amount"]) # 设置 amount_col，保存后续处理需要使用的值。
    volume_col = _find_col(spot_df, [CN_VOLUME, "volume"]) # 设置 volume_col，保存后续处理需要使用的值。

    if not code_col or not name_col or not last_col or not pre_col:  # 判断 not code_col or not name_col or not last_col or not pre_col，决定是否进入这个处理分支。
        logger.warning("intraday spot columns unexpected: %s", list(spot_df.columns))  # 记录运行日志，用于观察流程状态和排查问题。
        return snapshot_time, market_open, [], {  # 返回当前函数的处理结果或页面要渲染的结构。
            "total_candidates": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "at_limit_count": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "hit_limit_count": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "auction_limit_count": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "max_auction_amount": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "max_auction_code": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "max_auction_name": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }

    candidates: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for _, row in spot_df.iterrows():  # 遍历数据集合，逐项执行同一套处理逻辑。
        code = _normalize_symbol(str(row.get(code_col, ""))) # 设置 code，保存后续处理需要使用的值。
        if not code:  # 判断 not code，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

        latest_price = _safe_float(row.get(last_col)) # 设置 latest_price，保存后续处理需要使用的值。
        pre_close = _safe_float(row.get(pre_col)) # 设置 pre_close，保存后续处理需要使用的值。
        open_price = _safe_float(row.get(open_col)) if open_col else 0.0 # 设置 open_price，保存后续处理需要使用的值。
        high_price = _safe_float(row.get(high_col)) if high_col else 0.0 # 设置 high_price，保存后续处理需要使用的值。
        if latest_price <= 0 or pre_close <= 0:  # 判断 latest_price <= 0 or pre_close <= 0，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

        limit_pct = _limit_pct_for_code(code) # 设置 limit_pct，保存后续处理需要使用的值。
        limit_up_price = _round_price(pre_close * (1 + limit_pct / 100.0)) # 设置 limit_up_price，保存后续处理需要使用的值。
        if limit_up_price <= 0:  # 判断 limit_up_price <= 0，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

        pct_change = _safe_float( # 设置 pct_change，保存后续处理需要使用的值。
            row.get(pct_col), # 调用这行代码对应的处理能力，推进当前业务流程。
            ((latest_price / pre_close) - 1) * 100.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        open_pct = ((open_price / pre_close) - 1) * 100.0 if open_price > 0 else 0.0 # 设置 open_pct，保存后续处理需要使用的值。
        high_pct = ((high_price / pre_close) - 1) * 100.0 if high_price > 0 else 0.0 # 设置 high_pct，保存后续处理需要使用的值。
        turnover = _safe_float(row.get(turnover_col)) if turnover_col else 0.0 # 设置 turnover，保存后续处理需要使用的值。
        amount = _safe_float(row.get(amount_col)) if amount_col else 0.0 # 设置 amount，保存后续处理需要使用的值。
        volume = _safe_float(row.get(volume_col)) if volume_col else 0.0 # 设置 volume，保存后续处理需要使用的值。

        distance_to_limit = max( # 设置 distance_to_limit，保存后续处理需要使用的值。
            0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            round(((limit_up_price - latest_price) / limit_up_price) * 100.0, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        hit_limit_up = high_price >= (limit_up_price * 0.999) # 设置 hit_limit_up，保存后续处理需要使用的值。
        at_limit_now = latest_price >= (limit_up_price * 0.999) # 设置 at_limit_now，保存后续处理需要使用的值。
        near_limit = distance_to_limit <= 2.8 or pct_change >= (limit_pct - 2.8) # 设置 near_limit，保存后续处理需要使用的值。
        strong_auction = open_pct >= (limit_pct - 0.8) # 设置 strong_auction，保存后续处理需要使用的值。

        if not (near_limit or hit_limit_up or at_limit_now or strong_auction):  # 判断 not (near_limit or hit_limit_up or at_limit_now or strong_auction)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

        score = _score_candidate( # 设置 score，保存后续处理需要使用的值。
            distance_to_limit=distance_to_limit, # 设置 distance_to_limit，保存后续处理需要使用的值。
            open_pct=open_pct, # 设置 open_pct，保存后续处理需要使用的值。
            turnover=turnover, # 设置 turnover，保存后续处理需要使用的值。
            amount=amount, # 设置 amount，保存后续处理需要使用的值。
            hit_limit_up=hit_limit_up, # 设置 hit_limit_up，保存后续处理需要使用的值。
            at_limit_now=at_limit_now, # 设置 at_limit_now，保存后续处理需要使用的值。
            limit_pct=limit_pct, # 设置 limit_pct，保存后续处理需要使用的值。
        )
        signal = _pick_signal( # 设置 signal，保存后续处理需要使用的值。
            at_limit_now=at_limit_now, # 设置 at_limit_now，保存后续处理需要使用的值。
            hit_limit_up=hit_limit_up, # 设置 hit_limit_up，保存后续处理需要使用的值。
            open_pct=open_pct, # 设置 open_pct，保存后续处理需要使用的值。
            distance_to_limit=distance_to_limit, # 设置 distance_to_limit，保存后续处理需要使用的值。
            limit_pct=limit_pct, # 设置 limit_pct，保存后续处理需要使用的值。
        )

        candidates.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "code": code, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "name": str(row.get(name_col, "")).strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "snapshot_time": snapshot_time, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "latest_price": round(latest_price, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                "pct_change": round(pct_change, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                "open_pct": round(open_pct, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                "high_pct": round(high_pct, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                "turnover": round(turnover, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                "amount": round(amount, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                "volume": round(volume, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                "limit_up_price": limit_up_price, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "distance_to_limit": distance_to_limit, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "hit_limit_up": bool(hit_limit_up), # 调用这行代码对应的处理能力，推进当前业务流程。
                "candidate_score": score, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "signal": signal, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "auction_price": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "auction_amount": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "auction_volume": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "auction_at_limit": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "auction_time": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )

    candidates.sort( # 调用这行代码对应的处理能力，推进当前业务流程。
        key=lambda item: ( # 设置 key，保存后续处理需要使用的值。
            -float(item["candidate_score"]), # 调用这行代码对应的处理能力，推进当前业务流程。
            -float(item["amount"]), # 调用这行代码对应的处理能力，推进当前业务流程。
            float(item["distance_to_limit"]), # 调用这行代码对应的处理能力，推进当前业务流程。
        )
    )
    candidates = candidates[:candidate_limit] # 设置 candidates，保存后续处理需要使用的值。

    auction_symbol_limit = min( # 设置 auction_symbol_limit，保存后续处理需要使用的值。
        app_config.INTRADAY_AUCTION_SYMBOL_LIMIT, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        len(candidates), # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    for item in candidates[:auction_symbol_limit]:  # 遍历数据集合，逐项执行同一套处理逻辑。
        metrics = _fetch_auction_metrics( # 设置 metrics，保存后续处理需要使用的值。
            code=str(item["code"]), # 设置 code，保存后续处理需要使用的值。
            limit_up_price=float(item["limit_up_price"]), # 设置 limit_up_price，保存后续处理需要使用的值。
            trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
        )
        if metrics:  # 判断 metrics，决定是否进入这个处理分支。
            item.update(metrics) # 调用这行代码对应的处理能力，推进当前业务流程。
        time.sleep(0.2) # 调用这行代码对应的处理能力，推进当前业务流程。

    at_limit_count = sum(1 for item in candidates if float(item["distance_to_limit"]) <= 0.1) # 设置 at_limit_count，保存后续处理需要使用的值。
    hit_limit_count = sum(1 for item in candidates if bool(item["hit_limit_up"])) # 设置 hit_limit_count，保存后续处理需要使用的值。
    auction_limit_count = sum(1 for item in candidates if bool(item["auction_at_limit"])) # 设置 auction_limit_count，保存后续处理需要使用的值。

    max_auction = max(candidates, key=lambda item: float(item["auction_amount"]), default=None) # 设置 max_auction，保存后续处理需要使用的值。
    overview = { # 设置 overview，保存后续处理需要使用的值。
        "total_candidates": len(candidates), # 调用这行代码对应的处理能力，推进当前业务流程。
        "at_limit_count": at_limit_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "hit_limit_count": hit_limit_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "auction_limit_count": auction_limit_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "max_auction_amount": round(float(max_auction["auction_amount"]), 2) if max_auction else 0.0, # 调用这行代码对应的处理能力，推进当前业务流程。
        "max_auction_code": str(max_auction["code"]) if max_auction else "", # 调用这行代码对应的处理能力，推进当前业务流程。
        "max_auction_name": str(max_auction["name"]) if max_auction else "", # 调用这行代码对应的处理能力，推进当前业务流程。
    }
    return snapshot_time, market_open, candidates, overview  # 返回当前函数的处理结果或页面要渲染的结构。


def _persist_snapshot(  # 定义 _persist_snapshot 函数，把这段可复用处理逻辑集中封装。
    *,
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    snapshot_time: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market_open: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    candidates: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    overview: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        session.exec(delete(IntradayCandidate).where(IntradayCandidate.date == trade_date))  # 执行数据库查询，读取后续接口或计算需要的数据。
        session.exec(delete(IntradaySnapshot).where(IntradaySnapshot.date == trade_date))  # 执行数据库查询，读取后续接口或计算需要的数据。

        for item in candidates:  # 遍历数据集合，逐项执行同一套处理逻辑。
            session.add(IntradayCandidate(date=trade_date, **item))  # 把数据对象加入数据库会话，准备后续提交保存。

        session.add(  # 把数据对象加入数据库会话，准备后续提交保存。
            IntradaySnapshot( # 调用这行代码对应的处理能力，推进当前业务流程。
                date=trade_date, # 设置 date，保存后续处理需要使用的值。
                snapshot_time=snapshot_time, # 设置 snapshot_time，保存后续处理需要使用的值。
                market_open=market_open, # 设置 market_open，保存后续处理需要使用的值。
                total_candidates=int(overview.get("total_candidates", 0)), # 设置 total_candidates，保存后续处理需要使用的值。
                at_limit_count=int(overview.get("at_limit_count", 0)), # 设置 at_limit_count，保存后续处理需要使用的值。
                hit_limit_count=int(overview.get("hit_limit_count", 0)), # 设置 hit_limit_count，保存后续处理需要使用的值。
                auction_limit_count=int(overview.get("auction_limit_count", 0)), # 设置 auction_limit_count，保存后续处理需要使用的值。
                max_auction_amount=float(overview.get("max_auction_amount", 0.0)), # 设置 max_auction_amount，保存后续处理需要使用的值。
                max_auction_code=str(overview.get("max_auction_code", "")), # 设置 max_auction_code，保存后续处理需要使用的值。
                max_auction_name=str(overview.get("max_auction_name", "")), # 设置 max_auction_name，保存后续处理需要使用的值。
            )
        )
        session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。


async def refresh_intraday_snapshot(  # 定义 refresh_intraday_snapshot 函数，把这段可复用处理逻辑集中封装。
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    limit: int | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> IntradaySnapshotResponse: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Fetch live intraday candidate pool and persist snapshot."""
    candidate_limit = limit or app_config.INTRADAY_CANDIDATE_LIMIT # 设置 candidate_limit，保存后续处理需要使用的值。
    candidate_limit = max(5, min(candidate_limit, 120)) # 设置 candidate_limit，保存后续处理需要使用的值。

    async with _live_refresh_lock: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        snapshot_time, market_open, candidates, overview = await asyncio.to_thread( # 等待异步调用完成，再继续处理返回数据。
            _collect_live_intraday_sync, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            trade_date=date, # 设置 trade_date，保存后续处理需要使用的值。
            candidate_limit=candidate_limit, # 设置 candidate_limit，保存后续处理需要使用的值。
        )
        _persist_snapshot( # 调用这行代码对应的处理能力，推进当前业务流程。
            trade_date=date, # 设置 trade_date，保存后续处理需要使用的值。
            snapshot_time=snapshot_time, # 设置 snapshot_time，保存后续处理需要使用的值。
            market_open=market_open, # 设置 market_open，保存后续处理需要使用的值。
            candidates=candidates, # 设置 candidates，保存后续处理需要使用的值。
            overview=overview, # 设置 overview，保存后续处理需要使用的值。
        )

    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        meta, rows = _read_cached(session, date) # 调用这行代码对应的处理能力，推进当前业务流程。
        return _build_response_from_cache(  # 返回当前函数的处理结果或页面要渲染的结构。
            requested_date=date, # 设置 requested_date，保存后续处理需要使用的值。
            actual_date=date, # 设置 actual_date，保存后续处理需要使用的值。
            meta=meta, # 设置 meta，保存后续处理需要使用的值。
            rows=rows, # 设置 rows，保存后续处理需要使用的值。
            market_open=bool(meta.market_open if meta else market_open), # 设置 market_open，保存后续处理需要使用的值。
        )


async def build_intraday_snapshot(  # 定义 build_intraday_snapshot 函数，把这段可复用处理逻辑集中封装。
    *,
    requested_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    force: bool = False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit: int | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> IntradaySnapshotResponse: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Build intraday snapshot from cache, with optional live refresh."""
    req_date, actual_date = resolve_date(requested_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    today = datetime.now().strftime("%Y-%m-%d") # 设置 today，保存后续处理需要使用的值。
    market_open = is_trade_day(today) and is_intraday_session_window() # 设置 market_open，保存后续处理需要使用的值。

    if actual_date == today:  # 判断 actual_date == today，决定是否进入这个处理分支。
        meta, rows = _read_cached(session, actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        should_refresh = False # 设置 should_refresh，保存后续处理需要使用的值。

        if force:  # 判断 force，决定是否进入这个处理分支。
            should_refresh = True # 设置 should_refresh，保存后续处理需要使用的值。
        elif market_open:  # 判断 market_open，决定是否进入这个处理分支。
            should_refresh = (meta is None) or _is_snapshot_stale(meta.snapshot_time) # 设置 should_refresh，保存后续处理需要使用的值。

        if should_refresh:  # 判断 should_refresh，决定是否进入这个处理分支。
            try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                live = await refresh_intraday_snapshot( # 设置 live，保存后续处理需要使用的值。
                    actual_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    limit=limit, # 设置 limit，保存后续处理需要使用的值。
                )
                live.requested_date = req_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
                live.actual_date = actual_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
                return live  # 返回当前函数的处理结果或页面要渲染的结构。
            except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                    "intraday refresh failed requested=%s actual=%s error=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    req_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    actual_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    exc, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                )

        return _build_response_from_cache(  # 返回当前函数的处理结果或页面要渲染的结构。
            requested_date=req_date, # 设置 requested_date，保存后续处理需要使用的值。
            actual_date=actual_date, # 设置 actual_date，保存后续处理需要使用的值。
            meta=meta, # 设置 meta，保存后续处理需要使用的值。
            rows=rows, # 设置 rows，保存后续处理需要使用的值。
            market_open=market_open, # 设置 market_open，保存后续处理需要使用的值。
        )

    meta, rows = _read_cached(session, actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    return _build_response_from_cache(  # 返回当前函数的处理结果或页面要渲染的结构。
        requested_date=req_date, # 设置 requested_date，保存后续处理需要使用的值。
        actual_date=actual_date, # 设置 actual_date，保存后续处理需要使用的值。
        meta=meta, # 设置 meta，保存后续处理需要使用的值。
        rows=rows, # 设置 rows，保存后续处理需要使用的值。
        market_open=False, # 设置 market_open，保存后续处理需要使用的值。
    )


async def refresh_today_intraday_snapshot_if_needed() -> IntradaySnapshotResponse | None:  # 定义 refresh_today_intraday_snapshot_if_needed 函数，把这段可复用处理逻辑集中封装。
    """Refresh today's intraday snapshot when market is open."""
    today = datetime.now().strftime("%Y-%m-%d") # 设置 today，保存后续处理需要使用的值。
    if not is_trade_day(today):  # 判断 not is_trade_day(today)，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    if not is_intraday_session_window():  # 判断 not is_intraday_session_window()，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    return await refresh_intraday_snapshot(today)  # 返回当前函数的处理结果或页面要渲染的结构。
