"""
文件说明：后端 API 响应模型集合。
作用：规定首页、复盘、龙虎榜、竞价、诊断、NewsNow 等接口返回的数据结构。
"""

import time  # 导入依赖模块或业务对象，供后续代码使用。
from typing import TypeVar, Generic, Optional  # 导入依赖模块或业务对象，供后续代码使用。

from pydantic import Field  # 导入依赖模块或业务对象，供后续代码使用。

from app.models.base import CamelModel as CamelSQLModel, RequestModel  # 导入依赖模块或业务对象，供后续代码使用。

T = TypeVar("T") # 设置 T，保存后续处理需要使用的值。


class ApiResponse(CamelSQLModel, Generic[T]):  # 定义 ApiResponse 类，用来描述数据模型、配置或业务对象。
    """Unified API envelope."""
    code: int = 0              # 0=成功，400/403/404/500=错误
    data: Optional[T] = None   # 业务数据
    message: str = ""          # 错误时的提示信息
    timestamp: int = 0         # 服务器毫秒时间戳

    @classmethod # 给下面的函数或类添加框架约定的额外能力。
    def ok(cls, data: T = None) -> "ApiResponse[T]":  # 定义 ok 函数，把这段可复用处理逻辑集中封装。
        return cls(code=0, data=data, timestamp=int(time.time() * 1000))  # 返回当前函数的处理结果或页面要渲染的结构。

    @classmethod # 给下面的函数或类添加框架约定的额外能力。
    def error(cls, code: int, message: str) -> "ApiResponse":  # 定义 error 函数，把这段可复用处理逻辑集中封装。
        return cls(code=code, message=message, timestamp=int(time.time() * 1000))  # 返回当前函数的处理结果或页面要渲染的结构。


# ===================================================================
# GET /api/daily/snapshot 响应模型
# ===================================================================

class MarketIndexResponse(CamelSQLModel):  # 定义 MarketIndexResponse 类，用来描述数据模型、配置或业务对象。
    name: str          # "上证指数"|"深证成指"|"创业板指"|"北向资金"
    value: str         # "2865.90" 或 "+85.4亿"
    change: str        # "+1.25%" 或 "流入"
    amount: str        # "4500亿" 或 ""
    status: str        # "up"|"down"


class MarketSentimentResponse(CamelSQLModel):  # 定义 MarketSentimentResponse 类，用来描述数据模型、配置或业务对象。
    score: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    temperature: str                # "过热"|"偏热"|"温和"|"偏冷"|"冰点"
    limit_up_count: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_down_count: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fried_rate: str                 # "15.5%" -> string，带百分号
    yesterday_premium: str          # "+2.3%" -> string，带百分号和正负号


class CoreCompareResponse(CamelSQLModel):  # 定义 CoreCompareResponse 类，用来描述数据模型、配置或业务对象。
    baseline_date: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_up_delta: int | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_down_delta: int | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    promotion_success_delta: int | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    promotion_rate_delta: float | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    total_amount_delta: float | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。


class CycleResultResponse(CamelSQLModel):  # 定义 CycleResultResponse 类，用来描述数据模型、配置或业务对象。
    phase: str         # "freezing"|"chaos"|"brewing"|"consensus"|"climax"|"ebb"
    label: str         # "冰点期"|"混沌期"|...
    description: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    suggestion: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    color: str         # "#6b7280"
    confidence: int    # 0~100


class YesterdayStatsResponse(CamelSQLModel):  # 定义 YesterdayStatsResponse 类，用来描述数据模型、配置或业务对象。
    date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    total_count: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    avg_pct: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    success_rate: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fail_rate: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    green_rate: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    profit_effect: str  # "Strong"|"Neutral"|"Weak"


class PromotionStatResponse(CamelSQLModel):  # 定义 PromotionStatResponse 类，用来描述数据模型、配置或业务对象。
    from_board: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    to_board: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    total: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    success: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    rate: float # 执行当前语句，完成该位置对应的数据处理或流程控制。


class LimitUpStockResponse(CamelSQLModel):  # 定义 LimitUpStockResponse 类，用来描述数据模型、配置或业务对象。
    code: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_pct: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    price: str          # 必须 string
    amount: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    float_val: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    total_val: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    turnover: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seal_money: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    first_time: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seal_time: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    open_count: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    board: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    concepts: list[str]  # 从 JSON string 解析后返回 list
    reason: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    analysis_title: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    analysis: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    board_hint: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    article_url: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


class FriedStockResponse(LimitUpStockResponse):  # 定义 FriedStockResponse 类，用来描述数据模型、配置或业务对象。
    max_limit_pct: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    break_time: str # 执行当前语句，完成该位置对应的数据处理或流程控制。


class MarketResponse(CamelSQLModel):  # 定义 MarketResponse 类，用来描述数据模型、配置或业务对象。
    indices: list[MarketIndexResponse] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sentiment: MarketSentimentResponse # 执行当前语句，完成该位置对应的数据处理或流程控制。
    distribution: dict   # {"up": 3800, "down": 1200, "flat": 150}
    core_compare: CoreCompareResponse | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。

class SnapshotData(CamelSQLModel):  # 定义 SnapshotData 类，用来描述数据模型、配置或业务对象。
    requested_date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    actual_date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market_data_available: bool = True  # 标识 daily_market 记录是否存在
    market: MarketResponse # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stocks: list[LimitUpStockResponse] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fried_stocks: list[FriedStockResponse] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    promotion_stats: list[PromotionStatResponse] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    yesterday_stats: YesterdayStatsResponse # 执行当前语句，完成该位置对应的数据处理或流程控制。
    cycle_result: CycleResultResponse | None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    dragon_codes: list[str]       # 该日龙虎榜个股代码列表


class JiuyanActionStockResponse(CamelSQLModel):  # 定义 JiuyanActionStockResponse 类，用来描述数据模型、配置或业务对象。
    stock_order: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    latest_price: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    board_hint: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    pct_change: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_time: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    analysis_title: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    analysis: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    article_url: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    article_id: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


class JiuyanActionBoardResponse(CamelSQLModel):  # 定义 JiuyanActionBoardResponse 类，用来描述数据模型、配置或业务对象。
    board_order: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    canonical_key: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    canonical_label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stock_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    topic_reason: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stocks: list[JiuyanActionStockResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


class JiuyanActionResponse(CamelSQLModel):  # 定义 JiuyanActionResponse 类，用来描述数据模型、配置或业务对象。
    requested_date: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    actual_date: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_url: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    diagram_url: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    board_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stock_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fetched_at: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    boards: list[JiuyanActionBoardResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


# Backward-compatible aliases during the jiuyang -> jiuyan rename.
JiuyangActionStockResponse = JiuyanActionStockResponse # 设置 JiuyangActionStockResponse，保存后续处理需要使用的值。
JiuyangActionBoardResponse = JiuyanActionBoardResponse # 设置 JiuyangActionBoardResponse，保存后续处理需要使用的值。
JiuyangActionResponse = JiuyanActionResponse # 设置 JiuyangActionResponse，保存后续处理需要使用的值。


# ===================================================================
# GET /api/diagnosis/stock response models
# ===================================================================

class StockDiagnosisDimensionResponse(CamelSQLModel):  # 定义 StockDiagnosisDimensionResponse 类，用来描述数据模型、配置或业务对象。
    emotion: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    money: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    trend: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    hotspot: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    position: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。


class StockDiagnosisEvidenceResponse(CamelSQLModel):  # 定义 StockDiagnosisEvidenceResponse 类，用来描述数据模型、配置或业务对象。
    id: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    title: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    published_at: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    url: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    entity_type: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    entity_key: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


class StockDiagnosisResponse(CamelSQLModel):  # 定义 StockDiagnosisResponse 类，用来描述数据模型、配置或业务对象。
    requested_date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    actual_date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    mode: str = "rules_only" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    engine_label: str = "规则引擎 v2" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    score: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    local_confidence: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    confidence: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    can_search_web: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    web_search_used: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    llm_used: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    abstain: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    dimensions: StockDiagnosisDimensionResponse = Field( # 调用这行代码对应的处理能力，推进当前业务流程。
        default_factory=StockDiagnosisDimensionResponse # 设置 default_factory，保存后续处理需要使用的值。
    )
    tags: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    comment: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    llm_summary: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    bull_case: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    bear_case: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    catalysts: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    risks: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    evidence_ids: list[int] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    evidence: list[StockDiagnosisEvidenceResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    updated_at: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


# ===================================================================
# GET /api/theme-analysis/stock response models
# ===================================================================

class StockThemeTagResponse(CamelSQLModel):  # 定义 StockThemeTagResponse 类，用来描述数据模型、配置或业务对象。
    key: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    score: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。


class StockThemeCatalystResponse(CamelSQLModel):  # 定义 StockThemeCatalystResponse 类，用来描述数据模型、配置或业务对象。
    theme_key: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    direction: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    us_driver: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


class StockThemeEvidenceResponse(CamelSQLModel):  # 定义 StockThemeEvidenceResponse 类，用来描述数据模型、配置或业务对象。
    id: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    title: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    raw_text: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_type: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fact_type: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    action_type: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_date: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    freshness_bucket: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    counterparty: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    quantity_signals: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    theme_candidates: list[StockThemeTagResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    source_strength_score: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    directness_score: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    evidence_score: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。


class StockThemeAnalysisResponse(CamelSQLModel):  # 定义 StockThemeAnalysisResponse 类，用来描述数据模型、配置或业务对象。
    requested_date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    actual_date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    mode: str = "close" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    version: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_status: str = "uncertain" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    primary_theme_key: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    primary_theme_label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    parent_theme_key: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    parent_theme_label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    confidence: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    timing_role: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_status: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_code: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_first_time: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    core_eligible: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    company_evidence_score: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market_confirmation_score: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    catalyst_alignment_score: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_alignment_score: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_note: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    peer_context: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    primary_theme: StockThemeTagResponse = Field(default_factory=StockThemeTagResponse) # 调用这行代码对应的处理能力，推进当前业务流程。
    secondary_themes: list[StockThemeTagResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    background_themes: list[StockThemeTagResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    driver_evidence: list[StockThemeEvidenceResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    linked_external_catalysts: list[StockThemeCatalystResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    updated_at: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


class StockThemeBoardStockResponse(CamelSQLModel):  # 定义 StockThemeBoardStockResponse 类，用来描述数据模型、配置或业务对象。
    code: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    board: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    amount: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    float_val: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    first_time: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seal_time: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    open_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reason: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    concepts: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    theme_status: str = "uncertain" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    primary_theme_key: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    primary_theme_label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    parent_theme_key: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    parent_theme_label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    confidence: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    timing_role: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_status: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_code: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_first_time: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    core_eligible: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    company_evidence_score: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market_confirmation_score: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_alignment_score: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_note: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    display_theme_key: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    display_theme_label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    member_tier: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    driver_evidence: list[StockThemeEvidenceResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


class StockThemeBoardGroupResponse(CamelSQLModel):  # 定义 StockThemeBoardGroupResponse 类，用来描述数据模型、配置或业务对象。
    group_key: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_key: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    group_kind: str = "display_theme" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_status: str = "known" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    parent_theme_key: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    parent_theme_label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    dominant_parent_labels: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    catalyst_type: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    catalyst_summary: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    catalyst_tags: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    manual_board_name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    manual_board_reason: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_heat_score: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stock_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    core_stock_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max_board: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    first_limit_time: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_code: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_first_time: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_status: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    member_counts: dict = Field(default_factory=dict) # 调用这行代码对应的处理能力，推进当前业务流程。
    role_counts: dict = Field(default_factory=dict) # 调用这行代码对应的处理能力，推进当前业务流程。
    stocks: list[StockThemeBoardStockResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


class StockThemeBattleLegResponse(CamelSQLModel):  # 定义 StockThemeBattleLegResponse 类，用来描述数据模型、配置或业务对象。
    leg_key: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leg_label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leg_role: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stock_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    pure_stock_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max_board: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_first_time: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    catalyst_summary: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    display_lenses: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    theme_keys: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


class StockThemeBattleResponse(CamelSQLModel):  # 定义 StockThemeBattleResponse 类，用来描述数据模型、配置或业务对象。
    battle_key: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    battle_label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    axis: str = "mainline" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    attention_score: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    cohesion_score: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    aggregation_mode: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ranking_index: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    display_lenses: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    primary_lens: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    secondary_lenses: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    theme_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    total_stock_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    pure_stock_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max_board: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    top_theme_label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    top_leader_name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    lead_leg: StockThemeBattleLegResponse | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    diffusion_legs: list[StockThemeBattleLegResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    parallel_legs: list[StockThemeBattleLegResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    lead_summary: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    diffusion_summary: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    parallel_summary: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    summary_sentence: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    manual_board_name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    manual_board_reason: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


class StockThemeBoardSummaryResponse(CamelSQLModel):  # 定义 StockThemeBoardSummaryResponse 类，用来描述数据模型、配置或业务对象。
    theme_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    strong_theme_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    emerging_theme_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    uncertain_stock_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    total_stock_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    battle_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    event_group_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    day_topology: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ranking_shape: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    top_battle_label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    top_theme_label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    top_leader_name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    top_battle_sentence: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    highest_board: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    manual_board_source: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    manual_board_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    manual_board_top_labels: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


class StockThemeBoardResponse(CamelSQLModel):  # 定义 StockThemeBoardResponse 类，用来描述数据模型、配置或业务对象。
    requested_date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    actual_date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    mode: str = "close" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    summary: StockThemeBoardSummaryResponse = Field(default_factory=StockThemeBoardSummaryResponse) # 调用这行代码对应的处理能力，推进当前业务流程。
    battles: list[StockThemeBattleResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    event_axis: list[StockThemeBoardGroupResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    themes: list[StockThemeBoardGroupResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    uncertain_stocks: list[StockThemeBoardStockResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


# ===================================================================
# GET /api/intraday/candidates response models
# ===================================================================

class IntradayCandidateResponse(CamelSQLModel):  # 定义 IntradayCandidateResponse 类，用来描述数据模型、配置或业务对象。
    code: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    snapshot_time: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    latest_price: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    pct_change: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    open_pct: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    high_pct: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    turnover: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    amount: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    volume: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_up_price: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    distance_to_limit: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    hit_limit_up: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    candidate_score: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    signal: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_price: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_amount: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_volume: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_at_limit: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_time: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


class IntradayAuctionOverviewResponse(CamelSQLModel):  # 定义 IntradayAuctionOverviewResponse 类，用来描述数据模型、配置或业务对象。
    total_candidates: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    at_limit_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    hit_limit_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_limit_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max_auction_amount: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max_auction_code: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max_auction_name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


class IntradaySnapshotResponse(CamelSQLModel):  # 定义 IntradaySnapshotResponse 类，用来描述数据模型、配置或业务对象。
    requested_date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    actual_date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    snapshot_time: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market_open: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stale: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    candidates: list[IntradayCandidateResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    auction_overview: IntradayAuctionOverviewResponse = Field( # 调用这行代码对应的处理能力，推进当前业务流程。
        default_factory=IntradayAuctionOverviewResponse # 设置 default_factory，保存后续处理需要使用的值。
    )


# ===================================================================
# GET /api/auction/snapshot response models
# ===================================================================

class AuctionPoolSummaryResponse(CamelSQLModel):  # 定义 AuctionPoolSummaryResponse 类，用来描述数据模型、配置或业务对象。
    tag: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    label: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。


class AuctionStockRowResponse(CamelSQLModel):  # 定义 AuctionStockRowResponse 类，用来描述数据模型、配置或业务对象。
    code: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    pool_tags: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    primary_pool_tag: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    float_val: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    yesterday_board: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    previous_close: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    open_price: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    open_pct: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    latest_price: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    latest_pct: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector_auction_pct: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_up_price: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_price: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_amount: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_volume: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_time: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    pct_0915: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    pct_0920: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    pct_0925: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seal_amount_0915: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seal_amount_0920: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seal_amount_0925: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_at_limit: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    hit_limit_up: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    live_amount: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    turnover: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reason: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    signal: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


class AuctionSectorRowResponse(CamelSQLModel):  # 定义 AuctionSectorRowResponse 类，用来描述数据模型、配置或业务对象。
    sector: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stock_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_open_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    hit_limit_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    strong_open_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    avg_open_pct: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    avg_latest_pct: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    avg_auction_amount: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_code: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_open_pct: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。


class AuctionOverviewResponse(CamelSQLModel):  # 定义 AuctionOverviewResponse 类，用来描述数据模型、配置或业务对象。
    total_stocks: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    available_quote_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_metric_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_metrics_available: bool = True # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_metrics_status: str = "available" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction_metrics_message: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_open_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    hit_limit_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    strong_open_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    up_open_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    flat_open_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    down_open_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    avg_open_pct: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    avg_latest_pct: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max_auction_amount: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max_auction_code: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max_auction_name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


class AuctionSnapshotResponse(CamelSQLModel):  # 定义 AuctionSnapshotResponse 类，用来描述数据模型、配置或业务对象。
    requested_date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    actual_date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    previous_trade_date: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    previous_previous_trade_date: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    snapshot_time: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market_open: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stale: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    pool_summaries: list[AuctionPoolSummaryResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    overview: AuctionOverviewResponse = Field(default_factory=AuctionOverviewResponse) # 调用这行代码对应的处理能力，推进当前业务流程。
    stocks: list[AuctionStockRowResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    sectors: list[AuctionSectorRowResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


# ===================================================================
# GET /api/sentiment/history 响应模型
# ===================================================================

class SentimentHistoryResponse(CamelSQLModel):  # 定义 SentimentHistoryResponse 类，用来描述数据模型、配置或业务对象。
    date: str               # "2026-02-07"
    score: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_up_count: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fried_rate: float       # number（不是 string；与 MarketSentiment 的 string 不同）
    premium: float          # number


class MarketTrendHistoryItemResponse(CamelSQLModel):  # 定义 MarketTrendHistoryItemResponse 类，用来描述数据模型、配置或业务对象。
    date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    score: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    total_amount: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_up_count: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_down_count: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    north_flow: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max_height: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    cont_board_count: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    promotion_rate: float | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。


# ===================================================================
# GET /api/market/news 响应模型
# ===================================================================

class NewsItemResponse(CamelSQLModel):  # 定义 NewsItemResponse 类，用来描述数据模型、配置或业务对象。
    time: str       # "14:35"
    title: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    type: str       # "red"|"warn"|"normal"


# ===================================================================
# GET /api/newsnow/* 响应模型
# ===================================================================

class NewsNowSourceResponse(CamelSQLModel):  # 定义 NewsNowSourceResponse 类，用来描述数据模型、配置或业务对象。
    id: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    title: str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    column: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    type: str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    home: str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    color: str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    interval: int | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。


class NewsNowItemResponse(CamelSQLModel):  # 定义 NewsNowItemResponse 类，用来描述数据模型、配置或业务对象。
    id: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    title: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    url: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    mobile_url: str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    pub_date: int | str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    extra_info: str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_id: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_name: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_title: str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。


class NewsNowFeedResponse(CamelSQLModel):  # 定义 NewsNowFeedResponse 类，用来描述数据模型、配置或业务对象。
    source: NewsNowSourceResponse # 执行当前语句，完成该位置对应的数据处理或流程控制。
    updated_time: int | str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    items: list[NewsNowItemResponse] # 执行当前语句，完成该位置对应的数据处理或流程控制。


class NewsNowSettingsResponse(CamelSQLModel):  # 定义 NewsNowSettingsResponse 类，用来描述数据模型、配置或业务对象。
    base_url: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    home_source_id: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_whitelist: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


class NewsNowSettingsUpdate(RequestModel):  # 定义 NewsNowSettingsUpdate 类，用来描述数据模型、配置或业务对象。
    base_url: str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    home_source_id: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_whitelist: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


# ===================================================================
# GET /api/daily/sectors 响应模型
# ===================================================================

class CapitalFlowResponse(CamelSQLModel):  # 定义 CapitalFlowResponse 类，用来描述数据模型、配置或业务对象。
    main_force: dict    # {"buy": number, "sell": number}
    retail: dict        # {"buy": number, "sell": number}
    institution: dict   # {"buy": number, "sell": number}
    net_inflow: float # 执行当前语句，完成该位置对应的数据处理或流程控制。


class SectorDetailResponse(CamelSQLModel):  # 定义 SectorDetailResponse 类，用来描述数据模型、配置或业务对象。
    name: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_up_count: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fried_count: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    total_seal_money: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector_change: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stocks: list[LimitUpStockResponse]  # 该板块的涨停股列表
    catalyst: str | None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    logic: str | None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sustainability: str | None          # "high"|"medium"|"low"
    capital_flow: CapitalFlowResponse # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_type: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    raw_name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    canonical_key: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    canonical_label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


# ===================================================================
# GET /api/dragon/list 响应模型
# ===================================================================

class DragonSeatResponse(CamelSQLModel):  # 定义 DragonSeatResponse 类，用来描述数据模型、配置或业务对象。
    name: str       # 席位名称
    amount: float   # 金额
    tag: str        # "机构"|"游资"|"北向"|"散户"|"量化"


class DragonSeatsResponse(CamelSQLModel):  # 定义 DragonSeatsResponse 类，用来描述数据模型、配置或业务对象。
    buy_seats: list[DragonSeatResponse] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sell_seats: list[DragonSeatResponse] # 执行当前语句，完成该位置对应的数据处理或流程控制。


class CompositionResponse(CamelSQLModel):  # 定义 CompositionResponse 类，用来描述数据模型、配置或业务对象。
    institution: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    youzi: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    north: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    retail: float # 执行当前语句，完成该位置对应的数据处理或流程控制。


class BacktestRecordResponse(CamelSQLModel):  # 定义 BacktestRecordResponse 类，用来描述数据模型、配置或业务对象。
    date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    type: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    next_open: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    next_close: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。


class StockHistoryResponse(CamelSQLModel):  # 定义 StockHistoryResponse 类，用来描述数据模型、配置或业务对象。
    win_rate: float = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    avg_premium: float = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    records: list[BacktestRecordResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


class DragonTigerResponse(CamelSQLModel):  # 定义 DragonTigerResponse 类，用来描述数据模型、配置或业务对象。
    code: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    price: str           # string
    limit_pct: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reason: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    net_amount: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    type: str            # "机构榜"|"混合榜"|"游资榜"
    score: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    composition: CompositionResponse       # 从 JSON 解析
    stock_history: StockHistoryResponse    # 历史为空时返回空结构
    day1: DragonSeatsResponse              # JOIN dragon_seats WHERE period='day1'
    day3: DragonSeatsResponse              # JOIN dragon_seats WHERE period='day3'
    board_period: str = "day1"             # "day1" | "day3"
    board_label: str = "单日榜" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    featured_youzi_names: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    has_twang: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sectors: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    primary_sector: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


class DragonSectorSummaryResponse(CamelSQLModel):  # 定义 DragonSectorSummaryResponse 类，用来描述数据模型、配置或业务对象。
    name: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stock_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    codes: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    total_net_amount: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    institution_net_amount: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    youzi_net_amount: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    retail_net_amount: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    quant_net_amount: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    north_net_amount: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。

# ===================================================================
# GET /api/admin/status 响应模型
# ===================================================================

class AdminStatusResponse(CamelSQLModel):  # 定义 AdminStatusResponse 类，用来描述数据模型、配置或业务对象。
    last_sync_date: str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    last_sync_time: str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    intraday_sync_time: str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    steps: dict[str, str] = Field(default_factory=dict) # 调用这行代码对应的处理能力，推进当前业务流程。
    sync_policy: dict[str, bool | list[str]] = Field(default_factory=dict) # 调用这行代码对应的处理能力，推进当前业务流程。
    runtime_schedule: dict[str, str | int | bool | list[str] | None] = Field(default_factory=dict) # 调用这行代码对应的处理能力，推进当前业务流程。
    sync_runtime: dict[str, str | int | bool | list[str] | None] = Field(default_factory=dict) # 调用这行代码对应的处理能力，推进当前业务流程。
    db_size_bytes: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    record_counts: dict[str, int] = Field(default_factory=dict) # 调用这行代码对应的处理能力，推进当前业务流程。
    trade_calendar: dict[str, bool | int | str] = Field(default_factory=dict) # 调用这行代码对应的处理能力，推进当前业务流程。
    concept_enrichment: dict[str, str | int | None] = Field(default_factory=dict) # 调用这行代码对应的处理能力，推进当前业务流程。
    sync_backlog: dict[str, str | int | list[str] | None] = Field(default_factory=dict) # 调用这行代码对应的处理能力，推进当前业务流程。


class AdminSyncLogResponse(CamelSQLModel):  # 定义 AdminSyncLogResponse 类，用来描述数据模型、配置或业务对象。
    id: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    date: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    timestamp: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    success_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    total_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    complete: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    failed_steps: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    results: dict[str, str] = Field(default_factory=dict) # 调用这行代码对应的处理能力，推进当前业务流程。


class AdminSyncLogsResponse(CamelSQLModel):  # 定义 AdminSyncLogsResponse 类，用来描述数据模型、配置或业务对象。
    limit: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    items: list[AdminSyncLogResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


class AdminBatchSyncItemResponse(CamelSQLModel):  # 定义 AdminBatchSyncItemResponse 类，用来描述数据模型、配置或业务对象。
    date: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    complete: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    failed_steps: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    results: dict[str, str] = Field(default_factory=dict) # 调用这行代码对应的处理能力，推进当前业务流程。


class AdminBatchSyncResponse(CamelSQLModel):  # 定义 AdminBatchSyncResponse 类，用来描述数据模型、配置或业务对象。
    started: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    running: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    message: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    from_date: str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    to_date: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    target_dates: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    completed_dates: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    failed_dates: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    remaining_missing_dates: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    remaining_missing_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sync_runtime: dict[str, str | int | bool | list[str] | None] | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    items: list[AdminBatchSyncItemResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


class AdminExternalWindStatusResponse(CamelSQLModel):  # 定义 AdminExternalWindStatusResponse 类，用来描述数据模型、配置或业务对象。
    target_trade_date: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    latest_expected_trade_date: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    us_trade_date: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    snapshot_present: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stale_snapshot: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    finalized: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    complete: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    archive_state: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    missing_sections: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    missing_section_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    as_of: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    updated_at: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    final_sync_at: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    analysis_trigger: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    data_integrity_complete: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    integrity_issues: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    report_present: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    mapping_present: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    catalyst_supplement_complete: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    catalyst_focus_date: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    catalyst_expected_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    catalyst_cached_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    catalyst_ready_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。


class AdminTavilyUsageItemResponse(CamelSQLModel):  # 定义 AdminTavilyUsageItemResponse 类，用来描述数据模型、配置或业务对象。
    key_index: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    key_label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    checked_at: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ok: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    status_code: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    error: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    usage: dict[str, str | int | float | bool | None] = Field(default_factory=dict) # 调用这行代码对应的处理能力，推进当前业务流程。


class AdminTavilyUsageResponse(CamelSQLModel):  # 定义 AdminTavilyUsageResponse 类，用来描述数据模型、配置或业务对象。
    configured_keys: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    checked_at: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    items: list[AdminTavilyUsageItemResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


class AdminTavilyDiagnosticProbeResponse(CamelSQLModel):  # 定义 AdminTavilyDiagnosticProbeResponse 类，用来描述数据模型、配置或业务对象。
    name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ok: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    status_code: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    error: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    details: dict[str, str | int | float | bool | None] = Field(default_factory=dict) # 调用这行代码对应的处理能力，推进当前业务流程。


class AdminTavilyDiagnosticItemResponse(CamelSQLModel):  # 定义 AdminTavilyDiagnosticItemResponse 类，用来描述数据模型、配置或业务对象。
    key_index: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    key_label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    checked_at: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    usage_probe: AdminTavilyDiagnosticProbeResponse = Field( # 调用这行代码对应的处理能力，推进当前业务流程。
        default_factory=AdminTavilyDiagnosticProbeResponse # 设置 default_factory，保存后续处理需要使用的值。
    )
    search_probe: AdminTavilyDiagnosticProbeResponse = Field( # 调用这行代码对应的处理能力，推进当前业务流程。
        default_factory=AdminTavilyDiagnosticProbeResponse # 设置 default_factory，保存后续处理需要使用的值。
    )


class AdminTavilyDiagnosticResponse(CamelSQLModel):  # 定义 AdminTavilyDiagnosticResponse 类，用来描述数据模型、配置或业务对象。
    configured_keys: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    checked_at: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    items: list[AdminTavilyDiagnosticItemResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


class AdminCacheStatusItemResponse(CamelSQLModel):  # 定义 AdminCacheStatusItemResponse 类，用来描述数据模型、配置或业务对象。
    name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    table: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    latest: dict[str, str | int | bool] = Field(default_factory=dict) # 调用这行代码对应的处理能力，推进当前业务流程。


class AdminCacheStatusResponse(CamelSQLModel):  # 定义 AdminCacheStatusResponse 类，用来描述数据模型、配置或业务对象。
    generated_at: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    items: list[AdminCacheStatusItemResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


class SystemStatusResponse(CamelSQLModel):  # 定义 SystemStatusResponse 类，用来描述数据模型、配置或业务对象。
    online: bool = True # 执行当前语句，完成该位置对应的数据处理或流程控制。
    mode: str = "realtime" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    server_time: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    last_sync_date: str | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    trade_calendar_loaded: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    trade_calendar_open_days: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    trade_calendar_policy: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


class ExternalSignalItemResponse(CamelSQLModel):  # 定义 ExternalSignalItemResponse 类，用来描述数据模型、配置或业务对象。
    name: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    value: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    change: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    status: str = "flat"  # "up" | "down" | "flat"
    updated_at: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


class ExternalUsSectorMoveResponse(CamelSQLModel):  # 定义 ExternalUsSectorMoveResponse 类，用来描述数据模型、配置或业务对象。
    sector: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    change_pct: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sample_size: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_ticker: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_change_pct: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market_cap: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    volume: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    industries: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stocks: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reason: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_url: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


class ExternalUsStockMoveResponse(CamelSQLModel):  # 定义 ExternalUsStockMoveResponse 类，用来描述数据模型、配置或业务对象。
    name: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ticker: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    price: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    change_pct: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reason: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    themes: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


class ExternalUsThemeMoveResponse(CamelSQLModel):  # 定义 ExternalUsThemeMoveResponse 类，用来描述数据模型、配置或业务对象。
    theme: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    change_pct: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stock_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_ticker: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_change_pct: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reason: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


class ExternalUsIndustryMoveResponse(CamelSQLModel):  # 定义 ExternalUsIndustryMoveResponse 类，用来描述数据模型、配置或业务对象。
    industry: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    change_pct: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market_cap: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    volume: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stock_count: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reason: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_url: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


class ExternalCloseReportSourceResponse(CamelSQLModel):  # 定义 ExternalCloseReportSourceResponse 类，用来描述数据模型、配置或业务对象。
    title: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    url: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    published_at: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


class ExternalAshareCoreStockResponse(CamelSQLModel):  # 定义 ExternalAshareCoreStockResponse 类，用来描述数据模型、配置或业务对象。
    code: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    role: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    board: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    amount: float = 0.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reason: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    primary_theme_label: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_alignment_score: int = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    timing_role: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_status: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    core_eligible: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_note: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。


class ExternalAshareMappingResponse(CamelSQLModel):  # 定义 ExternalAshareMappingResponse 类，用来描述数据模型、配置或业务对象。
    mapping_id: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    direction: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    a_share_sector_hint: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    a_share_sectors: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    us_labels: list[dict] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    us_driver: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    summary: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    watch_points: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    risks: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    strength: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    focus_trade_date: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    core_stocks: list[ExternalAshareCoreStockResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


class ExternalWindResponse(CamelSQLModel):  # 定义 ExternalWindResponse 类，用来描述数据模型、配置或业务对象。
    as_of: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    trade_date: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    finalized: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    archive_state: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    missing_sections: list[str] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    final_sync_at: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    us_close_report: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    us_close_report_generated_at: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    us_close_report_us_trade_date: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    us_close_report_sources: list[ExternalCloseReportSourceResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    market_board_source: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    us_indices: list[ExternalSignalItemResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    rates: list[ExternalSignalItemResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    fx: list[ExternalSignalItemResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    us_sector_winners: list[ExternalUsSectorMoveResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    us_sector_losers: list[ExternalUsSectorMoveResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    us_industry_winners: list[ExternalUsIndustryMoveResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    us_industry_losers: list[ExternalUsIndustryMoveResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    a_share_focus_date: str = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    positive_mappings: list[ExternalAshareMappingResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。
    negative_mappings: list[ExternalAshareMappingResponse] = Field(default_factory=list) # 调用这行代码对应的处理能力，推进当前业务流程。


# ===================================================================
# 用户数据 API 请求/响应模型
# ===================================================================

# --- 6.1 交易记录 ---

class TradeResponse(CamelSQLModel):  # 定义 TradeResponse 类，用来描述数据模型、配置或业务对象。
    id: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    type: str             # 'buy'|'sell'
    code: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    price: float          # number（不是 string）
    quantity: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reason: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    pnl: float | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    created_at: int       # 毫秒时间戳


class TradeCreate(RequestModel):  # 定义 TradeCreate 类，用来描述数据模型、配置或业务对象。
    date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    type: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    price: float # 执行当前语句，完成该位置对应的数据处理或流程控制。
    quantity: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reason: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    pnl: float | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。


# --- 6.2 交易日记 ---

class DiaryResponse(CamelSQLModel):  # 定义 DiaryResponse 类，用来描述数据模型、配置或业务对象。
    date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    content: str # 执行当前语句，完成该位置对应的数据处理或流程控制。


class DiaryUpdate(RequestModel):  # 定义 DiaryUpdate 类，用来描述数据模型、配置或业务对象。
    date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    content: str # 执行当前语句，完成该位置对应的数据处理或流程控制。


# --- 6.3 关注计划 ---

class WatchPlanResponse(CamelSQLModel):  # 定义 WatchPlanResponse 类，用来描述数据模型、配置或业务对象。
    id: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    current_board: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reason: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    strategy: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    created_at: int # 执行当前语句，完成该位置对应的数据处理或流程控制。


class WatchPlanCreate(RequestModel):  # 定义 WatchPlanCreate 类，用来描述数据模型、配置或业务对象。
    date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    current_board: int # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reason: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    strategy: str # 执行当前语句，完成该位置对应的数据处理或流程控制。


# --- 6.4 自选股 ---

class WatchListAdd(RequestModel):  # 定义 WatchListAdd 类，用来描述数据模型、配置或业务对象。
    code: str # 执行当前语句，完成该位置对应的数据处理或流程控制。


# --- 6.5 复盘清单 ---

class ChecklistUpdate(RequestModel):  # 定义 ChecklistUpdate 类，用来描述数据模型、配置或业务对象。
    date: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    checked_items: list[str] # 执行当前语句，完成该位置对应的数据处理或流程控制。


