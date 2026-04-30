"""
文件说明：龙虎榜板块补全采集器。
作用：负责从外部数据源抓取或解析原始数据，供同步流程写入数据库。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import random  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Any  # 导入依赖模块或业务对象，供后续代码使用。

import httpx  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, delete, select  # 导入依赖模块或业务对象，供后续代码使用。

from app.collectors.base import BaseCollector  # 导入依赖模块或业务对象，供后续代码使用。
from app.collectors.dabanke import DABANKE_BASE, REQUEST_HEADERS, _extract_sector_tags  # 导入依赖模块或业务对象，供后续代码使用。
from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import DailyFried, DailyLimitUp, DragonSector, DragonTiger  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("collector.dragon_sector") # 设置 logger，保存后续处理需要使用的值。

MAX_RETRY = 3 # 设置 MAX_RETRY，保存后续处理需要使用的值。
BATCH_SIZE = 8 # 设置 BATCH_SIZE，保存后续处理需要使用的值。


def _normalize_code(value: Any) -> str:  # 定义 _normalize_code 函数，把这段可复用处理逻辑集中封装。
    digits = re.sub(r"\D", "", str(value or "")) # 设置 digits，保存后续处理需要使用的值。
    if len(digits) >= 6:  # 判断 len(digits) >= 6，决定是否进入这个处理分支。
        return digits[-6:]  # 返回当前函数的处理结果或页面要渲染的结构。
    return str(value or "").strip()  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_concepts_json(raw: str) -> list[str]:  # 定义 _parse_concepts_json 函数，把这段可复用处理逻辑集中封装。
    if not raw:  # 判断 not raw，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        parsed = json.loads(raw) # 设置 parsed，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    if not isinstance(parsed, list):  # 判断 not isinstance(parsed, list)，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。

    result: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for item in parsed:  # 遍历数据集合，逐项执行同一套处理逻辑。
        text = str(item or "").strip() # 设置 text，保存后续处理需要使用的值。
        if not text or text in seen:  # 判断 not text or text in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(text) # 调用这行代码对应的处理能力，推进当前业务流程。
        result.append(text) # 调用这行代码对应的处理能力，推进当前业务流程。
    return result[:10]  # 返回当前函数的处理结果或页面要渲染的结构。


def _dedup_tags(values: list[str]) -> list[str]:  # 定义 _dedup_tags 函数，把这段可复用处理逻辑集中封装。
    result: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for value in values:  # 遍历数据集合，逐项执行同一套处理逻辑。
        text = str(value or "").strip() # 设置 text，保存后续处理需要使用的值。
        if not text or text in seen:  # 判断 not text or text in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(text) # 调用这行代码对应的处理能力，推进当前业务流程。
        result.append(text) # 调用这行代码对应的处理能力，推进当前业务流程。
    return result[:10]  # 返回当前函数的处理结果或页面要渲染的结构。


class DragonSectorCollector(BaseCollector):  # 定义 DragonSectorCollector 类，用来描述数据模型、配置或业务对象。
    async def collect(self, date: str) -> int:  # 定义 collect 函数，把这段可复用处理逻辑集中封装。
        logger.info("[dragon_sector] collect start date=%s", date)  # 记录运行日志，用于观察流程状态和排查问题。

        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            dragon_codes = sorted( # 设置 dragon_codes，保存后续处理需要使用的值。
                {
                    _normalize_code(item) # 调用这行代码对应的处理能力，推进当前业务流程。
                    for item in session.exec(  # 遍历数据集合，逐项执行同一套处理逻辑。
                        select(DragonTiger.code).where(DragonTiger.date == date)  # 执行数据库查询，读取后续接口或计算需要的数据。
                    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
                    if _normalize_code(item)  # 判断 _normalize_code(item)，决定是否进入这个处理分支。
                }
            )

            if not dragon_codes:  # 判断 not dragon_codes，决定是否进入这个处理分支。
                session.exec(delete(DragonSector).where(DragonSector.date == date))  # 执行数据库查询，读取后续接口或计算需要的数据。
                session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
                logger.info("[dragon_sector] no dragon codes date=%s", date)  # 记录运行日志，用于观察流程状态和排查问题。
                return 0  # 返回当前函数的处理结果或页面要渲染的结构。

            sector_map, source_map = self._load_seed_map( # 调用这行代码对应的处理能力，推进当前业务流程。
                date=date, # 设置 date，保存后续处理需要使用的值。
                codes=dragon_codes, # 设置 codes，保存后续处理需要使用的值。
                session=session, # 设置 session，保存后续处理需要使用的值。
            )

        missing_codes = [code for code in dragon_codes if code not in sector_map] # 设置 missing_codes，保存后续处理需要使用的值。
        if missing_codes:  # 判断 missing_codes，决定是否进入这个处理分支。
            dabanke_map = await self._load_dabanke_map(missing_codes) # 设置 dabanke_map，保存后续处理需要使用的值。
            for code, sectors in dabanke_map.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
                if not sectors:  # 判断 not sectors，决定是否进入这个处理分支。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                sector_map[code] = sectors # 执行当前语句，完成该位置对应的数据处理或流程控制。
                source_map[code] = "dabanke" # 执行当前语句，完成该位置对应的数据处理或流程控制。

        missing_codes = [code for code in dragon_codes if code not in sector_map] # 设置 missing_codes，保存后续处理需要使用的值。
        if missing_codes:  # 判断 missing_codes，决定是否进入这个处理分支。
            with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
                history_map = self._load_history_map( # 设置 history_map，保存后续处理需要使用的值。
                    date=date, # 设置 date，保存后续处理需要使用的值。
                    codes=missing_codes, # 设置 codes，保存后续处理需要使用的值。
                    session=session, # 设置 session，保存后续处理需要使用的值。
                )
            for code, sectors in history_map.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
                if not sectors:  # 判断 not sectors，决定是否进入这个处理分支。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                sector_map[code] = sectors # 执行当前语句，完成该位置对应的数据处理或流程控制。
                source_map[code] = "history" # 执行当前语句，完成该位置对应的数据处理或流程控制。

        rows = [ # 设置 rows，保存后续处理需要使用的值。
            DragonSector( # 调用这行代码对应的处理能力，推进当前业务流程。
                date=date, # 设置 date，保存后续处理需要使用的值。
                code=code, # 设置 code，保存后续处理需要使用的值。
                sectors=json.dumps(sectors, ensure_ascii=False), # 设置 sectors，保存后续处理需要使用的值。
                source=source_map.get(code, ""), # 设置 source，保存后续处理需要使用的值。
            )
            for code, sectors in sorted(sector_map.items())  # 遍历数据集合，逐项执行同一套处理逻辑。
            if sectors  # 判断 sectors，决定是否进入这个处理分支。
        ]

        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            session.exec(delete(DragonSector).where(DragonSector.date == date))  # 执行数据库查询，读取后续接口或计算需要的数据。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
            for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
                session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

        logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
            "[dragon_sector] collect done date=%s mapped=%s total=%s missing=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            len(rows), # 调用这行代码对应的处理能力，推进当前业务流程。
            len(dragon_codes), # 调用这行代码对应的处理能力，推进当前业务流程。
            len(dragon_codes) - len(rows), # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        return len(rows)  # 返回当前函数的处理结果或页面要渲染的结构。

    def _load_seed_map(  # 定义 _load_seed_map 函数，把这段可复用处理逻辑集中封装。
        self, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        *,
        date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        codes: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ) -> tuple[dict[str, list[str]], dict[str, str]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        result: dict[str, list[str]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
        source_map: dict[str, str] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。

        limitup_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyLimitUp.code, DailyLimitUp.concepts)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(DailyLimitUp.date == date) # 调用这行代码对应的处理能力，推进当前业务流程。
            .where(DailyLimitUp.code.in_(codes))  # type: ignore[arg-type]
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
        for code, concepts_raw in limitup_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            parsed = _parse_concepts_json(str(concepts_raw or "")) # 设置 parsed，保存后续处理需要使用的值。
            if not parsed:  # 判断 not parsed，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            key = _normalize_code(code) # 设置 key，保存后续处理需要使用的值。
            if not key:  # 判断 not key，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            result[key] = parsed # 执行当前语句，完成该位置对应的数据处理或流程控制。
            source_map[key] = "limitup" # 执行当前语句，完成该位置对应的数据处理或流程控制。

        missing_codes = [code for code in codes if code not in result] # 设置 missing_codes，保存后续处理需要使用的值。
        if not missing_codes:  # 判断 not missing_codes，决定是否进入这个处理分支。
            return result, source_map  # 返回当前函数的处理结果或页面要渲染的结构。

        fried_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DailyFried.code, DailyFried.concepts)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(DailyFried.date == date) # 调用这行代码对应的处理能力，推进当前业务流程。
            .where(DailyFried.code.in_(missing_codes))  # type: ignore[arg-type]
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
        for code, concepts_raw in fried_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            parsed = _parse_concepts_json(str(concepts_raw or "")) # 设置 parsed，保存后续处理需要使用的值。
            if not parsed:  # 判断 not parsed，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            key = _normalize_code(code) # 设置 key，保存后续处理需要使用的值。
            if not key:  # 判断 not key，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            result[key] = parsed # 执行当前语句，完成该位置对应的数据处理或流程控制。
            source_map[key] = "fried" # 执行当前语句，完成该位置对应的数据处理或流程控制。

        return result, source_map  # 返回当前函数的处理结果或页面要渲染的结构。

    def _load_history_map(  # 定义 _load_history_map 函数，把这段可复用处理逻辑集中封装。
        self, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        *,
        date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        codes: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ) -> dict[str, list[str]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if not codes:  # 判断 not codes，决定是否进入这个处理分支。
            return {}  # 返回当前函数的处理结果或页面要渲染的结构。

        rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(DragonSector.code, DragonSector.sectors, DragonSector.date)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(DragonSector.code.in_(codes))  # type: ignore[arg-type]
            .where(DragonSector.date < date) # 调用这行代码对应的处理能力，推进当前业务流程。
            .order_by(DragonSector.code, DragonSector.date.desc()) # 调用这行代码对应的处理能力，推进当前业务流程。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

        result: dict[str, list[str]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for code, sectors_raw, _record_date in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            key = _normalize_code(code) # 设置 key，保存后续处理需要使用的值。
            if not key or key in result:  # 判断 not key or key in result，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            parsed = _parse_concepts_json(str(sectors_raw or "")) # 设置 parsed，保存后续处理需要使用的值。
            if parsed:  # 判断 parsed，决定是否进入这个处理分支。
                result[key] = parsed # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return result  # 返回当前函数的处理结果或页面要渲染的结构。

    async def _load_dabanke_map(self, codes: list[str]) -> dict[str, list[str]]:  # 定义 _load_dabanke_map 函数，把这段可复用处理逻辑集中封装。
        result: dict[str, list[str]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if not codes:  # 判断 not codes，决定是否进入这个处理分支。
            return result  # 返回当前函数的处理结果或页面要渲染的结构。

        async with httpx.AsyncClient(timeout=12.0, follow_redirects=True) as client: # 调用这行代码对应的处理能力，推进当前业务流程。
            for index, code in enumerate(codes, start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
                sectors = await self._fetch_dabanke_sectors(client, code) # 设置 sectors，保存后续处理需要使用的值。
                if sectors:  # 判断 sectors，决定是否进入这个处理分支。
                    result[code] = sectors # 执行当前语句，完成该位置对应的数据处理或流程控制。

                if index < len(codes):  # 判断 index < len(codes)，决定是否进入这个处理分支。
                    await asyncio.sleep(random.uniform(0.5, 1.3))  # 等待异步任务完成，再继续执行后面的逻辑。
                    if index % BATCH_SIZE == 0:  # 判断 index % BATCH_SIZE == 0，决定是否进入这个处理分支。
                        await asyncio.sleep(2)  # 等待异步任务完成，再继续执行后面的逻辑。

        return result  # 返回当前函数的处理结果或页面要渲染的结构。

    async def _fetch_dabanke_sectors(  # 定义 _fetch_dabanke_sectors 函数，把这段可复用处理逻辑集中封装。
        self, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        client: httpx.AsyncClient, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ) -> list[str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        url = f"{DABANKE_BASE}/gupiao-{code}.html" # 设置 url，保存后续处理需要使用的值。
        html = await self._fetch_html(client, url, code) # 设置 html，保存后续处理需要使用的值。
        if not html:  # 判断 not html，决定是否进入这个处理分支。
            return []  # 返回当前函数的处理结果或页面要渲染的结构。

        return _dedup_tags(_extract_sector_tags(html))  # 返回当前函数的处理结果或页面要渲染的结构。

    async def _fetch_html(  # 定义 _fetch_html 函数，把这段可复用处理逻辑集中封装。
        self, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        client: httpx.AsyncClient, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        url: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ) -> str | None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for attempt in range(MAX_RETRY):  # 遍历数据集合，逐项执行同一套处理逻辑。
            try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                response = await client.get(url, headers=REQUEST_HEADERS) # 设置 response，保存后续处理需要使用的值。
                if response.status_code == 404:  # 判断 response.status_code == 404，决定是否进入这个处理分支。
                    return None  # 返回当前函数的处理结果或页面要渲染的结构。
                if response.status_code in {403, 429}:  # 判断 response.status_code in {403, 429}，决定是否进入这个处理分支。
                    raise RuntimeError(f"blocked:{response.status_code}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
                response.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。
                return response.text  # 返回当前函数的处理结果或页面要渲染的结构。
            except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                if attempt >= MAX_RETRY - 1:  # 判断 attempt >= MAX_RETRY - 1，决定是否进入这个处理分支。
                    logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                        "[dragon_sector] fetch failed code=%s url=%s err=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        code, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        exc, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    )
                    return None  # 返回当前函数的处理结果或页面要渲染的结构。
                await asyncio.sleep((1.2 ** attempt) + random.uniform(0.2, 0.8))  # 等待异步任务完成，再继续执行后面的逻辑。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。


async def collect_dragon_sector_data(date: str) -> int:  # 定义 collect_dragon_sector_data 函数，把这段可复用处理逻辑集中封装。
    collector = DragonSectorCollector() # 设置 collector，保存后续处理需要使用的值。
    return await collector.collect(date)  # 返回当前函数的处理结果或页面要渲染的结构。
