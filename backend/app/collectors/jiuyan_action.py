"""
文件说明：韭研公社题材行动图谱采集器。
作用：负责从外部数据源抓取或解析原始数据，供同步流程写入数据库。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import hashlib  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import os  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。
import time  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Any  # 导入依赖模块或业务对象，供后续代码使用。

from playwright.async_api import async_playwright  # 导入依赖模块或业务对象，供后续代码使用。
from sqlalchemy import text  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, delete  # 导入依赖模块或业务对象，供后续代码使用。

from app import config as app_config  # 导入依赖模块或业务对象，供后续代码使用。
from app.collectors.base import BaseCollector  # 导入依赖模块或业务对象，供后续代码使用。
from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import (  # 导入依赖模块或业务对象，供后续代码使用。
    JiuyanActionBoard, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    JiuyanActionSnapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    JiuyanActionStock, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)

logger = logging.getLogger("collector.jiuyan_action") # 设置 logger，保存后续处理需要使用的值。

ACTION_URL_TEMPLATE = "https://www.jiuyangongshe.com/action/{date}" # 设置 ACTION_URL_TEMPLATE，保存后续处理需要使用的值。
ACTION_COUNT_PC_API_URL = "https://app.jiuyangongshe.com/jystock-app/api/v1/action/count-pc" # 设置 ACTION_COUNT_PC_API_URL，保存后续处理需要使用的值。
ACTION_DIAGRAM_API_URL = "https://app.jiuyangongshe.com/jystock-app/api/v1/action/diagram-url" # 设置 ACTION_DIAGRAM_API_URL，保存后续处理需要使用的值。
ACTION_FIELD_API_URL = "https://app.jiuyangongshe.com/jystock-app/api/v1/action/field" # 设置 ACTION_FIELD_API_URL，保存后续处理需要使用的值。
ACTION_API_SIGNING_SECRET = app_config.JIUYAN_ACTION_API_SIGNING_SECRET # 设置 ACTION_API_SIGNING_SECRET，保存后续处理需要使用的值。
JIUYAN_STORAGE_STATE_DEFAULT = Path("data") / "jiuyan_storage_state.json" # 设置 JIUYAN_STORAGE_STATE_DEFAULT，保存后续处理需要使用的值。
JIUYANG_STORAGE_STATE_LEGACY_DEFAULT = Path("data") / "jiuyang_storage_state.json" # 设置 JIUYANG_STORAGE_STATE_LEGACY_DEFAULT，保存后续处理需要使用的值。

_ARTICLE_ID_PATTERN = re.compile(r"/a/([^/?#]+)") # 设置 _ARTICLE_ID_PATTERN，保存后续处理需要使用的值。
_DEFAULT_BROWSER_PATHS = ( # 设置 _DEFAULT_BROWSER_PATHS，保存后续处理需要使用的值。
    r"C:\Program Files\Google\Chrome\Application\chrome.exe", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
_COOKIE_TARGET_URLS = ( # 设置 _COOKIE_TARGET_URLS，保存后续处理需要使用的值。
    "https://www.jiuyangongshe.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "https://app.jiuyangongshe.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
_FETCH_RETRY_ATTEMPTS = 3 # 设置 _FETCH_RETRY_ATTEMPTS，保存后续处理需要使用的值。


class JiuyanActionAuthError(RuntimeError):  # 定义 JiuyanActionAuthError 类，用来描述数据模型、配置或业务对象。
    """Raised when the upstream action APIs require a logged-in session."""


def _clean_text(value: Any) -> str:  # 定义 _clean_text 函数，把这段可复用处理逻辑集中封装。
    return str(value or "").replace("\r", "").strip()  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_int(value: Any, default: int = 0) -> int:  # 定义 _parse_int 函数，把这段可复用处理逻辑集中封装。
    text_value = _clean_text(value) # 设置 text_value，保存后续处理需要使用的值。
    if not text_value:  # 判断 not text_value，决定是否进入这个处理分支。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return int(float(text_value))  # 返回当前函数的处理结果或页面要渲染的结构。
    except ValueError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_board_reason(value: Any) -> str:  # 定义 _normalize_board_reason 函数，把这段可复用处理逻辑集中封装。
    text_value = _clean_text(value) # 设置 text_value，保存后续处理需要使用的值。
    if not text_value:  # 判断 not text_value，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    for separator in ("：", ":"):  # 遍历数据集合，逐项执行同一套处理逻辑。
        prefix, matched, suffix = text_value.partition(separator) # 调用这行代码对应的处理能力，推进当前业务流程。
        if matched and 0 < len(prefix.strip()) <= 6:  # 判断 matched and 0 < len(prefix.strip()) <= 6，决定是否进入这个处理分支。
            return suffix.strip()  # 返回当前函数的处理结果或页面要渲染的结构。
    return text_value  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_article_id(url: Any) -> str:  # 定义 _extract_article_id 函数，把这段可复用处理逻辑集中封装。
    text_value = _clean_text(url) # 设置 text_value，保存后续处理需要使用的值。
    if not text_value:  # 判断 not text_value，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    match = _ARTICLE_ID_PATTERN.search(text_value) # 设置 match，保存后续处理需要使用的值。
    return match.group(1) if match else ""  # 返回当前函数的处理结果或页面要渲染的结构。


def _resolve_browser_path() -> str:  # 定义 _resolve_browser_path 函数，把这段可复用处理逻辑集中封装。
    configured = _clean_text(os.getenv("JIUYAN_ACTION_BROWSER_PATH", "")) # 设置 configured，保存后续处理需要使用的值。
    candidates = ([configured] if configured else []) + list(_DEFAULT_BROWSER_PATHS) # 设置 candidates，保存后续处理需要使用的值。
    for candidate in candidates:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if candidate and Path(candidate).exists():  # 判断 candidate and Path(candidate).exists()，决定是否进入这个处理分支。
            return candidate  # 返回当前函数的处理结果或页面要渲染的结构。
    raise RuntimeError("No supported browser executable found for Jiuyan action collector")  # 主动抛出异常，中止当前流程并把错误交给上层处理。


def _resolve_storage_state_path() -> str | None:  # 定义 _resolve_storage_state_path 函数，把这段可复用处理逻辑集中封装。
    configured = _clean_text(app_config.JIUYAN_ACTION_STORAGE_STATE_PATH) # 设置 configured，保存后续处理需要使用的值。
    candidates: list[Path] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if configured:  # 判断 configured，决定是否进入这个处理分支。
        path = Path(configured) # 设置 path，保存后续处理需要使用的值。
        if not path.is_absolute():  # 判断 not path.is_absolute()，决定是否进入这个处理分支。
            path = (app_config.BASE_DIR / path).resolve() # 设置 path，保存后续处理需要使用的值。
        candidates.append(path) # 调用这行代码对应的处理能力，推进当前业务流程。
    else:  # 处理上一个条件不成立时的备用逻辑。
        candidates.extend( # 调用这行代码对应的处理能力，推进当前业务流程。
            [
                (app_config.BASE_DIR / JIUYAN_STORAGE_STATE_DEFAULT).resolve(), # 调用这行代码对应的处理能力，推进当前业务流程。
                (app_config.BASE_DIR / JIUYANG_STORAGE_STATE_LEGACY_DEFAULT).resolve(), # 调用这行代码对应的处理能力，推进当前业务流程。
            ]
        )

    for candidate in candidates:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if candidate.exists():  # 判断 candidate.exists()，决定是否进入这个处理分支。
            return str(candidate)  # 返回当前函数的处理结果或页面要渲染的结构。

    if configured and candidates:  # 判断 configured and candidates，决定是否进入这个处理分支。
        logger.warning("[jiuyan_action] storage state path missing path=%s", candidates[0])  # 记录运行日志，用于观察流程状态和排查问题。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_cookie_header(cookie_header: str) -> list[dict[str, Any]]:  # 定义 _parse_cookie_header 函数，把这段可复用处理逻辑集中封装。
    cookies: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    cookie_domain = _clean_text(app_config.JIUYAN_ACTION_COOKIE_DOMAIN) # 设置 cookie_domain，保存后续处理需要使用的值。
    for chunk in cookie_header.split(";"):  # 遍历数据集合，逐项执行同一套处理逻辑。
        pair = chunk.strip() # 设置 pair，保存后续处理需要使用的值。
        if not pair or "=" not in pair:  # 判断 not pair or "=" not in pair，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        name, value = pair.split("=", 1) # 调用这行代码对应的处理能力，推进当前业务流程。
        name = name.strip() # 设置 name，保存后续处理需要使用的值。
        value = value.strip() # 设置 value，保存后续处理需要使用的值。
        if not name:  # 判断 not name，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if cookie_domain:  # 判断 cookie_domain，决定是否进入这个处理分支。
            cookies.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                {
                    "name": name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "value": value, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "domain": cookie_domain, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "path": "/", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            )
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for url in _COOKIE_TARGET_URLS:  # 遍历数据集合，逐项执行同一套处理逻辑。
            cookies.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                {
                    "name": name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "value": value, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "url": url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            )
    return cookies  # 返回当前函数的处理结果或页面要渲染的结构。


def _has_auth_configured(*, storage_state_path: str | None = None) -> bool:  # 定义 _has_auth_configured 函数，把这段可复用处理逻辑集中封装。
    return bool(  # 返回当前函数的处理结果或页面要渲染的结构。
        storage_state_path or _resolve_storage_state_path() # 调用这行代码对应的处理能力，推进当前业务流程。
        or _clean_text(app_config.JIUYAN_ACTION_COOKIE_HEADER) # 调用这行代码对应的处理能力，推进当前业务流程。
        or _clean_text(app_config.JIUYAN_ACTION_SESSION_TOKEN) # 调用这行代码对应的处理能力，推进当前业务流程。
    )


def _signed_action_headers() -> dict[str, str]:  # 定义 _signed_action_headers 函数，把这段可复用处理逻辑集中封装。
    if not ACTION_API_SIGNING_SECRET:
        raise JiuyanActionAuthError("JIUYAN_ACTION_API_SIGNING_SECRET is required for Jiuyan action API calls")
    timestamp = str(int(time.time() * 1000)) # 设置 timestamp，保存后续处理需要使用的值。
    digest = hashlib.md5( # 设置 digest，保存后续处理需要使用的值。
        f"{ACTION_API_SIGNING_SECRET}:{timestamp}".encode("utf-8") # 调用这行代码对应的处理能力，推进当前业务流程。
    ).hexdigest() # 调用这行代码对应的处理能力，推进当前业务流程。
    headers = { # 设置 headers，保存后续处理需要使用的值。
        "Accept": "application/json, text/plain, */*", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Content-Type": "application/json", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Origin": "https://www.jiuyangongshe.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Referer": "https://www.jiuyangongshe.com/", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "X-Requested-With": "XMLHttpRequest", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "platform": "3", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "timestamp": timestamp, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "token": digest, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    session_token = _clean_text(app_config.JIUYAN_ACTION_SESSION_TOKEN) # 设置 session_token，保存后续处理需要使用的值。
    if session_token:  # 判断 session_token，决定是否进入这个处理分支。
        headers["sessionToken"] = session_token # 执行当前语句，完成该位置对应的数据处理或流程控制。
    cookie_header = _clean_text(app_config.JIUYAN_ACTION_COOKIE_HEADER) # 设置 cookie_header，保存后续处理需要使用的值。
    if cookie_header:  # 判断 cookie_header，决定是否进入这个处理分支。
        headers["Cookie"] = cookie_header # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return headers  # 返回当前函数的处理结果或页面要渲染的结构。


def ensure_jiuyan_action_schema(session: Session) -> None:  # 定义 ensure_jiuyan_action_schema 函数，把这段可复用处理逻辑集中封装。
    columns = { # 设置 columns，保存后续处理需要使用的值。
        str(row[1]) # 调用这行代码对应的处理能力，推进当前业务流程。
        for row in session.exec(text("PRAGMA table_info(jiuyan_action_snapshot)")).all()  # 遍历数据集合，逐项执行同一套处理逻辑。
    }
    if columns and "diagram_url" not in columns:  # 判断 columns and "diagram_url" not in columns，决定是否进入这个处理分支。
        session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            text("ALTER TABLE jiuyan_action_snapshot ADD COLUMN diagram_url TEXT DEFAULT ''") # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。


async def _post_action_json(context: Any, *, url: str, payload: dict[str, Any]) -> dict[str, Any]:  # 定义 _post_action_json 函数，把这段可复用处理逻辑集中封装。
    response = await context.request.post( # 设置 response，保存后续处理需要使用的值。
        url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        data=json.dumps(payload, ensure_ascii=False), # 设置 data，保存后续处理需要使用的值。
        headers=_signed_action_headers(), # 设置 headers，保存后续处理需要使用的值。
        fail_on_status_code=False, # 设置 fail_on_status_code，保存后续处理需要使用的值。
    )
    raw = await response.json() # 设置 raw，保存后续处理需要使用的值。
    if not isinstance(raw, dict):  # 判断 not isinstance(raw, dict)，决定是否进入这个处理分支。
        raise RuntimeError(f"Jiuyan action API returned invalid payload for {url}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    return raw  # 返回当前函数的处理结果或页面要渲染的结构。


async def _probe_action_api_auth(context: Any, *, date: str) -> str | None:  # 定义 _probe_action_api_auth 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = await _post_action_json( # 设置 payload，保存后续处理需要使用的值。
            context, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            url=ACTION_DIAGRAM_API_URL, # 设置 url，保存后续处理需要使用的值。
            payload={"date": date}, # 设置 payload，保存后续处理需要使用的值。
        )
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.debug("[jiuyan_action] auth probe request failed date=%s error=%s", date, exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    err_code = _clean_text(payload.get("errCode")) # 设置 err_code，保存后续处理需要使用的值。
    message = _clean_text(payload.get("msg")) or "unknown" # 设置 message，保存后续处理需要使用的值。
    if err_code == "1":  # 判断 err_code == "1"，决定是否进入这个处理分支。
        return f"Jiuyan action login expired or missing ({message})"  # 返回当前函数的处理结果或页面要渲染的结构。
    if err_code and err_code != "0":  # 判断 err_code and err_code != "0"，决定是否进入这个处理分支。
        return f"Jiuyan action API unavailable ({message})"  # 返回当前函数的处理结果或页面要渲染的结构。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


async def _fetch_action_diagram_url(context: Any, *, date: str) -> str:  # 定义 _fetch_action_diagram_url 函数，把这段可复用处理逻辑集中封装。
    payload = await _post_action_json( # 设置 payload，保存后续处理需要使用的值。
        context, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        url=ACTION_DIAGRAM_API_URL, # 设置 url，保存后续处理需要使用的值。
        payload={"date": date}, # 设置 payload，保存后续处理需要使用的值。
    )
    err_code = _clean_text(payload.get("errCode")) # 设置 err_code，保存后续处理需要使用的值。
    if err_code == "1":  # 判断 err_code == "1"，决定是否进入这个处理分支。
        message = _clean_text(payload.get("msg")) or "unknown" # 设置 message，保存后续处理需要使用的值。
        raise JiuyanActionAuthError(f"Jiuyan action login expired or missing ({message})")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    if err_code and err_code != "0":  # 判断 err_code and err_code != "0"，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    diagram_url = payload.get("data") # 设置 diagram_url，保存后续处理需要使用的值。
    return _clean_text(diagram_url) if isinstance(diagram_url, str) else ""  # 返回当前函数的处理结果或页面要渲染的结构。


async def _fetch_action_page_count(context: Any, *, date: str) -> int:  # 定义 _fetch_action_page_count 函数，把这段可复用处理逻辑集中封装。
    payload = await _post_action_json( # 设置 payload，保存后续处理需要使用的值。
        context, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        url=ACTION_COUNT_PC_API_URL, # 设置 url，保存后续处理需要使用的值。
        payload={"date": date}, # 设置 payload，保存后续处理需要使用的值。
    )
    err_code = _clean_text(payload.get("errCode")) # 设置 err_code，保存后续处理需要使用的值。
    if err_code == "1":  # 判断 err_code == "1"，决定是否进入这个处理分支。
        message = _clean_text(payload.get("msg")) or "unknown" # 设置 message，保存后续处理需要使用的值。
        raise JiuyanActionAuthError(f"Jiuyan action login expired or missing ({message})")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    if err_code and err_code != "0":  # 判断 err_code and err_code != "0"，决定是否进入这个处理分支。
        return 1  # 返回当前函数的处理结果或页面要渲染的结构。
    return max(1, _parse_int(payload.get("data"), default=1))  # 返回当前函数的处理结果或页面要渲染的结构。


def _format_price(value: Any) -> str:  # 定义 _format_price 函数，把这段可复用处理逻辑集中封装。
    parsed = _parse_int(value, default=-1) # 设置 parsed，保存后续处理需要使用的值。
    if parsed < 0:  # 判断 parsed < 0，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    return f"{parsed / 100:.2f}"  # 返回当前函数的处理结果或页面要渲染的结构。


def _format_pct_change(value: Any) -> str:  # 定义 _format_pct_change 函数，把这段可复用处理逻辑集中封装。
    text_value = _clean_text(value) # 设置 text_value，保存后续处理需要使用的值。
    if not text_value:  # 判断 not text_value，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        number = float(text_value) / 100 # 设置 number，保存后续处理需要使用的值。
    except ValueError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return text_value  # 返回当前函数的处理结果或页面要渲染的结构。
    return f"{number:.2f}%"  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_article_url(article_id: str) -> str:  # 定义 _build_article_url 函数，把这段可复用处理逻辑集中封装。
    article_id = _clean_text(article_id) # 设置 article_id，保存后续处理需要使用的值。
    if not article_id:  # 判断 not article_id，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    return f"https://www.jiuyangongshe.com/a/{article_id}?from=action"  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_analysis_title(expound: Any) -> str:  # 定义 _extract_analysis_title 函数，把这段可复用处理逻辑集中封装。
    text_value = _clean_text(expound) # 设置 text_value，保存后续处理需要使用的值。
    if not text_value:  # 判断 not text_value，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    return _clean_text(text_value.split("\n", 1)[0])  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_field_rows(raw: dict[str, Any]) -> list[dict[str, Any]]:  # 定义 _parse_field_rows 函数，把这段可复用处理逻辑集中封装。
    if _clean_text(raw.get("errCode")) not in {"", "0"}:  # 判断 _clean_text(raw.get("errCode")) not in {"", "0"}，决定是否进入这个处理分支。
        raise RuntimeError(_clean_text(raw.get("msg")) or "Jiuyan action field request failed")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    payload = raw.get("data") # 设置 payload，保存后续处理需要使用的值。
    if not isinstance(payload, list):  # 判断 not isinstance(payload, list)，决定是否进入这个处理分支。
        raise RuntimeError("Jiuyan action field response missing data list")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item in payload:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if not isinstance(item, dict):  # 判断 not isinstance(item, dict)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        action_field_id = _clean_text(item.get("action_field_id")) # 设置 action_field_id，保存后续处理需要使用的值。
        name = _clean_text(item.get("name")) # 设置 name，保存后续处理需要使用的值。
        if not action_field_id or not name or name in {"简图", "全部"}:  # 判断 not action_field_id or not name or name in {"简图", "全部"}，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        list_rows = item.get("list") # 设置 list_rows，保存后续处理需要使用的值。
        rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "action_field_id": action_field_id, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "name": name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason": _clean_text(item.get("reason")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "count": _parse_int(item.get("count"), default=0), # 调用这行代码对应的处理能力，推进当前业务流程。
                "list_rows": list_rows if isinstance(list_rows, list) else [], # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )
    return rows  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_board_hint(action_info: dict[str, Any]) -> str:  # 定义 _build_board_hint 函数，把这段可复用处理逻辑集中封装。
    text_value = _clean_text(action_info.get("num")) # 设置 text_value，保存后续处理需要使用的值。
    if text_value:  # 判断 text_value，决定是否进入这个处理分支。
        return text_value  # 返回当前函数的处理结果或页面要渲染的结构。
    day = _parse_int(action_info.get("day"), default=0) # 设置 day，保存后续处理需要使用的值。
    edition = _parse_int(action_info.get("edition"), default=0) # 设置 edition，保存后续处理需要使用的值。
    if day > 0 and edition > 0:  # 判断 day > 0 and edition > 0，决定是否进入这个处理分支。
        return f"{day}天{edition}板"  # 返回当前函数的处理结果或页面要渲染的结构。
    if edition > 0:  # 判断 edition > 0，决定是否进入这个处理分支。
        return f"{edition}板"  # 返回当前函数的处理结果或页面要渲染的结构。
    return ""  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_raw_board_payload(*, board_order: int, field_row: dict[str, Any]) -> dict[str, Any]:  # 定义 _build_raw_board_payload 函数，把这段可复用处理逻辑集中封装。
    rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for row_order, item in enumerate(field_row.get("list_rows") or []):  # 遍历数据集合，逐项执行同一套处理逻辑。
        if not isinstance(item, dict):  # 判断 not isinstance(item, dict)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        article = item.get("article") if isinstance(item.get("article"), dict) else {} # 设置 article，保存后续处理需要使用的值。
        action_info = ( # 设置 action_info，保存后续处理需要使用的值。
            article.get("action_info") # 调用这行代码对应的处理能力，推进当前业务流程。
            if isinstance(article.get("action_info"), dict)  # 判断 isinstance(article.get("action_info"), dict)，决定是否进入这个处理分支。
            else {}  # 处理上一个条件不成立时的备用逻辑。
        )
        article_id = _clean_text( # 设置 article_id，保存后续处理需要使用的值。
            article.get("article_id") # 调用这行代码对应的处理能力，推进当前业务流程。
            or action_info.get("article_id") # 调用这行代码对应的处理能力，推进当前业务流程。
            or item.get("article_id") # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        expound = _clean_text( # 设置 expound，保存后续处理需要使用的值。
            action_info.get("expound") # 调用这行代码对应的处理能力，推进当前业务流程。
            or article.get("expound") # 调用这行代码对应的处理能力，推进当前业务流程。
            or item.get("expound") # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "stock_order": row_order, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "name": _clean_text(item.get("name")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "code": _clean_text(item.get("code")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "latest_price": _format_price(action_info.get("price") or item.get("price")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "board_hint": _build_board_hint(action_info or item), # 调用这行代码对应的处理能力，推进当前业务流程。
                "pct_change": _format_pct_change( # 调用这行代码对应的处理能力，推进当前业务流程。
                    action_info.get("shares_range") or item.get("shares_range") # 调用这行代码对应的处理能力，推进当前业务流程。
                ),
                "limit_time": _clean_text(action_info.get("time") or item.get("time")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "analysis_title": _extract_analysis_title(expound), # 调用这行代码对应的处理能力，推进当前业务流程。
                "analysis": expound, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "article_url": _build_article_url(article_id), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "idx": board_order, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "name": field_row["name"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "count": str(field_row["count"] or len(rows)), # 调用这行代码对应的处理能力，推进当前业务流程。
        "topic_reason": field_row["reason"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "rows": rows, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _normalize_board_payload(  # 定义 _normalize_board_payload 函数，把这段可复用处理逻辑集中封装。
    *,
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_url: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    diagram_url: str = "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    raw_boards: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fetched_at: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    board_rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stock_rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    snapshot_boards: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    visible_board_order = 0 # 设置 visible_board_order，保存后续处理需要使用的值。

    for raw in raw_boards:  # 遍历数据集合，逐项执行同一套处理逻辑。
        name = _clean_text(raw.get("name")) # 设置 name，保存后续处理需要使用的值。
        if not name:  # 判断 not name，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

        topic_reason = _normalize_board_reason(raw.get("topic_reason")) # 设置 topic_reason，保存后续处理需要使用的值。
        normalized_rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for row_order, row in enumerate(raw.get("rows") or []):  # 遍历数据集合，逐项执行同一套处理逻辑。
            stock = { # 设置 stock，保存后续处理需要使用的值。
                "date": date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "board_order": visible_board_order, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "board_name": name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "stock_order": row_order, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "code": _clean_text(row.get("code")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "name": _clean_text(row.get("name")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "latest_price": _clean_text(row.get("latest_price")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "board_hint": _clean_text(row.get("board_hint")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "pct_change": _clean_text(row.get("pct_change")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "limit_time": _clean_text(row.get("limit_time")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "analysis_title": _clean_text(row.get("analysis_title")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "analysis": _clean_text(row.get("analysis")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "article_url": _clean_text(row.get("article_url")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "article_id": _extract_article_id(row.get("article_url")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "source_url": source_url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "fetched_at": fetched_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
            stock_rows.append(stock) # 调用这行代码对应的处理能力，推进当前业务流程。
            normalized_rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                {
                    "stockOrder": row_order, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "code": stock["code"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "name": stock["name"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "latestPrice": stock["latest_price"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "boardHint": stock["board_hint"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "pctChange": stock["pct_change"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "limitTime": stock["limit_time"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "analysisTitle": stock["analysis_title"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "analysis": stock["analysis"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "articleUrl": stock["article_url"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "articleId": stock["article_id"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            )

        stock_count = _parse_int(raw.get("count"), default=len(normalized_rows)) # 设置 stock_count，保存后续处理需要使用的值。
        if stock_count <= 0:  # 判断 stock_count <= 0，决定是否进入这个处理分支。
            stock_count = len(normalized_rows) # 设置 stock_count，保存后续处理需要使用的值。

        normalized_board = { # 设置 normalized_board，保存后续处理需要使用的值。
            "date": date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "board_order": visible_board_order, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "name": name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "stock_count": stock_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "topic_reason": topic_reason, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "source_url": source_url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "fetched_at": fetched_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
        board_rows.append(normalized_board) # 调用这行代码对应的处理能力，推进当前业务流程。
        snapshot_boards.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "boardOrder": visible_board_order, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "name": name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "stockCount": stock_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "topicReason": topic_reason, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "rows": normalized_rows, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )
        visible_board_order += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。

    snapshot = { # 设置 snapshot，保存后续处理需要使用的值。
        "date": date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "source_url": source_url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "diagram_url": diagram_url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "board_count": len(board_rows), # 调用这行代码对应的处理能力，推进当前业务流程。
        "stock_count": len(stock_rows), # 调用这行代码对应的处理能力，推进当前业务流程。
        "payload": json.dumps(snapshot_boards, ensure_ascii=False), # 调用这行代码对应的处理能力，推进当前业务流程。
        "fetched_at": fetched_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    return snapshot, board_rows, stock_rows  # 返回当前函数的处理结果或页面要渲染的结构。


class JiuyanActionCollector(BaseCollector):  # 定义 JiuyanActionCollector 类，用来描述数据模型、配置或业务对象。
    async def collect(self, date: str) -> int:  # 定义 collect 函数，把这段可复用处理逻辑集中封装。
        source_url = ACTION_URL_TEMPLATE.format(date=date) # 设置 source_url，保存后续处理需要使用的值。
        raw_boards, diagram_url = await self._fetch_action_snapshot(date=date, source_url=source_url) # 等待异步调用完成，再继续处理返回数据。
        fetched_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S") # 设置 fetched_at，保存后续处理需要使用的值。
        snapshot, board_rows, stock_rows = _normalize_board_payload( # 调用这行代码对应的处理能力，推进当前业务流程。
            date=date, # 设置 date，保存后续处理需要使用的值。
            source_url=source_url, # 设置 source_url，保存后续处理需要使用的值。
            diagram_url=diagram_url, # 设置 diagram_url，保存后续处理需要使用的值。
            raw_boards=raw_boards, # 设置 raw_boards，保存后续处理需要使用的值。
            fetched_at=fetched_at, # 设置 fetched_at，保存后续处理需要使用的值。
        )

        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            ensure_jiuyan_action_schema(session) # 调用这行代码对应的处理能力，推进当前业务流程。
            session.exec(delete(JiuyanActionStock).where(JiuyanActionStock.date == date))  # 执行数据库查询，读取后续接口或计算需要的数据。
            session.exec(delete(JiuyanActionBoard).where(JiuyanActionBoard.date == date))  # 执行数据库查询，读取后续接口或计算需要的数据。
            session.exec(delete(JiuyanActionSnapshot).where(JiuyanActionSnapshot.date == date))  # 执行数据库查询，读取后续接口或计算需要的数据。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

            session.add(JiuyanActionSnapshot(**snapshot))  # 把数据对象加入数据库会话，准备后续提交保存。
            for board in board_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
                session.add(JiuyanActionBoard(**board))  # 把数据对象加入数据库会话，准备后续提交保存。
            for stock in stock_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
                session.add(JiuyanActionStock(**stock))  # 把数据对象加入数据库会话，准备后续提交保存。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

        logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
            "[jiuyan_action] collected date=%s boards=%s stocks=%s diagram=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            len(board_rows), # 调用这行代码对应的处理能力，推进当前业务流程。
            len(stock_rows), # 调用这行代码对应的处理能力，推进当前业务流程。
            bool(diagram_url), # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        return len(stock_rows)  # 返回当前函数的处理结果或页面要渲染的结构。

    async def _fetch_action_snapshot(  # 定义 _fetch_action_snapshot 函数，把这段可复用处理逻辑集中封装。
        self, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        *,
        date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        source_url: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ) -> tuple[list[dict[str, Any]], str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        browser_path = _resolve_browser_path() # 设置 browser_path，保存后续处理需要使用的值。
        storage_state_path = _resolve_storage_state_path() # 设置 storage_state_path，保存后续处理需要使用的值。
        cookie_header = _clean_text(app_config.JIUYAN_ACTION_COOKIE_HEADER) # 设置 cookie_header，保存后续处理需要使用的值。
        last_error: Exception | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。

        async with async_playwright() as playwright: # 调用这行代码对应的处理能力，推进当前业务流程。
            for attempt in range(1, _FETCH_RETRY_ATTEMPTS + 1):  # 遍历数据集合，逐项执行同一套处理逻辑。
                browser = await playwright.chromium.launch( # 设置 browser，保存后续处理需要使用的值。
                    headless=True, # 设置 headless，保存后续处理需要使用的值。
                    executable_path=browser_path, # 设置 executable_path，保存后续处理需要使用的值。
                    args=["--disable-blink-features=AutomationControlled"], # 设置 args，保存后续处理需要使用的值。
                )
                context_kwargs: dict[str, Any] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "locale": "zh-CN", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "user_agent": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) " # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "AppleWebKit/537.36 (KHTML, like Gecko) " # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "Chrome/136.0.0.0 Safari/537.36" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    ),
                    "viewport": {"width": 1440, "height": 2400}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
                if storage_state_path:  # 判断 storage_state_path，决定是否进入这个处理分支。
                    context_kwargs["storage_state"] = storage_state_path # 执行当前语句，完成该位置对应的数据处理或流程控制。

                context = await browser.new_context(**context_kwargs) # 设置 context，保存后续处理需要使用的值。
                page = await context.new_page() # 设置 page，保存后续处理需要使用的值。
                try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                    if cookie_header:  # 判断 cookie_header，决定是否进入这个处理分支。
                        cookies = _parse_cookie_header(cookie_header) # 设置 cookies，保存后续处理需要使用的值。
                        if cookies:  # 判断 cookies，决定是否进入这个处理分支。
                            await context.add_cookies(cookies)  # 等待异步任务完成，再继续执行后面的逻辑。

                    await page.goto(source_url, wait_until="domcontentloaded", timeout=60_000)  # 等待异步任务完成，再继续执行后面的逻辑。
                    auth_error = await _probe_action_api_auth(context, date=date) # 设置 auth_error，保存后续处理需要使用的值。
                    if auth_error:  # 判断 auth_error，决定是否进入这个处理分支。
                        raise JiuyanActionAuthError(auth_error)  # 主动抛出异常，中止当前流程并把错误交给上层处理。

                    diagram_url = await _fetch_action_diagram_url(context, date=date) # 设置 diagram_url，保存后续处理需要使用的值。
                    page_count = await _fetch_action_page_count(context, date=date) # 设置 page_count，保存后续处理需要使用的值。

                    raw_boards: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    for pc in range(1, page_count + 1):  # 遍历数据集合，逐项执行同一套处理逻辑。
                        field_payload = await _post_action_json( # 设置 field_payload，保存后续处理需要使用的值。
                            context, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            url=ACTION_FIELD_API_URL, # 设置 url，保存后续处理需要使用的值。
                            payload={"date": date, "pc": pc}, # 设置 payload，保存后续处理需要使用的值。
                        )
                        field_rows = _parse_field_rows(field_payload) # 设置 field_rows，保存后续处理需要使用的值。
                        for field_row in field_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
                            raw_boards.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                                _build_raw_board_payload( # 调用这行代码对应的处理能力，推进当前业务流程。
                                    board_order=len(raw_boards), # 设置 board_order，保存后续处理需要使用的值。
                                    field_row=field_row, # 设置 field_row，保存后续处理需要使用的值。
                                )
                            )

                    if raw_boards or diagram_url:  # 判断 raw_boards or diagram_url，决定是否进入这个处理分支。
                        logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
                            "[jiuyan_action] fetched api payload date=%s boards=%s pcs=%s diagram=%s url=%s attempt=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            len(raw_boards), # 调用这行代码对应的处理能力，推进当前业务流程。
                            page_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            bool(diagram_url), # 调用这行代码对应的处理能力，推进当前业务流程。
                            source_url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        )
                        return raw_boards, diagram_url  # 返回当前函数的处理结果或页面要渲染的结构。

                    last_error = RuntimeError("Jiuyan action APIs returned no board rows") # 设置 last_error，保存后续处理需要使用的值。
                    logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                        "[jiuyan_action] empty api payload date=%s url=%s attempt=%s auth=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        source_url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        attempt, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "configured" if _has_auth_configured(storage_state_path=storage_state_path) else "missing", # 调用这行代码对应的处理能力，推进当前业务流程。
                    )
                except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                    last_error = exc # 设置 last_error，保存后续处理需要使用的值。
                    logger.warning("[jiuyan_action] attempt=%s date=%s failed: %s", attempt, date, exc)  # 记录运行日志，用于观察流程状态和排查问题。
                finally:  # 无论成功还是失败都执行这里的收尾逻辑。
                    await context.close()  # 等待异步任务完成，再继续执行后面的逻辑。
                    await browser.close()  # 等待异步任务完成，再继续执行后面的逻辑。

                if attempt < _FETCH_RETRY_ATTEMPTS:  # 判断 attempt < _FETCH_RETRY_ATTEMPTS，决定是否进入这个处理分支。
                    await asyncio.sleep(5)  # 等待异步任务完成，再继续执行后面的逻辑。

        if last_error is not None:  # 判断 last_error is not None，决定是否进入这个处理分支。
            raise last_error  # 主动抛出异常，中止当前流程并把错误交给上层处理。
        raise RuntimeError(f"Jiuyan action fetch failed for {date}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。


async def collect_jiuyan_action_data(date: str) -> int:  # 定义 collect_jiuyan_action_data 函数，把这段可复用处理逻辑集中封装。
    collector = JiuyanActionCollector() # 设置 collector，保存后续处理需要使用的值。
    return await collector.collect(date)  # 返回当前函数的处理结果或页面要渲染的结构。


JiuyangActionAuthError = JiuyanActionAuthError # 设置 JiuyangActionAuthError，保存后续处理需要使用的值。
JiuyangActionCollector = JiuyanActionCollector # 设置 JiuyangActionCollector，保存后续处理需要使用的值。
collect_jiuyang_action_data = collect_jiuyan_action_data # 设置 collect_jiuyang_action_data，保存后续处理需要使用的值。
