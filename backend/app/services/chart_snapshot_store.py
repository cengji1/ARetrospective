"""
文件说明：图表快照存储服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

from datetime import datetime  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。

from sqlmodel import Session  # 导入依赖模块或业务对象，供后续代码使用。

from app.config import BASE_DIR  # 导入依赖模块或业务对象，供后续代码使用。
from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import ChartSnapshot  # 导入依赖模块或业务对象，供后续代码使用。


def _normalize_code(raw_code: str) -> str:  # 定义 _normalize_code 函数，把这段可复用处理逻辑集中封装。
    code = "".join(ch for ch in str(raw_code or "").strip() if ch.isdigit()) # 设置 code，保存后续处理需要使用的值。
    if len(code) >= 6:  # 判断 len(code) >= 6，决定是否进入这个处理分支。
        return code[-6:]  # 返回当前函数的处理结果或页面要渲染的结构。
    return code  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_chart_type(chart_type: str) -> str:  # 定义 _normalize_chart_type 函数，把这段可复用处理逻辑集中封装。
    value = str(chart_type or "").strip().lower() # 设置 value，保存后续处理需要使用的值。
    return value if value in {"min", "daily"} else ""  # 返回当前函数的处理结果或页面要渲染的结构。


def _relative_path(path: Path | None) -> str:  # 定义 _relative_path 函数，把这段可复用处理逻辑集中封装。
    if path is None:  # 判断 path is None，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return str(path.resolve().relative_to(BASE_DIR.resolve())).replace("\\", "/")  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return str(path)  # 返回当前函数的处理结果或页面要渲染的结构。


def _upsert(  # 定义 _upsert 函数，把这段可复用处理逻辑集中封装。
    *,
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    chart_type: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    available: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    file_path: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    file_size: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        row = session.get(ChartSnapshot, (date, code, chart_type)) # 设置 row，保存后续处理需要使用的值。
        if row is None:  # 判断 row is None，决定是否进入这个处理分支。
            row = ChartSnapshot(date=date, code=code, chart_type=chart_type) # 设置 row，保存后续处理需要使用的值。
        row.available = bool(available) # 调用这行代码对应的处理能力，推进当前业务流程。
        row.source = str(source or "") # 调用这行代码对应的处理能力，推进当前业务流程。
        row.trade_date = str(trade_date or "") # 调用这行代码对应的处理能力，推进当前业务流程。
        row.file_path = str(file_path or "") # 调用这行代码对应的处理能力，推进当前业务流程。
        row.file_size = int(file_size or 0) # 调用这行代码对应的处理能力，推进当前业务流程。
        row.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S") # 调用这行代码对应的处理能力，推进当前业务流程。
        session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。
        session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。


def get_chart_snapshot_status(  # 定义 get_chart_snapshot_status 函数，把这段可复用处理逻辑集中封装。
    *,
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    chart_type: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> ChartSnapshot | None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    normalized_code = _normalize_code(code) # 设置 normalized_code，保存后续处理需要使用的值。
    normalized_type = _normalize_chart_type(chart_type) # 设置 normalized_type，保存后续处理需要使用的值。
    if not date or not normalized_code or not normalized_type:  # 判断 not date or not normalized_code or not normalized_type，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        row = session.get(ChartSnapshot, (date, normalized_code, normalized_type)) # 设置 row，保存后续处理需要使用的值。
        if row is None:  # 判断 row is None，决定是否进入这个处理分支。
            return None  # 返回当前函数的处理结果或页面要渲染的结构。
        session.expunge(row) # 调用这行代码对应的处理能力，推进当前业务流程。
        return row  # 返回当前函数的处理结果或页面要渲染的结构。


def should_skip_live_fetch(  # 定义 should_skip_live_fetch 函数，把这段可复用处理逻辑集中封装。
    *,
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    chart_type: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    cooldown_seconds: int = 1800, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> bool: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    row = get_chart_snapshot_status(date=date, code=code, chart_type=chart_type) # 设置 row，保存后续处理需要使用的值。
    if row is None or row.available:  # 判断 row is None or row.available，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    updated_at = str(row.updated_at or "").strip() # 设置 updated_at，保存后续处理需要使用的值。
    if not updated_at:  # 判断 not updated_at，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        updated_time = datetime.strptime(updated_at, "%Y-%m-%d %H:%M:%S") # 设置 updated_time，保存后续处理需要使用的值。
    except ValueError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。

    delta = (datetime.now() - updated_time).total_seconds() # 设置 delta，保存后续处理需要使用的值。
    return delta < max(0, cooldown_seconds)  # 返回当前函数的处理结果或页面要渲染的结构。


def mark_chart_snapshot_missing(  # 定义 mark_chart_snapshot_missing 函数，把这段可复用处理逻辑集中封装。
    *,
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    chart_type: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source: str = "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    today = datetime.now().strftime("%Y-%m-%d") # 设置 today，保存后续处理需要使用的值。
    if str(date or "") != today:  # 判断 str(date or "") != today，决定是否进入这个处理分支。
        return # 返回计算或组装后的结果，交给调用方继续使用。
    normalized_code = _normalize_code(code) # 设置 normalized_code，保存后续处理需要使用的值。
    normalized_type = _normalize_chart_type(chart_type) # 设置 normalized_type，保存后续处理需要使用的值。
    if not date or not normalized_code or not normalized_type:  # 判断 not date or not normalized_code or not normalized_type，决定是否进入这个处理分支。
        return # 返回计算或组装后的结果，交给调用方继续使用。
    _upsert( # 调用这行代码对应的处理能力，推进当前业务流程。
        date=date, # 设置 date，保存后续处理需要使用的值。
        code=normalized_code, # 设置 code，保存后续处理需要使用的值。
        chart_type=normalized_type, # 设置 chart_type，保存后续处理需要使用的值。
        available=False, # 设置 available，保存后续处理需要使用的值。
        source=source, # 设置 source，保存后续处理需要使用的值。
        trade_date="", # 设置 trade_date，保存后续处理需要使用的值。
        file_path="", # 设置 file_path，保存后续处理需要使用的值。
        file_size=0, # 设置 file_size，保存后续处理需要使用的值。
    )


def upsert_chart_snapshot_record(  # 定义 upsert_chart_snapshot_record 函数，把这段可复用处理逻辑集中封装。
    *,
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    chart_type: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    path: Path | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    normalized_code = _normalize_code(code) # 设置 normalized_code，保存后续处理需要使用的值。
    normalized_type = _normalize_chart_type(chart_type) # 设置 normalized_type，保存后续处理需要使用的值。
    if not date or not normalized_code or not normalized_type:  # 判断 not date or not normalized_code or not normalized_type，决定是否进入这个处理分支。
        return # 返回计算或组装后的结果，交给调用方继续使用。

    file_path = _relative_path(path) if path else "" # 设置 file_path，保存后续处理需要使用的值。
    file_size = 0 # 设置 file_size，保存后续处理需要使用的值。
    available = False # 设置 available，保存后续处理需要使用的值。
    if path and path.exists():  # 判断 path and path.exists()，决定是否进入这个处理分支。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            file_size = int(path.stat().st_size) # 设置 file_size，保存后续处理需要使用的值。
            available = file_size > 0 # 设置 available，保存后续处理需要使用的值。
        except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            file_size = 0 # 设置 file_size，保存后续处理需要使用的值。
            available = False # 设置 available，保存后续处理需要使用的值。

    _upsert( # 调用这行代码对应的处理能力，推进当前业务流程。
        date=date, # 设置 date，保存后续处理需要使用的值。
        code=normalized_code, # 设置 code，保存后续处理需要使用的值。
        chart_type=normalized_type, # 设置 chart_type，保存后续处理需要使用的值。
        available=available, # 设置 available，保存后续处理需要使用的值。
        source=source, # 设置 source，保存后续处理需要使用的值。
        trade_date=(trade_date or date), # 设置 trade_date，保存后续处理需要使用的值。
        file_path=file_path, # 设置 file_path，保存后续处理需要使用的值。
        file_size=file_size, # 设置 file_size，保存后续处理需要使用的值。
    )
