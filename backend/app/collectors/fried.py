"""
文件说明：每日炸板个股采集器。
作用：负责从外部数据源抓取或解析原始数据，供同步流程写入数据库。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import math  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Any  # 导入依赖模块或业务对象，供后续代码使用。

import akshare as ak  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, delete  # 导入依赖模块或业务对象，供后续代码使用。

from app.collectors.base import BaseCollector  # 导入依赖模块或业务对象，供后续代码使用。
from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import DailyFried  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("collector.fried") # 设置 logger，保存后续处理需要使用的值。

CN_CODE = "\u4ee3\u7801" # 设置 CN_CODE，保存后续处理需要使用的值。
CN_NAME = "\u540d\u79f0" # 设置 CN_NAME，保存后续处理需要使用的值。
CN_INDUSTRY = "\u6240\u5c5e\u884c\u4e1a" # 设置 CN_INDUSTRY，保存后续处理需要使用的值。
CN_PCT = "\u6da8\u8dcc\u5e45" # 设置 CN_PCT，保存后续处理需要使用的值。
CN_PRICE = "\u6700\u65b0\u4ef7" # 设置 CN_PRICE，保存后续处理需要使用的值。
CN_LIMIT_PRICE = "\u6da8\u505c\u4ef7" # 设置 CN_LIMIT_PRICE，保存后续处理需要使用的值。
CN_AMOUNT = "\u6210\u4ea4\u989d" # 设置 CN_AMOUNT，保存后续处理需要使用的值。
CN_FLOAT_VAL = "\u6d41\u901a\u5e02\u503c" # 设置 CN_FLOAT_VAL，保存后续处理需要使用的值。
CN_TOTAL_VAL = "\u603b\u5e02\u503c" # 设置 CN_TOTAL_VAL，保存后续处理需要使用的值。
CN_TURNOVER = "\u6362\u624b\u7387" # 设置 CN_TURNOVER，保存后续处理需要使用的值。
CN_SEAL_MONEY = "\u5c01\u677f\u8d44\u91d1" # 设置 CN_SEAL_MONEY，保存后续处理需要使用的值。
CN_FIRST_SEAL = "\u9996\u6b21\u5c01\u677f\u65f6\u95f4" # 设置 CN_FIRST_SEAL，保存后续处理需要使用的值。
CN_LAST_SEAL = "\u6700\u540e\u5c01\u677f\u65f6\u95f4" # 设置 CN_LAST_SEAL，保存后续处理需要使用的值。
CN_OPEN_COUNT = "\u70b8\u677f\u6b21\u6570" # 设置 CN_OPEN_COUNT，保存后续处理需要使用的值。
CN_BOARD = "\u8fde\u677f\u6570" # 设置 CN_BOARD，保存后续处理需要使用的值。


def _to_float(value: Any, default: float = 0.0) -> float:  # 定义 _to_float 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        result = float(value) # 设置 result，保存后续处理需要使用的值。
        return default if math.isnan(result) or math.isinf(result) else result  # 返回当前函数的处理结果或页面要渲染的结构。
    except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。


def _default_limit_pct_by_code(code: str) -> float:  # 定义 _default_limit_pct_by_code 函数，把这段可复用处理逻辑集中封装。
    normalized = str(code or "").strip() # 设置 normalized，保存后续处理需要使用的值。
    if normalized.startswith(("8", "4", "92")):  # 判断 normalized.startswith(("8", "4", "92"))，决定是否进入这个处理分支。
        return 30.0  # 返回当前函数的处理结果或页面要渲染的结构。
    if normalized.startswith(("30", "68")):  # 判断 normalized.startswith(("30", "68"))，决定是否进入这个处理分支。
        return 20.0  # 返回当前函数的处理结果或页面要渲染的结构。
    return 10.0  # 返回当前函数的处理结果或页面要渲染的结构。


def _get_max_limit_pct(code: str) -> float:  # 定义 _get_max_limit_pct 函数，把这段可复用处理逻辑集中封装。
    """
    Backward-compatible helper kept for existing tests/imports. # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """
    return _default_limit_pct_by_code(code)  # 返回当前函数的处理结果或页面要渲染的结构。


def _compute_max_limit_pct(row: Any, code: str) -> float:  # 定义 _compute_max_limit_pct 函数，把这段可复用处理逻辑集中封装。
    """
    Use limit price and implied previous close to estimate real intraday max gain. # 执行当前语句，完成该位置对应的数据处理或流程控制。
    Fallback to board rule when required fields are unavailable. # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """
    limit_price = _to_float(row.get(CN_LIMIT_PRICE)) # 设置 limit_price，保存后续处理需要使用的值。
    latest_price = _to_float(row.get(CN_PRICE)) # 设置 latest_price，保存后续处理需要使用的值。
    pct = _to_float(row.get(CN_PCT)) # 设置 pct，保存后续处理需要使用的值。
    if limit_price > 0 and latest_price > 0 and abs(100.0 + pct) > 1e-6:  # 判断 limit_price > 0 and latest_price > 0 and abs(100.0 + pct) > 1e-6，决定是否进入这个处理分支。
        prev_close = latest_price / (1.0 + pct / 100.0) # 设置 prev_close，保存后续处理需要使用的值。
        if prev_close > 0:  # 判断 prev_close > 0，决定是否进入这个处理分支。
            value = (limit_price / prev_close - 1.0) * 100.0 # 设置 value，保存后续处理需要使用的值。
            return round(value, 2)  # 返回当前函数的处理结果或页面要渲染的结构。
    return _default_limit_pct_by_code(code)  # 返回当前函数的处理结果或页面要渲染的结构。


class FriedCollector(BaseCollector):  # 定义 FriedCollector 类，用来描述数据模型、配置或业务对象。
    async def collect(self, date: str) -> int:  # 定义 collect 函数，把这段可复用处理逻辑集中封装。
        date_nodash = date.replace("-", "") # 设置 date_nodash，保存后续处理需要使用的值。
        logger.info("[fried] collect start date=%s", date)  # 记录运行日志，用于观察流程状态和排查问题。

        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            df = await self.throttled_request(ak.stock_zt_pool_zbgc_em, date=date_nodash) # 设置 df，保存后续处理需要使用的值。
        except AttributeError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.error("ak.stock_zt_pool_zbgc_em not available: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。
            raise # 执行当前语句，完成该位置对应的数据处理或流程控制。

        if df is None or df.empty:  # 判断 df is None or df.empty，决定是否进入这个处理分支。
            logger.info("[fried] no data date=%s", date)  # 记录运行日志，用于观察流程状态和排查问题。
            with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
                session.exec(delete(DailyFried).where(DailyFried.date == date))  # 执行数据库查询，读取后续接口或计算需要的数据。
                session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
            return 0  # 返回当前函数的处理结果或页面要渲染的结构。

        records: list[DailyFried] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for _, row in df.iterrows():  # 遍历数据集合，逐项执行同一套处理逻辑。
            code = str(row.get(CN_CODE, "")).strip() # 设置 code，保存后续处理需要使用的值。
            if not code:  # 判断 not code，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            name = str(row.get(CN_NAME, "")).strip() # 设置 name，保存后续处理需要使用的值。
            industry = str(row.get(CN_INDUSTRY, "")).strip() # 设置 industry，保存后续处理需要使用的值。
            records.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                DailyFried( # 调用这行代码对应的处理能力，推进当前业务流程。
                    date=date, # 设置 date，保存后续处理需要使用的值。
                    code=code, # 设置 code，保存后续处理需要使用的值。
                    name=name, # 设置 name，保存后续处理需要使用的值。
                    limit_pct=round(_to_float(row.get(CN_PCT)), 2), # 设置 limit_pct，保存后续处理需要使用的值。
                    price=str(row.get(CN_PRICE, "")), # 设置 price，保存后续处理需要使用的值。
                    amount=_to_float(row.get(CN_AMOUNT)), # 设置 amount，保存后续处理需要使用的值。
                    float_val=_to_float(row.get(CN_FLOAT_VAL)), # 设置 float_val，保存后续处理需要使用的值。
                    total_val=_to_float(row.get(CN_TOTAL_VAL)), # 设置 total_val，保存后续处理需要使用的值。
                    turnover=round(_to_float(row.get(CN_TURNOVER)), 2), # 设置 turnover，保存后续处理需要使用的值。
                    seal_money=_to_float(row.get(CN_SEAL_MONEY)), # 设置 seal_money，保存后续处理需要使用的值。
                    first_time=_format_time(row.get(CN_FIRST_SEAL, "")), # 设置 first_time，保存后续处理需要使用的值。
                    seal_time=_format_time(row.get(CN_LAST_SEAL, "")), # 设置 seal_time，保存后续处理需要使用的值。
                    open_count=int(_to_float(row.get(CN_OPEN_COUNT, 0))), # 设置 open_count，保存后续处理需要使用的值。
                    board=int(_to_float(row.get(CN_BOARD, 0))), # 设置 board，保存后续处理需要使用的值。
                    concepts=json.dumps([industry] if industry else [], ensure_ascii=False), # 设置 concepts，保存后续处理需要使用的值。
                    reason=industry or "", # 设置 reason，保存后续处理需要使用的值。
                    max_limit_pct=_compute_max_limit_pct(row, code), # 设置 max_limit_pct，保存后续处理需要使用的值。
                    break_time="", # 设置 break_time，保存后续处理需要使用的值。
                )
            )

        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            session.exec(delete(DailyFried).where(DailyFried.date == date))  # 执行数据库查询，读取后续接口或计算需要的数据。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
            for record in records:  # 遍历数据集合，逐项执行同一套处理逻辑。
                session.add(record)  # 把数据对象加入数据库会话，准备后续提交保存。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

        logger.info("[fried] collect done date=%s records=%s", date, len(records))  # 记录运行日志，用于观察流程状态和排查问题。
        return len(records)  # 返回当前函数的处理结果或页面要渲染的结构。


def _format_time(value: Any) -> str:  # 定义 _format_time 函数，把这段可复用处理逻辑集中封装。
    if value is None:  # 判断 value is None，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    s = str(value).strip() # 设置 s，保存后续处理需要使用的值。
    if not s or s.lower() in ("nan", "none", "nat"):  # 判断 not s or s.lower() in ("nan", "none", "nat")，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    if hasattr(value, "strftime"):  # 判断 hasattr(value, "strftime")，决定是否进入这个处理分支。
        return value.strftime("%H:%M")  # 返回当前函数的处理结果或页面要渲染的结构。
    if ":" in s:  # 判断 ":" in s，决定是否进入这个处理分支。
        parts = s.split(":") # 设置 parts，保存后续处理需要使用的值。
        if len(parts) >= 2:  # 判断 len(parts) >= 2，决定是否进入这个处理分支。
            return f"{parts[0].zfill(2)}:{parts[1].zfill(2)}"  # 返回当前函数的处理结果或页面要渲染的结构。
    if s.isdigit() and len(s) >= 4:  # 判断 s.isdigit() and len(s) >= 4，决定是否进入这个处理分支。
        s = s.zfill(6) # 设置 s，保存后续处理需要使用的值。
        return f"{s[:2]}:{s[2:4]}"  # 返回当前函数的处理结果或页面要渲染的结构。
    return s  # 返回当前函数的处理结果或页面要渲染的结构。


async def collect_fried_data(date: str) -> int:  # 定义 collect_fried_data 函数，把这段可复用处理逻辑集中封装。
    collector = FriedCollector() # 设置 collector，保存后续处理需要使用的值。
    return await collector.collect(date)  # 返回当前函数的处理结果或页面要渲染的结构。
