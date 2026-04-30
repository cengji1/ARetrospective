"""
文件说明：涨停晋级统计服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

import logging  # 导入依赖模块或业务对象，供后续代码使用。
from collections import defaultdict  # 导入依赖模块或业务对象，供后续代码使用。

from sqlmodel import Session, select, delete  # 导入依赖模块或业务对象，供后续代码使用。

from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import DailyLimitUp, DailyPromotion  # 导入依赖模块或业务对象，供后续代码使用。
from app.utils.date_utils import get_prev_trade_day  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("service.promotion") # 设置 logger，保存后续处理需要使用的值。


async def calculate_promotion(date: str) -> int:  # 定义 calculate_promotion 函数，把这段可复用处理逻辑集中封装。
    """计算晋级率: 昨日 N 板 → 今日 N+1 板 的成功率"""
    logger.info(f"[promotion] 开始计算 date={date}")  # 记录运行日志，用于观察流程状态和排查问题。

    prev_date = get_prev_trade_day(date) # 设置 prev_date，保存后续处理需要使用的值。
    if prev_date == date:  # 判断 prev_date == date，决定是否进入这个处理分支。
        logger.warning("[promotion] 无法获取前一交易日，跳过")  # 记录运行日志，用于观察流程状态和排查问题。
        return 0  # 返回当前函数的处理结果或页面要渲染的结构。

    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        # 昨日涨停股（按连板数分组）
        yesterday_stocks = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyLimitUp).where(DailyLimitUp.date == prev_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

        # 今日涨停股（按连板数分组）
        today_stocks = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyLimitUp).where(DailyLimitUp.date == date)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    if not yesterday_stocks:  # 判断 not yesterday_stocks，决定是否进入这个处理分支。
        logger.info(f"[promotion] 昨日 {prev_date} 无涨停数据，跳过")  # 记录运行日志，用于观察流程状态和排查问题。
        return 0  # 返回当前函数的处理结果或页面要渲染的结构。

    # 昨日按 board 分组
    yesterday_by_board: dict[int, set[str]] = defaultdict(set) # 调用这行代码对应的处理能力，推进当前业务流程。
    for s in yesterday_stocks:  # 遍历数据集合，逐项执行同一套处理逻辑。
        yesterday_by_board[s.board].add(s.code) # 调用这行代码对应的处理能力，推进当前业务流程。

    # 今日按 board 分组
    today_by_board: dict[int, set[str]] = defaultdict(set) # 调用这行代码对应的处理能力，推进当前业务流程。
    for s in today_stocks:  # 遍历数据集合，逐项执行同一套处理逻辑。
        today_by_board[s.board].add(s.code) # 调用这行代码对应的处理能力，推进当前业务流程。

    # 计算每个层级的晋级率
    records: list[DailyPromotion] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for from_board in sorted(yesterday_by_board.keys()):  # 遍历数据集合，逐项执行同一套处理逻辑。
        to_board = from_board + 1 # 设置 to_board，保存后续处理需要使用的值。
        total = len(yesterday_by_board[from_board]) # 设置 total，保存后续处理需要使用的值。

        # 在今日 to_board 中找到交集
        success_codes = yesterday_by_board[from_board] & today_by_board.get(to_board, set()) # 设置 success_codes，保存后续处理需要使用的值。
        success = len(success_codes) # 设置 success，保存后续处理需要使用的值。
        rate = round(success / total * 100, 1) if total > 0 else 0.0 # 设置 rate，保存后续处理需要使用的值。

        records.append(DailyPromotion( # 调用这行代码对应的处理能力，推进当前业务流程。
            date=date, # 设置 date，保存后续处理需要使用的值。
            from_board=from_board, # 设置 from_board，保存后续处理需要使用的值。
            to_board=to_board, # 设置 to_board，保存后续处理需要使用的值。
            total=total, # 设置 total，保存后续处理需要使用的值。
            success=success, # 设置 success，保存后续处理需要使用的值。
            rate=rate, # 设置 rate，保存后续处理需要使用的值。
        ))

    # 幂等写入
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        session.exec(delete(DailyPromotion).where(DailyPromotion.date == date))  # 执行数据库查询，读取后续接口或计算需要的数据。
        session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

        for rec in records:  # 遍历数据集合，逐项执行同一套处理逻辑。
            session.add(rec)  # 把数据对象加入数据库会话，准备后续提交保存。
        session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

    logger.info(f"[promotion] 计算完成 date={date} 记录={len(records)}")  # 记录运行日志，用于观察流程状态和排查问题。
    return len(records)  # 返回当前函数的处理结果或页面要渲染的结构。
