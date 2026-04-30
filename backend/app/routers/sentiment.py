"""
文件说明：市场情绪接口路由。
作用：定义 FastAPI 路由函数，接收前端请求并调用服务层返回业务数据。
"""

from fastapi import APIRouter, Depends, Query  # 导入依赖模块或业务对象，供后续代码使用。
from sqlalchemy import case, func  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, select  # 导入依赖模块或业务对象，供后续代码使用。

from app.database import get_session  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import DailyLimitUp, DailyMarket, DailyPromotion  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.responses import (  # 导入依赖模块或业务对象，供后续代码使用。
    ApiResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    MarketTrendHistoryItemResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    SentimentHistoryResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)

router = APIRouter(prefix="/api/sentiment", tags=["sentiment"]) # 设置 router，保存后续处理需要使用的值。


@router.get("/history")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_sentiment_history(  # 定义 get_sentiment_history 函数，把这段可复用处理逻辑集中封装。
    days: int = Query(10, description="查询天数", ge=1, le=60),  # 定义接口查询参数的默认值、校验规则或说明。
    end_date: str | None = Query(None, description="截止日期，默认最新"),  # 定义接口查询参数的默认值、校验规则或说明。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[list[SentimentHistoryResponse]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """获取近 N 日情绪历史数据"""
    # 构建查询
    stmt = select(DailyMarket)  # 执行数据库查询，读取后续接口或计算需要的数据。

    if end_date:  # 判断 end_date，决定是否进入这个处理分支。
        stmt = stmt.where(DailyMarket.date <= end_date) # 设置 stmt，保存后续处理需要使用的值。

    stmt = stmt.order_by(DailyMarket.date.desc()).limit(days)  # type: ignore

    rows = session.exec(stmt).all()  # 执行数据库查询，读取后续接口或计算需要的数据。

    # 逆序使结果按日期升序（前端图表需要）
    rows = list(reversed(rows)) # 设置 rows，保存后续处理需要使用的值。

    result = [ # 设置 result，保存后续处理需要使用的值。
        SentimentHistoryResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
            date=r.date, # 设置 date，保存后续处理需要使用的值。
            score=r.sentiment_score, # 设置 score，保存后续处理需要使用的值。
            limit_up_count=r.limit_up_count, # 设置 limit_up_count，保存后续处理需要使用的值。
            fried_rate=r.fried_rate,        # ⚠️ number（不是 string）
            premium=r.yesterday_premium,     # ⚠️ number
        )
        for r in rows  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]

    return ApiResponse.ok(data=result)  # 返回当前函数的处理结果或页面要渲染的结构。


@router.get("/market-history")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_market_trend_history(  # 定义 get_market_trend_history 函数，把这段可复用处理逻辑集中封装。
    days: int = Query(20, description="查询天数", ge=5, le=90),  # 定义接口查询参数的默认值、校验规则或说明。
    end_date: str | None = Query(None, description="截止日期，默认最新"),  # 定义接口查询参数的默认值、校验规则或说明。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[list[MarketTrendHistoryItemResponse]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """Return only the market-trend fields that A3 already persists today."""
    stmt = select(DailyMarket)  # 执行数据库查询，读取后续接口或计算需要的数据。

    if end_date:  # 判断 end_date，决定是否进入这个处理分支。
        stmt = stmt.where(DailyMarket.date <= end_date) # 设置 stmt，保存后续处理需要使用的值。

    stmt = stmt.order_by(DailyMarket.date.desc()).limit(days)  # type: ignore
    rows = list(reversed(session.exec(stmt).all()))  # 执行数据库查询，读取后续接口或计算需要的数据。

    if not rows:  # 判断 not rows，决定是否进入这个处理分支。
        return ApiResponse.ok(data=[])  # 返回当前函数的处理结果或页面要渲染的结构。

    dates = [row.date for row in rows] # 设置 dates，保存后续处理需要使用的值。

    max_height_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(  # 执行数据库查询，读取后续接口或计算需要的数据。
            DailyLimitUp.date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            func.max(DailyLimitUp.board), # 调用这行代码对应的处理能力，推进当前业务流程。
            func.sum(case((DailyLimitUp.board >= 2, 1), else_=0)), # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        .where(DailyLimitUp.date.in_(dates)) # 调用这行代码对应的处理能力，推进当前业务流程。
        .group_by(DailyLimitUp.date) # 调用这行代码对应的处理能力，推进当前业务流程。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    max_height_map = { # 设置 max_height_map，保存后续处理需要使用的值。
        date: { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "max_height": int(max_height or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
            "cont_board_count": int(cont_board_count or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
        }
        for date, max_height, cont_board_count in max_height_rows  # 遍历数据集合，逐项执行同一套处理逻辑。
    }

    promotion_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(  # 执行数据库查询，读取后续接口或计算需要的数据。
            DailyPromotion.date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            func.sum(DailyPromotion.total), # 调用这行代码对应的处理能力，推进当前业务流程。
            func.sum(DailyPromotion.success), # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        .where(DailyPromotion.date.in_(dates)) # 调用这行代码对应的处理能力，推进当前业务流程。
        .group_by(DailyPromotion.date) # 调用这行代码对应的处理能力，推进当前业务流程。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    promotion_map = {} # 设置 promotion_map，保存后续处理需要使用的值。
    for date, total, success in promotion_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        total_value = int(total or 0) # 设置 total_value，保存后续处理需要使用的值。
        success_value = int(success or 0) # 设置 success_value，保存后续处理需要使用的值。
        promotion_map[date] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            round(success_value / total_value * 100, 2) # 调用这行代码对应的处理能力，推进当前业务流程。
            if total_value > 0  # 判断 total_value > 0，决定是否进入这个处理分支。
            else None  # 处理上一个条件不成立时的备用逻辑。
        )

    result = [ # 设置 result，保存后续处理需要使用的值。
        MarketTrendHistoryItemResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
            date=row.date, # 设置 date，保存后续处理需要使用的值。
            score=row.sentiment_score, # 设置 score，保存后续处理需要使用的值。
            total_amount=row.total_amount, # 设置 total_amount，保存后续处理需要使用的值。
            limit_up_count=row.limit_up_count, # 设置 limit_up_count，保存后续处理需要使用的值。
            limit_down_count=row.limit_down_count, # 设置 limit_down_count，保存后续处理需要使用的值。
            north_flow=row.north_flow, # 设置 north_flow，保存后续处理需要使用的值。
            max_height=max_height_map.get(row.date, {}).get("max_height", 0), # 设置 max_height，保存后续处理需要使用的值。
            cont_board_count=max_height_map.get(row.date, {}).get("cont_board_count", 0), # 设置 cont_board_count，保存后续处理需要使用的值。
            promotion_rate=promotion_map.get(row.date), # 设置 promotion_rate，保存后续处理需要使用的值。
        )
        for row in rows  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]

    return ApiResponse.ok(data=result)  # 返回当前函数的处理结果或页面要渲染的结构。
