"""
文件说明：test_admin_auth 自动化测试。
作用：验证对应接口、服务或工具函数的行为，防止后端改动破坏既有业务逻辑。
"""

from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
import unittest  # 导入依赖模块或业务对象，供后续代码使用。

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


class AdminAuthTests(unittest.TestCase):  # 定义 AdminAuthTests 类，用来描述数据模型、配置或业务对象。
    def setUp(self) -> None:  # 定义 setUp 函数，把这段可复用处理逻辑集中封装。
        self._old_mode = app_config.ADMIN_AUTH_MODE # 执行当前语句，完成该位置对应的数据处理或流程控制。
        self._old_token = app_config.ADMIN_TOKEN # 执行当前语句，完成该位置对应的数据处理或流程控制。
        self._old_enforce_ip = app_config.ADMIN_ENFORCE_IP # 执行当前语句，完成该位置对应的数据处理或流程控制。
        app_config.ADMIN_TOKEN = "unit-test-token" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        app_config.ADMIN_ENFORCE_IP = False # 执行当前语句，完成该位置对应的数据处理或流程控制。

    def tearDown(self) -> None:  # 定义 tearDown 函数，把这段可复用处理逻辑集中封装。
        app_config.ADMIN_AUTH_MODE = self._old_mode # 执行当前语句，完成该位置对应的数据处理或流程控制。
        app_config.ADMIN_TOKEN = self._old_token # 执行当前语句，完成该位置对应的数据处理或流程控制。
        app_config.ADMIN_ENFORCE_IP = self._old_enforce_ip # 执行当前语句，完成该位置对应的数据处理或流程控制。

    def test_admin_requires_token(self):  # 定义 test_admin_requires_token 函数，把这段可复用处理逻辑集中封装。
        app_config.ADMIN_AUTH_MODE = "dual" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            resp = client.get("/api/admin/status") # 设置 resp，保存后续处理需要使用的值。
            self.assertEqual(resp.status_code, 401)  # 执行测试断言，验证实际结果是否符合预期。

    def test_admin_rejects_wrong_token(self):  # 定义 test_admin_rejects_wrong_token 函数，把这段可复用处理逻辑集中封装。
        app_config.ADMIN_AUTH_MODE = "dual" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            resp = client.get("/api/admin/status", headers={"X-Admin-Token": "wrong"}) # 设置 resp，保存后续处理需要使用的值。
            self.assertEqual(resp.status_code, 401)  # 执行测试断言，验证实际结果是否符合预期。

    def test_dual_mode_accepts_legacy_and_bearer(self):  # 定义 test_dual_mode_accepts_legacy_and_bearer 函数，把这段可复用处理逻辑集中封装。
        app_config.ADMIN_AUTH_MODE = "dual" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            legacy = client.get( # 设置 legacy，保存后续处理需要使用的值。
                "/api/admin/status", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers={"X-Admin-Token": "unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
            )
            bearer = client.get( # 设置 bearer，保存后续处理需要使用的值。
                "/api/admin/status", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers={"Authorization": "Bearer unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
            )
            self.assertEqual(legacy.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
            self.assertEqual(bearer.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。

    def test_bearer_mode_rejects_legacy_header(self):  # 定义 test_bearer_mode_rejects_legacy_header 函数，把这段可复用处理逻辑集中封装。
        app_config.ADMIN_AUTH_MODE = "bearer" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            legacy = client.get( # 设置 legacy，保存后续处理需要使用的值。
                "/api/admin/status", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers={"X-Admin-Token": "unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
            )
            bearer = client.get( # 设置 bearer，保存后续处理需要使用的值。
                "/api/admin/status", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers={"Authorization": "Bearer unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
            )
            self.assertEqual(legacy.status_code, 401)  # 执行测试断言，验证实际结果是否符合预期。
            self.assertEqual(bearer.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。

    def test_enforce_ip_rejects_non_localhost_client(self):  # 定义 test_enforce_ip_rejects_non_localhost_client 函数，把这段可复用处理逻辑集中封装。
        app_config.ADMIN_AUTH_MODE = "bearer" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        app_config.ADMIN_ENFORCE_IP = True # 执行当前语句，完成该位置对应的数据处理或流程控制。
        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            resp = client.get( # 设置 resp，保存后续处理需要使用的值。
                "/api/admin/status", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers={"Authorization": "Bearer unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
            )
            self.assertEqual(resp.status_code, 403)  # 执行测试断言，验证实际结果是否符合预期。

    def test_single_user_routes_require_token(self):  # 定义 test_single_user_routes_require_token 函数，把这段可复用处理逻辑集中封装。
        app_config.ADMIN_AUTH_MODE = "dual" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            denied_user = client.get("/api/user/watchlist") # 设置 denied_user，保存后续处理需要使用的值。
            denied_settings = client.get("/api/system/newsnow-settings") # 设置 denied_settings，保存后续处理需要使用的值。
            allowed_user = client.get( # 设置 allowed_user，保存后续处理需要使用的值。
                "/api/user/watchlist", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers={"Authorization": "Bearer unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
            )
            allowed_settings = client.get( # 设置 allowed_settings，保存后续处理需要使用的值。
                "/api/system/newsnow-settings", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers={"Authorization": "Bearer unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
            )
            self.assertEqual(denied_user.status_code, 401)  # 执行测试断言，验证实际结果是否符合预期。
            self.assertEqual(denied_settings.status_code, 401)  # 执行测试断言，验证实际结果是否符合预期。
            self.assertEqual(allowed_user.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
            self.assertEqual(allowed_settings.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    unittest.main() # 调用这行代码对应的处理能力，推进当前业务流程。
