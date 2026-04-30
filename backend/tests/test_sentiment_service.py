"""
文件说明：test_sentiment_service 自动化测试。
作用：验证对应接口、服务或工具函数的行为，防止后端改动破坏既有业务逻辑。
"""

from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
import unittest  # 导入依赖模块或业务对象，供后续代码使用。

sys.path.insert(0, str(Path(__file__).resolve().parent)) # 调用这行代码对应的处理能力，推进当前业务流程。

from _bootstrap import configure_test_env  # 导入依赖模块或业务对象，供后续代码使用。

configure_test_env() # 调用这行代码对应的处理能力，推进当前业务流程。

from app.services.sentiment import calculate_sentiment_score, detect_cycle_phase  # noqa: E402


def _cycle_point(  # 定义 _cycle_point 函数，把这段可复用处理逻辑集中封装。
    *,
    score: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fried_rate: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max_height: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    promotion_rate: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    cont_board_count: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_down_count: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    yesterday_premium: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    limit_up_count: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    total_amount: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
): # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "score": score, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "friedRate": fried_rate, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "maxHeight": max_height, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "promotionRate": promotion_rate, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "contBoardCount": cont_board_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "limitDownCount": limit_down_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "yesterdayPremium": yesterday_premium, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "limitUpCount": limit_up_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "totalAmount": total_amount, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


class SentimentServiceTests(unittest.TestCase):  # 定义 SentimentServiceTests 类，用来描述数据模型、配置或业务对象。
    def test_score_backwards_compatible_signature(self):  # 定义 test_score_backwards_compatible_signature 函数，把这段可复用处理逻辑集中封装。
        score = calculate_sentiment_score( # 设置 score，保存后续处理需要使用的值。
            limitup_count=62, # 设置 limitup_count，保存后续处理需要使用的值。
            fried_rate=14.5, # 设置 fried_rate，保存后续处理需要使用的值。
            yesterday_premium=1.8, # 设置 yesterday_premium，保存后续处理需要使用的值。
        )
        self.assertIsInstance(score, int)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertGreaterEqual(score, 0)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertLessEqual(score, 100)  # 执行测试断言，验证实际结果是否符合预期。

    def test_short_term_quality_signals_raise_score(self):  # 定义 test_short_term_quality_signals_raise_score 函数，把这段可复用处理逻辑集中封装。
        base = calculate_sentiment_score( # 设置 base，保存后续处理需要使用的值。
            limitup_count=62, # 设置 limitup_count，保存后续处理需要使用的值。
            fried_rate=14.5, # 设置 fried_rate，保存后续处理需要使用的值。
            yesterday_premium=1.8, # 设置 yesterday_premium，保存后续处理需要使用的值。
            max_height=2, # 设置 max_height，保存后续处理需要使用的值。
            promotion_rate=25, # 设置 promotion_rate，保存后续处理需要使用的值。
            cont_board_count=3, # 设置 cont_board_count，保存后续处理需要使用的值。
            limit_down_count=8, # 设置 limit_down_count，保存后续处理需要使用的值。
        )
        upgraded = calculate_sentiment_score( # 设置 upgraded，保存后续处理需要使用的值。
            limitup_count=62, # 设置 limitup_count，保存后续处理需要使用的值。
            fried_rate=14.5, # 设置 fried_rate，保存后续处理需要使用的值。
            yesterday_premium=1.8, # 设置 yesterday_premium，保存后续处理需要使用的值。
            max_height=5, # 设置 max_height，保存后续处理需要使用的值。
            promotion_rate=62, # 设置 promotion_rate，保存后续处理需要使用的值。
            cont_board_count=11, # 设置 cont_board_count，保存后续处理需要使用的值。
            limit_down_count=1, # 设置 limit_down_count，保存后续处理需要使用的值。
        )
        self.assertGreater(upgraded, base)  # 执行测试断言，验证实际结果是否符合预期。

    def test_recent_smoothing_reduces_single_day_spike(self):  # 定义 test_recent_smoothing_reduces_single_day_spike 函数，把这段可复用处理逻辑集中封装。
        unsmoothed = calculate_sentiment_score( # 设置 unsmoothed，保存后续处理需要使用的值。
            limitup_count=120, # 设置 limitup_count，保存后续处理需要使用的值。
            fried_rate=5, # 设置 fried_rate，保存后续处理需要使用的值。
            yesterday_premium=4.5, # 设置 yesterday_premium，保存后续处理需要使用的值。
            max_height=6, # 设置 max_height，保存后续处理需要使用的值。
            promotion_rate=75, # 设置 promotion_rate，保存后续处理需要使用的值。
            cont_board_count=18, # 设置 cont_board_count，保存后续处理需要使用的值。
            limit_down_count=0, # 设置 limit_down_count，保存后续处理需要使用的值。
        )
        smoothed = calculate_sentiment_score( # 设置 smoothed，保存后续处理需要使用的值。
            limitup_count=120, # 设置 limitup_count，保存后续处理需要使用的值。
            fried_rate=5, # 设置 fried_rate，保存后续处理需要使用的值。
            yesterday_premium=4.5, # 设置 yesterday_premium，保存后续处理需要使用的值。
            max_height=6, # 设置 max_height，保存后续处理需要使用的值。
            promotion_rate=75, # 设置 promotion_rate，保存后续处理需要使用的值。
            cont_board_count=18, # 设置 cont_board_count，保存后续处理需要使用的值。
            limit_down_count=0, # 设置 limit_down_count，保存后续处理需要使用的值。
            prev_scores=[45, 42], # 设置 prev_scores，保存后续处理需要使用的值。
        )
        self.assertLess(smoothed, unsmoothed)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertGreater(smoothed, 45)  # 执行测试断言，验证实际结果是否符合预期。

    def test_cycle_detection_marks_brewing_when_relay_quality_recovers(self):  # 定义 test_cycle_detection_marks_brewing_when_relay_quality_recovers 函数，把这段可复用处理逻辑集中封装。
        history = [ # 设置 history，保存后续处理需要使用的值。
            _cycle_point( # 调用这行代码对应的处理能力，推进当前业务流程。
                score=42, # 设置 score，保存后续处理需要使用的值。
                fried_rate=24, # 设置 fried_rate，保存后续处理需要使用的值。
                max_height=2, # 设置 max_height，保存后续处理需要使用的值。
                promotion_rate=22, # 设置 promotion_rate，保存后续处理需要使用的值。
                cont_board_count=2, # 设置 cont_board_count，保存后续处理需要使用的值。
                limit_down_count=7, # 设置 limit_down_count，保存后续处理需要使用的值。
                yesterday_premium=-1.5, # 设置 yesterday_premium，保存后续处理需要使用的值。
                limit_up_count=24, # 设置 limit_up_count，保存后续处理需要使用的值。
                total_amount=11800, # 设置 total_amount，保存后续处理需要使用的值。
            ),
            _cycle_point( # 调用这行代码对应的处理能力，推进当前业务流程。
                score=51, # 设置 score，保存后续处理需要使用的值。
                fried_rate=20, # 设置 fried_rate，保存后续处理需要使用的值。
                max_height=3, # 设置 max_height，保存后续处理需要使用的值。
                promotion_rate=36, # 设置 promotion_rate，保存后续处理需要使用的值。
                cont_board_count=4, # 设置 cont_board_count，保存后续处理需要使用的值。
                limit_down_count=4, # 设置 limit_down_count，保存后续处理需要使用的值。
                yesterday_premium=0.2, # 设置 yesterday_premium，保存后续处理需要使用的值。
                limit_up_count=34, # 设置 limit_up_count，保存后续处理需要使用的值。
                total_amount=12300, # 设置 total_amount，保存后续处理需要使用的值。
            ),
            _cycle_point( # 调用这行代码对应的处理能力，推进当前业务流程。
                score=63, # 设置 score，保存后续处理需要使用的值。
                fried_rate=15, # 设置 fried_rate，保存后续处理需要使用的值。
                max_height=4, # 设置 max_height，保存后续处理需要使用的值。
                promotion_rate=49, # 设置 promotion_rate，保存后续处理需要使用的值。
                cont_board_count=7, # 设置 cont_board_count，保存后续处理需要使用的值。
                limit_down_count=2, # 设置 limit_down_count，保存后续处理需要使用的值。
                yesterday_premium=1.6, # 设置 yesterday_premium，保存后续处理需要使用的值。
                limit_up_count=46, # 设置 limit_up_count，保存后续处理需要使用的值。
                total_amount=13100, # 设置 total_amount，保存后续处理需要使用的值。
            ),
        ]
        phase, confidence = detect_cycle_phase(history) # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertEqual(phase, "brewing")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertGreaterEqual(confidence, 60)  # 执行测试断言，验证实际结果是否符合预期。

    def test_cycle_detection_marks_consensus_when_heat_is_high_and_stable(self):  # 定义 test_cycle_detection_marks_consensus_when_heat_is_high_and_stable 函数，把这段可复用处理逻辑集中封装。
        history = [ # 设置 history，保存后续处理需要使用的值。
            _cycle_point( # 调用这行代码对应的处理能力，推进当前业务流程。
                score=68, # 设置 score，保存后续处理需要使用的值。
                fried_rate=18, # 设置 fried_rate，保存后续处理需要使用的值。
                max_height=4, # 设置 max_height，保存后续处理需要使用的值。
                promotion_rate=47, # 设置 promotion_rate，保存后续处理需要使用的值。
                cont_board_count=6, # 设置 cont_board_count，保存后续处理需要使用的值。
                limit_down_count=3, # 设置 limit_down_count，保存后续处理需要使用的值。
                yesterday_premium=0.8, # 设置 yesterday_premium，保存后续处理需要使用的值。
                limit_up_count=38, # 设置 limit_up_count，保存后续处理需要使用的值。
                total_amount=13200, # 设置 total_amount，保存后续处理需要使用的值。
            ),
            _cycle_point( # 调用这行代码对应的处理能力，推进当前业务流程。
                score=73, # 设置 score，保存后续处理需要使用的值。
                fried_rate=16, # 设置 fried_rate，保存后续处理需要使用的值。
                max_height=4, # 设置 max_height，保存后续处理需要使用的值。
                promotion_rate=53, # 设置 promotion_rate，保存后续处理需要使用的值。
                cont_board_count=8, # 设置 cont_board_count，保存后续处理需要使用的值。
                limit_down_count=2, # 设置 limit_down_count，保存后续处理需要使用的值。
                yesterday_premium=1.3, # 设置 yesterday_premium，保存后续处理需要使用的值。
                limit_up_count=45, # 设置 limit_up_count，保存后续处理需要使用的值。
                total_amount=13450, # 设置 total_amount，保存后续处理需要使用的值。
            ),
            _cycle_point( # 调用这行代码对应的处理能力，推进当前业务流程。
                score=77, # 设置 score，保存后续处理需要使用的值。
                fried_rate=14, # 设置 fried_rate，保存后续处理需要使用的值。
                max_height=5, # 设置 max_height，保存后续处理需要使用的值。
                promotion_rate=58, # 设置 promotion_rate，保存后续处理需要使用的值。
                cont_board_count=10, # 设置 cont_board_count，保存后续处理需要使用的值。
                limit_down_count=1, # 设置 limit_down_count，保存后续处理需要使用的值。
                yesterday_premium=2.0, # 设置 yesterday_premium，保存后续处理需要使用的值。
                limit_up_count=50, # 设置 limit_up_count，保存后续处理需要使用的值。
                total_amount=13600, # 设置 total_amount，保存后续处理需要使用的值。
            ),
        ]
        phase, confidence = detect_cycle_phase(history) # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertEqual(phase, "consensus")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertGreaterEqual(confidence, 70)  # 执行测试断言，验证实际结果是否符合预期。

    def test_cycle_detection_marks_ebb_when_risk_spreads_from_high_position(self):  # 定义 test_cycle_detection_marks_ebb_when_risk_spreads_from_high_position 函数，把这段可复用处理逻辑集中封装。
        history = [ # 设置 history，保存后续处理需要使用的值。
            _cycle_point( # 调用这行代码对应的处理能力，推进当前业务流程。
                score=82, # 设置 score，保存后续处理需要使用的值。
                fried_rate=12, # 设置 fried_rate，保存后续处理需要使用的值。
                max_height=6, # 设置 max_height，保存后续处理需要使用的值。
                promotion_rate=68, # 设置 promotion_rate，保存后续处理需要使用的值。
                cont_board_count=12, # 设置 cont_board_count，保存后续处理需要使用的值。
                limit_down_count=1, # 设置 limit_down_count，保存后续处理需要使用的值。
                yesterday_premium=2.8, # 设置 yesterday_premium，保存后续处理需要使用的值。
                limit_up_count=66, # 设置 limit_up_count，保存后续处理需要使用的值。
                total_amount=14500, # 设置 total_amount，保存后续处理需要使用的值。
            ),
            _cycle_point( # 调用这行代码对应的处理能力，推进当前业务流程。
                score=71, # 设置 score，保存后续处理需要使用的值。
                fried_rate=21, # 设置 fried_rate，保存后续处理需要使用的值。
                max_height=5, # 设置 max_height，保存后续处理需要使用的值。
                promotion_rate=51, # 设置 promotion_rate，保存后续处理需要使用的值。
                cont_board_count=8, # 设置 cont_board_count，保存后续处理需要使用的值。
                limit_down_count=4, # 设置 limit_down_count，保存后续处理需要使用的值。
                yesterday_premium=0.3, # 设置 yesterday_premium，保存后续处理需要使用的值。
                limit_up_count=42, # 设置 limit_up_count，保存后续处理需要使用的值。
                total_amount=13900, # 设置 total_amount，保存后续处理需要使用的值。
            ),
            _cycle_point( # 调用这行代码对应的处理能力，推进当前业务流程。
                score=58, # 设置 score，保存后续处理需要使用的值。
                fried_rate=31, # 设置 fried_rate，保存后续处理需要使用的值。
                max_height=3, # 设置 max_height，保存后续处理需要使用的值。
                promotion_rate=30, # 设置 promotion_rate，保存后续处理需要使用的值。
                cont_board_count=3, # 设置 cont_board_count，保存后续处理需要使用的值。
                limit_down_count=9, # 设置 limit_down_count，保存后续处理需要使用的值。
                yesterday_premium=-2.1, # 设置 yesterday_premium，保存后续处理需要使用的值。
                limit_up_count=21, # 设置 limit_up_count，保存后续处理需要使用的值。
                total_amount=13000, # 设置 total_amount，保存后续处理需要使用的值。
            ),
        ]
        phase, confidence = detect_cycle_phase(history) # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertEqual(phase, "ebb")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertGreaterEqual(confidence, 75)  # 执行测试断言，验证实际结果是否符合预期。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    unittest.main() # 调用这行代码对应的处理能力，推进当前业务流程。
