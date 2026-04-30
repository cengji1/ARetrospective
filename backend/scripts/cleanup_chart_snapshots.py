"""
文件说明：图表快照清理脚本。
作用：用于离线初始化、回填、导入、清理或排查数据，不属于前端页面运行代码。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import argparse  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。


def _meta_path(image_path: Path) -> Path:  # 定义 _meta_path 函数，把这段可复用处理逻辑集中封装。
    return image_path.with_suffix(image_path.suffix + ".meta.json")  # 返回当前函数的处理结果或页面要渲染的结构。


def _load_meta(image_path: Path) -> dict | None:  # 定义 _load_meta 函数，把这段可复用处理逻辑集中封装。
    meta = _meta_path(image_path) # 设置 meta，保存后续处理需要使用的值。
    if not meta.exists():  # 判断 not meta.exists()，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return json.loads(meta.read_text(encoding="utf-8"))  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。


def _scan_date_dir(date_dir: Path) -> dict[str, int]:  # 定义 _scan_date_dir 函数，把这段可复用处理逻辑集中封装。
    stats = { # 设置 stats，保存后续处理需要使用的值。
        "total": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "valid": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "invalid_no_meta": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "invalid_trade_date": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "removed": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    expected_date = date_dir.name # 设置 expected_date，保存后续处理需要使用的值。
    for image in date_dir.glob("*.gif"):  # 遍历数据集合，逐项执行同一套处理逻辑。
        stats["total"] += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        meta = _load_meta(image) # 设置 meta，保存后续处理需要使用的值。
        if not meta:  # 判断 not meta，决定是否进入这个处理分支。
            stats["invalid_no_meta"] += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if meta.get("tradeDate") != expected_date:  # 判断 meta.get("tradeDate") != expected_date，决定是否进入这个处理分支。
            stats["invalid_trade_date"] += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        stats["valid"] += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return stats  # 返回当前函数的处理结果或页面要渲染的结构。


def _cleanup_date_dir(date_dir: Path, dry_run: bool) -> dict[str, int]:  # 定义 _cleanup_date_dir 函数，把这段可复用处理逻辑集中封装。
    stats = _scan_date_dir(date_dir) # 设置 stats，保存后续处理需要使用的值。
    expected_date = date_dir.name # 设置 expected_date，保存后续处理需要使用的值。

    for image in date_dir.glob("*.gif"):  # 遍历数据集合，逐项执行同一套处理逻辑。
        meta = _load_meta(image) # 设置 meta，保存后续处理需要使用的值。
        if not meta or meta.get("tradeDate") != expected_date:  # 判断 not meta or meta.get("tradeDate") != expected_date，决定是否进入这个处理分支。
            if not dry_run:  # 判断 not dry_run，决定是否进入这个处理分支。
                image.unlink(missing_ok=True) # 调用这行代码对应的处理能力，推进当前业务流程。
                _meta_path(image).unlink(missing_ok=True) # 调用这行代码对应的处理能力，推进当前业务流程。
            stats["removed"] += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return stats  # 返回当前函数的处理结果或页面要渲染的结构。


def main() -> None:  # 定义 main 函数，把这段可复用处理逻辑集中封装。
    parser = argparse.ArgumentParser(description="Cleanup invalid chart snapshots.") # 设置 parser，保存后续处理需要使用的值。
    parser.add_argument( # 调用这行代码对应的处理能力，推进当前业务流程。
        "--date", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        type=str, # 设置 type，保存后续处理需要使用的值。
        default="", # 设置 default，保存后续处理需要使用的值。
        help="Optional specific date directory, e.g. 2026-02-09", # 设置 help，保存后续处理需要使用的值。
    )
    parser.add_argument( # 调用这行代码对应的处理能力，推进当前业务流程。
        "--dry-run", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        action="store_true", # 设置 action，保存后续处理需要使用的值。
        help="Only print stats without deleting files.", # 设置 help，保存后续处理需要使用的值。
    )
    args = parser.parse_args() # 设置 args，保存后续处理需要使用的值。

    charts_root = Path(__file__).resolve().parent.parent / "data" / "charts" # 设置 charts_root，保存后续处理需要使用的值。
    if not charts_root.exists():  # 判断 not charts_root.exists()，决定是否进入这个处理分支。
        print("charts root not found:", charts_root) # 调用这行代码对应的处理能力，推进当前业务流程。
        return # 返回计算或组装后的结果，交给调用方继续使用。

    if args.date:  # 判断 args.date，决定是否进入这个处理分支。
        target_dirs = [charts_root / args.date] # 设置 target_dirs，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        target_dirs = sorted([p for p in charts_root.iterdir() if p.is_dir()]) # 设置 target_dirs，保存后续处理需要使用的值。

    total = { # 设置 total，保存后续处理需要使用的值。
        "total": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "valid": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "invalid_no_meta": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "invalid_trade_date": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "removed": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }

    for date_dir in target_dirs:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if not date_dir.exists():  # 判断 not date_dir.exists()，决定是否进入这个处理分支。
            print("skip missing:", date_dir.name) # 调用这行代码对应的处理能力，推进当前业务流程。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        stats = _cleanup_date_dir(date_dir, dry_run=args.dry_run) # 设置 stats，保存后续处理需要使用的值。
        print( # 调用这行代码对应的处理能力，推进当前业务流程。
            f"{date_dir.name}: total={stats['total']} valid={stats['valid']} " # 执行当前语句，完成该位置对应的数据处理或流程控制。
            f"invalid_no_meta={stats['invalid_no_meta']} " # 执行当前语句，完成该位置对应的数据处理或流程控制。
            f"invalid_trade_date={stats['invalid_trade_date']} " # 执行当前语句，完成该位置对应的数据处理或流程控制。
            f"removed={stats['removed']}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        for key in total:  # 遍历数据集合，逐项执行同一套处理逻辑。
            total[key] += stats[key] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    print( # 调用这行代码对应的处理能力，推进当前业务流程。
        "summary:", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        " ".join(f"{k}={v}" for k, v in total.items()), # 调用这行代码对应的处理能力，推进当前业务流程。
        f"dry_run={args.dry_run}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    main() # 调用这行代码对应的处理能力，推进当前业务流程。

