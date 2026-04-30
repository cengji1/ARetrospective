"""
文件说明：市场情绪计算服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import logging  # 导入依赖模块或业务对象，供后续代码使用。

from sqlalchemy import func  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, select  # 导入依赖模块或业务对象，供后续代码使用。

from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import DailyLimitUp, DailyMarket, DailyPromotion  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("service.sentiment") # 设置 logger，保存后续处理需要使用的值。


SMOOTHING_WEIGHTS = (0.6, 0.3, 0.1) # 设置 SMOOTHING_WEIGHTS，保存后续处理需要使用的值。


def _clamp(value: float, low: float = 0, high: float = 100) -> float:  # 定义 _clamp 函数，把这段可复用处理逻辑集中封装。
    return max(low, min(high, value))  # 返回当前函数的处理结果或页面要渲染的结构。


def _apply_recent_score_smoothing(  # 定义 _apply_recent_score_smoothing 函数，把这段可复用处理逻辑集中封装。
    current_score: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    prev_scores: list[float] | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> float: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Apply lightweight smoothing while keeping short-term responsiveness."""
    if not prev_scores:  # 判断 not prev_scores，决定是否进入这个处理分支。
        return current_score  # 返回当前函数的处理结果或页面要渲染的结构。

    weighted = current_score * SMOOTHING_WEIGHTS[0] # 设置 weighted，保存后续处理需要使用的值。
    total_weight = SMOOTHING_WEIGHTS[0] # 设置 total_weight，保存后续处理需要使用的值。
    for idx, score in enumerate(prev_scores[:2], start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        weighted += score * SMOOTHING_WEIGHTS[idx] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        total_weight += SMOOTHING_WEIGHTS[idx] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return weighted / total_weight if total_weight > 0 else current_score  # 返回当前函数的处理结果或页面要渲染的结构。


def _metric(item: dict, key: str, default: float = 0.0) -> float:  # 定义 _metric 函数，把这段可复用处理逻辑集中封装。
    value = item.get(key) # 设置 value，保存后续处理需要使用的值。
    if value is None:  # 判断 value is None，决定是否进入这个处理分支。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return float(value)  # 返回当前函数的处理结果或页面要渲染的结构。
    except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。


def _average_metric(rows: list[dict], key: str) -> float:  # 定义 _average_metric 函数，把这段可复用处理逻辑集中封装。
    if not rows:  # 判断 not rows，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
    return sum(_metric(row, key) for row in rows) / len(rows)  # 返回当前函数的处理结果或页面要渲染的结构。


def _score_limitup_activity(count: int) -> float:  # 定义 _score_limitup_activity 函数，把这段可复用处理逻辑集中封装。
    """Hot-board participation."""
    if count >= 120:  # 判断 count >= 120，决定是否进入这个处理分支。
        return 25  # 返回当前函数的处理结果或页面要渲染的结构。
    if count >= 90:  # 判断 count >= 90，决定是否进入这个处理分支。
        return 22  # 返回当前函数的处理结果或页面要渲染的结构。
    if count >= 70:  # 判断 count >= 70，决定是否进入这个处理分支。
        return 19  # 返回当前函数的处理结果或页面要渲染的结构。
    if count >= 50:  # 判断 count >= 50，决定是否进入这个处理分支。
        return 15  # 返回当前函数的处理结果或页面要渲染的结构。
    if count >= 30:  # 判断 count >= 30，决定是否进入这个处理分支。
        return 10  # 返回当前函数的处理结果或页面要渲染的结构。
    if count >= 15:  # 判断 count >= 15，决定是否进入这个处理分支。
        return 6  # 返回当前函数的处理结果或页面要渲染的结构。
    return 2  # 返回当前函数的处理结果或页面要渲染的结构。


def _score_fried_rate(fried_rate: float) -> float:  # 定义 _score_fried_rate 函数，把这段可复用处理逻辑集中封装。
    """Lower fried rate means stronger board quality."""
    if fried_rate < 8:  # 判断 fried_rate < 8，决定是否进入这个处理分支。
        return 20  # 返回当前函数的处理结果或页面要渲染的结构。
    if fried_rate < 12:  # 判断 fried_rate < 12，决定是否进入这个处理分支。
        return 18  # 返回当前函数的处理结果或页面要渲染的结构。
    if fried_rate < 18:  # 判断 fried_rate < 18，决定是否进入这个处理分支。
        return 15  # 返回当前函数的处理结果或页面要渲染的结构。
    if fried_rate < 25:  # 判断 fried_rate < 25，决定是否进入这个处理分支。
        return 11  # 返回当前函数的处理结果或页面要渲染的结构。
    if fried_rate < 35:  # 判断 fried_rate < 35，决定是否进入这个处理分支。
        return 7  # 返回当前函数的处理结果或页面要渲染的结构。
    if fried_rate < 45:  # 判断 fried_rate < 45，决定是否进入这个处理分支。
        return 4  # 返回当前函数的处理结果或页面要渲染的结构。
    return 1  # 返回当前函数的处理结果或页面要渲染的结构。


def _score_yesterday_premium(premium: float) -> float:  # 定义 _score_yesterday_premium 函数，把这段可复用处理逻辑集中封装。
    """Next-day premium of yesterday's limit-up pool."""
    if premium >= 4:  # 判断 premium >= 4，决定是否进入这个处理分支。
        return 20  # 返回当前函数的处理结果或页面要渲染的结构。
    if premium >= 2:  # 判断 premium >= 2，决定是否进入这个处理分支。
        return 17  # 返回当前函数的处理结果或页面要渲染的结构。
    if premium >= 0.5:  # 判断 premium >= 0.5，决定是否进入这个处理分支。
        return 13  # 返回当前函数的处理结果或页面要渲染的结构。
    if premium >= -1:  # 判断 premium >= -1，决定是否进入这个处理分支。
        return 8  # 返回当前函数的处理结果或页面要渲染的结构。
    if premium >= -3:  # 判断 premium >= -3，决定是否进入这个处理分支。
        return 4  # 返回当前函数的处理结果或页面要渲染的结构。
    return 1  # 返回当前函数的处理结果或页面要渲染的结构。


def _score_max_height(max_height: int) -> float:  # 定义 _score_max_height 函数，把这段可复用处理逻辑集中封装。
    """Higher ladder height opens short-term trading space."""
    if max_height >= 6:  # 判断 max_height >= 6，决定是否进入这个处理分支。
        return 15  # 返回当前函数的处理结果或页面要渲染的结构。
    if max_height == 5:  # 判断 max_height == 5，决定是否进入这个处理分支。
        return 13  # 返回当前函数的处理结果或页面要渲染的结构。
    if max_height == 4:  # 判断 max_height == 4，决定是否进入这个处理分支。
        return 10  # 返回当前函数的处理结果或页面要渲染的结构。
    if max_height == 3:  # 判断 max_height == 3，决定是否进入这个处理分支。
        return 6  # 返回当前函数的处理结果或页面要渲染的结构。
    if max_height == 2:  # 判断 max_height == 2，决定是否进入这个处理分支。
        return 2  # 返回当前函数的处理结果或页面要渲染的结构。
    return 0  # 返回当前函数的处理结果或页面要渲染的结构。


def _score_promotion_rate(promotion_rate: float | None) -> float:  # 定义 _score_promotion_rate 函数，把这段可复用处理逻辑集中封装。
    """Relay strength from yesterday's promoted names."""
    if promotion_rate is None:  # 判断 promotion_rate is None，决定是否进入这个处理分支。
        return 5  # 返回当前函数的处理结果或页面要渲染的结构。
    if promotion_rate >= 70:  # 判断 promotion_rate >= 70，决定是否进入这个处理分支。
        return 10  # 返回当前函数的处理结果或页面要渲染的结构。
    if promotion_rate >= 55:  # 判断 promotion_rate >= 55，决定是否进入这个处理分支。
        return 8  # 返回当前函数的处理结果或页面要渲染的结构。
    if promotion_rate >= 40:  # 判断 promotion_rate >= 40，决定是否进入这个处理分支。
        return 6  # 返回当前函数的处理结果或页面要渲染的结构。
    if promotion_rate >= 30:  # 判断 promotion_rate >= 30，决定是否进入这个处理分支。
        return 4  # 返回当前函数的处理结果或页面要渲染的结构。
    if promotion_rate >= 20:  # 判断 promotion_rate >= 20，决定是否进入这个处理分支。
        return 2  # 返回当前函数的处理结果或页面要渲染的结构。
    return 0  # 返回当前函数的处理结果或页面要渲染的结构。


def _score_continuation_count(cont_board_count: int | None) -> float:  # 定义 _score_continuation_count 函数，把这段可复用处理逻辑集中封装。
    """Count of names with board >= 2."""
    if cont_board_count is None:  # 判断 cont_board_count is None，决定是否进入这个处理分支。
        return 2.5  # 返回当前函数的处理结果或页面要渲染的结构。
    if cont_board_count >= 18:  # 判断 cont_board_count >= 18，决定是否进入这个处理分支。
        return 5  # 返回当前函数的处理结果或页面要渲染的结构。
    if cont_board_count >= 12:  # 判断 cont_board_count >= 12，决定是否进入这个处理分支。
        return 4  # 返回当前函数的处理结果或页面要渲染的结构。
    if cont_board_count >= 8:  # 判断 cont_board_count >= 8，决定是否进入这个处理分支。
        return 3  # 返回当前函数的处理结果或页面要渲染的结构。
    if cont_board_count >= 4:  # 判断 cont_board_count >= 4，决定是否进入这个处理分支。
        return 2  # 返回当前函数的处理结果或页面要渲染的结构。
    if cont_board_count >= 2:  # 判断 cont_board_count >= 2，决定是否进入这个处理分支。
        return 1  # 返回当前函数的处理结果或页面要渲染的结构。
    return 0  # 返回当前函数的处理结果或页面要渲染的结构。


def _score_limit_down_penalty(limit_down_count: int | None) -> float:  # 定义 _score_limit_down_penalty 函数，把这段可复用处理逻辑集中封装。
    """Short-term risk penalty from limit-down names."""
    if limit_down_count is None:  # 判断 limit_down_count is None，决定是否进入这个处理分支。
        return 2.5  # 返回当前函数的处理结果或页面要渲染的结构。
    if limit_down_count == 0:  # 判断 limit_down_count == 0，决定是否进入这个处理分支。
        return 5  # 返回当前函数的处理结果或页面要渲染的结构。
    if limit_down_count <= 2:  # 判断 limit_down_count <= 2，决定是否进入这个处理分支。
        return 4  # 返回当前函数的处理结果或页面要渲染的结构。
    if limit_down_count <= 5:  # 判断 limit_down_count <= 5，决定是否进入这个处理分支。
        return 3  # 返回当前函数的处理结果或页面要渲染的结构。
    if limit_down_count <= 10:  # 判断 limit_down_count <= 10，决定是否进入这个处理分支。
        return 2  # 返回当前函数的处理结果或页面要渲染的结构。
    if limit_down_count <= 20:  # 判断 limit_down_count <= 20，决定是否进入这个处理分支。
        return 1  # 返回当前函数的处理结果或页面要渲染的结构。
    return 0  # 返回当前函数的处理结果或页面要渲染的结构。


def calculate_sentiment_score(  # 定义 calculate_sentiment_score 函数，把这段可复用处理逻辑集中封装。
    limitup_count: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fried_rate: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    yesterday_premium: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    max_height: int | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    promotion_rate: float | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    cont_board_count: int | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_down_count: int | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    prev_scores: list[float] | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> int: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Calculate an enhanced short-term sentiment score in the 0-100 range."""
    raw_score = ( # 设置 raw_score，保存后续处理需要使用的值。
        _score_limitup_activity(limitup_count) # 调用这行代码对应的处理能力，推进当前业务流程。
        + _score_fried_rate(fried_rate) # 调用这行代码对应的处理能力，推进当前业务流程。
        + _score_yesterday_premium(yesterday_premium) # 调用这行代码对应的处理能力，推进当前业务流程。
        + _score_max_height(max_height or 0) # 调用这行代码对应的处理能力，推进当前业务流程。
        + _score_promotion_rate(promotion_rate) # 调用这行代码对应的处理能力，推进当前业务流程。
        + _score_continuation_count(cont_board_count) # 调用这行代码对应的处理能力，推进当前业务流程。
        + _score_limit_down_penalty(limit_down_count) # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    smoothed = _apply_recent_score_smoothing(raw_score, prev_scores) # 设置 smoothed，保存后续处理需要使用的值。
    return round(_clamp(smoothed))  # 返回当前函数的处理结果或页面要渲染的结构。


def detect_cycle_phase(history: list[dict]) -> tuple[str, int]:  # 定义 detect_cycle_phase 函数，把这段可复用处理逻辑集中封装。
    """Detect cycle phase from heat, relay quality, and risk expansion."""
    if len(history) < 3:  # 判断 len(history) < 3，决定是否进入这个处理分支。
        return "chaos", 30  # 返回当前函数的处理结果或页面要渲染的结构。

    recent3 = history[-3:] # 设置 recent3，保存后续处理需要使用的值。
    recent5 = history[-5:] # 设置 recent5，保存后续处理需要使用的值。
    latest = history[-1] # 设置 latest，保存后续处理需要使用的值。
    prev = history[-2] # 设置 prev，保存后续处理需要使用的值。

    latest_score = _metric(latest, "score") # 设置 latest_score，保存后续处理需要使用的值。
    prev_score = _metric(prev, "score") # 设置 prev_score，保存后续处理需要使用的值。
    latest_fried = _metric(latest, "friedRate") # 设置 latest_fried，保存后续处理需要使用的值。
    prev_fried = _metric(prev, "friedRate") # 设置 prev_fried，保存后续处理需要使用的值。
    latest_height = int(_metric(latest, "maxHeight")) # 设置 latest_height，保存后续处理需要使用的值。
    prev_height = int(_metric(prev, "maxHeight")) # 设置 prev_height，保存后续处理需要使用的值。
    latest_promo = _metric(latest, "promotionRate") # 设置 latest_promo，保存后续处理需要使用的值。
    prev_promo = _metric(prev, "promotionRate") # 设置 prev_promo，保存后续处理需要使用的值。
    latest_cont = int(_metric(latest, "contBoardCount")) # 设置 latest_cont，保存后续处理需要使用的值。
    latest_limit_down = int(_metric(latest, "limitDownCount")) # 设置 latest_limit_down，保存后续处理需要使用的值。
    prev_limit_down = int(_metric(prev, "limitDownCount")) # 设置 prev_limit_down，保存后续处理需要使用的值。
    latest_limit_up = int(_metric(latest, "limitUpCount")) # 设置 latest_limit_up，保存后续处理需要使用的值。
    latest_premium = _metric(latest, "yesterdayPremium") # 设置 latest_premium，保存后续处理需要使用的值。
    prev_premium = _metric(prev, "yesterdayPremium") # 设置 prev_premium，保存后续处理需要使用的值。
    latest_amount = _metric(latest, "totalAmount") # 设置 latest_amount，保存后续处理需要使用的值。

    trend3 = latest_score - _metric(recent3[0], "score") # 设置 trend3，保存后续处理需要使用的值。
    avg3 = _average_metric(recent3, "score") # 设置 avg3，保存后续处理需要使用的值。
    avg5 = _average_metric(recent5, "score") # 设置 avg5，保存后续处理需要使用的值。
    avg_amount5 = _average_metric(recent5, "totalAmount") # 设置 avg_amount5，保存后续处理需要使用的值。
    amount_ratio = latest_amount / avg_amount5 if avg_amount5 > 0 else 1.0 # 设置 amount_ratio，保存后续处理需要使用的值。
    all_rising3 = all( # 设置 all_rising3，保存后续处理需要使用的值。
        _metric(recent3[i], "score") >= _metric(recent3[i - 1], "score") # 调用这行代码对应的处理能力，推进当前业务流程。
        for i in range(1, len(recent3))  # 遍历数据集合，逐项执行同一套处理逻辑。
    )
    all_falling3 = all( # 设置 all_falling3，保存后续处理需要使用的值。
        _metric(recent3[i], "score") <= _metric(recent3[i - 1], "score") # 调用这行代码对应的处理能力，推进当前业务流程。
        for i in range(1, len(recent3))  # 遍历数据集合，逐项执行同一套处理逻辑。
    )

    leadership_strong = ( # 设置 leadership_strong，保存后续处理需要使用的值。
        latest_height >= 4 and latest_promo >= 45 and latest_cont >= 6 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    leadership_explosive = ( # 设置 leadership_explosive，保存后续处理需要使用的值。
        latest_height >= 5 and latest_promo >= 55 and latest_cont >= 8 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    stability_good = ( # 设置 stability_good，保存后续处理需要使用的值。
        latest_fried <= 20 and latest_limit_down <= 3 and latest_premium >= 0.5 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    risk_high = ( # 设置 risk_high，保存后续处理需要使用的值。
        latest_limit_down >= 8 or latest_fried >= 30 or latest_premium <= -1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    risk_expanding = ( # 设置 risk_expanding，保存后续处理需要使用的值。
        latest_limit_down >= prev_limit_down + 3 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        or latest_fried >= prev_fried + 6 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        or latest_premium <= prev_premium - 1.5 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    recovery_signals = ( # 设置 recovery_signals，保存后续处理需要使用的值。
        trend3 >= 10 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and latest_score >= prev_score # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            latest_promo >= prev_promo + 5 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            or latest_height > prev_height # 执行当前语句，完成该位置对应的数据处理或流程控制。
            or latest_premium > 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
    )
    heat_strong = latest_score >= 68 and avg3 >= 62 # 设置 heat_strong，保存后续处理需要使用的值。
    heat_explosive = latest_score >= 82 or ( # 设置 heat_explosive，保存后续处理需要使用的值。
        latest_score >= 78 and latest_limit_up >= 55 and latest_height >= 5 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    money_confirmed = amount_ratio >= 0.97 # 设置 money_confirmed，保存后续处理需要使用的值。

    if (  # 判断 (，决定是否进入这个处理分支。
        avg3 < 35 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and latest_score < 32 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and latest_height <= 2 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and (latest_promo < 35 or latest_limit_down >= 5) # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        phase = "freezing" # 设置 phase，保存后续处理需要使用的值。
        confidence = min( # 设置 confidence，保存后续处理需要使用的值。
            95, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            72 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + (8 if latest_score < 25 else 0) # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + (8 if latest_limit_down >= 8 else 0) # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + (5 if latest_premium < 0 else 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
    elif (  # 判断 (，决定是否进入这个处理分支。
        prev_score >= 60 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and latest_score <= prev_score - 8 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and risk_expanding # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            latest_promo <= prev_promo - 8 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            or latest_premium < 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            or latest_limit_down >= 6 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        phase = "ebb" # 设置 phase，保存后续处理需要使用的值。
        confidence = min( # 设置 confidence，保存后续处理需要使用的值。
            95, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            72 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + min(12, int(abs(latest_score - prev_score))) # 调用这行代码对应的处理能力，推进当前业务流程。
            + (6 if latest_limit_down >= 8 else 0) # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + (5 if latest_premium < -1 else 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
    elif (  # 判断 (，决定是否进入这个处理分支。
        heat_explosive # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and leadership_explosive # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and money_confirmed # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and latest_limit_down <= 6 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        phase = "climax" # 设置 phase，保存后续处理需要使用的值。
        confidence = min( # 设置 confidence，保存后续处理需要使用的值。
            95, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            76 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + (6 if latest_score >= 85 else 0) # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + (5 if latest_limit_up >= 70 else 0) # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + (4 if latest_height >= 6 else 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
    elif (  # 判断 (，决定是否进入这个处理分支。
        heat_strong # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and leadership_strong # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and stability_good # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and (all_rising3 or trend3 >= 4) # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        phase = "consensus" # 设置 phase，保存后续处理需要使用的值。
        confidence = min( # 设置 confidence，保存后续处理需要使用的值。
            92, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            70 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + (8 if all_rising3 else 0) # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + (6 if latest_promo >= 55 else 0) # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + (4 if latest_premium >= 1.5 else 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
    elif (  # 判断 (，决定是否进入这个处理分支。
        recovery_signals # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and latest_score >= 48 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and money_confirmed # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and latest_limit_down <= 8 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        phase = "brewing" # 设置 phase，保存后续处理需要使用的值。
        confidence = min( # 设置 confidence，保存后续处理需要使用的值。
            88, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            60 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + (8 if trend3 >= 15 else 0) # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + (5 if latest_height >= 4 else 0) # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + (5 if latest_promo >= 45 else 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
    else:  # 处理上一个条件不成立时的备用逻辑。
        mixed_signals = int( # 设置 mixed_signals，保存后续处理需要使用的值。
            (latest_promo >= 45 and latest_premium < 0) # 执行当前语句，完成该位置对应的数据处理或流程控制。
            or (latest_height >= 4 and risk_high) # 执行当前语句，完成该位置对应的数据处理或流程控制。
            or (all_rising3 and latest_limit_down >= 5) # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        phase = "chaos" # 设置 phase，保存后续处理需要使用的值。
        confidence = 62 if mixed_signals else 48 # 设置 confidence，保存后续处理需要使用的值。

    return phase, int(confidence)  # 返回当前函数的处理结果或页面要渲染的结构。


def detect_cycle_from_score(  # 定义 detect_cycle_from_score 函数，把这段可复用处理逻辑集中封装。
    score: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ladder_height: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fried_rate: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    promotion_rate: float | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    cont_board_count: int | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_down_count: int | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    yesterday_premium: float | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[str, int]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Fallback cycle detection when there is not enough history."""
    promotion_rate = promotion_rate or 0.0 # 设置 promotion_rate，保存后续处理需要使用的值。
    cont_board_count = cont_board_count or 0 # 设置 cont_board_count，保存后续处理需要使用的值。
    limit_down_count = limit_down_count or 0 # 设置 limit_down_count，保存后续处理需要使用的值。
    yesterday_premium = yesterday_premium or 0.0 # 设置 yesterday_premium，保存后续处理需要使用的值。

    if score < 30 and ladder_height <= 2:  # 判断 score < 30 and ladder_height <= 2，决定是否进入这个处理分支。
        return "freezing", 80  # 返回当前函数的处理结果或页面要渲染的结构。
    if (  # 判断 (，决定是否进入这个处理分支。
        score < 55 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and (ladder_height <= 2 or promotion_rate < 30) # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and (fried_rate > 28 or limit_down_count >= 6 or yesterday_premium < 0) # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return "ebb", 65  # 返回当前函数的处理结果或页面要渲染的结构。
    if score < 50:  # 判断 score < 50，决定是否进入这个处理分支。
        return "chaos", 60  # 返回当前函数的处理结果或页面要渲染的结构。
    if (  # 判断 (，决定是否进入这个处理分支。
        score < 68 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and (ladder_height >= 3 or promotion_rate >= 35 or cont_board_count >= 4) # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and yesterday_premium >= 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return "brewing", 55  # 返回当前函数的处理结果或页面要渲染的结构。
    if (  # 判断 (，决定是否进入这个处理分支。
        score < 82 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and ladder_height >= 4 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and promotion_rate >= 45 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and cont_board_count >= 6 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and fried_rate <= 22 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and limit_down_count <= 4 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return "consensus", 70  # 返回当前函数的处理结果或页面要渲染的结构。
    if fried_rate > 28 or limit_down_count >= 6:  # 判断 fried_rate > 28 or limit_down_count >= 6，决定是否进入这个处理分支。
        return "ebb", 60  # 返回当前函数的处理结果或页面要渲染的结构。
    return "climax", 75  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_cycle_history_point(session: Session, market: DailyMarket) -> dict:  # 定义 _build_cycle_history_point 函数，把这段可复用处理逻辑集中封装。
    max_height = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(func.max(DailyLimitUp.board))  # 执行数据库查询，读取后续接口或计算需要的数据。
        .where(DailyLimitUp.date == market.date) # 调用这行代码对应的处理能力，推进当前业务流程。
    ).one() or 0 # 调用这行代码对应的处理能力，推进当前业务流程。
    cont_board_count = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(func.count()).select_from(DailyLimitUp)  # 执行数据库查询，读取后续接口或计算需要的数据。
        .where(DailyLimitUp.date == market.date) # 调用这行代码对应的处理能力，推进当前业务流程。
        .where(DailyLimitUp.board >= 2) # 调用这行代码对应的处理能力，推进当前业务流程。
    ).one() # 调用这行代码对应的处理能力，推进当前业务流程。
    promotions = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DailyPromotion)  # 执行数据库查询，读取后续接口或计算需要的数据。
        .where(DailyPromotion.date == market.date) # 调用这行代码对应的处理能力，推进当前业务流程。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    promotion_total = sum(int(item.total or 0) for item in promotions) # 设置 promotion_total，保存后续处理需要使用的值。
    promotion_success = sum(int(item.success or 0) for item in promotions) # 设置 promotion_success，保存后续处理需要使用的值。
    promotion_rate = ( # 设置 promotion_rate，保存后续处理需要使用的值。
        round(promotion_success / promotion_total * 100, 2) # 调用这行代码对应的处理能力，推进当前业务流程。
        if promotion_total > 0  # 判断 promotion_total > 0，决定是否进入这个处理分支。
        else 0.0  # 处理上一个条件不成立时的备用逻辑。
    )

    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "score": float(market.sentiment_score), # 调用这行代码对应的处理能力，推进当前业务流程。
        "friedRate": float(market.fried_rate), # 调用这行代码对应的处理能力，推进当前业务流程。
        "maxHeight": int(max_height), # 调用这行代码对应的处理能力，推进当前业务流程。
        "promotionRate": float(promotion_rate), # 调用这行代码对应的处理能力，推进当前业务流程。
        "contBoardCount": int(cont_board_count), # 调用这行代码对应的处理能力，推进当前业务流程。
        "limitDownCount": int(market.limit_down_count or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
        "yesterdayPremium": float(market.yesterday_premium or 0.0), # 调用这行代码对应的处理能力，推进当前业务流程。
        "limitUpCount": int(market.limit_up_count or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
        "totalAmount": float(market.total_amount or 0.0), # 调用这行代码对应的处理能力，推进当前业务流程。
    }


async def calculate_sentiment(date: str) -> int:  # 定义 calculate_sentiment 函数，把这段可复用处理逻辑集中封装。
    """Calculate sentiment score and cycle, then persist them to daily_market."""
    logger.info("[sentiment] start date=%s", date)  # 记录运行日志，用于观察流程状态和排查问题。

    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        market = session.get(DailyMarket, date) # 设置 market，保存后续处理需要使用的值。
        if not market:  # 判断 not market，决定是否进入这个处理分支。
            logger.warning("[sentiment] daily_market missing date=%s", date)  # 记录运行日志，用于观察流程状态和排查问题。
            return 0  # 返回当前函数的处理结果或页面要渲染的结构。

        limitup_count = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(func.count()).select_from(DailyLimitUp)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(DailyLimitUp.date == date) # 调用这行代码对应的处理能力，推进当前业务流程。
        ).one() # 调用这行代码对应的处理能力，推进当前业务流程。
        max_height = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(func.max(DailyLimitUp.board))  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(DailyLimitUp.date == date) # 调用这行代码对应的处理能力，推进当前业务流程。
        ).one() or 0 # 调用这行代码对应的处理能力，推进当前业务流程。
        cont_board_count = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(func.count()).select_from(DailyLimitUp)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(DailyLimitUp.date == date) # 调用这行代码对应的处理能力，推进当前业务流程。
            .where(DailyLimitUp.board >= 2) # 调用这行代码对应的处理能力，推进当前业务流程。
        ).one() # 调用这行代码对应的处理能力，推进当前业务流程。
        promotions = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyPromotion)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(DailyPromotion.date == date) # 调用这行代码对应的处理能力，推进当前业务流程。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
        promotion_total = sum(int(item.total or 0) for item in promotions) # 设置 promotion_total，保存后续处理需要使用的值。
        promotion_success = sum(int(item.success or 0) for item in promotions) # 设置 promotion_success，保存后续处理需要使用的值。
        promotion_rate = ( # 设置 promotion_rate，保存后续处理需要使用的值。
            round(promotion_success / promotion_total * 100, 2) # 调用这行代码对应的处理能力，推进当前业务流程。
            if promotion_total > 0  # 判断 promotion_total > 0，决定是否进入这个处理分支。
            else None  # 处理上一个条件不成立时的备用逻辑。
        )
        prev_rows_desc = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyMarket)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(DailyMarket.date < date) # 调用这行代码对应的处理能力，推进当前业务流程。
            .where(DailyMarket.sentiment_score > 0) # 调用这行代码对应的处理能力，推进当前业务流程。
            .order_by(DailyMarket.date.desc()) # 调用这行代码对应的处理能力，推进当前业务流程。
            .limit(2) # 调用这行代码对应的处理能力，推进当前业务流程。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
        prev_scores = [float(item.sentiment_score) for item in prev_rows_desc] # 设置 prev_scores，保存后续处理需要使用的值。

        score = calculate_sentiment_score( # 设置 score，保存后续处理需要使用的值。
            limitup_count=limitup_count, # 设置 limitup_count，保存后续处理需要使用的值。
            fried_rate=market.fried_rate, # 设置 fried_rate，保存后续处理需要使用的值。
            yesterday_premium=market.yesterday_premium, # 设置 yesterday_premium，保存后续处理需要使用的值。
            max_height=max_height, # 设置 max_height，保存后续处理需要使用的值。
            promotion_rate=promotion_rate, # 设置 promotion_rate，保存后续处理需要使用的值。
            cont_board_count=cont_board_count, # 设置 cont_board_count，保存后续处理需要使用的值。
            limit_down_count=market.limit_down_count, # 设置 limit_down_count，保存后续处理需要使用的值。
            prev_scores=prev_scores, # 设置 prev_scores，保存后续处理需要使用的值。
        )
        yesterday_score = round(market.yd_success_rate) # 设置 yesterday_score，保存后续处理需要使用的值。

        history_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyMarket)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(DailyMarket.date <= date) # 调用这行代码对应的处理能力，推进当前业务流程。
            .where(DailyMarket.sentiment_score > 0) # 调用这行代码对应的处理能力，推进当前业务流程。
            .order_by(DailyMarket.date.desc()) # 调用这行代码对应的处理能力，推进当前业务流程。
            .limit(5) # 调用这行代码对应的处理能力，推进当前业务流程。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
        history_rows = list(reversed(history_rows)) # 设置 history_rows，保存后续处理需要使用的值。
        history = [ # 设置 history，保存后续处理需要使用的值。
            _build_cycle_history_point(session, h) # 调用这行代码对应的处理能力，推进当前业务流程。
            for h in history_rows  # 遍历数据集合，逐项执行同一套处理逻辑。
            if h.date != date  # 判断 h.date != date，决定是否进入这个处理分支。
        ]
        history.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "score": float(score), # 调用这行代码对应的处理能力，推进当前业务流程。
                "friedRate": float(market.fried_rate), # 调用这行代码对应的处理能力，推进当前业务流程。
                "maxHeight": int(max_height), # 调用这行代码对应的处理能力，推进当前业务流程。
                "promotionRate": float(promotion_rate or 0.0), # 调用这行代码对应的处理能力，推进当前业务流程。
                "contBoardCount": int(cont_board_count), # 调用这行代码对应的处理能力，推进当前业务流程。
                "limitDownCount": int(market.limit_down_count or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
                "yesterdayPremium": float(market.yesterday_premium or 0.0), # 调用这行代码对应的处理能力，推进当前业务流程。
                "limitUpCount": int(limitup_count), # 调用这行代码对应的处理能力，推进当前业务流程。
                "totalAmount": float(market.total_amount or 0.0), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )

        if len(history) >= 3:  # 判断 len(history) >= 3，决定是否进入这个处理分支。
            phase, confidence = detect_cycle_phase(history) # 调用这行代码对应的处理能力，推进当前业务流程。
        elif len(history) >= 1:  # 判断 len(history) >= 1，决定是否进入这个处理分支。
            phase, confidence = detect_cycle_from_score( # 调用这行代码对应的处理能力，推进当前业务流程。
                score, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                max_height, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                market.fried_rate, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                promotion_rate=promotion_rate, # 设置 promotion_rate，保存后续处理需要使用的值。
                cont_board_count=cont_board_count, # 设置 cont_board_count，保存后续处理需要使用的值。
                limit_down_count=market.limit_down_count, # 设置 limit_down_count，保存后续处理需要使用的值。
                yesterday_premium=market.yesterday_premium, # 设置 yesterday_premium，保存后续处理需要使用的值。
            )
        else:  # 处理上一个条件不成立时的备用逻辑。
            phase, confidence = "", 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。

        market.sentiment_score = score # 执行当前语句，完成该位置对应的数据处理或流程控制。
        market.yesterday_score = yesterday_score # 执行当前语句，完成该位置对应的数据处理或流程控制。
        market.cycle_phase = phase # 执行当前语句，完成该位置对应的数据处理或流程控制。
        market.cycle_confidence = confidence # 执行当前语句，完成该位置对应的数据处理或流程控制。

        session.add(market)  # 把数据对象加入数据库会话，准备后续提交保存。
        session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

    logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
        "[sentiment] done date=%s score=%s height=%s cont=%s promo=%s " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "yesterday_score=%s phase=%s confidence=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        score, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        max_height, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        cont_board_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        promotion_rate if promotion_rate is not None else "NA", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        yesterday_score, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        phase, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        confidence, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    return 1  # 返回当前函数的处理结果或页面要渲染的结构。
