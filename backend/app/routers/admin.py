"""
文件说明：管理后台接口路由。
作用：定义 FastAPI 路由函数，接收前端请求并调用服务层返回业务数据。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import os  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime, timedelta  # 导入依赖模块或业务对象，供后续代码使用。

from fastapi import APIRouter, Depends, HTTPException, Query  # 导入依赖模块或业务对象，供后续代码使用。
from sqlalchemy import func  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, delete, select  # 导入依赖模块或业务对象，供后续代码使用。

from app.config import (  # 导入依赖模块或业务对象，供后续代码使用。
    DB_PATH, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ENABLE_CHART_SNAPSHOT_SYNC, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ENABLE_BACKGROUND_JOBS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ENABLE_DABANKE_ENRICH_SYNC, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ENABLE_INTRADAY_SYNC, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    INTRADAY_SYNC_INTERVAL_SECONDS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    SYNC_HOUR, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    SYNC_MINUTE, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    SYNC_RETRY_INTERVAL_MINUTES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.database import get_session  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.responses import (  # 导入依赖模块或业务对象，供后续代码使用。
    AdminBatchSyncItemResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    AdminBatchSyncResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    AdminCacheStatusItemResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    AdminCacheStatusResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    AdminExternalWindStatusResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    AdminStatusResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    AdminSyncLogResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    AdminSyncLogsResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    AdminTavilyDiagnosticResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    AdminTavilyUsageResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ApiResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.models.tables import (  # 导入依赖模块或业务对象，供后续代码使用。
    AuctionSnapshotCache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ChartSnapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyFried, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyLimitUp, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyMarket, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyPromotion, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailySector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonSeat, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonSector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonTiger, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ExternalWindSnapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    IntradayCandidate, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    IntradaySnapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    MarketNews, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    NewsNowCache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    StockDiagnosisCache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    StockThemeAnalysisCache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    SyncLog, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    TradeCalendar, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.utils.date_utils import (  # 导入依赖模块或业务对象，供后续代码使用。
    get_intraday_session_windows, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    get_last_sync_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    get_trade_calendar_status, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    is_intraday_session_window, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)

logger = logging.getLogger("admin") # 设置 logger，保存后续处理需要使用的值。

router = APIRouter(prefix="/api/admin", tags=["admin"]) # 设置 router，保存后续处理需要使用的值。

_SYNC_BACKLOG_MAX_TRADE_DAYS = 0 # 设置 _SYNC_BACKLOG_MAX_TRADE_DAYS，保存后续处理需要使用的值。
_SYNC_BACKLOG_MIN_START_DATE = "2026-03-01" # 设置 _SYNC_BACKLOG_MIN_START_DATE，保存后续处理需要使用的值。


def _tracked_sync_start_date(session: Session) -> str | None:  # 定义 _tracked_sync_start_date 函数，把这段可复用处理逻辑集中封装。
    candidates = [ # 设置 candidates，保存后续处理需要使用的值。
        session.exec(select(func.min(SyncLog.date))).one(),  # 执行数据库查询，读取后续接口或计算需要的数据。
        session.exec(select(func.min(DailyLimitUp.date))).one(),  # 执行数据库查询，读取后续接口或计算需要的数据。
    ]
    normalized = sorted(str(value) for value in candidates if value) # 设置 normalized，保存后续处理需要使用的值。
    tracked_start_date = normalized[-1] if normalized else _SYNC_BACKLOG_MIN_START_DATE # 设置 tracked_start_date，保存后续处理需要使用的值。
    return max(tracked_start_date, _SYNC_BACKLOG_MIN_START_DATE)  # 返回当前函数的处理结果或页面要渲染的结构。


def _open_trade_dates(  # 定义 _open_trade_dates 函数，把这段可复用处理逻辑集中封装。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    start_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    end_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return list(  # 返回当前函数的处理结果或页面要渲染的结构。
        session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(TradeCalendar.date)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(TradeCalendar.is_open == True)  # noqa: E712
            .where(TradeCalendar.date >= start_date) # 调用这行代码对应的处理能力，推进当前业务流程。
            .where(TradeCalendar.date <= end_date) # 调用这行代码对应的处理能力，推进当前业务流程。
            .order_by(TradeCalendar.date) # 调用这行代码对应的处理能力，推进当前业务流程。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    )


def _build_sync_backlog(  # 定义 _build_sync_backlog 函数，把这段可复用处理逻辑集中封装。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    target_end_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, str | int | list[str] | None]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    from app.services.sync import get_incomplete_trade_dates  # 导入依赖模块或业务对象，供后续代码使用。

    tracked_start_date = _tracked_sync_start_date(session) # 设置 tracked_start_date，保存后续处理需要使用的值。
    if not tracked_start_date:  # 判断 not tracked_start_date，决定是否进入这个处理分支。
        return {  # 返回当前函数的处理结果或页面要渲染的结构。
            "trackedStartDate": None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "targetEndDate": target_end_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "trackedTradeDays": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "syncedTradeDays": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "missingTradeDays": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "missingDates": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }

    trade_dates = _open_trade_dates( # 设置 trade_dates，保存后续处理需要使用的值。
        session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        start_date=tracked_start_date, # 设置 start_date，保存后续处理需要使用的值。
        end_date=target_end_date, # 设置 end_date，保存后续处理需要使用的值。
    )
    if _SYNC_BACKLOG_MAX_TRADE_DAYS > 0:  # 判断 _SYNC_BACKLOG_MAX_TRADE_DAYS > 0，决定是否进入这个处理分支。
        trade_dates = trade_dates[-_SYNC_BACKLOG_MAX_TRADE_DAYS :] # 设置 trade_dates，保存后续处理需要使用的值。
    scoped_start_date = trade_dates[0] if trade_dates else tracked_start_date # 设置 scoped_start_date，保存后续处理需要使用的值。
    dates_with_logs = set( # 设置 dates_with_logs，保存后续处理需要使用的值。
        session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(SyncLog.date)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(SyncLog.date >= scoped_start_date) # 调用这行代码对应的处理能力，推进当前业务流程。
            .where(SyncLog.date <= target_end_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    missing_dates = get_incomplete_trade_dates(session, sorted(dates_with_logs)) # 设置 missing_dates，保存后续处理需要使用的值。
    missing_set = set(missing_dates) # 设置 missing_set，保存后续处理需要使用的值。

    for date in trade_dates:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if date in dates_with_logs:  # 判断 date in dates_with_logs，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        has_market_row = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyMarket.date).where(DailyMarket.date == date).limit(1)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).first() # 调用这行代码对应的处理能力，推进当前业务流程。
        has_limitup_row = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyLimitUp.id).where(DailyLimitUp.date == date).limit(1)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).first() # 调用这行代码对应的处理能力，推进当前业务流程。
        if not has_market_row and not has_limitup_row:  # 判断 not has_market_row and not has_limitup_row，决定是否进入这个处理分支。
            missing_set.add(date) # 调用这行代码对应的处理能力，推进当前业务流程。

    missing_dates = sorted(missing_set) # 设置 missing_dates，保存后续处理需要使用的值。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "trackedStartDate": scoped_start_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "targetEndDate": target_end_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "trackedTradeDays": len(trade_dates), # 调用这行代码对应的处理能力，推进当前业务流程。
        "syncedTradeDays": max(0, len(trade_dates) - len(missing_dates)), # 调用这行代码对应的处理能力，推进当前业务流程。
        "missingTradeDays": len(missing_dates), # 调用这行代码对应的处理能力，推进当前业务流程。
        "missingDates": missing_dates, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _build_batch_item(date: str, results: dict[str, str]) -> AdminBatchSyncItemResponse:  # 定义 _build_batch_item 函数，把这段可复用处理逻辑集中封装。
    from app.services.sync import is_sync_results_complete  # 导入依赖模块或业务对象，供后续代码使用。

    failed_steps = [ # 设置 failed_steps，保存后续处理需要使用的值。
        step for step, value in results.items() if not str(value).startswith("success") # 调用这行代码对应的处理能力，推进当前业务流程。
    ]
    return AdminBatchSyncItemResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        date=date, # 设置 date，保存后续处理需要使用的值。
        complete=is_sync_results_complete(results), # 设置 complete，保存后续处理需要使用的值。
        failed_steps=failed_steps, # 设置 failed_steps，保存后续处理需要使用的值。
        results=results, # 设置 results，保存后续处理需要使用的值。
    )


def _parse_sync_log(row: SyncLog) -> AdminSyncLogResponse:  # 定义 _parse_sync_log 函数，把这段可复用处理逻辑集中封装。
    parsed_results: dict[str, str] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        raw_results = json.loads(row.results or "{}") # 设置 raw_results，保存后续处理需要使用的值。
        if isinstance(raw_results, dict):  # 判断 isinstance(raw_results, dict)，决定是否进入这个处理分支。
            parsed_results = {str(key): str(value) for key, value in raw_results.items()} # 设置 parsed_results，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        parsed_results = {} # 设置 parsed_results，保存后续处理需要使用的值。

    failed_steps = [ # 设置 failed_steps，保存后续处理需要使用的值。
        step for step, value in parsed_results.items() if not str(value).startswith("success") # 调用这行代码对应的处理能力，推进当前业务流程。
    ]
    return AdminSyncLogResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        id=int(row.id or 0), # 设置 id，保存后续处理需要使用的值。
        date=row.date, # 设置 date，保存后续处理需要使用的值。
        timestamp=row.timestamp, # 设置 timestamp，保存后续处理需要使用的值。
        success_count=row.success_count, # 设置 success_count，保存后续处理需要使用的值。
        total_count=row.total_count, # 设置 total_count，保存后续处理需要使用的值。
        complete=row.total_count <= 0 or row.success_count >= row.total_count, # 设置 complete，保存后续处理需要使用的值。
        failed_steps=failed_steps, # 设置 failed_steps，保存后续处理需要使用的值。
        results=parsed_results, # 设置 results，保存后续处理需要使用的值。
    )


def _build_cache_status_items(session: Session) -> list[AdminCacheStatusItemResponse]:  # 定义 _build_cache_status_items 函数，把这段可复用处理逻辑集中封装。
    items: list[AdminCacheStatusItemResponse] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    specs = [ # 设置 specs，保存后续处理需要使用的值。
        (
            "newsNowCache", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "newsnow_cache", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            NewsNowCache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            (NewsNowCache.fetched_at.desc(), NewsNowCache.id.desc()), # 调用这行代码对应的处理能力，推进当前业务流程。
            lambda row: { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "sourceId": row.source_id, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "itemId": row.item_id, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "updatedTime": row.updated_time, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "fetchedAt": row.fetched_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
        ),
        (
            "externalWindSnapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "external_wind_snapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ExternalWindSnapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            (
                ExternalWindSnapshot.updated_at.desc(), # 调用这行代码对应的处理能力，推进当前业务流程。
                ExternalWindSnapshot.trade_date.desc(), # 调用这行代码对应的处理能力，推进当前业务流程。
            ),
            lambda row: { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "tradeDate": row.trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "asOf": row.as_of, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "updatedAt": row.updated_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "finalized": row.finalized, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
        ),
        (
            "chartSnapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "chart_snapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ChartSnapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            (
                ChartSnapshot.updated_at.desc(), # 调用这行代码对应的处理能力，推进当前业务流程。
                ChartSnapshot.date.desc(), # 调用这行代码对应的处理能力，推进当前业务流程。
                ChartSnapshot.code.desc(), # 调用这行代码对应的处理能力，推进当前业务流程。
                ChartSnapshot.chart_type.desc(), # 调用这行代码对应的处理能力，推进当前业务流程。
            ),
            lambda row: { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "date": row.date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "code": row.code, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "chartType": row.chart_type, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "tradeDate": row.trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source": row.source, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "updatedAt": row.updated_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "available": row.available, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
        ),
        (
            "auctionSnapshotCache", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "auction_snapshot_cache", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            AuctionSnapshotCache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            (
                AuctionSnapshotCache.updated_at.desc(), # 调用这行代码对应的处理能力，推进当前业务流程。
                AuctionSnapshotCache.snapshot_time.desc(), # 调用这行代码对应的处理能力，推进当前业务流程。
                AuctionSnapshotCache.date.desc(), # 调用这行代码对应的处理能力，推进当前业务流程。
                AuctionSnapshotCache.mode.desc(), # 调用这行代码对应的处理能力，推进当前业务流程。
            ),
            lambda row: { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "date": row.date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "mode": row.mode, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "snapshotTime": row.snapshot_time, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "updatedAt": row.updated_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
        ),
        (
            "intradaySnapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "intraday_snapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            IntradaySnapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            (IntradaySnapshot.snapshot_time.desc(), IntradaySnapshot.date.desc()), # 调用这行代码对应的处理能力，推进当前业务流程。
            lambda row: { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "date": row.date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "snapshotTime": row.snapshot_time, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "marketOpen": row.market_open, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "totalCandidates": row.total_candidates, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "atLimitCount": row.at_limit_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "hitLimitCount": row.hit_limit_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
        ),
        (
            "stockDiagnosisCache", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "stock_diagnosis_cache", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            StockDiagnosisCache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            (
                StockDiagnosisCache.updated_at.desc(), # 调用这行代码对应的处理能力，推进当前业务流程。
                StockDiagnosisCache.trade_date.desc(), # 调用这行代码对应的处理能力，推进当前业务流程。
                StockDiagnosisCache.code.desc(), # 调用这行代码对应的处理能力，推进当前业务流程。
            ),
            lambda row: { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "tradeDate": row.trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "code": row.code, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "mode": row.mode, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "updatedAt": row.updated_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "expiresAt": row.expires_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
        ),
        (
            "stockThemeAnalysisCache", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "stock_theme_analysis_cache", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            StockThemeAnalysisCache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            (
                StockThemeAnalysisCache.updated_at.desc(), # 调用这行代码对应的处理能力，推进当前业务流程。
                StockThemeAnalysisCache.trade_date.desc(), # 调用这行代码对应的处理能力，推进当前业务流程。
                StockThemeAnalysisCache.code.desc(), # 调用这行代码对应的处理能力，推进当前业务流程。
            ),
            lambda row: { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "tradeDate": row.trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "code": row.code, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "updatedAt": row.updated_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
        ),
    ]

    for name, table, model, order_by, latest_builder in specs:  # 遍历数据集合，逐项执行同一套处理逻辑。
        count = session.exec(select(func.count()).select_from(model)).one()  # 执行数据库查询，读取后续接口或计算需要的数据。
        latest_row = session.exec(select(model).order_by(*order_by).limit(1)).first()  # 执行数据库查询，读取后续接口或计算需要的数据。
        latest = latest_builder(latest_row) if latest_row is not None else {} # 设置 latest，保存后续处理需要使用的值。
        items.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            AdminCacheStatusItemResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
                name=name, # 设置 name，保存后续处理需要使用的值。
                table=table, # 设置 table，保存后续处理需要使用的值。
                count=int(count or 0), # 设置 count，保存后续处理需要使用的值。
                latest=latest, # 设置 latest，保存后续处理需要使用的值。
            )
        )

    return items  # 返回当前函数的处理结果或页面要渲染的结构。


def _next_daily_trigger(now: datetime) -> datetime:  # 定义 _next_daily_trigger 函数，把这段可复用处理逻辑集中封装。
    target = now.replace( # 设置 target，保存后续处理需要使用的值。
        hour=SYNC_HOUR, # 设置 hour，保存后续处理需要使用的值。
        minute=SYNC_MINUTE, # 设置 minute，保存后续处理需要使用的值。
        second=0, # 设置 second，保存后续处理需要使用的值。
        microsecond=0, # 设置 microsecond，保存后续处理需要使用的值。
    )
    if now >= target:  # 判断 now >= target，决定是否进入这个处理分支。
        target += timedelta(days=1) # 调用这行代码对应的处理能力，推进当前业务流程。
    return target  # 返回当前函数的处理结果或页面要渲染的结构。


def _next_intraday_trigger(now: datetime) -> str | None:  # 定义 _next_intraday_trigger 函数，把这段可复用处理逻辑集中封装。
    if not ENABLE_INTRADAY_SYNC or not ENABLE_BACKGROUND_JOBS:  # 判断 not ENABLE_INTRADAY_SYNC or not ENABLE_BACKGROUND_JOBS，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    windows = get_intraday_session_windows() # 设置 windows，保存后续处理需要使用的值。
    for window in windows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        start_text, end_text = window.split("-") # 调用这行代码对应的处理能力，推进当前业务流程。
        start = datetime.strptime(start_text, "%H:%M").time() # 设置 start，保存后续处理需要使用的值。
        end = datetime.strptime(end_text, "%H:%M").time() # 设置 end，保存后续处理需要使用的值。
        start_at = now.replace(hour=start.hour, minute=start.minute, second=0, microsecond=0) # 设置 start_at，保存后续处理需要使用的值。
        end_at = now.replace(hour=end.hour, minute=end.minute, second=0, microsecond=0) # 设置 end_at，保存后续处理需要使用的值。
        if now < start_at:  # 判断 now < start_at，决定是否进入这个处理分支。
            return start_at.strftime("%Y-%m-%d %H:%M:%S")  # 返回当前函数的处理结果或页面要渲染的结构。
        if start_at <= now <= end_at:  # 判断 start_at <= now <= end_at，决定是否进入这个处理分支。
            return (now + timedelta(seconds=INTRADAY_SYNC_INTERVAL_SECONDS)).strftime(  # 返回当前函数的处理结果或页面要渲染的结构。
                "%Y-%m-%d %H:%M:%S" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )

    first_window = windows[0] # 设置 first_window，保存后续处理需要使用的值。
    first_start_text, _ = first_window.split("-") # 调用这行代码对应的处理能力，推进当前业务流程。
    first_start = datetime.strptime(first_start_text, "%H:%M").time() # 设置 first_start，保存后续处理需要使用的值。
    tomorrow = now + timedelta(days=1) # 设置 tomorrow，保存后续处理需要使用的值。
    next_at = tomorrow.replace( # 设置 next_at，保存后续处理需要使用的值。
        hour=first_start.hour, # 设置 hour，保存后续处理需要使用的值。
        minute=first_start.minute, # 设置 minute，保存后续处理需要使用的值。
        second=0, # 设置 second，保存后续处理需要使用的值。
        microsecond=0, # 设置 microsecond，保存后续处理需要使用的值。
    )
    return next_at.strftime("%Y-%m-%d %H:%M:%S")  # 返回当前函数的处理结果或页面要渲染的结构。


# ======================================================================
# POST /api/admin/sync
# ======================================================================


@router.post("/sync")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def trigger_sync(  # 定义 trigger_sync 函数，把这段可复用处理逻辑集中封装。
    date: str = Query(..., description="Sync target date in YYYY-MM-DD"),  # 定义接口查询参数的默认值、校验规则或说明。
    missingOnly: bool = Query(  # 定义接口查询参数的默认值、校验规则或说明。
        True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        description="When true, only backfill missing steps; false forces all steps", # 设置 description，保存后续处理需要使用的值。
    ),
) -> ApiResponse: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Trigger a manual sync for one date."""
    from app.services.sync import run_daily_sync  # 导入依赖模块或业务对象，供后续代码使用。

    logger.info("manual sync triggered date=%s missing_only=%s", date, missingOnly)  # 记录运行日志，用于观察流程状态和排查问题。
    results = await run_daily_sync(date, missing_only=missingOnly) # 设置 results，保存后续处理需要使用的值。
    return ApiResponse.ok(data=results)  # 返回当前函数的处理结果或页面要渲染的结构。


@router.post("/sync-batch")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def trigger_batch_sync(  # 定义 trigger_batch_sync 函数，把这段可复用处理逻辑集中封装。
    missingOnly: bool = Query(  # 定义接口查询参数的默认值、校验规则或说明。
        True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        description="When true, only backfill missing steps for each date", # 设置 description，保存后续处理需要使用的值。
    ),
    maxDates: int = Query(  # 定义接口查询参数的默认值、校验规则或说明。
        0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ge=0, # 设置 ge，保存后续处理需要使用的值。
        le=120, # 设置 le，保存后续处理需要使用的值。
        description="Optional safety cap for how many missing trade dates to process", # 设置 description，保存后续处理需要使用的值。
    ),
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[AdminBatchSyncResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Start a background batch sync and return the current runtime snapshot."""
    from app.services.sync import (  # 导入依赖模块或业务对象，供后续代码使用。
        get_sync_runtime_status, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        is_sync_task_running, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        start_background_batch_sync, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    target_end_date = datetime.now().strftime("%Y-%m-%d") # 设置 target_end_date，保存后续处理需要使用的值。
    backlog = _build_sync_backlog(session, target_end_date=target_end_date) # 设置 backlog，保存后续处理需要使用的值。
    missing_dates = list(backlog.get("missingDates") or []) # 设置 missing_dates，保存后续处理需要使用的值。
    if maxDates > 0:  # 判断 maxDates > 0，决定是否进入这个处理分支。
        missing_dates = missing_dates[:maxDates] # 设置 missing_dates，保存后续处理需要使用的值。

    logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
        "manual batch sync triggered target_end=%s dates=%s missing_only=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        target_end_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        missing_dates, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        missingOnly, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    def build_runtime_payload(  # 定义 build_runtime_payload 函数，把这段可复用处理逻辑集中封装。
        *,
        started: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        running: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        message: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        fallback_dates: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ) -> AdminBatchSyncResponse: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        runtime_status = get_sync_runtime_status() # 设置 runtime_status，保存后续处理需要使用的值。
        pending_dates = list(runtime_status.get("pendingDates") or fallback_dates) # 设置 pending_dates，保存后续处理需要使用的值。
        completed_dates = int(runtime_status.get("completedDates") or 0) # 设置 completed_dates，保存后续处理需要使用的值。
        total_dates = int( # 设置 total_dates，保存后续处理需要使用的值。
            runtime_status.get("totalDates") or len(pending_dates) or len(fallback_dates) # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        return AdminBatchSyncResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
            started=started, # 设置 started，保存后续处理需要使用的值。
            running=running, # 设置 running，保存后续处理需要使用的值。
            message=message, # 设置 message，保存后续处理需要使用的值。
            from_date=backlog.get("trackedStartDate"), # 设置 from_date，保存后续处理需要使用的值。
            to_date=target_end_date, # 设置 to_date，保存后续处理需要使用的值。
            target_dates=total_dates, # 设置 target_dates，保存后续处理需要使用的值。
            completed_dates=completed_dates, # 设置 completed_dates，保存后续处理需要使用的值。
            failed_dates=0, # 设置 failed_dates，保存后续处理需要使用的值。
            remaining_missing_dates=pending_dates, # 设置 remaining_missing_dates，保存后续处理需要使用的值。
            remaining_missing_count=len(pending_dates), # 设置 remaining_missing_count，保存后续处理需要使用的值。
            sync_runtime=runtime_status, # 设置 sync_runtime，保存后续处理需要使用的值。
            items=[], # 设置 items，保存后续处理需要使用的值。
        )

    if not missing_dates:  # 判断 not missing_dates，决定是否进入这个处理分支。
        payload = AdminBatchSyncResponse( # 设置 payload，保存后续处理需要使用的值。
            started=False, # 设置 started，保存后续处理需要使用的值。
            running=False, # 设置 running，保存后续处理需要使用的值。
            message="当前没有待补同步的交易日", # 设置 message，保存后续处理需要使用的值。
            from_date=backlog.get("trackedStartDate"), # 设置 from_date，保存后续处理需要使用的值。
            to_date=target_end_date, # 设置 to_date，保存后续处理需要使用的值。
            target_dates=0, # 设置 target_dates，保存后续处理需要使用的值。
            completed_dates=0, # 设置 completed_dates，保存后续处理需要使用的值。
            failed_dates=0, # 设置 failed_dates，保存后续处理需要使用的值。
            remaining_missing_dates=[], # 设置 remaining_missing_dates，保存后续处理需要使用的值。
            remaining_missing_count=0, # 设置 remaining_missing_count，保存后续处理需要使用的值。
            sync_runtime=get_sync_runtime_status(), # 设置 sync_runtime，保存后续处理需要使用的值。
            items=[], # 设置 items，保存后续处理需要使用的值。
        )
        return ApiResponse.ok(data=payload)  # 返回当前函数的处理结果或页面要渲染的结构。

    if is_sync_task_running():  # 判断 is_sync_task_running()，决定是否进入这个处理分支。
        payload = AdminBatchSyncResponse( # 设置 payload，保存后续处理需要使用的值。
            started=False, # 设置 started，保存后续处理需要使用的值。
            running=True, # 设置 running，保存后续处理需要使用的值。
            message="已有同步任务运行中，请查看同步进度面板", # 设置 message，保存后续处理需要使用的值。
            from_date=backlog.get("trackedStartDate"), # 设置 from_date，保存后续处理需要使用的值。
            to_date=target_end_date, # 设置 to_date，保存后续处理需要使用的值。
            target_dates=len(missing_dates), # 设置 target_dates，保存后续处理需要使用的值。
            completed_dates=0, # 设置 completed_dates，保存后续处理需要使用的值。
            failed_dates=0, # 设置 failed_dates，保存后续处理需要使用的值。
            remaining_missing_dates=missing_dates, # 设置 remaining_missing_dates，保存后续处理需要使用的值。
            remaining_missing_count=len(missing_dates), # 设置 remaining_missing_count，保存后续处理需要使用的值。
            sync_runtime=get_sync_runtime_status(), # 设置 sync_runtime，保存后续处理需要使用的值。
            items=[], # 设置 items，保存后续处理需要使用的值。
        )
        payload = build_runtime_payload( # 设置 payload，保存后续处理需要使用的值。
            started=False, # 设置 started，保存后续处理需要使用的值。
            running=True, # 设置 running，保存后续处理需要使用的值。
            message=payload.message, # 设置 message，保存后续处理需要使用的值。
            fallback_dates=missing_dates, # 设置 fallback_dates，保存后续处理需要使用的值。
        )
        return ApiResponse.ok(data=payload)  # 返回当前函数的处理结果或页面要渲染的结构。

    started = start_background_batch_sync(missing_dates, missing_only=missingOnly) # 设置 started，保存后续处理需要使用的值。
    payload = AdminBatchSyncResponse( # 设置 payload，保存后续处理需要使用的值。
        started=started, # 设置 started，保存后续处理需要使用的值。
        running=started, # 设置 running，保存后续处理需要使用的值。
        message=( # 设置 message，保存后续处理需要使用的值。
            f"已在后台启动批量同步，共 {len(missing_dates)} 个交易日" # 调用这行代码对应的处理能力，推进当前业务流程。
            if started  # 判断 started，决定是否进入这个处理分支。
            else "已有同步任务运行中，请查看同步进度面板"  # 处理上一个条件不成立时的备用逻辑。
        ),
        from_date=backlog.get("trackedStartDate"), # 设置 from_date，保存后续处理需要使用的值。
        to_date=target_end_date, # 设置 to_date，保存后续处理需要使用的值。
        target_dates=len(missing_dates), # 设置 target_dates，保存后续处理需要使用的值。
        completed_dates=0, # 设置 completed_dates，保存后续处理需要使用的值。
        failed_dates=0, # 设置 failed_dates，保存后续处理需要使用的值。
        remaining_missing_dates=missing_dates, # 设置 remaining_missing_dates，保存后续处理需要使用的值。
        remaining_missing_count=len(missing_dates), # 设置 remaining_missing_count，保存后续处理需要使用的值。
        sync_runtime=get_sync_runtime_status(), # 设置 sync_runtime，保存后续处理需要使用的值。
        items=[], # 设置 items，保存后续处理需要使用的值。
    )
    payload = build_runtime_payload( # 设置 payload，保存后续处理需要使用的值。
        started=started, # 设置 started，保存后续处理需要使用的值。
        running=started, # 设置 running，保存后续处理需要使用的值。
        message=payload.message, # 设置 message，保存后续处理需要使用的值。
        fallback_dates=missing_dates, # 设置 fallback_dates，保存后续处理需要使用的值。
    )
    return ApiResponse.ok(data=payload)  # 返回当前函数的处理结果或页面要渲染的结构。


# ======================================================================
# GET/POST /api/admin/external-wind
# ======================================================================


@router.get("/external-wind/status")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_external_wind_status(  # 定义 get_external_wind_status 函数，把这段可复用处理逻辑集中封装。
    date: str | None = Query(  # 定义接口查询参数的默认值、校验规则或说明。
        default=None, # 设置 default，保存后续处理需要使用的值。
        description="Optional A-share trade date in YYYY-MM-DD; defaults to current expected trade date", # 设置 description，保存后续处理需要使用的值。
    ),
) -> ApiResponse[AdminExternalWindStatusResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    from app.services.external_wind_archive import inspect_external_wind_status  # 导入依赖模块或业务对象，供后续代码使用。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = await inspect_external_wind_status(requested_date=date) # 设置 payload，保存后续处理需要使用的值。
    except ValueError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        raise HTTPException(status_code=400, detail=str(exc)) from exc  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    return ApiResponse.ok(data=AdminExternalWindStatusResponse(**payload))  # 返回当前函数的处理结果或页面要渲染的结构。


@router.post("/external-wind/sync")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def trigger_external_wind_sync(  # 定义 trigger_external_wind_sync 函数，把这段可复用处理逻辑集中封装。
    date: str | None = Query(  # 定义接口查询参数的默认值、校验规则或说明。
        default=None, # 设置 default，保存后续处理需要使用的值。
        description="Optional A-share trade date in YYYY-MM-DD; defaults to current expected trade date", # 设置 description，保存后续处理需要使用的值。
    ),
) -> ApiResponse[AdminExternalWindStatusResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    from app.services.external_wind_archive import manual_refresh_external_wind  # 导入依赖模块或业务对象，供后续代码使用。

    logger.info("manual external wind sync triggered date=%s", date or "latest")  # 记录运行日志，用于观察流程状态和排查问题。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = await manual_refresh_external_wind(requested_date=date) # 设置 payload，保存后续处理需要使用的值。
    except ValueError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        raise HTTPException(status_code=400, detail=str(exc)) from exc  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    return ApiResponse.ok(data=AdminExternalWindStatusResponse(**payload))  # 返回当前函数的处理结果或页面要渲染的结构。


@router.post("/external-wind/analyze")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def trigger_external_wind_analysis(  # 定义 trigger_external_wind_analysis 函数，把这段可复用处理逻辑集中封装。
    date: str | None = Query(  # 定义接口查询参数的默认值、校验规则或说明。
        default=None, # 设置 default，保存后续处理需要使用的值。
        description="Optional A-share trade date in YYYY-MM-DD; reruns close mapping report and catalyst supplement", # 设置 description，保存后续处理需要使用的值。
    ),
) -> ApiResponse[AdminExternalWindStatusResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    from app.services.external_wind_archive import manual_run_external_wind_analysis  # 导入依赖模块或业务对象，供后续代码使用。

    logger.info("manual external wind analysis triggered date=%s", date or "latest")  # 记录运行日志，用于观察流程状态和排查问题。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = await manual_run_external_wind_analysis(requested_date=date) # 设置 payload，保存后续处理需要使用的值。
    except ValueError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        raise HTTPException(status_code=400, detail=str(exc)) from exc  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    return ApiResponse.ok(data=AdminExternalWindStatusResponse(**payload))  # 返回当前函数的处理结果或页面要渲染的结构。


@router.get("/external-wind/tavily-usage")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_tavily_usage() -> ApiResponse[AdminTavilyUsageResponse]:  # 定义 get_tavily_usage 函数，把这段可复用处理逻辑集中封装。
    from app.services.llm_clients import TAVILY_API_KEYS, fetch_tavily_usage_snapshot  # 导入依赖模块或业务对象，供后续代码使用。

    items = fetch_tavily_usage_snapshot() # 设置 items，保存后续处理需要使用的值。
    checked_at = items[0]["checked_at"] if items else datetime.now().strftime("%Y-%m-%d %H:%M:%S") # 设置 checked_at，保存后续处理需要使用的值。
    payload = AdminTavilyUsageResponse( # 设置 payload，保存后续处理需要使用的值。
        configured_keys=len(TAVILY_API_KEYS), # 设置 configured_keys，保存后续处理需要使用的值。
        checked_at=str(checked_at), # 设置 checked_at，保存后续处理需要使用的值。
        items=items, # 设置 items，保存后续处理需要使用的值。
    )
    return ApiResponse.ok(data=payload)  # 返回当前函数的处理结果或页面要渲染的结构。


@router.get("/external-wind/tavily-diagnostics")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_tavily_diagnostics() -> ApiResponse[AdminTavilyDiagnosticResponse]:  # 定义 get_tavily_diagnostics 函数，把这段可复用处理逻辑集中封装。
    from app.services.llm_clients import TAVILY_API_KEYS, fetch_tavily_diagnostic_snapshot  # 导入依赖模块或业务对象，供后续代码使用。

    items = fetch_tavily_diagnostic_snapshot() # 设置 items，保存后续处理需要使用的值。
    checked_at = items[0]["checked_at"] if items else datetime.now().strftime("%Y-%m-%d %H:%M:%S") # 设置 checked_at，保存后续处理需要使用的值。
    payload = AdminTavilyDiagnosticResponse( # 设置 payload，保存后续处理需要使用的值。
        configured_keys=len(TAVILY_API_KEYS), # 设置 configured_keys，保存后续处理需要使用的值。
        checked_at=str(checked_at), # 设置 checked_at，保存后续处理需要使用的值。
        items=items, # 设置 items，保存后续处理需要使用的值。
    )
    return ApiResponse.ok(data=payload)  # 返回当前函数的处理结果或页面要渲染的结构。


# ======================================================================
# POST /api/admin/cleanup
# ======================================================================


@router.post("/cleanup")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def cleanup_data(  # 定义 cleanup_data 函数，把这段可复用处理逻辑集中封装。
    before: str = Query(..., description="Delete data before this date"),  # 定义接口查询参数的默认值、校验规则或说明。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Delete old data from a subset of tables."""
    tables_deleted: dict[str, int] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。

    for model in [  # 遍历数据集合，逐项执行同一套处理逻辑。
        DailyMarket, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        DailyLimitUp, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        DailyFried, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        DailyPromotion, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        DailySector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        DragonSector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        MarketNews, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        stmt = delete(model).where(model.date < before)  # type: ignore[attr-defined]
        result = session.exec(stmt)  # 执行数据库查询，读取后续接口或计算需要的数据。
        tables_deleted[model.__tablename__] = int(result.rowcount or 0)  # type: ignore[attr-defined]

    dragon_ids = list( # 设置 dragon_ids，保存后续处理需要使用的值。
        session.exec(select(DragonTiger.id).where(DragonTiger.date < before)).all()  # 执行数据库查询，读取后续接口或计算需要的数据。
    )
    if dragon_ids:  # 判断 dragon_ids，决定是否进入这个处理分支。
        session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            delete(DragonSeat).where(DragonSeat.dragon_id.in_(dragon_ids))  # type: ignore[attr-defined]
        )
        result = session.exec(delete(DragonTiger).where(DragonTiger.date < before))  # 执行数据库查询，读取后续接口或计算需要的数据。
        tables_deleted["dragon_tiger"] = int(result.rowcount or 0) # 调用这行代码对应的处理能力，推进当前业务流程。
        tables_deleted["dragon_seats"] = len(dragon_ids) # 调用这行代码对应的处理能力，推进当前业务流程。

    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

    logger.info("cleanup complete before=%s deleted=%s", before, tables_deleted)  # 记录运行日志，用于观察流程状态和排查问题。
    return ApiResponse.ok(data={"deleted": tables_deleted})  # 返回当前函数的处理结果或页面要渲染的结构。


# ======================================================================
# GET /api/admin/sync-logs
# ======================================================================


@router.get("/sync-logs")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_sync_logs(  # 定义 get_sync_logs 函数，把这段可复用处理逻辑集中封装。
    limit: int = Query(20, ge=1, le=100, description="How many recent logs to return"),  # 定义接口查询参数的默认值、校验规则或说明。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[AdminSyncLogsResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(SyncLog).order_by(SyncLog.id.desc()).limit(limit)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    payload = AdminSyncLogsResponse( # 设置 payload，保存后续处理需要使用的值。
        limit=limit, # 设置 limit，保存后续处理需要使用的值。
        items=[_parse_sync_log(row) for row in rows], # 设置 items，保存后续处理需要使用的值。
    )
    return ApiResponse.ok(data=payload)  # 返回当前函数的处理结果或页面要渲染的结构。


# ======================================================================
# GET /api/admin/cache-status
# ======================================================================


@router.get("/cache-status")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_cache_status(  # 定义 get_cache_status 函数，把这段可复用处理逻辑集中封装。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[AdminCacheStatusResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload = AdminCacheStatusResponse( # 设置 payload，保存后续处理需要使用的值。
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"), # 设置 generated_at，保存后续处理需要使用的值。
        items=_build_cache_status_items(session), # 设置 items，保存后续处理需要使用的值。
    )
    return ApiResponse.ok(data=payload)  # 返回当前函数的处理结果或页面要渲染的结构。


# ======================================================================
# GET /api/admin/status
# ======================================================================


@router.get("/status")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_admin_status(  # 定义 get_admin_status 函数，把这段可复用处理逻辑集中封装。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[AdminStatusResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Return a compact overview of runtime and storage health."""
    from app.services.sync import (  # 导入依赖模块或业务对象，供后续代码使用。
        get_fallback_reason, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        get_intraday_sync_time, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        get_required_sync_step_names, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        get_sync_results, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        get_sync_runtime_status, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        get_sync_time, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        is_startup_backfill_running, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    now = datetime.now() # 设置 now，保存后续处理需要使用的值。
    last_date = get_last_sync_date() # 设置 last_date，保存后续处理需要使用的值。

    db_path = os.path.abspath(DB_PATH) # 设置 db_path，保存后续处理需要使用的值。
    db_size = os.path.getsize(db_path) if os.path.exists(db_path) else 0 # 设置 db_size，保存后续处理需要使用的值。

    record_counts: dict[str, int] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for model in [  # 遍历数据集合，逐项执行同一套处理逻辑。
        DailyMarket, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        DailyLimitUp, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        DailyFried, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        DragonTiger, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        DragonSector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        DailySector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        DailyPromotion, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        MarketNews, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        IntradaySnapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        IntradayCandidate, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        count = session.exec(select(func.count()).select_from(model)).one()  # 执行数据库查询，读取后续接口或计算需要的数据。
        record_counts[model.__tablename__] = int(count or 0) # 调用这行代码对应的处理能力，推进当前业务流程。

    total_limitup = 0 # 设置 total_limitup，保存后续处理需要使用的值。
    enriched = 0 # 设置 enriched，保存后续处理需要使用的值。
    fallback = 0 # 设置 fallback，保存后续处理需要使用的值。
    if last_date:  # 判断 last_date，决定是否进入这个处理分支。
        total_limitup = int( # 设置 total_limitup，保存后续处理需要使用的值。
            session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
                select(func.count()).select_from(DailyLimitUp).where(DailyLimitUp.date == last_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
            ).one() # 调用这行代码对应的处理能力，推进当前业务流程。
            or 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        enriched = int( # 设置 enriched，保存后续处理需要使用的值。
            session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
                select(func.count())  # 执行数据库查询，读取后续接口或计算需要的数据。
                .select_from(DailyLimitUp) # 调用这行代码对应的处理能力，推进当前业务流程。
                .where(DailyLimitUp.date == last_date) # 调用这行代码对应的处理能力，推进当前业务流程。
                .where(DailyLimitUp.concepts != "[]") # 调用这行代码对应的处理能力，推进当前业务流程。
                .where(DailyLimitUp.concepts != "") # 调用这行代码对应的处理能力，推进当前业务流程。
            ).one() # 调用这行代码对应的处理能力，推进当前业务流程。
            or 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        fallback = total_limitup - enriched # 设置 fallback，保存后续处理需要使用的值。

    coverage = f"{round(enriched / total_limitup * 100)}%" if total_limitup > 0 else "0%" # 设置 coverage，保存后续处理需要使用的值。

    latest_sync_log = session.exec(select(SyncLog).order_by(SyncLog.id.desc()).limit(1)).first()  # 执行数据库查询，读取后续接口或计算需要的数据。
    latest_intraday_snapshot = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(IntradaySnapshot).order_by(IntradaySnapshot.snapshot_time.desc()).limit(1)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).first() # 调用这行代码对应的处理能力，推进当前业务流程。
    sync_backlog = _build_sync_backlog( # 设置 sync_backlog，保存后续处理需要使用的值。
        session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        target_end_date=now.strftime("%Y-%m-%d"), # 设置 target_end_date，保存后续处理需要使用的值。
    )

    status_data = { # 设置 status_data，保存后续处理需要使用的值。
        "lastSyncDate": last_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "lastSyncTime": get_sync_time(), # 调用这行代码对应的处理能力，推进当前业务流程。
        "intradaySyncTime": get_intraday_sync_time(), # 调用这行代码对应的处理能力，推进当前业务流程。
        "steps": get_sync_results(), # 调用这行代码对应的处理能力，推进当前业务流程。
        "syncPolicy": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "requiredSteps": get_required_sync_step_names(), # 调用这行代码对应的处理能力，推进当前业务流程。
            "chartSnapshotEnabled": ENABLE_CHART_SNAPSHOT_SYNC, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "dabankeEnrichEnabled": ENABLE_DABANKE_ENRICH_SYNC, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "intradaySyncEnabled": ENABLE_INTRADAY_SYNC, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        "runtimeSchedule": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "backgroundJobsEnabled": ENABLE_BACKGROUND_JOBS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "startupBackfillRunning": is_startup_backfill_running(), # 调用这行代码对应的处理能力，推进当前业务流程。
            "dailyPlanTime": f"{SYNC_HOUR:02d}:{SYNC_MINUTE:02d}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "dailyRetryIntervalMinutes": SYNC_RETRY_INTERVAL_MINUTES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "dailyLastRunAt": latest_sync_log.timestamp if latest_sync_log is not None else None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "dailyNextRunAt": _next_daily_trigger(now).strftime("%Y-%m-%d %H:%M:%S"), # 调用这行代码对应的处理能力，推进当前业务流程。
            "intradayIntervalSeconds": INTRADAY_SYNC_INTERVAL_SECONDS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "intradayWindows": get_intraday_session_windows(), # 调用这行代码对应的处理能力，推进当前业务流程。
            "intradayWindowActive": is_intraday_session_window(now), # 调用这行代码对应的处理能力，推进当前业务流程。
            "intradayLastRunAt": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                latest_intraday_snapshot.snapshot_time # 执行当前语句，完成该位置对应的数据处理或流程控制。
                if latest_intraday_snapshot is not None  # 判断 latest_intraday_snapshot is not None，决定是否进入这个处理分支。
                else get_intraday_sync_time()  # 处理上一个条件不成立时的备用逻辑。
            ),
            "intradayNextRunAt": _next_intraday_trigger(now), # 调用这行代码对应的处理能力，推进当前业务流程。
        },
        "syncRuntime": get_sync_runtime_status(), # 调用这行代码对应的处理能力，推进当前业务流程。
        "dbSizeBytes": db_size, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "recordCounts": record_counts, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "tradeCalendar": get_trade_calendar_status(), # 调用这行代码对应的处理能力，推进当前业务流程。
        "conceptEnrichment": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "statisticDate": last_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "total": total_limitup, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "enriched": enriched, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "fallback": fallback, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "coverage": coverage, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "fallbackReason": get_fallback_reason(), # 调用这行代码对应的处理能力，推进当前业务流程。
        },
        "syncBacklog": sync_backlog, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }

    return ApiResponse.ok(data=status_data)  # 返回当前函数的处理结果或页面要渲染的结构。
