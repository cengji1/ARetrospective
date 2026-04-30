"""
文件说明：龙虎榜一致性标签回填脚本。
作用：用于离线初始化、回填、导入、清理或排查数据，不属于前端页面运行代码。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import argparse  # 导入依赖模块或业务对象，供后续代码使用。
import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import sqlite3  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。

ROOT_DIR = Path(__file__).resolve().parents[2] # 设置 ROOT_DIR，保存后续处理需要使用的值。
BACKEND_DIR = ROOT_DIR / "backend" # 设置 BACKEND_DIR，保存后续处理需要使用的值。
if str(BACKEND_DIR) not in sys.path:  # 判断 str(BACKEND_DIR) not in sys.path，决定是否进入这个处理分支。
    sys.path.insert(0, str(BACKEND_DIR)) # 调用这行代码对应的处理能力，推进当前业务流程。

from app.collectors.dragon import backfill_dragon_yz_tags  # noqa: E402
from app.config import DB_PATH  # noqa: E402

LEGACY_TAGS = ("机构", "游资", "北向", "散户", "量化") # 设置 LEGACY_TAGS，保存后续处理需要使用的值。


def _load_dates(  # 定义 _load_dates 函数，把这段可复用处理逻辑集中封装。
    db_path: Path, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    date: str | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    start: str | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    end: str | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    only_legacy: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max_dates: int | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    conn = sqlite3.connect(db_path) # 设置 conn，保存后续处理需要使用的值。
    cur = conn.cursor() # 设置 cur，保存后续处理需要使用的值。

    where: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    params: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if date:  # 判断 date，决定是否进入这个处理分支。
        where.append("dt.date = ?") # 调用这行代码对应的处理能力，推进当前业务流程。
        params.append(date) # 调用这行代码对应的处理能力，推进当前业务流程。
    else:  # 处理上一个条件不成立时的备用逻辑。
        if start:  # 判断 start，决定是否进入这个处理分支。
            where.append("dt.date >= ?") # 调用这行代码对应的处理能力，推进当前业务流程。
            params.append(start) # 调用这行代码对应的处理能力，推进当前业务流程。
        if end:  # 判断 end，决定是否进入这个处理分支。
            where.append("dt.date <= ?") # 调用这行代码对应的处理能力，推进当前业务流程。
            params.append(end) # 调用这行代码对应的处理能力，推进当前业务流程。

    if only_legacy:  # 判断 only_legacy，决定是否进入这个处理分支。
        placeholders = ",".join("?" for _ in LEGACY_TAGS) # 设置 placeholders，保存后续处理需要使用的值。
        where.append(f"(ifnull(ds.tag,'') = '' OR ifnull(ds.tag,'') IN ({placeholders}))") # 调用这行代码对应的处理能力，推进当前业务流程。
        params.extend(LEGACY_TAGS) # 调用这行代码对应的处理能力，推进当前业务流程。

    sql = """ # 设置 sql，保存后续处理需要使用的值。
    SELECT DISTINCT dt.date # 执行当前语句，完成该位置对应的数据处理或流程控制。
    FROM dragon_tiger dt # 执行当前语句，完成该位置对应的数据处理或流程控制。
    JOIN dragon_seats ds ON ds.dragon_id = dt.id # 执行当前语句，完成该位置对应的数据处理或流程控制。
    """
    if where: # 判断条件是否成立，从而选择要执行的分支逻辑。
        sql += " WHERE " + " AND ".join(where) # 调用这行代码对应的处理能力，推进当前业务流程。
    sql += " ORDER BY dt.date" # 执行当前语句，完成该位置对应的数据处理或流程控制。

    rows = [str(r[0]) for r in cur.execute(sql, params).fetchall()] # 设置 rows，保存后续处理需要使用的值。
    conn.close() # 调用这行代码对应的处理能力，推进当前业务流程。

    if max_dates and max_dates > 0: # 判断条件是否成立，从而选择要执行的分支逻辑。
        return rows[:max_dates] # 返回计算或组装后的结果，交给调用方继续使用。
    return rows # 返回计算或组装后的结果，交给调用方继续使用。


async def _run(dates: list[str], overwrite_all: bool) -> tuple[int, int]: # 定义 _run 函数，把这段处理逻辑封装成可复用入口。
    updated_dates = 0 # 设置 updated_dates，保存后续处理需要使用的值。
    updated_tags = 0 # 设置 updated_tags，保存后续处理需要使用的值。

    for date in dates: # 遍历集合中的每一项，逐条完成后续处理。
        changed = await backfill_dragon_yz_tags(date, overwrite_all=overwrite_all) # 设置 changed，保存后续处理需要使用的值。
        if changed > 0: # 判断条件是否成立，从而选择要执行的分支逻辑。
            updated_dates += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            updated_tags += changed # 执行当前语句，完成该位置对应的数据处理或流程控制。
        print(f"{date}: changed_tags={changed}") # 调用这行代码对应的处理能力，推进当前业务流程。

    return updated_dates, updated_tags # 返回计算或组装后的结果，交给调用方继续使用。


def main() -> None: # 定义 main 函数，把这段处理逻辑封装成可复用入口。
    parser = argparse.ArgumentParser(description="Backfill dragon seat yizhi tags from TDX") # 设置 parser，保存后续处理需要使用的值。
    parser.add_argument("--db", type=Path, default=Path(DB_PATH), help="SQLite DB path") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument("--date", type=str, default=None, help="Single date YYYY-MM-DD") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument("--start", type=str, default=None, help="Start date YYYY-MM-DD") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument("--end", type=str, default=None, help="End date YYYY-MM-DD") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument("--max-dates", type=int, default=None, help="Limit processed dates") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument( # 调用这行代码对应的处理能力，推进当前业务流程。
        "--only-legacy", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        action="store_true", # 设置 action，保存后续处理需要使用的值。
        help="Only process dates with empty/legacy tags", # 设置 help，保存后续处理需要使用的值。
    )
    parser.add_argument( # 调用这行代码对应的处理能力，推进当前业务流程。
        "--overwrite-all", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        action="store_true", # 设置 action，保存后续处理需要使用的值。
        help="Overwrite all existing tags for matched dates (default: false)", # 设置 help，保存后续处理需要使用的值。
    )
    args = parser.parse_args() # 设置 args，保存后续处理需要使用的值。

    db_path = args.db if args.db.is_absolute() else (ROOT_DIR / args.db) # 设置 db_path，保存后续处理需要使用的值。
    dates = _load_dates( # 设置 dates，保存后续处理需要使用的值。
        db_path, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        date=args.date, # 设置 date，保存后续处理需要使用的值。
        start=args.start, # 设置 start，保存后续处理需要使用的值。
        end=args.end, # 设置 end，保存后续处理需要使用的值。
        only_legacy=args.only_legacy, # 设置 only_legacy，保存后续处理需要使用的值。
        max_dates=args.max_dates, # 设置 max_dates，保存后续处理需要使用的值。
    )

    if not dates: # 判断条件是否成立，从而选择要执行的分支逻辑。
        print("No target dates found.") # 调用这行代码对应的处理能力，推进当前业务流程。
        return # 返回计算或组装后的结果，交给调用方继续使用。

    print(f"DB: {db_path}") # 调用这行代码对应的处理能力，推进当前业务流程。
    print(f"dates: {len(dates)}") # 调用这行代码对应的处理能力，推进当前业务流程。

    updated_dates, updated_tags = asyncio.run(_run(dates, overwrite_all=args.overwrite_all)) # 调用这行代码对应的处理能力，推进当前业务流程。
    print(f"done: updated_dates={updated_dates}, updated_tags={updated_tags}") # 调用这行代码对应的处理能力，推进当前业务流程。


if __name__ == "__main__": # 判断条件是否成立，从而选择要执行的分支逻辑。
    main() # 调用这行代码对应的处理能力，推进当前业务流程。
