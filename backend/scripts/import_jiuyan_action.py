"""
文件说明：韭研行动图谱导入脚本。
作用：用于离线初始化、回填、导入、清理或排查数据，不属于前端页面运行代码。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import argparse  # 导入依赖模块或业务对象，供后续代码使用。
import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
import sqlite3  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。

ROOT_DIR = Path(__file__).resolve().parents[2] # 设置 ROOT_DIR，保存后续处理需要使用的值。
BACKEND_DIR = ROOT_DIR / "backend" # 设置 BACKEND_DIR，保存后续处理需要使用的值。
if str(BACKEND_DIR) not in sys.path:  # 判断 str(BACKEND_DIR) not in sys.path，决定是否进入这个处理分支。
    sys.path.insert(0, str(BACKEND_DIR)) # 调用这行代码对应的处理能力，推进当前业务流程。

from sqlmodel import SQLModel  # noqa: E402

from app.collectors.jiuyan_action import collect_jiuyan_action_data  # noqa: E402
from app.database import engine, migrate_legacy_jiuyan_action_tables  # noqa: E402
from app.models import tables as _tables  # noqa: F401,E402
from app.models.tables import JiuyanActionSnapshot  # noqa: E402


def _parse_args() -> argparse.Namespace:  # 定义 _parse_args 函数，把这段可复用处理逻辑集中封装。
    parser = argparse.ArgumentParser(description="Import Jiuyan action data for one date") # 设置 parser，保存后续处理需要使用的值。
    parser.add_argument("--date", required=True, help="Trade date in YYYY-MM-DD format") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument( # 调用这行代码对应的处理能力，推进当前业务流程。
        "--preview-stocks", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        type=int, # 设置 type，保存后续处理需要使用的值。
        default=2, # 设置 default，保存后续处理需要使用的值。
        help="Show first N stocks for each preview board", # 设置 help，保存后续处理需要使用的值。
    )
    parser.add_argument( # 调用这行代码对应的处理能力，推进当前业务流程。
        "--preview-boards", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        type=int, # 设置 type，保存后续处理需要使用的值。
        default=5, # 设置 default，保存后续处理需要使用的值。
        help="Show first N boards after import", # 设置 help，保存后续处理需要使用的值。
    )
    return parser.parse_args()  # 返回当前函数的处理结果或页面要渲染的结构。


def _print_preview(db_path: Path, *, date: str, preview_boards: int, preview_stocks: int) -> None:  # 定义 _print_preview 函数，把这段可复用处理逻辑集中封装。
    conn = sqlite3.connect(db_path) # 设置 conn，保存后续处理需要使用的值。
    conn.row_factory = sqlite3.Row # 执行当前语句，完成该位置对应的数据处理或流程控制。
    cur = conn.cursor() # 设置 cur，保存后续处理需要使用的值。

    snapshot = cur.execute( # 设置 snapshot，保存后续处理需要使用的值。
        """
        SELECT date, source_url, board_count, stock_count, fetched_at # 执行当前语句，完成该位置对应的数据处理或流程控制。
        FROM jiuyan_action_snapshot # 执行当前语句，完成该位置对应的数据处理或流程控制。
        WHERE date = ? # 执行当前语句，完成该位置对应的数据处理或流程控制。
        """,
        (date,), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ).fetchone() # 调用这行代码对应的处理能力，推进当前业务流程。
    if snapshot is None:  # 判断 snapshot is None，决定是否进入这个处理分支。
        print(f"no snapshot found for {date}") # 调用这行代码对应的处理能力，推进当前业务流程。
        conn.close() # 调用这行代码对应的处理能力，推进当前业务流程。
        return # 返回计算或组装后的结果，交给调用方继续使用。

    print( # 调用这行代码对应的处理能力，推进当前业务流程。
        "snapshot:", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        json.dumps( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "date": snapshot["date"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "sourceUrl": snapshot["source_url"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "boardCount": snapshot["board_count"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "stockCount": snapshot["stock_count"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "fetchedAt": snapshot["fetched_at"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
            ensure_ascii=False, # 设置 ensure_ascii，保存后续处理需要使用的值。
        ),
    )

    boards = cur.execute( # 设置 boards，保存后续处理需要使用的值。
        """
        SELECT board_order, name, stock_count, topic_reason # 执行当前语句，完成该位置对应的数据处理或流程控制。
        FROM jiuyan_action_board # 执行当前语句，完成该位置对应的数据处理或流程控制。
        WHERE date = ? # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ORDER BY board_order # 执行当前语句，完成该位置对应的数据处理或流程控制。
        LIMIT ? # 执行当前语句，完成该位置对应的数据处理或流程控制。
        """,
        (date, preview_boards), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ).fetchall() # 调用这行代码对应的处理能力，推进当前业务流程。
    for board in boards:  # 遍历数据集合，逐项执行同一套处理逻辑。
        print( # 调用这行代码对应的处理能力，推进当前业务流程。
            "board:", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            json.dumps( # 调用这行代码对应的处理能力，推进当前业务流程。
                {
                    "boardOrder": board["board_order"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "name": board["name"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "stockCount": board["stock_count"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "topicReason": board["topic_reason"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                },
                ensure_ascii=False, # 设置 ensure_ascii，保存后续处理需要使用的值。
            ),
        )
        stocks = cur.execute( # 设置 stocks，保存后续处理需要使用的值。
            """
            SELECT stock_order, code, name, latest_price, board_hint, pct_change, limit_time, analysis_title # 执行当前语句，完成该位置对应的数据处理或流程控制。
        FROM jiuyan_action_stock # 执行当前语句，完成该位置对应的数据处理或流程控制。
            WHERE date = ? AND board_order = ? # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ORDER BY stock_order # 执行当前语句，完成该位置对应的数据处理或流程控制。
            LIMIT ? # 执行当前语句，完成该位置对应的数据处理或流程控制。
            """,
            (date, board["board_order"], preview_stocks), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ).fetchall() # 调用这行代码对应的处理能力，推进当前业务流程。
        for stock in stocks:  # 遍历数据集合，逐项执行同一套处理逻辑。
            print( # 调用这行代码对应的处理能力，推进当前业务流程。
                "  stock:", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                json.dumps( # 调用这行代码对应的处理能力，推进当前业务流程。
                    {
                        "stockOrder": stock["stock_order"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "code": stock["code"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "name": stock["name"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "latestPrice": stock["latest_price"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "boardHint": stock["board_hint"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "pctChange": stock["pct_change"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "limitTime": stock["limit_time"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        "analysisTitle": stock["analysis_title"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    },
                    ensure_ascii=False, # 设置 ensure_ascii，保存后续处理需要使用的值。
                ),
            )

    conn.close() # 调用这行代码对应的处理能力，推进当前业务流程。


async def _run() -> int:  # 定义 _run 函数，把这段可复用处理逻辑集中封装。
    args = _parse_args() # 设置 args，保存后续处理需要使用的值。
    migrate_legacy_jiuyan_action_tables() # 调用这行代码对应的处理能力，推进当前业务流程。
    SQLModel.metadata.create_all(engine) # 调用这行代码对应的处理能力，推进当前业务流程。
    imported = await collect_jiuyan_action_data(args.date) # 设置 imported，保存后续处理需要使用的值。
    print(f"imported_stocks={imported}") # 调用这行代码对应的处理能力，推进当前业务流程。
    db_path = Path(engine.url.database or "") # 设置 db_path，保存后续处理需要使用的值。
    _print_preview( # 调用这行代码对应的处理能力，推进当前业务流程。
        db_path, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        date=args.date, # 设置 date，保存后续处理需要使用的值。
        preview_boards=max(1, args.preview_boards), # 设置 preview_boards，保存后续处理需要使用的值。
        preview_stocks=max(1, args.preview_stocks), # 设置 preview_stocks，保存后续处理需要使用的值。
    )
    return 0  # 返回当前函数的处理结果或页面要渲染的结构。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    raise SystemExit(asyncio.run(_run()))  # 主动抛出异常，中止当前流程并把错误交给上层处理。
