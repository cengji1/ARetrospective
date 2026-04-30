"""
文件说明：test_newsnow_api 自动化测试。
作用：验证对应接口、服务或工具函数的行为，防止后端改动破坏既有业务逻辑。
"""

from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
import unittest  # 导入依赖模块或业务对象，供后续代码使用。
from unittest.mock import AsyncMock, patch  # 导入依赖模块或业务对象，供后续代码使用。

sys.path.insert(0, str(Path(__file__).resolve().parent)) # 调用这行代码对应的处理能力，推进当前业务流程。

from _bootstrap import configure_test_env  # 导入依赖模块或业务对象，供后续代码使用。

configure_test_env() # 调用这行代码对应的处理能力，推进当前业务流程。

import app.services.sync as sync  # noqa: E402
import app.services.external_wind_archive as external_wind_archive  # noqa: E402
from app.main import app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


async def _noop(*args, **kwargs):  # 定义 _noop 函数，把这段可复用处理逻辑集中封装。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


sync.startup_backfill = _noop # 执行当前语句，完成该位置对应的数据处理或流程控制。
sync.daily_sync_loop = _noop # 执行当前语句，完成该位置对应的数据处理或流程控制。
sync.intraday_sync_loop = _noop # 执行当前语句，完成该位置对应的数据处理或流程控制。
external_wind_archive.external_wind_sync_loop = _noop # 执行当前语句，完成该位置对应的数据处理或流程控制。


class NewsNowApiTests(unittest.TestCase):  # 定义 NewsNowApiTests 类，用来描述数据模型、配置或业务对象。
    @patch("app.routers.newsnow.list_sources") # 给下面的函数或类添加框架约定的额外能力。
    def test_sources_route(self, mock_list_sources):  # 定义 test_sources_route 函数，把这段可复用处理逻辑集中封装。
        mock_list_sources.return_value = [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {
                "id": "cls-telegraph", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "name": "CLS", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "title": "Telegraph", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "column": "finance", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "type": "realtime", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "home": "https://www.cls.cn", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "color": "red", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "interval": 300000, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        ]

        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            resp = client.get("/api/newsnow/sources", params={"column": "finance"}) # 设置 resp，保存后续处理需要使用的值。

        self.assertEqual(resp.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
        body = resp.json() # 设置 body，保存后续处理需要使用的值。
        self.assertEqual(body["code"], 0)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(len(body["data"]), 1)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(body["data"][0]["id"], "cls-telegraph")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(body["data"][0]["column"], "finance")  # 执行测试断言，验证实际结果是否符合预期。

    @patch("app.routers.newsnow.fetch_feed", new_callable=AsyncMock) # 给下面的函数或类添加框架约定的额外能力。
    def test_feed_route(self, mock_fetch_feed):  # 定义 test_feed_route 函数，把这段可复用处理逻辑集中封装。
        mock_fetch_feed.return_value = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "source": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "id": "cls-telegraph", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "name": "CLS", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "title": "Telegraph", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "column": "finance", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "type": "realtime", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "home": "https://www.cls.cn", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "color": "red", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "interval": 300000, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
            "updated_time": 1770788614845, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "items": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {
                    "id": "2286922", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "title": "sample", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "url": "https://www.cls.cn/detail/2286922", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "mobile_url": "https://m.cls.cn/detail/2286922", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "pub_date": 1770788424000, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "source_id": "cls-telegraph", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "source_name": "CLS", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "source_title": "Telegraph", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            ],
        }

        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            resp = client.get( # 设置 resp，保存后续处理需要使用的值。
                "/api/newsnow/feed", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                params={"sourceId": "cls-telegraph", "count": 10}, # 设置 params，保存后续处理需要使用的值。
            )

        self.assertEqual(resp.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
        body = resp.json() # 设置 body，保存后续处理需要使用的值。
        self.assertEqual(body["code"], 0)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(body["data"]["source"]["id"], "cls-telegraph")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(body["data"]["updatedTime"], 1770788614845)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(body["data"]["items"][0]["sourceId"], "cls-telegraph")  # 执行测试断言，验证实际结果是否符合预期。

    @patch("app.routers.newsnow.fetch_home_feed", new_callable=AsyncMock) # 给下面的函数或类添加框架约定的额外能力。
    def test_home_feed_route(self, mock_fetch_home_feed):  # 定义 test_home_feed_route 函数，把这段可复用处理逻辑集中封装。
        mock_fetch_home_feed.return_value = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "source": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "id": "cls-telegraph", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "name": "CLS", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "title": "Telegraph", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "column": "finance", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "type": "realtime", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "home": "https://www.cls.cn", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "color": "red", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "interval": 300000, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
            "updated_time": 1770788614845, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "items": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {
                    "id": "2286922", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "title": "sample", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "url": "https://www.cls.cn/detail/2286922", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "mobile_url": "https://m.cls.cn/detail/2286922", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "pub_date": 1770788424000, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "source_id": "cls-telegraph", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "source_name": "CLS", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "source_title": "Telegraph", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            ],
        }

        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            resp = client.get( # 设置 resp，保存后续处理需要使用的值。
                "/api/newsnow/home-feed", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                params={"column": "finance", "count": 10}, # 设置 params，保存后续处理需要使用的值。
            )

        self.assertEqual(resp.status_code, 200)  # 执行测试断言，验证实际结果是否符合预期。
        body = resp.json() # 设置 body，保存后续处理需要使用的值。
        self.assertEqual(body["code"], 0)  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(body["data"]["source"]["id"], "cls-telegraph")  # 执行测试断言，验证实际结果是否符合预期。
        self.assertEqual(body["data"]["items"][0]["title"], "sample")  # 执行测试断言，验证实际结果是否符合预期。

    @patch("app.routers.newsnow.fetch_feed", new_callable=AsyncMock) # 给下面的函数或类添加框架约定的额外能力。
    def test_feed_unknown_source(self, mock_fetch_feed):  # 定义 test_feed_unknown_source 函数，把这段可复用处理逻辑集中封装。
        mock_fetch_feed.side_effect = LookupError("Unknown sourceId: bad") # 调用这行代码对应的处理能力，推进当前业务流程。
        with TestClient(app) as client: # 打开上下文资源，并在代码块结束后自动清理。
            resp = client.get( # 设置 resp，保存后续处理需要使用的值。
                "/api/newsnow/feed", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                params={"sourceId": "bad", "count": 10}, # 设置 params，保存后续处理需要使用的值。
            )
        self.assertEqual(resp.status_code, 404)  # 执行测试断言，验证实际结果是否符合预期。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    unittest.main() # 调用这行代码对应的处理能力，推进当前业务流程。
