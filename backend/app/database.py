"""
文件说明：数据库连接与初始化模块。
作用：创建 SQLite/SQLModel 会话，负责建表、兼容迁移和数据库访问入口。
"""

from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。

from sqlalchemy import event  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import create_engine, Session  # 导入依赖模块或业务对象，供后续代码使用。
from app.config import DB_PATH  # 导入依赖模块或业务对象，供后续代码使用。

DB_FILE = Path(DB_PATH).resolve() # 设置 DB_FILE，保存后续处理需要使用的值。
DB_FILE.parent.mkdir(parents=True, exist_ok=True) # 调用这行代码对应的处理能力，推进当前业务流程。

engine = create_engine( # 设置 engine，保存后续处理需要使用的值。
    f"sqlite:///{DB_FILE.as_posix()}", # 调用这行代码对应的处理能力，推进当前业务流程。
    connect_args={"check_same_thread": False, "timeout": 30}, # 设置 connect_args，保存后续处理需要使用的值。
)


def migrate_legacy_jiuyan_action_tables() -> None:  # 定义 migrate_legacy_jiuyan_action_tables 函数，把这段可复用处理逻辑集中封装。
    """Rename legacy jiuyang action tables to jiuyan action tables."""
    mapping = { # 设置 mapping，保存后续处理需要使用的值。
        "jiuyang_action_snapshot": "jiuyan_action_snapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "jiuyang_action_board": "jiuyan_action_board", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "jiuyang_action_stock": "jiuyan_action_stock", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    with engine.begin() as conn: # 打开上下文资源，并在代码块结束后自动清理。
        existing = { # 设置 existing，保存后续处理需要使用的值。
            row[0] # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for row in conn.exec_driver_sql(  # 遍历数据集合，逐项执行同一套处理逻辑。
                "SELECT name FROM sqlite_master WHERE type='table'" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ).fetchall() # 调用这行代码对应的处理能力，推进当前业务流程。
        }
        for old_name, new_name in mapping.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
            if old_name in existing and new_name not in existing:  # 判断 old_name in existing and new_name not in existing，决定是否进入这个处理分支。
                conn.exec_driver_sql(f"ALTER TABLE {old_name} RENAME TO {new_name}") # 调用这行代码对应的处理能力，推进当前业务流程。
                existing.discard(old_name) # 调用这行代码对应的处理能力，推进当前业务流程。
                existing.add(new_name) # 调用这行代码对应的处理能力，推进当前业务流程。


migrate_legacy_jiuyang_action_tables = migrate_legacy_jiuyan_action_tables # 设置 migrate_legacy_jiuyang_action_tables，保存后续处理需要使用的值。


@event.listens_for(engine, "connect") # 给下面的函数或类添加框架约定的额外能力。
def set_sqlite_pragma(dbapi_conn, connection_record):  # 定义 set_sqlite_pragma 函数，把这段可复用处理逻辑集中封装。
    """每次连接时设置 SQLite PRAGMA"""
    cursor = dbapi_conn.cursor() # 设置 cursor，保存后续处理需要使用的值。
    cursor.execute("PRAGMA journal_mode=WAL")       # 写前日志，支持并行读
    cursor.execute("PRAGMA busy_timeout=5000")       # 等待锁 5 秒
    cursor.execute("PRAGMA synchronous=NORMAL")      # WAL 下 NORMAL 已足够安全
    cursor.execute("PRAGMA cache_size=-64000")       # 64MB 缓存
    cursor.execute("PRAGMA foreign_keys=ON")         # 启用外键约束
    cursor.close() # 调用这行代码对应的处理能力，推进当前业务流程。


def get_session():  # 定义 get_session 函数，把这段可复用处理逻辑集中封装。
    """FastAPI Depends 注入用的 Session 生成器"""
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        yield session # 执行当前语句，完成该位置对应的数据处理或流程控制。
