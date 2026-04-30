"""
文件说明：个股诊断服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import hashlib  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime, timedelta  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Any  # 导入依赖模块或业务对象，供后续代码使用。
from urllib.parse import urlsplit, urlunsplit  # 导入依赖模块或业务对象，供后续代码使用。

from sqlmodel import Session, select  # 导入依赖模块或业务对象，供后续代码使用。

from app.models.responses import (  # 导入依赖模块或业务对象，供后续代码使用。
    StockDiagnosisDimensionResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    StockDiagnosisEvidenceResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    StockDiagnosisResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.models.tables import (  # 导入依赖模块或业务对象，供后续代码使用。
    DailyFried, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyLimitUp, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyMarket, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyPromotion, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailySector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonSector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonTiger, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    StockDiagnosisCache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    WebSearchCache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.services.llm_clients import (  # 导入依赖模块或业务对象，供后续代码使用。
    HAS_TAVILY_API_KEY, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    LONGCAT_API_KEY, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    LONGCAT_MAX_TOKENS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    LONGCAT_MODEL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _build_longcat_evidence_payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _call_longcat_chat, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _extract_json_payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _extract_longcat_content, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _search_tavily_news, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.services.market_structure import (  # 导入依赖模块或业务对象，供后续代码使用。
    get_market_structure_report, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    get_stock_structure_signal, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.utils.date_utils import resolve_date  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("service.stock_diagnosis") # 设置 logger，保存后续处理需要使用的值。

DIAGNOSIS_VERSION = "stock_diag_v1" # 设置 DIAGNOSIS_VERSION，保存后续处理需要使用的值。
LONGCAT_DIAGNOSIS_MAX_TOKENS = min(1800, LONGCAT_MAX_TOKENS) # 设置 LONGCAT_DIAGNOSIS_MAX_TOKENS，保存后续处理需要使用的值。
GENERIC_REASON_HINTS = ( # 设置 GENERIC_REASON_HINTS，保存后续处理需要使用的值。
    "市场情绪", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "资金流入", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "资金回流", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "板块轮动", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "热点轮动", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "风险偏好", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "技术反抽", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "情绪修复", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
CONCRETE_REASON_HINTS = ( # 设置 CONCRETE_REASON_HINTS，保存后续处理需要使用的值。
    "公告", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "订单", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "业绩", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "合同", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "产品", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "客户", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "回购", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "分红", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "投产", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "政策", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "招标", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "重组", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "收购", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "合作", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "算力", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "机器人", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "低空", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "半导体", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
ROLE_LABELS = { # 设置 ROLE_LABELS，保存后续处理需要使用的值。
    "leader": "板块龙头", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "core": "板块中军", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "lagging": "补涨承接", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "follower": "板块跟风", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "independent": "独立逻辑", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "arbitrage": "套利博弈", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
PHASE_LABELS = { # 设置 PHASE_LABELS，保存后续处理需要使用的值。
    "emerging": "发酵期", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "main_uptrend": "主升期", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "high_divergence": "高位分歧", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "rotation": "轮动期", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "cooldown": "退潮期", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
MARKET_STAGE_LABELS = { # 设置 MARKET_STAGE_LABELS，保存后续处理需要使用的值。
    "consensus": "主线共振", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "rotation": "轮动博弈", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "high_divergence": "高位分歧", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "decline": "退潮防守", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}

def _now_str() -> str:  # 定义 _now_str 函数，把这段可复用处理逻辑集中封装。
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # 返回当前函数的处理结果或页面要渲染的结构。


def _today_str() -> str:  # 定义 _today_str 函数，把这段可复用处理逻辑集中封装。
    return datetime.now().strftime("%Y-%m-%d")  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_code(raw_code: str) -> str:  # 定义 _normalize_code 函数，把这段可复用处理逻辑集中封装。
    digits = re.sub(r"\D", "", str(raw_code or "").strip()) # 设置 digits，保存后续处理需要使用的值。
    if len(digits) >= 6:  # 判断 len(digits) >= 6，决定是否进入这个处理分支。
        return digits[-6:]  # 返回当前函数的处理结果或页面要渲染的结构。
    return digits  # 返回当前函数的处理结果或页面要渲染的结构。


def _safe_float(value: Any, default: float = 0.0) -> float:  # 定义 _safe_float 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return float(value)  # 返回当前函数的处理结果或页面要渲染的结构。
    except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。


def _clamp_score(value: float) -> int:  # 定义 _clamp_score 函数，把这段可复用处理逻辑集中封装。
    return max(0, min(100, int(round(value))))  # 返回当前函数的处理结果或页面要渲染的结构。


def _clamp_ratio(value: float) -> float:  # 定义 _clamp_ratio 函数，把这段可复用处理逻辑集中封装。
    return max(0.0, min(1.0, round(value, 4)))  # 返回当前函数的处理结果或页面要渲染的结构。


def _trim_text(value: str, max_chars: int = 180) -> str:  # 定义 _trim_text 函数，把这段可复用处理逻辑集中封装。
    text = " ".join(str(value or "").split()) # 设置 text，保存后续处理需要使用的值。
    if len(text) <= max_chars:  # 判断 len(text) <= max_chars，决定是否进入这个处理分支。
        return text  # 返回当前函数的处理结果或页面要渲染的结构。
    return f"{text[: max_chars - 1]}..."  # 返回当前函数的处理结果或页面要渲染的结构。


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


def _parse_clock_minutes(value: str) -> int | None:  # 定义 _parse_clock_minutes 函数，把这段可复用处理逻辑集中封装。
    text = str(value or "").strip() # 设置 text，保存后续处理需要使用的值。
    if not re.fullmatch(r"\d{2}:\d{2}", text):  # 判断 not re.fullmatch(r"\d{2}:\d{2}", text)，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    hour, minute = text.split(":") # 调用这行代码对应的处理能力，推进当前业务流程。
    return int(hour) * 60 + int(minute)  # 返回当前函数的处理结果或页面要渲染的结构。


def _percentile_score(value: float, values: list[float]) -> int:  # 定义 _percentile_score 函数，把这段可复用处理逻辑集中封装。
    cleaned = sorted(_safe_float(item) for item in values if item is not None) # 设置 cleaned，保存后续处理需要使用的值。
    if not cleaned:  # 判断 not cleaned，决定是否进入这个处理分支。
        return 50  # 返回当前函数的处理结果或页面要渲染的结构。
    if len(cleaned) == 1:  # 判断 len(cleaned) == 1，决定是否进入这个处理分支。
        return 100 if _safe_float(value) >= cleaned[0] else 0  # 返回当前函数的处理结果或页面要渲染的结构。
    current = _safe_float(value) # 设置 current，保存后续处理需要使用的值。
    below_or_equal = sum(1 for item in cleaned if item <= current) # 设置 below_or_equal，保存后续处理需要使用的值。
    return _clamp_score((below_or_equal - 1) / max(1, len(cleaned) - 1) * 100)  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_url(url: str) -> str:  # 定义 _normalize_url 函数，把这段可复用处理逻辑集中封装。
    raw = str(url or "").strip() # 设置 raw，保存后续处理需要使用的值。
    if not raw:  # 判断 not raw，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        parts = urlsplit(raw) # 设置 parts，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return raw  # 返回当前函数的处理结果或页面要渲染的结构。
    return urlunsplit((parts.scheme, parts.netloc, parts.path, parts.query, ""))  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_generic_reason(text: str) -> bool:  # 定义 _is_generic_reason 函数，把这段可复用处理逻辑集中封装。
    reason = " ".join(str(text or "").split()) # 设置 reason，保存后续处理需要使用的值。
    if not reason:  # 判断 not reason，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    generic_hits = sum(1 for hint in GENERIC_REASON_HINTS if hint in reason) # 设置 generic_hits，保存后续处理需要使用的值。
    concrete_hits = sum(1 for hint in CONCRETE_REASON_HINTS if hint in reason) # 设置 concrete_hits，保存后续处理需要使用的值。
    return generic_hits >= 2 and concrete_hits == 0 and len(reason) < 48  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_concrete_reason(text: str) -> bool:  # 定义 _is_concrete_reason 函数，把这段可复用处理逻辑集中封装。
    reason = " ".join(str(text or "").split()) # 设置 reason，保存后续处理需要使用的值。
    if not reason:  # 判断 not reason，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if not _is_generic_reason(reason) and any(hint in reason for hint in CONCRETE_REASON_HINTS):  # 判断 not _is_generic_reason(reason) and any(hint in reason for hint in CONCRETE_REASON_HINTS)，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    return bool(re.search(r"\d", reason)) and len(reason) >= 8  # 返回当前函数的处理结果或页面要渲染的结构。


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


def _score_from_sustainability(value: str) -> int:  # 定义 _score_from_sustainability 函数，把这段可复用处理逻辑集中封装。
    normalized = str(value or "").strip().lower() # 设置 normalized，保存后续处理需要使用的值。
    if normalized == "high":  # 判断 normalized == "high"，决定是否进入这个处理分支。
        return 92  # 返回当前函数的处理结果或页面要渲染的结构。
    if normalized == "medium":  # 判断 normalized == "medium"，决定是否进入这个处理分支。
        return 72  # 返回当前函数的处理结果或页面要渲染的结构。
    if normalized == "low":  # 判断 normalized == "low"，决定是否进入这个处理分支。
        return 38  # 返回当前函数的处理结果或页面要渲染的结构。
    return 55  # 返回当前函数的处理结果或页面要渲染的结构。


def _format_money_brief(value: float) -> str:  # 定义 _format_money_brief 函数，把这段可复用处理逻辑集中封装。
    amount = _safe_float(value) # 设置 amount，保存后续处理需要使用的值。
    if amount >= 100_000_000:  # 判断 amount >= 100_000_000，决定是否进入这个处理分支。
        return f"{amount / 100_000_000:.1f}亿"  # 返回当前函数的处理结果或页面要渲染的结构。
    if amount >= 10_000:  # 判断 amount >= 10_000，决定是否进入这个处理分支。
        return f"{amount / 10_000:.1f}万"  # 返回当前函数的处理结果或页面要渲染的结构。
    return f"{amount:.0f}"  # 返回当前函数的处理结果或页面要渲染的结构。


def _diagnosis_cache_mode(  # 定义 _diagnosis_cache_mode 函数，把这段可复用处理逻辑集中封装。
    *,
    allow_llm_enhancement: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    allow_web_search: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if allow_llm_enhancement and allow_web_search:  # 判断 allow_llm_enhancement and allow_web_search，决定是否进入这个处理分支。
        return "llm_web"  # 返回当前函数的处理结果或页面要渲染的结构。
    if allow_llm_enhancement:  # 判断 allow_llm_enhancement，决定是否进入这个处理分支。
        return "llm_local"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "local"  # 返回当前函数的处理结果或页面要渲染的结构。


def _diagnosis_cache_key(  # 定义 _diagnosis_cache_key 函数，把这段可复用处理逻辑集中封装。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    allow_llm_enhancement: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    allow_web_search: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return (  # 返回当前函数的处理结果或页面要渲染的结构。
        f"{DIAGNOSIS_VERSION}:" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        f"{_diagnosis_cache_mode(allow_llm_enhancement=allow_llm_enhancement, allow_web_search=allow_web_search)}:" # 调用这行代码对应的处理能力，推进当前业务流程。
        f"{trade_date}:{code}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )


def _search_cache_key(trade_date: str, entity_type: str, entity_key: str, query: str) -> str:  # 定义 _search_cache_key 函数，把这段可复用处理逻辑集中封装。
    digest = hashlib.sha1(query.encode("utf-8")).hexdigest()[:16] # 设置 digest，保存后续处理需要使用的值。
    return f"{trade_date}:{entity_type}:{entity_key}:{digest}"  # 返回当前函数的处理结果或页面要渲染的结构。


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


def _load_cached_diagnosis(  # 定义 _load_cached_diagnosis 函数，把这段可复用处理逻辑集中封装。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    requested_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    actual_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    refresh: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    allow_llm_enhancement: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    allow_web_search: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> StockDiagnosisResponse | None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if refresh:  # 判断 refresh，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    row = session.get( # 设置 row，保存后续处理需要使用的值。
        StockDiagnosisCache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        _diagnosis_cache_key( # 调用这行代码对应的处理能力，推进当前业务流程。
            actual_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            code, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            allow_llm_enhancement=allow_llm_enhancement, # 设置 allow_llm_enhancement，保存后续处理需要使用的值。
            allow_web_search=allow_web_search, # 设置 allow_web_search，保存后续处理需要使用的值。
        ),
    )
    if row is None or not _is_cache_valid(row.expires_at):  # 判断 row is None or not _is_cache_valid(row.expires_at)，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = json.loads(row.payload) if row.payload else {} # 设置 payload，保存后续处理需要使用的值。
        response = StockDiagnosisResponse.model_validate(payload) # 设置 response，保存后续处理需要使用的值。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("decode stock diagnosis cache failed date=%s code=%s error=%s", actual_date, code, exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    response.requested_date = requested_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
    response.actual_date = actual_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return response  # 返回当前函数的处理结果或页面要渲染的结构。


def _save_diagnosis_cache(  # 定义 _save_diagnosis_cache 函数，把这段可复用处理逻辑集中封装。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    response: StockDiagnosisResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    allow_llm_enhancement: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    allow_web_search: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    cache_key = _diagnosis_cache_key( # 设置 cache_key，保存后续处理需要使用的值。
        response.actual_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        response.code, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        allow_llm_enhancement=allow_llm_enhancement, # 设置 allow_llm_enhancement，保存后续处理需要使用的值。
        allow_web_search=allow_web_search, # 设置 allow_web_search，保存后续处理需要使用的值。
    )
    row = session.get(StockDiagnosisCache, cache_key) # 设置 row，保存后续处理需要使用的值。
    if row is None:  # 判断 row is None，决定是否进入这个处理分支。
        row = StockDiagnosisCache(cache_key=cache_key) # 设置 row，保存后续处理需要使用的值。
    row.trade_date = response.actual_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
    row.code = response.code # 执行当前语句，完成该位置对应的数据处理或流程控制。
    row.mode = response.mode # 执行当前语句，完成该位置对应的数据处理或流程控制。
    row.payload = json.dumps(response.model_dump(mode="json"), ensure_ascii=False) # 调用这行代码对应的处理能力，推进当前业务流程。
    row.updated_at = _now_str() # 调用这行代码对应的处理能力，推进当前业务流程。
    row.expires_at = _cache_expiry_for_trade_date(response.actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。
    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。


def _load_cached_search(session: Session, cache_key: str) -> list[dict[str, Any]] | None:  # 定义 _load_cached_search 函数，把这段可复用处理逻辑集中封装。
    row = session.get(WebSearchCache, cache_key) # 设置 row，保存后续处理需要使用的值。
    if row is None or not _is_cache_valid(row.expires_at):  # 判断 row is None or not _is_cache_valid(row.expires_at)，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = json.loads(row.payload) if row.payload else [] # 设置 payload，保存后续处理需要使用的值。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("decode web search cache failed key=%s error=%s", cache_key, exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    return payload if isinstance(payload, list) else None  # 返回当前函数的处理结果或页面要渲染的结构。


def _save_search_cache(  # 定义 _save_search_cache 函数，把这段可复用处理逻辑集中封装。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    cache_key: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    entity_type: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    entity_key: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    query: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    row = session.get(WebSearchCache, cache_key) # 设置 row，保存后续处理需要使用的值。
    if row is None:  # 判断 row is None，决定是否进入这个处理分支。
        row = WebSearchCache(cache_key=cache_key) # 设置 row，保存后续处理需要使用的值。
    row.trade_date = trade_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
    row.entity_type = entity_type # 执行当前语句，完成该位置对应的数据处理或流程控制。
    row.entity_key = entity_key # 执行当前语句，完成该位置对应的数据处理或流程控制。
    row.query = query # 执行当前语句，完成该位置对应的数据处理或流程控制。
    row.payload = json.dumps(payload, ensure_ascii=False) # 调用这行代码对应的处理能力，推进当前业务流程。
    row.source_count = len({str(item.get("source") or "").strip() for item in payload if isinstance(item, dict)}) # 调用这行代码对应的处理能力，推进当前业务流程。
    row.evidence_count = len(payload) # 调用这行代码对应的处理能力，推进当前业务流程。
    row.created_at = row.created_at or _now_str() # 调用这行代码对应的处理能力，推进当前业务流程。
    row.expires_at = _cache_expiry_for_trade_date(trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。
    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。


def _get_search_evidence(  # 定义 _get_search_evidence 函数，把这段可复用处理逻辑集中封装。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    entity_type: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    entity_key: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    query: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[dict[str, Any]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    cache_key = _search_cache_key(trade_date, entity_type, entity_key, query) # 设置 cache_key，保存后续处理需要使用的值。
    cached = _load_cached_search(session, cache_key) # 设置 cached，保存后续处理需要使用的值。
    if cached is not None:  # 判断 cached is not None，决定是否进入这个处理分支。
        return cached  # 返回当前函数的处理结果或页面要渲染的结构。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        rows = _search_tavily_news(query, report_date=trade_date) # 设置 rows，保存后续处理需要使用的值。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("stock diagnosis tavily search failed type=%s key=%s error=%s", entity_type, entity_key, exc)  # 记录运行日志，用于观察流程状态和排查问题。
        rows = [] # 设置 rows，保存后续处理需要使用的值。

    normalized: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen_url: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if not isinstance(row, dict):  # 判断 not isinstance(row, dict)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        normalized_url = _normalize_url(str(row.get("url") or "")) # 设置 normalized_url，保存后续处理需要使用的值。
        if not normalized_url or normalized_url in seen_url:  # 判断 not normalized_url or normalized_url in seen_url，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen_url.add(normalized_url) # 调用这行代码对应的处理能力，推进当前业务流程。
        normalized.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "query": query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "title": str(row.get("title") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "url": normalized_url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source": str(row.get("source") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "published_at": str(row.get("published_at") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "snippet": str(row.get("snippet") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "content": str(row.get("content") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "raw_content": str(row.get("raw_content") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "score": _safe_float(row.get("score"), 0.0), # 调用这行代码对应的处理能力，推进当前业务流程。
                "entity_type": entity_type, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "entity_key": entity_key, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )
        if len(normalized) >= 4:  # 判断 len(normalized) >= 4，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。

    _save_search_cache( # 调用这行代码对应的处理能力，推进当前业务流程。
        session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        cache_key=cache_key, # 设置 cache_key，保存后续处理需要使用的值。
        trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
        entity_type=entity_type, # 设置 entity_type，保存后续处理需要使用的值。
        entity_key=entity_key, # 设置 entity_key，保存后续处理需要使用的值。
        query=query, # 设置 query，保存后续处理需要使用的值。
        payload=normalized, # 设置 payload，保存后续处理需要使用的值。
    )
    return normalized  # 返回当前函数的处理结果或页面要渲染的结构。


def _load_stock_context(actual_date: str, code: str, session: Session) -> dict[str, Any] | None:  # 定义 _load_stock_context 函数，把这段可复用处理逻辑集中封装。
    limit_row = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DailyLimitUp).where(DailyLimitUp.date == actual_date).where(DailyLimitUp.code == code)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).first() # 调用这行代码对应的处理能力，推进当前业务流程。
    fried_row = None # 设置 fried_row，保存后续处理需要使用的值。
    stock_row: DailyLimitUp | DailyFried | None = limit_row # 执行当前语句，完成该位置对应的数据处理或流程控制。
    is_limit_up = True # 设置 is_limit_up，保存后续处理需要使用的值。
    if stock_row is None:  # 判断 stock_row is None，决定是否进入这个处理分支。
        fried_row = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyFried).where(DailyFried.date == actual_date).where(DailyFried.code == code)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).first() # 调用这行代码对应的处理能力，推进当前业务流程。
        stock_row = fried_row # 设置 stock_row，保存后续处理需要使用的值。
        is_limit_up = False # 设置 is_limit_up，保存后续处理需要使用的值。
    if stock_row is None:  # 判断 stock_row is None，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    market = session.get(DailyMarket, actual_date) # 设置 market，保存后续处理需要使用的值。
    promotions = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DailyPromotion).where(DailyPromotion.date == actual_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    promotion_map = {int(item.from_board or 0): _safe_float(item.rate, 0.0) for item in promotions} # 设置 promotion_map，保存后续处理需要使用的值。

    dragon = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DragonTiger).where(DragonTiger.date == actual_date).where(DragonTiger.code == code)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).first() # 调用这行代码对应的处理能力，推进当前业务流程。
    dragon_sector_row = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DragonSector).where(DragonSector.date == actual_date).where(DragonSector.code == code)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).first() # 调用这行代码对应的处理能力，推进当前业务流程。

    stock_concepts = _parse_json_list(getattr(stock_row, "concepts", "[]")) # 设置 stock_concepts，保存后续处理需要使用的值。
    dragon_concepts = _parse_json_list(dragon_sector_row.sectors) if dragon_sector_row else [] # 设置 dragon_concepts，保存后续处理需要使用的值。
    sectors = _unique_strings(dragon_concepts + stock_concepts) # 设置 sectors，保存后续处理需要使用的值。

    sector_rows = [] # 设置 sector_rows，保存后续处理需要使用的值。
    if sectors:  # 判断 sectors，决定是否进入这个处理分支。
        sector_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailySector)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(DailySector.date == actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
            .where(DailySector.sector_name.in_(sectors))  # type: ignore[arg-type]
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    sector_universe = session.exec(select(DailySector).where(DailySector.date == actual_date)).all()  # 执行数据库查询，读取后续接口或计算需要的数据。

    peer_limit_rows = session.exec(select(DailyLimitUp).where(DailyLimitUp.date == actual_date)).all()  # 执行数据库查询，读取后续接口或计算需要的数据。
    peer_fried_rows = session.exec(select(DailyFried).where(DailyFried.date == actual_date)).all()  # 执行数据库查询，读取后续接口或计算需要的数据。
    peer_rows: list[DailyLimitUp | DailyFried] = [*peer_limit_rows, *peer_fried_rows] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "stock": stock_row, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "is_limit_up": is_limit_up, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "market": market, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "promotion_map": promotion_map, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "dragon": dragon, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "sectors": sectors, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "sector_rows": sector_rows, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "sector_universe": sector_universe, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "peers": peer_rows, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _pick_primary_sector(ctx: dict[str, Any]) -> tuple[str, DailySector | None]:  # 定义 _pick_primary_sector 函数，把这段可复用处理逻辑集中封装。
    sector_rows: list[DailySector] = list(ctx.get("sector_rows") or []) # 调用这行代码对应的处理能力，推进当前业务流程。
    sectors: list[str] = list(ctx.get("sectors") or []) # 调用这行代码对应的处理能力，推进当前业务流程。
    if not sector_rows:  # 判断 not sector_rows，决定是否进入这个处理分支。
        return (sectors[0] if sectors else ""), None  # 返回当前函数的处理结果或页面要渲染的结构。

    def _sector_rank(row: DailySector) -> tuple[float, float, float]:  # 定义 _sector_rank 函数，把这段可复用处理逻辑集中封装。
        return (  # 返回当前函数的处理结果或页面要渲染的结构。
            _safe_float(row.limit_up_count), # 调用这行代码对应的处理能力，推进当前业务流程。
            _safe_float(row.total_seal_money), # 调用这行代码对应的处理能力，推进当前业务流程。
            _safe_float(row.net_inflow), # 调用这行代码对应的处理能力，推进当前业务流程。
        )

    best = max(sector_rows, key=_sector_rank) # 设置 best，保存后续处理需要使用的值。
    return str(best.sector_name or ""), best  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_local_tags(  # 定义 _build_local_tags 函数，把这段可复用处理逻辑集中封装。
    *,
    stock: DailyLimitUp | DailyFried, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    is_limit_up: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    primary_sector_score: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    dragon: DragonTiger | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    money_score: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    trend_score: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    tags: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if int(stock.board or 0) >= 4:  # 判断 int(stock.board or 0) >= 4，决定是否进入这个处理分支。
        tags.append("高位核心") # 调用这行代码对应的处理能力，推进当前业务流程。
    elif int(stock.board or 0) >= 2:  # 判断 int(stock.board or 0) >= 2，决定是否进入这个处理分支。
        tags.append("连板前排") # 调用这行代码对应的处理能力，推进当前业务流程。
    elif is_limit_up:  # 判断 is_limit_up，决定是否进入这个处理分支。
        tags.append("首板观察") # 调用这行代码对应的处理能力，推进当前业务流程。

    if is_limit_up and int(stock.open_count or 0) == 0:  # 判断 is_limit_up and int(stock.open_count or 0) == 0，决定是否进入这个处理分支。
        tags.append("强封") # 调用这行代码对应的处理能力，推进当前业务流程。
    elif int(stock.open_count or 0) >= 3:  # 判断 int(stock.open_count or 0) >= 3，决定是否进入这个处理分支。
        tags.append("分歧换手") # 调用这行代码对应的处理能力，推进当前业务流程。

    if primary_sector_score >= 75:  # 判断 primary_sector_score >= 75，决定是否进入这个处理分支。
        tags.append("板块前排") # 调用这行代码对应的处理能力，推进当前业务流程。
    if dragon is not None:  # 判断 dragon is not None，决定是否进入这个处理分支。
        tags.append("龙虎榜") # 调用这行代码对应的处理能力，推进当前业务流程。
    if money_score >= 80:  # 判断 money_score >= 80，决定是否进入这个处理分支。
        tags.append("资金承接强") # 调用这行代码对应的处理能力，推进当前业务流程。
    if trend_score >= 80:  # 判断 trend_score >= 80，决定是否进入这个处理分支。
        tags.append("形态完整") # 调用这行代码对应的处理能力，推进当前业务流程。
    return tags  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_local_risks(  # 定义 _build_local_risks 函数，把这段可复用处理逻辑集中封装。
    *,
    stock: DailyLimitUp | DailyFried, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market: DailyMarket | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    is_limit_up: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    primary_sector_score: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    risks: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    board = int(stock.board or 0) # 设置 board，保存后续处理需要使用的值。
    open_count = int(stock.open_count or 0) # 设置 open_count，保存后续处理需要使用的值。

    if board >= 4:  # 判断 board >= 4，决定是否进入这个处理分支。
        risks.append("高位一致后次日分歧风险高") # 调用这行代码对应的处理能力，推进当前业务流程。
    elif board >= 2:  # 判断 board >= 2，决定是否进入这个处理分支。
        risks.append("连板晋级依赖情绪延续") # 调用这行代码对应的处理能力，推进当前业务流程。
    else:  # 处理上一个条件不成立时的备用逻辑。
        risks.append("首板次日溢价稳定性不足") # 调用这行代码对应的处理能力，推进当前业务流程。

    if open_count >= 3:  # 判断 open_count >= 3，决定是否进入这个处理分支。
        risks.append("开板次数偏多，筹码稳定性不足") # 调用这行代码对应的处理能力，推进当前业务流程。
    elif not is_limit_up:  # 判断 not is_limit_up，决定是否进入这个处理分支。
        risks.append("炸板股修复失败时回撤更快") # 调用这行代码对应的处理能力，推进当前业务流程。

    if primary_sector_score < 60:  # 判断 primary_sector_score < 60，决定是否进入这个处理分支。
        risks.append("板块承接偏弱，个股独立性要求更高") # 调用这行代码对应的处理能力，推进当前业务流程。
    if market is not None and int(market.sentiment_score or 0) < 45:  # 判断 market is not None and int(market.sentiment_score or 0) < 45，决定是否进入这个处理分支。
        risks.append("市场情绪偏弱时高位接力容错率下降") # 调用这行代码对应的处理能力，推进当前业务流程。

    return _unique_strings(risks)[:3]  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_local_comment(  # 定义 _build_local_comment 函数，把这段可复用处理逻辑集中封装。
    *,
    score: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    tags: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    risks: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    primary_sector: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    lead = "、".join(tags[:2]) if tags else "规则诊断" # 设置 lead，保存后续处理需要使用的值。
    risk = risks[0] if risks else "注意次日承接变化" # 设置 risk，保存后续处理需要使用的值。
    sector_text = f"{primary_sector}方向" if primary_sector else "当前方向" # 设置 sector_text，保存后续处理需要使用的值。
    return _trim_text(f"{lead}，综合分{score}。{sector_text}仍有辨识度，但{risk}。", max_chars=96)  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_local_summary(  # 定义 _build_local_summary 函数，把这段可复用处理逻辑集中封装。
    *,
    stock: DailyLimitUp | DailyFried, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    tags: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    primary_sector: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    risks: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    board = int(stock.board or 0) # 设置 board，保存后续处理需要使用的值。
    lead = "、".join(tags[:2]) if tags else "规则特征" # 设置 lead，保存后续处理需要使用的值。
    sector_text = primary_sector or "主线" # 设置 sector_text，保存后续处理需要使用的值。
    risk = risks[0] if risks else "次日承接仍需确认" # 设置 risk，保存后续处理需要使用的值。
    return _trim_text(  # 返回当前函数的处理结果或页面要渲染的结构。
        f"{board}板标的具备{lead}特征，当前更像{sector_text}方向的人气前排，但{risk}。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        max_chars=120, # 设置 max_chars，保存后续处理需要使用的值。
    )


def _build_local_bull_case(  # 定义 _build_local_bull_case 函数，把这段可复用处理逻辑集中封装。
    *,
    stock: DailyLimitUp | DailyFried, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    primary_sector_score: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    money_score: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    parts: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if money_score >= 75:  # 判断 money_score >= 75，决定是否进入这个处理分支。
        parts.append("资金承接处于当日高分位") # 调用这行代码对应的处理能力，推进当前业务流程。
    if primary_sector_score >= 70:  # 判断 primary_sector_score >= 70，决定是否进入这个处理分支。
        parts.append("所属板块强度靠前") # 调用这行代码对应的处理能力，推进当前业务流程。
    if int(stock.open_count or 0) == 0:  # 判断 int(stock.open_count or 0) == 0，决定是否进入这个处理分支。
        parts.append("封板结构较完整") # 调用这行代码对应的处理能力，推进当前业务流程。
    if int(stock.board or 0) >= 2:  # 判断 int(stock.board or 0) >= 2，决定是否进入这个处理分支。
        parts.append("连板辨识度已形成") # 调用这行代码对应的处理能力，推进当前业务流程。
    if not parts:  # 判断 not parts，决定是否进入这个处理分支。
        parts.append("若情绪回暖，存在修复窗口") # 调用这行代码对应的处理能力，推进当前业务流程。
    return _trim_text("，".join(parts), max_chars=96)  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_local_bear_case(  # 定义 _build_local_bear_case 函数，把这段可复用处理逻辑集中封装。
    *,
    stock: DailyLimitUp | DailyFried, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    risks: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    parts: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if int(stock.board or 0) >= 4:  # 判断 int(stock.board or 0) >= 4，决定是否进入这个处理分支。
        parts.append("高位一致预期一旦破坏，抛压会快速释放") # 调用这行代码对应的处理能力，推进当前业务流程。
    if int(stock.open_count or 0) >= 3:  # 判断 int(stock.open_count or 0) >= 3，决定是否进入这个处理分支。
        parts.append("反复开板说明分歧尚未完全收敛") # 调用这行代码对应的处理能力，推进当前业务流程。
    if not getattr(stock, "seal_money", 0):  # 判断 not getattr(stock, "seal_money", 0)，决定是否进入这个处理分支。
        parts.append("封单强度不足时难以支撑持续加速") # 调用这行代码对应的处理能力，推进当前业务流程。
    if not parts and risks:  # 判断 not parts and risks，决定是否进入这个处理分支。
        parts.append(risks[0]) # 调用这行代码对应的处理能力，推进当前业务流程。
    return _trim_text("，".join(parts[:2]), max_chars=96)  # 返回当前函数的处理结果或页面要渲染的结构。

def _apply_adjustments(  # 定义 _apply_adjustments 函数，把这段可复用处理逻辑集中封装。
    dimensions: dict[str, int], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    adjustments: dict[str, float], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    scale: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, int]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    result = dict(dimensions) # 设置 result，保存后续处理需要使用的值。
    for key, delta in adjustments.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
        if key not in result:  # 判断 key not in result，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        result[key] = _clamp_score(result[key] + delta * scale) # 调用这行代码对应的处理能力，推进当前业务流程。
    return result  # 返回当前函数的处理结果或页面要渲染的结构。


def _merge_market_structure_signal(  # 定义 _merge_market_structure_signal 函数，把这段可复用处理逻辑集中封装。
    local: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    signal: dict[str, Any] | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not signal:  # 判断 not signal，决定是否进入这个处理分支。
        return local  # 返回当前函数的处理结果或页面要渲染的结构。

    role = str(signal.get("role") or "").strip().lower() # 设置 role，保存后续处理需要使用的值。
    phase = str(signal.get("sector_phase") or "").strip().lower() # 设置 phase，保存后续处理需要使用的值。
    market_stage = str(signal.get("market_stage") or "").strip().lower() # 设置 market_stage，保存后续处理需要使用的值。
    role_confidence = _clamp_ratio(_safe_float(signal.get("role_confidence"), 0.55)) # 设置 role_confidence，保存后续处理需要使用的值。
    scale = 0.65 + role_confidence * 0.35 # 设置 scale，保存后续处理需要使用的值。

    role_adjustments = { # 设置 role_adjustments，保存后续处理需要使用的值。
        "leader": {"position": 14, "hotspot": 10, "sector": 6, "emotion": 4}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "core": {"position": 8, "money": 5, "sector": 5, "hotspot": 4}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "lagging": {"position": 4, "trend": 3, "hotspot": 5}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "follower": {"position": -8, "trend": -4, "hotspot": -6}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "independent": {"sector": -4, "hotspot": 3, "position": 2}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "arbitrage": {"trend": -8, "position": -6, "emotion": -4}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    phase_adjustments = { # 设置 phase_adjustments，保存后续处理需要使用的值。
        "emerging": {"sector": 5, "hotspot": 4}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "main_uptrend": {"sector": 8, "emotion": 6, "hotspot": 5}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "high_divergence": {"emotion": -4, "trend": -3}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "rotation": {"emotion": -2}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "cooldown": {"sector": -8, "emotion": -10, "hotspot": -6}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    market_stage_adjustments = { # 设置 market_stage_adjustments，保存后续处理需要使用的值。
        "consensus": {"emotion": 6, "sector": 4}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "rotation": {"emotion": -2}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "high_divergence": {"emotion": -5, "trend": -3}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "decline": {"emotion": -10, "sector": -6, "trend": -4}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }

    dimensions = dict(local.get("dimensions") or {}) # 设置 dimensions，保存后续处理需要使用的值。
    if role in role_adjustments:  # 判断 role in role_adjustments，决定是否进入这个处理分支。
        dimensions = _apply_adjustments(dimensions, role_adjustments[role], scale=scale) # 设置 dimensions，保存后续处理需要使用的值。
    if phase in phase_adjustments:  # 判断 phase in phase_adjustments，决定是否进入这个处理分支。
        dimensions = _apply_adjustments(dimensions, phase_adjustments[phase], scale=0.8) # 设置 dimensions，保存后续处理需要使用的值。
    if market_stage in market_stage_adjustments:  # 判断 market_stage in market_stage_adjustments，决定是否进入这个处理分支。
        dimensions = _apply_adjustments(dimensions, market_stage_adjustments[market_stage], scale=0.7) # 设置 dimensions，保存后续处理需要使用的值。

    local["dimensions"] = dimensions # 执行当前语句，完成该位置对应的数据处理或流程控制。
    local["score"] = _clamp_score(sum(dimensions.values()) / max(1, len(dimensions))) # 调用这行代码对应的处理能力，推进当前业务流程。
    local["market_role"] = role # 执行当前语句，完成该位置对应的数据处理或流程控制。
    local["market_role_confidence"] = role_confidence # 执行当前语句，完成该位置对应的数据处理或流程控制。
    local["sector_phase"] = phase # 执行当前语句，完成该位置对应的数据处理或流程控制。
    local["market_stage"] = market_stage # 执行当前语句，完成该位置对应的数据处理或流程控制。
    structure_mode = str(signal.get("structure_mode") or "").strip().lower() # 设置 structure_mode，保存后续处理需要使用的值。
    structure_engine_label = str(signal.get("structure_engine_label") or "").strip() # 设置 structure_engine_label，保存后续处理需要使用的值。
    local["leader_code"] = str(signal.get("leader_code") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
    local["market_structure_mode"] = structure_mode # 执行当前语句，完成该位置对应的数据处理或流程控制。
    local["market_structure_engine_label"] = structure_engine_label # 执行当前语句，完成该位置对应的数据处理或流程控制。
    local["market_structure_used"] = bool(structure_mode) # 调用这行代码对应的处理能力，推进当前业务流程。
    local["market_structure_llm_used"] = structure_mode.startswith("longcat") # 调用这行代码对应的处理能力，推进当前业务流程。

    role_label = ROLE_LABELS.get(role, "") # 设置 role_label，保存后续处理需要使用的值。
    phase_label = PHASE_LABELS.get(phase, "") # 设置 phase_label，保存后续处理需要使用的值。
    market_stage_label = MARKET_STAGE_LABELS.get(market_stage, "") # 设置 market_stage_label，保存后续处理需要使用的值。
    local["tags"] = _unique_strings( # 调用这行代码对应的处理能力，推进当前业务流程。
        [item for item in [role_label, phase_label, market_stage_label] if item] + list(local.get("tags") or []) # 调用这行代码对应的处理能力，推进当前业务流程。
    )

    structure_logic = _trim_text(str(signal.get("sector_logic") or "").strip(), max_chars=72) # 设置 structure_logic，保存后续处理需要使用的值。
    structure_reason = _trim_text(str(signal.get("reasoning") or "").strip(), max_chars=72) # 设置 structure_reason，保存后续处理需要使用的值。
    local["catalysts"] = _unique_strings( # 调用这行代码对应的处理能力，推进当前业务流程。
        [item for item in [structure_logic, structure_reason] if item] + list(local.get("catalysts") or []) # 调用这行代码对应的处理能力，推进当前业务流程。
    )[:3] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    if role_label or phase_label:  # 判断 role_label or phase_label，决定是否进入这个处理分支。
        structure_prefix = " / ".join([item for item in [role_label, phase_label] if item]) # 设置 structure_prefix，保存后续处理需要使用的值。
        local["comment"] = _trim_text(f"{structure_prefix}, {local['comment']}", max_chars=96) # 调用这行代码对应的处理能力，推进当前业务流程。
        local["llm_summary"] = _trim_text(f"{structure_prefix}, {local['llm_summary']}", max_chars=120) # 调用这行代码对应的处理能力，推进当前业务流程。

    confidence_floor = _safe_float(local.get("local_confidence"), 0.0) # 设置 confidence_floor，保存后续处理需要使用的值。
    if local["market_structure_llm_used"]:  # 判断 local["market_structure_llm_used"]，决定是否进入这个处理分支。
        confidence_floor = max(confidence_floor, _clamp_ratio(confidence_floor + role_confidence * 0.18)) # 设置 confidence_floor，保存后续处理需要使用的值。
        local["llm_used"] = True # 执行当前语句，完成该位置对应的数据处理或流程控制。
        local["mode"] = "market_structure_fused" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        local["engine_label"] = "LongCat 市场结构 + 规则引擎" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    elif local["market_structure_used"]:  # 判断 local["market_structure_used"]，决定是否进入这个处理分支。
        local["mode"] = "rules_market_structure_fused" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        local["engine_label"] = structure_engine_label or "规则市场结构 + 规则引擎" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    local["confidence"] = max(_safe_float(local.get("confidence"), 0.0), confidence_floor) # 调用这行代码对应的处理能力，推进当前业务流程。
    return local  # 返回当前函数的处理结果或页面要渲染的结构。
    return local  # 返回当前函数的处理结果或页面要渲染的结构。


def _compute_local_diagnosis(  # 定义 _compute_local_diagnosis 函数，把这段可复用处理逻辑集中封装。
    ctx: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    requested_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    actual_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stock: DailyLimitUp | DailyFried = ctx["stock"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market: DailyMarket | None = ctx.get("market") # 调用这行代码对应的处理能力，推进当前业务流程。
    is_limit_up = bool(ctx.get("is_limit_up")) # 设置 is_limit_up，保存后续处理需要使用的值。
    promotion_map: dict[int, float] = dict(ctx.get("promotion_map") or {}) # 调用这行代码对应的处理能力，推进当前业务流程。
    peers: list[DailyLimitUp | DailyFried] = list(ctx.get("peers") or []) # 调用这行代码对应的处理能力，推进当前业务流程。
    dragon: DragonTiger | None = ctx.get("dragon") # 调用这行代码对应的处理能力，推进当前业务流程。
    primary_sector, primary_sector_row = _pick_primary_sector(ctx) # 调用这行代码对应的处理能力，推进当前业务流程。
    sector_universe: list[DailySector] = list(ctx.get("sector_universe") or []) # 调用这行代码对应的处理能力，推进当前业务流程。

    amount_values = [_safe_float(item.amount) for item in peers] # 设置 amount_values，保存后续处理需要使用的值。
    seal_values = [_safe_float(getattr(item, "seal_money", 0.0)) for item in peers] # 设置 seal_values，保存后续处理需要使用的值。
    turnover_values = [_safe_float(item.turnover) for item in peers] # 设置 turnover_values，保存后续处理需要使用的值。
    sector_limit_values = [_safe_float(item.limit_up_count) for item in sector_universe] # 设置 sector_limit_values，保存后续处理需要使用的值。
    sector_seal_values = [_safe_float(item.total_seal_money) for item in sector_universe] # 设置 sector_seal_values，保存后续处理需要使用的值。
    sector_flow_values = [_safe_float(item.net_inflow) for item in sector_universe] # 设置 sector_flow_values，保存后续处理需要使用的值。

    amount_score = _percentile_score(_safe_float(stock.amount), amount_values) # 设置 amount_score，保存后续处理需要使用的值。
    seal_score = _percentile_score(_safe_float(getattr(stock, "seal_money", 0.0)), seal_values) # 设置 seal_score，保存后续处理需要使用的值。
    turnover_score = _percentile_score(_safe_float(stock.turnover), turnover_values) # 设置 turnover_score，保存后续处理需要使用的值。

    board = int(stock.board or 0) # 设置 board，保存后续处理需要使用的值。
    open_count = int(stock.open_count or 0) # 设置 open_count，保存后续处理需要使用的值。
    market_score = int(market.sentiment_score or 0) if market else 45 # 设置 market_score，保存后续处理需要使用的值。
    board_score = _clamp_score(35 + board * 14 + (10 if is_limit_up else -6) - open_count * 4) # 设置 board_score，保存后续处理需要使用的值。
    promotion_score = promotion_map.get(max(board - 1, 0), 35.0 if is_limit_up else 20.0) # 设置 promotion_score，保存后续处理需要使用的值。

    emotion = _clamp_score(0.45 * market_score + 0.35 * board_score + 0.20 * promotion_score) # 设置 emotion，保存后续处理需要使用的值。
    if _safe_float(getattr(stock, "seal_money", 0.0)) > 0:  # 判断 _safe_float(getattr(stock, "seal_money", 0.0)) > 0，决定是否进入这个处理分支。
        money = _clamp_score(0.40 * seal_score + 0.35 * amount_score + 0.25 * turnover_score) # 设置 money，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        money = _clamp_score(0.60 * amount_score + 0.40 * turnover_score) # 设置 money，保存后续处理需要使用的值。

    first_minutes = _parse_clock_minutes(getattr(stock, "first_time", "")) # 设置 first_minutes，保存后续处理需要使用的值。
    seal_minutes = _parse_clock_minutes(getattr(stock, "seal_time", "")) # 设置 seal_minutes，保存后续处理需要使用的值。
    trend = 60 if is_limit_up else 38 # 设置 trend，保存后续处理需要使用的值。
    if first_minutes is not None:  # 判断 first_minutes is not None，决定是否进入这个处理分支。
        if first_minutes <= 9 * 60 + 30:  # 判断 first_minutes <= 9 * 60 + 30，决定是否进入这个处理分支。
            trend += 14 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        elif first_minutes <= 10 * 60:  # 判断 first_minutes <= 10 * 60，决定是否进入这个处理分支。
            trend += 8 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        elif first_minutes >= 14 * 60:  # 判断 first_minutes >= 14 * 60，决定是否进入这个处理分支。
            trend -= 6 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if is_limit_up:  # 判断 is_limit_up，决定是否进入这个处理分支。
        if open_count == 0:  # 判断 open_count == 0，决定是否进入这个处理分支。
            trend += 16 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        elif open_count == 1:  # 判断 open_count == 1，决定是否进入这个处理分支。
            trend += 8 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        elif open_count >= 3:  # 判断 open_count >= 3，决定是否进入这个处理分支。
            trend -= 10 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if seal_minutes is not None and seal_minutes >= 14 * 60 + 30 and open_count > 0:  # 判断 seal_minutes is not None and seal_minutes >= 14 * 60 + 30 and open_count > 0，决定是否进入这个处理分支。
            trend -= 4 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    else:  # 处理上一个条件不成立时的备用逻辑。
        trend -= min(12, open_count * 3) # 调用这行代码对应的处理能力，推进当前业务流程。
        trend += 8 if _safe_float(getattr(stock, "max_limit_pct", 0.0)) >= 9.5 else 0 # 调用这行代码对应的处理能力，推进当前业务流程。
    trend = _clamp_score(trend) # 设置 trend，保存后续处理需要使用的值。

    if primary_sector_row is not None:  # 判断 primary_sector_row is not None，决定是否进入这个处理分支。
        sector = _clamp_score( # 设置 sector，保存后续处理需要使用的值。
            0.35 * _percentile_score(_safe_float(primary_sector_row.limit_up_count), sector_limit_values) # 调用这行代码对应的处理能力，推进当前业务流程。
            + 0.35 * _percentile_score(_safe_float(primary_sector_row.total_seal_money), sector_seal_values) # 调用这行代码对应的处理能力，推进当前业务流程。
            + 0.20 * _percentile_score(_safe_float(primary_sector_row.net_inflow), sector_flow_values) # 调用这行代码对应的处理能力，推进当前业务流程。
            + 0.10 * _score_from_sustainability(primary_sector_row.sustainability) # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        sector_catalyst = _trim_text(primary_sector_row.catalyst, max_chars=72) # 设置 sector_catalyst，保存后续处理需要使用的值。
        sector_logic = _trim_text(primary_sector_row.logic, max_chars=72) # 设置 sector_logic，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        sector = 48 if primary_sector else 35 # 设置 sector，保存后续处理需要使用的值。
        sector_catalyst = "" # 设置 sector_catalyst，保存后续处理需要使用的值。
        sector_logic = "" # 设置 sector_logic，保存后续处理需要使用的值。

    stock_reason = _trim_text(getattr(stock, "reason", ""), max_chars=96) # 设置 stock_reason，保存后续处理需要使用的值。
    hotspot = 35 # 设置 hotspot，保存后续处理需要使用的值。
    if board >= 2:  # 判断 board >= 2，决定是否进入这个处理分支。
        hotspot += 12 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if _is_concrete_reason(stock_reason):  # 判断 _is_concrete_reason(stock_reason)，决定是否进入这个处理分支。
        hotspot += 18 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    elif stock_reason:  # 判断 stock_reason，决定是否进入这个处理分支。
        hotspot += 8 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if sector_catalyst or sector_logic:  # 判断 sector_catalyst or sector_logic，决定是否进入这个处理分支。
        hotspot += 16 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if sector >= 75:  # 判断 sector >= 75，决定是否进入这个处理分支。
        hotspot += 14 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if dragon is not None:  # 判断 dragon is not None，决定是否进入这个处理分支。
        hotspot += 6 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    hotspot = _clamp_score(hotspot) # 设置 hotspot，保存后续处理需要使用的值。

    dragon_score = _safe_float(dragon.score if dragon is not None else 20.0 if board >= 3 else 0.0) # 设置 dragon_score，保存后续处理需要使用的值。
    position = _clamp_score(0.45 * board_score + 0.25 * amount_score + 0.15 * seal_score + 0.15 * dragon_score) # 设置 position，保存后续处理需要使用的值。

    dimensions = { # 设置 dimensions，保存后续处理需要使用的值。
        "emotion": emotion, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "money": money, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "trend": trend, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "sector": sector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "hotspot": hotspot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "position": position, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    score = _clamp_score(sum(dimensions.values()) / len(dimensions)) # 设置 score，保存后续处理需要使用的值。

    tags = _build_local_tags( # 设置 tags，保存后续处理需要使用的值。
        stock=stock, # 设置 stock，保存后续处理需要使用的值。
        is_limit_up=is_limit_up, # 设置 is_limit_up，保存后续处理需要使用的值。
        primary_sector_score=sector, # 设置 primary_sector_score，保存后续处理需要使用的值。
        dragon=dragon, # 设置 dragon，保存后续处理需要使用的值。
        money_score=money, # 设置 money_score，保存后续处理需要使用的值。
        trend_score=trend, # 设置 trend_score，保存后续处理需要使用的值。
    )
    risks = _build_local_risks( # 设置 risks，保存后续处理需要使用的值。
        stock=stock, # 设置 stock，保存后续处理需要使用的值。
        market=market, # 设置 market，保存后续处理需要使用的值。
        is_limit_up=is_limit_up, # 设置 is_limit_up，保存后续处理需要使用的值。
        primary_sector_score=sector, # 设置 primary_sector_score，保存后续处理需要使用的值。
    )

    local_confidence = 0.18 # 设置 local_confidence，保存后续处理需要使用的值。
    if _is_concrete_reason(stock_reason):  # 判断 _is_concrete_reason(stock_reason)，决定是否进入这个处理分支。
        local_confidence += 0.28 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    elif stock_reason:  # 判断 stock_reason，决定是否进入这个处理分支。
        local_confidence += 0.10 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if primary_sector:  # 判断 primary_sector，决定是否进入这个处理分支。
        local_confidence += 0.10 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if sector_catalyst or sector_logic:  # 判断 sector_catalyst or sector_logic，决定是否进入这个处理分支。
        local_confidence += 0.14 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if sector >= 75:  # 判断 sector >= 75，决定是否进入这个处理分支。
        local_confidence += 0.10 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if dragon is not None:  # 判断 dragon is not None，决定是否进入这个处理分支。
        local_confidence += 0.08 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if market is not None and int(market.sentiment_score or 0) > 0:  # 判断 market is not None and int(market.sentiment_score or 0) > 0，决定是否进入这个处理分支。
        local_confidence += 0.08 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if board >= 2:  # 判断 board >= 2，决定是否进入这个处理分支。
        local_confidence += 0.06 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if amount_score >= 80:  # 判断 amount_score >= 80，决定是否进入这个处理分支。
        local_confidence += 0.06 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not primary_sector:  # 判断 not primary_sector，决定是否进入这个处理分支。
        local_confidence -= 0.10 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if _is_generic_reason(stock_reason):  # 判断 _is_generic_reason(stock_reason)，决定是否进入这个处理分支。
        local_confidence -= 0.12 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if open_count >= 4:  # 判断 open_count >= 4，决定是否进入这个处理分支。
        local_confidence -= 0.06 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    local_confidence = _clamp_ratio(local_confidence) # 设置 local_confidence，保存后续处理需要使用的值。

    priority = _clamp_ratio((0.40 * score + 0.25 * position + 0.20 * hotspot + 0.15 * money) / 100.0) # 设置 priority，保存后续处理需要使用的值。
    can_search_web = HAS_TAVILY_API_KEY and ( # 设置 can_search_web，保存后续处理需要使用的值。
        (priority >= 0.72 and local_confidence < 0.78) # 执行当前语句，完成该位置对应的数据处理或流程控制。
        or (priority >= 0.65 and hotspot < 65 and board >= 2) # 执行当前语句，完成该位置对应的数据处理或流程控制。
        or (dragon is not None and local_confidence < 0.82) # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "requested_date": requested_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "actual_date": actual_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "code": str(stock.code or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "name": str(stock.name or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "score": score, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "dimensions": dimensions, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "tags": tags, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "comment": _build_local_comment(score=score, tags=tags, risks=risks, primary_sector=primary_sector), # 调用这行代码对应的处理能力，推进当前业务流程。
        "llm_summary": _build_local_summary(stock=stock, tags=tags, primary_sector=primary_sector, risks=risks), # 调用这行代码对应的处理能力，推进当前业务流程。
        "bull_case": _build_local_bull_case(stock=stock, primary_sector_score=sector, money_score=money), # 调用这行代码对应的处理能力，推进当前业务流程。
        "bear_case": _build_local_bear_case(stock=stock, risks=risks), # 调用这行代码对应的处理能力，推进当前业务流程。
        "catalysts": _unique_strings([stock_reason, sector_catalyst, sector_logic])[:3], # 调用这行代码对应的处理能力，推进当前业务流程。
        "risks": risks, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "local_confidence": local_confidence, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "confidence": local_confidence, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "priority": priority, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "can_search_web": can_search_web, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "web_search_used": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "llm_used": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "mode": "rules_only", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "engine_label": "规则引擎 v2", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "abstain": True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "primary_sector": primary_sector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "primary_sector_score": sector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "stock_reason": stock_reason, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "sector_catalyst": sector_catalyst, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "sector_logic": sector_logic, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "market_score": market_score, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "dragon": dragon, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "stock": stock, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _build_sector_query(trade_date: str, sector_name: str) -> str:  # 定义 _build_sector_query 函数，把这段可复用处理逻辑集中封装。
    return f"{trade_date} A股 {sector_name} 催化 政策 订单 公告 新闻"  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_stock_query(trade_date: str, stock_name: str, code: str, sector_name: str) -> str:  # 定义 _build_stock_query 函数，把这段可复用处理逻辑集中封装。
    sector_part = f" {sector_name}" if sector_name else "" # 设置 sector_part，保存后续处理需要使用的值。
    return f"{stock_name} {code} {trade_date}{sector_part} 公告 业绩 合同 产品 新闻"  # 返回当前函数的处理结果或页面要渲染的结构。


def _merge_evidence(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:  # 定义 _merge_evidence 函数，把这段可复用处理逻辑集中封装。
    merged: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen_url: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for row in sorted(rows, key=lambda item: _safe_float(item.get("score"), 0.0), reverse=True):  # 遍历数据集合，逐项执行同一套处理逻辑。
        if not isinstance(row, dict):  # 判断 not isinstance(row, dict)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        normalized_url = _normalize_url(str(row.get("url") or "")) # 设置 normalized_url，保存后续处理需要使用的值。
        if not normalized_url or normalized_url in seen_url:  # 判断 not normalized_url or normalized_url in seen_url，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen_url.add(normalized_url) # 调用这行代码对应的处理能力，推进当前业务流程。
        merged.append(row) # 调用这行代码对应的处理能力，推进当前业务流程。
        if len(merged) >= 6:  # 判断 len(merged) >= 6，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return merged  # 返回当前函数的处理结果或页面要渲染的结构。


def _collect_web_evidence(  # 定义 _collect_web_evidence 函数，把这段可复用处理逻辑集中封装。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    local: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[dict[str, Any]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not local.get("can_search_web"):  # 判断 not local.get("can_search_web")，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。

    stock: DailyLimitUp | DailyFried = local["stock"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    primary_sector = str(local.get("primary_sector") or "").strip() # 设置 primary_sector，保存后续处理需要使用的值。
    local_confidence = _safe_float(local.get("local_confidence"), 0.0) # 设置 local_confidence，保存后续处理需要使用的值。
    priority = _safe_float(local.get("priority"), 0.0) # 设置 priority，保存后续处理需要使用的值。
    stock_reason = str(local.get("stock_reason") or "").strip() # 设置 stock_reason，保存后续处理需要使用的值。

    collected: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if primary_sector:  # 判断 primary_sector，决定是否进入这个处理分支。
        collected.extend( # 调用这行代码对应的处理能力，推进当前业务流程。
            _get_search_evidence( # 调用这行代码对应的处理能力，推进当前业务流程。
                session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
                entity_type="sector", # 设置 entity_type，保存后续处理需要使用的值。
                entity_key=primary_sector, # 设置 entity_key，保存后续处理需要使用的值。
                query=_build_sector_query(trade_date, primary_sector), # 设置 query，保存后续处理需要使用的值。
            )
        )

    should_search_stock = ( # 设置 should_search_stock，保存后续处理需要使用的值。
        priority >= 0.72 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            local_confidence < 0.74 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            or _is_generic_reason(stock_reason) # 调用这行代码对应的处理能力，推进当前业务流程。
            or not collected # 执行当前语句，完成该位置对应的数据处理或流程控制。
            or local.get("dragon") is not None # 调用这行代码对应的处理能力，推进当前业务流程。
        )
    )
    if should_search_stock:  # 判断 should_search_stock，决定是否进入这个处理分支。
        collected.extend( # 调用这行代码对应的处理能力，推进当前业务流程。
            _get_search_evidence( # 调用这行代码对应的处理能力，推进当前业务流程。
                session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
                entity_type="stock", # 设置 entity_type，保存后续处理需要使用的值。
                entity_key=str(stock.code or ""), # 设置 entity_key，保存后续处理需要使用的值。
                query=_build_stock_query(trade_date, str(stock.name or ""), str(stock.code or ""), primary_sector), # 设置 query，保存后续处理需要使用的值。
            )
        )

    return _merge_evidence(collected)  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_longcat_list(value: Any, *, max_items: int = 3) -> list[str]:  # 定义 _parse_longcat_list 函数，把这段可复用处理逻辑集中封装。
    if isinstance(value, list):  # 判断 isinstance(value, list)，决定是否进入这个处理分支。
        items = value # 设置 items，保存后续处理需要使用的值。
    elif isinstance(value, str):  # 判断 isinstance(value, str)，决定是否进入这个处理分支。
        items = re.split(r"[，,、\n]+", value) # 设置 items，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        items = [] # 设置 items，保存后续处理需要使用的值。
    result: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item in items:  # 遍历数据集合，逐项执行同一套处理逻辑。
        text = _trim_text(str(item or "").strip(), max_chars=72) # 设置 text，保存后续处理需要使用的值。
        if not text:  # 判断 not text，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        result.append(text) # 调用这行代码对应的处理能力，推进当前业务流程。
        if len(result) >= max_items:  # 判断 len(result) >= max_items，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return _unique_strings(result)  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_confidence(value: Any) -> float:  # 定义 _normalize_confidence 函数，把这段可复用处理逻辑集中封装。
    confidence = _safe_float(value, 0.0) # 设置 confidence，保存后续处理需要使用的值。
    if confidence > 1.0:  # 判断 confidence > 1.0，决定是否进入这个处理分支。
        confidence = confidence / 100.0 # 设置 confidence，保存后续处理需要使用的值。
    return _clamp_ratio(confidence)  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_evidence_ids(value: Any, *, max_id: int) -> list[int]:  # 定义 _parse_evidence_ids 函数，把这段可复用处理逻辑集中封装。
    if isinstance(value, list):  # 判断 isinstance(value, list)，决定是否进入这个处理分支。
        raw_items = value # 设置 raw_items，保存后续处理需要使用的值。
    elif isinstance(value, str):  # 判断 isinstance(value, str)，决定是否进入这个处理分支。
        raw_items = re.findall(r"\d+", value) # 设置 raw_items，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        raw_items = [] # 设置 raw_items，保存后续处理需要使用的值。
    result: list[int] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item in raw_items:  # 遍历数据集合，逐项执行同一套处理逻辑。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            idx = int(str(item).strip()) # 设置 idx，保存后续处理需要使用的值。
        except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if idx < 1 or idx > max_id or idx in result:  # 判断 idx < 1 or idx > max_id or idx in result，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        result.append(idx) # 调用这行代码对应的处理能力，推进当前业务流程。
    return result  # 返回当前函数的处理结果或页面要渲染的结构。


def _enhance_with_longcat(  # 定义 _enhance_with_longcat 函数，把这段可复用处理逻辑集中封装。
    *,
    local: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    evidence: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not LONGCAT_API_KEY:  # 判断 not LONGCAT_API_KEY，决定是否进入这个处理分支。
        return local  # 返回当前函数的处理结果或页面要渲染的结构。

    stock: DailyLimitUp | DailyFried = local["stock"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    evidence_payload = _build_longcat_evidence_payload(evidence) # 设置 evidence_payload，保存后续处理需要使用的值。
    system_prompt = ( # 设置 system_prompt，保存后续处理需要使用的值。
        "你是A股短线复盘诊断助手。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "只能基于输入里的规则分、结构化事实和 evidence 作答，禁止编造。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "不得修改 score 或 dimensions，不得输出投资建议。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "必须输出 JSON 对象，不得输出 markdown。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    user_payload = { # 设置 user_payload，保存后续处理需要使用的值。
        "task": "基于规则诊断结果补充一段可靠、克制的个股AI诊断说明", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "rules": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "只能解释 input.local_rules 已给出的分数与维度，不得重算或修改它们", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "若 evidence 不足以支持新的外部催化，abstain 必须为 true，summary 需明确写证据不足", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "summary、bull_case、bear_case 都必须是简洁中文短句", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "risks 和 catalysts 必须为数组，各返回 1-3 条", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "若引用 evidence，必须返回有效的 evidence_ids", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "禁止出现投资建议表述", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ],
        "output_schema": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "summary": "一句话总结当前强弱与约束", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "bull_case": "偏强逻辑", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "bear_case": "偏弱逻辑", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "catalysts": ["催化1"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "risks": ["风险1"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "confidence": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "evidence_ids": [1], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "abstain": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        "input": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "trade_date": local["actual_date"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "stock": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "code": str(stock.code or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "name": str(stock.name or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "board": int(stock.board or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
                "open_count": int(stock.open_count or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
                "amount": _format_money_brief(_safe_float(stock.amount)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "seal_money": _format_money_brief(_safe_float(getattr(stock, "seal_money", 0.0))), # 调用这行代码对应的处理能力，推进当前业务流程。
                "turnover": round(_safe_float(stock.turnover), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason": str(local.get("stock_reason") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "primary_sector": str(local.get("primary_sector") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            },
            "local_rules": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "score": int(local["score"]), # 调用这行代码对应的处理能力，推进当前业务流程。
                "dimensions": dict(local["dimensions"]), # 调用这行代码对应的处理能力，推进当前业务流程。
                "tags": list(local["tags"]), # 调用这行代码对应的处理能力，推进当前业务流程。
                "comment": str(local["comment"]), # 调用这行代码对应的处理能力，推进当前业务流程。
                "bull_case": str(local["bull_case"]), # 调用这行代码对应的处理能力，推进当前业务流程。
                "bear_case": str(local["bear_case"]), # 调用这行代码对应的处理能力，推进当前业务流程。
                "risks": list(local["risks"]), # 调用这行代码对应的处理能力，推进当前业务流程。
                "catalysts": list(local["catalysts"]), # 调用这行代码对应的处理能力，推进当前业务流程。
                "local_confidence": float(local["local_confidence"]), # 调用这行代码对应的处理能力，推进当前业务流程。
            },
            "market_structure": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "market_stage": str(local.get("market_stage") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "sector_phase": str(local.get("sector_phase") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "role": str(local.get("market_role") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "role_confidence": float(_safe_float(local.get("market_role_confidence"), 0.0)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "leader_code": str(local.get("leader_code") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            },
            "evidence": evidence_payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
    }
    req_payload = { # 设置 req_payload，保存后续处理需要使用的值。
        "model": LONGCAT_MODEL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "temperature": 0.05, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "max_tokens": LONGCAT_DIAGNOSIS_MAX_TOKENS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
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
        logger.warning("stock diagnosis longcat failed date=%s code=%s error=%s", local["actual_date"], local["code"], exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return local  # 返回当前函数的处理结果或页面要渲染的结构。

    if not isinstance(parsed, dict):  # 判断 not isinstance(parsed, dict)，决定是否进入这个处理分支。
        return local  # 返回当前函数的处理结果或页面要渲染的结构。

    summary = _trim_text(str(parsed.get("summary") or "").strip(), max_chars=120) # 设置 summary，保存后续处理需要使用的值。
    bull_case = _trim_text(str(parsed.get("bull_case") or "").strip(), max_chars=120) # 设置 bull_case，保存后续处理需要使用的值。
    bear_case = _trim_text(str(parsed.get("bear_case") or "").strip(), max_chars=120) # 设置 bear_case，保存后续处理需要使用的值。
    catalysts = _parse_longcat_list(parsed.get("catalysts"), max_items=3) # 设置 catalysts，保存后续处理需要使用的值。
    risks = _parse_longcat_list(parsed.get("risks"), max_items=3) # 设置 risks，保存后续处理需要使用的值。
    confidence = _normalize_confidence(parsed.get("confidence")) # 设置 confidence，保存后续处理需要使用的值。
    evidence_ids = _parse_evidence_ids(parsed.get("evidence_ids"), max_id=len(evidence)) # 设置 evidence_ids，保存后续处理需要使用的值。
    abstain = bool(parsed.get("abstain")) or not summary # 设置 abstain，保存后续处理需要使用的值。

    if summary and not abstain:  # 判断 summary and not abstain，决定是否进入这个处理分支。
        local["llm_summary"] = summary # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if bull_case and not abstain:  # 判断 bull_case and not abstain，决定是否进入这个处理分支。
        local["bull_case"] = bull_case # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if bear_case and not abstain:  # 判断 bear_case and not abstain，决定是否进入这个处理分支。
        local["bear_case"] = bear_case # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if catalysts and not abstain:  # 判断 catalysts and not abstain，决定是否进入这个处理分支。
        local["catalysts"] = catalysts # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if risks and not abstain:  # 判断 risks and not abstain，决定是否进入这个处理分支。
        local["risks"] = risks # 执行当前语句，完成该位置对应的数据处理或流程控制。

    local["confidence"] = max(_safe_float(local.get("local_confidence"), 0.0), confidence) # 调用这行代码对应的处理能力，推进当前业务流程。
    local["evidence_ids"] = evidence_ids if not abstain else [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    local["abstain"] = abstain # 执行当前语句，完成该位置对应的数据处理或流程控制。
    local["llm_used"] = not abstain # 执行当前语句，完成该位置对应的数据处理或流程控制。
    local["web_search_used"] = bool(evidence) # 调用这行代码对应的处理能力，推进当前业务流程。
    if not abstain:  # 判断 not abstain，决定是否进入这个处理分支。
        if bool(local.get("market_structure_used")):  # 判断 bool(local.get("market_structure_used"))，决定是否进入这个处理分支。
            local["mode"] = "market_structure_longcat" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            local["engine_label"] = "LongCat 市场结构 + 个股分析" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        else:  # 处理上一个条件不成立时的备用逻辑。
            local["mode"] = "longcat_enhanced" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            local["engine_label"] = "LongCat 增强" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        local["comment"] = summary # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return local  # 返回当前函数的处理结果或页面要渲染的结构。

def _build_evidence_response(evidence: list[dict[str, Any]]) -> list[StockDiagnosisEvidenceResponse]:  # 定义 _build_evidence_response 函数，把这段可复用处理逻辑集中封装。
    result: list[StockDiagnosisEvidenceResponse] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for idx, item in enumerate(evidence, start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        result.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            StockDiagnosisEvidenceResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
                id=idx, # 设置 id，保存后续处理需要使用的值。
                title=str(item.get("title") or ""), # 设置 title，保存后续处理需要使用的值。
                source=str(item.get("source") or ""), # 设置 source，保存后续处理需要使用的值。
                published_at=str(item.get("published_at") or ""), # 设置 published_at，保存后续处理需要使用的值。
                url=str(item.get("url") or ""), # 设置 url，保存后续处理需要使用的值。
                entity_type=str(item.get("entity_type") or ""), # 设置 entity_type，保存后续处理需要使用的值。
                entity_key=str(item.get("entity_key") or ""), # 设置 entity_key，保存后续处理需要使用的值。
            )
        )
    return result  # 返回当前函数的处理结果或页面要渲染的结构。


async def build_stock_diagnosis(  # 定义 build_stock_diagnosis 函数，把这段可复用处理逻辑集中封装。
    *,
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    refresh: bool = False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    allow_llm_enhancement: bool = True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    allow_web_search: bool = False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> StockDiagnosisResponse: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    requested_date, actual_date = resolve_date(date) # 调用这行代码对应的处理能力，推进当前业务流程。
    normalized_code = _normalize_code(code) # 设置 normalized_code，保存后续处理需要使用的值。
    if not normalized_code:  # 判断 not normalized_code，决定是否进入这个处理分支。
        raise ValueError("invalid stock code")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    cached = _load_cached_diagnosis( # 设置 cached，保存后续处理需要使用的值。
        session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        requested_date=requested_date, # 设置 requested_date，保存后续处理需要使用的值。
        actual_date=actual_date, # 设置 actual_date，保存后续处理需要使用的值。
        code=normalized_code, # 设置 code，保存后续处理需要使用的值。
        refresh=refresh, # 设置 refresh，保存后续处理需要使用的值。
        allow_llm_enhancement=allow_llm_enhancement, # 设置 allow_llm_enhancement，保存后续处理需要使用的值。
        allow_web_search=allow_web_search, # 设置 allow_web_search，保存后续处理需要使用的值。
    )
    if cached is not None:  # 判断 cached is not None，决定是否进入这个处理分支。
        return cached  # 返回当前函数的处理结果或页面要渲染的结构。

    ctx = _load_stock_context(actual_date, normalized_code, session) # 设置 ctx，保存后续处理需要使用的值。
    if ctx is None:  # 判断 ctx is None，决定是否进入这个处理分支。
        raise LookupError(f"stock not found for date={actual_date} code={normalized_code}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    local = _compute_local_diagnosis(ctx, requested_date=requested_date, actual_date=actual_date) # 设置 local，保存后续处理需要使用的值。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        structure_report = await get_market_structure_report(actual_date, session, refresh=refresh) # 设置 structure_report，保存后续处理需要使用的值。
        structure_signal = get_stock_structure_signal(structure_report, normalized_code) # 设置 structure_signal，保存后续处理需要使用的值。
        local = _merge_market_structure_signal(local, structure_signal) # 设置 local，保存后续处理需要使用的值。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
            "merge market structure failed date=%s code=%s error=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            actual_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            normalized_code, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            exc, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
    evidence: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    enhanced = local # 设置 enhanced，保存后续处理需要使用的值。
    if allow_web_search:  # 判断 allow_web_search，决定是否进入这个处理分支。
        evidence = _collect_web_evidence(session, trade_date=actual_date, local=local) # 设置 evidence，保存后续处理需要使用的值。
        local["web_search_used"] = bool(evidence) # 调用这行代码对应的处理能力，推进当前业务流程。
        if evidence:  # 判断 evidence，决定是否进入这个处理分支。
            local["can_search_web"] = True # 执行当前语句，完成该位置对应的数据处理或流程控制。
    else:  # 处理上一个条件不成立时的备用逻辑。
        local["can_search_web"] = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
        local["web_search_used"] = False # 执行当前语句，完成该位置对应的数据处理或流程控制。

    if allow_llm_enhancement:  # 判断 allow_llm_enhancement，决定是否进入这个处理分支。
        enhanced = await asyncio.to_thread(_enhance_with_longcat, local=local, evidence=evidence) # 设置 enhanced，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        enhanced["llm_used"] = bool(enhanced.get("market_structure_llm_used")) # 调用这行代码对应的处理能力，推进当前业务流程。
        enhanced["evidence_ids"] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        enhanced["abstain"] = True # 执行当前语句，完成该位置对应的数据处理或流程控制。

    response = StockDiagnosisResponse( # 设置 response，保存后续处理需要使用的值。
        requested_date=requested_date, # 设置 requested_date，保存后续处理需要使用的值。
        actual_date=actual_date, # 设置 actual_date，保存后续处理需要使用的值。
        code=enhanced["code"], # 设置 code，保存后续处理需要使用的值。
        name=enhanced["name"], # 设置 name，保存后续处理需要使用的值。
        mode=str(enhanced.get("mode") or "rules_only"), # 设置 mode，保存后续处理需要使用的值。
        engine_label=str(enhanced.get("engine_label") or "规则引擎 v2"), # 设置 engine_label，保存后续处理需要使用的值。
        score=int(enhanced["score"]), # 设置 score，保存后续处理需要使用的值。
        local_confidence=_clamp_ratio(_safe_float(enhanced.get("local_confidence"), 0.0)), # 设置 local_confidence，保存后续处理需要使用的值。
        confidence=_clamp_ratio(_safe_float(enhanced.get("confidence"), 0.0)), # 设置 confidence，保存后续处理需要使用的值。
        can_search_web=bool(enhanced.get("can_search_web")), # 设置 can_search_web，保存后续处理需要使用的值。
        web_search_used=bool(enhanced.get("web_search_used")), # 设置 web_search_used，保存后续处理需要使用的值。
        llm_used=bool(enhanced.get("llm_used")), # 设置 llm_used，保存后续处理需要使用的值。
        abstain=bool(enhanced.get("abstain")), # 设置 abstain，保存后续处理需要使用的值。
        dimensions=StockDiagnosisDimensionResponse(**enhanced["dimensions"]), # 设置 dimensions，保存后续处理需要使用的值。
        tags=list(enhanced.get("tags") or []), # 设置 tags，保存后续处理需要使用的值。
        comment=str(enhanced.get("comment") or ""), # 设置 comment，保存后续处理需要使用的值。
        llm_summary=str(enhanced.get("llm_summary") or ""), # 设置 llm_summary，保存后续处理需要使用的值。
        bull_case=str(enhanced.get("bull_case") or ""), # 设置 bull_case，保存后续处理需要使用的值。
        bear_case=str(enhanced.get("bear_case") or ""), # 设置 bear_case，保存后续处理需要使用的值。
        catalysts=list(enhanced.get("catalysts") or []), # 设置 catalysts，保存后续处理需要使用的值。
        risks=list(enhanced.get("risks") or []), # 设置 risks，保存后续处理需要使用的值。
        evidence_ids=list(enhanced.get("evidence_ids") or []), # 设置 evidence_ids，保存后续处理需要使用的值。
        evidence=_build_evidence_response(evidence), # 设置 evidence，保存后续处理需要使用的值。
        updated_at=_now_str(), # 设置 updated_at，保存后续处理需要使用的值。
    )
    _save_diagnosis_cache( # 调用这行代码对应的处理能力，推进当前业务流程。
        session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        response, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        allow_llm_enhancement=allow_llm_enhancement, # 设置 allow_llm_enhancement，保存后续处理需要使用的值。
        allow_web_search=allow_web_search, # 设置 allow_web_search，保存后续处理需要使用的值。
    )
    return response  # 返回当前函数的处理结果或页面要渲染的结构。




