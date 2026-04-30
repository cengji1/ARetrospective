"""
文件说明：首页复盘快照服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。

from sqlmodel import Session, select  # 导入依赖模块或业务对象，供后续代码使用。

from app.models.tables import (  # 导入依赖模块或业务对象，供后续代码使用。
    DailyMarket, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyLimitUp, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyFried, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyPromotion, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonTiger, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    JiuyanActionStock, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.models.responses import (  # 导入依赖模块或业务对象，供后续代码使用。
    SnapshotData, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    MarketResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    CoreCompareResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    MarketIndexResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    MarketSentimentResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    CycleResultResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    YesterdayStatsResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    PromotionStatResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    LimitUpStockResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    FriedStockResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.utils.date_utils import resolve_date  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("snapshot") # 设置 logger，保存后续处理需要使用的值。


def _normalize_stock_code(value: str) -> str:  # 定义 _normalize_stock_code 函数，把这段可复用处理逻辑集中封装。
    digits = re.sub(r"\D", "", str(value or "")) # 设置 digits，保存后续处理需要使用的值。
    return digits[-6:] if len(digits) >= 6 else digits  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_jiuyan_stock_map(date: str, session: Session) -> dict[str, JiuyanActionStock]:  # 定义 _build_jiuyan_stock_map 函数，把这段可复用处理逻辑集中封装。
    rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(JiuyanActionStock)  # 执行数据库查询，读取后续接口或计算需要的数据。
        .where(JiuyanActionStock.date == date) # 调用这行代码对应的处理能力，推进当前业务流程。
        .order_by(JiuyanActionStock.board_order, JiuyanActionStock.stock_order) # 调用这行代码对应的处理能力，推进当前业务流程。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    by_code: dict[str, JiuyanActionStock] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        code = _normalize_stock_code(row.code) # 设置 code，保存后续处理需要使用的值。
        if code and code not in by_code:  # 判断 code and code not in by_code，决定是否进入这个处理分支。
            by_code[code] = row # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return by_code  # 返回当前函数的处理结果或页面要渲染的结构。


def _merge_jiuyan_analysis(stock: LimitUpStockResponse, jiuyan: JiuyanActionStock | None) -> LimitUpStockResponse:  # 定义 _merge_jiuyan_analysis 函数，把这段可复用处理逻辑集中封装。
    if jiuyan is None:  # 判断 jiuyan is None，决定是否进入这个处理分支。
        return stock  # 返回当前函数的处理结果或页面要渲染的结构。
    stock.analysis_title = str(jiuyan.analysis_title or "").strip() # 调用这行代码对应的处理能力，推进当前业务流程。
    stock.analysis = str(jiuyan.analysis or "").strip() # 调用这行代码对应的处理能力，推进当前业务流程。
    stock.board_hint = str(jiuyan.board_hint or "").strip() # 调用这行代码对应的处理能力，推进当前业务流程。
    stock.article_url = str(jiuyan.article_url or "").strip() # 调用这行代码对应的处理能力，推进当前业务流程。
    return stock  # 返回当前函数的处理结果或页面要渲染的结构。

# 周期阶段元数据
PHASE_META = { # 设置 PHASE_META，保存后续处理需要使用的值。
    "freezing": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "冰点期", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "description": "市场极度低迷，连板高度塌陷，亏钱效应弥漫。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "suggestion": "空仓观望，耐心等待转折信号", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "color": "#6b7280", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "chaos": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "混沌期", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "description": "市场方向不明，题材轮动散乱。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "suggestion": "极小仓试错，只做确定性最高的辨识度龙头", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "color": "#8b5cf6", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "brewing": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "发酵期", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "description": "主线初现端倪，核心个股开始晋级。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "suggestion": "弱转强低吸龙头首阴，关注晋级确认信号", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "color": "#22c55e", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "consensus": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "一致期", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "description": "市场形成一致预期，主线明确。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "suggestion": "排板打板顺势加仓，重点关注主线龙头", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "color": "#3b82f6", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "climax": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "高潮期", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "description": "情绪极度亢奋，涨停遍地开花。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "suggestion": "持股兑现利润，不追高接力，警惕次日分歧", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "color": "#ef4444", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "ebb": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "退潮期", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "description": "高位股集体崩塌，亏钱效应急剧扩大。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "suggestion": "果断清仓离场，严格止损", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "color": "#f97316", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
}


def _get_temperature(score: int) -> str:  # 定义 _get_temperature 函数，把这段可复用处理逻辑集中封装。
    """根据情绪评分计算温度"""
    if score >= 80:  # 判断 score >= 80，决定是否进入这个处理分支。
        return "过热"  # 返回当前函数的处理结果或页面要渲染的结构。
    if score >= 60:  # 判断 score >= 60，决定是否进入这个处理分支。
        return "偏热"  # 返回当前函数的处理结果或页面要渲染的结构。
    if score >= 40:  # 判断 score >= 40，决定是否进入这个处理分支。
        return "温和"  # 返回当前函数的处理结果或页面要渲染的结构。
    if score >= 20:  # 判断 score >= 20，决定是否进入这个处理分支。
        return "偏冷"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "冰点"  # 返回当前函数的处理结果或页面要渲染的结构。


def _format_fried_rate(raw: float) -> str:  # 定义 _format_fried_rate 函数，把这段可复用处理逻辑集中封装。
    """DB 纯数字 → 带 % 的 string"""
    return f"{raw}%"  # 返回当前函数的处理结果或页面要渲染的结构。


def _format_premium(raw: float) -> str:  # 定义 _format_premium 函数，把这段可复用处理逻辑集中封装。
    """DB 纯数字 → 带 +/- 和 % 的 string"""
    sign = "+" if raw >= 0 else "" # 设置 sign，保存后续处理需要使用的值。
    return f"{sign}{raw}%"  # 返回当前函数的处理结果或页面要渲染的结构。


def _pick_previous_market(actual_date: str, session: Session) -> DailyMarket | None:  # 定义 _pick_previous_market 函数，把这段可复用处理逻辑集中封装。
    rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DailyMarket)  # 执行数据库查询，读取后续接口或计算需要的数据。
        .where(DailyMarket.date < actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        .order_by(DailyMarket.date.desc()) # 调用这行代码对应的处理能力，推进当前业务流程。
        .limit(30) # 调用这行代码对应的处理能力，推进当前业务流程。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if not _is_market_data_empty(row):  # 判断 not _is_market_data_empty(row)，决定是否进入这个处理分支。
            return row  # 返回当前函数的处理结果或页面要渲染的结构。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_indices(  # 定义 _build_indices 函数，把这段可复用处理逻辑集中封装。
    market: DailyMarket, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    previous_market: DailyMarket | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[MarketIndexResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """从 DailyMarket 组装 4 个指数"""
    def fmt_change(val: float) -> tuple[str, str]:  # 定义 fmt_change 函数，把这段可复用处理逻辑集中封装。
        sign = "+" if val >= 0 else "" # 设置 sign，保存后续处理需要使用的值。
        return f"{sign}{val:.2f}%", "up" if val >= 0 else "down"  # 返回当前函数的处理结果或页面要渲染的结构。

    sh_change_str, sh_status = fmt_change(market.sh_change) # 调用这行代码对应的处理能力，推进当前业务流程。
    sz_change_str, sz_status = fmt_change(market.sz_change) # 调用这行代码对应的处理能力，推进当前业务流程。
    cy_change_str, cy_status = fmt_change(market.cy_change) # 调用这行代码对应的处理能力，推进当前业务流程。

    north_is_ready = abs(float(market.north_flow or 0.0)) >= 0.01 # 设置 north_is_ready，保存后续处理需要使用的值。
    north_sign = "+" if market.north_flow >= 0 else "" # 设置 north_sign，保存后续处理需要使用的值。
    north_status = ( # 设置 north_status，保存后续处理需要使用的值。
        "up" if market.north_flow > 0 else "down" if market.north_flow < 0 else "flat" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    north_change = "待更新" # 设置 north_change，保存后续处理需要使用的值。
    if north_is_ready:  # 判断 north_is_ready，决定是否进入这个处理分支。
        if previous_market is not None:  # 判断 previous_market is not None，决定是否进入这个处理分支。
            delta = market.north_flow - previous_market.north_flow # 设置 delta，保存后续处理需要使用的值。
            north_change = f"较昨{delta:+.1f}亿" # 设置 north_change，保存后续处理需要使用的值。
        else:  # 处理上一个条件不成立时的备用逻辑。
            north_change = "较昨--" # 设置 north_change，保存后续处理需要使用的值。

    return [  # 返回当前函数的处理结果或页面要渲染的结构。
        MarketIndexResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
            name="上证指数", # 设置 name，保存后续处理需要使用的值。
            value=f"{market.sh_index:.2f}", # 设置 value，保存后续处理需要使用的值。
            change=sh_change_str, # 设置 change，保存后续处理需要使用的值。
            amount=f"{market.total_amount:.0f}亿", # 设置 amount，保存后续处理需要使用的值。
            status=sh_status, # 设置 status，保存后续处理需要使用的值。
        ),
        MarketIndexResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
            name="深证成指", # 设置 name，保存后续处理需要使用的值。
            value=f"{market.sz_index:.2f}", # 设置 value，保存后续处理需要使用的值。
            change=sz_change_str, # 设置 change，保存后续处理需要使用的值。
            amount="", # 设置 amount，保存后续处理需要使用的值。
            status=sz_status, # 设置 status，保存后续处理需要使用的值。
        ),
        MarketIndexResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
            name="创业板指", # 设置 name，保存后续处理需要使用的值。
            value=f"{market.cy_index:.2f}", # 设置 value，保存后续处理需要使用的值。
            change=cy_change_str, # 设置 change，保存后续处理需要使用的值。
            amount="", # 设置 amount，保存后续处理需要使用的值。
            status=cy_status, # 设置 status，保存后续处理需要使用的值。
        ),
        MarketIndexResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
            name="北向资金", # 设置 name，保存后续处理需要使用的值。
            value=f"{north_sign}{market.north_flow:.1f}亿" if north_is_ready else "--", # 设置 value，保存后续处理需要使用的值。
            change=north_change, # 设置 change，保存后续处理需要使用的值。
            amount="", # 设置 amount，保存后续处理需要使用的值。
            status=north_status, # 设置 status，保存后续处理需要使用的值。
        ),
    ]


def _build_core_compare(  # 定义 _build_core_compare 函数，把这段可复用处理逻辑集中封装。
    market: DailyMarket, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    previous_market: DailyMarket | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    promotion_stats: list[PromotionStatResponse], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    previous_promotions: list[DailyPromotion], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> CoreCompareResponse | None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if previous_market is None:  # 判断 previous_market is None，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    current_total = sum(int(item.total or 0) for item in promotion_stats) # 设置 current_total，保存后续处理需要使用的值。
    current_success = sum(int(item.success or 0) for item in promotion_stats) # 设置 current_success，保存后续处理需要使用的值。
    current_rate = (current_success / current_total * 100) if current_total > 0 else 0.0 # 设置 current_rate，保存后续处理需要使用的值。

    prev_total = sum(int(item.total or 0) for item in previous_promotions) # 设置 prev_total，保存后续处理需要使用的值。
    prev_success = sum(int(item.success or 0) for item in previous_promotions) # 设置 prev_success，保存后续处理需要使用的值。
    prev_rate = (prev_success / prev_total * 100) if prev_total > 0 else 0.0 # 设置 prev_rate，保存后续处理需要使用的值。

    return CoreCompareResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        baseline_date=previous_market.date, # 设置 baseline_date，保存后续处理需要使用的值。
        limit_up_delta=int(market.limit_up_count or 0) - int(previous_market.limit_up_count or 0), # 设置 limit_up_delta，保存后续处理需要使用的值。
        limit_down_delta=int(market.limit_down_count or 0) - int(previous_market.limit_down_count or 0), # 设置 limit_down_delta，保存后续处理需要使用的值。
        promotion_success_delta=current_success - prev_success, # 设置 promotion_success_delta，保存后续处理需要使用的值。
        promotion_rate_delta=round(current_rate - prev_rate, 2), # 设置 promotion_rate_delta，保存后续处理需要使用的值。
        total_amount_delta=round(float(market.total_amount or 0.0) - float(previous_market.total_amount or 0.0), 2), # 设置 total_amount_delta，保存后续处理需要使用的值。
    )


def _build_synthetic_market(date: str) -> DailyMarket:  # 定义 _build_synthetic_market 函数，把这段可复用处理逻辑集中封装。
    return DailyMarket(  # 返回当前函数的处理结果或页面要渲染的结构。
        date=date, # 设置 date，保存后续处理需要使用的值。
        sh_index=0, # 设置 sh_index，保存后续处理需要使用的值。
        sz_index=0, # 设置 sz_index，保存后续处理需要使用的值。
        cy_index=0, # 设置 cy_index，保存后续处理需要使用的值。
        sh_change=0, # 设置 sh_change，保存后续处理需要使用的值。
        sz_change=0, # 设置 sz_change，保存后续处理需要使用的值。
        cy_change=0, # 设置 cy_change，保存后续处理需要使用的值。
        north_flow=0, # 设置 north_flow，保存后续处理需要使用的值。
        total_amount=0, # 设置 total_amount，保存后续处理需要使用的值。
        up_count=0, # 设置 up_count，保存后续处理需要使用的值。
        down_count=0, # 设置 down_count，保存后续处理需要使用的值。
        flat_count=0, # 设置 flat_count，保存后续处理需要使用的值。
        limit_up_count=0, # 设置 limit_up_count，保存后续处理需要使用的值。
        limit_down_count=0, # 设置 limit_down_count，保存后续处理需要使用的值。
        sentiment_score=0, # 设置 sentiment_score，保存后续处理需要使用的值。
        yesterday_score=0, # 设置 yesterday_score，保存后续处理需要使用的值。
        fried_rate=0, # 设置 fried_rate，保存后续处理需要使用的值。
        yesterday_premium=0, # 设置 yesterday_premium，保存后续处理需要使用的值。
        cycle_phase="", # 设置 cycle_phase，保存后续处理需要使用的值。
        created_at="", # 设置 created_at，保存后续处理需要使用的值。
        yd_total_count=0, # 设置 yd_total_count，保存后续处理需要使用的值。
        yd_avg_pct=0, # 设置 yd_avg_pct，保存后续处理需要使用的值。
        yd_success_rate=0, # 设置 yd_success_rate，保存后续处理需要使用的值。
        yd_fail_rate=0, # 设置 yd_fail_rate，保存后续处理需要使用的值。
        yd_green_rate=0, # 设置 yd_green_rate，保存后续处理需要使用的值。
        yd_profit_effect="Neutral", # 设置 yd_profit_effect，保存后续处理需要使用的值。
    )


def _is_market_data_empty(market: DailyMarket) -> bool:  # 定义 _is_market_data_empty 函数，把这段可复用处理逻辑集中封装。
    return (  # 返回当前函数的处理结果或页面要渲染的结构。
        market.sh_index == 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and market.sz_index == 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and market.cy_index == 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and market.total_amount == 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )


def _is_distribution_empty(market: DailyMarket) -> bool:  # 定义 _is_distribution_empty 函数，把这段可复用处理逻辑集中封装。
    return market.up_count == 0 and market.down_count == 0 and market.flat_count == 0  # 返回当前函数的处理结果或页面要渲染的结构。


def _fill_market_with_recent_non_empty(  # 定义 _fill_market_with_recent_non_empty 函数，把这段可复用处理逻辑集中封装。
    market: DailyMarket, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    actual_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> bool: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fallback = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DailyMarket)  # 执行数据库查询，读取后续接口或计算需要的数据。
        .where(DailyMarket.date <= actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        .order_by(DailyMarket.date.desc()) # 调用这行代码对应的处理能力，推进当前业务流程。
        .limit(120) # 调用这行代码对应的处理能力，推进当前业务流程。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    source = next((item for item in fallback if not _is_market_data_empty(item)), None) # 设置 source，保存后续处理需要使用的值。
    if source is None:  # 判断 source is None，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    # 只回填指数与成交额，保留当日涨跌家数、涨停数和情绪分等更实时的统计字段。
    market.sh_index = source.sh_index # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market.sz_index = source.sz_index # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market.cy_index = source.cy_index # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market.sh_change = source.sh_change # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market.sz_change = source.sz_change # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market.cy_change = source.cy_change # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market.total_amount = source.total_amount # 执行当前语句，完成该位置对应的数据处理或流程控制。
    logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
        f"daily_market {actual_date} 指数区块为空，指数与成交额回退到 {source.date}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    return True  # 返回当前函数的处理结果或页面要渲染的结构。


def _fill_distribution_with_recent_non_empty(  # 定义 _fill_distribution_with_recent_non_empty 函数，把这段可复用处理逻辑集中封装。
    market: DailyMarket, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    actual_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> bool: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fallback = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DailyMarket)  # 执行数据库查询，读取后续接口或计算需要的数据。
        .where(DailyMarket.date <= actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        .order_by(DailyMarket.date.desc()) # 调用这行代码对应的处理能力，推进当前业务流程。
        .limit(120) # 调用这行代码对应的处理能力，推进当前业务流程。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    source = next( # 设置 source，保存后续处理需要使用的值。
        (
            item # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for item in fallback  # 遍历数据集合，逐项执行同一套处理逻辑。
            if not _is_distribution_empty(item)  # 判断 not _is_distribution_empty(item)，决定是否进入这个处理分支。
        ),
        None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    if source is None:  # 判断 source is None，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    market.up_count = source.up_count # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market.down_count = source.down_count # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market.flat_count = source.flat_count # 执行当前语句，完成该位置对应的数据处理或流程控制。
    logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
        f"daily_market {actual_date} 涨跌分布为空，回退到 {source.date}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    return True  # 返回当前函数的处理结果或页面要渲染的结构。


def _repair_market_metrics(  # 定义 _repair_market_metrics 函数，把这段可复用处理逻辑集中封装。
    market: DailyMarket, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stocks_count: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fried_count: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    force_counts: bool = False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    # 若 market 行缺失，至少用当日 stocks/fried 数量补齐核心指标。
    if stocks_count > 0 and (force_counts or market.limit_up_count == 0):  # 判断 stocks_count > 0 and (force_counts or market.limit_up_count == 0)，决定是否进入这个处理分支。
        market.limit_up_count = stocks_count # 执行当前语句，完成该位置对应的数据处理或流程控制。

    total = stocks_count + fried_count # 设置 total，保存后续处理需要使用的值。
    if total > 0 and (force_counts or market.fried_rate == 0):  # 判断 total > 0 and (force_counts or market.fried_rate == 0)，决定是否进入这个处理分支。
        market.fried_rate = round((fried_count / total) * 100, 2) # 调用这行代码对应的处理能力，推进当前业务流程。

    if (force_counts or market.sentiment_score == 0) and market.limit_up_count > 0:  # 判断 (force_counts or market.sentiment_score == 0) and market.limit_up_count > 0，决定是否进入这个处理分支。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            from app.services.sentiment import calculate_sentiment_score  # 导入依赖模块或业务对象，供后续代码使用。

            market.sentiment_score = calculate_sentiment_score( # 调用这行代码对应的处理能力，推进当前业务流程。
                limitup_count=market.limit_up_count, # 设置 limitup_count，保存后续处理需要使用的值。
                fried_rate=market.fried_rate, # 设置 fried_rate，保存后续处理需要使用的值。
                yesterday_premium=market.yesterday_premium, # 设置 yesterday_premium，保存后续处理需要使用的值。
            )
        except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            pass # 执行当前语句，完成该位置对应的数据处理或流程控制。


def build_snapshot(date: str, session: Session) -> SnapshotData:  # 定义 build_snapshot 函数，把这段可复用处理逻辑集中封装。
    """从 DB 查 5 张表 → 组装 SnapshotData"""
    requested_date, actual_date = resolve_date(date) # 调用这行代码对应的处理能力，推进当前业务流程。

    # 1. 查 daily_market
    market = session.get(DailyMarket, actual_date) # 设置 market，保存后续处理需要使用的值。
    needs_market_repair = market is None # 设置 needs_market_repair，保存后续处理需要使用的值。

    if not market:  # 判断 not market，决定是否进入这个处理分支。
        # 创建合成 DailyMarket（全部字段为默认值），允许后续正常组装 stocks 等数据
        logger.warning(f"daily_market 无 {actual_date} 数据，使用合成 market 继续组装")  # 记录运行日志，用于观察流程状态和排查问题。
        market = _build_synthetic_market(actual_date) # 设置 market，保存后续处理需要使用的值。

    market_data_available = not _is_market_data_empty(market) # 设置 market_data_available，保存后续处理需要使用的值。
    if not market_data_available:  # 判断 not market_data_available，决定是否进入这个处理分支。
        needs_market_repair = True # 设置 needs_market_repair，保存后续处理需要使用的值。
        logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
            "daily_market %s is empty; keep snapshot market section pending", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            actual_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        market_data_available = _fill_market_with_recent_non_empty(market, actual_date, session) # 回填最近有效交易日的指数与成交额，避免前端态势感知显示 0.00。
        _fill_distribution_with_recent_non_empty(market, actual_date, session) # 调用这行代码对应的处理能力，推进当前业务流程。
    elif _is_distribution_empty(market):  # 判断 _is_distribution_empty(market)，决定是否进入这个处理分支。
        _fill_distribution_with_recent_non_empty(market, actual_date, session) # 调用这行代码对应的处理能力，推进当前业务流程。

    # 2. 查涨停股
    db_stocks = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DailyLimitUp).where(DailyLimitUp.date == actual_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    jiuyan_stocks = _build_jiuyan_stock_map(actual_date, session) # 设置 jiuyan_stocks，保存后续处理需要使用的值。
    stocks = [ # 设置 stocks，保存后续处理需要使用的值。
        _merge_jiuyan_analysis( # 调用这行代码对应的处理能力，推进当前业务流程。
            LimitUpStockResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
                **{k: v for k, v in s.__dict__.items()
                   if k not in ("_sa_instance_state", "id", "date", "concepts")},  # 判断 k not in ("_sa_instance_state", "id", "date", "concepts")},，决定是否进入这个处理分支。
                concepts=json.loads(s.concepts) if s.concepts else [], # 设置 concepts，保存后续处理需要使用的值。
            ),
            jiuyan_stocks.get(_normalize_stock_code(s.code)), # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        for s in db_stocks  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]

    # 3. 查炸板股
    db_fried = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DailyFried).where(DailyFried.date == actual_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    fried_stocks = [ # 设置 fried_stocks，保存后续处理需要使用的值。
        FriedStockResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
            **{k: v for k, v in s.__dict__.items()
               if k not in ("_sa_instance_state", "id", "date", "concepts")},  # 判断 k not in ("_sa_instance_state", "id", "date", "concepts")},，决定是否进入这个处理分支。
            concepts=json.loads(s.concepts) if s.concepts else [], # 设置 concepts，保存后续处理需要使用的值。
        )
        for s in db_fried  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]

    _repair_market_metrics( # 调用这行代码对应的处理能力，推进当前业务流程。
        market=market, # 设置 market，保存后续处理需要使用的值。
        stocks_count=len(stocks), # 设置 stocks_count，保存后续处理需要使用的值。
        fried_count=len(fried_stocks), # 设置 fried_count，保存后续处理需要使用的值。
        force_counts=needs_market_repair, # 设置 force_counts，保存后续处理需要使用的值。
    )

    # 4. 查晋级率
    db_promotion = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DailyPromotion).where(DailyPromotion.date == actual_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    promotion_stats = [ # 设置 promotion_stats，保存后续处理需要使用的值。
        PromotionStatResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
            from_board=p.from_board, # 设置 from_board，保存后续处理需要使用的值。
            to_board=p.to_board, # 设置 to_board，保存后续处理需要使用的值。
            total=p.total, # 设置 total，保存后续处理需要使用的值。
            success=p.success, # 设置 success，保存后续处理需要使用的值。
            rate=p.rate, # 设置 rate，保存后续处理需要使用的值。
        )
        for p in db_promotion  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]

    # 5. 查龙虎榜代码列表
    db_dragons = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DragonTiger.code).where(DragonTiger.date == actual_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    dragon_codes = list(db_dragons) # 设置 dragon_codes，保存后续处理需要使用的值。

    # 组装指数（含北向较昨对比）
    previous_market = _pick_previous_market(actual_date, session) # 设置 previous_market，保存后续处理需要使用的值。
    previous_market = _pick_previous_market(actual_date, session) # 设置 previous_market，保存后续处理需要使用的值。
    indices = ( # 设置 indices，保存后续处理需要使用的值。
        _build_indices(market, previous_market=previous_market) # 调用这行代码对应的处理能力，推进当前业务流程。
        if market_data_available  # 判断 market_data_available，决定是否进入这个处理分支。
        else []  # 处理上一个条件不成立时的备用逻辑。
    )

    previous_promotions: list[DailyPromotion] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if previous_market is not None:  # 判断 previous_market is not None，决定是否进入这个处理分支。
        previous_promotions = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyPromotion).where(DailyPromotion.date == previous_market.date)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    # 组装情绪
    sentiment = MarketSentimentResponse( # 设置 sentiment，保存后续处理需要使用的值。
        score=market.sentiment_score, # 设置 score，保存后续处理需要使用的值。
        temperature=_get_temperature(market.sentiment_score), # 设置 temperature，保存后续处理需要使用的值。
        limit_up_count=market.limit_up_count, # 设置 limit_up_count，保存后续处理需要使用的值。
        limit_down_count=market.limit_down_count, # 设置 limit_down_count，保存后续处理需要使用的值。
        fried_rate=_format_fried_rate(market.fried_rate), # 设置 fried_rate，保存后续处理需要使用的值。
        yesterday_premium=_format_premium(market.yesterday_premium), # 设置 yesterday_premium，保存后续处理需要使用的值。
    )

    # 组装昨日涨停表现
    yesterday_stats = YesterdayStatsResponse( # 设置 yesterday_stats，保存后续处理需要使用的值。
        date=actual_date, # 设置 date，保存后续处理需要使用的值。
        total_count=market.yd_total_count, # 设置 total_count，保存后续处理需要使用的值。
        avg_pct=market.yd_avg_pct, # 设置 avg_pct，保存后续处理需要使用的值。
        success_rate=market.yd_success_rate, # 设置 success_rate，保存后续处理需要使用的值。
        fail_rate=market.yd_fail_rate, # 设置 fail_rate，保存后续处理需要使用的值。
        green_rate=market.yd_green_rate, # 设置 green_rate，保存后续处理需要使用的值。
        profit_effect=market.yd_profit_effect, # 设置 profit_effect，保存后续处理需要使用的值。
    )

    # 组装周期判定
    phase_key = market.cycle_phase if market.cycle_phase in PHASE_META else "chaos" # 设置 phase_key，保存后续处理需要使用的值。
    meta = PHASE_META[phase_key] # 设置 meta，保存后续处理需要使用的值。
    cycle_result = CycleResultResponse( # 设置 cycle_result，保存后续处理需要使用的值。
        phase=phase_key, # 设置 phase，保存后续处理需要使用的值。
        label=meta["label"], # 设置 label，保存后续处理需要使用的值。
        description=meta["description"], # 设置 description，保存后续处理需要使用的值。
        suggestion=meta["suggestion"], # 设置 suggestion，保存后续处理需要使用的值。
        color=meta["color"], # 设置 color，保存后续处理需要使用的值。
        confidence=market.cycle_confidence if market.cycle_confidence > 0 else 75, # 设置 confidence，保存后续处理需要使用的值。
    )

    # 组装市场概览
    market_resp = MarketResponse( # 设置 market_resp，保存后续处理需要使用的值。
        indices=indices, # 设置 indices，保存后续处理需要使用的值。
        sentiment=sentiment, # 设置 sentiment，保存后续处理需要使用的值。
        distribution={ # 设置 distribution，保存后续处理需要使用的值。
            "up": market.up_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "down": market.down_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "flat": market.flat_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        core_compare=_build_core_compare( # 设置 core_compare，保存后续处理需要使用的值。
            market=market, # 设置 market，保存后续处理需要使用的值。
            previous_market=previous_market, # 设置 previous_market，保存后续处理需要使用的值。
            promotion_stats=promotion_stats, # 设置 promotion_stats，保存后续处理需要使用的值。
            previous_promotions=previous_promotions, # 设置 previous_promotions，保存后续处理需要使用的值。
        ),
    )

    return SnapshotData(  # 返回当前函数的处理结果或页面要渲染的结构。
        requested_date=requested_date, # 设置 requested_date，保存后续处理需要使用的值。
        actual_date=actual_date, # 设置 actual_date，保存后续处理需要使用的值。
        market_data_available=market_data_available, # 设置 market_data_available，保存后续处理需要使用的值。
        market=market_resp, # 设置 market，保存后续处理需要使用的值。
        stocks=stocks, # 设置 stocks，保存后续处理需要使用的值。
        fried_stocks=fried_stocks, # 设置 fried_stocks，保存后续处理需要使用的值。
        promotion_stats=promotion_stats, # 设置 promotion_stats，保存后续处理需要使用的值。
        yesterday_stats=yesterday_stats, # 设置 yesterday_stats，保存后续处理需要使用的值。
        cycle_result=cycle_result, # 设置 cycle_result，保存后续处理需要使用的值。
        dragon_codes=dragon_codes, # 设置 dragon_codes，保存后续处理需要使用的值。
    )


def _empty_snapshot(requested_date: str, actual_date: str) -> SnapshotData:  # 定义 _empty_snapshot 函数，把这段可复用处理逻辑集中封装。
    """无数据时的空快照"""
    return SnapshotData(  # 返回当前函数的处理结果或页面要渲染的结构。
        requested_date=requested_date, # 设置 requested_date，保存后续处理需要使用的值。
        actual_date=actual_date, # 设置 actual_date，保存后续处理需要使用的值。
        market=MarketResponse( # 设置 market，保存后续处理需要使用的值。
            indices=[], # 设置 indices，保存后续处理需要使用的值。
            sentiment=MarketSentimentResponse( # 设置 sentiment，保存后续处理需要使用的值。
                score=0, temperature="冰点", # 设置 score，保存后续处理需要使用的值。
                limit_up_count=0, limit_down_count=0, # 设置 limit_up_count，保存后续处理需要使用的值。
                fried_rate="0%", yesterday_premium="0%", # 设置 fried_rate，保存后续处理需要使用的值。
            ),
            distribution={"up": 0, "down": 0, "flat": 0}, # 设置 distribution，保存后续处理需要使用的值。
        ),
        stocks=[], # 设置 stocks，保存后续处理需要使用的值。
        fried_stocks=[], # 设置 fried_stocks，保存后续处理需要使用的值。
        promotion_stats=[], # 设置 promotion_stats，保存后续处理需要使用的值。
        yesterday_stats=YesterdayStatsResponse( # 设置 yesterday_stats，保存后续处理需要使用的值。
            date=actual_date, total_count=0, avg_pct=0.0, # 设置 date，保存后续处理需要使用的值。
            success_rate=0.0, fail_rate=0.0, green_rate=0.0, # 设置 success_rate，保存后续处理需要使用的值。
            profit_effect="Neutral", # 设置 profit_effect，保存后续处理需要使用的值。
        ),
        cycle_result=None, # 设置 cycle_result，保存后续处理需要使用的值。
        dragon_codes=[], # 设置 dragon_codes，保存后续处理需要使用的值。
    )
