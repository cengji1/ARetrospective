"""
文件说明：通达信一致龙虎榜解析服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import json  # 导入依赖模块或业务对象，供后续代码使用。
import os  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Any  # 导入依赖模块或业务对象，供后续代码使用。

import requests  # 导入依赖模块或业务对象，供后续代码使用。

DEFAULT_BASE_URL = "http://page.tdx.com.cn:7615" # 设置 DEFAULT_BASE_URL，保存后续处理需要使用的值。
DEFAULT_TIMEOUT = 20 # 设置 DEFAULT_TIMEOUT，保存后续处理需要使用的值。

_HEADERS = { # 设置 _HEADERS，保存后续处理需要使用的值。
    "User-Agent": "Mozilla/5.0", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "Referer": f"{DEFAULT_BASE_URL}/site/kggx/tk_yzlhb_yz.html", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "Origin": DEFAULT_BASE_URL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
}


def _to_rows(result_set: dict[str, Any]) -> list[dict[str, Any]]:  # 定义 _to_rows 函数，把这段可复用处理逻辑集中封装。
    cols = result_set.get("ColName") or [] # 设置 cols，保存后续处理需要使用的值。
    content = result_set.get("Content") or [] # 设置 content，保存后续处理需要使用的值。
    rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item in content:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if isinstance(item, list) and cols:  # 判断 isinstance(item, list) and cols，决定是否进入这个处理分支。
            rows.append({str(cols[idx]): item[idx] for idx in range(min(len(cols), len(item)))}) # 调用这行代码对应的处理能力，推进当前业务流程。
    return rows  # 返回当前函数的处理结果或页面要渲染的结构。


def _call_tqlex(entry: str, params: list[Any]) -> dict[str, Any]:  # 定义 _call_tqlex 函数，把这段可复用处理逻辑集中封装。
    base_url = (os.getenv("TDX_YZLHB_BASE_URL") or DEFAULT_BASE_URL).rstrip("/") # 设置 base_url，保存后续处理需要使用的值。
    timeout = int(os.getenv("TDX_YZLHB_TIMEOUT", str(DEFAULT_TIMEOUT))) # 设置 timeout，保存后续处理需要使用的值。

    url = f"{base_url}/TQLEX?Entry={entry}" # 设置 url，保存后续处理需要使用的值。
    payload = json.dumps({"Params": params}, ensure_ascii=False) # 设置 payload，保存后续处理需要使用的值。
    resp = requests.post( # 设置 resp，保存后续处理需要使用的值。
        url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        data=payload.encode("utf-8"), # 设置 data，保存后续处理需要使用的值。
        headers=_HEADERS, # 设置 headers，保存后续处理需要使用的值。
        timeout=timeout, # 设置 timeout，保存后续处理需要使用的值。
    )

    text = resp.text # 设置 text，保存后续处理需要使用的值。
    if resp.status_code != 200:  # 判断 resp.status_code != 200，决定是否进入这个处理分支。
        raise RuntimeError(f"tdx_http_{resp.status_code}: {text[:160]}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    if text.startswith("E|"):  # 判断 text.startswith("E|")，决定是否进入这个处理分支。
        raise RuntimeError(text)  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    data = resp.json() # 设置 data，保存后续处理需要使用的值。
    err = int(data.get("ErrorCode", 0) or 0) # 设置 err，保存后续处理需要使用的值。
    if err != 0:  # 判断 err != 0，决定是否进入这个处理分支。
        raise RuntimeError(f"tdx_error_{err}: {data.get('ErrorInfo', '')}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    return data  # 返回当前函数的处理结果或页面要渲染的结构。


def fetch_latest_trade_date() -> str:  # 定义 fetch_latest_trade_date 函数，把这段可复用处理逻辑集中封装。
    """返回站点当前可用最新日期（YYYY-MM-DD）。"""
    data = _call_tqlex("CWServ.cfg_fx_yzlhb", ["rq", "", "", "", "", 0, 20]) # 设置 data，保存后续处理需要使用的值。
    sets = data.get("ResultSets") or [] # 设置 sets，保存后续处理需要使用的值。
    if not sets:  # 判断 not sets，决定是否进入这个处理分支。
        raise RuntimeError("tdx_empty_resultsets")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    rows = _to_rows(sets[0]) # 设置 rows，保存后续处理需要使用的值。
    if not rows:  # 判断 not rows，决定是否进入这个处理分支。
        raise RuntimeError("tdx_empty_rq_rows")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    raw = str(rows[0].get("rq") or "").strip() # 设置 raw，保存后续处理需要使用的值。
    return raw[:10]  # 返回当前函数的处理结果或页面要渲染的结构。


def fetch_daily_yzlhb_rows(date: str) -> list[dict[str, Any]]:  # 定义 fetch_daily_yzlhb_rows 函数，把这段可复用处理逻辑集中封装。
    """拉取游资图谱当日数据（用于席位->游资映射）。"""
    data = _call_tqlex("CWServ.cfg_fx_yzlhb", ["yzlhb", date, "", "", "", 0, 20]) # 设置 data，保存后续处理需要使用的值。
    sets = data.get("ResultSets") or [] # 设置 sets，保存后续处理需要使用的值。
    if not sets:  # 判断 not sets，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    return _to_rows(sets[0])  # 返回当前函数的处理结果或页面要渲染的结构。


def fetch_stock_yybxq_rows(date: str, code: str) -> list[dict[str, Any]]:  # 定义 fetch_stock_yybxq_rows 函数，把这段可复用处理逻辑集中封装。
    """拉取单只股票当日龙虎榜席位明细。"""
    data = _call_tqlex("CWServ.cfg_fx_yzlhb", ["yybxq", date, date, code, "", 0, 20]) # 设置 data，保存后续处理需要使用的值。
    sets = data.get("ResultSets") or [] # 设置 sets，保存后续处理需要使用的值。
    if not sets:  # 判断 not sets，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    return _to_rows(sets[0])  # 返回当前函数的处理结果或页面要渲染的结构。
