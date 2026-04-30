"""
文件说明：集合竞价接口路由。
作用：定义 FastAPI 路由函数，接收前端请求并调用服务层返回业务数据。
"""

from datetime import datetime  # 导入依赖模块或业务对象，供后续代码使用。

from fastapi import APIRouter, Depends, Query  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session  # 导入依赖模块或业务对象，供后续代码使用。

from app.database import get_session  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.responses import ApiResponse, AuctionSnapshotResponse  # 导入依赖模块或业务对象，供后续代码使用。
from app.services.auction import build_auction_snapshot  # 导入依赖模块或业务对象，供后续代码使用。

router = APIRouter(prefix="/api/auction", tags=["auction"]) # 设置 router，保存后续处理需要使用的值。


@router.get("/snapshot")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_auction_snapshot(  # 定义 get_auction_snapshot 函数，把这段可复用处理逻辑集中封装。
    date: str | None = Query(  # 定义接口查询参数的默认值、校验规则或说明。
        default=None, # 设置 default，保存后续处理需要使用的值。
        description="目标日期 YYYY-MM-DD，默认今日", # 设置 description，保存后续处理需要使用的值。
    ),
    force: bool = Query(  # 定义接口查询参数的默认值、校验规则或说明。
        default=False, # 设置 default，保存后续处理需要使用的值。
        description="预留参数：强制刷新", # 设置 description，保存后续处理需要使用的值。
    ),
    auction_metric_limit: int = Query(  # 定义接口查询参数的默认值、校验规则或说明。
        default=0, # 设置 default，保存后续处理需要使用的值。
        ge=0, # 设置 ge，保存后续处理需要使用的值。
        le=200, # 设置 le，保存后续处理需要使用的值。
        alias="auctionMetricLimit", # 设置 alias，保存后续处理需要使用的值。
        description="读取 09:15~09:30 逐笔竞价数据的股票上限", # 设置 description，保存后续处理需要使用的值。
    ),
    prep_mode: bool = Query(  # 定义接口查询参数的默认值、校验规则或说明。
        default=False, # 设置 default，保存后续处理需要使用的值。
        alias="prepMode", # 设置 alias，保存后续处理需要使用的值。
        description="true=明日预备集合竞价（目标交易日=下一交易日）", # 设置 description，保存后续处理需要使用的值。
    ),
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[AuctionSnapshotResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    target_date = date or datetime.now().strftime("%Y-%m-%d") # 设置 target_date，保存后续处理需要使用的值。
    snapshot = await build_auction_snapshot( # 设置 snapshot，保存后续处理需要使用的值。
        requested_date=target_date, # 设置 requested_date，保存后续处理需要使用的值。
        session=session, # 设置 session，保存后续处理需要使用的值。
        force=force, # 设置 force，保存后续处理需要使用的值。
        auction_metric_limit=auction_metric_limit, # 设置 auction_metric_limit，保存后续处理需要使用的值。
        prep_mode=prep_mode, # 设置 prep_mode，保存后续处理需要使用的值。
    )
    return ApiResponse.ok(data=snapshot)  # 返回当前函数的处理结果或页面要渲染的结构。
