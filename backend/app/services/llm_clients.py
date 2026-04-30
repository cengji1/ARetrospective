"""
文件说明：大模型客户端封装。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import os  # 导入依赖模块或业务对象，供后续代码使用。
import random  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。
import time  # 导入依赖模块或业务对象，供后续代码使用。
from threading import Lock  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Any  # 导入依赖模块或业务对象，供后续代码使用。

import requests  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("service.llm_clients") # 设置 logger，保存后续处理需要使用的值。


def _env_int(name: str, default: int) -> int:  # 定义 _env_int 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return int(str(os.getenv(name, default)).strip())  # 返回当前函数的处理结果或页面要渲染的结构。
    except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。


def _env_float(name: str, default: float) -> float:  # 定义 _env_float 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return float(str(os.getenv(name, default)).strip())  # 返回当前函数的处理结果或页面要渲染的结构。
    except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。


def _load_tavily_api_keys() -> tuple[str, ...]:  # 定义 _load_tavily_api_keys 函数，把这段可复用处理逻辑集中封装。
    ordered: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    raw_values = ( # 设置 raw_values，保存后续处理需要使用的值。
        str(os.getenv("TAVILY_API_KEY", "")).strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
        str(os.getenv("TAVILY_API_KEYS", "")).strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    for raw in raw_values:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if not raw:  # 判断 not raw，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for token in re.split(r"[\s,;]+", raw):  # 遍历数据集合，逐项执行同一套处理逻辑。
            value = str(token or "").strip() # 设置 value，保存后续处理需要使用的值。
            if not value or value in seen:  # 判断 not value or value in seen，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            seen.add(value) # 调用这行代码对应的处理能力，推进当前业务流程。
            ordered.append(value) # 调用这行代码对应的处理能力，推进当前业务流程。
    return tuple(ordered)  # 返回当前函数的处理结果或页面要渲染的结构。


def _repair_utf8_mojibake(text: str) -> str:  # 定义 _repair_utf8_mojibake 函数，把这段可复用处理逻辑集中封装。
    value = str(text or "") # 设置 value，保存后续处理需要使用的值。
    if not any(0x80 <= ord(ch) <= 0xFF for ch in value):  # 判断 not any(0x80 <= ord(ch) <= 0xFF for ch in value)，决定是否进入这个处理分支。
        return value  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        repaired = value.encode("latin1").decode("utf-8") # 设置 repaired，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return value  # 返回当前函数的处理结果或页面要渲染的结构。
    chinese_before = sum("\u4e00" <= ch <= "\u9fff" for ch in value) # 设置 chinese_before，保存后续处理需要使用的值。
    chinese_after = sum("\u4e00" <= ch <= "\u9fff" for ch in repaired) # 设置 chinese_after，保存后续处理需要使用的值。
    return repaired if chinese_after >= chinese_before else value  # 返回当前函数的处理结果或页面要渲染的结构。


def _safe_float(value: Any, default: float = 0.0) -> float:  # 定义 _safe_float 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return float(value)  # 返回当前函数的处理结果或页面要渲染的结构。
    except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。


LONGCAT_API_KEY = str(os.getenv("LONGCAT_API_KEY", "")).strip() # 设置 LONGCAT_API_KEY，保存后续处理需要使用的值。
LONGCAT_BASE_URL = str(os.getenv("LONGCAT_BASE_URL", "https://api.longcat.chat")).rstrip("/") # 设置 LONGCAT_BASE_URL，保存后续处理需要使用的值。
LONGCAT_MODEL = ( # 设置 LONGCAT_MODEL，保存后续处理需要使用的值。
    str(os.getenv("LONGCAT_MODEL", "LongCat-Flash-Thinking-2601")).strip() # 调用这行代码对应的处理能力，推进当前业务流程。
    or "LongCat-Flash-Thinking-2601" # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
LONGCAT_CONNECT_TIMEOUT_SECONDS = max(3, _env_int("LONGCAT_CONNECT_TIMEOUT_SECONDS", 10)) # 设置 LONGCAT_CONNECT_TIMEOUT_SECONDS，保存后续处理需要使用的值。
LONGCAT_READ_TIMEOUT_SECONDS = max(10, _env_int("LONGCAT_READ_TIMEOUT_SECONDS", 90)) # 设置 LONGCAT_READ_TIMEOUT_SECONDS，保存后续处理需要使用的值。
LONGCAT_MAX_RETRIES = min(5, max(1, _env_int("LONGCAT_MAX_RETRIES", 3))) # 设置 LONGCAT_MAX_RETRIES，保存后续处理需要使用的值。
LONGCAT_RETRY_BASE_SECONDS = max(1, _env_int("LONGCAT_RETRY_BASE_SECONDS", 2)) # 设置 LONGCAT_RETRY_BASE_SECONDS，保存后续处理需要使用的值。
LONGCAT_STREAM_MIN_MAX_TOKENS = max(2000, _env_int("LONGCAT_STREAM_MIN_MAX_TOKENS", 4000)) # 设置 LONGCAT_STREAM_MIN_MAX_TOKENS，保存后续处理需要使用的值。
LONGCAT_MAX_TOKENS = max(1000, _env_int("LONGCAT_MAX_TOKENS", 3200)) # 设置 LONGCAT_MAX_TOKENS，保存后续处理需要使用的值。

TAVILY_API_KEYS = _load_tavily_api_keys() # 设置 TAVILY_API_KEYS，保存后续处理需要使用的值。
TAVILY_API_KEY = TAVILY_API_KEYS[0] if TAVILY_API_KEYS else "" # 设置 TAVILY_API_KEY，保存后续处理需要使用的值。
HAS_TAVILY_API_KEY = bool(TAVILY_API_KEYS) # 设置 HAS_TAVILY_API_KEY，保存后续处理需要使用的值。
TAVILY_BASE_URL = str(os.getenv("TAVILY_BASE_URL", "https://api.tavily.com")).rstrip("/") # 设置 TAVILY_BASE_URL，保存后续处理需要使用的值。
TAVILY_CONNECT_TIMEOUT_SECONDS = max(3, _env_int("TAVILY_CONNECT_TIMEOUT_SECONDS", 8)) # 设置 TAVILY_CONNECT_TIMEOUT_SECONDS，保存后续处理需要使用的值。
TAVILY_READ_TIMEOUT_SECONDS = max(6, _env_int("TAVILY_READ_TIMEOUT_SECONDS", 18)) # 设置 TAVILY_READ_TIMEOUT_SECONDS，保存后续处理需要使用的值。
TAVILY_MAX_RETRIES = min(5, max(1, _env_int("TAVILY_MAX_RETRIES", 3))) # 设置 TAVILY_MAX_RETRIES，保存后续处理需要使用的值。
TAVILY_RETRY_BASE_SECONDS = max(1, _env_int("TAVILY_RETRY_BASE_SECONDS", 2)) # 设置 TAVILY_RETRY_BASE_SECONDS，保存后续处理需要使用的值。
TAVILY_CLOSE_REPORT_SCORE_THRESHOLD = min( # 设置 TAVILY_CLOSE_REPORT_SCORE_THRESHOLD，保存后续处理需要使用的值。
    1.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max(0.0, _env_float("TAVILY_CLOSE_REPORT_SCORE_THRESHOLD", 0.7)), # 调用这行代码对应的处理能力，推进当前业务流程。
)
TAVILY_FINANCE_INCLUDE_DOMAINS: tuple[str, ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "reuters.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "bloomberg.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "cnbc.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "finance.yahoo.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "marketwatch.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
TAVILY_NEWS_INCLUDE_DOMAINS: tuple[str, ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "reuters.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "bloomberg.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "cnbc.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "wsj.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "finance.yahoo.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
LONGCAT_REPORT_TOTAL_EVIDENCE_MAX_CHARS = max( # 设置 LONGCAT_REPORT_TOTAL_EVIDENCE_MAX_CHARS，保存后续处理需要使用的值。
    6000, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _env_int("LONGCAT_REPORT_TOTAL_EVIDENCE_MAX_CHARS", 18000), # 调用这行代码对应的处理能力，推进当前业务流程。
)
LONGCAT_REPORT_PER_SOURCE_MAX_CHARS = max( # 设置 LONGCAT_REPORT_PER_SOURCE_MAX_CHARS，保存后续处理需要使用的值。
    800, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _env_int("LONGCAT_REPORT_PER_SOURCE_MAX_CHARS", 2400), # 调用这行代码对应的处理能力，推进当前业务流程。
)
_TAVILY_KEY_ROTATION_LOCK = Lock() # 设置 _TAVILY_KEY_ROTATION_LOCK，保存后续处理需要使用的值。
_TAVILY_KEY_ROTATION_INDEX = 0 # 设置 _TAVILY_KEY_ROTATION_INDEX，保存后续处理需要使用的值。


def _retry_delay_seconds(attempt: int, base_seconds: int, retry_after: str | None = None) -> float:  # 定义 _retry_delay_seconds 函数，把这段可复用处理逻辑集中封装。
    if retry_after:  # 判断 retry_after，决定是否进入这个处理分支。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            return max(float(retry_after), float(base_seconds))  # 返回当前函数的处理结果或页面要渲染的结构。
        except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            pass # 执行当前语句，完成该位置对应的数据处理或流程控制。
    jitter = random.uniform(0.1, 0.5) # 设置 jitter，保存后续处理需要使用的值。
    return min(20.0, base_seconds * (2 ** max(0, attempt - 1)) + jitter)  # 返回当前函数的处理结果或页面要渲染的结构。


def _ordered_tavily_api_keys() -> tuple[tuple[int, str], ...]:  # 定义 _ordered_tavily_api_keys 函数，把这段可复用处理逻辑集中封装。
    if not TAVILY_API_KEYS:  # 判断 not TAVILY_API_KEYS，决定是否进入这个处理分支。
        return ()  # 返回当前函数的处理结果或页面要渲染的结构。
    global _TAVILY_KEY_ROTATION_INDEX # 执行当前语句，完成该位置对应的数据处理或流程控制。
    with _TAVILY_KEY_ROTATION_LOCK: # 打开上下文资源，并在代码块结束后自动清理。
        start = _TAVILY_KEY_ROTATION_INDEX % len(TAVILY_API_KEYS) # 设置 start，保存后续处理需要使用的值。
        _TAVILY_KEY_ROTATION_INDEX = (_TAVILY_KEY_ROTATION_INDEX + 1) % len(TAVILY_API_KEYS) # 设置 _TAVILY_KEY_ROTATION_INDEX，保存后续处理需要使用的值。
    return tuple(  # 返回当前函数的处理结果或页面要渲染的结构。
        ((start + offset) % len(TAVILY_API_KEYS), TAVILY_API_KEYS[(start + offset) % len(TAVILY_API_KEYS)]) # 调用这行代码对应的处理能力，推进当前业务流程。
        for offset in range(len(TAVILY_API_KEYS))  # 遍历数据集合，逐项执行同一套处理逻辑。
    )


def _tavily_error_text(response: requests.Response | None) -> str:  # 定义 _tavily_error_text 函数，把这段可复用处理逻辑集中封装。
    if response is None:  # 判断 response is None，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        text = str(response.text or "").strip() # 设置 text，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    if len(text) > 240:  # 判断 len(text) > 240，决定是否进入这个处理分支。
        return f"{text[:237]}..."  # 返回当前函数的处理结果或页面要渲染的结构。
    return text  # 返回当前函数的处理结果或页面要渲染的结构。


def _should_rotate_tavily_key(status_code: int | None, detail: str) -> bool:  # 定义 _should_rotate_tavily_key 函数，把这段可复用处理逻辑集中封装。
    if status_code in {401, 402, 403, 429, 432, 433}:  # 判断 status_code in {401, 402, 403, 429, 432, 433}，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    if status_code not in {400, 422}:  # 判断 status_code not in {400, 422}，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    detail_lower = str(detail or "").lower() # 设置 detail_lower，保存后续处理需要使用的值。
    quota_hints = ( # 设置 quota_hints，保存后续处理需要使用的值。
        "quota", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "credit", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "credits", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "limit", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "rate limit", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "too many requests", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "unauthorized", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "invalid api key", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "invalid key", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "forbidden", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "exhausted", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    return any(hint in detail_lower for hint in quota_hints)  # 返回当前函数的处理结果或页面要渲染的结构。


def _mask_tavily_api_key(api_key: str) -> str:  # 定义 _mask_tavily_api_key 函数，把这段可复用处理逻辑集中封装。
    value = str(api_key or "").strip() # 设置 value，保存后续处理需要使用的值。
    if len(value) <= 12:  # 判断 len(value) <= 12，决定是否进入这个处理分支。
        return value  # 返回当前函数的处理结果或页面要渲染的结构。
    return f"{value[:10]}...{value[-6:]}"  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_tavily_usage_value(value: Any) -> str | int | float | bool | None:  # 定义 _normalize_tavily_usage_value 函数，把这段可复用处理逻辑集中封装。
    if value is None or isinstance(value, (str, int, float, bool)):  # 判断 value is None or isinstance(value, (str, int, float, bool))，决定是否进入这个处理分支。
        return value  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return str(value)  # 返回当前函数的处理结果或页面要渲染的结构。


def fetch_tavily_usage_snapshot() -> list[dict[str, Any]]:  # 定义 fetch_tavily_usage_snapshot 函数，把这段可复用处理逻辑集中封装。
    endpoint = f"{TAVILY_BASE_URL}/usage" # 设置 endpoint，保存后续处理需要使用的值。
    checked_at = time.strftime("%Y-%m-%d %H:%M:%S") # 设置 checked_at，保存后续处理需要使用的值。
    snapshots: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    for index, api_key in enumerate(TAVILY_API_KEYS, start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        response: requests.Response | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
        item: dict[str, Any] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "key_index": index, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "key_label": _mask_tavily_api_key(api_key), # 调用这行代码对应的处理能力，推进当前业务流程。
            "checked_at": checked_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "ok": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "status_code": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "error": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "usage": {}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            response = requests.get( # 设置 response，保存后续处理需要使用的值。
                endpoint, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers={"Authorization": f"Bearer {api_key}"}, # 设置 headers，保存后续处理需要使用的值。
                timeout=(TAVILY_CONNECT_TIMEOUT_SECONDS, TAVILY_READ_TIMEOUT_SECONDS), # 设置 timeout，保存后续处理需要使用的值。
            )
            item["status_code"] = int(response.status_code or 0) # 调用这行代码对应的处理能力，推进当前业务流程。
            response.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。
            raw_payload = response.json() # 设置 raw_payload，保存后续处理需要使用的值。
            payload = raw_payload if isinstance(raw_payload, dict) else {} # 设置 payload，保存后续处理需要使用的值。
            item["ok"] = True # 执行当前语句，完成该位置对应的数据处理或流程控制。
            item["usage"] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                str(key): _normalize_tavily_usage_value(value) # 调用这行代码对应的处理能力，推进当前业务流程。
                for key, value in payload.items()  # 遍历数据集合，逐项执行同一套处理逻辑。
            }
        except requests.exceptions.HTTPError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            item["error"] = _tavily_error_text(exc.response) or str(exc) # 调用这行代码对应的处理能力，推进当前业务流程。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            item["error"] = str(exc) # 调用这行代码对应的处理能力，推进当前业务流程。
        finally:  # 无论成功还是失败都执行这里的收尾逻辑。
            snapshots.append(item) # 调用这行代码对应的处理能力，推进当前业务流程。
            if response is not None:  # 判断 response is not None，决定是否进入这个处理分支。
                response.close() # 调用这行代码对应的处理能力，推进当前业务流程。

    return snapshots  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_tavily_payload(payload: dict[str, Any]) -> dict[str, str | int | float | bool | None]:  # 定义 _normalize_tavily_payload 函数，把这段可复用处理逻辑集中封装。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        str(key): _normalize_tavily_usage_value(value) # 调用这行代码对应的处理能力，推进当前业务流程。
        for key, value in payload.items()  # 遍历数据集合，逐项执行同一套处理逻辑。
    }


def _run_tavily_usage_probe(api_key: str, *, key_index: int, checked_at: str) -> dict[str, Any]:  # 定义 _run_tavily_usage_probe 函数，把这段可复用处理逻辑集中封装。
    endpoint = f"{TAVILY_BASE_URL}/usage" # 设置 endpoint，保存后续处理需要使用的值。
    response: requests.Response | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    item: dict[str, Any] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "name": "usage", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "ok": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "status_code": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "error": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "details": {}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        response = requests.get( # 设置 response，保存后续处理需要使用的值。
            endpoint, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            headers={"Authorization": f"Bearer {api_key}"}, # 设置 headers，保存后续处理需要使用的值。
            timeout=(TAVILY_CONNECT_TIMEOUT_SECONDS, TAVILY_READ_TIMEOUT_SECONDS), # 设置 timeout，保存后续处理需要使用的值。
        )
        item["status_code"] = int(response.status_code or 0) # 调用这行代码对应的处理能力，推进当前业务流程。
        response.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。
        raw_payload = response.json() # 设置 raw_payload，保存后续处理需要使用的值。
        payload = raw_payload if isinstance(raw_payload, dict) else {} # 设置 payload，保存后续处理需要使用的值。
        item["ok"] = True # 执行当前语句，完成该位置对应的数据处理或流程控制。
        item["details"] = _normalize_tavily_payload(payload) # 调用这行代码对应的处理能力，推进当前业务流程。
    except requests.exceptions.HTTPError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        item["error"] = _tavily_error_text(exc.response) or str(exc) # 调用这行代码对应的处理能力，推进当前业务流程。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        item["error"] = str(exc) # 调用这行代码对应的处理能力，推进当前业务流程。
    finally:  # 无论成功还是失败都执行这里的收尾逻辑。
        if response is not None:  # 判断 response is not None，决定是否进入这个处理分支。
            response.close() # 调用这行代码对应的处理能力，推进当前业务流程。
    return item  # 返回当前函数的处理结果或页面要渲染的结构。


def _run_tavily_search_probe(api_key: str, *, key_index: int, checked_at: str) -> dict[str, Any]:  # 定义 _run_tavily_search_probe 函数，把这段可复用处理逻辑集中封装。
    endpoint = f"{TAVILY_BASE_URL}/search" # 设置 endpoint，保存后续处理需要使用的值。
    payload = { # 设置 payload，保存后续处理需要使用的值。
        "query": "NVIDIA stock news", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "topic": "news", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "search_depth": "basic", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "max_results": 1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "include_answer": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "include_raw_content": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "include_images": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "include_image_descriptions": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "include_usage": True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    response: requests.Response | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    item: dict[str, Any] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "name": "search", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "ok": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "status_code": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "error": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "details": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "query": payload["query"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
    }
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        response = requests.post( # 设置 response，保存后续处理需要使用的值。
            endpoint, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            headers={ # 设置 headers，保存后续处理需要使用的值。
                "Authorization": f"Bearer {api_key}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "Content-Type": "application/json", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
            json=payload, # 设置 json，保存后续处理需要使用的值。
            timeout=(TAVILY_CONNECT_TIMEOUT_SECONDS, TAVILY_READ_TIMEOUT_SECONDS), # 设置 timeout，保存后续处理需要使用的值。
        )
        item["status_code"] = int(response.status_code or 0) # 调用这行代码对应的处理能力，推进当前业务流程。
        response.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。
        raw_payload = response.json() # 设置 raw_payload，保存后续处理需要使用的值。
        parsed = raw_payload if isinstance(raw_payload, dict) else {} # 设置 parsed，保存后续处理需要使用的值。
        details = { # 设置 details，保存后续处理需要使用的值。
            "query": payload["query"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "results_count": len(parsed.get("results", []) if isinstance(parsed.get("results"), list) else []), # 调用这行代码对应的处理能力，推进当前业务流程。
        }
        if "answer" in parsed:  # 判断 "answer" in parsed，决定是否进入这个处理分支。
            details["answer"] = _normalize_tavily_usage_value(parsed.get("answer")) # 调用这行代码对应的处理能力，推进当前业务流程。
        if "usage" in parsed:  # 判断 "usage" in parsed，决定是否进入这个处理分支。
            details["usage"] = _normalize_tavily_usage_value(parsed.get("usage")) # 调用这行代码对应的处理能力，推进当前业务流程。
        item["ok"] = True # 执行当前语句，完成该位置对应的数据处理或流程控制。
        item["details"] = _normalize_tavily_payload(details) # 调用这行代码对应的处理能力，推进当前业务流程。
    except requests.exceptions.HTTPError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        item["error"] = _tavily_error_text(exc.response) or str(exc) # 调用这行代码对应的处理能力，推进当前业务流程。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        item["error"] = str(exc) # 调用这行代码对应的处理能力，推进当前业务流程。
    finally:  # 无论成功还是失败都执行这里的收尾逻辑。
        if response is not None:  # 判断 response is not None，决定是否进入这个处理分支。
            response.close() # 调用这行代码对应的处理能力，推进当前业务流程。
    return item  # 返回当前函数的处理结果或页面要渲染的结构。


def fetch_tavily_diagnostic_snapshot() -> list[dict[str, Any]]:  # 定义 fetch_tavily_diagnostic_snapshot 函数，把这段可复用处理逻辑集中封装。
    checked_at = time.strftime("%Y-%m-%d %H:%M:%S") # 设置 checked_at，保存后续处理需要使用的值。
    snapshots: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    for index, api_key in enumerate(TAVILY_API_KEYS, start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        snapshots.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "key_index": index, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "key_label": _mask_tavily_api_key(api_key), # 调用这行代码对应的处理能力，推进当前业务流程。
                "checked_at": checked_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "usage_probe": _run_tavily_usage_probe(api_key, key_index=index, checked_at=checked_at), # 调用这行代码对应的处理能力，推进当前业务流程。
                "search_probe": _run_tavily_search_probe(api_key, key_index=index, checked_at=checked_at), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )

    return snapshots  # 返回当前函数的处理结果或页面要渲染的结构。


def _append_longcat_text_chunks(value: Any, chunks: list[str]) -> None:  # 定义 _append_longcat_text_chunks 函数，把这段可复用处理逻辑集中封装。
    if isinstance(value, str):  # 判断 isinstance(value, str)，决定是否进入这个处理分支。
        text = value.strip() # 设置 text，保存后续处理需要使用的值。
        if text:  # 判断 text，决定是否进入这个处理分支。
            chunks.append(text) # 调用这行代码对应的处理能力，推进当前业务流程。
        return # 返回计算或组装后的结果，交给调用方继续使用。
    if isinstance(value, list):  # 判断 isinstance(value, list)，决定是否进入这个处理分支。
        for item in value:  # 遍历数据集合，逐项执行同一套处理逻辑。
            if isinstance(item, dict):  # 判断 isinstance(item, dict)，决定是否进入这个处理分支。
                text = str(item.get("text") or item.get("content") or "").strip() # 设置 text，保存后续处理需要使用的值。
                if text:  # 判断 text，决定是否进入这个处理分支。
                    chunks.append(text) # 调用这行代码对应的处理能力，推进当前业务流程。
            elif isinstance(item, str):  # 判断 isinstance(item, str)，决定是否进入这个处理分支。
                text = item.strip() # 设置 text，保存后续处理需要使用的值。
                if text:  # 判断 text，决定是否进入这个处理分支。
                    chunks.append(text) # 调用这行代码对应的处理能力，推进当前业务流程。


def _should_stream_longcat(payload: dict[str, Any], *, prefer_stream: bool) -> bool:  # 定义 _should_stream_longcat 函数，把这段可复用处理逻辑集中封装。
    if prefer_stream:  # 判断 prefer_stream，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    max_tokens = int(_safe_float(payload.get("max_tokens"), 0)) # 设置 max_tokens，保存后续处理需要使用的值。
    return max_tokens >= LONGCAT_STREAM_MIN_MAX_TOKENS  # 返回当前函数的处理结果或页面要渲染的结构。


def _read_longcat_stream_payload(response: requests.Response) -> dict[str, Any]:  # 定义 _read_longcat_stream_payload 函数，把这段可复用处理逻辑集中封装。
    content_chunks: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reasoning_chunks: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    meta: dict[str, Any] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    done_seen = False # 设置 done_seen，保存后续处理需要使用的值。

    for raw_line in response.iter_lines(decode_unicode=True):  # 遍历数据集合，逐项执行同一套处理逻辑。
        if not raw_line:  # 判断 not raw_line，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        line = str(raw_line).strip() # 设置 line，保存后续处理需要使用的值。
        if line.startswith("data:"):  # 判断 line.startswith("data:")，决定是否进入这个处理分支。
            line = line[5:].strip() # 设置 line，保存后续处理需要使用的值。
        if not line:  # 判断 not line，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if line == "[DONE]":  # 判断 line == "[DONE]"，决定是否进入这个处理分支。
            done_seen = True # 设置 done_seen，保存后续处理需要使用的值。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            chunk = json.loads(line) # 设置 chunk，保存后续处理需要使用的值。
        except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if not isinstance(chunk, dict):  # 判断 not isinstance(chunk, dict)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for key in ("id", "model", "created"):  # 遍历数据集合，逐项执行同一套处理逻辑。
            if key in chunk and key not in meta:  # 判断 key in chunk and key not in meta，决定是否进入这个处理分支。
                meta[key] = chunk.get(key) # 调用这行代码对应的处理能力，推进当前业务流程。
        for choice in chunk.get("choices", []) if isinstance(chunk.get("choices"), list) else []:  # 遍历数据集合，逐项执行同一套处理逻辑。
            if not isinstance(choice, dict):  # 判断 not isinstance(choice, dict)，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for container_key in ("delta", "message"):  # 遍历数据集合，逐项执行同一套处理逻辑。
                container = choice.get(container_key) # 设置 container，保存后续处理需要使用的值。
                if not isinstance(container, dict):  # 判断 not isinstance(container, dict)，决定是否进入这个处理分支。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                _append_longcat_text_chunks(container.get("content"), content_chunks) # 调用这行代码对应的处理能力，推进当前业务流程。
                _append_longcat_text_chunks(container.get("reasoning_content"), reasoning_chunks) # 调用这行代码对应的处理能力，推进当前业务流程。
                _append_longcat_text_chunks(container.get("reasoning"), reasoning_chunks) # 调用这行代码对应的处理能力，推进当前业务流程。

    message: dict[str, Any] = {"content": _repair_utf8_mojibake("".join(content_chunks).strip())} # 调用这行代码对应的处理能力，推进当前业务流程。
    reasoning = _repair_utf8_mojibake("".join(reasoning_chunks).strip()) # 设置 reasoning，保存后续处理需要使用的值。
    if reasoning:  # 判断 reasoning，决定是否进入这个处理分支。
        message["reasoning_content"] = reasoning # 执行当前语句，完成该位置对应的数据处理或流程控制。

    payload: dict[str, Any] = {"choices": [{"message": message}]} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload.update(meta) # 调用这行代码对应的处理能力，推进当前业务流程。
    payload["_stream_done"] = done_seen # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return payload  # 返回当前函数的处理结果或页面要渲染的结构。


def _call_longcat_chat(payload: dict[str, Any], *, prefer_stream: bool = False) -> dict[str, Any]:  # 定义 _call_longcat_chat 函数，把这段可复用处理逻辑集中封装。
    if not LONGCAT_API_KEY:  # 判断 not LONGCAT_API_KEY，决定是否进入这个处理分支。
        raise RuntimeError("LONGCAT_API_KEY is not configured")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    endpoints = ( # 设置 endpoints，保存后续处理需要使用的值。
        f"{LONGCAT_BASE_URL}/openai/v1/chat/completions", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        f"{LONGCAT_BASE_URL}/openai/native/chat/completions", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        f"{LONGCAT_BASE_URL}/v1/chat/completions", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    use_stream = _should_stream_longcat(payload, prefer_stream=prefer_stream) # 设置 use_stream，保存后续处理需要使用的值。
    request_payload = dict(payload) # 设置 request_payload，保存后续处理需要使用的值。
    headers = { # 设置 headers，保存后续处理需要使用的值。
        "Authorization": f"Bearer {LONGCAT_API_KEY}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Content-Type": "application/json", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    if use_stream:  # 判断 use_stream，决定是否进入这个处理分支。
        request_payload["stream"] = True # 执行当前语句，完成该位置对应的数据处理或流程控制。
        headers["Accept"] = "text/event-stream" # 执行当前语句，完成该位置对应的数据处理或流程控制。

    last_error: Exception | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for endpoint in endpoints:  # 遍历数据集合，逐项执行同一套处理逻辑。
        for attempt in range(1, LONGCAT_MAX_RETRIES + 1):  # 遍历数据集合，逐项执行同一套处理逻辑。
            response: requests.Response | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
            try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                response = requests.post( # 设置 response，保存后续处理需要使用的值。
                    endpoint, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    headers=headers, # 设置 headers，保存后续处理需要使用的值。
                    json=request_payload, # 设置 json，保存后续处理需要使用的值。
                    timeout=(LONGCAT_CONNECT_TIMEOUT_SECONDS, LONGCAT_READ_TIMEOUT_SECONDS), # 设置 timeout，保存后续处理需要使用的值。
                    stream=use_stream, # 设置 stream，保存后续处理需要使用的值。
                )
                if response.status_code in {404, 405}:  # 判断 response.status_code in {404, 405}，决定是否进入这个处理分支。
                    logger.warning("longcat endpoint unsupported url=%s status=%s", endpoint, response.status_code)  # 记录运行日志，用于观察流程状态和排查问题。
                    break # 执行当前语句，完成该位置对应的数据处理或流程控制。
                if response.status_code == 429 and attempt < LONGCAT_MAX_RETRIES:  # 判断 response.status_code == 429 and attempt < LONGCAT_MAX_RETRIES，决定是否进入这个处理分支。
                    delay = _retry_delay_seconds( # 设置 delay，保存后续处理需要使用的值。
                        attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        LONGCAT_RETRY_BASE_SECONDS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        retry_after=response.headers.get("Retry-After"), # 设置 retry_after，保存后续处理需要使用的值。
                    )
                    logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                        "longcat rate limited url=%s attempt=%s/%s delay=%.1fs", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        endpoint, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        LONGCAT_MAX_RETRIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        delay, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    )
                    time.sleep(delay) # 调用这行代码对应的处理能力，推进当前业务流程。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                response.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。
                content_type = str(response.headers.get("Content-Type") or "").lower() # 设置 content_type，保存后续处理需要使用的值。
                if use_stream and "text/event-stream" in content_type:  # 判断 use_stream and "text/event-stream" in content_type，决定是否进入这个处理分支。
                    data = _read_longcat_stream_payload(response) # 设置 data，保存后续处理需要使用的值。
                    if not bool(data.get("_stream_done")):  # 判断 not bool(data.get("_stream_done"))，决定是否进入这个处理分支。
                        raise RuntimeError("longcat stream incomplete")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
                else:  # 处理上一个条件不成立时的备用逻辑。
                    raw = response.json() # 设置 raw，保存后续处理需要使用的值。
                    data = raw if isinstance(raw, dict) else {} # 设置 data，保存后续处理需要使用的值。
                return data  # 返回当前函数的处理结果或页面要渲染的结构。
            except (  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                requests.exceptions.ConnectTimeout, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                requests.exceptions.ReadTimeout, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                requests.exceptions.ConnectionError, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ) as exc: # 执行当前语句，完成该位置对应的数据处理或流程控制。
                last_error = exc # 设置 last_error，保存后续处理需要使用的值。
                if attempt < LONGCAT_MAX_RETRIES:  # 判断 attempt < LONGCAT_MAX_RETRIES，决定是否进入这个处理分支。
                    delay = _retry_delay_seconds(attempt, LONGCAT_RETRY_BASE_SECONDS) # 设置 delay，保存后续处理需要使用的值。
                    logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                        "longcat transient failure url=%s attempt=%s/%s delay=%.1fs error=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        endpoint, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        LONGCAT_MAX_RETRIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        delay, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        exc, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    )
                    time.sleep(delay) # 调用这行代码对应的处理能力，推进当前业务流程。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            except requests.exceptions.HTTPError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                last_error = exc # 设置 last_error，保存后续处理需要使用的值。
                status_code = exc.response.status_code if exc.response is not None else None # 设置 status_code，保存后续处理需要使用的值。
                if status_code == 429 and attempt < LONGCAT_MAX_RETRIES:  # 判断 status_code == 429 and attempt < LONGCAT_MAX_RETRIES，决定是否进入这个处理分支。
                    delay = _retry_delay_seconds( # 设置 delay，保存后续处理需要使用的值。
                        attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        LONGCAT_RETRY_BASE_SECONDS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        retry_after=exc.response.headers.get("Retry-After") if exc.response is not None else None, # 设置 retry_after，保存后续处理需要使用的值。
                    )
                    logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                        "longcat rate limited url=%s attempt=%s/%s delay=%.1fs", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        endpoint, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        LONGCAT_MAX_RETRIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        delay, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    )
                    time.sleep(delay) # 调用这行代码对应的处理能力，推进当前业务流程。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                if status_code in {404, 405}:  # 判断 status_code in {404, 405}，决定是否进入这个处理分支。
                    logger.warning("longcat endpoint unsupported url=%s status=%s", endpoint, status_code)  # 记录运行日志，用于观察流程状态和排查问题。
                    break # 执行当前语句，完成该位置对应的数据处理或流程控制。
            except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                last_error = exc # 设置 last_error，保存后续处理需要使用的值。
                logger.warning("longcat call failed url=%s error=%s", endpoint, exc)  # 记录运行日志，用于观察流程状态和排查问题。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
            finally:  # 无论成功还是失败都执行这里的收尾逻辑。
                if response is not None:  # 判断 response is not None，决定是否进入这个处理分支。
                    response.close() # 调用这行代码对应的处理能力，推进当前业务流程。

    if last_error is not None:  # 判断 last_error is not None，决定是否进入这个处理分支。
        raise last_error  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    raise RuntimeError("longcat endpoint unavailable")  # 主动抛出异常，中止当前流程并把错误交给上层处理。


def _extract_longcat_content(payload: dict[str, Any]) -> str:  # 定义 _extract_longcat_content 函数，把这段可复用处理逻辑集中封装。
    if not isinstance(payload, dict):  # 判断 not isinstance(payload, dict)，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    choices = payload.get("choices") # 设置 choices，保存后续处理需要使用的值。
    if not isinstance(choices, list) or not choices:  # 判断 not isinstance(choices, list) or not choices，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    message = choices[0].get("message", {}) if isinstance(choices[0], dict) else {} # 设置 message，保存后续处理需要使用的值。
    if not isinstance(message, dict):  # 判断 not isinstance(message, dict)，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    content = message.get("content", "") # 设置 content，保存后续处理需要使用的值。
    if isinstance(content, str):  # 判断 isinstance(content, str)，决定是否进入这个处理分支。
        return _repair_utf8_mojibake(content.strip())  # 返回当前函数的处理结果或页面要渲染的结构。
    if isinstance(content, list):  # 判断 isinstance(content, list)，决定是否进入这个处理分支。
        chunks: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for item in content:  # 遍历数据集合，逐项执行同一套处理逻辑。
            if isinstance(item, dict):  # 判断 isinstance(item, dict)，决定是否进入这个处理分支。
                text = str(item.get("text") or item.get("content") or "").strip() # 设置 text，保存后续处理需要使用的值。
                if text:  # 判断 text，决定是否进入这个处理分支。
                    chunks.append(text) # 调用这行代码对应的处理能力，推进当前业务流程。
            elif isinstance(item, str):  # 判断 isinstance(item, str)，决定是否进入这个处理分支。
                text = item.strip() # 设置 text，保存后续处理需要使用的值。
                if text:  # 判断 text，决定是否进入这个处理分支。
                    chunks.append(text) # 调用这行代码对应的处理能力，推进当前业务流程。
        if chunks:  # 判断 chunks，决定是否进入这个处理分支。
            return _repair_utf8_mojibake("\n".join(chunks).strip())  # 返回当前函数的处理结果或页面要渲染的结构。
    reasoning = str(message.get("reasoning_content") or message.get("reasoning") or "").strip() # 设置 reasoning，保存后续处理需要使用的值。
    return _repair_utf8_mojibake(reasoning)  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_json_payload(text: str) -> dict[str, Any]:  # 定义 _extract_json_payload 函数，把这段可复用处理逻辑集中封装。
    raw = str(text or "").strip() # 设置 raw，保存后续处理需要使用的值。
    if not raw:  # 判断 not raw，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        parsed = json.loads(raw) # 设置 parsed，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        parsed = None # 设置 parsed，保存后续处理需要使用的值。
    if isinstance(parsed, dict):  # 判断 isinstance(parsed, dict)，决定是否进入这个处理分支。
        return parsed  # 返回当前函数的处理结果或页面要渲染的结构。
    match = re.search(r"\{[\s\S]*\}", raw) # 设置 match，保存后续处理需要使用的值。
    if not match:  # 判断 not match，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        parsed = json.loads(match.group(0)) # 设置 parsed，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。
    return parsed if isinstance(parsed, dict) else {}  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_longcat_evidence_payload(evidence: list[dict[str, Any]]) -> list[dict[str, Any]]:  # 定义 _build_longcat_evidence_payload 函数，把这段可复用处理逻辑集中封装。
    built: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    total_chars = 0 # 设置 total_chars，保存后续处理需要使用的值。
    for idx, item in enumerate(evidence, start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        title = str(item.get("title") or "").strip() # 设置 title，保存后续处理需要使用的值。
        url = str(item.get("url") or "").strip() # 设置 url，保存后续处理需要使用的值。
        source = str(item.get("source") or "").strip() # 设置 source，保存后续处理需要使用的值。
        published_at = str(item.get("published_at") or "").strip() # 设置 published_at，保存后续处理需要使用的值。
        query = str(item.get("query") or "").strip() # 设置 query，保存后续处理需要使用的值。
        snippet = str(item.get("snippet") or "").strip() # 设置 snippet，保存后续处理需要使用的值。
        content = str(item.get("content") or "").strip() # 设置 content，保存后续处理需要使用的值。
        raw_content = str(item.get("raw_content") or "").strip() # 设置 raw_content，保存后续处理需要使用的值。
        primary_text = raw_content or content or snippet # 设置 primary_text，保存后续处理需要使用的值。
        if not primary_text:  # 判断 not primary_text，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        remaining = LONGCAT_REPORT_TOTAL_EVIDENCE_MAX_CHARS - total_chars # 设置 remaining，保存后续处理需要使用的值。
        if remaining <= 0:  # 判断 remaining <= 0，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
        limited_text = primary_text[: min(LONGCAT_REPORT_PER_SOURCE_MAX_CHARS, remaining)] # 设置 limited_text，保存后续处理需要使用的值。
        total_chars += len(limited_text) # 调用这行代码对应的处理能力，推进当前业务流程。
        built.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "id": idx, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "title": title, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source": source, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "published_at": published_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "url": url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "query": query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "snippet": snippet, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "full_text": limited_text, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )
    return built  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_tavily_row(raw: Any, *, query: str) -> dict[str, Any] | None:  # 定义 _normalize_tavily_row 函数，把这段可复用处理逻辑集中封装。
    if not isinstance(raw, dict):  # 判断 not isinstance(raw, dict)，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    url = str(raw.get("url") or "").strip() # 设置 url，保存后续处理需要使用的值。
    title = str(raw.get("title") or "").strip() # 设置 title，保存后续处理需要使用的值。
    if not url and not title:  # 判断 not url and not title，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "query": query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "title": title, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "url": url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "source": str(raw.get("source") or raw.get("site_name") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
        "published_at": str(raw.get("published_date") or raw.get("published_at") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
        "snippet": str(raw.get("content") or raw.get("snippet") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
        "content": str(raw.get("content") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
        "raw_content": str(raw.get("raw_content") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
        "score": _safe_float(raw.get("score"), 0.0), # 调用这行代码对应的处理能力，推进当前业务流程。
    }


def _tavily_request_variants(query: str, *, bucket: str, report_date: str | None) -> list[dict[str, Any]]:  # 定义 _tavily_request_variants 函数，把这段可复用处理逻辑集中封装。
    normalized_bucket = str(bucket or "").strip().lower() # 设置 normalized_bucket，保存后续处理需要使用的值。
    finance_like = normalized_bucket in {"macro", "sector", "stock", "industry", "finance"} # 设置 finance_like，保存后续处理需要使用的值。
    include_domains = list(TAVILY_FINANCE_INCLUDE_DOMAINS if finance_like else TAVILY_NEWS_INCLUDE_DOMAINS) # 设置 include_domains，保存后续处理需要使用的值。
    topic = "finance" if finance_like else "news" # 设置 topic，保存后续处理需要使用的值。

    base_payload = { # 设置 base_payload，保存后续处理需要使用的值。
        "query": query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "topic": topic, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "search_depth": "basic", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "max_results": 4, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "include_answer": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "include_raw_content": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "include_images": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "include_image_descriptions": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "include_domains": include_domains, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    if report_date:  # 判断 report_date，决定是否进入这个处理分支。
        base_payload["time_range"] = "month" # 执行当前语句，完成该位置对应的数据处理或流程控制。

    fallback_payload = dict(base_payload) # 设置 fallback_payload，保存后续处理需要使用的值。
    fallback_payload["search_depth"] = "advanced" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fallback_payload["max_results"] = 3 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return [base_payload, fallback_payload]  # 返回当前函数的处理结果或页面要渲染的结构。


def _search_tavily_news(  # 定义 _search_tavily_news 函数，把这段可复用处理逻辑集中封装。
    query: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    bucket: str = "stock", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    report_date: str | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[dict[str, Any]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not HAS_TAVILY_API_KEY:  # 判断 not HAS_TAVILY_API_KEY，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。

    endpoint = f"{TAVILY_BASE_URL}/search" # 设置 endpoint，保存后续处理需要使用的值。
    key_candidates = _ordered_tavily_api_keys() # 设置 key_candidates，保存后续处理需要使用的值。
    data: dict[str, Any] | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    last_error: Exception | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for request_payload in _tavily_request_variants(query, bucket=bucket, report_date=report_date):  # 遍历数据集合，逐项执行同一套处理逻辑。
        for key_index, api_key in key_candidates:  # 遍历数据集合，逐项执行同一套处理逻辑。
            headers = { # 设置 headers，保存后续处理需要使用的值。
                "Authorization": f"Bearer {api_key}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "Content-Type": "application/json", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
            for attempt in range(1, TAVILY_MAX_RETRIES + 1):  # 遍历数据集合，逐项执行同一套处理逻辑。
                response: requests.Response | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
                try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                    response = requests.post( # 设置 response，保存后续处理需要使用的值。
                        endpoint, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        headers=headers, # 设置 headers，保存后续处理需要使用的值。
                        json=request_payload, # 设置 json，保存后续处理需要使用的值。
                        timeout=(TAVILY_CONNECT_TIMEOUT_SECONDS, TAVILY_READ_TIMEOUT_SECONDS), # 设置 timeout，保存后续处理需要使用的值。
                    )
                    detail = _tavily_error_text(response) # 设置 detail，保存后续处理需要使用的值。
                    if (  # 判断 (，决定是否进入这个处理分支。
                        response.status_code == 429 # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        and len(key_candidates) == 1 # 调用这行代码对应的处理能力，推进当前业务流程。
                        and attempt < TAVILY_MAX_RETRIES # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        delay = _retry_delay_seconds( # 设置 delay，保存后续处理需要使用的值。
                            attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            TAVILY_RETRY_BASE_SECONDS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            retry_after=response.headers.get("Retry-After"), # 设置 retry_after，保存后续处理需要使用的值。
                        )
                        logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                            "tavily rate limited query=%s key=%s/%s attempt=%s/%s delay=%.1fs", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            key_index + 1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            len(key_candidates), # 调用这行代码对应的处理能力，推进当前业务流程。
                            attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            TAVILY_MAX_RETRIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            delay, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        )
                        time.sleep(delay) # 调用这行代码对应的处理能力，推进当前业务流程。
                        continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    if _should_rotate_tavily_key(response.status_code, detail):  # 判断 _should_rotate_tavily_key(response.status_code, detail)，决定是否进入这个处理分支。
                        last_error = RuntimeError( # 设置 last_error，保存后续处理需要使用的值。
                            f"tavily key {key_index + 1}/{len(key_candidates)} rejected status={response.status_code}" # 调用这行代码对应的处理能力，推进当前业务流程。
                        )
                        logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                            "tavily switching api key query=%s key=%s/%s status=%s detail=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            key_index + 1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            len(key_candidates), # 调用这行代码对应的处理能力，推进当前业务流程。
                            response.status_code, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            detail or "<empty>", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        )
                        break # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    response.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。
                    raw = response.json() # 设置 raw，保存后续处理需要使用的值。
                    data = raw if isinstance(raw, dict) else {} # 设置 data，保存后续处理需要使用的值。
                    break # 执行当前语句，完成该位置对应的数据处理或流程控制。
                except (  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                    requests.exceptions.ConnectTimeout, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    requests.exceptions.ReadTimeout, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    requests.exceptions.ConnectionError, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                ) as exc: # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    last_error = exc # 设置 last_error，保存后续处理需要使用的值。
                    if attempt < TAVILY_MAX_RETRIES:  # 判断 attempt < TAVILY_MAX_RETRIES，决定是否进入这个处理分支。
                        delay = _retry_delay_seconds(attempt, TAVILY_RETRY_BASE_SECONDS) # 设置 delay，保存后续处理需要使用的值。
                        logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                            "tavily transient failure query=%s key=%s/%s attempt=%s/%s delay=%.1fs error=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            key_index + 1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            len(key_candidates), # 调用这行代码对应的处理能力，推进当前业务流程。
                            attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            TAVILY_MAX_RETRIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            delay, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            exc, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        )
                        time.sleep(delay) # 调用这行代码对应的处理能力，推进当前业务流程。
                        continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                        "tavily exhausted retries query=%s key=%s/%s error=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        key_index + 1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        len(key_candidates), # 调用这行代码对应的处理能力，推进当前业务流程。
                        exc, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    )
                except requests.exceptions.HTTPError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                    last_error = exc # 设置 last_error，保存后续处理需要使用的值。
                    status_code = exc.response.status_code if exc.response is not None else None # 设置 status_code，保存后续处理需要使用的值。
                    detail = _tavily_error_text(exc.response) # 设置 detail，保存后续处理需要使用的值。
                    if _should_rotate_tavily_key(status_code, detail) and len(key_candidates) > 1:  # 判断 _should_rotate_tavily_key(status_code, detail) and len(key_candidates) > 1，决定是否进入这个处理分支。
                        logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                            "tavily switching api key query=%s key=%s/%s status=%s detail=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            key_index + 1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            len(key_candidates), # 调用这行代码对应的处理能力，推进当前业务流程。
                            status_code, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            detail or "<empty>", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        )
                        break # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    if status_code == 429 and attempt < TAVILY_MAX_RETRIES:  # 判断 status_code == 429 and attempt < TAVILY_MAX_RETRIES，决定是否进入这个处理分支。
                        delay = _retry_delay_seconds( # 设置 delay，保存后续处理需要使用的值。
                            attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            TAVILY_RETRY_BASE_SECONDS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            retry_after=exc.response.headers.get("Retry-After") if exc.response is not None else None, # 设置 retry_after，保存后续处理需要使用的值。
                        )
                        logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                            "tavily rate limited query=%s key=%s/%s attempt=%s/%s delay=%.1fs", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            query, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            key_index + 1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            len(key_candidates), # 调用这行代码对应的处理能力，推进当前业务流程。
                            attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            TAVILY_MAX_RETRIES, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            delay, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        )
                        time.sleep(delay) # 调用这行代码对应的处理能力，推进当前业务流程。
                        continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    break # 执行当前语句，完成该位置对应的数据处理或流程控制。
                except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                    last_error = exc # 设置 last_error，保存后续处理需要使用的值。
                    break # 执行当前语句，完成该位置对应的数据处理或流程控制。
                finally:  # 无论成功还是失败都执行这里的收尾逻辑。
                    if response is not None:  # 判断 response is not None，决定是否进入这个处理分支。
                        response.close() # 调用这行代码对应的处理能力，推进当前业务流程。
            if data is not None:  # 判断 data is not None，决定是否进入这个处理分支。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if data is not None:  # 判断 data is not None，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。

    if data is None:  # 判断 data is None，决定是否进入这个处理分支。
        logger.warning("tavily search failed query=%s error=%s", query, last_error)  # 记录运行日志，用于观察流程状态和排查问题。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。

    rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for raw in data.get("results", []) if isinstance(data.get("results"), list) else []:  # 遍历数据集合，逐项执行同一套处理逻辑。
        parsed = _normalize_tavily_row(raw, query=query) # 设置 parsed，保存后续处理需要使用的值。
        if parsed is not None:  # 判断 parsed is not None，决定是否进入这个处理分支。
            rows.append(parsed) # 调用这行代码对应的处理能力，推进当前业务流程。

    strong_rows = [ # 设置 strong_rows，保存后续处理需要使用的值。
        row for row in rows if _safe_float(row.get("score"), 0.0) >= TAVILY_CLOSE_REPORT_SCORE_THRESHOLD # 调用这行代码对应的处理能力，推进当前业务流程。
    ]
    return strong_rows or rows  # 返回当前函数的处理结果或页面要渲染的结构。
