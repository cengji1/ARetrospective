"""
文件说明：test_sync_pipeline 自动化测试。
作用：验证对应接口、服务或工具函数的行为，防止后端改动破坏既有业务逻辑。
"""

from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
import unittest  # 导入依赖模块或业务对象，供后续代码使用。

sys.path.insert(0, str(Path(__file__).resolve().parent)) # 调用这行代码对应的处理能力，推进当前业务流程。

from _bootstrap import configure_test_env  # 导入依赖模块或业务对象，供后续代码使用。

configure_test_env() # 调用这行代码对应的处理能力，推进当前业务流程。

from app.services.sync import (  # noqa: E402
    _build_sync_steps, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _is_sync_results_complete, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _parse_sync_results, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _resolve_target_steps, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    get_required_sync_step_names, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)


class SyncPipelineTests(unittest.TestCase):  # 定义 SyncPipelineTests 类，用来描述数据模型、配置或业务对象。
    def test_parse_sync_results_accepts_json_dict(self):  # 定义 test_parse_sync_results_accepts_json_dict 函数，把这段可复用处理逻辑集中封装。
        raw = json.dumps({"limitup": "success:52", "market": "success:1"}) # 设置 raw，保存后续处理需要使用的值。
        parsed = _parse_sync_results(raw) # 设置 parsed，保存后续处理需要使用的值。
        self.assertEqual(parsed["limitup"], "success:52")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(parsed["market"], "success:1")  # 执行测试断言，验证实际结果是否符合预期。

    def test_old_log_without_new_steps_is_incomplete(self):  # 定义 test_old_log_without_new_steps_is_incomplete 函数，把这段可复用处理逻辑集中封装。
        required = get_required_sync_step_names() # 设置 required，保存后续处理需要使用的值。
        legacy = { # 设置 legacy，保存后续处理需要使用的值。
            "calendar_backfill": "success:0", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "limitup": "success:52", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "fried": "success:17", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "market": "success:1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "news": "success:20", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "promotion": "success:4", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "yesterday": "success:1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "sector": "success:9", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "dragon": "success:8", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "sentiment": "success:1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
        self.assertFalse(_is_sync_results_complete(legacy, required))  # 执行测试断言，验证实际结果是否符合预期。

    def test_complete_result_requires_all_active_steps_success(self):  # 定义 test_complete_result_requires_all_active_steps_success 函数，把这段可复用处理逻辑集中封装。
        required = get_required_sync_step_names() # 设置 required，保存后续处理需要使用的值。
        complete = {step: "success:1" for step in required} # 设置 complete，保存后续处理需要使用的值。
        self.assertTrue(_is_sync_results_complete(complete, required))  # 执行测试断言，验证实际结果是否符合预期。

    def test_missing_only_targets_missing_steps(self):  # 定义 test_missing_only_targets_missing_steps 函数，把这段可复用处理逻辑集中封装。
        sync_steps = _build_sync_steps() # 设置 sync_steps，保存后续处理需要使用的值。
        previous = { # 设置 previous，保存后续处理需要使用的值。
            "calendar_backfill": "success:0", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "limitup": "success:52", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "fried": "success:17", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "market": "success:1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "news": "success:20", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "promotion": "success:4", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "yesterday": "success:1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "sector": "success:9", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "dragon": "success:8", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "sentiment": "success:1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
        targets = _resolve_target_steps(sync_steps, previous, missing_only=True) # 设置 targets，保存后续处理需要使用的值。
        self.assertEqual(  # 执行测试断言，验证实际结果是否符合预期。
            set(targets), # 调用这行代码对应的处理能力，推进当前业务流程。
        {"chart_snapshot", "dabanke_enrich", "dragon_sector", "jiuyan_action", "market_structure"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )

    def test_missing_only_returns_empty_when_complete(self):  # 定义 test_missing_only_returns_empty_when_complete 函数，把这段可复用处理逻辑集中封装。
        sync_steps = _build_sync_steps() # 设置 sync_steps，保存后续处理需要使用的值。
        previous = {name: "success:1" for name, _, _ in sync_steps} # 设置 previous，保存后续处理需要使用的值。
        targets = _resolve_target_steps(sync_steps, previous, missing_only=True) # 设置 targets，保存后续处理需要使用的值。
        self.assertEqual(targets, [])  # 执行测试断言，验证实际结果是否符合预期。

    def test_missing_only_can_target_optional_step_even_when_required_steps_complete(self):  # 定义 test_missing_only_can_target_optional_step_even_when_required_steps_complete 函数，把这段可复用处理逻辑集中封装。
        sync_steps = _build_sync_steps() # 设置 sync_steps，保存后续处理需要使用的值。
        previous = { # 设置 previous，保存后续处理需要使用的值。
            name: ("missing" if name == "jiuyan_action" else "success:1") # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for name, _, _ in sync_steps  # 遍历数据集合，逐项执行同一套处理逻辑。
        }
        targets = _resolve_target_steps(sync_steps, previous, missing_only=True) # 设置 targets，保存后续处理需要使用的值。
        self.assertEqual(targets, ["jiuyan_action"])  # 执行测试断言，验证实际结果是否符合预期。

    def test_jiuyan_action_is_optional_sync_step(self):  # 定义 test_jiuyan_action_is_optional_sync_step 函数，把这段可复用处理逻辑集中封装。
        sync_steps = _build_sync_steps() # 设置 sync_steps，保存后续处理需要使用的值。
        all_step_names = [name for name, _, _ in sync_steps] # 设置 all_step_names，保存后续处理需要使用的值。
        self.assertIn("jiuyan_action", all_step_names)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertNotIn("jiuyan_action", get_required_sync_step_names())  # 执行测试断言，验证实际结果是否符合预期。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    unittest.main() # 调用这行代码对应的处理能力，推进当前业务流程。
