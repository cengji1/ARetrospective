"""
文件说明：图表快照索引回填脚本。
作用：用于离线初始化、回填、导入、清理或排查数据，不属于前端页面运行代码。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import argparse  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。

ROOT_DIR = Path(__file__).resolve().parents[2] # 设置 ROOT_DIR，保存后续处理需要使用的值。
BACKEND_DIR = ROOT_DIR / "backend" # 设置 BACKEND_DIR，保存后续处理需要使用的值。
if str(BACKEND_DIR) not in sys.path:  # 判断 str(BACKEND_DIR) not in sys.path，决定是否进入这个处理分支。
    sys.path.insert(0, str(BACKEND_DIR)) # 调用这行代码对应的处理能力，推进当前业务流程。

from app.config import BASE_DIR  # 导入依赖模块或业务对象，供后续代码使用。
from app.services.chart_snapshot_store import upsert_chart_snapshot_record  # 导入依赖模块或业务对象，供后续代码使用。

NAME_PATTERN = re.compile(r"^(?:sh|sz|bj)(\d{6})_(min|daily)\.gif$", re.IGNORECASE) # 设置 NAME_PATTERN，保存后续处理需要使用的值。
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$") # 设置 DATE_PATTERN，保存后续处理需要使用的值。


def _read_meta(path: Path) -> dict:  # 定义 _read_meta 函数，把这段可复用处理逻辑集中封装。
    meta_path = path.with_suffix(path.suffix + ".meta.json") # 设置 meta_path，保存后续处理需要使用的值。
    if not meta_path.exists():  # 判断 not meta_path.exists()，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        parsed = json.loads(meta_path.read_text(encoding="utf-8")) # 设置 parsed，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。
    return parsed if isinstance(parsed, dict) else {}  # 返回当前函数的处理结果或页面要渲染的结构。


def _iter_targets(base_dir: Path, date: str = "") -> list[Path]:  # 定义 _iter_targets 函数，把这段可复用处理逻辑集中封装。
    if date:  # 判断 date，决定是否进入这个处理分支。
        target_dir = base_dir / "data" / "charts" / date # 设置 target_dir，保存后续处理需要使用的值。
        if not target_dir.exists():  # 判断 not target_dir.exists()，决定是否进入这个处理分支。
            return []  # 返回当前函数的处理结果或页面要渲染的结构。
        return sorted(target_dir.glob("*.gif"))  # 返回当前函数的处理结果或页面要渲染的结构。

    root = base_dir / "data" / "charts" # 设置 root，保存后续处理需要使用的值。
    if not root.exists():  # 判断 not root.exists()，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    return sorted(root.glob("*/*.gif"))  # 返回当前函数的处理结果或页面要渲染的结构。


def main() -> None:  # 定义 main 函数，把这段可复用处理逻辑集中封装。
    parser = argparse.ArgumentParser(description="Backfill chart snapshot DB index from disk files") # 设置 parser，保存后续处理需要使用的值。
    parser.add_argument("--date", default="", help="Only index one trade date, e.g. 2026-02-13") # 调用这行代码对应的处理能力，推进当前业务流程。
    args = parser.parse_args() # 设置 args，保存后续处理需要使用的值。

    target_date = (args.date or "").strip() # 设置 target_date，保存后续处理需要使用的值。
    if target_date and not DATE_PATTERN.match(target_date):  # 判断 target_date and not DATE_PATTERN.match(target_date)，决定是否进入这个处理分支。
        raise SystemExit("invalid --date, expected YYYY-MM-DD")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    files = _iter_targets(BASE_DIR, date=target_date) # 设置 files，保存后续处理需要使用的值。
    if not files:  # 判断 not files，决定是否进入这个处理分支。
        print("no chart files found") # 调用这行代码对应的处理能力，推进当前业务流程。
        return # 返回计算或组装后的结果，交给调用方继续使用。

    ok = 0 # 设置 ok，保存后续处理需要使用的值。
    skipped = 0 # 设置 skipped，保存后续处理需要使用的值。
    for path in files:  # 遍历数据集合，逐项执行同一套处理逻辑。
        date = path.parent.name # 设置 date，保存后续处理需要使用的值。
        name = path.name # 设置 name，保存后续处理需要使用的值。
        match = NAME_PATTERN.match(name) # 设置 match，保存后续处理需要使用的值。
        if not DATE_PATTERN.match(date) or not match:  # 判断 not DATE_PATTERN.match(date) or not match，决定是否进入这个处理分支。
            skipped += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

        code = match.group(1) # 设置 code，保存后续处理需要使用的值。
        chart_type = match.group(2).lower() # 设置 chart_type，保存后续处理需要使用的值。
        meta = _read_meta(path) # 设置 meta，保存后续处理需要使用的值。
        source = str(meta.get("source", "unknown")) # 设置 source，保存后续处理需要使用的值。
        trade_date = str(meta.get("tradeDate", date)) # 设置 trade_date，保存后续处理需要使用的值。
        upsert_chart_snapshot_record( # 调用这行代码对应的处理能力，推进当前业务流程。
            date=date, # 设置 date，保存后续处理需要使用的值。
            code=code, # 设置 code，保存后续处理需要使用的值。
            chart_type=chart_type, # 设置 chart_type，保存后续处理需要使用的值。
            path=path, # 设置 path，保存后续处理需要使用的值。
            source=source, # 设置 source，保存后续处理需要使用的值。
            trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
        )
        ok += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。

    print(f"indexed={ok} skipped={skipped} total={len(files)}") # 调用这行代码对应的处理能力，推进当前业务流程。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    main() # 调用这行代码对应的处理能力，推进当前业务流程。
