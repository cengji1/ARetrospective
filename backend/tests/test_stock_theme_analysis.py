"""
文件说明：test_stock_theme_analysis 自动化测试。
作用：验证对应接口、服务或工具函数的行为，防止后端改动破坏既有业务逻辑。
"""

from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入正则模块，用来检测连续问号这类乱码占位。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
import unittest  # 导入依赖模块或业务对象，供后续代码使用。

sys.path.insert(0, str(Path(__file__).resolve().parent)) # 调用这行代码对应的处理能力，推进当前业务流程。

from _bootstrap import configure_test_env  # 导入依赖模块或业务对象，供后续代码使用。

configure_test_env() # 调用这行代码对应的处理能力，推进当前业务流程。

import app.services.external_wind_archive as external_wind_archive  # noqa: E402
import app.services.stock_theme_analysis as stock_theme_analysis  # noqa: E402
import app.services.sync as sync  # noqa: E402
from app.main import app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


async def _noop(*args, **kwargs):  # 定义 _noop 函数，把这段可复用处理逻辑集中封装。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


sync.startup_backfill = _noop # 执行当前语句，完成该位置对应的数据处理或流程控制。
sync.daily_sync_loop = _noop # 执行当前语句，完成该位置对应的数据处理或流程控制。
sync.intraday_sync_loop = _noop # 执行当前语句，完成该位置对应的数据处理或流程控制。
external_wind_archive.external_wind_sync_loop = _noop # 执行当前语句，完成该位置对应的数据处理或流程控制。


class StockThemeAnalysisTests(unittest.TestCase):  # 定义 StockThemeAnalysisTests 类，用来描述数据模型、配置或业务对象。
    def test_build_single_analysis_prefers_reason_evidence(self):  # 定义 test_build_single_analysis_prefers_reason_evidence 函数，把这段可复用处理逻辑集中封装。
        payload = { # 设置 payload，保存后续处理需要使用的值。
            "code": "002575", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "name": "群兴玩具", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "reason": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "算力租赁+腾讯合作+酒类销售" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "1、公司孙公司图灵引擎科技与腾讯签订了《算力服务协议》，" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "向腾讯提供集群算力服务，包括人工智能及机器学习类产品及相关技术服务；" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "2、公司主营仍包含酒类销售。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "concepts": ["商贸零售", "贸易", "文娱用品"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "dragon_sectors": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "primary_sector": "商贸零售", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "board": 2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "amount": 1_200_000_000.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "float_val": 7_500_000_000.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "turnover": 21.3, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "seal_money": 210_000_000.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "first_time": "11:27", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "seal_time": "11:27", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "open_count": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "break_time": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }

        analysis = stock_theme_analysis._build_single_analysis( # 设置 analysis，保存后续处理需要使用的值。
            trade_date="2026-03-10", # 设置 trade_date，保存后续处理需要使用的值。
            stock_payload=payload, # 设置 stock_payload，保存后续处理需要使用的值。
        )

        self.assertEqual(analysis["primary_theme_key"], "software_services")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertTrue(any(item["key"] == "consumer_retail" for item in analysis["background_themes"]))  # 执行测试断言，验证实际结果是否符合预期。
        self.assertTrue(any("算力服务协议" in item["raw_text"] for item in analysis["driver_evidence_cards"]))  # 执行测试断言，验证实际结果是否符合预期。

    def test_theme_analysis_route_returns_real_snapshot(self):  # 定义 test_theme_analysis_route_returns_real_snapshot 函数，把这段可复用处理逻辑集中封装。
        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            response = client.get("/api/theme-analysis/stock", params={"date": "2026-03-10", "code": "002575"}) # 设置 response，保存后续处理需要使用的值。

        self.assertEqual(response.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
        payload = response.json()["data"] # 设置 payload，保存后续处理需要使用的值。
        self.assertEqual(payload["mode"], "close")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["primaryThemeKey"], "software_services")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["catalystAlignmentScore"], 0)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertFalse(payload["linkedExternalCatalysts"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertGreaterEqual(payload["themeAlignmentScore"], 60)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertTrue(payload["driverEvidence"])  # 执行测试断言，验证实际结果是否符合预期。

    def test_direct_service_call_returns_real_snapshot(self):  # 定义 test_direct_service_call_returns_real_snapshot 函数，把这段可复用处理逻辑集中封装。
        payload = stock_theme_analysis.get_stock_theme_analysis(date="2026-03-10", code="002575") # 设置 payload，保存后续处理需要使用的值。
        self.assertEqual(payload.mode, "close")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload.primary_theme_key, "software_services")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertGreaterEqual(payload.company_evidence_score, 80)  # 执行测试断言，验证实际结果是否符合预期。

    def test_emerging_theme_keeps_evidence_score(self):  # 定义 test_emerging_theme_keeps_evidence_score 函数，把这段可复用处理逻辑集中封装。
        payload = stock_theme_analysis.get_stock_theme_analysis(date="2026-03-10", code="600602") # 设置 payload，保存后续处理需要使用的值。
        self.assertEqual(payload.theme_status, "emerging")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertGreater(payload.company_evidence_score, 0)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertGreater(payload.theme_alignment_score, 0)  # 执行测试断言，验证实际结果是否符合预期。

    def test_board_route_groups_close_only_themes(self):  # 定义 test_board_route_groups_close_only_themes 函数，把这段可复用处理逻辑集中封装。
        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            response = client.get("/api/theme-analysis/board", params={"date": "2026-03-10"}) # 设置 response，保存后续处理需要使用的值。

        self.assertEqual(response.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
        payload = response.json()["data"] # 设置 payload，保存后续处理需要使用的值。
        self.assertEqual(payload["mode"], "close")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("summary", payload)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("themes", payload)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("battles", payload)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("eventAxis", payload)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertTrue(payload["themes"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertTrue(payload["battles"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("dayTopology", payload["summary"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("battleCount", payload["summary"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("eventGroupCount", payload["summary"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("rankingShape", payload["summary"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("topBattleLabel", payload["summary"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("topBattleSentence", payload["summary"])  # 执行测试断言，验证实际结果是否符合预期。
        first_battle = payload["battles"][0] # 设置 first_battle，保存后续处理需要使用的值。
        self.assertIn("battleLabel", first_battle)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("primaryLens", first_battle)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("secondaryLenses", first_battle)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("leadSummary", first_battle)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("diffusionSummary", first_battle)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("parallelSummary", first_battle)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("leadLeg", first_battle)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("summarySentence", first_battle)  # 执行测试断言，验证实际结果是否符合预期。
        first_theme = payload["themes"][0] # 设置 first_theme，保存后续处理需要使用的值。
        self.assertIn("stocks", first_theme)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("catalystSummary", first_theme)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("catalystType", first_theme)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("groupKind", first_theme)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("dominantParentLabels", first_theme)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("memberCounts", first_theme)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertTrue(first_theme["stocks"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("displayThemeKey", first_theme["stocks"][0])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("displayThemeLabel", first_theme["stocks"][0])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("memberTier", first_theme["stocks"][0])  # 执行测试断言，验证实际结果是否符合预期。

    def test_board_route_exposes_market_style_display_themes(self):  # 定义 test_board_route_exposes_market_style_display_themes 函数，把这段可复用处理逻辑集中封装。
        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            response = client.get("/api/theme-analysis/board", params={"date": "2026-03-10"}) # 设置 response，保存后续处理需要使用的值。

        self.assertEqual(response.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
        payload = response.json()["data"] # 设置 payload，保存后续处理需要使用的值。
        themes = {item["themeLabel"]: item for item in payload["themes"]} # 设置 themes，保存后续处理需要使用的值。
        self.assertIn("OpenClaw", themes)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("算力/数据中心", themes)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("光通信/CPO", themes)  # 执行测试断言，验证实际结果是否符合预期。
        ai_family_codes = {item["code"] for item in themes["OpenClaw"]["stocks"]} # 设置 ai_family_codes，保存后续处理需要使用的值。
        ai_family_codes.update(item["code"] for item in themes["算力/数据中心"]["stocks"]) # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertIn("002575", ai_family_codes)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIsNone(re.search(r"\?{4,}", themes))  # 确认题材标签里没有连续问号形式的乱码占位。

    def test_board_route_keeps_chemical_theme_for_0311(self):  # 定义 test_board_route_keeps_chemical_theme_for_0311 函数，把这段可复用处理逻辑集中封装。
        payload = stock_theme_analysis.get_stock_theme_board(date="2026-03-11").model_dump(by_alias=True) # 设置 payload，保存后续处理需要使用的值。
        theme_labels = {item["themeLabel"] for item in payload["themes"]} # 设置 theme_labels，保存后续处理需要使用的值。
        self.assertIn("化工", theme_labels)  # 执行测试断言，验证实际结果是否符合预期。

    def test_board_route_promotes_oil_gas_family(self):  # 定义 test_board_route_promotes_oil_gas_family 函数，把这段可复用处理逻辑集中封装。
        payload = stock_theme_analysis.get_stock_theme_board(date="2026-03-03").model_dump(by_alias=True) # 设置 payload，保存后续处理需要使用的值。
        theme_labels = {item["themeLabel"] for item in payload["themes"]} # 设置 theme_labels，保存后续处理需要使用的值。
        self.assertIn("油气/LNG", theme_labels)  # 执行测试断言，验证实际结果是否符合预期。
        top_battles = [item["battleLabel"] for item in payload["battles"][:2]] # 设置 top_battles，保存后续处理需要使用的值。
        self.assertIn("油气/LNG", top_battles)  # 执行测试断言，验证实际结果是否符合预期。
        oil_theme = next(item for item in payload["themes"] if item["themeLabel"] == "油气/LNG") # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertGreaterEqual(oil_theme["stockCount"], 10)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertGreaterEqual(oil_theme["memberCounts"]["pure_mainline"], 5)  # 执行测试断言，验证实际结果是否符合预期。

    def test_board_event_axis_uses_readable_labels(self):  # 定义 test_board_event_axis_uses_readable_labels 函数，把这段可复用处理逻辑集中封装。
        payload = stock_theme_analysis.get_stock_theme_board(date="2026-03-10").model_dump(by_alias=True) # 设置 payload，保存后续处理需要使用的值。
        event_labels = {item["themeLabel"] for item in payload["eventAxis"]} # 设置 event_labels，保存后续处理需要使用的值。
        self.assertIn("公告驱动", event_labels)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("并购重组", event_labels)  # 执行测试断言，验证实际结果是否符合预期。
        for group in payload["eventAxis"]:  # 遍历数据集合，逐项执行同一套处理逻辑。
            self.assertIsNone(re.search(r"\?{4,}", group["themeLabel"]))  # 确认分组题材名没有连续问号乱码。
            for stock in group["stocks"]:  # 遍历数据集合，逐项执行同一套处理逻辑。
                self.assertIsNone(re.search(r"\?{4,}", stock["displayThemeLabel"]))  # 确认个股展示题材名没有连续问号乱码。

    def test_display_theme_boundaries_handle_indirect_optics_and_aviation_equipment(self):  # 定义 test_display_theme_boundaries_handle_indirect_optics_and_aviation_equipment 函数，把这段可复用处理逻辑集中封装。
        bundle = stock_theme_analysis.build_stock_theme_analysis_bundle( # 设置 bundle，保存后续处理需要使用的值。
            "2026-02-13", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            use_cache=False, # 设置 use_cache，保存后续处理需要使用的值。
            include_external_context=False, # 设置 include_external_context，保存后续处理需要使用的值。
            mode=stock_theme_analysis.ANALYSIS_MODE_CLOSE, # 设置 mode，保存后续处理需要使用的值。
        )

        self.assertEqual(stock_theme_analysis._display_theme_for_analysis(bundle["002951"])["display_theme_key"], "power_grid")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(stock_theme_analysis._display_theme_for_analysis(bundle["600893"])["display_theme_key"], "aerospace")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(stock_theme_analysis._display_theme_for_analysis(bundle["300719"])["display_theme_key"], "aerospace")  # 执行测试断言，验证实际结果是否符合预期。

        bundle_0212 = stock_theme_analysis.build_stock_theme_analysis_bundle( # 设置 bundle_0212，保存后续处理需要使用的值。
            "2026-02-12", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            use_cache=False, # 设置 use_cache，保存后续处理需要使用的值。
            include_external_context=False, # 设置 include_external_context，保存后续处理需要使用的值。
            mode=stock_theme_analysis.ANALYSIS_MODE_CLOSE, # 设置 mode，保存后续处理需要使用的值。
        )

        self.assertEqual(stock_theme_analysis._display_theme_for_analysis(bundle_0212["002518"])["display_theme_key"], "compute_data_center")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(stock_theme_analysis._display_theme_for_analysis(bundle_0212["002885"])["display_theme_key"], "power_grid")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(stock_theme_analysis._display_theme_for_analysis(bundle_0212["002922"])["display_theme_key"], "power_grid")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(stock_theme_analysis._display_theme_for_analysis(bundle_0212["601619"])["display_theme_key"], "power_grid")  # 执行测试断言，验证实际结果是否符合预期。

        bundle_0130 = stock_theme_analysis.build_stock_theme_analysis_bundle( # 设置 bundle_0130，保存后续处理需要使用的值。
            "2026-01-30", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            use_cache=False, # 设置 use_cache，保存后续处理需要使用的值。
            include_external_context=False, # 设置 include_external_context，保存后续处理需要使用的值。
            mode=stock_theme_analysis.ANALYSIS_MODE_CLOSE, # 设置 mode，保存后续处理需要使用的值。
        )

        self.assertEqual(stock_theme_analysis._display_theme_for_analysis(bundle_0130["600084"])["display_theme_key"], "consumer_retail")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(stock_theme_analysis._display_theme_for_analysis(bundle_0130["002830"])["display_theme_key"], "ai_apps")  # 执行测试断言，验证实际结果是否符合预期。

        bundle_0203 = stock_theme_analysis.build_stock_theme_analysis_bundle( # 设置 bundle_0203，保存后续处理需要使用的值。
            "2026-02-03", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            use_cache=False, # 设置 use_cache，保存后续处理需要使用的值。
            include_external_context=False, # 设置 include_external_context，保存后续处理需要使用的值。
            mode=stock_theme_analysis.ANALYSIS_MODE_CLOSE, # 设置 mode，保存后续处理需要使用的值。
        )

        self.assertEqual(stock_theme_analysis._display_theme_for_analysis(bundle_0203["002342"])["display_theme_key"], "aerospace")  # 执行测试断言，验证实际结果是否符合预期。

        bundle_0313 = stock_theme_analysis.build_stock_theme_analysis_bundle( # 设置 bundle_0313，保存后续处理需要使用的值。
            "2026-03-13", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            use_cache=False, # 设置 use_cache，保存后续处理需要使用的值。
            include_external_context=False, # 设置 include_external_context，保存后续处理需要使用的值。
            mode=stock_theme_analysis.ANALYSIS_MODE_CLOSE, # 设置 mode，保存后续处理需要使用的值。
        )

        self.assertEqual(stock_theme_analysis._display_theme_for_analysis(bundle_0313["002531"])["display_theme_key"], "wind_power")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(stock_theme_analysis._display_theme_for_analysis(bundle_0313["002487"])["display_theme_key"], "wind_power")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(stock_theme_analysis._display_theme_for_analysis(bundle_0313["002056"])["display_theme_key"], "pv_storage")  # 执行测试断言，验证实际结果是否符合预期。

    def test_unseen_concepts_remain_visible_but_battle_granularity_depends_on_parent_family(self):  # 定义 test_unseen_concepts_remain_visible_but_battle_granularity_depends_on_parent_family 函数，把这段可复用处理逻辑集中封装。
        def synthetic_payload(  # 定义 synthetic_payload 函数，把这段可复用处理逻辑集中封装。
            *,
            label: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            primary_key: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            parent_key: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            parent_label: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ) -> dict: # 执行当前语句，完成该位置对应的数据处理或流程控制。
            return {  # 返回当前函数的处理结果或页面要渲染的结构。
                "code": "999999", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "name": "合成样本", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "concepts": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "theme_status": "emerging", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "primary_theme_key": primary_key, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "primary_theme_label": label, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "parent_theme_key": parent_key, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "parent_theme_label": parent_label, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "secondary_themes": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "background_themes": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "driver_evidence_cards": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }

        def synthetic_group(*, payload: dict, stock_count: int = 6) -> stock_theme_analysis.StockThemeBoardGroupResponse:  # 定义 synthetic_group 函数，把这段可复用处理逻辑集中封装。
            display = stock_theme_analysis._display_theme_for_analysis(payload) # 设置 display，保存后续处理需要使用的值。
            return stock_theme_analysis.StockThemeBoardGroupResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
                group_key=display["display_theme_key"], # 设置 group_key，保存后续处理需要使用的值。
                theme_key=display["display_theme_key"], # 设置 theme_key，保存后续处理需要使用的值。
                theme_label=display["display_theme_label"], # 设置 theme_label，保存后续处理需要使用的值。
                group_kind="display_theme", # 设置 group_kind，保存后续处理需要使用的值。
                theme_status=payload["theme_status"], # 设置 theme_status，保存后续处理需要使用的值。
                parent_theme_key=payload["parent_theme_key"], # 设置 parent_theme_key，保存后续处理需要使用的值。
                parent_theme_label=payload["parent_theme_label"], # 设置 parent_theme_label，保存后续处理需要使用的值。
                dominant_parent_labels=[payload["parent_theme_label"]], # 设置 dominant_parent_labels，保存后续处理需要使用的值。
                catalyst_type="", # 设置 catalyst_type，保存后续处理需要使用的值。
                catalyst_summary="", # 设置 catalyst_summary，保存后续处理需要使用的值。
                catalyst_tags=[], # 设置 catalyst_tags，保存后续处理需要使用的值。
                theme_heat_score=72, # 设置 theme_heat_score，保存后续处理需要使用的值。
                stock_count=stock_count, # 设置 stock_count，保存后续处理需要使用的值。
                core_stock_count=2, # 设置 core_stock_count，保存后续处理需要使用的值。
                max_board=2, # 设置 max_board，保存后续处理需要使用的值。
                first_limit_time="10:00", # 设置 first_limit_time，保存后续处理需要使用的值。
                leader_code="999999", # 设置 leader_code，保存后续处理需要使用的值。
                leader_name="合成样本", # 设置 leader_name，保存后续处理需要使用的值。
                leader_first_time="10:00", # 设置 leader_first_time，保存后续处理需要使用的值。
                leader_status="clear_leader", # 设置 leader_status，保存后续处理需要使用的值。
                member_counts={"pure_mainline": 0, "linked": stock_count, "event": 0}, # 设置 member_counts，保存后续处理需要使用的值。
                role_counts={"leader": 1, "core": 2, "elastic": 3}, # 设置 role_counts，保存后续处理需要使用的值。
                stocks=[], # 设置 stocks，保存后续处理需要使用的值。
            )

        energy_payload = synthetic_payload( # 设置 energy_payload，保存后续处理需要使用的值。
            label="深海储运", # 设置 label，保存后续处理需要使用的值。
            primary_key="deepsea_transport", # 设置 primary_key，保存后续处理需要使用的值。
            parent_key="energy_resources", # 设置 parent_key，保存后续处理需要使用的值。
            parent_label="能源与资源链", # 设置 parent_label，保存后续处理需要使用的值。
        )
        energy_display = stock_theme_analysis._display_theme_for_analysis(energy_payload) # 设置 energy_display，保存后续处理需要使用的值。
        self.assertEqual(energy_display["display_theme_key"], "emerging:深海储运")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(energy_display["display_theme_label"], "深海储运")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(energy_display["member_tier"], "linked")  # 执行测试断言，验证实际结果是否符合预期。
        energy_battle = stock_theme_analysis._battle_for_group(synthetic_group(payload=energy_payload)) # 设置 energy_battle，保存后续处理需要使用的值。
        self.assertEqual(energy_battle, ("battle:深海储运", "深海储运", "mainline"))  # 执行测试断言，验证实际结果是否符合预期。

        ai_payload = synthetic_payload( # 设置 ai_payload，保存后续处理需要使用的值。
            label="推理代理", # 设置 label，保存后续处理需要使用的值。
            primary_key="reasoning_agents", # 设置 primary_key，保存后续处理需要使用的值。
            parent_key="ai_compute", # 设置 parent_key，保存后续处理需要使用的值。
            parent_label="AI算力链", # 设置 parent_label，保存后续处理需要使用的值。
        )
        ai_display = stock_theme_analysis._display_theme_for_analysis(ai_payload) # 设置 ai_display，保存后续处理需要使用的值。
        self.assertIn(ai_display["display_theme_key"], {"emerging:推理代理", "compute_data_center"})  # 执行测试断言，验证实际结果是否符合预期。
        if ai_display["display_theme_key"] == "emerging:推理代理":  # 判断 ai_display["display_theme_key"] == "emerging:推理代理"，决定是否进入这个处理分支。
            self.assertEqual(ai_display["display_theme_label"], "推理代理")  # 执行测试断言，验证实际结果是否符合预期。
            self.assertEqual(ai_display["member_tier"], "linked")  # 执行测试断言，验证实际结果是否符合预期。
        else:  # 处理上一个条件不成立时的备用逻辑。
            self.assertEqual(ai_display["display_theme_label"], "算力/数据中心")  # 执行测试断言，验证实际结果是否符合预期。
        ai_battle = stock_theme_analysis._battle_for_group(synthetic_group(payload=ai_payload)) # 设置 ai_battle，保存后续处理需要使用的值。
        self.assertEqual(ai_battle[0], "ai_compute")  # 执行测试断言，验证实际结果是否符合预期。

        manufacturing_payload = synthetic_payload( # 设置 manufacturing_payload，保存后续处理需要使用的值。
            label="精密夹具", # 设置 label，保存后续处理需要使用的值。
            primary_key="precision_fixture", # 设置 primary_key，保存后续处理需要使用的值。
            parent_key="advanced_manufacturing", # 设置 parent_key，保存后续处理需要使用的值。
            parent_label="高端制造与设备链", # 设置 parent_label，保存后续处理需要使用的值。
        )
        manufacturing_display = stock_theme_analysis._display_theme_for_analysis(manufacturing_payload) # 设置 manufacturing_display，保存后续处理需要使用的值。
        self.assertEqual(manufacturing_display["display_theme_key"], "emerging:精密夹具")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(manufacturing_display["display_theme_label"], "精密夹具")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(manufacturing_display["member_tier"], "linked")  # 执行测试断言，验证实际结果是否符合预期。
        manufacturing_battle = stock_theme_analysis._battle_for_group(synthetic_group(payload=manufacturing_payload)) # 设置 manufacturing_battle，保存后续处理需要使用的值。
        self.assertEqual(manufacturing_battle[0], "industrial_equipment")  # 执行测试断言，验证实际结果是否符合预期。

    def test_photo_samples_keep_market_shape(self):  # 定义 test_photo_samples_keep_market_shape 函数，把这段可复用处理逻辑集中封装。
        sample_0205 = stock_theme_analysis.get_stock_theme_board(date="2026-02-05").model_dump(by_alias=True) # 设置 sample_0205，保存后续处理需要使用的值。
        top_battles_0205 = [item["battleLabel"] for item in sample_0205["battles"][:3]] # 设置 top_battles_0205，保存后续处理需要使用的值。
        self.assertIn("消费零售", top_battles_0205)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("AI算力", top_battles_0205)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("AI应用", top_battles_0205)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(sample_0205["summary"]["topBattleLabel"], "消费零售")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(sample_0205["summary"]["dayTopology"], "无明确主核")  # 执行测试断言，验证实际结果是否符合预期。

        sample_0206 = stock_theme_analysis.get_stock_theme_board(date="2026-02-06").model_dump(by_alias=True) # 设置 sample_0206，保存后续处理需要使用的值。
        top_battles_0206 = [item["battleLabel"] for item in sample_0206["battles"][:5]] # 设置 top_battles_0206，保存后续处理需要使用的值。
        self.assertIn("AI算力", top_battles_0206)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("光伏储能", top_battles_0206)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("机器人", top_battles_0206)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertNotIn("消费零售", top_battles_0206[:3])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(sample_0206["summary"]["dayTopology"], "无明确主核")  # 执行测试断言，验证实际结果是否符合预期。

        sample_0212 = stock_theme_analysis.get_stock_theme_board(date="2026-02-12").model_dump(by_alias=True) # 设置 sample_0212，保存后续处理需要使用的值。
        top_battles_0212 = [item["battleLabel"] for item in sample_0212["battles"][:4]] # 设置 top_battles_0212，保存后续处理需要使用的值。
        self.assertEqual(sample_0212["summary"]["topBattleLabel"], "电力/算电协同")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("AI算力", top_battles_0212[:2])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertNotIn("光伏储能", top_battles_0212[:2])  # 执行测试断言，验证实际结果是否符合预期。

        sample_0213 = stock_theme_analysis.get_stock_theme_board(date="2026-02-13").model_dump(by_alias=True) # 设置 sample_0213，保存后续处理需要使用的值。
        top_battles_0213 = [item["battleLabel"] for item in sample_0213["battles"][:4]] # 设置 top_battles_0213，保存后续处理需要使用的值。
        top_theme_labels_0213 = [item["themeLabel"] for item in sample_0213["themes"][:8]] # 设置 top_theme_labels_0213，保存后续处理需要使用的值。
        self.assertEqual(sample_0213["summary"]["topBattleLabel"], "电力/算电协同")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("AI算力", top_battles_0213)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("AI应用", top_battles_0213)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("电力/算电协同", top_theme_labels_0213)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("算力/数据中心", top_theme_labels_0213)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("航天/低空", top_theme_labels_0213)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertNotIn("航运物流", top_theme_labels_0213)  # 执行测试断言，验证实际结果是否符合预期。

        sample_0122 = stock_theme_analysis.get_stock_theme_board(date="2026-01-22").model_dump(by_alias=True) # 设置 sample_0122，保存后续处理需要使用的值。
        self.assertEqual(sample_0122["summary"]["topBattleLabel"], "航天/低空")  # 执行测试断言，验证实际结果是否符合预期。

        sample_0121 = stock_theme_analysis.get_stock_theme_board(date="2026-01-21").model_dump(by_alias=True) # 设置 sample_0121，保存后续处理需要使用的值。
        self.assertEqual(sample_0121["summary"]["topBattleLabel"], "半导体")  # 执行测试断言，验证实际结果是否符合预期。

        sample_0123 = stock_theme_analysis.get_stock_theme_board(date="2026-01-23").model_dump(by_alias=True) # 设置 sample_0123，保存后续处理需要使用的值。
        self.assertEqual(sample_0123["summary"]["topBattleLabel"], "太空光伏")  # 执行测试断言，验证实际结果是否符合预期。
        top_battle_0123 = sample_0123["battles"][0] # 设置 top_battle_0123，保存后续处理需要使用的值。
        self.assertEqual(top_battle_0123["leadLeg"]["legLabel"], "光伏储能")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn(  # 执行测试断言，验证实际结果是否符合预期。
            "锂电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            [item["legLabel"] for item in top_battle_0123["parallelLegs"]] + [item["legLabel"] for item in top_battle_0123["diffusionLegs"]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )

        sample_0126 = stock_theme_analysis.get_stock_theme_board(date="2026-01-26").model_dump(by_alias=True) # 设置 sample_0126，保存后续处理需要使用的值。
        self.assertEqual(sample_0126["summary"]["topBattleLabel"], "有色金属")  # 执行测试断言，验证实际结果是否符合预期。

        sample_0127 = stock_theme_analysis.get_stock_theme_board(date="2026-01-27").model_dump(by_alias=True) # 设置 sample_0127，保存后续处理需要使用的值。
        self.assertEqual(sample_0127["summary"]["topBattleLabel"], "半导体")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("机器人", [item["battleLabel"] for item in sample_0127["battles"][:3]])  # 执行测试断言，验证实际结果是否符合预期。

        sample_0128 = stock_theme_analysis.get_stock_theme_board(date="2026-01-28").model_dump(by_alias=True) # 设置 sample_0128，保存后续处理需要使用的值。
        self.assertEqual(sample_0128["summary"]["topBattleLabel"], "黄金白银")  # 执行测试断言，验证实际结果是否符合预期。

        sample_0129 = stock_theme_analysis.get_stock_theme_board(date="2026-01-29").model_dump(by_alias=True) # 设置 sample_0129，保存后续处理需要使用的值。
        self.assertEqual(sample_0129["summary"]["topBattleLabel"], "白酒")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(sample_0129["battles"][0]["leadLeg"]["legLabel"], "白酒")  # 执行测试断言，验证实际结果是否符合预期。

        sample_0130 = stock_theme_analysis.get_stock_theme_board(date="2026-01-30").model_dump(by_alias=True) # 设置 sample_0130，保存后续处理需要使用的值。
        top_battles_0130 = [item["battleLabel"] for item in sample_0130["battles"][:4]] # 设置 top_battles_0130，保存后续处理需要使用的值。
        self.assertEqual(sample_0130["summary"]["topBattleLabel"], "光通信")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("AI应用", top_battles_0130[:3])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("消费零售", top_battles_0130[:3])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertNotIn("机器人", top_battles_0130)  # 执行测试断言，验证实际结果是否符合预期。

        sample_0202 = stock_theme_analysis.get_stock_theme_board(date="2026-02-02").model_dump(by_alias=True) # 设置 sample_0202，保存后续处理需要使用的值。
        top_battles_0202 = [item["battleLabel"] for item in sample_0202["battles"][:4]] # 设置 top_battles_0202，保存后续处理需要使用的值。
        self.assertEqual(sample_0202["summary"]["topBattleLabel"], "智能电网")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("AI算力", top_battles_0202[:3])  # 执行测试断言，验证实际结果是否符合预期。

        sample_0203 = stock_theme_analysis.get_stock_theme_board(date="2026-02-03").model_dump(by_alias=True) # 设置 sample_0203，保存后续处理需要使用的值。
        self.assertEqual(sample_0203["summary"]["topBattleLabel"], "航天/低空")  # 执行测试断言，验证实际结果是否符合预期。
        aerospace_codes_0203 = { # 设置 aerospace_codes_0203，保存后续处理需要使用的值。
            stock["code"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for theme in sample_0203["themes"]  # 遍历数据集合，逐项执行同一套处理逻辑。
            if theme["themeKey"] == "aerospace"  # 判断 theme["themeKey"] == "aerospace"，决定是否进入这个处理分支。
            for stock in theme.get("stocks", [])  # 遍历数据集合，逐项执行同一套处理逻辑。
        }
        self.assertIn("002342", aerospace_codes_0203)  # 执行测试断言，验证实际结果是否符合预期。

        sample_0204 = stock_theme_analysis.get_stock_theme_board(date="2026-02-04").model_dump(by_alias=True) # 设置 sample_0204，保存后续处理需要使用的值。
        top_battles_0204 = [item["battleLabel"] for item in sample_0204["battles"][:4]] # 设置 top_battles_0204，保存后续处理需要使用的值。
        self.assertEqual(sample_0204["summary"]["topBattleLabel"], "光伏")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("AI算力", top_battles_0204[:3])  # 执行测试断言，验证实际结果是否符合预期。

        sample_0224 = stock_theme_analysis.get_stock_theme_board(date="2026-02-24").model_dump(by_alias=True) # 设置 sample_0224，保存后续处理需要使用的值。
        self.assertEqual(sample_0224["summary"]["topBattleLabel"], "化工")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(sample_0224["summary"]["dayTopology"], "无明确主核")  # 执行测试断言，验证实际结果是否符合预期。
        top_battles_0224 = [item["battleLabel"] for item in sample_0224["battles"][:3]] # 设置 top_battles_0224，保存后续处理需要使用的值。
        self.assertIn("化工", top_battles_0224)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("电力/算电协同", top_battles_0224)  # 执行测试断言，验证实际结果是否符合预期。

        sample_0226 = stock_theme_analysis.get_stock_theme_board(date="2026-02-26").model_dump(by_alias=True) # 设置 sample_0226，保存后续处理需要使用的值。
        top_battles_0226 = [item["battleLabel"] for item in sample_0226["battles"][:5]] # 设置 top_battles_0226，保存后续处理需要使用的值。
        self.assertEqual(sample_0226["summary"]["topBattleLabel"], "电力/算电协同")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("AI硬件", top_battles_0226)  # 执行测试断言，验证实际结果是否符合预期。
        top_theme_labels_0226 = {item["themeLabel"] for item in sample_0226["themes"][:8]} # 设置 top_theme_labels_0226，保存后续处理需要使用的值。
        self.assertIn("PCB/元件", top_theme_labels_0226)  # 执行测试断言，验证实际结果是否符合预期。
        ai_hardware_battle = next(item for item in sample_0226["battles"] if item["battleLabel"] == "AI硬件") # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertEqual(ai_hardware_battle["leadLeg"]["legLabel"], "光通信/CPO")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("PCB/元件", [item["legLabel"] for item in ai_hardware_battle["parallelLegs"]])  # 执行测试断言，验证实际结果是否符合预期。

        sample_0227 = stock_theme_analysis.get_stock_theme_board(date="2026-02-27").model_dump(by_alias=True) # 设置 sample_0227，保存后续处理需要使用的值。
        top_battles_0227 = [item["battleLabel"] for item in sample_0227["battles"][:5]] # 设置 top_battles_0227，保存后续处理需要使用的值。
        self.assertEqual(sample_0227["summary"]["topBattleLabel"], "电力/算电协同")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(sample_0227["summary"]["dayTopology"], "单核明确")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("AI算力", top_battles_0227)  # 执行测试断言，验证实际结果是否符合预期。

        sample_0303 = stock_theme_analysis.get_stock_theme_board(date="2026-03-03").model_dump(by_alias=True) # 设置 sample_0303，保存后续处理需要使用的值。
        self.assertEqual(sample_0303["summary"]["topBattleLabel"], "油气/LNG")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(sample_0303["summary"]["dayTopology"], "单核明确")  # 执行测试断言，验证实际结果是否符合预期。

        sample_0304 = stock_theme_analysis.get_stock_theme_board(date="2026-03-04").model_dump(by_alias=True) # 设置 sample_0304，保存后续处理需要使用的值。
        top_battles_0304 = [item["battleLabel"] for item in sample_0304["battles"][:5]] # 设置 top_battles_0304，保存后续处理需要使用的值。
        self.assertEqual(sample_0304["summary"]["topBattleLabel"], "电力/算电协同")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("油气/LNG", top_battles_0304[:3])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("高端装备", top_battles_0304[:3])  # 执行测试断言，验证实际结果是否符合预期。

        sample_0306 = stock_theme_analysis.get_stock_theme_board(date="2026-03-06").model_dump(by_alias=True) # 设置 sample_0306，保存后续处理需要使用的值。
        self.assertEqual(sample_0306["summary"]["topBattleLabel"], "电力/算电协同")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(sample_0306["summary"]["dayTopology"], "单核明确")  # 执行测试断言，验证实际结果是否符合预期。
        top_battle_0306 = sample_0306["battles"][0] # 设置 top_battle_0306，保存后续处理需要使用的值。
        self.assertEqual(top_battle_0306["leadLeg"]["legLabel"], "算力/数据中心")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("电力/算电协同", [item["legLabel"] for item in top_battle_0306["parallelLegs"]])  # 执行测试断言，验证实际结果是否符合预期。

        sample_0309 = stock_theme_analysis.get_stock_theme_board(date="2026-03-09").model_dump(by_alias=True) # 设置 sample_0309，保存后续处理需要使用的值。
        top_battles_0309 = [item["battleLabel"] for item in sample_0309["battles"][:2]] # 设置 top_battles_0309，保存后续处理需要使用的值。
        self.assertEqual(sample_0309["summary"]["dayTopology"], "双核并行")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("电力/算电协同", top_battles_0309)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("AI算力", top_battles_0309)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("AI应用/OpenClaw", [item["battleLabel"] for item in sample_0309["battles"][:6]])  # 执行测试断言，验证实际结果是否符合预期。

        sample_0310 = stock_theme_analysis.get_stock_theme_board(date="2026-03-10").model_dump(by_alias=True) # 设置 sample_0310，保存后续处理需要使用的值。
        self.assertEqual(sample_0310["summary"]["topBattleLabel"], "AI算力")  # 执行测试断言，验证实际结果是否符合预期。
        top_battle_0310 = sample_0310["battles"][0] # 设置 top_battle_0310，保存后续处理需要使用的值。
        self.assertEqual(top_battle_0310["leadLeg"]["legLabel"], "算力/数据中心")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("光通信/CPO", [item["legLabel"] for item in top_battle_0310["diffusionLegs"]])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("PCB/元件", [item["legLabel"] for item in top_battle_0310["diffusionLegs"]])  # 执行测试断言，验证实际结果是否符合预期。

        sample_0311 = stock_theme_analysis.get_stock_theme_board(date="2026-03-11").model_dump(by_alias=True) # 设置 sample_0311，保存后续处理需要使用的值。
        top_battles_0311 = [item["battleLabel"] for item in sample_0311["battles"][:4]] # 设置 top_battles_0311，保存后续处理需要使用的值。
        self.assertEqual(sample_0311["summary"]["topBattleLabel"], "化工")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("化工", top_battles_0311)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("电力/算电协同", top_battles_0311)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(sample_0311["summary"]["dayTopology"], "无明确主核")  # 执行测试断言，验证实际结果是否符合预期。

        sample_0312 = stock_theme_analysis.get_stock_theme_board(date="2026-03-12").model_dump(by_alias=True) # 设置 sample_0312，保存后续处理需要使用的值。
        top_battles_0312 = [item["battleLabel"] for item in sample_0312["battles"][:4]] # 设置 top_battles_0312，保存后续处理需要使用的值。
        self.assertEqual(sample_0312["summary"]["topBattleLabel"], "电力/算电协同")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("风电", top_battles_0312[:3])  # 执行测试断言，验证实际结果是否符合预期。

        sample_0313 = stock_theme_analysis.get_stock_theme_board(date="2026-03-13").model_dump(by_alias=True) # 设置 sample_0313，保存后续处理需要使用的值。
        top_battles_0313 = [item["battleLabel"] for item in sample_0313["battles"][:4]] # 设置 top_battles_0313，保存后续处理需要使用的值。
        self.assertEqual(sample_0313["summary"]["topBattleLabel"], "化工")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(top_battles_0313[:2], ["化工", "风电"])  # 执行测试断言，验证实际结果是否符合预期。

    def test_event_and_mna_stocks_do_not_pollute_retail_on_0206(self):  # 定义 test_event_and_mna_stocks_do_not_pollute_retail_on_0206 函数，把这段可复用处理逻辑集中封装。
        payload = stock_theme_analysis.get_stock_theme_board(date="2026-02-06").model_dump(by_alias=True) # 设置 payload，保存后续处理需要使用的值。
        retail_group = next(item for item in payload["themes"] if item["themeKey"] == "consumer_retail") # 调用这行代码对应的处理能力，推进当前业务流程。
        retail_codes = {item["code"] for item in retail_group["stocks"]} # 设置 retail_codes，保存后续处理需要使用的值。
        self.assertEqual(retail_codes, {"002345"})  # 执行测试断言，验证实际结果是否符合预期。

        event_mapping: dict[str, str] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for group in payload["eventAxis"]:  # 遍历数据集合，逐项执行同一套处理逻辑。
            for stock in group["stocks"]:  # 遍历数据集合，逐项执行同一套处理逻辑。
                event_mapping[stock["code"]] = group["themeKey"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        self.assertEqual(event_mapping.get("003018"), "mna")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(event_mapping.get("002072"), "mna")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(event_mapping.get("600814"), "announcement")  # 执行测试断言，验证实际结果是否符合预期。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    unittest.main() # 调用这行代码对应的处理能力，推进当前业务流程。
