"""
文件说明：图表快照接口路由。
作用：定义 FastAPI 路由函数，接收前端请求并调用服务层返回业务数据。
"""

from fastapi import APIRouter, HTTPException, Query  # 导入依赖模块或业务对象，供后续代码使用。
from fastapi.responses import FileResponse  # 导入依赖模块或业务对象，供后续代码使用。

from app.collectors.chart import get_stock_chart_file  # 导入依赖模块或业务对象，供后续代码使用。

router = APIRouter(prefix="/api/charts", tags=["charts"]) # 设置 router，保存后续处理需要使用的值。


@router.get("/stock/{chart_type}")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_stock_chart(  # 定义 get_stock_chart 函数，把这段可复用处理逻辑集中封装。
    chart_type: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str = Query(..., description="股票代码，例如 000001"),  # 定义接口查询参数的默认值、校验规则或说明。
    date: str = Query(..., description="交易日期 YYYY-MM-DD"),  # 定义接口查询参数的默认值、校验规则或说明。
): # 执行当前语句，完成该位置对应的数据处理或流程控制。
    path = await get_stock_chart_file( # 设置 path，保存后续处理需要使用的值。
        date=date, # 设置 date，保存后续处理需要使用的值。
        code=code, # 设置 code，保存后续处理需要使用的值。
        chart_type=chart_type, # 设置 chart_type，保存后续处理需要使用的值。
        allow_live_fetch=True, # 设置 allow_live_fetch，保存后续处理需要使用的值。
    )
    if not path:  # 判断 not path，决定是否进入这个处理分支。
        raise HTTPException(status_code=404, detail="Chart snapshot not found")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    return FileResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        path=str(path), # 设置 path，保存后续处理需要使用的值。
        media_type="image/gif", # 设置 media_type，保存后续处理需要使用的值。
        filename=path.name, # 设置 filename，保存后续处理需要使用的值。
        headers={ # 设置 headers，保存后续处理需要使用的值。
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "Pragma": "no-cache", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "Expires": "0", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
    )
