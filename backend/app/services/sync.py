"""
文件说明：数据同步调度服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import time  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime, timedelta  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Awaitable, Callable  # 导入依赖模块或业务对象，供后续代码使用。

import pandas as pd  # 导入依赖模块或业务对象，供后续代码使用。
from sqlalchemy import func  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, delete, select  # 导入依赖模块或业务对象，供后续代码使用。

from app import config as app_config  # 导入依赖模块或业务对象，供后续代码使用。
from app.collectors.base import BaseCollector  # 导入依赖模块或业务对象，供后续代码使用。
from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import SyncLog, TradeCalendar  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("sync") # 设置 logger，保存后续处理需要使用的值。

SyncStep = tuple[str, Callable[[str], Awaitable[int | None]], list[str]] # 设置 SyncStep，保存后续处理需要使用的值。
_NON_BLOCKING_SYNC_STEPS = {"jiuyan_action"} # 设置 _NON_BLOCKING_SYNC_STEPS，保存后续处理需要使用的值。

# Module-level runtime status for /api/admin/status.
_last_sync_results: dict = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
_last_sync_time: str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
_last_intraday_sync_time: str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
_startup_backfill_running = False # 设置 _startup_backfill_running，保存后续处理需要使用的值。
_sync_lock = asyncio.Lock() # 设置 _sync_lock，保存后续处理需要使用的值。
_active_sync_task: asyncio.Task | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。


def _new_sync_runtime_state() -> dict[str, object]:  # 定义 _new_sync_runtime_state 函数，把这段可复用处理逻辑集中封装。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "running": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "source": None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "mode": None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "message": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "currentDate": None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "currentDateIndex": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "totalDates": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "completedDates": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "pendingDates": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "currentStep": None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "currentStepIndex": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "completedSteps": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "totalSteps": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "startedAt": None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "updatedAt": None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "lastError": None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


_sync_runtime_state = _new_sync_runtime_state() # 设置 _sync_runtime_state，保存后续处理需要使用的值。

INTER_COLLECTOR_DELAY = 3  # seconds


def _now_text() -> str:  # 定义 _now_text 函数，把这段可复用处理逻辑集中封装。
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # 返回当前函数的处理结果或页面要渲染的结构。


def _update_sync_runtime(**updates) -> None:  # 定义 _update_sync_runtime 函数，把这段可复用处理逻辑集中封装。
    global _sync_runtime_state # 执行当前语句，完成该位置对应的数据处理或流程控制。

    next_state = dict(_sync_runtime_state) # 设置 next_state，保存后续处理需要使用的值。
    for key, value in updates.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
        if isinstance(value, list):  # 判断 isinstance(value, list)，决定是否进入这个处理分支。
            next_state[key] = list(value) # 调用这行代码对应的处理能力，推进当前业务流程。
        else:  # 处理上一个条件不成立时的备用逻辑。
            next_state[key] = value # 执行当前语句，完成该位置对应的数据处理或流程控制。
    next_state["updatedAt"] = _now_text() # 调用这行代码对应的处理能力，推进当前业务流程。
    _sync_runtime_state = next_state # 设置 _sync_runtime_state，保存后续处理需要使用的值。


def _begin_sync_runtime(  # 定义 _begin_sync_runtime 函数，把这段可复用处理逻辑集中封装。
    *,
    source: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    mode: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    dates: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    message: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _update_sync_runtime( # 调用这行代码对应的处理能力，推进当前业务流程。
        running=True, # 设置 running，保存后续处理需要使用的值。
        source=source, # 设置 source，保存后续处理需要使用的值。
        mode=mode, # 设置 mode，保存后续处理需要使用的值。
        message=message, # 设置 message，保存后续处理需要使用的值。
        currentDate=None, # 设置 currentDate，保存后续处理需要使用的值。
        currentDateIndex=0, # 设置 currentDateIndex，保存后续处理需要使用的值。
        totalDates=len(dates), # 设置 totalDates，保存后续处理需要使用的值。
        completedDates=0, # 设置 completedDates，保存后续处理需要使用的值。
        pendingDates=dates, # 设置 pendingDates，保存后续处理需要使用的值。
        currentStep=None, # 设置 currentStep，保存后续处理需要使用的值。
        currentStepIndex=0, # 设置 currentStepIndex，保存后续处理需要使用的值。
        completedSteps=0, # 设置 completedSteps，保存后续处理需要使用的值。
        totalSteps=0, # 设置 totalSteps，保存后续处理需要使用的值。
        startedAt=_now_text(), # 设置 startedAt，保存后续处理需要使用的值。
        lastError=None, # 设置 lastError，保存后续处理需要使用的值。
    )


def _finish_sync_runtime(message: str = "") -> None:  # 定义 _finish_sync_runtime 函数，把这段可复用处理逻辑集中封装。
    _update_sync_runtime( # 调用这行代码对应的处理能力，推进当前业务流程。
        running=False, # 设置 running，保存后续处理需要使用的值。
        source=None, # 设置 source，保存后续处理需要使用的值。
        mode=None, # 设置 mode，保存后续处理需要使用的值。
        message=message, # 设置 message，保存后续处理需要使用的值。
        currentDate=None, # 设置 currentDate，保存后续处理需要使用的值。
        currentDateIndex=0, # 设置 currentDateIndex，保存后续处理需要使用的值。
        totalDates=0, # 设置 totalDates，保存后续处理需要使用的值。
        completedDates=0, # 设置 completedDates，保存后续处理需要使用的值。
        pendingDates=[], # 设置 pendingDates，保存后续处理需要使用的值。
        currentStep=None, # 设置 currentStep，保存后续处理需要使用的值。
        currentStepIndex=0, # 设置 currentStepIndex，保存后续处理需要使用的值。
        completedSteps=0, # 设置 completedSteps，保存后续处理需要使用的值。
        totalSteps=0, # 设置 totalSteps，保存后续处理需要使用的值。
        startedAt=None, # 设置 startedAt，保存后续处理需要使用的值。
        lastError=None, # 设置 lastError，保存后续处理需要使用的值。
    )


def _get_runtime_dates(raw_dates: list[str]) -> list[str]:  # 定义 _get_runtime_dates 函数，把这段可复用处理逻辑集中封装。
    return [str(date) for date in raw_dates]  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_sync_steps() -> list[SyncStep]:  # 定义 _build_sync_steps 函数，把这段可复用处理逻辑集中封装。
    """Build sync steps from current runtime config."""
    # Delayed imports to avoid cyclic imports at module load time.
    from app.collectors.dragon import collect_dragon_data  # 导入依赖模块或业务对象，供后续代码使用。
    from app.collectors.dragon_sector import collect_dragon_sector_data  # 导入依赖模块或业务对象，供后续代码使用。
    from app.collectors.fried import collect_fried_data  # 导入依赖模块或业务对象，供后续代码使用。
    from app.collectors.limitup import collect_limitup_data  # 导入依赖模块或业务对象，供后续代码使用。
    from app.collectors.market import collect_market_data  # 导入依赖模块或业务对象，供后续代码使用。
    from app.collectors.news import collect_news_data  # 导入依赖模块或业务对象，供后续代码使用。
    from app.collectors.sector import collect_sector_data  # 导入依赖模块或业务对象，供后续代码使用。
    from app.services.promotion import calculate_promotion  # 导入依赖模块或业务对象，供后续代码使用。
    from app.services.sentiment import calculate_sentiment  # 导入依赖模块或业务对象，供后续代码使用。
    from app.services.yesterday import calculate_yesterday  # 导入依赖模块或业务对象，供后续代码使用。
    from app.services.market_structure import collect_market_structure_cache  # 导入依赖模块或业务对象，供后续代码使用。

    steps: list[SyncStep] = [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ("calendar_backfill", backfill_calendar_next_date, []), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ("limitup", collect_limitup_data, []), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ]

    if app_config.ENABLE_CHART_SNAPSHOT_SYNC:  # 判断 app_config.ENABLE_CHART_SNAPSHOT_SYNC，决定是否进入这个处理分支。
        from app.collectors.chart import collect_stock_chart_snapshots  # 导入依赖模块或业务对象，供后续代码使用。

        chart_snapshot_step: SyncStep = ("chart_snapshot", collect_stock_chart_snapshots, ["limitup", "fried"]) # 执行当前语句，完成该位置对应的数据处理或流程控制。
    else:  # 处理上一个条件不成立时的备用逻辑。
        chart_snapshot_step = None # 设置 chart_snapshot_step，保存后续处理需要使用的值。

    if app_config.ENABLE_DABANKE_ENRICH_SYNC:  # 判断 app_config.ENABLE_DABANKE_ENRICH_SYNC，决定是否进入这个处理分支。
        from app.collectors.dabanke import collect_dabanke_data  # 导入依赖模块或业务对象，供后续代码使用。
        dabanke_enrich_step: SyncStep = ("dabanke_enrich", collect_dabanke_data, ["limitup", "fried"]) # 执行当前语句，完成该位置对应的数据处理或流程控制。
    else:  # 处理上一个条件不成立时的备用逻辑。
        dabanke_enrich_step = None # 设置 dabanke_enrich_step，保存后续处理需要使用的值。

    if app_config.ENABLE_JIUYAN_ACTION_SYNC:  # 判断 app_config.ENABLE_JIUYAN_ACTION_SYNC，决定是否进入这个处理分支。
        from app.collectors.jiuyan_action import collect_jiuyan_action_data  # 导入依赖模块或业务对象，供后续代码使用。

        jiuyan_action_step: SyncStep = ("jiuyan_action", collect_jiuyan_action_data, ["limitup"]) # 执行当前语句，完成该位置对应的数据处理或流程控制。
    else:  # 处理上一个条件不成立时的备用逻辑。
        jiuyan_action_step = None # 设置 jiuyan_action_step，保存后续处理需要使用的值。

    steps.extend( # 调用这行代码对应的处理能力，推进当前业务流程。
        [
            ("fried", collect_fried_data, []), # 执行当前语句，完成该位置对应的数据处理或流程控制。
            *([dabanke_enrich_step] if dabanke_enrich_step else []),
            *([chart_snapshot_step] if chart_snapshot_step else []),
            ("market", collect_market_data, []), # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ("news", collect_news_data, []), # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ("promotion", calculate_promotion, ["limitup"]), # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ("yesterday", calculate_yesterday, ["limitup"]), # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ("sector", collect_sector_data, ["limitup"]), # 执行当前语句，完成该位置对应的数据处理或流程控制。
            *([jiuyan_action_step] if jiuyan_action_step else []),
            ("dragon", collect_dragon_data, []), # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ("dragon_sector", collect_dragon_sector_data, ["dragon"]), # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ("sentiment", calculate_sentiment, ["market", "limitup", "yesterday"]), # 执行当前语句，完成该位置对应的数据处理或流程控制。
            (
                "market_structure", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                collect_market_structure_cache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                ["limitup", "fried", "market", "promotion", "sector", "dragon_sector", "sentiment"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
        ]
    )
    return steps  # 返回当前函数的处理结果或页面要渲染的结构。


def _required_sync_step_names(sync_steps: list[SyncStep]) -> list[str]:  # 定义 _required_sync_step_names 函数，把这段可复用处理逻辑集中封装。
    return [name for name, _, _ in sync_steps if name not in _NON_BLOCKING_SYNC_STEPS]  # 返回当前函数的处理结果或页面要渲染的结构。


def get_required_sync_step_names() -> list[str]:  # 定义 get_required_sync_step_names 函数，把这段可复用处理逻辑集中封装。
    """Return blocking sync step names under current config."""
    return _required_sync_step_names(_build_sync_steps())  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_sync_results(raw: str | None) -> dict[str, str]:  # 定义 _parse_sync_results 函数，把这段可复用处理逻辑集中封装。
    if not raw:  # 判断 not raw，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        parsed = json.loads(raw) # 设置 parsed，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。
    if isinstance(parsed, dict):  # 判断 isinstance(parsed, dict)，决定是否进入这个处理分支。
        normalized = {str(k): str(v) for k, v in parsed.items()} # 设置 normalized，保存后续处理需要使用的值。
        legacy_value = normalized.get("jiuyang_action") # 设置 legacy_value，保存后续处理需要使用的值。
        if legacy_value and "jiuyan_action" not in normalized:  # 判断 legacy_value and "jiuyan_action" not in normalized，决定是否进入这个处理分支。
            normalized["jiuyan_action"] = legacy_value # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return normalized  # 返回当前函数的处理结果或页面要渲染的结构。
    return {}  # 返回当前函数的处理结果或页面要渲染的结构。


def _step_succeeded(results: dict[str, str], step: str) -> bool:  # 定义 _step_succeeded 函数，把这段可复用处理逻辑集中封装。
    return str(results.get(step, "")).startswith("success")  # 返回当前函数的处理结果或页面要渲染的结构。


def _latest_results_for_date(session: Session, date: str) -> dict[str, str]:  # 定义 _latest_results_for_date 函数，把这段可复用处理逻辑集中封装。
    raw_results = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(SyncLog.results)  # 执行数据库查询，读取后续接口或计算需要的数据。
        .where(SyncLog.date == date) # 调用这行代码对应的处理能力，推进当前业务流程。
        .order_by(SyncLog.id.desc()) # 调用这行代码对应的处理能力，推进当前业务流程。
        .limit(1) # 调用这行代码对应的处理能力，推进当前业务流程。
    ).first() # 调用这行代码对应的处理能力，推进当前业务流程。
    return _parse_sync_results(raw_results)  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_sync_results_complete(results: dict[str, str], required_steps: list[str]) -> bool:  # 定义 _is_sync_results_complete 函数，把这段可复用处理逻辑集中封装。
    if not required_steps:  # 判断 not required_steps，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    return all(_step_succeeded(results, step) for step in required_steps)  # 返回当前函数的处理结果或页面要渲染的结构。


def is_sync_results_complete(  # 定义 is_sync_results_complete 函数，把这段可复用处理逻辑集中封装。
    results: dict[str, str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    required_steps: list[str] | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> bool: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Public wrapper for completeness checks under current runtime config."""
    return _is_sync_results_complete(results, required_steps or get_required_sync_step_names())  # 返回当前函数的处理结果或页面要渲染的结构。


def _resolve_target_steps(  # 定义 _resolve_target_steps 函数，把这段可复用处理逻辑集中封装。
    sync_steps: list[SyncStep], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    previous_results: dict[str, str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    missing_only: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Resolve which steps should run this time.

    If missing_only=True, run only missing/failed steps and unresolved dependencies. # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """
    step_order = [name for name, _, _ in sync_steps] # 设置 step_order，保存后续处理需要使用的值。
    if not missing_only:  # 判断 not missing_only，决定是否进入这个处理分支。
        return step_order  # 返回当前函数的处理结果或页面要渲染的结构。

    deps_map = {name: deps for name, _, deps in sync_steps} # 设置 deps_map，保存后续处理需要使用的值。
    target_set: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。

    missing_required = [ # 设置 missing_required，保存后续处理需要使用的值。
        step # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for step in step_order  # 遍历数据集合，逐项执行同一套处理逻辑。
        if step not in _NON_BLOCKING_SYNC_STEPS and not _step_succeeded(previous_results, step)  # 判断 step not in _NON_BLOCKING_SYNC_STEPS and not _step_succeeded(previous_results, step)，决定是否进入这个处理分支。
    ]
    target_set.update(missing_required) # 调用这行代码对应的处理能力，推进当前业务流程。

    def include_missing_deps(step: str) -> None:  # 定义 include_missing_deps 函数，把这段可复用处理逻辑集中封装。
        for dep in deps_map.get(step, []):  # 遍历数据集合，逐项执行同一套处理逻辑。
            if _step_succeeded(previous_results, dep):  # 判断 _step_succeeded(previous_results, dep)，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if dep not in target_set:  # 判断 dep not in target_set，决定是否进入这个处理分支。
                target_set.add(dep) # 调用这行代码对应的处理能力，推进当前业务流程。
                include_missing_deps(dep) # 调用这行代码对应的处理能力，推进当前业务流程。

    for step in missing_required:  # 遍历数据集合，逐项执行同一套处理逻辑。
        include_missing_deps(step) # 调用这行代码对应的处理能力，推进当前业务流程。

    def deps_ready(step: str) -> bool:  # 定义 deps_ready 函数，把这段可复用处理逻辑集中封装。
        return all(  # 返回当前函数的处理结果或页面要渲染的结构。
            _step_succeeded(previous_results, dep) or dep in target_set # 调用这行代码对应的处理能力，推进当前业务流程。
            for dep in deps_map.get(step, [])  # 遍历数据集合，逐项执行同一套处理逻辑。
        )

    for step in step_order:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if step not in _NON_BLOCKING_SYNC_STEPS:  # 判断 step not in _NON_BLOCKING_SYNC_STEPS，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if _step_succeeded(previous_results, step):  # 判断 _step_succeeded(previous_results, step)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if deps_ready(step):  # 判断 deps_ready(step)，决定是否进入这个处理分支。
            target_set.add(step) # 调用这行代码对应的处理能力，推进当前业务流程。

    if not target_set:  # 判断 not target_set，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。

    return [step for step in step_order if step in target_set]  # 返回当前函数的处理结果或页面要渲染的结构。


def _find_incomplete_dates(  # 定义 _find_incomplete_dates 函数，把这段可复用处理逻辑集中封装。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    dates: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    required_steps: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Return dates whose latest sync_log is missing required successful steps."""
    incomplete: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for date in dates:  # 遍历数据集合，逐项执行同一套处理逻辑。
        parsed = _latest_results_for_date(session, date) # 设置 parsed，保存后续处理需要使用的值。
        if not _is_sync_results_complete(parsed, required_steps):  # 判断 not _is_sync_results_complete(parsed, required_steps)，决定是否进入这个处理分支。
            incomplete.append(date) # 调用这行代码对应的处理能力，推进当前业务流程。
    return incomplete  # 返回当前函数的处理结果或页面要渲染的结构。


def get_incomplete_trade_dates(  # 定义 get_incomplete_trade_dates 函数，把这段可复用处理逻辑集中封装。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    dates: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    required_steps: list[str] | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Return incomplete trade dates using the current required-step policy by default."""
    return _find_incomplete_dates(  # 返回当前函数的处理结果或页面要渲染的结构。
        session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        dates, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        required_steps or get_required_sync_step_names(), # 调用这行代码对应的处理能力，推进当前业务流程。
    )


def _is_date_sync_complete(date: str, required_steps: list[str]) -> bool:  # 定义 _is_date_sync_complete 函数，把这段可复用处理逻辑集中封装。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        parsed = _latest_results_for_date(session, date) # 设置 parsed，保存后续处理需要使用的值。
    return _is_sync_results_complete(parsed, required_steps)  # 返回当前函数的处理结果或页面要渲染的结构。


async def run_daily_sync(date: str, missing_only: bool = True) -> dict:  # 定义 run_daily_sync 函数，把这段可复用处理逻辑集中封装。
    """Run daily sync for one date.

    missing_only=True: only run missing/failed steps (plus missing deps). # 设置 missing_only，保存后续处理需要使用的值。
    missing_only=False: force run all steps. # 设置 missing_only，保存后续处理需要使用的值。
    """
    global _last_sync_results, _last_sync_time # 执行当前语句，完成该位置对应的数据处理或流程控制。

    async with _sync_lock: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        sync_steps = _build_sync_steps() # 设置 sync_steps，保存后续处理需要使用的值。
        all_steps = [name for name, _, _ in sync_steps] # 设置 all_steps，保存后续处理需要使用的值。
        required_steps = _required_sync_step_names(sync_steps) # 设置 required_steps，保存后续处理需要使用的值。
        step_map = {name: (func, deps) for name, func, deps in sync_steps} # 设置 step_map，保存后续处理需要使用的值。

        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            previous_results = _latest_results_for_date(session, date) # 设置 previous_results，保存后续处理需要使用的值。

        target_steps = _resolve_target_steps(sync_steps, previous_results, missing_only) # 设置 target_steps，保存后续处理需要使用的值。
        if bool(_sync_runtime_state.get("running")):  # 判断 bool(_sync_runtime_state.get("running"))，决定是否进入这个处理分支。
            current_date_index = int(_sync_runtime_state.get("currentDateIndex") or 0) # 设置 current_date_index，保存后续处理需要使用的值。
            if current_date_index <= 0:  # 判断 current_date_index <= 0，决定是否进入这个处理分支。
                current_date_index = 1 # 设置 current_date_index，保存后续处理需要使用的值。
            _update_sync_runtime( # 调用这行代码对应的处理能力，推进当前业务流程。
                currentDate=date, # 设置 currentDate，保存后续处理需要使用的值。
                currentDateIndex=current_date_index, # 设置 currentDateIndex，保存后续处理需要使用的值。
                currentStep=None, # 设置 currentStep，保存后续处理需要使用的值。
                currentStepIndex=0, # 设置 currentStepIndex，保存后续处理需要使用的值。
                completedSteps=0, # 设置 completedSteps，保存后续处理需要使用的值。
                totalSteps=len(target_steps), # 设置 totalSteps，保存后续处理需要使用的值。
                mode="missing_only" if missing_only else "full", # 设置 mode，保存后续处理需要使用的值。
            )
        if not target_steps:  # 判断 not target_steps，决定是否进入这个处理分支。
            logger.info("sync skipped date=%s reason=already_complete", date)  # 记录运行日志，用于观察流程状态和排查问题。
            resolved = { # 设置 resolved，保存后续处理需要使用的值。
                step: previous_results.get(step, "missing") # 调用这行代码对应的处理能力，推进当前业务流程。
                for step in all_steps  # 遍历数据集合，逐项执行同一套处理逻辑。
            }
            _last_sync_results = resolved # 设置 _last_sync_results，保存后续处理需要使用的值。
            _last_sync_time = datetime.now().strftime("%H:%M:%S") # 设置 _last_sync_time，保存后续处理需要使用的值。
            if bool(_sync_runtime_state.get("running")):  # 判断 bool(_sync_runtime_state.get("running"))，决定是否进入这个处理分支。
                _update_sync_runtime( # 调用这行代码对应的处理能力，推进当前业务流程。
                    currentStep=None, # 设置 currentStep，保存后续处理需要使用的值。
                    currentStepIndex=0, # 设置 currentStepIndex，保存后续处理需要使用的值。
                    completedSteps=len(target_steps), # 设置 completedSteps，保存后续处理需要使用的值。
                    totalSteps=len(target_steps), # 设置 totalSteps，保存后续处理需要使用的值。
                )
            return resolved  # 返回当前函数的处理结果或页面要渲染的结构。

        logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
            "sync start date=%s mode=%s target_steps=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "missing_only" if missing_only else "full", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            target_steps, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )

        current_results: dict[str, str] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
        merged_results = dict(previous_results) # 设置 merged_results，保存后续处理需要使用的值。
        start_time = time.time() # 设置 start_time，保存后续处理需要使用的值。

        for step_index, step_name in enumerate(target_steps, start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
            step_func, deps = step_map[step_name] # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if bool(_sync_runtime_state.get("running")):  # 判断 bool(_sync_runtime_state.get("running"))，决定是否进入这个处理分支。
                _update_sync_runtime( # 调用这行代码对应的处理能力，推进当前业务流程。
                    currentStep=step_name, # 设置 currentStep，保存后续处理需要使用的值。
                    currentStepIndex=step_index, # 设置 currentStepIndex，保存后续处理需要使用的值。
                    completedSteps=max(0, step_index - 1), # 设置 completedSteps，保存后续处理需要使用的值。
                    totalSteps=len(target_steps), # 设置 totalSteps，保存后续处理需要使用的值。
                )

            BaseCollector.reset_error_count() # 调用这行代码对应的处理能力，推进当前业务流程。

            failed_deps = [ # 设置 failed_deps，保存后续处理需要使用的值。
                dep # 执行当前语句，完成该位置对应的数据处理或流程控制。
                for dep in deps  # 遍历数据集合，逐项执行同一套处理逻辑。
                if not (  # 判断 not (，决定是否进入这个处理分支。
                    _step_succeeded(current_results, dep) # 调用这行代码对应的处理能力，推进当前业务流程。
                    or _step_succeeded(merged_results, dep) # 调用这行代码对应的处理能力，推进当前业务流程。
                )
            ]
            if failed_deps:  # 判断 failed_deps，决定是否进入这个处理分支。
                current_results[step_name] = f"skipped: dependency failed {failed_deps}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                merged_results[step_name] = current_results[step_name] # 执行当前语句，完成该位置对应的数据处理或流程控制。
                logger.warning(f"[{step_name}] skipped due to dependency {failed_deps}")  # 记录运行日志，用于观察流程状态和排查问题。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            for attempt in range(3):  # 遍历数据集合，逐项执行同一套处理逻辑。
                try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                    step_start = time.time() # 设置 step_start，保存后续处理需要使用的值。
                    count = await step_func(date) # 设置 count，保存后续处理需要使用的值。
                    elapsed = time.time() - step_start # 设置 elapsed，保存后续处理需要使用的值。
                    current_results[step_name] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        f"success:{count if count is not None else '?'}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    )
                    merged_results[step_name] = current_results[step_name] # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
                        f"[{step_name}] success elapsed={elapsed:.1f}s date={date} count={count}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    )
                    break # 执行当前语句，完成该位置对应的数据处理或流程控制。
                except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                    logger.warning(f"[{step_name}] attempt {attempt + 1} failed: {exc}")  # 记录运行日志，用于观察流程状态和排查问题。
                    if attempt == 2:  # 判断 attempt == 2，决定是否进入这个处理分支。
                        current_results[step_name] = f"failed: {exc}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        merged_results[step_name] = current_results[step_name] # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        logger.error(f"[{step_name}] all retries failed")  # 记录运行日志，用于观察流程状态和排查问题。
                    else:  # 处理上一个条件不成立时的备用逻辑。
                        await asyncio.sleep(5)  # 等待异步任务完成，再继续执行后面的逻辑。

            await asyncio.sleep(INTER_COLLECTOR_DELAY)  # 等待异步任务完成，再继续执行后面的逻辑。

        persisted_results = { # 设置 persisted_results，保存后续处理需要使用的值。
            step: merged_results.get(step, "missing") # 调用这行代码对应的处理能力，推进当前业务流程。
            for step in all_steps  # 遍历数据集合，逐项执行同一套处理逻辑。
        }
        success_count = sum(1 for step in required_steps if _step_succeeded(persisted_results, step)) # 设置 success_count，保存后续处理需要使用的值。
        failed_steps = [ # 设置 failed_steps，保存后续处理需要使用的值。
            step # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for step in required_steps  # 遍历数据集合，逐项执行同一套处理逻辑。
            if not _step_succeeded(persisted_results, step)  # 判断 not _step_succeeded(persisted_results, step)，决定是否进入这个处理分支。
            and not str(persisted_results.get(step, "")).startswith("skipped") # 调用这行代码对应的处理能力，推进当前业务流程。
        ]
        total_elapsed = time.time() - start_time # 设置 total_elapsed，保存后续处理需要使用的值。
        logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
            "daily sync done elapsed=%.0fs success=%s/%s failed=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            total_elapsed, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            success_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            len(required_steps), # 调用这行代码对应的处理能力，推进当前业务流程。
            failed_steps or "none", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )

        _last_sync_results = persisted_results # 设置 _last_sync_results，保存后续处理需要使用的值。
        _last_sync_time = datetime.now().strftime("%H:%M:%S") # 设置 _last_sync_time，保存后续处理需要使用的值。
        if bool(_sync_runtime_state.get("running")):  # 判断 bool(_sync_runtime_state.get("running"))，决定是否进入这个处理分支。
            _update_sync_runtime( # 调用这行代码对应的处理能力，推进当前业务流程。
                currentStep=None, # 设置 currentStep，保存后续处理需要使用的值。
                currentStepIndex=0, # 设置 currentStepIndex，保存后续处理需要使用的值。
                completedSteps=len(target_steps), # 设置 completedSteps，保存后续处理需要使用的值。
                totalSteps=len(target_steps), # 设置 totalSteps，保存后续处理需要使用的值。
                lastError=None, # 设置 lastError，保存后续处理需要使用的值。
            )

        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            log = SyncLog( # 设置 log，保存后续处理需要使用的值。
                date=date, # 设置 date，保存后续处理需要使用的值。
                timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"), # 设置 timestamp，保存后续处理需要使用的值。
                results=json.dumps(persisted_results, ensure_ascii=False), # 设置 results，保存后续处理需要使用的值。
                success_count=success_count, # 设置 success_count，保存后续处理需要使用的值。
                total_count=len(required_steps), # 设置 total_count，保存后续处理需要使用的值。
            )
            session.add(log)  # 把数据对象加入数据库会话，准备后续提交保存。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

        return persisted_results  # 返回当前函数的处理结果或页面要渲染的结构。


async def backfill_calendar_next_date(date: str) -> int:  # 定义 backfill_calendar_next_date 函数，把这段可复用处理逻辑集中封装。
    """Backfill previous open-day next_date pointer in trade_calendar."""
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        prev_entry = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(TradeCalendar)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(TradeCalendar.next_date.is_(None))  # type: ignore
            .where(TradeCalendar.date < date) # 调用这行代码对应的处理能力，推进当前业务流程。
            .order_by(TradeCalendar.date.desc()) # 调用这行代码对应的处理能力，推进当前业务流程。
            .limit(1) # 调用这行代码对应的处理能力，推进当前业务流程。
        ).first() # 调用这行代码对应的处理能力，推进当前业务流程。

        if prev_entry:  # 判断 prev_entry，决定是否进入这个处理分支。
            prev_entry.next_date = date # 执行当前语句，完成该位置对应的数据处理或流程控制。
            session.add(prev_entry)  # 把数据对象加入数据库会话，准备后续提交保存。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
            logger.info(f"[calendar_backfill] {prev_entry.date} -> next_date={date}")  # 记录运行日志，用于观察流程状态和排查问题。
            return 1  # 返回当前函数的处理结果或页面要渲染的结构。

    logger.info("[calendar_backfill] no-op")  # 记录运行日志，用于观察流程状态和排查问题。
    return 0  # 返回当前函数的处理结果或页面要渲染的结构。


async def import_trade_calendar() -> None:  # 定义 import_trade_calendar 函数，把这段可复用处理逻辑集中封装。
    """Import full trading calendar from AkShare."""
    import akshare as ak  # 导入依赖模块或业务对象，供后续代码使用。

    logger.info("importing trade calendar...")  # 记录运行日志，用于观察流程状态和排查问题。
    df = ak.tool_trade_date_hist_sina() # 设置 df，保存后续处理需要使用的值。
    dates = sorted(pd.to_datetime(df["trade_date"]).dt.strftime("%Y-%m-%d").tolist()) # 设置 dates，保存后续处理需要使用的值。

    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        session.exec(delete(TradeCalendar))  # 执行数据库查询，读取后续接口或计算需要的数据。
        session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

        for i, date_str in enumerate(dates):  # 遍历数据集合，逐项执行同一套处理逻辑。
            pre = dates[i - 1] if i > 0 else None # 设置 pre，保存后续处理需要使用的值。
            nxt = dates[i + 1] if i < len(dates) - 1 else None # 设置 nxt，保存后续处理需要使用的值。
            session.add(  # 把数据对象加入数据库会话，准备后续提交保存。
                TradeCalendar( # 调用这行代码对应的处理能力，推进当前业务流程。
                    date=date_str, # 设置 date，保存后续处理需要使用的值。
                    is_open=True, # 设置 is_open，保存后续处理需要使用的值。
                    pre_date=pre, # 设置 pre_date，保存后续处理需要使用的值。
                    next_date=nxt, # 设置 next_date，保存后续处理需要使用的值。
                )
            )
        session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

    logger.info(f"trade calendar imported rows={len(dates)}")  # 记录运行日志，用于观察流程状态和排查问题。


async def _run_sync_dates_job(  # 定义 _run_sync_dates_job 函数，把这段可复用处理逻辑集中封装。
    dates: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    source: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    missing_only: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    inter_date_delay_seconds: int = 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    runtime_dates = _get_runtime_dates(dates) # 设置 runtime_dates，保存后续处理需要使用的值。
    if not bool(_sync_runtime_state.get("running")):  # 判断 not bool(_sync_runtime_state.get("running"))，决定是否进入这个处理分支。
        _begin_sync_runtime( # 调用这行代码对应的处理能力，推进当前业务流程。
            source=source, # 设置 source，保存后续处理需要使用的值。
            mode="missing_only" if missing_only else "full", # 设置 mode，保存后续处理需要使用的值。
            dates=runtime_dates, # 设置 dates，保存后续处理需要使用的值。
            message=f"{source} started", # 设置 message，保存后续处理需要使用的值。
        )
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        for index, date_str in enumerate(runtime_dates, start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
            _update_sync_runtime( # 调用这行代码对应的处理能力，推进当前业务流程。
                currentDate=date_str, # 设置 currentDate，保存后续处理需要使用的值。
                currentDateIndex=index, # 设置 currentDateIndex，保存后续处理需要使用的值。
                completedDates=index - 1, # 设置 completedDates，保存后续处理需要使用的值。
                pendingDates=runtime_dates[index - 1 :], # 设置 pendingDates，保存后续处理需要使用的值。
                currentStep=None, # 设置 currentStep，保存后续处理需要使用的值。
                currentStepIndex=0, # 设置 currentStepIndex，保存后续处理需要使用的值。
                completedSteps=0, # 设置 completedSteps，保存后续处理需要使用的值。
                totalSteps=0, # 设置 totalSteps，保存后续处理需要使用的值。
                lastError=None, # 设置 lastError，保存后续处理需要使用的值。
            )
            try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                await run_daily_sync(date_str, missing_only=missing_only)  # 等待异步任务完成，再继续执行后面的逻辑。
            except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                logger.error("%s failed date=%s: %s", source, date_str, exc, exc_info=True)  # 记录运行日志，用于观察流程状态和排查问题。
                _update_sync_runtime(lastError=str(exc)) # 调用这行代码对应的处理能力，推进当前业务流程。

            _update_sync_runtime( # 调用这行代码对应的处理能力，推进当前业务流程。
                completedDates=index, # 设置 completedDates，保存后续处理需要使用的值。
                pendingDates=runtime_dates[index:], # 设置 pendingDates，保存后续处理需要使用的值。
                currentStep=None, # 设置 currentStep，保存后续处理需要使用的值。
                currentStepIndex=0, # 设置 currentStepIndex，保存后续处理需要使用的值。
                completedSteps=0, # 设置 completedSteps，保存后续处理需要使用的值。
                totalSteps=0, # 设置 totalSteps，保存后续处理需要使用的值。
            )
            if inter_date_delay_seconds > 0 and index < len(runtime_dates):  # 判断 inter_date_delay_seconds > 0 and index < len(runtime_dates)，决定是否进入这个处理分支。
                await asyncio.sleep(inter_date_delay_seconds)  # 等待异步任务完成，再继续执行后面的逻辑。
    finally:  # 无论成功还是失败都执行这里的收尾逻辑。
        _finish_sync_runtime() # 调用这行代码对应的处理能力，推进当前业务流程。


def _clear_active_sync_task(task: asyncio.Task | None) -> None:  # 定义 _clear_active_sync_task 函数，把这段可复用处理逻辑集中封装。
    global _active_sync_task # 执行当前语句，完成该位置对应的数据处理或流程控制。

    if task is not None:  # 判断 task is not None，决定是否进入这个处理分支。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            task.result() # 调用这行代码对应的处理能力，推进当前业务流程。
        except asyncio.CancelledError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("background sync task cancelled")  # 记录运行日志，用于观察流程状态和排查问题。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.error("background sync task failed: %s", exc, exc_info=True)  # 记录运行日志，用于观察流程状态和排查问题。
    if _active_sync_task is task:  # 判断 _active_sync_task is task，决定是否进入这个处理分支。
        _active_sync_task = None # 设置 _active_sync_task，保存后续处理需要使用的值。


def start_background_batch_sync(dates: list[str], *, missing_only: bool) -> bool:  # 定义 start_background_batch_sync 函数，把这段可复用处理逻辑集中封装。
    global _active_sync_task # 执行当前语句，完成该位置对应的数据处理或流程控制。

    if is_sync_task_running():  # 判断 is_sync_task_running()，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    runtime_dates = _get_runtime_dates(dates) # 设置 runtime_dates，保存后续处理需要使用的值。
    _begin_sync_runtime( # 调用这行代码对应的处理能力，推进当前业务流程。
        source="manual_batch", # 设置 source，保存后续处理需要使用的值。
        mode="missing_only" if missing_only else "full", # 设置 mode，保存后续处理需要使用的值。
        dates=runtime_dates, # 设置 dates，保存后续处理需要使用的值。
        message="manual_batch started", # 设置 message，保存后续处理需要使用的值。
    )
    task = asyncio.create_task( # 设置 task，保存后续处理需要使用的值。
        _run_sync_dates_job( # 调用这行代码对应的处理能力，推进当前业务流程。
            runtime_dates, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            source="manual_batch", # 设置 source，保存后续处理需要使用的值。
            missing_only=missing_only, # 设置 missing_only，保存后续处理需要使用的值。
        )
    )
    _active_sync_task = task # 设置 _active_sync_task，保存后续处理需要使用的值。
    task.add_done_callback(_clear_active_sync_task) # 调用这行代码对应的处理能力，推进当前业务流程。
    return True  # 返回当前函数的处理结果或页面要渲染的结构。


async def startup_backfill() -> None:  # 定义 startup_backfill 函数，把这段可复用处理逻辑集中封装。
    """At startup, backfill missing/incomplete syncs for recent open days."""
    global _startup_backfill_running # 执行当前语句，完成该位置对应的数据处理或流程控制。

    _startup_backfill_running = True # 设置 _startup_backfill_running，保存后续处理需要使用的值。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            count = session.exec(select(func.count()).select_from(TradeCalendar)).one()  # 执行数据库查询，读取后续接口或计算需要的数据。
            if count == 0:  # 判断 count == 0，决定是否进入这个处理分支。
                logger.info("trade_calendar empty, importing full calendar")  # 记录运行日志，用于观察流程状态和排查问题。
                await import_trade_calendar()  # 等待异步任务完成，再继续执行后面的逻辑。

        from app.utils.date_utils import is_trade_day, load_trade_calendar  # 导入依赖模块或业务对象，供后续代码使用。

        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            load_trade_calendar(session) # 调用这行代码对应的处理能力，推进当前业务流程。

        recent_dates: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        d = datetime.now() # 设置 d，保存后续处理需要使用的值。
        for _ in range(30):  # look back 30 natural days to get 14 open days.
            d -= timedelta(days=1) # 调用这行代码对应的处理能力，推进当前业务流程。
            ds = d.strftime("%Y-%m-%d") # 设置 ds，保存后续处理需要使用的值。
            if is_trade_day(ds):  # 判断 is_trade_day(ds)，决定是否进入这个处理分支。
                recent_dates.append(ds) # 调用这行代码对应的处理能力，推进当前业务流程。
                if len(recent_dates) >= 14:  # 判断 len(recent_dates) >= 14，决定是否进入这个处理分支。
                    break # 执行当前语句，完成该位置对应的数据处理或流程控制。

        required_steps = get_required_sync_step_names() # 设置 required_steps，保存后续处理需要使用的值。
        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            missing = sorted(_find_incomplete_dates(session, recent_dates, required_steps)) # 设置 missing，保存后续处理需要使用的值。

        if not missing:  # 判断 not missing，决定是否进入这个处理分支。
            logger.info("recent 14 trade days are complete, no startup backfill needed")  # 记录运行日志，用于观察流程状态和排查问题。
            return # 返回计算或组装后的结果，交给调用方继续使用。

        logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
            "startup backfill needed dates=%s required_steps=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            missing, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            required_steps, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        await _run_sync_dates_job(  # 等待异步任务完成，再继续执行后面的逻辑。
            missing, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            source="startup_backfill", # 设置 source，保存后续处理需要使用的值。
            missing_only=True, # 设置 missing_only，保存后续处理需要使用的值。
            inter_date_delay_seconds=5, # 设置 inter_date_delay_seconds，保存后续处理需要使用的值。
        )

        logger.info("startup backfill complete")  # 记录运行日志，用于观察流程状态和排查问题。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.error(f"startup backfill init failed: {exc}", exc_info=True)  # 记录运行日志，用于观察流程状态和排查问题。
    finally:  # 无论成功还是失败都执行这里的收尾逻辑。
        _startup_backfill_running = False # 设置 _startup_backfill_running，保存后续处理需要使用的值。


async def daily_sync_loop() -> None:  # 定义 daily_sync_loop 函数，把这段可复用处理逻辑集中封装。
    """Daily sync loop.

    Rules: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    1. First run each trade day at SYNC_HOUR:SYNC_MINUTE, force full sync. # 执行当前语句，完成该位置对应的数据处理或流程控制。
    2. If not complete, retry every SYNC_RETRY_INTERVAL_MINUTES with missing_only sync. # 执行当前语句，完成该位置对应的数据处理或流程控制。
    3. Stop retrying once current trade day reaches complete state. # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """
    from app.config import (  # 导入依赖模块或业务对象，供后续代码使用。
        SYNC_HOUR, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        SYNC_MINUTE, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        SYNC_RETRY_INTERVAL_MINUTES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    from app.services.auction import refresh_auction_snapshots_for_date  # 导入依赖模块或业务对象，供后续代码使用。
    from app.utils.date_utils import is_trade_day  # 导入依赖模块或业务对象，供后续代码使用。

    retry_seconds = max(60, SYNC_RETRY_INTERVAL_MINUTES * 60) # 设置 retry_seconds，保存后续处理需要使用的值。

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

    while True:  # 在条件成立期间持续执行循环处理。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            if _startup_backfill_running:  # 判断 _startup_backfill_running，决定是否进入这个处理分支。
                await asyncio.sleep(60)  # 等待异步任务完成，再继续执行后面的逻辑。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            now = datetime.now() # 设置 now，保存后续处理需要使用的值。
            today = now.strftime("%Y-%m-%d") # 设置 today，保存后续处理需要使用的值。
            required_steps = get_required_sync_step_names() # 设置 required_steps，保存后续处理需要使用的值。

            if not is_trade_day(today):  # 判断 not is_trade_day(today)，决定是否进入这个处理分支。
                next_trigger = _next_daily_trigger(now) # 设置 next_trigger，保存后续处理需要使用的值。
                wait_seconds = max(1, int((next_trigger - now).total_seconds())) # 设置 wait_seconds，保存后续处理需要使用的值。
                logger.debug(  # 记录运行日志，用于观察流程状态和排查问题。
                    "%s is not a trade day, next sync check at %s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    today, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    next_trigger.strftime("%Y-%m-%d %H:%M:%S"), # 调用这行代码对应的处理能力，推进当前业务流程。
                )
                await asyncio.sleep(wait_seconds)  # 等待异步任务完成，再继续执行后面的逻辑。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            first_trigger_today = now.replace( # 设置 first_trigger_today，保存后续处理需要使用的值。
                hour=SYNC_HOUR, # 设置 hour，保存后续处理需要使用的值。
                minute=SYNC_MINUTE, # 设置 minute，保存后续处理需要使用的值。
                second=0, # 设置 second，保存后续处理需要使用的值。
                microsecond=0, # 设置 microsecond，保存后续处理需要使用的值。
            )
            if now < first_trigger_today:  # 判断 now < first_trigger_today，决定是否进入这个处理分支。
                wait_seconds = max(1, int((first_trigger_today - now).total_seconds())) # 设置 wait_seconds，保存后续处理需要使用的值。
                await asyncio.sleep(wait_seconds)  # 等待异步任务完成，再继续执行后面的逻辑。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
                previous_results = _latest_results_for_date(session, today) # 设置 previous_results，保存后续处理需要使用的值。

            today_complete = _is_sync_results_complete(previous_results, required_steps) # 设置 today_complete，保存后续处理需要使用的值。
            if today_complete:  # 判断 today_complete，决定是否进入这个处理分支。
                next_trigger = _next_daily_trigger(now) # 设置 next_trigger，保存后续处理需要使用的值。
                wait_seconds = max(1, int((next_trigger - now).total_seconds())) # 设置 wait_seconds，保存后续处理需要使用的值。
                await asyncio.sleep(wait_seconds)  # 等待异步任务完成，再继续执行后面的逻辑。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            first_run_today = not bool(previous_results) # 设置 first_run_today，保存后续处理需要使用的值。
            missing_only = not first_run_today # 设置 missing_only，保存后续处理需要使用的值。
            logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
                "detected pending sync date=%s mode=%s required_steps=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                today, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "full_first_run" if first_run_today else "missing_only_retry", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                required_steps, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
            try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                await run_daily_sync(date=today, missing_only=missing_only)  # 等待异步任务完成，再继续执行后面的逻辑。
            except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                logger.error(f"sync failed: {exc}")  # 记录运行日志，用于观察流程状态和排查问题。

            if _is_date_sync_complete(today, required_steps):  # 判断 _is_date_sync_complete(today, required_steps)，决定是否进入这个处理分支。
                try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                    auction_snapshots = await refresh_auction_snapshots_for_date( # 设置 auction_snapshots，保存后续处理需要使用的值。
                        date=today, # 设置 date，保存后续处理需要使用的值。
                        include_prep=True, # 设置 include_prep，保存后续处理需要使用的值。
                        live_metric_limit=200, # 设置 live_metric_limit，保存后续处理需要使用的值。
                    )
                    logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
                        "auction post-sync persisted date=%s live=%s prep=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        today, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        auction_snapshots.get("live").snapshot_time if auction_snapshots.get("live") else "", # 调用这行代码对应的处理能力，推进当前业务流程。
                        auction_snapshots.get("prep").snapshot_time if auction_snapshots.get("prep") else "", # 调用这行代码对应的处理能力，推进当前业务流程。
                    )
                except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                    logger.warning("auction post-sync persist failed date=%s error=%s", today, exc)  # 记录运行日志，用于观察流程状态和排查问题。

                now_after = datetime.now() # 设置 now_after，保存后续处理需要使用的值。
                next_trigger = _next_daily_trigger(now_after) # 设置 next_trigger，保存后续处理需要使用的值。
                wait_seconds = max(1, int((next_trigger - now_after).total_seconds())) # 设置 wait_seconds，保存后续处理需要使用的值。
                logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
                    "today sync complete date=%s next trigger=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    today, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    next_trigger.strftime("%Y-%m-%d %H:%M:%S"), # 调用这行代码对应的处理能力，推进当前业务流程。
                )
                await asyncio.sleep(wait_seconds)  # 等待异步任务完成，再继续执行后面的逻辑。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
                "today sync incomplete date=%s retry in %s minutes", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                today, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                SYNC_RETRY_INTERVAL_MINUTES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
            await asyncio.sleep(retry_seconds)  # 等待异步任务完成，再继续执行后面的逻辑。

        except asyncio.CancelledError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.info("daily sync loop cancelled")  # 记录运行日志，用于观察流程状态和排查问题。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.error(f"daily sync loop error: {exc}", exc_info=True)  # 记录运行日志，用于观察流程状态和排查问题。
            await asyncio.sleep(60)  # 等待异步任务完成，再继续执行后面的逻辑。


async def intraday_sync_loop() -> None:  # 定义 intraday_sync_loop 函数，把这段可复用处理逻辑集中封装。
    """Periodic intraday candidate-pool refresh loop."""
    from app.config import (  # 导入依赖模块或业务对象，供后续代码使用。
        ENABLE_INTRADAY_SYNC, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        INTRADAY_SYNC_INTERVAL_SECONDS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    from app.services.auction import refresh_today_auction_snapshot_if_needed  # 导入依赖模块或业务对象，供后续代码使用。
    from app.services.intraday import refresh_today_intraday_snapshot_if_needed  # 导入依赖模块或业务对象，供后续代码使用。

    global _last_intraday_sync_time # 执行当前语句，完成该位置对应的数据处理或流程控制。
    interval_seconds = max(30, int(INTRADAY_SYNC_INTERVAL_SECONDS)) # 设置 interval_seconds，保存后续处理需要使用的值。

    while True:  # 在条件成立期间持续执行循环处理。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            if not ENABLE_INTRADAY_SYNC:  # 判断 not ENABLE_INTRADAY_SYNC，决定是否进入这个处理分支。
                await asyncio.sleep(300)  # 等待异步任务完成，再继续执行后面的逻辑。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            if _startup_backfill_running:  # 判断 _startup_backfill_running，决定是否进入这个处理分支。
                await asyncio.sleep(60)  # 等待异步任务完成，再继续执行后面的逻辑。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            snapshot = await refresh_today_intraday_snapshot_if_needed() # 设置 snapshot，保存后续处理需要使用的值。
            if snapshot is not None and snapshot.snapshot_time:  # 判断 snapshot is not None and snapshot.snapshot_time，决定是否进入这个处理分支。
                _last_intraday_sync_time = snapshot.snapshot_time # 设置 _last_intraday_sync_time，保存后续处理需要使用的值。
                logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
                    "intraday sync updated snapshot=%s candidates=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    snapshot.snapshot_time, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    len(snapshot.candidates), # 调用这行代码对应的处理能力，推进当前业务流程。
                )

            auction_snapshot = await refresh_today_auction_snapshot_if_needed() # 设置 auction_snapshot，保存后续处理需要使用的值。
            if auction_snapshot is not None and auction_snapshot.snapshot_time:  # 判断 auction_snapshot is not None and auction_snapshot.snapshot_time，决定是否进入这个处理分支。
                logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
                    "auction sync updated snapshot=%s stocks=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    auction_snapshot.snapshot_time, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    len(auction_snapshot.stocks), # 调用这行代码对应的处理能力，推进当前业务流程。
                )

            await asyncio.sleep(interval_seconds)  # 等待异步任务完成，再继续执行后面的逻辑。
        except asyncio.CancelledError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.info("intraday sync loop cancelled")  # 记录运行日志，用于观察流程状态和排查问题。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.error(f"intraday sync loop error: {exc}", exc_info=True)  # 记录运行日志，用于观察流程状态和排查问题。
            await asyncio.sleep(60)  # 等待异步任务完成，再继续执行后面的逻辑。


def get_sync_results() -> dict:  # 定义 get_sync_results 函数，把这段可复用处理逻辑集中封装。
    return _last_sync_results  # 返回当前函数的处理结果或页面要渲染的结构。


def get_sync_time() -> str | None:  # 定义 get_sync_time 函数，把这段可复用处理逻辑集中封装。
    return _last_sync_time  # 返回当前函数的处理结果或页面要渲染的结构。


def get_intraday_sync_time() -> str | None:  # 定义 get_intraday_sync_time 函数，把这段可复用处理逻辑集中封装。
    return _last_intraday_sync_time  # 返回当前函数的处理结果或页面要渲染的结构。


def is_startup_backfill_running() -> bool:  # 定义 is_startup_backfill_running 函数，把这段可复用处理逻辑集中封装。
    return _startup_backfill_running  # 返回当前函数的处理结果或页面要渲染的结构。


def is_sync_task_running() -> bool:  # 定义 is_sync_task_running 函数，把这段可复用处理逻辑集中封装。
    task_alive = _active_sync_task is not None and not _active_sync_task.done() # 设置 task_alive，保存后续处理需要使用的值。
    return bool(_sync_runtime_state.get("running")) or task_alive or _sync_lock.locked()  # 返回当前函数的处理结果或页面要渲染的结构。


def get_sync_runtime_status() -> dict[str, object]:  # 定义 get_sync_runtime_status 函数，把这段可复用处理逻辑集中封装。
    status = dict(_sync_runtime_state) # 设置 status，保存后续处理需要使用的值。
    status["pendingDates"] = list(status.get("pendingDates") or []) # 调用这行代码对应的处理能力，推进当前业务流程。
    return status  # 返回当前函数的处理结果或页面要渲染的结构。


def get_fallback_reason() -> str:  # 定义 get_fallback_reason 函数，把这段可复用处理逻辑集中封装。
    """Get concept enrichment fallback reason for admin status page."""
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        from app.collectors.limitup import concept_enrichment_stats  # 导入依赖模块或业务对象，供后续代码使用。

        stats = concept_enrichment_stats # 设置 stats，保存后续处理需要使用的值。
        if stats.get("reason", "none") != "none":  # 判断 stats.get("reason", "none") != "none"，决定是否进入这个处理分支。
            return stats["reason"]  # 返回当前函数的处理结果或页面要渲染的结构。
        if stats.get("fallback", 0) > 0 and stats.get("enriched", 0) == 0:  # 判断 stats.get("fallback", 0) > 0 and stats.get("enriched", 0) == 0，决定是否进入这个处理分支。
            return "global_error_budget_exceeded"  # 返回当前函数的处理结果或页面要渲染的结构。
        return "none"  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return "none"  # 返回当前函数的处理结果或页面要渲染的结构。
