"""
文件说明：市场新闻接口路由。
作用：定义 FastAPI 路由函数，接收前端请求并调用服务层返回业务数据。
"""

from fastapi import APIRouter, Depends, Query  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, select  # 导入依赖模块或业务对象，供后续代码使用。

from app.database import get_session  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import MarketNews  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.responses import ApiResponse, NewsItemResponse  # 导入依赖模块或业务对象，供后续代码使用。

router = APIRouter(prefix="/api/market", tags=["news"]) # 设置 router，保存后续处理需要使用的值。


@router.get("/news")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_market_news(  # 定义 get_market_news 函数，把这段可复用处理逻辑集中封装。
    date: str | None = Query(None, description="日期，不传则返回最新"),  # 定义接口查询参数的默认值、校验规则或说明。
    limit: int = Query(20, description="条数限制", ge=1, le=100),  # 定义接口查询参数的默认值、校验规则或说明。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[list[NewsItemResponse]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """获取市场快讯"""
    stmt = select(MarketNews)  # 执行数据库查询，读取后续接口或计算需要的数据。

    if date:  # 判断 date，决定是否进入这个处理分支。
        stmt = stmt.where(MarketNews.date == date) # 调用这行代码对应的处理能力，推进当前业务流程。

    # 按 date DESC, time DESC 排列，取最新
    stmt = stmt.order_by(MarketNews.date.desc(), MarketNews.time.desc()).limit(limit)  # type: ignore

    rows = session.exec(stmt).all()  # 执行数据库查询，读取后续接口或计算需要的数据。

    result = [ # 设置 result，保存后续处理需要使用的值。
        NewsItemResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
            time=r.time, # 设置 time，保存后续处理需要使用的值。
            title=r.title, # 设置 title，保存后续处理需要使用的值。
            type=r.type, # 设置 type，保存后续处理需要使用的值。
        )
        for r in rows  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]

    return ApiResponse.ok(data=result)  # 返回当前函数的处理结果或页面要渲染的结构。
