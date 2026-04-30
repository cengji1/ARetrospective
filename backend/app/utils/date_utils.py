"""
文件说明：交易日期工具模块。
作用：提供交易日判断、日期归一化、最近交易日和跨接口日期转换能力。
"""

from datetime import datetime, timedelta, time as dt_time  # 导入依赖模块或业务对象，供后续代码使用。

from sqlmodel import Session, select  # 导入依赖模块或业务对象，供后续代码使用。

# 内存缓存：启动时从 DB 加载
_trade_days: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
_calendar: dict[str, dict] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
_calendar_loaded: bool = False # 执行当前语句，完成该位置对应的数据处理或流程控制。


def load_trade_calendar(session: Session) -> None:  # 定义 load_trade_calendar 函数，把这段可复用处理逻辑集中封装。
    """启动时调用一次，加载交易日历到内存"""
    global _trade_days, _calendar, _calendar_loaded # 执行当前语句，完成该位置对应的数据处理或流程控制。
    from app.models.tables import TradeCalendar  # 导入依赖模块或业务对象，供后续代码使用。

    rows = session.exec(select(TradeCalendar)).all()  # 执行数据库查询，读取后续接口或计算需要的数据。
    _trade_days = {r.date for r in rows if r.is_open} # 设置 _trade_days，保存后续处理需要使用的值。
    _calendar = { # 设置 _calendar，保存后续处理需要使用的值。
        r.date: {"pre": r.pre_date, "next": r.next_date} # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for r in rows  # 遍历数据集合，逐项执行同一套处理逻辑。
    }
    _calendar_loaded = bool(rows) # 设置 _calendar_loaded，保存后续处理需要使用的值。


def is_trade_day(date: str) -> bool:  # 定义 is_trade_day 函数，把这段可复用处理逻辑集中封装。
    """判断是否为交易日"""
    if not _trade_days:  # 判断 not _trade_days，决定是否进入这个处理分支。
        return False  # 交易日历未初始化时，采用保守策略
    return date in _trade_days  # 返回当前函数的处理结果或页面要渲染的结构。


def get_last_sync_date() -> str | None:  # 定义 get_last_sync_date 函数，把这段可复用处理逻辑集中封装。
    """查询 daily_market 表最新的 date（用于定时任务判断今天是否已同步）"""
    from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
    from app.models.tables import DailyMarket  # 导入依赖模块或业务对象，供后续代码使用。

    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        result = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyMarket.date).order_by(DailyMarket.date.desc()).limit(1)  # 执行数据库查询，读取后续接口或计算需要的数据。
        ).first() # 调用这行代码对应的处理能力，推进当前业务流程。
        return result  # 返回当前函数的处理结果或页面要渲染的结构。


def get_prev_trade_day(date: str) -> str:  # 定义 get_prev_trade_day 函数，把这段可复用处理逻辑集中封装。
    """获取上一个交易日"""
    cal = _calendar.get(date) # 设置 cal，保存后续处理需要使用的值。
    if cal and cal["pre"]:  # 判断 cal and cal["pre"]，决定是否进入这个处理分支。
        return cal["pre"]  # 返回当前函数的处理结果或页面要渲染的结构。
    # 兜底：往前找
    d = datetime.strptime(date, "%Y-%m-%d") # 设置 d，保存后续处理需要使用的值。
    for _ in range(30):  # 遍历数据集合，逐项执行同一套处理逻辑。
        d -= timedelta(days=1) # 调用这行代码对应的处理能力，推进当前业务流程。
        ds = d.strftime("%Y-%m-%d") # 设置 ds，保存后续处理需要使用的值。
        if ds in _trade_days:  # 判断 ds in _trade_days，决定是否进入这个处理分支。
            return ds  # 返回当前函数的处理结果或页面要渲染的结构。
    return date  # 返回当前函数的处理结果或页面要渲染的结构。


def get_next_trade_day(date: str) -> str:  # 定义 get_next_trade_day 函数，把这段可复用处理逻辑集中封装。
    """获取下一个交易日"""
    cal = _calendar.get(date) # 设置 cal，保存后续处理需要使用的值。
    if cal and cal["next"]:  # 判断 cal and cal["next"]，决定是否进入这个处理分支。
        return cal["next"]  # 返回当前函数的处理结果或页面要渲染的结构。
    # 兜底：往后找
    d = datetime.strptime(date, "%Y-%m-%d") # 设置 d，保存后续处理需要使用的值。
    for _ in range(30):  # 遍历数据集合，逐项执行同一套处理逻辑。
        d += timedelta(days=1) # 调用这行代码对应的处理能力，推进当前业务流程。
        ds = d.strftime("%Y-%m-%d") # 设置 ds，保存后续处理需要使用的值。
        if ds in _trade_days:  # 判断 ds in _trade_days，决定是否进入这个处理分支。
            return ds  # 返回当前函数的处理结果或页面要渲染的结构。
    return date  # 返回当前函数的处理结果或页面要渲染的结构。


def resolve_date(requested_date: str) -> tuple[str, str]:  # 定义 resolve_date 函数，把这段可复用处理逻辑集中封装。
    """返回 (requested_date, actual_date)"""
    if not _trade_days:  # 判断 not _trade_days，决定是否进入这个处理分支。
        # trade_calendar 未初始化时，跳过回退逻辑
        return requested_date, requested_date  # 返回当前函数的处理结果或页面要渲染的结构。
    if is_trade_day(requested_date):  # 判断 is_trade_day(requested_date)，决定是否进入这个处理分支。
        return requested_date, requested_date  # 返回当前函数的处理结果或页面要渲染的结构。
    actual = get_prev_trade_day(requested_date) # 设置 actual，保存后续处理需要使用的值。
    return requested_date, actual  # 返回当前函数的处理结果或页面要渲染的结构。


def get_trade_calendar_status() -> dict:  # 定义 get_trade_calendar_status 函数，把这段可复用处理逻辑集中封装。
    """返回交易日历加载状态，供 admin/status 使用"""
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "loaded": _calendar_loaded, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "openDays": len(_trade_days), # 调用这行代码对应的处理能力，推进当前业务流程。
        "fallbackPolicy": "closed_when_calendar_unavailable", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


_INTRADAY_WINDOWS: tuple[tuple[dt_time, dt_time], ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    (dt_time(hour=9, minute=15), dt_time(hour=11, minute=30)), # 调用这行代码对应的处理能力，推进当前业务流程。
    (dt_time(hour=12, minute=55), dt_time(hour=15, minute=5)), # 调用这行代码对应的处理能力，推进当前业务流程。
)


def get_intraday_session_windows() -> list[str]:  # 定义 get_intraday_session_windows 函数，把这段可复用处理逻辑集中封装。
    """Return configured intraday windows in HH:MM-HH:MM format."""
    return [f"{start.strftime('%H:%M')}-{end.strftime('%H:%M')}" for start, end in _INTRADAY_WINDOWS]  # 返回当前函数的处理结果或页面要渲染的结构。


def is_intraday_session_window(now: datetime | None = None) -> bool:  # 定义 is_intraday_session_window 函数，把这段可复用处理逻辑集中封装。
    """Return whether current time is within auction/trading windows."""
    current = now or datetime.now() # 设置 current，保存后续处理需要使用的值。
    clock = current.time() # 设置 clock，保存后续处理需要使用的值。
    for start, end in _INTRADAY_WINDOWS:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if start <= clock <= end:  # 判断 start <= clock <= end，决定是否进入这个处理分支。
            return True  # 返回当前函数的处理结果或页面要渲染的结构。
    return False  # 返回当前函数的处理结果或页面要渲染的结构。
