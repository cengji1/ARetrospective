"""
文件说明：盘中候选与快照接口路由。
作用：定义 FastAPI 路由函数，接收前端请求并调用服务层返回业务数据。
"""

from datetime import datetime  # 导入依赖模块或业务对象，供后续代码使用。

from fastapi import APIRouter, Depends, Query  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session  # 导入依赖模块或业务对象，供后续代码使用。

from app.database import get_session  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.responses import ApiResponse, IntradaySnapshotResponse  # 导入依赖模块或业务对象，供后续代码使用。
from app.services.intraday import build_intraday_snapshot  # 导入依赖模块或业务对象，供后续代码使用。

router = APIRouter(prefix="/api/intraday", tags=["intraday"]) # 设置 router，保存后续处理需要使用的值。


@router.get("/candidates")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_intraday_candidates(  # 定义 get_intraday_candidates 函数，把这段可复用处理逻辑集中封装。
    date: str | None = Query(  # 定义接口查询参数的默认值、校验规则或说明。
        default=None, # 设置 default，保存后续处理需要使用的值。
        description="目标日期 YYYY-MM-DD，默认今日", # 设置 description，保存后续处理需要使用的值。
    ),
    force: bool = Query(  # 定义接口查询参数的默认值、校验规则或说明。
        default=False, # 设置 default，保存后续处理需要使用的值。
        description="是否强制刷新盘中快照", # 设置 description，保存后续处理需要使用的值。
    ),
    limit: int = Query(  # 定义接口查询参数的默认值、校验规则或说明。
        default=30, # 设置 default，保存后续处理需要使用的值。
        ge=5, # 设置 ge，保存后续处理需要使用的值。
        le=120, # 设置 le，保存后续处理需要使用的值。
        description="候选池返回条数上限", # 设置 description，保存后续处理需要使用的值。
    ),
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[IntradaySnapshotResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    target_date = date or datetime.now().strftime("%Y-%m-%d") # 设置 target_date，保存后续处理需要使用的值。
    snapshot = await build_intraday_snapshot( # 设置 snapshot，保存后续处理需要使用的值。
        requested_date=target_date, # 设置 requested_date，保存后续处理需要使用的值。
        session=session, # 设置 session，保存后续处理需要使用的值。
        force=force, # 设置 force，保存后续处理需要使用的值。
        limit=limit, # 设置 limit，保存后续处理需要使用的值。
    )
    return ApiResponse.ok(data=snapshot)  # 返回当前函数的处理结果或页面要渲染的结构。

