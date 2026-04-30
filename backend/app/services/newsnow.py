"""
文件说明：NewsNow 快讯缓存服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import time  # 导入依赖模块或业务对象，供后续代码使用。
import urllib.parse  # 导入依赖模块或业务对象，供后续代码使用。
import urllib.request  # 导入依赖模块或业务对象，供后续代码使用。
import zipfile  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime  # 导入依赖模块或业务对象，供后续代码使用。
from functools import lru_cache  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Any  # 导入依赖模块或业务对象，供后续代码使用。

import httpx  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, select  # 导入依赖模块或业务对象，供后续代码使用。

from app import config as app_config  # 导入依赖模块或业务对象，供后续代码使用。
from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import NewsNowCache  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("service.newsnow") # 设置 logger，保存后续处理需要使用的值。

PROJECT_ROOT = Path(__file__).resolve().parents[3] # 设置 PROJECT_ROOT，保存后续处理需要使用的值。
NEWSNOW_ZIP_PATH = PROJECT_ROOT / "newsnow" / "newsnow-mcp-server-main.zip" # 设置 NEWSNOW_ZIP_PATH，保存后续处理需要使用的值。
NEWSNOW_SOURCES_MEMBER = "newsnow-mcp-server-main/src/sources.json" # 设置 NEWSNOW_SOURCES_MEMBER，保存后续处理需要使用的值。

DEFAULT_USER_AGENT = ( # 设置 DEFAULT_USER_AGENT，保存后续处理需要使用的值。
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) " # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36" # 执行当前语句，完成该位置对应的数据处理或流程控制。
)

DEFAULT_CARD_SOURCE_IDS: tuple[str, ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "cls-telegraph", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "xueqiu-hotstock", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "wallstreetcn-quick", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
CACHE_MAX_ITEMS_PER_SOURCE = 20 # 设置 CACHE_MAX_ITEMS_PER_SOURCE，保存后续处理需要使用的值。
CACHE_REFRESH_INTERVAL_SECONDS = 90 # 设置 CACHE_REFRESH_INTERVAL_SECONDS，保存后续处理需要使用的值。


def _normalize_timestamp_like(value: Any) -> int | str | None:  # 定义 _normalize_timestamp_like 函数，把这段可复用处理逻辑集中封装。
    if value is None:  # 判断 value is None，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    if isinstance(value, (int, float)):  # 判断 isinstance(value, (int, float))，决定是否进入这个处理分支。
        num = int(value) # 设置 num，保存后续处理需要使用的值。
        # Convert common seconds timestamp to milliseconds.
        if 1_000_000_000 <= num < 100_000_000_000:  # 判断 1_000_000_000 <= num < 100_000_000_000，决定是否进入这个处理分支。
            return num * 1000  # 返回当前函数的处理结果或页面要渲染的结构。
        return num  # 返回当前函数的处理结果或页面要渲染的结构。

    text = str(value).strip() # 设置 text，保存后续处理需要使用的值。
    if not text:  # 判断 not text，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    if text.isdigit():  # 判断 text.isdigit()，决定是否进入这个处理分支。
        num = int(text) # 设置 num，保存后续处理需要使用的值。
        if 1_000_000_000 <= num < 100_000_000_000:  # 判断 1_000_000_000 <= num < 100_000_000_000，决定是否进入这个处理分支。
            return num * 1000  # 返回当前函数的处理结果或页面要渲染的结构。
        return num  # 返回当前函数的处理结果或页面要渲染的结构。
    return text  # 返回当前函数的处理结果或页面要渲染的结构。


def _to_storage_text(value: Any) -> str:  # 定义 _to_storage_text 函数，把这段可复用处理逻辑集中封装。
    if value is None:  # 判断 value is None，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    if isinstance(value, (int, float)):  # 判断 isinstance(value, (int, float))，决定是否进入这个处理分支。
        return str(int(value)) if isinstance(value, int) or float(value).is_integer() else str(value)  # 返回当前函数的处理结果或页面要渲染的结构。
    text = str(value).strip() # 设置 text，保存后续处理需要使用的值。
    return text  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_sort_ms(value: Any) -> int:  # 定义 _parse_sort_ms 函数，把这段可复用处理逻辑集中封装。
    normalized = _normalize_timestamp_like(value) # 设置 normalized，保存后续处理需要使用的值。
    if isinstance(normalized, int):  # 判断 isinstance(normalized, int)，决定是否进入这个处理分支。
        return normalized  # 返回当前函数的处理结果或页面要渲染的结构。
    if isinstance(normalized, str) and normalized:  # 判断 isinstance(normalized, str) and normalized，决定是否进入这个处理分支。
        parsed = _normalize_timestamp_like(normalized) # 设置 parsed，保存后续处理需要使用的值。
        if isinstance(parsed, int):  # 判断 isinstance(parsed, int)，决定是否进入这个处理分支。
            return parsed  # 返回当前函数的处理结果或页面要渲染的结构。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            text = normalized.replace("/", "-").strip() # 设置 text，保存后续处理需要使用的值。
            if "T" in text:  # 判断 "T" in text，决定是否进入这个处理分支。
                dt = datetime.fromisoformat(text.replace("Z", "+00:00")) # 设置 dt，保存后续处理需要使用的值。
            else:  # 处理上一个条件不成立时的备用逻辑。
                dt = datetime.fromisoformat(text) # 设置 dt，保存后续处理需要使用的值。
            return int(dt.timestamp() * 1000)  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            return 0  # 返回当前函数的处理结果或页面要渲染的结构。
    return 0  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_pub_date(item: dict[str, Any]) -> int | str | None:  # 定义 _extract_pub_date 函数，把这段可复用处理逻辑集中封装。
    direct_keys = ( # 设置 direct_keys，保存后续处理需要使用的值。
        "pubDate", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "date", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "time", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "timestamp", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "createdAt", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "createTime", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    for key in direct_keys:  # 遍历数据集合，逐项执行同一套处理逻辑。
        value = _normalize_timestamp_like(item.get(key)) # 设置 value，保存后续处理需要使用的值。
        if value is not None:  # 判断 value is not None，决定是否进入这个处理分支。
            return value  # 返回当前函数的处理结果或页面要渲染的结构。

    extra = item.get("extra") # 设置 extra，保存后续处理需要使用的值。
    if isinstance(extra, dict):  # 判断 isinstance(extra, dict)，决定是否进入这个处理分支。
        for key in direct_keys:  # 遍历数据集合，逐项执行同一套处理逻辑。
            value = _normalize_timestamp_like(extra.get(key)) # 设置 value，保存后续处理需要使用的值。
            if value is not None:  # 判断 value is not None，决定是否进入这个处理分支。
                return value  # 返回当前函数的处理结果或页面要渲染的结构。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_extra_info(item: dict[str, Any]) -> str | None:  # 定义 _extract_extra_info 函数，把这段可复用处理逻辑集中封装。
    extra = item.get("extra") # 设置 extra，保存后续处理需要使用的值。
    if not isinstance(extra, dict):  # 判断 not isinstance(extra, dict)，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    info = extra.get("info") # 设置 info，保存后续处理需要使用的值。
    if info is None:  # 判断 info is None，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    if isinstance(info, (str, int, float)):  # 判断 isinstance(info, (str, int, float))，决定是否进入这个处理分支。
        text = str(info).strip() # 设置 text，保存后续处理需要使用的值。
        return text or None  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return json.dumps(info, ensure_ascii=False)  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return str(info)  # 返回当前函数的处理结果或页面要渲染的结构。


def _to_interval(value: Any) -> int | None:  # 定义 _to_interval 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return int(value)  # 返回当前函数的处理结果或页面要渲染的结构。
    except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。


@lru_cache(maxsize=1) # 给下面的函数或类添加框架约定的额外能力。
def _load_sources_from_zip() -> dict[str, dict[str, Any]]:  # 定义 _load_sources_from_zip 函数，把这段可复用处理逻辑集中封装。
    if not NEWSNOW_ZIP_PATH.exists():  # 判断 not NEWSNOW_ZIP_PATH.exists()，决定是否进入这个处理分支。
        raise FileNotFoundError(  # 主动抛出异常，中止当前流程并把错误交给上层处理。
            f"NewsNow zip not found: {NEWSNOW_ZIP_PATH}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )

    with zipfile.ZipFile(NEWSNOW_ZIP_PATH, "r") as archive: # 打开上下文资源，并在代码块结束后自动清理。
        with archive.open(NEWSNOW_SOURCES_MEMBER, "r") as f: # 打开上下文资源，并在代码块结束后自动清理。
            payload = json.load(f) # 设置 payload，保存后续处理需要使用的值。

    if not isinstance(payload, dict):  # 判断 not isinstance(payload, dict)，决定是否进入这个处理分支。
        raise ValueError("Invalid sources.json structure in NewsNow zip.")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    return payload  # 返回当前函数的处理结果或页面要渲染的结构。


def list_sources(column: str | None = None) -> list[dict[str, Any]]:  # 定义 list_sources 函数，把这段可复用处理逻辑集中封装。
    raw = _load_sources_from_zip() # 设置 raw，保存后续处理需要使用的值。
    want_column = (column or "").strip().lower() # 设置 want_column，保存后续处理需要使用的值。

    rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for source_id, source in raw.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
        if not isinstance(source, dict):  # 判断 not isinstance(source, dict)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if source.get("redirect"):  # 判断 source.get("redirect")，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if app_config.NEWSNOW_SOURCE_WHITELIST and source_id not in app_config.NEWSNOW_SOURCE_WHITELIST:  # 判断 app_config.NEWSNOW_SOURCE_WHITELIST and source_id not in app_config.NEWSNOW_SOURCE_WHITELIST，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

        source_column = str(source.get("column") or "").strip().lower() # 设置 source_column，保存后续处理需要使用的值。
        if want_column and source_column != want_column:  # 判断 want_column and source_column != want_column，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

        rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "id": source_id, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "name": str(source.get("name") or source_id), # 调用这行代码对应的处理能力，推进当前业务流程。
                "title": source.get("title"), # 调用这行代码对应的处理能力，推进当前业务流程。
                "column": source_column, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "type": source.get("type"), # 调用这行代码对应的处理能力，推进当前业务流程。
                "home": source.get("home"), # 调用这行代码对应的处理能力，推进当前业务流程。
                "color": source.get("color"), # 调用这行代码对应的处理能力，推进当前业务流程。
                "interval": _to_interval(source.get("interval")), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )

    rows.sort(key=lambda item: (item["name"], item.get("title") or "", item["id"])) # 调用这行代码对应的处理能力，推进当前业务流程。
    if app_config.NEWSNOW_HOME_SOURCE_ID:  # 判断 app_config.NEWSNOW_HOME_SOURCE_ID，决定是否进入这个处理分支。
        for index, item in enumerate(rows):  # 遍历数据集合，逐项执行同一套处理逻辑。
            if item["id"] == app_config.NEWSNOW_HOME_SOURCE_ID:  # 判断 item["id"] == app_config.NEWSNOW_HOME_SOURCE_ID，决定是否进入这个处理分支。
                rows.insert(0, rows.pop(index)) # 调用这行代码对应的处理能力，推进当前业务流程。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return rows  # 返回当前函数的处理结果或页面要渲染的结构。


def _find_source(source_id: str) -> dict[str, Any] | None:  # 定义 _find_source 函数，把这段可复用处理逻辑集中封装。
    for source in list_sources():  # 遍历数据集合，逐项执行同一套处理逻辑。
        if source["id"] == source_id:  # 判断 source["id"] == source_id，决定是否进入这个处理分支。
            return source  # 返回当前函数的处理结果或页面要渲染的结构。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


def pick_home_source(column: str = "finance") -> dict[str, Any] | None:  # 定义 pick_home_source 函数，把这段可复用处理逻辑集中封装。
    sources = list_sources(column=column) # 设置 sources，保存后续处理需要使用的值。
    if not sources:  # 判断 not sources，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    if app_config.NEWSNOW_HOME_SOURCE_ID:  # 判断 app_config.NEWSNOW_HOME_SOURCE_ID，决定是否进入这个处理分支。
        target = next( # 设置 target，保存后续处理需要使用的值。
            (item for item in sources if item["id"] == app_config.NEWSNOW_HOME_SOURCE_ID), # 执行当前语句，完成该位置对应的数据处理或流程控制。
            None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        if target is not None:  # 判断 target is not None，决定是否进入这个处理分支。
            return target  # 返回当前函数的处理结果或页面要渲染的结构。

    for preferred_id in DEFAULT_CARD_SOURCE_IDS:  # 遍历数据集合，逐项执行同一套处理逻辑。
        target = next((item for item in sources if item["id"] == preferred_id), None) # 调用这行代码对应的处理能力，推进当前业务流程。
        if target is not None:  # 判断 target is not None，决定是否进入这个处理分支。
            return target  # 返回当前函数的处理结果或页面要渲染的结构。

    return sources[0]  # 返回当前函数的处理结果或页面要渲染的结构。


def _pick_default_cache_source_ids(column: str = "finance", limit: int = 3) -> list[str]:  # 定义 _pick_default_cache_source_ids 函数，把这段可复用处理逻辑集中封装。
    rows = list_sources(column=column) # 设置 rows，保存后续处理需要使用的值。
    if not rows:  # 判断 not rows，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    available = {item["id"] for item in rows} # 设置 available，保存后续处理需要使用的值。

    ids: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if app_config.NEWSNOW_HOME_SOURCE_ID and app_config.NEWSNOW_HOME_SOURCE_ID in available:  # 判断 app_config.NEWSNOW_HOME_SOURCE_ID and app_config.NEWSNOW_HOME_SOURCE_ID in available，决定是否进入这个处理分支。
        ids.append(app_config.NEWSNOW_HOME_SOURCE_ID) # 调用这行代码对应的处理能力，推进当前业务流程。

    for sid in DEFAULT_CARD_SOURCE_IDS:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if sid in available and sid not in ids:  # 判断 sid in available and sid not in ids，决定是否进入这个处理分支。
            ids.append(sid) # 调用这行代码对应的处理能力，推进当前业务流程。
    if len(ids) >= limit:  # 判断 len(ids) >= limit，决定是否进入这个处理分支。
        return ids[:limit]  # 返回当前函数的处理结果或页面要渲染的结构。

    for item in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if item["id"] in ids:  # 判断 item["id"] in ids，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ids.append(item["id"]) # 调用这行代码对应的处理能力，推进当前业务流程。
        if len(ids) >= limit:  # 判断 len(ids) >= limit，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return ids  # 返回当前函数的处理结果或页面要渲染的结构。


async def _fetch_payload_httpx(source_id: str) -> dict[str, Any]:  # 定义 _fetch_payload_httpx 函数，把这段可复用处理逻辑集中封装。
    url = f"{app_config.NEWSNOW_BASE_URL.rstrip('/')}/api/s" # 设置 url，保存后续处理需要使用的值。
    async with httpx.AsyncClient(timeout=15.0, trust_env=False) as client: # 调用这行代码对应的处理能力，推进当前业务流程。
        response = await client.get( # 设置 response，保存后续处理需要使用的值。
            url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            params={"id": source_id}, # 设置 params，保存后续处理需要使用的值。
            headers={"User-Agent": DEFAULT_USER_AGENT}, # 设置 headers，保存后续处理需要使用的值。
        )
        response.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。
    payload = response.json() # 设置 payload，保存后续处理需要使用的值。
    if not isinstance(payload, dict):  # 判断 not isinstance(payload, dict)，决定是否进入这个处理分支。
        raise ValueError("Invalid NewsNow payload from httpx response.")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    return payload  # 返回当前函数的处理结果或页面要渲染的结构。


def _fetch_payload_urllib(source_id: str) -> dict[str, Any]:  # 定义 _fetch_payload_urllib 函数，把这段可复用处理逻辑集中封装。
    query = urllib.parse.urlencode({"id": source_id}) # 设置 query，保存后续处理需要使用的值。
    url = f"{app_config.NEWSNOW_BASE_URL.rstrip('/')}/api/s?{query}" # 设置 url，保存后续处理需要使用的值。
    req = urllib.request.Request(url, headers={"User-Agent": DEFAULT_USER_AGENT}) # 设置 req，保存后续处理需要使用的值。
    with urllib.request.urlopen(req, timeout=15) as response: # 打开上下文资源，并在代码块结束后自动清理。
        charset = response.headers.get_content_charset() or "utf-8" # 设置 charset，保存后续处理需要使用的值。
        body = response.read().decode(charset, errors="replace") # 设置 body，保存后续处理需要使用的值。
    payload = json.loads(body) # 设置 payload，保存后续处理需要使用的值。
    if not isinstance(payload, dict):  # 判断 not isinstance(payload, dict)，决定是否进入这个处理分支。
        raise ValueError("Invalid NewsNow payload from urllib response.")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    return payload  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_feed_items(  # 定义 _normalize_feed_items 函数，把这段可复用处理逻辑集中封装。
    source: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[dict[str, Any]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    items_raw = payload.get("items", []) if isinstance(payload, dict) else [] # 设置 items_raw，保存后续处理需要使用的值。

    items: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if isinstance(items_raw, list):  # 判断 isinstance(items_raw, list)，决定是否进入这个处理分支。
        for index, item in enumerate(items_raw[:limit], start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
            if not isinstance(item, dict):  # 判断 not isinstance(item, dict)，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            title = str(item.get("title") or "").strip() # 设置 title，保存后续处理需要使用的值。
            url_value = str(item.get("url") or item.get("mobileUrl") or "").strip() # 设置 url_value，保存后续处理需要使用的值。
            if not title or not url_value:  # 判断 not title or not url_value，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            item_id = item.get("id") # 设置 item_id，保存后续处理需要使用的值。
            items.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                {
                    "id": str(item_id) if item_id is not None else f"{source['id']}-{index}", # 调用这行代码对应的处理能力，推进当前业务流程。
                    "title": title, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "url": url_value, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "mobile_url": item.get("mobileUrl"), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "pub_date": _extract_pub_date(item), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "extra_info": _extract_extra_info(item), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "source_id": source["id"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "source_name": source["name"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "source_title": source.get("title"), # 调用这行代码对应的处理能力，推进当前业务流程。
                }
            )
    return items  # 返回当前函数的处理结果或页面要渲染的结构。


def _sort_cache_rows(rows: list[NewsNowCache]) -> list[NewsNowCache]:  # 定义 _sort_cache_rows 函数，把这段可复用处理逻辑集中封装。
    return sorted(  # 返回当前函数的处理结果或页面要渲染的结构。
        rows, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        key=lambda row: ( # 设置 key，保存后续处理需要使用的值。
            _parse_sort_ms(row.pub_date), # 调用这行代码对应的处理能力，推进当前业务流程。
            _parse_sort_ms(row.updated_time), # 调用这行代码对应的处理能力，推进当前业务流程。
            int(row.fetched_at or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
            int(row.id or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
        ),
        reverse=True, # 设置 reverse，保存后续处理需要使用的值。
    )


def _build_feed_from_cache(source: dict[str, Any], rows: list[NewsNowCache], count: int) -> dict[str, Any]:  # 定义 _build_feed_from_cache 函数，把这段可复用处理逻辑集中封装。
    sorted_rows = _sort_cache_rows(rows) # 设置 sorted_rows，保存后续处理需要使用的值。
    items: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    updated_time: int | str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for row in sorted_rows[:count]:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if updated_time is None and row.updated_time:  # 判断 updated_time is None and row.updated_time，决定是否进入这个处理分支。
            parsed = _normalize_timestamp_like(row.updated_time) # 设置 parsed，保存后续处理需要使用的值。
            updated_time = parsed if parsed is not None else row.updated_time # 设置 updated_time，保存后续处理需要使用的值。
        items.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "id": str(row.item_id), # 调用这行代码对应的处理能力，推进当前业务流程。
                "title": str(row.title), # 调用这行代码对应的处理能力，推进当前业务流程。
                "url": str(row.url), # 调用这行代码对应的处理能力，推进当前业务流程。
                "mobile_url": str(row.mobile_url or "") or None, # 调用这行代码对应的处理能力，推进当前业务流程。
                "pub_date": _normalize_timestamp_like(row.pub_date), # 调用这行代码对应的处理能力，推进当前业务流程。
                "extra_info": str(row.extra_info or "") or None, # 调用这行代码对应的处理能力，推进当前业务流程。
                "source_id": str(row.source_id), # 调用这行代码对应的处理能力，推进当前业务流程。
                "source_name": str(row.source_name or source["name"]), # 调用这行代码对应的处理能力，推进当前业务流程。
                "source_title": str(row.source_title or "") or source.get("title"), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )

    if updated_time is None and sorted_rows:  # 判断 updated_time is None and sorted_rows，决定是否进入这个处理分支。
        updated_time = int(sorted_rows[0].fetched_at or 0) or None # 设置 updated_time，保存后续处理需要使用的值。

    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "source": source, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "updated_time": updated_time, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "items": items, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def fetch_cached_feed(source_id: str, count: int = 20) -> dict[str, Any] | None:  # 定义 fetch_cached_feed 函数，把这段可复用处理逻辑集中封装。
    source = _find_source(source_id) # 设置 source，保存后续处理需要使用的值。
    if source is None:  # 判断 source is None，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    limit = max(1, min(int(count), 50)) # 设置 limit，保存后续处理需要使用的值。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(NewsNowCache).where(NewsNowCache.source_id == source_id)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    if not rows:  # 判断 not rows，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    return _build_feed_from_cache(source, rows, count=limit)  # 返回当前函数的处理结果或页面要渲染的结构。


def _write_feed_cache(  # 定义 _write_feed_cache 函数，把这段可复用处理逻辑集中封装。
    source: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    updated_time: int | str | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    items: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max_items: int = CACHE_MAX_ITEMS_PER_SOURCE, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_id = source["id"] # 设置 source_id，保存后续处理需要使用的值。
    now_ms = int(time.time() * 1000) # 设置 now_ms，保存后续处理需要使用的值。
    updated_text = _to_storage_text(updated_time) # 设置 updated_text，保存后续处理需要使用的值。

    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(NewsNowCache).where(NewsNowCache.source_id == source_id)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
        row_map = {str(row.item_id): row for row in rows} # 设置 row_map，保存后续处理需要使用的值。

        for item in items:  # 遍历数据集合，逐项执行同一套处理逻辑。
            item_id = str(item.get("id") or "").strip() # 设置 item_id，保存后续处理需要使用的值。
            if not item_id:  # 判断 not item_id，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            row = row_map.get(item_id) # 设置 row，保存后续处理需要使用的值。
            if row is None:  # 判断 row is None，决定是否进入这个处理分支。
                row = NewsNowCache( # 设置 row，保存后续处理需要使用的值。
                    source_id=source_id, # 设置 source_id，保存后续处理需要使用的值。
                    item_id=item_id, # 设置 item_id，保存后续处理需要使用的值。
                )

            row.title = str(item.get("title") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
            row.url = str(item.get("url") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
            row.mobile_url = str(item.get("mobile_url") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
            row.pub_date = _to_storage_text(item.get("pub_date")) # 调用这行代码对应的处理能力，推进当前业务流程。
            row.extra_info = str(item.get("extra_info") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
            row.source_name = str(item.get("source_name") or source.get("name") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
            row.source_title = str(item.get("source_title") or source.get("title") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
            row.updated_time = updated_text # 执行当前语句，完成该位置对应的数据处理或流程控制。
            row.fetched_at = now_ms # 执行当前语句，完成该位置对应的数据处理或流程控制。
            session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。

        session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

        current_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(NewsNowCache).where(NewsNowCache.source_id == source_id)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
        sorted_rows = _sort_cache_rows(current_rows) # 设置 sorted_rows，保存后续处理需要使用的值。
        for stale in sorted_rows[max_items:]:  # 遍历数据集合，逐项执行同一套处理逻辑。
            session.delete(stale) # 调用这行代码对应的处理能力，推进当前业务流程。
        session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。


async def _fetch_live_feed(source: dict[str, Any], count: int = 20) -> dict[str, Any]:  # 定义 _fetch_live_feed 函数，把这段可复用处理逻辑集中封装。
    limit = max(1, min(int(count), 50)) # 设置 limit，保存后续处理需要使用的值。
    source_id = source["id"] # 设置 source_id，保存后续处理需要使用的值。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = await _fetch_payload_httpx(source_id) # 设置 payload，保存后续处理需要使用的值。
    except httpx.HTTPError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("NewsNow httpx request failed, fallback to urllib: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。
        payload = await asyncio.to_thread(_fetch_payload_urllib, source_id) # 设置 payload，保存后续处理需要使用的值。

    items = _normalize_feed_items(source, payload, limit=limit) # 设置 items，保存后续处理需要使用的值。
    updated_time = payload.get("updatedTime") if isinstance(payload, dict) else None # 设置 updated_time，保存后续处理需要使用的值。

    await asyncio.to_thread(  # 等待异步任务完成，再继续执行后面的逻辑。
        _write_feed_cache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        source, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        updated_time, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        items, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        CACHE_MAX_ITEMS_PER_SOURCE, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "source": source, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "updated_time": updated_time, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "items": items, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


async def fetch_feed(  # 定义 fetch_feed 函数，把这段可复用处理逻辑集中封装。
    source_id: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    count: int = 20, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    prefer_cache: bool = False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source = _find_source(source_id) # 设置 source，保存后续处理需要使用的值。
    if source is None:  # 判断 source is None，决定是否进入这个处理分支。
        raise LookupError(f"Unknown sourceId: {source_id}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    limit = max(1, min(int(count), 50)) # 设置 limit，保存后续处理需要使用的值。
    cached = fetch_cached_feed(source_id=source_id, count=limit) # 设置 cached，保存后续处理需要使用的值。

    if prefer_cache and cached and cached.get("items"):  # 判断 prefer_cache and cached and cached.get("items")，决定是否进入这个处理分支。
        return cached  # 返回当前函数的处理结果或页面要渲染的结构。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return await _fetch_live_feed(source=source, count=limit)  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        if cached and cached.get("items"):  # 判断 cached and cached.get("items")，决定是否进入这个处理分支。
            logger.warning("NewsNow live fetch failed, return cache source=%s", source_id)  # 记录运行日志，用于观察流程状态和排查问题。
            return cached  # 返回当前函数的处理结果或页面要渲染的结构。
        raise # 执行当前语句，完成该位置对应的数据处理或流程控制。


async def fetch_home_feed(count: int = 20, column: str = "finance") -> dict[str, Any]:  # 定义 fetch_home_feed 函数，把这段可复用处理逻辑集中封装。
    source = pick_home_source(column=column) # 设置 source，保存后续处理需要使用的值。
    if source is None:  # 判断 source is None，决定是否进入这个处理分支。
        raise LookupError(f"No available source for column: {column}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    return await fetch_feed(source_id=source["id"], count=count, prefer_cache=True)  # 返回当前函数的处理结果或页面要渲染的结构。


async def sync_default_sources_cache(  # 定义 sync_default_sources_cache 函数，把这段可复用处理逻辑集中封装。
    column: str = "finance", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    count: int = CACHE_MAX_ITEMS_PER_SOURCE, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    card_limit: int = 3, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_ids = _pick_default_cache_source_ids(column=column, limit=card_limit) # 设置 source_ids，保存后续处理需要使用的值。
    if not source_ids:  # 判断 not source_ids，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    results: dict[str, str] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。

    async def _sync_one(source_id: str) -> None:  # 定义 _sync_one 函数，把这段可复用处理逻辑集中封装。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            await fetch_feed(source_id=source_id, count=count, prefer_cache=False)  # 等待异步任务完成，再继续执行后面的逻辑。
            results[source_id] = "ok" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("sync default newsnow cache failed source=%s error=%s", source_id, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            results[source_id] = "failed" # 执行当前语句，完成该位置对应的数据处理或流程控制。

    await asyncio.gather(*(_sync_one(source_id) for source_id in source_ids))  # 等待异步任务完成，再继续执行后面的逻辑。
    return results  # 返回当前函数的处理结果或页面要渲染的结构。


async def newsnow_cache_loop() -> None:  # 定义 newsnow_cache_loop 函数，把这段可复用处理逻辑集中封装。
    """Keep default NewsNow sources warm in DB for fast first paint."""
    while True:  # 在条件成立期间持续执行循环处理。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            await sync_default_sources_cache(  # 等待异步任务完成，再继续执行后面的逻辑。
                column="finance", # 设置 column，保存后续处理需要使用的值。
                count=CACHE_MAX_ITEMS_PER_SOURCE, # 设置 count，保存后续处理需要使用的值。
                card_limit=3, # 设置 card_limit，保存后续处理需要使用的值。
            )
        except asyncio.CancelledError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            raise # 执行当前语句，完成该位置对应的数据处理或流程控制。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("newsnow cache loop iteration failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。

        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            await asyncio.sleep(CACHE_REFRESH_INTERVAL_SECONDS)  # 等待异步任务完成，再继续执行后面的逻辑。
        except asyncio.CancelledError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            raise # 执行当前语句，完成该位置对应的数据处理或流程控制。
