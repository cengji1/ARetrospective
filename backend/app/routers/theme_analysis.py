"""
文件说明：题材分析接口路由。
作用：定义 FastAPI 路由函数，接收前端请求并调用服务层返回业务数据。
"""

from fastapi import APIRouter, Depends, HTTPException, Query  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session  # 导入依赖模块或业务对象，供后续代码使用。

from app.database import get_session  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.responses import ApiResponse, StockThemeAnalysisResponse, StockThemeBoardResponse  # 导入依赖模块或业务对象，供后续代码使用。
from app.services.stock_theme_analysis import get_stock_theme_analysis, get_stock_theme_board  # 导入依赖模块或业务对象，供后续代码使用。

router = APIRouter(prefix="/api/theme-analysis", tags=["theme-analysis"]) # 设置 router，保存后续处理需要使用的值。


@router.get("/stock")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
def get_theme_analysis_stock(  # 定义 get_theme_analysis_stock 函数，把这段可复用处理逻辑集中封装。
    date: str = Query(..., description="日期 YYYY-MM-DD"),  # 定义接口查询参数的默认值、校验规则或说明。
    code: str = Query(..., description="股票代码，例如 000001"),  # 定义接口查询参数的默认值、校验规则或说明。
    mode: str = Query("close", description="close=收盘基础层，external=外围增强层"),  # 定义接口查询参数的默认值、校验规则或说明。
    refresh: bool = Query(False, description="是否跳过缓存强制刷新"),  # 定义接口查询参数的默认值、校验规则或说明。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[StockThemeAnalysisResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = get_stock_theme_analysis( # 设置 payload，保存后续处理需要使用的值。
            date=date, # 设置 date，保存后续处理需要使用的值。
            code=code, # 设置 code，保存后续处理需要使用的值。
            mode=mode, # 设置 mode，保存后续处理需要使用的值。
            refresh=refresh, # 设置 refresh，保存后续处理需要使用的值。
            session=session, # 设置 session，保存后续处理需要使用的值。
        )
    except LookupError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        raise HTTPException(status_code=404, detail=str(exc)) from exc  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    except ValueError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        raise HTTPException(status_code=400, detail=str(exc)) from exc  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    return ApiResponse.ok(data=payload)  # 返回当前函数的处理结果或页面要渲染的结构。


@router.get("/board")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
def get_theme_analysis_board_route(  # 定义 get_theme_analysis_board_route 函数，把这段可复用处理逻辑集中封装。
    date: str = Query(..., description="日期 YYYY-MM-DD"),  # 定义接口查询参数的默认值、校验规则或说明。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[StockThemeBoardResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = get_stock_theme_board( # 设置 payload，保存后续处理需要使用的值。
            date=date, # 设置 date，保存后续处理需要使用的值。
            session=session, # 设置 session，保存后续处理需要使用的值。
        )
    except ValueError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        raise HTTPException(status_code=400, detail=str(exc)) from exc  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    return ApiResponse.ok(data=payload)  # 返回当前函数的处理结果或页面要渲染的结构。
