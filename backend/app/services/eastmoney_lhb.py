"""
文件说明：东方财富龙虎榜抓取服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

from typing import Any  # 导入依赖模块或业务对象，供后续代码使用。

import pandas as pd  # 导入依赖模块或业务对象，供后续代码使用。
import requests  # 导入依赖模块或业务对象，供后续代码使用。

_DETAIL_API_URL = "https://datacenter-web.eastmoney.com/api/data/v1/get" # 设置 _DETAIL_API_URL，保存后续处理需要使用的值。
_DETAIL_COLUMNS = ( # 设置 _DETAIL_COLUMNS，保存后续处理需要使用的值。
    "SECURITY_CODE,SECUCODE,SECURITY_NAME_ABBR,TRADE_DATE,EXPLAIN,CLOSE_PRICE," # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "CHANGE_RATE,BILLBOARD_NET_AMT,BILLBOARD_BUY_AMT,BILLBOARD_SELL_AMT," # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "BILLBOARD_DEAL_AMT,ACCUM_AMOUNT,DEAL_NET_RATIO,DEAL_AMOUNT_RATIO," # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "TURNOVERRATE,FREE_MARKET_CAP,EXPLANATION,D1_CLOSE_ADJCHRATE," # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "D2_CLOSE_ADJCHRATE,D5_CLOSE_ADJCHRATE,D10_CLOSE_ADJCHRATE,SECURITY_TYPE_CODE" # 执行当前语句，完成该位置对应的数据处理或流程控制。
)


def _format_trade_date(value: str) -> str:  # 定义 _format_trade_date 函数，把这段可复用处理逻辑集中封装。
    digits = "".join(ch for ch in str(value or "") if ch.isdigit()) # 设置 digits，保存后续处理需要使用的值。
    if len(digits) != 8:  # 判断 len(digits) != 8，决定是否进入这个处理分支。
        raise ValueError(f"invalid trade date: {value!r}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    return f"{digits[:4]}-{digits[4:6]}-{digits[6:]}"  # 返回当前函数的处理结果或页面要渲染的结构。


def _detail_params(start_date: str, end_date: str, page_number: int) -> dict[str, str]:  # 定义 _detail_params 函数，把这段可复用处理逻辑集中封装。
    start = _format_trade_date(start_date) # 设置 start，保存后续处理需要使用的值。
    end = _format_trade_date(end_date) # 设置 end，保存后续处理需要使用的值。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "sortColumns": "SECURITY_CODE,TRADE_DATE", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "sortTypes": "1,-1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "pageSize": "5000", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "pageNumber": str(page_number), # 调用这行代码对应的处理能力，推进当前业务流程。
        "reportName": "RPT_DAILYBILLBOARD_DETAILSNEW", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "columns": _DETAIL_COLUMNS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "source": "WEB", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "client": "WEB", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "filter": f"(TRADE_DATE<='{end}')(TRADE_DATE>='{start}')", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _fetch_detail_page(  # 定义 _fetch_detail_page 函数，把这段可复用处理逻辑集中封装。
    session: requests.Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    start_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    end_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    page_number: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    response = session.get( # 设置 response，保存后续处理需要使用的值。
        _DETAIL_API_URL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        params=_detail_params(start_date, end_date, page_number), # 设置 params，保存后续处理需要使用的值。
        timeout=20, # 设置 timeout，保存后续处理需要使用的值。
    )
    response.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。
    payload = response.json() # 设置 payload，保存后续处理需要使用的值。
    return payload.get("result") or {}  # 返回当前函数的处理结果或页面要渲染的结构。


def fetch_lhb_detail_overview(start_date: str, end_date: str) -> pd.DataFrame:  # 定义 fetch_lhb_detail_overview 函数，把这段可复用处理逻辑集中封装。
    """Fetch Eastmoney daily dragon-tiger overview without tqdm/stderr output."""
    rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    with requests.Session() as session: # 打开上下文资源，并在代码块结束后自动清理。
        first_page = _fetch_detail_page( # 设置 first_page，保存后续处理需要使用的值。
            session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            start_date=start_date, # 设置 start_date，保存后续处理需要使用的值。
            end_date=end_date, # 设置 end_date，保存后续处理需要使用的值。
            page_number=1, # 设置 page_number，保存后续处理需要使用的值。
        )
        rows.extend(first_page.get("data") or []) # 调用这行代码对应的处理能力，推进当前业务流程。
        total_pages = max(1, int(first_page.get("pages") or 1)) # 设置 total_pages，保存后续处理需要使用的值。

        for page_number in range(2, total_pages + 1):  # 遍历数据集合，逐项执行同一套处理逻辑。
            page = _fetch_detail_page( # 设置 page，保存后续处理需要使用的值。
                session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                start_date=start_date, # 设置 start_date，保存后续处理需要使用的值。
                end_date=end_date, # 设置 end_date，保存后续处理需要使用的值。
                page_number=page_number, # 设置 page_number，保存后续处理需要使用的值。
            )
            rows.extend(page.get("data") or []) # 调用这行代码对应的处理能力，推进当前业务流程。

    if not rows:  # 判断 not rows，决定是否进入这个处理分支。
        return pd.DataFrame()  # 返回当前函数的处理结果或页面要渲染的结构。

    frame = pd.DataFrame(rows) # 设置 frame，保存后续处理需要使用的值。
    if frame.empty:  # 判断 frame.empty，决定是否进入这个处理分支。
        return frame  # 返回当前函数的处理结果或页面要渲染的结构。

    frame = frame.rename( # 设置 frame，保存后续处理需要使用的值。
        columns={ # 设置 columns，保存后续处理需要使用的值。
            "SECURITY_CODE": "代码", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "SECURITY_NAME_ABBR": "名称", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "TRADE_DATE": "上榜日", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "EXPLAIN": "解读", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "CLOSE_PRICE": "收盘价", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "CHANGE_RATE": "涨跌幅", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "BILLBOARD_NET_AMT": "龙虎榜净买额", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "BILLBOARD_BUY_AMT": "龙虎榜买入额", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "BILLBOARD_SELL_AMT": "龙虎榜卖出额", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "BILLBOARD_DEAL_AMT": "龙虎榜成交额", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "ACCUM_AMOUNT": "市场总成交额", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "DEAL_NET_RATIO": "净买额占总成交比", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "DEAL_AMOUNT_RATIO": "成交额占总成交比", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "TURNOVERRATE": "换手率", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "FREE_MARKET_CAP": "流通市值", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "EXPLANATION": "上榜原因", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "D1_CLOSE_ADJCHRATE": "上榜后1日", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "D2_CLOSE_ADJCHRATE": "上榜后2日", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "D5_CLOSE_ADJCHRATE": "上榜后5日", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "D10_CLOSE_ADJCHRATE": "上榜后10日", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
    )
    frame.insert(0, "序号", range(1, len(frame) + 1)) # 调用这行代码对应的处理能力，推进当前业务流程。
    frame = frame.reindex( # 设置 frame，保存后续处理需要使用的值。
        columns=[ # 设置 columns，保存后续处理需要使用的值。
            "序号", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "代码", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "名称", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "上榜日", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "解读", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "收盘价", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "涨跌幅", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "龙虎榜净买额", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "龙虎榜买入额", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "龙虎榜卖出额", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "龙虎榜成交额", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "市场总成交额", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "净买额占总成交比", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "成交额占总成交比", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "换手率", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "流通市值", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "上榜原因", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "上榜后1日", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "上榜后2日", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "上榜后5日", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "上榜后10日", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ]
    )

    frame["上榜日"] = pd.to_datetime(frame["上榜日"], errors="coerce").dt.date # 调用这行代码对应的处理能力，推进当前业务流程。
    for column in [  # 遍历数据集合，逐项执行同一套处理逻辑。
        "收盘价", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "涨跌幅", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "龙虎榜净买额", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "龙虎榜买入额", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "龙虎榜卖出额", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "龙虎榜成交额", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "市场总成交额", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "净买额占总成交比", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "成交额占总成交比", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "换手率", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "流通市值", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "上榜后1日", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "上榜后2日", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "上榜后5日", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "上榜后10日", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        frame[column] = pd.to_numeric(frame[column], errors="coerce") # 调用这行代码对应的处理能力，推进当前业务流程。

    return frame  # 返回当前函数的处理结果或页面要渲染的结构。
