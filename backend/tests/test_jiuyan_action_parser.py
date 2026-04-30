"""
文件说明：test_jiuyan_action_parser 自动化测试。
作用：验证对应接口、服务或工具函数的行为，防止后端改动破坏既有业务逻辑。
"""

import tempfile  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
import unittest  # 导入依赖模块或业务对象，供后续代码使用。

sys.path.insert(0, str(Path(__file__).resolve().parent)) # 调用这行代码对应的处理能力，推进当前业务流程。

from _bootstrap import configure_test_env  # 导入依赖模块或业务对象，供后续代码使用。

configure_test_env() # 调用这行代码对应的处理能力，推进当前业务流程。

from app.collectors.jiuyan_action import (  # noqa: E402
    _extract_article_id, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _normalize_board_payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _normalize_board_reason, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _parse_cookie_header, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _resolve_storage_state_path, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)


class JiuyanActionParserTests(unittest.TestCase):  # 定义 JiuyanActionParserTests 类，用来描述数据模型、配置或业务对象。
    def test_normalize_board_reason_trims_title_prefix(self):  # 定义 test_normalize_board_reason_trims_title_prefix 函数，把这段可复用处理逻辑集中封装。
        self.assertEqual(  # 执行测试断言，验证实际结果是否符合预期。
            _normalize_board_reason("题材：全球尿素运输依赖霍尔木兹海峡"), # 调用这行代码对应的处理能力，推进当前业务流程。
            "全球尿素运输依赖霍尔木兹海峡", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        self.assertEqual(_normalize_board_reason("题材："), "")  # 执行测试断言，验证实际结果是否符合预期。

    def test_normalize_board_payload_builds_snapshot_boards_and_stocks(self):  # 定义 test_normalize_board_payload_builds_snapshot_boards_and_stocks 函数，把这段可复用处理逻辑集中封装。
        snapshot, boards, stocks = _normalize_board_payload( # 调用这行代码对应的处理能力，推进当前业务流程。
            date="2026-03-13", # 设置 date，保存后续处理需要使用的值。
            source_url="https://www.jiuyangongshe.com/action/2026-03-13", # 设置 source_url，保存后续处理需要使用的值。
            fetched_at="2026-03-14 12:00:00", # 设置 fetched_at，保存后续处理需要使用的值。
            raw_boards=[ # 设置 raw_boards，保存后续处理需要使用的值。
                {"name": "", "count": "", "topic_reason": "", "rows": []}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {
                    "name": "化工", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "count": "16", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "topic_reason": "题材：全球尿素运输依赖霍尔木兹海峡", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "rows": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        {
                            "code": "sh600722", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "name": "金牛化工", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "latest_price": "16.94", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "board_hint": "20天10板", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "pct_change": "10.00%", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "limit_time": "14:48:48", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "analysis_title": "甲醇+氯碱工业原料+资产注入预期+河北国资", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "analysis": "甲醇+氯碱工业原料+资产注入预期+河北国资\n1、示例解析", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "article_url": "https://www.jiuyangongshe.com/a/11437sr5zae?from=action", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        }
                    ],
                },
            ],
        )

        self.assertEqual(snapshot["board_count"], 1)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(snapshot["stock_count"], 1)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(len(boards), 1)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(boards[0]["name"], "化工")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(boards[0]["topic_reason"], "全球尿素运输依赖霍尔木兹海峡")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(len(stocks), 1)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(stocks[0]["board_name"], "化工")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(stocks[0]["analysis_title"], "甲醇+氯碱工业原料+资产注入预期+河北国资")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(stocks[0]["article_id"], "11437sr5zae")  # 执行测试断言，验证实际结果是否符合预期。

    def test_extract_article_id_handles_empty_values(self):  # 定义 test_extract_article_id_handles_empty_values 函数，把这段可复用处理逻辑集中封装。
        self.assertEqual(_extract_article_id(""), "")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(  # 执行测试断言，验证实际结果是否符合预期。
            _extract_article_id("https://www.jiuyangongshe.com/a/3xxy4lt7f94?from=action"), # 调用这行代码对应的处理能力，推进当前业务流程。
            "3xxy4lt7f94", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )

    def test_parse_cookie_header_builds_cookie_records(self):  # 定义 test_parse_cookie_header_builds_cookie_records 函数，把这段可复用处理逻辑集中封装。
        cookies = _parse_cookie_header("sessionid=abc123; remember_me=1") # 设置 cookies，保存后续处理需要使用的值。

        self.assertEqual(len(cookies), 4)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(cookies[0]["name"], "sessionid")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(cookies[0]["value"], "abc123")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(cookies[0]["url"], "https://www.jiuyangongshe.com")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(cookies[1]["url"], "https://app.jiuyangongshe.com")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(cookies[2]["name"], "remember_me")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(cookies[2]["value"], "1")  # 执行测试断言，验证实际结果是否符合预期。

    def test_resolve_storage_state_path_uses_default_capture_file(self):  # 定义 test_resolve_storage_state_path_uses_default_capture_file 函数，把这段可复用处理逻辑集中封装。
        from app import config as app_config  # 导入依赖模块或业务对象，供后续代码使用。

        old_base_dir = app_config.BASE_DIR # 设置 old_base_dir，保存后续处理需要使用的值。
        old_path = app_config.JIUYAN_ACTION_STORAGE_STATE_PATH # 设置 old_path，保存后续处理需要使用的值。
        with tempfile.TemporaryDirectory() as tmp_dir: # 打开上下文资源，并在代码块结束后自动清理。
            base_dir = Path(tmp_dir) # 设置 base_dir，保存后续处理需要使用的值。
            default_state = base_dir / "data" / "jiuyan_storage_state.json" # 设置 default_state，保存后续处理需要使用的值。
            default_state.parent.mkdir(parents=True, exist_ok=True) # 调用这行代码对应的处理能力，推进当前业务流程。
            default_state.write_text("{}", encoding="utf-8") # 调用这行代码对应的处理能力，推进当前业务流程。

            app_config.BASE_DIR = base_dir # 执行当前语句，完成该位置对应的数据处理或流程控制。
            app_config.JIUYAN_ACTION_STORAGE_STATE_PATH = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                self.assertEqual(_resolve_storage_state_path(), str(default_state.resolve()))  # 执行测试断言，验证实际结果是否符合预期。
            finally:  # 无论成功还是失败都执行这里的收尾逻辑。
                app_config.BASE_DIR = old_base_dir # 执行当前语句，完成该位置对应的数据处理或流程控制。
                app_config.JIUYAN_ACTION_STORAGE_STATE_PATH = old_path # 执行当前语句，完成该位置对应的数据处理或流程控制。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    unittest.main() # 调用这行代码对应的处理能力，推进当前业务流程。
