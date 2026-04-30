"""
文件说明：韭研登录态保存脚本。
作用：用于离线初始化、回填、导入、清理或排查数据，不属于前端页面运行代码。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import argparse  # 导入依赖模块或业务对象，供后续代码使用。
import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。

ROOT_DIR = Path(__file__).resolve().parents[2] # 设置 ROOT_DIR，保存后续处理需要使用的值。
BACKEND_DIR = ROOT_DIR / "backend" # 设置 BACKEND_DIR，保存后续处理需要使用的值。
if str(BACKEND_DIR) not in sys.path:  # 判断 str(BACKEND_DIR) not in sys.path，决定是否进入这个处理分支。
    sys.path.insert(0, str(BACKEND_DIR)) # 调用这行代码对应的处理能力，推进当前业务流程。

from playwright.async_api import async_playwright  # noqa: E402

from app.collectors.jiuyan_action import (  # noqa: E402
    _probe_action_api_auth, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _resolve_browser_path, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)


def _parse_args() -> argparse.Namespace:  # 定义 _parse_args 函数，把这段可复用处理逻辑集中封装。
    parser = argparse.ArgumentParser( # 设置 parser，保存后续处理需要使用的值。
        description="Capture a logged-in Jiuyan browser storage state for the collector" # 设置 description，保存后续处理需要使用的值。
    )
    parser.add_argument( # 调用这行代码对应的处理能力，推进当前业务流程。
        "--out", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        default=str(BACKEND_DIR / "data" / "jiuyan_storage_state.json"), # 设置 default，保存后续处理需要使用的值。
        help="Where to save the Playwright storage-state JSON", # 设置 help，保存后续处理需要使用的值。
    )
    parser.add_argument( # 调用这行代码对应的处理能力，推进当前业务流程。
        "--url", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        default="https://www.jiuyangongshe.com/", # 设置 default，保存后续处理需要使用的值。
        help="Landing page to open before manual login", # 设置 help，保存后续处理需要使用的值。
    )
    return parser.parse_args()  # 返回当前函数的处理结果或页面要渲染的结构。


async def _run() -> int:  # 定义 _run 函数，把这段可复用处理逻辑集中封装。
    args = _parse_args() # 设置 args，保存后续处理需要使用的值。
    output_path = Path(args.out).resolve() # 设置 output_path，保存后续处理需要使用的值。
    output_path.parent.mkdir(parents=True, exist_ok=True) # 调用这行代码对应的处理能力，推进当前业务流程。

    async with async_playwright() as playwright: # 调用这行代码对应的处理能力，推进当前业务流程。
        browser = await playwright.chromium.launch( # 设置 browser，保存后续处理需要使用的值。
            headless=False, # 设置 headless，保存后续处理需要使用的值。
            executable_path=_resolve_browser_path(), # 设置 executable_path，保存后续处理需要使用的值。
            args=["--disable-blink-features=AutomationControlled"], # 设置 args，保存后续处理需要使用的值。
        )
        context = await browser.new_context( # 设置 context，保存后续处理需要使用的值。
            locale="zh-CN", # 设置 locale，保存后续处理需要使用的值。
            viewport={"width": 1440, "height": 1000}, # 设置 viewport，保存后续处理需要使用的值。
        )
        page = await context.new_page() # 设置 page，保存后续处理需要使用的值。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            await page.goto(args.url, wait_until="domcontentloaded", timeout=60_000)  # 等待异步任务完成，再继续执行后面的逻辑。
            print("请在打开的浏览器里完成韭研公社登录。完成后回到终端按回车保存登录态。") # 调用这行代码对应的处理能力，推进当前业务流程。
            input() # 调用这行代码对应的处理能力，推进当前业务流程。
            cookies = await context.cookies( # 设置 cookies，保存后续处理需要使用的值。
                [
                    "https://www.jiuyangongshe.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "https://app.jiuyangongshe.com", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                ]
            )
            jiuyan_cookies = [ # 设置 jiuyan_cookies，保存后续处理需要使用的值。
                cookie # 执行当前语句，完成该位置对应的数据处理或流程控制。
                for cookie in cookies  # 遍历数据集合，逐项执行同一套处理逻辑。
                if "jiuyangongshe.com" in str(cookie.get("domain") or "")  # 判断 "jiuyangongshe.com" in str(cookie.get("domain") or "")，决定是否进入这个处理分支。
            ]
            if not jiuyan_cookies:  # 判断 not jiuyan_cookies，决定是否进入这个处理分支。
                raise RuntimeError("未检测到韭研公社登录 cookie，请确认已完成登录")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
            auth_error = await _probe_action_api_auth( # 设置 auth_error，保存后续处理需要使用的值。
                context, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                date=datetime.now().strftime("%Y-%m-%d"), # 设置 date，保存后续处理需要使用的值。
            )
            if auth_error:  # 判断 auth_error，决定是否进入这个处理分支。
                raise RuntimeError(f"韭研登录态校验失败: {auth_error}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
            await context.storage_state(path=str(output_path))  # 等待异步任务完成，再继续执行后面的逻辑。
            print(f"saved_storage_state={output_path}") # 调用这行代码对应的处理能力，推进当前业务流程。
            if output_path == (BACKEND_DIR / "data" / "jiuyan_storage_state.json").resolve():  # 判断 output_path == (BACKEND_DIR / "data" / "jiuyan_storage_state.json").resolve()，决定是否进入这个处理分支。
                print("collector_default_path_ready=true") # 调用这行代码对应的处理能力，推进当前业务流程。
        finally:  # 无论成功还是失败都执行这里的收尾逻辑。
            await context.close()  # 等待异步任务完成，再继续执行后面的逻辑。
            await browser.close()  # 等待异步任务完成，再继续执行后面的逻辑。

    return 0  # 返回当前函数的处理结果或页面要渲染的结构。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    raise SystemExit(asyncio.run(_run()))  # 主动抛出异常，中止当前流程并把错误交给上层处理。
