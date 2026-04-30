"""
文件说明：板块行情与题材采集器。
作用：负责从外部数据源抓取或解析原始数据，供同步流程写入数据库。
"""

import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
from collections import defaultdict  # 导入依赖模块或业务对象，供后续代码使用。

import akshare as ak  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, select, delete  # 导入依赖模块或业务对象，供后续代码使用。

from app.collectors.base import BaseCollector  # 导入依赖模块或业务对象，供后续代码使用。
from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import DailySector, DailyLimitUp, DailyFried  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("collector.sector") # 设置 logger，保存后续处理需要使用的值。


class SectorCollector(BaseCollector):  # 定义 SectorCollector 类，用来描述数据模型、配置或业务对象。

    async def collect(self, date: str) -> int:  # 定义 collect 函数，把这段可复用处理逻辑集中封装。
        logger.info(f"[sector] 开始采集 date={date}")  # 记录运行日志，用于观察流程状态和排查问题。

        # 1. 从涨停池和炸板池聚合板块
        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            limitup_stocks = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
                select(DailyLimitUp).where(DailyLimitUp.date == date)  # 执行数据库查询，读取后续接口或计算需要的数据。
            ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
            fried_stocks = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
                select(DailyFried).where(DailyFried.date == date)  # 执行数据库查询，读取后续接口或计算需要的数据。
            ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

        if not limitup_stocks:  # 判断 not limitup_stocks，决定是否进入这个处理分支。
            logger.warning(f"[sector] 无涨停股数据 date={date}")  # 记录运行日志，用于观察流程状态和排查问题。
            return 0  # 返回当前函数的处理结果或页面要渲染的结构。

        # 统计每个概念的涨停数、封板资金
        sector_limitup: dict[str, int] = defaultdict(int) # 调用这行代码对应的处理能力，推进当前业务流程。
        sector_seal: dict[str, float] = defaultdict(float) # 调用这行代码对应的处理能力，推进当前业务流程。

        for stock in limitup_stocks:  # 遍历数据集合，逐项执行同一套处理逻辑。
            concepts = json.loads(stock.concepts) if stock.concepts else [] # 设置 concepts，保存后续处理需要使用的值。
            for concept in concepts:  # 遍历数据集合，逐项执行同一套处理逻辑。
                if concept:  # 判断 concept，决定是否进入这个处理分支。
                    sector_limitup[concept] += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    sector_seal[concept] += stock.seal_money # 执行当前语句，完成该位置对应的数据处理或流程控制。

        # 统计每个概念的炸板数
        sector_fried: dict[str, int] = defaultdict(int) # 调用这行代码对应的处理能力，推进当前业务流程。
        for stock in fried_stocks:  # 遍历数据集合，逐项执行同一套处理逻辑。
            concepts = json.loads(stock.concepts) if stock.concepts else [] # 设置 concepts，保存后续处理需要使用的值。
            for concept in concepts:  # 遍历数据集合，逐项执行同一套处理逻辑。
                if concept:  # 判断 concept，决定是否进入这个处理分支。
                    sector_fried[concept] += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。

        # 过滤：至少 2 只涨停股的板块
        valid_sectors = {k: v for k, v in sector_limitup.items() if v >= 2} # 设置 valid_sectors，保存后续处理需要使用的值。
        if not valid_sectors:  # 判断 not valid_sectors，决定是否进入这个处理分支。
            logger.info(f"[sector] 无有效板块（需至少 2 只涨停股）date={date}")  # 记录运行日志，用于观察流程状态和排查问题。
            return 0  # 返回当前函数的处理结果或页面要渲染的结构。

        logger.info(f"[sector] 聚合出 {len(valid_sectors)} 个有效板块")  # 记录运行日志，用于观察流程状态和排查问题。

        # 2. 获取概念板块涨幅
        concept_changes = await self._get_concept_changes() # 设置 concept_changes，保存后续处理需要使用的值。

        # 3. 获取板块资金流向
        fund_flows = await self._get_fund_flows() # 设置 fund_flows，保存后续处理需要使用的值。

        # 4. 构建记录
        records: list[DailySector] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for sector_name, limitup_count in valid_sectors.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
            change = concept_changes.get(sector_name, "") # 设置 change，保存后续处理需要使用的值。
            flow = fund_flows.get(sector_name, {}) # 设置 flow，保存后续处理需要使用的值。

            records.append(DailySector( # 调用这行代码对应的处理能力，推进当前业务流程。
                date=date, # 设置 date，保存后续处理需要使用的值。
                sector_name=sector_name, # 设置 sector_name，保存后续处理需要使用的值。
                limit_up_count=limitup_count, # 设置 limit_up_count，保存后续处理需要使用的值。
                fried_count=sector_fried.get(sector_name, 0), # 设置 fried_count，保存后续处理需要使用的值。
                total_seal_money=round(sector_seal.get(sector_name, 0), 2), # 设置 total_seal_money，保存后续处理需要使用的值。
                sector_change=str(change) if change else "", # 设置 sector_change，保存后续处理需要使用的值。
                catalyst="", # 设置 catalyst，保存后续处理需要使用的值。
                logic="", # 设置 logic，保存后续处理需要使用的值。
                sustainability="", # 设置 sustainability，保存后续处理需要使用的值。
                net_inflow=flow.get("net_inflow", 0.0), # 设置 net_inflow，保存后续处理需要使用的值。
                capital_flow_detail=flow.get("detail", "{}"), # 设置 capital_flow_detail，保存后续处理需要使用的值。
            ))

        # 5. 幂等写入
        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            session.exec(delete(DailySector).where(DailySector.date == date))  # 执行数据库查询，读取后续接口或计算需要的数据。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
            for rec in records:  # 遍历数据集合，逐项执行同一套处理逻辑。
                session.add(rec)  # 把数据对象加入数据库会话，准备后续提交保存。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

        logger.info(f"[sector] 采集完成 date={date} 板块={len(records)}")  # 记录运行日志，用于观察流程状态和排查问题。
        return len(records)  # 返回当前函数的处理结果或页面要渲染的结构。

    # ------------------------------------------------------------------
    # 概念板块涨幅
    # ------------------------------------------------------------------
    async def _get_concept_changes(self) -> dict[str, str]:  # 定义 _get_concept_changes 函数，把这段可复用处理逻辑集中封装。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            df = await self.throttled_request(ak.stock_board_concept_name_em) # 设置 df，保存后续处理需要使用的值。
            if df is None or df.empty:  # 判断 df is None or df.empty，决定是否进入这个处理分支。
                return {}  # 返回当前函数的处理结果或页面要渲染的结构。

            name_col = _find_col(df, ["板块名称", "板块", "名称"]) # 设置 name_col，保存后续处理需要使用的值。
            change_col = _find_col(df, ["涨跌幅", "涨幅"]) # 设置 change_col，保存后续处理需要使用的值。

            if not name_col:  # 判断 not name_col，决定是否进入这个处理分支。
                return {}  # 返回当前函数的处理结果或页面要渲染的结构。

            result: dict[str, str] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for _, row in df.iterrows():  # 遍历数据集合，逐项执行同一套处理逻辑。
                name = str(row.get(name_col, "")).strip() # 设置 name，保存后续处理需要使用的值。
                if not name:  # 判断 not name，决定是否进入这个处理分支。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                raw_change = row.get(change_col, "") if change_col else "" # 设置 raw_change，保存后续处理需要使用的值。
                if raw_change and str(raw_change) != "nan":  # 判断 raw_change and str(raw_change) != "nan"，决定是否进入这个处理分支。
                    result[name] = f"{float(raw_change):.2f}%" # 调用这行代码对应的处理能力，推进当前业务流程。
                else:  # 处理上一个条件不成立时的备用逻辑。
                    result[name] = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。

            logger.info(f"[sector] 概念板块涨幅获取 {len(result)} 条")  # 记录运行日志，用于观察流程状态和排查问题。
            return result  # 返回当前函数的处理结果或页面要渲染的结构。

        except Exception as e:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.error(f"[sector] 获取概念板块涨幅失败: {e}")  # 记录运行日志，用于观察流程状态和排查问题。
            return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    # ------------------------------------------------------------------
    # 板块资金流向
    # ------------------------------------------------------------------
    async def _get_fund_flows(self) -> dict[str, dict]:  # 定义 _get_fund_flows 函数，把这段可复用处理逻辑集中封装。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            df = await self.throttled_request( # 设置 df，保存后续处理需要使用的值。
                ak.stock_sector_fund_flow_rank, indicator="今日" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
            if df is None or df.empty:  # 判断 df is None or df.empty，决定是否进入这个处理分支。
                return {}  # 返回当前函数的处理结果或页面要渲染的结构。

            name_col = _find_col(df, ["名称", "板块名称", "板块"]) # 设置 name_col，保存后续处理需要使用的值。
            if not name_col:  # 判断 not name_col，决定是否进入这个处理分支。
                return {}  # 返回当前函数的处理结果或页面要渲染的结构。

            result: dict[str, dict] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for _, row in df.iterrows():  # 遍历数据集合，逐项执行同一套处理逻辑。
                name = str(row.get(name_col, "")).strip() # 设置 name，保存后续处理需要使用的值。
                if not name:  # 判断 not name，决定是否进入这个处理分支。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

                # 主力净流入
                net_col = None # 设置 net_col，保存后续处理需要使用的值。
                for col in df.columns:  # 遍历数据集合，逐项执行同一套处理逻辑。
                    if "主力" in str(col) and "净" in str(col):  # 判断 "主力" in str(col) and "净" in str(col)，决定是否进入这个处理分支。
                        net_col = col # 设置 net_col，保存后续处理需要使用的值。
                        break # 执行当前语句，完成该位置对应的数据处理或流程控制。
                net_inflow = float(row.get(net_col, 0)) if net_col else 0.0 # 设置 net_inflow，保存后续处理需要使用的值。

                # 资金明细
                detail: dict = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
                for col in df.columns:  # 遍历数据集合，逐项执行同一套处理逻辑。
                    col_str = str(col) # 设置 col_str，保存后续处理需要使用的值。
                    if "超大单" in col_str and "净" in col_str:  # 判断 "超大单" in col_str and "净" in col_str，决定是否进入这个处理分支。
                        detail["institution"] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "buy": 0, "sell": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "net": round(float(row.get(col, 0)), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                        }
                    elif "主力" in col_str and "净" in col_str:  # 判断 "主力" in col_str and "净" in col_str，决定是否进入这个处理分支。
                        detail["mainForce"] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "buy": 0, "sell": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "net": round(float(row.get(col, 0)), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                        }
                    elif "小单" in col_str and "净" in col_str:  # 判断 "小单" in col_str and "净" in col_str，决定是否进入这个处理分支。
                        detail["retail"] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "buy": 0, "sell": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                            "net": round(float(row.get(col, 0)), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                        }

                result[name] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "net_inflow": round(net_inflow, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "detail": json.dumps(detail, ensure_ascii=False) if detail else "{}", # 调用这行代码对应的处理能力，推进当前业务流程。
                }

            logger.info(f"[sector] 板块资金流向获取 {len(result)} 条")  # 记录运行日志，用于观察流程状态和排查问题。
            return result  # 返回当前函数的处理结果或页面要渲染的结构。

        except Exception as e:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.error(f"[sector] 获取板块资金流向失败: {e}")  # 记录运行日志，用于观察流程状态和排查问题。
            return {}  # 返回当前函数的处理结果或页面要渲染的结构。


def _find_col(df, candidates: list[str]) -> str | None:  # 定义 _find_col 函数，把这段可复用处理逻辑集中封装。
    for name in candidates:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if name in df.columns:  # 判断 name in df.columns，决定是否进入这个处理分支。
            return name  # 返回当前函数的处理结果或页面要渲染的结构。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


async def collect_sector_data(date: str) -> int:  # 定义 collect_sector_data 函数，把这段可复用处理逻辑集中封装。
    """板块数据采集入口"""
    collector = SectorCollector() # 设置 collector，保存后续处理需要使用的值。
    return await collector.collect(date)  # 返回当前函数的处理结果或页面要渲染的结构。
