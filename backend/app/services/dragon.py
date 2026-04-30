"""
文件说明：龙虎榜聚合分析服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。
from collections import defaultdict  # 导入依赖模块或业务对象，供后续代码使用。

from sqlmodel import Session, select  # 导入依赖模块或业务对象，供后续代码使用。

from app.models.tables import (  # 导入依赖模块或业务对象，供后续代码使用。
    DailyFried, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyLimitUp, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonSeat, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonSector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonTiger, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    TradeCalendar, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.models.responses import (  # 导入依赖模块或业务对象，供后续代码使用。
    BacktestRecordResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    CompositionResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonSeatResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonSectorSummaryResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonSeatsResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonTigerResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    StockHistoryResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.utils.date_utils import resolve_date  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("dragon") # 设置 logger，保存后续处理需要使用的值。
GENERIC_SEAT_TAGS = {"", "\u673a\u6784", "\u5916\u8d44", "\u6563\u6237", "\u91cf\u5316", "\u6e38\u8d44", "\u5317\u5411"} # 设置 GENERIC_SEAT_TAGS，保存后续处理需要使用的值。


def _safe_limit(limit: int, *, default: int, max_value: int) -> int:  # 定义 _safe_limit 函数，把这段可复用处理逻辑集中封装。
    if limit <= 0:  # 判断 limit <= 0，决定是否进入这个处理分支。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。
    return min(limit, max_value)  # 返回当前函数的处理结果或页面要渲染的结构。


def _infer_board_period(reason: str) -> str:  # 定义 _infer_board_period 函数，把这段可复用处理逻辑集中封装。
    text = str(reason or "") # 设置 text，保存后续处理需要使用的值。
    if any(  # 判断 any(，决定是否进入这个处理分支。
        keyword in text # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for keyword in (  # 遍历数据集合，逐项执行同一套处理逻辑。
            "\u8fde\u7eed\u4e09\u4e2a\u4ea4\u6613\u65e5", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "\u8fde\u7eed3\u4e2a\u4ea4\u6613\u65e5", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "\u4e09\u4e2a\u4ea4\u6613\u65e5", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "3\u4e2a\u4ea4\u6613\u65e5", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return "day3"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "day1"  # 返回当前函数的处理结果或页面要渲染的结构。


def _board_label(period: str) -> str:  # 定义 _board_label 函数，把这段可复用处理逻辑集中封装。
    return "\u4e09\u65e5\u699c" if period == "day3" else "\u5355\u65e5\u699c"  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_twang_text(value: str) -> bool:  # 定义 _is_twang_text 函数，把这段可复用处理逻辑集中封装。
    compact = re.sub(r"\s+", "", str(value or "")) # 设置 compact，保存后续处理需要使用的值。
    if not compact:  # 判断 not compact，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if re.search(r"[tT\uFF54\uFF34]\s*\u738B", compact, re.IGNORECASE):  # 判断 re.search(r"[tT\uFF54\uFF34]\s*\u738B", compact, re.IGNORECASE)，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    return "t\u738b" in compact.lower()  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_sidebar_marks(  # 定义 _extract_sidebar_marks 函数，把这段可复用处理逻辑集中封装。
    seats: list[DragonSeatResponse], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    max_youzi_names: int = 2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[list[str], bool]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Collect left-sidebar markers from active seats."""

    generic_tags = GENERIC_SEAT_TAGS # 设置 generic_tags，保存后续处理需要使用的值。
    youzi_names: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    has_twang = False # 设置 has_twang，保存后续处理需要使用的值。

    for seat in seats:  # 遍历数据集合，逐项执行同一套处理逻辑。
        tag = str(seat.tag or "").strip() # 设置 tag，保存后续处理需要使用的值。
        name = str(seat.name or "").strip() # 设置 name，保存后续处理需要使用的值。
        if _is_twang_text(tag) or _is_twang_text(name):  # 判断 _is_twang_text(tag) or _is_twang_text(name)，决定是否进入这个处理分支。
            has_twang = True # 设置 has_twang，保存后续处理需要使用的值。

        if not tag or tag in generic_tags or _is_twang_text(tag):  # 判断 not tag or tag in generic_tags or _is_twang_text(tag)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if tag in seen:  # 判断 tag in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(tag) # 调用这行代码对应的处理能力，推进当前业务流程。
        youzi_names.append(tag) # 调用这行代码对应的处理能力，推进当前业务流程。
        if len(youzi_names) >= max_youzi_names:  # 判断 len(youzi_names) >= max_youzi_names，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。

    return youzi_names, has_twang  # 返回当前函数的处理结果或页面要渲染的结构。


def _sum_abs_amount(rows: list[DragonSeat]) -> float:  # 定义 _sum_abs_amount 函数，把这段可复用处理逻辑集中封装。
    total = 0.0 # 设置 total，保存后续处理需要使用的值。
    for item in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        total += abs(float(item.amount or 0.0)) # 调用这行代码对应的处理能力，推进当前业务流程。
    return round(total, 2)  # 返回当前函数的处理结果或页面要渲染的结构。


def _calc_effective_net_amount(  # 定义 _calc_effective_net_amount 函数，把这段可复用处理逻辑集中封装。
    *,
    board_period: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    day1_buy: list[DragonSeat], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    day1_sell: list[DragonSeat], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    day3_buy: list[DragonSeat], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    day3_sell: list[DragonSeat], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fallback_net_amount: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> float: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if board_period == "day3":  # 判断 board_period == "day3"，决定是否进入这个处理分支。
        buy_rows = day3_buy # 设置 buy_rows，保存后续处理需要使用的值。
        sell_rows = day3_sell # 设置 sell_rows，保存后续处理需要使用的值。
        if not buy_rows and not sell_rows:  # 判断 not buy_rows and not sell_rows，决定是否进入这个处理分支。
            buy_rows = day1_buy # 设置 buy_rows，保存后续处理需要使用的值。
            sell_rows = day1_sell # 设置 sell_rows，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        buy_rows = day1_buy # 设置 buy_rows，保存后续处理需要使用的值。
        sell_rows = day1_sell # 设置 sell_rows，保存后续处理需要使用的值。
        if not buy_rows and not sell_rows:  # 判断 not buy_rows and not sell_rows，决定是否进入这个处理分支。
            buy_rows = day3_buy # 设置 buy_rows，保存后续处理需要使用的值。
            sell_rows = day3_sell # 设置 sell_rows，保存后续处理需要使用的值。

    buy_total = _sum_abs_amount(buy_rows) # 设置 buy_total，保存后续处理需要使用的值。
    sell_total = _sum_abs_amount(sell_rows) # 设置 sell_total，保存后续处理需要使用的值。

    if buy_total <= 0 and sell_total <= 0:  # 判断 buy_total <= 0 and sell_total <= 0，决定是否进入这个处理分支。
        return round(float(fallback_net_amount or 0.0), 2)  # 返回当前函数的处理结果或页面要渲染的结构。
    return round(buy_total - sell_total, 2)  # 返回当前函数的处理结果或页面要渲染的结构。


def _resolve_active_raw_seats(  # 定义 _resolve_active_raw_seats 函数，把这段可复用处理逻辑集中封装。
    *,
    board_period: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    day1_buy: list[DragonSeat], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    day1_sell: list[DragonSeat], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    day3_buy: list[DragonSeat], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    day3_sell: list[DragonSeat], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[list[DragonSeat], list[DragonSeat]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if board_period == "day3":  # 判断 board_period == "day3"，决定是否进入这个处理分支。
        buy_rows = day3_buy # 设置 buy_rows，保存后续处理需要使用的值。
        sell_rows = day3_sell # 设置 sell_rows，保存后续处理需要使用的值。
        if not buy_rows and not sell_rows:  # 判断 not buy_rows and not sell_rows，决定是否进入这个处理分支。
            buy_rows = day1_buy # 设置 buy_rows，保存后续处理需要使用的值。
            sell_rows = day1_sell # 设置 sell_rows，保存后续处理需要使用的值。
        return buy_rows, sell_rows  # 返回当前函数的处理结果或页面要渲染的结构。

    buy_rows = day1_buy # 设置 buy_rows，保存后续处理需要使用的值。
    sell_rows = day1_sell # 设置 sell_rows，保存后续处理需要使用的值。
    if not buy_rows and not sell_rows:  # 判断 not buy_rows and not sell_rows，决定是否进入这个处理分支。
        buy_rows = day3_buy # 设置 buy_rows，保存后续处理需要使用的值。
        sell_rows = day3_sell # 设置 sell_rows，保存后续处理需要使用的值。
    return buy_rows, sell_rows  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_concepts_json(raw: str) -> list[str]:  # 定义 _parse_concepts_json 函数，把这段可复用处理逻辑集中封装。
    if not raw:  # 判断 not raw，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        parsed = json.loads(raw) # 设置 parsed，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    if not isinstance(parsed, list):  # 判断 not isinstance(parsed, list)，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    result: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for item in parsed:  # 遍历数据集合，逐项执行同一套处理逻辑。
        text = str(item or "").strip() # 设置 text，保存后续处理需要使用的值。
        if not text or text in seen:  # 判断 not text or text in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(text) # 调用这行代码对应的处理能力，推进当前业务流程。
        result.append(text) # 调用这行代码对应的处理能力，推进当前业务流程。
    return result  # 返回当前函数的处理结果或页面要渲染的结构。


def _load_dragon_sector_map(  # 定义 _load_dragon_sector_map 函数，把这段可复用处理逻辑集中封装。
    actual_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    codes: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, list[str]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not codes:  # 判断 not codes，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    normalized_codes = [str(code or "").strip() for code in codes if str(code or "").strip()] # 设置 normalized_codes，保存后续处理需要使用的值。
    if not normalized_codes:  # 判断 not normalized_codes，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    result: dict[str, list[str]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。

    # Preferred source: dedicated dragon-sector sync result for this date.
    dragon_sector_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DragonSector.code, DragonSector.sectors)  # 执行数据库查询，读取后续接口或计算需要的数据。
        .where(DragonSector.date == actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        .where(DragonSector.code.in_(normalized_codes))  # type: ignore[arg-type]
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    for code, sectors_raw in dragon_sector_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        parsed = _parse_concepts_json(str(sectors_raw or "")) # 设置 parsed，保存后续处理需要使用的值。
        if parsed:  # 判断 parsed，决定是否进入这个处理分支。
            result[str(code)] = parsed # 调用这行代码对应的处理能力，推进当前业务流程。

    missing_codes = [code for code in normalized_codes if code not in result] # 设置 missing_codes，保存后续处理需要使用的值。

    # Fallback 1: same-day limit-up concepts.
    if missing_codes:  # 判断 missing_codes，决定是否进入这个处理分支。
        limitup_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyLimitUp.code, DailyLimitUp.concepts)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(DailyLimitUp.date == actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
            .where(DailyLimitUp.code.in_(missing_codes))  # type: ignore[arg-type]
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
        for code, concepts_raw in limitup_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            parsed = _parse_concepts_json(str(concepts_raw or "")) # 设置 parsed，保存后续处理需要使用的值。
            if parsed:  # 判断 parsed，决定是否进入这个处理分支。
                result[str(code)] = parsed # 调用这行代码对应的处理能力，推进当前业务流程。
        missing_codes = [code for code in missing_codes if code not in result] # 设置 missing_codes，保存后续处理需要使用的值。

    # Fallback 2: same-day fried concepts.
    if missing_codes:  # 判断 missing_codes，决定是否进入这个处理分支。
        fried_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyFried.code, DailyFried.concepts)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(DailyFried.date == actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
            .where(DailyFried.code.in_(missing_codes))  # type: ignore[arg-type]
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
        for code, concepts_raw in fried_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            parsed = _parse_concepts_json(str(concepts_raw or "")) # 设置 parsed，保存后续处理需要使用的值。
            if parsed:  # 判断 parsed，决定是否进入这个处理分支。
                result[str(code)] = parsed # 调用这行代码对应的处理能力，推进当前业务流程。
        missing_codes = [code for code in missing_codes if code not in result] # 设置 missing_codes，保存后续处理需要使用的值。

    # Fallback 3: latest historical dragon-sector mapping.
    if missing_codes:  # 判断 missing_codes，决定是否进入这个处理分支。
        historical_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DragonSector.code, DragonSector.sectors, DragonSector.date)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(DragonSector.code.in_(missing_codes))  # type: ignore[arg-type]
            .where(DragonSector.date < actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
            .order_by(DragonSector.code, DragonSector.date.desc()) # 调用这行代码对应的处理能力，推进当前业务流程。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
        for code, sectors_raw, _record_date in historical_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            key = str(code or "").strip() # 设置 key，保存后续处理需要使用的值。
            if not key or key in result:  # 判断 not key or key in result，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            parsed = _parse_concepts_json(str(sectors_raw or "")) # 设置 parsed，保存后续处理需要使用的值。
            if parsed:  # 判断 parsed，决定是否进入这个处理分支。
                result[key] = parsed # 执行当前语句，完成该位置对应的数据处理或流程控制。

    missing_codes = [code for code in missing_codes if code not in result] # 设置 missing_codes，保存后续处理需要使用的值。

    # Fallback 4: earliest future mapping (helps old dates before mapping step existed).
    if missing_codes:  # 判断 missing_codes，决定是否进入这个处理分支。
        future_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DragonSector.code, DragonSector.sectors, DragonSector.date)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(DragonSector.code.in_(missing_codes))  # type: ignore[arg-type]
            .where(DragonSector.date > actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
            .order_by(DragonSector.code, DragonSector.date.asc()) # 调用这行代码对应的处理能力，推进当前业务流程。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
        for code, sectors_raw, _record_date in future_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            key = str(code or "").strip() # 设置 key，保存后续处理需要使用的值。
            if not key or key in result:  # 判断 not key or key in result，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            parsed = _parse_concepts_json(str(sectors_raw or "")) # 设置 parsed，保存后续处理需要使用的值。
            if parsed:  # 判断 parsed，决定是否进入这个处理分支。
                result[key] = parsed # 执行当前语句，完成该位置对应的数据处理或流程控制。

    return result  # 返回当前函数的处理结果或页面要渲染的结构。


def _classify_net_category(seat_name: str, tag: str) -> str:  # 定义 _classify_net_category 函数，把这段可复用处理逻辑集中封装。
    compact_name = re.sub(r"\s+", "", str(seat_name or "")).strip() # 设置 compact_name，保存后续处理需要使用的值。
    compact_tag = re.sub(r"\s+", "", str(tag or "")).strip() # 设置 compact_tag，保存后续处理需要使用的值。

    if "\u6df1\u80a1\u901a" in compact_name or "\u6caa\u80a1\u901a" in compact_name or compact_tag in {"\u5916\u8d44", "\u5317\u5411"}:  # 判断 "\u6df1\u80a1\u901a" in compact_name or "\u6caa\u80a1\u901a" in compact_name or compact_tag in {"\u5916\u8d44", "\u5317\u5411"}，决定是否进入这个处理分支。
        return "north"  # 返回当前函数的处理结果或页面要渲染的结构。
    if "\u673a\u6784\u4e13\u7528" in compact_name or compact_tag == "\u673a\u6784":  # 判断 "\u673a\u6784\u4e13\u7528" in compact_name or compact_tag == "\u673a\u6784"，决定是否进入这个处理分支。
        return "institution"  # 返回当前函数的处理结果或页面要渲染的结构。
    if _is_twang_text(compact_tag) or _is_twang_text(compact_name):  # 判断 _is_twang_text(compact_tag) or _is_twang_text(compact_name)，决定是否进入这个处理分支。
        return "retail"  # 返回当前函数的处理结果或页面要渲染的结构。
    if "\u91cf\u5316" in compact_name or "\u91cf\u5316" in compact_tag:  # 判断 "\u91cf\u5316" in compact_name or "\u91cf\u5316" in compact_tag，决定是否进入这个处理分支。
        return "quant"  # 返回当前函数的处理结果或页面要渲染的结构。
    if compact_tag == "\u6563\u6237" or compact_name in {"\u4e2d\u5c0f\u6295\u8d44\u8005", "\u5176\u4ed6\u81ea\u7136\u4eba"}:  # 判断 compact_tag == "\u6563\u6237" or compact_name in {"\u4e2d\u5c0f\u6295\u8d44\u8005", "\u5176\u4ed6\u81ea\u7136\u4eba"}，决定是否进入这个处理分支。
        return "retail"  # 返回当前函数的处理结果或页面要渲染的结构。
    if compact_tag == "\u6e38\u8d44" or (compact_tag and compact_tag not in GENERIC_SEAT_TAGS):  # 判断 compact_tag == "\u6e38\u8d44" or (compact_tag and compact_tag not in GENERIC_SEAT_TAGS)，决定是否进入这个处理分支。
        return "youzi"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "youzi"  # 返回当前函数的处理结果或页面要渲染的结构。


def _calc_category_net_amounts(  # 定义 _calc_category_net_amounts 函数，把这段可复用处理逻辑集中封装。
    buy_rows: list[DragonSeat], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sell_rows: list[DragonSeat], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, float]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    totals = { # 设置 totals，保存后续处理需要使用的值。
        "institution": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "youzi": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "retail": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "quant": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "north": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    for row in buy_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        amount = abs(float(row.amount or 0.0)) # 设置 amount，保存后续处理需要使用的值。
        if amount <= 0:  # 判断 amount <= 0，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        key = _classify_net_category(str(row.seat_name or ""), str(row.tag or "")) # 设置 key，保存后续处理需要使用的值。
        totals[key] += amount # 执行当前语句，完成该位置对应的数据处理或流程控制。

    for row in sell_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        amount = abs(float(row.amount or 0.0)) # 设置 amount，保存后续处理需要使用的值。
        if amount <= 0:  # 判断 amount <= 0，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        key = _classify_net_category(str(row.seat_name or ""), str(row.tag or "")) # 设置 key，保存后续处理需要使用的值。
        totals[key] -= amount # 执行当前语句，完成该位置对应的数据处理或流程控制。

    return {name: round(value, 2) for name, value in totals.items()}  # 返回当前函数的处理结果或页面要渲染的结构。


def _order_dragons_for_sidebar(rows: list[DragonTiger]) -> list[DragonTiger]:  # 定义 _order_dragons_for_sidebar 函数，把这段可复用处理逻辑集中封装。
    grouped: dict[str, list[DragonTiger]] = defaultdict(list) # 调用这行代码对应的处理能力，推进当前业务流程。
    for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        code = str(row.code or "").strip() # 设置 code，保存后续处理需要使用的值。
        if not code:  # 判断 not code，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        grouped[code].append(row) # 调用这行代码对应的处理能力，推进当前业务流程。

    codes = sorted( # 设置 codes，保存后续处理需要使用的值。
        grouped.keys(), # 调用这行代码对应的处理能力，推进当前业务流程。
        key=lambda code: max(abs(float(item.net_amount or 0.0)) for item in grouped[code]), # 设置 key，保存后续处理需要使用的值。
        reverse=True, # 设置 reverse，保存后续处理需要使用的值。
    )

    ordered: list[DragonTiger] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for code in codes:  # 遍历数据集合，逐项执行同一套处理逻辑。
        group = grouped[code] # 设置 group，保存后续处理需要使用的值。
        group_sorted = sorted( # 设置 group_sorted，保存后续处理需要使用的值。
            group, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            key=lambda item: (0 if _infer_board_period(item.reason) == "day1" else 1, -abs(float(item.net_amount or 0.0))), # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        ordered.extend(group_sorted) # 调用这行代码对应的处理能力，推进当前业务流程。
    return ordered  # 返回当前函数的处理结果或页面要渲染的结构。


def _pick_unique_dragons(rows: list[DragonTiger]) -> list[DragonTiger]:  # 定义 _pick_unique_dragons 函数，把这段可复用处理逻辑集中封装。
    """Keep one row per code+period to tolerate duplicate rows in DB."""
    chosen: dict[tuple[str, str], DragonTiger] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        code = str(row.code or "").strip() # 设置 code，保存后续处理需要使用的值。
        if not code:  # 判断 not code，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        period = _infer_board_period(str(row.reason or "")) # 设置 period，保存后续处理需要使用的值。

        key = (code, period) # 设置 key，保存后续处理需要使用的值。
        existing = chosen.get(key) # 设置 existing，保存后续处理需要使用的值。
        if existing is None:  # 判断 existing is None，决定是否进入这个处理分支。
            chosen[key] = row # 执行当前语句，完成该位置对应的数据处理或流程控制。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

        existing_key = ( # 设置 existing_key，保存后续处理需要使用的值。
            abs(float(existing.net_amount or 0.0)), # 调用这行代码对应的处理能力，推进当前业务流程。
            int(existing.score or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
            int(existing.id or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        row_key = ( # 设置 row_key，保存后续处理需要使用的值。
            abs(float(row.net_amount or 0.0)), # 调用这行代码对应的处理能力，推进当前业务流程。
            int(row.score or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
            int(row.id or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        if row_key > existing_key:  # 判断 row_key > existing_key，决定是否进入这个处理分支。
            chosen[key] = row # 执行当前语句，完成该位置对应的数据处理或流程控制。

    return _order_dragons_for_sidebar(list(chosen.values()))  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_seats(  # 定义 _normalize_seats 函数，把这段可复用处理逻辑集中封装。
    rows: list[DragonSeat], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    limit: int = 5, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[DragonSeatResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Keep top rows by amount and preserve repeated seat names."""
    ordered = sorted( # 设置 ordered，保存后续处理需要使用的值。
        rows, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        key=lambda item: (-float(item.amount or 0.0), str(item.seat_name or "")), # 设置 key，保存后续处理需要使用的值。
    )
    normalized: list[DragonSeatResponse] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen_exact: set[tuple[str, float, str]] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for item in ordered:  # 遍历数据集合，逐项执行同一套处理逻辑。
        name = str(item.seat_name or "").strip() # 设置 name，保存后续处理需要使用的值。
        if not name:  # 判断 not name，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        amount = round(float(item.amount or 0.0), 2) # 设置 amount，保存后续处理需要使用的值。
        if amount <= 0:  # 判断 amount <= 0，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        tag = str(item.tag or "").strip() # 设置 tag，保存后续处理需要使用的值。
        exact_key = (name, amount, tag) # 设置 exact_key，保存后续处理需要使用的值。
        if exact_key in seen_exact:  # 判断 exact_key in seen_exact，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen_exact.add(exact_key) # 调用这行代码对应的处理能力，推进当前业务流程。
        normalized.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            DragonSeatResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
                name=name, # 设置 name，保存后续处理需要使用的值。
                amount=float(amount), # 设置 amount，保存后续处理需要使用的值。
                tag=tag, # 设置 tag，保存后续处理需要使用的值。
            )
        )
        if len(normalized) >= limit:  # 判断 len(normalized) >= limit，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return normalized  # 返回当前函数的处理结果或页面要渲染的结构。


def _load_calendar_map(session: Session) -> dict[str, str | None]:  # 定义 _load_calendar_map 函数，把这段可复用处理逻辑集中封装。
    rows = session.exec(select(TradeCalendar)).all()  # 执行数据库查询，读取后续接口或计算需要的数据。
    return {row.date: row.next_date for row in rows}  # 返回当前函数的处理结果或页面要渲染的结构。


def _get_next_trade_day(  # 定义 _get_next_trade_day 函数，把这段可复用处理逻辑集中封装。
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    calendar_map: dict[str, str | None], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    next_cache: dict[str, str | None], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str | None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if date in next_cache:  # 判断 date in next_cache，决定是否进入这个处理分支。
        return next_cache[date]  # 返回当前函数的处理结果或页面要渲染的结构。

    mapped = calendar_map.get(date) # 设置 mapped，保存后续处理需要使用的值。
    if mapped:  # 判断 mapped，决定是否进入这个处理分支。
        next_cache[date] = mapped # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return mapped  # 返回当前函数的处理结果或页面要渲染的结构。

    fallback = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(TradeCalendar.date)  # 执行数据库查询，读取后续接口或计算需要的数据。
        .where(TradeCalendar.date > date) # 调用这行代码对应的处理能力，推进当前业务流程。
        .order_by(TradeCalendar.date.asc()) # 调用这行代码对应的处理能力，推进当前业务流程。
        .limit(1) # 调用这行代码对应的处理能力，推进当前业务流程。
    ).first() # 调用这行代码对应的处理能力，推进当前业务流程。
    next_cache[date] = fallback # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return fallback  # 返回当前函数的处理结果或页面要渲染的结构。


def _estimate_next_move(  # 定义 _estimate_next_move 函数，把这段可复用处理逻辑集中封装。
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    calendar_map: dict[str, str | None], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    next_cache: dict[str, str | None], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    move_cache: dict[tuple[str, str], tuple[float, float]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[float, float]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    key = (code, date) # 设置 key，保存后续处理需要使用的值。
    if key in move_cache:  # 判断 key in move_cache，决定是否进入这个处理分支。
        return move_cache[key]  # 返回当前函数的处理结果或页面要渲染的结构。

    next_date = _get_next_trade_day(date, session, calendar_map, next_cache) # 设置 next_date，保存后续处理需要使用的值。
    if not next_date:  # 判断 not next_date，决定是否进入这个处理分支。
        move_cache[key] = (0.0, 0.0) # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return move_cache[key]  # 返回当前函数的处理结果或页面要渲染的结构。

    next_close = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DailyLimitUp.limit_pct)  # 执行数据库查询，读取后续接口或计算需要的数据。
        .where(DailyLimitUp.date == next_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        .where(DailyLimitUp.code == code) # 调用这行代码对应的处理能力，推进当前业务流程。
        .limit(1) # 调用这行代码对应的处理能力，推进当前业务流程。
    ).first() # 调用这行代码对应的处理能力，推进当前业务流程。
    if next_close is None:  # 判断 next_close is None，决定是否进入这个处理分支。
        next_close = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyFried.limit_pct)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(DailyFried.date == next_date) # 调用这行代码对应的处理能力，推进当前业务流程。
            .where(DailyFried.code == code) # 调用这行代码对应的处理能力，推进当前业务流程。
            .limit(1) # 调用这行代码对应的处理能力，推进当前业务流程。
        ).first() # 调用这行代码对应的处理能力，推进当前业务流程。
    if next_close is None:  # 判断 next_close is None，决定是否进入这个处理分支。
        next_close = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DragonTiger.limit_pct)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(DragonTiger.date == next_date) # 调用这行代码对应的处理能力，推进当前业务流程。
            .where(DragonTiger.code == code) # 调用这行代码对应的处理能力，推进当前业务流程。
            .limit(1) # 调用这行代码对应的处理能力，推进当前业务流程。
        ).first() # 调用这行代码对应的处理能力，推进当前业务流程。

    value = round(float(next_close or 0.0), 2) # 设置 value，保存后续处理需要使用的值。
    move_cache[key] = (value, value) # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return move_cache[key]  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_stats(records: list[BacktestRecordResponse]) -> tuple[float, float]:  # 定义 _build_stats 函数，把这段可复用处理逻辑集中封装。
    if not records:  # 判断 not records，决定是否进入这个处理分支。
        return 0.0, 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
    win_rate = round( # 设置 win_rate，保存后续处理需要使用的值。
        sum(1 for item in records if item.next_close > 0) * 100 / len(records), # 调用这行代码对应的处理能力，推进当前业务流程。
        2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    avg_premium = round( # 设置 avg_premium，保存后续处理需要使用的值。
        sum(item.next_close for item in records) / len(records), # 调用这行代码对应的处理能力，推进当前业务流程。
        2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    return win_rate, avg_premium  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_stock_history(  # 定义 _build_stock_history 函数，把这段可复用处理逻辑集中封装。
    actual_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    calendar_map: dict[str, str | None], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    next_cache: dict[str, str | None], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    move_cache: dict[tuple[str, str], tuple[float, float]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit: int = 8, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> StockHistoryResponse: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    safe_limit = _safe_limit(limit, default=8, max_value=30) # 设置 safe_limit，保存后续处理需要使用的值。
    db_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DragonTiger)  # 执行数据库查询，读取后续接口或计算需要的数据。
        .where(DragonTiger.code == code) # 调用这行代码对应的处理能力，推进当前业务流程。
        .where(DragonTiger.date < actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        .order_by(DragonTiger.date.desc()) # 调用这行代码对应的处理能力，推进当前业务流程。
        .limit(safe_limit) # 调用这行代码对应的处理能力，推进当前业务流程。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    records: list[BacktestRecordResponse] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for row in db_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        next_open, next_close = _estimate_next_move( # 调用这行代码对应的处理能力，推进当前业务流程。
            code=row.code, # 设置 code，保存后续处理需要使用的值。
            date=row.date, # 设置 date，保存后续处理需要使用的值。
            session=session, # 设置 session，保存后续处理需要使用的值。
            calendar_map=calendar_map, # 设置 calendar_map，保存后续处理需要使用的值。
            next_cache=next_cache, # 设置 next_cache，保存后续处理需要使用的值。
            move_cache=move_cache, # 设置 move_cache，保存后续处理需要使用的值。
        )
        records.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            BacktestRecordResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
                date=row.date, # 设置 date，保存后续处理需要使用的值。
                type=row.type, # 设置 type，保存后续处理需要使用的值。
                next_open=next_open, # 设置 next_open，保存后续处理需要使用的值。
                next_close=next_close, # 设置 next_close，保存后续处理需要使用的值。
            )
        )

    win_rate, avg_premium = _build_stats(records) # 调用这行代码对应的处理能力，推进当前业务流程。
    return StockHistoryResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        win_rate=win_rate, # 设置 win_rate，保存后续处理需要使用的值。
        avg_premium=avg_premium, # 设置 avg_premium，保存后续处理需要使用的值。
        records=records, # 设置 records，保存后续处理需要使用的值。
    )


def build_seat_history(  # 定义 build_seat_history 函数，把这段可复用处理逻辑集中封装。
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seat_name: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    period: str = "day1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit: int = 20, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> StockHistoryResponse: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _, actual_date = resolve_date(date) # 调用这行代码对应的处理能力，推进当前业务流程。
    normalized = str(seat_name or "").strip() # 设置 normalized，保存后续处理需要使用的值。
    if not normalized:  # 判断 not normalized，决定是否进入这个处理分支。
        return StockHistoryResponse()  # 返回当前函数的处理结果或页面要渲染的结构。

    safe_limit = _safe_limit(limit, default=20, max_value=80) # 设置 safe_limit，保存后续处理需要使用的值。
    normalized_period = "day3" if period == "day3" else "day1" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    calendar_map = _load_calendar_map(session) # 设置 calendar_map，保存后续处理需要使用的值。
    next_cache: dict[str, str | None] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    move_cache: dict[tuple[str, str], tuple[float, float]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。

    rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DragonTiger, DragonSeat)  # 执行数据库查询，读取后续接口或计算需要的数据。
        .join(DragonSeat, DragonSeat.dragon_id == DragonTiger.id) # 调用这行代码对应的处理能力，推进当前业务流程。
        .where(DragonTiger.date < actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        .where(DragonSeat.period == normalized_period) # 调用这行代码对应的处理能力，推进当前业务流程。
        .where(DragonSeat.seat_name == normalized) # 调用这行代码对应的处理能力，推进当前业务流程。
        .order_by(DragonTiger.date.desc(), DragonSeat.amount.desc()) # 调用这行代码对应的处理能力，推进当前业务流程。
        .limit(safe_limit) # 调用这行代码对应的处理能力，推进当前业务流程。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    records: list[BacktestRecordResponse] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[tuple[str, str, str, float]] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for dragon, seat in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        dedup_key = ( # 设置 dedup_key，保存后续处理需要使用的值。
            str(dragon.date or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            str(dragon.code or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            str(seat.direction or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            round(float(seat.amount or 0.0), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        if dedup_key in seen:  # 判断 dedup_key in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(dedup_key) # 调用这行代码对应的处理能力，推进当前业务流程。

        next_open, next_close = _estimate_next_move( # 调用这行代码对应的处理能力，推进当前业务流程。
            code=dragon.code, # 设置 code，保存后续处理需要使用的值。
            date=dragon.date, # 设置 date，保存后续处理需要使用的值。
            session=session, # 设置 session，保存后续处理需要使用的值。
            calendar_map=calendar_map, # 设置 calendar_map，保存后续处理需要使用的值。
            next_cache=next_cache, # 设置 next_cache，保存后续处理需要使用的值。
            move_cache=move_cache, # 设置 move_cache，保存后续处理需要使用的值。
        )
        records.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            BacktestRecordResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
                date=dragon.date, # 设置 date，保存后续处理需要使用的值。
                name=dragon.name, # 设置 name，保存后续处理需要使用的值。
                type="\u51c0\u4e70\u5165" if seat.direction == "buy" else "\u51c0\u5356\u51fa", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                next_open=next_open, # 设置 next_open，保存后续处理需要使用的值。
                next_close=next_close, # 设置 next_close，保存后续处理需要使用的值。
            )
        )

    win_rate, avg_premium = _build_stats(records) # 调用这行代码对应的处理能力，推进当前业务流程。
    return StockHistoryResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        win_rate=win_rate, # 设置 win_rate，保存后续处理需要使用的值。
        avg_premium=avg_premium, # 设置 avg_premium，保存后续处理需要使用的值。
        records=records, # 设置 records，保存后续处理需要使用的值。
    )


def build_dragon_list(date: str, session: Session) -> list[DragonTigerResponse]:  # 定义 build_dragon_list 函数，把这段可复用处理逻辑集中封装。
    """Build dragon list with seats and historical backtest data."""
    _, actual_date = resolve_date(date) # 调用这行代码对应的处理能力，推进当前业务流程。

    raw_dragons = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DragonTiger).where(DragonTiger.date == actual_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    if not raw_dragons:  # 判断 not raw_dragons，决定是否进入这个处理分支。
        logger.warning("dragon_tiger empty data for date=%s", actual_date)  # 记录运行日志，用于观察流程状态和排查问题。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。

    db_dragons = _pick_unique_dragons(raw_dragons) # 设置 db_dragons，保存后续处理需要使用的值。
    if len(db_dragons) < len(raw_dragons):  # 判断 len(db_dragons) < len(raw_dragons)，决定是否进入这个处理分支。
        logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
            "dragon_tiger duplicate rows date=%s raw=%s unique=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            actual_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            len(raw_dragons), # 调用这行代码对应的处理能力，推进当前业务流程。
            len(db_dragons), # 调用这行代码对应的处理能力，推进当前业务流程。
        )

    dragon_ids = [int(d.id) for d in db_dragons if d.id is not None] # 设置 dragon_ids，保存后续处理需要使用的值。
    if not dragon_ids:  # 判断 not dragon_ids，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。

    db_seats = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DragonSeat).where(DragonSeat.dragon_id.in_(dragon_ids))  # type: ignore
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    seats_map: dict[int, dict[str, dict[str, list[DragonSeat]]]] = defaultdict( # 调用这行代码对应的处理能力，推进当前业务流程。
        lambda: defaultdict(lambda: defaultdict(list)) # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    for seat in db_seats:  # 遍历数据集合，逐项执行同一套处理逻辑。
        seats_map[seat.dragon_id][seat.period][seat.direction].append(seat) # 调用这行代码对应的处理能力，推进当前业务流程。

    calendar_map = _load_calendar_map(session) # 设置 calendar_map，保存后续处理需要使用的值。
    next_cache: dict[str, str | None] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    move_cache: dict[tuple[str, str], tuple[float, float]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    dragon_codes = sorted( # 设置 dragon_codes，保存后续处理需要使用的值。
        {
            str(item.code or "").strip() # 调用这行代码对应的处理能力，推进当前业务流程。
            for item in db_dragons  # 遍历数据集合，逐项执行同一套处理逻辑。
            if str(item.code or "").strip()  # 判断 str(item.code or "").strip()，决定是否进入这个处理分支。
        }
    )
    sector_map = _load_dragon_sector_map(actual_date, dragon_codes, session) # 设置 sector_map，保存后续处理需要使用的值。

    results: list[DragonTigerResponse] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for dragon in db_dragons:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if dragon.id is None:  # 判断 dragon.id is None，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

        comp_raw = json.loads(dragon.composition) if dragon.composition else {} # 设置 comp_raw，保存后续处理需要使用的值。
        composition = CompositionResponse( # 设置 composition，保存后续处理需要使用的值。
            institution=comp_raw.get("institution", 0), # 设置 institution，保存后续处理需要使用的值。
            youzi=comp_raw.get("youzi", 0), # 设置 youzi，保存后续处理需要使用的值。
            north=comp_raw.get("north", 0), # 设置 north，保存后续处理需要使用的值。
            retail=comp_raw.get("retail", 0), # 设置 retail，保存后续处理需要使用的值。
        )

        board_period = _infer_board_period(str(dragon.reason or "")) # 设置 board_period，保存后续处理需要使用的值。

        day1_buy = seats_map[dragon.id]["day1"]["buy"] # 设置 day1_buy，保存后续处理需要使用的值。
        day1_sell = seats_map[dragon.id]["day1"]["sell"] # 设置 day1_sell，保存后续处理需要使用的值。
        day1 = DragonSeatsResponse( # 设置 day1，保存后续处理需要使用的值。
            buy_seats=_normalize_seats(day1_buy), # 设置 buy_seats，保存后续处理需要使用的值。
            sell_seats=_normalize_seats(day1_sell), # 设置 sell_seats，保存后续处理需要使用的值。
        )

        day3_buy = seats_map[dragon.id]["day3"]["buy"] # 设置 day3_buy，保存后续处理需要使用的值。
        day3_sell = seats_map[dragon.id]["day3"]["sell"] # 设置 day3_sell，保存后续处理需要使用的值。
        day3 = DragonSeatsResponse( # 设置 day3，保存后续处理需要使用的值。
            buy_seats=_normalize_seats(day3_buy), # 设置 buy_seats，保存后续处理需要使用的值。
            sell_seats=_normalize_seats(day3_sell), # 设置 sell_seats，保存后续处理需要使用的值。
        )

        effective_net_amount = _calc_effective_net_amount( # 设置 effective_net_amount，保存后续处理需要使用的值。
            board_period=board_period, # 设置 board_period，保存后续处理需要使用的值。
            day1_buy=day1_buy, # 设置 day1_buy，保存后续处理需要使用的值。
            day1_sell=day1_sell, # 设置 day1_sell，保存后续处理需要使用的值。
            day3_buy=day3_buy, # 设置 day3_buy，保存后续处理需要使用的值。
            day3_sell=day3_sell, # 设置 day3_sell，保存后续处理需要使用的值。
            fallback_net_amount=float(dragon.net_amount or 0.0), # 设置 fallback_net_amount，保存后续处理需要使用的值。
        )

        # Keep only the active period seats for current row to simplify frontend rendering.
        if board_period == "day3":  # 判断 board_period == "day3"，决定是否进入这个处理分支。
            day1 = DragonSeatsResponse(buy_seats=[], sell_seats=[]) # 设置 day1，保存后续处理需要使用的值。
        else:  # 处理上一个条件不成立时的备用逻辑。
            day3 = DragonSeatsResponse(buy_seats=[], sell_seats=[]) # 设置 day3，保存后续处理需要使用的值。

        active_seats = ( # 设置 active_seats，保存后续处理需要使用的值。
            day3.buy_seats + day3.sell_seats # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if board_period == "day3"  # 判断 board_period == "day3"，决定是否进入这个处理分支。
            else day1.buy_seats + day1.sell_seats  # 处理上一个条件不成立时的备用逻辑。
        )
        featured_youzi_names, has_twang = _extract_sidebar_marks(active_seats) # 调用这行代码对应的处理能力，推进当前业务流程。
        sectors = sector_map.get(str(dragon.code or "").strip(), []) # 设置 sectors，保存后续处理需要使用的值。
        primary_sector = sectors[0] if sectors else "\u672a\u5206\u7c7b" # 设置 primary_sector，保存后续处理需要使用的值。

        stock_history = _build_stock_history( # 设置 stock_history，保存后续处理需要使用的值。
            actual_date=actual_date, # 设置 actual_date，保存后续处理需要使用的值。
            code=dragon.code, # 设置 code，保存后续处理需要使用的值。
            session=session, # 设置 session，保存后续处理需要使用的值。
            calendar_map=calendar_map, # 设置 calendar_map，保存后续处理需要使用的值。
            next_cache=next_cache, # 设置 next_cache，保存后续处理需要使用的值。
            move_cache=move_cache, # 设置 move_cache，保存后续处理需要使用的值。
        )

        results.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            DragonTigerResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
                code=dragon.code, # 设置 code，保存后续处理需要使用的值。
                name=dragon.name, # 设置 name，保存后续处理需要使用的值。
                price=dragon.price, # 设置 price，保存后续处理需要使用的值。
                limit_pct=dragon.limit_pct, # 设置 limit_pct，保存后续处理需要使用的值。
                reason=dragon.reason, # 设置 reason，保存后续处理需要使用的值。
                net_amount=effective_net_amount, # 设置 net_amount，保存后续处理需要使用的值。
                type=dragon.type, # 设置 type，保存后续处理需要使用的值。
                score=dragon.score, # 设置 score，保存后续处理需要使用的值。
                composition=composition, # 设置 composition，保存后续处理需要使用的值。
                stock_history=stock_history, # 设置 stock_history，保存后续处理需要使用的值。
                day1=day1, # 设置 day1，保存后续处理需要使用的值。
                day3=day3, # 设置 day3，保存后续处理需要使用的值。
                board_period=board_period, # 设置 board_period，保存后续处理需要使用的值。
                board_label=_board_label(board_period), # 设置 board_label，保存后续处理需要使用的值。
                featured_youzi_names=featured_youzi_names, # 设置 featured_youzi_names，保存后续处理需要使用的值。
                has_twang=has_twang, # 设置 has_twang，保存后续处理需要使用的值。
                sectors=sectors, # 设置 sectors，保存后续处理需要使用的值。
                primary_sector=primary_sector, # 设置 primary_sector，保存后续处理需要使用的值。
            )
        )

    return results  # 返回当前函数的处理结果或页面要渲染的结构。


def build_dragon_sector_summary(  # 定义 build_dragon_sector_summary 函数，把这段可复用处理逻辑集中封装。
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[DragonSectorSummaryResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _, actual_date = resolve_date(date) # 调用这行代码对应的处理能力，推进当前业务流程。
    raw_dragons = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DragonTiger).where(DragonTiger.date == actual_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    if not raw_dragons:  # 判断 not raw_dragons，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。

    db_dragons = _pick_unique_dragons(raw_dragons) # 设置 db_dragons，保存后续处理需要使用的值。
    dragon_ids = [int(item.id) for item in db_dragons if item.id is not None] # 设置 dragon_ids，保存后续处理需要使用的值。
    if not dragon_ids:  # 判断 not dragon_ids，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。

    db_seats = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DragonSeat).where(DragonSeat.dragon_id.in_(dragon_ids))  # type: ignore[arg-type]
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    seats_map: dict[int, dict[str, dict[str, list[DragonSeat]]]] = defaultdict( # 调用这行代码对应的处理能力，推进当前业务流程。
        lambda: defaultdict(lambda: defaultdict(list)) # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    for seat in db_seats:  # 遍历数据集合，逐项执行同一套处理逻辑。
        seats_map[seat.dragon_id][seat.period][seat.direction].append(seat) # 调用这行代码对应的处理能力，推进当前业务流程。

    best_by_code: dict[str, tuple[float, int, dict[str, float]]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for dragon in db_dragons:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if dragon.id is None:  # 判断 dragon.id is None，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        code = str(dragon.code or "").strip() # 设置 code，保存后续处理需要使用的值。
        if not code:  # 判断 not code，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

        board_period = _infer_board_period(str(dragon.reason or "")) # 设置 board_period，保存后续处理需要使用的值。
        day1_buy = seats_map[dragon.id]["day1"]["buy"] # 设置 day1_buy，保存后续处理需要使用的值。
        day1_sell = seats_map[dragon.id]["day1"]["sell"] # 设置 day1_sell，保存后续处理需要使用的值。
        day3_buy = seats_map[dragon.id]["day3"]["buy"] # 设置 day3_buy，保存后续处理需要使用的值。
        day3_sell = seats_map[dragon.id]["day3"]["sell"] # 设置 day3_sell，保存后续处理需要使用的值。

        active_buy, active_sell = _resolve_active_raw_seats( # 调用这行代码对应的处理能力，推进当前业务流程。
            board_period=board_period, # 设置 board_period，保存后续处理需要使用的值。
            day1_buy=day1_buy, # 设置 day1_buy，保存后续处理需要使用的值。
            day1_sell=day1_sell, # 设置 day1_sell，保存后续处理需要使用的值。
            day3_buy=day3_buy, # 设置 day3_buy，保存后续处理需要使用的值。
            day3_sell=day3_sell, # 设置 day3_sell，保存后续处理需要使用的值。
        )
        net_amount = _calc_effective_net_amount( # 设置 net_amount，保存后续处理需要使用的值。
            board_period=board_period, # 设置 board_period，保存后续处理需要使用的值。
            day1_buy=day1_buy, # 设置 day1_buy，保存后续处理需要使用的值。
            day1_sell=day1_sell, # 设置 day1_sell，保存后续处理需要使用的值。
            day3_buy=day3_buy, # 设置 day3_buy，保存后续处理需要使用的值。
            day3_sell=day3_sell, # 设置 day3_sell，保存后续处理需要使用的值。
            fallback_net_amount=float(dragon.net_amount or 0.0), # 设置 fallback_net_amount，保存后续处理需要使用的值。
        )
        categories = _calc_category_net_amounts(active_buy, active_sell) # 设置 categories，保存后续处理需要使用的值。
        candidate = (net_amount, int(dragon.score or 0), categories) # 设置 candidate，保存后续处理需要使用的值。

        previous = best_by_code.get(code) # 设置 previous，保存后续处理需要使用的值。
        if previous is None:  # 判断 previous is None，决定是否进入这个处理分支。
            best_by_code[code] = candidate # 执行当前语句，完成该位置对应的数据处理或流程控制。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

        candidate_key = (abs(candidate[0]), candidate[1]) # 设置 candidate_key，保存后续处理需要使用的值。
        previous_key = (abs(previous[0]), previous[1]) # 设置 previous_key，保存后续处理需要使用的值。
        if candidate_key > previous_key:  # 判断 candidate_key > previous_key，决定是否进入这个处理分支。
            best_by_code[code] = candidate # 执行当前语句，完成该位置对应的数据处理或流程控制。

    codes = sorted(best_by_code.keys()) # 设置 codes，保存后续处理需要使用的值。
    sector_map = _load_dragon_sector_map(actual_date, codes, session) # 设置 sector_map，保存后续处理需要使用的值。

    sector_codes: dict[str, set[str]] = defaultdict(set) # 调用这行代码对应的处理能力，推进当前业务流程。
    sector_totals: dict[str, dict[str, float]] = defaultdict( # 调用这行代码对应的处理能力，推进当前业务流程。
        lambda: { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "total": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "institution": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "youzi": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "retail": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "quant": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "north": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
    )

    for code, (net_amount, _score, categories) in best_by_code.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
        sectors = sector_map.get(code, []) # 设置 sectors，保存后续处理需要使用的值。
        primary_sector = sectors[0] if sectors else "\u672a\u5206\u7c7b" # 设置 primary_sector，保存后续处理需要使用的值。

        sector_codes[primary_sector].add(code) # 调用这行代码对应的处理能力，推进当前业务流程。
        totals = sector_totals[primary_sector] # 设置 totals，保存后续处理需要使用的值。
        totals["total"] += float(net_amount or 0.0) # 调用这行代码对应的处理能力，推进当前业务流程。
        totals["institution"] += float(categories.get("institution", 0.0)) # 调用这行代码对应的处理能力，推进当前业务流程。
        totals["youzi"] += float(categories.get("youzi", 0.0)) # 调用这行代码对应的处理能力，推进当前业务流程。
        totals["retail"] += float(categories.get("retail", 0.0)) # 调用这行代码对应的处理能力，推进当前业务流程。
        totals["quant"] += float(categories.get("quant", 0.0)) # 调用这行代码对应的处理能力，推进当前业务流程。
        totals["north"] += float(categories.get("north", 0.0)) # 调用这行代码对应的处理能力，推进当前业务流程。

    summaries: list[DragonSectorSummaryResponse] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for name, codes_set in sector_codes.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
        totals = sector_totals[name] # 设置 totals，保存后续处理需要使用的值。
        summaries.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            DragonSectorSummaryResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
                name=name, # 设置 name，保存后续处理需要使用的值。
                stock_count=len(codes_set), # 设置 stock_count，保存后续处理需要使用的值。
                codes=sorted(codes_set), # 设置 codes，保存后续处理需要使用的值。
                total_net_amount=round(totals["total"], 2), # 设置 total_net_amount，保存后续处理需要使用的值。
                institution_net_amount=round(totals["institution"], 2), # 设置 institution_net_amount，保存后续处理需要使用的值。
                youzi_net_amount=round(totals["youzi"], 2), # 设置 youzi_net_amount，保存后续处理需要使用的值。
                retail_net_amount=round(totals["retail"], 2), # 设置 retail_net_amount，保存后续处理需要使用的值。
                quant_net_amount=round(totals["quant"], 2), # 设置 quant_net_amount，保存后续处理需要使用的值。
                north_net_amount=round(totals["north"], 2), # 设置 north_net_amount，保存后续处理需要使用的值。
            )
        )

    summaries.sort( # 调用这行代码对应的处理能力，推进当前业务流程。
        key=lambda item: (abs(float(item.total_net_amount or 0.0)), item.stock_count), # 设置 key，保存后续处理需要使用的值。
        reverse=True, # 设置 reverse，保存后续处理需要使用的值。
    )
    return summaries  # 返回当前函数的处理结果或页面要渲染的结构。


