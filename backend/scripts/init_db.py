"""
文件说明：数据库初始化脚本。
作用：用于创建 SQLite 表结构并准备后端运行所需的基础数据库。
"""

import sys  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。

# 将 backend/ 加入 sys.path 以支持 from app.xxx import
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)) # 调用这行代码对应的处理能力，推进当前业务流程。

from sqlmodel import SQLModel  # 导入依赖模块或业务对象，供后续代码使用。
from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。

# 必须导入全部 table=True 的模型，否则 metadata 不包含它们
from app.models.tables import (  # noqa: F401
    DailyMarket, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyLimitUp, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyFried, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyPromotion, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailySector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonTiger, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonSeat, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    MarketNews, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    TradeCalendar, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    UserTrade, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    UserDiary, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    UserWatchPlan, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    UserWatchList, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    UserChecklist, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    IntradayCandidate, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    IntradaySnapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    AuctionSnapshotCache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ChartSnapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    JiuyanActionBoard, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    JiuyanActionSnapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    JiuyanActionStock, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    MarketStructureCache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    SyncLog, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)


def main():  # 定义 main 函数，把这段可复用处理逻辑集中封装。
    print("正在创建数据库表...") # 调用这行代码对应的处理能力，推进当前业务流程。
    # 确保 data 目录存在
    data_dir = Path(__file__).resolve().parent.parent / "data" # 设置 data_dir，保存后续处理需要使用的值。
    data_dir.mkdir(parents=True, exist_ok=True) # 调用这行代码对应的处理能力，推进当前业务流程。

    SQLModel.metadata.create_all(engine) # 调用这行代码对应的处理能力，推进当前业务流程。
    print("All database tables created.") # 调用这行代码对应的处理能力，推进当前业务流程。

    # 验证
    from sqlalchemy import inspect  # 导入依赖模块或业务对象，供后续代码使用。
    inspector = inspect(engine) # 设置 inspector，保存后续处理需要使用的值。
    tables = inspector.get_table_names() # 设置 tables，保存后续处理需要使用的值。
    print(f"数据库中的表: {tables}") # 调用这行代码对应的处理能力，推进当前业务流程。
    print(f"共 {len(tables)} 张表") # 调用这行代码对应的处理能力，推进当前业务流程。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    main() # 调用这行代码对应的处理能力，推进当前业务流程。
