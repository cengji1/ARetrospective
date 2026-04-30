"""
文件说明：test_date_utils 自动化测试。
作用：验证对应接口、服务或工具函数的行为，防止后端改动破坏既有业务逻辑。
"""

from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
import unittest  # 导入依赖模块或业务对象，供后续代码使用。

sys.path.insert(0, str(Path(__file__).resolve().parent)) # 调用这行代码对应的处理能力，推进当前业务流程。

from _bootstrap import configure_test_env  # 导入依赖模块或业务对象，供后续代码使用。

configure_test_env() # 调用这行代码对应的处理能力，推进当前业务流程。

import app.utils.date_utils as date_utils  # noqa: E402


class DateUtilsTests(unittest.TestCase):  # 定义 DateUtilsTests 类，用来描述数据模型、配置或业务对象。
    def setUp(self) -> None:  # 定义 setUp 函数，把这段可复用处理逻辑集中封装。
        self._old_trade_days = set(date_utils._trade_days) # 调用这行代码对应的处理能力，推进当前业务流程。
        self._old_calendar = dict(date_utils._calendar) # 调用这行代码对应的处理能力，推进当前业务流程。
        self._old_loaded = date_utils._calendar_loaded # 执行当前语句，完成该位置对应的数据处理或流程控制。

    def tearDown(self) -> None:  # 定义 tearDown 函数，把这段可复用处理逻辑集中封装。
        date_utils._trade_days = self._old_trade_days # 执行当前语句，完成该位置对应的数据处理或流程控制。
        date_utils._calendar = self._old_calendar # 执行当前语句，完成该位置对应的数据处理或流程控制。
        date_utils._calendar_loaded = self._old_loaded # 执行当前语句，完成该位置对应的数据处理或流程控制。

    def test_closed_when_calendar_unavailable(self):  # 定义 test_closed_when_calendar_unavailable 函数，把这段可复用处理逻辑集中封装。
        date_utils._trade_days = set() # 调用这行代码对应的处理能力，推进当前业务流程。
        date_utils._calendar = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
        date_utils._calendar_loaded = False # 执行当前语句，完成该位置对应的数据处理或流程控制。

        self.assertFalse(date_utils.is_trade_day("2026-02-10"))  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(  # 执行测试断言，验证实际结果是否符合预期。
            date_utils.resolve_date("2026-02-10"), # 调用这行代码对应的处理能力，推进当前业务流程。
            ("2026-02-10", "2026-02-10"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )

        status = date_utils.get_trade_calendar_status() # 设置 status，保存后续处理需要使用的值。
        self.assertFalse(status["loaded"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(status["openDays"], 0)  # 执行测试断言，验证实际结果是否符合预期。

    def test_trade_day_resolution_with_loaded_calendar(self):  # 定义 test_trade_day_resolution_with_loaded_calendar 函数，把这段可复用处理逻辑集中封装。
        date_utils._trade_days = {"2026-02-10", "2026-02-11"} # 执行当前语句，完成该位置对应的数据处理或流程控制。
        date_utils._calendar = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "2026-02-10": {"pre": None, "next": "2026-02-11"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "2026-02-11": {"pre": "2026-02-10", "next": None}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
        date_utils._calendar_loaded = True # 执行当前语句，完成该位置对应的数据处理或流程控制。

        self.assertTrue(date_utils.is_trade_day("2026-02-10"))  # 执行测试断言，验证实际结果是否符合预期。
        self.assertFalse(date_utils.is_trade_day("2026-02-12"))  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(date_utils.get_prev_trade_day("2026-02-11"), "2026-02-10")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(  # 执行测试断言，验证实际结果是否符合预期。
            date_utils.resolve_date("2026-02-12"), # 调用这行代码对应的处理能力，推进当前业务流程。
            ("2026-02-12", "2026-02-11"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )

        status = date_utils.get_trade_calendar_status() # 设置 status，保存后续处理需要使用的值。
        self.assertTrue(status["loaded"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(status["openDays"], 2)  # 执行测试断言，验证实际结果是否符合预期。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    unittest.main() # 调用这行代码对应的处理能力，推进当前业务流程。
