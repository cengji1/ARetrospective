"""
文件说明：test_system_settings 自动化测试。
作用：验证对应接口、服务或工具函数的行为，防止后端改动破坏既有业务逻辑。
"""

from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
import unittest  # 导入依赖模块或业务对象，供后续代码使用。
from unittest.mock import patch  # 导入依赖模块或业务对象，供后续代码使用。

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


class SystemSettingsTests(unittest.TestCase):  # 定义 SystemSettingsTests 类，用来描述数据模型、配置或业务对象。
    def setUp(self) -> None:  # 定义 setUp 函数，把这段可复用处理逻辑集中封装。
        self._old_mode = app_config.ADMIN_AUTH_MODE # 执行当前语句，完成该位置对应的数据处理或流程控制。
        self._old_token = app_config.ADMIN_TOKEN # 执行当前语句，完成该位置对应的数据处理或流程控制。
        app_config.ADMIN_AUTH_MODE = "dual" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        app_config.ADMIN_TOKEN = "unit-test-token" # 执行当前语句，完成该位置对应的数据处理或流程控制。

    def tearDown(self) -> None:  # 定义 tearDown 函数，把这段可复用处理逻辑集中封装。
        app_config.ADMIN_AUTH_MODE = self._old_mode # 执行当前语句，完成该位置对应的数据处理或流程控制。
        app_config.ADMIN_TOKEN = self._old_token # 执行当前语句，完成该位置对应的数据处理或流程控制。

    @patch("app.routers.system.app_config.get_newsnow_settings") # 给下面的函数或类添加框架约定的额外能力。
    def test_get_newsnow_settings(self, mock_get_settings):  # 定义 test_get_newsnow_settings 函数，把这段可复用处理逻辑集中封装。
        mock_get_settings.return_value = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "base_url": "https://newsnow.busiyi.world", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "home_source_id": "cls-telegraph", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "source_whitelist": ["cls-telegraph", "wallstreetcn-quick"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            resp = client.get( # 设置 resp，保存后续处理需要使用的值。
                "/api/system/newsnow-settings", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers={"Authorization": "Bearer unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
            )
        self.assertEqual(resp.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
        payload = resp.json()["data"] # 设置 payload，保存后续处理需要使用的值。
        self.assertEqual(payload["baseUrl"], "https://newsnow.busiyi.world")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["homeSourceId"], "cls-telegraph")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["sourceWhitelist"][0], "cls-telegraph")  # 执行测试断言，验证实际结果是否符合预期。

    @patch("app.routers.system.app_config.update_newsnow_settings") # 给下面的函数或类添加框架约定的额外能力。
    def test_put_newsnow_settings(self, mock_update):  # 定义 test_put_newsnow_settings 函数，把这段可复用处理逻辑集中封装。
        mock_update.return_value = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "base_url": "https://newsnow.busiyi.world", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "home_source_id": "cls-telegraph", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "source_whitelist": ["cls-telegraph"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            resp = client.put( # 设置 resp，保存后续处理需要使用的值。
                "/api/system/newsnow-settings", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers={"Authorization": "Bearer unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
                json={ # 设置 json，保存后续处理需要使用的值。
                    "baseUrl": "https://newsnow.busiyi.world", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "homeSourceId": "cls-telegraph", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "sourceWhitelist": ["cls-telegraph"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                },
            )
        self.assertEqual(resp.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
        payload = resp.json()["data"] # 设置 payload，保存后续处理需要使用的值。
        self.assertEqual(payload["homeSourceId"], "cls-telegraph")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(payload["sourceWhitelist"], ["cls-telegraph"])  # 执行测试断言，验证实际结果是否符合预期。
        mock_update.assert_called_once_with(  # 执行测试断言，验证实际结果是否符合预期。
            base_url="https://newsnow.busiyi.world", # 设置 base_url，保存后续处理需要使用的值。
            home_source_id="cls-telegraph", # 设置 home_source_id，保存后续处理需要使用的值。
            source_whitelist=["cls-telegraph"], # 设置 source_whitelist，保存后续处理需要使用的值。
            persist=True, # 设置 persist，保存后续处理需要使用的值。
        )

    def test_put_newsnow_settings_rejects_too_many_items(self):  # 定义 test_put_newsnow_settings_rejects_too_many_items 函数，把这段可复用处理逻辑集中封装。
        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            resp = client.put( # 设置 resp，保存后续处理需要使用的值。
                "/api/system/newsnow-settings", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers={"Authorization": "Bearer unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
                json={ # 设置 json，保存后续处理需要使用的值。
                    "homeSourceId": "cls-telegraph", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "sourceWhitelist": [f"id_{i}" for i in range(201)], # 调用这行代码对应的处理能力，推进当前业务流程。
                },
            )
        self.assertEqual(resp.status_code, 400)  # 执行测试断言，验证实际结果是否符合预期。

    def test_put_newsnow_settings_rejects_invalid_base_url(self):  # 定义 test_put_newsnow_settings_rejects_invalid_base_url 函数，把这段可复用处理逻辑集中封装。
        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            resp = client.put( # 设置 resp，保存后续处理需要使用的值。
                "/api/system/newsnow-settings", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers={"Authorization": "Bearer unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
                json={ # 设置 json，保存后续处理需要使用的值。
                    "baseUrl": "ftp://example.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "homeSourceId": "cls-telegraph", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "sourceWhitelist": ["cls-telegraph"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                },
            )
        self.assertEqual(resp.status_code, 400)  # 执行测试断言，验证实际结果是否符合预期。

    def test_put_newsnow_settings_rejects_disallowed_host(self):  # 定义 test_put_newsnow_settings_rejects_disallowed_host 函数，把这段可复用处理逻辑集中封装。
        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            resp = client.put( # 设置 resp，保存后续处理需要使用的值。
                "/api/system/newsnow-settings", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                headers={"Authorization": "Bearer unit-test-token"}, # 设置 headers，保存后续处理需要使用的值。
                json={ # 设置 json，保存后续处理需要使用的值。
                    "baseUrl": "https://evil.example.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "homeSourceId": "cls-telegraph", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "sourceWhitelist": ["cls-telegraph"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                },
            )
        self.assertEqual(resp.status_code, 400)  # 执行测试断言，验证实际结果是否符合预期。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    unittest.main() # 调用这行代码对应的处理能力，推进当前业务流程。
