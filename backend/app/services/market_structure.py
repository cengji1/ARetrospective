"""
文件说明：市场结构缓存服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。
from collections import defaultdict  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime, timedelta  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Any  # 导入依赖模块或业务对象，供后续代码使用。

from sqlmodel import Session, select  # 导入依赖模块或业务对象，供后续代码使用。

from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import (  # 导入依赖模块或业务对象，供后续代码使用。
    DailyFried, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyLimitUp, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyMarket, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyPromotion, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailySector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonSector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonTiger, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    MarketStructureCache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.services.llm_clients import (  # 导入依赖模块或业务对象，供后续代码使用。
    LONGCAT_API_KEY, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    LONGCAT_MAX_TOKENS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    LONGCAT_MODEL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _call_longcat_chat, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _extract_json_payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _extract_longcat_content, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.utils.date_utils import resolve_date  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("service.market_structure") # 设置 logger，保存后续处理需要使用的值。

MARKET_STRUCTURE_VERSION = "market_structure_v1" # 设置 MARKET_STRUCTURE_VERSION，保存后续处理需要使用的值。
MARKET_STRUCTURE_MAX_TOKENS = min(2200, LONGCAT_MAX_TOKENS) # 设置 MARKET_STRUCTURE_MAX_TOKENS，保存后续处理需要使用的值。
ROLE_ENUM = { # 设置 ROLE_ENUM，保存后续处理需要使用的值。
    "leader", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "core", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "lagging", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "follower", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "independent", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "arbitrage", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
PHASE_ENUM = { # 设置 PHASE_ENUM，保存后续处理需要使用的值。
    "emerging", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "main_uptrend", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "high_divergence", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "rotation", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "cooldown", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
MARKET_STAGE_ENUM = { # 设置 MARKET_STAGE_ENUM，保存后续处理需要使用的值。
    "consensus", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "rotation", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "high_divergence", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "decline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}


def _now_str() -> str:  # 定义 _now_str 函数，把这段可复用处理逻辑集中封装。
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # 返回当前函数的处理结果或页面要渲染的结构。


def _today_str() -> str:  # 定义 _today_str 函数，把这段可复用处理逻辑集中封装。
    return datetime.now().strftime("%Y-%m-%d")  # 返回当前函数的处理结果或页面要渲染的结构。


def _cache_key(trade_date: str) -> str:  # 定义 _cache_key 函数，把这段可复用处理逻辑集中封装。
    return f"{MARKET_STRUCTURE_VERSION}:{trade_date}"  # 返回当前函数的处理结果或页面要渲染的结构。


def _cache_expiry_for_trade_date(trade_date: str) -> str:  # 定义 _cache_expiry_for_trade_date 函数，把这段可复用处理逻辑集中封装。
    if trade_date < _today_str():  # 判断 trade_date < _today_str()，决定是否进入这个处理分支。
        return "2099-12-31 23:59:59"  # 返回当前函数的处理结果或页面要渲染的结构。
    return (datetime.now() + timedelta(hours=6)).strftime("%Y-%m-%d %H:%M:%S")  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_cache_valid(expires_at: str) -> bool:  # 定义 _is_cache_valid 函数，把这段可复用处理逻辑集中封装。
    text = str(expires_at or "").strip() # 设置 text，保存后续处理需要使用的值。
    if not text:  # 判断 not text，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return datetime.strptime(text, "%Y-%m-%d %H:%M:%S") >= datetime.now()  # 返回当前函数的处理结果或页面要渲染的结构。
    except ValueError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。


def _safe_float(value: Any, default: float = 0.0) -> float:  # 定义 _safe_float 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return float(value)  # 返回当前函数的处理结果或页面要渲染的结构。
    except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。


def _clamp_ratio(value: Any, default: float = 0.5) -> float:  # 定义 _clamp_ratio 函数，把这段可复用处理逻辑集中封装。
    ratio = _safe_float(value, default) # 设置 ratio，保存后续处理需要使用的值。
    if ratio > 1.0:  # 判断 ratio > 1.0，决定是否进入这个处理分支。
        ratio = ratio / 100.0 # 设置 ratio，保存后续处理需要使用的值。
    return max(0.0, min(1.0, round(ratio, 4)))  # 返回当前函数的处理结果或页面要渲染的结构。


def _trim_text(value: str, max_chars: int = 96) -> str:  # 定义 _trim_text 函数，把这段可复用处理逻辑集中封装。
    text = " ".join(str(value or "").split()) # 设置 text，保存后续处理需要使用的值。
    if len(text) <= max_chars:  # 判断 len(text) <= max_chars，决定是否进入这个处理分支。
        return text  # 返回当前函数的处理结果或页面要渲染的结构。
    return f"{text[: max_chars - 1]}…"  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_json_list(raw: str) -> list[str]:  # 定义 _parse_json_list 函数，把这段可复用处理逻辑集中封装。
    if not raw:  # 判断 not raw，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        data = json.loads(raw) # 设置 data，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    if not isinstance(data, list):  # 判断 not isinstance(data, list)，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    result: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for item in data:  # 遍历数据集合，逐项执行同一套处理逻辑。
        text = str(item or "").strip() # 设置 text，保存后续处理需要使用的值。
        if not text or text in seen:  # 判断 not text or text in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(text) # 调用这行代码对应的处理能力，推进当前业务流程。
        result.append(text) # 调用这行代码对应的处理能力，推进当前业务流程。
    return result  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_clock_minutes(value: str) -> int:  # 定义 _parse_clock_minutes 函数，把这段可复用处理逻辑集中封装。
    text = str(value or "").strip() # 设置 text，保存后续处理需要使用的值。
    if not re.fullmatch(r"\d{2}:\d{2}", text):  # 判断 not re.fullmatch(r"\d{2}:\d{2}", text)，决定是否进入这个处理分支。
        return 24 * 60  # 返回当前函数的处理结果或页面要渲染的结构。
    hour, minute = text.split(":") # 调用这行代码对应的处理能力，推进当前业务流程。
    return int(hour) * 60 + int(minute)  # 返回当前函数的处理结果或页面要渲染的结构。


def _unique_strings(values: list[str]) -> list[str]:  # 定义 _unique_strings 函数，把这段可复用处理逻辑集中封装。
    result: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for value in values:  # 遍历数据集合，逐项执行同一套处理逻辑。
        text = str(value or "").strip() # 设置 text，保存后续处理需要使用的值。
        if not text or text in seen:  # 判断 not text or text in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(text) # 调用这行代码对应的处理能力，推进当前业务流程。
        result.append(text) # 调用这行代码对应的处理能力，推进当前业务流程。
    return result  # 返回当前函数的处理结果或页面要渲染的结构。


def _primary_sector(  # 定义 _primary_sector 函数，把这段可复用处理逻辑集中封装。
    *,
    concepts: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    dragon_sectors: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    known_sectors: set[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    candidates = _unique_strings(dragon_sectors + concepts) # 设置 candidates，保存后续处理需要使用的值。
    for item in candidates:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if item in known_sectors:  # 判断 item in known_sectors，决定是否进入这个处理分支。
            return item  # 返回当前函数的处理结果或页面要渲染的结构。
    return candidates[0] if candidates else "独立线"  # 返回当前函数的处理结果或页面要渲染的结构。


def _stock_rank_key(stock: dict[str, Any]) -> tuple[Any, ...]:  # 定义 _stock_rank_key 函数，把这段可复用处理逻辑集中封装。
    return (  # 返回当前函数的处理结果或页面要渲染的结构。
        -int(stock["board"]), # 调用这行代码对应的处理能力，推进当前业务流程。
        0 if stock["is_limit_up"] else 1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        int(stock["open_count"]), # 调用这行代码对应的处理能力，推进当前业务流程。
        _parse_clock_minutes(stock["seal_time"]), # 调用这行代码对应的处理能力，推进当前业务流程。
        -_safe_float(stock["seal_money"]), # 调用这行代码对应的处理能力，推进当前业务流程。
        -_safe_float(stock["amount"]), # 调用这行代码对应的处理能力，推进当前业务流程。
    )


def _determine_market_stage(  # 定义 _determine_market_stage 函数，把这段可复用处理逻辑集中封装。
    *,
    market: DailyMarket | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_rows: list[DailyLimitUp], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fried_rows: list[DailyFried], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sentiment = int(market.sentiment_score or 0) if market is not None else 50 # 设置 sentiment，保存后续处理需要使用的值。
    limit_count = len(limit_rows) # 设置 limit_count，保存后续处理需要使用的值。
    fried_count = len(fried_rows) # 设置 fried_count，保存后续处理需要使用的值。
    max_board = max((int(item.board or 0) for item in limit_rows), default=0) # 设置 max_board，保存后续处理需要使用的值。
    if sentiment >= 65 and limit_count >= 30 and max_board >= 3:  # 判断 sentiment >= 65 and limit_count >= 30 and max_board >= 3，决定是否进入这个处理分支。
        return "consensus"  # 返回当前函数的处理结果或页面要渲染的结构。
    if sentiment < 42 or fried_count >= max(10, limit_count):  # 判断 sentiment < 42 or fried_count >= max(10, limit_count)，决定是否进入这个处理分支。
        return "decline"  # 返回当前函数的处理结果或页面要渲染的结构。
    if max_board >= 4 or fried_count >= max(8, limit_count * 0.45):  # 判断 max_board >= 4 or fried_count >= max(8, limit_count * 0.45)，决定是否进入这个处理分支。
        return "high_divergence"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "rotation"  # 返回当前函数的处理结果或页面要渲染的结构。


def _determine_sector_phase(  # 定义 _determine_sector_phase 函数，把这段可复用处理逻辑集中封装。
    *,
    stocks: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    promotion_map: dict[int, float], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_count = sum(1 for item in stocks if item["is_limit_up"]) # 设置 limit_count，保存后续处理需要使用的值。
    fried_count = sum(1 for item in stocks if not item["is_limit_up"]) # 设置 fried_count，保存后续处理需要使用的值。
    max_board = max((int(item["board"]) for item in stocks), default=0) # 设置 max_board，保存后续处理需要使用的值。
    avg_open = ( # 设置 avg_open，保存后续处理需要使用的值。
        sum(int(item["open_count"]) for item in stocks) / len(stocks) # 调用这行代码对应的处理能力，推进当前业务流程。
        if stocks  # 判断 stocks，决定是否进入这个处理分支。
        else 0.0  # 处理上一个条件不成立时的备用逻辑。
    )
    promotion_rate = promotion_map.get(max(max_board - 1, 0), 0.0) # 设置 promotion_rate，保存后续处理需要使用的值。
    if max_board >= 4 and (avg_open >= 1.5 or fried_count >= max(1, limit_count // 2)):  # 判断 max_board >= 4 and (avg_open >= 1.5 or fried_count >= max(1, limit_count // 2))，决定是否进入这个处理分支。
        return "high_divergence"  # 返回当前函数的处理结果或页面要渲染的结构。
    if max_board >= 2 and limit_count >= 3 and promotion_rate >= 35:  # 判断 max_board >= 2 and limit_count >= 3 and promotion_rate >= 35，决定是否进入这个处理分支。
        return "main_uptrend"  # 返回当前函数的处理结果或页面要渲染的结构。
    if limit_count >= 2 and max_board >= 1:  # 判断 limit_count >= 2 and max_board >= 1，决定是否进入这个处理分支。
        return "emerging"  # 返回当前函数的处理结果或页面要渲染的结构。
    if fried_count > limit_count:  # 判断 fried_count > limit_count，决定是否进入这个处理分支。
        return "cooldown"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "rotation"  # 返回当前函数的处理结果或页面要渲染的结构。


def _heuristic_role(  # 定义 _heuristic_role 函数，把这段可复用处理逻辑集中封装。
    *,
    stock: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector_stocks: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[str, float, str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    board = int(stock["board"]) # 设置 board，保存后续处理需要使用的值。
    open_count = int(stock["open_count"]) # 设置 open_count，保存后续处理需要使用的值。
    amount = _safe_float(stock["amount"]) # 设置 amount，保存后续处理需要使用的值。
    turnover = _safe_float(stock["turnover"]) # 设置 turnover，保存后续处理需要使用的值。
    if stock["sector"] == "独立线" or len(sector_stocks) == 1:  # 判断 stock["sector"] == "独立线" or len(sector_stocks) == 1，决定是否进入这个处理分支。
        role = "independent" if stock["is_limit_up"] else "arbitrage" # 设置 role，保存后续处理需要使用的值。
    elif stock["code"] == leader["code"]:  # 判断 stock["code"] == leader["code"]，决定是否进入这个处理分支。
        role = "leader" # 设置 role，保存后续处理需要使用的值。
    elif board >= int(leader["board"]) and amount >= _safe_float(leader["amount"]) * 0.65:  # 判断 board >= int(leader["board"]) and amount >= _safe_float(leader["amount"]) * 0.65，决定是否进入这个处理分支。
        role = "core" # 设置 role，保存后续处理需要使用的值。
    elif stock["is_limit_up"] and board >= max(1, int(leader["board"]) - 1) and open_count <= 1:  # 判断 stock["is_limit_up"] and board >= max(1, int(leader["board"]) - 1) and open_count <= 1，决定是否进入这个处理分支。
        role = "lagging" # 设置 role，保存后续处理需要使用的值。
    elif (not stock["is_limit_up"]) or (board <= 1 and open_count >= 2 and turnover >= 18):  # 判断 (not stock["is_limit_up"]) or (board <= 1 and open_count >= 2 and turnover >= 18)，决定是否进入这个处理分支。
        role = "arbitrage" # 设置 role，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        role = "follower" # 设置 role，保存后续处理需要使用的值。

    confidence_map = { # 设置 confidence_map，保存后续处理需要使用的值。
        "leader": 0.84, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "core": 0.72, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "lagging": 0.66, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "follower": 0.56, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "independent": 0.64, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "arbitrage": 0.58, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    confidence = confidence_map[role] # 设置 confidence，保存后续处理需要使用的值。
    confidence += min(0.06, board * 0.015) # 调用这行代码对应的处理能力，推进当前业务流程。
    confidence -= min(0.08, open_count * 0.02) # 调用这行代码对应的处理能力，推进当前业务流程。
    confidence = _clamp_ratio(confidence) # 设置 confidence，保存后续处理需要使用的值。

    if role == "leader":  # 判断 role == "leader"，决定是否进入这个处理分支。
        reason = "连板高度和封板质量在同板块最强" # 设置 reason，保存后续处理需要使用的值。
    elif role == "core":  # 判断 role == "core"，决定是否进入这个处理分支。
        reason = "体量和辨识度居前，偏中军属性" # 设置 reason，保存后续处理需要使用的值。
    elif role == "lagging":  # 判断 role == "lagging"，决定是否进入这个处理分支。
        reason = "紧跟前排推进，偏补涨接力" # 设置 reason，保存后续处理需要使用的值。
    elif role == "follower":  # 判断 role == "follower"，决定是否进入这个处理分支。
        reason = "板块跟随属性更强，主动性一般" # 设置 reason，保存后续处理需要使用的值。
    elif role == "independent":  # 判断 role == "independent"，决定是否进入这个处理分支。
        reason = "更偏独立逻辑驱动，不完全依赖板块" # 设置 reason，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        reason = "更偏套利或分歧修复博弈" # 设置 reason，保存后续处理需要使用的值。
    return role, confidence, reason  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_rule_structure(  # 定义 _build_rule_structure 函数，把这段可复用处理逻辑集中封装。
    *,
    requested_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    actual_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market: DailyMarket | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_rows: list[DailyLimitUp], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fried_rows: list[DailyFried], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector_rows: list[DailySector], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    promotion_rows: list[DailyPromotion], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    dragon_sector_rows: list[DragonSector], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    dragon_rows: list[DragonTiger], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector_map = {str(item.sector_name or "").strip(): item for item in sector_rows if str(item.sector_name or "").strip()} # 设置 sector_map，保存后续处理需要使用的值。
    known_sectors = set(sector_map.keys()) # 设置 known_sectors，保存后续处理需要使用的值。
    promotion_map = {int(item.from_board or 0): _safe_float(item.rate) for item in promotion_rows} # 设置 promotion_map，保存后续处理需要使用的值。
    dragon_sector_map = { # 设置 dragon_sector_map，保存后续处理需要使用的值。
        str(item.code or "").strip(): _parse_json_list(item.sectors) # 调用这行代码对应的处理能力，推进当前业务流程。
        for item in dragon_sector_rows  # 遍历数据集合，逐项执行同一套处理逻辑。
    }
    dragon_score_map = { # 设置 dragon_score_map，保存后续处理需要使用的值。
        str(item.code or "").strip(): _safe_float(item.score) # 调用这行代码对应的处理能力，推进当前业务流程。
        for item in dragon_rows  # 遍历数据集合，逐项执行同一套处理逻辑。
    }

    stocks: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for row in [*limit_rows, *fried_rows]:  # 遍历数据集合，逐项执行同一套处理逻辑。
        code = str(row.code or "").strip() # 设置 code，保存后续处理需要使用的值。
        concepts = _parse_json_list(getattr(row, "concepts", "[]")) # 设置 concepts，保存后续处理需要使用的值。
        sector = _primary_sector( # 设置 sector，保存后续处理需要使用的值。
            concepts=concepts, # 设置 concepts，保存后续处理需要使用的值。
            dragon_sectors=dragon_sector_map.get(code, []), # 设置 dragon_sectors，保存后续处理需要使用的值。
            known_sectors=known_sectors, # 设置 known_sectors，保存后续处理需要使用的值。
        )
        stocks.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "code": code, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "name": str(row.name or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "sector": sector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "concepts": concepts, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "board": int(getattr(row, "board", 0) or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
                "open_count": int(getattr(row, "open_count", 0) or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
                "first_time": str(getattr(row, "first_time", "") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "seal_time": str(getattr(row, "seal_time", "") or "") or str(getattr(row, "first_time", "") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "amount": _safe_float(getattr(row, "amount", 0.0)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "turnover": _safe_float(getattr(row, "turnover", 0.0)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "seal_money": _safe_float(getattr(row, "seal_money", 0.0)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason": _trim_text(str(getattr(row, "reason", "") or ""), max_chars=72), # 调用这行代码对应的处理能力，推进当前业务流程。
                "is_limit_up": isinstance(row, DailyLimitUp), # 调用这行代码对应的处理能力，推进当前业务流程。
                "dragon_score": dragon_score_map.get(code, 0.0), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list) # 调用这行代码对应的处理能力，推进当前业务流程。
    for item in stocks:  # 遍历数据集合，逐项执行同一套处理逻辑。
        grouped[item["sector"]].append(item) # 调用这行代码对应的处理能力，推进当前业务流程。

    main_sectors: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stock_roles: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for sector_name, items in grouped.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
        ranked = sorted(items, key=_stock_rank_key) # 设置 ranked，保存后续处理需要使用的值。
        leader = ranked[0] # 设置 leader，保存后续处理需要使用的值。
        phase = _determine_sector_phase(stocks=ranked, promotion_map=promotion_map) # 设置 phase，保存后续处理需要使用的值。
        sector_row = sector_map.get(sector_name) # 设置 sector_row，保存后续处理需要使用的值。
        logic_parts = _unique_strings( # 设置 logic_parts，保存后续处理需要使用的值。
            [
                _trim_text(str(getattr(sector_row, "logic", "") or ""), max_chars=52), # 调用这行代码对应的处理能力，推进当前业务流程。
                _trim_text(str(getattr(sector_row, "catalyst", "") or ""), max_chars=52), # 调用这行代码对应的处理能力，推进当前业务流程。
                _trim_text(str(leader.get("reason") or ""), max_chars=52), # 调用这行代码对应的处理能力，推进当前业务流程。
            ]
        )
        logic = " / ".join(logic_parts[:2]) # 设置 logic，保存后续处理需要使用的值。
        main_sectors.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "sector": sector_name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "phase": phase, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "logic": logic, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_code": leader["code"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_name": leader["name"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "stock_count": len(ranked), # 调用这行代码对应的处理能力，推进当前业务流程。
                "max_board": int(leader["board"]), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )

        for item in ranked:  # 遍历数据集合，逐项执行同一套处理逻辑。
            role, confidence, reason = _heuristic_role( # 调用这行代码对应的处理能力，推进当前业务流程。
                stock=item, # 设置 stock，保存后续处理需要使用的值。
                leader=leader, # 设置 leader，保存后续处理需要使用的值。
                sector_stocks=ranked, # 设置 sector_stocks，保存后续处理需要使用的值。
            )
            stock_roles.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                {
                    "code": item["code"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "name": item["name"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "sector": sector_name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "board": int(item["board"]), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "open_count": int(item["open_count"]), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "is_limit_up": bool(item["is_limit_up"]), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "role": role, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "role_confidence": confidence, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "leader_code": leader["code"] if sector_name != "独立线" else "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "sector_phase": phase, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "reasoning": reason, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            )

    main_sectors.sort( # 调用这行代码对应的处理能力，推进当前业务流程。
        key=lambda item: ( # 设置 key，保存后续处理需要使用的值。
            -int(item["stock_count"]), # 调用这行代码对应的处理能力，推进当前业务流程。
            -int(item["max_board"]), # 调用这行代码对应的处理能力，推进当前业务流程。
            str(item["sector"]), # 调用这行代码对应的处理能力，推进当前业务流程。
        )
    )
    stock_roles.sort(key=lambda item: next((idx for idx, value in enumerate(main_sectors) if value["sector"] == item["sector"]), 999)) # 调用这行代码对应的处理能力，推进当前业务流程。

    market_stage = _determine_market_stage( # 设置 market_stage，保存后续处理需要使用的值。
        market=market, # 设置 market，保存后续处理需要使用的值。
        limit_rows=limit_rows, # 设置 limit_rows，保存后续处理需要使用的值。
        fried_rows=fried_rows, # 设置 fried_rows，保存后续处理需要使用的值。
    )
    top_sector_labels = [item["sector"] for item in main_sectors[:3]] # 设置 top_sector_labels，保存后续处理需要使用的值。
    leader_labels = [item["leader_name"] for item in main_sectors[:2] if item["leader_name"]] # 设置 leader_labels，保存后续处理需要使用的值。
    summary = _trim_text( # 设置 summary，保存后续处理需要使用的值。
        f"{market_stage} 下，主线集中在 {' / '.join(top_sector_labels) or '局部轮动'}，" # 调用这行代码对应的处理能力，推进当前业务流程。
        f"前排辨识度主要由 {' / '.join(leader_labels) or '板块前排'} 承担。", # 调用这行代码对应的处理能力，推进当前业务流程。
        max_chars=120, # 设置 max_chars，保存后续处理需要使用的值。
    )
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "requested_date": requested_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "actual_date": actual_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "mode": "rules_market_structure", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "engine_label": "规则结构识别 v1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "summary": summary, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "market_stage": market_stage, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "main_sectors": main_sectors, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "stock_roles": stock_roles, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "updated_at": _now_str(), # 调用这行代码对应的处理能力，推进当前业务流程。
    }


def _merge_longcat_structure(  # 定义 _merge_longcat_structure 函数，把这段可复用处理逻辑集中封装。
    *,
    base: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    parsed: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not isinstance(parsed, dict):  # 判断 not isinstance(parsed, dict)，决定是否进入这个处理分支。
        return base  # 返回当前函数的处理结果或页面要渲染的结构。

    merged = json.loads(json.dumps(base, ensure_ascii=False)) # 设置 merged，保存后续处理需要使用的值。
    valid_codes = {item["code"] for item in merged["stock_roles"]} # 设置 valid_codes，保存后续处理需要使用的值。
    valid_sectors = {item["sector"] for item in merged["main_sectors"]} # 设置 valid_sectors，保存后续处理需要使用的值。
    stock_map = {item["code"]: item for item in merged["stock_roles"]} # 设置 stock_map，保存后续处理需要使用的值。
    sector_map = {item["sector"]: item for item in merged["main_sectors"]} # 设置 sector_map，保存后续处理需要使用的值。

    summary = _trim_text(str(parsed.get("summary") or "").strip(), max_chars=120) # 设置 summary，保存后续处理需要使用的值。
    if summary:  # 判断 summary，决定是否进入这个处理分支。
        merged["summary"] = summary # 执行当前语句，完成该位置对应的数据处理或流程控制。

    market_stage = str(parsed.get("market_stage") or "").strip().lower() # 设置 market_stage，保存后续处理需要使用的值。
    if market_stage in MARKET_STAGE_ENUM:  # 判断 market_stage in MARKET_STAGE_ENUM，决定是否进入这个处理分支。
        merged["market_stage"] = market_stage # 执行当前语句，完成该位置对应的数据处理或流程控制。

    for item in parsed.get("main_sectors", []) if isinstance(parsed.get("main_sectors"), list) else []:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if not isinstance(item, dict):  # 判断 not isinstance(item, dict)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        sector_name = str(item.get("sector") or "").strip() # 设置 sector_name，保存后续处理需要使用的值。
        if sector_name not in valid_sectors:  # 判断 sector_name not in valid_sectors，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        target = sector_map[sector_name] # 设置 target，保存后续处理需要使用的值。
        phase = str(item.get("phase") or "").strip().lower() # 设置 phase，保存后续处理需要使用的值。
        if phase in PHASE_ENUM:  # 判断 phase in PHASE_ENUM，决定是否进入这个处理分支。
            target["phase"] = phase # 执行当前语句，完成该位置对应的数据处理或流程控制。
        logic = _trim_text(str(item.get("logic") or "").strip(), max_chars=72) # 设置 logic，保存后续处理需要使用的值。
        if logic:  # 判断 logic，决定是否进入这个处理分支。
            target["logic"] = logic # 执行当前语句，完成该位置对应的数据处理或流程控制。
        leader_code = str(item.get("leader_code") or "").strip() # 设置 leader_code，保存后续处理需要使用的值。
        if leader_code in valid_codes:  # 判断 leader_code in valid_codes，决定是否进入这个处理分支。
            target["leader_code"] = leader_code # 执行当前语句，完成该位置对应的数据处理或流程控制。
            target["leader_name"] = stock_map.get(leader_code, {}).get("name", target["leader_name"]) # 调用这行代码对应的处理能力，推进当前业务流程。

    parsed_roles = parsed.get("stock_roles") # 设置 parsed_roles，保存后续处理需要使用的值。
    if isinstance(parsed_roles, list):  # 判断 isinstance(parsed_roles, list)，决定是否进入这个处理分支。
        for item in parsed_roles:  # 遍历数据集合，逐项执行同一套处理逻辑。
            if not isinstance(item, dict):  # 判断 not isinstance(item, dict)，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            code = str(item.get("code") or "").strip() # 设置 code，保存后续处理需要使用的值。
            if code not in valid_codes:  # 判断 code not in valid_codes，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            target = stock_map[code] # 设置 target，保存后续处理需要使用的值。
            role = str(item.get("role") or "").strip().lower() # 设置 role，保存后续处理需要使用的值。
            if role in ROLE_ENUM:  # 判断 role in ROLE_ENUM，决定是否进入这个处理分支。
                target["role"] = role # 执行当前语句，完成该位置对应的数据处理或流程控制。
            confidence = _clamp_ratio(item.get("role_confidence"), default=target["role_confidence"]) # 设置 confidence，保存后续处理需要使用的值。
            target["role_confidence"] = confidence # 执行当前语句，完成该位置对应的数据处理或流程控制。
            sector_name = str(item.get("sector") or "").strip() # 设置 sector_name，保存后续处理需要使用的值。
            if sector_name in valid_sectors:  # 判断 sector_name in valid_sectors，决定是否进入这个处理分支。
                target["sector"] = sector_name # 执行当前语句，完成该位置对应的数据处理或流程控制。
            leader_code = str(item.get("leader_code") or "").strip() # 设置 leader_code，保存后续处理需要使用的值。
            if leader_code in valid_codes:  # 判断 leader_code in valid_codes，决定是否进入这个处理分支。
                target["leader_code"] = leader_code # 执行当前语句，完成该位置对应的数据处理或流程控制。
            phase = str(item.get("sector_phase") or "").strip().lower() # 设置 phase，保存后续处理需要使用的值。
            if phase in PHASE_ENUM:  # 判断 phase in PHASE_ENUM，决定是否进入这个处理分支。
                target["sector_phase"] = phase # 执行当前语句，完成该位置对应的数据处理或流程控制。
            elif target["sector"] in sector_map:  # 判断 target["sector"] in sector_map，决定是否进入这个处理分支。
                target["sector_phase"] = sector_map[target["sector"]]["phase"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
            reasoning = _trim_text(str(item.get("reasoning") or "").strip(), max_chars=72) # 设置 reasoning，保存后续处理需要使用的值。
            if reasoning:  # 判断 reasoning，决定是否进入这个处理分支。
                target["reasoning"] = reasoning # 执行当前语句，完成该位置对应的数据处理或流程控制。

    for item in merged["stock_roles"]:  # 遍历数据集合，逐项执行同一套处理逻辑。
        sector_name = item["sector"] # 设置 sector_name，保存后续处理需要使用的值。
        if sector_name in sector_map:  # 判断 sector_name in sector_map，决定是否进入这个处理分支。
            item["sector_phase"] = sector_map[sector_name]["phase"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if not item.get("leader_code"):  # 判断 not item.get("leader_code")，决定是否进入这个处理分支。
                item["leader_code"] = sector_map[sector_name]["leader_code"] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    merged["mode"] = "longcat_market_structure" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    merged["engine_label"] = "LongCat 市场结构 v1" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    merged["updated_at"] = _now_str() # 调用这行代码对应的处理能力，推进当前业务流程。
    return merged  # 返回当前函数的处理结果或页面要渲染的结构。


def _call_longcat_market_structure(base: dict[str, Any]) -> dict[str, Any]:  # 定义 _call_longcat_market_structure 函数，把这段可复用处理逻辑集中封装。
    if not LONGCAT_API_KEY:  # 判断 not LONGCAT_API_KEY，决定是否进入这个处理分支。
        return base  # 返回当前函数的处理结果或页面要渲染的结构。

    compact_sectors = [] # 设置 compact_sectors，保存后续处理需要使用的值。
    for sector in base["main_sectors"][:12]:  # 遍历数据集合，逐项执行同一套处理逻辑。
        sector_stocks = [item for item in base["stock_roles"] if item["sector"] == sector["sector"]][:10] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        compact_sectors.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "sector": sector["sector"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "phase_hint": sector["phase"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "logic_hint": sector["logic"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_hint": sector["leader_code"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "stocks": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    {
                        "code": item["code"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "name": item["name"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "role_hint": item["role"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "board": int(item.get("board", 0)), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "open_count": int(item.get("open_count", 0)), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "is_limit_up": bool(item.get("is_limit_up", False)), # 调用这行代码对应的处理能力，推进当前业务流程。
                    }
                    for item in sector_stocks  # 遍历数据集合，逐项执行同一套处理逻辑。
                ],
            }
        )

    compact_stocks = [ # 设置 compact_stocks，保存后续处理需要使用的值。
        {
            "code": item["code"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "name": item["name"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "sector": item["sector"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "board": int(item.get("board", 0)), # 调用这行代码对应的处理能力，推进当前业务流程。
            "open_count": int(item.get("open_count", 0)), # 调用这行代码对应的处理能力，推进当前业务流程。
            "is_limit_up": bool(item.get("is_limit_up", False)), # 调用这行代码对应的处理能力，推进当前业务流程。
            "role_hint": item["role"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "role_confidence_hint": item["role_confidence"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "leader_hint": item["leader_code"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "phase_hint": item["sector_phase"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "reasoning_hint": item["reasoning"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
        for item in base["stock_roles"]  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]

    system_prompt = ( # 设置 system_prompt，保存后续处理需要使用的值。
        "你是A股短线市场结构分析器。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "只能基于输入快照和提示进行判断，禁止编造不存在的股票代码、板块或事件。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "必须输出JSON对象，不能输出markdown。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "必须使用给定枚举。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "每只股票都只能归类为一个角色。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "不能给买卖建议。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    user_payload = { # 设置 user_payload，保存后续处理需要使用的值。
        "task": "识别交易日内的主线板块、板块阶段，以及每只股票在板块中的角色", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "role_enum": sorted(ROLE_ENUM), # 调用这行代码对应的处理能力，推进当前业务流程。
        "phase_enum": sorted(PHASE_ENUM), # 调用这行代码对应的处理能力，推进当前业务流程。
        "market_stage_enum": sorted(MARKET_STAGE_ENUM), # 调用这行代码对应的处理能力，推进当前业务流程。
        "output_schema": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "summary": "一句话总结", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "market_stage": "consensus", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "main_sectors": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {
                    "sector": "板块名", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "phase": "main_uptrend", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "logic": "上涨逻辑", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "leader_code": "000001", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            ],
            "stock_roles": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {
                    "code": "000001", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "sector": "板块名", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "role": "leader", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "leader_code": "000001", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "sector_phase": "main_uptrend", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "role_confidence": 0.82, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "reasoning": "简短原因", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            ],
        },
        "rules": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "只能使用输入中的股票代码和板块名", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "如果判断不确定，优先沿用 role_hint 和 phase_hint", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "leader_code 必须为空字符串或输入中的股票代码", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "role_confidence 范围必须是 0~1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "summary、logic、reasoning 都要简短稳定", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ],
        "input": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "trade_date": base["actual_date"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "market_stage_hint": base["market_stage"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "summary_hint": base["summary"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "main_sectors": compact_sectors, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "stock_roles": compact_stocks, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
    }
    req_payload = { # 设置 req_payload，保存后续处理需要使用的值。
        "model": LONGCAT_MODEL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "temperature": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "max_tokens": MARKET_STRUCTURE_MAX_TOKENS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "messages": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {"role": "system", "content": system_prompt}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)}, # 调用这行代码对应的处理能力，推进当前业务流程。
        ],
    }
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        llm_payload = _call_longcat_chat(req_payload) # 设置 llm_payload，保存后续处理需要使用的值。
        content = _extract_longcat_content(llm_payload) # 设置 content，保存后续处理需要使用的值。
        parsed = _extract_json_payload(content) # 设置 parsed，保存后续处理需要使用的值。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("market structure longcat failed date=%s error=%s", base["actual_date"], exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return base  # 返回当前函数的处理结果或页面要渲染的结构。
    merged = _merge_longcat_structure(base=base, parsed=parsed) # 设置 merged，保存后续处理需要使用的值。
    return merged  # 返回当前函数的处理结果或页面要渲染的结构。


def _load_cached_market_structure(  # 定义 _load_cached_market_structure 函数，把这段可复用处理逻辑集中封装。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    requested_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    actual_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    refresh: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any] | None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if refresh:  # 判断 refresh，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    row = session.get(MarketStructureCache, _cache_key(actual_date)) # 设置 row，保存后续处理需要使用的值。
    if row is None or not _is_cache_valid(row.expires_at):  # 判断 row is None or not _is_cache_valid(row.expires_at)，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = json.loads(row.payload) if row.payload else {} # 设置 payload，保存后续处理需要使用的值。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("decode market structure cache failed date=%s error=%s", actual_date, exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    if not isinstance(payload, dict):  # 判断 not isinstance(payload, dict)，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    payload["requested_date"] = requested_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload["actual_date"] = actual_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return payload  # 返回当前函数的处理结果或页面要渲染的结构。


def _save_market_structure_cache(session: Session, payload: dict[str, Any]) -> None:  # 定义 _save_market_structure_cache 函数，把这段可复用处理逻辑集中封装。
    cache_key = _cache_key(payload["actual_date"]) # 设置 cache_key，保存后续处理需要使用的值。
    row = session.get(MarketStructureCache, cache_key) # 设置 row，保存后续处理需要使用的值。
    if row is None:  # 判断 row is None，决定是否进入这个处理分支。
        row = MarketStructureCache(cache_key=cache_key) # 设置 row，保存后续处理需要使用的值。
    row.trade_date = payload["actual_date"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    row.mode = str(payload.get("mode") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
    row.payload = json.dumps(payload, ensure_ascii=False) # 调用这行代码对应的处理能力，推进当前业务流程。
    row.updated_at = _now_str() # 调用这行代码对应的处理能力，推进当前业务流程。
    row.expires_at = _cache_expiry_for_trade_date(payload["actual_date"]) # 调用这行代码对应的处理能力，推进当前业务流程。
    session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。
    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。


def get_stock_structure_signal(report: dict[str, Any], code: str) -> dict[str, Any] | None:  # 定义 get_stock_structure_signal 函数，把这段可复用处理逻辑集中封装。
    stock_roles = report.get("stock_roles") # 设置 stock_roles，保存后续处理需要使用的值。
    if not isinstance(stock_roles, list):  # 判断 not isinstance(stock_roles, list)，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    target = next((item for item in stock_roles if isinstance(item, dict) and str(item.get("code") or "") == code), None) # 调用这行代码对应的处理能力，推进当前业务流程。
    if target is None:  # 判断 target is None，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    main_sectors = report.get("main_sectors") # 设置 main_sectors，保存后续处理需要使用的值。
    sector_item = None # 设置 sector_item，保存后续处理需要使用的值。
    if isinstance(main_sectors, list):  # 判断 isinstance(main_sectors, list)，决定是否进入这个处理分支。
        sector_name = str(target.get("sector") or "") # 设置 sector_name，保存后续处理需要使用的值。
        sector_item = next((item for item in main_sectors if isinstance(item, dict) and str(item.get("sector") or "") == sector_name), None) # 调用这行代码对应的处理能力，推进当前业务流程。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "market_stage": str(report.get("market_stage") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "structure_mode": str(report.get("mode") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "structure_engine_label": str(report.get("engine_label") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "summary": str(report.get("summary") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "sector": str(target.get("sector") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "role": str(target.get("role") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "role_confidence": _clamp_ratio(target.get("role_confidence"), default=0.5), # 调用这行代码对应的处理能力，推进当前业务流程。
        "leader_code": str(target.get("leader_code") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "sector_phase": str(target.get("sector_phase") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "reasoning": str(target.get("reasoning") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "sector_logic": str((sector_item or {}).get("logic") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
    }


async def get_market_structure_report(  # 定义 get_market_structure_report 函数，把这段可复用处理逻辑集中封装。
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    refresh: bool = False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    requested_date, actual_date = resolve_date(date) # 调用这行代码对应的处理能力，推进当前业务流程。
    cached = _load_cached_market_structure( # 设置 cached，保存后续处理需要使用的值。
        session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        requested_date=requested_date, # 设置 requested_date，保存后续处理需要使用的值。
        actual_date=actual_date, # 设置 actual_date，保存后续处理需要使用的值。
        refresh=refresh, # 设置 refresh，保存后续处理需要使用的值。
    )
    if cached is not None:  # 判断 cached is not None，决定是否进入这个处理分支。
        return cached  # 返回当前函数的处理结果或页面要渲染的结构。

    limit_rows = session.exec(select(DailyLimitUp).where(DailyLimitUp.date == actual_date)).all()  # 执行数据库查询，读取后续接口或计算需要的数据。
    fried_rows = session.exec(select(DailyFried).where(DailyFried.date == actual_date)).all()  # 执行数据库查询，读取后续接口或计算需要的数据。
    sector_rows = session.exec(select(DailySector).where(DailySector.date == actual_date)).all()  # 执行数据库查询，读取后续接口或计算需要的数据。
    promotion_rows = session.exec(select(DailyPromotion).where(DailyPromotion.date == actual_date)).all()  # 执行数据库查询，读取后续接口或计算需要的数据。
    dragon_sector_rows = session.exec(select(DragonSector).where(DragonSector.date == actual_date)).all()  # 执行数据库查询，读取后续接口或计算需要的数据。
    dragon_rows = session.exec(select(DragonTiger).where(DragonTiger.date == actual_date)).all()  # 执行数据库查询，读取后续接口或计算需要的数据。
    market = session.get(DailyMarket, actual_date) # 设置 market，保存后续处理需要使用的值。

    base_report = _build_rule_structure( # 设置 base_report，保存后续处理需要使用的值。
        requested_date=requested_date, # 设置 requested_date，保存后续处理需要使用的值。
        actual_date=actual_date, # 设置 actual_date，保存后续处理需要使用的值。
        market=market, # 设置 market，保存后续处理需要使用的值。
        limit_rows=limit_rows, # 设置 limit_rows，保存后续处理需要使用的值。
        fried_rows=fried_rows, # 设置 fried_rows，保存后续处理需要使用的值。
        sector_rows=sector_rows, # 设置 sector_rows，保存后续处理需要使用的值。
        promotion_rows=promotion_rows, # 设置 promotion_rows，保存后续处理需要使用的值。
        dragon_sector_rows=dragon_sector_rows, # 设置 dragon_sector_rows，保存后续处理需要使用的值。
        dragon_rows=dragon_rows, # 设置 dragon_rows，保存后续处理需要使用的值。
    )
    enhanced = await asyncio.to_thread(_call_longcat_market_structure, base_report) # 设置 enhanced，保存后续处理需要使用的值。
    _save_market_structure_cache(session, enhanced) # 调用这行代码对应的处理能力，推进当前业务流程。
    return enhanced  # 返回当前函数的处理结果或页面要渲染的结构。


async def collect_market_structure_cache(date: str) -> int:  # 定义 collect_market_structure_cache 函数，把这段可复用处理逻辑集中封装。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        payload = await get_market_structure_report(date, session, refresh=True) # 设置 payload，保存后续处理需要使用的值。
    stock_roles = payload.get("stock_roles") # 设置 stock_roles，保存后续处理需要使用的值。
    return len(stock_roles) if isinstance(stock_roles, list) else 0  # 返回当前函数的处理结果或页面要渲染的结构。
