"""
文件说明：test_news_date_filter 自动化测试。
作用：验证对应接口、服务或工具函数的行为，防止后端改动破坏既有业务逻辑。
"""

from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
import unittest  # 导入依赖模块或业务对象，供后续代码使用。
from unittest.mock import AsyncMock, patch  # 导入依赖模块或业务对象，供后续代码使用。

import pandas as pd  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, delete, select  # 导入依赖模块或业务对象，供后续代码使用。

sys.path.insert(0, str(Path(__file__).resolve().parent)) # 调用这行代码对应的处理能力，推进当前业务流程。

from _bootstrap import configure_test_env  # 导入依赖模块或业务对象，供后续代码使用。

configure_test_env() # 调用这行代码对应的处理能力，推进当前业务流程。

from app.collectors.news import NewsCollector  # noqa: E402
from app.database import engine  # noqa: E402
from app.models.tables import MarketNews  # noqa: E402


class NewsCollectorDateFilterTests(unittest.IsolatedAsyncioTestCase):  # 定义 NewsCollectorDateFilterTests 类，用来描述数据模型、配置或业务对象。
    async def asyncSetUp(self) -> None:  # 定义 asyncSetUp 函数，把这段可复用处理逻辑集中封装。
        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            session.exec(delete(MarketNews).where(MarketNews.date == "2099-01-01"))  # 执行数据库查询，读取后续接口或计算需要的数据。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

    async def asyncTearDown(self) -> None:  # 定义 asyncTearDown 函数，把这段可复用处理逻辑集中封装。
        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            session.exec(delete(MarketNews).where(MarketNews.date == "2099-01-01"))  # 执行数据库查询，读取后续接口或计算需要的数据。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

    async def test_collect_skips_rows_with_unparseable_time_instead_of_misdating(self):  # 定义 test_collect_skips_rows_with_unparseable_time_instead_of_misdating 函数，把这段可复用处理逻辑集中封装。
        collector = NewsCollector() # 设置 collector，保存后续处理需要使用的值。
        df = pd.DataFrame( # 设置 df，保存后续处理需要使用的值。
            [
                {"发布时间": "2099-01-01 09:31:00", "标题": "有效快讯"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {"发布时间": "2098-12-31 23:59:00", "标题": "前一天快讯"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {"发布时间": "not-a-date", "标题": "坏时间快讯"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ]
        )

        with patch.object(collector, "throttled_request", AsyncMock(return_value=df)): # 打开上下文资源，并在代码块结束后自动清理。
            count = await collector.collect("2099-01-01") # 设置 count，保存后续处理需要使用的值。

        self.assertEqual(count, 1)  # 执行测试断言，验证实际结果是否符合预期。
        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
                select(MarketNews).where(MarketNews.date == "2099-01-01")  # 执行数据库查询，读取后续接口或计算需要的数据。
            ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertEqual(len(rows), 1)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(rows[0].title, "有效快讯")  # 执行测试断言，验证实际结果是否符合预期。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    unittest.main() # 调用这行代码对应的处理能力，推进当前业务流程。
