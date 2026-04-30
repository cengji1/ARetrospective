"""
文件说明：龙虎榜接口路由。
作用：定义 FastAPI 路由函数，接收前端请求并调用服务层返回业务数据。
"""

from fastapi import APIRouter, Depends, Query  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session  # 导入依赖模块或业务对象，供后续代码使用。

from app.database import get_session  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.responses import (  # 导入依赖模块或业务对象，供后续代码使用。
    ApiResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonSectorSummaryResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonTigerResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    StockHistoryResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.services.dragon import (  # 导入依赖模块或业务对象，供后续代码使用。
    build_dragon_list, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    build_dragon_sector_summary, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    build_seat_history, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)

router = APIRouter(prefix="/api/dragon", tags=["dragon"]) # 设置 router，保存后续处理需要使用的值。


@router.get("/list")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_dragon_list(  # 定义 get_dragon_list 函数，把这段可复用处理逻辑集中封装。
    date: str = Query(..., description="日期，格式 YYYY-MM-DD"),  # 定义接口查询参数的默认值、校验规则或说明。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[list[DragonTigerResponse]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    items = build_dragon_list(date, session) # 设置 items，保存后续处理需要使用的值。
    return ApiResponse.ok(data=items)  # 返回当前函数的处理结果或页面要渲染的结构。


@router.get("/seat-history")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_seat_history(  # 定义 get_seat_history 函数，把这段可复用处理逻辑集中封装。
    date: str = Query(..., description="日期，格式 YYYY-MM-DD"),  # 定义接口查询参数的默认值、校验规则或说明。
    seat_name: str = Query(..., alias="seatName", description="席位名称"),  # 定义接口查询参数的默认值、校验规则或说明。
    period: str = Query("day1", description="day1 or day3"),  # 定义接口查询参数的默认值、校验规则或说明。
    limit: int = Query(20, ge=1, le=80, description="返回条数上限"),  # 定义接口查询参数的默认值、校验规则或说明。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[StockHistoryResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    history = build_seat_history(date, seat_name, session, period=period, limit=limit) # 设置 history，保存后续处理需要使用的值。
    return ApiResponse.ok(data=history)  # 返回当前函数的处理结果或页面要渲染的结构。


@router.get("/sector-summary")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_dragon_sector_summary(  # 定义 get_dragon_sector_summary 函数，把这段可复用处理逻辑集中封装。
    date: str = Query(..., description="日期，格式 YYYY-MM-DD"),  # 定义接口查询参数的默认值、校验规则或说明。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[list[DragonSectorSummaryResponse]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    summary = build_dragon_sector_summary(date, session) # 设置 summary，保存后续处理需要使用的值。
    return ApiResponse.ok(data=summary)  # 返回当前函数的处理结果或页面要渲染的结构。
