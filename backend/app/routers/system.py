"""
文件说明：系统状态与设置接口路由。
作用：定义 FastAPI 路由函数，接收前端请求并调用服务层返回业务数据。
"""

import time  # 导入依赖模块或业务对象，供后续代码使用。

from fastapi import APIRouter, HTTPException, Query, Request  # 导入依赖模块或业务对象，供后续代码使用。
from pydantic import Field  # 导入依赖模块或业务对象，供后续代码使用。

from app import config as app_config  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.base import RequestModel  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.responses import (  # 导入依赖模块或业务对象，供后续代码使用。
    ApiResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ExternalWindResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    NewsNowSettingsResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    NewsNowSettingsUpdate, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    SystemStatusResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.services.external_wind_archive import get_external_wind  # 导入依赖模块或业务对象，供后续代码使用。
from app.services.performance_test import run_performance_test_suite  # 导入依赖模块或业务对象，供后续代码使用。
from app.utils.date_utils import get_last_sync_date, get_trade_calendar_status  # 导入依赖模块或业务对象，供后续代码使用。

router = APIRouter(prefix="/api/system", tags=["system"]) # 设置 router，保存后续处理需要使用的值。


class PerformanceTestRunRequest(RequestModel):  # 定义 PerformanceTestRunRequest 类，用来描述数据模型、配置或业务对象。
    mode: str = "full" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    target_date: str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    repeat_count: int = Field(default=10, ge=1, le=50) # 调用这行代码对应的处理能力，推进当前业务流程。
    concurrency: int = Field(default=10, ge=1, le=50) # 调用这行代码对应的处理能力，推进当前业务流程。
    sentiment_days: int = Field(default=10, ge=1, le=60) # 调用这行代码对应的处理能力，推进当前业务流程。
    market_history_days: int = Field(default=20, ge=5, le=90) # 调用这行代码对应的处理能力，推进当前业务流程。
    news_limit: int = Field(default=20, ge=1, le=100) # 调用这行代码对应的处理能力，推进当前业务流程。
    latency_endpoints: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    concurrency_endpoints: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


@router.get("/status")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_system_status() -> ApiResponse[SystemStatusResponse]:  # 定义 get_system_status 函数，把这段可复用处理逻辑集中封装。
    calendar = get_trade_calendar_status() # 设置 calendar，保存后续处理需要使用的值。
    payload = SystemStatusResponse( # 设置 payload，保存后续处理需要使用的值。
        online=True, # 设置 online，保存后续处理需要使用的值。
        mode="realtime", # 设置 mode，保存后续处理需要使用的值。
        server_time=int(time.time() * 1000), # 设置 server_time，保存后续处理需要使用的值。
        last_sync_date=get_last_sync_date(), # 设置 last_sync_date，保存后续处理需要使用的值。
        trade_calendar_loaded=bool(calendar.get("loaded")), # 设置 trade_calendar_loaded，保存后续处理需要使用的值。
        trade_calendar_open_days=int(calendar.get("openDays", 0)), # 设置 trade_calendar_open_days，保存后续处理需要使用的值。
        trade_calendar_policy=str(calendar.get("fallbackPolicy", "")), # 设置 trade_calendar_policy，保存后续处理需要使用的值。
    )
    return ApiResponse.ok(data=payload)  # 返回当前函数的处理结果或页面要渲染的结构。


@router.get("/external-wind")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_external_wind_data(  # 定义 get_external_wind_data 函数，把这段可复用处理逻辑集中封装。
    date: str | None = Query(default=None, description="A-share trade date, format YYYY-MM-DD"),  # 定义接口查询参数的默认值、校验规则或说明。
) -> ApiResponse[ExternalWindResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload = await get_external_wind(requested_date=date) # 设置 payload，保存后续处理需要使用的值。
    return ApiResponse.ok(data=ExternalWindResponse(**payload))  # 返回当前函数的处理结果或页面要渲染的结构。


@router.get("/newsnow-settings")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_newsnow_settings() -> ApiResponse[NewsNowSettingsResponse]:  # 定义 get_newsnow_settings 函数，把这段可复用处理逻辑集中封装。
    payload = NewsNowSettingsResponse(**app_config.get_newsnow_settings()) # 设置 payload，保存后续处理需要使用的值。
    return ApiResponse.ok(data=payload)  # 返回当前函数的处理结果或页面要渲染的结构。


@router.put("/newsnow-settings")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def update_newsnow_settings(  # 定义 update_newsnow_settings 函数，把这段可复用处理逻辑集中封装。
    body: NewsNowSettingsUpdate, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> ApiResponse[NewsNowSettingsResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    normalized_base_url = body.base_url.strip() if isinstance(body.base_url, str) else None # 设置 normalized_base_url，保存后续处理需要使用的值。
    normalized_home = body.home_source_id.strip() # 设置 normalized_home，保存后续处理需要使用的值。
    normalized_whitelist = [item.strip() for item in body.source_whitelist if item.strip()] # 设置 normalized_whitelist，保存后续处理需要使用的值。

    if len(normalized_whitelist) > 200:  # 判断 len(normalized_whitelist) > 200，决定是否进入这个处理分支。
        raise HTTPException(status_code=400, detail="sourceWhitelist cannot exceed 200 items")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        updated = app_config.update_newsnow_settings( # 设置 updated，保存后续处理需要使用的值。
            base_url=normalized_base_url, # 设置 base_url，保存后续处理需要使用的值。
            home_source_id=normalized_home, # 设置 home_source_id，保存后续处理需要使用的值。
            source_whitelist=normalized_whitelist, # 设置 source_whitelist，保存后续处理需要使用的值。
            persist=True, # 设置 persist，保存后续处理需要使用的值。
        )
    except ValueError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        raise HTTPException(status_code=400, detail=str(exc)) from exc  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        raise HTTPException(status_code=500, detail=f"Failed to update settings: {exc}") from exc  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    return ApiResponse.ok(data=NewsNowSettingsResponse(**updated))  # 返回当前函数的处理结果或页面要渲染的结构。


@router.post("/performance-test/run")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def run_performance_test(  # 定义 run_performance_test 函数，把这段可复用处理逻辑集中封装。
    body: PerformanceTestRunRequest, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    request: Request, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> ApiResponse[dict]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    normalized_mode = body.mode.strip().lower() if body.mode else "full" # 设置 normalized_mode，保存后续处理需要使用的值。
    if normalized_mode not in {"latency", "concurrency", "full"}:  # 判断 normalized_mode not in {"latency", "concurrency", "full"}，决定是否进入这个处理分支。
        raise HTTPException(status_code=400, detail="mode must be latency, concurrency, or full")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    target_date = (body.target_date or get_last_sync_date() or "").strip() # 设置 target_date，保存后续处理需要使用的值。
    if not target_date:  # 判断 not target_date，决定是否进入这个处理分支。
        raise HTTPException(status_code=400, detail="targetDate is required")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    base_url = str(request.base_url).rstrip("/") # 设置 base_url，保存后续处理需要使用的值。
    payload = await run_performance_test_suite( # 设置 payload，保存后续处理需要使用的值。
        base_url=base_url, # 设置 base_url，保存后续处理需要使用的值。
        mode=normalized_mode, # 设置 mode，保存后续处理需要使用的值。
        target_date=target_date, # 设置 target_date，保存后续处理需要使用的值。
        repeat_count=body.repeat_count, # 设置 repeat_count，保存后续处理需要使用的值。
        concurrency=body.concurrency, # 设置 concurrency，保存后续处理需要使用的值。
        sentiment_days=body.sentiment_days, # 设置 sentiment_days，保存后续处理需要使用的值。
        market_history_days=body.market_history_days, # 设置 market_history_days，保存后续处理需要使用的值。
        news_limit=body.news_limit, # 设置 news_limit，保存后续处理需要使用的值。
        latency_endpoints=body.latency_endpoints, # 设置 latency_endpoints，保存后续处理需要使用的值。
        concurrency_endpoints=body.concurrency_endpoints, # 设置 concurrency_endpoints，保存后续处理需要使用的值。
    )
    return ApiResponse.ok(data=payload)  # 返回当前函数的处理结果或页面要渲染的结构。
