"""
文件说明：模拟数据导入脚本。
作用：用于离线初始化、回填、导入、清理或排查数据，不属于前端页面运行代码。
"""

import json  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。

# 将 backend/ 加入 sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)) # 调用这行代码对应的处理能力，推进当前业务流程。

from sqlmodel import Session  # 导入依赖模块或业务对象，供后续代码使用。
from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import (  # 导入依赖模块或业务对象，供后续代码使用。
    DailyMarket, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyLimitUp, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyFried, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyPromotion, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailySector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonTiger, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonSeat, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    MarketNews, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)


# === camelCase → snake_case 转换 ===
def camel_to_snake(name: str) -> str:  # 定义 camel_to_snake 函数，把这段可复用处理逻辑集中封装。
    """将 camelCase 转为 snake_case"""
    s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name) # 设置 s1，保存后续处理需要使用的值。
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1).lower()  # 返回当前函数的处理结果或页面要渲染的结构。


def convert_keys(data: dict) -> dict:  # 定义 convert_keys 函数，把这段可复用处理逻辑集中封装。
    """递归转换字典的 key 从 camelCase 到 snake_case"""
    if isinstance(data, dict):  # 判断 isinstance(data, dict)，决定是否进入这个处理分支。
        return {camel_to_snake(k): convert_keys(v) for k, v in data.items()}  # 返回当前函数的处理结果或页面要渲染的结构。
    if isinstance(data, list):  # 判断 isinstance(data, list)，决定是否进入这个处理分支。
        return [convert_keys(item) for item in data]  # 返回当前函数的处理结果或页面要渲染的结构。
    return data  # 返回当前函数的处理结果或页面要渲染的结构。


MOCK_DATE = "2026-02-07" # 设置 MOCK_DATE，保存后续处理需要使用的值。


def import_daily_market(data: dict, session: Session) -> None:  # 定义 import_daily_market 函数，把这段可复用处理逻辑集中封装。
    """导入 daily_market 表（含 sentimentHistory 多日数据）"""
    market = data["homeMarket"] # 设置 market，保存后续处理需要使用的值。
    sentiment = market["sentiment"] # 设置 sentiment，保存后续处理需要使用的值。
    distribution = market["distribution"] # 设置 distribution，保存后续处理需要使用的值。
    yesterday = data["yesterdayStats"] # 设置 yesterday，保存后续处理需要使用的值。

    # 解析指数数据
    indices = {idx["name"]: idx for idx in market["indices"]} # 设置 indices，保存后续处理需要使用的值。
    sh = indices.get("上证指数", {}) # 设置 sh，保存后续处理需要使用的值。
    sz = indices.get("深证成指", {}) # 设置 sz，保存后续处理需要使用的值。
    cy = indices.get("创业板指", {}) # 设置 cy，保存后续处理需要使用的值。
    north = indices.get("北向资金", {}) # 设置 north，保存后续处理需要使用的值。

    def parse_float(s: str) -> float:  # 定义 parse_float 函数，把这段可复用处理逻辑集中封装。
        """从 "+1.25%" 或 "2865.90" 或 "+85.4亿" 提取数字"""
        clean = s.replace("%", "").replace("亿", "").replace("+", "").strip() # 设置 clean，保存后续处理需要使用的值。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            return float(clean)  # 返回当前函数的处理结果或页面要渲染的结构。
        except (ValueError, TypeError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。

    def parse_amount(s: str) -> float:  # 定义 parse_amount 函数，把这段可复用处理逻辑集中封装。
        """从 "4500亿" 提取数字"""
        clean = s.replace("亿", "").strip() # 设置 clean，保存后续处理需要使用的值。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            return float(clean)  # 返回当前函数的处理结果或页面要渲染的结构。
        except (ValueError, TypeError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。

    # 主日期数据
    main_row = DailyMarket( # 设置 main_row，保存后续处理需要使用的值。
        date=MOCK_DATE, # 设置 date，保存后续处理需要使用的值。
        sh_index=parse_float(sh.get("value", "0")), # 设置 sh_index，保存后续处理需要使用的值。
        sz_index=parse_float(sz.get("value", "0")), # 设置 sz_index，保存后续处理需要使用的值。
        cy_index=parse_float(cy.get("value", "0")), # 设置 cy_index，保存后续处理需要使用的值。
        sh_change=parse_float(sh.get("change", "0")), # 设置 sh_change，保存后续处理需要使用的值。
        sz_change=parse_float(sz.get("change", "0")), # 设置 sz_change，保存后续处理需要使用的值。
        cy_change=parse_float(cy.get("change", "0")), # 设置 cy_change，保存后续处理需要使用的值。
        north_flow=parse_float(north.get("value", "0")), # 设置 north_flow，保存后续处理需要使用的值。
        total_amount=parse_amount(sh.get("amount", "0")) + parse_amount(sz.get("amount", "0")), # 设置 total_amount，保存后续处理需要使用的值。
        up_count=distribution.get("up", 0), # 设置 up_count，保存后续处理需要使用的值。
        down_count=distribution.get("down", 0), # 设置 down_count，保存后续处理需要使用的值。
        flat_count=distribution.get("flat", 0), # 设置 flat_count，保存后续处理需要使用的值。
        limit_up_count=sentiment.get("limitUpCount", 0), # 设置 limit_up_count，保存后续处理需要使用的值。
        limit_down_count=sentiment.get("limitDownCount", 0), # 设置 limit_down_count，保存后续处理需要使用的值。
        sentiment_score=sentiment.get("score", 0), # 设置 sentiment_score，保存后续处理需要使用的值。
        yesterday_score=75,  # 前一日评分（Mock 合理值）
        fried_rate=parse_float(sentiment.get("friedRate", "0")), # 设置 fried_rate，保存后续处理需要使用的值。
        yesterday_premium=parse_float(sentiment.get("yesterdayPremium", "0")), # 设置 yesterday_premium，保存后续处理需要使用的值。
        cycle_phase="climax", # 设置 cycle_phase，保存后续处理需要使用的值。
        created_at=datetime.now().isoformat(), # 设置 created_at，保存后续处理需要使用的值。
        # 昨日涨停表现
        yd_total_count=yesterday.get("totalCount", 0), # 设置 yd_total_count，保存后续处理需要使用的值。
        yd_avg_pct=yesterday.get("avgPct", 0.0), # 设置 yd_avg_pct，保存后续处理需要使用的值。
        yd_success_rate=yesterday.get("successRate", 0.0), # 设置 yd_success_rate，保存后续处理需要使用的值。
        yd_fail_rate=yesterday.get("failRate", 0.0), # 设置 yd_fail_rate，保存后续处理需要使用的值。
        yd_green_rate=yesterday.get("greenRate", 0.0), # 设置 yd_green_rate，保存后续处理需要使用的值。
        yd_profit_effect=yesterday.get("profitEffect", "Neutral"), # 设置 yd_profit_effect，保存后续处理需要使用的值。
    )
    session.add(main_row)  # 把数据对象加入数据库会话，准备后续提交保存。

    # sentimentHistory 其余日期数据（排除主日期）
    for item in data.get("sentimentHistory", []):  # 遍历数据集合，逐项执行同一套处理逻辑。
        d = item["date"] # 设置 d，保存后续处理需要使用的值。
        if d == MOCK_DATE:  # 判断 d == MOCK_DATE，决定是否进入这个处理分支。
            continue  # 主日期已经导入
        row = DailyMarket( # 设置 row，保存后续处理需要使用的值。
            date=d, # 设置 date，保存后续处理需要使用的值。
            sentiment_score=item.get("score", 0), # 设置 sentiment_score，保存后续处理需要使用的值。
            limit_up_count=item.get("limitUpCount", 0), # 设置 limit_up_count，保存后续处理需要使用的值。
            fried_rate=item.get("friedRate", 0.0), # 设置 fried_rate，保存后续处理需要使用的值。
            yesterday_premium=item.get("premium", 0.0), # 设置 yesterday_premium，保存后续处理需要使用的值。
            created_at=datetime.now().isoformat(), # 设置 created_at，保存后续处理需要使用的值。
        )
        session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。

    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
    print(f"  ✅ daily_market: 导入 {1 + len([i for i in data.get('sentimentHistory', []) if i['date'] != MOCK_DATE])} 条") # 调用这行代码对应的处理能力，推进当前业务流程。


def import_limitup(data: dict, session: Session) -> None:  # 定义 import_limitup 函数，把这段可复用处理逻辑集中封装。
    """导入 daily_limitup 表"""
    stocks = data.get("stocks", []) # 设置 stocks，保存后续处理需要使用的值。
    count = 0 # 设置 count，保存后续处理需要使用的值。
    for s in stocks:  # 遍历数据集合，逐项执行同一套处理逻辑。
        row = DailyLimitUp( # 设置 row，保存后续处理需要使用的值。
            date=MOCK_DATE, # 设置 date，保存后续处理需要使用的值。
            code=s["code"], # 设置 code，保存后续处理需要使用的值。
            name=s["name"], # 设置 name，保存后续处理需要使用的值。
            limit_pct=s["limitPct"], # 设置 limit_pct，保存后续处理需要使用的值。
            price=str(s["price"]), # 设置 price，保存后续处理需要使用的值。
            amount=s["amount"], # 设置 amount，保存后续处理需要使用的值。
            float_val=s["floatVal"], # 设置 float_val，保存后续处理需要使用的值。
            total_val=s["totalVal"], # 设置 total_val，保存后续处理需要使用的值。
            turnover=s["turnover"], # 设置 turnover，保存后续处理需要使用的值。
            seal_money=s["sealMoney"], # 设置 seal_money，保存后续处理需要使用的值。
            first_time=s["firstTime"], # 设置 first_time，保存后续处理需要使用的值。
            seal_time=s["sealTime"], # 设置 seal_time，保存后续处理需要使用的值。
            open_count=s["openCount"], # 设置 open_count，保存后续处理需要使用的值。
            board=s["board"], # 设置 board，保存后续处理需要使用的值。
            concepts=json.dumps(s["concepts"], ensure_ascii=False), # 设置 concepts，保存后续处理需要使用的值。
            reason=s["reason"], # 设置 reason，保存后续处理需要使用的值。
        )
        session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。
        count += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
    print(f"  ✅ daily_limitup: 导入 {count} 条") # 调用这行代码对应的处理能力，推进当前业务流程。


def import_fried(data: dict, session: Session) -> None:  # 定义 import_fried 函数，把这段可复用处理逻辑集中封装。
    """导入 daily_fried 表"""
    fried = data.get("friedStocks", []) # 设置 fried，保存后续处理需要使用的值。
    count = 0 # 设置 count，保存后续处理需要使用的值。
    for s in fried:  # 遍历数据集合，逐项执行同一套处理逻辑。
        row = DailyFried( # 设置 row，保存后续处理需要使用的值。
            date=MOCK_DATE, # 设置 date，保存后续处理需要使用的值。
            code=s["code"], # 设置 code，保存后续处理需要使用的值。
            name=s["name"], # 设置 name，保存后续处理需要使用的值。
            limit_pct=s["limitPct"], # 设置 limit_pct，保存后续处理需要使用的值。
            price=str(s["price"]), # 设置 price，保存后续处理需要使用的值。
            amount=s["amount"], # 设置 amount，保存后续处理需要使用的值。
            float_val=s["floatVal"], # 设置 float_val，保存后续处理需要使用的值。
            total_val=s["totalVal"], # 设置 total_val，保存后续处理需要使用的值。
            turnover=s["turnover"], # 设置 turnover，保存后续处理需要使用的值。
            seal_money=s["sealMoney"], # 设置 seal_money，保存后续处理需要使用的值。
            first_time=s["firstTime"], # 设置 first_time，保存后续处理需要使用的值。
            seal_time=s["sealTime"], # 设置 seal_time，保存后续处理需要使用的值。
            open_count=s["openCount"], # 设置 open_count，保存后续处理需要使用的值。
            board=s["board"], # 设置 board，保存后续处理需要使用的值。
            concepts=json.dumps(s["concepts"], ensure_ascii=False), # 设置 concepts，保存后续处理需要使用的值。
            reason=s["reason"], # 设置 reason，保存后续处理需要使用的值。
            max_limit_pct=s["maxLimitPct"], # 设置 max_limit_pct，保存后续处理需要使用的值。
            break_time=s["breakTime"], # 设置 break_time，保存后续处理需要使用的值。
        )
        session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。
        count += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
    print(f"  ✅ daily_fried: 导入 {count} 条") # 调用这行代码对应的处理能力，推进当前业务流程。


def import_promotion(data: dict, session: Session) -> None:  # 定义 import_promotion 函数，把这段可复用处理逻辑集中封装。
    """导入 daily_promotion 表"""
    stats = data.get("promotionStats", []) # 设置 stats，保存后续处理需要使用的值。
    count = 0 # 设置 count，保存后续处理需要使用的值。
    for p in stats:  # 遍历数据集合，逐项执行同一套处理逻辑。
        row = DailyPromotion( # 设置 row，保存后续处理需要使用的值。
            date=MOCK_DATE, # 设置 date，保存后续处理需要使用的值。
            from_board=p["fromBoard"], # 设置 from_board，保存后续处理需要使用的值。
            to_board=p["toBoard"], # 设置 to_board，保存后续处理需要使用的值。
            total=p["total"], # 设置 total，保存后续处理需要使用的值。
            success=p["success"], # 设置 success，保存后续处理需要使用的值。
            rate=p["rate"], # 设置 rate，保存后续处理需要使用的值。
        )
        session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。
        count += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
    print(f"  ✅ daily_promotion: 导入 {count} 条") # 调用这行代码对应的处理能力，推进当前业务流程。


def import_sectors(data: dict, session: Session) -> None:  # 定义 import_sectors 函数，把这段可复用处理逻辑集中封装。
    """导入 daily_sector 表（合并 sectorStats + sectorCatalysts + sectorFlows）"""
    stats = {s["name"]: s for s in data.get("sectorStats", [])} # 设置 stats，保存后续处理需要使用的值。
    catalysts = {c["sector"]: c for c in data.get("sectorCatalysts", [])} # 设置 catalysts，保存后续处理需要使用的值。
    flows = {f["sector"]: f for f in data.get("sectorFlows", [])} # 设置 flows，保存后续处理需要使用的值。

    all_sectors = set(stats.keys()) | set(catalysts.keys()) | set(flows.keys()) # 设置 all_sectors，保存后续处理需要使用的值。
    count = 0 # 设置 count，保存后续处理需要使用的值。
    for name in all_sectors:  # 遍历数据集合，逐项执行同一套处理逻辑。
        st = stats.get(name, {}) # 设置 st，保存后续处理需要使用的值。
        cat = catalysts.get(name, {}) # 设置 cat，保存后续处理需要使用的值。
        fl = flows.get(name, {}) # 设置 fl，保存后续处理需要使用的值。

        # 组装 capital_flow_detail JSON
        flow_detail = {} # 设置 flow_detail，保存后续处理需要使用的值。
        if fl:  # 判断 fl，决定是否进入这个处理分支。
            flow_detail = { # 设置 flow_detail，保存后续处理需要使用的值。
                "mainForce": fl.get("mainForce", {}), # 调用这行代码对应的处理能力，推进当前业务流程。
                "retail": fl.get("retail", {}), # 调用这行代码对应的处理能力，推进当前业务流程。
                "institution": fl.get("institution", {}), # 调用这行代码对应的处理能力，推进当前业务流程。
            }

        row = DailySector( # 设置 row，保存后续处理需要使用的值。
            date=MOCK_DATE, # 设置 date，保存后续处理需要使用的值。
            sector_name=name, # 设置 sector_name，保存后续处理需要使用的值。
            limit_up_count=st.get("limitUpCount", 0), # 设置 limit_up_count，保存后续处理需要使用的值。
            fried_count=st.get("friedCount", 0), # 设置 fried_count，保存后续处理需要使用的值。
            total_seal_money=st.get("totalSealMoney", 0.0), # 设置 total_seal_money，保存后续处理需要使用的值。
            sector_change=st.get("sectorChange", ""), # 设置 sector_change，保存后续处理需要使用的值。
            catalyst=cat.get("catalyst", ""), # 设置 catalyst，保存后续处理需要使用的值。
            logic=cat.get("logic", ""), # 设置 logic，保存后续处理需要使用的值。
            sustainability=cat.get("sustainability", ""), # 设置 sustainability，保存后续处理需要使用的值。
            net_inflow=fl.get("netInflow", 0.0), # 设置 net_inflow，保存后续处理需要使用的值。
            capital_flow_detail=json.dumps(flow_detail, ensure_ascii=False), # 设置 capital_flow_detail，保存后续处理需要使用的值。
        )
        session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。
        count += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
    print(f"  ✅ daily_sector: 导入 {count} 条") # 调用这行代码对应的处理能力，推进当前业务流程。


def import_dragon(data: dict, session: Session) -> None:  # 定义 import_dragon 函数，把这段可复用处理逻辑集中封装。
    """导入 dragon_tiger + dragon_seats 表"""
    dragons = data.get("dragonTiger", []) # 设置 dragons，保存后续处理需要使用的值。
    dragon_count = 0 # 设置 dragon_count，保存后续处理需要使用的值。
    seat_count = 0 # 设置 seat_count，保存后续处理需要使用的值。

    for d in dragons:  # 遍历数据集合，逐项执行同一套处理逻辑。
        dragon = DragonTiger( # 设置 dragon，保存后续处理需要使用的值。
            date=MOCK_DATE, # 设置 date，保存后续处理需要使用的值。
            code=d["code"], # 设置 code，保存后续处理需要使用的值。
            name=d["name"], # 设置 name，保存后续处理需要使用的值。
            price=str(d["price"]), # 设置 price，保存后续处理需要使用的值。
            limit_pct=d["limitPct"], # 设置 limit_pct，保存后续处理需要使用的值。
            reason=d["reason"], # 设置 reason，保存后续处理需要使用的值。
            net_amount=d["netAmount"], # 设置 net_amount，保存后续处理需要使用的值。
            type=d["type"], # 设置 type，保存后续处理需要使用的值。
            score=d["score"], # 设置 score，保存后续处理需要使用的值。
            composition=json.dumps(d["composition"], ensure_ascii=False), # 设置 composition，保存后续处理需要使用的值。
        )
        session.add(dragon)  # 把数据对象加入数据库会话，准备后续提交保存。
        session.flush()  # 获取 dragon.id
        dragon_count += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。

        # 导入席位
        for period in ["day1", "day3"]:  # 遍历数据集合，逐项执行同一套处理逻辑。
            period_data = d.get(period, {}) # 设置 period_data，保存后续处理需要使用的值。
            for direction, key in [("buy", "buySeats"), ("sell", "sellSeats")]:  # 遍历数据集合，逐项执行同一套处理逻辑。
                for seat in period_data.get(key, []):  # 遍历数据集合，逐项执行同一套处理逻辑。
                    seat_row = DragonSeat( # 设置 seat_row，保存后续处理需要使用的值。
                        dragon_id=dragon.id, # 设置 dragon_id，保存后续处理需要使用的值。
                        period=period, # 设置 period，保存后续处理需要使用的值。
                        direction=direction, # 设置 direction，保存后续处理需要使用的值。
                        seat_name=seat["name"], # 设置 seat_name，保存后续处理需要使用的值。
                        amount=seat["amount"], # 设置 amount，保存后续处理需要使用的值。
                        tag=seat["tag"], # 设置 tag，保存后续处理需要使用的值。
                    )
                    session.add(seat_row)  # 把数据对象加入数据库会话，准备后续提交保存。
                    seat_count += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。

    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
    print(f"  ✅ dragon_tiger: 导入 {dragon_count} 条") # 调用这行代码对应的处理能力，推进当前业务流程。
    print(f"  ✅ dragon_seats: 导入 {seat_count} 条") # 调用这行代码对应的处理能力，推进当前业务流程。


def import_news(data: dict, session: Session) -> None:  # 定义 import_news 函数，把这段可复用处理逻辑集中封装。
    """导入 market_news 表"""
    news = data.get("newsFeed", []) # 设置 news，保存后续处理需要使用的值。
    count = 0 # 设置 count，保存后续处理需要使用的值。
    for n in news:  # 遍历数据集合，逐项执行同一套处理逻辑。
        row = MarketNews( # 设置 row，保存后续处理需要使用的值。
            date=MOCK_DATE, # 设置 date，保存后续处理需要使用的值。
            time=n["time"], # 设置 time，保存后续处理需要使用的值。
            title=n["title"], # 设置 title，保存后续处理需要使用的值。
            type=n["type"], # 设置 type，保存后续处理需要使用的值。
        )
        session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。
        count += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。
    print(f"  ✅ market_news: 导入 {count} 条") # 调用这行代码对应的处理能力，推进当前业务流程。


def main():  # 定义 main 函数，把这段可复用处理逻辑集中封装。
    # 加载 JSON
    json_path = Path(__file__).resolve().parent / "mock_data.json" # 设置 json_path，保存后续处理需要使用的值。
    if not json_path.exists():  # 判断 not json_path.exists()，决定是否进入这个处理分支。
        print(f"❌ 找不到 {json_path}") # 调用这行代码对应的处理能力，推进当前业务流程。
        sys.exit(1) # 调用这行代码对应的处理能力，推进当前业务流程。

    with open(json_path, "r", encoding="utf-8") as f: # 打开上下文资源，并在代码块结束后自动清理。
        data = json.load(f) # 设置 data，保存后续处理需要使用的值。

    print("正在导入 mock 数据...") # 调用这行代码对应的处理能力，推进当前业务流程。

    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        import_daily_market(data, session) # 调用这行代码对应的处理能力，推进当前业务流程。
        import_limitup(data, session) # 调用这行代码对应的处理能力，推进当前业务流程。
        import_fried(data, session) # 调用这行代码对应的处理能力，推进当前业务流程。
        import_promotion(data, session) # 调用这行代码对应的处理能力，推进当前业务流程。
        import_sectors(data, session) # 调用这行代码对应的处理能力，推进当前业务流程。
        import_dragon(data, session) # 调用这行代码对应的处理能力，推进当前业务流程。
        import_news(data, session) # 调用这行代码对应的处理能力，推进当前业务流程。

    print("\n✅ 全部 mock 数据导入完成!") # 调用这行代码对应的处理能力，推进当前业务流程。

    # 验证数据量
    print("\n--- 数据完整性验证 ---") # 调用这行代码对应的处理能力，推进当前业务流程。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        from sqlmodel import select, func  # 导入依赖模块或业务对象，供后续代码使用。
        from app.models.tables import (  # 导入依赖模块或业务对象，供后续代码使用。
            DailyMarket, DailyLimitUp, DailyFried, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            DailyPromotion, DailySector, DragonTiger, DragonSeat, MarketNews, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )

        checks = [ # 设置 checks，保存后续处理需要使用的值。
            ("daily_market", session.exec(select(func.count()).select_from(DailyMarket)).one()),  # 执行数据库查询，读取后续接口或计算需要的数据。
            ("daily_limitup", session.exec(select(func.count()).select_from(DailyLimitUp)).one()),  # 执行数据库查询，读取后续接口或计算需要的数据。
            ("daily_fried", session.exec(select(func.count()).select_from(DailyFried)).one()),  # 执行数据库查询，读取后续接口或计算需要的数据。
            ("daily_promotion", session.exec(select(func.count()).select_from(DailyPromotion)).one()),  # 执行数据库查询，读取后续接口或计算需要的数据。
            ("daily_sector", session.exec(select(func.count()).select_from(DailySector)).one()),  # 执行数据库查询，读取后续接口或计算需要的数据。
            ("dragon_tiger", session.exec(select(func.count()).select_from(DragonTiger)).one()),  # 执行数据库查询，读取后续接口或计算需要的数据。
            ("dragon_seats", session.exec(select(func.count()).select_from(DragonSeat)).one()),  # 执行数据库查询，读取后续接口或计算需要的数据。
            ("market_news", session.exec(select(func.count()).select_from(MarketNews)).one()),  # 执行数据库查询，读取后续接口或计算需要的数据。
        ]
        for name, count in checks:  # 遍历数据集合，逐项执行同一套处理逻辑。
            print(f"  {name}: {count} 条") # 调用这行代码对应的处理能力，推进当前业务流程。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    main() # 调用这行代码对应的处理能力，推进当前业务流程。
