"""
文件说明：test_eastmoney_lhb 自动化测试。
作用：验证对应接口、服务或工具函数的行为，防止后端改动破坏既有业务逻辑。
"""

from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
import unittest  # 导入依赖模块或业务对象，供后续代码使用。
from unittest.mock import patch  # 导入依赖模块或业务对象，供后续代码使用。

sys.path.insert(0, str(Path(__file__).resolve().parent)) # 调用这行代码对应的处理能力，推进当前业务流程。

from _bootstrap import configure_test_env  # 导入依赖模块或业务对象，供后续代码使用。

configure_test_env() # 调用这行代码对应的处理能力，推进当前业务流程。

from app.services.eastmoney_lhb import fetch_lhb_detail_overview  # noqa: E402


class _BrokenStderr:  # 定义 _BrokenStderr 类，用来描述数据模型、配置或业务对象。
    def write(self, _: str) -> int:  # 定义 write 函数，把这段可复用处理逻辑集中封装。
        raise OSError(22, "Invalid argument")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    def flush(self) -> None:  # 定义 flush 函数，把这段可复用处理逻辑集中封装。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    def isatty(self) -> bool:  # 定义 isatty 函数，把这段可复用处理逻辑集中封装。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。


class _FakeResponse:  # 定义 _FakeResponse 类，用来描述数据模型、配置或业务对象。
    def __init__(self, payload):  # 定义 __init__ 函数，把这段可复用处理逻辑集中封装。
        self._payload = payload # 执行当前语句，完成该位置对应的数据处理或流程控制。

    def raise_for_status(self) -> None:  # 定义 raise_for_status 函数，把这段可复用处理逻辑集中封装。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。

    def json(self):  # 定义 json 函数，把这段可复用处理逻辑集中封装。
        return self._payload  # 返回当前函数的处理结果或页面要渲染的结构。


class _FakeSession:  # 定义 _FakeSession 类，用来描述数据模型、配置或业务对象。
    def __init__(self, responses):  # 定义 __init__ 函数，把这段可复用处理逻辑集中封装。
        self._responses = list(responses) # 调用这行代码对应的处理能力，推进当前业务流程。
        self.calls = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    def __enter__(self):  # 定义 __enter__ 函数，把这段可复用处理逻辑集中封装。
        return self  # 返回当前函数的处理结果或页面要渲染的结构。

    def __exit__(self, exc_type, exc, tb):  # 定义 __exit__ 函数，把这段可复用处理逻辑集中封装。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    def get(self, url, params=None, timeout=None):  # 定义 get 函数，把这段可复用处理逻辑集中封装。
        self.calls.append({"url": url, "params": dict(params or {}), "timeout": timeout}) # 调用这行代码对应的处理能力，推进当前业务流程。
        return _FakeResponse(self._responses.pop(0))  # 返回当前函数的处理结果或页面要渲染的结构。


class EastmoneyLhbTests(unittest.TestCase):  # 定义 EastmoneyLhbTests 类，用来描述数据模型、配置或业务对象。
    def test_fetch_overview_handles_pagination_without_touching_stderr(self):  # 定义 test_fetch_overview_handles_pagination_without_touching_stderr 函数，把这段可复用处理逻辑集中封装。
        responses = [ # 设置 responses，保存后续处理需要使用的值。
            {
                "result": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "pages": 2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "data": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        {
                            "SECURITY_CODE": "000001", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "SECURITY_NAME_ABBR": "平安银行", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "TRADE_DATE": "2026-04-02", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "EXPLAIN": "说明1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "CLOSE_PRICE": "12.34", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "CHANGE_RATE": "5.67", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "BILLBOARD_NET_AMT": "1000", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "BILLBOARD_BUY_AMT": "2000", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "BILLBOARD_SELL_AMT": "1000", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "BILLBOARD_DEAL_AMT": "3000", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "ACCUM_AMOUNT": "50000", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "DEAL_NET_RATIO": "2.5", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "DEAL_AMOUNT_RATIO": "6.0", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "TURNOVERRATE": "7.8", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "FREE_MARKET_CAP": "90000", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "EXPLANATION": "日涨幅偏离值达到7%的前5只证券", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "D1_CLOSE_ADJCHRATE": "1.1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "D2_CLOSE_ADJCHRATE": "2.2", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "D5_CLOSE_ADJCHRATE": "3.3", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "D10_CLOSE_ADJCHRATE": "4.4", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        }
                    ],
                }
            },
            {
                "result": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "pages": 2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "data": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        {
                            "SECURITY_CODE": "000002", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "SECURITY_NAME_ABBR": "万科A", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "TRADE_DATE": "2026-04-02", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "EXPLAIN": "说明2", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "CLOSE_PRICE": "23.45", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "CHANGE_RATE": "-1.23", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "BILLBOARD_NET_AMT": "-500", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "BILLBOARD_BUY_AMT": "800", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "BILLBOARD_SELL_AMT": "1300", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "BILLBOARD_DEAL_AMT": "2100", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "ACCUM_AMOUNT": "61000", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "DEAL_NET_RATIO": "-0.8", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "DEAL_AMOUNT_RATIO": "3.5", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "TURNOVERRATE": "4.2", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "FREE_MARKET_CAP": "120000", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "EXPLANATION": "日跌幅偏离值达到7%的前5只证券", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "D1_CLOSE_ADJCHRATE": "-0.1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "D2_CLOSE_ADJCHRATE": "0.2", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "D5_CLOSE_ADJCHRATE": "0.3", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "D10_CLOSE_ADJCHRATE": "0.4", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        }
                    ],
                }
            },
        ]
        fake_session = _FakeSession(responses) # 设置 fake_session，保存后续处理需要使用的值。
        broken_stderr = _BrokenStderr() # 设置 broken_stderr，保存后续处理需要使用的值。
        original_stderr = sys.stderr # 设置 original_stderr，保存后续处理需要使用的值。
        sys.stderr = broken_stderr # 执行当前语句，完成该位置对应的数据处理或流程控制。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            with patch("app.services.eastmoney_lhb.requests.Session", return_value=fake_session): # 打开上下文资源，并在代码块结束后自动清理。
                frame = fetch_lhb_detail_overview("20260402", "20260402") # 设置 frame，保存后续处理需要使用的值。
        finally:  # 无论成功还是失败都执行这里的收尾逻辑。
            sys.stderr = original_stderr # 执行当前语句，完成该位置对应的数据处理或流程控制。

        self.assertEqual(len(fake_session.calls), 2)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(frame["代码"].tolist(), ["000001", "000002"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(frame["名称"].tolist(), ["平安银行", "万科A"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(frame["序号"].tolist(), [1, 2])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertAlmostEqual(float(frame.iloc[0]["龙虎榜成交额"]), 3000.0)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertAlmostEqual(float(frame.iloc[1]["涨跌幅"]), -1.23)  # 执行测试断言，验证实际结果是否符合预期。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    unittest.main() # 调用这行代码对应的处理能力，推进当前业务流程。
