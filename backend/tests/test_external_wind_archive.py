"""
文件说明：test_external_wind_archive 自动化测试。
作用：验证对应接口、服务或工具函数的行为，防止后端改动破坏既有业务逻辑。
"""

from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
import unittest  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime, timedelta  # 导入依赖模块或业务对象，供后续代码使用。
from types import SimpleNamespace  # 导入依赖模块或业务对象，供后续代码使用。
from unittest.mock import patch  # 导入依赖模块或业务对象，供后续代码使用。

sys.path.insert(0, str(Path(__file__).resolve().parent)) # 调用这行代码对应的处理能力，推进当前业务流程。

from _bootstrap import configure_test_env  # 导入依赖模块或业务对象，供后续代码使用。

configure_test_env() # 调用这行代码对应的处理能力，推进当前业务流程。

import app.services.external_wind_archive as external_wind_archive  # noqa: E402


def _row(finalized: bool, updated_at: str = "2026-03-10 06:00:00"):  # 定义 _row 函数，把这段可复用处理逻辑集中封装。
    return SimpleNamespace(finalized=finalized, updated_at=updated_at)  # 返回当前函数的处理结果或页面要渲染的结构。


def _base_payload(*, with_fx: bool) -> dict:  # 定义 _base_payload 函数，把这段可复用处理逻辑集中封装。
    payload = external_wind_archive._blank_payload("2026-03-10") # 设置 payload，保存后续处理需要使用的值。
    payload.update( # 调用这行代码对应的处理能力，推进当前业务流程。
        {
            "archive_version": external_wind_archive.ARCHIVE_VERSION, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "trade_date": "2026-03-10", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "as_of": "2026-03-10 06:00:00", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_close_report_us_trade_date": "2026-03-09", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "market_board_source": "tradingview", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_indices": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {"name": "标普500", "value": "1", "change": "+1%", "status": "up", "updated_at": "2026-03-09"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {"name": "纳斯达克", "value": "1", "change": "+1%", "status": "up", "updated_at": "2026-03-09"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {"name": "道琼斯", "value": "1", "change": "+1%", "status": "up", "updated_at": "2026-03-09"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ],
            "rates": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {"name": "中国10Y", "value": "1", "change": "+1bp", "status": "flat", "updated_at": "2026-03-09"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {"name": "美国10Y", "value": "1", "change": "+1bp", "status": "flat", "updated_at": "2026-03-09"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {"name": "中美10Y利差", "value": "1", "change": "+1bp", "status": "flat", "updated_at": "2026-03-09"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ],
            "fx": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                [{"name": "美元/人民币中间价", "value": "7.2", "change": "+0.1%", "status": "up", "updated_at": "2026-03-09"}] # 执行当前语句，完成该位置对应的数据处理或流程控制。
                if with_fx  # 判断 with_fx，决定是否进入这个处理分支。
                else []  # 处理上一个条件不成立时的备用逻辑。
            ),
            "us_sector_winners": [{"sector": "Technology", "change_pct": 1.1}], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_sector_losers": [{"sector": "Utilities", "change_pct": -0.3}], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_industry_winners": [{"industry": "Software", "sector": "Technology", "change_pct": 1.2}], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_industry_losers": [{"industry": "Insurance", "sector": "Finance", "change_pct": -0.4}], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "a_share_focus_date": "2026-03-09", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "a_share_context_ready": True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
    )
    payload["missing_sections"] = external_wind_archive._payload_missing_sections(payload) # 调用这行代码对应的处理能力，推进当前业务流程。
    payload["archive_state"] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        external_wind_archive.ARCHIVE_STATE_READY # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if not payload["missing_sections"]  # 判断 not payload["missing_sections"]，决定是否进入这个处理分支。
        else external_wind_archive.ARCHIVE_STATE_COLLECTING  # 处理上一个条件不成立时的备用逻辑。
    )
    return payload  # 返回当前函数的处理结果或页面要渲染的结构。


class ExternalWindArchiveTests(unittest.IsolatedAsyncioTestCase):  # 定义 ExternalWindArchiveTests 类，用来描述数据模型、配置或业务对象。
    def test_pick_core_stocks_prefers_theme_aligned_candidates(self):  # 定义 test_pick_core_stocks_prefers_theme_aligned_candidates 函数，把这段可复用处理逻辑集中封装。
        ranked = [ # 设置 ranked，保存后续处理需要使用的值。
            {
                "code": "AAA", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "name": "算力龙头", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "match_score": 210.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "primary_sector": "数据中心", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "tags": ["数据中心"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason_sector_labels": ["数据中心"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason_signals": ["算力"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "concepts": ["数据中心"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "dragon_sectors": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "board": 3, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "seal_money": 320_000_000.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "amount": 2_800_000_000.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "float_val": 12_000_000_000.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "turnover": 18.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "dragon_score": 70, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason": "算力服务协议", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "primary_theme_key": "software_services", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "parent_theme_key": "ai_compute", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "secondary_theme_keys": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "theme_status": "known", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "theme_alignment_score": 88, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "company_evidence_score": 92, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "timing_role": "leader", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_status": "clear_leader", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "core_eligible": True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "primary_theme_label": "软件与算力服务链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "theme_note": "算力主驱动", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
            {
                "code": "BBB", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "name": "消费混搭票", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "match_score": 260.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "primary_sector": "数据中心", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "tags": ["数据中心", "零售"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason_sector_labels": ["数据中心"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason_signals": ["算力"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "concepts": ["零售"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "dragon_sectors": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "board": 4, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "seal_money": 360_000_000.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "amount": 3_500_000_000.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "float_val": 10_000_000_000.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "turnover": 24.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "dragon_score": 80, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason": "零售促销", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "primary_theme_key": "consumer_retail", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "parent_theme_key": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "secondary_theme_keys": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "theme_status": "known", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "theme_alignment_score": 91, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "company_evidence_score": 89, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "timing_role": "leader", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_status": "clear_leader", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "core_eligible": True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "primary_theme_label": "消费与零售链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "theme_note": "零售主驱动", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
            {
                "code": "CCC", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "name": "算力弹性", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "match_score": 180.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "primary_sector": "数据中心", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "tags": ["数据中心"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason_sector_labels": ["数据中心"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason_signals": ["算力"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "concepts": ["数据中心"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "dragon_sectors": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "board": 1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "seal_money": 120_000_000.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "amount": 1_100_000_000.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "float_val": 4_000_000_000.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "turnover": 29.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "dragon_score": 45, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason": "算力扩散", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "primary_theme_key": "software_services", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "parent_theme_key": "ai_compute", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "secondary_theme_keys": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "theme_status": "known", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "theme_alignment_score": 76, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "company_evidence_score": 78, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "timing_role": "elastic", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_status": "contested_leader", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "core_eligible": True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "primary_theme_label": "软件与算力服务链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "theme_note": "算力弹性票", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
        ]

        picked = external_wind_archive._pick_core_stocks_from_ranked( # 设置 picked，保存后续处理需要使用的值。
            ranked, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ["数据中心"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {"key": "ai_compute"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )

        picked_codes = [item["code"] for item in picked] # 设置 picked_codes，保存后续处理需要使用的值。
        self.assertIn("AAA", picked_codes)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("CCC", picked_codes)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertNotIn("BBB", picked_codes)  # 执行测试断言，验证实际结果是否符合预期。

    def test_child_rule_requires_exact_child_theme_for_core_stocks(self):  # 定义 test_child_rule_requires_exact_child_theme_for_core_stocks 函数，把这段可复用处理逻辑集中封装。
        ranked = [ # 设置 ranked，保存后续处理需要使用的值。
            {
                "code": "AAA", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "name": "软件服务票", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "match_score": 220.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "primary_sector": "数据中心", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "tags": ["数据中心"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason_sector_labels": ["数据中心"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason_signals": ["算力"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "concepts": ["数据中心"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "dragon_sectors": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "board": 2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "seal_money": 180_000_000.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "amount": 1_800_000_000.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "float_val": 8_000_000_000.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "turnover": 21.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "dragon_score": 60, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason": "算力服务", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "primary_theme_key": "software_services", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "parent_theme_key": "ai_compute", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "secondary_theme_keys": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "theme_status": "known", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "theme_alignment_score": 86, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "company_evidence_score": 88, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "timing_role": "leader", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_status": "clear_leader", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "core_eligible": True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "primary_theme_label": "软件与算力服务链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "theme_note": "软件服务主驱动", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
            {
                "code": "BBB", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "name": "硬件主线票", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "match_score": 205.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "primary_sector": "电子设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "tags": ["服务器", "PCB"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason_sector_labels": ["服务器", "PCB"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason_signals": ["算力", "PCB"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "concepts": ["服务器"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "dragon_sectors": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "board": 2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "seal_money": 160_000_000.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "amount": 1_600_000_000.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "float_val": 9_000_000_000.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "turnover": 18.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "dragon_score": 55, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason": "服务器PCB", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "primary_theme_key": "semiconductor_hardware", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "parent_theme_key": "ai_compute", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "secondary_theme_keys": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "theme_status": "known", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "theme_alignment_score": 83, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "company_evidence_score": 80, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "timing_role": "core", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_status": "contested_leader", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "core_eligible": True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "primary_theme_label": "半导体与硬件链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "theme_note": "硬件主驱动", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
        ]

        picked = external_wind_archive._pick_core_stocks_from_ranked( # 设置 picked，保存后续处理需要使用的值。
            ranked, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ["服务器", "PCB"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {"key": "semiconductor_hardware"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )

        picked_codes = [item["code"] for item in picked] # 设置 picked_codes，保存后续处理需要使用的值。
        self.assertIn("BBB", picked_codes)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertNotIn("AAA", picked_codes)  # 执行测试断言，验证实际结果是否符合预期。

    def test_normalize_payload_derives_completed_state_for_legacy_snapshot(self):  # 定义 test_normalize_payload_derives_completed_state_for_legacy_snapshot 函数，把这段可复用处理逻辑集中封装。
        legacy_payload = { # 设置 legacy_payload，保存后续处理需要使用的值。
            "archive_version": "external_wind_archive_v4", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_close_report_us_trade_date": "2026-03-09", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_close_report": "legacy report", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }

        normalized = external_wind_archive._normalize_payload( # 设置 normalized，保存后续处理需要使用的值。
            "2026-03-10", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            legacy_payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            finalized=True, # 设置 finalized，保存后续处理需要使用的值。
        )

        self.assertEqual(normalized["archive_state"], external_wind_archive.ARCHIVE_STATE_COMPLETED)  # 执行测试断言，验证实际结果是否符合预期。

    async def test_get_external_wind_latest_is_read_only(self):  # 定义 test_get_external_wind_latest_is_read_only 函数，把这段可复用处理逻辑集中封装。
        now_bj = datetime(2026, 3, 10, 6, 0, tzinfo=external_wind_archive.BEIJING_TZ) # 设置 now_bj，保存后续处理需要使用的值。

        with ( # 打开上下文资源，并在代码块结束后自动清理。
            patch.object(external_wind_archive, "_now_bj", return_value=now_bj), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object(external_wind_archive, "_load_snapshot", return_value=(None, None)), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object(external_wind_archive, "_latest_closed_us_trade_date", return_value="2026-03-09"), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object(external_wind_archive, "get_next_trade_day", return_value="2026-03-10"), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object( # 调用这行代码对应的处理能力，推进当前业务流程。
                external_wind_archive, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "_collection_start_at", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                return_value=datetime(2026, 3, 10, 4, 30, tzinfo=external_wind_archive.BEIJING_TZ), # 返回计算或组装后的结果，交给调用方继续使用。
            ),
            patch.object( # 调用这行代码对应的处理能力，推进当前业务流程。
                external_wind_archive, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "_analysis_deadline_at", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                return_value=datetime(2026, 3, 10, 7, 30, tzinfo=external_wind_archive.BEIJING_TZ), # 返回计算或组装后的结果，交给调用方继续使用。
            ),
            patch.object(external_wind_archive, "_strict_prev_trade_day", return_value="2026-03-09"), # 调用这行代码对应的处理能力，推进当前业务流程。
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            payload = await external_wind_archive.get_external_wind() # 设置 payload，保存后续处理需要使用的值。

        self.assertEqual(payload["trade_date"], "2026-03-10")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["archive_state"], external_wind_archive.ARCHIVE_STATE_COLLECTING)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertFalse(payload["finalized"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["us_close_report"], "")  # 执行测试断言，验证实际结果是否符合预期。

    async def test_get_external_wind_hides_legacy_snapshot_for_current_cycle(self):  # 定义 test_get_external_wind_hides_legacy_snapshot_for_current_cycle 函数，把这段可复用处理逻辑集中封装。
        now_bj = datetime(2026, 3, 10, 23, 30, tzinfo=external_wind_archive.BEIJING_TZ) # 设置 now_bj，保存后续处理需要使用的值。
        legacy_payload = { # 设置 legacy_payload，保存后续处理需要使用的值。
            "archive_version": "external_wind_archive_v4", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_close_report_us_trade_date": "2026-03-09", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_close_report": "legacy report", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "market_board_source": "tradingview", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }

        with ( # 打开上下文资源，并在代码块结束后自动清理。
            patch.object(external_wind_archive, "_now_bj", return_value=now_bj), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object(external_wind_archive, "_load_snapshot", return_value=(_row(True), legacy_payload)), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object(external_wind_archive, "_latest_closed_us_trade_date", return_value="2026-03-09"), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object(external_wind_archive, "_strict_next_trade_day", return_value="2026-03-10"), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object( # 调用这行代码对应的处理能力，推进当前业务流程。
                external_wind_archive, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "_collection_start_at", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                return_value=datetime(2026, 3, 10, 4, 30, tzinfo=external_wind_archive.BEIJING_TZ), # 返回计算或组装后的结果，交给调用方继续使用。
            ),
            patch.object( # 调用这行代码对应的处理能力，推进当前业务流程。
                external_wind_archive, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "_analysis_deadline_at", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                return_value=datetime(2026, 3, 10, 7, 30, tzinfo=external_wind_archive.BEIJING_TZ), # 返回计算或组装后的结果，交给调用方继续使用。
            ),
            patch.object(external_wind_archive, "_strict_prev_trade_day", return_value="2026-03-09"), # 调用这行代码对应的处理能力，推进当前业务流程。
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            payload = await external_wind_archive.get_external_wind(requested_date="2026-03-10") # 设置 payload，保存后续处理需要使用的值。

        self.assertEqual(payload["trade_date"], "2026-03-10")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertFalse(payload["finalized"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["archive_state"], external_wind_archive.ARCHIVE_STATE_READY_FORCED)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["us_close_report"], "")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["market_board_source"], "")  # 执行测试断言，验证实际结果是否符合预期。

    async def test_process_cycle_finalizes_once_when_base_complete(self):  # 定义 test_process_cycle_finalizes_once_when_base_complete 函数，把这段可复用处理逻辑集中封装。
        now_bj = datetime(2026, 3, 10, 6, 0, tzinfo=external_wind_archive.BEIJING_TZ) # 设置 now_bj，保存后续处理需要使用的值。
        store: dict[str, tuple[object, dict]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
        triggers: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。

        def fake_load_snapshot(trade_date: str):  # 定义 fake_load_snapshot 函数，把这段可复用处理逻辑集中封装。
            return store.get(trade_date, (None, None))  # 返回当前函数的处理结果或页面要渲染的结构。

        def fake_save_snapshot(trade_date: str, payload: dict, finalized: bool):  # 定义 fake_save_snapshot 函数，把这段可复用处理逻辑集中封装。
            normalized = external_wind_archive._normalize_payload( # 设置 normalized，保存后续处理需要使用的值。
                trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                finalized=finalized, # 设置 finalized，保存后续处理需要使用的值。
            )
            store[trade_date] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                _row(bool(normalized.get("finalized")), normalized.get("as_of") or "2026-03-10 06:00:00"), # 调用这行代码对应的处理能力，推进当前业务流程。
                normalized, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )

        async def fake_collect_base_payload(*args, **kwargs):  # 定义 fake_collect_base_payload 函数，把这段可复用处理逻辑集中封装。
            return _base_payload(with_fx=True)  # 返回当前函数的处理结果或页面要渲染的结构。

        async def fake_run_analysis_once(trade_date: str, us_trade_date: str, payload: dict, *, analysis_trigger: str):  # 定义 fake_run_analysis_once 函数，把这段可复用处理逻辑集中封装。
            triggers.append(analysis_trigger) # 调用这行代码对应的处理能力，推进当前业务流程。
            analyzed = dict(payload) # 设置 analyzed，保存后续处理需要使用的值。
            analyzed.update( # 调用这行代码对应的处理能力，推进当前业务流程。
                {
                    "archive_state": external_wind_archive.ARCHIVE_STATE_COMPLETED, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "analysis_trigger": analysis_trigger, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "finalized": True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "us_close_report": "report", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "us_close_report_generated_at": "2026-03-10 06:01:00", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "final_sync_at": "2026-03-10 06:01:00", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            )
            fake_save_snapshot(trade_date, analyzed, True) # 调用这行代码对应的处理能力，推进当前业务流程。
            return analyzed  # 返回当前函数的处理结果或页面要渲染的结构。

        with ( # 打开上下文资源，并在代码块结束后自动清理。
            patch.object(external_wind_archive, "_load_snapshot", side_effect=fake_load_snapshot), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object(external_wind_archive, "_save_snapshot", side_effect=fake_save_snapshot), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object(external_wind_archive, "_collect_base_payload", side_effect=fake_collect_base_payload), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object(external_wind_archive, "_run_analysis_once", side_effect=fake_run_analysis_once), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object(external_wind_archive, "_latest_expected_trade_date", return_value="2026-03-10"), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object(external_wind_archive, "_latest_closed_us_trade_date", return_value="2026-03-09"), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object( # 调用这行代码对应的处理能力，推进当前业务流程。
                external_wind_archive, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "_collection_start_at", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                return_value=datetime(2026, 3, 10, 4, 30, tzinfo=external_wind_archive.BEIJING_TZ), # 返回计算或组装后的结果，交给调用方继续使用。
            ),
            patch.object( # 调用这行代码对应的处理能力，推进当前业务流程。
                external_wind_archive, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "_analysis_deadline_at", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                return_value=datetime(2026, 3, 10, 7, 30, tzinfo=external_wind_archive.BEIJING_TZ), # 返回计算或组装后的结果，交给调用方继续使用。
            ),
            patch.object(external_wind_archive, "_next_cycle_start_after", return_value=now_bj + timedelta(hours=20)), # 调用这行代码对应的处理能力，推进当前业务流程。
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            delay = await external_wind_archive._process_external_archive_cycle(now_bj) # 设置 delay，保存后续处理需要使用的值。

        self.assertGreaterEqual(delay, 60)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(triggers, [external_wind_archive.ANALYSIS_TRIGGER_COMPLETE])  # 执行测试断言，验证实际结果是否符合预期。
        _, payload = store["2026-03-10"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        self.assertTrue(payload["finalized"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["archive_state"], external_wind_archive.ARCHIVE_STATE_COMPLETED)  # 执行测试断言，验证实际结果是否符合预期。

    async def test_process_cycle_forces_single_analysis_at_deadline(self):  # 定义 test_process_cycle_forces_single_analysis_at_deadline 函数，把这段可复用处理逻辑集中封装。
        now_bj = datetime(2026, 3, 10, 8, 0, tzinfo=external_wind_archive.BEIJING_TZ) # 设置 now_bj，保存后续处理需要使用的值。
        store: dict[str, tuple[object, dict]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
        triggers: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。

        def fake_load_snapshot(trade_date: str):  # 定义 fake_load_snapshot 函数，把这段可复用处理逻辑集中封装。
            return store.get(trade_date, (None, None))  # 返回当前函数的处理结果或页面要渲染的结构。

        def fake_save_snapshot(trade_date: str, payload: dict, finalized: bool):  # 定义 fake_save_snapshot 函数，把这段可复用处理逻辑集中封装。
            normalized = external_wind_archive._normalize_payload( # 设置 normalized，保存后续处理需要使用的值。
                trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                finalized=finalized, # 设置 finalized，保存后续处理需要使用的值。
            )
            store[trade_date] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                _row(bool(normalized.get("finalized")), normalized.get("as_of") or "2026-03-10 08:00:00"), # 调用这行代码对应的处理能力，推进当前业务流程。
                normalized, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )

        async def fake_collect_base_payload(*args, **kwargs):  # 定义 fake_collect_base_payload 函数，把这段可复用处理逻辑集中封装。
            return _base_payload(with_fx=False)  # 返回当前函数的处理结果或页面要渲染的结构。

        async def fake_run_analysis_once(trade_date: str, us_trade_date: str, payload: dict, *, analysis_trigger: str):  # 定义 fake_run_analysis_once 函数，把这段可复用处理逻辑集中封装。
            triggers.append(analysis_trigger) # 调用这行代码对应的处理能力，推进当前业务流程。
            analyzed = dict(payload) # 设置 analyzed，保存后续处理需要使用的值。
            analyzed.update( # 调用这行代码对应的处理能力，推进当前业务流程。
                {
                    "archive_state": external_wind_archive.ARCHIVE_STATE_COMPLETED, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "analysis_trigger": analysis_trigger, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "finalized": True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "us_close_report": "report", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "us_close_report_generated_at": "2026-03-10 08:01:00", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "final_sync_at": "2026-03-10 08:01:00", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            )
            fake_save_snapshot(trade_date, analyzed, True) # 调用这行代码对应的处理能力，推进当前业务流程。
            return analyzed  # 返回当前函数的处理结果或页面要渲染的结构。

        with ( # 打开上下文资源，并在代码块结束后自动清理。
            patch.object(external_wind_archive, "_load_snapshot", side_effect=fake_load_snapshot), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object(external_wind_archive, "_save_snapshot", side_effect=fake_save_snapshot), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object(external_wind_archive, "_collect_base_payload", side_effect=fake_collect_base_payload), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object(external_wind_archive, "_run_analysis_once", side_effect=fake_run_analysis_once), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object(external_wind_archive, "_latest_expected_trade_date", return_value="2026-03-10"), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object(external_wind_archive, "_latest_closed_us_trade_date", return_value="2026-03-09"), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch.object( # 调用这行代码对应的处理能力，推进当前业务流程。
                external_wind_archive, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "_collection_start_at", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                return_value=datetime(2026, 3, 10, 4, 30, tzinfo=external_wind_archive.BEIJING_TZ), # 返回计算或组装后的结果，交给调用方继续使用。
            ),
            patch.object( # 调用这行代码对应的处理能力，推进当前业务流程。
                external_wind_archive, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "_analysis_deadline_at", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                return_value=datetime(2026, 3, 10, 7, 30, tzinfo=external_wind_archive.BEIJING_TZ), # 返回计算或组装后的结果，交给调用方继续使用。
            ),
            patch.object(external_wind_archive, "_next_cycle_start_after", return_value=now_bj + timedelta(hours=18)), # 调用这行代码对应的处理能力，推进当前业务流程。
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            delay = await external_wind_archive._process_external_archive_cycle(now_bj) # 设置 delay，保存后续处理需要使用的值。

        self.assertGreaterEqual(delay, 60)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(triggers, [external_wind_archive.ANALYSIS_TRIGGER_DEADLINE])  # 执行测试断言，验证实际结果是否符合预期。
        _, payload = store["2026-03-10"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        self.assertTrue(payload["finalized"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("fx", payload["missing_sections"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["archive_state"], external_wind_archive.ARCHIVE_STATE_COMPLETED)  # 执行测试断言，验证实际结果是否符合预期。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    unittest.main() # 调用这行代码对应的处理能力，推进当前业务流程。
