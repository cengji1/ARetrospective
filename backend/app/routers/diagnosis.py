"""
文件说明：个股诊断接口路由。
作用：定义 FastAPI 路由函数，接收前端请求并调用服务层返回业务数据。
"""

from fastapi import APIRouter, Depends, HTTPException, Query  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session  # 导入依赖模块或业务对象，供后续代码使用。

from app.database import get_session  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.responses import ApiResponse, StockDiagnosisResponse  # 导入依赖模块或业务对象，供后续代码使用。
from app.services.stock_diagnosis import build_stock_diagnosis  # 导入依赖模块或业务对象，供后续代码使用。

router = APIRouter(prefix="/api/diagnosis", tags=["diagnosis"]) # 设置 router，保存后续处理需要使用的值。


@router.get("/stock")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_stock_diagnosis(  # 定义 get_stock_diagnosis 函数，把这段可复用处理逻辑集中封装。
    date: str = Query(..., description="日期 YYYY-MM-DD"),  # 定义接口查询参数的默认值、校验规则或说明。
    code: str = Query(..., description="股票代码，例如 000001"),  # 定义接口查询参数的默认值、校验规则或说明。
    refresh: bool = Query(False, description="是否跳过缓存强制刷新"),  # 定义接口查询参数的默认值、校验规则或说明。
    enhance: bool = Query(True, description="是否启用 LongCat 分析"),  # 定义接口查询参数的默认值、校验规则或说明。
    web: bool = Query(False, description="是否启用网页搜索增强"),  # 定义接口查询参数的默认值、校验规则或说明。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[StockDiagnosisResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        diagnosis = await build_stock_diagnosis( # 设置 diagnosis，保存后续处理需要使用的值。
            date=date, # 设置 date，保存后续处理需要使用的值。
            code=code, # 设置 code，保存后续处理需要使用的值。
            session=session, # 设置 session，保存后续处理需要使用的值。
            refresh=refresh, # 设置 refresh，保存后续处理需要使用的值。
            allow_llm_enhancement=enhance, # 设置 allow_llm_enhancement，保存后续处理需要使用的值。
            allow_web_search=web, # 设置 allow_web_search，保存后续处理需要使用的值。
        )
    except LookupError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        raise HTTPException(status_code=404, detail=str(exc)) from exc  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    except ValueError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        raise HTTPException(status_code=400, detail=str(exc)) from exc  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    return ApiResponse.ok(data=diagnosis)  # 返回当前函数的处理结果或页面要渲染的结构。
