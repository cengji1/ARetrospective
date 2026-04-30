"""
文件说明：性能测试数据服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
import time  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime  # 导入依赖模块或业务对象，供后续代码使用。
from statistics import mean  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Any  # 导入依赖模块或业务对象，供后续代码使用。

import httpx  # 导入依赖模块或业务对象，供后续代码使用。


LATENCY_DEFAULT_ENDPOINT_KEYS = [ # 设置 LATENCY_DEFAULT_ENDPOINT_KEYS，保存后续处理需要使用的值。
    "health", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "system_status", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "daily_snapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "sentiment_history", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "daily_sectors", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "dragon_list", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "auction_snapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "market_news", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "theme_board", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "market_trend_history", # 执行当前语句，完成该位置对应的数据处理或流程控制。
]

CONCURRENCY_DEFAULT_ENDPOINT_KEYS = [ # 设置 CONCURRENCY_DEFAULT_ENDPOINT_KEYS，保存后续处理需要使用的值。
    "health", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "daily_snapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "sentiment_history", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "dragon_list", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "auction_snapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
]


def _build_endpoint_definitions(  # 定义 _build_endpoint_definitions 函数，把这段可复用处理逻辑集中封装。
    *,
    target_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sentiment_days: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market_history_days: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    news_limit: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, dict[str, Any]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "health": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "key": "health", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "name": "系统健康检查", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "path": "/api/health", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "params": {}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        "system_status": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "key": "system_status", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "name": "系统状态查询", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "path": "/api/system/status", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "params": {}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        "daily_snapshot": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "key": "daily_snapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "name": "日线快照查询", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "path": "/api/daily/snapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "params": {"date": target_date}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        "sentiment_history": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "key": "sentiment_history", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "name": "情绪历史查询", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "path": "/api/sentiment/history", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "params": {"days": sentiment_days, "end_date": target_date}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        "daily_sectors": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "key": "daily_sectors", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "name": "板块数据查询", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "path": "/api/daily/sectors", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "params": {"date": target_date}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        "dragon_list": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "key": "dragon_list", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "name": "龙虎榜列表", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "path": "/api/dragon/list", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "params": {"date": target_date}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        "auction_snapshot": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "key": "auction_snapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "name": "竞价快照查询", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "path": "/api/auction/snapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "params": {"date": target_date}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        "market_news": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "key": "market_news", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "name": "市场新闻查询", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "path": "/api/market/news", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "params": {"date": target_date, "limit": news_limit}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        "theme_board": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "key": "theme_board", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "name": "题材分析-板块", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "path": "/api/theme-analysis/board", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "params": {"date": target_date}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        "market_trend_history": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "key": "market_trend_history", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "name": "市场趋势历史", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "path": "/api/sentiment/market-history", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "params": {"days": market_history_days, "end_date": target_date}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
    }


def _normalize_endpoint_keys(  # 定义 _normalize_endpoint_keys 函数，把这段可复用处理逻辑集中封装。
    requested_keys: list[str] | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    defaults: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    definitions: dict[str, dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    keys = requested_keys or defaults # 设置 keys，保存后续处理需要使用的值。
    normalized: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for key in keys:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if key not in definitions or key in seen:  # 判断 key not in definitions or key in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        normalized.append(key) # 调用这行代码对应的处理能力，推进当前业务流程。
        seen.add(key) # 调用这行代码对应的处理能力，推进当前业务流程。
    return normalized  # 返回当前函数的处理结果或页面要渲染的结构。


def _round_ms(value: float | None) -> float | None:  # 定义 _round_ms 函数，把这段可复用处理逻辑集中封装。
    if value is None:  # 判断 value is None，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    return round(value, 1)  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_latency_rating(avg_ms: float | None) -> str:  # 定义 _build_latency_rating 函数，把这段可复用处理逻辑集中封装。
    if avg_ms is None:  # 判断 avg_ms is None，决定是否进入这个处理分支。
        return "--"  # 返回当前函数的处理结果或页面要渲染的结构。
    if avg_ms <= 8:  # 判断 avg_ms <= 8，决定是否进入这个处理分支。
        return "优秀"  # 返回当前函数的处理结果或页面要渲染的结构。
    if avg_ms <= 30:  # 判断 avg_ms <= 30，决定是否进入这个处理分支。
        return "良好"  # 返回当前函数的处理结果或页面要渲染的结构。
    if avg_ms <= 120:  # 判断 avg_ms <= 120，决定是否进入这个处理分支。
        return "一般"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "较慢"  # 返回当前函数的处理结果或页面要渲染的结构。


async def _measure_request(  # 定义 _measure_request 函数，把这段可复用处理逻辑集中封装。
    client: httpx.AsyncClient, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    definition: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    request_index: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    params = dict(definition["params"]) # 设置 params，保存后续处理需要使用的值。
    params["_benchmark"] = f"{time.time_ns()}-{request_index}" # 调用这行代码对应的处理能力，推进当前业务流程。
    started_at = time.perf_counter() # 设置 started_at，保存后续处理需要使用的值。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        response = await client.get( # 设置 response，保存后续处理需要使用的值。
            definition["path"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            params=params, # 设置 params，保存后续处理需要使用的值。
            headers={ # 设置 headers，保存后续处理需要使用的值。
                "Cache-Control": "no-cache", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "Pragma": "no-cache", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "Accept": "application/json", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
        )
    except httpx.TimeoutException:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return {  # 返回当前函数的处理结果或页面要渲染的结构。
            "ok": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "durationMs": _round_ms((time.perf_counter() - started_at) * 1000), # 调用这行代码对应的处理能力，推进当前业务流程。
            "error": "请求超时", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
    except Exception as exc:  # pragma: no cover - defensive guard
        return {  # 返回当前函数的处理结果或页面要渲染的结构。
            "ok": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "durationMs": _round_ms((time.perf_counter() - started_at) * 1000), # 调用这行代码对应的处理能力，推进当前业务流程。
            "error": str(exc), # 调用这行代码对应的处理能力，推进当前业务流程。
        }

    duration_ms = _round_ms((time.perf_counter() - started_at) * 1000) # 设置 duration_ms，保存后续处理需要使用的值。

    if response.status_code >= 400:  # 判断 response.status_code >= 400，决定是否进入这个处理分支。
        return {  # 返回当前函数的处理结果或页面要渲染的结构。
            "ok": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "durationMs": duration_ms, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "error": f"HTTP {response.status_code}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = response.json() # 设置 payload，保存后续处理需要使用的值。
    except json.JSONDecodeError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return {  # 返回当前函数的处理结果或页面要渲染的结构。
            "ok": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "durationMs": duration_ms, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "error": "响应不是有效 JSON", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }

    if isinstance(payload, dict) and payload.get("code") not in (None, 0):  # 判断 isinstance(payload, dict) and payload.get("code") not in (None, 0)，决定是否进入这个处理分支。
        message = str(payload.get("message") or f"业务码 {payload.get('code')}") # 设置 message，保存后续处理需要使用的值。
        return {  # 返回当前函数的处理结果或页面要渲染的结构。
            "ok": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "durationMs": duration_ms, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "error": message, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }

    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "ok": True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "durationMs": duration_ms, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "error": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _build_item_result(  # 定义 _build_item_result 函数，把这段可复用处理逻辑集中封装。
    definition: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    measurements: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    concurrency: int | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    include_rating: bool = False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    successful = [item for item in measurements if item["ok"]] # 设置 successful，保存后续处理需要使用的值。
    errors = [item["error"] for item in measurements if not item["ok"] and item["error"]] # 设置 errors，保存后续处理需要使用的值。
    durations = [float(item["durationMs"]) for item in successful if item["durationMs"] is not None] # 设置 durations，保存后续处理需要使用的值。
    average_ms = _round_ms(mean(durations)) if durations else None # 设置 average_ms，保存后续处理需要使用的值。
    min_ms = _round_ms(min(durations)) if durations else None # 设置 min_ms，保存后续处理需要使用的值。
    max_ms = _round_ms(max(durations)) if durations else None # 设置 max_ms，保存后续处理需要使用的值。
    success_count = len(successful) # 设置 success_count，保存后续处理需要使用的值。
    failed_count = len(measurements) - success_count # 设置 failed_count，保存后续处理需要使用的值。
    success_rate = round((success_count / len(measurements)) * 100, 1) if measurements else 0.0 # 设置 success_rate，保存后续处理需要使用的值。

    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "key": definition["key"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "name": definition["name"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "path": definition["path"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "params": definition["params"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "concurrency": concurrency, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "averageMs": average_ms, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "minMs": min_ms, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "maxMs": max_ms, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "success": success_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "failed": failed_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "successRate": success_rate, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "rating": _build_latency_rating(average_ms) if include_rating else "", # 调用这行代码对应的处理能力，推进当前业务流程。
        "errorSamples": list(dict.fromkeys(errors))[:3], # 调用这行代码对应的处理能力，推进当前业务流程。
    }


def _build_section_summary(  # 定义 _build_section_summary 函数，把这段可复用处理逻辑集中封装。
    items: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    section_type: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    repeat_count: int | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    concurrency: int | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    averages = [item["averageMs"] for item in items if item["averageMs"] is not None] # 设置 averages，保存后续处理需要使用的值。
    total_success = sum(int(item["success"]) for item in items) # 设置 total_success，保存后续处理需要使用的值。
    total_failed = sum(int(item["failed"]) for item in items) # 设置 total_failed，保存后续处理需要使用的值。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "sectionType": section_type, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "repeatCount": repeat_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "concurrency": concurrency, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "endpointCount": len(items), # 调用这行代码对应的处理能力，推进当前业务流程。
        "overallAverageMs": _round_ms(mean(averages)) if averages else None, # 调用这行代码对应的处理能力，推进当前业务流程。
        "totalSuccess": total_success, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "totalFailed": total_failed, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "totalRequests": total_success + total_failed, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "items": items, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


async def _run_latency_section(  # 定义 _run_latency_section 函数，把这段可复用处理逻辑集中封装。
    client: httpx.AsyncClient, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    definitions: dict[str, dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    endpoint_keys: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    repeat_count: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    items: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    request_index = 0 # 设置 request_index，保存后续处理需要使用的值。

    for key in endpoint_keys:  # 遍历数据集合，逐项执行同一套处理逻辑。
        definition = definitions[key] # 设置 definition，保存后续处理需要使用的值。
        measurements: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for _ in range(repeat_count):  # 遍历数据集合，逐项执行同一套处理逻辑。
            request_index += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            measurements.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                await _measure_request(client, definition, request_index=request_index)  # 等待异步任务完成，再继续执行后面的逻辑。
            )
        items.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            _build_item_result( # 调用这行代码对应的处理能力，推进当前业务流程。
                definition, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                measurements, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                concurrency=None, # 设置 concurrency，保存后续处理需要使用的值。
                include_rating=True, # 设置 include_rating，保存后续处理需要使用的值。
            )
        )

    return _build_section_summary(  # 返回当前函数的处理结果或页面要渲染的结构。
        items, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        section_type="latency", # 设置 section_type，保存后续处理需要使用的值。
        repeat_count=repeat_count, # 设置 repeat_count，保存后续处理需要使用的值。
    )


async def _run_concurrency_section(  # 定义 _run_concurrency_section 函数，把这段可复用处理逻辑集中封装。
    client: httpx.AsyncClient, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    definitions: dict[str, dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    endpoint_keys: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    concurrency: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    items: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    request_index = 0 # 设置 request_index，保存后续处理需要使用的值。

    for key in endpoint_keys:  # 遍历数据集合，逐项执行同一套处理逻辑。
        definition = definitions[key] # 设置 definition，保存后续处理需要使用的值。
        tasks = [] # 设置 tasks，保存后续处理需要使用的值。
        for _ in range(concurrency):  # 遍历数据集合，逐项执行同一套处理逻辑。
            request_index += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            tasks.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                asyncio.create_task( # 调用这行代码对应的处理能力，推进当前业务流程。
                    _measure_request(client, definition, request_index=request_index) # 调用这行代码对应的处理能力，推进当前业务流程。
                )
            )
        measurements = await asyncio.gather(*tasks) # 设置 measurements，保存后续处理需要使用的值。
        items.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            _build_item_result( # 调用这行代码对应的处理能力，推进当前业务流程。
                definition, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                measurements, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                concurrency=concurrency, # 设置 concurrency，保存后续处理需要使用的值。
                include_rating=False, # 设置 include_rating，保存后续处理需要使用的值。
            )
        )

    return _build_section_summary(  # 返回当前函数的处理结果或页面要渲染的结构。
        items, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        section_type="concurrency", # 设置 section_type，保存后续处理需要使用的值。
        concurrency=concurrency, # 设置 concurrency，保存后续处理需要使用的值。
    )


async def run_performance_test_suite(  # 定义 run_performance_test_suite 函数，把这段可复用处理逻辑集中封装。
    *,
    base_url: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    mode: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    target_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    repeat_count: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    concurrency: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sentiment_days: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market_history_days: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    news_limit: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    latency_endpoints: list[str] | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    concurrency_endpoints: list[str] | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    definitions = _build_endpoint_definitions( # 设置 definitions，保存后续处理需要使用的值。
        target_date=target_date, # 设置 target_date，保存后续处理需要使用的值。
        sentiment_days=sentiment_days, # 设置 sentiment_days，保存后续处理需要使用的值。
        market_history_days=market_history_days, # 设置 market_history_days，保存后续处理需要使用的值。
        news_limit=news_limit, # 设置 news_limit，保存后续处理需要使用的值。
    )
    selected_latency_keys = _normalize_endpoint_keys( # 设置 selected_latency_keys，保存后续处理需要使用的值。
        latency_endpoints, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        LATENCY_DEFAULT_ENDPOINT_KEYS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        definitions, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    selected_concurrency_keys = _normalize_endpoint_keys( # 设置 selected_concurrency_keys，保存后续处理需要使用的值。
        concurrency_endpoints, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        CONCURRENCY_DEFAULT_ENDPOINT_KEYS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        definitions, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    async with httpx.AsyncClient( # 调用这行代码对应的处理能力，推进当前业务流程。
        base_url=base_url, # 设置 base_url，保存后续处理需要使用的值。
        timeout=httpx.Timeout(120.0, connect=10.0), # 设置 timeout，保存后续处理需要使用的值。
        limits=httpx.Limits(max_connections=100, max_keepalive_connections=20), # 设置 limits，保存后续处理需要使用的值。
        follow_redirects=True, # 设置 follow_redirects，保存后续处理需要使用的值。
        trust_env=False, # 设置 trust_env，保存后续处理需要使用的值。
    ) as client: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        latency_result = None # 设置 latency_result，保存后续处理需要使用的值。
        concurrency_result = None # 设置 concurrency_result，保存后续处理需要使用的值。

        if mode in {"latency", "full"} and selected_latency_keys:  # 判断 mode in {"latency", "full"} and selected_latency_keys，决定是否进入这个处理分支。
            latency_result = await _run_latency_section( # 设置 latency_result，保存后续处理需要使用的值。
                client, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                definitions, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                selected_latency_keys, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                repeat_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )

        if mode in {"concurrency", "full"} and selected_concurrency_keys:  # 判断 mode in {"concurrency", "full"} and selected_concurrency_keys，决定是否进入这个处理分支。
            concurrency_result = await _run_concurrency_section( # 设置 concurrency_result，保存后续处理需要使用的值。
                client, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                definitions, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                selected_concurrency_keys, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                concurrency, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )

    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "executedAt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), # 调用这行代码对应的处理能力，推进当前业务流程。
        "baseUrl": base_url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "mode": mode, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "targetDate": target_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "input": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "repeatCount": repeat_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "concurrency": concurrency, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "sentimentDays": sentiment_days, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "marketHistoryDays": market_history_days, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "newsLimit": news_limit, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "latencyEndpoints": selected_latency_keys, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "concurrencyEndpoints": selected_concurrency_keys, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        "latency": latency_result, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "concurrency": concurrency_result, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
