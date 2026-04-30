"""
文件说明：test_market_date_alignment 自动化测试。
作用：验证对应接口、服务或工具函数的行为，防止后端改动破坏既有业务逻辑。
"""

from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
import unittest  # 导入依赖模块或业务对象，供后续代码使用。
from unittest.mock import AsyncMock, patch  # 导入依赖模块或业务对象，供后续代码使用。

import pandas as pd  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, delete  # 导入依赖模块或业务对象，供后续代码使用。

sys.path.insert(0, str(Path(__file__).resolve().parent)) # 调用这行代码对应的处理能力，推进当前业务流程。

from _bootstrap import configure_test_env  # 导入依赖模块或业务对象，供后续代码使用。

configure_test_env() # 调用这行代码对应的处理能力，推进当前业务流程。

from app.collectors.market import MarketCollector  # noqa: E402
from app.database import engine  # noqa: E402
from app.models.tables import DailyMarket  # noqa: E402
from app.services.snapshot import build_snapshot  # noqa: E402
from app.utils.date_utils import load_trade_calendar  # noqa: E402


class MarketCollectorDateAlignmentTests(unittest.IsolatedAsyncioTestCase):  # 定义 MarketCollectorDateAlignmentTests 类，用来描述数据模型、配置或业务对象。
    async def test_get_index_returns_empty_when_requested_trade_date_is_missing(self):  # 定义 test_get_index_returns_empty_when_requested_trade_date_is_missing 函数，把这段可复用处理逻辑集中封装。
        collector = MarketCollector() # 设置 collector，保存后续处理需要使用的值。
        df = pd.DataFrame( # 设置 df，保存后续处理需要使用的值。
            [
                {
                    "date": "2026-04-01", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "close": 3948.55, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "pct_chg": 1.46, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "volume": 56461159800, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            ]
        )

        with patch.object(collector, "throttled_request", AsyncMock(return_value=df)): # 打开上下文资源，并在代码块结束后自动清理。
            close, change, amount = await collector._get_index("sh000001", "2026-04-02") # 等待异步调用完成，再继续处理返回数据。

        self.assertEqual((close, change, amount), (0.0, 0.0, 0.0))  # 执行测试断言，验证实际结果是否符合预期。


class SnapshotDateAlignmentTests(unittest.TestCase):  # 定义 SnapshotDateAlignmentTests 类，用来描述数据模型、配置或业务对象。
    def setUp(self) -> None:  # 定义 setUp 函数，把这段可复用处理逻辑集中封装。
        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            load_trade_calendar(session) # 调用这行代码对应的处理能力，推进当前业务流程。

    def tearDown(self) -> None:  # 定义 tearDown 函数，把这段可复用处理逻辑集中封装。
        test_dates = ["2099-01-01", "2099-01-02"] # 设置 test_dates，保存后续处理需要使用的值。
        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            session.exec(delete(DailyMarket).where(DailyMarket.date.in_(test_dates)))  # 执行数据库查询，读取后续接口或计算需要的数据。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

    def test_missing_market_row_does_not_backfill_previous_indices(self):  # 定义 test_missing_market_row_does_not_backfill_previous_indices 函数，把这段可复用处理逻辑集中封装。
        target_date = "2099-01-01" # 设置 target_date，保存后续处理需要使用的值。

        with Session(engine) as session, patch( # 打开上下文资源，并在代码块结束后自动清理。
            "app.services.snapshot.resolve_date", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            return_value=(target_date, target_date), # 返回计算或组装后的结果，交给调用方继续使用。
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            snapshot = build_snapshot(target_date, session) # 设置 snapshot，保存后续处理需要使用的值。

        self.assertFalse(snapshot.market_data_available)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(snapshot.actual_date, target_date)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(snapshot.market.indices, [])  # 执行测试断言，验证实际结果是否符合预期。

    def test_empty_market_row_is_not_treated_as_available_market_data(self):  # 定义 test_empty_market_row_is_not_treated_as_available_market_data 函数，把这段可复用处理逻辑集中封装。
        target_date = "2099-01-02" # 设置 target_date，保存后续处理需要使用的值。

        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            session.add(DailyMarket(date=target_date))  # 把数据对象加入数据库会话，准备后续提交保存。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

        with Session(engine) as session, patch( # 打开上下文资源，并在代码块结束后自动清理。
            "app.services.snapshot.resolve_date", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            return_value=(target_date, target_date), # 返回计算或组装后的结果，交给调用方继续使用。
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            snapshot = build_snapshot(target_date, session) # 设置 snapshot，保存后续处理需要使用的值。

        self.assertFalse(snapshot.market_data_available)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(snapshot.market.indices, [])  # 执行测试断言，验证实际结果是否符合预期。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    unittest.main() # 调用这行代码对应的处理能力，推进当前业务流程。
