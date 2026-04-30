"""
文件说明：板块与题材统计服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。

from sqlmodel import Session, select  # 导入依赖模块或业务对象，供后续代码使用。

from app.models.responses import (  # 导入依赖模块或业务对象，供后续代码使用。
    CapitalFlowResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    JiuyanActionStockResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    LimitUpStockResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    SectorDetailResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.models.tables import DailyLimitUp, DailySector  # 导入依赖模块或业务对象，供后续代码使用。
from app.services.board_aliases import canonicalize_board_label  # 导入依赖模块或业务对象，供后续代码使用。
from app.services.jiuyan_action import build_jiuyan_action  # 导入依赖模块或业务对象，供后续代码使用。
from app.utils.date_utils import resolve_date  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("sector") # 设置 logger，保存后续处理需要使用的值。

_GENERIC_JIUYAN_BOARD_NAMES = {"公告", "其他", "ST板块"} # 设置 _GENERIC_JIUYAN_BOARD_NAMES，保存后续处理需要使用的值。
_BOARD_HINT_PATTERN = re.compile(r"(\d+)(?:天)?(\d+)板") # 设置 _BOARD_HINT_PATTERN，保存后续处理需要使用的值。
_PLAIN_BOARD_PATTERN = re.compile(r"(\d+)板") # 设置 _PLAIN_BOARD_PATTERN，保存后续处理需要使用的值。


def _empty_capital_flow() -> CapitalFlowResponse:  # 定义 _empty_capital_flow 函数，把这段可复用处理逻辑集中封装。
    return CapitalFlowResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        main_force={"buy": 0, "sell": 0}, # 设置 main_force，保存后续处理需要使用的值。
        retail={"buy": 0, "sell": 0}, # 设置 retail，保存后续处理需要使用的值。
        institution={"buy": 0, "sell": 0}, # 设置 institution，保存后续处理需要使用的值。
        net_inflow=0.0, # 设置 net_inflow，保存后续处理需要使用的值。
    )


def _parse_pct_change(text: str) -> float:  # 定义 _parse_pct_change 函数，把这段可复用处理逻辑集中封装。
    raw = str(text or "").replace("%", "").replace("+", "").strip() # 设置 raw，保存后续处理需要使用的值。
    if not raw:  # 判断 not raw，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return float(raw)  # 返回当前函数的处理结果或页面要渲染的结构。
    except ValueError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_board_hint(board_hint: str) -> int:  # 定义 _parse_board_hint 函数，把这段可复用处理逻辑集中封装。
    text = str(board_hint or "").strip() # 设置 text，保存后续处理需要使用的值。
    if not text:  # 判断 not text，决定是否进入这个处理分支。
        return 0  # 返回当前函数的处理结果或页面要渲染的结构。

    match = _BOARD_HINT_PATTERN.search(text) # 设置 match，保存后续处理需要使用的值。
    if match:  # 判断 match，决定是否进入这个处理分支。
        return int(match.group(2))  # 返回当前函数的处理结果或页面要渲染的结构。

    plain = _PLAIN_BOARD_PATTERN.search(text) # 设置 plain，保存后续处理需要使用的值。
    if plain:  # 判断 plain，决定是否进入这个处理分支。
        return int(plain.group(1))  # 返回当前函数的处理结果或页面要渲染的结构。
    return 0  # 返回当前函数的处理结果或页面要渲染的结构。


def _jiuyan_concepts(board_name: str, fallback: DailyLimitUp | None) -> list[str]:  # 定义 _jiuyan_concepts 函数，把这段可复用处理逻辑集中封装。
    concepts = json.loads(fallback.concepts) if fallback and fallback.concepts else [] # 设置 concepts，保存后续处理需要使用的值。
    normalized = str(board_name or "").strip() # 设置 normalized，保存后续处理需要使用的值。
    if (  # 判断 (，决定是否进入这个处理分支。
        normalized # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and normalized not in _GENERIC_JIUYAN_BOARD_NAMES # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and normalized not in concepts # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return [normalized, *concepts]  # 返回当前函数的处理结果或页面要渲染的结构。
    return concepts  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_limitup_stock_from_jiuyan(  # 定义 _build_limitup_stock_from_jiuyan 函数，把这段可复用处理逻辑集中封装。
    *,
    stock: JiuyanActionStockResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    board_name: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fallback: DailyLimitUp | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> LimitUpStockResponse: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    concepts = _jiuyan_concepts(board_name, fallback) # 设置 concepts，保存后续处理需要使用的值。
    reason = str(stock.analysis or stock.analysis_title or "").strip() # 设置 reason，保存后续处理需要使用的值。
    if not reason and fallback is not None:  # 判断 not reason and fallback is not None，决定是否进入这个处理分支。
        reason = str(fallback.reason or "").strip() # 设置 reason，保存后续处理需要使用的值。

    return LimitUpStockResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        code=str(stock.code or "").strip(), # 设置 code，保存后续处理需要使用的值。
        name=str(stock.name or (fallback.name if fallback is not None else "")).strip(), # 设置 name，保存后续处理需要使用的值。
        limit_pct=( # 设置 limit_pct，保存后续处理需要使用的值。
            float(fallback.limit_pct) # 调用这行代码对应的处理能力，推进当前业务流程。
            if fallback is not None  # 判断 fallback is not None，决定是否进入这个处理分支。
            else _parse_pct_change(stock.pct_change)  # 处理上一个条件不成立时的备用逻辑。
        ),
        price=( # 设置 price，保存后续处理需要使用的值。
            str(fallback.price) # 调用这行代码对应的处理能力，推进当前业务流程。
            if fallback is not None  # 判断 fallback is not None，决定是否进入这个处理分支。
            else str(stock.latest_price or "").strip()  # 处理上一个条件不成立时的备用逻辑。
        ),
        amount=float(fallback.amount) if fallback is not None else 0.0, # 设置 amount，保存后续处理需要使用的值。
        float_val=float(fallback.float_val) if fallback is not None else 0.0, # 设置 float_val，保存后续处理需要使用的值。
        total_val=float(fallback.total_val) if fallback is not None else 0.0, # 设置 total_val，保存后续处理需要使用的值。
        turnover=float(fallback.turnover) if fallback is not None else 0.0, # 设置 turnover，保存后续处理需要使用的值。
        seal_money=float(fallback.seal_money) if fallback is not None else 0.0, # 设置 seal_money，保存后续处理需要使用的值。
        first_time=( # 设置 first_time，保存后续处理需要使用的值。
            str(fallback.first_time) # 调用这行代码对应的处理能力，推进当前业务流程。
            if fallback is not None  # 判断 fallback is not None，决定是否进入这个处理分支。
            else str(stock.limit_time or "").strip()  # 处理上一个条件不成立时的备用逻辑。
        ),
        seal_time=( # 设置 seal_time，保存后续处理需要使用的值。
            str(fallback.seal_time) # 调用这行代码对应的处理能力，推进当前业务流程。
            if fallback is not None  # 判断 fallback is not None，决定是否进入这个处理分支。
            else str(stock.limit_time or "").strip()  # 处理上一个条件不成立时的备用逻辑。
        ),
        open_count=int(fallback.open_count) if fallback is not None else 0, # 设置 open_count，保存后续处理需要使用的值。
        board=int(fallback.board) if fallback is not None else _parse_board_hint(stock.board_hint), # 设置 board，保存后续处理需要使用的值。
        concepts=concepts, # 设置 concepts，保存后续处理需要使用的值。
        reason=reason, # 设置 reason，保存后续处理需要使用的值。
    )


def _build_jiuyan_sectors(date: str, session: Session) -> list[SectorDetailResponse]:  # 定义 _build_jiuyan_sectors 函数，把这段可复用处理逻辑集中封装。
    payload = build_jiuyan_action(date, session) # 设置 payload，保存后续处理需要使用的值。
    if not payload.boards:  # 判断 not payload.boards，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。

    db_stocks = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DailyLimitUp).where(DailyLimitUp.date == payload.actual_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    stocks_by_code = { # 设置 stocks_by_code，保存后续处理需要使用的值。
        str(row.code or "").strip(): row # 调用这行代码对应的处理能力，推进当前业务流程。
        for row in db_stocks  # 遍历数据集合，逐项执行同一套处理逻辑。
        if str(row.code or "").strip()  # 判断 str(row.code or "").strip()，决定是否进入这个处理分支。
    }

    results: list[SectorDetailResponse] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for board in payload.boards:  # 遍历数据集合，逐项执行同一套处理逻辑。
        canonical = canonicalize_board_label(board.name, board.topic_reason) # 设置 canonical，保存后续处理需要使用的值。
        stocks = [ # 设置 stocks，保存后续处理需要使用的值。
            _build_limitup_stock_from_jiuyan( # 调用这行代码对应的处理能力，推进当前业务流程。
                stock=stock, # 设置 stock，保存后续处理需要使用的值。
                board_name=board.name, # 设置 board_name，保存后续处理需要使用的值。
                fallback=stocks_by_code.get(str(stock.code or "").strip()), # 设置 fallback，保存后续处理需要使用的值。
            )
            for stock in board.stocks  # 遍历数据集合，逐项执行同一套处理逻辑。
        ]
        results.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            SectorDetailResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
                name=board.name, # 设置 name，保存后续处理需要使用的值。
                limit_up_count=board.stock_count, # 设置 limit_up_count，保存后续处理需要使用的值。
                fried_count=0, # 设置 fried_count，保存后续处理需要使用的值。
                total_seal_money=round(sum(item.seal_money for item in stocks), 2), # 设置 total_seal_money，保存后续处理需要使用的值。
                sector_change="", # 设置 sector_change，保存后续处理需要使用的值。
                stocks=stocks, # 设置 stocks，保存后续处理需要使用的值。
                catalyst=board.topic_reason or None, # 设置 catalyst，保存后续处理需要使用的值。
                logic=board.topic_reason or None, # 设置 logic，保存后续处理需要使用的值。
                sustainability=None, # 设置 sustainability，保存后续处理需要使用的值。
                capital_flow=_empty_capital_flow(), # 设置 capital_flow，保存后续处理需要使用的值。
                source_type="jiuyan_action", # 设置 source_type，保存后续处理需要使用的值。
                raw_name=board.name, # 设置 raw_name，保存后续处理需要使用的值。
                canonical_key=canonical.key, # 设置 canonical_key，保存后续处理需要使用的值。
                canonical_label=canonical.label, # 设置 canonical_label，保存后续处理需要使用的值。
            )
        )
    return results  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_daily_sector_rows(actual_date: str, session: Session) -> list[SectorDetailResponse]:  # 定义 _build_daily_sector_rows 函数，把这段可复用处理逻辑集中封装。
    db_sectors = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DailySector).where(DailySector.date == actual_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    if not db_sectors:  # 判断 not db_sectors，决定是否进入这个处理分支。
        logger.warning("daily_sector missing date=%s", actual_date)  # 记录运行日志，用于观察流程状态和排查问题。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。

    db_stocks = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DailyLimitUp).where(DailyLimitUp.date == actual_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    sector_stocks_map: dict[str, list[DailyLimitUp]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for stock in db_stocks:  # 遍历数据集合，逐项执行同一套处理逻辑。
        concepts = json.loads(stock.concepts) if stock.concepts else [] # 设置 concepts，保存后续处理需要使用的值。
        if concepts:  # 判断 concepts，决定是否进入这个处理分支。
            sector_stocks_map.setdefault(concepts[0], []).append(stock) # 调用这行代码对应的处理能力，推进当前业务流程。

    results: list[SectorDetailResponse] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for sector in db_sectors:  # 遍历数据集合，逐项执行同一套处理逻辑。
        canonical = canonicalize_board_label( # 设置 canonical，保存后续处理需要使用的值。
            sector.sector_name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            f"{sector.catalyst or ''}\n{sector.logic or ''}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        flow_detail = json.loads(sector.capital_flow_detail) if sector.capital_flow_detail else {} # 设置 flow_detail，保存后续处理需要使用的值。
        capital_flow = CapitalFlowResponse( # 设置 capital_flow，保存后续处理需要使用的值。
            main_force=flow_detail.get("mainForce", {"buy": 0, "sell": 0}), # 设置 main_force，保存后续处理需要使用的值。
            retail=flow_detail.get("retail", {"buy": 0, "sell": 0}), # 设置 retail，保存后续处理需要使用的值。
            institution=flow_detail.get("institution", {"buy": 0, "sell": 0}), # 设置 institution，保存后续处理需要使用的值。
            net_inflow=sector.net_inflow, # 设置 net_inflow，保存后续处理需要使用的值。
        )

        matched = sector_stocks_map.get(sector.sector_name, []) # 设置 matched，保存后续处理需要使用的值。
        stocks = [ # 设置 stocks，保存后续处理需要使用的值。
            LimitUpStockResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
                code=stock.code, # 设置 code，保存后续处理需要使用的值。
                name=stock.name, # 设置 name，保存后续处理需要使用的值。
                limit_pct=stock.limit_pct, # 设置 limit_pct，保存后续处理需要使用的值。
                price=stock.price, # 设置 price，保存后续处理需要使用的值。
                amount=stock.amount, # 设置 amount，保存后续处理需要使用的值。
                float_val=stock.float_val, # 设置 float_val，保存后续处理需要使用的值。
                total_val=stock.total_val, # 设置 total_val，保存后续处理需要使用的值。
                turnover=stock.turnover, # 设置 turnover，保存后续处理需要使用的值。
                seal_money=stock.seal_money, # 设置 seal_money，保存后续处理需要使用的值。
                first_time=stock.first_time, # 设置 first_time，保存后续处理需要使用的值。
                seal_time=stock.seal_time, # 设置 seal_time，保存后续处理需要使用的值。
                open_count=stock.open_count, # 设置 open_count，保存后续处理需要使用的值。
                board=stock.board, # 设置 board，保存后续处理需要使用的值。
                concepts=json.loads(stock.concepts) if stock.concepts else [], # 设置 concepts，保存后续处理需要使用的值。
                reason=stock.reason, # 设置 reason，保存后续处理需要使用的值。
            )
            for stock in matched  # 遍历数据集合，逐项执行同一套处理逻辑。
        ]

        results.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            SectorDetailResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
                name=sector.sector_name, # 设置 name，保存后续处理需要使用的值。
                limit_up_count=sector.limit_up_count, # 设置 limit_up_count，保存后续处理需要使用的值。
                fried_count=sector.fried_count, # 设置 fried_count，保存后续处理需要使用的值。
                total_seal_money=sector.total_seal_money, # 设置 total_seal_money，保存后续处理需要使用的值。
                sector_change=sector.sector_change, # 设置 sector_change，保存后续处理需要使用的值。
                stocks=stocks, # 设置 stocks，保存后续处理需要使用的值。
                catalyst=sector.catalyst or None, # 设置 catalyst，保存后续处理需要使用的值。
                logic=sector.logic or None, # 设置 logic，保存后续处理需要使用的值。
                sustainability=sector.sustainability or None, # 设置 sustainability，保存后续处理需要使用的值。
                capital_flow=capital_flow, # 设置 capital_flow，保存后续处理需要使用的值。
                source_type="daily_sector", # 设置 source_type，保存后续处理需要使用的值。
                raw_name=sector.sector_name, # 设置 raw_name，保存后续处理需要使用的值。
                canonical_key=canonical.key, # 设置 canonical_key，保存后续处理需要使用的值。
                canonical_label=canonical.label, # 设置 canonical_label，保存后续处理需要使用的值。
            )
        )

    results.sort(key=lambda item: item.limit_up_count, reverse=True) # 调用这行代码对应的处理能力，推进当前业务流程。
    return results  # 返回当前函数的处理结果或页面要渲染的结构。


def build_sectors(date: str, session: Session) -> list[SectorDetailResponse]:  # 定义 build_sectors 函数，把这段可复用处理逻辑集中封装。
    """Assemble the daily sector list, preferring Jiuyan curated boards when available."""
    _requested_date, actual_date = resolve_date(date) # 调用这行代码对应的处理能力，推进当前业务流程。

    jiuyan_results = _build_jiuyan_sectors(actual_date, session) # 设置 jiuyan_results，保存后续处理需要使用的值。
    if jiuyan_results:  # 判断 jiuyan_results，决定是否进入这个处理分支。
        return jiuyan_results  # 返回当前函数的处理结果或页面要渲染的结构。

    return _build_daily_sector_rows(actual_date, session)  # 返回当前函数的处理结果或页面要渲染的结构。
