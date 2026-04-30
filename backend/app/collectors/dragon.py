"""
文件说明：龙虎榜个股与席位采集器。
作用：负责从外部数据源抓取或解析原始数据，供同步流程写入数据库。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。
from collections import defaultdict  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Any  # 导入依赖模块或业务对象，供后续代码使用。

import akshare as ak  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, delete, select  # 导入依赖模块或业务对象，供后续代码使用。

from app.collectors.base import BaseCollector  # 导入依赖模块或业务对象，供后续代码使用。
from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import DragonSeat, DragonTiger  # 导入依赖模块或业务对象，供后续代码使用。
from app.services.eastmoney_lhb import fetch_lhb_detail_overview  # 导入依赖模块或业务对象，供后续代码使用。
from app.services.tdx_yzlhb import fetch_daily_yzlhb_rows, fetch_stock_yybxq_rows  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("collector.dragon") # 设置 logger，保存后续处理需要使用的值。

DAY3_REASON_KEYWORDS: tuple[str, ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "连续三个交易日", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "连续3个交易日", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "三个交易日", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "3个交易日", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)

GENERIC_YZ_LABELS: set[str] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "--", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "-", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "游资", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "未知", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "未匹配", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "none", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "null", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "nan", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}


def _safe_float(value: Any, default: float = 0.0) -> float:  # 定义 _safe_float 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        if value is None:  # 判断 value is None，决定是否进入这个处理分支。
            return default  # 返回当前函数的处理结果或页面要渲染的结构。
        text = str(value).replace(",", "").strip() # 设置 text，保存后续处理需要使用的值。
        if text in {"", "--", "null", "None", "nan", "NaN"}:  # 判断 text in {"", "--", "null", "None", "nan", "NaN"}，决定是否进入这个处理分支。
            return default  # 返回当前函数的处理结果或页面要渲染的结构。
        return float(text)  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。


def _compact_text(value: Any) -> str:  # 定义 _compact_text 函数，把这段可复用处理逻辑集中封装。
    return re.sub(r"\s+", "", str(value or "")).strip()  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_twang_label(value: Any) -> bool:  # 定义 _is_twang_label 函数，把这段可复用处理逻辑集中封装。
    compact = _compact_text(value) # 设置 compact，保存后续处理需要使用的值。
    if not compact:  # 判断 not compact，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if re.search(r"[tｔＴ]\s*王", compact, re.IGNORECASE):  # 判断 re.search(r"[tｔＴ]\s*王", compact, re.IGNORECASE)，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    return "t王" in compact.lower()  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_code(value: Any) -> str:  # 定义 _normalize_code 函数，把这段可复用处理逻辑集中封装。
    text = str(value or "").strip() # 设置 text，保存后续处理需要使用的值。
    if text.isdigit():  # 判断 text.isdigit()，决定是否进入这个处理分支。
        return text.zfill(6)  # 返回当前函数的处理结果或页面要渲染的结构。
    return text  # 返回当前函数的处理结果或页面要渲染的结构。


def _detect_period_from_reason(reason: Any) -> str:  # 定义 _detect_period_from_reason 函数，把这段可复用处理逻辑集中封装。
    text = str(reason or "") # 设置 text，保存后续处理需要使用的值。
    for keyword in DAY3_REASON_KEYWORDS:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if keyword in text:  # 判断 keyword in text，决定是否进入这个处理分支。
            return "day3"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "day1"  # 返回当前函数的处理结果或页面要渲染的结构。


def _classify_seat_category(seat_name: str, tag_text: str = "") -> str:  # 定义 _classify_seat_category 函数，把这段可复用处理逻辑集中封装。
    text = _compact_text(seat_name) # 设置 text，保存后续处理需要使用的值。
    tag_value = str(tag_text or "").strip() # 设置 tag_value，保存后续处理需要使用的值。
    tag_compact = _compact_text(tag_value) # 设置 tag_compact，保存后续处理需要使用的值。

    if "深股通" in text or "沪股通" in text:  # 判断 "深股通" in text or "沪股通" in text，决定是否进入这个处理分支。
        return "外资"  # 返回当前函数的处理结果或页面要渲染的结构。
    if "机构专用" in text or text == "机构" or "机构" == tag_value:  # 判断 "机构专用" in text or text == "机构" or "机构" == tag_value，决定是否进入这个处理分支。
        return "机构"  # 返回当前函数的处理结果或页面要渲染的结构。
    if text in {"中小投资者", "其他自然人"}:  # 判断 text in {"中小投资者", "其他自然人"}，决定是否进入这个处理分支。
        return "散户"  # 返回当前函数的处理结果或页面要渲染的结构。
    if _is_twang_label(text) or _is_twang_label(tag_compact):  # 判断 _is_twang_label(text) or _is_twang_label(tag_compact)，决定是否进入这个处理分支。
        return "散户"  # 返回当前函数的处理结果或页面要渲染的结构。
    if "量化" in text or "量化" in tag_value:  # 判断 "量化" in text or "量化" in tag_value，决定是否进入这个处理分支。
        return "量化"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "游资"  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_yz_label(value: Any) -> str:  # 定义 _normalize_yz_label 函数，把这段可复用处理逻辑集中封装。
    text = str(value or "").strip() # 设置 text，保存后续处理需要使用的值。
    if text.lower() in GENERIC_YZ_LABELS:  # 判断 text.lower() in GENERIC_YZ_LABELS，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    if text in {"深股通专用", "沪股通专用"}:  # 判断 text in {"深股通专用", "沪股通专用"}，决定是否进入这个处理分支。
        return "外资"  # 返回当前函数的处理结果或页面要渲染的结构。
    if text == "机构专用":  # 判断 text == "机构专用"，决定是否进入这个处理分支。
        return "机构"  # 返回当前函数的处理结果或页面要渲染的结构。
    compact = _compact_text(text) # 设置 compact，保存后续处理需要使用的值。
    if _is_twang_label(compact):  # 判断 _is_twang_label(compact)，决定是否进入这个处理分支。
        return "T王"  # 返回当前函数的处理结果或页面要渲染的结构。
    return text  # 返回当前函数的处理结果或页面要渲染的结构。


def _resolve_display_tag(seat_name: str, yz_label: str) -> str:  # 定义 _resolve_display_tag 函数，把这段可复用处理逻辑集中封装。
    alias = _normalize_yz_label(yz_label) # 设置 alias，保存后续处理需要使用的值。
    category = _classify_seat_category(seat_name, alias) # 设置 category，保存后续处理需要使用的值。

    # Keep explicit "T王" for UI marker; downstream stats still classify it as retail.
    if _is_twang_label(alias):  # 判断 _is_twang_label(alias)，决定是否进入这个处理分支。
        return "T王"  # 返回当前函数的处理结果或页面要渲染的结构。

    if category in {"外资", "机构", "散户"}:  # 判断 category in {"外资", "机构", "散户"}，决定是否进入这个处理分支。
        return category  # 返回当前函数的处理结果或页面要渲染的结构。
    if category == "量化":  # 判断 category == "量化"，决定是否进入这个处理分支。
        if alias and "量化" in alias:  # 判断 alias and "量化" in alias，决定是否进入这个处理分支。
            return alias  # 返回当前函数的处理结果或页面要渲染的结构。
        return "量化"  # 返回当前函数的处理结果或页面要渲染的结构。
    if alias and alias not in {"外资", "机构", "散户", "量化"}:  # 判断 alias and alias not in {"外资", "机构", "散户", "量化"}，决定是否进入这个处理分支。
        return alias  # 返回当前函数的处理结果或页面要渲染的结构。
    return ""  # 返回当前函数的处理结果或页面要渲染的结构。


def _period_from_sblx(value: Any) -> str:  # 定义 _period_from_sblx 函数，把这段可复用处理逻辑集中封装。
    text = str(value or "").strip().lower() # 设置 text，保存后续处理需要使用的值。
    if "3" in text:  # 判断 "3" in text，决定是否进入这个处理分支。
        return "day3"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "day1"  # 返回当前函数的处理结果或页面要渲染的结构。


class DragonCollector(BaseCollector):  # 定义 DragonCollector 类，用来描述数据模型、配置或业务对象。
    def __init__(self) -> None:  # 定义 __init__ 函数，把这段可复用处理逻辑集中封装。
        super().__init__() # 调用这行代码对应的处理能力，推进当前业务流程。
        self._tdx_stock_cache: dict[tuple[str, str], list[dict[str, Any]]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
        self._daily_alias_cache: dict[str, tuple[dict[tuple[str, str], str], dict[str, str]]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。

    async def collect(self, date: str) -> int:  # 定义 collect 函数，把这段可复用处理逻辑集中封装。
        date_nodash = date.replace("-", "") # 设置 date_nodash，保存后续处理需要使用的值。
        logger.info("[dragon] collect start date=%s", date)  # 记录运行日志，用于观察流程状态和排查问题。

        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            df = await self.throttled_request( # 设置 df，保存后续处理需要使用的值。
                fetch_lhb_detail_overview, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                start_date=date_nodash, # 设置 start_date，保存后续处理需要使用的值。
                end_date=date_nodash, # 设置 end_date，保存后续处理需要使用的值。
            )
        except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.exception("[dragon] fetch overview failed date=%s", date)  # 记录运行日志，用于观察流程状态和排查问题。
            raise # 执行当前语句，完成该位置对应的数据处理或流程控制。

        if df is None or df.empty:  # 判断 df is None or df.empty，决定是否进入这个处理分支。
            logger.info("[dragon] no data date=%s", date)  # 记录运行日志，用于观察流程状态和排查问题。
            self._clean_old(date) # 调用这行代码对应的处理能力，推进当前业务流程。
            return 0  # 返回当前函数的处理结果或页面要渲染的结构。

        overview_map = self._build_overview_map(df) # 设置 overview_map，保存后续处理需要使用的值。
        if not overview_map:  # 判断 not overview_map，决定是否进入这个处理分支。
            logger.info("[dragon] no valid rows after normalize date=%s", date)  # 记录运行日志，用于观察流程状态和排查问题。
            self._clean_old(date) # 调用这行代码对应的处理能力，推进当前业务流程。
            return 0  # 返回当前函数的处理结果或页面要渲染的结构。

        self._clean_old(date) # 调用这行代码对应的处理能力，推进当前业务流程。

        processed = 0 # 设置 processed，保存后续处理需要使用的值。
        for code, period_rows in overview_map.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
            buy_rows = await self._get_seat_rows(code, date, date_nodash, "买入") # 设置 buy_rows，保存后续处理需要使用的值。
            sell_rows = await self._get_seat_rows(code, date, date_nodash, "卖出") # 设置 sell_rows，保存后续处理需要使用的值。

            buy_by_period = self._split_and_normalize_seats(buy_rows) # 设置 buy_by_period，保存后续处理需要使用的值。
            sell_by_period = self._split_and_normalize_seats(sell_rows) # 设置 sell_by_period，保存后续处理需要使用的值。

            for period in ("day1", "day3"):  # 遍历数据集合，逐项执行同一套处理逻辑。
                summary = period_rows.get(period) # 设置 summary，保存后续处理需要使用的值。
                if not summary:  # 判断 not summary，决定是否进入这个处理分支。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

                buy_seats = list(buy_by_period.get(period, [])) # 设置 buy_seats，保存后续处理需要使用的值。
                sell_seats = list(sell_by_period.get(period, [])) # 设置 sell_seats，保存后续处理需要使用的值。

                if not buy_seats and not sell_seats:  # 判断 not buy_seats and not sell_seats，决定是否进入这个处理分支。
                    # Keep a visible row even when period mapping is sparse.
                    buy_seats = list(buy_by_period.get("day1", [])) # 设置 buy_seats，保存后续处理需要使用的值。
                    sell_seats = list(sell_by_period.get("day1", [])) # 设置 sell_seats，保存后续处理需要使用的值。

                all_seats = [ # 设置 all_seats，保存后续处理需要使用的值。
                    {"name": seat["name"], "amount": seat["amount"], "tag": seat["tag"]} # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    for seat in (buy_seats + sell_seats)  # 遍历数据集合，逐项执行同一套处理逻辑。
                ]
                composition = self._calc_composition(all_seats) # 设置 composition，保存后续处理需要使用的值。
                dragon_type = self._calc_type(buy_seats + sell_seats) # 设置 dragon_type，保存后续处理需要使用的值。
                score = self._calc_score(composition) # 设置 score，保存后续处理需要使用的值。

                dragon = DragonTiger( # 设置 dragon，保存后续处理需要使用的值。
                    date=date, # 设置 date，保存后续处理需要使用的值。
                    code=code, # 设置 code，保存后续处理需要使用的值。
                    name=str(summary.get("name") or "").strip(), # 设置 name，保存后续处理需要使用的值。
                    price=str(summary.get("price") or ""), # 设置 price，保存后续处理需要使用的值。
                    limit_pct=round(_safe_float(summary.get("limit_pct", 0.0)), 2), # 设置 limit_pct，保存后续处理需要使用的值。
                    reason=str(summary.get("reason") or ""), # 设置 reason，保存后续处理需要使用的值。
                    net_amount=_safe_float(summary.get("net_amount", 0.0)), # 设置 net_amount，保存后续处理需要使用的值。
                    type=dragon_type, # 设置 type，保存后续处理需要使用的值。
                    score=score, # 设置 score，保存后续处理需要使用的值。
                    composition=json.dumps(composition, ensure_ascii=False), # 设置 composition，保存后续处理需要使用的值。
                )

                with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
                    session.add(dragon)  # 把数据对象加入数据库会话，准备后续提交保存。
                    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
                    session.refresh(dragon) # 调用这行代码对应的处理能力，推进当前业务流程。

                    for seat in buy_seats:  # 遍历数据集合，逐项执行同一套处理逻辑。
                        session.add(  # 把数据对象加入数据库会话，准备后续提交保存。
                            DragonSeat( # 调用这行代码对应的处理能力，推进当前业务流程。
                                dragon_id=dragon.id, # 设置 dragon_id，保存后续处理需要使用的值。
                                period=period, # 设置 period，保存后续处理需要使用的值。
                                direction="buy", # 设置 direction，保存后续处理需要使用的值。
                                seat_name=str(seat["name"]), # 设置 seat_name，保存后续处理需要使用的值。
                                amount=float(seat["amount"]), # 设置 amount，保存后续处理需要使用的值。
                                tag=str(seat["tag"]), # 设置 tag，保存后续处理需要使用的值。
                            )
                        )
                    for seat in sell_seats:  # 遍历数据集合，逐项执行同一套处理逻辑。
                        session.add(  # 把数据对象加入数据库会话，准备后续提交保存。
                            DragonSeat( # 调用这行代码对应的处理能力，推进当前业务流程。
                                dragon_id=dragon.id, # 设置 dragon_id，保存后续处理需要使用的值。
                                period=period, # 设置 period，保存后续处理需要使用的值。
                                direction="sell", # 设置 direction，保存后续处理需要使用的值。
                                seat_name=str(seat["name"]), # 设置 seat_name，保存后续处理需要使用的值。
                                amount=float(seat["amount"]), # 设置 amount，保存后续处理需要使用的值。
                                tag=str(seat["tag"]), # 设置 tag，保存后续处理需要使用的值。
                            )
                        )
                    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

                processed += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。

        logger.info("[dragon] collect done date=%s rows=%s", date, processed)  # 记录运行日志，用于观察流程状态和排查问题。
        return processed  # 返回当前函数的处理结果或页面要渲染的结构。

    async def backfill_yz_tags(self, date: str, overwrite_all: bool = True) -> int:  # 定义 backfill_yz_tags 函数，把这段可复用处理逻辑集中封装。
        """Backfill display tags using TDX alias map while keeping category semantics."""
        updated = 0 # 设置 updated，保存后续处理需要使用的值。

        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            dragons = session.exec(select(DragonTiger).where(DragonTiger.date == date)).all()  # 执行数据库查询，读取后续接口或计算需要的数据。
            if not dragons:  # 判断 not dragons，决定是否进入这个处理分支。
                return 0  # 返回当前函数的处理结果或页面要渲染的结构。

            dragon_by_id = {int(d.id): d for d in dragons if d.id is not None} # 设置 dragon_by_id，保存后续处理需要使用的值。
            dragon_ids = list(dragon_by_id.keys()) # 设置 dragon_ids，保存后续处理需要使用的值。
            seats = session.exec(select(DragonSeat).where(DragonSeat.dragon_id.in_(dragon_ids))).all()  # type: ignore[arg-type]

            per_dragon_seats: dict[int, list[DragonSeat]] = defaultdict(list) # 调用这行代码对应的处理能力，推进当前业务流程。

            for seat in seats:  # 遍历数据集合，逐项执行同一套处理逻辑。
                dragon = dragon_by_id.get(int(seat.dragon_id)) # 设置 dragon，保存后续处理需要使用的值。
                code = str(dragon.code or "") if dragon else "" # 设置 code，保存后续处理需要使用的值。
                alias = self._lookup_stock_alias( # 设置 alias，保存后续处理需要使用的值。
                    date=date, # 设置 date，保存后续处理需要使用的值。
                    code=code, # 设置 code，保存后续处理需要使用的值。
                    seat_name=str(seat.seat_name or ""), # 设置 seat_name，保存后续处理需要使用的值。
                    period=str(seat.period or "day1"), # 设置 period，保存后续处理需要使用的值。
                    direction=str(seat.direction or "buy"), # 设置 direction，保存后续处理需要使用的值。
                    amount=float(seat.amount or 0.0), # 设置 amount，保存后续处理需要使用的值。
                )
                new_tag = _resolve_display_tag(str(seat.seat_name or ""), alias) # 设置 new_tag，保存后续处理需要使用的值。
                old_tag = str(seat.tag or "") # 设置 old_tag，保存后续处理需要使用的值。
                should_update = overwrite_all or (not old_tag) # 设置 should_update，保存后续处理需要使用的值。
                if should_update and old_tag != new_tag:  # 判断 should_update and old_tag != new_tag，决定是否进入这个处理分支。
                    seat.tag = new_tag # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    session.add(seat)  # 把数据对象加入数据库会话，准备后续提交保存。
                    updated += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。

                per_dragon_seats[int(seat.dragon_id)].append(seat) # 调用这行代码对应的处理能力，推进当前业务流程。

            for dragon_id, dragon in dragon_by_id.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
                seat_rows = per_dragon_seats.get(dragon_id, []) # 设置 seat_rows，保存后续处理需要使用的值。
                normalized = [ # 设置 normalized，保存后续处理需要使用的值。
                    {
                        "name": str(s.seat_name or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "amount": float(s.amount or 0.0), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "tag": str(s.tag or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                    }
                    for s in seat_rows  # 遍历数据集合，逐项执行同一套处理逻辑。
                ]
                composition = self._calc_composition(normalized) # 设置 composition，保存后续处理需要使用的值。
                dragon.composition = json.dumps(composition, ensure_ascii=False) # 调用这行代码对应的处理能力，推进当前业务流程。
                dragon.type = self._calc_type(normalized) # 调用这行代码对应的处理能力，推进当前业务流程。
                dragon.score = self._calc_score(composition) # 调用这行代码对应的处理能力，推进当前业务流程。
                session.add(dragon)  # 把数据对象加入数据库会话，准备后续提交保存。

            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

        logger.info("[dragon] reclassify done date=%s updated=%s", date, updated)  # 记录运行日志，用于观察流程状态和排查问题。
        return updated  # 返回当前函数的处理结果或页面要渲染的结构。

    def _build_overview_map(self, df: Any) -> dict[str, dict[str, dict[str, Any]]]:  # 定义 _build_overview_map 函数，把这段可复用处理逻辑集中封装。
        code_col = self._find_col(df, ["代码", "股票代码", "证券代码"]) # 设置 code_col，保存后续处理需要使用的值。
        name_col = self._find_col(df, ["名称", "股票名称"]) # 设置 name_col，保存后续处理需要使用的值。
        price_col = self._find_col(df, ["收盘价", "最新价"]) # 设置 price_col，保存后续处理需要使用的值。
        pct_col = self._find_col(df, ["涨跌幅"]) # 设置 pct_col，保存后续处理需要使用的值。
        reason_col = self._find_col(df, ["上榜原因"]) # 设置 reason_col，保存后续处理需要使用的值。
        net_col = self._find_col(df, ["龙虎榜净买额"]) # 设置 net_col，保存后续处理需要使用的值。
        amount_col = self._find_col(df, ["龙虎榜成交额", "龙虎榜买入额"]) # 设置 amount_col，保存后续处理需要使用的值。

        if not code_col:  # 判断 not code_col，决定是否进入这个处理分支。
            return {}  # 返回当前函数的处理结果或页面要渲染的结构。

        result: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict) # 调用这行代码对应的处理能力，推进当前业务流程。
        ranking: dict[tuple[str, str], tuple[float, float, int]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。

        for index, (_, row) in enumerate(df.iterrows(), start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
            code = str(row.get(code_col, "")).strip() # 设置 code，保存后续处理需要使用的值。
            if not code:  # 判断 not code，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            reason = str(row.get(reason_col, "")) if reason_col else "" # 设置 reason，保存后续处理需要使用的值。
            period = _detect_period_from_reason(reason) # 设置 period，保存后续处理需要使用的值。
            key = (code, period) # 设置 key，保存后续处理需要使用的值。

            amount = abs(_safe_float(row.get(amount_col, 0.0))) if amount_col else 0.0 # 设置 amount，保存后续处理需要使用的值。
            net_amount = abs(_safe_float(row.get(net_col, 0.0))) if net_col else 0.0 # 设置 net_amount，保存后续处理需要使用的值。
            rank_key = (amount, net_amount, -index) # 设置 rank_key，保存后续处理需要使用的值。

            existing = ranking.get(key) # 设置 existing，保存后续处理需要使用的值。
            if existing is not None and rank_key <= existing:  # 判断 existing is not None and rank_key <= existing，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            ranking[key] = rank_key # 执行当前语句，完成该位置对应的数据处理或流程控制。
            result[code][period] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "name": str(row.get(name_col, "")).strip() if name_col else code, # 调用这行代码对应的处理能力，推进当前业务流程。
                "price": str(row.get(price_col, "")) if price_col else "", # 调用这行代码对应的处理能力，推进当前业务流程。
                "limit_pct": _safe_float(row.get(pct_col, 0.0)) if pct_col else 0.0, # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason": reason, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "net_amount": _safe_float(row.get(net_col, 0.0)) if net_col else 0.0, # 调用这行代码对应的处理能力，推进当前业务流程。
            }

        return result  # 返回当前函数的处理结果或页面要渲染的结构。

    def _get_daily_alias_maps(self, date: str) -> tuple[dict[tuple[str, str], str], dict[str, str]]:  # 定义 _get_daily_alias_maps 函数，把这段可复用处理逻辑集中封装。
        cached = self._daily_alias_cache.get(date) # 设置 cached，保存后续处理需要使用的值。
        if cached is not None:  # 判断 cached is not None，决定是否进入这个处理分支。
            return cached  # 返回当前函数的处理结果或页面要渲染的结构。

        code_seat_alias: dict[tuple[str, str], tuple[str, float]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seat_alias: dict[str, tuple[str, float]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            rows = fetch_daily_yzlhb_rows(date) # 设置 rows，保存后续处理需要使用的值。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("[dragon] daily yz alias fetch failed date=%s err=%s", date, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            rows = [] # 设置 rows，保存后续处理需要使用的值。

        for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            seat_name = str(row.get("yyb") or "").strip() # 设置 seat_name，保存后续处理需要使用的值。
            seat_key = _compact_text(seat_name) # 设置 seat_key，保存后续处理需要使用的值。
            if not seat_key:  # 判断 not seat_key，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            alias = _normalize_yz_label(row.get("yzmc")) # 设置 alias，保存后续处理需要使用的值。
            if not alias:  # 判断 not alias，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            code = _normalize_code(row.get("gpdm")) # 设置 code，保存后续处理需要使用的值。
            amount = max( # 设置 amount，保存后续处理需要使用的值。
                abs(_safe_float(row.get("mrje", 0.0))), # 调用这行代码对应的处理能力，推进当前业务流程。
                abs(_safe_float(row.get("mcje", 0.0))), # 调用这行代码对应的处理能力，推进当前业务流程。
            )
            if amount <= 0:  # 判断 amount <= 0，决定是否进入这个处理分支。
                amount = 1.0 # 设置 amount，保存后续处理需要使用的值。

            if code:  # 判断 code，决定是否进入这个处理分支。
                key = (code, seat_key) # 设置 key，保存后续处理需要使用的值。
                prev = code_seat_alias.get(key) # 设置 prev，保存后续处理需要使用的值。
                if prev is None or amount > prev[1]:  # 判断 prev is None or amount > prev[1]，决定是否进入这个处理分支。
                    code_seat_alias[key] = (alias, amount) # 执行当前语句，完成该位置对应的数据处理或流程控制。

            prev_seat = seat_alias.get(seat_key) # 设置 prev_seat，保存后续处理需要使用的值。
            if prev_seat is None or amount > prev_seat[1]:  # 判断 prev_seat is None or amount > prev_seat[1]，决定是否进入这个处理分支。
                seat_alias[seat_key] = (alias, amount) # 执行当前语句，完成该位置对应的数据处理或流程控制。

        resolved = ( # 设置 resolved，保存后续处理需要使用的值。
            {key: value[0] for key, value in code_seat_alias.items()}, # 调用这行代码对应的处理能力，推进当前业务流程。
            {key: value[0] for key, value in seat_alias.items()}, # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        self._daily_alias_cache[date] = resolved # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return resolved  # 返回当前函数的处理结果或页面要渲染的结构。

    def _get_tdx_stock_rows(self, date: str, code: str) -> list[dict[str, Any]]:  # 定义 _get_tdx_stock_rows 函数，把这段可复用处理逻辑集中封装。
        key = (date, _normalize_code(code)) # 设置 key，保存后续处理需要使用的值。
        if key in self._tdx_stock_cache:  # 判断 key in self._tdx_stock_cache，决定是否进入这个处理分支。
            return self._tdx_stock_cache[key]  # 返回当前函数的处理结果或页面要渲染的结构。

        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            rows = fetch_stock_yybxq_rows(date, key[1]) # 设置 rows，保存后续处理需要使用的值。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("[dragon] stock yz detail fetch failed date=%s code=%s err=%s", date, code, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            rows = [] # 设置 rows，保存后续处理需要使用的值。
        self._tdx_stock_cache[key] = rows # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return rows  # 返回当前函数的处理结果或页面要渲染的结构。

    def _lookup_stock_alias(  # 定义 _lookup_stock_alias 函数，把这段可复用处理逻辑集中封装。
        self, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        *,
        date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seat_name: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        period: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        direction: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        amount: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        normalized_code = _normalize_code(code) # 设置 normalized_code，保存后续处理需要使用的值。
        normalized_period = "day3" if str(period or "").strip().lower() == "day3" else "day1" # 调用这行代码对应的处理能力，推进当前业务流程。
        normalized_direction = "sell" if str(direction or "").strip().lower() == "sell" else "buy" # 调用这行代码对应的处理能力，推进当前业务流程。
        seat_key = _compact_text(seat_name) # 设置 seat_key，保存后续处理需要使用的值。
        if not seat_key:  # 判断 not seat_key，决定是否进入这个处理分支。
            return ""  # 返回当前函数的处理结果或页面要渲染的结构。

        exact_alias: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        fallback_alias: tuple[str, float] | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
        rows = self._get_tdx_stock_rows(date, normalized_code) # 设置 rows，保存后续处理需要使用的值。
        for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            if _compact_text(row.get("yyb")) != seat_key:  # 判断 _compact_text(row.get("yyb")) != seat_key，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            row_direction = "buy" if str(row.get("dealtype") or "").strip().upper() == "B" else "sell" # 调用这行代码对应的处理能力，推进当前业务流程。
            if row_direction != normalized_direction:  # 判断 row_direction != normalized_direction，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            row_period = _period_from_sblx(row.get("sblx")) # 设置 row_period，保存后续处理需要使用的值。
            if row_period != normalized_period:  # 判断 row_period != normalized_period，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            row_amount = abs( # 设置 row_amount，保存后续处理需要使用的值。
                _safe_float( # 调用这行代码对应的处理能力，推进当前业务流程。
                    row.get("mrje" if row_direction == "buy" else "mcje"), # 调用这行代码对应的处理能力，推进当前业务流程。
                    0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                )
            )
            alias = _normalize_yz_label(row.get("yzmc")) # 设置 alias，保存后续处理需要使用的值。
            if not alias:  # 判断 not alias，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            if abs(round(row_amount, 2) - round(abs(amount), 2)) < 0.01:  # 判断 abs(round(row_amount, 2) - round(abs(amount), 2)) < 0.01，决定是否进入这个处理分支。
                exact_alias = alias # 设置 exact_alias，保存后续处理需要使用的值。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。

            if fallback_alias is None or row_amount > fallback_alias[1]:  # 判断 fallback_alias is None or row_amount > fallback_alias[1]，决定是否进入这个处理分支。
                fallback_alias = (alias, row_amount) # 设置 fallback_alias，保存后续处理需要使用的值。

        if exact_alias:  # 判断 exact_alias，决定是否进入这个处理分支。
            return exact_alias  # 返回当前函数的处理结果或页面要渲染的结构。
        if fallback_alias:  # 判断 fallback_alias，决定是否进入这个处理分支。
            return fallback_alias[0]  # 返回当前函数的处理结果或页面要渲染的结构。

        code_alias, seat_alias = self._get_daily_alias_maps(date) # 调用这行代码对应的处理能力，推进当前业务流程。
        return code_alias.get((normalized_code, seat_key), seat_alias.get(seat_key, ""))  # 返回当前函数的处理结果或页面要渲染的结构。

    async def _get_seat_rows(  # 定义 _get_seat_rows 函数，把这段可复用处理逻辑集中封装。
        self, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        date_nodash: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        flag: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ) -> list[dict[str, Any]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        """Fetch seat rows with TDX alias first, then fall back to AkShare detail."""
        tdx_rows = self._get_tdx_stock_rows(date, code) # 设置 tdx_rows，保存后续处理需要使用的值。
        if tdx_rows:  # 判断 tdx_rows，决定是否进入这个处理分支。
            direction = "buy" if flag == "买入" else "sell" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for row in tdx_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
                dealtype = str(row.get("dealtype") or "").strip().upper() # 设置 dealtype，保存后续处理需要使用的值。
                if direction == "buy" and dealtype != "B":  # 判断 direction == "buy" and dealtype != "B"，决定是否进入这个处理分支。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                if direction == "sell" and dealtype != "S":  # 判断 direction == "sell" and dealtype != "S"，决定是否进入这个处理分支。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

                seat_name = str(row.get("yyb") or "").strip() # 设置 seat_name，保存后续处理需要使用的值。
                if not seat_name:  # 判断 not seat_name，决定是否进入这个处理分支。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

                amount = abs( # 设置 amount，保存后续处理需要使用的值。
                    _safe_float( # 调用这行代码对应的处理能力，推进当前业务流程。
                        row.get("mrje" if direction == "buy" else "mcje"), # 调用这行代码对应的处理能力，推进当前业务流程。
                        0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    )
                )
                if amount <= 0:  # 判断 amount <= 0，决定是否进入这个处理分支。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

                period = _period_from_sblx(row.get("sblx")) # 设置 period，保存后续处理需要使用的值。
                alias = self._lookup_stock_alias( # 设置 alias，保存后续处理需要使用的值。
                    date=date, # 设置 date，保存后续处理需要使用的值。
                    code=code, # 设置 code，保存后续处理需要使用的值。
                    seat_name=seat_name, # 设置 seat_name，保存后续处理需要使用的值。
                    period=period, # 设置 period，保存后续处理需要使用的值。
                    direction=direction, # 设置 direction，保存后续处理需要使用的值。
                    amount=amount, # 设置 amount，保存后续处理需要使用的值。
                )
                rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                    {
                        "name": seat_name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "amount": round(amount, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "period": period, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "tag": _resolve_display_tag(seat_name, alias), # 调用这行代码对应的处理能力，推进当前业务流程。
                    }
                )
            if rows:  # 判断 rows，决定是否进入这个处理分支。
                return rows  # 返回当前函数的处理结果或页面要渲染的结构。

        for attempt in range(2):  # 遍历数据集合，逐项执行同一套处理逻辑。
            try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                df = await self.throttled_request( # 设置 df，保存后续处理需要使用的值。
                    ak.stock_lhb_stock_detail_em, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    symbol=code, # 设置 symbol，保存后续处理需要使用的值。
                    date=date_nodash, # 设置 date，保存后续处理需要使用的值。
                    flag=flag, # 设置 flag，保存后续处理需要使用的值。
                )
                if df is None or df.empty:  # 判断 df is None or df.empty，决定是否进入这个处理分支。
                    return []  # 返回当前函数的处理结果或页面要渲染的结构。

                name_col = self._find_col(df, ["交易营业部名称", "营业部名称", "名称"]) # 设置 name_col，保存后续处理需要使用的值。
                buy_col = self._find_col(df, ["买入金额", "买入额"]) # 设置 buy_col，保存后续处理需要使用的值。
                sell_col = self._find_col(df, ["卖出金额", "卖出额"]) # 设置 sell_col，保存后续处理需要使用的值。
                reason_col = self._find_col(df, ["类型", "上榜原因"]) # 设置 reason_col，保存后续处理需要使用的值。
                if not name_col:  # 判断 not name_col，决定是否进入这个处理分支。
                    return []  # 返回当前函数的处理结果或页面要渲染的结构。

                rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
                for _, row in df.iterrows():  # 遍历数据集合，逐项执行同一套处理逻辑。
                    seat_name = str(row.get(name_col, "")).strip() # 设置 seat_name，保存后续处理需要使用的值。
                    if not seat_name:  # 判断 not seat_name，决定是否进入这个处理分支。
                        continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

                    if flag == "买入" and buy_col:  # 判断 flag == "买入" and buy_col，决定是否进入这个处理分支。
                        amount = abs(_safe_float(row.get(buy_col, 0.0))) # 设置 amount，保存后续处理需要使用的值。
                    elif flag == "卖出" and sell_col:  # 判断 flag == "卖出" and sell_col，决定是否进入这个处理分支。
                        amount = abs(_safe_float(row.get(sell_col, 0.0))) # 设置 amount，保存后续处理需要使用的值。
                    else:  # 处理上一个条件不成立时的备用逻辑。
                        amount = 0.0 # 设置 amount，保存后续处理需要使用的值。

                    if amount <= 0:  # 判断 amount <= 0，决定是否进入这个处理分支。
                        continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

                    reason = str(row.get(reason_col, "")) if reason_col else "" # 设置 reason，保存后续处理需要使用的值。
                    period = _detect_period_from_reason(reason) # 设置 period，保存后续处理需要使用的值。
                    alias = self._lookup_stock_alias( # 设置 alias，保存后续处理需要使用的值。
                        date=date, # 设置 date，保存后续处理需要使用的值。
                        code=code, # 设置 code，保存后续处理需要使用的值。
                        seat_name=seat_name, # 设置 seat_name，保存后续处理需要使用的值。
                        period=period, # 设置 period，保存后续处理需要使用的值。
                        direction="buy" if flag == "买入" else "sell", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        amount=amount, # 设置 amount，保存后续处理需要使用的值。
                    )
                    rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                        {
                            "name": seat_name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "amount": round(amount, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                            "period": period, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "tag": _resolve_display_tag(seat_name, alias), # 调用这行代码对应的处理能力，推进当前业务流程。
                        }
                    )

                return rows  # 返回当前函数的处理结果或页面要渲染的结构。
            except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                if attempt == 1:  # 判断 attempt == 1，决定是否进入这个处理分支。
                    logger.warning("[dragon] fetch seats failed code=%s flag=%s err=%s", code, flag, exc)  # 记录运行日志，用于观察流程状态和排查问题。
                    return []  # 返回当前函数的处理结果或页面要渲染的结构。

    def _split_and_normalize_seats(self, rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:  # 定义 _split_and_normalize_seats 函数，把这段可复用处理逻辑集中封装。
        grouped: dict[str, list[dict[str, Any]]] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "day1": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "day3": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
        for item in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            period = str(item.get("period") or "day1") # 设置 period，保存后续处理需要使用的值。
            if period not in grouped:  # 判断 period not in grouped，决定是否进入这个处理分支。
                period = "day1" # 设置 period，保存后续处理需要使用的值。
            grouped[period].append(item) # 调用这行代码对应的处理能力，推进当前业务流程。

        return {  # 返回当前函数的处理结果或页面要渲染的结构。
            "day1": self._normalize_top_seats(grouped["day1"]), # 调用这行代码对应的处理能力，推进当前业务流程。
            "day3": self._normalize_top_seats(grouped["day3"]), # 调用这行代码对应的处理能力，推进当前业务流程。
        }

    @staticmethod # 给下面的函数或类添加框架约定的额外能力。
    def _normalize_top_seats(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:  # 定义 _normalize_top_seats 函数，把这段可复用处理逻辑集中封装。
        ranked = sorted( # 设置 ranked，保存后续处理需要使用的值。
            rows, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            key=lambda item: round(_safe_float(item.get("amount", 0.0)), 2), # 设置 key，保存后续处理需要使用的值。
            reverse=True, # 设置 reverse，保存后续处理需要使用的值。
        )
        normalized: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen_exact: set[tuple[str, float, str]] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
        for item in ranked:  # 遍历数据集合，逐项执行同一套处理逻辑。
            name = str(item.get("name") or "").strip() # 设置 name，保存后续处理需要使用的值。
            if not name:  # 判断 not name，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            amount = round(_safe_float(item.get("amount", 0.0)), 2) # 设置 amount，保存后续处理需要使用的值。
            if amount <= 0:  # 判断 amount <= 0，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            tag = str(item.get("tag") or "").strip() # 设置 tag，保存后续处理需要使用的值。
            exact_key = (_compact_text(name), amount, tag) # 设置 exact_key，保存后续处理需要使用的值。
            if exact_key in seen_exact:  # 判断 exact_key in seen_exact，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            seen_exact.add(exact_key) # 调用这行代码对应的处理能力，推进当前业务流程。
            normalized.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                {
                    "name": name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "amount": amount, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "tag": tag, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            )
            if len(normalized) >= 5:  # 判断 len(normalized) >= 5，决定是否进入这个处理分支。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return normalized  # 返回当前函数的处理结果或页面要渲染的结构。

    def _clean_old(self, date: str) -> None:  # 定义 _clean_old 函数，把这段可复用处理逻辑集中封装。
        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            old_ids = session.exec(select(DragonTiger.id).where(DragonTiger.date == date)).all()  # 执行数据库查询，读取后续接口或计算需要的数据。
            if old_ids:  # 判断 old_ids，决定是否进入这个处理分支。
                for dragon_id in old_ids:  # 遍历数据集合，逐项执行同一套处理逻辑。
                    session.exec(delete(DragonSeat).where(DragonSeat.dragon_id == dragon_id))  # 执行数据库查询，读取后续接口或计算需要的数据。
                session.exec(delete(DragonTiger).where(DragonTiger.date == date))  # 执行数据库查询，读取后续接口或计算需要的数据。
                session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

    @staticmethod # 给下面的函数或类添加框架约定的额外能力。
    def _calc_composition(seats: list[dict[str, Any]]) -> dict[str, int]:  # 定义 _calc_composition 函数，把这段可复用处理逻辑集中封装。
        totals = { # 设置 totals，保存后续处理需要使用的值。
            "institution": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "youzi": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "north": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "retail": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
        total = 0.0 # 设置 total，保存后续处理需要使用的值。

        for seat in seats:  # 遍历数据集合，逐项执行同一套处理逻辑。
            amount = abs(_safe_float(seat.get("amount", 0.0))) # 设置 amount，保存后续处理需要使用的值。
            if amount <= 0:  # 判断 amount <= 0，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            total += amount # 执行当前语句，完成该位置对应的数据处理或流程控制。

            category = _classify_seat_category( # 设置 category，保存后续处理需要使用的值。
                str(seat.get("name") or seat.get("seat_name") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                str(seat.get("tag") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            )
            if category == "机构":  # 判断 category == "机构"，决定是否进入这个处理分支。
                totals["institution"] += amount # 执行当前语句，完成该位置对应的数据处理或流程控制。
            elif category == "外资":  # 判断 category == "外资"，决定是否进入这个处理分支。
                totals["north"] += amount # 执行当前语句，完成该位置对应的数据处理或流程控制。
            elif category in {"散户", "量化"}:  # 判断 category in {"散户", "量化"}，决定是否进入这个处理分支。
                totals["retail"] += amount # 执行当前语句，完成该位置对应的数据处理或流程控制。
            else:  # 处理上一个条件不成立时的备用逻辑。
                totals["youzi"] += amount # 执行当前语句，完成该位置对应的数据处理或流程控制。

        if total <= 0:  # 判断 total <= 0，决定是否进入这个处理分支。
            return {"institution": 0, "youzi": 0, "north": 0, "retail": 0}  # 返回当前函数的处理结果或页面要渲染的结构。

        return {  # 返回当前函数的处理结果或页面要渲染的结构。
            key: max(0, min(100, round(value / total * 100))) # 调用这行代码对应的处理能力，推进当前业务流程。
            for key, value in totals.items()  # 遍历数据集合，逐项执行同一套处理逻辑。
        }

    @staticmethod # 给下面的函数或类添加框架约定的额外能力。
    def _calc_type(seats: list[dict[str, Any]]) -> str:  # 定义 _calc_type 函数，把这段可复用处理逻辑集中封装。
        totals: dict[str, float] = defaultdict(float) # 调用这行代码对应的处理能力，推进当前业务流程。
        for seat in seats:  # 遍历数据集合，逐项执行同一套处理逻辑。
            amount = abs(_safe_float(seat.get("amount", 0.0))) # 设置 amount，保存后续处理需要使用的值。
            if amount <= 0:  # 判断 amount <= 0，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            category = _classify_seat_category( # 设置 category，保存后续处理需要使用的值。
                str(seat.get("name") or seat.get("seat_name") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                str(seat.get("tag") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            )
            totals[category] += amount # 执行当前语句，完成该位置对应的数据处理或流程控制。

        if not totals:  # 判断 not totals，决定是否进入这个处理分支。
            return "游资"  # 返回当前函数的处理结果或页面要渲染的结构。
        dominant = max(totals.items(), key=lambda item: item[1])[0] # 设置 dominant，保存后续处理需要使用的值。
        return dominant  # 返回当前函数的处理结果或页面要渲染的结构。

    @staticmethod # 给下面的函数或类添加框架约定的额外能力。
    def _calc_score(comp: dict[str, int | float]) -> int:  # 定义 _calc_score 函数，把这段可复用处理逻辑集中封装。
        dominant = max( # 设置 dominant，保存后续处理需要使用的值。
            float(comp.get("institution", 0) or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
            float(comp.get("youzi", 0) or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
            float(comp.get("north", 0) or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
            float(comp.get("retail", 0) or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        return max(0, min(100, round(dominant)))  # 返回当前函数的处理结果或页面要渲染的结构。

    @staticmethod # 给下面的函数或类添加框架约定的额外能力。
    def _find_col(df: Any, candidates: list[str]) -> str | None:  # 定义 _find_col 函数，把这段可复用处理逻辑集中封装。
        for name in candidates:  # 遍历数据集合，逐项执行同一套处理逻辑。
            if name in df.columns:  # 判断 name in df.columns，决定是否进入这个处理分支。
                return name  # 返回当前函数的处理结果或页面要渲染的结构。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。


async def collect_dragon_data(date: str) -> int:  # 定义 collect_dragon_data 函数，把这段可复用处理逻辑集中封装。
    collector = DragonCollector() # 设置 collector，保存后续处理需要使用的值。
    return await collector.collect(date)  # 返回当前函数的处理结果或页面要渲染的结构。


async def backfill_dragon_yz_tags(date: str, overwrite_all: bool = True) -> int:  # 定义 backfill_dragon_yz_tags 函数，把这段可复用处理逻辑集中封装。
    collector = DragonCollector() # 设置 collector，保存后续处理需要使用的值。
    return await collector.backfill_yz_tags(date, overwrite_all=overwrite_all)  # 返回当前函数的处理结果或页面要渲染的结构。
