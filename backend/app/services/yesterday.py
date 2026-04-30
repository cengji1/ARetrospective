"""
文件说明：昨日涨停表现服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

import logging  # 导入依赖模块或业务对象，供后续代码使用。

import akshare as ak  # 导入依赖模块或业务对象，供后续代码使用。
import pandas as pd  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, select  # 导入依赖模块或业务对象，供后续代码使用。
from sqlalchemy import func  # 导入依赖模块或业务对象，供后续代码使用。

from app.collectors.base import BaseCollector  # 导入依赖模块或业务对象，供后续代码使用。
from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import DailyMarket, DailyLimitUp, DailyFried  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("service.yesterday") # 设置 logger，保存后续处理需要使用的值。


class YesterdayCalculator(BaseCollector):  # 定义 YesterdayCalculator 类，用来描述数据模型、配置或业务对象。

    async def calculate(self, date: str) -> int:  # 定义 calculate 函数，把这段可复用处理逻辑集中封装。
        date_nodash = date.replace("-", "") # 设置 date_nodash，保存后续处理需要使用的值。
        logger.info(f"[yesterday] 开始计算 date={date}")  # 记录运行日志，用于观察流程状态和排查问题。

        # 1. 获取昨日涨停今日表现
        total_count = 0 # 设置 total_count，保存后续处理需要使用的值。
        avg_pct = 0.0 # 设置 avg_pct，保存后续处理需要使用的值。
        success_rate = fail_rate = green_rate = 0.0 # 设置 success_rate，保存后续处理需要使用的值。
        profit_effect = "Neutral" # 设置 profit_effect，保存后续处理需要使用的值。

        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            df = await self.throttled_request( # 设置 df，保存后续处理需要使用的值。
                ak.stock_zt_pool_previous_em, date=date_nodash # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
        except Exception as e:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            # 上游请求失败必须让步骤失败，避免把结果误写成 0。
            logger.error(  # 记录运行日志，用于观察流程状态和排查问题。
                f"[yesterday] stock_zt_pool_previous_em 失败 date={date}: {e}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                exc_info=True, # 设置 exc_info，保存后续处理需要使用的值。
            )
            raise RuntimeError(f"yesterday upstream fetch failed: {e}") from e  # 主动抛出异常，中止当前流程并把错误交给上层处理。

        if df is not None and not df.empty:  # 判断 df is not None and not df.empty，决定是否进入这个处理分支。
            pct_col = None # 设置 pct_col，保存后续处理需要使用的值。
            for col in df.columns:  # 遍历数据集合，逐项执行同一套处理逻辑。
                col_name = str(col) # 设置 col_name，保存后续处理需要使用的值。
                if "涨跌幅" in col_name or "pct" in col_name.lower():  # 判断 "涨跌幅" in col_name or "pct" in col_name.lower()，决定是否进入这个处理分支。
                    pct_col = col # 设置 pct_col，保存后续处理需要使用的值。
                    break # 执行当前语句，完成该位置对应的数据处理或流程控制。

            if pct_col is None:  # 判断 pct_col is None，决定是否进入这个处理分支。
                cols = ",".join(str(c) for c in df.columns) # 设置 cols，保存后续处理需要使用的值。
                raise RuntimeError(  # 主动抛出异常，中止当前流程并把错误交给上层处理。
                    f"yesterday pct column missing, date={date}, columns={cols}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                )

            pcts = pd.to_numeric(df[pct_col], errors="coerce").dropna() # 设置 pcts，保存后续处理需要使用的值。
            if pcts.empty:  # 判断 pcts.empty，决定是否进入这个处理分支。
                raise RuntimeError(f"yesterday pct data empty after parse, date={date}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

            total_count = int(len(pcts)) # 设置 total_count，保存后续处理需要使用的值。
            avg_pct = round(float(pcts.mean()), 2) # 设置 avg_pct，保存后续处理需要使用的值。
            success_rate = round(float((pcts > 0).sum()) / total_count * 100, 1) # 设置 success_rate，保存后续处理需要使用的值。
            fail_rate = round(float((pcts < -3).sum()) / total_count * 100, 1) # 设置 fail_rate，保存后续处理需要使用的值。
            green_rate = round(float((pcts < 0).sum()) / total_count * 100, 1) # 设置 green_rate，保存后续处理需要使用的值。

            if success_rate >= 50:  # 判断 success_rate >= 50，决定是否进入这个处理分支。
                profit_effect = "Strong" # 设置 profit_effect，保存后续处理需要使用的值。
            elif success_rate >= 30:  # 判断 success_rate >= 30，决定是否进入这个处理分支。
                profit_effect = "Neutral" # 设置 profit_effect，保存后续处理需要使用的值。
            else:  # 处理上一个条件不成立时的备用逻辑。
                profit_effect = "Weak" # 设置 profit_effect，保存后续处理需要使用的值。

        # 2. 计算 limit_up_count 和 fried_rate
        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            limitup_count = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
                select(func.count()).select_from(DailyLimitUp)  # 执行数据库查询，读取后续接口或计算需要的数据。
                .where(DailyLimitUp.date == date) # 调用这行代码对应的处理能力，推进当前业务流程。
            ).one() # 调用这行代码对应的处理能力，推进当前业务流程。

            fried_count = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
                select(func.count()).select_from(DailyFried)  # 执行数据库查询，读取后续接口或计算需要的数据。
                .where(DailyFried.date == date) # 调用这行代码对应的处理能力，推进当前业务流程。
            ).one() # 调用这行代码对应的处理能力，推进当前业务流程。

        total_zt = limitup_count + fried_count # 设置 total_zt，保存后续处理需要使用的值。
        fried_rate = round(fried_count / total_zt * 100, 1) if total_zt > 0 else 0.0 # 设置 fried_rate，保存后续处理需要使用的值。

        # 3. 更新 daily_market
        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            market = session.get(DailyMarket, date) # 设置 market，保存后续处理需要使用的值。
            if not market:  # 判断 not market，决定是否进入这个处理分支。
                logger.warning(f"[yesterday] daily_market 无 {date} 记录，跳过更新")  # 记录运行日志，用于观察流程状态和排查问题。
                return 0  # 返回当前函数的处理结果或页面要渲染的结构。

            market.yd_total_count = total_count # 执行当前语句，完成该位置对应的数据处理或流程控制。
            market.yd_avg_pct = avg_pct # 执行当前语句，完成该位置对应的数据处理或流程控制。
            market.yd_success_rate = success_rate # 执行当前语句，完成该位置对应的数据处理或流程控制。
            market.yd_fail_rate = fail_rate # 执行当前语句，完成该位置对应的数据处理或流程控制。
            market.yd_green_rate = green_rate # 执行当前语句，完成该位置对应的数据处理或流程控制。
            market.yd_profit_effect = profit_effect # 执行当前语句，完成该位置对应的数据处理或流程控制。
            market.yesterday_premium = avg_pct # 执行当前语句，完成该位置对应的数据处理或流程控制。
            market.limit_up_count = limitup_count # 执行当前语句，完成该位置对应的数据处理或流程控制。
            market.fried_rate = fried_rate # 执行当前语句，完成该位置对应的数据处理或流程控制。

            session.add(market)  # 把数据对象加入数据库会话，准备后续提交保存。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

        logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
            f"[yesterday] 更新完成 date={date} " # 执行当前语句，完成该位置对应的数据处理或流程控制。
            f"yd_total={total_count} yd_avg={avg_pct}% " # 执行当前语句，完成该位置对应的数据处理或流程控制。
            f"limitup={limitup_count} fried_rate={fried_rate}%" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        return 1  # 成功更新 daily_market


async def calculate_yesterday(date: str) -> int:  # 定义 calculate_yesterday 函数，把这段可复用处理逻辑集中封装。
    """昨日涨停表现计算入口"""
    calc = YesterdayCalculator() # 设置 calc，保存后续处理需要使用的值。
    return await calc.calculate(date)  # 返回当前函数的处理结果或页面要渲染的结构。
