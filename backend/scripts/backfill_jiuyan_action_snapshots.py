"""
文件说明：韭研行动图谱快照回填脚本。
作用：用于离线初始化、回填、导入、清理或排查数据，不属于前端页面运行代码。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import argparse  # 导入依赖模块或业务对象，供后续代码使用。
import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import random  # 导入依赖模块或业务对象，供后续代码使用。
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
from app.utils.date_utils import is_trade_day, load_trade_calendar  # noqa: E402
from sqlmodel import Session  # noqa: E402


def _parse_args() -> argparse.Namespace:  # 定义 _parse_args 函数，把这段可复用处理逻辑集中封装。
    parser = argparse.ArgumentParser(description="Backfill Jiuyan action snapshots conservatively") # 设置 parser，保存后续处理需要使用的值。
    parser.add_argument("--from-date", dest="from_date", default="", help="Start date YYYY-MM-DD") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument("--to-date", dest="to_date", default="", help="End date YYYY-MM-DD") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument("--max-dates", type=int, default=0, help="Optional max number of dates") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument( # 调用这行代码对应的处理能力，推进当前业务流程。
        "--trade-days-only", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        action="store_true", # 设置 action，保存后续处理需要使用的值。
        help="Restrict target dates to trade calendar days only", # 设置 help，保存后续处理需要使用的值。
    )
    parser.add_argument("--sleep-min", type=float, default=12.0, help="Min seconds between dates") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument("--sleep-max", type=float, default=20.0, help="Max seconds between dates") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument("--cooldown-every", type=int, default=5, help="Long cooldown every N successes") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument("--cooldown-min", type=float, default=35.0, help="Min cooldown seconds") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument("--cooldown-max", type=float, default=55.0, help="Max cooldown seconds") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument("--include-existing", action="store_true", help="Re-import dates that already exist") # 调用这行代码对应的处理能力，推进当前业务流程。
    return parser.parse_args()  # 返回当前函数的处理结果或页面要渲染的结构。


def _load_target_dates(  # 定义 _load_target_dates 函数，把这段可复用处理逻辑集中封装。
    db_path: Path, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    from_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    to_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    include_existing: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    trade_days_only: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max_dates: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    conn = sqlite3.connect(db_path) # 设置 conn，保存后续处理需要使用的值。
    cur = conn.cursor() # 设置 cur，保存后续处理需要使用的值。

    rows = cur.execute( # 设置 rows，保存后续处理需要使用的值。
        """
        SELECT DISTINCT date # 执行当前语句，完成该位置对应的数据处理或流程控制。
        FROM daily_limitup # 执行当前语句，完成该位置对应的数据处理或流程控制。
        WHERE ifnull(date, '') <> '' # 调用这行代码对应的处理能力，推进当前业务流程。
        ORDER BY date # 执行当前语句，完成该位置对应的数据处理或流程控制。
        """
    ).fetchall() # 调用这行代码对应的处理能力，推进当前业务流程。
    dates = [str(row[0]) for row in rows] # 设置 dates，保存后续处理需要使用的值。

    if from_date:  # 判断 from_date，决定是否进入这个处理分支。
        dates = [date for date in dates if date >= from_date] # 设置 dates，保存后续处理需要使用的值。
    if to_date:  # 判断 to_date，决定是否进入这个处理分支。
        dates = [date for date in dates if date <= to_date] # 设置 dates，保存后续处理需要使用的值。

    if trade_days_only:  # 判断 trade_days_only，决定是否进入这个处理分支。
        dates = [date for date in dates if is_trade_day(date)] # 设置 dates，保存后续处理需要使用的值。

    if not include_existing:  # 判断 not include_existing，决定是否进入这个处理分支。
        existing_rows = cur.execute( # 设置 existing_rows，保存后续处理需要使用的值。
            """
            SELECT date # 执行当前语句，完成该位置对应的数据处理或流程控制。
        FROM jiuyan_action_snapshot # 执行当前语句，完成该位置对应的数据处理或流程控制。
            WHERE ifnull(date, '') <> '' # 调用这行代码对应的处理能力，推进当前业务流程。
            """
        ).fetchall() # 调用这行代码对应的处理能力，推进当前业务流程。
        existing = {str(row[0]) for row in existing_rows} # 设置 existing，保存后续处理需要使用的值。
        dates = [date for date in dates if date not in existing] # 设置 dates，保存后续处理需要使用的值。

    if max_dates and max_dates > 0:  # 判断 max_dates and max_dates > 0，决定是否进入这个处理分支。
        dates = dates[:max_dates] # 设置 dates，保存后续处理需要使用的值。

    conn.close() # 调用这行代码对应的处理能力，推进当前业务流程。
    return dates  # 返回当前函数的处理结果或页面要渲染的结构。


async def _run() -> int:  # 定义 _run 函数，把这段可复用处理逻辑集中封装。
    args = _parse_args() # 设置 args，保存后续处理需要使用的值。
    migrate_legacy_jiuyan_action_tables() # 调用这行代码对应的处理能力，推进当前业务流程。
    SQLModel.metadata.create_all(engine) # 调用这行代码对应的处理能力，推进当前业务流程。
    if args.trade_days_only:  # 判断 args.trade_days_only，决定是否进入这个处理分支。
        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            load_trade_calendar(session) # 调用这行代码对应的处理能力，推进当前业务流程。

    db_path = Path(engine.url.database or "") # 设置 db_path，保存后续处理需要使用的值。
    target_dates = _load_target_dates( # 设置 target_dates，保存后续处理需要使用的值。
        db_path, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        from_date=(args.from_date or "").strip(), # 设置 from_date，保存后续处理需要使用的值。
        to_date=(args.to_date or "").strip(), # 设置 to_date，保存后续处理需要使用的值。
        include_existing=bool(args.include_existing), # 设置 include_existing，保存后续处理需要使用的值。
        trade_days_only=bool(args.trade_days_only), # 设置 trade_days_only，保存后续处理需要使用的值。
        max_dates=max(0, int(args.max_dates)), # 设置 max_dates，保存后续处理需要使用的值。
    )
    if not target_dates:  # 判断 not target_dates，决定是否进入这个处理分支。
        print("no target dates") # 调用这行代码对应的处理能力，推进当前业务流程。
        return 0  # 返回当前函数的处理结果或页面要渲染的结构。

    print( # 调用这行代码对应的处理能力，推进当前业务流程。
        f"start backfill count={len(target_dates)} " # 调用这行代码对应的处理能力，推进当前业务流程。
        f"range={target_dates[0]}..{target_dates[-1]} " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        f"sleep={args.sleep_min:.1f}-{args.sleep_max:.1f}s " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        f"cooldown_every={args.cooldown_every}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    success = 0 # 设置 success，保存后续处理需要使用的值。
    failed = 0 # 设置 failed，保存后续处理需要使用的值。
    for idx, date in enumerate(target_dates, start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            imported = await collect_jiuyan_action_data(date) # 设置 imported，保存后续处理需要使用的值。
            success += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            print(f"[{idx}/{len(target_dates)}] ok date={date} imported={imported}") # 调用这行代码对应的处理能力，推进当前业务流程。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            failed += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            print(f"[{idx}/{len(target_dates)}] failed date={date} error={exc}") # 调用这行代码对应的处理能力，推进当前业务流程。

        if idx >= len(target_dates):  # 判断 idx >= len(target_dates)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

        sleep_seconds = random.uniform(args.sleep_min, args.sleep_max) # 设置 sleep_seconds，保存后续处理需要使用的值。
        print(f"sleep {sleep_seconds:.1f}s") # 调用这行代码对应的处理能力，推进当前业务流程。
        await asyncio.sleep(sleep_seconds)  # 等待异步任务完成，再继续执行后面的逻辑。

        if args.cooldown_every > 0 and success > 0 and success % args.cooldown_every == 0:  # 判断 args.cooldown_every > 0 and success > 0 and success % args.cooldown_every == 0，决定是否进入这个处理分支。
            cooldown_seconds = random.uniform(args.cooldown_min, args.cooldown_max) # 设置 cooldown_seconds，保存后续处理需要使用的值。
            print(f"cooldown {cooldown_seconds:.1f}s after {success} successes") # 调用这行代码对应的处理能力，推进当前业务流程。
            await asyncio.sleep(cooldown_seconds)  # 等待异步任务完成，再继续执行后面的逻辑。

    print(f"done success={success} failed={failed} total={len(target_dates)}") # 调用这行代码对应的处理能力，推进当前业务流程。
    return 0 if failed == 0 else 1  # 返回当前函数的处理结果或页面要渲染的结构。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    raise SystemExit(asyncio.run(_run()))  # 主动抛出异常，中止当前流程并把错误交给上层处理。
