"""
文件说明：test_board_aliases 自动化测试。
作用：验证对应接口、服务或工具函数的行为，防止后端改动破坏既有业务逻辑。
"""

from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
import unittest  # 导入依赖模块或业务对象，供后续代码使用。

sys.path.insert(0, str(Path(__file__).resolve().parent)) # 调用这行代码对应的处理能力，推进当前业务流程。

from _bootstrap import configure_test_env  # 导入依赖模块或业务对象，供后续代码使用。

configure_test_env() # 调用这行代码对应的处理能力，推进当前业务流程。

from app.services.board_aliases import canonicalize_board_label  # noqa: E402


class BoardAliasTests(unittest.TestCase):  # 定义 BoardAliasTests 类，用来描述数据模型、配置或业务对象。
    def test_exact_mapping_uses_internal_canonical_label(self):  # 定义 test_exact_mapping_uses_internal_canonical_label 函数，把这段可复用处理逻辑集中封装。
        mapped = canonicalize_board_label("智能电网") # 设置 mapped，保存后续处理需要使用的值。
        self.assertEqual(mapped.key, "power_grid")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(mapped.label, "电力/算电协同")  # 执行测试断言，验证实际结果是否符合预期。

    def test_keyword_mapping_merges_new_energy_family(self):  # 定义 test_keyword_mapping_merges_new_energy_family 函数，把这段可复用处理逻辑集中封装。
        mapped = canonicalize_board_label("新能源链条", "逆变器+储能+光伏出海") # 设置 mapped，保存后续处理需要使用的值。
        self.assertEqual(mapped.key, "pv_storage")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(mapped.label, "光伏储能")  # 执行测试断言，验证实际结果是否符合预期。

    def test_unknown_board_keeps_original_label(self):  # 定义 test_unknown_board_keeps_original_label 函数，把这段可复用处理逻辑集中封装。
        mapped = canonicalize_board_label("量子艺术") # 设置 mapped，保存后续处理需要使用的值。
        self.assertTrue(mapped.key.startswith("raw::"))  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(mapped.label, "量子艺术")  # 执行测试断言，验证实际结果是否符合预期。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    unittest.main() # 调用这行代码对应的处理能力，推进当前业务流程。
