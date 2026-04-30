"""
文件说明：test_newsnow_service 自动化测试。
作用：验证对应接口、服务或工具函数的行为，防止后端改动破坏既有业务逻辑。
"""

from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
import unittest  # 导入依赖模块或业务对象，供后续代码使用。
from unittest.mock import patch  # 导入依赖模块或业务对象，供后续代码使用。

sys.path.insert(0, str(Path(__file__).resolve().parent)) # 调用这行代码对应的处理能力，推进当前业务流程。

from _bootstrap import configure_test_env  # 导入依赖模块或业务对象，供后续代码使用。

configure_test_env() # 调用这行代码对应的处理能力，推进当前业务流程。

from app.services import newsnow as service  # noqa: E402


class NewsNowServiceTests(unittest.TestCase):  # 定义 NewsNowServiceTests 类，用来描述数据模型、配置或业务对象。
    @patch("app.services.newsnow._load_sources_from_zip") # 给下面的函数或类添加框架约定的额外能力。
    def test_list_sources_prioritizes_configured_home_source(self, mock_load_sources):  # 定义 test_list_sources_prioritizes_configured_home_source 函数，把这段可复用处理逻辑集中封装。
        mock_load_sources.return_value = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "a-src": {"name": "Alpha", "title": "A", "column": "finance"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "b-src": {"name": "Beta", "title": "B", "column": "finance"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "c-src": {"name": "Gamma", "title": "C", "column": "finance"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }

        with patch.object(service.app_config, "NEWSNOW_HOME_SOURCE_ID", "b-src"), patch.object( # 打开上下文资源，并在代码块结束后自动清理。
            service.app_config, "NEWSNOW_SOURCE_WHITELIST", tuple() # 调用这行代码对应的处理能力，推进当前业务流程。
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            rows = service.list_sources(column="finance") # 设置 rows，保存后续处理需要使用的值。

        self.assertEqual(rows[0]["id"], "b-src")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(rows[1]["id"], "a-src")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(rows[2]["id"], "c-src")  # 执行测试断言，验证实际结果是否符合预期。

    @patch("app.services.newsnow._load_sources_from_zip") # 给下面的函数或类添加框架约定的额外能力。
    def test_list_sources_respects_whitelist_before_home_prioritization(self, mock_load_sources):  # 定义 test_list_sources_respects_whitelist_before_home_prioritization 函数，把这段可复用处理逻辑集中封装。
        mock_load_sources.return_value = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "a-src": {"name": "Alpha", "title": "A", "column": "finance"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "b-src": {"name": "Beta", "title": "B", "column": "finance"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "c-src": {"name": "Gamma", "title": "C", "column": "finance"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }

        with patch.object(service.app_config, "NEWSNOW_HOME_SOURCE_ID", "b-src"), patch.object( # 打开上下文资源，并在代码块结束后自动清理。
            service.app_config, "NEWSNOW_SOURCE_WHITELIST", ("c-src",) # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            rows = service.list_sources(column="finance") # 设置 rows，保存后续处理需要使用的值。

        self.assertEqual([item["id"] for item in rows], ["c-src"])  # 执行测试断言，验证实际结果是否符合预期。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    unittest.main() # 调用这行代码对应的处理能力，推进当前业务流程。
