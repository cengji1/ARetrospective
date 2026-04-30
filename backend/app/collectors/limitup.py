"""
文件说明：每日涨停个股采集器。
作用：负责从外部数据源抓取或解析原始数据，供同步流程写入数据库。
"""

import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import random  # 导入依赖模块或业务对象，供后续代码使用。

import akshare as ak  # 导入依赖模块或业务对象，供后续代码使用。
import httpx  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, delete  # 导入依赖模块或业务对象，供后续代码使用。

from app.collectors.base import BaseCollector  # 导入依赖模块或业务对象，供后续代码使用。
from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import DailyLimitUp  # 导入依赖模块或业务对象，供后续代码使用。
from app.config import ENABLE_CONCEPT_ENRICHMENT  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("collector.limitup") # 设置 logger，保存后续处理需要使用的值。

# === 东方财富概念 API ===
CONCEPT_API_URL = "https://datacenter.eastmoney.com/securities/api/data/v1/get" # 设置 CONCEPT_API_URL，保存后续处理需要使用的值。
CONCEPT_HEADERS = { # 设置 CONCEPT_HEADERS，保存后续处理需要使用的值。
    "User-Agent": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "AppleWebKit/537.36 (KHTML, like Gecko) " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Chrome/120.0.0.0 Safari/537.36" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ),
    "Referer": "https://quote.eastmoney.com/ztb/detail", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
BATCH_SIZE = 5 # 设置 BATCH_SIZE，保存后续处理需要使用的值。

# 模块级概念统计（供 admin/status 读取）
concept_enrichment_stats = {"total": 0, "enriched": 0, "fallback": 0, "reason": "none"} # 设置 concept_enrichment_stats，保存后续处理需要使用的值。


class LimitUpCollector(BaseCollector):  # 定义 LimitUpCollector 类，用来描述数据模型、配置或业务对象。

    async def collect(self, date: str) -> int:  # 定义 collect 函数，把这段可复用处理逻辑集中封装。
        date_nodash = date.replace("-", "") # 设置 date_nodash，保存后续处理需要使用的值。
        logger.info(f"[limitup] 开始采集 date={date}")  # 记录运行日志，用于观察流程状态和排查问题。

        # 1. 获取涨停池
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            df = await self.throttled_request(ak.stock_zt_pool_em, date=date_nodash) # 设置 df，保存后续处理需要使用的值。
        except AttributeError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.error("ak.stock_zt_pool_em 不存在，请检查 akshare 版本")  # 记录运行日志，用于观察流程状态和排查问题。
            raise # 执行当前语句，完成该位置对应的数据处理或流程控制。

        if df is None or df.empty:  # 判断 df is None or df.empty，决定是否进入这个处理分支。
            logger.warning(f"[limitup] 涨停池无 {date} 数据")  # 记录运行日志，用于观察流程状态和排查问题。
            with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
                session.exec(delete(DailyLimitUp).where(DailyLimitUp.date == date))  # 执行数据库查询，读取后续接口或计算需要的数据。
                session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
            return 0  # 返回当前函数的处理结果或页面要渲染的结构。

        logger.info(f"[limitup] 获取到 {len(df)} 只涨停股")  # 记录运行日志，用于观察流程状态和排查问题。

        # 2. 解析字段
        records = [] # 设置 records，保存后续处理需要使用的值。
        stocks_for_enrichment: list[tuple[str, str]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。

        for _, row in df.iterrows():  # 遍历数据集合，逐项执行同一套处理逻辑。
            code = str(row.get("代码", "")).strip() # 设置 code，保存后续处理需要使用的值。
            name = str(row.get("名称", "")).strip() # 设置 name，保存后续处理需要使用的值。
            industry = str(row.get("所属行业", "")).strip() if "所属行业" in df.columns else "" # 设置 industry，保存后续处理需要使用的值。

            record = { # 设置 record，保存后续处理需要使用的值。
                "date": date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "code": code, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "name": name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "limit_pct": round(float(row.get("涨跌幅", 0)), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                "price": str(row.get("最新价", "")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "amount": float(row.get("成交额", 0)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "float_val": float(row.get("流通市值", 0)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "total_val": float(row.get("总市值", 0)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "turnover": round(float(row.get("换手率", 0)), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                "seal_money": float(row.get("封板资金", 0)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "first_time": _format_time(row.get("首次封板时间", "")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "seal_time": _format_time(row.get("最后封板时间", "")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "open_count": int(row.get("炸板次数", 0)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "board": int(row.get("连板数", 1)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "concepts": json.dumps([industry] if industry else [], ensure_ascii=False), # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason": industry or "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
            records.append(record) # 调用这行代码对应的处理能力，推进当前业务流程。
            stocks_for_enrichment.append((code, industry)) # 调用这行代码对应的处理能力，推进当前业务流程。

        # 3. 概念增强
        global concept_enrichment_stats # 执行当前语句，完成该位置对应的数据处理或流程控制。
        concept_enrichment_stats = {"total": 0, "enriched": 0, "fallback": 0, "reason": "none"} # 设置 concept_enrichment_stats，保存后续处理需要使用的值。

        if ENABLE_CONCEPT_ENRICHMENT and stocks_for_enrichment:  # 判断 ENABLE_CONCEPT_ENRICHMENT and stocks_for_enrichment，决定是否进入这个处理分支。
            enriched = await self._batch_enrich_concepts(stocks_for_enrichment) # 设置 enriched，保存后续处理需要使用的值。
            for i, (concepts, _reason) in enumerate(enriched):  # 遍历数据集合，逐项执行同一套处理逻辑。
                records[i]["concepts"] = json.dumps(concepts, ensure_ascii=False) # 调用这行代码对应的处理能力，推进当前业务流程。
                records[i]["reason"] = _generate_reason(concepts, records[i]["board"]) # 调用这行代码对应的处理能力，推进当前业务流程。
        elif not ENABLE_CONCEPT_ENRICHMENT:  # 判断 not ENABLE_CONCEPT_ENRICHMENT，决定是否进入这个处理分支。
            concept_enrichment_stats["reason"] = "disabled" # 执行当前语句，完成该位置对应的数据处理或流程控制。

        # 4. 写入 DB（幂等）
        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            session.exec(delete(DailyLimitUp).where(DailyLimitUp.date == date))  # 执行数据库查询，读取后续接口或计算需要的数据。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

            for rec in records:  # 遍历数据集合，逐项执行同一套处理逻辑。
                session.add(DailyLimitUp(**rec))  # 把数据对象加入数据库会话，准备后续提交保存。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

        logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
            f"[limitup] 采集完成 date={date} 记录={len(records)} " # 调用这行代码对应的处理能力，推进当前业务流程。
            f"概念增强={concept_enrichment_stats}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        return len(records)  # 返回当前函数的处理结果或页面要渲染的结构。

    # ------------------------------------------------------------------
    # 概念增强（分批）
    # ------------------------------------------------------------------
    async def _batch_enrich_concepts(  # 定义 _batch_enrich_concepts 函数，把这段可复用处理逻辑集中封装。
        self, stocks: list[tuple[str, str]] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ) -> list[tuple[list[str], str]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        results: list[tuple[list[str], str]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。

        for batch_start in range(0, len(stocks), BATCH_SIZE):  # 遍历数据集合，逐项执行同一套处理逻辑。
            batch = stocks[batch_start : batch_start + BATCH_SIZE] # 设置 batch，保存后续处理需要使用的值。

            for code, base_concept in batch:  # 遍历数据集合，逐项执行同一套处理逻辑。
                concepts, reason = await self._enrich_single(code, base_concept) # 等待异步调用完成，再继续处理返回数据。
                results.append((concepts, reason)) # 调用这行代码对应的处理能力，推进当前业务流程。

                concept_enrichment_stats["total"] += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
                if reason == "none":  # 判断 reason == "none"，决定是否进入这个处理分支。
                    concept_enrichment_stats["enriched"] += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
                else:  # 处理上一个条件不成立时的备用逻辑。
                    concept_enrichment_stats["fallback"] += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。

                # 批内随机间隔
                await asyncio.sleep(random.uniform(0.5, 1.5))  # 等待异步任务完成，再继续执行后面的逻辑。

            # 批间 3 秒
            if batch_start + BATCH_SIZE < len(stocks):  # 判断 batch_start + BATCH_SIZE < len(stocks)，决定是否进入这个处理分支。
                logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
                    f"[limitup] 概念查询批次 {min(batch_start + BATCH_SIZE, len(stocks))}/{len(stocks)}" # 调用这行代码对应的处理能力，推进当前业务流程。
                )
                await asyncio.sleep(3)  # 等待异步任务完成，再继续执行后面的逻辑。

        return results  # 返回当前函数的处理结果或页面要渲染的结构。

    async def _enrich_single(  # 定义 _enrich_single 函数，把这段可复用处理逻辑集中封装。
        self, code: str, base_concept: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ) -> tuple[list[str], str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        """查询东方财富概念 API，返回 (概念列表, 降级原因)"""
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            params = { # 设置 params，保存后续处理需要使用的值。
                "reportName": "RPT_F10_CORETHEME_BOARDTYPE", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "columns": "BOARD_NAME", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "filter": f'(SECURITY_CODE="{code}")(BOARD_TYPE="1")', # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "pageNumber": 1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "pageSize": 50, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source": "HSF10", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "client": "PC", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }

            async with httpx.AsyncClient(timeout=5.0) as client: # 调用这行代码对应的处理能力，推进当前业务流程。
                resp = await client.get( # 设置 resp，保存后续处理需要使用的值。
                    CONCEPT_API_URL, params=params, headers=CONCEPT_HEADERS # 执行当前语句，完成该位置对应的数据处理或流程控制。
                )

                if resp.status_code == 429:  # 判断 resp.status_code == 429，决定是否进入这个处理分支。
                    logger.warning(f"概念查询 429 限流 code={code}")  # 记录运行日志，用于观察流程状态和排查问题。
                    concept_enrichment_stats["reason"] = "api_429" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    return [base_concept] if base_concept else [], "api_429"  # 返回当前函数的处理结果或页面要渲染的结构。

                resp.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。
                data = resp.json() # 设置 data，保存后续处理需要使用的值。

                if data.get("success") and data.get("result", {}).get("data"):  # 判断 data.get("success") and data.get("result", {}).get("data")，决定是否进入这个处理分支。
                    concepts = [ # 设置 concepts，保存后续处理需要使用的值。
                        item["BOARD_NAME"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        for item in data["result"]["data"]  # 遍历数据集合，逐项执行同一套处理逻辑。
                        if item.get("BOARD_NAME")  # 判断 item.get("BOARD_NAME")，决定是否进入这个处理分支。
                    ]
                    # 合并基础行业
                    if base_concept and base_concept not in concepts:  # 判断 base_concept and base_concept not in concepts，决定是否进入这个处理分支。
                        concepts.insert(0, base_concept) # 调用这行代码对应的处理能力，推进当前业务流程。
                    return concepts[:10], "none"  # 返回当前函数的处理结果或页面要渲染的结构。
                else:  # 处理上一个条件不成立时的备用逻辑。
                    return [base_concept] if base_concept else [], "api_empty"  # 返回当前函数的处理结果或页面要渲染的结构。

        except httpx.TimeoutException:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning(f"概念查询超时 code={code}")  # 记录运行日志，用于观察流程状态和排查问题。
            return [base_concept] if base_concept else [], "api_timeout"  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as e:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning(f"概念查询失败 code={code}: {e}")  # 记录运行日志，用于观察流程状态和排查问题。
            return [base_concept] if base_concept else [], str(type(e).__name__)  # 返回当前函数的处理结果或页面要渲染的结构。


# ======================================================================
# 工具函数
# ======================================================================

def _format_time(val) -> str:  # 定义 _format_time 函数，把这段可复用处理逻辑集中封装。
    """格式化时间为 HH:MM"""
    if not val or str(val) in ("", "nan", "None", "NaT"):  # 判断 not val or str(val) in ("", "nan", "None", "NaT")，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    s = str(val).strip() # 设置 s，保存后续处理需要使用的值。
    # 处理 datetime 对象
    if hasattr(val, "strftime"):  # 判断 hasattr(val, "strftime")，决定是否进入这个处理分支。
        return val.strftime("%H:%M")  # 返回当前函数的处理结果或页面要渲染的结构。
    if ":" in s:  # 判断 ":" in s，决定是否进入这个处理分支。
        parts = s.split(":") # 设置 parts，保存后续处理需要使用的值。
        return f"{parts[0].zfill(2)}:{parts[1].zfill(2)}"  # 返回当前函数的处理结果或页面要渲染的结构。
    # 处理纯数字时间戳（如 93000 → 09:30）
    if s.isdigit() and len(s) >= 4:  # 判断 s.isdigit() and len(s) >= 4，决定是否进入这个处理分支。
        s = s.zfill(6) # 设置 s，保存后续处理需要使用的值。
        return f"{s[:2]}:{s[2:4]}"  # 返回当前函数的处理结果或页面要渲染的结构。
    return s  # 返回当前函数的处理结果或页面要渲染的结构。


def _generate_reason(concepts: list[str], board: int) -> str:  # 定义 _generate_reason 函数，把这段可复用处理逻辑集中封装。
    """根据概念和连板数生成涨停原因"""
    if len(concepts) > 1:  # 判断 len(concepts) > 1，决定是否进入这个处理分支。
        return "+".join(concepts[:3])  # 返回当前函数的处理结果或页面要渲染的结构。
    elif concepts:  # 判断 concepts，决定是否进入这个处理分支。
        if board > 1:  # 判断 board > 1，决定是否进入这个处理分支。
            return f"{concepts[0]} {board}连板"  # 返回当前函数的处理结果或页面要渲染的结构。
        return concepts[0]  # 返回当前函数的处理结果或页面要渲染的结构。
    return ""  # 返回当前函数的处理结果或页面要渲染的结构。


async def collect_limitup_data(date: str) -> int:  # 定义 collect_limitup_data 函数，把这段可复用处理逻辑集中封装。
    """涨停池采集入口"""
    collector = LimitUpCollector() # 设置 collector，保存后续处理需要使用的值。
    return await collector.collect(date)  # 返回当前函数的处理结果或页面要渲染的结构。
