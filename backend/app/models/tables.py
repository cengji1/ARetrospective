"""
文件说明：核心数据库表结构定义。
作用：集中声明市场、涨停、龙虎榜、用户记录、缓存和同步日志等 SQLite 表。
"""

from sqlmodel import Field  # 导入依赖模块或业务对象，供后续代码使用。

from app.models.base import CamelSQLModel  # 导入依赖模块或业务对象，供后续代码使用。


class NewsNowCache(CamelSQLModel, table=True):  # 定义 NewsNowCache 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "newsnow_cache" # 设置 __tablename__，保存后续处理需要使用的值。
    __table_args__ = ( # 设置 __table_args__，保存后续处理需要使用的值。
        {"sqlite_autoincrement": True}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    id: int | None = Field(default=None, primary_key=True)  # 自增主键
    source_id: str = Field(index=True)                      # NewsNow 来源 ID
    item_id: str = Field(index=True)                        # 新闻在来源内的唯一 ID
    title: str = ""                                         # 新闻标题
    url: str = ""                                           # PC 端原文链接
    mobile_url: str = ""                                    # 移动端原文链接
    pub_date: str = ""                                      # 发布时间
    extra_info: str = ""                                    # 来源附加信息
    source_name: str = ""                                   # 来源名称
    source_title: str = ""                                  # 来源栏目标题
    updated_time: str = ""                                  # 来源更新时间
    fetched_at: int = 0                                     # 抓取入库时间戳


# ===================================================================
# 1. daily_market（每日市场概况）
# ===================================================================
class DailyMarket(CamelSQLModel, table=True):  # 定义 DailyMarket 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "daily_market" # 设置 __tablename__，保存后续处理需要使用的值。

    date: str = Field(primary_key=True)           # "2026-02-07"
    sh_index: float = 0.0                          # 上证指数收盘价
    sz_index: float = 0.0                          # 深证成指收盘价
    cy_index: float = 0.0                          # 创业板指收盘价
    sh_change: float = 0.0                         # 上证涨幅（%）
    sz_change: float = 0.0                         # 深证涨幅（%）
    cy_change: float = 0.0                         # 创业板涨幅（%）
    north_flow: float = 0.0                        # 北向资金净流入（亿元）
    total_amount: float = 0.0                      # 两市成交额（亿元）
    up_count: int = 0                              # 上涨家数
    down_count: int = 0                            # 下跌家数
    flat_count: int = 0                            # 平盘家数
    limit_up_count: int = 0                        # 涨停家数
    limit_down_count: int = 0                      # 跌停家数
    sentiment_score: int = 0                       # 情绪评分（0-100）
    yesterday_score: int = 0                       # 昨日情绪评分
    fried_rate: float = 0.0                        # 炸板率（纯数字，如 15.5，不带 %）
    yesterday_premium: float = 0.0                 # 昨日涨停今日溢价（纯数字，如 2.3）
    cycle_phase: str = ""                          # 周期阶段 freezing/chaos/brewing/consensus/climax/ebb
    created_at: str = ""                           # 入库时间

    # === 合并自原 daily_yesterday 表 ===
    yd_total_count: int = 0                        # 昨日涨停总数
    yd_avg_pct: float = 0.0                        # 昨日涨停今日平均涨幅
    yd_success_rate: float = 0.0                   # 成功率（今日继续上涨的比例）
    yd_fail_rate: float = 0.0                      # 失败率
    yd_green_rate: float = 0.0                     # 绿盘率
    yd_profit_effect: str = "Neutral"              # 'Strong'|'Neutral'|'Weak'
    cycle_confidence: int = 0                      # 周期判定置信度（0~100），由 sentiment 服务写入


# ===================================================================
# 2. daily_limitup（每日涨停个股）
# ===================================================================
class DailyLimitUp(CamelSQLModel, table=True):  # 定义 DailyLimitUp 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "daily_limitup" # 设置 __tablename__，保存后续处理需要使用的值。
    __table_args__ = ( # 设置 __table_args__，保存后续处理需要使用的值。
        {"sqlite_autoincrement": True}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    id: int | None = Field(default=None, primary_key=True)  # 自增主键
    date: str = Field(index=True)                  # 外键关联 daily_market.date
    code: str = ""                                  # 股票代码
    name: str = ""                                  # 股票名称
    limit_pct: float = 0.0                         # 涨停幅度（%）
    price: str = ""                                # 收盘价，保持 string
    amount: float = 0.0                            # 成交额
    float_val: float = 0.0                         # 流通市值
    total_val: float = 0.0                         # 总市值
    turnover: float = 0.0                          # 换手率（%）
    seal_money: float = 0.0                        # 封单额
    first_time: str = ""                           # 首次涨停时间 "09:25"
    seal_time: str = ""                            # 封板时间 "09:25"
    open_count: int = 0                            # 开板次数
    board: int = 1                                 # 连板数
    concepts: str = "[]"                           # 概念标签 JSON 数组
    reason: str = ""                               # 涨停原因


# ===================================================================
# 3. daily_fried（每日炸板个股）
# ===================================================================
class DailyFried(CamelSQLModel, table=True):  # 定义 DailyFried 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "daily_fried" # 设置 __tablename__，保存后续处理需要使用的值。
    __table_args__ = ( # 设置 __table_args__，保存后续处理需要使用的值。
        {"sqlite_autoincrement": True}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    id: int | None = Field(default=None, primary_key=True)  # 自增主键
    date: str = Field(index=True)                           # 交易日期
    code: str = ""                                          # 股票代码
    name: str = ""                                          # 股票名称
    limit_pct: float = 0.0                         # 当前涨跌幅
    price: str = ""                                # 价格，保持 string
    amount: float = 0.0                             # 成交额
    float_val: float = 0.0                          # 流通市值
    total_val: float = 0.0                          # 总市值
    turnover: float = 0.0                           # 换手率（%）
    seal_money: float = 0.0                        # 炸板股此字段通常为 0
    first_time: str = ""                            # 首次触及涨停时间
    seal_time: str = ""                            # 炸板股此字段通常为空
    open_count: int = 0                             # 开板次数
    board: int = 0                                  # 连板数
    concepts: str = "[]"                           # JSON
    reason: str = ""                                # 炸板原因或题材原因
    max_limit_pct: float = 0.0                     # 最高涨幅
    break_time: str = ""                           # 首次炸板时间 "10:25"


# ===================================================================
# 4. daily_promotion（每日晋级统计）
# ===================================================================
class DailyPromotion(CamelSQLModel, table=True):  # 定义 DailyPromotion 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "daily_promotion" # 设置 __tablename__，保存后续处理需要使用的值。
    __table_args__ = ( # 设置 __table_args__，保存后续处理需要使用的值。
        {"sqlite_autoincrement": True}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    id: int | None = Field(default=None, primary_key=True)  # 自增主键
    date: str = Field(index=True)                           # 交易日期
    from_board: int = 0                            # 起始板数
    to_board: int = 0                              # 目标板数
    total: int = 0                                 # 拟晋级总数
    success: int = 0                               # 成功数
    rate: float = 0.0                              # 成功率（%）


# ===================================================================
# 5. daily_sector（每日板块统计）
# ===================================================================
class DailySector(CamelSQLModel, table=True):  # 定义 DailySector 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "daily_sector" # 设置 __tablename__，保存后续处理需要使用的值。
    __table_args__ = ( # 设置 __table_args__，保存后续处理需要使用的值。
        {"sqlite_autoincrement": True}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    id: int | None = Field(default=None, primary_key=True)  # 自增主键
    date: str = Field(index=True)                           # 交易日期
    sector_name: str = ""                          # 板块名称
    limit_up_count: int = 0                        # 涨停家数
    fried_count: int = 0                           # 炸板家数
    total_seal_money: float = 0.0                  # 总封板资金
    sector_change: str = ""                        # 板块涨幅 string
    catalyst: str = ""                             # 催化因素（允许为空）
    logic: str = ""                                # 投资逻辑（允许为空）
    sustainability: str = ""                       # high/medium/low（允许为空）
    net_inflow: float = 0.0                        # 板块资金净流入
    capital_flow_detail: str = "{}"                # 资金流向 JSON


# ===================================================================
# 6. dragon_tiger（龙虎榜个股）
# ===================================================================
class DragonTiger(CamelSQLModel, table=True):  # 定义 DragonTiger 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "dragon_tiger" # 设置 __tablename__，保存后续处理需要使用的值。
    __table_args__ = ( # 设置 __table_args__，保存后续处理需要使用的值。
        {"sqlite_autoincrement": True}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    id: int | None = Field(default=None, primary_key=True)  # 自增主键
    date: str = Field(index=True)                           # 交易日期
    code: str = ""                                          # 股票代码
    name: str = ""                                          # 股票名称
    price: str = ""                                # 价格，保持 string
    limit_pct: float = 0.0                         # 当日涨跌幅
    reason: str = ""                               # 上榜原因
    net_amount: float = 0.0                        # 净买入额
    type: str = ""                                 # "机构榜"|"混合榜"|"游资榜"
    score: int = 0                                 # 评分 0-100
    composition: str = "{}"                        # JSON: {"institution":45,...}


# ===================================================================
# 7. dragon_seats（龙虎榜席位）
# ===================================================================
class DragonSeat(CamelSQLModel, table=True):  # 定义 DragonSeat 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "dragon_seats" # 设置 __tablename__，保存后续处理需要使用的值。
    __table_args__ = ( # 设置 __table_args__，保存后续处理需要使用的值。
        {"sqlite_autoincrement": True}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    id: int | None = Field(default=None, primary_key=True)  # 自增主键
    dragon_id: int = Field(foreign_key="dragon_tiger.id")   # 关联 dragon_tiger.id
    period: str = ""                               # 'day1' | 'day3'
    direction: str = ""                            # 'buy' | 'sell'
    seat_name: str = ""                            # 席位名称
    amount: float = 0.0                            # 金额
    tag: str = ""                                  # "机构"|"游资"|"北向"|"散户"|"量化"


# ===================================================================
# 7.5 dragon_sector
# ===================================================================
class DragonSector(CamelSQLModel, table=True):  # 定义 DragonSector 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "dragon_sector" # 设置 __tablename__，保存后续处理需要使用的值。
    __table_args__ = ( # 设置 __table_args__，保存后续处理需要使用的值。
        {"sqlite_autoincrement": True}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    id: int | None = Field(default=None, primary_key=True)  # 自增主键
    date: str = Field(index=True)                           # 交易日期
    code: str = Field(index=True)                           # 龙虎榜股票代码
    sectors: str = "[]"                                     # 所属板块 JSON 数组
    source: str = ""                                        # 板块来源


# ===================================================================
# 8. market_news
# ===================================================================
class MarketNews(CamelSQLModel, table=True):  # 定义 MarketNews 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "market_news" # 设置 __tablename__，保存后续处理需要使用的值。
    __table_args__ = ( # 设置 __table_args__，保存后续处理需要使用的值。
        {"sqlite_autoincrement": True}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    id: int | None = Field(default=None, primary_key=True)  # 自增主键
    date: str = Field(index=True)                           # 新闻日期
    time: str = ""                                 # "14:35"
    title: str = ""                                # 新闻标题
    type: str = "normal"                           # 'red'|'warn'|'normal'


# ===================================================================
# 9. trade_calendar（交易日历）
# ===================================================================
class TradeCalendar(CamelSQLModel, table=True):  # 定义 TradeCalendar 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "trade_calendar" # 设置 __tablename__，保存后续处理需要使用的值。

    date: str = Field(primary_key=True)            # "2026-02-07"
    is_open: bool = True                           # 是否交易日
    pre_date: str | None = None                    # 上一交易日
    next_date: str | None = None                   # 下一交易日


# ===================================================================
# 10~14. 用户数据表
# ===================================================================
class UserTrade(CamelSQLModel, table=True):  # 定义 UserTrade 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "user_trades" # 设置 __tablename__，保存后续处理需要使用的值。

    id: str = Field(primary_key=True)              # UUID string
    date: str = ""                                 # 交易日期
    type: str = ""                                 # 'buy'|'sell'
    code: str = ""                                 # 股票代码
    name: str = ""                                 # 股票名称
    price: float = 0.0                             # number（不是 string）
    quantity: int = 0                              # 买入或卖出数量
    reason: str = ""                               # 交易理由
    pnl: float | None = None                       # 盈亏（卖出时填写）
    created_at: int = 0                            # 毫秒时间戳


class UserDiary(CamelSQLModel, table=True):  # 定义 UserDiary 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "user_diary" # 设置 __tablename__，保存后续处理需要使用的值。

    date: str = Field(primary_key=True)            # 日记日期
    content: str = ""                              # 复盘日记内容


class UserWatchPlan(CamelSQLModel, table=True):  # 定义 UserWatchPlan 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "user_watchplan" # 设置 __tablename__，保存后续处理需要使用的值。

    id: str = Field(primary_key=True)              # UUID string
    date: str = ""                                 # 计划日期
    code: str = ""                                 # 股票代码
    name: str = ""                                 # 股票名称
    current_board: int = 0                         # 当前连板高度
    reason: str = ""                               # 关注理由
    strategy: str = ""                             # 观察或交易策略
    created_at: int = 0                            # 毫秒时间戳


class UserWatchList(CamelSQLModel, table=True):  # 定义 UserWatchList 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "user_watchlist" # 设置 __tablename__，保存后续处理需要使用的值。

    code: str = Field(primary_key=True)            # 自选股股票代码


class UserChecklist(CamelSQLModel, table=True):  # 定义 UserChecklist 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "user_checklist" # 设置 __tablename__，保存后续处理需要使用的值。

    date: str = Field(primary_key=True)            # 清单日期
    item_id: str = Field(primary_key=True)         # 清单项 ID


# ===================================================================
# 15~16. intraday snapshots and candidate pool
# ===================================================================
class IntradayCandidate(CamelSQLModel, table=True):  # 定义 IntradayCandidate 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "intraday_candidate" # 设置 __tablename__，保存后续处理需要使用的值。

    date: str = Field(primary_key=True, index=True)  # 交易日期
    code: str = Field(primary_key=True)              # 股票代码
    name: str = ""                                   # 股票名称
    snapshot_time: str = ""                          # 快照时间
    latest_price: float = 0.0                        # 最新价
    pct_change: float = 0.0                          # 最新涨跌幅
    open_pct: float = 0.0                            # 开盘涨跌幅
    high_pct: float = 0.0                            # 盘中最高涨跌幅
    turnover: float = 0.0                            # 换手率
    amount: float = 0.0                              # 成交额
    volume: float = 0.0                              # 成交量
    limit_up_price: float = 0.0                      # 涨停价
    distance_to_limit: float = 0.0                   # 距离涨停的涨幅差
    hit_limit_up: bool = False                       # 是否触及涨停
    candidate_score: float = 0.0                     # 候选股评分
    signal: str = ""                                 # 盘中信号说明
    auction_price: float = 0.0                       # 集合竞价价格
    auction_amount: float = 0.0                      # 集合竞价成交额
    auction_volume: float = 0.0                      # 集合竞价成交量
    auction_at_limit: bool = False                   # 集合竞价是否涨停价
    auction_time: str = ""                           # 集合竞价时间


class IntradaySnapshot(CamelSQLModel, table=True):  # 定义 IntradaySnapshot 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "intraday_snapshot" # 设置 __tablename__，保存后续处理需要使用的值。

    date: str = Field(primary_key=True)            # 交易日期
    snapshot_time: str = ""                        # 快照生成时间
    market_open: bool = False                      # 当时是否开盘
    total_candidates: int = 0                      # 候选股总数
    at_limit_count: int = 0                        # 当前涨停数量
    hit_limit_count: int = 0                       # 曾触及涨停数量
    auction_limit_count: int = 0                   # 集合竞价涨停数量
    max_auction_amount: float = 0.0                # 最大集合竞价成交额
    max_auction_code: str = ""                     # 最大集合竞价成交额股票代码
    max_auction_name: str = ""                     # 最大集合竞价成交额股票名称


# ===================================================================
# 16.5 auction snapshot cache (date + mode)
# ===================================================================
class AuctionSnapshotCache(CamelSQLModel, table=True):  # 定义 AuctionSnapshotCache 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "auction_snapshot_cache" # 设置 __tablename__，保存后续处理需要使用的值。

    date: str = Field(primary_key=True, index=True)                 # 交易日期
    mode: str = Field(primary_key=True, index=True, default="live") # 快照模式：live 或 close
    snapshot_time: str = ""                                         # 快照时间
    payload: str = ""                                               # 完整快照 JSON
    updated_at: str = ""                                            # 缓存更新时间


# ===================================================================
# 16.6 chart snapshot index
# ===================================================================
class ChartSnapshot(CamelSQLModel, table=True):  # 定义 ChartSnapshot 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "chart_snapshot" # 设置 __tablename__，保存后续处理需要使用的值。

    date: str = Field(primary_key=True, index=True)  # 请求日期
    code: str = Field(primary_key=True)              # 股票代码
    chart_type: str = Field(primary_key=True)        # 图表类型，如 kline
    trade_date: str = ""                             # 图表对应交易日
    source: str = ""                                 # 图表数据来源
    file_path: str = ""                              # 本地图表文件路径
    file_size: int = 0                               # 文件大小（字节）
    available: bool = False                          # 文件是否可用
    updated_at: str = ""                             # 更新时间


# ===================================================================
# 16.7 external wind snapshot cache (one row per A-share trade date)
# ===================================================================
class ExternalWindSnapshot(CamelSQLModel, table=True):  # 定义 ExternalWindSnapshot 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "external_wind_snapshot" # 设置 __tablename__，保存后续处理需要使用的值。

    trade_date: str = Field(primary_key=True, index=True)  # A 股交易日期
    as_of: str = ""                                        # 外围数据截至时间
    payload: str = ""                                      # 外围风向快照 JSON
    finalized: bool = False                                # 是否已最终确认
    updated_at: str = ""                                   # 更新时间


# ===================================================================
# 16.8 jiuyan action snapshot
# ===================================================================
class JiuyanActionSnapshot(CamelSQLModel, table=True):  # 定义 JiuyanActionSnapshot 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "jiuyan_action_snapshot" # 设置 __tablename__，保存后续处理需要使用的值。

    date: str = Field(primary_key=True, index=True)  # 交易日期
    source_url: str = ""                             # 九眼复盘原文链接
    diagram_url: str = ""                            # 九眼复盘图片链接
    board_count: int = 0                             # 板块数量
    stock_count: int = 0                             # 股票数量
    payload: str = ""                                # 原始解析结果 JSON
    fetched_at: str = ""                             # 抓取时间


class JiuyanActionBoard(CamelSQLModel, table=True):  # 定义 JiuyanActionBoard 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "jiuyan_action_board" # 设置 __tablename__，保存后续处理需要使用的值。
    __table_args__ = ( # 设置 __table_args__，保存后续处理需要使用的值。
        {"sqlite_autoincrement": True}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    id: int | None = Field(default=None, primary_key=True)  # 自增主键
    date: str = Field(index=True)                           # 交易日期
    board_order: int = Field(default=0, index=True)          # 板块排序
    name: str = Field(default="", index=True)                # 板块名称
    stock_count: int = 0                                     # 板块内股票数
    topic_reason: str = ""                                   # 板块题材原因
    source_url: str = ""                                     # 原文链接
    fetched_at: str = ""                                     # 抓取时间


class JiuyanActionStock(CamelSQLModel, table=True):  # 定义 JiuyanActionStock 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "jiuyan_action_stock" # 设置 __tablename__，保存后续处理需要使用的值。
    __table_args__ = ( # 设置 __table_args__，保存后续处理需要使用的值。
        {"sqlite_autoincrement": True}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    id: int | None = Field(default=None, primary_key=True)  # 自增主键
    date: str = Field(index=True)                           # 交易日期
    board_order: int = Field(default=0, index=True)          # 所属板块排序
    board_name: str = Field(default="", index=True)          # 所属板块名称
    stock_order: int = Field(default=0, index=True)          # 股票在板块内排序
    code: str = Field(default="", index=True)                # 股票代码
    name: str = ""                                           # 股票名称
    latest_price: str = ""                                   # 最新价
    board_hint: str = ""                                     # 连板/首板提示
    pct_change: str = ""                                     # 涨跌幅
    limit_time: str = ""                                     # 涨停时间
    analysis_title: str = ""                                 # 分析标题
    analysis: str = ""                                       # 个股分析正文
    article_url: str = ""                                    # 相关文章链接
    article_id: str = ""                                     # 文章 ID
    source_url: str = ""                                     # 原文链接
    fetched_at: str = ""                                     # 抓取时间


# Backward-compatible aliases during the jiuyang -> jiuyan rename.
JiuYangActionSnapshot = JiuyanActionSnapshot # 设置 JiuYangActionSnapshot，保存后续处理需要使用的值。
JiuYangActionBoard = JiuyanActionBoard # 设置 JiuYangActionBoard，保存后续处理需要使用的值。
JiuYangActionStock = JiuyanActionStock # 设置 JiuYangActionStock，保存后续处理需要使用的值。


# ===================================================================
# 16.9 web search evidence cache
# ===================================================================
class WebSearchCache(CamelSQLModel, table=True):  # 定义 WebSearchCache 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "web_search_cache" # 设置 __tablename__，保存后续处理需要使用的值。

    cache_key: str = Field(primary_key=True)       # 缓存唯一键
    trade_date: str = Field(index=True)            # 交易日期
    entity_type: str = Field(index=True)           # 实体类型，如 stock/sector
    entity_key: str = Field(index=True)            # 实体标识，如股票代码
    query: str = ""                                # 搜索关键词
    payload: str = ""                              # 搜索结果 JSON
    source_count: int = 0                          # 来源数量
    evidence_count: int = 0                        # 证据条数
    created_at: str = ""                           # 创建时间
    expires_at: str = ""                           # 过期时间


# ===================================================================
# 16.10 stock diagnosis cache
# ===================================================================
class StockDiagnosisCache(CamelSQLModel, table=True):  # 定义 StockDiagnosisCache 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "stock_diagnosis_cache" # 设置 __tablename__，保存后续处理需要使用的值。

    cache_key: str = Field(primary_key=True)       # 缓存唯一键
    trade_date: str = Field(index=True)            # 诊断对应交易日期
    code: str = Field(index=True)                  # 股票代码
    mode: str = ""                                 # 诊断模式
    payload: str = ""                              # 诊断结果 JSON
    updated_at: str = ""                           # 更新时间
    expires_at: str = ""                           # 过期时间


# ===================================================================
# 16.11 market structure cache
# ===================================================================
class MarketStructureCache(CamelSQLModel, table=True):  # 定义 MarketStructureCache 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "market_structure_cache" # 设置 __tablename__，保存后续处理需要使用的值。

    cache_key: str = Field(primary_key=True)       # 缓存唯一键
    trade_date: str = Field(index=True)            # 市场结构对应交易日期
    mode: str = ""                                 # 分析模式
    payload: str = ""                              # 市场结构结果 JSON
    updated_at: str = ""                           # 更新时间
    expires_at: str = ""                           # 过期时间


# ===================================================================
# 16.12 stock theme analysis cache
# ===================================================================
class StockThemeAnalysisCache(CamelSQLModel, table=True):  # 定义 StockThemeAnalysisCache 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "stock_theme_analysis_cache" # 设置 __tablename__，保存后续处理需要使用的值。

    cache_key: str = Field(primary_key=True)       # 缓存唯一键
    trade_date: str = Field(index=True)            # 题材分析对应交易日期
    code: str = Field(index=True)                  # 股票代码
    payload: str = ""                              # 题材分析结果 JSON
    updated_at: str = ""                           # 更新时间


# ===================================================================
# 17. sync_log（同步日志）
# ===================================================================
class SyncLog(CamelSQLModel, table=True):  # 定义 SyncLog 类，用来描述数据模型、配置或业务对象。
    __tablename__ = "sync_log" # 设置 __tablename__，保存后续处理需要使用的值。

    id: int | None = Field(default=None, primary_key=True)  # 自增主键
    date: str = Field(index=True)          # 同步的目标日期
    timestamp: str = ""                    # 执行时间 (YYYY-MM-DD HH:MM:SS)
    results: str = ""                      # JSON string: {"limitup": "success:54", ...}
    success_count: int = 0                 # 成功步骤数
    total_count: int = 0                   # 总步骤数
