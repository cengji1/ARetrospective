"""
文件说明：韭研公社题材行动图谱服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import logging  # 导入依赖模块或业务对象，供后续代码使用。

from sqlalchemy import text  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, select  # 导入依赖模块或业务对象，供后续代码使用。

from app.models.responses import (  # 导入依赖模块或业务对象，供后续代码使用。
    JiuyanActionBoardResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    JiuyanActionResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    JiuyanActionStockResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.services.board_aliases import canonicalize_board_label  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import (  # 导入依赖模块或业务对象，供后续代码使用。
    JiuyanActionBoard, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    JiuyanActionSnapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    JiuyanActionStock, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.utils.date_utils import resolve_date  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("service.jiuyan_action") # 设置 logger，保存后续处理需要使用的值。


def _ensure_jiuyan_action_schema(session: Session) -> None:  # 定义 _ensure_jiuyan_action_schema 函数，把这段可复用处理逻辑集中封装。
    columns = { # 设置 columns，保存后续处理需要使用的值。
        str(row[1]) # 调用这行代码对应的处理能力，推进当前业务流程。
        for row in session.exec(text("PRAGMA table_info(jiuyan_action_snapshot)")).all()  # 遍历数据集合，逐项执行同一套处理逻辑。
    }
    if columns and "diagram_url" not in columns:  # 判断 columns and "diagram_url" not in columns，决定是否进入这个处理分支。
        session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            text("ALTER TABLE jiuyan_action_snapshot ADD COLUMN diagram_url TEXT DEFAULT ''") # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。


def build_jiuyan_action(date: str, session: Session) -> JiuyanActionResponse:  # 定义 build_jiuyan_action 函数，把这段可复用处理逻辑集中封装。
    requested_date, actual_date = resolve_date(date) # 调用这行代码对应的处理能力，推进当前业务流程。
    _ensure_jiuyan_action_schema(session) # 调用这行代码对应的处理能力，推进当前业务流程。

    snapshot = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(JiuyanActionSnapshot).where(JiuyanActionSnapshot.date == actual_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).first() # 调用这行代码对应的处理能力，推进当前业务流程。
    if snapshot is None:  # 判断 snapshot is None，决定是否进入这个处理分支。
        logger.warning("jiuyan_action_snapshot missing date=%s resolved=%s", date, actual_date)  # 记录运行日志，用于观察流程状态和排查问题。
        return JiuyanActionResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
            requested_date=requested_date, # 设置 requested_date，保存后续处理需要使用的值。
            actual_date=actual_date, # 设置 actual_date，保存后续处理需要使用的值。
            source_url="", # 设置 source_url，保存后续处理需要使用的值。
            diagram_url="", # 设置 diagram_url，保存后续处理需要使用的值。
            board_count=0, # 设置 board_count，保存后续处理需要使用的值。
            stock_count=0, # 设置 stock_count，保存后续处理需要使用的值。
            fetched_at="", # 设置 fetched_at，保存后续处理需要使用的值。
            boards=[], # 设置 boards，保存后续处理需要使用的值。
        )

    board_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(JiuyanActionBoard)  # 执行数据库查询，读取后续接口或计算需要的数据。
        .where(JiuyanActionBoard.date == actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        .order_by(JiuyanActionBoard.board_order) # 调用这行代码对应的处理能力，推进当前业务流程。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    stock_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(JiuyanActionStock)  # 执行数据库查询，读取后续接口或计算需要的数据。
        .where(JiuyanActionStock.date == actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        .order_by(JiuyanActionStock.board_order, JiuyanActionStock.stock_order) # 调用这行代码对应的处理能力，推进当前业务流程。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    board_stocks: dict[int, list[JiuyanActionStockResponse]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for stock in stock_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        board_stocks.setdefault(stock.board_order, []).append( # 调用这行代码对应的处理能力，推进当前业务流程。
            JiuyanActionStockResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
                stock_order=stock.stock_order, # 设置 stock_order，保存后续处理需要使用的值。
                code=stock.code, # 设置 code，保存后续处理需要使用的值。
                name=stock.name, # 设置 name，保存后续处理需要使用的值。
                latest_price=stock.latest_price, # 设置 latest_price，保存后续处理需要使用的值。
                board_hint=stock.board_hint, # 设置 board_hint，保存后续处理需要使用的值。
                pct_change=stock.pct_change, # 设置 pct_change，保存后续处理需要使用的值。
                limit_time=stock.limit_time, # 设置 limit_time，保存后续处理需要使用的值。
                analysis_title=stock.analysis_title, # 设置 analysis_title，保存后续处理需要使用的值。
                analysis=stock.analysis, # 设置 analysis，保存后续处理需要使用的值。
                article_url=stock.article_url, # 设置 article_url，保存后续处理需要使用的值。
                article_id=stock.article_id, # 设置 article_id，保存后续处理需要使用的值。
            )
        )

    boards: list[JiuyanActionBoardResponse] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for board in board_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        canonical = canonicalize_board_label(board.name, board.topic_reason) # 设置 canonical，保存后续处理需要使用的值。
        boards.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            JiuyanActionBoardResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
                board_order=board.board_order, # 设置 board_order，保存后续处理需要使用的值。
                name=board.name, # 设置 name，保存后续处理需要使用的值。
                canonical_key=canonical.key, # 设置 canonical_key，保存后续处理需要使用的值。
                canonical_label=canonical.label, # 设置 canonical_label，保存后续处理需要使用的值。
                stock_count=board.stock_count, # 设置 stock_count，保存后续处理需要使用的值。
                topic_reason=board.topic_reason, # 设置 topic_reason，保存后续处理需要使用的值。
                stocks=board_stocks.get(board.board_order, []), # 设置 stocks，保存后续处理需要使用的值。
            )
        )

    return JiuyanActionResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        requested_date=requested_date, # 设置 requested_date，保存后续处理需要使用的值。
        actual_date=actual_date, # 设置 actual_date，保存后续处理需要使用的值。
        source_url=snapshot.source_url, # 设置 source_url，保存后续处理需要使用的值。
        diagram_url=snapshot.diagram_url, # 设置 diagram_url，保存后续处理需要使用的值。
        board_count=snapshot.board_count, # 设置 board_count，保存后续处理需要使用的值。
        stock_count=snapshot.stock_count, # 设置 stock_count，保存后续处理需要使用的值。
        fetched_at=snapshot.fetched_at, # 设置 fetched_at，保存后续处理需要使用的值。
        boards=boards, # 设置 boards，保存后续处理需要使用的值。
    )


build_jiuyang_action = build_jiuyan_action # 设置 build_jiuyang_action，保存后续处理需要使用的值。
