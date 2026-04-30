"""
文件说明：test_api_smoke 自动化测试。
作用：验证对应接口、服务或工具函数的行为，防止后端改动破坏既有业务逻辑。
"""

from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
import unittest  # 导入依赖模块或业务对象，供后续代码使用。
import uuid  # 导入依赖模块或业务对象，供后续代码使用。

sys.path.insert(0, str(Path(__file__).resolve().parent)) # 调用这行代码对应的处理能力，推进当前业务流程。

from _bootstrap import configure_test_env  # 导入依赖模块或业务对象，供后续代码使用。

configure_test_env() # 调用这行代码对应的处理能力，推进当前业务流程。

import app.services.sync as sync  # noqa: E402
import app.services.external_wind_archive as external_wind_archive  # noqa: E402
import app.services.newsnow as newsnow  # noqa: E402
from app import config as app_config  # noqa: E402
from app.main import app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


async def _noop(*args, **kwargs):  # 定义 _noop 函数，把这段可复用处理逻辑集中封装。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


sync.startup_backfill = _noop # 执行当前语句，完成该位置对应的数据处理或流程控制。
sync.daily_sync_loop = _noop # 执行当前语句，完成该位置对应的数据处理或流程控制。
sync.intraday_sync_loop = _noop # 执行当前语句，完成该位置对应的数据处理或流程控制。
external_wind_archive.external_wind_sync_loop = _noop # 执行当前语句，完成该位置对应的数据处理或流程控制。
newsnow.newsnow_cache_loop = _noop # 执行当前语句，完成该位置对应的数据处理或流程控制。


class ApiSmokeTests(unittest.TestCase):  # 定义 ApiSmokeTests 类，用来描述数据模型、配置或业务对象。
    def setUp(self) -> None:  # 定义 setUp 函数，把这段可复用处理逻辑集中封装。
        self._old_mode = app_config.ADMIN_AUTH_MODE # 执行当前语句，完成该位置对应的数据处理或流程控制。
        self._old_token = app_config.ADMIN_TOKEN # 执行当前语句，完成该位置对应的数据处理或流程控制。
        app_config.ADMIN_AUTH_MODE = "dual" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        app_config.ADMIN_TOKEN = "unit-test-token" # 执行当前语句，完成该位置对应的数据处理或流程控制。

    def tearDown(self) -> None:  # 定义 tearDown 函数，把这段可复用处理逻辑集中封装。
        app_config.ADMIN_AUTH_MODE = self._old_mode # 执行当前语句，完成该位置对应的数据处理或流程控制。
        app_config.ADMIN_TOKEN = self._old_token # 执行当前语句，完成该位置对应的数据处理或流程控制。

    def test_core_and_user_routes(self):  # 定义 test_core_and_user_routes 函数，把这段可复用处理逻辑集中封装。
        auth_headers = {"Authorization": "Bearer unit-test-token"} # 设置 auth_headers，保存后续处理需要使用的值。
        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            self.assertEqual(client.get("/api/health").status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
            system_status = client.get("/api/system/status") # 设置 system_status，保存后续处理需要使用的值。
            self.assertEqual(system_status.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
            self.assertEqual(system_status.json()["code"], 0)  # 执行测试断言，验证实际结果是否符合预期。
            external_wind = client.get("/api/system/external-wind", params={"date": "2026-03-10"}) # 设置 external_wind，保存后续处理需要使用的值。
            self.assertEqual(external_wind.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
            external_payload = external_wind.json()["data"] # 设置 external_payload，保存后续处理需要使用的值。
            self.assertIn("archiveState", external_payload)  # 执行测试断言，验证实际结果是否符合预期。
            self.assertIn("missingSections", external_payload)  # 执行测试断言，验证实际结果是否符合预期。
            positive_mappings = external_payload.get("positiveMappings") or [] # 设置 positive_mappings，保存后续处理需要使用的值。
            if positive_mappings:  # 判断 positive_mappings，决定是否进入这个处理分支。
                core_stocks = positive_mappings[0].get("coreStocks") or [] # 设置 core_stocks，保存后续处理需要使用的值。
                if core_stocks:  # 判断 core_stocks，决定是否进入这个处理分支。
                    self.assertIn("primaryThemeLabel", core_stocks[0])  # 执行测试断言，验证实际结果是否符合预期。
                    self.assertIn("timingRole", core_stocks[0])  # 执行测试断言，验证实际结果是否符合预期。
            theme_analysis = client.get( # 设置 theme_analysis，保存后续处理需要使用的值。
                "/api/theme-analysis/stock", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                params={"date": "2026-03-10", "code": "002575"}, # 设置 params，保存后续处理需要使用的值。
            )
            self.assertEqual(theme_analysis.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
            theme_payload = theme_analysis.json()["data"] # 设置 theme_payload，保存后续处理需要使用的值。
            self.assertIn("primaryThemeKey", theme_payload)  # 执行测试断言，验证实际结果是否符合预期。
            self.assertIn("driverEvidence", theme_payload)  # 执行测试断言，验证实际结果是否符合预期。
            theme_board = client.get( # 设置 theme_board，保存后续处理需要使用的值。
                "/api/theme-analysis/board", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                params={"date": "2026-03-10"}, # 设置 params，保存后续处理需要使用的值。
            )
            self.assertEqual(theme_board.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
            board_payload = theme_board.json()["data"] # 设置 board_payload，保存后续处理需要使用的值。
            self.assertIn("themes", board_payload)  # 执行测试断言，验证实际结果是否符合预期。
            self.assertIn("battles", board_payload)  # 执行测试断言，验证实际结果是否符合预期。
            self.assertIn("eventAxis", board_payload)  # 执行测试断言，验证实际结果是否符合预期。
            self.assertIn("summary", board_payload)  # 执行测试断言，验证实际结果是否符合预期。
            self.assertIn("dayTopology", board_payload["summary"])  # 执行测试断言，验证实际结果是否符合预期。
            self.assertIn("battleCount", board_payload["summary"])  # 执行测试断言，验证实际结果是否符合预期。
            self.assertIn("eventGroupCount", board_payload["summary"])  # 执行测试断言，验证实际结果是否符合预期。
            self.assertIn("rankingShape", board_payload["summary"])  # 执行测试断言，验证实际结果是否符合预期。
            self.assertIn("topBattleLabel", board_payload["summary"])  # 执行测试断言，验证实际结果是否符合预期。
            self.assertIn("topBattleSentence", board_payload["summary"])  # 执行测试断言，验证实际结果是否符合预期。
            self.assertIn("manualBoardSource", board_payload["summary"])  # 执行测试断言，验证实际结果是否符合预期。
            self.assertIn("manualBoardCount", board_payload["summary"])  # 执行测试断言，验证实际结果是否符合预期。
            self.assertIn("manualBoardTopLabels", board_payload["summary"])  # 执行测试断言，验证实际结果是否符合预期。
            if board_payload["battles"]:  # 判断 board_payload["battles"]，决定是否进入这个处理分支。
                self.assertIn("battleLabel", board_payload["battles"][0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertIn("primaryLens", board_payload["battles"][0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertIn("secondaryLenses", board_payload["battles"][0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertIn("leadSummary", board_payload["battles"][0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertIn("diffusionSummary", board_payload["battles"][0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertIn("parallelSummary", board_payload["battles"][0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertIn("leadLeg", board_payload["battles"][0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertIn("summarySentence", board_payload["battles"][0])  # 执行测试断言，验证实际结果是否符合预期。
            if board_payload["themes"]:  # 判断 board_payload["themes"]，决定是否进入这个处理分支。
                self.assertIn("catalystSummary", board_payload["themes"][0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertIn("catalystType", board_payload["themes"][0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertIn("groupKind", board_payload["themes"][0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertIn("memberCounts", board_payload["themes"][0])  # 执行测试断言，验证实际结果是否符合预期。
                if board_payload["themes"][0]["stocks"]:  # 判断 board_payload["themes"][0]["stocks"]，决定是否进入这个处理分支。
                    self.assertIn("displayThemeKey", board_payload["themes"][0]["stocks"][0])  # 执行测试断言，验证实际结果是否符合预期。
                    self.assertIn("displayThemeLabel", board_payload["themes"][0]["stocks"][0])  # 执行测试断言，验证实际结果是否符合预期。
                    self.assertIn("memberTier", board_payload["themes"][0]["stocks"][0])  # 执行测试断言，验证实际结果是否符合预期。
            self.assertEqual(  # 执行测试断言，验证实际结果是否符合预期。
                client.get("/api/daily/snapshot", params={"date": "2026-02-07"}).status_code, # 调用这行代码对应的处理能力，推进当前业务流程。
                200, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
            trend_history = client.get( # 设置 trend_history，保存后续处理需要使用的值。
                "/api/sentiment/market-history", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                params={"days": 10, "end_date": "2026-03-30"}, # 设置 params，保存后续处理需要使用的值。
            )
            self.assertEqual(trend_history.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
            trend_payload = trend_history.json()["data"] # 设置 trend_payload，保存后续处理需要使用的值。
            if trend_payload:  # 判断 trend_payload，决定是否进入这个处理分支。
                self.assertIn("totalAmount", trend_payload[0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertIn("limitUpCount", trend_payload[0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertIn("limitDownCount", trend_payload[0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertIn("maxHeight", trend_payload[0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertIn("contBoardCount", trend_payload[0])  # 执行测试断言，验证实际结果是否符合预期。
            snapshot_0209 = client.get( # 设置 snapshot_0209，保存后续处理需要使用的值。
                "/api/daily/snapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                params={"date": "2026-02-09"}, # 设置 params，保存后续处理需要使用的值。
            ).json()["data"] # 调用这行代码对应的处理能力，推进当前业务流程。
            distribution = snapshot_0209["market"]["distribution"] # 设置 distribution，保存后续处理需要使用的值。
            self.assertGreater(  # 执行测试断言，验证实际结果是否符合预期。
                distribution["up"] + distribution["down"] + distribution["flat"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
            sectors_resp = client.get("/api/daily/sectors", params={"date": "2026-03-13"}) # 设置 sectors_resp，保存后续处理需要使用的值。
            self.assertEqual(sectors_resp.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
            sectors_payload = sectors_resp.json()["data"] # 设置 sectors_payload，保存后续处理需要使用的值。
            if sectors_payload:  # 判断 sectors_payload，决定是否进入这个处理分支。
                self.assertIn("sourceType", sectors_payload[0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertIn("rawName", sectors_payload[0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertIn("canonicalKey", sectors_payload[0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertIn("canonicalLabel", sectors_payload[0])  # 执行测试断言，验证实际结果是否符合预期。
            jiuyan_resp = client.get( # 设置 jiuyan_resp，保存后续处理需要使用的值。
                "/api/daily/jiuyan-action", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                params={"date": "2026-03-13"}, # 设置 params，保存后续处理需要使用的值。
            )
            self.assertEqual(jiuyan_resp.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
            jiuyan_payload = jiuyan_resp.json()["data"] # 设置 jiuyan_payload，保存后续处理需要使用的值。
            self.assertIn("boards", jiuyan_payload)  # 执行测试断言，验证实际结果是否符合预期。
            self.assertGreaterEqual(jiuyan_payload["boardCount"], 1)  # 执行测试断言，验证实际结果是否符合预期。
            if jiuyan_payload["boards"]:  # 判断 jiuyan_payload["boards"]，决定是否进入这个处理分支。
                self.assertIn("canonicalKey", jiuyan_payload["boards"][0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertIn("canonicalLabel", jiuyan_payload["boards"][0])  # 执行测试断言，验证实际结果是否符合预期。
            if jiuyan_payload["boards"] and jiuyan_payload["boards"][0]["stocks"]:  # 判断 jiuyan_payload["boards"] and jiuyan_payload["boards"][0]["stocks"]，决定是否进入这个处理分支。
                self.assertIn("analysis", jiuyan_payload["boards"][0]["stocks"][0])  # 执行测试断言，验证实际结果是否符合预期。
                self.assertTrue(jiuyan_payload["boards"][0]["stocks"][0]["analysis"])  # 执行测试断言，验证实际结果是否符合预期。
            intraday_resp = client.get( # 设置 intraday_resp，保存后续处理需要使用的值。
                "/api/intraday/candidates", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                params={"date": "2026-02-07"}, # 设置 params，保存后续处理需要使用的值。
            )
            self.assertEqual(intraday_resp.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
            self.assertEqual(intraday_resp.json()["code"], 0)  # 执行测试断言，验证实际结果是否符合预期。
            self.assertEqual(  # 执行测试断言，验证实际结果是否符合预期。
                client.get("/api/dragon/list", params={"date": "2026-02-07"}).status_code, # 调用这行代码对应的处理能力，推进当前业务流程。
                200, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
            dragon_payload = client.get( # 设置 dragon_payload，保存后续处理需要使用的值。
                "/api/dragon/list", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                params={"date": "2026-02-10"}, # 设置 params，保存后续处理需要使用的值。
            ).json()["data"] # 调用这行代码对应的处理能力，推进当前业务流程。
            if dragon_payload:  # 判断 dragon_payload，决定是否进入这个处理分支。
                first = dragon_payload[0] # 设置 first，保存后续处理需要使用的值。
                buy_seats = first["day1"]["buySeats"] # 设置 buy_seats，保存后续处理需要使用的值。
                sell_seats = first["day1"]["sellSeats"] # 设置 sell_seats，保存后续处理需要使用的值。
                picked = buy_seats[0] if buy_seats else (sell_seats[0] if sell_seats else None) # 设置 picked，保存后续处理需要使用的值。
                if picked:  # 判断 picked，决定是否进入这个处理分支。
                    seat_resp = client.get( # 设置 seat_resp，保存后续处理需要使用的值。
                        "/api/dragon/seat-history", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        params={ # 设置 params，保存后续处理需要使用的值。
                            "date": "2026-02-10", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "seatName": picked["name"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "limit": 10, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        },
                    )
                    self.assertEqual(seat_resp.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
                    self.assertEqual(seat_resp.json()["code"], 0)  # 执行测试断言，验证实际结果是否符合预期。
            chart_resp = client.get( # 设置 chart_resp，保存后续处理需要使用的值。
                "/api/charts/stock/min", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                params={"date": "2000-01-01", "code": "999999"}, # 设置 params，保存后续处理需要使用的值。
            )
            self.assertIn(chart_resp.status_code, {200, 404})  # 执行测试断言，验证实际结果是否符合预期。

            date = "2026-02-10" # 设置 date，保存后续处理需要使用的值。
            suffix = uuid.uuid4().hex[:6].upper() # 设置 suffix，保存后续处理需要使用的值。

            created_trade = client.post( # 设置 created_trade，保存后续处理需要使用的值。
                "/api/user/trades", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers=auth_headers, # 设置 headers，保存后续处理需要使用的值。
                json={ # 设置 json，保存后续处理需要使用的值。
                    "date": date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "type": "buy", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "code": f"T{suffix}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "name": f"Trade{suffix}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "price": 10.5, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "quantity": 100, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "reason": "smoke", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "pnl": None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                },
            ).json()["data"] # 调用这行代码对应的处理能力，推进当前业务流程。
            trade_id = created_trade["id"] # 设置 trade_id，保存后续处理需要使用的值。
            listed_trades = client.get( # 设置 listed_trades，保存后续处理需要使用的值。
                "/api/user/trades", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                params={"date": date}, # 设置 params，保存后续处理需要使用的值。
                headers=auth_headers, # 设置 headers，保存后续处理需要使用的值。
            ).json()["data"] # 调用这行代码对应的处理能力，推进当前业务流程。
            self.assertTrue(any(item["id"] == trade_id for item in listed_trades))  # 执行测试断言，验证实际结果是否符合预期。
            deleted = client.delete( # 设置 deleted，保存后续处理需要使用的值。
                f"/api/user/trades/{trade_id}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers=auth_headers, # 设置 headers，保存后续处理需要使用的值。
            ).json()["data"]["deleted"] # 调用这行代码对应的处理能力，推进当前业务流程。
            self.assertTrue(deleted)  # 执行测试断言，验证实际结果是否符合预期。

            created_plan = client.post( # 设置 created_plan，保存后续处理需要使用的值。
                "/api/user/watchplan", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers=auth_headers, # 设置 headers，保存后续处理需要使用的值。
                json={ # 设置 json，保存后续处理需要使用的值。
                    "date": date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "code": f"W{suffix}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "name": f"Plan{suffix}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "currentBoard": 2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "reason": "smoke", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "strategy": "watch", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                },
            ).json()["data"] # 调用这行代码对应的处理能力，推进当前业务流程。
            plan_id = created_plan["id"] # 设置 plan_id，保存后续处理需要使用的值。
            listed_plan = client.get( # 设置 listed_plan，保存后续处理需要使用的值。
                "/api/user/watchplan", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                params={"date": date}, # 设置 params，保存后续处理需要使用的值。
                headers=auth_headers, # 设置 headers，保存后续处理需要使用的值。
            ).json()["data"] # 调用这行代码对应的处理能力，推进当前业务流程。
            self.assertTrue(any(item["id"] == plan_id for item in listed_plan))  # 执行测试断言，验证实际结果是否符合预期。
            deleted_plan = client.delete( # 设置 deleted_plan，保存后续处理需要使用的值。
                f"/api/user/watchplan/{plan_id}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers=auth_headers, # 设置 headers，保存后续处理需要使用的值。
            ).json()["data"]["deleted"] # 调用这行代码对应的处理能力，推进当前业务流程。
            self.assertTrue(deleted_plan)  # 执行测试断言，验证实际结果是否符合预期。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    unittest.main() # 调用这行代码对应的处理能力，推进当前业务流程。
