"""
文件说明：采集器公共基类和结果结构。
作用：负责从外部数据源抓取或解析原始数据，供同步流程写入数据库。
"""

import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import random  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("collector") # 设置 logger，保存后续处理需要使用的值。


class CollectorAbortError(Exception):  # 定义 CollectorAbortError 类，用来描述数据模型、配置或业务对象。
    """全局错误次数超限，终止本轮采集"""
    pass # 执行当前语句，完成该位置对应的数据处理或流程控制。


class BaseCollector:  # 定义 BaseCollector 类，用来描述数据模型、配置或业务对象。
    MIN_DELAY = 0.5 # 设置 MIN_DELAY，保存后续处理需要使用的值。
    MAX_DELAY = 1.5 # 设置 MAX_DELAY，保存后续处理需要使用的值。
    _global_error_count = 0 # 设置 _global_error_count，保存后续处理需要使用的值。
    MAX_GLOBAL_ERRORS = 5 # 设置 MAX_GLOBAL_ERRORS，保存后续处理需要使用的值。

    async def throttled_request(self, func, *args, **kwargs):  # 定义 throttled_request 函数，把这段可复用处理逻辑集中封装。
        """带随机延迟和全局错误预算的请求封装"""
        if BaseCollector._global_error_count >= self.MAX_GLOBAL_ERRORS:  # 判断 BaseCollector._global_error_count >= self.MAX_GLOBAL_ERRORS，决定是否进入这个处理分支。
            raise CollectorAbortError("全局错误次数超限，终止本轮采集")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
        delay = random.uniform(self.MIN_DELAY, self.MAX_DELAY) # 设置 delay，保存后续处理需要使用的值。
        await asyncio.sleep(delay)  # 等待异步任务完成，再继续执行后面的逻辑。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            return await asyncio.to_thread(func, *args, **kwargs)  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as e:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            if self._is_network_error(e):  # 判断 self._is_network_error(e)，决定是否进入这个处理分支。
                BaseCollector._global_error_count += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
                logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
                    f"全局错误计数: {BaseCollector._global_error_count}/{self.MAX_GLOBAL_ERRORS}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                )
            raise # 执行当前语句，完成该位置对应的数据处理或流程控制。

    @staticmethod # 给下面的函数或类添加框架约定的额外能力。
    def _is_network_error(e: Exception) -> bool:  # 定义 _is_network_error 函数，把这段可复用处理逻辑集中封装。
        """仅统计网络/HTTP错误，不统计业务空数据"""
        error_types = (ConnectionError, TimeoutError, OSError) # 设置 error_types，保存后续处理需要使用的值。
        if isinstance(e, error_types):  # 判断 isinstance(e, error_types)，决定是否进入这个处理分支。
            return True  # 返回当前函数的处理结果或页面要渲染的结构。
        error_msg = str(e).lower() # 设置 error_msg，保存后续处理需要使用的值。
        return any(kw in error_msg for kw in ["429", "403", "timeout", "connection"])  # 返回当前函数的处理结果或页面要渲染的结构。

    @staticmethod # 给下面的函数或类添加框架约定的额外能力。
    def reset_error_count():  # 定义 reset_error_count 函数，把这段可复用处理逻辑集中封装。
        BaseCollector._global_error_count = 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
