"""
文件说明：集合竞价快照回填脚本。
作用：用于离线初始化、回填、导入、清理或排查数据，不属于前端页面运行代码。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import argparse  # 导入依赖模块或业务对象，供后续代码使用。
import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。

from sqlmodel import SQLModel, Session, select  # 导入依赖模块或业务对象，供后续代码使用。

# Ensure backend/ is on sys.path for `from app...` imports.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)) # 调用这行代码对应的处理能力，推进当前业务流程。

from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models import tables as _tables  # noqa: F401
from app.models.tables import DailyLimitUp, DailyMarket  # 导入依赖模块或业务对象，供后续代码使用。
from app.services.auction import refresh_auction_snapshots_for_date  # 导入依赖模块或业务对象，供后续代码使用。
from app.utils.date_utils import is_trade_day, load_trade_calendar  # 导入依赖模块或业务对象，供后续代码使用。


def _parse_args() -> argparse.Namespace:  # 定义 _parse_args 函数，把这段可复用处理逻辑集中封装。
    parser = argparse.ArgumentParser(description="Backfill auction snapshots") # 设置 parser，保存后续处理需要使用的值。
    parser.add_argument("--days", type=int, default=120, help="Backfill recent N dates") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument("--all", action="store_true", help="Backfill all available dates") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument("--from-date", dest="from_date", default="", help="Start date YYYY-MM-DD") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument("--to-date", dest="to_date", default="", help="End date YYYY-MM-DD") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument("--no-prep", action="store_true", help="Do not persist prep-mode snapshots") # 调用这行代码对应的处理能力，推进当前业务流程。
    return parser.parse_args()  # 返回当前函数的处理结果或页面要渲染的结构。


def _collect_dates(session: Session) -> list[str]:  # 定义 _collect_dates 函数，把这段可复用处理逻辑集中封装。
    market_dates = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DailyMarket.date).order_by(DailyMarket.date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    if market_dates:  # 判断 market_dates，决定是否进入这个处理分支。
        return [d for d in sorted(set(market_dates)) if is_trade_day(d)]  # 返回当前函数的处理结果或页面要渲染的结构。

    limit_dates = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(DailyLimitUp.date).order_by(DailyLimitUp.date)  # 执行数据库查询，读取后续接口或计算需要的数据。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    return [d for d in sorted(set(limit_dates)) if is_trade_day(d)]  # 返回当前函数的处理结果或页面要渲染的结构。


def _filter_dates(  # 定义 _filter_dates 函数，把这段可复用处理逻辑集中封装。
    dates: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    from_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    to_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    backfill_all: bool, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    days: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    target = dates # 设置 target，保存后续处理需要使用的值。
    if from_date:  # 判断 from_date，决定是否进入这个处理分支。
        target = [d for d in target if d >= from_date] # 设置 target，保存后续处理需要使用的值。
    if to_date:  # 判断 to_date，决定是否进入这个处理分支。
        target = [d for d in target if d <= to_date] # 设置 target，保存后续处理需要使用的值。

    if not backfill_all:  # 判断 not backfill_all，决定是否进入这个处理分支。
        keep = max(1, int(days)) # 设置 keep，保存后续处理需要使用的值。
        target = target[-keep:] # 设置 target，保存后续处理需要使用的值。
    return target  # 返回当前函数的处理结果或页面要渲染的结构。


async def _run() -> int:  # 定义 _run 函数，把这段可复用处理逻辑集中封装。
    args = _parse_args() # 设置 args，保存后续处理需要使用的值。
    include_prep = not args.no_prep # 设置 include_prep，保存后续处理需要使用的值。

    SQLModel.metadata.create_all(engine) # 调用这行代码对应的处理能力，推进当前业务流程。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        load_trade_calendar(session) # 调用这行代码对应的处理能力，推进当前业务流程。
        all_dates = _collect_dates(session) # 设置 all_dates，保存后续处理需要使用的值。

    target_dates = _filter_dates( # 设置 target_dates，保存后续处理需要使用的值。
        all_dates, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        from_date=(args.from_date or "").strip(), # 设置 from_date，保存后续处理需要使用的值。
        to_date=(args.to_date or "").strip(), # 设置 to_date，保存后续处理需要使用的值。
        backfill_all=bool(args.all), # 设置 backfill_all，保存后续处理需要使用的值。
        days=args.days, # 设置 days，保存后续处理需要使用的值。
    )

    if not target_dates:  # 判断 not target_dates，决定是否进入这个处理分支。
        print("no target dates to backfill") # 调用这行代码对应的处理能力，推进当前业务流程。
        return 0  # 返回当前函数的处理结果或页面要渲染的结构。

    total = len(target_dates) # 设置 total，保存后续处理需要使用的值。
    print( # 调用这行代码对应的处理能力，推进当前业务流程。
        f"start backfill dates={total} include_prep={include_prep} " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        f"range={target_dates[0]}..{target_dates[-1]}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    today = datetime.now().strftime("%Y-%m-%d") # 设置 today，保存后续处理需要使用的值。
    success = 0 # 设置 success，保存后续处理需要使用的值。
    failed = 0 # 设置 failed，保存后续处理需要使用的值。

    for idx, date in enumerate(target_dates, start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            snapshots = await refresh_auction_snapshots_for_date( # 设置 snapshots，保存后续处理需要使用的值。
                date=date, # 设置 date，保存后续处理需要使用的值。
                include_prep=include_prep, # 设置 include_prep，保存后续处理需要使用的值。
                live_metric_limit=80 if date == today else 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
            live = snapshots.get("live") # 设置 live，保存后续处理需要使用的值。
            prep = snapshots.get("prep") # 设置 prep，保存后续处理需要使用的值。
            print( # 调用这行代码对应的处理能力，推进当前业务流程。
                f"[{idx}/{total}] ok date={date} " # 执行当前语句，完成该位置对应的数据处理或流程控制。
                f"live={live.actual_date if live else ''}/{len(live.stocks) if live else 0} " # 调用这行代码对应的处理能力，推进当前业务流程。
                f"prep={prep.actual_date if prep else '-'}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
            success += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            print(f"[{idx}/{total}] failed date={date} error={exc}") # 调用这行代码对应的处理能力，推进当前业务流程。
            failed += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。

    print(f"done success={success} failed={failed} total={total}") # 调用这行代码对应的处理能力，推进当前业务流程。
    return 0 if failed == 0 else 1  # 返回当前函数的处理结果或页面要渲染的结构。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    raise SystemExit(asyncio.run(_run()))  # 主动抛出异常，中止当前流程并把错误交给上层处理。
