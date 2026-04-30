"""
文件说明：每日市场概况采集器。
作用：负责从外部数据源抓取或解析原始数据，供同步流程写入数据库。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import logging  # 导入依赖模块或业务对象，供后续代码使用。
import math  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime, timedelta  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Any  # 导入依赖模块或业务对象，供后续代码使用。

import akshare as ak  # 导入依赖模块或业务对象，供后续代码使用。
import pandas as pd  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, delete  # 导入依赖模块或业务对象，供后续代码使用。

from app.collectors.base import BaseCollector  # 导入依赖模块或业务对象，供后续代码使用。
from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import DailyMarket  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("collector.market") # 设置 logger，保存后续处理需要使用的值。

CN_DATE = "\u65e5\u671f" # 设置 CN_DATE，保存后续处理需要使用的值。
CN_CLOSE = "\u6536\u76d8" # 设置 CN_CLOSE，保存后续处理需要使用的值。
CN_PCT_CHG = "\u6da8\u8dcc\u5e45" # 设置 CN_PCT_CHG，保存后续处理需要使用的值。
CN_AMOUNT = "\u6210\u4ea4\u989d" # 设置 CN_AMOUNT，保存后续处理需要使用的值。
CN_NET_TRADE_BUY = "\u5f53\u65e5\u6210\u4ea4\u51c0\u4e70\u989d" # 设置 CN_NET_TRADE_BUY，保存后续处理需要使用的值。
CN_NET_BUY = "\u5f53\u65e5\u51c0\u4e70\u989d" # 设置 CN_NET_BUY，保存后续处理需要使用的值。
CN_NET_INFLOW = "\u8d44\u91d1\u51c0\u6d41\u5165" # 设置 CN_NET_INFLOW，保存后续处理需要使用的值。
CN_STAT_DAY = "\u4ea4\u6613\u65e5" # 设置 CN_STAT_DAY，保存后续处理需要使用的值。
CN_FLOW_DIR = "\u8d44\u91d1\u65b9\u5411" # 设置 CN_FLOW_DIR，保存后续处理需要使用的值。
CN_NORTH = "\u5317\u5411" # 设置 CN_NORTH，保存后续处理需要使用的值。
CN_NORTH_SYMBOL = "\u5317\u5411\u8d44\u91d1" # 设置 CN_NORTH_SYMBOL，保存后续处理需要使用的值。
CN_SH_LINK = "\u6caa\u80a1\u901a" # 设置 CN_SH_LINK，保存后续处理需要使用的值。
CN_SZ_LINK = "\u6df1\u80a1\u901a" # 设置 CN_SZ_LINK，保存后续处理需要使用的值。
CN_UP = "\u4e0a\u6da8" # 设置 CN_UP，保存后续处理需要使用的值。
CN_DOWN = "\u4e0b\u8dcc" # 设置 CN_DOWN，保存后续处理需要使用的值。
CN_FLAT = "\u5e73\u76d8" # 设置 CN_FLAT，保存后续处理需要使用的值。
CN_STAT_DATE = "\u7edf\u8ba1\u65e5\u671f" # 设置 CN_STAT_DATE，保存后续处理需要使用的值。
CN_ITEM = "\u6307\u6807" # 设置 CN_ITEM，保存后续处理需要使用的值。
CN_VALUE = "\u6570\u503c" # 设置 CN_VALUE，保存后续处理需要使用的值。
CN_MAIN_NET_INFLOW = "\u4e3b\u529b\u51c0\u6d41\u5165-\u51c0\u989d" # 设置 CN_MAIN_NET_INFLOW，保存后续处理需要使用的值。


def _safe_float(val: Any, default: float = 0.0) -> float:  # 定义 _safe_float 函数，把这段可复用处理逻辑集中封装。
    if val is None:  # 判断 val is None，决定是否进入这个处理分支。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        f = float(val) # 设置 f，保存后续处理需要使用的值。
        return default if (math.isnan(f) or math.isinf(f)) else f  # 返回当前函数的处理结果或页面要渲染的结构。
    except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。


def _norm_flow_unit(val: float) -> float:  # 定义 _norm_flow_unit 函数，把这段可复用处理逻辑集中封装。
    # Some sources are in 10k CNY. Convert to 100M CNY (yi) when needed.
    if abs(val) > 10000:  # 判断 abs(val) > 10000，决定是否进入这个处理分支。
        return val / 10000  # 返回当前函数的处理结果或页面要渲染的结构。
    return val  # 返回当前函数的处理结果或页面要渲染的结构。


def _coerce_date_str(value: Any) -> str:  # 定义 _coerce_date_str 函数，把这段可复用处理逻辑集中封装。
    if value is None:  # 判断 value is None，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return pd.to_datetime(value).strftime("%Y-%m-%d")  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return str(value).strip()  # 返回当前函数的处理结果或页面要渲染的结构。


class MarketCollector(BaseCollector):  # 定义 MarketCollector 类，用来描述数据模型、配置或业务对象。
    async def collect(self, date: str) -> int:  # 定义 collect 函数，把这段可复用处理逻辑集中封装。
        logger.info("[market] collect start date=%s", date)  # 记录运行日志，用于观察流程状态和排查问题。

        sh_close, sh_change, sh_amount = await self._get_index("sh000001", date) # 等待异步调用完成，再继续处理返回数据。
        sz_close, sz_change, sz_amount = await self._get_index("sz399001", date) # 等待异步调用完成，再继续处理返回数据。
        cy_close, cy_change, _ = await self._get_index("sz399006", date) # 等待异步调用完成，再继续处理返回数据。

        raw_total = _safe_float(sh_amount) + _safe_float(sz_amount) # 设置 raw_total，保存后续处理需要使用的值。
        total_amount = round(raw_total / 1e8, 2) if raw_total > 1e6 else round(raw_total, 2) # 设置 total_amount，保存后续处理需要使用的值。

        north_flow = round(_safe_float(await self._get_north_flow(date)), 2) # 设置 north_flow，保存后续处理需要使用的值。
        up_count, down_count, flat_count = await self._get_market_activity(date) # 等待异步调用完成，再继续处理返回数据。
        limit_down_count = await self._get_limit_down_count(date.replace("-", "")) # 设置 limit_down_count，保存后续处理需要使用的值。

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S") # 设置 now_str，保存后续处理需要使用的值。
        market = DailyMarket( # 设置 market，保存后续处理需要使用的值。
            date=date, # 设置 date，保存后续处理需要使用的值。
            sh_index=sh_close, # 设置 sh_index，保存后续处理需要使用的值。
            sz_index=sz_close, # 设置 sz_index，保存后续处理需要使用的值。
            cy_index=cy_close, # 设置 cy_index，保存后续处理需要使用的值。
            sh_change=sh_change, # 设置 sh_change，保存后续处理需要使用的值。
            sz_change=sz_change, # 设置 sz_change，保存后续处理需要使用的值。
            cy_change=cy_change, # 设置 cy_change，保存后续处理需要使用的值。
            north_flow=north_flow, # 设置 north_flow，保存后续处理需要使用的值。
            total_amount=total_amount, # 设置 total_amount，保存后续处理需要使用的值。
            up_count=up_count, # 设置 up_count，保存后续处理需要使用的值。
            down_count=down_count, # 设置 down_count，保存后续处理需要使用的值。
            flat_count=flat_count, # 设置 flat_count，保存后续处理需要使用的值。
            limit_up_count=0, # 设置 limit_up_count，保存后续处理需要使用的值。
            limit_down_count=limit_down_count, # 设置 limit_down_count，保存后续处理需要使用的值。
            sentiment_score=0, # 设置 sentiment_score，保存后续处理需要使用的值。
            yesterday_score=0, # 设置 yesterday_score，保存后续处理需要使用的值。
            fried_rate=0.0, # 设置 fried_rate，保存后续处理需要使用的值。
            yesterday_premium=0.0, # 设置 yesterday_premium，保存后续处理需要使用的值。
            cycle_phase="", # 设置 cycle_phase，保存后续处理需要使用的值。
            created_at=now_str, # 设置 created_at，保存后续处理需要使用的值。
            yd_total_count=0, # 设置 yd_total_count，保存后续处理需要使用的值。
            yd_avg_pct=0.0, # 设置 yd_avg_pct，保存后续处理需要使用的值。
            yd_success_rate=0.0, # 设置 yd_success_rate，保存后续处理需要使用的值。
            yd_fail_rate=0.0, # 设置 yd_fail_rate，保存后续处理需要使用的值。
            yd_green_rate=0.0, # 设置 yd_green_rate，保存后续处理需要使用的值。
            yd_profit_effect="Neutral", # 设置 yd_profit_effect，保存后续处理需要使用的值。
        )

        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            session.exec(delete(DailyMarket).where(DailyMarket.date == date))  # 执行数据库查询，读取后续接口或计算需要的数据。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
            session.add(market)  # 把数据对象加入数据库会话，准备后续提交保存。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

        logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
            "[market] done date=%s SH=%.2f(%+.2f%%) SZ=%.2f(%+.2f%%) CY=%.2f(%+.2f%%) north=%.2fyi amount=%.2fyi", # 调用这行代码对应的处理能力，推进当前业务流程。
            date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            sh_close, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            sh_change, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            sz_close, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            sz_change, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            cy_close, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            cy_change, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            north_flow, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            total_amount, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        return 1  # 返回当前函数的处理结果或页面要渲染的结构。

    async def _get_index(self, symbol: str, date: str) -> tuple[float, float, float]:  # 定义 _get_index 函数，把这段可复用处理逻辑集中封装。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            # Prefer Sina source for index OHLCV; EastMoney endpoint is unstable
            # under some local proxy/network settings and can block same-day sync.
            df = await self.throttled_request( # 设置 df，保存后续处理需要使用的值。
                ak.stock_zh_index_daily, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                symbol=symbol, # 设置 symbol，保存后续处理需要使用的值。
            )
            if df is None or df.empty:  # 判断 df is None or df.empty，决定是否进入这个处理分支。
                logger.warning("[market] index empty symbol=%s", symbol)  # 记录运行日志，用于观察流程状态和排查问题。
                return 0.0, 0.0, 0.0  # 返回当前函数的处理结果或页面要渲染的结构。

            date_col = self._find_col(df, [CN_DATE, "date"]) # 设置 date_col，保存后续处理需要使用的值。
            close_col = self._find_col(df, [CN_CLOSE, "close"]) # 设置 close_col，保存后续处理需要使用的值。
            change_col = self._find_col(df, [CN_PCT_CHG, "pct_chg"]) # 设置 change_col，保存后续处理需要使用的值。
            # Sina index feed commonly uses `volume`; keep amount fallback for compatibility.
            amount_col = self._find_col(df, [CN_AMOUNT, "amount", "volume"]) # 设置 amount_col，保存后续处理需要使用的值。
            if not close_col:  # 判断 not close_col，决定是否进入这个处理分支。
                logger.warning("[market] index close column missing symbol=%s cols=%s", symbol, list(df.columns))  # 记录运行日志，用于观察流程状态和排查问题。
                return 0.0, 0.0, 0.0  # 返回当前函数的处理结果或页面要渲染的结构。

            work_df = df.copy() # 设置 work_df，保存后续处理需要使用的值。
            if date_col:  # 判断 date_col，决定是否进入这个处理分支。
                work_df[date_col] = pd.to_datetime( # 调用这行代码对应的处理能力，推进当前业务流程。
                    work_df[date_col], errors="coerce" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                ).dt.strftime("%Y-%m-%d") # 调用这行代码对应的处理能力，推进当前业务流程。
                exact = work_df[work_df[date_col] == date] # 执行当前语句，完成该位置对应的数据处理或流程控制。
                if exact.empty:  # 判断 exact.empty，决定是否进入这个处理分支。
                    logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                        "[market] index date mismatch symbol=%s request=%s latest=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        symbol, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        work_df[date_col].dropna().iloc[-1] if not work_df.empty else "", # 调用这行代码对应的处理能力，推进当前业务流程。
                    )
                    return 0.0, 0.0, 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
                else:  # 处理上一个条件不成立时的备用逻辑。
                    row_idx = exact.index[-1] # 设置 row_idx，保存后续处理需要使用的值。
            else:  # 处理上一个条件不成立时的备用逻辑。
                row_idx = work_df.index[-1] # 设置 row_idx，保存后续处理需要使用的值。

            row = work_df.loc[row_idx] # 设置 row，保存后续处理需要使用的值。
            close = _safe_float(row.get(close_col, 0.0)) # 设置 close，保存后续处理需要使用的值。
            amount = _safe_float(row.get(amount_col, 0.0)) if amount_col else 0.0 # 设置 amount，保存后续处理需要使用的值。

            if change_col:  # 判断 change_col，决定是否进入这个处理分支。
                change = _safe_float(row.get(change_col, 0.0)) # 设置 change，保存后续处理需要使用的值。
            else:  # 处理上一个条件不成立时的备用逻辑。
                change = 0.0 # 设置 change，保存后续处理需要使用的值。

            # Derive pct-change when upstream does not expose it.
            if not change_col:  # 判断 not change_col，决定是否进入这个处理分支。
                prev_rows = work_df[work_df.index < row_idx] # 设置 prev_rows，保存后续处理需要使用的值。
                prev_close = _safe_float(prev_rows.iloc[-1].get(close_col, 0.0)) if not prev_rows.empty else 0.0 # 设置 prev_close，保存后续处理需要使用的值。
                if prev_close > 0:  # 判断 prev_close > 0，决定是否进入这个处理分支。
                    change = (close / prev_close - 1.0) * 100 # 设置 change，保存后续处理需要使用的值。

            return round(close, 2), round(change, 2), amount  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.error("[market] get index failed symbol=%s error=%s", symbol, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            raise # 执行当前语句，完成该位置对应的数据处理或流程控制。

    async def _north_from_hist_symbol(self, symbol: str, date: str) -> float | None:  # 定义 _north_from_hist_symbol 函数，把这段可复用处理逻辑集中封装。
        df = await self.throttled_request(ak.stock_hsgt_hist_em, symbol=symbol) # 设置 df，保存后续处理需要使用的值。
        if df is None or df.empty:  # 判断 df is None or df.empty，决定是否进入这个处理分支。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。

        date_col = self._find_col(df, [CN_DATE, "date"]) # 设置 date_col，保存后续处理需要使用的值。
        net_col = self._find_col( # 设置 net_col，保存后续处理需要使用的值。
            df, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            [CN_NET_TRADE_BUY, CN_NET_BUY, CN_NET_INFLOW, "\u6210\u4ea4\u51c0\u4e70\u989d", "net_buy"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        if not date_col or not net_col:  # 判断 not date_col or not net_col，决定是否进入这个处理分支。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。

        work = df.copy() # 设置 work，保存后续处理需要使用的值。
        work[date_col] = work[date_col].apply(_coerce_date_str) # 调用这行代码对应的处理能力，推进当前业务流程。
        row = work[work[date_col] == date] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if row.empty:  # 判断 row.empty，决定是否进入这个处理分支。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。

        value = _safe_float(row.iloc[-1].get(net_col)) # 设置 value，保存后续处理需要使用的值。
        if value == 0.0:  # 判断 value == 0.0，决定是否进入这个处理分支。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。
        return _norm_flow_unit(value)  # 返回当前函数的处理结果或页面要渲染的结构。

    async def _north_from_summary(self, date: str) -> float | None:  # 定义 _north_from_summary 函数，把这段可复用处理逻辑集中封装。
        df = await self.throttled_request(ak.stock_hsgt_fund_flow_summary_em) # 设置 df，保存后续处理需要使用的值。
        if df is None or df.empty:  # 判断 df is None or df.empty，决定是否进入这个处理分支。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。

        date_col = self._find_col(df, [CN_STAT_DAY, CN_DATE, "date"]) # 设置 date_col，保存后续处理需要使用的值。
        flow_col = self._find_col(df, [CN_FLOW_DIR, "flow_dir"]) # 设置 flow_col，保存后续处理需要使用的值。
        board_col = self._find_col(df, ["\u677f\u5757", "board"]) # 设置 board_col，保存后续处理需要使用的值。
        net_col = self._find_col(df, [CN_NET_TRADE_BUY, CN_NET_INFLOW, CN_NET_BUY, "net_buy"]) # 设置 net_col，保存后续处理需要使用的值。
        if not date_col or not net_col:  # 判断 not date_col or not net_col，决定是否进入这个处理分支。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。

        work = df.copy() # 设置 work，保存后续处理需要使用的值。
        work[date_col] = work[date_col].apply(_coerce_date_str) # 调用这行代码对应的处理能力，推进当前业务流程。
        work = work[work[date_col] == date] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if work.empty:  # 判断 work.empty，决定是否进入这个处理分支。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。

        if flow_col and CN_NORTH in set(work[flow_col].astype(str)):  # 判断 flow_col and CN_NORTH in set(work[flow_col].astype(str))，决定是否进入这个处理分支。
            work = work[work[flow_col].astype(str) == CN_NORTH] # 调用这行代码对应的处理能力，推进当前业务流程。
        elif board_col:  # 判断 board_col，决定是否进入这个处理分支。
            work = work[work[board_col].astype(str).isin([CN_SH_LINK, CN_SZ_LINK])] # 设置 work，保存后续处理需要使用的值。

        if work.empty:  # 判断 work.empty，决定是否进入这个处理分支。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。

        total = float(work[net_col].fillna(0).map(_safe_float).sum()) # 设置 total，保存后续处理需要使用的值。
        if total == 0.0:  # 判断 total == 0.0，决定是否进入这个处理分支。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。
        return _norm_flow_unit(total)  # 返回当前函数的处理结果或页面要渲染的结构。

    async def _main_flow_fallback(self, date: str) -> float | None:  # 定义 _main_flow_fallback 函数，把这段可复用处理逻辑集中封装。
        """Fallback proxy when northbound net flow source is unavailable.

        Uses A-share main-force net inflow (converted to 亿) as a stable, non-zero # 执行当前语句，完成该位置对应的数据处理或流程控制。
        market-flow proxy for daily dashboard continuity. # 执行当前语句，完成该位置对应的数据处理或流程控制。
        """
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            df = await self.throttled_request(ak.stock_market_fund_flow) # 设置 df，保存后续处理需要使用的值。
            if df is None or df.empty:  # 判断 df is None or df.empty，决定是否进入这个处理分支。
                return None  # 返回当前函数的处理结果或页面要渲染的结构。

            date_col = self._find_col(df, [CN_DATE, "date"]) # 设置 date_col，保存后续处理需要使用的值。
            main_col = self._find_col(df, [CN_MAIN_NET_INFLOW, "主力净流入", "main_net_inflow"]) # 设置 main_col，保存后续处理需要使用的值。
            if not date_col or not main_col:  # 判断 not date_col or not main_col，决定是否进入这个处理分支。
                return None  # 返回当前函数的处理结果或页面要渲染的结构。

            work = df.copy() # 设置 work，保存后续处理需要使用的值。
            work[date_col] = work[date_col].apply(_coerce_date_str) # 调用这行代码对应的处理能力，推进当前业务流程。
            row = work[work[date_col] == date] # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if row.empty:  # 判断 row.empty，决定是否进入这个处理分支。
                return None  # 返回当前函数的处理结果或页面要渲染的结构。

            value = _safe_float(row.iloc[-1].get(main_col)) # 设置 value，保存后续处理需要使用的值。
            if value == 0.0:  # 判断 value == 0.0，决定是否进入这个处理分支。
                return None  # 返回当前函数的处理结果或页面要渲染的结构。
            return round(value / 1e8, 2)  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("[market] main-flow fallback failed date=%s error=%s", date, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。

    async def _get_north_flow(self, date: str) -> float:  # 定义 _get_north_flow 函数，把这段可复用处理逻辑集中封装。
        """Return northbound net flow in yi (100M CNY)."""
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            direct = await self._north_from_hist_symbol(CN_NORTH_SYMBOL, date) # 设置 direct，保存后续处理需要使用的值。
            if direct is not None:  # 判断 direct is not None，决定是否进入这个处理分支。
                return round(direct, 2)  # 返回当前函数的处理结果或页面要渲染的结构。

            sh_val = await self._north_from_hist_symbol(CN_SH_LINK, date) # 设置 sh_val，保存后续处理需要使用的值。
            sz_val = await self._north_from_hist_symbol(CN_SZ_LINK, date) # 设置 sz_val，保存后续处理需要使用的值。
            if sh_val is not None and sz_val is not None:  # 判断 sh_val is not None and sz_val is not None，决定是否进入这个处理分支。
                return round(sh_val + sz_val, 2)  # 返回当前函数的处理结果或页面要渲染的结构。

            summary_val = await self._north_from_summary(date) # 设置 summary_val，保存后续处理需要使用的值。
            if summary_val is not None:  # 判断 summary_val is not None，决定是否进入这个处理分支。
                return round(summary_val, 2)  # 返回当前函数的处理结果或页面要渲染的结构。

            fallback_val = await self._main_flow_fallback(date) # 设置 fallback_val，保存后续处理需要使用的值。
            if fallback_val is not None:  # 判断 fallback_val is not None，决定是否进入这个处理分支。
                logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                    "[market] north flow unavailable, use main-flow proxy date=%s value=%.2fyi", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    fallback_val, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                )
                return fallback_val  # 返回当前函数的处理结果或页面要渲染的结构。

            return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("[market] get north flow failed date=%s error=%s", date, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。

    async def _get_market_activity(self, date: str) -> tuple[int, int, int]:  # 定义 _get_market_activity 函数，把这段可复用处理逻辑集中封装。
        """
        stock_market_activity_legu returns latest snapshot only. # 执行当前语句，完成该位置对应的数据处理或流程控制。
        If the stat date is not target date, keep counts as zero for history replay. # 执行当前语句，完成该位置对应的数据处理或流程控制。
        """
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            df = await self.throttled_request(ak.stock_market_activity_legu) # 设置 df，保存后续处理需要使用的值。
            if df is None or df.empty:  # 判断 df is None or df.empty，决定是否进入这个处理分支。
                return 0, 0, 0  # 返回当前函数的处理结果或页面要渲染的结构。

            item_col = self._find_col(df, [CN_ITEM, "item"]) # 设置 item_col，保存后续处理需要使用的值。
            value_col = self._find_col(df, [CN_VALUE, "value"]) # 设置 value_col，保存后续处理需要使用的值。
            if not item_col or not value_col:  # 判断 not item_col or not value_col，决定是否进入这个处理分支。
                logger.warning("[market] activity columns mismatch: %s", list(df.columns))  # 记录运行日志，用于观察流程状态和排查问题。
                return 0, 0, 0  # 返回当前函数的处理结果或页面要渲染的结构。

            data_map: dict[str, Any] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for _, row in df.iterrows():  # 遍历数据集合，逐项执行同一套处理逻辑。
                key = str(row.get(item_col, "")).strip() # 设置 key，保存后续处理需要使用的值。
                if key:  # 判断 key，决定是否进入这个处理分支。
                    data_map[key] = row.get(value_col) # 调用这行代码对应的处理能力，推进当前业务流程。

            stat_date = _coerce_date_str(data_map.get(CN_STAT_DATE, "")) # 设置 stat_date，保存后续处理需要使用的值。
            if stat_date and stat_date != date:  # 判断 stat_date and stat_date != date，决定是否进入这个处理分支。
                logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
                    "[market] activity date mismatch stat=%s request=%s, set to zero", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    stat_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                )
                return 0, 0, 0  # 返回当前函数的处理结果或页面要渲染的结构。

            up = int(_safe_float(data_map.get(CN_UP, 0))) # 设置 up，保存后续处理需要使用的值。
            down = int(_safe_float(data_map.get(CN_DOWN, 0))) # 设置 down，保存后续处理需要使用的值。
            flat = int(_safe_float(data_map.get(CN_FLAT, 0))) # 设置 flat，保存后续处理需要使用的值。
            return up, down, flat  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("[market] get market activity failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。
            return 0, 0, 0  # 返回当前函数的处理结果或页面要渲染的结构。

    async def _get_limit_down_count(self, date_nodash: str) -> int:  # 定义 _get_limit_down_count 函数，把这段可复用处理逻辑集中封装。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            df = await self.throttled_request(ak.stock_zt_pool_dtgc_em, date=date_nodash) # 设置 df，保存后续处理需要使用的值。
            if df is None or df.empty:  # 判断 df is None or df.empty，决定是否进入这个处理分支。
                return 0  # 返回当前函数的处理结果或页面要渲染的结构。
            return int(len(df))  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("[market] get limit-down count failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。
            return 0  # 返回当前函数的处理结果或页面要渲染的结构。

    @staticmethod # 给下面的函数或类添加框架约定的额外能力。
    def _find_col(df: pd.DataFrame, candidates: list[str]) -> str | None:  # 定义 _find_col 函数，把这段可复用处理逻辑集中封装。
        for name in candidates:  # 遍历数据集合，逐项执行同一套处理逻辑。
            if name in df.columns:  # 判断 name in df.columns，决定是否进入这个处理分支。
                return name  # 返回当前函数的处理结果或页面要渲染的结构。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。


async def collect_market_data(date: str) -> int:  # 定义 collect_market_data 函数，把这段可复用处理逻辑集中封装。
    collector = MarketCollector() # 设置 collector，保存后续处理需要使用的值。
    return await collector.collect(date)  # 返回当前函数的处理结果或页面要渲染的结构。
