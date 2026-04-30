"""
文件说明：每日复盘接口路由。
作用：定义 FastAPI 路由函数，接收前端请求并调用服务层返回业务数据。
"""

from fastapi import APIRouter, Depends, Query  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session  # 导入依赖模块或业务对象，供后续代码使用。

from app.database import get_session  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.responses import (  # 导入依赖模块或业务对象，供后续代码使用。
    ApiResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    JiuyanActionResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    SectorDetailResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    SnapshotData, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.services.jiuyan_action import build_jiuyan_action  # 导入依赖模块或业务对象，供后续代码使用。
from app.services.sector import build_sectors  # 导入依赖模块或业务对象，供后续代码使用。
from app.services.snapshot import build_snapshot  # 导入依赖模块或业务对象，供后续代码使用。

router = APIRouter(prefix="/api/daily", tags=["daily"]) # 设置 router，保存后续处理需要使用的值。


@router.get("/snapshot")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_daily_snapshot(  # 定义 get_daily_snapshot 函数，把这段可复用处理逻辑集中封装。
    date: str = Query(..., description="日期，格式 YYYY-MM-DD"),  # 定义接口查询参数的默认值、校验规则或说明。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[SnapshotData]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """获取指定日期的市场快照。"""
    snapshot = build_snapshot(date, session) # 设置 snapshot，保存后续处理需要使用的值。
    return ApiResponse.ok(data=snapshot)  # 返回当前函数的处理结果或页面要渲染的结构。


@router.get("/sectors")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_daily_sectors(  # 定义 get_daily_sectors 函数，把这段可复用处理逻辑集中封装。
    date: str = Query(..., description="日期，格式 YYYY-MM-DD"),  # 定义接口查询参数的默认值、校验规则或说明。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[list[SectorDetailResponse]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """获取指定日期的板块列表。"""
    sectors = build_sectors(date, session) # 设置 sectors，保存后续处理需要使用的值。
    return ApiResponse.ok(data=sectors)  # 返回当前函数的处理结果或页面要渲染的结构。


@router.get("/jiuyan-action")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
@router.get("/jiuyang-action", include_in_schema=False)  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_daily_jiuyan_action(  # 定义 get_daily_jiuyan_action 函数，把这段可复用处理逻辑集中封装。
    date: str = Query(..., description="日期，格式 YYYY-MM-DD"),  # 定义接口查询参数的默认值、校验规则或说明。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[JiuyanActionResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """获取韭研公社 action 板块快照。"""
    payload = build_jiuyan_action(date, session) # 设置 payload，保存后续处理需要使用的值。
    return ApiResponse.ok(data=payload)  # 返回当前函数的处理结果或页面要渲染的结构。
