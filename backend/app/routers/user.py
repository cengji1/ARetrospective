"""
文件说明：用户复盘和交易记录接口路由。
作用：定义 FastAPI 路由函数，接收前端请求并调用服务层返回业务数据。
"""

import uuid  # 导入依赖模块或业务对象，供后续代码使用。
import time  # 导入依赖模块或业务对象，供后续代码使用。

from fastapi import APIRouter, Depends, Query  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, select, delete  # 导入依赖模块或业务对象，供后续代码使用。

from app.database import get_session  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import (  # 导入依赖模块或业务对象，供后续代码使用。
    UserTrade, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    UserDiary, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    UserWatchPlan, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    UserWatchList, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    UserChecklist, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.models.responses import (  # 导入依赖模块或业务对象，供后续代码使用。
    ApiResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    TradeResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    TradeCreate, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DiaryResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DiaryUpdate, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    WatchPlanResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    WatchPlanCreate, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    WatchListAdd, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ChecklistUpdate, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)

router = APIRouter(prefix="/api/user", tags=["user"]) # 设置 router，保存后续处理需要使用的值。


# ===================================================================
# 6.1 交易记录 /api/user/trades
# ===================================================================

@router.get("/trades")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_trades(  # 定义 get_trades 函数，把这段可复用处理逻辑集中封装。
    date: str = Query(..., description="日期，格式 YYYY-MM-DD"),  # 定义接口查询参数的默认值、校验规则或说明。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[list[TradeResponse]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """查询指定日期的交易记录"""
    rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(UserTrade).where(UserTrade.date == date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    result = [ # 设置 result，保存后续处理需要使用的值。
        TradeResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
            id=r.id, date=r.date, type=r.type, code=r.code, # 设置 id，保存后续处理需要使用的值。
            name=r.name, price=r.price, quantity=r.quantity, # 设置 name，保存后续处理需要使用的值。
            reason=r.reason, pnl=r.pnl, created_at=r.created_at, # 设置 reason，保存后续处理需要使用的值。
        )
        for r in rows  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]
    return ApiResponse.ok(data=result)  # 返回当前函数的处理结果或页面要渲染的结构。


@router.post("/trades")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def create_trade(  # 定义 create_trade 函数，把这段可复用处理逻辑集中封装。
    body: TradeCreate, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[TradeResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """创建交易记录（后端生成 id + createdAt）"""
    trade = UserTrade( # 设置 trade，保存后续处理需要使用的值。
        id=str(uuid.uuid4()), # 设置 id，保存后续处理需要使用的值。
        date=body.date, # 设置 date，保存后续处理需要使用的值。
        type=body.type, # 设置 type，保存后续处理需要使用的值。
        code=body.code, # 设置 code，保存后续处理需要使用的值。
        name=body.name, # 设置 name，保存后续处理需要使用的值。
        price=body.price, # 设置 price，保存后续处理需要使用的值。
        quantity=body.quantity, # 设置 quantity，保存后续处理需要使用的值。
        reason=body.reason, # 设置 reason，保存后续处理需要使用的值。
        pnl=body.pnl, # 设置 pnl，保存后续处理需要使用的值。
        created_at=int(time.time() * 1000), # 设置 created_at，保存后续处理需要使用的值。
    )
    session.add(trade)  # 把数据对象加入数据库会话，准备后续提交保存。
    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
    session.refresh(trade) # 调用这行代码对应的处理能力，推进当前业务流程。

    return ApiResponse.ok(data=TradeResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        id=trade.id, date=trade.date, type=trade.type, code=trade.code, # 设置 id，保存后续处理需要使用的值。
        name=trade.name, price=trade.price, quantity=trade.quantity, # 设置 name，保存后续处理需要使用的值。
        reason=trade.reason, pnl=trade.pnl, created_at=trade.created_at, # 设置 reason，保存后续处理需要使用的值。
    ))


@router.delete("/trades/{trade_id}")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def delete_trade(  # 定义 delete_trade 函数，把这段可复用处理逻辑集中封装。
    trade_id: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[dict]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """删除交易记录（幂等：不存在也不报错）"""
    trade = session.get(UserTrade, trade_id) # 设置 trade，保存后续处理需要使用的值。
    if trade:  # 判断 trade，决定是否进入这个处理分支。
        session.delete(trade) # 调用这行代码对应的处理能力，推进当前业务流程。
        session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
    return ApiResponse.ok(data={"deleted": True})  # 返回当前函数的处理结果或页面要渲染的结构。


# ===================================================================
# 6.2 交易日记 /api/user/diary
# ===================================================================

@router.get("/diary")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_diary(  # 定义 get_diary 函数，把这段可复用处理逻辑集中封装。
    date: str = Query(..., description="日期，格式 YYYY-MM-DD"),  # 定义接口查询参数的默认值、校验规则或说明。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[DiaryResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """查询指定日期的日记（无记录返回空内容，不返回 404）"""
    diary = session.get(UserDiary, date) # 设置 diary，保存后续处理需要使用的值。
    if diary:  # 判断 diary，决定是否进入这个处理分支。
        return ApiResponse.ok(data=DiaryResponse(date=diary.date, content=diary.content))  # 返回当前函数的处理结果或页面要渲染的结构。
    # 无记录 → 返回空内容
    return ApiResponse.ok(data=DiaryResponse(date=date, content=""))  # 返回当前函数的处理结果或页面要渲染的结构。


@router.put("/diary")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def upsert_diary(  # 定义 upsert_diary 函数，把这段可复用处理逻辑集中封装。
    body: DiaryUpdate, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[DiaryResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """UPSERT 日记（有则覆盖，无则创建）"""
    existing = session.get(UserDiary, body.date) # 设置 existing，保存后续处理需要使用的值。
    if existing:  # 判断 existing，决定是否进入这个处理分支。
        existing.content = body.content # 执行当前语句，完成该位置对应的数据处理或流程控制。
    else:  # 处理上一个条件不成立时的备用逻辑。
        existing = UserDiary(date=body.date, content=body.content) # 设置 existing，保存后续处理需要使用的值。
        session.add(existing)  # 把数据对象加入数据库会话，准备后续提交保存。
    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
    session.refresh(existing) # 调用这行代码对应的处理能力，推进当前业务流程。

    return ApiResponse.ok(data=DiaryResponse(date=existing.date, content=existing.content))  # 返回当前函数的处理结果或页面要渲染的结构。


# ===================================================================
# 6.3 关注计划 /api/user/watchplan
# ===================================================================

@router.get("/watchplan")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_watchplan(  # 定义 get_watchplan 函数，把这段可复用处理逻辑集中封装。
    date: str = Query(..., description="日期，格式 YYYY-MM-DD"),  # 定义接口查询参数的默认值、校验规则或说明。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[list[WatchPlanResponse]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """查询指定日期的关注计划"""
    rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(UserWatchPlan).where(UserWatchPlan.date == date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    result = [ # 设置 result，保存后续处理需要使用的值。
        WatchPlanResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
            id=r.id, date=r.date, code=r.code, name=r.name, # 设置 id，保存后续处理需要使用的值。
            current_board=r.current_board, reason=r.reason, # 设置 current_board，保存后续处理需要使用的值。
            strategy=r.strategy, created_at=r.created_at, # 设置 strategy，保存后续处理需要使用的值。
        )
        for r in rows  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]
    return ApiResponse.ok(data=result)  # 返回当前函数的处理结果或页面要渲染的结构。


@router.post("/watchplan")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def create_watchplan(  # 定义 create_watchplan 函数，把这段可复用处理逻辑集中封装。
    body: WatchPlanCreate, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[WatchPlanResponse]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """创建关注计划（后端生成 id + createdAt）"""
    plan = UserWatchPlan( # 设置 plan，保存后续处理需要使用的值。
        id=str(uuid.uuid4()), # 设置 id，保存后续处理需要使用的值。
        date=body.date, # 设置 date，保存后续处理需要使用的值。
        code=body.code, # 设置 code，保存后续处理需要使用的值。
        name=body.name, # 设置 name，保存后续处理需要使用的值。
        current_board=body.current_board, # 设置 current_board，保存后续处理需要使用的值。
        reason=body.reason, # 设置 reason，保存后续处理需要使用的值。
        strategy=body.strategy, # 设置 strategy，保存后续处理需要使用的值。
        created_at=int(time.time() * 1000), # 设置 created_at，保存后续处理需要使用的值。
    )
    session.add(plan)  # 把数据对象加入数据库会话，准备后续提交保存。
    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
    session.refresh(plan) # 调用这行代码对应的处理能力，推进当前业务流程。

    return ApiResponse.ok(data=WatchPlanResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        id=plan.id, date=plan.date, code=plan.code, name=plan.name, # 设置 id，保存后续处理需要使用的值。
        current_board=plan.current_board, reason=plan.reason, # 设置 current_board，保存后续处理需要使用的值。
        strategy=plan.strategy, created_at=plan.created_at, # 设置 strategy，保存后续处理需要使用的值。
    ))


@router.delete("/watchplan/{plan_id}")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def delete_watchplan(  # 定义 delete_watchplan 函数，把这段可复用处理逻辑集中封装。
    plan_id: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[dict]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """删除关注计划（幂等）"""
    plan = session.get(UserWatchPlan, plan_id) # 设置 plan，保存后续处理需要使用的值。
    if plan:  # 判断 plan，决定是否进入这个处理分支。
        session.delete(plan) # 调用这行代码对应的处理能力，推进当前业务流程。
        session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
    return ApiResponse.ok(data={"deleted": True})  # 返回当前函数的处理结果或页面要渲染的结构。


# ===================================================================
# 6.4 自选股 /api/user/watchlist（无 date 参数）
# ===================================================================

@router.get("/watchlist")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_watchlist(  # 定义 get_watchlist 函数，把这段可复用处理逻辑集中封装。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[list[str]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """获取全部自选股代码列表"""
    rows = session.exec(select(UserWatchList)).all()  # 执行数据库查询，读取后续接口或计算需要的数据。
    codes = [r.code for r in rows] # 设置 codes，保存后续处理需要使用的值。
    return ApiResponse.ok(data=codes)  # 返回当前函数的处理结果或页面要渲染的结构。


@router.post("/watchlist")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def add_watchlist(  # 定义 add_watchlist 函数，把这段可复用处理逻辑集中封装。
    body: WatchListAdd, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[dict]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """添加自选股（幂等：重复 code 不报错）"""
    existing = session.get(UserWatchList, body.code) # 设置 existing，保存后续处理需要使用的值。
    if not existing:  # 判断 not existing，决定是否进入这个处理分支。
        session.add(UserWatchList(code=body.code))  # 把数据对象加入数据库会话，准备后续提交保存。
        session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
    return ApiResponse.ok(data={"added": True})  # 返回当前函数的处理结果或页面要渲染的结构。


@router.delete("/watchlist/{code}")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def delete_watchlist(  # 定义 delete_watchlist 函数，把这段可复用处理逻辑集中封装。
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[dict]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """删除自选股（幂等）"""
    existing = session.get(UserWatchList, code) # 设置 existing，保存后续处理需要使用的值。
    if existing:  # 判断 existing，决定是否进入这个处理分支。
        session.delete(existing) # 调用这行代码对应的处理能力，推进当前业务流程。
        session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
    return ApiResponse.ok(data={"deleted": True})  # 返回当前函数的处理结果或页面要渲染的结构。


# ===================================================================
# 6.5 复盘清单 /api/user/checklist
# ===================================================================

@router.get("/checklist")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def get_checklist(  # 定义 get_checklist 函数，把这段可复用处理逻辑集中封装。
    date: str = Query(..., description="日期，格式 YYYY-MM-DD"),  # 定义接口查询参数的默认值、校验规则或说明。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[list[str]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """查询指定日期的已勾选清单项（无记录返回空数组，不返回 404）"""
    rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(UserChecklist).where(UserChecklist.date == date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    items = [r.item_id for r in rows] # 设置 items，保存后续处理需要使用的值。
    return ApiResponse.ok(data=items)  # 返回当前函数的处理结果或页面要渲染的结构。


@router.put("/checklist")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def update_checklist(  # 定义 update_checklist 函数，把这段可复用处理逻辑集中封装。
    body: ChecklistUpdate, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session = Depends(get_session),  # 通过 FastAPI 依赖注入获取数据库会话或共享能力。
) -> ApiResponse[dict]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """全量替换清单：先 DELETE WHERE date=? 再 INSERT 全部 checkedItems"""
    # 1. 删除该日期的全部记录
    session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        delete(UserChecklist).where(UserChecklist.date == body.date) # 调用这行代码对应的处理能力，推进当前业务流程。
    )

    # 2. 插入新的 checkedItems
    for item_id in body.checked_items:  # 遍历数据集合，逐项执行同一套处理逻辑。
        session.add(UserChecklist(date=body.date, item_id=item_id))  # 把数据对象加入数据库会话，准备后续提交保存。

    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
    return ApiResponse.ok(data={"updated": True})  # 返回当前函数的处理结果或页面要渲染的结构。
