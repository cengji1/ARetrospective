"""
文件说明：test_admin_management 自动化测试。
作用：验证对应接口、服务或工具函数的行为，防止后端改动破坏既有业务逻辑。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import json  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
import unittest  # 导入依赖模块或业务对象，供后续代码使用。
from unittest.mock import AsyncMock, patch  # 导入依赖模块或业务对象，供后续代码使用。

sys.path.insert(0, str(Path(__file__).resolve().parent)) # 调用这行代码对应的处理能力，推进当前业务流程。

from _bootstrap import configure_test_env  # 导入依赖模块或业务对象，供后续代码使用。

configure_test_env() # 调用这行代码对应的处理能力，推进当前业务流程。

import app.services.sync as sync  # noqa: E402
import app.services.external_wind_archive as external_wind_archive  # noqa: E402
import app.services.newsnow as newsnow  # noqa: E402
from app import config as app_config  # noqa: E402
from app.main import app  # noqa: E402
from app.models.tables import SyncLog  # noqa: E402
from app.database import engine  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlmodel import Session, delete  # noqa: E402


async def _noop(*args, **kwargs):  # 定义 _noop 函数，把这段可复用处理逻辑集中封装。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


sync.startup_backfill = _noop # 执行当前语句，完成该位置对应的数据处理或流程控制。
sync.daily_sync_loop = _noop # 执行当前语句，完成该位置对应的数据处理或流程控制。
sync.intraday_sync_loop = _noop # 执行当前语句，完成该位置对应的数据处理或流程控制。
external_wind_archive.external_wind_sync_loop = _noop # 执行当前语句，完成该位置对应的数据处理或流程控制。
newsnow.newsnow_cache_loop = _noop # 执行当前语句，完成该位置对应的数据处理或流程控制。


class AdminManagementTests(unittest.TestCase):  # 定义 AdminManagementTests 类，用来描述数据模型、配置或业务对象。
    def setUp(self) -> None:  # 定义 setUp 函数，把这段可复用处理逻辑集中封装。
        self._old_mode = app_config.ADMIN_AUTH_MODE # 执行当前语句，完成该位置对应的数据处理或流程控制。
        self._old_token = app_config.ADMIN_TOKEN # 执行当前语句，完成该位置对应的数据处理或流程控制。
        app_config.ADMIN_AUTH_MODE = "dual" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        app_config.ADMIN_TOKEN = "unit-test-token" # 执行当前语句，完成该位置对应的数据处理或流程控制。

    def tearDown(self) -> None:  # 定义 tearDown 函数，把这段可复用处理逻辑集中封装。
        app_config.ADMIN_AUTH_MODE = self._old_mode # 执行当前语句，完成该位置对应的数据处理或流程控制。
        app_config.ADMIN_TOKEN = self._old_token # 执行当前语句，完成该位置对应的数据处理或流程控制。

    def test_post_sync_respects_missing_only_flag(self):  # 定义 test_post_sync_respects_missing_only_flag 函数，把这段可复用处理逻辑集中封装。
        with patch("app.services.sync.run_daily_sync") as mock_run_sync: # 打开上下文资源，并在代码块结束后自动清理。
            mock_run_sync.return_value = {"limitup": "success:1"} # 执行当前语句，完成该位置对应的数据处理或流程控制。
            with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
                resp = client.post( # 设置 resp，保存后续处理需要使用的值。
                    "/api/admin/sync", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    params={"date": "2026-03-10", "missingOnly": False}, # 设置 params，保存后续处理需要使用的值。
                    headers={"Authorization": "Bearer unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
                )

        self.assertEqual(resp.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(resp.json()["data"]["limitup"], "success:1")  # 执行测试断言，验证实际结果是否符合预期。
        mock_run_sync.assert_called_once_with("2026-03-10", missing_only=False)  # 执行测试断言，验证实际结果是否符合预期。

    def test_get_sync_logs_returns_recent_rows(self):  # 定义 test_get_sync_logs_returns_recent_rows 函数，把这段可复用处理逻辑集中封装。
        inserted_id = None # 设置 inserted_id，保存后续处理需要使用的值。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
                row = SyncLog( # 设置 row，保存后续处理需要使用的值。
                    date="2026-03-10", # 设置 date，保存后续处理需要使用的值。
                    timestamp="2026-03-10 09:30:00", # 设置 timestamp，保存后续处理需要使用的值。
                    results=json.dumps( # 设置 results，保存后续处理需要使用的值。
                        {
                            "limitup": "success:5", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "market": "failed:boom", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        },
                        ensure_ascii=False, # 设置 ensure_ascii，保存后续处理需要使用的值。
                    ),
                    success_count=1, # 设置 success_count，保存后续处理需要使用的值。
                    total_count=2, # 设置 total_count，保存后续处理需要使用的值。
                )
                session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。
                session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
                session.refresh(row) # 调用这行代码对应的处理能力，推进当前业务流程。
                inserted_id = row.id # 设置 inserted_id，保存后续处理需要使用的值。

            with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
                resp = client.get( # 设置 resp，保存后续处理需要使用的值。
                    "/api/admin/sync-logs", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    params={"limit": 1}, # 设置 params，保存后续处理需要使用的值。
                    headers={"Authorization": "Bearer unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
                )

            self.assertEqual(resp.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
            payload = resp.json()["data"] # 设置 payload，保存后续处理需要使用的值。
            self.assertEqual(payload["limit"], 1)  # 执行测试断言，验证实际结果是否符合预期。
            self.assertEqual(len(payload["items"]), 1)  # 执行测试断言，验证实际结果是否符合预期。
            item = payload["items"][0] # 设置 item，保存后续处理需要使用的值。
            self.assertEqual(item["date"], "2026-03-10")  # 执行测试断言，验证实际结果是否符合预期。
            self.assertFalse(item["complete"])  # 执行测试断言，验证实际结果是否符合预期。
            self.assertIn("market", item["failedSteps"])  # 执行测试断言，验证实际结果是否符合预期。
            self.assertEqual(item["results"]["limitup"], "success:5")  # 执行测试断言，验证实际结果是否符合预期。
        finally:  # 无论成功还是失败都执行这里的收尾逻辑。
            if inserted_id is not None:  # 判断 inserted_id is not None，决定是否进入这个处理分支。
                with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
                    session.exec(delete(SyncLog).where(SyncLog.id == inserted_id))  # 执行数据库查询，读取后续接口或计算需要的数据。
                    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

    def test_get_cache_status_returns_required_tables(self):  # 定义 test_get_cache_status_returns_required_tables 函数，把这段可复用处理逻辑集中封装。
        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            resp = client.get( # 设置 resp，保存后续处理需要使用的值。
                "/api/admin/cache-status", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers={"Authorization": "Bearer unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
            )

        self.assertEqual(resp.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
        payload = resp.json()["data"] # 设置 payload，保存后续处理需要使用的值。
        names = {item["name"] for item in payload["items"]} # 设置 names，保存后续处理需要使用的值。
        expected_names = { # 设置 expected_names，保存后续处理需要使用的值。
            "newsNowCache", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "externalWindSnapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "chartSnapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "auctionSnapshotCache", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "intradaySnapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "stockDiagnosisCache", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "stockThemeAnalysisCache", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
        self.assertTrue(expected_names.issubset(names))  # 执行测试断言，验证实际结果是否符合预期。
        for item in payload["items"]:  # 遍历数据集合，逐项执行同一套处理逻辑。
            self.assertIn("table", item)  # 执行测试断言，验证实际结果是否符合预期。
            self.assertIn("count", item)  # 执行测试断言，验证实际结果是否符合预期。
            self.assertIsInstance(item["latest"], dict)  # 执行测试断言，验证实际结果是否符合预期。

    def test_get_status_includes_sync_backlog(self):  # 定义 test_get_status_includes_sync_backlog 函数，把这段可复用处理逻辑集中封装。
        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            resp = client.get( # 设置 resp，保存后续处理需要使用的值。
                "/api/admin/status", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers={"Authorization": "Bearer unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
            )

        self.assertEqual(resp.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
        payload = resp.json()["data"] # 设置 payload，保存后续处理需要使用的值。
        self.assertIn("syncBacklog", payload)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("missingTradeDays", payload["syncBacklog"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertIn("missingDates", payload["syncBacklog"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertGreaterEqual(payload["syncBacklog"]["trackedStartDate"], "2026-03-01")  # 执行测试断言，验证实际结果是否符合预期。

    def test_post_sync_batch_starts_background_job(self):  # 定义 test_post_sync_batch_starts_background_job 函数，把这段可复用处理逻辑集中封装。
        with ( # 打开上下文资源，并在代码块结束后自动清理。
            patch( # 调用这行代码对应的处理能力，推进当前业务流程。
                "app.routers.admin._build_sync_backlog", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                return_value={ # 返回计算或组装后的结果，交给调用方继续使用。
                    "trackedStartDate": "2026-03-10", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "targetEndDate": "2026-03-21", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "trackedTradeDays": 3, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "syncedTradeDays": 1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "missingTradeDays": 2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "missingDates": ["2026-03-17", "2026-03-18"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                },
            ),
            patch("app.services.sync.is_sync_task_running", return_value=False), # 调用这行代码对应的处理能力，推进当前业务流程。
            patch("app.services.sync.start_background_batch_sync", return_value=True) as mock_start_batch_sync, # 调用这行代码对应的处理能力，推进当前业务流程。
            patch( # 调用这行代码对应的处理能力，推进当前业务流程。
                "app.services.sync.get_sync_runtime_status", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                return_value={ # 返回计算或组装后的结果，交给调用方继续使用。
                    "running": True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "source": "manual_batch", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "mode": "missing_only", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "message": "manual_batch started", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "currentDate": None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "currentDateIndex": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "totalDates": 2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "completedDates": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "pendingDates": ["2026-03-17", "2026-03-18"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "currentStep": None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "currentStepIndex": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "completedSteps": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "totalSteps": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "startedAt": "2026-03-30 17:00:00", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "updatedAt": "2026-03-30 17:00:00", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "lastError": None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                },
            ),
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
                resp = client.post( # 设置 resp，保存后续处理需要使用的值。
                    "/api/admin/sync-batch", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    headers={"Authorization": "Bearer unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
                )

        self.assertEqual(resp.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
        payload = resp.json()["data"] # 设置 payload，保存后续处理需要使用的值。
        self.assertTrue(payload["started"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertTrue(payload["running"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["targetDates"], 2)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["completedDates"], 0)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["failedDates"], 0)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["remainingMissingCount"], 2)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["remainingMissingDates"], ["2026-03-17", "2026-03-18"])  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["items"], [])  # 执行测试断言，验证实际结果是否符合预期。
        mock_start_batch_sync.assert_called_once_with(  # 执行测试断言，验证实际结果是否符合预期。
            ["2026-03-17", "2026-03-18"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            missing_only=True, # 设置 missing_only，保存后续处理需要使用的值。
        )

    def test_get_external_wind_status_returns_missing_sections(self):  # 定义 test_get_external_wind_status_returns_missing_sections 函数，把这段可复用处理逻辑集中封装。
        with patch( # 打开上下文资源，并在代码块结束后自动清理。
            "app.services.external_wind_archive.inspect_external_wind_status", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            new_callable=AsyncMock, # 设置 new_callable，保存后续处理需要使用的值。
        ) as mock_status: # 执行当前语句，完成该位置对应的数据处理或流程控制。
            mock_status.return_value = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "target_trade_date": "2026-03-23", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "latest_expected_trade_date": "2026-03-23", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "us_trade_date": "2026-03-20", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "snapshot_present": True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "stale_snapshot": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "finalized": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "complete": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "archive_state": "collecting", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "missing_sections": ["fx"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "missing_section_count": 1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "as_of": "2026-03-22 00:07:15", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "updated_at": "2026-03-22 00:07:15", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "final_sync_at": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "analysis_trigger": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
            with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
                resp = client.get( # 设置 resp，保存后续处理需要使用的值。
                    "/api/admin/external-wind/status", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    headers={"Authorization": "Bearer unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
                )

        self.assertEqual(resp.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
        payload = resp.json()["data"] # 设置 payload，保存后续处理需要使用的值。
        self.assertEqual(payload["targetTradeDate"], "2026-03-23")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["archiveState"], "collecting")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["missingSections"], ["fx"])  # 执行测试断言，验证实际结果是否符合预期。
        mock_status.assert_awaited_once_with(requested_date=None)  # 执行测试断言，验证实际结果是否符合预期。

    def test_post_external_wind_sync_runs_manual_refresh(self):  # 定义 test_post_external_wind_sync_runs_manual_refresh 函数，把这段可复用处理逻辑集中封装。
        with patch( # 打开上下文资源，并在代码块结束后自动清理。
            "app.services.external_wind_archive.manual_refresh_external_wind", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            new_callable=AsyncMock, # 设置 new_callable，保存后续处理需要使用的值。
        ) as mock_refresh: # 执行当前语句，完成该位置对应的数据处理或流程控制。
            mock_refresh.return_value = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "target_trade_date": "2026-03-23", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "latest_expected_trade_date": "2026-03-23", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "us_trade_date": "2026-03-20", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "snapshot_present": True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "stale_snapshot": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "finalized": True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "complete": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "archive_state": "completed", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "missing_sections": ["fx"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "missing_section_count": 1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "as_of": "2026-03-22 00:15:00", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "updated_at": "2026-03-22 00:16:00", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "final_sync_at": "2026-03-22 00:16:00", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "analysis_trigger": "manual_refresh", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
            with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
                resp = client.post( # 设置 resp，保存后续处理需要使用的值。
                    "/api/admin/external-wind/sync", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    params={"date": "2026-03-23"}, # 设置 params，保存后续处理需要使用的值。
                    headers={"Authorization": "Bearer unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
                )

        self.assertEqual(resp.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
        payload = resp.json()["data"] # 设置 payload，保存后续处理需要使用的值。
        self.assertEqual(payload["targetTradeDate"], "2026-03-23")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["analysisTrigger"], "manual_refresh")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["missingSectionCount"], 1)  # 执行测试断言，验证实际结果是否符合预期。
        mock_refresh.assert_awaited_once_with(requested_date="2026-03-23")  # 执行测试断言，验证实际结果是否符合预期。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    unittest.main() # 调用这行代码对应的处理能力，推进当前业务流程。
