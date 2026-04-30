"""
文件说明：市场新闻采集器。
作用：负责从外部数据源抓取或解析原始数据，供同步流程写入数据库。
"""

import logging  # 导入依赖模块或业务对象，供后续代码使用。

import akshare as ak  # 导入依赖模块或业务对象，供后续代码使用。
import pandas as pd  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, delete  # 导入依赖模块或业务对象，供后续代码使用。

from app.collectors.base import BaseCollector  # 导入依赖模块或业务对象，供后续代码使用。
from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import MarketNews  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("collector.news") # 设置 logger，保存后续处理需要使用的值。

# type 分类关键词
RED_KEYWORDS = ["利好", "重大", "突破", "大涨", "暴涨"] # 设置 RED_KEYWORDS，保存后续处理需要使用的值。
WARN_KEYWORDS = ["风险", "警告", "暴跌", "利空", "退市"] # 设置 WARN_KEYWORDS，保存后续处理需要使用的值。


def classify_news_type(title: str) -> str:  # 定义 classify_news_type 函数，把这段可复用处理逻辑集中封装。
    """按关键词分类新闻 type"""
    for kw in RED_KEYWORDS:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if kw in title:  # 判断 kw in title，决定是否进入这个处理分支。
            return "red"  # 返回当前函数的处理结果或页面要渲染的结构。
    for kw in WARN_KEYWORDS:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if kw in title:  # 判断 kw in title，决定是否进入这个处理分支。
            return "warn"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "normal"  # 返回当前函数的处理结果或页面要渲染的结构。


class NewsCollector(BaseCollector):  # 定义 NewsCollector 类，用来描述数据模型、配置或业务对象。

    async def collect(self, date: str) -> int:  # 定义 collect 函数，把这段可复用处理逻辑集中封装。
        logger.info(f"[news] 开始采集 date={date}")  # 记录运行日志，用于观察流程状态和排查问题。

        df = None # 设置 df，保存后续处理需要使用的值。
        # 尝试主接口
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            df = await self.throttled_request(ak.stock_news_em) # 设置 df，保存后续处理需要使用的值。
        except Exception as e:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning(f"[news] stock_news_em 调用失败: {e}")  # 记录运行日志，用于观察流程状态和排查问题。

        # 备选接口
        if df is None or df.empty:  # 判断 df is None or df.empty，决定是否进入这个处理分支。
            try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                df = await self.throttled_request(ak.stock_info_global_em) # 设置 df，保存后续处理需要使用的值。
            except Exception as e2:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                logger.warning(f"[news] stock_info_global_em 也失败: {e2}")  # 记录运行日志，用于观察流程状态和排查问题。

        if df is None or df.empty:  # 判断 df is None or df.empty，决定是否进入这个处理分支。
            logger.info(f"[news] 无新闻数据 date={date}")  # 记录运行日志，用于观察流程状态和排查问题。
            return 0  # 返回当前函数的处理结果或页面要渲染的结构。

        # 自动检测列名
        time_col = _find_time_col(df) # 设置 time_col，保存后续处理需要使用的值。
        title_col = _find_title_col(df) # 设置 title_col，保存后续处理需要使用的值。

        if not time_col or not title_col:  # 判断 not time_col or not title_col，决定是否进入这个处理分支。
            logger.warning(f"[news] 无法识别列名: {list(df.columns)}")  # 记录运行日志，用于观察流程状态和排查问题。
            return 0  # 返回当前函数的处理结果或页面要渲染的结构。

        # 解析并筛选
        records: list[MarketNews] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for _, row in df.iterrows():  # 遍历数据集合，逐项执行同一套处理逻辑。
            raw_time = str(row.get(time_col, "")) # 设置 raw_time，保存后续处理需要使用的值。
            title = str(row.get(title_col, "")).strip() # 设置 title，保存后续处理需要使用的值。

            if not title or title == "nan":  # 判断 not title or title == "nan"，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                dt = pd.to_datetime(raw_time) # 设置 dt，保存后续处理需要使用的值。
                news_date = dt.strftime("%Y-%m-%d") # 设置 news_date，保存后续处理需要使用的值。
                news_time = dt.strftime("%H:%M") # 设置 news_time，保存后续处理需要使用的值。
            except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                logger.debug("[news] skip row with unparseable time date=%s raw=%r", date, raw_time)  # 记录运行日志，用于观察流程状态和排查问题。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            if news_date != date:  # 判断 news_date != date，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

            records.append(MarketNews( # 调用这行代码对应的处理能力，推进当前业务流程。
                date=date, # 设置 date，保存后续处理需要使用的值。
                time=news_time, # 设置 time，保存后续处理需要使用的值。
                title=title[:200], # 设置 title，保存后续处理需要使用的值。
                type=classify_news_type(title), # 设置 type，保存后续处理需要使用的值。
            ))

        if not records:  # 判断 not records，决定是否进入这个处理分支。
            logger.info(f"[news] {date} 无相关新闻")  # 记录运行日志，用于观察流程状态和排查问题。
            return 0  # 返回当前函数的处理结果或页面要渲染的结构。

        # 只保留最新 50 条
        records = records[:50] # 设置 records，保存后续处理需要使用的值。

        # 幂等写入
        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            session.exec(delete(MarketNews).where(MarketNews.date == date))  # 执行数据库查询，读取后续接口或计算需要的数据。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
            for rec in records:  # 遍历数据集合，逐项执行同一套处理逻辑。
                session.add(rec)  # 把数据对象加入数据库会话，准备后续提交保存。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

        logger.info(f"[news] 采集完成 date={date} 记录={len(records)}")  # 记录运行日志，用于观察流程状态和排查问题。
        return len(records)  # 返回当前函数的处理结果或页面要渲染的结构。


def _find_time_col(df) -> str | None:  # 定义 _find_time_col 函数，把这段可复用处理逻辑集中封装。
    for col in df.columns:  # 遍历数据集合，逐项执行同一套处理逻辑。
        c = str(col) # 设置 c，保存后续处理需要使用的值。
        if "时间" in c or "发布" in c or "日期" in c:  # 判断 "时间" in c or "发布" in c or "日期" in c，决定是否进入这个处理分支。
            return col  # 返回当前函数的处理结果或页面要渲染的结构。
    return df.columns[0] if len(df.columns) >= 2 else None  # 返回当前函数的处理结果或页面要渲染的结构。


def _find_title_col(df) -> str | None:  # 定义 _find_title_col 函数，把这段可复用处理逻辑集中封装。
    for col in df.columns:  # 遍历数据集合，逐项执行同一套处理逻辑。
        c = str(col) # 设置 c，保存后续处理需要使用的值。
        if "标题" in c or "新闻" in c or "内容" in c:  # 判断 "标题" in c or "新闻" in c or "内容" in c，决定是否进入这个处理分支。
            return col  # 返回当前函数的处理结果或页面要渲染的结构。
    return df.columns[1] if len(df.columns) >= 2 else None  # 返回当前函数的处理结果或页面要渲染的结构。


async def collect_news_data(date: str) -> int:  # 定义 collect_news_data 函数，把这段可复用处理逻辑集中封装。
    """新闻采集入口"""
    collector = NewsCollector() # 设置 collector，保存后续处理需要使用的值。
    return await collector.collect(date)  # 返回当前函数的处理结果或页面要渲染的结构。
