"""
文件说明：NewsNow 快讯接口路由。
作用：定义 FastAPI 路由函数，接收前端请求并调用服务层返回业务数据。
"""

import httpx  # 导入依赖模块或业务对象，供后续代码使用。
from fastapi import APIRouter, HTTPException, Query  # 导入依赖模块或业务对象，供后续代码使用。

from app.models.responses import (  # 导入依赖模块或业务对象，供后续代码使用。
    ApiResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    NewsNowFeedResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    NewsNowSourceResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.services.newsnow import fetch_feed, fetch_home_feed, list_sources  # 导入依赖模块或业务对象，供后续代码使用。

router = APIRouter(prefix="/api/newsnow", tags=["newsnow"]) # 设置 router，保存后续处理需要使用的值。


@router.get("/sources")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_sources(  # 定义 get_sources 函数，把这段可复用处理逻辑集中封装。
    column: str | None = Query(  # 定义接口查询参数的默认值、校验规则或说明。
        None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        description="source column filter: finance/tech/china/world", # 设置 description，保存后续处理需要使用的值。
    ),
) -> ApiResponse[list[NewsNowSourceResponse]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        rows = list_sources(column=column) # 设置 rows，保存后续处理需要使用的值。
    except (FileNotFoundError, ValueError) as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        raise HTTPException(status_code=500, detail=str(exc)) from exc  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    return ApiResponse.ok(data=[NewsNowSourceResponse(**item) for item in rows])  # 返回当前函数的处理结果或页面要渲染的结构。


@router.get("/feed")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_feed(  # 定义 get_feed 函数，把这段可复用处理逻辑集中封装。
    source_id: str = Query(..., alias="sourceId", description="NewsNow source id"),  # 定义接口查询参数的默认值、校验规则或说明。
    count: int = Query(20, ge=1, le=50, description="max items"),  # 定义接口查询参数的默认值、校验规则或说明。
    prefer_cache: bool = Query(False, alias="preferCache", description="prefer DB cache"),  # 定义接口查询参数的默认值、校验规则或说明。
) -> ApiResponse[NewsNowFeedResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = await fetch_feed( # 设置 payload，保存后续处理需要使用的值。
            source_id=source_id, # 设置 source_id，保存后续处理需要使用的值。
            count=count, # 设置 count，保存后续处理需要使用的值。
            prefer_cache=prefer_cache, # 设置 prefer_cache，保存后续处理需要使用的值。
        )
    except LookupError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        raise HTTPException(status_code=404, detail=str(exc)) from exc  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    except httpx.HTTPStatusError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        raise HTTPException(  # 主动抛出异常，中止当前流程并把错误交给上层处理。
            status_code=502, # 设置 status_code，保存后续处理需要使用的值。
            detail=f"NewsNow upstream returned HTTP {exc.response.status_code}", # 设置 detail，保存后续处理需要使用的值。
        ) from exc # 执行当前语句，完成该位置对应的数据处理或流程控制。
    except httpx.HTTPError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        raise HTTPException(  # 主动抛出异常，中止当前流程并把错误交给上层处理。
            status_code=502, # 设置 status_code，保存后续处理需要使用的值。
            detail=f"NewsNow upstream request failed: {exc}", # 设置 detail，保存后续处理需要使用的值。
        ) from exc # 执行当前语句，完成该位置对应的数据处理或流程控制。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        raise HTTPException(  # 主动抛出异常，中止当前流程并把错误交给上层处理。
            status_code=502, # 设置 status_code，保存后续处理需要使用的值。
            detail=f"NewsNow upstream request failed: {exc}", # 设置 detail，保存后续处理需要使用的值。
        ) from exc # 执行当前语句，完成该位置对应的数据处理或流程控制。

    return ApiResponse.ok(data=NewsNowFeedResponse(**payload))  # 返回当前函数的处理结果或页面要渲染的结构。


@router.get("/home-feed")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_home_feed(  # 定义 get_home_feed 函数，把这段可复用处理逻辑集中封装。
    column: str = Query("finance", description="default source column"),  # 定义接口查询参数的默认值、校验规则或说明。
    count: int = Query(20, ge=1, le=50, description="max items"),  # 定义接口查询参数的默认值、校验规则或说明。
) -> ApiResponse[NewsNowFeedResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = await fetch_home_feed(count=count, column=column) # 设置 payload，保存后续处理需要使用的值。
    except LookupError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        raise HTTPException(status_code=404, detail=str(exc)) from exc  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        raise HTTPException(  # 主动抛出异常，中止当前流程并把错误交给上层处理。
            status_code=502, # 设置 status_code，保存后续处理需要使用的值。
            detail=f"NewsNow upstream request failed: {exc}", # 设置 detail，保存后续处理需要使用的值。
        ) from exc # 执行当前语句，完成该位置对应的数据处理或流程控制。

    return ApiResponse.ok(data=NewsNowFeedResponse(**payload))  # 返回当前函数的处理结果或页面要渲染的结构。
