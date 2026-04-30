"""
文件说明：数据质量审计脚本。
作用：用于离线初始化、回填、导入、清理或排查数据，不属于前端页面运行代码。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import argparse  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
import sqlite3  # 导入依赖模块或业务对象，供后续代码使用。
from collections import Counter  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。


ROOT_DIR = Path(__file__).resolve().parents[2] # 设置 ROOT_DIR，保存后续处理需要使用的值。
DEFAULT_DB = ROOT_DIR / "backend" / "data" / "app.db" # 设置 DEFAULT_DB，保存后续处理需要使用的值。
CHART_ROOT = ROOT_DIR / "backend" / "data" / "charts" # 设置 CHART_ROOT，保存后续处理需要使用的值。


def _load_table_counts(cur: sqlite3.Cursor) -> dict[str, int]:  # 定义 _load_table_counts 函数，把这段可复用处理逻辑集中封装。
    rows = cur.execute( # 设置 rows，保存后续处理需要使用的值。
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ).fetchall() # 调用这行代码对应的处理能力，推进当前业务流程。
    result: dict[str, int] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        table = row[0] # 设置 table，保存后续处理需要使用的值。
        cnt = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] # 设置 cnt，保存后续处理需要使用的值。
        result[table] = int(cnt) # 调用这行代码对应的处理能力，推进当前业务流程。
    return result  # 返回当前函数的处理结果或页面要渲染的结构。


def _load_date_counts(cur: sqlite3.Cursor, table: str) -> dict[str, int]:  # 定义 _load_date_counts 函数，把这段可复用处理逻辑集中封装。
    columns = [r[1] for r in cur.execute(f"PRAGMA table_info({table})").fetchall()] # 设置 columns，保存后续处理需要使用的值。
    if "date" not in columns:  # 判断 "date" not in columns，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。
    rows = cur.execute( # 设置 rows，保存后续处理需要使用的值。
        f"SELECT date, COUNT(*) FROM {table} WHERE date IS NOT NULL GROUP BY date ORDER BY date" # 调用这行代码对应的处理能力，推进当前业务流程。
    ).fetchall() # 调用这行代码对应的处理能力，推进当前业务流程。
    return {str(d): int(c) for d, c in rows}  # 返回当前函数的处理结果或页面要渲染的结构。


def _numeric_columns(cur: sqlite3.Cursor, table: str) -> list[str]:  # 定义 _numeric_columns 函数，把这段可复用处理逻辑集中封装。
    numeric = {"INTEGER", "REAL", "FLOAT", "NUMERIC"} # 设置 numeric，保存后续处理需要使用的值。
    return [  # 返回当前函数的处理结果或页面要渲染的结构。
        r[1] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for r in cur.execute(f"PRAGMA table_info({table})").fetchall()  # 遍历数据集合，逐项执行同一套处理逻辑。
        if str(r[2] or "").upper() in numeric  # 判断 str(r[2] or "").upper() in numeric，决定是否进入这个处理分支。
    ]


def _all_zero_fields(cur: sqlite3.Cursor, table: str) -> list[dict]:  # 定义 _all_zero_fields 函数，把这段可复用处理逻辑集中封装。
    cols = _numeric_columns(cur, table) # 设置 cols，保存后续处理需要使用的值。
    if not cols:  # 判断 not cols，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    total = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] # 设置 total，保存后续处理需要使用的值。
    if total <= 0:  # 判断 total <= 0，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。

    output: list[dict] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for col in cols:  # 遍历数据集合，逐项执行同一套处理逻辑。
        nulls, zeros = cur.execute( # 调用这行代码对应的处理能力，推进当前业务流程。
            f""" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            SELECT # 执行当前语句，完成该位置对应的数据处理或流程控制。
              SUM(CASE WHEN {col} IS NULL THEN 1 ELSE 0 END), # 调用这行代码对应的处理能力，推进当前业务流程。
              SUM(CASE WHEN {col}=0 THEN 1 ELSE 0 END) # 调用这行代码对应的处理能力，推进当前业务流程。
            FROM {table} # 执行当前语句，完成该位置对应的数据处理或流程控制。
            """
        ).fetchone() # 调用这行代码对应的处理能力，推进当前业务流程。
        nulls = int(nulls or 0) # 设置 nulls，保存后续处理需要使用的值。
        zeros = int(zeros or 0) # 设置 zeros，保存后续处理需要使用的值。
        non_null = total - nulls # 设置 non_null，保存后续处理需要使用的值。
        if non_null <= 0: # 判断条件是否成立，从而选择要执行的分支逻辑。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ratio = zeros / non_null # 设置 ratio，保存后续处理需要使用的值。
        if ratio >= 1.0: # 判断条件是否成立，从而选择要执行的分支逻辑。
            level = "all_zero" # 设置 level，保存后续处理需要使用的值。
        elif ratio >= 0.95 and non_null >= 10: # 判断条件是否成立，从而选择要执行的分支逻辑。
            level = "high_zero_ratio" # 设置 level，保存后续处理需要使用的值。
        else: # 处理上一个条件不成立时的备选分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        output.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "column": col, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "level": level, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "zero_count": zeros, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "non_null_count": non_null, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "ratio": round(ratio, 4), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )
    return output # 返回计算或组装后的结果，交给调用方继续使用。


def _market_breadth_zero_dates(cur: sqlite3.Cursor) -> list[str]: # 定义 _market_breadth_zero_dates 函数，把这段处理逻辑封装成可复用入口。
    rows = cur.execute( # 设置 rows，保存后续处理需要使用的值。
        """
        SELECT date # 执行当前语句，完成该位置对应的数据处理或流程控制。
        FROM daily_market # 执行当前语句，完成该位置对应的数据处理或流程控制。
        WHERE up_count=0 AND down_count=0 AND flat_count=0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ORDER BY date # 执行当前语句，完成该位置对应的数据处理或流程控制。
        """
    ).fetchall() # 调用这行代码对应的处理能力，推进当前业务流程。
    return [str(r[0]) for r in rows] # 返回计算或组装后的结果，交给调用方继续使用。


def _chart_coverage(cur: sqlite3.Cursor) -> list[dict]: # 定义 _chart_coverage 函数，把这段处理逻辑封装成可复用入口。
    result: list[dict] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    dates = [ # 设置 dates，保存后续处理需要使用的值。
        str(r[0]) # 调用这行代码对应的处理能力，推进当前业务流程。
        for r in cur.execute("SELECT DISTINCT date FROM daily_limitup ORDER BY date").fetchall() # 遍历集合中的每一项，逐条完成后续处理。
    ]
    for date in dates: # 遍历集合中的每一项，逐条完成后续处理。
        rows = cur.execute( # 设置 rows，保存后续处理需要使用的值。
            "SELECT DISTINCT code FROM daily_limitup WHERE date=? ORDER BY code", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            (date,), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ).fetchall() # 调用这行代码对应的处理能力，推进当前业务流程。
        codes = [str(r[0]) for r in rows] # 设置 codes，保存后续处理需要使用的值。
        expected = len(codes) * 2 # 设置 expected，保存后续处理需要使用的值。
        ok = 0 # 设置 ok，保存后续处理需要使用的值。
        stale = 0 # 设置 stale，保存后续处理需要使用的值。
        missing = 0 # 设置 missing，保存后续处理需要使用的值。
        ext_counter: Counter[str] = Counter() # 调用这行代码对应的处理能力，推进当前业务流程。
        for code in codes: # 遍历集合中的每一项，逐条完成后续处理。
            market = "bj" if code.startswith(("8", "4", "92")) else ("sh" if code.startswith(("6", "9")) else "sz") # 设置 market，保存后续处理需要使用的值。
            for chart_type in ("min", "daily"): # 遍历集合中的每一项，逐条完成后续处理。
                found = False # 设置 found，保存后续处理需要使用的值。
                for ext in ("gif", "svg"): # 遍历集合中的每一项，逐条完成后续处理。
                    path = CHART_ROOT / date / f"{market}{code}_{chart_type}.{ext}" # 设置 path，保存后续处理需要使用的值。
                    if not path.exists() or path.stat().st_size <= 0: # 判断条件是否成立，从而选择要执行的分支逻辑。
                        continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    found = True # 设置 found，保存后续处理需要使用的值。
                    meta_path = path.with_suffix(path.suffix + ".meta.json") # 设置 meta_path，保存后续处理需要使用的值。
                    if not meta_path.exists(): # 判断条件是否成立，从而选择要执行的分支逻辑。
                        stale += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        break # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    try: # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        meta = json.loads(meta_path.read_text(encoding="utf-8")) # 设置 meta，保存后续处理需要使用的值。
                    except Exception: # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        stale += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        break # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    if meta.get("tradeDate") == date: # 判断条件是否成立，从而选择要执行的分支逻辑。
                        ok += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        ext_counter[ext] += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    else: # 处理上一个条件不成立时的备选分支。
                        stale += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    break # 执行当前语句，完成该位置对应的数据处理或流程控制。
                if not found: # 判断条件是否成立，从而选择要执行的分支逻辑。
                    missing += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。

        result.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "date": date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "expected": expected, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "ok": ok, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "stale": stale, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "missing": missing, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "ok_gif": ext_counter.get("gif", 0), # 调用这行代码对应的处理能力，推进当前业务流程。
                "ok_svg": ext_counter.get("svg", 0), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )
    return result # 返回计算或组装后的结果，交给调用方继续使用。


def _build_report(db_path: Path) -> dict: # 定义 _build_report 函数，把这段处理逻辑封装成可复用入口。
    conn = sqlite3.connect(db_path) # 设置 conn，保存后续处理需要使用的值。
    cur = conn.cursor() # 设置 cur，保存后续处理需要使用的值。

    table_counts = _load_table_counts(cur) # 设置 table_counts，保存后续处理需要使用的值。
    target_tables = [ # 设置 target_tables，保存后续处理需要使用的值。
        "daily_market", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "daily_limitup", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "daily_fried", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "daily_sector", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "daily_promotion", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "dragon_tiger", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "market_news", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "sync_log", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ]
    date_counts = {table: _load_date_counts(cur, table) for table in target_tables} # 设置 date_counts，保存后续处理需要使用的值。
    all_dates = sorted({d for counts in date_counts.values() for d in counts}) # 设置 all_dates，保存后续处理需要使用的值。

    latest_dates = all_dates[-20:] # 设置 latest_dates，保存后续处理需要使用的值。
    date_matrix: list[dict] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for date in latest_dates: # 遍历集合中的每一项，逐条完成后续处理。
        row = {"date": date} # 设置 row，保存后续处理需要使用的值。
        for table in target_tables: # 遍历集合中的每一项，逐条完成后续处理。
            row[table] = date_counts[table].get(date, 0) # 调用这行代码对应的处理能力，推进当前业务流程。
        date_matrix.append(row) # 调用这行代码对应的处理能力，推进当前业务流程。

    zero_fields = { # 设置 zero_fields，保存后续处理需要使用的值。
        table: _all_zero_fields(cur, table) # 调用这行代码对应的处理能力，推进当前业务流程。
        for table in table_counts # 遍历集合中的每一项，逐条完成后续处理。
    }
    zero_fields = {k: v for k, v in zero_fields.items() if v} # 设置 zero_fields，保存后续处理需要使用的值。

    report = { # 设置 report，保存后续处理需要使用的值。
        "db_path": str(db_path), # 调用这行代码对应的处理能力，推进当前业务流程。
        "table_counts": table_counts, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "date_range": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "start": all_dates[0] if all_dates else None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "end": all_dates[-1] if all_dates else None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "total_dates": len(all_dates), # 调用这行代码对应的处理能力，推进当前业务流程。
        },
        "date_matrix_latest_20": date_matrix, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "market_breadth_all_zero_dates": _market_breadth_zero_dates(cur), # 调用这行代码对应的处理能力，推进当前业务流程。
        "zero_field_risks": zero_fields, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "chart_coverage": _chart_coverage(cur), # 调用这行代码对应的处理能力，推进当前业务流程。
    }
    conn.close() # 调用这行代码对应的处理能力，推进当前业务流程。
    return report # 返回计算或组装后的结果，交给调用方继续使用。


def _render_markdown(report: dict) -> str: # 定义 _render_markdown 函数，把这段处理逻辑封装成可复用入口。
    lines: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    lines.append("# 数据完整性审计报告") # 调用这行代码对应的处理能力，推进当前业务流程。
    lines.append("") # 调用这行代码对应的处理能力，推进当前业务流程。
    lines.append(f"- 数据库: `{report['db_path']}`") # 调用这行代码对应的处理能力，推进当前业务流程。
    dr = report["date_range"] # 设置 dr，保存后续处理需要使用的值。
    lines.append(f"- 日期范围: `{dr['start']}` ~ `{dr['end']}` (共 `{dr['total_dates']}` 天)") # 调用这行代码对应的处理能力，推进当前业务流程。
    lines.append("") # 调用这行代码对应的处理能力，推进当前业务流程。

    lines.append("## 表行数") # 调用这行代码对应的处理能力，推进当前业务流程。
    for table, count in sorted(report["table_counts"].items()): # 遍历集合中的每一项，逐条完成后续处理。
        lines.append(f"- `{table}`: {count}") # 调用这行代码对应的处理能力，推进当前业务流程。
    lines.append("") # 调用这行代码对应的处理能力，推进当前业务流程。

    lines.append("## 最近 20 天数据矩阵") # 调用这行代码对应的处理能力，推进当前业务流程。
    headers = [ # 设置 headers，保存后续处理需要使用的值。
        "date", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "daily_market", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "daily_limitup", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "daily_fried", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "daily_sector", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "daily_promotion", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "dragon_tiger", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "market_news", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "sync_log", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ]
    lines.append("| " + " | ".join(headers) + " |") # 调用这行代码对应的处理能力，推进当前业务流程。
    lines.append("|" + "|".join(["---"] * len(headers)) + "|") # 调用这行代码对应的处理能力，推进当前业务流程。
    for row in report["date_matrix_latest_20"]: # 遍历集合中的每一项，逐条完成后续处理。
        lines.append("| " + " | ".join(str(row[h]) for h in headers) + " |") # 调用这行代码对应的处理能力，推进当前业务流程。
    lines.append("") # 调用这行代码对应的处理能力，推进当前业务流程。

    lines.append("## 宽度数据全零日期 (up/down/flat)") # 调用这行代码对应的处理能力，推进当前业务流程。
    if report["market_breadth_all_zero_dates"]: # 判断条件是否成立，从而选择要执行的分支逻辑。
        for date in report["market_breadth_all_zero_dates"]: # 遍历集合中的每一项，逐条完成后续处理。
            lines.append(f"- `{date}`") # 调用这行代码对应的处理能力，推进当前业务流程。
    else: # 处理上一个条件不成立时的备选分支。
        lines.append("- 无") # 调用这行代码对应的处理能力，推进当前业务流程。
    lines.append("") # 调用这行代码对应的处理能力，推进当前业务流程。

    lines.append("## 零值风险字段") # 调用这行代码对应的处理能力，推进当前业务流程。
    if report["zero_field_risks"]: # 判断条件是否成立，从而选择要执行的分支逻辑。
        for table, items in sorted(report["zero_field_risks"].items()): # 遍历集合中的每一项，逐条完成后续处理。
            lines.append(f"### `{table}`") # 调用这行代码对应的处理能力，推进当前业务流程。
            for item in items: # 遍历集合中的每一项，逐条完成后续处理。
                lines.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                    f"- `{item['column']}`: `{item['level']}` " # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    f"({item['zero_count']}/{item['non_null_count']}, ratio={item['ratio']})" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                )
    else: # 处理上一个条件不成立时的备选分支。
        lines.append("- 无") # 调用这行代码对应的处理能力，推进当前业务流程。
    lines.append("") # 调用这行代码对应的处理能力，推进当前业务流程。

    lines.append("## 图表快照覆盖") # 调用这行代码对应的处理能力，推进当前业务流程。
    lines.append("| date | expected | ok | ok_gif | ok_svg | stale | missing |") # 调用这行代码对应的处理能力，推进当前业务流程。
    lines.append("|---|---:|---:|---:|---:|---:|---:|") # 调用这行代码对应的处理能力，推进当前业务流程。
    for row in report["chart_coverage"]: # 遍历集合中的每一项，逐条完成后续处理。
        lines.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            "| {date} | {expected} | {ok} | {ok_gif} | {ok_svg} | {stale} | {missing} |".format( # 调用这行代码对应的处理能力，推进当前业务流程。
                **row
            )
        )
    lines.append("") # 调用这行代码对应的处理能力，推进当前业务流程。
    return "\n".join(lines) # 返回计算或组装后的结果，交给调用方继续使用。


def main() -> None: # 定义 main 函数，把这段处理逻辑封装成可复用入口。
    parser = argparse.ArgumentParser(description="Audit DB data quality and chart coverage.") # 设置 parser，保存后续处理需要使用的值。
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="SQLite DB path") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument( # 调用这行代码对应的处理能力，推进当前业务流程。
        "--markdown", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        type=Path, # 设置 type，保存后续处理需要使用的值。
        default=None, # 设置 default，保存后续处理需要使用的值。
        help="Optional markdown output path", # 设置 help，保存后续处理需要使用的值。
    )
    args = parser.parse_args() # 设置 args，保存后续处理需要使用的值。

    report = _build_report(args.db) # 设置 report，保存后续处理需要使用的值。

    print(json.dumps(report["date_range"], ensure_ascii=False, indent=2)) # 调用这行代码对应的处理能力，推进当前业务流程。
    print("table_counts:") # 调用这行代码对应的处理能力，推进当前业务流程。
    for table, count in sorted(report["table_counts"].items()): # 遍历集合中的每一项，逐条完成后续处理。
        print(f"  {table}: {count}") # 调用这行代码对应的处理能力，推进当前业务流程。
    print("market_breadth_all_zero_dates:", report["market_breadth_all_zero_dates"]) # 调用这行代码对应的处理能力，推进当前业务流程。

    if args.markdown: # 判断条件是否成立，从而选择要执行的分支逻辑。
        output = args.markdown # 设置 output，保存后续处理需要使用的值。
        if not output.is_absolute(): # 判断条件是否成立，从而选择要执行的分支逻辑。
            output = ROOT_DIR / output # 设置 output，保存后续处理需要使用的值。
        output.parent.mkdir(parents=True, exist_ok=True) # 调用这行代码对应的处理能力，推进当前业务流程。
        output.write_text(_render_markdown(report), encoding="utf-8") # 调用这行代码对应的处理能力，推进当前业务流程。
        print(f"markdown written: {output}") # 调用这行代码对应的处理能力，推进当前业务流程。


if __name__ == "__main__": # 判断条件是否成立，从而选择要执行的分支逻辑。
    main() # 调用这行代码对应的处理能力，推进当前业务流程。
