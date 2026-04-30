"""
文件说明：个股题材分析服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。
from collections import defaultdict  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Any  # 导入依赖模块或业务对象，供后续代码使用。

from sqlmodel import SQLModel, Session, select  # 导入依赖模块或业务对象，供后续代码使用。

from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.responses import (  # 导入依赖模块或业务对象，供后续代码使用。
    StockThemeAnalysisResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    StockThemeBattleLegResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    StockThemeBattleResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    StockThemeBoardGroupResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    StockThemeBoardResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    StockThemeBoardStockResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    StockThemeBoardSummaryResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    StockThemeCatalystResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    StockThemeEvidenceResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    StockThemeTagResponse, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.models.tables import (  # 导入依赖模块或业务对象，供后续代码使用。
    DailyFried, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailyLimitUp, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailySector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonSector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ExternalWindSnapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    JiuyanActionBoard, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    JiuyanActionStock, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    StockThemeAnalysisCache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.services.board_aliases import canonicalize_board_label  # 导入依赖模块或业务对象，供后续代码使用。
from app.utils.date_utils import get_next_trade_day, resolve_date  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("service.stock_theme_analysis") # 设置 logger，保存后续处理需要使用的值。

THEME_ANALYSIS_VERSION = "stock_theme_analysis_v1" # 设置 THEME_ANALYSIS_VERSION，保存后续处理需要使用的值。
_CACHE_TABLE_READY = False # 设置 _CACHE_TABLE_READY，保存后续处理需要使用的值。
ANALYSIS_MODE_CLOSE = "close" # 设置 ANALYSIS_MODE_CLOSE，保存后续处理需要使用的值。
ANALYSIS_MODE_EXTERNAL = "external" # 设置 ANALYSIS_MODE_EXTERNAL，保存后续处理需要使用的值。
_GENERIC_JIUYAN_BOARD_NAMES = {"公告", "其他", "ST板块"} # 设置 _GENERIC_JIUYAN_BOARD_NAMES，保存后续处理需要使用的值。
ROLE_ORDER = { # 设置 ROLE_ORDER，保存后续处理需要使用的值。
    "leader": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "core": 1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "elastic": 2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "late_follower": 3, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "isolated": 4, # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
ROLE_CATALYST_WEIGHTS = { # 设置 ROLE_CATALYST_WEIGHTS，保存后续处理需要使用的值。
    "leader": 3.4, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "core": 2.4, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "elastic": 1.5, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "late_follower": 0.9, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "isolated": 0.6, # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
THEME_STATUS_ORDER = { # 设置 THEME_STATUS_ORDER，保存后续处理需要使用的值。
    "known": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "emerging": 1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "uncertain": 2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
}


def _build_manual_board_reason_map(rows: list[JiuyanActionBoard]) -> dict[str, tuple[str, str]]:  # 定义 _build_manual_board_reason_map 函数，把这段可复用处理逻辑集中封装。
    mapping: dict[str, tuple[str, str]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        board_name = str(row.name or "").strip() # 设置 board_name，保存后续处理需要使用的值。
        topic_reason = str(row.topic_reason or "").strip() # 设置 topic_reason，保存后续处理需要使用的值。
        if not board_name or not topic_reason or board_name in _GENERIC_JIUYAN_BOARD_NAMES:  # 判断 not board_name or not topic_reason or board_name in _GENERIC_JIUYAN_BOARD_NAMES，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        canonical = canonicalize_board_label(board_name, "") # 设置 canonical，保存后续处理需要使用的值。
        current = mapping.get(canonical.key) # 设置 current，保存后续处理需要使用的值。
        if current is None or len(topic_reason) > len(current[1]):  # 判断 current is None or len(topic_reason) > len(current[1])，决定是否进入这个处理分支。
            mapping[canonical.key] = (board_name, topic_reason) # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return mapping  # 返回当前函数的处理结果或页面要渲染的结构。


def _match_manual_board_reason(  # 定义 _match_manual_board_reason 函数，把这段可复用处理逻辑集中封装。
    *,
    label: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    reason_hint: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    manual_reason_map: dict[str, tuple[str, str]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[str, str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _ = reason_hint # 设置 _，保存后续处理需要使用的值。
    canonical = canonicalize_board_label(str(label or "").strip(), "") # 设置 canonical，保存后续处理需要使用的值。
    return manual_reason_map.get(canonical.key, ("", ""))  # 返回当前函数的处理结果或页面要渲染的结构。

THEME_DEFINITIONS: tuple[dict[str, Any], ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {
        "key": "software_services", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "软件与算力服务链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_key": "ai_compute", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_label": "AI算力链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "算力", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "算力租赁", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "算力服务", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "算力基建", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "集群算力", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "智算", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "智算中心", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "大模型", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "ai", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "aigc", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "deepseek", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "openclaw", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "数据中心", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "云服务", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "软件服务", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "it服务", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "计算机软件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "人工智能", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "机器学习", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "云计算", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "华为算力", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "腾讯合作", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "腾讯云", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
    },
    {
        "key": "communications_optics", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "通信与光模块链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_key": "ai_compute", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_label": "AI算力链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "光模块", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "cpo", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "硅光", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "光通信", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "光器件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "通信设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "通信服务", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "800g", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "1.6t", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "交换机", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "cxl", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
    },
    {
        "key": "semiconductor_hardware", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "半导体与硬件链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_key": "ai_compute", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_label": "AI算力链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "半导体", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "芯片", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "服务器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "液冷服务器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "ai服务器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "服务器pcb", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "pcb", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "电子元件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "电子设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "存储", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "先进封装", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "铜缆", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "e-glass", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
    },
    {
        "key": "advanced_manufacturing", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "高端制造与设备链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_key": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_label": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "机器人", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "自动化", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "工业母机", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "通用设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "专用设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "机械设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "工业设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "商业航天", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "低空经济", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "军工", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "电网设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "变压器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "设备更新", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
    },
    {
        "key": "energy_resources", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "能源与资源链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_key": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_label": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "石油", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "天然气", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "煤炭", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "化工", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "有色", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "资源", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "黄金", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "铜", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "电力", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "光伏", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "储能", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "锂电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "固态电池", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
    },
    {
        "key": "consumer_retail", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "消费与零售链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_key": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_label": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "商贸零售", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "零售", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "贸易", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "酒类", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "食品", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "饮料", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "消费", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "家电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "家居", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "文娱用品", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "旅游", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "消费电子", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
    },
    {
        "key": "health_biotech", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "医药与生物科技链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_key": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_label": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "医药", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "医疗", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "器械", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "创新药", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "cro", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "cxo", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "生物", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "生物科技", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "药物", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
    },
    {
        "key": "transport_logistics", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "交通与物流链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_key": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_label": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "物流", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "快递", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "货运", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "航运", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "港口", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "机场", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "航空", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "交通运输", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "供应链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
    },
    {
        "key": "finance_china_assets", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "金融与中国资产链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_key": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_label": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "证券", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "多元金融", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "互联网金融", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "中国资产", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "中概", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "券商", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "保险", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "银行", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "人民币资产", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
    },
)

THEME_BY_KEY = {item["key"]: item for item in THEME_DEFINITIONS} # 设置 THEME_BY_KEY，保存后续处理需要使用的值。
THEME_CHILDREN: dict[str, set[str]] = defaultdict(set) # 调用这行代码对应的处理能力，推进当前业务流程。
for _item in THEME_DEFINITIONS:  # 遍历数据集合，逐项执行同一套处理逻辑。
    if _item["parent_key"]:  # 判断 _item["parent_key"]，决定是否进入这个处理分支。
        THEME_CHILDREN[_item["parent_key"]].add(_item["key"]) # 调用这行代码对应的处理能力，推进当前业务流程。

GENERIC_LABELS = { # 设置 GENERIC_LABELS，保存后续处理需要使用的值。
    "涨停", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "曾涨停", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "合作", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "公告", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "订单", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "业绩", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "重组", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "国企改革", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "预增", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "预亏", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "扭亏", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "次新股", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
GENERIC_CATALYST_TAGS = { # 设置 GENERIC_CATALYST_TAGS，保存后续处理需要使用的值。
    "合作", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "公告", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "订单", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "业绩", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "项目", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "产品", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "业务", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "服务", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "公司", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "客户", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "概念", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "题材", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "市场", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "传媒", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "消息", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "发展", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "推进", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "布局", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "规划", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "互动易", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "年报", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "半年报", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "季报", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "定期报告", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "外部催化", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "正文证据", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "头部标签", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "人工智能", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "机器学习", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "AI", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "AIGC", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "IT", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
ENGLISH_TAG_MAP = { # 设置 ENGLISH_TAG_MAP，保存后续处理需要使用的值。
    "ai": "AI", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "aigc": "AIGC", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "cpo": "CPO", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "cxl": "CXL", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "pcb": "PCB", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "openclaw": "OpenClaw", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "deepseek": "DeepSeek", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "it": "IT", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "e-glass": "E-glass", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
BACKGROUND_TAG_FRAGMENTS = ( # 设置 BACKGROUND_TAG_FRAGMENTS，保存后续处理需要使用的值。
    "公司所属行业为", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "主营业务包括", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "主营业务为", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "公司主营业务", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "公司主要从事", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "公司业务涵盖", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "间接持有", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "间接参股", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "持股比例", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "参股", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "属于", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
COOPERATION_ACTION_TOKENS = ( # 设置 COOPERATION_ACTION_TOKENS，保存后续处理需要使用的值。
    "合作", "联合", "携手", "签订", "签署", "供货", "提供", "服务", "订单", "协议" # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
SOURCE_PATTERNS: tuple[tuple[str, tuple[str, ...], int], ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("announcement", ("公告", "签订", "合同", "中标", "订单", "协议"), 5), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("investor_relations", ("互动易", "投资者关系", "业绩说明会", "机构调研"), 4), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("annual_report", ("年报", "半年报", "季报", "定期报告"), 3), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("media", ("证券时报", "财联社", "报道", "消息", "表示"), 2), # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
ACTION_PATTERNS: tuple[tuple[str, tuple[str, ...], int], ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("sign", ("签订", "签署", "中标", "订单"), 5), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("provide", ("提供", "供货", "服务", "交付"), 5), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("build", ("建设", "投建", "部署", "投产", "量产"), 4), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("launch", ("推出", "发布", "上线"), 4), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("cooperate", ("合作", "联合", "携手"), 3), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ("plan", ("布局", "推进", "规划", "筹划", "探索"), 2), # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
COUNTERPARTY_HINTS = ( # 设置 COUNTERPARTY_HINTS，保存后续处理需要使用的值。
    "腾讯", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "华为", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "阿里", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "字节", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "百度", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "京东", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "英伟达", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "甲骨文", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "苹果", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "小米", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "荣耀", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
DATE_PATTERN = re.compile(r"(20\d{2})年(\d{1,2})月(\d{1,2})日") # 设置 DATE_PATTERN，保存后续处理需要使用的值。
QUANTITY_PATTERN = re.compile( # 设置 QUANTITY_PATTERN，保存后续处理需要使用的值。
    r"(\d+(?:\.\d+)?(?:PFlops|PFLOPS|TB|GB|亿元|亿|万|GW|GWh|台|吨|%|万台|万张|MW))", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    re.IGNORECASE, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
HEADER_SPLIT_PATTERN = re.compile(r"[+＋/、,，]") # 设置 HEADER_SPLIT_PATTERN，保存后续处理需要使用的值。
BODY_SPLIT_PATTERN = re.compile(r"(?:^|[\s])(?:\d+[、.]|[①②③④⑤⑥⑦⑧⑨⑩])") # 设置 BODY_SPLIT_PATTERN，保存后续处理需要使用的值。


def related_theme_keys(rule_key: str) -> set[str]:  # 定义 related_theme_keys 函数，把这段可复用处理逻辑集中封装。
    key = str(rule_key or "").strip() # 设置 key，保存后续处理需要使用的值。
    if not key:  # 判断 not key，决定是否进入这个处理分支。
        return set()  # 返回当前函数的处理结果或页面要渲染的结构。
    keys = {key} # 设置 keys，保存后续处理需要使用的值。
    keys.update(THEME_CHILDREN.get(key, set())) # 调用这行代码对应的处理能力，推进当前业务流程。
    parent = str(THEME_BY_KEY.get(key, {}).get("parent_key") or "") # 设置 parent，保存后续处理需要使用的值。
    if parent:  # 判断 parent，决定是否进入这个处理分支。
        keys.add(parent) # 调用这行代码对应的处理能力，推进当前业务流程。
    return keys  # 返回当前函数的处理结果或页面要渲染的结构。


def theme_key_matches_rule(theme_key: str, rule_key: str) -> bool:  # 定义 theme_key_matches_rule 函数，把这段可复用处理逻辑集中封装。
    return str(theme_key or "").strip() in related_theme_keys(rule_key)  # 返回当前函数的处理结果或页面要渲染的结构。


def theme_label(theme_key: str) -> str:  # 定义 theme_label 函数，把这段可复用处理逻辑集中封装。
    return str(THEME_BY_KEY.get(str(theme_key or "").strip(), {}).get("label") or "")  # 返回当前函数的处理结果或页面要渲染的结构。


def theme_parent_key(theme_key: str) -> str:  # 定义 theme_parent_key 函数，把这段可复用处理逻辑集中封装。
    return str(THEME_BY_KEY.get(str(theme_key or "").strip(), {}).get("parent_key") or "")  # 返回当前函数的处理结果或页面要渲染的结构。


def theme_parent_label(theme_key: str) -> str:  # 定义 theme_parent_label 函数，把这段可复用处理逻辑集中封装。
    return str(THEME_BY_KEY.get(str(theme_key or "").strip(), {}).get("parent_label") or "")  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_analysis_mode(mode: str | None) -> str:  # 定义 _normalize_analysis_mode 函数，把这段可复用处理逻辑集中封装。
    text = str(mode or "").strip().lower() # 设置 text，保存后续处理需要使用的值。
    if text == ANALYSIS_MODE_EXTERNAL:  # 判断 text == ANALYSIS_MODE_EXTERNAL，决定是否进入这个处理分支。
        return ANALYSIS_MODE_EXTERNAL  # 返回当前函数的处理结果或页面要渲染的结构。
    return ANALYSIS_MODE_CLOSE  # 返回当前函数的处理结果或页面要渲染的结构。


def _now_str() -> str:  # 定义 _now_str 函数，把这段可复用处理逻辑集中封装。
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # 返回当前函数的处理结果或页面要渲染的结构。


def _ensure_cache_table() -> None:  # 定义 _ensure_cache_table 函数，把这段可复用处理逻辑集中封装。
    global _CACHE_TABLE_READY # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if _CACHE_TABLE_READY:  # 判断 _CACHE_TABLE_READY，决定是否进入这个处理分支。
        return # 返回计算或组装后的结果，交给调用方继续使用。
    SQLModel.metadata.create_all(engine, tables=[StockThemeAnalysisCache.__table__]) # 调用这行代码对应的处理能力，推进当前业务流程。
    _CACHE_TABLE_READY = True # 设置 _CACHE_TABLE_READY，保存后续处理需要使用的值。


def _safe_float(value: Any, default: float = 0.0) -> float:  # 定义 _safe_float 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return float(value)  # 返回当前函数的处理结果或页面要渲染的结构。
    except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。


def _clamp_score(value: float) -> int:  # 定义 _clamp_score 函数，把这段可复用处理逻辑集中封装。
    return max(0, min(100, int(round(value))))  # 返回当前函数的处理结果或页面要渲染的结构。


def _clamp_ratio(value: float) -> float:  # 定义 _clamp_ratio 函数，把这段可复用处理逻辑集中封装。
    return max(0.0, min(1.0, round(value, 4)))  # 返回当前函数的处理结果或页面要渲染的结构。


def _trim_text(value: Any, max_chars: int = 120) -> str:  # 定义 _trim_text 函数，把这段可复用处理逻辑集中封装。
    text = " ".join(str(value or "").split()) # 设置 text，保存后续处理需要使用的值。
    if len(text) <= max_chars:  # 判断 len(text) <= max_chars，决定是否进入这个处理分支。
        return text  # 返回当前函数的处理结果或页面要渲染的结构。
    return f"{text[: max_chars - 1]}..."  # 返回当前函数的处理结果或页面要渲染的结构。


def _clean_text(value: Any) -> str:  # 定义 _clean_text 函数，把这段可复用处理逻辑集中封装。
    return " ".join(str(value or "").replace("\u3000", " ").split()).strip()  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_json_list(raw: str) -> list[str]:  # 定义 _parse_json_list 函数，把这段可复用处理逻辑集中封装。
    if not raw:  # 判断 not raw，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        data = json.loads(raw) # 设置 data，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    if not isinstance(data, list):  # 判断 not isinstance(data, list)，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    result: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for item in data:  # 遍历数据集合，逐项执行同一套处理逻辑。
        text = _clean_text(item) # 设置 text，保存后续处理需要使用的值。
        if not text or text in seen:  # 判断 not text or text in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(text) # 调用这行代码对应的处理能力，推进当前业务流程。
        result.append(text) # 调用这行代码对应的处理能力，推进当前业务流程。
    return result  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_clock_minutes(value: str) -> int | None:  # 定义 _parse_clock_minutes 函数，把这段可复用处理逻辑集中封装。
    text = str(value or "").strip() # 设置 text，保存后续处理需要使用的值。
    if not re.fullmatch(r"\d{2}:\d{2}", text):  # 判断 not re.fullmatch(r"\d{2}:\d{2}", text)，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    hours, minutes = text.split(":") # 调用这行代码对应的处理能力，推进当前业务流程。
    return int(hours) * 60 + int(minutes)  # 返回当前函数的处理结果或页面要渲染的结构。


def _percentile_score(value: float, values: list[float]) -> int:  # 定义 _percentile_score 函数，把这段可复用处理逻辑集中封装。
    cleaned = sorted(_safe_float(item) for item in values if item is not None) # 设置 cleaned，保存后续处理需要使用的值。
    if not cleaned:  # 判断 not cleaned，决定是否进入这个处理分支。
        return 50  # 返回当前函数的处理结果或页面要渲染的结构。
    current = _safe_float(value) # 设置 current，保存后续处理需要使用的值。
    below_or_equal = sum(1 for item in cleaned if item <= current) # 设置 below_or_equal，保存后续处理需要使用的值。
    return _clamp_score((below_or_equal - 1) / max(1, len(cleaned) - 1) * 100)  # 返回当前函数的处理结果或页面要渲染的结构。


def _header_labels(reason: str) -> list[str]:  # 定义 _header_labels 函数，把这段可复用处理逻辑集中封装。
    text = _clean_text(reason) # 设置 text，保存后续处理需要使用的值。
    if not text:  # 判断 not text，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    body = text.split("|", 1)[1].strip() if "|" in text else text # 设置 body，保存后续处理需要使用的值。
    numbered = BODY_SPLIT_PATTERN.search(body) # 设置 numbered，保存后续处理需要使用的值。
    first_space = body.find(" ") # 设置 first_space，保存后续处理需要使用的值。
    cut_index = -1 # 设置 cut_index，保存后续处理需要使用的值。
    if first_space > 0 and "+" in body[:first_space]:  # 判断 first_space > 0 and "+" in body[:first_space]，决定是否进入这个处理分支。
        cut_index = first_space # 设置 cut_index，保存后续处理需要使用的值。
    elif numbered:  # 判断 numbered，决定是否进入这个处理分支。
        cut_index = numbered.start() # 设置 cut_index，保存后续处理需要使用的值。
    head = body[:cut_index].strip() if cut_index > 0 else body # 设置 head，保存后续处理需要使用的值。
    labels = [] # 设置 labels，保存后续处理需要使用的值。
    for part in HEADER_SPLIT_PATTERN.split(head):  # 遍历数据集合，逐项执行同一套处理逻辑。
        label = _clean_text(part) # 设置 label，保存后续处理需要使用的值。
        if not label or label in GENERIC_LABELS:  # 判断 not label or label in GENERIC_LABELS，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        labels.append(label) # 调用这行代码对应的处理能力，推进当前业务流程。
    return labels[:6]  # 返回当前函数的处理结果或页面要渲染的结构。


def _body_segments(reason: str) -> list[str]:  # 定义 _body_segments 函数，把这段可复用处理逻辑集中封装。
    text = _clean_text(reason) # 设置 text，保存后续处理需要使用的值。
    if not text:  # 判断 not text，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    body = text.split("|", 1)[1].strip() if "|" in text else text # 设置 body，保存后续处理需要使用的值。
    numbered = BODY_SPLIT_PATTERN.search(body) # 设置 numbered，保存后续处理需要使用的值。
    if numbered:  # 判断 numbered，决定是否进入这个处理分支。
        body = body[numbered.start() :].strip() # 设置 body，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        first_space = body.find(" ") # 设置 first_space，保存后续处理需要使用的值。
        if first_space > 0 and "+" in body[:first_space]:  # 判断 first_space > 0 and "+" in body[:first_space]，决定是否进入这个处理分支。
            body = body[first_space + 1 :].strip() # 设置 body，保存后续处理需要使用的值。
    if not body:  # 判断 not body，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。

    parts = [] # 设置 parts，保存后续处理需要使用的值。
    if BODY_SPLIT_PATTERN.search(body):  # 判断 BODY_SPLIT_PATTERN.search(body)，决定是否进入这个处理分支。
        raw_parts = re.split(r"(?:^|[\s])(?:\d+[、.]|[①②③④⑤⑥⑦⑧⑨⑩])", body) # 设置 raw_parts，保存后续处理需要使用的值。
        parts.extend(raw_parts) # 调用这行代码对应的处理能力，推进当前业务流程。
    else:  # 处理上一个条件不成立时的备用逻辑。
        parts.append(body) # 调用这行代码对应的处理能力，推进当前业务流程。

    result: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for part in parts:  # 遍历数据集合，逐项执行同一套处理逻辑。
        for chunk in re.split(r"[；;。]", part):  # 遍历数据集合，逐项执行同一套处理逻辑。
            text_chunk = _clean_text(chunk) # 设置 text_chunk，保存后续处理需要使用的值。
            if len(text_chunk) < 6:  # 判断 len(text_chunk) < 6，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            result.append(text_chunk) # 调用这行代码对应的处理能力，推进当前业务流程。
    deduped: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for item in result:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if item in seen:  # 判断 item in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(item) # 调用这行代码对应的处理能力，推进当前业务流程。
        deduped.append(item) # 调用这行代码对应的处理能力，推进当前业务流程。
    return deduped[:12]  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_source_date(text: str) -> str:  # 定义 _extract_source_date 函数，把这段可复用处理逻辑集中封装。
    matched = DATE_PATTERN.search(str(text or "")) # 设置 matched，保存后续处理需要使用的值。
    if not matched:  # 判断 not matched，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    year, month, day = matched.groups() # 调用这行代码对应的处理能力，推进当前业务流程。
    return f"{int(year):04d}-{int(month):02d}-{int(day):02d}"  # 返回当前函数的处理结果或页面要渲染的结构。


def _freshness_bucket(source_date: str, trade_date: str) -> str:  # 定义 _freshness_bucket 函数，把这段可复用处理逻辑集中封装。
    if not source_date:  # 判断 not source_date，决定是否进入这个处理分支。
        return "undated"  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        source_dt = datetime.strptime(source_date, "%Y-%m-%d") # 设置 source_dt，保存后续处理需要使用的值。
        trade_dt = datetime.strptime(trade_date, "%Y-%m-%d") # 设置 trade_dt，保存后续处理需要使用的值。
    except ValueError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return "undated"  # 返回当前函数的处理结果或页面要渲染的结构。
    delta = abs((trade_dt - source_dt).days) # 设置 delta，保存后续处理需要使用的值。
    if delta <= 30:  # 判断 delta <= 30，决定是否进入这个处理分支。
        return "fresh"  # 返回当前函数的处理结果或页面要渲染的结构。
    if delta <= 90:  # 判断 delta <= 90，决定是否进入这个处理分支。
        return "medium"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "stale"  # 返回当前函数的处理结果或页面要渲染的结构。


def _source_type(text: str) -> tuple[str, int]:  # 定义 _source_type 函数，把这段可复用处理逻辑集中封装。
    lowered = str(text or "").lower() # 设置 lowered，保存后续处理需要使用的值。
    for source_type, hints, strength in SOURCE_PATTERNS:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if any(hint.lower() in lowered for hint in hints):  # 判断 any(hint.lower() in lowered for hint in hints)，决定是否进入这个处理分支。
            return source_type, strength  # 返回当前函数的处理结果或页面要渲染的结构。
    return "unknown", 2  # 返回当前函数的处理结果或页面要渲染的结构。


def _action_type(text: str) -> tuple[str, int]:  # 定义 _action_type 函数，把这段可复用处理逻辑集中封装。
    lowered = str(text or "").lower() # 设置 lowered，保存后续处理需要使用的值。
    for action_type, hints, strength in ACTION_PATTERNS:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if any(hint.lower() in lowered for hint in hints):  # 判断 any(hint.lower() in lowered for hint in hints)，决定是否进入这个处理分支。
            return action_type, strength  # 返回当前函数的处理结果或页面要渲染的结构。
    return "own", 2  # 返回当前函数的处理结果或页面要渲染的结构。


def _counterparty(text: str) -> str:  # 定义 _counterparty 函数，把这段可复用处理逻辑集中封装。
    content = str(text or "") # 设置 content，保存后续处理需要使用的值。
    for hint in COUNTERPARTY_HINTS:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if hint in content:  # 判断 hint in content，决定是否进入这个处理分支。
            return hint  # 返回当前函数的处理结果或页面要渲染的结构。
    return ""  # 返回当前函数的处理结果或页面要渲染的结构。


def _quantity_signals(text: str) -> list[str]:  # 定义 _quantity_signals 函数，把这段可复用处理逻辑集中封装。
    hits = [match.group(1) for match in QUANTITY_PATTERN.finditer(str(text or ""))] # 设置 hits，保存后续处理需要使用的值。
    return hits[:4]  # 返回当前函数的处理结果或页面要渲染的结构。


def _theme_candidates(text: str) -> list[dict[str, Any]]:  # 定义 _theme_candidates 函数，把这段可复用处理逻辑集中封装。
    content = str(text or "") # 设置 content，保存后续处理需要使用的值。
    lowered = content.lower() # 设置 lowered，保存后续处理需要使用的值。
    scores: dict[str, int] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item in THEME_DEFINITIONS:  # 遍历数据集合，逐项执行同一套处理逻辑。
        hit_count = 0 # 设置 hit_count，保存后续处理需要使用的值。
        longest = 0 # 设置 longest，保存后续处理需要使用的值。
        for alias in item["aliases"]:  # 遍历数据集合，逐项执行同一套处理逻辑。
            alias_text = str(alias or "").strip() # 设置 alias_text，保存后续处理需要使用的值。
            if not alias_text:  # 判断 not alias_text，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if alias_text.lower() in lowered:  # 判断 alias_text.lower() in lowered，决定是否进入这个处理分支。
                hit_count += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
                longest = max(longest, len(alias_text)) # 设置 longest，保存后续处理需要使用的值。
        if hit_count <= 0:  # 判断 hit_count <= 0，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        scores[item["key"]] = hit_count * 10 + min(longest, 12) # 调用这行代码对应的处理能力，推进当前业务流程。
    return [  # 返回当前函数的处理结果或页面要渲染的结构。
        {"key": key, "label": theme_label(key), "score": score} # 调用这行代码对应的处理能力，推进当前业务流程。
        for key, score in sorted(scores.items(), key=lambda entry: entry[1], reverse=True)[:4]  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]


def _directness_score(*, action_score: int, source_strength: int, text: str, quantities: list[str]) -> int:  # 定义 _directness_score 函数，把这段可复用处理逻辑集中封装。
    score = 18 + action_score * 10 + min(source_strength, 5) * 5 # 设置 score，保存后续处理需要使用的值。
    if quantities:  # 判断 quantities，决定是否进入这个处理分支。
        score += 8 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    lowered = str(text or "").lower() # 设置 lowered，保存后续处理需要使用的值。
    if any(token in lowered for token in ("签订", "提供", "服务", "供货", "中标", "协议", "订单")):  # 判断 any(token in lowered for token in ("签订", "提供", "服务", "供货", "中标", "协议", "订单"))，决定是否进入这个处理分支。
        score += 10 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if any(token in lowered for token in ("布局", "探索", "规划")):  # 判断 any(token in lowered for token in ("布局", "探索", "规划"))，决定是否进入这个处理分支。
        score -= 6 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return _clamp_score(score)  # 返回当前函数的处理结果或页面要渲染的结构。


def _evidence_score(  # 定义 _evidence_score 函数，把这段可复用处理逻辑集中封装。
    *,
    source_strength: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    directness_score: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    freshness_bucket: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_hits: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> int: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    freshness_bonus = {"fresh": 14, "medium": 8, "stale": 2, "undated": 4}.get(freshness_bucket, 0) # 设置 freshness_bonus，保存后续处理需要使用的值。
    return _clamp_score(source_strength * 9 + directness_score * 0.55 + freshness_bonus + theme_hits * 5)  # 返回当前函数的处理结果或页面要渲染的结构。


def _headline_card(label: str, trade_date: str, seq: int) -> dict[str, Any]:  # 定义 _headline_card 函数，把这段可复用处理逻辑集中封装。
    candidates = _theme_candidates(label) # 设置 candidates，保存后续处理需要使用的值。
    directness = 48 if candidates else 24 # 设置 directness，保存后续处理需要使用的值。
    score = _evidence_score( # 设置 score，保存后续处理需要使用的值。
        source_strength=2, # 设置 source_strength，保存后续处理需要使用的值。
        directness_score=directness, # 设置 directness_score，保存后续处理需要使用的值。
        freshness_bucket="undated", # 设置 freshness_bucket，保存后续处理需要使用的值。
        theme_hits=len(candidates), # 设置 theme_hits，保存后续处理需要使用的值。
    )
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "id": f"headline-{seq}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "title": "头部标签", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "raw_text": label, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "source_type": "headline_tag", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "fact_type": "headline_tag", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "action_type": "headline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "source_date": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "freshness_bucket": "undated", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "counterparty": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "quantity_signals": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_candidates": candidates, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "source_strength_score": 2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "directness_score": directness, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "evidence_score": score, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "trade_date": trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _body_card(text: str, trade_date: str, seq: int) -> dict[str, Any]:  # 定义 _body_card 函数，把这段可复用处理逻辑集中封装。
    source_type, source_strength = _source_type(text) # 调用这行代码对应的处理能力，推进当前业务流程。
    action_type, action_score = _action_type(text) # 调用这行代码对应的处理能力，推进当前业务流程。
    source_date = _extract_source_date(text) # 设置 source_date，保存后续处理需要使用的值。
    freshness = _freshness_bucket(source_date, trade_date) # 设置 freshness，保存后续处理需要使用的值。
    quantities = _quantity_signals(text) # 设置 quantities，保存后续处理需要使用的值。
    candidates = _theme_candidates(text) # 设置 candidates，保存后续处理需要使用的值。
    directness = _directness_score( # 设置 directness，保存后续处理需要使用的值。
        action_score=action_score, # 设置 action_score，保存后续处理需要使用的值。
        source_strength=source_strength, # 设置 source_strength，保存后续处理需要使用的值。
        text=text, # 设置 text，保存后续处理需要使用的值。
        quantities=quantities, # 设置 quantities，保存后续处理需要使用的值。
    )
    fact_type = "external_catalyst" if source_type == "media" and not quantities else "company_fact" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    score = _evidence_score( # 设置 score，保存后续处理需要使用的值。
        source_strength=source_strength, # 设置 source_strength，保存后续处理需要使用的值。
        directness_score=directness, # 设置 directness_score，保存后续处理需要使用的值。
        freshness_bucket=freshness, # 设置 freshness_bucket，保存后续处理需要使用的值。
        theme_hits=len(candidates), # 设置 theme_hits，保存后续处理需要使用的值。
    )
    title = { # 设置 title，保存后续处理需要使用的值。
        "announcement": "公告/合同证据", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "investor_relations": "调研/互动证据", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "annual_report": "定期报告证据", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "media": "外部催化证据", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }.get(source_type, "正文证据") # 调用这行代码对应的处理能力，推进当前业务流程。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "id": f"body-{seq}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "title": title, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "raw_text": text, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "source_type": source_type, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "fact_type": fact_type, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "action_type": action_type, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "source_date": source_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "freshness_bucket": freshness, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "counterparty": _counterparty(text), # 调用这行代码对应的处理能力，推进当前业务流程。
        "quantity_signals": quantities, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_candidates": candidates, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "source_strength_score": source_strength, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "directness_score": directness, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "evidence_score": score, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "trade_date": trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _build_reason_evidence(reason: str, trade_date: str) -> list[dict[str, Any]]:  # 定义 _build_reason_evidence 函数，把这段可复用处理逻辑集中封装。
    cards: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for idx, label in enumerate(_header_labels(reason), start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        cards.append(_headline_card(label, trade_date, idx)) # 调用这行代码对应的处理能力，推进当前业务流程。
    for idx, segment in enumerate(_body_segments(reason), start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        cards.append(_body_card(segment, trade_date, idx)) # 调用这行代码对应的处理能力，推进当前业务流程。
    return cards  # 返回当前函数的处理结果或页面要渲染的结构。


def _score_known_themes(  # 定义 _score_known_themes 函数，把这段可复用处理逻辑集中封装。
    *,
    evidence_cards: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    concepts: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    dragon_sectors: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    primary_sector: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[dict[str, float], dict[str, float]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_scores: dict[str, float] = defaultdict(float) # 调用这行代码对应的处理能力，推进当前业务流程。
    background_scores: dict[str, float] = defaultdict(float) # 调用这行代码对应的处理能力，推进当前业务流程。
    for card in evidence_cards:  # 遍历数据集合，逐项执行同一套处理逻辑。
        for candidate in list(card.get("theme_candidates") or []):  # 遍历数据集合，逐项执行同一套处理逻辑。
            key = str(candidate.get("key") or "") # 设置 key，保存后续处理需要使用的值。
            if not key:  # 判断 not key，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            theme_scores[key] += _safe_float(candidate.get("score"), 0.0) + _safe_float(card.get("evidence_score"), 0.0) * 0.85 # 调用这行代码对应的处理能力，推进当前业务流程。

    for text, weight in [  # 遍历数据集合，逐项执行同一套处理逻辑。
        (" ".join(concepts), 8.0), # 调用这行代码对应的处理能力，推进当前业务流程。
        (" ".join(dragon_sectors), 6.0), # 调用这行代码对应的处理能力，推进当前业务流程。
        (primary_sector, 10.0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for candidate in _theme_candidates(text):  # 遍历数据集合，逐项执行同一套处理逻辑。
            key = str(candidate.get("key") or "") # 设置 key，保存后续处理需要使用的值。
            if not key:  # 判断 not key，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            background_scores[key] += _safe_float(candidate.get("score"), 0.0) * 0.35 + weight # 调用这行代码对应的处理能力，推进当前业务流程。
            theme_scores[key] += weight # 执行当前语句，完成该位置对应的数据处理或流程控制。

    return dict(theme_scores), dict(background_scores)  # 返回当前函数的处理结果或页面要渲染的结构。


def _emerging_label(  # 定义 _emerging_label 函数，把这段可复用处理逻辑集中封装。
    *,
    header_labels: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    evidence_cards: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_scores: dict[str, float], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if theme_scores and max(theme_scores.values()) >= 28:  # 判断 theme_scores and max(theme_scores.values()) >= 28，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    for label in header_labels:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if _theme_candidates(label):  # 判断 _theme_candidates(label)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if label not in GENERIC_LABELS:  # 判断 label not in GENERIC_LABELS，决定是否进入这个处理分支。
            return label  # 返回当前函数的处理结果或页面要渲染的结构。
    sorted_cards = sorted( # 设置 sorted_cards，保存后续处理需要使用的值。
        [card for card in evidence_cards if not list(card.get("theme_candidates") or [])], # 调用这行代码对应的处理能力，推进当前业务流程。
        key=lambda item: _safe_float(item.get("evidence_score"), 0.0), # 设置 key，保存后续处理需要使用的值。
        reverse=True, # 设置 reverse，保存后续处理需要使用的值。
    )
    for card in sorted_cards:  # 遍历数据集合，逐项执行同一套处理逻辑。
        raw_text = str(card.get("raw_text") or "").strip() # 设置 raw_text，保存后续处理需要使用的值。
        if len(raw_text) >= 6:  # 判断 len(raw_text) >= 6，决定是否进入这个处理分支。
            return raw_text[:24]  # 返回当前函数的处理结果或页面要渲染的结构。
    return ""  # 返回当前函数的处理结果或页面要渲染的结构。


def _theme_tags_from_scores(scores: dict[str, float], *, exclude: set[str] | None = None, limit: int = 3) -> list[dict[str, Any]]:  # 定义 _theme_tags_from_scores 函数，把这段可复用处理逻辑集中封装。
    exclude_set = exclude or set() # 设置 exclude_set，保存后续处理需要使用的值。
    rows = [] # 设置 rows，保存后续处理需要使用的值。
    for key, score in sorted(scores.items(), key=lambda item: item[1], reverse=True):  # 遍历数据集合，逐项执行同一套处理逻辑。
        if key in exclude_set or score < 10:  # 判断 key in exclude_set or score < 10，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        rows.append({"key": key, "label": theme_label(key), "score": _clamp_score(score)}) # 调用这行代码对应的处理能力，推进当前业务流程。
        if len(rows) >= limit:  # 判断 len(rows) >= limit，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return rows  # 返回当前函数的处理结果或页面要渲染的结构。


def _primary_theme_summary(  # 定义 _primary_theme_summary 函数，把这段可复用处理逻辑集中封装。
    *,
    theme_scores: dict[str, float], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    background_scores: dict[str, float], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    header_labels: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    evidence_cards: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sorted_themes = sorted(theme_scores.items(), key=lambda item: item[1], reverse=True) # 设置 sorted_themes，保存后续处理需要使用的值。
    top_key = sorted_themes[0][0] if sorted_themes else "" # 设置 top_key，保存后续处理需要使用的值。
    top_score = _safe_float(sorted_themes[0][1], 0.0) if sorted_themes else 0.0 # 设置 top_score，保存后续处理需要使用的值。
    second_score = _safe_float(sorted_themes[1][1], 0.0) if len(sorted_themes) > 1 else 0.0 # 设置 second_score，保存后续处理需要使用的值。
    emerging = _emerging_label(header_labels=header_labels, evidence_cards=evidence_cards, theme_scores=theme_scores) # 设置 emerging，保存后续处理需要使用的值。

    if top_key and (top_score >= 36 or (top_score >= 24 and top_score >= second_score + 10)):  # 判断 top_key and (top_score >= 36 or (top_score >= 24 and top_score >= second_score + 10))，决定是否进入这个处理分支。
        confidence = _clamp_ratio((top_score - min(second_score, top_score)) / max(20.0, top_score + 6.0) + min(top_score / 120.0, 0.42)) # 设置 confidence，保存后续处理需要使用的值。
        return {  # 返回当前函数的处理结果或页面要渲染的结构。
            "theme_status": "known", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "primary_theme_key": top_key, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "primary_theme_label": theme_label(top_key), # 调用这行代码对应的处理能力，推进当前业务流程。
            "parent_theme_key": theme_parent_key(top_key) or top_key, # 调用这行代码对应的处理能力，推进当前业务流程。
            "parent_theme_label": theme_parent_label(top_key) or theme_label(top_key), # 调用这行代码对应的处理能力，推进当前业务流程。
            "confidence": max(0.42, confidence), # 调用这行代码对应的处理能力，推进当前业务流程。
            "secondary_themes": _theme_tags_from_scores(theme_scores, exclude={top_key}, limit=3), # 调用这行代码对应的处理能力，推进当前业务流程。
            "background_themes": _theme_tags_from_scores(background_scores, exclude={top_key}, limit=3), # 调用这行代码对应的处理能力，推进当前业务流程。
        }

    if emerging:  # 判断 emerging，决定是否进入这个处理分支。
        parent_key = sorted_themes[0][0] if sorted_themes and _safe_float(sorted_themes[0][1], 0.0) >= 12 else "" # 设置 parent_key，保存后续处理需要使用的值。
        return {  # 返回当前函数的处理结果或页面要渲染的结构。
            "theme_status": "emerging", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "primary_theme_key": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "primary_theme_label": emerging, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "parent_theme_key": parent_key or "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "parent_theme_label": theme_label(parent_key) if parent_key else "", # 调用这行代码对应的处理能力，推进当前业务流程。
            "confidence": 0.46 if parent_key else 0.34, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "secondary_themes": _theme_tags_from_scores(theme_scores, limit=2), # 调用这行代码对应的处理能力，推进当前业务流程。
            "background_themes": _theme_tags_from_scores(background_scores, limit=3), # 调用这行代码对应的处理能力，推进当前业务流程。
        }

    parent_key = sorted_themes[0][0] if sorted_themes and _safe_float(sorted_themes[0][1], 0.0) >= 12 else "" # 设置 parent_key，保存后续处理需要使用的值。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "theme_status": "uncertain", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "primary_theme_key": parent_key or "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "primary_theme_label": theme_label(parent_key) if parent_key else "", # 调用这行代码对应的处理能力，推进当前业务流程。
        "parent_theme_key": parent_key or "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_theme_label": theme_label(parent_key) if parent_key else "", # 调用这行代码对应的处理能力，推进当前业务流程。
        "confidence": 0.26 if parent_key else 0.12, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "secondary_themes": _theme_tags_from_scores(theme_scores, exclude={parent_key} if parent_key else set(), limit=2), # 调用这行代码对应的处理能力，推进当前业务流程。
        "background_themes": _theme_tags_from_scores(background_scores, limit=3), # 调用这行代码对应的处理能力，推进当前业务流程。
    }


def _context_primary_sector(concepts: list[str], dragon_sectors: list[str], sector_names: set[str]) -> str:  # 定义 _context_primary_sector 函数，把这段可复用处理逻辑集中封装。
    for label in [*concepts, *dragon_sectors]:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if label in sector_names:  # 判断 label in sector_names，决定是否进入这个处理分支。
            return label  # 返回当前函数的处理结果或页面要渲染的结构。
    return concepts[0] if concepts else (dragon_sectors[0] if dragon_sectors else "")  # 返回当前函数的处理结果或页面要渲染的结构。


def _analysis_cache_key(trade_date: str, code: str) -> str:  # 定义 _analysis_cache_key 函数，把这段可复用处理逻辑集中封装。
    return f"{THEME_ANALYSIS_VERSION}:{trade_date}:{code}"  # 返回当前函数的处理结果或页面要渲染的结构。


def _serialize_tag(item: dict[str, Any]) -> StockThemeTagResponse:  # 定义 _serialize_tag 函数，把这段可复用处理逻辑集中封装。
    return StockThemeTagResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        key=str(item.get("key") or ""), # 设置 key，保存后续处理需要使用的值。
        label=str(item.get("label") or ""), # 设置 label，保存后续处理需要使用的值。
        score=int(item.get("score") or 0), # 设置 score，保存后续处理需要使用的值。
    )


def _serialize_evidence(card: dict[str, Any]) -> StockThemeEvidenceResponse:  # 定义 _serialize_evidence 函数，把这段可复用处理逻辑集中封装。
    return StockThemeEvidenceResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        id=str(card.get("id") or ""), # 设置 id，保存后续处理需要使用的值。
        title=str(card.get("title") or ""), # 设置 title，保存后续处理需要使用的值。
        raw_text=str(card.get("raw_text") or ""), # 设置 raw_text，保存后续处理需要使用的值。
        source_type=str(card.get("source_type") or ""), # 设置 source_type，保存后续处理需要使用的值。
        fact_type=str(card.get("fact_type") or ""), # 设置 fact_type，保存后续处理需要使用的值。
        action_type=str(card.get("action_type") or ""), # 设置 action_type，保存后续处理需要使用的值。
        source_date=str(card.get("source_date") or ""), # 设置 source_date，保存后续处理需要使用的值。
        freshness_bucket=str(card.get("freshness_bucket") or ""), # 设置 freshness_bucket，保存后续处理需要使用的值。
        counterparty=str(card.get("counterparty") or ""), # 设置 counterparty，保存后续处理需要使用的值。
        quantity_signals=list(card.get("quantity_signals") or []), # 设置 quantity_signals，保存后续处理需要使用的值。
        theme_candidates=[_serialize_tag(item) for item in list(card.get("theme_candidates") or [])], # 设置 theme_candidates，保存后续处理需要使用的值。
        source_strength_score=int(card.get("source_strength_score") or 0), # 设置 source_strength_score，保存后续处理需要使用的值。
        directness_score=int(card.get("directness_score") or 0), # 设置 directness_score，保存后续处理需要使用的值。
        evidence_score=int(card.get("evidence_score") or 0), # 设置 evidence_score，保存后续处理需要使用的值。
    )


def _theme_alignment_score(  # 定义 _theme_alignment_score 函数，把这段可复用处理逻辑集中封装。
    *,
    company_evidence_score: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    market_confirmation_score: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    catalyst_alignment_score: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    mode: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> int: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    normalized_mode = _normalize_analysis_mode(mode) # 设置 normalized_mode，保存后续处理需要使用的值。
    if normalized_mode == ANALYSIS_MODE_EXTERNAL:  # 判断 normalized_mode == ANALYSIS_MODE_EXTERNAL，决定是否进入这个处理分支。
        return _clamp_score(  # 返回当前函数的处理结果或页面要渲染的结构。
            company_evidence_score * 0.58 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + market_confirmation_score * 0.27 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + catalyst_alignment_score * 0.15 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
    return _clamp_score(company_evidence_score * 0.68 + market_confirmation_score * 0.32)  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_core_eligible(analysis: dict[str, Any]) -> bool:  # 定义 _is_core_eligible 函数，把这段可复用处理逻辑集中封装。
    return bool(  # 返回当前函数的处理结果或页面要渲染的结构。
        str(analysis.get("theme_status") or "") == "known" # 调用这行代码对应的处理能力，推进当前业务流程。
        and str(analysis.get("timing_role") or "") in {"leader", "core", "elastic"} # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(analysis.get("theme_alignment_score") or 0) >= 55 # 调用这行代码对应的处理能力，推进当前业务流程。
    )


def _load_external_context(trade_date: str) -> list[dict[str, Any]]:  # 定义 _load_external_context 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        next_trade_date = get_next_trade_day(trade_date) # 设置 next_trade_date，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    if not next_trade_date:  # 判断 not next_trade_date，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        row = session.get(ExternalWindSnapshot, next_trade_date) # 设置 row，保存后续处理需要使用的值。
    if row is None or not str(row.payload or "").strip():  # 判断 row is None or not str(row.payload or "").strip()，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = json.loads(row.payload) # 设置 payload，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    if str(payload.get("a_share_focus_date") or "") not in {"", trade_date}:  # 判断 str(payload.get("a_share_focus_date") or "") not in {"", trade_date}，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    contexts: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for direction_key, direction in (("positive_mappings", "positive"), ("negative_mappings", "negative")):  # 遍历数据集合，逐项执行同一套处理逻辑。
        for item in list(payload.get(direction_key) or []):  # 遍历数据集合，逐项执行同一套处理逻辑。
            contexts.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                {
                    "theme_key": str(item.get("mapping_rule_key") or item.get("parent_rule_key") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "theme_label": str(item.get("theme") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "direction": direction, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "us_driver": _trim_text(item.get("us_driver"), max_chars=120), # 调用这行代码对应的处理能力，推进当前业务流程。
                }
            )
    return contexts  # 返回当前函数的处理结果或页面要渲染的结构。


def _catalyst_alignment(  # 定义 _catalyst_alignment 函数，把这段可复用处理逻辑集中封装。
    *,
    analysis: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    external_context: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[int, list[dict[str, Any]]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    primary_key = str(analysis.get("primary_theme_key") or "") # 设置 primary_key，保存后续处理需要使用的值。
    parent_key = str(analysis.get("parent_theme_key") or "") # 设置 parent_key，保存后续处理需要使用的值。
    secondary_keys = {str(item.get("key") or "") for item in list(analysis.get("secondary_themes") or [])} # 设置 secondary_keys，保存后续处理需要使用的值。
    linked: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    score = 0 # 设置 score，保存后续处理需要使用的值。
    for item in external_context:  # 遍历数据集合，逐项执行同一套处理逻辑。
        theme_key = str(item.get("theme_key") or "") # 设置 theme_key，保存后续处理需要使用的值。
        if not theme_key:  # 判断 not theme_key，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        related_keys = related_theme_keys(theme_key) # 设置 related_keys，保存后续处理需要使用的值。
        if primary_key and (primary_key in related_keys or parent_key in related_keys):  # 判断 primary_key and (primary_key in related_keys or parent_key in related_keys)，决定是否进入这个处理分支。
            score = max(score, 78 if str(item.get("direction") or "") == "positive" else 70) # 调用这行代码对应的处理能力，推进当前业务流程。
            linked.append(item) # 调用这行代码对应的处理能力，推进当前业务流程。
        elif secondary_keys.intersection(related_keys):  # 判断 secondary_keys.intersection(related_keys)，决定是否进入这个处理分支。
            score = max(score, 52) # 设置 score，保存后续处理需要使用的值。
            linked.append(item) # 调用这行代码对应的处理能力，推进当前业务流程。
    deduped: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[tuple[str, str]] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for item in linked:  # 遍历数据集合，逐项执行同一套处理逻辑。
        dedupe_key = (str(item.get("theme_key") or ""), str(item.get("direction") or "")) # 设置 dedupe_key，保存后续处理需要使用的值。
        if dedupe_key in seen:  # 判断 dedupe_key in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(dedupe_key) # 调用这行代码对应的处理能力，推进当前业务流程。
        deduped.append(item) # 调用这行代码对应的处理能力，推进当前业务流程。
    return score, deduped[:3]  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_theme_note(analysis: dict[str, Any]) -> str:  # 定义 _build_theme_note 函数，把这段可复用处理逻辑集中封装。
    primary_label = str(analysis.get("primary_theme_label") or "") # 设置 primary_label，保存后续处理需要使用的值。
    theme_status = str(analysis.get("theme_status") or "") # 设置 theme_status，保存后续处理需要使用的值。
    evidence = list(analysis.get("driver_evidence_cards") or []) # 设置 evidence，保存后续处理需要使用的值。
    evidence_text = "；".join(_trim_text(item.get("raw_text"), max_chars=34) for item in evidence[:2] if item.get("raw_text")) # 设置 evidence_text，保存后续处理需要使用的值。
    secondary = [str(item.get("label") or "") for item in list(analysis.get("secondary_themes") or []) if str(item.get("label") or "").strip()] # 设置 secondary，保存后续处理需要使用的值。
    if theme_status == "emerging":  # 判断 theme_status == "emerging"，决定是否进入这个处理分支。
        parent_label = str(analysis.get("parent_theme_label") or "") # 设置 parent_label，保存后续处理需要使用的值。
        suffix = f"，暂归入 {parent_label}" if parent_label else "" # 设置 suffix，保存后续处理需要使用的值。
        return _trim_text(f"当前更像新兴催化叙事：{primary_label}{suffix}。", max_chars=110)  # 返回当前函数的处理结果或页面要渲染的结构。
    if not primary_label:  # 判断 not primary_label，决定是否进入这个处理分支。
        return "当前主驱动概念仍不够清晰，先按不确定处理。"  # 返回当前函数的处理结果或页面要渲染的结构。
    if evidence_text:  # 判断 evidence_text，决定是否进入这个处理分支。
        note = f"主驱动更偏 {primary_label}，核心证据集中在：{evidence_text}。" # 设置 note，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        note = f"主驱动更偏 {primary_label}。" # 设置 note，保存后续处理需要使用的值。
    if secondary:  # 判断 secondary，决定是否进入这个处理分支。
        note += f" 次级概念包括 {'、'.join(secondary[:2])}。" # 调用这行代码对应的处理能力，推进当前业务流程。
    return _trim_text(note, max_chars=140)  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_peer_context(  # 定义 _build_peer_context 函数，把这段可复用处理逻辑集中封装。
    *,
    group_size: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_name: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    leader_first_time: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    current_first_time: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    timing_role: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    rows = [] # 设置 rows，保存后续处理需要使用的值。
    if group_size > 0:  # 判断 group_size > 0，决定是否进入这个处理分支。
        rows.append(f"同主题样本 {group_size} 只") # 调用这行代码对应的处理能力，推进当前业务流程。
    if leader_name:  # 判断 leader_name，决定是否进入这个处理分支。
        rows.append(f"先手/龙头候选 {leader_name} {leader_first_time or ''}".strip()) # 调用这行代码对应的处理能力，推进当前业务流程。
    if current_first_time:  # 判断 current_first_time，决定是否进入这个处理分支。
        rows.append(f"本股上板时间 {current_first_time}") # 调用这行代码对应的处理能力，推进当前业务流程。
    if timing_role:  # 判断 timing_role，决定是否进入这个处理分支。
        rows.append(f"当前位置：{timing_role}") # 调用这行代码对应的处理能力，推进当前业务流程。
    return rows[:3]  # 返回当前函数的处理结果或页面要渲染的结构。


def _assign_market_roles(analyses: list[dict[str, Any]]) -> None:  # 定义 _assign_market_roles 函数，把这段可复用处理逻辑集中封装。
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list) # 调用这行代码对应的处理能力，推进当前业务流程。
    for item in analyses:  # 遍历数据集合，逐项执行同一套处理逻辑。
        group_key = str(item.get("primary_theme_key") or item.get("parent_theme_key") or "").strip() # 设置 group_key，保存后续处理需要使用的值。
        if not group_key:  # 判断 not group_key，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        groups[group_key].append(item) # 调用这行代码对应的处理能力，推进当前业务流程。

    for rows in groups.values():  # 遍历数据集合，逐项执行同一套处理逻辑。
        amount_values = [_safe_float(item.get("amount"), 0.0) for item in rows] # 设置 amount_values，保存后续处理需要使用的值。
        seal_values = [_safe_float(item.get("seal_money"), 0.0) for item in rows] # 设置 seal_values，保存后续处理需要使用的值。
        first_minutes = [ # 设置 first_minutes，保存后续处理需要使用的值。
            value # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for value in (_parse_clock_minutes(str(item.get("first_time") or "")) for item in rows)  # 遍历数据集合，逐项执行同一套处理逻辑。
            if value is not None  # 判断 value is not None，决定是否进入这个处理分支。
        ]

        def leader_score(item: dict[str, Any]) -> float:  # 定义 leader_score 函数，把这段可复用处理逻辑集中封装。
            board = int(item.get("board") or 0) # 设置 board，保存后续处理需要使用的值。
            amount_score = _percentile_score(_safe_float(item.get("amount"), 0.0), amount_values) # 设置 amount_score，保存后续处理需要使用的值。
            seal_score = _percentile_score(_safe_float(item.get("seal_money"), 0.0), seal_values) # 设置 seal_score，保存后续处理需要使用的值。
            first_min = _parse_clock_minutes(str(item.get("first_time") or "")) # 设置 first_min，保存后续处理需要使用的值。
            early_bonus = 24 if first_min is not None and first_minutes and first_min <= min(first_minutes) + 10 else 0 # 设置 early_bonus，保存后续处理需要使用的值。
            company_score = int(item.get("company_evidence_score") or 0) # 设置 company_score，保存后续处理需要使用的值。
            return board * 22 + amount_score * 0.22 + seal_score * 0.18 + company_score * 0.35 + early_bonus  # 返回当前函数的处理结果或页面要渲染的结构。

        ranked = sorted(rows, key=leader_score, reverse=True) # 设置 ranked，保存后续处理需要使用的值。
        leader = ranked[0] # 设置 leader，保存后续处理需要使用的值。
        second_score = leader_score(ranked[1]) if len(ranked) > 1 else 0.0 # 设置 second_score，保存后续处理需要使用的值。
        leader_status = "first_mover_only" if len(ranked) == 1 else ( # 调用这行代码对应的处理能力，推进当前业务流程。
            "clear_leader" if leader_score(leader) >= second_score + 14 else "contested_leader" # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        leader_code = str(leader.get("code") or "") # 设置 leader_code，保存后续处理需要使用的值。
        leader_name = str(leader.get("name") or "") # 设置 leader_name，保存后续处理需要使用的值。
        leader_first_time = str(leader.get("first_time") or "") # 设置 leader_first_time，保存后续处理需要使用的值。
        earliest_first = min(first_minutes) if first_minutes else None # 设置 earliest_first，保存后续处理需要使用的值。
        group_size = len(rows) # 设置 group_size，保存后续处理需要使用的值。

        for item in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            board = int(item.get("board") or 0) # 设置 board，保存后续处理需要使用的值。
            amount_score = _percentile_score(_safe_float(item.get("amount"), 0.0), amount_values) # 设置 amount_score，保存后续处理需要使用的值。
            first_min = _parse_clock_minutes(str(item.get("first_time") or "")) # 设置 first_min，保存后续处理需要使用的值。
            early = 0 # 设置 early，保存后续处理需要使用的值。
            if first_min is not None and earliest_first is not None:  # 判断 first_min is not None and earliest_first is not None，决定是否进入这个处理分支。
                if first_min <= earliest_first + 5:  # 判断 first_min <= earliest_first + 5，决定是否进入这个处理分支。
                    early = 22 # 设置 early，保存后续处理需要使用的值。
                elif first_min <= earliest_first + 30:  # 判断 first_min <= earliest_first + 30，决定是否进入这个处理分支。
                    early = 14 # 设置 early，保存后续处理需要使用的值。
                elif first_min <= earliest_first + 90:  # 判断 first_min <= earliest_first + 90，决定是否进入这个处理分支。
                    early = 7 # 设置 early，保存后续处理需要使用的值。
            confirmation = _clamp_score(22 + group_size * 12 + board * 10 + amount_score * 0.18 + early) # 设置 confirmation，保存后续处理需要使用的值。
            timing_role = "isolated" # 设置 timing_role，保存后续处理需要使用的值。
            if str(item.get("code") or "") == leader_code:  # 判断 str(item.get("code") or "") == leader_code，决定是否进入这个处理分支。
                timing_role = "leader" # 设置 timing_role，保存后续处理需要使用的值。
            elif group_size >= 3 and amount_score >= 70:  # 判断 group_size >= 3 and amount_score >= 70，决定是否进入这个处理分支。
                timing_role = "core" # 设置 timing_role，保存后续处理需要使用的值。
            elif group_size >= 3 and board <= 2 and _safe_float(item.get("float_val"), 0.0) <= 8_000_000_000:  # 判断 group_size >= 3 and board <= 2 and _safe_float(item.get("float_val"), 0.0) <= 8_000_000_000，决定是否进入这个处理分支。
                timing_role = "elastic" # 设置 timing_role，保存后续处理需要使用的值。
            elif group_size >= 2:  # 判断 group_size >= 2，决定是否进入这个处理分支。
                timing_role = "late_follower" # 设置 timing_role，保存后续处理需要使用的值。

            item["market_confirmation_score"] = confirmation # 执行当前语句，完成该位置对应的数据处理或流程控制。
            item["timing_role"] = timing_role # 执行当前语句，完成该位置对应的数据处理或流程控制。
            item["leader_status"] = leader_status # 执行当前语句，完成该位置对应的数据处理或流程控制。
            item["leader_code"] = leader_code # 执行当前语句，完成该位置对应的数据处理或流程控制。
            item["leader_name"] = leader_name # 执行当前语句，完成该位置对应的数据处理或流程控制。
            item["leader_first_time"] = leader_first_time # 执行当前语句，完成该位置对应的数据处理或流程控制。
            item["peer_context"] = _build_peer_context( # 调用这行代码对应的处理能力，推进当前业务流程。
                group_size=group_size, # 设置 group_size，保存后续处理需要使用的值。
                leader_name=leader_name, # 设置 leader_name，保存后续处理需要使用的值。
                leader_first_time=leader_first_time, # 设置 leader_first_time，保存后续处理需要使用的值。
                current_first_time=str(item.get("first_time") or ""), # 设置 current_first_time，保存后续处理需要使用的值。
                timing_role=timing_role, # 设置 timing_role，保存后续处理需要使用的值。
            )


def _load_jiuyan_context_by_code(  # 定义 _load_jiuyan_context_by_code 函数，把这段可复用处理逻辑集中封装。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, dict[str, str]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    board_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(JiuyanActionBoard)  # 执行数据库查询，读取后续接口或计算需要的数据。
        .where(JiuyanActionBoard.date == trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        .order_by(JiuyanActionBoard.board_order) # 调用这行代码对应的处理能力，推进当前业务流程。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
    if not board_rows:  # 判断 not board_rows，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    board_map = {int(row.board_order): row for row in board_rows} # 设置 board_map，保存后续处理需要使用的值。
    stock_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
        select(JiuyanActionStock)  # 执行数据库查询，读取后续接口或计算需要的数据。
        .where(JiuyanActionStock.date == trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        .order_by(JiuyanActionStock.board_order, JiuyanActionStock.stock_order) # 调用这行代码对应的处理能力，推进当前业务流程。
    ).all() # 调用这行代码对应的处理能力，推进当前业务流程。

    result: dict[str, dict[str, str]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for row in stock_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        code = str(row.code or "").strip() # 设置 code，保存后续处理需要使用的值。
        if not code or code in result:  # 判断 not code or code in result，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        board = board_map.get(int(row.board_order or 0)) # 设置 board，保存后续处理需要使用的值。
        result[code] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "board_name": str(board.name or "").strip() if board is not None else str(row.board_name or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
            "topic_reason": str(board.topic_reason or "").strip() if board is not None else "", # 调用这行代码对应的处理能力，推进当前业务流程。
            "analysis_title": str(row.analysis_title or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
            "analysis": str(row.analysis or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
        }
    return result  # 返回当前函数的处理结果或页面要渲染的结构。


def _merge_reason_with_jiuyan(  # 定义 _merge_reason_with_jiuyan 函数，把这段可复用处理逻辑集中封装。
    *,
    raw_reason: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    jiuyan_context: dict[str, str] | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not jiuyan_context:  # 判断 not jiuyan_context，决定是否进入这个处理分支。
        return str(raw_reason or "").strip()  # 返回当前函数的处理结果或页面要渲染的结构。

    merged_parts: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item in (  # 遍历数据集合，逐项执行同一套处理逻辑。
        str(jiuyan_context.get("analysis") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
        str(jiuyan_context.get("analysis_title") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
        str(jiuyan_context.get("topic_reason") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
        str(raw_reason or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if not item:  # 判断 not item，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if any(item == existing or item in existing for existing in merged_parts):  # 判断 any(item == existing or item in existing for existing in merged_parts)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        merged_parts.append(item) # 调用这行代码对应的处理能力，推进当前业务流程。
    return "\n".join(merged_parts)  # 返回当前函数的处理结果或页面要渲染的结构。


def _stock_row_payload(  # 定义 _stock_row_payload 函数，把这段可复用处理逻辑集中封装。
    *,
    row: DailyLimitUp | DailyFried, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    dragon_sectors: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector_names: set[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    jiuyan_context: dict[str, str] | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    concepts = _parse_json_list(getattr(row, "concepts", "[]")) # 设置 concepts，保存后续处理需要使用的值。
    board_name = str((jiuyan_context or {}).get("board_name") or "").strip() # 设置 board_name，保存后续处理需要使用的值。
    if (  # 判断 (，决定是否进入这个处理分支。
        board_name # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and board_name not in _GENERIC_JIUYAN_BOARD_NAMES # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and board_name not in concepts # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        concepts = [board_name, *concepts] # 设置 concepts，保存后续处理需要使用的值。

    merged_reason = _merge_reason_with_jiuyan( # 设置 merged_reason，保存后续处理需要使用的值。
        raw_reason=str(getattr(row, "reason", "") or "").strip(), # 设置 raw_reason，保存后续处理需要使用的值。
        jiuyan_context=jiuyan_context, # 设置 jiuyan_context，保存后续处理需要使用的值。
    )
    primary_sector = _context_primary_sector(concepts, dragon_sectors, sector_names) # 设置 primary_sector，保存后续处理需要使用的值。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "code": str(getattr(row, "code", "") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
        "name": str(getattr(row, "name", "") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
        "reason": merged_reason, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "concepts": concepts, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "dragon_sectors": dragon_sectors, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "primary_sector": primary_sector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "board": int(getattr(row, "board", 0) or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
        "amount": _safe_float(getattr(row, "amount", 0.0)), # 调用这行代码对应的处理能力，推进当前业务流程。
        "float_val": _safe_float(getattr(row, "float_val", 0.0)), # 调用这行代码对应的处理能力，推进当前业务流程。
        "turnover": _safe_float(getattr(row, "turnover", 0.0)), # 调用这行代码对应的处理能力，推进当前业务流程。
        "seal_money": _safe_float(getattr(row, "seal_money", 0.0)), # 调用这行代码对应的处理能力，推进当前业务流程。
        "first_time": str(getattr(row, "first_time", "") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "seal_time": str(getattr(row, "seal_time", "") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "open_count": int(getattr(row, "open_count", 0) or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
        "break_time": str(getattr(row, "break_time", "") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
    }


def _build_single_analysis(  # 定义 _build_single_analysis 函数，把这段可复用处理逻辑集中封装。
    *,
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stock_payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    evidence_cards = _build_reason_evidence(str(stock_payload.get("reason") or ""), trade_date) # 设置 evidence_cards，保存后续处理需要使用的值。
    theme_scores, background_scores = _score_known_themes( # 调用这行代码对应的处理能力，推进当前业务流程。
        evidence_cards=evidence_cards, # 设置 evidence_cards，保存后续处理需要使用的值。
        concepts=list(stock_payload.get("concepts") or []), # 设置 concepts，保存后续处理需要使用的值。
        dragon_sectors=list(stock_payload.get("dragon_sectors") or []), # 设置 dragon_sectors，保存后续处理需要使用的值。
        primary_sector=str(stock_payload.get("primary_sector") or ""), # 设置 primary_sector，保存后续处理需要使用的值。
    )
    summary = _primary_theme_summary( # 设置 summary，保存后续处理需要使用的值。
        theme_scores=theme_scores, # 设置 theme_scores，保存后续处理需要使用的值。
        background_scores=background_scores, # 设置 background_scores，保存后续处理需要使用的值。
        header_labels=_header_labels(str(stock_payload.get("reason") or "")), # 设置 header_labels，保存后续处理需要使用的值。
        evidence_cards=evidence_cards, # 设置 evidence_cards，保存后续处理需要使用的值。
    )
    top_cards = sorted(evidence_cards, key=lambda item: _safe_float(item.get("evidence_score"), 0.0), reverse=True)[:3] # 设置 top_cards，保存后续处理需要使用的值。
    strongest_card_score = max((_safe_float(item.get("evidence_score"), 0.0) for item in top_cards), default=0.0) # 设置 strongest_card_score，保存后续处理需要使用的值。
    company_evidence_score = _clamp_score(max(theme_scores.values()) if theme_scores else strongest_card_score) # 设置 company_evidence_score，保存后续处理需要使用的值。
    summary.update( # 调用这行代码对应的处理能力，推进当前业务流程。
        {
            **stock_payload,
            "driver_evidence_cards": top_cards, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "company_evidence_score": company_evidence_score, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "market_confirmation_score": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "catalyst_alignment_score": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
    )
    return summary  # 返回当前函数的处理结果或页面要渲染的结构。


def _persist_analysis(session: Session, trade_date: str, code: str, payload: dict[str, Any]) -> None:  # 定义 _persist_analysis 函数，把这段可复用处理逻辑集中封装。
    cache_key = _analysis_cache_key(trade_date, code) # 设置 cache_key，保存后续处理需要使用的值。
    row = session.get(StockThemeAnalysisCache, cache_key) # 设置 row，保存后续处理需要使用的值。
    data = json.dumps(payload, ensure_ascii=False) # 设置 data，保存后续处理需要使用的值。
    if row is None:  # 判断 row is None，决定是否进入这个处理分支。
        row = StockThemeAnalysisCache( # 设置 row，保存后续处理需要使用的值。
            cache_key=cache_key, # 设置 cache_key，保存后续处理需要使用的值。
            trade_date=trade_date, # 设置 trade_date，保存后续处理需要使用的值。
            code=code, # 设置 code，保存后续处理需要使用的值。
            payload=data, # 设置 payload，保存后续处理需要使用的值。
            updated_at=_now_str(), # 设置 updated_at，保存后续处理需要使用的值。
        )
    else:  # 处理上一个条件不成立时的备用逻辑。
        row.payload = data # 执行当前语句，完成该位置对应的数据处理或流程控制。
        row.updated_at = _now_str() # 调用这行代码对应的处理能力，推进当前业务流程。
    session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。


def _cached_analysis(session: Session, trade_date: str, code: str) -> dict[str, Any] | None:  # 定义 _cached_analysis 函数，把这段可复用处理逻辑集中封装。
    row = session.get(StockThemeAnalysisCache, _analysis_cache_key(trade_date, code)) # 设置 row，保存后续处理需要使用的值。
    if row is None or not str(row.payload or "").strip():  # 判断 row is None or not str(row.payload or "").strip()，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = json.loads(row.payload) # 设置 payload，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    if str(payload.get("version") or "") != THEME_ANALYSIS_VERSION:  # 判断 str(payload.get("version") or "") != THEME_ANALYSIS_VERSION，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    return payload  # 返回当前函数的处理结果或页面要渲染的结构。


def build_stock_theme_analysis_bundle(  # 定义 build_stock_theme_analysis_bundle 函数，把这段可复用处理逻辑集中封装。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    session: Session | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    use_cache: bool = True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    include_external_context: bool = True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    mode: str = ANALYSIS_MODE_EXTERNAL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    force_refresh: bool = False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, dict[str, Any]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    requested_date, actual_date = resolve_date(trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    _ensure_cache_table() # 调用这行代码对应的处理能力，推进当前业务流程。
    normalized_mode = _normalize_analysis_mode(mode) # 设置 normalized_mode，保存后续处理需要使用的值。
    effective_external_context = include_external_context and normalized_mode == ANALYSIS_MODE_EXTERNAL # 执行当前语句，完成该位置对应的数据处理或流程控制。

    owns_session = session is None # 设置 owns_session，保存后续处理需要使用的值。
    if owns_session:  # 判断 owns_session，决定是否进入这个处理分支。
        session = Session(engine) # 设置 session，保存后续处理需要使用的值。
    assert session is not None  # 执行测试断言，验证实际结果是否符合预期。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        limit_rows = list(session.exec(select(DailyLimitUp).where(DailyLimitUp.date == actual_date)).all())  # 执行数据库查询，读取后续接口或计算需要的数据。
        sector_rows = list(session.exec(select(DailySector).where(DailySector.date == actual_date)).all())  # 执行数据库查询，读取后续接口或计算需要的数据。
        dragon_rows = list(session.exec(select(DragonSector).where(DragonSector.date == actual_date)).all())  # 执行数据库查询，读取后续接口或计算需要的数据。
        dragon_sector_map: dict[str, list[str]] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            str(row.code or "").strip(): _parse_json_list(row.sectors) # 调用这行代码对应的处理能力，推进当前业务流程。
            for row in dragon_rows  # 遍历数据集合，逐项执行同一套处理逻辑。
            if str(row.code or "").strip()  # 判断 str(row.code or "").strip()，决定是否进入这个处理分支。
        }
        sector_names = {str(row.sector_name or "").strip() for row in sector_rows if str(row.sector_name or "").strip()} # 设置 sector_names，保存后续处理需要使用的值。
        jiuyan_context_by_code = _load_jiuyan_context_by_code(actual_date, session) # 设置 jiuyan_context_by_code，保存后续处理需要使用的值。

        bundle: dict[str, dict[str, Any]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
        missing_codes: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if use_cache and not force_refresh:  # 判断 use_cache and not force_refresh，决定是否进入这个处理分支。
            for row in limit_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
                code = str(row.code or "").strip() # 设置 code，保存后续处理需要使用的值。
                cached = _cached_analysis(session, actual_date, code) # 设置 cached，保存后续处理需要使用的值。
                if cached is not None:  # 判断 cached is not None，决定是否进入这个处理分支。
                    bundle[code] = cached # 执行当前语句，完成该位置对应的数据处理或流程控制。
                else:  # 处理上一个条件不成立时的备用逻辑。
                    missing_codes.append(code) # 调用这行代码对应的处理能力，推进当前业务流程。
        else:  # 处理上一个条件不成立时的备用逻辑。
            missing_codes = [str(row.code or "").strip() for row in limit_rows] # 设置 missing_codes，保存后续处理需要使用的值。

        for row in limit_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            code = str(row.code or "").strip() # 设置 code，保存后续处理需要使用的值。
            if code not in missing_codes:  # 判断 code not in missing_codes，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            stock_payload = _stock_row_payload( # 设置 stock_payload，保存后续处理需要使用的值。
                row=row, # 设置 row，保存后续处理需要使用的值。
                dragon_sectors=dragon_sector_map.get(code, []), # 设置 dragon_sectors，保存后续处理需要使用的值。
                sector_names=sector_names, # 设置 sector_names，保存后续处理需要使用的值。
                jiuyan_context=jiuyan_context_by_code.get(code), # 设置 jiuyan_context，保存后续处理需要使用的值。
            )
            analysis = _build_single_analysis(trade_date=actual_date, stock_payload=stock_payload) # 设置 analysis，保存后续处理需要使用的值。
            analysis.update( # 调用这行代码对应的处理能力，推进当前业务流程。
                {
                    "requested_date": requested_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "actual_date": actual_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "version": THEME_ANALYSIS_VERSION, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "updated_at": _now_str(), # 调用这行代码对应的处理能力，推进当前业务流程。
                }
            )
            bundle[code] = analysis # 执行当前语句，完成该位置对应的数据处理或流程控制。

        analyses = list(bundle.values()) # 设置 analyses，保存后续处理需要使用的值。
        _assign_market_roles(analyses) # 调用这行代码对应的处理能力，推进当前业务流程。
        external_context = _load_external_context(actual_date) if effective_external_context else [] # 设置 external_context，保存后续处理需要使用的值。
        for analysis in analyses:  # 遍历数据集合，逐项执行同一套处理逻辑。
            catalyst_score, linked = _catalyst_alignment( # 调用这行代码对应的处理能力，推进当前业务流程。
                analysis=analysis, # 设置 analysis，保存后续处理需要使用的值。
                external_context=external_context, # 设置 external_context，保存后续处理需要使用的值。
            )
            analysis["mode"] = normalized_mode # 执行当前语句，完成该位置对应的数据处理或流程控制。
            analysis["catalyst_alignment_score"] = catalyst_score # 执行当前语句，完成该位置对应的数据处理或流程控制。
            analysis["linked_external_catalysts"] = linked # 执行当前语句，完成该位置对应的数据处理或流程控制。
            analysis["theme_alignment_score"] = _theme_alignment_score( # 调用这行代码对应的处理能力，推进当前业务流程。
                company_evidence_score=int(analysis.get("company_evidence_score") or 0), # 设置 company_evidence_score，保存后续处理需要使用的值。
                market_confirmation_score=int(analysis.get("market_confirmation_score") or 0), # 设置 market_confirmation_score，保存后续处理需要使用的值。
                catalyst_alignment_score=catalyst_score, # 设置 catalyst_alignment_score，保存后续处理需要使用的值。
                mode=normalized_mode, # 设置 mode，保存后续处理需要使用的值。
            )
            analysis["core_eligible"] = _is_core_eligible(analysis) # 调用这行代码对应的处理能力，推进当前业务流程。
            analysis["theme_note"] = _build_theme_note(analysis) # 调用这行代码对应的处理能力，推进当前业务流程。
            if not use_cache:  # 判断 not use_cache，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            _persist_analysis(session, actual_date, str(analysis.get("code") or ""), analysis) # 调用这行代码对应的处理能力，推进当前业务流程。

        if use_cache:  # 判断 use_cache，决定是否进入这个处理分支。
            session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。

        return bundle  # 返回当前函数的处理结果或页面要渲染的结构。
    finally:  # 无论成功还是失败都执行这里的收尾逻辑。
        if owns_session:  # 判断 owns_session，决定是否进入这个处理分支。
            session.close() # 调用这行代码对应的处理能力，推进当前业务流程。


def rebuild_external_catalyst_cache(  # 定义 rebuild_external_catalyst_cache 函数，把这段可复用处理逻辑集中封装。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    session: Session | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, dict[str, Any]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return build_stock_theme_analysis_bundle(  # 返回当前函数的处理结果或页面要渲染的结构。
        trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        session=session, # 设置 session，保存后续处理需要使用的值。
        use_cache=True, # 设置 use_cache，保存后续处理需要使用的值。
        include_external_context=True, # 设置 include_external_context，保存后续处理需要使用的值。
        mode=ANALYSIS_MODE_EXTERNAL, # 设置 mode，保存后续处理需要使用的值。
        force_refresh=True, # 设置 force_refresh，保存后续处理需要使用的值。
    )


def _serialize_board_stock(payload: dict[str, Any]) -> StockThemeBoardStockResponse:  # 定义 _serialize_board_stock 函数，把这段可复用处理逻辑集中封装。
    return StockThemeBoardStockResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        code=str(payload.get("code") or ""), # 设置 code，保存后续处理需要使用的值。
        name=str(payload.get("name") or ""), # 设置 name，保存后续处理需要使用的值。
        board=int(payload.get("board") or 0), # 设置 board，保存后续处理需要使用的值。
        amount=_safe_float(payload.get("amount"), 0.0), # 设置 amount，保存后续处理需要使用的值。
        float_val=_safe_float(payload.get("float_val"), 0.0), # 设置 float_val，保存后续处理需要使用的值。
        first_time=str(payload.get("first_time") or ""), # 设置 first_time，保存后续处理需要使用的值。
        seal_time=str(payload.get("seal_time") or ""), # 设置 seal_time，保存后续处理需要使用的值。
        open_count=int(payload.get("open_count") or 0), # 设置 open_count，保存后续处理需要使用的值。
        reason=str(payload.get("reason") or ""), # 设置 reason，保存后续处理需要使用的值。
        concepts=list(payload.get("concepts") or []), # 设置 concepts，保存后续处理需要使用的值。
        theme_status=str(payload.get("theme_status") or ""), # 设置 theme_status，保存后续处理需要使用的值。
        primary_theme_key=str(payload.get("primary_theme_key") or ""), # 设置 primary_theme_key，保存后续处理需要使用的值。
        primary_theme_label=str(payload.get("primary_theme_label") or ""), # 设置 primary_theme_label，保存后续处理需要使用的值。
        parent_theme_key=str(payload.get("parent_theme_key") or ""), # 设置 parent_theme_key，保存后续处理需要使用的值。
        parent_theme_label=str(payload.get("parent_theme_label") or ""), # 设置 parent_theme_label，保存后续处理需要使用的值。
        confidence=_clamp_ratio(payload.get("confidence", 0.0)), # 设置 confidence，保存后续处理需要使用的值。
        timing_role=str(payload.get("timing_role") or ""), # 设置 timing_role，保存后续处理需要使用的值。
        leader_status=str(payload.get("leader_status") or ""), # 设置 leader_status，保存后续处理需要使用的值。
        leader_code=str(payload.get("leader_code") or ""), # 设置 leader_code，保存后续处理需要使用的值。
        leader_name=str(payload.get("leader_name") or ""), # 设置 leader_name，保存后续处理需要使用的值。
        leader_first_time=str(payload.get("leader_first_time") or ""), # 设置 leader_first_time，保存后续处理需要使用的值。
        core_eligible=bool(payload.get("core_eligible")), # 设置 core_eligible，保存后续处理需要使用的值。
        company_evidence_score=int(payload.get("company_evidence_score") or 0), # 设置 company_evidence_score，保存后续处理需要使用的值。
        market_confirmation_score=int(payload.get("market_confirmation_score") or 0), # 设置 market_confirmation_score，保存后续处理需要使用的值。
        theme_alignment_score=int(payload.get("theme_alignment_score") or 0), # 设置 theme_alignment_score，保存后续处理需要使用的值。
        theme_note=str(payload.get("theme_note") or ""), # 设置 theme_note，保存后续处理需要使用的值。
        display_theme_key=str(payload.get("display_theme_key") or ""), # 设置 display_theme_key，保存后续处理需要使用的值。
        display_theme_label=str(payload.get("display_theme_label") or ""), # 设置 display_theme_label，保存后续处理需要使用的值。
        member_tier=str(payload.get("member_tier") or ""), # 设置 member_tier，保存后续处理需要使用的值。
        driver_evidence=[_serialize_evidence(item) for item in list(payload.get("driver_evidence_cards") or [])[:2]], # 设置 driver_evidence，保存后续处理需要使用的值。
    )


DISPLAY_CLUSTER_RULES: tuple[dict[str, Any], ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {
        "key": "optics_display", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "光学显示/MicroLED", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("micro led", "microled", "mini led", "miniled", "oled", "光电", "光学显示", "显示模组", "ar眼镜", "vr眼镜", "显示面板", "led显示"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"communications_optics", "semiconductor_hardware"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "openclaw", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "OpenClaw", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("openclaw",), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"software_services", "semiconductor_hardware"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "power_grid", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "电力/算电协同", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("算电协同", "智能电网", "电力", "电网", "绿电", "南网", "国网", "特高压", "变压器", "虚拟电厂", "输变电"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"energy_resources", "advanced_manufacturing", "software_services"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "optics_cpo", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "光通信/CPO", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("cpo", "光通信", "光模块", "800g", "1.6t", "硅光", "光器件", "eml", "高速光模块"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"communications_optics", "semiconductor_hardware"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "pcb_components", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "PCB/元件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("pcb", "元件", "覆铜板", "mlcc", "m9", "pram", "电子树脂", "高频高速板"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"communications_optics", "semiconductor_hardware", "advanced_manufacturing"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "compute_data_center", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "算力/数据中心", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("算力", "算力租赁", "智算", "数据中心", "服务器", "液冷", "idc", "aidc", "云计算", "机房", "腾讯", "华为", "算力pcb", "ai服务器"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"software_services", "semiconductor_hardware"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "ai_apps", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "AI应用", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("ai应用", "ai数据标注", "数据要素", "数字人", "ai安全", "人工智能", "大模型", "deepseek应用"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"software_services", "consumer_retail"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "pv_storage", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "光伏储能", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("光伏", "储能", "逆变器", "ups", "hjt", "组件", "储能设备"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"energy_resources"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "wind_power", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "风电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("风电设备", "海上风电", "风机", "风机叶片", "叶片", "塔筒"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"energy_resources", "advanced_manufacturing"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "lithium_battery", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "锂电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("锂电", "锂", "电池", "磷酸铁锂", "固态电池", "隔膜", "正极", "负极", "锂盐"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"energy_resources"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "gold_silver", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "黄金白银", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("白银", "贵金属", "金矿", "银矿", "黄金概念", "金价", "银价", "黄金珠宝", "黄金饰品", "现货黄金", "现货白银"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"energy_resources", "finance_china_assets", "advanced_manufacturing"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "nonferrous_metals", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "有色金属", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("有色金属", "工业金属", "铜", "铝", "铅", "锌", "钼", "钨", "铟", "电解铝"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"energy_resources", "finance_china_assets", "advanced_manufacturing"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "hydrogen", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "氢能", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("氢能", "氢", "燃料电池", "制氢", "加氢站"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"energy_resources"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "oil_gas_lng", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "油气/LNG", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("天然气", "lng", "燃气", "油服", "油气", "石油", "海工", "炼化", "油气开采", "油服工程", "燃气Ⅱ", "炼化及贸"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": set(), # 调用这行代码对应的处理能力，推进当前业务流程。
    },
    {
        "key": "chemicals", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "化工", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("化工", "化纤", "化学原料", "pvc", "尿素", "甲醇", "铛白粉", "化肥", "熟料", "炼化", "焦煤", "煤化工", "氯碱"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"energy_resources"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "robotics", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "机器人", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("机器人", "人形机器人", "机器狗", "减速器", "机器人灵巧手", "关节"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"advanced_manufacturing"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "aerospace", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "航天/低空", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("航天", "商业航天", "低空", "无人机", "卫星", "航空"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"advanced_manufacturing", "transport_logistics"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "industrial_equipment", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "高端装备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("高端装备", "工业母机", "机床", "数控", "专用设备", "通用设备"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"advanced_manufacturing"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "pharma", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "医药", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("医药", "医疗", "创新药", "adc", "医疗器械", "脑机接口"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"health_biotech"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "consumer_retail", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "消费零售", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("消费", "商贸零售", "零售", "贸易", "酒类", "饮料", "食品", "家居"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"consumer_retail"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "liquor", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "白酒", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("白酒", "白酒概念", "白酒酿造", "酱香", "浓香", "飞天茅台", "五粮液", "泸州老窖", "汾酒"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"consumer_retail", "finance_china_assets"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "china_assets", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "中国资产", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("国资", "中国资产", "券商", "互联网金融", "保险", "银行"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"finance_china_assets"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "transport_logistics", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "航运物流", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("物流", "快递", "航运", "港口", "机场", "航空"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": {"transport_logistics"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "agriculture", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "农业", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("农业", "种植", "种子", "粮食", "玉米", "农产品", "养殖"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": set(), # 调用这行代码对应的处理能力，推进当前业务流程。
    },
    {
        "key": "utilities", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "公用事业", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("水务", "供水", "燃气", "环保"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": set(), # 调用这行代码对应的处理能力，推进当前业务流程。
    },
    {
        "key": "mna", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "并购重组", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("并购", "重组", "收购", "控制权", "资产注入", "股权变更", "借壳", "拟收购"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": set(), # 调用这行代码对应的处理能力，推进当前业务流程。
    },
    {
        "key": "announcement", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "公告驱动", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("公告", "业绩预增", "业绩预告", "中标", "订单", "签约"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "parent_keys": set(), # 调用这行代码对应的处理能力，推进当前业务流程。
    },
)
DISPLAY_CLUSTER_BY_KEY = {item["key"]: item for item in DISPLAY_CLUSTER_RULES} # 设置 DISPLAY_CLUSTER_BY_KEY，保存后续处理需要使用的值。
DISPLAY_EVENT_KEYS = {"mna", "announcement"} # 设置 DISPLAY_EVENT_KEYS，保存后续处理需要使用的值。
MEMBER_TIER_ORDER = { # 设置 MEMBER_TIER_ORDER，保存后续处理需要使用的值。
    "pure_mainline": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "linked": 1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "event": 2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
}

STRONG_DISPLAY_CLUSTER_RULES: tuple[dict[str, Any], ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "openclaw", "label": "OpenClaw", "tokens": ("openclaw",)}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {
        "key": "optics_display", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "\u5149\u5b66\u663e\u793a/MicroLED", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "tokens": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "micro led", "microled", "mini led", "miniled", "micro-led", "mini-led", "oled", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "\u5149\u5b66\u5149\u7535", "\u5149\u7535", "\u5149\u5b66\u663e\u793a", "\u663e\u793a\u6a21\u7ec4", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "\u663e\u793a\u5c4f", "\u9762\u677f", "\u73bb\u7483\u57fa\u677f", "\u504f\u5149\u7247", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
    },
    {
        "key": "optics_cpo", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "\u5149\u901a\u4fe1/CPO", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "tokens": ("cpo", "\u5149\u901a\u4fe1", "\u5149\u6a21\u5757", "800g", "1.6t", "\u7845\u5149", "\u5149\u5668\u4ef6", "eml", "\u9ad8\u901f\u5149\u6a21\u5757", "\u5149\u7ea4"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "pcb_components", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "PCB/\u5143\u4ef6", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "tokens": ("pcb", "\u5143\u4ef6", "\u8986\u94dc\u677f", "mlcc", "m9", "pram", "\u7535\u5b50\u6811\u8102", "\u9ad8\u9891\u9ad8\u901f\u677f"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "compute_data_center", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "\u7b97\u529b/\u6570\u636e\u4e2d\u5fc3", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "tokens": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "\u7b97\u529b", "\u7b97\u529b\u79df\u8d41", "\u667a\u7b97", "\u667a\u7b97\u4e2d\u5fc3", "\u6570\u636e\u4e2d\u5fc3", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "idc", "aidc", "\u4e91\u8ba1\u7b97", "\u673a\u623f", "\u6db2\u51b7", "\u670d\u52a1\u5668", "ai\u670d\u52a1\u5668", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "\u817e\u8baf", "\u534e\u4e3a", "\u82f1\u4f1f\u8fbe", "\u963f\u91cc", "\u767e\u5ea6", "\u6570\u636e\u4ea4\u6613\u6240", "\u6570\u636e\u8d44\u6e90" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
    },
    {"key": "ai_apps", "label": "AI\u5e94\u7528", "tokens": ("ai\u5e94\u7528", "ai\u6570\u636e\u6807\u6ce8", "\u6570\u636e\u8981\u7d20", "ai\u5b89\u5168", "ai\u966a\u7ec3", "\u6570\u5b57\u4eba", "deepseek\u5e94\u7528", "\u5927\u6a21\u578b\u5e94\u7528")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "power_grid", "label": "\u7535\u529b/\u7b97\u7535\u534f\u540c", "tokens": ("\u7b97\u7535\u534f\u540c", "\u667a\u80fd\u7535\u7f51", "\u7535\u7f51", "\u7535\u529b", "\u7eff\u7535", "\u865a\u62df\u7535\u5382", "\u7279\u9ad8\u538b", "\u53d8\u538b\u5668", "\u7535\u7f51\u8bbe\u5907", "\u8f93\u53d8\u7535", "\u5357\u7f51", "\u56fd\u7f51")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "pv_storage", "label": "\u5149\u4f0f\u50a8\u80fd", "tokens": ("\u5149\u4f0f", "\u50a8\u80fd", "\u7ec4\u4ef6", "\u9006\u53d8\u5668", "hjt", "ups")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "wind_power", "label": "\u98ce\u7535", "tokens": ("\u98ce\u7535\u8bbe\u5907", "\u6d77\u4e0a\u98ce\u7535", "\u98ce\u673a", "\u98ce\u673a\u53f6\u7247", "\u53f6\u7247", "\u5854\u7b52")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "lithium_battery", "label": "\u9502\u7535", "tokens": ("\u9502\u7535", "\u9502", "\u7535\u6c60", "\u78f7\u9178\u94c1\u9502", "\u9502\u76d0", "\u9694\u819c", "\u6b63\u6781", "\u8d1f\u6781")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "gold_silver", "label": "\u9ec4\u91d1\u767d\u94f6", "tokens": ("\u767d\u94f6", "\u8d35\u91d1\u5c5e", "\u91d1\u77ff", "\u94f6\u77ff", "\u9ec4\u91d1\u6982\u5ff5", "\u91d1\u4ef7", "\u94f6\u4ef7", "\u9ec4\u91d1\u73e0\u5b9d", "\u9ec4\u91d1\u9970\u54c1", "\u73b0\u8d27\u9ec4\u91d1", "\u73b0\u8d27\u767d\u94f6")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "nonferrous_metals", "label": "\u6709\u8272\u91d1\u5c5e", "tokens": ("\u6709\u8272\u91d1\u5c5e", "\u5de5\u4e1a\u91d1\u5c5e", "\u94dc", "\u94dd", "\u94c5", "\u950c", "\u94bc", "\u94a8", "\u94df", "\u7535\u89e3\u94dd")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "hydrogen", "label": "\u6c22\u80fd", "tokens": ("\u6c22\u80fd", "\u5236\u6c22", "\u71c3\u6599\u7535\u6c60", "\u6c22\u71c3\u6599")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "oil_gas_lng", "label": "\u6cb9\u6c14/LNG", "tokens": ("\u5929\u7136\u6c14", "lng", "\u71c3\u6c14", "\u6cb9\u670d", "\u6cb9\u6c14", "\u77f3\u6cb9", "\u6d77\u5de5", "\u70bc\u5316", "\u6cb9\u6c14\u5f00\u91c7", "\u6cb9\u670d\u5de5\u7a0b", "\u71c3\u6c14\u2161", "\u70bc\u5316\u53ca\u8d38")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "chemicals", "label": "\u5316\u5de5", "tokens": ("\u5316\u5de5", "\u5316\u5b66\u539f\u6599", "\u5316\u5b66\u5236\u54c1", "\u5316\u7ea4", "\u77f3\u6cb9", "\u7164", "pvc", "\u5c3f\u7d20", "\u7532\u9187", "\u94db\u767d\u7c89", "\u5316\u80a5", "\u70bc\u5316")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "robotics", "label": "\u673a\u5668\u4eba", "tokens": ("\u673a\u5668\u4eba", "\u4eba\u5f62", "\u673a\u5668\u72d7", "\u51cf\u901f\u5668", "\u7075\u5de7\u624b")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "aerospace", "label": "\u822a\u5929/\u4f4e\u7a7a", "tokens": ("\u822a\u5929", "\u5546\u4e1a\u822a\u5929", "\u4f4e\u7a7a", "\u65e0\u4eba\u673a", "\u536b\u661f", "\u822a\u7a7a")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "industrial_equipment", "label": "\u9ad8\u7aef\u88c5\u5907", "tokens": ("\u9ad8\u7aef\u88c5\u5907", "\u5de5\u4e1a\u6bcd\u673a", "\u673a\u5e8a", "\u6570\u63a7", "\u4e13\u7528\u8bbe\u5907", "\u901a\u7528\u8bbe\u5907")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "pharma", "label": "\u533b\u836f", "tokens": ("\u533b\u836f", "\u533b\u7597", "adc", "\u521b\u65b0\u836f", "\u8111\u673a\u63a5\u53e3", "\u533b\u7597\u5668\u68b0")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "consumer_retail", "label": "\u6d88\u8d39\u96f6\u552e", "tokens": ("\u96f6\u552e", "\u5546\u8d38\u96f6\u552e", "\u8d38\u6613", "\u9152\u7c7b", "\u6d88\u8d39", "\u5bb6\u5c45", "\u98df\u54c1", "\u996e\u6599")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "liquor", "label": "\u767d\u9152", "tokens": ("\u767d\u9152", "\u767d\u9152\u6982\u5ff5", "\u767d\u9152\u917f\u9020", "\u9171\u9999", "\u6d53\u9999", "\u98de\u5929\u8305\u53f0", "\u4e94\u7cae\u6db2", "\u6cf8\u5dde\u8001\u7a96", "\u6c7e\u9152")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "china_assets", "label": "\u4e2d\u56fd\u8d44\u4ea7", "tokens": ("\u56fd\u8d44", "\u4e2d\u56fd\u8d44\u4ea7", "\u5238\u5546", "\u591a\u5143\u91d1\u878d", "\u4fdd\u9669", "\u94f6\u884c")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "transport_logistics", "label": "\u822a\u8fd0\u7269\u6d41", "tokens": ("\u7269\u6d41", "\u5feb\u9012", "\u822a\u8fd0", "\u6e2f\u53e3", "\u673a\u573a", "\u822a\u7a7a")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "agriculture", "label": "\u519c\u4e1a", "tokens": ("\u519c\u4e1a", "\u79cd\u690d", "\u7389\u7c73", "\u79cd\u5b50", "\u7cae\u98df", "\u519c\u4ea7\u54c1")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {"key": "utilities", "label": "\u516c\u7528\u4e8b\u4e1a", "tokens": ("\u6c34\u52a1", "\u4f9b\u6c34", "\u71c3\u6c14")}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)

DISPLAY_PARENT_HINTS: dict[str, set[str]] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "openclaw": {"software_services", "semiconductor_hardware", "communications_optics", "ai_compute"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "optics_display": set(), # 调用这行代码对应的处理能力，推进当前业务流程。
    "optics_cpo": {"software_services", "semiconductor_hardware", "communications_optics", "ai_compute"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "pcb_components": {"semiconductor_hardware", "communications_optics", "ai_compute", "advanced_manufacturing"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "compute_data_center": {"software_services", "semiconductor_hardware", "communications_optics", "ai_compute"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "ai_apps": {"software_services", "consumer_retail", "ai_compute"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "power_grid": {"energy_resources", "advanced_manufacturing"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "pv_storage": {"energy_resources"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "wind_power": {"energy_resources", "advanced_manufacturing"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "lithium_battery": {"energy_resources"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "gold_silver": {"energy_resources", "finance_china_assets", "advanced_manufacturing"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "nonferrous_metals": {"energy_resources", "finance_china_assets", "advanced_manufacturing"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "hydrogen": {"energy_resources"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "oil_gas_lng": set(), # 调用这行代码对应的处理能力，推进当前业务流程。
    "chemicals": {"energy_resources"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "robotics": {"advanced_manufacturing", "consumer_retail"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "aerospace": {"advanced_manufacturing", "transport_logistics"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "industrial_equipment": {"advanced_manufacturing"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "pharma": {"health_biotech"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "consumer_retail": {"consumer_retail"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "liquor": {"consumer_retail", "finance_china_assets"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "china_assets": {"finance_china_assets", "energy_resources", "advanced_manufacturing"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "transport_logistics": {"transport_logistics"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "agriculture": set(), # 调用这行代码对应的处理能力，推进当前业务流程。
    "utilities": set(), # 调用这行代码对应的处理能力，推进当前业务流程。
}

EVENTISH_SOURCE_TYPES = {"announcement"} # 设置 EVENTISH_SOURCE_TYPES，保存后续处理需要使用的值。
POWER_CARRIER_STRONG_TOKENS = ( # 设置 POWER_CARRIER_STRONG_TOKENS，保存后续处理需要使用的值。
    "电算协同", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "智能电网", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电网设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "变压器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "特高压", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "HVDC", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "直流电源", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "配电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电源系统", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "抽水蓄能", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "火电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "煤电机组", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "输变电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电力模组", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
POWER_CARRIER_HARD_TOKENS = ( # 设置 POWER_CARRIER_HARD_TOKENS，保存后续处理需要使用的值。
    "变压器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "特高压", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "HVDC", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "直流电源", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "配电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电源系统", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "抽水蓄能", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "火电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "煤电机组", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "输变电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电力模组", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
POWER_CARRIER_MEDIUM_TOKENS = ( # 设置 POWER_CARRIER_MEDIUM_TOKENS，保存后续处理需要使用的值。
    "电力", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电网", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "绿电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "风电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "储能", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "供电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "国网", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "南网", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "磁性元件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
COMPUTE_PURE_SOFTWARE_TOKENS = ( # 设置 COMPUTE_PURE_SOFTWARE_TOKENS，保存后续处理需要使用的值。
    "AI智能体", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "视频生成", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "数据库", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "AI营销", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "数字人", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "短剧", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "大模型应用", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "AI应用", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "SaaS", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
AI_APPS_STRONG_TOKENS = ( # 设置 AI_APPS_STRONG_TOKENS，保存后续处理需要使用的值。
    "AI应用", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "AI传媒", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "AI营销", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "AI影视", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "AI漫剧", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "短剧", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "微短剧", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "数字人", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "数据标注", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "数据要素", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "AI安全", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "大模型应用", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "智能客服", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "直播电商", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电商场景", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "内容生成", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "Agent", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "agent", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
AI_APPS_CONTENT_TOKENS = ( # 设置 AI_APPS_CONTENT_TOKENS，保存后续处理需要使用的值。
    "传媒", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "影视", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "漫剧", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "短剧", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "微短剧", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "直播", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电商", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "营销", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "数字人", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "内容", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "客服", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "陪练", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "教育", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
COMPUTE_INFRA_HARD_TOKENS = ( # 设置 COMPUTE_INFRA_HARD_TOKENS，保存后续处理需要使用的值。
    "数据中心", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "AIDC", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "IDC", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "智算", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "智算中心", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "算力中心", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "服务器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "液冷", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "机房", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "CPO", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "光模块", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "交换机", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "铜缆", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "PCB", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "E-glass", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "GPU", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
WEAK_OPTICS_POWER_HINT_TOKENS = POWER_CARRIER_MEDIUM_TOKENS + ("超级电容", "UPS", "ups") # 设置 WEAK_OPTICS_POWER_HINT_TOKENS，保存后续处理需要使用的值。
WEAK_OPTICS_COMPUTE_HINT_TOKENS = ( # 设置 WEAK_OPTICS_COMPUTE_HINT_TOKENS，保存后续处理需要使用的值。
    "算力", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "数据中心", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "智算", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "液冷", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "服务器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "IDC", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "AIDC", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "机房", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
PV_STORAGE_COMPUTE_HARD_TOKENS = ("液冷", "液冷CDU", "CDU", "服务器", "AI智算", "智算场景") # 设置 PV_STORAGE_COMPUTE_HARD_TOKENS，保存后续处理需要使用的值。
PV_STORAGE_POWER_HARD_TOKENS = ( # 设置 PV_STORAGE_POWER_HARD_TOKENS，保存后续处理需要使用的值。
    "变压器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "高频变压器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "MFT变压器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "磁性元器件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电源管理", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "UPS", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "HVDC", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电力模块", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "直流电源", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
PV_STORAGE_AEROSPACE_HARD_TOKENS = ( # 设置 PV_STORAGE_AEROSPACE_HARD_TOKENS，保存后续处理需要使用的值。
    "商业航天", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "航天发射", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "火箭", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "卫星", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "低空经济", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "发射与回收", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "箭体", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "发动机", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
PV_STORAGE_POWER_CONCEPT_TOKENS = ("公用事业", "电力", "电力行业", "新能源发电", "电气设备", "电源设备", "输配电") # 设置 PV_STORAGE_POWER_CONCEPT_TOKENS，保存后续处理需要使用的值。
PV_STORAGE_PV_CONCEPT_TOKENS = ("光伏", "光伏设备", "BIPV", "钨丝", "石英砂") # 设置 PV_STORAGE_PV_CONCEPT_TOKENS，保存后续处理需要使用的值。
WIND_POWER_HARD_TOKENS = ("风电设备", "海上风电", "风机", "风机叶片", "叶片", "塔筒", "铸件") # 设置 WIND_POWER_HARD_TOKENS，保存后续处理需要使用的值。
WIND_POWER_CONCEPT_TOKENS = ("风电设备", "海上风电") # 设置 WIND_POWER_CONCEPT_TOKENS，保存后续处理需要使用的值。
LITHIUM_BATTERY_HARD_TOKENS = ("磷酸铁锂", "三元", "锂盐", "负极", "正极", "隔膜", "电解液", "锂矿", "电池材料") # 设置 LITHIUM_BATTERY_HARD_TOKENS，保存后续处理需要使用的值。
LITHIUM_TO_PV_HARD_TOKENS = ("太空光伏", "太阳能", "光伏", "光伏设备", "组件", "电池片", "钙钛矿", "TOPCon", "HJT", "BC电池") # 设置 LITHIUM_TO_PV_HARD_TOKENS，保存后续处理需要使用的值。
SPACE_SOLAR_HARD_TOKENS = ("太空光伏", "航天太阳能", "卫星用光伏", "卫星太阳能", "航天太阳能电池", "太空能源") # 设置 SPACE_SOLAR_HARD_TOKENS，保存后续处理需要使用的值。
LITHIUM_BATTERY_CONCEPT_TOKENS = ("锂", "能源金属") # 设置 LITHIUM_BATTERY_CONCEPT_TOKENS，保存后续处理需要使用的值。
GOLD_SILVER_HARD_TOKENS = ("白银", "贵金属", "金矿", "银矿", "黄金概念", "金价", "银价", "黄金珠宝", "黄金饰品", "现货黄金", "现货白银") # 设置 GOLD_SILVER_HARD_TOKENS，保存后续处理需要使用的值。
NONFERROUS_METAL_HARD_TOKENS = ("有色金属", "工业金属", "铜", "铝", "铅", "锌", "钼", "钨", "铟", "电解铝", "铝板带箔", "铜价上涨", "铝价上涨", "钼价", "钨价") # 设置 NONFERROUS_METAL_HARD_TOKENS，保存后续处理需要使用的值。
LIQUOR_HARD_TOKENS = ("白酒", "白酒概念", "白酒酿造", "酱香", "浓香", "飞天茅台", "五粮液", "泸州老窖", "山西汾酒", "古井贡酒", "金种子酒", "酒鬼酒", "皇台酒业", "金徽酒") # 设置 LIQUOR_HARD_TOKENS，保存后续处理需要使用的值。
OPTICS_CPO_HARD_TOKENS = ( # 设置 OPTICS_CPO_HARD_TOKENS，保存后续处理需要使用的值。
    "CPO", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "OCS", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "光模块", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "800G", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "1.6T", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "硅光", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "光器件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "高速光模块", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "EML", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
OPTICS_CPO_LEGACY_TOKENS = ( # 设置 OPTICS_CPO_LEGACY_TOKENS，保存后续处理需要使用的值。
    "光纤", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "光缆", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "预制棒", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "光纤预制棒", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "保偏光纤", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "广播电视通信", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "基础网络通信", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "光网络系统", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
OPTICS_CPO_INDIRECT_TOKENS = ( # 设置 OPTICS_CPO_INDIRECT_TOKENS，保存后续处理需要使用的值。
    "间接投资", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "间接持有", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "间接参股", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "参股基金", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "持股99%", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "参股的", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
AEROSPACE_EQUIPMENT_TOKENS = ( # 设置 AEROSPACE_EQUIPMENT_TOKENS，保存后续处理需要使用的值。
    "航空装备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "军用直升机", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "直升机", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "发动机", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "军工", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
LOGISTICS_SERVICE_TOKENS = ("物流", "快递", "港口", "机场", "航运") # 设置 LOGISTICS_SERVICE_TOKENS，保存后续处理需要使用的值。

MNA_EVENT_TOKENS = ( # 设置 MNA_EVENT_TOKENS，保存后续处理需要使用的值。
    "拟收购", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "收购", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "并购", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "重组", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "重大资产重组", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "控制权", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "资产注入", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "借壳", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "股权变更", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "股权转让", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "增资", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "复牌", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "交易对方", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "标的公司", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)

INDIRECT_EVENT_TOKENS = ( # 设置 INDIRECT_EVENT_TOKENS，保存后续处理需要使用的值。
    "间接持有", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "间接参股", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "通过参股基金", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "持股比例很小", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "持股比例较小", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "持股比例较低", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "参股基金", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)

GENERIC_DISPLAY_EVENT_OVERRIDE_KEYS = { # 设置 GENERIC_DISPLAY_EVENT_OVERRIDE_KEYS，保存后续处理需要使用的值。
    "consumer_retail", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "china_assets", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "transport_logistics", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "agriculture", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "industrial_equipment", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "utilities", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}


def _analysis_theme_keys(payload: dict[str, Any]) -> set[str]:  # 定义 _analysis_theme_keys 函数，把这段可复用处理逻辑集中封装。
    keys = { # 设置 keys，保存后续处理需要使用的值。
        str(payload.get("primary_theme_key") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
        str(payload.get("parent_theme_key") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
    }
    return {item for item in keys if item}  # 返回当前函数的处理结果或页面要渲染的结构。


def _display_rule_scores(text: str, *, theme_keys: set[str]) -> dict[str, float]:  # 定义 _display_rule_scores 函数，把这段可复用处理逻辑集中封装。
    content = str(text or "") # 设置 content，保存后续处理需要使用的值。
    lowered = content.lower() # 设置 lowered，保存后续处理需要使用的值。
    scores: dict[str, float] = defaultdict(float) # 调用这行代码对应的处理能力，推进当前业务流程。
    for rule in DISPLAY_CLUSTER_RULES:  # 遍历数据集合，逐项执行同一套处理逻辑。
        hits = 0 # 设置 hits，保存后续处理需要使用的值。
        longest = 0 # 设置 longest，保存后续处理需要使用的值。
        for alias in rule["aliases"]:  # 遍历数据集合，逐项执行同一套处理逻辑。
            alias_text = str(alias or "").strip() # 设置 alias_text，保存后续处理需要使用的值。
            if not alias_text:  # 判断 not alias_text，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if alias_text.lower() in lowered:  # 判断 alias_text.lower() in lowered，决定是否进入这个处理分支。
                hits += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
                longest = max(longest, len(alias_text)) # 设置 longest，保存后续处理需要使用的值。
        if hits <= 0:  # 判断 hits <= 0，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        allowed_factor = 1.0 if _display_rule_allowed(str(rule["key"]), theme_keys) else 0.18 # 设置 allowed_factor，保存后续处理需要使用的值。
        parent_keys = set(rule.get("parent_keys") or set()) # 设置 parent_keys，保存后续处理需要使用的值。
        parent_factor = 1.0 if (not parent_keys or theme_keys.intersection(parent_keys)) else 0.55 # 设置 parent_factor，保存后续处理需要使用的值。
        scores[str(rule["key"])] += (hits * 10 + min(longest, 12)) * parent_factor * allowed_factor # 调用这行代码对应的处理能力，推进当前业务流程。
    return scores  # 返回当前函数的处理结果或页面要渲染的结构。


DISPLAY_PRIMARY_PRIORS: dict[str, dict[str, float]] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "ai_compute": {"compute_data_center": 12.0, "openclaw": 10.0, "ai_apps": 9.0, "optics_cpo": 8.0, "pcb_components": 7.0}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "software_services": {"compute_data_center": 12.0, "openclaw": 10.0, "ai_apps": 9.0, "pcb_components": 4.0}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "semiconductor_hardware": {"compute_data_center": 9.0, "optics_cpo": 10.0, "optics_display": 8.0, "pcb_components": 10.0}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "communications_optics": {"optics_cpo": 12.0, "optics_display": 10.0, "compute_data_center": 8.0, "pcb_components": 8.0}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "energy_resources": {"power_grid": 9.0, "pv_storage": 9.0, "wind_power": 9.0, "lithium_battery": 8.0, "hydrogen": 7.0, "chemicals": 7.0, "oil_gas_lng": 7.0}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "advanced_manufacturing": {"robotics": 10.0, "aerospace": 8.0, "industrial_equipment": 8.0, "pcb_components": 4.0, "wind_power": 5.0}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "health_biotech": {"pharma": 10.0}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "consumer_retail": {"consumer_retail": 10.0}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "finance_china_assets": {"china_assets": 10.0}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "transport_logistics": {"transport_logistics": 10.0}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "agriculture": {"agriculture": 10.0}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
}


def _display_freshness_weight(freshness_bucket: str, *, source_type: str) -> float:  # 定义 _display_freshness_weight 函数，把这段可复用处理逻辑集中封装。
    bucket = str(freshness_bucket or "").strip().lower() # 设置 bucket，保存后续处理需要使用的值。
    source = str(source_type or "").strip().lower() # 设置 source，保存后续处理需要使用的值。
    if source == "headline_tag":  # 判断 source == "headline_tag"，决定是否进入这个处理分支。
        return 1.18  # 返回当前函数的处理结果或页面要渲染的结构。
    if bucket == "fresh":  # 判断 bucket == "fresh"，决定是否进入这个处理分支。
        return 1.0  # 返回当前函数的处理结果或页面要渲染的结构。
    if bucket == "medium":  # 判断 bucket == "medium"，决定是否进入这个处理分支。
        return 0.7  # 返回当前函数的处理结果或页面要渲染的结构。
    if bucket == "stale":  # 判断 bucket == "stale"，决定是否进入这个处理分支。
        return 0.42  # 返回当前函数的处理结果或页面要渲染的结构。
    return 0.88  # 返回当前函数的处理结果或页面要渲染的结构。


def _event_override_for_display(  # 定义 _event_override_for_display 函数，把这段可复用处理逻辑集中封装。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    display_key: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    display_label: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[str, str, str] | None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not display_key:  # 判断 not display_key，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    text_parts = [str(payload.get("reason") or "")] # 设置 text_parts，保存后续处理需要使用的值。
    cards = list(payload.get("driver_evidence_cards") or [])[:3] # 设置 cards，保存后续处理需要使用的值。
    announcement_count = 0 # 设置 announcement_count，保存后续处理需要使用的值。
    investor_count = 0 # 设置 investor_count，保存后续处理需要使用的值。
    for card in cards:  # 遍历数据集合，逐项执行同一套处理逻辑。
        raw_text = str(card.get("raw_text") or "") # 设置 raw_text，保存后续处理需要使用的值。
        if raw_text:  # 判断 raw_text，决定是否进入这个处理分支。
            text_parts.append(raw_text) # 调用这行代码对应的处理能力，推进当前业务流程。
        source_type = str(card.get("source_type") or "") # 设置 source_type，保存后续处理需要使用的值。
        if source_type == "announcement":  # 判断 source_type == "announcement"，决定是否进入这个处理分支。
            announcement_count += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        elif source_type == "investor_relations":  # 判断 source_type == "investor_relations"，决定是否进入这个处理分支。
            investor_count += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    merged_text = " ".join(part for part in text_parts if part) # 设置 merged_text，保存后续处理需要使用的值。
    if not merged_text:  # 判断 not merged_text，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    mna_hits = sum(1 for token in MNA_EVENT_TOKENS if token in merged_text) # 设置 mna_hits，保存后续处理需要使用的值。
    indirect_hits = sum(1 for token in INDIRECT_EVENT_TOKENS if token in merged_text) # 设置 indirect_hits，保存后续处理需要使用的值。
    weak_generic_display = display_key in GENERIC_DISPLAY_EVENT_OVERRIDE_KEYS # 设置 weak_generic_display，保存后续处理需要使用的值。
    if mna_hits >= 2 and (announcement_count >= 1 or investor_count >= 1):  # 判断 mna_hits >= 2 and (announcement_count >= 1 or investor_count >= 1)，决定是否进入这个处理分支。
        return "mna", "并购重组", "event"  # 返回当前函数的处理结果或页面要渲染的结构。
    if weak_generic_display and mna_hits >= 1 and announcement_count >= 2:  # 判断 weak_generic_display and mna_hits >= 1 and announcement_count >= 2，决定是否进入这个处理分支。
        return "mna", "并购重组", "event"  # 返回当前函数的处理结果或页面要渲染的结构。
    if weak_generic_display and indirect_hits >= 1 and (announcement_count + investor_count) >= 1:  # 判断 weak_generic_display and indirect_hits >= 1 and (announcement_count + investor_count) >= 1，决定是否进入这个处理分支。
        return "announcement", "公告驱动", "event"  # 返回当前函数的处理结果或页面要渲染的结构。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


def _fallback_display_label(payload: dict[str, Any]) -> tuple[str, str]:  # 定义 _fallback_display_label 函数，把这段可复用处理逻辑集中封装。
    theme_status = str(payload.get("theme_status") or "") # 设置 theme_status，保存后续处理需要使用的值。
    primary_label = str(payload.get("primary_theme_label") or "").strip() # 设置 primary_label，保存后续处理需要使用的值。
    parent_label = str(payload.get("parent_theme_label") or "").strip() # 设置 parent_label，保存后续处理需要使用的值。

    if theme_status == "emerging":  # 判断 theme_status == "emerging"，决定是否进入这个处理分支。
        label = primary_label or parent_label # 设置 label，保存后续处理需要使用的值。
        if label and not any(fragment in label for fragment in BACKGROUND_TAG_FRAGMENTS):  # 判断 label and not any(fragment in label for fragment in BACKGROUND_TAG_FRAGMENTS)，决定是否进入这个处理分支。
            return f"emerging:{label}", label  # 返回当前函数的处理结果或页面要渲染的结构。
        if parent_label and not any(fragment in parent_label for fragment in BACKGROUND_TAG_FRAGMENTS):  # 判断 parent_label and not any(fragment in parent_label for fragment in BACKGROUND_TAG_FRAGMENTS)，决定是否进入这个处理分支。
            return f"fallback:{parent_label}", parent_label  # 返回当前函数的处理结果或页面要渲染的结构。
        return "fallback:其他概念", "其他概念"  # 返回当前函数的处理结果或页面要渲染的结构。

    for card in list(payload.get("driver_evidence_cards") or []):  # 遍历数据集合，逐项执行同一套处理逻辑。
        for tag in _card_catalyst_tags(  # 遍历数据集合，逐项执行同一套处理逻辑。
            card, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            theme_key=str(payload.get("primary_theme_key") or ""), # 设置 theme_key，保存后续处理需要使用的值。
            parent_theme_key=str(payload.get("parent_theme_key") or ""), # 设置 parent_theme_key，保存后续处理需要使用的值。
            theme_label_text=str(payload.get("primary_theme_label") or payload.get("parent_theme_label") or ""), # 设置 theme_label_text，保存后续处理需要使用的值。
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if _is_generic_catalyst_tag(tag, theme_label_text=str(payload.get("primary_theme_label") or "")):  # 判断 _is_generic_catalyst_tag(tag, theme_label_text=str(payload.get("primary_theme_label") or ""))，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            return f"fallback:{tag}", tag  # 返回当前函数的处理结果或页面要渲染的结构。

    label = (primary_label or parent_label or "其他概念").strip() or "其他概念" # 设置 label，保存后续处理需要使用的值。
    if any(fragment in label for fragment in BACKGROUND_TAG_FRAGMENTS):  # 判断 any(fragment in label for fragment in BACKGROUND_TAG_FRAGMENTS)，决定是否进入这个处理分支。
        label = parent_label or "其他概念" # 设置 label，保存后续处理需要使用的值。
    return f"fallback:{label}", label  # 返回当前函数的处理结果或页面要渲染的结构。


def _contains_any(text: str, tokens: tuple[str, ...]) -> bool:  # 定义 _contains_any 函数，把这段可复用处理逻辑集中封装。
    lowered = str(text or "").lower() # 设置 lowered，保存后续处理需要使用的值。
    return any(str(token or "").lower() in lowered for token in tokens if str(token or "").strip())  # 返回当前函数的处理结果或页面要渲染的结构。


def _company_evidence_text(payload: dict[str, Any]) -> str:  # 定义 _company_evidence_text 函数，把这段可复用处理逻辑集中封装。
    parts: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    text_parts = [str(payload.get("reason") or "")] # 设置 text_parts，保存后续处理需要使用的值。
    text_parts.extend(str(card.get("raw_text") or "") for card in list(payload.get("driver_evidence_cards") or [])[:3]) # 调用这行代码对应的处理能力，推进当前业务流程。
    for text in text_parts:  # 遍历数据集合，逐项执行同一套处理逻辑。
        segments = [segment.strip() for segment in str(text).split("|") if segment.strip()] # 设置 segments，保存后续处理需要使用的值。
        if not segments:  # 判断 not segments，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        parts.append(segments[-1] if len(segments) >= 2 else segments[0]) # 调用这行代码对应的处理能力，推进当前业务流程。
    return " ".join(parts)  # 返回当前函数的处理结果或页面要渲染的结构。


def _theme_family_match(theme_keys: set[str], rule_key: str) -> bool:  # 定义 _theme_family_match 函数，把这段可复用处理逻辑集中封装。
    family_keys = related_theme_keys(rule_key) # 设置 family_keys，保存后续处理需要使用的值。
    return bool(theme_keys.intersection(family_keys))  # 返回当前函数的处理结果或页面要渲染的结构。


def _display_rule_allowed(rule_key: str, theme_keys: set[str]) -> bool:  # 定义 _display_rule_allowed 函数，把这段可复用处理逻辑集中封装。
    hints = DISPLAY_PARENT_HINTS.get(str(rule_key or ""), set()) # 设置 hints，保存后续处理需要使用的值。
    return not hints or not theme_keys or bool(theme_keys.intersection(hints))  # 返回当前函数的处理结果或页面要渲染的结构。


def _match_strong_display_cluster(text: str, *, theme_keys: set[str]) -> tuple[str, str, bool]:  # 定义 _match_strong_display_cluster 函数，把这段可复用处理逻辑集中封装。
    lowered = str(text or "").lower() # 设置 lowered，保存后续处理需要使用的值。
    if not lowered:  # 判断 not lowered，决定是否进入这个处理分支。
        return "", "", False  # 返回当前函数的处理结果或页面要渲染的结构。
    priority = { # 设置 priority，保存后续处理需要使用的值。
        "openclaw": 18, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "optics_display": 16, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "optics_cpo": 15, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "compute_data_center": 14, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "ai_apps": 12, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "power_grid": 10, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "pv_storage": 9, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "wind_power": 9, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "lithium_battery": 9, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "gold_silver": 9, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "nonferrous_metals": 9, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "hydrogen": 9, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "chemicals": 9, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "robotics": 8, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aerospace": 8, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "industrial_equipment": 7, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "pharma": 7, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "consumer_retail": 6, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "liquor": 6, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "china_assets": 5, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "transport_logistics": 5, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "agriculture": 4, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "utilities": 4, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    best_key = "" # 设置 best_key，保存后续处理需要使用的值。
    best_label = "" # 设置 best_label，保存后续处理需要使用的值。
    best_score = 0.0 # 设置 best_score，保存后续处理需要使用的值。
    for rule in STRONG_DISPLAY_CLUSTER_RULES:  # 遍历数据集合，逐项执行同一套处理逻辑。
        rule_key = str(rule["key"]) # 设置 rule_key，保存后续处理需要使用的值。
        if not _display_rule_allowed(rule_key, theme_keys):  # 判断 not _display_rule_allowed(rule_key, theme_keys)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        hits = 0 # 设置 hits，保存后续处理需要使用的值。
        longest = 0 # 设置 longest，保存后续处理需要使用的值。
        for token in tuple(str(token or "").lower() for token in rule.get("tokens") or ()):  # 遍历数据集合，逐项执行同一套处理逻辑。
            if token and token in lowered:  # 判断 token and token in lowered，决定是否进入这个处理分支。
                hits += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
                longest = max(longest, len(token)) # 设置 longest，保存后续处理需要使用的值。
        if hits <= 0:  # 判断 hits <= 0，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        score = hits * 10 + min(longest, 12) * 0.6 + priority.get(rule_key, 0) # 设置 score，保存后续处理需要使用的值。
        if score > best_score:  # 判断 score > best_score，决定是否进入这个处理分支。
            best_key = rule_key # 设置 best_key，保存后续处理需要使用的值。
            best_label = str(rule["label"]) # 设置 best_label，保存后续处理需要使用的值。
            best_score = score # 设置 best_score，保存后续处理需要使用的值。
    if best_key:  # 判断 best_key，决定是否进入这个处理分支。
        return best_key, best_label, True  # 返回当前函数的处理结果或页面要渲染的结构。
    return "", "", False  # 返回当前函数的处理结果或页面要渲染的结构。


def _canonical_display_theme(  # 定义 _canonical_display_theme 函数，把这段可复用处理逻辑集中封装。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    display_key: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    display_label: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    member_tier: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[str, str, str, bool]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_keys = _analysis_theme_keys(payload) # 设置 theme_keys，保存后续处理需要使用的值。
    text_parts = [ # 设置 text_parts，保存后续处理需要使用的值。
        str(display_label or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        str(payload.get("primary_theme_label") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        str(payload.get("parent_theme_label") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        str(payload.get("reason") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
    ]
    text_parts.extend(str(card.get("raw_text") or "") for card in list(payload.get("driver_evidence_cards") or [])[:3]) # 调用这行代码对应的处理能力，推进当前业务流程。
    combined_text = " ".join(part for part in text_parts if part) # 设置 combined_text，保存后续处理需要使用的值。

    matched_key, matched_label, strong_match = _match_strong_display_cluster(combined_text, theme_keys=theme_keys) # 调用这行代码对应的处理能力，推进当前业务流程。
    family_display_keys = set(DISPLAY_PRIMARY_PRIORS.get(str(payload.get("primary_theme_key") or "").strip(), {})) or set( # 设置 family_display_keys，保存后续处理需要使用的值。
        DISPLAY_PRIMARY_PRIORS.get(str(payload.get("parent_theme_key") or "").strip(), {}) # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    if strong_match and display_key and matched_key and matched_key != display_key:  # 判断 strong_match and display_key and matched_key and matched_key != display_key，决定是否进入这个处理分支。
        if display_key in family_display_keys and matched_key in family_display_keys:  # 判断 display_key in family_display_keys and matched_key in family_display_keys，决定是否进入这个处理分支。
            strong_match = False # 设置 strong_match，保存后续处理需要使用的值。
    resolved_key = matched_key if strong_match else display_key # 设置 resolved_key，保存后续处理需要使用的值。
    resolved_label = matched_label if strong_match else display_label # 设置 resolved_label，保存后续处理需要使用的值。
    evidence_text = " ".join( # 设置 evidence_text，保存后续处理需要使用的值。
        part # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for part in (  # 遍历数据集合，逐项执行同一套处理逻辑。
            str(payload.get("reason") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            *(str(card.get("raw_text") or "") for card in list(payload.get("driver_evidence_cards") or [])[:3]),
        )
        if part  # 判断 part，决定是否进入这个处理分支。
    ).lower() # 调用这行代码对应的处理能力，推进当前业务流程。
    company_evidence_text = _company_evidence_text(payload).lower() # 设置 company_evidence_text，保存后续处理需要使用的值。
    concept_text = " ".join(str(item or "") for item in list(payload.get("concepts") or [])).lower() # 设置 concept_text，保存后续处理需要使用的值。
    merged_evidence_text = " ".join(part for part in (evidence_text, concept_text, company_evidence_text) if part) # 设置 merged_evidence_text，保存后续处理需要使用的值。
    secondary_keys = {str(item.get("key") or "") for item in list(payload.get("secondary_themes") or [])} # 设置 secondary_keys，保存后续处理需要使用的值。
    background_keys = {str(item.get("key") or "") for item in list(payload.get("background_themes") or [])} # 设置 background_keys，保存后续处理需要使用的值。
    gold_silver_hits = sum(1 for token in GOLD_SILVER_HARD_TOKENS if token.lower() in merged_evidence_text) # 设置 gold_silver_hits，保存后续处理需要使用的值。
    nonferrous_hits = sum(1 for token in NONFERROUS_METAL_HARD_TOKENS if token.lower() in merged_evidence_text) # 设置 nonferrous_hits，保存后续处理需要使用的值。
    liquor_hits = sum(1 for token in LIQUOR_HARD_TOKENS if token.lower() in merged_evidence_text) # 设置 liquor_hits，保存后续处理需要使用的值。
    aerospace_hard_hits = sum(1 for token in PV_STORAGE_AEROSPACE_HARD_TOKENS if token.lower() in evidence_text) # 设置 aerospace_hard_hits，保存后续处理需要使用的值。
    ai_app_hits = sum(1 for token in AI_APPS_STRONG_TOKENS if token.lower() in merged_evidence_text) # 设置 ai_app_hits，保存后续处理需要使用的值。
    ai_content_hits = sum(1 for token in AI_APPS_CONTENT_TOKENS if token.lower() in merged_evidence_text) # 设置 ai_content_hits，保存后续处理需要使用的值。
    indirect_hits = sum(1 for token in INDIRECT_EVENT_TOKENS if token.lower() in merged_evidence_text) # 设置 indirect_hits，保存后续处理需要使用的值。
    consumer_support = "consumer_retail" in secondary_keys or "consumer_retail" in background_keys # 设置 consumer_support，保存后续处理需要使用的值。
    software_support = "software_services" in secondary_keys or "software_services" in background_keys # 设置 software_support，保存后续处理需要使用的值。
    ai_software_hits = sum( # 设置 ai_software_hits，保存后续处理需要使用的值。
        1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for token in (  # 遍历数据集合，逐项执行同一套处理逻辑。
            "人工智能基础软件开发", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "应用软件开发", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "ai基础软件开发", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "数字化平台", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "SaaS", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "saas", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        if token.lower() in merged_evidence_text  # 判断 token.lower() in merged_evidence_text，决定是否进入这个处理分支。
    )
    robotics_company_hits = sum( # 设置 robotics_company_hits，保存后续处理需要使用的值。
        1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for token in (  # 遍历数据集合，逐项执行同一套处理逻辑。
            "机器人", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "人形机器人", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "机器人零部件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "减速器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "灵巧手", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "具身智能", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        if token.lower() in company_evidence_text and "间接参股" not in company_evidence_text  # 判断 token.lower() in company_evidence_text and "间接参股" not in company_evidence_text，决定是否进入这个处理分支。
    )
    consumer_business_hits = sum( # 设置 consumer_business_hits，保存后续处理需要使用的值。
        1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for token in ("酿酒", "葡萄酒", "家居", "装修", "住宅装饰", "百货", "零售")  # 遍历数据集合，逐项执行同一套处理逻辑。
        if token.lower() in merged_evidence_text  # 判断 token.lower() in merged_evidence_text，决定是否进入这个处理分支。
    )

    if resolved_key in {"consumer_retail", "china_assets"}:  # 判断 resolved_key in {"consumer_retail", "china_assets"}，决定是否进入这个处理分支。
        if liquor_hits >= 1 and "白酒" in merged_evidence_text:  # 判断 liquor_hits >= 1 and "白酒" in merged_evidence_text，决定是否进入这个处理分支。
            return "liquor", "白酒", member_tier, True  # 返回当前函数的处理结果或页面要渲染的结构。
        if (  # 判断 (，决定是否进入这个处理分支。
            ai_app_hits >= 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            and ai_content_hits >= 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            and (software_support or ai_software_hits >= 1) # 执行当前语句，完成该位置对应的数据处理或流程控制。
            and "数据中心" not in merged_evidence_text # 执行当前语句，完成该位置对应的数据处理或流程控制。
            and "算力" not in merged_evidence_text # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            return "ai_apps", "AI应用", member_tier, True  # 返回当前函数的处理结果或页面要渲染的结构。

    if resolved_key == "robotics":  # 判断 resolved_key == "robotics"，决定是否进入这个处理分支。
        if consumer_support and indirect_hits >= 1 and robotics_company_hits == 0 and consumer_business_hits >= 1:  # 判断 consumer_support and indirect_hits >= 1 and robotics_company_hits == 0 and consumer_business_hits >= 1，决定是否进入这个处理分支。
            return "consumer_retail", "消费零售", member_tier, True  # 返回当前函数的处理结果或页面要渲染的结构。

    if resolved_key in {"gold_silver", "nonferrous_metals", "industrial_equipment"} or str(resolved_key or "").startswith("fallback:"):  # 判断 resolved_key in {"gold_silver", "nonferrous_metals", "industrial_equipment"} or str(resolved_key or "").startswith("fallback:")，决定是否进入这个处理分支。
        if aerospace_hard_hits >= 2 and gold_silver_hits <= 1 and nonferrous_hits == 0:  # 判断 aerospace_hard_hits >= 2 and gold_silver_hits <= 1 and nonferrous_hits == 0，决定是否进入这个处理分支。
            return "aerospace", "航天/低空", member_tier, True  # 返回当前函数的处理结果或页面要渲染的结构。

    if resolved_key == "china_assets" or str(resolved_key or "").startswith("fallback:"):  # 判断 resolved_key == "china_assets" or str(resolved_key or "").startswith("fallback:")，决定是否进入这个处理分支。
        if gold_silver_hits >= 2:  # 判断 gold_silver_hits >= 2，决定是否进入这个处理分支。
            return "gold_silver", "黄金白银", member_tier, True  # 返回当前函数的处理结果或页面要渲染的结构。
        if nonferrous_hits >= 2:  # 判断 nonferrous_hits >= 2，决定是否进入这个处理分支。
            return "nonferrous_metals", "有色金属", member_tier, True  # 返回当前函数的处理结果或页面要渲染的结构。

    if resolved_key == "optics_cpo":  # 判断 resolved_key == "optics_cpo"，决定是否进入这个处理分支。
        hard_hits = sum(1 for token in OPTICS_CPO_HARD_TOKENS if token.lower() in company_evidence_text) # 设置 hard_hits，保存后续处理需要使用的值。
        legacy_hits = sum(1 for token in OPTICS_CPO_LEGACY_TOKENS if token.lower() in company_evidence_text) # 设置 legacy_hits，保存后续处理需要使用的值。
        indirect_hits = sum(1 for token in OPTICS_CPO_INDIRECT_TOKENS if token.lower() in company_evidence_text) # 设置 indirect_hits，保存后续处理需要使用的值。
        power_hits = sum(1 for token in WEAK_OPTICS_POWER_HINT_TOKENS if token.lower() in evidence_text) # 设置 power_hits，保存后续处理需要使用的值。
        compute_hits = sum(1 for token in WEAK_OPTICS_COMPUTE_HINT_TOKENS if token.lower() in evidence_text) # 设置 compute_hits，保存后续处理需要使用的值。
        energy_support = "energy_resources" in secondary_keys or "energy_resources" in background_keys # 设置 energy_support，保存后续处理需要使用的值。
        if hard_hits == 0 and energy_support and power_hits >= 2 and (legacy_hits >= 1 or indirect_hits >= 1):  # 判断 hard_hits == 0 and energy_support and power_hits >= 2 and (legacy_hits >= 1 or indirect_hits >= 1)，决定是否进入这个处理分支。
            return "power_grid", "电力/算电协同", ("pure_mainline" if member_tier != "event" else member_tier), True  # 返回当前函数的处理结果或页面要渲染的结构。
        if hard_hits == 0 and compute_hits >= 1 and (legacy_hits >= 2 or indirect_hits >= 1):  # 判断 hard_hits == 0 and compute_hits >= 1 and (legacy_hits >= 2 or indirect_hits >= 1)，决定是否进入这个处理分支。
            return "compute_data_center", "算力/数据中心", member_tier, True  # 返回当前函数的处理结果或页面要渲染的结构。

    if resolved_key == "pv_storage":  # 判断 resolved_key == "pv_storage"，决定是否进入这个处理分支。
        tech_support = bool({"software_services", "semiconductor_hardware"} & (secondary_keys | background_keys)) # 设置 tech_support，保存后续处理需要使用的值。
        manufacturing_support = "advanced_manufacturing" in secondary_keys or "advanced_manufacturing" in background_keys # 设置 manufacturing_support，保存后续处理需要使用的值。
        compute_hits = sum(1 for token in WEAK_OPTICS_COMPUTE_HINT_TOKENS if token.lower() in company_evidence_text) # 设置 compute_hits，保存后续处理需要使用的值。
        compute_hard_hits = sum(1 for token in PV_STORAGE_COMPUTE_HARD_TOKENS if token.lower() in company_evidence_text) # 设置 compute_hard_hits，保存后续处理需要使用的值。
        power_hard_hits = sum(1 for token in PV_STORAGE_POWER_HARD_TOKENS if token.lower() in company_evidence_text) # 设置 power_hard_hits，保存后续处理需要使用的值。
        aerospace_hard_hits = sum(1 for token in PV_STORAGE_AEROSPACE_HARD_TOKENS if token.lower() in evidence_text) # 设置 aerospace_hard_hits，保存后续处理需要使用的值。
        power_concept_hits = sum(1 for token in PV_STORAGE_POWER_CONCEPT_TOKENS if token.lower() in concept_text) # 设置 power_concept_hits，保存后续处理需要使用的值。
        pv_concept_hits = sum(1 for token in PV_STORAGE_PV_CONCEPT_TOKENS if token.lower() in concept_text) # 设置 pv_concept_hits，保存后续处理需要使用的值。
        wind_hard_hits = sum(1 for token in WIND_POWER_HARD_TOKENS if token.lower() in evidence_text) # 设置 wind_hard_hits，保存后续处理需要使用的值。
        wind_concept_hits = sum(1 for token in WIND_POWER_CONCEPT_TOKENS if token.lower() in concept_text) # 设置 wind_concept_hits，保存后续处理需要使用的值。
        reason_segments = [segment.strip() for segment in str(payload.get("reason") or "").split("|") if segment.strip()] # 设置 reason_segments，保存后续处理需要使用的值。
        generic_storage_headline = len(reason_segments) <= 2 and "储能" in evidence_text # 设置 generic_storage_headline，保存后续处理需要使用的值。
        if aerospace_hard_hits >= 2 and pv_concept_hits == 0:  # 判断 aerospace_hard_hits >= 2 and pv_concept_hits == 0，决定是否进入这个处理分支。
            return "aerospace", "航天/低空", member_tier, True  # 返回当前函数的处理结果或页面要渲染的结构。
        if wind_hard_hits >= 1 and wind_hard_hits >= pv_concept_hits + 1:  # 判断 wind_hard_hits >= 1 and wind_hard_hits >= pv_concept_hits + 1，决定是否进入这个处理分支。
            return "wind_power", "风电", member_tier, True  # 返回当前函数的处理结果或页面要渲染的结构。
        if wind_concept_hits >= 1 and wind_hard_hits >= 1 and pv_concept_hits == 0:  # 判断 wind_concept_hits >= 1 and wind_hard_hits >= 1 and pv_concept_hits == 0，决定是否进入这个处理分支。
            return "wind_power", "风电", member_tier, True  # 返回当前函数的处理结果或页面要渲染的结构。
        if nonferrous_hits >= 2 and pv_concept_hits == 0:  # 判断 nonferrous_hits >= 2 and pv_concept_hits == 0，决定是否进入这个处理分支。
            return "nonferrous_metals", "有色金属", member_tier, True  # 返回当前函数的处理结果或页面要渲染的结构。
        if tech_support and compute_hits >= 2 and compute_hard_hits >= 1:  # 判断 tech_support and compute_hits >= 2 and compute_hard_hits >= 1，决定是否进入这个处理分支。
            return "compute_data_center", "算力/数据中心", member_tier, True  # 返回当前函数的处理结果或页面要渲染的结构。
        if (tech_support or manufacturing_support) and power_hard_hits >= 1 and (compute_hits >= 1 or "数据中心" in evidence_text):  # 判断 (tech_support or manufacturing_support) and power_hard_hits >= 1 and (compute_hits >= 1 or "数据中心" in evidence_text)，决定是否进入这个处理分支。
            return "power_grid", "电力/算电协同", member_tier, True  # 返回当前函数的处理结果或页面要渲染的结构。
        if generic_storage_headline and power_concept_hits >= 2 and power_concept_hits >= pv_concept_hits + 1:  # 判断 generic_storage_headline and power_concept_hits >= 2 and power_concept_hits >= pv_concept_hits + 1，决定是否进入这个处理分支。
            return "power_grid", "电力/算电协同", member_tier, True  # 返回当前函数的处理结果或页面要渲染的结构。

    if resolved_key == "lithium_battery":  # 判断 resolved_key == "lithium_battery"，决定是否进入这个处理分支。
        lithium_hard_hits = sum(1 for token in LITHIUM_BATTERY_HARD_TOKENS if token.lower() in evidence_text) # 设置 lithium_hard_hits，保存后续处理需要使用的值。
        pv_hard_hits = sum(1 for token in LITHIUM_TO_PV_HARD_TOKENS if token.lower() in evidence_text) # 设置 pv_hard_hits，保存后续处理需要使用的值。
        pv_concept_hits = sum(1 for token in PV_STORAGE_PV_CONCEPT_TOKENS if token.lower() in concept_text) # 设置 pv_concept_hits，保存后续处理需要使用的值。
        if pv_hard_hits >= 2 and pv_concept_hits >= 1 and lithium_hard_hits == 0:  # 判断 pv_hard_hits >= 2 and pv_concept_hits >= 1 and lithium_hard_hits == 0，决定是否进入这个处理分支。
            return "pv_storage", "光伏储能", member_tier, True  # 返回当前函数的处理结果或页面要渲染的结构。

    if resolved_key == "transport_logistics":  # 判断 resolved_key == "transport_logistics"，决定是否进入这个处理分支。
        aerospace_hits = sum(1 for token in AEROSPACE_EQUIPMENT_TOKENS if token.lower() in evidence_text) # 设置 aerospace_hits，保存后续处理需要使用的值。
        logistics_hits = sum(1 for token in LOGISTICS_SERVICE_TOKENS if token.lower() in evidence_text) # 设置 logistics_hits，保存后续处理需要使用的值。
        if aerospace_hits >= 1 and logistics_hits == 0:  # 判断 aerospace_hits >= 1 and logistics_hits == 0，决定是否进入这个处理分支。
            return "aerospace", "航天/低空", member_tier, True  # 返回当前函数的处理结果或页面要渲染的结构。

    if strong_match:  # 判断 strong_match，决定是否进入这个处理分支。
        return matched_key, matched_label, member_tier, True  # 返回当前函数的处理结果或页面要渲染的结构。

    cards = list(payload.get("driver_evidence_cards") or [])[:3] # 设置 cards，保存后续处理需要使用的值。
    eventish_count = sum(1 for card in cards if str(card.get("source_type") or "") in EVENTISH_SOURCE_TYPES) # 设置 eventish_count，保存后续处理需要使用的值。
    if cards and eventish_count >= max(2, len(cards)):  # 判断 cards and eventish_count >= max(2, len(cards))，决定是否进入这个处理分支。
        return "announcement", "公告驱动", "event", False  # 返回当前函数的处理结果或页面要渲染的结构。

    cleaned_label = str(display_label or "").strip() # 设置 cleaned_label，保存后续处理需要使用的值。
    if any(fragment in cleaned_label for fragment in BACKGROUND_TAG_FRAGMENTS):  # 判断 any(fragment in cleaned_label for fragment in BACKGROUND_TAG_FRAGMENTS)，决定是否进入这个处理分支。
        fallback_label = str(payload.get("parent_theme_label") or payload.get("primary_theme_label") or "").strip() # 设置 fallback_label，保存后续处理需要使用的值。
        if fallback_label and not any(fragment in fallback_label for fragment in BACKGROUND_TAG_FRAGMENTS):  # 判断 fallback_label and not any(fragment in fallback_label for fragment in BACKGROUND_TAG_FRAGMENTS)，决定是否进入这个处理分支。
            return f"fallback:{fallback_label}", fallback_label, "linked", False  # 返回当前函数的处理结果或页面要渲染的结构。
        return "fallback:其他概念", "其他概念", "linked", False  # 返回当前函数的处理结果或页面要渲染的结构。
    if cleaned_label in {"AI算力", "算力", "数据中心", "软件与算力服务链", "云计算"}:  # 判断 cleaned_label in {"AI算力", "算力", "数据中心", "软件与算力服务链", "云计算"}，决定是否进入这个处理分支。
        return "compute_data_center", "算力/数据中心", member_tier, True  # 返回当前函数的处理结果或页面要渲染的结构。
    if cleaned_label == "公告":  # 判断 cleaned_label == "公告"，决定是否进入这个处理分支。
        return "announcement", "公告驱动", "event", False  # 返回当前函数的处理结果或页面要渲染的结构。

    return display_key, display_label, member_tier, False  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_power_carrier_display_candidate(  # 定义 _is_power_carrier_display_candidate 函数，把这段可复用处理逻辑集中封装。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    display_key: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    cluster_scores: dict[str, float], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    top_score: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> bool: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if display_key != "compute_data_center":  # 判断 display_key != "compute_data_center"，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    text_parts = [ # 设置 text_parts，保存后续处理需要使用的值。
        str(payload.get("reason") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        str(payload.get("primary_theme_label") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        str(payload.get("parent_theme_label") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
    ]
    text_parts.extend(str(card.get("raw_text") or "") for card in list(payload.get("driver_evidence_cards") or [])[:3]) # 调用这行代码对应的处理能力，推进当前业务流程。
    combined_text = " ".join(part for part in text_parts if part) # 设置 combined_text，保存后续处理需要使用的值。

    strong_hits = sum(1 for token in POWER_CARRIER_STRONG_TOKENS if token in combined_text) # 设置 strong_hits，保存后续处理需要使用的值。
    hard_hits = sum(1 for token in POWER_CARRIER_HARD_TOKENS if token in combined_text) # 设置 hard_hits，保存后续处理需要使用的值。
    medium_hits = sum(1 for token in POWER_CARRIER_MEDIUM_TOKENS if token in combined_text) # 设置 medium_hits，保存后续处理需要使用的值。
    software_hits = sum(1 for token in COMPUTE_PURE_SOFTWARE_TOKENS if token in combined_text) # 设置 software_hits，保存后续处理需要使用的值。

    secondary_keys = {str(item.get("key") or "") for item in list(payload.get("secondary_themes") or [])} # 设置 secondary_keys，保存后续处理需要使用的值。
    background_keys = {str(item.get("key") or "") for item in list(payload.get("background_themes") or [])} # 设置 background_keys，保存后续处理需要使用的值。
    family_support = bool({"energy_resources", "advanced_manufacturing"} & (secondary_keys | background_keys)) # 设置 family_support，保存后续处理需要使用的值。
    power_score = float(cluster_scores.get("power_grid", 0.0)) # 设置 power_score，保存后续处理需要使用的值。

    if hard_hits >= 2 and family_support and software_hits <= strong_hits + 1:  # 判断 hard_hits >= 2 and family_support and software_hits <= strong_hits + 1，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    if hard_hits >= 1 and strong_hits >= 2 and family_support and power_score >= max(8.0, top_score * 0.35):  # 判断 hard_hits >= 1 and strong_hits >= 2 and family_support and power_score >= max(8.0, top_score * 0.35)，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    if hard_hits >= 1 and medium_hits >= 3 and family_support and power_score >= max(10.0, top_score * 0.5) and software_hits == 0:  # 判断 hard_hits >= 1 and medium_hits >= 3 and family_support and power_score >= max(10.0, top_score * 0.5) and software_hits == 0，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    return False  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_ai_apps_display_candidate(  # 定义 _is_ai_apps_display_candidate 函数，把这段可复用处理逻辑集中封装。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    display_key: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    cluster_scores: dict[str, float], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    top_score: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> bool: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if display_key != "compute_data_center":  # 判断 display_key != "compute_data_center"，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    text_parts = [ # 设置 text_parts，保存后续处理需要使用的值。
        str(payload.get("reason") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        str(payload.get("primary_theme_label") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        str(payload.get("parent_theme_label") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        str(payload.get("theme_note") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
    ]
    cards = list(payload.get("driver_evidence_cards") or [])[:3] # 设置 cards，保存后续处理需要使用的值。
    text_parts.extend(str(card.get("raw_text") or "") for card in cards) # 调用这行代码对应的处理能力，推进当前业务流程。
    combined_text = " ".join(part for part in text_parts if part) # 设置 combined_text，保存后续处理需要使用的值。
    lowered = combined_text.lower() # 设置 lowered，保存后续处理需要使用的值。

    app_hits = sum(1 for token in AI_APPS_STRONG_TOKENS if token.lower() in lowered) # 设置 app_hits，保存后续处理需要使用的值。
    content_hits = sum(1 for token in AI_APPS_CONTENT_TOKENS if token.lower() in lowered) # 设置 content_hits，保存后续处理需要使用的值。
    infra_hits = sum(1 for token in COMPUTE_INFRA_HARD_TOKENS if token.lower() in lowered) # 设置 infra_hits，保存后续处理需要使用的值。
    software_hits = sum(1 for token in COMPUTE_PURE_SOFTWARE_TOKENS if token.lower() in lowered) # 设置 software_hits，保存后续处理需要使用的值。
    app_score = float(cluster_scores.get("ai_apps", 0.0)) # 设置 app_score，保存后续处理需要使用的值。
    compute_score = float(cluster_scores.get("compute_data_center", 0.0)) # 设置 compute_score，保存后续处理需要使用的值。

    secondary_keys = {str(item.get("key") or "") for item in list(payload.get("secondary_themes") or [])} # 设置 secondary_keys，保存后续处理需要使用的值。
    background_keys = {str(item.get("key") or "") for item in list(payload.get("background_themes") or [])} # 设置 background_keys，保存后续处理需要使用的值。
    consumer_support = "consumer_retail" in secondary_keys or "consumer_retail" in background_keys # 设置 consumer_support，保存后续处理需要使用的值。
    headline_hits = sum( # 设置 headline_hits，保存后续处理需要使用的值。
        1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for card in cards  # 遍历数据集合，逐项执行同一套处理逻辑。
        if str(card.get("source_type") or "") == "headline_tag"  # 判断 str(card.get("source_type") or "") == "headline_tag"，决定是否进入这个处理分支。
        and any(token.lower() in str(card.get("raw_text") or "").lower() for token in AI_APPS_STRONG_TOKENS) # 调用这行代码对应的处理能力，推进当前业务流程。
    )

    if infra_hits >= 2 and app_hits == 0 and content_hits <= 1:  # 判断 infra_hits >= 2 and app_hits == 0 and content_hits <= 1，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if app_hits >= 2 and infra_hits == 0:  # 判断 app_hits >= 2 and infra_hits == 0，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    if app_hits >= 1 and content_hits >= 2 and infra_hits <= 1:  # 判断 app_hits >= 1 and content_hits >= 2 and infra_hits <= 1，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    if software_hits >= 2 and content_hits >= 2 and infra_hits == 0:  # 判断 software_hits >= 2 and content_hits >= 2 and infra_hits == 0，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    if headline_hits >= 1 and app_score >= max(10.0, compute_score * 0.34) and infra_hits == 0:  # 判断 headline_hits >= 1 and app_score >= max(10.0, compute_score * 0.34) and infra_hits == 0，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    if consumer_support and app_hits >= 1 and infra_hits <= 1 and app_score >= max(8.0, top_score * 0.28):  # 判断 consumer_support and app_hits >= 1 and infra_hits <= 1 and app_score >= max(8.0, top_score * 0.28)，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    return False  # 返回当前函数的处理结果或页面要渲染的结构。


def _display_theme_for_analysis(payload: dict[str, Any]) -> dict[str, Any]:  # 定义 _display_theme_for_analysis 函数，把这段可复用处理逻辑集中封装。
    theme_keys = _analysis_theme_keys(payload) # 设置 theme_keys，保存后续处理需要使用的值。
    cluster_scores: dict[str, float] = defaultdict(float) # 调用这行代码对应的处理能力，推进当前业务流程。
    header_cluster_scores: dict[str, float] = defaultdict(float) # 调用这行代码对应的处理能力，推进当前业务流程。
    event_signal = 0.0 # 设置 event_signal，保存后续处理需要使用的值。
    primary_key = str(payload.get("primary_theme_key") or "").strip() # 设置 primary_key，保存后续处理需要使用的值。
    parent_key = str(payload.get("parent_theme_key") or "").strip() # 设置 parent_key，保存后续处理需要使用的值。
    primary_label = str(payload.get("primary_theme_label") or "").strip() # 设置 primary_label，保存后续处理需要使用的值。
    parent_label = str(payload.get("parent_theme_label") or "").strip() # 设置 parent_label，保存后续处理需要使用的值。

    for theme_key, base_weight in DISPLAY_PRIMARY_PRIORS.get(parent_key, {}).items():  # 遍历数据集合，逐项执行同一套处理逻辑。
        cluster_scores[theme_key] += base_weight * 0.7 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for theme_key, base_weight in DISPLAY_PRIMARY_PRIORS.get(primary_key, {}).items():  # 遍历数据集合，逐项执行同一套处理逻辑。
        cluster_scores[theme_key] += base_weight # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for key, score in _display_rule_scores(primary_label, theme_keys=theme_keys).items():  # 遍历数据集合，逐项执行同一套处理逻辑。
        cluster_scores[key] += score * 1.15 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for key, score in _display_rule_scores(parent_label, theme_keys=theme_keys).items():  # 遍历数据集合，逐项执行同一套处理逻辑。
        cluster_scores[key] += score * 0.45 # 执行当前语句，完成该位置对应的数据处理或流程控制。

    cards = list(payload.get("driver_evidence_cards") or [])[:3] # 设置 cards，保存后续处理需要使用的值。
    for index, card in enumerate(cards):  # 遍历数据集合，逐项执行同一套处理逻辑。
        raw_text = str(card.get("raw_text") or "") # 设置 raw_text，保存后续处理需要使用的值。
        evidence_score = _safe_float(card.get("evidence_score"), 0.0) # 设置 evidence_score，保存后续处理需要使用的值。
        weight = max(evidence_score / 16.0, 1.0) * (1.0 - index * 0.1) # 设置 weight，保存后续处理需要使用的值。
        weight *= _display_freshness_weight( # 调用这行代码对应的处理能力，推进当前业务流程。
            str(card.get("freshness_bucket") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            source_type=str(card.get("source_type") or ""), # 设置 source_type，保存后续处理需要使用的值。
        )
        for key, score in _display_rule_scores(raw_text, theme_keys=theme_keys).items():  # 遍历数据集合，逐项执行同一套处理逻辑。
            cluster_scores[key] += score * weight # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if str(card.get("source_type") or "") == "headline_tag":  # 判断 str(card.get("source_type") or "") == "headline_tag"，决定是否进入这个处理分支。
            for part in HEADER_SPLIT_PATTERN.split(raw_text):  # 遍历数据集合，逐项执行同一套处理逻辑。
                for key, score in _display_rule_scores(part, theme_keys=theme_keys).items():  # 遍历数据集合，逐项执行同一套处理逻辑。
                    cluster_scores[key] += score * weight * 1.15 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if any(token in raw_text for token in ("\u62df\u6536\u8d2d", "\u91cd\u7ec4", "\u63a7\u5236\u6743", "\u8d44\u4ea7\u6ce8\u5165", "\u516c\u544a", "\u4e1a\u7ee9\u9884\u589e", "\u4e92\u52a8\u6613")):  # 判断 any(token in raw_text for token in ("\u62df\u6536\u8d2d", "\u91cd\u7ec4", "\u63a7\u5236\u6743", "\u8d44\u4ea7\u6ce8\u5165", "\u516c\u544a", "\u4e1a\u7ee9\u9884\u589e", "\u4e92\u52a8\u6613"))，决定是否进入这个处理分支。
            event_signal += 12 * weight # 执行当前语句，完成该位置对应的数据处理或流程控制。
        elif any(token in raw_text for token in ("\u5408\u4f5c", "\u8ba2\u5355", "\u7b7e\u7ea6", "\u534e\u4e3a", "\u817e\u8baf")):  # 判断 any(token in raw_text for token in ("\u5408\u4f5c", "\u8ba2\u5355", "\u7b7e\u7ea6", "\u534e\u4e3a", "\u817e\u8baf"))，决定是否进入这个处理分支。
            event_signal += 4 * weight # 执行当前语句，完成该位置对应的数据处理或流程控制。

    reason_text = str(payload.get("reason") or "") # 设置 reason_text，保存后续处理需要使用的值。
    if reason_text:  # 判断 reason_text，决定是否进入这个处理分支。
        for label in _header_labels(reason_text):  # 遍历数据集合，逐项执行同一套处理逻辑。
            for key, score in _display_rule_scores(label, theme_keys=theme_keys).items():  # 遍历数据集合，逐项执行同一套处理逻辑。
                header_cluster_scores[key] += score # 执行当前语句，完成该位置对应的数据处理或流程控制。
                cluster_scores[key] += score * 1.75 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        reason_factor = 0.08 if cards else 0.22 # 设置 reason_factor，保存后续处理需要使用的值。
        for key, score in _display_rule_scores(reason_text, theme_keys=theme_keys).items():  # 遍历数据集合，逐项执行同一套处理逻辑。
            cluster_scores[key] += score * reason_factor # 执行当前语句，完成该位置对应的数据处理或流程控制。

    ranked = sorted(cluster_scores.items(), key=lambda item: item[1], reverse=True) # 设置 ranked，保存后续处理需要使用的值。
    top_key = ranked[0][0] if ranked else "" # 设置 top_key，保存后续处理需要使用的值。
    top_score = ranked[0][1] if ranked else 0.0 # 设置 top_score，保存后续处理需要使用的值。
    second_score = ranked[1][1] if len(ranked) > 1 else 0.0 # 设置 second_score，保存后续处理需要使用的值。
    header_ranked = sorted(header_cluster_scores.items(), key=lambda item: item[1], reverse=True) # 设置 header_ranked，保存后续处理需要使用的值。
    header_top_key = header_ranked[0][0] if header_ranked else "" # 设置 header_top_key，保存后续处理需要使用的值。
    header_top_score = header_ranked[0][1] if header_ranked else 0.0 # 设置 header_top_score，保存后续处理需要使用的值。
    family_display_keys = set(DISPLAY_PRIMARY_PRIORS.get(primary_key, {})) or set(DISPLAY_PRIMARY_PRIORS.get(parent_key, {})) # 设置 family_display_keys，保存后续处理需要使用的值。
    family_header_ranked = [item for item in header_ranked if item[0] in family_display_keys] # 设置 family_header_ranked，保存后续处理需要使用的值。
    if family_header_ranked:  # 判断 family_header_ranked，决定是否进入这个处理分支。
        header_top_key, header_top_score = family_header_ranked[0] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if (  # 判断 (，决定是否进入这个处理分支。
        family_display_keys # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and header_top_key in family_display_keys # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and top_key in family_display_keys # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and header_top_key != top_key # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and header_top_score >= 10 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        top_key = header_top_key # 设置 top_key，保存后续处理需要使用的值。
        top_score = max(top_score, header_top_score * 1.8) # 设置 top_score，保存后续处理需要使用的值。

    if top_key and (top_score >= 16 or top_score >= second_score + 5):  # 判断 top_key and (top_score >= 16 or top_score >= second_score + 5)，决定是否进入这个处理分支。
        display_key = top_key # 设置 display_key，保存后续处理需要使用的值。
        display_label = str(DISPLAY_CLUSTER_BY_KEY[top_key]["label"]) # 设置 display_label，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        display_key, display_label = _fallback_display_label(payload) # 调用这行代码对应的处理能力，推进当前业务流程。

    if top_key in DISPLAY_EVENT_KEYS or (event_signal >= 16 and (not top_key or top_score < 18)):  # 判断 top_key in DISPLAY_EVENT_KEYS or (event_signal >= 16 and (not top_key or top_score < 18))，决定是否进入这个处理分支。
        member_tier = "event" # 设置 member_tier，保存后续处理需要使用的值。
    elif second_score > 0 and second_score >= max(8.0, top_score * 0.72):  # 判断 second_score > 0 and second_score >= max(8.0, top_score * 0.72)，决定是否进入这个处理分支。
        member_tier = "linked" # 设置 member_tier，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        member_tier = "pure_mainline" # 设置 member_tier，保存后续处理需要使用的值。

    display_key, display_label, member_tier, strong_match = _canonical_display_theme( # 调用这行代码对应的处理能力，推进当前业务流程。
        payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        display_key=display_key, # 设置 display_key，保存后续处理需要使用的值。
        display_label=display_label, # 设置 display_label，保存后续处理需要使用的值。
        member_tier=member_tier, # 设置 member_tier，保存后续处理需要使用的值。
    )

    if _is_power_carrier_display_candidate(  # 判断 _is_power_carrier_display_candidate(，决定是否进入这个处理分支。
        payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        display_key=display_key, # 设置 display_key，保存后续处理需要使用的值。
        cluster_scores=cluster_scores, # 设置 cluster_scores，保存后续处理需要使用的值。
        top_score=top_score, # 设置 top_score，保存后续处理需要使用的值。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        display_key = "power_grid" # 设置 display_key，保存后续处理需要使用的值。
        display_label = str(DISPLAY_CLUSTER_BY_KEY["power_grid"]["label"]) # 设置 display_label，保存后续处理需要使用的值。
        if member_tier != "event":  # 判断 member_tier != "event"，决定是否进入这个处理分支。
            member_tier = "pure_mainline" # 设置 member_tier，保存后续处理需要使用的值。
        strong_match = True # 设置 strong_match，保存后续处理需要使用的值。

    if _is_ai_apps_display_candidate(  # 判断 _is_ai_apps_display_candidate(，决定是否进入这个处理分支。
        payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        display_key=display_key, # 设置 display_key，保存后续处理需要使用的值。
        cluster_scores=cluster_scores, # 设置 cluster_scores，保存后续处理需要使用的值。
        top_score=top_score, # 设置 top_score，保存后续处理需要使用的值。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        display_key = "ai_apps" # 设置 display_key，保存后续处理需要使用的值。
        display_label = str(DISPLAY_CLUSTER_BY_KEY["ai_apps"]["label"]) # 设置 display_label，保存后续处理需要使用的值。
        if member_tier != "event":  # 判断 member_tier != "event"，决定是否进入这个处理分支。
            member_tier = "pure_mainline" # 设置 member_tier，保存后续处理需要使用的值。
        strong_match = True # 设置 strong_match，保存后续处理需要使用的值。

    if member_tier != "event":  # 判断 member_tier != "event"，决定是否进入这个处理分支。
        eventish_count = sum(1 for card in cards if str(card.get("source_type") or "") in EVENTISH_SOURCE_TYPES) # 设置 eventish_count，保存后续处理需要使用的值。
        if strong_match and (top_score >= 12 or str(payload.get("theme_status") or "") == "emerging"):  # 判断 strong_match and (top_score >= 12 or str(payload.get("theme_status") or "") == "emerging")，决定是否进入这个处理分支。
            member_tier = "pure_mainline" # 设置 member_tier，保存后续处理需要使用的值。
        elif not strong_match and top_score < 10 and eventish_count >= max(2, len(cards)):  # 判断 not strong_match and top_score < 10 and eventish_count >= max(2, len(cards))，决定是否进入这个处理分支。
            display_key = "announcement" # 设置 display_key，保存后续处理需要使用的值。
            display_label = "\u516c\u544a\u9a71\u52a8" # 设置 display_label，保存后续处理需要使用的值。
            member_tier = "event" # 设置 member_tier，保存后续处理需要使用的值。
        elif str(payload.get("theme_status") or "") == "emerging":  # 判断 str(payload.get("theme_status") or "") == "emerging"，决定是否进入这个处理分支。
            member_tier = "linked" # 设置 member_tier，保存后续处理需要使用的值。

    event_override = _event_override_for_display( # 设置 event_override，保存后续处理需要使用的值。
        payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        display_key=display_key, # 设置 display_key，保存后续处理需要使用的值。
        display_label=display_label, # 设置 display_label，保存后续处理需要使用的值。
    )
    if event_override is not None:  # 判断 event_override is not None，决定是否进入这个处理分支。
        display_key, display_label, member_tier = event_override # 执行当前语句，完成该位置对应的数据处理或流程控制。

    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "display_theme_key": display_key, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "display_theme_label": display_label, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "member_tier": member_tier, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "display_cluster_score": _clamp_score(top_score), # 调用这行代码对应的处理能力，推进当前业务流程。
    }

def _sort_board_stocks(payload: dict[str, Any]) -> tuple[int, int, int, int, int, float]:  # 定义 _sort_board_stocks 函数，把这段可复用处理逻辑集中封装。
    first_time = _parse_clock_minutes(str(payload.get("first_time") or "")) # 设置 first_time，保存后续处理需要使用的值。
    return (  # 返回当前函数的处理结果或页面要渲染的结构。
        MEMBER_TIER_ORDER.get(str(payload.get("member_tier") or ""), 99), # 调用这行代码对应的处理能力，推进当前业务流程。
        ROLE_ORDER.get(str(payload.get("timing_role") or ""), 99), # 调用这行代码对应的处理能力，推进当前业务流程。
        -int(payload.get("board") or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
        first_time if first_time is not None else 9999, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        -int(payload.get("theme_alignment_score") or 0), # 调用这行代码对应的处理能力，推进当前业务流程。
        -_safe_float(payload.get("amount"), 0.0), # 调用这行代码对应的处理能力，推进当前业务流程。
    )


def _assign_display_group_roles(rows: list[dict[str, Any]]) -> None:  # 定义 _assign_display_group_roles 函数，把这段可复用处理逻辑集中封装。
    if not rows:  # 判断 not rows，决定是否进入这个处理分支。
        return # 返回计算或组装后的结果，交给调用方继续使用。

    amount_values = [_safe_float(item.get("amount"), 0.0) for item in rows] # 设置 amount_values，保存后续处理需要使用的值。
    seal_values = [_safe_float(item.get("seal_money"), 0.0) for item in rows] # 设置 seal_values，保存后续处理需要使用的值。
    first_minutes = [ # 设置 first_minutes，保存后续处理需要使用的值。
        value # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for value in (_parse_clock_minutes(str(item.get("first_time") or "")) for item in rows)  # 遍历数据集合，逐项执行同一套处理逻辑。
        if value is not None  # 判断 value is not None，决定是否进入这个处理分支。
    ]
    pure_rows = [item for item in rows if str(item.get("member_tier") or "") == "pure_mainline"] # 调用这行代码对应的处理能力，推进当前业务流程。
    leader_pool = pure_rows or [item for item in rows if str(item.get("member_tier") or "") != "event"] or rows # 设置 leader_pool，保存后续处理需要使用的值。

    def leader_score(item: dict[str, Any]) -> float:  # 定义 leader_score 函数，把这段可复用处理逻辑集中封装。
        board = int(item.get("board") or 0) # 设置 board，保存后续处理需要使用的值。
        amount_score = _percentile_score(_safe_float(item.get("amount"), 0.0), amount_values) # 设置 amount_score，保存后续处理需要使用的值。
        seal_score = _percentile_score(_safe_float(item.get("seal_money"), 0.0), seal_values) # 设置 seal_score，保存后续处理需要使用的值。
        first_min = _parse_clock_minutes(str(item.get("first_time") or "")) # 设置 first_min，保存后续处理需要使用的值。
        early_bonus = 24 if first_min is not None and first_minutes and first_min <= min(first_minutes) + 10 else 0 # 设置 early_bonus，保存后续处理需要使用的值。
        company_score = int(item.get("company_evidence_score") or 0) # 设置 company_score，保存后续处理需要使用的值。
        mainline_bonus = {"pure_mainline": 18, "linked": 4, "event": -16}.get(str(item.get("member_tier") or ""), 0) # 设置 mainline_bonus，保存后续处理需要使用的值。
        return board * 22 + amount_score * 0.22 + seal_score * 0.18 + company_score * 0.35 + early_bonus + mainline_bonus  # 返回当前函数的处理结果或页面要渲染的结构。

    ranked = sorted(leader_pool, key=leader_score, reverse=True) # 设置 ranked，保存后续处理需要使用的值。
    leader = ranked[0] # 设置 leader，保存后续处理需要使用的值。
    second_score = leader_score(ranked[1]) if len(ranked) > 1 else 0.0 # 设置 second_score，保存后续处理需要使用的值。
    leader_status = "first_mover_only" if len(ranked) == 1 else ( # 调用这行代码对应的处理能力，推进当前业务流程。
        "clear_leader" if leader_score(leader) >= second_score + 14 else "contested_leader" # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    leader_code = str(leader.get("code") or "") # 设置 leader_code，保存后续处理需要使用的值。
    leader_name = str(leader.get("name") or "") # 设置 leader_name，保存后续处理需要使用的值。
    leader_first_time = str(leader.get("first_time") or "") # 设置 leader_first_time，保存后续处理需要使用的值。
    earliest_first = min(first_minutes) if first_minutes else None # 设置 earliest_first，保存后续处理需要使用的值。
    weighted_group_size = ( # 设置 weighted_group_size，保存后续处理需要使用的值。
        sum(1 for row in rows if str(row.get("member_tier") or "") == "pure_mainline") # 调用这行代码对应的处理能力，推进当前业务流程。
        + sum(0.45 for row in rows if str(row.get("member_tier") or "") == "linked") # 调用这行代码对应的处理能力，推进当前业务流程。
        + sum(0.15 for row in rows if str(row.get("member_tier") or "") == "event") # 调用这行代码对应的处理能力，推进当前业务流程。
    )

    for item in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        board = int(item.get("board") or 0) # 设置 board，保存后续处理需要使用的值。
        amount_score = _percentile_score(_safe_float(item.get("amount"), 0.0), amount_values) # 设置 amount_score，保存后续处理需要使用的值。
        first_min = _parse_clock_minutes(str(item.get("first_time") or "")) # 设置 first_min，保存后续处理需要使用的值。
        early = 0 # 设置 early，保存后续处理需要使用的值。
        if first_min is not None and earliest_first is not None:  # 判断 first_min is not None and earliest_first is not None，决定是否进入这个处理分支。
            if first_min <= earliest_first + 5:  # 判断 first_min <= earliest_first + 5，决定是否进入这个处理分支。
                early = 22 # 设置 early，保存后续处理需要使用的值。
            elif first_min <= earliest_first + 30:  # 判断 first_min <= earliest_first + 30，决定是否进入这个处理分支。
                early = 14 # 设置 early，保存后续处理需要使用的值。
            elif first_min <= earliest_first + 90:  # 判断 first_min <= earliest_first + 90，决定是否进入这个处理分支。
                early = 7 # 设置 early，保存后续处理需要使用的值。
        member_bonus = {"pure_mainline": 12, "linked": 3, "event": -10}.get(str(item.get("member_tier") or ""), 0) # 设置 member_bonus，保存后续处理需要使用的值。
        confirmation = _clamp_score(22 + weighted_group_size * 10 + board * 10 + amount_score * 0.18 + early + member_bonus) # 设置 confirmation，保存后续处理需要使用的值。
        timing_role = "isolated" # 设置 timing_role，保存后续处理需要使用的值。
        if str(item.get("code") or "") == leader_code:  # 判断 str(item.get("code") or "") == leader_code，决定是否进入这个处理分支。
            timing_role = "leader" # 设置 timing_role，保存后续处理需要使用的值。
        elif str(item.get("member_tier") or "") == "event":  # 判断 str(item.get("member_tier") or "") == "event"，决定是否进入这个处理分支。
            timing_role = "late_follower" # 设置 timing_role，保存后续处理需要使用的值。
        elif weighted_group_size >= 3 and amount_score >= 70:  # 判断 weighted_group_size >= 3 and amount_score >= 70，决定是否进入这个处理分支。
            timing_role = "core" # 设置 timing_role，保存后续处理需要使用的值。
        elif weighted_group_size >= 3 and board <= 2 and _safe_float(item.get("float_val"), 0.0) <= 8_000_000_000:  # 判断 weighted_group_size >= 3 and board <= 2 and _safe_float(item.get("float_val"), 0.0) <= 8_000_000_000，决定是否进入这个处理分支。
            timing_role = "elastic" # 设置 timing_role，保存后续处理需要使用的值。
        elif weighted_group_size >= 2:  # 判断 weighted_group_size >= 2，决定是否进入这个处理分支。
            timing_role = "late_follower" # 设置 timing_role，保存后续处理需要使用的值。

        item["market_confirmation_score"] = confirmation # 执行当前语句，完成该位置对应的数据处理或流程控制。
        item["timing_role"] = timing_role # 执行当前语句，完成该位置对应的数据处理或流程控制。
        item["leader_status"] = leader_status # 执行当前语句，完成该位置对应的数据处理或流程控制。
        item["leader_code"] = leader_code # 执行当前语句，完成该位置对应的数据处理或流程控制。
        item["leader_name"] = leader_name # 执行当前语句，完成该位置对应的数据处理或流程控制。
        item["leader_first_time"] = leader_first_time # 执行当前语句，完成该位置对应的数据处理或流程控制。
        item["core_eligible"] = bool( # 调用这行代码对应的处理能力，推进当前业务流程。
            str(item.get("member_tier") or "") == "pure_mainline" # 调用这行代码对应的处理能力，推进当前业务流程。
            and timing_role in {"leader", "core", "elastic"} # 执行当前语句，完成该位置对应的数据处理或流程控制。
            and int(item.get("theme_alignment_score") or 0) >= 55 # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        item["peer_context"] = _build_peer_context( # 调用这行代码对应的处理能力，推进当前业务流程。
            group_size=int(round(weighted_group_size)) or 1, # 设置 group_size，保存后续处理需要使用的值。
            leader_name=leader_name, # 设置 leader_name，保存后续处理需要使用的值。
            leader_first_time=leader_first_time, # 设置 leader_first_time，保存后续处理需要使用的值。
            current_first_time=str(item.get("first_time") or ""), # 设置 current_first_time，保存后续处理需要使用的值。
            timing_role=timing_role, # 设置 timing_role，保存后续处理需要使用的值。
        )

def _theme_heat_score(rows: list[dict[str, Any]]) -> int:  # 定义 _theme_heat_score 函数，把这段可复用处理逻辑集中封装。
    max_board = max((int(row.get("board") or 0) for row in rows), default=0) # 设置 max_board，保存后续处理需要使用的值。
    pure_count = sum(1 for row in rows if str(row.get("member_tier") or "") == "pure_mainline") # 调用这行代码对应的处理能力，推进当前业务流程。
    linked_count = sum(1 for row in rows if str(row.get("member_tier") or "") == "linked") # 调用这行代码对应的处理能力，推进当前业务流程。
    event_count = sum(1 for row in rows if str(row.get("member_tier") or "") == "event") # 调用这行代码对应的处理能力，推进当前业务流程。
    weighted_count = pure_count + linked_count * 0.45 + event_count * 0.15 # 设置 weighted_count，保存后续处理需要使用的值。
    core_count = sum(1 for row in rows if row.get("core_eligible")) # 设置 core_count，保存后续处理需要使用的值。
    avg_alignment = sum(int(row.get("theme_alignment_score") or 0) for row in rows) / max(1, len(rows)) # 设置 avg_alignment，保存后续处理需要使用的值。
    leader_status = str(rows[0].get("leader_status") or "") # 设置 leader_status，保存后续处理需要使用的值。
    leader_bonus = { # 设置 leader_bonus，保存后续处理需要使用的值。
        "clear_leader": 16, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "contested_leader": 10, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "first_mover_only": 6, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }.get(leader_status, 0) # 调用这行代码对应的处理能力，推进当前业务流程。
    purity_bonus = pure_count * 7 + linked_count * 2 # 设置 purity_bonus，保存后续处理需要使用的值。
    event_penalty = event_count * 2.5 # 设置 event_penalty，保存后续处理需要使用的值。
    return int(round(max_board * 18 + core_count * 10 + weighted_count * 7 + avg_alignment * 0.42 + leader_bonus + purity_bonus - event_penalty))  # 返回当前函数的处理结果或页面要渲染的结构。

def _normalize_catalyst_tag(value: str) -> str:  # 定义 _normalize_catalyst_tag 函数，把这段可复用处理逻辑集中封装。
    text = _clean_text(value).strip("，。；;：:+/|（）()[]【】 ") # 设置 text，保存后续处理需要使用的值。
    if not text:  # 判断 not text，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    for fragment in BACKGROUND_TAG_FRAGMENTS:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if text.startswith(fragment):  # 判断 text.startswith(fragment)，决定是否进入这个处理分支。
            return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    lowered = text.lower() # 设置 lowered，保存后续处理需要使用的值。
    if lowered in ENGLISH_TAG_MAP:  # 判断 lowered in ENGLISH_TAG_MAP，决定是否进入这个处理分支。
        return ENGLISH_TAG_MAP[lowered]  # 返回当前函数的处理结果或页面要渲染的结构。
    return text  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_generic_catalyst_tag(tag: str, *, theme_label_text: str = "") -> bool:  # 定义 _is_generic_catalyst_tag 函数，把这段可复用处理逻辑集中封装。
    text = _normalize_catalyst_tag(tag) # 设置 text，保存后续处理需要使用的值。
    if not text:  # 判断 not text，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    lowered = text.lower() # 设置 lowered，保存后续处理需要使用的值。
    if theme_label_text and text == theme_label_text:  # 判断 theme_label_text and text == theme_label_text，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    if len(text) <= 1:  # 判断 len(text) <= 1，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(fragment in text for fragment in BACKGROUND_TAG_FRAGMENTS):  # 判断 any(fragment in text for fragment in BACKGROUND_TAG_FRAGMENTS)，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    if text in GENERIC_LABELS or text in GENERIC_CATALYST_TAGS:  # 判断 text in GENERIC_LABELS or text in GENERIC_CATALYST_TAGS，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    if lowered in {item.lower() for item in GENERIC_LABELS | GENERIC_CATALYST_TAGS}:  # 判断 lowered in {item.lower() for item in GENERIC_LABELS | GENERIC_CATALYST_TAGS}，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    if re.fullmatch(r"20\d{2}.*", text):  # 判断 re.fullmatch(r"20\d{2}.*", text)，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    return False  # 返回当前函数的处理结果或页面要渲染的结构。


def _theme_alias_hits(text: str, *, theme_key: str, parent_theme_key: str, theme_label_text: str) -> list[str]:  # 定义 _theme_alias_hits 函数，把这段可复用处理逻辑集中封装。
    content = str(text or "") # 设置 content，保存后续处理需要使用的值。
    lowered = content.lower() # 设置 lowered，保存后续处理需要使用的值。
    alias_pool: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for key in (theme_key, parent_theme_key):  # 遍历数据集合，逐项执行同一套处理逻辑。
        theme_row = THEME_BY_KEY.get(str(key or "").strip()) # 设置 theme_row，保存后续处理需要使用的值。
        if not theme_row:  # 判断 not theme_row，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        alias_pool.extend(str(alias or "") for alias in theme_row.get("aliases") or []) # 调用这行代码对应的处理能力，推进当前业务流程。

    hits: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for alias in sorted(alias_pool, key=lambda item: len(str(item or "")), reverse=True):  # 遍历数据集合，逐项执行同一套处理逻辑。
        alias_text = _normalize_catalyst_tag(alias) # 设置 alias_text，保存后续处理需要使用的值。
        if not alias_text:  # 判断 not alias_text，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if alias_text.lower() not in lowered:  # 判断 alias_text.lower() not in lowered，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if _is_generic_catalyst_tag(alias_text, theme_label_text=theme_label_text):  # 判断 _is_generic_catalyst_tag(alias_text, theme_label_text=theme_label_text)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if alias_text in seen:  # 判断 alias_text in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(alias_text) # 调用这行代码对应的处理能力，推进当前业务流程。
        hits.append(alias_text) # 调用这行代码对应的处理能力，推进当前业务流程。
        if len(hits) >= 3:  # 判断 len(hits) >= 3，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return hits  # 返回当前函数的处理结果或页面要渲染的结构。


def _card_catalyst_tags(  # 定义 _card_catalyst_tags 函数，把这段可复用处理逻辑集中封装。
    card: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    theme_key: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    parent_theme_key: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_label_text: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    tags: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    raw_text = _clean_text(card.get("raw_text")) # 设置 raw_text，保存后续处理需要使用的值。
    counterparty = _normalize_catalyst_tag(card.get("counterparty")) # 设置 counterparty，保存后续处理需要使用的值。
    if counterparty and not _is_generic_catalyst_tag(counterparty, theme_label_text=theme_label_text):  # 判断 counterparty and not _is_generic_catalyst_tag(counterparty, theme_label_text=theme_label_text)，决定是否进入这个处理分支。
        if any(token in raw_text for token in COOPERATION_ACTION_TOKENS):  # 判断 any(token in raw_text for token in COOPERATION_ACTION_TOKENS)，决定是否进入这个处理分支。
            tags.append(f"{counterparty}合作") # 调用这行代码对应的处理能力，推进当前业务流程。
        else:  # 处理上一个条件不成立时的备用逻辑。
            tags.append(counterparty) # 调用这行代码对应的处理能力，推进当前业务流程。

    if str(card.get("source_type") or "") == "headline_tag":  # 判断 str(card.get("source_type") or "") == "headline_tag"，决定是否进入这个处理分支。
        for part in HEADER_SPLIT_PATTERN.split(raw_text):  # 遍历数据集合，逐项执行同一套处理逻辑。
            text = _normalize_catalyst_tag(part) # 设置 text，保存后续处理需要使用的值。
            if _is_generic_catalyst_tag(text, theme_label_text=theme_label_text):  # 判断 _is_generic_catalyst_tag(text, theme_label_text=theme_label_text)，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            tags.append(text) # 调用这行代码对应的处理能力，推进当前业务流程。

    tags.extend( # 调用这行代码对应的处理能力，推进当前业务流程。
        _theme_alias_hits( # 调用这行代码对应的处理能力，推进当前业务流程。
            raw_text, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            theme_key=theme_key, # 设置 theme_key，保存后续处理需要使用的值。
            parent_theme_key=parent_theme_key, # 设置 parent_theme_key，保存后续处理需要使用的值。
            theme_label_text=theme_label_text, # 设置 theme_label_text，保存后续处理需要使用的值。
        )
    )

    if not tags and str(card.get("source_type") or "") == "headline_tag":  # 判断 not tags and str(card.get("source_type") or "") == "headline_tag"，决定是否进入这个处理分支。
        fallback = _normalize_catalyst_tag(raw_text) # 设置 fallback，保存后续处理需要使用的值。
        if not _is_generic_catalyst_tag(fallback, theme_label_text=theme_label_text) and len(fallback) <= 16:  # 判断 not _is_generic_catalyst_tag(fallback, theme_label_text=theme_label_text) and len(fallback) <= 16，决定是否进入这个处理分支。
            tags.append(fallback) # 调用这行代码对应的处理能力，推进当前业务流程。

    deduped: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for item in tags:  # 遍历数据集合，逐项执行同一套处理逻辑。
        normalized = _normalize_catalyst_tag(item) # 设置 normalized，保存后续处理需要使用的值。
        if _is_generic_catalyst_tag(normalized, theme_label_text=theme_label_text):  # 判断 _is_generic_catalyst_tag(normalized, theme_label_text=theme_label_text)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if normalized in seen:  # 判断 normalized in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(normalized) # 调用这行代码对应的处理能力，推进当前业务流程。
        deduped.append(normalized) # 调用这行代码对应的处理能力，推进当前业务流程。
    return deduped[:3]  # 返回当前函数的处理结果或页面要渲染的结构。


def _theme_catalyst_summary(  # 定义 _theme_catalyst_summary 函数，把这段可复用处理逻辑集中封装。
    rows: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    theme_key: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_label_text: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    parent_theme_key: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_status: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[str, str, list[str]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    tag_scores: dict[str, float] = defaultdict(float) # 调用这行代码对应的处理能力，推进当前业务流程。
    counterparty_scores: dict[str, float] = defaultdict(float) # 调用这行代码对应的处理能力，推进当前业务流程。
    source_scores: dict[str, float] = defaultdict(float) # 调用这行代码对应的处理能力，推进当前业务流程。

    for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        role_weight = ROLE_CATALYST_WEIGHTS.get(str(row.get("timing_role") or ""), 1.0) # 设置 role_weight，保存后续处理需要使用的值。
        row_weight = role_weight + int(row.get("board") or 0) * 0.18 + (0.8 if row.get("core_eligible") else 0.0) # 设置 row_weight，保存后续处理需要使用的值。
        for index, card in enumerate(list(row.get("driver_evidence_cards") or [])[:3]):  # 遍历数据集合，逐项执行同一套处理逻辑。
            card_score = _safe_float(card.get("evidence_score"), 0.0) # 设置 card_score，保存后续处理需要使用的值。
            if card_score <= 0:  # 判断 card_score <= 0，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            weight = row_weight * (1.0 - index * 0.12) * max(card_score / 14.0, 1.0) # 设置 weight，保存后续处理需要使用的值。
            source_type = str(card.get("source_type") or "") # 设置 source_type，保存后续处理需要使用的值。
            source_scores[source_type] += weight # 执行当前语句，完成该位置对应的数据处理或流程控制。
            counterparty = _normalize_catalyst_tag(card.get("counterparty")) # 设置 counterparty，保存后续处理需要使用的值。
            if counterparty and not _is_generic_catalyst_tag(counterparty, theme_label_text=theme_label_text):  # 判断 counterparty and not _is_generic_catalyst_tag(counterparty, theme_label_text=theme_label_text)，决定是否进入这个处理分支。
                counterparty_scores[counterparty] += weight # 执行当前语句，完成该位置对应的数据处理或流程控制。

            for tag in _card_catalyst_tags(  # 遍历数据集合，逐项执行同一套处理逻辑。
                card, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                theme_key=theme_key, # 设置 theme_key，保存后续处理需要使用的值。
                parent_theme_key=parent_theme_key, # 设置 parent_theme_key，保存后续处理需要使用的值。
                theme_label_text=theme_label_text, # 设置 theme_label_text，保存后续处理需要使用的值。
            ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
                tag_scores[tag] += weight # 执行当前语句，完成该位置对应的数据处理或流程控制。

    sorted_tags = [ # 设置 sorted_tags，保存后续处理需要使用的值。
        tag # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for tag, score in sorted(tag_scores.items(), key=lambda item: item[1], reverse=True)  # 遍历数据集合，逐项执行同一套处理逻辑。
        if score >= 8  # 判断 score >= 8，决定是否进入这个处理分支。
    ][:3] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not sorted_tags and tag_scores:  # 判断 not sorted_tags and tag_scores，决定是否进入这个处理分支。
        sorted_tags = [tag for tag, _score in sorted(tag_scores.items(), key=lambda item: item[1], reverse=True)[:2]] # 设置 sorted_tags，保存后续处理需要使用的值。

    if theme_status == "emerging":  # 判断 theme_status == "emerging"，决定是否进入这个处理分支。
        catalyst_type = "新兴催化" # 设置 catalyst_type，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        top_counterparties = sorted(counterparty_scores.items(), key=lambda item: item[1], reverse=True) # 设置 top_counterparties，保存后续处理需要使用的值。
        media_score = source_scores.get("media", 0.0) # 设置 media_score，保存后续处理需要使用的值。
        structured_score = source_scores.get("announcement", 0.0) + source_scores.get("investor_relations", 0.0) # 设置 structured_score，保存后续处理需要使用的值。
        if top_counterparties and top_counterparties[0][1] >= 12:  # 判断 top_counterparties and top_counterparties[0][1] >= 12，决定是否进入这个处理分支。
            second_score = top_counterparties[1][1] if len(top_counterparties) > 1 else 0.0 # 设置 second_score，保存后续处理需要使用的值。
            top_counterparty = top_counterparties[0][0] # 设置 top_counterparty，保存后续处理需要使用的值。
            company_tag_in_summary = any(tag == top_counterparty or tag.startswith(top_counterparty) for tag in sorted_tags) # 调用这行代码对应的处理能力，推进当前业务流程。
            if company_tag_in_summary and top_counterparties[0][1] >= max(10.0, second_score * 1.35):  # 判断 company_tag_in_summary and top_counterparties[0][1] >= max(10.0, second_score * 1.35)，决定是否进入这个处理分支。
                catalyst_type = "公司催化" # 设置 catalyst_type，保存后续处理需要使用的值。
            elif media_score >= structured_score and media_score >= 12:  # 判断 media_score >= structured_score and media_score >= 12，决定是否进入这个处理分支。
                catalyst_type = "事件催化" # 设置 catalyst_type，保存后续处理需要使用的值。
            else:  # 处理上一个条件不成立时的备用逻辑。
                catalyst_type = "产业催化" # 设置 catalyst_type，保存后续处理需要使用的值。
        elif media_score >= structured_score and media_score >= 12:  # 判断 media_score >= structured_score and media_score >= 12，决定是否进入这个处理分支。
            catalyst_type = "事件催化" # 设置 catalyst_type，保存后续处理需要使用的值。
        else:  # 处理上一个条件不成立时的备用逻辑。
            catalyst_type = "产业催化" # 设置 catalyst_type，保存后续处理需要使用的值。

    summary = " + ".join(sorted_tags) if sorted_tags else "催化未完全收敛" # 设置 summary，保存后续处理需要使用的值。
    return catalyst_type, summary, sorted_tags  # 返回当前函数的处理结果或页面要渲染的结构。


BATTLE_RULES: dict[str, dict[str, Any]] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "ai_compute": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "AI算力", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"compute_data_center", "optics_cpo", "pcb_components"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "ai_apps": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "AI应用", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"ai_apps"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "ai_story": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "AI应用/OpenClaw", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"openclaw"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "optics_display": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "光学显示/MicroLED", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"optics_display"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "power_grid": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "电力/算电协同", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"power_grid"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "pv_storage": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "光伏储能", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"pv_storage"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "wind_power": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "风电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"wind_power"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "lithium_battery": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "锂电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"lithium_battery"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "metals": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "有色/贵金属", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"gold_silver", "nonferrous_metals"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "hydrogen": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "氢能", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"hydrogen"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "chemicals": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "化工", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"chemicals"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "oil_gas_lng": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "油气/LNG", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"oil_gas_lng"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "robotics": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "机器人", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"robotics"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "aerospace": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "航天/低空", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"aerospace"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "industrial_equipment": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "高端装备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"industrial_equipment"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "pharma": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "医药", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"pharma"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "consumer_retail": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "消费零售", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"consumer_retail"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "liquor": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "白酒", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"liquor"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "china_assets": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "中国资产", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"china_assets"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "transport_logistics": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "航运物流", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"transport_logistics"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "agriculture": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "农业", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"agriculture"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "utilities": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "公用事业", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"utilities"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    "event_axis": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "label": "事件轴", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme_keys": {"mna", "announcement"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "axis": "event", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
}
DISPLAY_THEME_TO_BATTLE = { # 设置 DISPLAY_THEME_TO_BATTLE，保存后续处理需要使用的值。
    theme_key: battle_key # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for battle_key, battle in BATTLE_RULES.items()  # 遍历数据集合，逐项执行同一套处理逻辑。
    for theme_key in battle["theme_keys"]  # 遍历数据集合，逐项执行同一套处理逻辑。
}

OIL_GAS_BATTLE_TOKENS = ( # 设置 OIL_GAS_BATTLE_TOKENS，保存后续处理需要使用的值。
    "天然气", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "lng", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "燃气", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "油服", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "油气", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "石油", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "炼化", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "海工", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
CHEMICAL_BATTLE_TOKENS = ( # 设置 CHEMICAL_BATTLE_TOKENS，保存后续处理需要使用的值。
    "化工", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "化学原料", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "化学制品", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "化纤", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "农化", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "农药", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "农药制剂", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "化肥", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "磷矿", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "磷化工", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "钛白", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "钛白粉", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "纯碱", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "烧碱", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "氯碱", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "环氧丙烷", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "尿素", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "甲醇", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "有机硅", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "草甘膦", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电子化学", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "制冷剂", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "煤化工", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "PVC", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
POWER_BATTLE_TOKENS = ( # 设置 POWER_BATTLE_TOKENS，保存后续处理需要使用的值。
    "算电协同", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "智能电网", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电力", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电网", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "特高压", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "变压器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电网设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
PV_STORAGE_BATTLE_TOKENS = ("光伏", "储能") # 设置 PV_STORAGE_BATTLE_TOKENS，保存后续处理需要使用的值。
WIND_POWER_BATTLE_TOKENS = ("风电", "海上风电", "风机", "风机叶片", "塔筒") # 设置 WIND_POWER_BATTLE_TOKENS，保存后续处理需要使用的值。
LITHIUM_BATTLE_TOKENS = ("锂电", "锂", "电池") # 设置 LITHIUM_BATTLE_TOKENS，保存后续处理需要使用的值。
GOLD_SILVER_BATTLE_TOKENS = ("白银", "贵金属", "金矿", "银矿", "黄金概念", "金价", "银价", "黄金珠宝", "黄金饰品", "现货黄金", "现货白银") # 设置 GOLD_SILVER_BATTLE_TOKENS，保存后续处理需要使用的值。
NONFERROUS_BATTLE_TOKENS = ("有色金属", "工业金属", "铜", "铝", "铅", "锌", "钼", "钨", "铟", "电解铝") # 设置 NONFERROUS_BATTLE_TOKENS，保存后续处理需要使用的值。
HYDROGEN_BATTLE_TOKENS = ("氢能", "制氢", "燃料电池") # 设置 HYDROGEN_BATTLE_TOKENS，保存后续处理需要使用的值。
ROBOTICS_BATTLE_TOKENS = ("机器人", "人形") # 设置 ROBOTICS_BATTLE_TOKENS，保存后续处理需要使用的值。
AEROSPACE_BATTLE_TOKENS = ("航天", "低空", "卫星", "无人机") # 设置 AEROSPACE_BATTLE_TOKENS，保存后续处理需要使用的值。
LIQUOR_BATTLE_TOKENS = ("白酒", "白酒概念", "白酒酿造", "酱香", "浓香", "飞天茅台", "五粮液", "泸州老窖", "汾酒") # 设置 LIQUOR_BATTLE_TOKENS，保存后续处理需要使用的值。
AI_POWER_LINK_TOKENS = ( # 设置 AI_POWER_LINK_TOKENS，保存后续处理需要使用的值。
    "储能", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电源", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "供电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电力", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电网", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "超级电容", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "HVDC", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "变压器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "输变电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "绿电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "RWA", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
POWER_PV_MERGE_DRIVER_TOKENS = ( # 设置 POWER_PV_MERGE_DRIVER_TOKENS，保存后续处理需要使用的值。
    "算电协同", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "智能电网", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "数据中心", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电网设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "变压器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "HVDC", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电力模组", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
PV_STORAGE_MERGE_SUPPORT_TOKENS = ("储能", "ups", "数据中心", "液冷", "电源") # 设置 PV_STORAGE_MERGE_SUPPORT_TOKENS，保存后续处理需要使用的值。
PV_STORAGE_STANDALONE_TOKENS = ("光伏设备", "bipv", "钨丝", "石英砂", "hjt", "组件", "太阳能电池") # 设置 PV_STORAGE_STANDALONE_TOKENS，保存后续处理需要使用的值。


def _battle_text_has_any(text: str, tokens: tuple[str, ...]) -> bool:  # 定义 _battle_text_has_any 函数，把这段可复用处理逻辑集中封装。
    lowered = str(text or "").lower() # 设置 lowered，保存后续处理需要使用的值。
    return any(str(token or "").lower() in lowered for token in tokens if str(token or "").strip())  # 返回当前函数的处理结果或页面要渲染的结构。


def _battle_for_group(theme: StockThemeBoardGroupResponse) -> tuple[str, str, str]:  # 定义 _battle_for_group 函数，把这段可复用处理逻辑集中封装。
    theme_key = str(theme.theme_key or "") # 设置 theme_key，保存后续处理需要使用的值。
    if theme.member_counts.get("event", 0) >= max(1, theme.stock_count):  # 判断 theme.member_counts.get("event", 0) >= max(1, theme.stock_count)，决定是否进入这个处理分支。
        battle = BATTLE_RULES["event_axis"] # 设置 battle，保存后续处理需要使用的值。
        return "event_axis", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。

    label = str(theme.theme_label or "") # 设置 label，保存后续处理需要使用的值。
    parent_key = str(theme.parent_theme_key or "") # 设置 parent_key，保存后续处理需要使用的值。
    battle_text = " ".join([ # 设置 battle_text，保存后续处理需要使用的值。
        label, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        str(theme.parent_theme_label or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        str(theme.catalyst_summary or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        " ".join(str(item or "") for item in list(theme.catalyst_tags or [])), # 调用这行代码对应的处理能力，推进当前业务流程。
    ])
    lowered_battle_text = battle_text.lower() # 设置 lowered_battle_text，保存后续处理需要使用的值。

    if any(token in label for token in ("OpenClaw",)):  # 判断 any(token in label for token in ("OpenClaw",))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["ai_story"] # 设置 battle，保存后续处理需要使用的值。
        return "ai_story", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label for token in ("光学显示", "MicroLED", "MiniLED", "光电")):  # 判断 any(token in label for token in ("光学显示", "MicroLED", "MiniLED", "光电"))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["optics_display"] # 设置 battle，保存后续处理需要使用的值。
        return "optics_display", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label for token in ("光通信", "CPO", "算力", "数据中心", "PCB/元件")):  # 判断 any(token in label for token in ("光通信", "CPO", "算力", "数据中心", "PCB/元件"))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["ai_compute"] # 设置 battle，保存后续处理需要使用的值。
        return "ai_compute", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label for token in ("AI应用",)):  # 判断 any(token in label for token in ("AI应用",))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["ai_apps"] # 设置 battle，保存后续处理需要使用的值。
        return "ai_apps", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label for token in ("算电协同", "智能电网", "电力", "电网", "特高压", "变压器", "电网设备")):  # 判断 any(token in label for token in ("算电协同", "智能电网", "电力", "电网", "特高压", "变压器", "电网设备"))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["power_grid"] # 设置 battle，保存后续处理需要使用的值。
        return "power_grid", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label for token in ("化工", "化学原料", "化学制品", "化纤", "石油", "煤", "PVC", "尿素", "铛白")):  # 判断 any(token in label for token in ("化工", "化学原料", "化学制品", "化纤", "石油", "煤", "PVC", "尿素", "铛白"))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["chemicals"] # 设置 battle，保存后续处理需要使用的值。
        return "chemicals", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if (  # 判断 (，决定是否进入这个处理分支。
        any(token.lower() in lowered_battle_text for token in ("天然气", "lng", "燃气", "油服", "油气", "石油", "炼化", "海工")) # 调用这行代码对应的处理能力，推进当前业务流程。
        and not any(token in label for token in ("化工", "化学原料", "化学制品", "化纤", "煤", "PVC", "尿素", "钛白")) # 调用这行代码对应的处理能力，推进当前业务流程。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        battle = BATTLE_RULES["oil_gas_lng"] # 设置 battle，保存后续处理需要使用的值。
        return "oil_gas_lng", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label for token in ("风电", "海上风电", "风机", "塔筒")):  # 判断 any(token in label for token in ("风电", "海上风电", "风机", "塔筒"))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["wind_power"] # 设置 battle，保存后续处理需要使用的值。
        return "wind_power", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label for token in ("光伏", "储能")):  # 判断 any(token in label for token in ("光伏", "储能"))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["pv_storage"] # 设置 battle，保存后续处理需要使用的值。
        return "pv_storage", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label for token in ("锂电", "锂", "电池")):  # 判断 any(token in label for token in ("锂电", "锂", "电池"))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["lithium_battery"] # 设置 battle，保存后续处理需要使用的值。
        return "lithium_battery", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label for token in ("黄金白银", "有色金属")):  # 判断 any(token in label for token in ("黄金白银", "有色金属"))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["metals"] # 设置 battle，保存后续处理需要使用的值。
        return "metals", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label for token in ("氢能", "制氢", "燃料电池")):  # 判断 any(token in label for token in ("氢能", "制氢", "燃料电池"))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["hydrogen"] # 设置 battle，保存后续处理需要使用的值。
        return "hydrogen", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label for token in ("机器人", "人形")):  # 判断 any(token in label for token in ("机器人", "人形"))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["robotics"] # 设置 battle，保存后续处理需要使用的值。
        return "robotics", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label for token in ("航天", "低空", "卫星", "无人机")):  # 判断 any(token in label for token in ("航天", "低空", "卫星", "无人机"))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["aerospace"] # 设置 battle，保存后续处理需要使用的值。
        return "aerospace", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label for token in ("白酒",)):  # 判断 any(token in label for token in ("白酒",))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["liquor"] # 设置 battle，保存后续处理需要使用的值。
        return "liquor", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。

    if _battle_text_has_any(battle_text, GOLD_SILVER_BATTLE_TOKENS) or _battle_text_has_any(battle_text, NONFERROUS_BATTLE_TOKENS):  # 判断 _battle_text_has_any(battle_text, GOLD_SILVER_BATTLE_TOKENS) or _battle_text_has_any(battle_text, NONFERROUS_BATTLE_TOKENS)，决定是否进入这个处理分支。
        battle = BATTLE_RULES["metals"] # 设置 battle，保存后续处理需要使用的值。
        return "metals", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if _battle_text_has_any(battle_text, LIQUOR_BATTLE_TOKENS):  # 判断 _battle_text_has_any(battle_text, LIQUOR_BATTLE_TOKENS)，决定是否进入这个处理分支。
        battle = BATTLE_RULES["liquor"] # 设置 battle，保存后续处理需要使用的值。
        return "liquor", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。

    if theme_key not in DISPLAY_THEME_TO_BATTLE:  # 判断 theme_key not in DISPLAY_THEME_TO_BATTLE，决定是否进入这个处理分支。
        if _battle_text_has_any(battle_text, CHEMICAL_BATTLE_TOKENS):  # 判断 _battle_text_has_any(battle_text, CHEMICAL_BATTLE_TOKENS)，决定是否进入这个处理分支。
            battle = BATTLE_RULES["chemicals"] # 设置 battle，保存后续处理需要使用的值。
            return "chemicals", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
        if _battle_text_has_any(battle_text, POWER_BATTLE_TOKENS):  # 判断 _battle_text_has_any(battle_text, POWER_BATTLE_TOKENS)，决定是否进入这个处理分支。
            battle = BATTLE_RULES["power_grid"] # 设置 battle，保存后续处理需要使用的值。
            return "power_grid", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
        if _battle_text_has_any(battle_text, WIND_POWER_BATTLE_TOKENS):  # 判断 _battle_text_has_any(battle_text, WIND_POWER_BATTLE_TOKENS)，决定是否进入这个处理分支。
            battle = BATTLE_RULES["wind_power"] # 设置 battle，保存后续处理需要使用的值。
            return "wind_power", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
        if _battle_text_has_any(battle_text, PV_STORAGE_BATTLE_TOKENS):  # 判断 _battle_text_has_any(battle_text, PV_STORAGE_BATTLE_TOKENS)，决定是否进入这个处理分支。
            battle = BATTLE_RULES["pv_storage"] # 设置 battle，保存后续处理需要使用的值。
            return "pv_storage", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
        if _battle_text_has_any(battle_text, LITHIUM_BATTLE_TOKENS):  # 判断 _battle_text_has_any(battle_text, LITHIUM_BATTLE_TOKENS)，决定是否进入这个处理分支。
            battle = BATTLE_RULES["lithium_battery"] # 设置 battle，保存后续处理需要使用的值。
            return "lithium_battery", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
        if _battle_text_has_any(battle_text, HYDROGEN_BATTLE_TOKENS):  # 判断 _battle_text_has_any(battle_text, HYDROGEN_BATTLE_TOKENS)，决定是否进入这个处理分支。
            battle = BATTLE_RULES["hydrogen"] # 设置 battle，保存后续处理需要使用的值。
            return "hydrogen", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
        if _battle_text_has_any(battle_text, ROBOTICS_BATTLE_TOKENS):  # 判断 _battle_text_has_any(battle_text, ROBOTICS_BATTLE_TOKENS)，决定是否进入这个处理分支。
            battle = BATTLE_RULES["robotics"] # 设置 battle，保存后续处理需要使用的值。
            return "robotics", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
        if _battle_text_has_any(battle_text, AEROSPACE_BATTLE_TOKENS):  # 判断 _battle_text_has_any(battle_text, AEROSPACE_BATTLE_TOKENS)，决定是否进入这个处理分支。
            battle = BATTLE_RULES["aerospace"] # 设置 battle，保存后续处理需要使用的值。
            return "aerospace", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
        if (  # 判断 (，决定是否进入这个处理分支。
            _battle_text_has_any(lowered_battle_text, OIL_GAS_BATTLE_TOKENS) # 调用这行代码对应的处理能力，推进当前业务流程。
            and not _battle_text_has_any(battle_text, CHEMICAL_BATTLE_TOKENS) # 调用这行代码对应的处理能力，推进当前业务流程。
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            battle = BATTLE_RULES["oil_gas_lng"] # 设置 battle，保存后续处理需要使用的值。
            return "oil_gas_lng", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。

    if parent_key == "ai_compute":  # 判断 parent_key == "ai_compute"，决定是否进入这个处理分支。
        if theme_key in DISPLAY_THEME_TO_BATTLE:  # 判断 theme_key in DISPLAY_THEME_TO_BATTLE，决定是否进入这个处理分支。
            battle_key = DISPLAY_THEME_TO_BATTLE[theme_key] # 设置 battle_key，保存后续处理需要使用的值。
            battle = BATTLE_RULES[battle_key] # 设置 battle，保存后续处理需要使用的值。
            return battle_key, str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
        battle = BATTLE_RULES["ai_compute"] # 设置 battle，保存后续处理需要使用的值。
        return "ai_compute", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if parent_key == "energy_resources":  # 判断 parent_key == "energy_resources"，决定是否进入这个处理分支。
        return f"battle:{label or 'other'}", label or "其他概念", "mainline"  # 返回当前函数的处理结果或页面要渲染的结构。
    if parent_key == "advanced_manufacturing":  # 判断 parent_key == "advanced_manufacturing"，决定是否进入这个处理分支。
        battle = BATTLE_RULES["industrial_equipment"] # 设置 battle，保存后续处理需要使用的值。
        return "industrial_equipment", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if parent_key == "health_biotech":  # 判断 parent_key == "health_biotech"，决定是否进入这个处理分支。
        battle = BATTLE_RULES["pharma"] # 设置 battle，保存后续处理需要使用的值。
        return "pharma", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if parent_key == "consumer_retail":  # 判断 parent_key == "consumer_retail"，决定是否进入这个处理分支。
        battle = BATTLE_RULES["consumer_retail"] # 设置 battle，保存后续处理需要使用的值。
        return "consumer_retail", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if parent_key == "finance_china_assets":  # 判断 parent_key == "finance_china_assets"，决定是否进入这个处理分支。
        battle = BATTLE_RULES["china_assets"] # 设置 battle，保存后续处理需要使用的值。
        return "china_assets", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if parent_key == "transport_logistics":  # 判断 parent_key == "transport_logistics"，决定是否进入这个处理分支。
        battle = BATTLE_RULES["transport_logistics"] # 设置 battle，保存后续处理需要使用的值。
        return "transport_logistics", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。

    if any(token in label for token in ("医药", "医疗")):  # 判断 any(token in label for token in ("医药", "医疗"))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["pharma"] # 设置 battle，保存后续处理需要使用的值。
        return "pharma", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label for token in ("消费", "零售")):  # 判断 any(token in label for token in ("消费", "零售"))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["consumer_retail"] # 设置 battle，保存后续处理需要使用的值。
        return "consumer_retail", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label for token in ("中国资产", "国资", "多元金融")):  # 判断 any(token in label for token in ("中国资产", "国资", "多元金融"))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["china_assets"] # 设置 battle，保存后续处理需要使用的值。
        return "china_assets", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label for token in ("航运", "物流", "港口")):  # 判断 any(token in label for token in ("航运", "物流", "港口"))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["transport_logistics"] # 设置 battle，保存后续处理需要使用的值。
        return "transport_logistics", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label for token in ("农业", "种子", "粮食")):  # 判断 any(token in label for token in ("农业", "种子", "粮食"))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["agriculture"] # 设置 battle，保存后续处理需要使用的值。
        return "agriculture", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label for token in ("公告", "并购")):  # 判断 any(token in label for token in ("公告", "并购"))，决定是否进入这个处理分支。
        battle = BATTLE_RULES["event_axis"] # 设置 battle，保存后续处理需要使用的值。
        return "event_axis", str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key in DISPLAY_THEME_TO_BATTLE:  # 判断 theme_key in DISPLAY_THEME_TO_BATTLE，决定是否进入这个处理分支。
        battle_key = DISPLAY_THEME_TO_BATTLE[theme_key] # 设置 battle_key，保存后续处理需要使用的值。
        battle = BATTLE_RULES[battle_key] # 设置 battle，保存后续处理需要使用的值。
        return battle_key, str(battle["label"]), str(battle["axis"])  # 返回当前函数的处理结果或页面要渲染的结构。

    return f"battle:{label or 'other'}", label or "其他概念", "mainline"  # 返回当前函数的处理结果或页面要渲染的结构。

def _battle_lenses_for_theme(theme: StockThemeBoardGroupResponse) -> list[str]:  # 定义 _battle_lenses_for_theme 函数，把这段可复用处理逻辑集中封装。
    theme_key = str(theme.theme_key or "") # 设置 theme_key，保存后续处理需要使用的值。
    label = str(theme.theme_label or "") # 设置 label，保存后续处理需要使用的值。
    catalyst = str(theme.catalyst_summary or "") # 设置 catalyst，保存后续处理需要使用的值。
    lenses: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if theme_key in {"openclaw", "ai_apps", "power_grid"} or any(token in label for token in ("OpenClaw", "算电协同", "电力")):  # 判断 theme_key in {"openclaw", "ai_apps", "power_grid"} or any(token in label for token in ("OpenClaw", "算电协同", "电力"))，决定是否进入这个处理分支。
        lenses.append("叙事入口") # 调用这行代码对应的处理能力，推进当前业务流程。
    if theme_key in {"compute_data_center", "optics_cpo", "pcb_components", "optics_display", "pv_storage", "wind_power", "lithium_battery", "hydrogen", "industrial_equipment"} or any(token in label for token in ("数据中心", "CPO", "PCB", "元件", "光伏", "储能", "风电", "锂电", "装备")):  # 判断 theme_key in {"compute_data_center", "optics_cpo", "pcb_components", "optics_display", "pv_storage", "wind_power", "lithium_battery", "hydrogen", "industrial_equipment"} or any(token in label for token in ("数据中心", "CPO", "PCB", "元件", "光伏", "储能", "风电", "锂电", "装备"))，决定是否进入这个处理分支。
        lenses.append("资产承载段") # 调用这行代码对应的处理能力，推进当前业务流程。
    if theme_key in {"chemicals", "pharma", "oil_gas_lng"} or any(token in f"{label} {catalyst}" for token in ("化工", "医药", "油气", "LNG", "天然气", "燃气", "石油", "炼化")):  # 判断 theme_key in {"chemicals", "pharma", "oil_gas_lng"} or any(token in f"{label} {catalyst}" for token in ("化工", "医药", "油气", "LNG", "天然气", "燃气", "石油", "炼化"))，决定是否进入这个处理分支。
        lenses.append("叙事收敛") # 调用这行代码对应的处理能力，推进当前业务流程。
    if theme.stock_count >= 8 and theme.member_counts.get("linked", 0) >= max(2, theme.stock_count // 3):  # 判断 theme.stock_count >= 8 and theme.member_counts.get("linked", 0) >= max(2, theme.stock_count // 3)，决定是否进入这个处理分支。
        lenses.append("表层联动") # 调用这行代码对应的处理能力，推进当前业务流程。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    ordered: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item in lenses:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if item in seen:  # 判断 item in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(item) # 调用这行代码对应的处理能力，推进当前业务流程。
        ordered.append(item) # 调用这行代码对应的处理能力，推进当前业务流程。
    return ordered  # 返回当前函数的处理结果或页面要渲染的结构。


def _serialize_battle_leg(theme: StockThemeBoardGroupResponse, *, leg_role: str) -> StockThemeBattleLegResponse:  # 定义 _serialize_battle_leg 函数，把这段可复用处理逻辑集中封装。
    return StockThemeBattleLegResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        leg_key=str(theme.group_key or ""), # 设置 leg_key，保存后续处理需要使用的值。
        leg_label=str(theme.theme_label or ""), # 设置 leg_label，保存后续处理需要使用的值。
        leg_role=leg_role, # 设置 leg_role，保存后续处理需要使用的值。
        theme_count=1, # 设置 theme_count，保存后续处理需要使用的值。
        stock_count=int(theme.stock_count or 0), # 设置 stock_count，保存后续处理需要使用的值。
        pure_stock_count=int((theme.member_counts or {}).get("pure_mainline", 0)), # 设置 pure_stock_count，保存后续处理需要使用的值。
        max_board=int(theme.max_board or 0), # 设置 max_board，保存后续处理需要使用的值。
        leader_name=str(theme.leader_name or ""), # 设置 leader_name，保存后续处理需要使用的值。
        leader_first_time=str(theme.leader_first_time or ""), # 设置 leader_first_time，保存后续处理需要使用的值。
        catalyst_summary=str(theme.catalyst_summary or ""), # 设置 catalyst_summary，保存后续处理需要使用的值。
        display_lenses=_battle_lenses_for_theme(theme), # 设置 display_lenses，保存后续处理需要使用的值。
        theme_keys=[str(theme.theme_key or "")], # 设置 theme_keys，保存后续处理需要使用的值。
    )

def _battle_semantic_family(theme: StockThemeBoardGroupResponse) -> str:  # 定义 _battle_semantic_family 函数，把这段可复用处理逻辑集中封装。
    theme_key = str(theme.theme_key or "") # 设置 theme_key，保存后续处理需要使用的值。
    family_text = " ".join([ # 设置 family_text，保存后续处理需要使用的值。
        str(theme.theme_label or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        str(theme.catalyst_summary or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        str(theme.parent_theme_label or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        " ".join(str(item or "") for item in list(theme.catalyst_tags or [])), # 调用这行代码对应的处理能力，推进当前业务流程。
    ]).lower() # 调用这行代码对应的处理能力，推进当前业务流程。
    if _battle_text_has_any(family_text, OIL_GAS_BATTLE_TOKENS):  # 判断 _battle_text_has_any(family_text, OIL_GAS_BATTLE_TOKENS)，决定是否进入这个处理分支。
        return "oil_gas_lng"  # 返回当前函数的处理结果或页面要渲染的结构。
    if _battle_text_has_any(family_text, CHEMICAL_BATTLE_TOKENS):  # 判断 _battle_text_has_any(family_text, CHEMICAL_BATTLE_TOKENS)，决定是否进入这个处理分支。
        return "chemicals"  # 返回当前函数的处理结果或页面要渲染的结构。
    if _battle_text_has_any(family_text, POWER_BATTLE_TOKENS):  # 判断 _battle_text_has_any(family_text, POWER_BATTLE_TOKENS)，决定是否进入这个处理分支。
        return "power_grid"  # 返回当前函数的处理结果或页面要渲染的结构。
    if _battle_text_has_any(family_text, WIND_POWER_BATTLE_TOKENS):  # 判断 _battle_text_has_any(family_text, WIND_POWER_BATTLE_TOKENS)，决定是否进入这个处理分支。
        return "wind_power"  # 返回当前函数的处理结果或页面要渲染的结构。
    if _battle_text_has_any(family_text, PV_STORAGE_BATTLE_TOKENS):  # 判断 _battle_text_has_any(family_text, PV_STORAGE_BATTLE_TOKENS)，决定是否进入这个处理分支。
        return "pv_storage"  # 返回当前函数的处理结果或页面要渲染的结构。
    if _battle_text_has_any(family_text, LITHIUM_BATTLE_TOKENS):  # 判断 _battle_text_has_any(family_text, LITHIUM_BATTLE_TOKENS)，决定是否进入这个处理分支。
        return "lithium_battery"  # 返回当前函数的处理结果或页面要渲染的结构。
    if _battle_text_has_any(family_text, GOLD_SILVER_BATTLE_TOKENS) or _battle_text_has_any(family_text, NONFERROUS_BATTLE_TOKENS):  # 判断 _battle_text_has_any(family_text, GOLD_SILVER_BATTLE_TOKENS) or _battle_text_has_any(family_text, NONFERROUS_BATTLE_TOKENS)，决定是否进入这个处理分支。
        return "metals"  # 返回当前函数的处理结果或页面要渲染的结构。
    if _battle_text_has_any(family_text, HYDROGEN_BATTLE_TOKENS):  # 判断 _battle_text_has_any(family_text, HYDROGEN_BATTLE_TOKENS)，决定是否进入这个处理分支。
        return "hydrogen"  # 返回当前函数的处理结果或页面要渲染的结构。
    if _battle_text_has_any(family_text, ROBOTICS_BATTLE_TOKENS):  # 判断 _battle_text_has_any(family_text, ROBOTICS_BATTLE_TOKENS)，决定是否进入这个处理分支。
        return "robotics"  # 返回当前函数的处理结果或页面要渲染的结构。
    if _battle_text_has_any(family_text, AEROSPACE_BATTLE_TOKENS):  # 判断 _battle_text_has_any(family_text, AEROSPACE_BATTLE_TOKENS)，决定是否进入这个处理分支。
        return "aerospace"  # 返回当前函数的处理结果或页面要渲染的结构。
    if _battle_text_has_any(family_text, LIQUOR_BATTLE_TOKENS):  # 判断 _battle_text_has_any(family_text, LIQUOR_BATTLE_TOKENS)，决定是否进入这个处理分支。
        return "liquor"  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in family_text for token in ("天然气", "lng", "燃气", "油服", "油气", "石油", "炼化", "海工")):  # 判断 any(token in family_text for token in ("天然气", "lng", "燃气", "油服", "油气", "石油", "炼化", "海工"))，决定是否进入这个处理分支。
        return "oil_gas_lng"  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key == "openclaw":  # 判断 theme_key == "openclaw"，决定是否进入这个处理分支。
        return "ai_story"  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key == "ai_apps":  # 判断 theme_key == "ai_apps"，决定是否进入这个处理分支。
        return "ai_apps"  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key == "compute_data_center":  # 判断 theme_key == "compute_data_center"，决定是否进入这个处理分支。
        return "compute_infra"  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key == "pcb_components":  # 判断 theme_key == "pcb_components"，决定是否进入这个处理分支。
        return "pcb_components"  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key == "optics_cpo":  # 判断 theme_key == "optics_cpo"，决定是否进入这个处理分支。
        return "optics_cpo"  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key == "optics_display":  # 判断 theme_key == "optics_display"，决定是否进入这个处理分支。
        return "optics_display"  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key == "power_grid":  # 判断 theme_key == "power_grid"，决定是否进入这个处理分支。
        return "power_grid"  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key == "wind_power":  # 判断 theme_key == "wind_power"，决定是否进入这个处理分支。
        return "wind_power"  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key == "pv_storage":  # 判断 theme_key == "pv_storage"，决定是否进入这个处理分支。
        return "pv_storage"  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key == "lithium_battery":  # 判断 theme_key == "lithium_battery"，决定是否进入这个处理分支。
        return "lithium_battery"  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key in {"gold_silver", "nonferrous_metals"}:  # 判断 theme_key in {"gold_silver", "nonferrous_metals"}，决定是否进入这个处理分支。
        return "metals"  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key == "hydrogen":  # 判断 theme_key == "hydrogen"，决定是否进入这个处理分支。
        return "hydrogen"  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key == "chemicals":  # 判断 theme_key == "chemicals"，决定是否进入这个处理分支。
        return "chemicals"  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key == "robotics":  # 判断 theme_key == "robotics"，决定是否进入这个处理分支。
        return "robotics"  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key == "aerospace":  # 判断 theme_key == "aerospace"，决定是否进入这个处理分支。
        return "aerospace"  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key == "industrial_equipment":  # 判断 theme_key == "industrial_equipment"，决定是否进入这个处理分支。
        return "industrial_equipment"  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key == "pharma":  # 判断 theme_key == "pharma"，决定是否进入这个处理分支。
        return "pharma"  # 返回当前函数的处理结果或页面要渲染的结构。
    if theme_key == "liquor":  # 判断 theme_key == "liquor"，决定是否进入这个处理分支。
        return "liquor"  # 返回当前函数的处理结果或页面要渲染的结构。
    return theme_key or str(theme.parent_theme_key or "") or "other"  # 返回当前函数的处理结果或页面要渲染的结构。

def _is_power_linked_compute_theme(theme: StockThemeBoardGroupResponse) -> bool:  # 定义 _is_power_linked_compute_theme 函数，把这段可复用处理逻辑集中封装。
    if str(theme.theme_key or "") != "compute_data_center":  # 判断 str(theme.theme_key or "") != "compute_data_center"，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    parts = [ # 设置 parts，保存后续处理需要使用的值。
        str(theme.theme_label or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        str(theme.catalyst_summary or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        " ".join(str(item or "") for item in list(theme.catalyst_tags or [])), # 调用这行代码对应的处理能力，推进当前业务流程。
    ]
    lowered = " ".join(parts).lower() # 设置 lowered，保存后续处理需要使用的值。
    strong_tokens = ("算电协同", "智能电网", "电力") # 设置 strong_tokens，保存后续处理需要使用的值。
    medium_tokens = ("电网", "绿电", "特高压", "变压器", "虚拟电厂", "电力设备", "输变电") # 设置 medium_tokens，保存后续处理需要使用的值。
    negative_tokens = ("openclaw", "cpo", "光通信", "光学显示", "ai应用", "机器人") # 设置 negative_tokens，保存后续处理需要使用的值。
    positive_score = 0 # 设置 positive_score，保存后续处理需要使用的值。
    if any(token.lower() in lowered for token in strong_tokens):  # 判断 any(token.lower() in lowered for token in strong_tokens)，决定是否进入这个处理分支。
        positive_score += 2 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    positive_score += sum(1 for token in medium_tokens if token.lower() in lowered) # 调用这行代码对应的处理能力，推进当前业务流程。
    negative_score = sum(1 for token in negative_tokens if token.lower() in lowered) # 设置 negative_score，保存后续处理需要使用的值。
    infra_heavy_compute = int(theme.stock_count or 0) >= 18 and negative_score == 0 # 调用这行代码对应的处理能力，推进当前业务流程。
    return (positive_score >= 2 and positive_score >= negative_score + 1) or infra_heavy_compute  # 返回当前函数的处理结果或页面要渲染的结构。


def _theme_has_ai_power_link(theme: StockThemeBoardGroupResponse | None) -> bool:  # 定义 _theme_has_ai_power_link 函数，把这段可复用处理逻辑集中封装。
    if theme is None:  # 判断 theme is None，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    parts = [ # 设置 parts，保存后续处理需要使用的值。
        str(theme.theme_label or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        str(theme.catalyst_summary or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        " ".join(str(item or "") for item in list(theme.catalyst_tags or [])), # 调用这行代码对应的处理能力，推进当前业务流程。
    ]
    lowered = " ".join(parts).lower() # 设置 lowered，保存后续处理需要使用的值。
    hits = sum(1 for token in AI_POWER_LINK_TOKENS if token.lower() in lowered) # 设置 hits，保存后续处理需要使用的值。
    return hits >= 1  # 返回当前函数的处理结果或页面要渲染的结构。


def _theme_text_blob(theme: StockThemeBoardGroupResponse | None) -> str:  # 定义 _theme_text_blob 函数，把这段可复用处理逻辑集中封装。
    if theme is None:  # 判断 theme is None，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    return " ".join(  # 返回当前函数的处理结果或页面要渲染的结构。
        [
            str(theme.theme_label or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            str(theme.catalyst_summary or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            str(theme.parent_theme_label or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            " ".join(str(item or "") for item in list(theme.catalyst_tags or [])), # 调用这行代码对应的处理能力，推进当前业务流程。
        ]
    ).lower() # 调用这行代码对应的处理能力，推进当前业务流程。


def _theme_stock_match_count(  # 定义 _theme_stock_match_count 函数，把这段可复用处理逻辑集中封装。
    theme: StockThemeBoardGroupResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    reason_tokens: tuple[str, ...], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    concept_tokens: tuple[str, ...] = (), # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> int: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if theme is None:  # 判断 theme is None，决定是否进入这个处理分支。
        return 0  # 返回当前函数的处理结果或页面要渲染的结构。
    hits = 0 # 设置 hits，保存后续处理需要使用的值。
    lowered_reason_tokens = tuple(str(token or "").lower() for token in reason_tokens if str(token or "").strip()) # 设置 lowered_reason_tokens，保存后续处理需要使用的值。
    lowered_concept_tokens = tuple(str(token or "").lower() for token in concept_tokens if str(token or "").strip()) # 设置 lowered_concept_tokens，保存后续处理需要使用的值。
    for stock in list(theme.stocks or []):  # 遍历数据集合，逐项执行同一套处理逻辑。
        reason_text = str(stock.reason or "").lower() # 设置 reason_text，保存后续处理需要使用的值。
        concept_text = " ".join(str(item or "") for item in list(stock.concepts or [])).lower() # 设置 concept_text，保存后续处理需要使用的值。
        if any(token in reason_text for token in lowered_reason_tokens) or any(token in concept_text for token in lowered_concept_tokens):  # 判断 any(token in reason_text for token in lowered_reason_tokens) or any(token in concept_text for token in lowered_concept_tokens)，决定是否进入这个处理分支。
            hits += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return hits  # 返回当前函数的处理结果或页面要渲染的结构。


def _should_merge_ai_supply_into_power_battle(  # 定义 _should_merge_ai_supply_into_power_battle 函数，把这段可复用处理逻辑集中封装。
    *,
    power_theme: StockThemeBoardGroupResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    compute_theme: StockThemeBoardGroupResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    optics_cpo_theme: StockThemeBoardGroupResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ai_apps_theme: StockThemeBoardGroupResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    openclaw_theme: StockThemeBoardGroupResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> bool: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if power_theme is None:  # 判断 power_theme is None，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if openclaw_theme is not None and int(openclaw_theme.stock_count or 0) >= 2:  # 判断 openclaw_theme is not None and int(openclaw_theme.stock_count or 0) >= 2，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    power_first = _parse_clock_minutes(str(power_theme.first_limit_time or "")) # 设置 power_first，保存后续处理需要使用的值。
    power_heat = int(power_theme.theme_heat_score or 0) # 设置 power_heat，保存后续处理需要使用的值。
    power_stock_count = int(power_theme.stock_count or 0) # 设置 power_stock_count，保存后续处理需要使用的值。
    power_max_board = int(power_theme.max_board or 0) # 设置 power_max_board，保存后续处理需要使用的值。
    if power_first is None or power_first > 9 * 60 + 31:  # 判断 power_first is None or power_first > 9 * 60 + 31，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if power_stock_count < 2 or power_heat < 120 or power_max_board < 2:  # 判断 power_stock_count < 2 or power_heat < 120 or power_max_board < 2，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    ai_themes = [theme for theme in (compute_theme, optics_cpo_theme) if theme is not None] # 设置 ai_themes，保存后续处理需要使用的值。
    if len(ai_themes) < 2:  # 判断 len(ai_themes) < 2，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    total_ai_stock_count = sum(int(theme.stock_count or 0) for theme in ai_themes) # 设置 total_ai_stock_count，保存后续处理需要使用的值。
    if total_ai_stock_count < 5 or total_ai_stock_count > 12:  # 判断 total_ai_stock_count < 5 or total_ai_stock_count > 12，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    if not any(_theme_has_ai_power_link(theme) for theme in ai_themes):  # 判断 not any(_theme_has_ai_power_link(theme) for theme in ai_themes)，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    compute_heat = int(compute_theme.theme_heat_score or 0) if compute_theme is not None else 0 # 设置 compute_heat，保存后续处理需要使用的值。
    optics_heat = int(optics_cpo_theme.theme_heat_score or 0) if optics_cpo_theme is not None else 0 # 设置 optics_heat，保存后续处理需要使用的值。
    if compute_heat >= 220 or optics_heat >= 210:  # 判断 compute_heat >= 220 or optics_heat >= 210，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if compute_theme is not None and int(compute_theme.stock_count or 0) >= 10:  # 判断 compute_theme is not None and int(compute_theme.stock_count or 0) >= 10，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if optics_cpo_theme is not None and int(optics_cpo_theme.stock_count or 0) >= 6:  # 判断 optics_cpo_theme is not None and int(optics_cpo_theme.stock_count or 0) >= 6，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if ai_apps_theme is not None and int(ai_apps_theme.stock_count or 0) >= 4 and int(ai_apps_theme.theme_heat_score or 0) >= 170:  # 判断 ai_apps_theme is not None and int(ai_apps_theme.stock_count or 0) >= 4 and int(ai_apps_theme.theme_heat_score or 0) >= 170，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    return True  # 返回当前函数的处理结果或页面要渲染的结构。


def _should_merge_oil_gas_into_chemicals_battle(  # 定义 _should_merge_oil_gas_into_chemicals_battle 函数，把这段可复用处理逻辑集中封装。
    *,
    chemicals_theme: StockThemeBoardGroupResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    oil_gas_theme: StockThemeBoardGroupResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> bool: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if chemicals_theme is None or oil_gas_theme is None:  # 判断 chemicals_theme is None or oil_gas_theme is None，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    chemicals_stock_count = int(chemicals_theme.stock_count or 0) # 设置 chemicals_stock_count，保存后续处理需要使用的值。
    oil_gas_stock_count = int(oil_gas_theme.stock_count or 0) # 设置 oil_gas_stock_count，保存后续处理需要使用的值。
    chemicals_heat = int(chemicals_theme.theme_heat_score or 0) # 设置 chemicals_heat，保存后续处理需要使用的值。
    oil_gas_heat = int(oil_gas_theme.theme_heat_score or 0) # 设置 oil_gas_heat，保存后续处理需要使用的值。
    chemicals_pure = int((chemicals_theme.member_counts or {}).get("pure_mainline", 0)) # 设置 chemicals_pure，保存后续处理需要使用的值。
    oil_gas_pure = int((oil_gas_theme.member_counts or {}).get("pure_mainline", 0)) # 设置 oil_gas_pure，保存后续处理需要使用的值。
    chemicals_board = int(chemicals_theme.max_board or 0) # 设置 chemicals_board，保存后续处理需要使用的值。
    oil_gas_board = int(oil_gas_theme.max_board or 0) # 设置 oil_gas_board，保存后续处理需要使用的值。

    if chemicals_stock_count < 6 or oil_gas_stock_count < 8:  # 判断 chemicals_stock_count < 6 or oil_gas_stock_count < 8，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if chemicals_stock_count + oil_gas_stock_count < 18:  # 判断 chemicals_stock_count + oil_gas_stock_count < 18，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if chemicals_pure < 5 or oil_gas_pure < 6:  # 判断 chemicals_pure < 5 or oil_gas_pure < 6，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if chemicals_heat < 120 or oil_gas_heat < 180:  # 判断 chemicals_heat < 120 or oil_gas_heat < 180，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if max(chemicals_board, oil_gas_board) > 2:  # 判断 max(chemicals_board, oil_gas_board) > 2，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    return True  # 返回当前函数的处理结果或页面要渲染的结构。


def _should_merge_pv_storage_into_power_battle(  # 定义 _should_merge_pv_storage_into_power_battle 函数，把这段可复用处理逻辑集中封装。
    *,
    power_theme: StockThemeBoardGroupResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    pv_storage_theme: StockThemeBoardGroupResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    compute_theme: StockThemeBoardGroupResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> bool: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if power_theme is None or pv_storage_theme is None or compute_theme is None:  # 判断 power_theme is None or pv_storage_theme is None or compute_theme is None，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    power_first = _parse_clock_minutes(str(power_theme.first_limit_time or "")) # 设置 power_first，保存后续处理需要使用的值。
    pv_first = _parse_clock_minutes(str(pv_storage_theme.first_limit_time or "")) # 设置 pv_first，保存后续处理需要使用的值。
    if power_first is None or power_first > 9 * 60 + 30:  # 判断 power_first is None or power_first > 9 * 60 + 30，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if pv_first is None or pv_first > 9 * 60 + 32:  # 判断 pv_first is None or pv_first > 9 * 60 + 32，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    power_heat = int(power_theme.theme_heat_score or 0) # 设置 power_heat，保存后续处理需要使用的值。
    power_stock_count = int(power_theme.stock_count or 0) # 设置 power_stock_count，保存后续处理需要使用的值。
    power_max_board = int(power_theme.max_board or 0) # 设置 power_max_board，保存后续处理需要使用的值。
    if power_heat < 220 or power_stock_count < 6 or power_max_board < 2:  # 判断 power_heat < 220 or power_stock_count < 6 or power_max_board < 2，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    pv_heat = int(pv_storage_theme.theme_heat_score or 0) # 设置 pv_heat，保存后续处理需要使用的值。
    pv_stock_count = int(pv_storage_theme.stock_count or 0) # 设置 pv_stock_count，保存后续处理需要使用的值。
    pv_max_board = int(pv_storage_theme.max_board or 0) # 设置 pv_max_board，保存后续处理需要使用的值。
    if pv_heat < 200 or pv_stock_count < 6:  # 判断 pv_heat < 200 or pv_stock_count < 6，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    compute_heat = int(compute_theme.theme_heat_score or 0) # 设置 compute_heat，保存后续处理需要使用的值。
    compute_stock_count = int(compute_theme.stock_count or 0) # 设置 compute_stock_count，保存后续处理需要使用的值。
    compute_max_board = int(compute_theme.max_board or 0) # 设置 compute_max_board，保存后续处理需要使用的值。
    if compute_heat < 300 or compute_stock_count < 10 or compute_max_board < 3:  # 判断 compute_heat < 300 or compute_stock_count < 10 or compute_max_board < 3，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    power_text = " ".join( # 设置 power_text，保存后续处理需要使用的值。
        [
            str(power_theme.theme_label or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            str(power_theme.catalyst_summary or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            " ".join(str(item or "") for item in list(power_theme.catalyst_tags or [])), # 调用这行代码对应的处理能力，推进当前业务流程。
        ]
    ).lower() # 调用这行代码对应的处理能力，推进当前业务流程。
    if not any(token.lower() in power_text for token in POWER_PV_MERGE_DRIVER_TOKENS):  # 判断 not any(token.lower() in power_text for token in POWER_PV_MERGE_DRIVER_TOKENS)，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    pv_text = " ".join( # 设置 pv_text，保存后续处理需要使用的值。
        [
            str(pv_storage_theme.theme_label or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            str(pv_storage_theme.catalyst_summary or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            " ".join(str(item or "") for item in list(pv_storage_theme.catalyst_tags or [])), # 调用这行代码对应的处理能力，推进当前业务流程。
        ]
    ).lower() # 调用这行代码对应的处理能力，推进当前业务流程。
    support_hits = sum(1 for token in PV_STORAGE_MERGE_SUPPORT_TOKENS if token.lower() in pv_text) # 设置 support_hits，保存后续处理需要使用的值。
    standalone_hits = sum(1 for token in PV_STORAGE_STANDALONE_TOKENS if token.lower() in pv_text) # 设置 standalone_hits，保存后续处理需要使用的值。
    if support_hits <= 0:  # 判断 support_hits <= 0，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if standalone_hits >= support_hits + 2 and pv_max_board >= 3:  # 判断 standalone_hits >= support_hits + 2 and pv_max_board >= 3，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    return True  # 返回当前函数的处理结果或页面要渲染的结构。


def _should_merge_lithium_into_pv_storage_battle(  # 定义 _should_merge_lithium_into_pv_storage_battle 函数，把这段可复用处理逻辑集中封装。
    *,
    pv_storage_theme: StockThemeBoardGroupResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    lithium_theme: StockThemeBoardGroupResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> bool: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if pv_storage_theme is None or lithium_theme is None:  # 判断 pv_storage_theme is None or lithium_theme is None，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    pv_stock_count = int(pv_storage_theme.stock_count or 0) # 设置 pv_stock_count，保存后续处理需要使用的值。
    pv_heat = int(pv_storage_theme.theme_heat_score or 0) # 设置 pv_heat，保存后续处理需要使用的值。
    lithium_stock_count = int(lithium_theme.stock_count or 0) # 设置 lithium_stock_count，保存后续处理需要使用的值。
    lithium_heat = int(lithium_theme.theme_heat_score or 0) # 设置 lithium_heat，保存后续处理需要使用的值。
    if pv_stock_count < 12 or lithium_stock_count < 8:  # 判断 pv_stock_count < 12 or lithium_stock_count < 8，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if pv_stock_count + lithium_stock_count < 28:  # 判断 pv_stock_count + lithium_stock_count < 28，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if pv_heat < 320 or lithium_heat < 300:  # 判断 pv_heat < 320 or lithium_heat < 300，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    pv_text = _theme_text_blob(pv_storage_theme) # 设置 pv_text，保存后续处理需要使用的值。
    lithium_text = _theme_text_blob(lithium_theme) # 设置 lithium_text，保存后续处理需要使用的值。
    if "太空光伏" not in pv_text:  # 判断 "太空光伏" not in pv_text，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if "光伏" not in lithium_text:  # 判断 "光伏" not in lithium_text，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    solar_tokens = LITHIUM_TO_PV_HARD_TOKENS + SPACE_SOLAR_HARD_TOKENS # 设置 solar_tokens，保存后续处理需要使用的值。
    pv_solar_count = _theme_stock_match_count( # 设置 pv_solar_count，保存后续处理需要使用的值。
        pv_storage_theme, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        reason_tokens=solar_tokens, # 设置 reason_tokens，保存后续处理需要使用的值。
        concept_tokens=PV_STORAGE_PV_CONCEPT_TOKENS, # 设置 concept_tokens，保存后续处理需要使用的值。
    )
    lithium_solar_count = _theme_stock_match_count( # 设置 lithium_solar_count，保存后续处理需要使用的值。
        lithium_theme, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        reason_tokens=solar_tokens, # 设置 reason_tokens，保存后续处理需要使用的值。
        concept_tokens=PV_STORAGE_PV_CONCEPT_TOKENS, # 设置 concept_tokens，保存后续处理需要使用的值。
    )
    lithium_hard_count = _theme_stock_match_count( # 设置 lithium_hard_count，保存后续处理需要使用的值。
        lithium_theme, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        reason_tokens=LITHIUM_BATTERY_HARD_TOKENS, # 设置 reason_tokens，保存后续处理需要使用的值。
        concept_tokens=LITHIUM_BATTERY_CONCEPT_TOKENS, # 设置 concept_tokens，保存后续处理需要使用的值。
    )
    if pv_solar_count < max(10, int(pv_stock_count * 0.65)):  # 判断 pv_solar_count < max(10, int(pv_stock_count * 0.65))，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if lithium_solar_count < max(5, lithium_stock_count // 3):  # 判断 lithium_solar_count < max(5, lithium_stock_count // 3)，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if lithium_solar_count < lithium_hard_count:  # 判断 lithium_solar_count < lithium_hard_count，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    return True  # 返回当前函数的处理结果或页面要渲染的结构。


def _should_merge_compute_into_power_battle(  # 定义 _should_merge_compute_into_power_battle 函数，把这段可复用处理逻辑集中封装。
    *,
    power_theme: StockThemeBoardGroupResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    compute_theme: StockThemeBoardGroupResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    optics_cpo_theme: StockThemeBoardGroupResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    optics_display_theme: StockThemeBoardGroupResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    openclaw_theme: StockThemeBoardGroupResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> bool: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if power_theme is None or compute_theme is None:  # 判断 power_theme is None or compute_theme is None，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if not _is_power_linked_compute_theme(compute_theme):  # 判断 not _is_power_linked_compute_theme(compute_theme)，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    compute_heat = int(compute_theme.theme_heat_score or 0) # 设置 compute_heat，保存后续处理需要使用的值。
    power_heat = int(power_theme.theme_heat_score or 0) # 设置 power_heat，保存后续处理需要使用的值。
    compute_stock_count = int(compute_theme.stock_count or 0) # 设置 compute_stock_count，保存后续处理需要使用的值。
    power_stock_count = int(power_theme.stock_count or 0) # 设置 power_stock_count，保存后续处理需要使用的值。
    compute_core_count = int(compute_theme.core_stock_count or 0) # 设置 compute_core_count，保存后续处理需要使用的值。
    power_core_count = int(power_theme.core_stock_count or 0) # 设置 power_core_count，保存后续处理需要使用的值。

    if compute_heat < 220 or power_heat < 220:  # 判断 compute_heat < 220 or power_heat < 220，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if compute_stock_count < 12 or power_stock_count < 8:  # 判断 compute_stock_count < 12 or power_stock_count < 8，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    # Only merge when the compute leg is clearly the larger infrastructure carrier.
    if compute_stock_count < power_stock_count + 4:  # 判断 compute_stock_count < power_stock_count + 4，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if compute_heat < int(power_heat * 1.08):  # 判断 compute_heat < int(power_heat * 1.08)，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if compute_core_count < power_core_count:  # 判断 compute_core_count < power_core_count，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    optics_cpo_heat = int(optics_cpo_theme.theme_heat_score or 0) if optics_cpo_theme else 0 # 设置 optics_cpo_heat，保存后续处理需要使用的值。
    optics_cpo_count = int(optics_cpo_theme.stock_count or 0) if optics_cpo_theme else 0 # 设置 optics_cpo_count，保存后续处理需要使用的值。
    optics_display_heat = int(optics_display_theme.theme_heat_score or 0) if optics_display_theme else 0 # 设置 optics_display_heat，保存后续处理需要使用的值。
    optics_display_count = int(optics_display_theme.stock_count or 0) if optics_display_theme else 0 # 设置 optics_display_count，保存后续处理需要使用的值。
    openclaw_heat = int(openclaw_theme.theme_heat_score or 0) if openclaw_theme else 0 # 设置 openclaw_heat，保存后续处理需要使用的值。
    openclaw_count = int(openclaw_theme.stock_count or 0) if openclaw_theme else 0 # 设置 openclaw_count，保存后续处理需要使用的值。

    # A formed OpenClaw/CPO side line means the market is already seeing a parallel technology battlefield.
    if openclaw_count >= 3 and openclaw_heat >= max(90, int(compute_heat * 0.28)):  # 判断 openclaw_count >= 3 and openclaw_heat >= max(90, int(compute_heat * 0.28))，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if optics_cpo_count >= 4 and optics_cpo_heat >= int(compute_heat * 0.52):  # 判断 optics_cpo_count >= 4 and optics_cpo_heat >= int(compute_heat * 0.52)，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if optics_display_count >= 3 and optics_display_heat >= int(compute_heat * 0.4):  # 判断 optics_display_count >= 3 and optics_display_heat >= int(compute_heat * 0.4)，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。

    return True  # 返回当前函数的处理结果或页面要渲染的结构。


def _theme_sort_key_for_battle(theme: StockThemeBoardGroupResponse, *, battle_key: str) -> tuple[float, int, int, str]:  # 定义 _theme_sort_key_for_battle 函数，把这段可复用处理逻辑集中封装。
    heat = float(theme.theme_heat_score or 0) # 设置 heat，保存后续处理需要使用的值。
    if battle_key == "power_grid" and str(theme.theme_key or "") == "power_grid":  # 判断 battle_key == "power_grid" and str(theme.theme_key or "") == "power_grid"，决定是否进入这个处理分支。
        heat += 18.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if battle_key == "chemicals" and str(theme.theme_key or "") == "chemicals":  # 判断 battle_key == "chemicals" and str(theme.theme_key or "") == "chemicals"，决定是否进入这个处理分支。
        heat += 42.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return (-heat, -int(theme.max_board or 0), -int(theme.stock_count or 0), str(theme.first_limit_time or "99:99"))  # 返回当前函数的处理结果或页面要渲染的结构。


def _battle_attention_score(themes: list[StockThemeBoardGroupResponse]) -> int:  # 定义 _battle_attention_score 函数，把这段可复用处理逻辑集中封装。
    if not themes:  # 判断 not themes，决定是否进入这个处理分支。
        return 0  # 返回当前函数的处理结果或页面要渲染的结构。
    total_heat = sum(int(theme.theme_heat_score or 0) for theme in themes) # 设置 total_heat，保存后续处理需要使用的值。
    lead_heat = int(themes[0].theme_heat_score or 0) # 设置 lead_heat，保存后续处理需要使用的值。
    total_stocks = sum(int(theme.stock_count or 0) for theme in themes) # 设置 total_stocks，保存后续处理需要使用的值。
    linked_stocks = sum(int((theme.member_counts or {}).get("linked", 0)) for theme in themes) # 设置 linked_stocks，保存后续处理需要使用的值。
    family_stock_counts: dict[str, int] = defaultdict(int) # 调用这行代码对应的处理能力，推进当前业务流程。
    for theme in themes:  # 遍历数据集合，逐项执行同一套处理逻辑。
        family_stock_counts[_battle_semantic_family(theme)] += int(theme.stock_count or 0) # 调用这行代码对应的处理能力，推进当前业务流程。
    dominant_family_share = (max(family_stock_counts.values()) / max(1, total_stocks)) if family_stock_counts else 0.0 # 设置 dominant_family_share，保存后续处理需要使用的值。
    consistent_family_cluster = len(themes) > 1 and dominant_family_share >= 0.82 and linked_stocks >= max(3, total_stocks // 4) # 设置 consistent_family_cluster，保存后续处理需要使用的值。
    linked_weight = 0.72 if consistent_family_cluster else 0.45 # 设置 linked_weight，保存后续处理需要使用的值。
    weighted_breadth = 0.0 # 设置 weighted_breadth，保存后续处理需要使用的值。
    for theme in themes:  # 遍历数据集合，逐项执行同一套处理逻辑。
        counts = theme.member_counts or {} # 设置 counts，保存后续处理需要使用的值。
        weighted_breadth += ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            int(counts.get("pure_mainline", 0)) # 调用这行代码对应的处理能力，推进当前业务流程。
            + int(counts.get("linked", 0)) * linked_weight # 调用这行代码对应的处理能力，推进当前业务流程。
            + int(counts.get("event", 0)) * 0.15 # 调用这行代码对应的处理能力，推进当前业务流程。
        )
    core_count = sum(int(theme.core_stock_count or 0) for theme in themes) # 设置 core_count，保存后续处理需要使用的值。
    max_board = max((int(theme.max_board or 0) for theme in themes), default=0) # 设置 max_board，保存后续处理需要使用的值。
    breadth = min(weighted_breadth, 28) # 设置 breadth，保存后续处理需要使用的值。
    tail_heat = max(0, total_heat - lead_heat) # 设置 tail_heat，保存后续处理需要使用的值。
    score = ( # 设置 score，保存后续处理需要使用的值。
        lead_heat * 0.15 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + tail_heat * 0.07 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + breadth * 1.8 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + core_count * 4.2 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + max_board * 4.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    if consistent_family_cluster:  # 判断 consistent_family_cluster，决定是否进入这个处理分支。
        score += 6.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return _clamp_score(score)  # 返回当前函数的处理结果或页面要渲染的结构。

def _battle_cohesion_score(themes: list[StockThemeBoardGroupResponse]) -> int:  # 定义 _battle_cohesion_score 函数，把这段可复用处理逻辑集中封装。
    if not themes:  # 判断 not themes，决定是否进入这个处理分支。
        return 0  # 返回当前函数的处理结果或页面要渲染的结构。
    total_stocks = sum(int(theme.stock_count or 0) for theme in themes) # 设置 total_stocks，保存后续处理需要使用的值。
    pure_stocks = sum(int((theme.member_counts or {}).get("pure_mainline", 0)) for theme in themes) # 设置 pure_stocks，保存后续处理需要使用的值。
    linked_stocks = sum(int((theme.member_counts or {}).get("linked", 0)) for theme in themes) # 设置 linked_stocks，保存后续处理需要使用的值。
    event_stocks = sum(int((theme.member_counts or {}).get("event", 0)) for theme in themes) # 设置 event_stocks，保存后续处理需要使用的值。
    total_heat = sum(int(theme.theme_heat_score or 0) for theme in themes) # 设置 total_heat，保存后续处理需要使用的值。
    lead_heat = int(themes[0].theme_heat_score or 0) # 设置 lead_heat，保存后续处理需要使用的值。
    pure_ratio = pure_stocks / max(1, total_stocks) # 设置 pure_ratio，保存后续处理需要使用的值。
    linked_ratio = linked_stocks / max(1, total_stocks) # 设置 linked_ratio，保存后续处理需要使用的值。
    event_ratio = event_stocks / max(1, total_stocks) # 设置 event_ratio，保存后续处理需要使用的值。
    lead_share = lead_heat / max(1, total_heat) # 设置 lead_share，保存后续处理需要使用的值。
    theme_count = len(themes) # 设置 theme_count，保存后续处理需要使用的值。
    family_stock_counts: dict[str, int] = defaultdict(int) # 调用这行代码对应的处理能力，推进当前业务流程。
    semantic_families: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for theme in themes:  # 遍历数据集合，逐项执行同一套处理逻辑。
        family = _battle_semantic_family(theme) # 设置 family，保存后续处理需要使用的值。
        semantic_families.add(family) # 调用这行代码对应的处理能力，推进当前业务流程。
        family_stock_counts[family] += int(theme.stock_count or 0) # 调用这行代码对应的处理能力，推进当前业务流程。
    dominant_family_share = (max(family_stock_counts.values()) / max(1, total_stocks)) if family_stock_counts else 0.0 # 设置 dominant_family_share，保存后续处理需要使用的值。
    consistent_family_cluster = theme_count > 1 and dominant_family_share >= 0.82 # 设置 consistent_family_cluster，保存后续处理需要使用的值。
    effective_pure_ratio = pure_ratio # 设置 effective_pure_ratio，保存后续处理需要使用的值。
    effective_linked_ratio = linked_ratio # 设置 effective_linked_ratio，保存后续处理需要使用的值。
    if consistent_family_cluster and linked_stocks >= max(3, total_stocks // 4):  # 判断 consistent_family_cluster and linked_stocks >= max(3, total_stocks // 4)，决定是否进入这个处理分支。
        effective_pure_ratio = min(1.0, pure_ratio + linked_ratio * 0.55) # 设置 effective_pure_ratio，保存后续处理需要使用的值。
        effective_linked_ratio = linked_ratio * 0.42 # 设置 effective_linked_ratio，保存后续处理需要使用的值。
    family_penalty = max(0, len(semantic_families) - 1) * 12 # 设置 family_penalty，保存后续处理需要使用的值。
    if len({family for family in semantic_families if family in {"optics_display", "optics_cpo", "compute_infra", "ai_story"}}) >= 2:  # 判断 len({family for family in semantic_families if family in {"optics_display", "optics_cpo", "compute_infra", "ai_story"}}) >= 2，决定是否进入这个处理分支。
        family_penalty += 6 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    score = ( # 设置 score，保存后续处理需要使用的值。
        effective_pure_ratio * 50 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + lead_share * 18 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + max(0, 18 - (theme_count - 1) * 5) # 调用这行代码对应的处理能力，推进当前业务流程。
        + max(0, 18 - effective_linked_ratio * 26 - event_ratio * 36) # 调用这行代码对应的处理能力，推进当前业务流程。
        - family_penalty # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    if consistent_family_cluster:  # 判断 consistent_family_cluster，决定是否进入这个处理分支。
        score += 6 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return _clamp_score(score)  # 返回当前函数的处理结果或页面要渲染的结构。


GENERIC_BATTLE_PENALTY: dict[str, float] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "industrial_equipment": 24.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "consumer_retail": 11.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "china_assets": 11.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "transport_logistics": 10.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "utilities": 9.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
}


def _battle_generic_bucket_penalty(battle: StockThemeBattleResponse) -> float:  # 定义 _battle_generic_bucket_penalty 函数，把这段可复用处理逻辑集中封装。
    battle_key = str(battle.battle_key or "") # 设置 battle_key，保存后续处理需要使用的值。
    base = GENERIC_BATTLE_PENALTY.get(battle_key) # 设置 base，保存后续处理需要使用的值。
    if not base:  # 判断 not base，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
    leg_count = len(list(battle.diffusion_legs or [])) + len(list(battle.parallel_legs or [])) # 设置 leg_count，保存后续处理需要使用的值。
    if leg_count > 0:  # 判断 leg_count > 0，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
    total_stock_count = int(battle.total_stock_count or 0) # 设置 total_stock_count，保存后续处理需要使用的值。
    max_board = int(battle.max_board or 0) # 设置 max_board，保存后续处理需要使用的值。
    scale = 1.0 - max(0, total_stock_count - 2) * 0.06 - max(0, max_board - 1) * 0.05 # 设置 scale，保存后续处理需要使用的值。
    scale = max(0.48, scale) # 设置 scale，保存后续处理需要使用的值。
    return base * scale  # 返回当前函数的处理结果或页面要渲染的结构。


def _battle_small_island_penalty(battle: StockThemeBattleResponse) -> float:  # 定义 _battle_small_island_penalty 函数，把这段可复用处理逻辑集中封装。
    leg_count = len(list(battle.diffusion_legs or [])) + len(list(battle.parallel_legs or [])) # 设置 leg_count，保存后续处理需要使用的值。
    if leg_count > 0 or int(battle.theme_count or 0) > 1:  # 判断 leg_count > 0 or int(battle.theme_count or 0) > 1，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
    total_stock_count = int(battle.total_stock_count or 0) # 设置 total_stock_count，保存后续处理需要使用的值。
    if total_stock_count > 4 or int(battle.attention_score or 0) >= 80:  # 判断 total_stock_count > 4 or int(battle.attention_score or 0) >= 80，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
    max_board = int(battle.max_board or 0) # 设置 max_board，保存后续处理需要使用的值。
    base = 7.5 if total_stock_count >= 4 else 12.0 # 设置 base，保存后续处理需要使用的值。
    penalty = base - max_board * 1.0 + max(0, 3 - total_stock_count) * 0.8 # 设置 penalty，保存后续处理需要使用的值。
    return max(0.0, penalty)  # 返回当前函数的处理结果或页面要渲染的结构。


def _battle_generic_story_penalty(battle: StockThemeBattleResponse) -> float:  # 定义 _battle_generic_story_penalty 函数，把这段可复用处理逻辑集中封装。
    battle_key = str(battle.battle_key or "") # 设置 battle_key，保存后续处理需要使用的值。
    if battle_key not in {"industrial_equipment", "consumer_retail"}:  # 判断 battle_key not in {"industrial_equipment", "consumer_retail"}，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
    if len(list(battle.diffusion_legs or [])) + len(list(battle.parallel_legs or [])) > 0:  # 判断 len(list(battle.diffusion_legs or [])) + len(list(battle.parallel_legs or [])) > 0，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。

    text = " ".join( # 设置 text，保存后续处理需要使用的值。
        part # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for part in (  # 遍历数据集合，逐项执行同一套处理逻辑。
            str(battle.summary_sentence or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            str(battle.lead_summary or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            str(battle.lead_leg.catalyst_summary or "") if battle.lead_leg is not None else "", # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        if part  # 判断 part，决定是否进入这个处理分支。
    )
    generic_tokens = ( # 设置 generic_tokens，保存后续处理需要使用的值。
        "通用设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "专用设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "设备更新", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "装备制造", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "零售", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "商贸", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "家居", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "消费", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    specific_tokens = ( # 设置 specific_tokens，保存后续处理需要使用的值。
        "机器人", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "工业母机", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "机床", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "低空", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "航天", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "电网", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "光伏", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "储能", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "算力", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "数据中心", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "油气", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "化工", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "AI", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "OpenClaw", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "CPO", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "光通信", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "锂电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "氢能", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    generic_hits = sum(1 for token in generic_tokens if token in text) # 设置 generic_hits，保存后续处理需要使用的值。
    specific_hits = sum(1 for token in specific_tokens if token in text) # 设置 specific_hits，保存后续处理需要使用的值。
    if generic_hits <= 0 or specific_hits > 0:  # 判断 generic_hits <= 0 or specific_hits > 0，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。

    total_stock_count = int(battle.total_stock_count or 0) # 设置 total_stock_count，保存后续处理需要使用的值。
    base = 10.0 if battle_key == "industrial_equipment" else 7.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if total_stock_count >= 6:  # 判断 total_stock_count >= 6，决定是否进入这个处理分支。
        base += 2.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if int(battle.max_board or 0) >= 3:  # 判断 int(battle.max_board or 0) >= 3，决定是否进入这个处理分支。
        base -= 1.5 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return max(0.0, base + min(4.0, (generic_hits - 1) * 1.5))  # 返回当前函数的处理结果或页面要渲染的结构。


def _battle_story_diffusion_bonus(battle: StockThemeBattleResponse) -> float:  # 定义 _battle_story_diffusion_bonus 函数，把这段可复用处理逻辑集中封装。
    if str(battle.primary_lens or "") != "叙事入口":  # 判断 str(battle.primary_lens or "") != "叙事入口"，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
    diffusion_count = len(list(battle.diffusion_legs or [])) # 设置 diffusion_count，保存后续处理需要使用的值。
    if diffusion_count <= 0 or int(battle.total_stock_count or 0) < 4:  # 判断 diffusion_count <= 0 or int(battle.total_stock_count or 0) < 4，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
    bonus = 6.0 + diffusion_count * 2.0 # 设置 bonus，保存后续处理需要使用的值。
    if battle.lead_leg is not None and str(battle.lead_leg.leg_label or "") != str(battle.battle_label or ""):  # 判断 battle.lead_leg is not None and str(battle.lead_leg.leg_label or "") != str(battle.battle_label or "")，决定是否进入这个处理分支。
        bonus += 3.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return min(14.0, bonus)  # 返回当前函数的处理结果或页面要渲染的结构。


def _battle_ranking_score(battle: StockThemeBattleResponse) -> float:  # 定义 _battle_ranking_score 函数，把这段可复用处理逻辑集中封装。
    battle_key = str(battle.battle_key or "") # 设置 battle_key，保存后续处理需要使用的值。
    theme_count = int(battle.theme_count or 0) # 设置 theme_count，保存后续处理需要使用的值。
    total_stock_count = int(battle.total_stock_count or 0) # 设置 total_stock_count，保存后续处理需要使用的值。
    pure_stock_count = int(battle.pure_stock_count or 0) # 设置 pure_stock_count，保存后续处理需要使用的值。
    lead_leg = battle.lead_leg # 设置 lead_leg，保存后续处理需要使用的值。
    parallel_leg_labels = {str(leg.leg_label or "") for leg in list(battle.parallel_legs or [])} # 设置 parallel_leg_labels，保存后续处理需要使用的值。
    diffusion_leg_labels = {str(leg.leg_label or "") for leg in list(battle.diffusion_legs or [])} # 设置 diffusion_leg_labels，保存后续处理需要使用的值。
    lead_ratio = 0.0 # 设置 lead_ratio，保存后续处理需要使用的值。
    if lead_leg is not None:  # 判断 lead_leg is not None，决定是否进入这个处理分支。
        lead_ratio = int(lead_leg.stock_count or 0) / max(1, total_stock_count) # 设置 lead_ratio，保存后续处理需要使用的值。
    theme_count_penalty = max(0, theme_count - 1) * max(0.6, 3.2 - lead_ratio * 3.0) # 设置 theme_count_penalty，保存后续处理需要使用的值。
    pure_bonus = min(10.0, pure_stock_count * 0.85) # 设置 pure_bonus，保存后续处理需要使用的值。
    breadth_bonus = min(14.0, total_stock_count * 0.45) # 设置 breadth_bonus，保存后续处理需要使用的值。
    board_bonus = int(battle.max_board or 0) * 2.2 # 设置 board_bonus，保存后续处理需要使用的值。
    dominance_bonus = max(0.0, lead_ratio - 0.45) * 18.0 # 设置 dominance_bonus，保存后续处理需要使用的值。
    attention_object_bonus = 3.0 if int(battle.attention_score or 0) >= 95 and total_stock_count >= 18 and lead_ratio >= 0.75 else 0.0 # 设置 attention_object_bonus，保存后续处理需要使用的值。
    low_board_sprawl_penalty = 0.0 # 设置 low_board_sprawl_penalty，保存后续处理需要使用的值。
    if (  # 判断 (，决定是否进入这个处理分支。
        int(battle.max_board or 0) <= 1 # 调用这行代码对应的处理能力，推进当前业务流程。
        and total_stock_count >= 6 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and pure_stock_count >= max(5, int(total_stock_count * 0.75)) # 调用这行代码对应的处理能力，推进当前业务流程。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        low_board_sprawl_penalty = 8.0 + min(6.0, (total_stock_count - 5) * 0.6) # 设置 low_board_sprawl_penalty，保存后续处理需要使用的值。
    surface_linkage_penalty = 0.0 # 设置 surface_linkage_penalty，保存后续处理需要使用的值。
    if str(battle.aggregation_mode or "") == "表层联动" and int(battle.cohesion_score or 0) < 45:  # 判断 str(battle.aggregation_mode or "") == "表层联动" and int(battle.cohesion_score or 0) < 45，决定是否进入这个处理分支。
        surface_linkage_penalty = 8.0 # 设置 surface_linkage_penalty，保存后续处理需要使用的值。
    small_surface_object_penalty = 0.0 # 设置 small_surface_object_penalty，保存后续处理需要使用的值。
    if (  # 判断 (，决定是否进入这个处理分支。
        str(battle.aggregation_mode or "") == "表层联动" # 调用这行代码对应的处理能力，推进当前业务流程。
        and theme_count >= 3 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and total_stock_count <= 12 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and pure_stock_count >= max(6, int(total_stock_count * 0.75)) # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(battle.cohesion_score or 0) < 58 # 调用这行代码对应的处理能力，推进当前业务流程。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        small_surface_object_penalty = 5.5 + min(3.0, (theme_count - 2) * 1.5) # 设置 small_surface_object_penalty，保存后续处理需要使用的值。
    leg_count = len(list(battle.diffusion_legs or [])) + len(list(battle.parallel_legs or [])) # 设置 leg_count，保存后续处理需要使用的值。
    multi_leg_bonus = 0.0 # 设置 multi_leg_bonus，保存后续处理需要使用的值。
    fragmented_object = ( # 设置 fragmented_object，保存后续处理需要使用的值。
        int(battle.max_board or 0) <= 2 # 调用这行代码对应的处理能力，推进当前业务流程。
        or int(battle.cohesion_score or 0) < 20 # 调用这行代码对应的处理能力，推进当前业务流程。
        or pure_stock_count < int(total_stock_count * 0.82) # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    if leg_count >= 2 and fragmented_object:  # 判断 leg_count >= 2 and fragmented_object，决定是否进入这个处理分支。
        multi_leg_bonus = min(18.0, leg_count * 4.5 + max(0, total_stock_count - 6) * 0.7) # 设置 multi_leg_bonus，保存后续处理需要使用的值。
        if int(battle.attention_score or 0) >= 85:  # 判断 int(battle.attention_score or 0) >= 85，决定是否进入这个处理分支。
            multi_leg_bonus += 4.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if str(battle.aggregation_mode or "") == "表层联动":  # 判断 str(battle.aggregation_mode or "") == "表层联动"，决定是否进入这个处理分支。
            multi_leg_bonus += 2.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    coherent_leg_bonus = 0.0 # 设置 coherent_leg_bonus，保存后续处理需要使用的值。
    if (  # 判断 (，决定是否进入这个处理分支。
        leg_count >= 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and total_stock_count >= 10 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and pure_stock_count >= int(total_stock_count * 0.8) # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(battle.attention_score or 0) >= 90 # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(battle.cohesion_score or 0) >= 70 # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(battle.max_board or 0) >= 3 # 调用这行代码对应的处理能力，推进当前业务流程。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        coherent_leg_bonus = 2.0 + min(4.0, leg_count * 1.4 + max(0, theme_count - 1) * 0.7) # 设置 coherent_leg_bonus，保存后续处理需要使用的值。
    broad_carrier_bonus = 0.0 # 设置 broad_carrier_bonus，保存后续处理需要使用的值。
    if (  # 判断 (，决定是否进入这个处理分支。
        leg_count >= 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and theme_count <= 2 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and total_stock_count >= 18 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and pure_stock_count >= int(total_stock_count * 0.85) # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(battle.max_board or 0) >= 2 # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(battle.cohesion_score or 0) >= 65 # 调用这行代码对应的处理能力，推进当前业务流程。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        broad_carrier_bonus = 4.0 + min(6.0, (total_stock_count - 18) * 0.35) # 设置 broad_carrier_bonus，保存后续处理需要使用的值。
        if 0.48 <= lead_ratio <= 0.76:  # 判断 0.48 <= lead_ratio <= 0.76，决定是否进入这个处理分支。
            broad_carrier_bonus += 3.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if battle_key == "power_grid" and "光伏储能" in parallel_leg_labels and int(battle.attention_score or 0) >= 95:  # 判断 battle_key == "power_grid" and "光伏储能" in parallel_leg_labels and int(battle.attention_score or 0) >= 95，决定是否进入这个处理分支。
            broad_carrier_bonus += 9.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    narrow_power_object_penalty = 0.0 # 设置 narrow_power_object_penalty，保存后续处理需要使用的值。
    if (  # 判断 (，决定是否进入这个处理分支。
        battle_key == "power_grid" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and leg_count == 0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and total_stock_count <= 8 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and int(battle.max_board or 0) <= 2 # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(battle.attention_score or 0) < 75 # 调用这行代码对应的处理能力，推进当前业务流程。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        narrow_power_object_penalty = 2.4 + max(0, 8 - total_stock_count) * 0.45 # 设置 narrow_power_object_penalty，保存后续处理需要使用的值。
    narrative_bonus = 0.0 # 设置 narrative_bonus，保存后续处理需要使用的值。
    narrative_text = " ".join( # 设置 narrative_text，保存后续处理需要使用的值。
        part # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for part in (  # 遍历数据集合，逐项执行同一套处理逻辑。
            str(battle.summary_sentence or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            str(battle.lead_summary or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            str(lead_leg.catalyst_summary or "") if lead_leg is not None else "", # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        if part  # 判断 part，决定是否进入这个处理分支。
    )
    if any(token in narrative_text for token in ("集体爆发", "午后直线涨停", "价格出现实质性上涨", "涨价")):  # 判断 any(token in narrative_text for token in ("集体爆发", "午后直线涨停", "价格出现实质性上涨", "涨价"))，决定是否进入这个处理分支。
        narrative_bonus += 12.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if any(token in narrative_text for token in ("工作报告", "首次写入", "需求暴涨", "景气度向好")):  # 判断 any(token in narrative_text for token in ("工作报告", "首次写入", "需求暴涨", "景气度向好"))，决定是否进入这个处理分支。
        narrative_bonus += 4.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    aerospace_frontier_bonus = 0.0 # 设置 aerospace_frontier_bonus，保存后续处理需要使用的值。
    if (  # 判断 (，决定是否进入这个处理分支。
        battle_key == "aerospace" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and total_stock_count >= 12 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and pure_stock_count >= int(total_stock_count * 0.8) # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(battle.attention_score or 0) >= 95 # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(battle.cohesion_score or 0) >= 90 # 调用这行代码对应的处理能力，推进当前业务流程。
        and any(token in narrative_text for token in ("商业航天", "卫星", "低空")) # 调用这行代码对应的处理能力，推进当前业务流程。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        aerospace_frontier_bonus = 14.0 + min(8.0, (total_stock_count - 12) * 1.5) # 设置 aerospace_frontier_bonus，保存后续处理需要使用的值。
        if int(battle.max_board or 0) <= 1:  # 判断 int(battle.max_board or 0) <= 1，决定是否进入这个处理分支。
            aerospace_frontier_bonus += 3.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    space_solar_family_bonus = 0.0 # 设置 space_solar_family_bonus，保存后续处理需要使用的值。
    if (  # 判断 (，决定是否进入这个处理分支。
        battle_key == "pv_storage" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and "锂电" in (parallel_leg_labels | diffusion_leg_labels) # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and total_stock_count >= 28 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and pure_stock_count >= int(total_stock_count * 0.88) # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(battle.attention_score or 0) >= 95 # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(battle.cohesion_score or 0) >= 90 # 调用这行代码对应的处理能力，推进当前业务流程。
        and "太空光伏" in narrative_text # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        space_solar_family_bonus = 16.0 + min(10.0, (total_stock_count - 28) * 1.8) # 设置 space_solar_family_bonus，保存后续处理需要使用的值。
        if int(battle.max_board or 0) <= 1:  # 判断 int(battle.max_board or 0) <= 1，决定是否进入这个处理分支。
            space_solar_family_bonus += 18.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    liquor_breadth_bonus = 0.0 # 设置 liquor_breadth_bonus，保存后续处理需要使用的值。
    if (  # 判断 (，决定是否进入这个处理分支。
        battle_key == "liquor" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and total_stock_count >= 16 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and pure_stock_count >= int(total_stock_count * 0.9) # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(battle.max_board or 0) <= 1 # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(battle.attention_score or 0) >= 80 # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(battle.cohesion_score or 0) >= 95 # 调用这行代码对应的处理能力，推进当前业务流程。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        liquor_breadth_bonus = 18.0 + min(6.0, (total_stock_count - 16) * 1.2) # 设置 liquor_breadth_bonus，保存后续处理需要使用的值。
    wind_breadth_bonus = 0.0 # 设置 wind_breadth_bonus，保存后续处理需要使用的值。
    if (  # 判断 (，决定是否进入这个处理分支。
        battle_key == "wind_power" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and total_stock_count >= 5 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and pure_stock_count >= max(4, int(total_stock_count * 0.8)) # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(battle.cohesion_score or 0) >= 90 # 调用这行代码对应的处理能力，推进当前业务流程。
        and lead_leg is not None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        lead_text = " ".join( # 设置 lead_text，保存后续处理需要使用的值。
            part # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for part in (  # 遍历数据集合，逐项执行同一套处理逻辑。
                str(lead_leg.leg_label or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                str(lead_leg.catalyst_summary or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                " ".join(str(item or "") for item in list(lead_leg.theme_keys or [])), # 调用这行代码对应的处理能力，推进当前业务流程。
            )
            if part  # 判断 part，决定是否进入这个处理分支。
        ).lower() # 调用这行代码对应的处理能力，推进当前业务流程。
        if any(token in lead_text for token in ("风电设备", "海上风电", "风机", "塔筒")):  # 判断 any(token in lead_text for token in ("风电设备", "海上风电", "风机", "塔筒"))，决定是否进入这个处理分支。
            wind_breadth_bonus = 10.0 + min(4.0, (total_stock_count - 5) * 1.1) # 设置 wind_breadth_bonus，保存后续处理需要使用的值。
            if int(battle.max_board or 0) >= 2:  # 判断 int(battle.max_board or 0) >= 2，决定是否进入这个处理分支。
                wind_breadth_bonus += 2.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    narrow_metals_island_penalty = 0.0 # 设置 narrow_metals_island_penalty，保存后续处理需要使用的值。
    if (  # 判断 (，决定是否进入这个处理分支。
        battle_key == "metals" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and total_stock_count <= 12 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and pure_stock_count >= max(8, int(total_stock_count * 0.85)) # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(battle.max_board or 0) >= 6 # 调用这行代码对应的处理能力，推进当前业务流程。
        and theme_count <= 2 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and leg_count <= 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        narrow_metals_island_penalty = 20.0 + min(4.0, max(0, int(battle.max_board or 0) - 6) * 2.0) # 设置 narrow_metals_island_penalty，保存后续处理需要使用的值。
    narrow_generic_industrial_penalty = 0.0 # 设置 narrow_generic_industrial_penalty，保存后续处理需要使用的值。
    if (  # 判断 (，决定是否进入这个处理分支。
        battle_key == "industrial_equipment" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and theme_count == 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and total_stock_count <= 8 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and lead_leg is not None # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and int(battle.attention_score or 0) >= 90 # 调用这行代码对应的处理能力，推进当前业务流程。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        lead_text = " ".join( # 设置 lead_text，保存后续处理需要使用的值。
            part # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for part in (  # 遍历数据集合，逐项执行同一套处理逻辑。
                str(lead_leg.leg_label or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                str(lead_leg.catalyst_summary or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                str(battle.summary_sentence or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            )
            if part  # 判断 part，决定是否进入这个处理分支。
        ).lower() # 调用这行代码对应的处理能力，推进当前业务流程。
        generic_hits = sum(1 for token in ("通用设备", "专用设备", "工业母机", "机床", "数控") if token in lead_text) # 设置 generic_hits，保存后续处理需要使用的值。
        specific_hits = sum( # 设置 specific_hits，保存后续处理需要使用的值。
            1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for token in ("风电", "机器人", "低空", "航天", "军工", "光伏", "电力", "算力", "化工", "医药", "半导体")  # 遍历数据集合，逐项执行同一套处理逻辑。
            if token in lead_text  # 判断 token in lead_text，决定是否进入这个处理分支。
        )
        if generic_hits >= 2 and specific_hits == 0:  # 判断 generic_hits >= 2 and specific_hits == 0，决定是否进入这个处理分支。
            narrow_generic_industrial_penalty = 18.0 + max(0, total_stock_count - 4) * 0.8 # 设置 narrow_generic_industrial_penalty，保存后续处理需要使用的值。
    generic_bucket_penalty = _battle_generic_bucket_penalty(battle) # 设置 generic_bucket_penalty，保存后续处理需要使用的值。
    small_island_penalty = _battle_small_island_penalty(battle) # 设置 small_island_penalty，保存后续处理需要使用的值。
    generic_story_penalty = _battle_generic_story_penalty(battle) # 设置 generic_story_penalty，保存后续处理需要使用的值。
    story_diffusion_bonus = _battle_story_diffusion_bonus(battle) # 设置 story_diffusion_bonus，保存后续处理需要使用的值。
    return (  # 返回当前函数的处理结果或页面要渲染的结构。
        int(battle.attention_score or 0) * 0.56 # 调用这行代码对应的处理能力，推进当前业务流程。
        + int(battle.cohesion_score or 0) * 0.24 # 调用这行代码对应的处理能力，推进当前业务流程。
        + pure_bonus # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + breadth_bonus # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + board_bonus # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + dominance_bonus # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + attention_object_bonus # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + multi_leg_bonus # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + coherent_leg_bonus # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + broad_carrier_bonus # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + narrative_bonus # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + aerospace_frontier_bonus # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + space_solar_family_bonus # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + liquor_breadth_bonus # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + wind_breadth_bonus # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + story_diffusion_bonus # 执行当前语句，完成该位置对应的数据处理或流程控制。
        - theme_count_penalty # 执行当前语句，完成该位置对应的数据处理或流程控制。
        - low_board_sprawl_penalty # 执行当前语句，完成该位置对应的数据处理或流程控制。
        - surface_linkage_penalty # 执行当前语句，完成该位置对应的数据处理或流程控制。
        - small_surface_object_penalty # 执行当前语句，完成该位置对应的数据处理或流程控制。
        - narrow_power_object_penalty # 执行当前语句，完成该位置对应的数据处理或流程控制。
        - narrow_metals_island_penalty # 执行当前语句，完成该位置对应的数据处理或流程控制。
        - narrow_generic_industrial_penalty # 执行当前语句，完成该位置对应的数据处理或流程控制。
        - generic_bucket_penalty # 执行当前语句，完成该位置对应的数据处理或流程控制。
        - small_island_penalty # 执行当前语句，完成该位置对应的数据处理或流程控制。
        - generic_story_penalty # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

def _battle_aggregation_mode(  # 定义 _battle_aggregation_mode 函数，把这段可复用处理逻辑集中封装。
    themes: list[StockThemeBoardGroupResponse], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    attention_score: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    cohesion_score: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    diffusion_count: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    parallel_count: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if len(themes) <= 1:  # 判断 len(themes) <= 1，决定是否进入这个处理分支。
        return "叙事收敛"  # 返回当前函数的处理结果或页面要渲染的结构。
    if attention_score >= 70 and cohesion_score < 60 and len(themes) >= 3:  # 判断 attention_score >= 70 and cohesion_score < 60 and len(themes) >= 3，决定是否进入这个处理分支。
        return "表层联动"  # 返回当前函数的处理结果或页面要渲染的结构。
    if diffusion_count >= 1 or parallel_count >= 1:  # 判断 diffusion_count >= 1 or parallel_count >= 1，决定是否进入这个处理分支。
        return "扩散路径"  # 返回当前函数的处理结果或页面要渲染的结构。
    if cohesion_score >= 72:  # 判断 cohesion_score >= 72，决定是否进入这个处理分支。
        return "叙事收敛"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "不上卷"  # 返回当前函数的处理结果或页面要渲染的结构。

def _battle_summary_sentence(  # 定义 _battle_summary_sentence 函数，把这段可复用处理逻辑集中封装。
    battle_label: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    lead_leg: StockThemeBattleLegResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    diffusion_legs: list[StockThemeBattleLegResponse], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    parallel_legs: list[StockThemeBattleLegResponse], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if lead_leg is None:  # 判断 lead_leg is None，决定是否进入这个处理分支。
        return f"{battle_label}暂未形成清晰主攻段"  # 返回当前函数的处理结果或页面要渲染的结构。
    if str(lead_leg.leg_label or "") == battle_label:  # 判断 str(lead_leg.leg_label or "") == battle_label，决定是否进入这个处理分支。
        parts = [f"{battle_label}成为主攻段"] # 设置 parts，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        parts = [f"{battle_label}由 {lead_leg.leg_label} 主攻"] # 设置 parts，保存后续处理需要使用的值。
    if diffusion_legs:  # 判断 diffusion_legs，决定是否进入这个处理分支。
        parts.append("扩散至 " + " / ".join(item.leg_label for item in diffusion_legs[:3])) # 调用这行代码对应的处理能力，推进当前业务流程。
    if parallel_legs:  # 判断 parallel_legs，决定是否进入这个处理分支。
        parts.append("平行线 " + " / ".join(item.leg_label for item in parallel_legs[:2])) # 调用这行代码对应的处理能力，推进当前业务流程。
    return "，".join(parts)  # 返回当前函数的处理结果或页面要渲染的结构。


def _battle_display_label(  # 定义 _battle_display_label 函数，把这段可复用处理逻辑集中封装。
    battle_key: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    current_label: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    lead_leg: StockThemeBattleLegResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    diffusion_legs: list[StockThemeBattleLegResponse], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    parallel_legs: list[StockThemeBattleLegResponse], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    battle = BATTLE_RULES.get(battle_key) # 设置 battle，保存后续处理需要使用的值。
    default_label = str((battle or {}).get("label") or current_label or battle_key) # 设置 default_label，保存后续处理需要使用的值。
    leg_labels = {str(item.leg_label or "") for item in [lead_leg, *diffusion_legs, *parallel_legs] if item is not None} # 设置 leg_labels，保存后续处理需要使用的值。
    catalyst_text = " ".join( # 设置 catalyst_text，保存后续处理需要使用的值。
        str(item.catalyst_summary or "") # 调用这行代码对应的处理能力，推进当前业务流程。
        for item in [lead_leg, *diffusion_legs, *parallel_legs]  # 遍历数据集合，逐项执行同一套处理逻辑。
        if item is not None and str(item.catalyst_summary or "").strip()  # 判断 item is not None and str(item.catalyst_summary or "").strip()，决定是否进入这个处理分支。
    ).lower() # 调用这行代码对应的处理能力，推进当前业务流程。
    if battle_key == "metals":  # 判断 battle_key == "metals"，决定是否进入这个处理分支。
        lead_label = str(lead_leg.leg_label or "") if lead_leg is not None else "" # 设置 lead_label，保存后续处理需要使用的值。
        if lead_label == "黄金白银" and "有色金属" in leg_labels and int(lead_leg.stock_count or 0) <= 12:  # 判断 lead_label == "黄金白银" and "有色金属" in leg_labels and int(lead_leg.stock_count or 0) <= 12，决定是否进入这个处理分支。
            return "有色金属"  # 返回当前函数的处理结果或页面要渲染的结构。
        if lead_label in {"黄金白银", "有色金属"}:  # 判断 lead_label in {"黄金白银", "有色金属"}，决定是否进入这个处理分支。
            return lead_label  # 返回当前函数的处理结果或页面要渲染的结构。
        return default_label  # 返回当前函数的处理结果或页面要渲染的结构。
    if battle_key == "power_grid":  # 判断 battle_key == "power_grid"，决定是否进入这个处理分支。
        lead_label = str(lead_leg.leg_label or "") if lead_leg is not None else "" # 设置 lead_label，保存后续处理需要使用的值。
        if (  # 判断 (，决定是否进入这个处理分支。
            lead_label == "电力/算电协同" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            and not diffusion_legs # 执行当前语句，完成该位置对应的数据处理或流程控制。
            and not parallel_legs # 执行当前语句，完成该位置对应的数据处理或流程控制。
            and int(lead_leg.stock_count or 0) >= 8 # 调用这行代码对应的处理能力，推进当前业务流程。
            and ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "变压器" in catalyst_text # 执行当前语句，完成该位置对应的数据处理或流程控制。
                or "固态变压器" in catalyst_text # 执行当前语句，完成该位置对应的数据处理或流程控制。
                or "sst" in catalyst_text # 执行当前语句，完成该位置对应的数据处理或流程控制。
                or ("电网设备" in catalyst_text and "数据中心" in catalyst_text) # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            return "智能电网"  # 返回当前函数的处理结果或页面要渲染的结构。
        return default_label  # 返回当前函数的处理结果或页面要渲染的结构。
    if battle_key == "pv_storage":  # 判断 battle_key == "pv_storage"，决定是否进入这个处理分支。
        if "锂电" in leg_labels and "太空光伏" in catalyst_text:  # 判断 "锂电" in leg_labels and "太空光伏" in catalyst_text，决定是否进入这个处理分支。
            return "太空光伏"  # 返回当前函数的处理结果或页面要渲染的结构。
        lead_label = str(lead_leg.leg_label or "") if lead_leg is not None else "" # 设置 lead_label，保存后续处理需要使用的值。
        solar_hits = sum( # 设置 solar_hits，保存后续处理需要使用的值。
            1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for token in ("光伏", "光伏设备", "光伏组件", "光伏玻璃", "钙钛矿", "BC电池", "还原炉")  # 遍历数据集合，逐项执行同一套处理逻辑。
            if token.lower() in catalyst_text  # 判断 token.lower() in catalyst_text，决定是否进入这个处理分支。
        )
        storage_hits = sum(1 for token in ("储能", "液冷", "数据中心", "锂电", "电网") if token.lower() in catalyst_text) # 设置 storage_hits，保存后续处理需要使用的值。
        if (  # 判断 (，决定是否进入这个处理分支。
            lead_label == "光伏储能" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            and not diffusion_legs # 执行当前语句，完成该位置对应的数据处理或流程控制。
            and not parallel_legs # 执行当前语句，完成该位置对应的数据处理或流程控制。
            and int(lead_leg.stock_count or 0) >= 10 # 调用这行代码对应的处理能力，推进当前业务流程。
            and solar_hits >= 2 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            and solar_hits >= storage_hits # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            return "光伏"  # 返回当前函数的处理结果或页面要渲染的结构。
        return default_label  # 返回当前函数的处理结果或页面要渲染的结构。
    if battle_key != "ai_compute":  # 判断 battle_key != "ai_compute"，决定是否进入这个处理分支。
        return default_label  # 返回当前函数的处理结果或页面要渲染的结构。

    if "OpenClaw" in leg_labels or "AI应用" in leg_labels:  # 判断 "OpenClaw" in leg_labels or "AI应用" in leg_labels，决定是否进入这个处理分支。
        return default_label  # 返回当前函数的处理结果或页面要渲染的结构。

    hardware_labels = {"光通信/CPO", "PCB/元件", "光学显示/MicroLED"} # 设置 hardware_labels，保存后续处理需要使用的值。
    hardware_hits = sum(1 for item in hardware_labels if item in leg_labels) # 设置 hardware_hits，保存后续处理需要使用的值。
    lead_label = str(lead_leg.leg_label or "") if lead_leg is not None else "" # 设置 lead_label，保存后续处理需要使用的值。
    lead_catalyst = str(lead_leg.catalyst_summary or "") if lead_leg is not None else "" # 设置 lead_catalyst，保存后续处理需要使用的值。
    optics_leg = next((item for item in [*diffusion_legs, *parallel_legs] if str(item.leg_label or "") == "光通信/CPO"), None) # 调用这行代码对应的处理能力，推进当前业务流程。
    optics_leg_count = int(optics_leg.stock_count or 0) if optics_leg is not None else 0 # 设置 optics_leg_count，保存后续处理需要使用的值。
    if (  # 判断 (，决定是否进入这个处理分支。
        lead_label == "算力/数据中心" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and optics_leg_count >= 5 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and int(lead_leg.stock_count or 0) <= 10 # 调用这行代码对应的处理能力，推进当前业务流程。
        and any(token in catalyst_text for token in ("cpo", "光纤", "光模块")) # 调用这行代码对应的处理能力，推进当前业务流程。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return "光通信"  # 返回当前函数的处理结果或页面要渲染的结构。
    if (  # 判断 (，决定是否进入这个处理分支。
        lead_label == "算力/数据中心" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and int(lead_leg.stock_count or 0) >= 15 # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(lead_leg.max_board or 0) <= 2 # 调用这行代码对应的处理能力，推进当前业务流程。
        and "存储芯片" in lead_catalyst # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and optics_leg_count <= 3 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return "半导体"  # 返回当前函数的处理结果或页面要渲染的结构。
    if lead_label in {"光通信/CPO", "PCB/元件"} and hardware_hits >= 1:  # 判断 lead_label in {"光通信/CPO", "PCB/元件"} and hardware_hits >= 1，决定是否进入这个处理分支。
        return "AI硬件"  # 返回当前函数的处理结果或页面要渲染的结构。
    return default_label  # 返回当前函数的处理结果或页面要渲染的结构。


def _battle_primary_lens(  # 定义 _battle_primary_lens 函数，把这段可复用处理逻辑集中封装。
    *,
    lead_leg: StockThemeBattleLegResponse | None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    display_lenses: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    aggregation_mode: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ordered = [item for item in display_lenses if item] # 设置 ordered，保存后续处理需要使用的值。
    if aggregation_mode in {"叙事收敛", "表层联动"} and aggregation_mode in ordered:  # 判断 aggregation_mode in {"叙事收敛", "表层联动"} and aggregation_mode in ordered，决定是否进入这个处理分支。
        return aggregation_mode  # 返回当前函数的处理结果或页面要渲染的结构。
    if lead_leg is not None:  # 判断 lead_leg is not None，决定是否进入这个处理分支。
        for lens in lead_leg.display_lenses:  # 遍历数据集合，逐项执行同一套处理逻辑。
            if lens in ordered:  # 判断 lens in ordered，决定是否进入这个处理分支。
                return lens  # 返回当前函数的处理结果或页面要渲染的结构。
    for lens in ("叙事入口", "资产承载段", "叙事收敛", "表层联动"):  # 遍历数据集合，逐项执行同一套处理逻辑。
        if lens in ordered:  # 判断 lens in ordered，决定是否进入这个处理分支。
            return lens  # 返回当前函数的处理结果或页面要渲染的结构。
    if aggregation_mode and aggregation_mode != "不上卷":  # 判断 aggregation_mode and aggregation_mode != "不上卷"，决定是否进入这个处理分支。
        return aggregation_mode  # 返回当前函数的处理结果或页面要渲染的结构。
    return ordered[0] if ordered else ""  # 返回当前函数的处理结果或页面要渲染的结构。


def _battle_secondary_lenses(*, display_lenses: list[str], primary_lens: str) -> list[str]:  # 定义 _battle_secondary_lenses 函数，把这段可复用处理逻辑集中封装。
    return [item for item in display_lenses if item and item != primary_lens][:3]  # 返回当前函数的处理结果或页面要渲染的结构。


def _battle_lead_summary(lead_leg: StockThemeBattleLegResponse | None) -> str:  # 定义 _battle_lead_summary 函数，把这段可复用处理逻辑集中封装。
    if lead_leg is None:  # 判断 lead_leg is None，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    parts: list[str] = [lead_leg.leg_label] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if lead_leg.leader_name:  # 判断 lead_leg.leader_name，决定是否进入这个处理分支。
        parts.append(f"龙头 {lead_leg.leader_name}") # 调用这行代码对应的处理能力，推进当前业务流程。
    if int(lead_leg.stock_count or 0) > 0:  # 判断 int(lead_leg.stock_count or 0) > 0，决定是否进入这个处理分支。
        parts.append(f"{int(lead_leg.stock_count or 0)}股") # 调用这行代码对应的处理能力，推进当前业务流程。
    return "主攻段：" + " / ".join(parts)  # 返回当前函数的处理结果或页面要渲染的结构。


def _battle_leg_summary(prefix: str, legs: list[StockThemeBattleLegResponse]) -> str:  # 定义 _battle_leg_summary 函数，把这段可复用处理逻辑集中封装。
    if not legs:  # 判断 not legs，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    formatted: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for leg in legs[:3]:  # 遍历数据集合，逐项执行同一套处理逻辑。
        label = leg.leg_label # 设置 label，保存后续处理需要使用的值。
        stock_count = int(leg.stock_count or 0) # 设置 stock_count，保存后续处理需要使用的值。
        if stock_count > 1:  # 判断 stock_count > 1，决定是否进入这个处理分支。
            label = f"{label}({stock_count}股)" # 设置 label，保存后续处理需要使用的值。
        formatted.append(label) # 调用这行代码对应的处理能力，推进当前业务流程。
    return prefix + "：" + " / ".join(formatted)  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_battles(  # 定义 _build_battles 函数，把这段可复用处理逻辑集中封装。
    theme_groups: list[StockThemeBoardGroupResponse], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[list[StockThemeBattleResponse], list[StockThemeBoardGroupResponse]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    battle_buckets: dict[str, dict[str, Any]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    event_axis: list[StockThemeBoardGroupResponse] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    key_map = {str(theme.theme_key or ""): theme for theme in theme_groups} # 设置 key_map，保存后续处理需要使用的值。
    power_theme = key_map.get("power_grid") # 设置 power_theme，保存后续处理需要使用的值。
    compute_theme = key_map.get("compute_data_center") # 设置 compute_theme，保存后续处理需要使用的值。
    pv_storage_theme = key_map.get("pv_storage") # 设置 pv_storage_theme，保存后续处理需要使用的值。
    optics_cpo_theme = key_map.get("optics_cpo") # 设置 optics_cpo_theme，保存后续处理需要使用的值。
    optics_display_theme = key_map.get("optics_display") # 设置 optics_display_theme，保存后续处理需要使用的值。
    openclaw_theme = key_map.get("openclaw") # 设置 openclaw_theme，保存后续处理需要使用的值。
    merge_compute_into_power = _should_merge_compute_into_power_battle( # 设置 merge_compute_into_power，保存后续处理需要使用的值。
        power_theme=power_theme, # 设置 power_theme，保存后续处理需要使用的值。
        compute_theme=compute_theme, # 设置 compute_theme，保存后续处理需要使用的值。
        optics_cpo_theme=optics_cpo_theme, # 设置 optics_cpo_theme，保存后续处理需要使用的值。
        optics_display_theme=optics_display_theme, # 设置 optics_display_theme，保存后续处理需要使用的值。
        openclaw_theme=openclaw_theme, # 设置 openclaw_theme，保存后续处理需要使用的值。
    )
    merge_ai_supply_into_power = _should_merge_ai_supply_into_power_battle( # 设置 merge_ai_supply_into_power，保存后续处理需要使用的值。
        power_theme=power_theme, # 设置 power_theme，保存后续处理需要使用的值。
        compute_theme=compute_theme, # 设置 compute_theme，保存后续处理需要使用的值。
        optics_cpo_theme=optics_cpo_theme, # 设置 optics_cpo_theme，保存后续处理需要使用的值。
        ai_apps_theme=key_map.get("ai_apps"), # 设置 ai_apps_theme，保存后续处理需要使用的值。
        openclaw_theme=openclaw_theme, # 设置 openclaw_theme，保存后续处理需要使用的值。
    )
    merge_pv_storage_into_power = _should_merge_pv_storage_into_power_battle( # 设置 merge_pv_storage_into_power，保存后续处理需要使用的值。
        power_theme=power_theme, # 设置 power_theme，保存后续处理需要使用的值。
        pv_storage_theme=pv_storage_theme, # 设置 pv_storage_theme，保存后续处理需要使用的值。
        compute_theme=compute_theme, # 设置 compute_theme，保存后续处理需要使用的值。
    )
    merge_lithium_into_pv_storage = _should_merge_lithium_into_pv_storage_battle( # 设置 merge_lithium_into_pv_storage，保存后续处理需要使用的值。
        pv_storage_theme=pv_storage_theme, # 设置 pv_storage_theme，保存后续处理需要使用的值。
        lithium_theme=key_map.get("lithium_battery"), # 设置 lithium_theme，保存后续处理需要使用的值。
    )
    merge_oil_gas_into_chemicals = _should_merge_oil_gas_into_chemicals_battle( # 设置 merge_oil_gas_into_chemicals，保存后续处理需要使用的值。
        chemicals_theme=key_map.get("chemicals"), # 设置 chemicals_theme，保存后续处理需要使用的值。
        oil_gas_theme=key_map.get("oil_gas_lng"), # 设置 oil_gas_theme，保存后续处理需要使用的值。
    )

    for theme in theme_groups:  # 遍历数据集合，逐项执行同一套处理逻辑。
        battle_key, battle_label, axis = _battle_for_group(theme) # 调用这行代码对应的处理能力，推进当前业务流程。
        if merge_compute_into_power and str(theme.theme_key or "") == "compute_data_center":  # 判断 merge_compute_into_power and str(theme.theme_key or "") == "compute_data_center"，决定是否进入这个处理分支。
            battle = BATTLE_RULES["power_grid"] # 设置 battle，保存后续处理需要使用的值。
            battle_key, battle_label, axis = "power_grid", str(battle["label"]), str(battle["axis"]) # 调用这行代码对应的处理能力，推进当前业务流程。
        elif merge_ai_supply_into_power and str(theme.theme_key or "") in {"compute_data_center", "optics_cpo"}:  # 判断 merge_ai_supply_into_power and str(theme.theme_key or "") in {"compute_data_center", "optics_cpo"}，决定是否进入这个处理分支。
            battle = BATTLE_RULES["power_grid"] # 设置 battle，保存后续处理需要使用的值。
            battle_key, battle_label, axis = "power_grid", str(battle["label"]), str(battle["axis"]) # 调用这行代码对应的处理能力，推进当前业务流程。
        elif merge_pv_storage_into_power and str(theme.theme_key or "") == "pv_storage":  # 判断 merge_pv_storage_into_power and str(theme.theme_key or "") == "pv_storage"，决定是否进入这个处理分支。
            battle = BATTLE_RULES["power_grid"] # 设置 battle，保存后续处理需要使用的值。
            battle_key, battle_label, axis = "power_grid", str(battle["label"]), str(battle["axis"]) # 调用这行代码对应的处理能力，推进当前业务流程。
        elif merge_lithium_into_pv_storage and str(theme.theme_key or "") == "lithium_battery":  # 判断 merge_lithium_into_pv_storage and str(theme.theme_key or "") == "lithium_battery"，决定是否进入这个处理分支。
            battle = BATTLE_RULES["pv_storage"] # 设置 battle，保存后续处理需要使用的值。
            battle_key, battle_label, axis = "pv_storage", str(battle["label"]), str(battle["axis"]) # 调用这行代码对应的处理能力，推进当前业务流程。
        elif merge_oil_gas_into_chemicals and str(theme.theme_key or "") == "oil_gas_lng":  # 判断 merge_oil_gas_into_chemicals and str(theme.theme_key or "") == "oil_gas_lng"，决定是否进入这个处理分支。
            battle = BATTLE_RULES["chemicals"] # 设置 battle，保存后续处理需要使用的值。
            battle_key, battle_label, axis = "chemicals", str(battle["label"]), str(battle["axis"]) # 调用这行代码对应的处理能力，推进当前业务流程。
        if axis == "event":  # 判断 axis == "event"，决定是否进入这个处理分支。
            event_axis.append(theme) # 调用这行代码对应的处理能力，推进当前业务流程。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        pure_count = int((theme.member_counts or {}).get("pure_mainline", 0)) # 设置 pure_count，保存后续处理需要使用的值。
        linked_count = int((theme.member_counts or {}).get("linked", 0)) # 设置 linked_count，保存后续处理需要使用的值。
        if pure_count <= 0 and linked_count > 0 and int(theme.stock_count or 0) <= 1:  # 判断 pure_count <= 0 and linked_count > 0 and int(theme.stock_count or 0) <= 1，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        bucket = battle_buckets.setdefault( # 设置 bucket，保存后续处理需要使用的值。
            battle_key, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {"battle_key": battle_key, "battle_label": battle_label, "axis": axis, "themes": []}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        bucket["themes"].append(theme) # 调用这行代码对应的处理能力，推进当前业务流程。

    def _bucket_stats(bucket: dict[str, Any]) -> tuple[int, int, int]:  # 定义 _bucket_stats 函数，把这段可复用处理逻辑集中封装。
        themes = list(bucket.get("themes") or []) # 设置 themes，保存后续处理需要使用的值。
        total = sum(int(theme.stock_count or 0) for theme in themes) # 设置 total，保存后续处理需要使用的值。
        pure = sum(int((theme.member_counts or {}).get("pure_mainline", 0)) for theme in themes) # 设置 pure，保存后续处理需要使用的值。
        max_board = max((int(theme.max_board or 0) for theme in themes), default=0) # 设置 max_board，保存后续处理需要使用的值。
        return total, pure, max_board  # 返回当前函数的处理结果或页面要渲染的结构。

    if "ai_compute" in battle_buckets and "optics_display" in battle_buckets:  # 判断 "ai_compute" in battle_buckets and "optics_display" in battle_buckets，决定是否进入这个处理分支。
        total, pure, max_board = _bucket_stats(battle_buckets["optics_display"]) # 调用这行代码对应的处理能力，推进当前业务流程。
        if total <= 4 or pure <= 3 or max_board <= 1:  # 判断 total <= 4 or pure <= 3 or max_board <= 1，决定是否进入这个处理分支。
            battle_buckets["ai_compute"]["themes"].extend(battle_buckets["optics_display"]["themes"]) # 调用这行代码对应的处理能力，推进当前业务流程。
            del battle_buckets["optics_display"] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    if "ai_compute" in battle_buckets:  # 判断 "ai_compute" in battle_buckets，决定是否进入这个处理分支。
        ai_themes = list(battle_buckets["ai_compute"]["themes"]) # 设置 ai_themes，保存后续处理需要使用的值。
        pcb_themes = [theme for theme in ai_themes if str(theme.theme_key or "") == "pcb_components"] # 调用这行代码对应的处理能力，推进当前业务流程。
        has_optics_cpo = any(str(theme.theme_key or "") == "optics_cpo" for theme in ai_themes) # 调用这行代码对应的处理能力，推进当前业务流程。
        pcb_stock_count = sum(int(theme.stock_count or 0) for theme in pcb_themes) # 设置 pcb_stock_count，保存后续处理需要使用的值。
        if pcb_themes and not has_optics_cpo and pcb_stock_count <= 1:  # 判断 pcb_themes and not has_optics_cpo and pcb_stock_count <= 1，决定是否进入这个处理分支。
            battle_buckets["ai_compute"]["themes"] = [theme for theme in ai_themes if str(theme.theme_key or "") != "pcb_components"] # 调用这行代码对应的处理能力，推进当前业务流程。
            battle_buckets["battle:pcb_components"] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "battle_key": "battle:pcb_components", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "battle_label": "PCB/元件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "axis": "mainline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "themes": pcb_themes, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }

    if "chemicals" in battle_buckets and "oil_gas_lng" in battle_buckets:  # 判断 "chemicals" in battle_buckets and "oil_gas_lng" in battle_buckets，决定是否进入这个处理分支。
        chem_total, _, chem_max_board = _bucket_stats(battle_buckets["chemicals"]) # 调用这行代码对应的处理能力，推进当前业务流程。
        oil_total, _, oil_max_board = _bucket_stats(battle_buckets["oil_gas_lng"]) # 调用这行代码对应的处理能力，推进当前业务流程。
        chem_lead_heat = max((int(theme.theme_heat_score or 0) for theme in battle_buckets["chemicals"]["themes"]), default=0) # 设置 chem_lead_heat，保存后续处理需要使用的值。
        oil_lead_heat = max((int(theme.theme_heat_score or 0) for theme in battle_buckets["oil_gas_lng"]["themes"]), default=0) # 设置 oil_lead_heat，保存后续处理需要使用的值。
        if (  # 判断 (，决定是否进入这个处理分支。
            chem_total >= 2 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            and oil_total <= max(6, chem_total + 2) # 调用这行代码对应的处理能力，推进当前业务流程。
            and chem_max_board >= oil_max_board # 执行当前语句，完成该位置对应的数据处理或流程控制。
            and chem_lead_heat >= int(oil_lead_heat * 0.85) # 调用这行代码对应的处理能力，推进当前业务流程。
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            battle_buckets["chemicals"]["themes"].extend(battle_buckets["oil_gas_lng"]["themes"]) # 调用这行代码对应的处理能力，推进当前业务流程。
            del battle_buckets["oil_gas_lng"] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    battles: list[StockThemeBattleResponse] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for bucket in battle_buckets.values():  # 遍历数据集合，逐项执行同一套处理逻辑。
        themes = sorted( # 设置 themes，保存后续处理需要使用的值。
            bucket["themes"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            key=lambda item: _theme_sort_key_for_battle(item, battle_key=str(bucket["battle_key"])), # 设置 key，保存后续处理需要使用的值。
        )
        if merge_pv_storage_into_power and str(bucket["battle_key"]) == "power_grid":  # 判断 merge_pv_storage_into_power and str(bucket["battle_key"]) == "power_grid"，决定是否进入这个处理分支。
            has_compute_leg = any(str(item.theme_key or "") == "compute_data_center" for item in themes) # 调用这行代码对应的处理能力，推进当前业务流程。
            if not has_compute_leg:  # 判断 not has_compute_leg，决定是否进入这个处理分支。
                themes = sorted( # 设置 themes，保存后续处理需要使用的值。
                    themes, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    key=lambda item: ( # 设置 key，保存后续处理需要使用的值。
                        0 if str(item.theme_key or "") == "power_grid" else 1, # 调用这行代码对应的处理能力，推进当前业务流程。
                        *_theme_sort_key_for_battle(item, battle_key=str(bucket["battle_key"])),
                    ),
                )
        if not themes:  # 判断 not themes，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        total_stock_count = sum(int(theme.stock_count or 0) for theme in themes) # 设置 total_stock_count，保存后续处理需要使用的值。
        pure_stock_count = sum(int((theme.member_counts or {}).get("pure_mainline", 0)) for theme in themes) # 设置 pure_stock_count，保存后续处理需要使用的值。
        max_board = max((int(theme.max_board or 0) for theme in themes), default=0) # 设置 max_board，保存后续处理需要使用的值。
        core_stock_count = sum(int(theme.core_stock_count or 0) for theme in themes) # 设置 core_stock_count，保存后续处理需要使用的值。
        if total_stock_count < 2 and max_board < 2 and core_stock_count < 1:  # 判断 total_stock_count < 2 and max_board < 2 and core_stock_count < 1，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。

        lead_theme = themes[0] # 设置 lead_theme，保存后续处理需要使用的值。
        lead_leg = _serialize_battle_leg(lead_theme, leg_role="lead") # 设置 lead_leg，保存后续处理需要使用的值。
        diffusion_legs: list[StockThemeBattleLegResponse] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        parallel_legs: list[StockThemeBattleLegResponse] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        lead_heat = max(1, int(lead_theme.theme_heat_score or 0)) # 设置 lead_heat，保存后续处理需要使用的值。
        lead_stock_count = max(1, int(lead_theme.stock_count or 0)) # 设置 lead_stock_count，保存后续处理需要使用的值。
        for theme in themes[1:]:  # 遍历数据集合，逐项执行同一套处理逻辑。
            leg = _serialize_battle_leg(theme, leg_role="diffusion") # 设置 leg，保存后续处理需要使用的值。
            if int(theme.theme_heat_score or 0) >= int(round(lead_heat * 0.72)) and int(theme.stock_count or 0) >= max(2, lead_stock_count // 2):  # 判断 int(theme.theme_heat_score or 0) >= int(round(lead_heat * 0.72)) and int(theme.stock_count or 0) >= max(2, lead_stock_count // 2)，决定是否进入这个处理分支。
                leg.leg_role = "parallel" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                parallel_legs.append(leg) # 调用这行代码对应的处理能力，推进当前业务流程。
            else:  # 处理上一个条件不成立时的备用逻辑。
                diffusion_legs.append(leg) # 调用这行代码对应的处理能力，推进当前业务流程。

        attention_score = _battle_attention_score(themes) # 设置 attention_score，保存后续处理需要使用的值。
        cohesion_score = _battle_cohesion_score(themes) # 设置 cohesion_score，保存后续处理需要使用的值。
        aggregation_mode = _battle_aggregation_mode(themes, attention_score=attention_score, cohesion_score=cohesion_score, diffusion_count=len(diffusion_legs), parallel_count=len(parallel_legs)) # 设置 aggregation_mode，保存后续处理需要使用的值。
        display_lenses: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for leg in [lead_leg, *diffusion_legs, *parallel_legs]:  # 遍历数据集合，逐项执行同一套处理逻辑。
            for lens in leg.display_lenses:  # 遍历数据集合，逐项执行同一套处理逻辑。
                if lens not in display_lenses:  # 判断 lens not in display_lenses，决定是否进入这个处理分支。
                    display_lenses.append(lens) # 调用这行代码对应的处理能力，推进当前业务流程。
        primary_lens = _battle_primary_lens( # 设置 primary_lens，保存后续处理需要使用的值。
            lead_leg=lead_leg, # 设置 lead_leg，保存后续处理需要使用的值。
            display_lenses=display_lenses, # 设置 display_lenses，保存后续处理需要使用的值。
            aggregation_mode=aggregation_mode, # 设置 aggregation_mode，保存后续处理需要使用的值。
        )
        secondary_lenses = _battle_secondary_lenses(display_lenses=display_lenses, primary_lens=primary_lens) # 设置 secondary_lenses，保存后续处理需要使用的值。
        battle_label = _battle_display_label( # 设置 battle_label，保存后续处理需要使用的值。
            str(bucket["battle_key"]), # 调用这行代码对应的处理能力，推进当前业务流程。
            current_label=str(bucket["battle_label"]), # 设置 current_label，保存后续处理需要使用的值。
            lead_leg=lead_leg, # 设置 lead_leg，保存后续处理需要使用的值。
            diffusion_legs=diffusion_legs, # 设置 diffusion_legs，保存后续处理需要使用的值。
            parallel_legs=parallel_legs, # 设置 parallel_legs，保存后续处理需要使用的值。
        )
        lead_summary = _battle_lead_summary(lead_leg) # 设置 lead_summary，保存后续处理需要使用的值。
        diffusion_summary = _battle_leg_summary("扩散段", diffusion_legs) # 设置 diffusion_summary，保存后续处理需要使用的值。
        parallel_summary = _battle_leg_summary("平行段", parallel_legs) # 设置 parallel_summary，保存后续处理需要使用的值。

        battles.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            StockThemeBattleResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
                battle_key=str(bucket["battle_key"]), # 设置 battle_key，保存后续处理需要使用的值。
                battle_label=battle_label, # 设置 battle_label，保存后续处理需要使用的值。
                axis=str(bucket["axis"]), # 设置 axis，保存后续处理需要使用的值。
                attention_score=attention_score, # 设置 attention_score，保存后续处理需要使用的值。
                cohesion_score=cohesion_score, # 设置 cohesion_score，保存后续处理需要使用的值。
                aggregation_mode=aggregation_mode, # 设置 aggregation_mode，保存后续处理需要使用的值。
                ranking_index=0, # 设置 ranking_index，保存后续处理需要使用的值。
                display_lenses=display_lenses, # 设置 display_lenses，保存后续处理需要使用的值。
                primary_lens=primary_lens, # 设置 primary_lens，保存后续处理需要使用的值。
                secondary_lenses=secondary_lenses, # 设置 secondary_lenses，保存后续处理需要使用的值。
                theme_count=len(themes), # 设置 theme_count，保存后续处理需要使用的值。
                total_stock_count=total_stock_count, # 设置 total_stock_count，保存后续处理需要使用的值。
                pure_stock_count=pure_stock_count, # 设置 pure_stock_count，保存后续处理需要使用的值。
                max_board=max_board, # 设置 max_board，保存后续处理需要使用的值。
                top_theme_label=str(lead_theme.theme_label or ""), # 设置 top_theme_label，保存后续处理需要使用的值。
                top_leader_name=str(lead_theme.leader_name or ""), # 设置 top_leader_name，保存后续处理需要使用的值。
                lead_leg=lead_leg, # 设置 lead_leg，保存后续处理需要使用的值。
                diffusion_legs=diffusion_legs, # 设置 diffusion_legs，保存后续处理需要使用的值。
                parallel_legs=parallel_legs, # 设置 parallel_legs，保存后续处理需要使用的值。
                lead_summary=lead_summary, # 设置 lead_summary，保存后续处理需要使用的值。
                diffusion_summary=diffusion_summary, # 设置 diffusion_summary，保存后续处理需要使用的值。
                parallel_summary=parallel_summary, # 设置 parallel_summary，保存后续处理需要使用的值。
                summary_sentence=_battle_summary_sentence(battle_label, lead_leg=lead_leg, diffusion_legs=diffusion_legs, parallel_legs=parallel_legs), # 设置 summary_sentence，保存后续处理需要使用的值。
            )
        )

    battles.sort( # 调用这行代码对应的处理能力，推进当前业务流程。
        key=lambda item: (-_battle_ranking_score(item), -int(item.cohesion_score or 0), -int(item.attention_score or 0), -int(item.max_board or 0), -int(item.total_stock_count or 0), item.battle_label) # 设置 key，保存后续处理需要使用的值。
    )
    for index, battle in enumerate(battles, start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        battle.ranking_index = index # 执行当前语句，完成该位置对应的数据处理或流程控制。

    return battles, event_axis  # 返回当前函数的处理结果或页面要渲染的结构。

def _day_topology(battles: list[StockThemeBattleResponse]) -> str:  # 定义 _day_topology 函数，把这段可复用处理逻辑集中封装。
    if not battles:  # 判断 not battles，决定是否进入这个处理分支。
        return "无明确主核"  # 返回当前函数的处理结果或页面要渲染的结构。
    if len(battles) == 1:  # 判断 len(battles) == 1，决定是否进入这个处理分支。
        return "单核明确"  # 返回当前函数的处理结果或页面要渲染的结构。
    first = battles[0] # 设置 first，保存后续处理需要使用的值。
    second = battles[1] # 设置 second，保存后续处理需要使用的值。
    first_score = _battle_ranking_score(first) # 设置 first_score，保存后续处理需要使用的值。
    second_score = _battle_ranking_score(second) # 设置 second_score，保存后续处理需要使用的值。
    second_broad_enough = int(second.total_stock_count or 0) >= max(6, int(int(first.total_stock_count or 0) * 0.6)) # 设置 second_broad_enough，保存后续处理需要使用的值。
    second_strong = ( # 设置 second_strong，保存后续处理需要使用的值。
        (
            int(second.attention_score or 0) >= 70 # 调用这行代码对应的处理能力，推进当前业务流程。
            and int(second.cohesion_score or 0) >= 60 # 调用这行代码对应的处理能力，推进当前业务流程。
            and int(second.pure_stock_count or 0) >= 3 # 调用这行代码对应的处理能力，推进当前业务流程。
            and int(second.max_board or 0) >= 2 # 调用这行代码对应的处理能力，推进当前业务流程。
            and second_broad_enough # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        or ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            int(first.attention_score or 0) >= 85 # 调用这行代码对应的处理能力，推进当前业务流程。
            and int(second.attention_score or 0) >= 95 # 调用这行代码对应的处理能力，推进当前业务流程。
            and int(second.total_stock_count or 0) >= 12 # 调用这行代码对应的处理能力，推进当前业务流程。
            and int(second.pure_stock_count or 0) >= 8 # 调用这行代码对应的处理能力，推进当前业务流程。
            and second_broad_enough # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        or ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            str(first.aggregation_mode or "") in {"扩散路径", "表层联动"} # 调用这行代码对应的处理能力，推进当前业务流程。
            and str(second.aggregation_mode or "") == "叙事收敛" # 调用这行代码对应的处理能力，推进当前业务流程。
            and int(first.attention_score or 0) >= 90 # 调用这行代码对应的处理能力，推进当前业务流程。
            and int(second.attention_score or 0) >= 88 # 调用这行代码对应的处理能力，推进当前业务流程。
            and int(second.cohesion_score or 0) >= 90 # 调用这行代码对应的处理能力，推进当前业务流程。
            and int(second.total_stock_count or 0) >= 7 # 调用这行代码对应的处理能力，推进当前业务流程。
            and int(second.pure_stock_count or 0) >= 6 # 调用这行代码对应的处理能力，推进当前业务流程。
            and second_broad_enough # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
    )
    dominant_breadth = ( # 设置 dominant_breadth，保存后续处理需要使用的值。
        int(first.attention_score or 0) >= 95 # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(first.total_stock_count or 0) >= 20 # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(first.pure_stock_count or 0) >= max(14, int(int(first.total_stock_count or 0) * 0.75)) # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(second.total_stock_count or 0) <= max(10, int(int(first.total_stock_count or 0) * 0.42)) # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(second.attention_score or 0) <= 84 # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    broad_single_core = ( # 设置 broad_single_core，保存后续处理需要使用的值。
        int(first.total_stock_count or 0) >= 24 # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(first.pure_stock_count or 0) >= int(int(first.total_stock_count or 0) * 0.85) # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(first.max_board or 0) >= 3 # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(first.theme_count or 0) <= 2 # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(second.total_stock_count or 0) <= max(12, int(int(first.total_stock_count or 0) * 0.46)) # 调用这行代码对应的处理能力，推进当前业务流程。
        and int(second.max_board or 0) <= 1 # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    if second_strong and second_score >= first_score * 0.78:  # 判断 second_strong and second_score >= first_score * 0.78，决定是否进入这个处理分支。
        return "双核并行"  # 返回当前函数的处理结果或页面要渲染的结构。
    if broad_single_core or dominant_breadth or first_score >= second_score * 1.28 or first_score >= second_score + 16:  # 判断 broad_single_core or dominant_breadth or first_score >= second_score * 1.28 or first_score >= second_score + 16，决定是否进入这个处理分支。
        return "单核明确"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "无明确主核"  # 返回当前函数的处理结果或页面要渲染的结构。


def _battle_ranking_shape(  # 定义 _battle_ranking_shape 函数，把这段可复用处理逻辑集中封装。
    battles: list[StockThemeBattleResponse], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    day_topology: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not battles:  # 判断 not battles，决定是否进入这个处理分支。
        return "暂无有效大战场"  # 返回当前函数的处理结果或页面要渲染的结构。
    if len(battles) == 1:  # 判断 len(battles) == 1，决定是否进入这个处理分支。
        return "单线主导"  # 返回当前函数的处理结果或页面要渲染的结构。
    first = battles[0] # 设置 first，保存后续处理需要使用的值。
    second = battles[1] # 设置 second，保存后续处理需要使用的值。
    first_score = _battle_ranking_score(first) # 设置 first_score，保存后续处理需要使用的值。
    second_score = _battle_ranking_score(second) # 设置 second_score，保存后续处理需要使用的值。
    gap = first_score - second_score # 设置 gap，保存后续处理需要使用的值。
    if day_topology == "双核并行":  # 判断 day_topology == "双核并行"，决定是否进入这个处理分支。
        if gap <= 8:  # 判断 gap <= 8，决定是否进入这个处理分支。
            return "双核并行，前排并列"  # 返回当前函数的处理结果或页面要渲染的结构。
        return "双核并行，主次有别"  # 返回当前函数的处理结果或页面要渲染的结构。
    if day_topology == "单核明确":  # 判断 day_topology == "单核明确"，决定是否进入这个处理分支。
        if first.diffusion_legs or second_score >= first_score * 0.55:  # 判断 first.diffusion_legs or second_score >= first_score * 0.55，决定是否进入这个处理分支。
            return "单核明确，次级扩散"  # 返回当前函数的处理结果或页面要渲染的结构。
        return "单核明确，次线偏弱"  # 返回当前函数的处理结果或页面要渲染的结构。
    if gap >= 18 and int(first.attention_score or 0) >= 68:  # 判断 gap >= 18 and int(first.attention_score or 0) >= 68，决定是否进入这个处理分支。
        return "第一明确，后续口径敏感"  # 返回当前函数的处理结果或页面要渲染的结构。
    if gap <= 8:  # 判断 gap <= 8，决定是否进入这个处理分支。
        return "前排胶着，口径敏感"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "第一略强，后续仍有分歧"  # 返回当前函数的处理结果或页面要渲染的结构。


def get_stock_theme_board(  # 定义 get_stock_theme_board 函数，把这段可复用处理逻辑集中封装。
    *,
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> StockThemeBoardResponse: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    requested_date, actual_date = resolve_date(date) # 调用这行代码对应的处理能力，推进当前业务流程。
    owns_session = session is None # 设置 owns_session，保存后续处理需要使用的值。
    if owns_session:  # 判断 owns_session，决定是否进入这个处理分支。
        session = Session(engine) # 设置 session，保存后续处理需要使用的值。
    assert session is not None  # 执行测试断言，验证实际结果是否符合预期。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        bundle = build_stock_theme_analysis_bundle( # 设置 bundle，保存后续处理需要使用的值。
            actual_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            session=session, # 设置 session，保存后续处理需要使用的值。
            use_cache=False, # 设置 use_cache，保存后续处理需要使用的值。
            include_external_context=False, # 设置 include_external_context，保存后续处理需要使用的值。
            mode=ANALYSIS_MODE_CLOSE, # 设置 mode，保存后续处理需要使用的值。
        )
        grouped: dict[str, dict[str, Any]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
        uncertain_payloads: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。

        for original in bundle.values():  # 遍历数据集合，逐项执行同一套处理逻辑。
            payload = dict(original) # 设置 payload，保存后续处理需要使用的值。
            payload.update(_display_theme_for_analysis(payload)) # 调用这行代码对应的处理能力，推进当前业务流程。
            display_label = str(payload.get("display_theme_label") or "").strip() # 设置 display_label，保存后续处理需要使用的值。
            display_key = str(payload.get("display_theme_key") or "").strip() # 设置 display_key，保存后续处理需要使用的值。
            if not display_label:  # 判断 not display_label，决定是否进入这个处理分支。
                uncertain_payloads.append(payload) # 调用这行代码对应的处理能力，推进当前业务流程。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            grouped.setdefault( # 调用这行代码对应的处理能力，推进当前业务流程。
                display_key, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {
                    "group_key": display_key, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "theme_key": display_key, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "theme_label": display_label, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "rows": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                },
            )["rows"].append(payload) # 调用这行代码对应的处理能力，推进当前业务流程。

        theme_groups: list[StockThemeBoardGroupResponse] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for item in grouped.values():  # 遍历数据集合，逐项执行同一套处理逻辑。
            rows = item["rows"] # 设置 rows，保存后续处理需要使用的值。
            _assign_display_group_roles(rows) # 调用这行代码对应的处理能力，推进当前业务流程。
            rows = sorted(rows, key=_sort_board_stocks) # 设置 rows，保存后续处理需要使用的值。
            role_counts = { # 设置 role_counts，保存后续处理需要使用的值。
                "leader": sum(1 for row in rows if str(row.get("timing_role") or "") == "leader"), # 调用这行代码对应的处理能力，推进当前业务流程。
                "core": sum(1 for row in rows if str(row.get("timing_role") or "") == "core"), # 调用这行代码对应的处理能力，推进当前业务流程。
                "elastic": sum(1 for row in rows if str(row.get("timing_role") or "") == "elastic"), # 调用这行代码对应的处理能力，推进当前业务流程。
                "late_follower": sum(1 for row in rows if str(row.get("timing_role") or "") == "late_follower"), # 调用这行代码对应的处理能力，推进当前业务流程。
                "isolated": sum(1 for row in rows if str(row.get("timing_role") or "") == "isolated"), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
            member_counts = { # 设置 member_counts，保存后续处理需要使用的值。
                "pure_mainline": sum(1 for row in rows if str(row.get("member_tier") or "") == "pure_mainline"), # 调用这行代码对应的处理能力，推进当前业务流程。
                "linked": sum(1 for row in rows if str(row.get("member_tier") or "") == "linked"), # 调用这行代码对应的处理能力，推进当前业务流程。
                "event": sum(1 for row in rows if str(row.get("member_tier") or "") == "event"), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
            first_minutes = [ # 设置 first_minutes，保存后续处理需要使用的值。
                value # 执行当前语句，完成该位置对应的数据处理或流程控制。
                for value in (_parse_clock_minutes(str(row.get("first_time") or "")) for row in rows)  # 遍历数据集合，逐项执行同一套处理逻辑。
                if value is not None  # 判断 value is not None，决定是否进入这个处理分支。
            ]
            first_limit_time = "" # 设置 first_limit_time，保存后续处理需要使用的值。
            if first_minutes:  # 判断 first_minutes，决定是否进入这个处理分支。
                minutes = min(first_minutes) # 设置 minutes，保存后续处理需要使用的值。
                first_limit_time = f"{minutes // 60:02d}:{minutes % 60:02d}" # 设置 first_limit_time，保存后续处理需要使用的值。

            parent_counts: dict[str, int] = defaultdict(int) # 调用这行代码对应的处理能力，推进当前业务流程。
            parent_keys: dict[str, str] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
            theme_status = "known" # 设置 theme_status，保存后续处理需要使用的值。
            for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
                parent_label = str(row.get("parent_theme_label") or row.get("primary_theme_label") or "").strip() # 设置 parent_label，保存后续处理需要使用的值。
                if parent_label:  # 判断 parent_label，决定是否进入这个处理分支。
                    parent_counts[parent_label] += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    parent_keys[parent_label] = str(row.get("parent_theme_key") or row.get("primary_theme_key") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
                if str(row.get("theme_status") or "") == "emerging" and theme_status != "known":  # 判断 str(row.get("theme_status") or "") == "emerging" and theme_status != "known"，决定是否进入这个处理分支。
                    theme_status = "emerging" # 设置 theme_status，保存后续处理需要使用的值。
            if rows and all(str(row.get("theme_status") or "") == "emerging" for row in rows):  # 判断 rows and all(str(row.get("theme_status") or "") == "emerging" for row in rows)，决定是否进入这个处理分支。
                theme_status = "emerging" # 设置 theme_status，保存后续处理需要使用的值。
            dominant_parent_labels = [label for label, _count in sorted(parent_counts.items(), key=lambda entry: (-entry[1], entry[0]))[:2]] # 设置 dominant_parent_labels，保存后续处理需要使用的值。
            dominant_parent_label = dominant_parent_labels[0] if dominant_parent_labels else "" # 设置 dominant_parent_label，保存后续处理需要使用的值。
            dominant_parent_key = parent_keys.get(dominant_parent_label, "") if dominant_parent_label else "" # 设置 dominant_parent_key，保存后续处理需要使用的值。
            catalyst_type, catalyst_summary, catalyst_tags = _theme_catalyst_summary( # 调用这行代码对应的处理能力，推进当前业务流程。
                rows, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                theme_key=str(item["theme_key"]), # 设置 theme_key，保存后续处理需要使用的值。
                theme_label_text=str(item["theme_label"]), # 设置 theme_label_text，保存后续处理需要使用的值。
                parent_theme_key=dominant_parent_key, # 设置 parent_theme_key，保存后续处理需要使用的值。
                theme_status=theme_status, # 设置 theme_status，保存后续处理需要使用的值。
            )
            theme_groups.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                StockThemeBoardGroupResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
                    group_key=str(item["group_key"]), # 设置 group_key，保存后续处理需要使用的值。
                    theme_key=str(item["theme_key"]), # 设置 theme_key，保存后续处理需要使用的值。
                    theme_label=str(item["theme_label"]), # 设置 theme_label，保存后续处理需要使用的值。
                    group_kind="display_theme", # 设置 group_kind，保存后续处理需要使用的值。
                    theme_status=theme_status, # 设置 theme_status，保存后续处理需要使用的值。
                    parent_theme_key=dominant_parent_key, # 设置 parent_theme_key，保存后续处理需要使用的值。
                    parent_theme_label=dominant_parent_label, # 设置 parent_theme_label，保存后续处理需要使用的值。
                    dominant_parent_labels=dominant_parent_labels, # 设置 dominant_parent_labels，保存后续处理需要使用的值。
                    catalyst_type=catalyst_type, # 设置 catalyst_type，保存后续处理需要使用的值。
                    catalyst_summary=catalyst_summary, # 设置 catalyst_summary，保存后续处理需要使用的值。
                    catalyst_tags=catalyst_tags, # 设置 catalyst_tags，保存后续处理需要使用的值。
                    theme_heat_score=_theme_heat_score(rows), # 设置 theme_heat_score，保存后续处理需要使用的值。
                    stock_count=len(rows), # 设置 stock_count，保存后续处理需要使用的值。
                    core_stock_count=sum(1 for row in rows if row.get("core_eligible")), # 设置 core_stock_count，保存后续处理需要使用的值。
                    max_board=max((int(row.get("board") or 0) for row in rows), default=0), # 设置 max_board，保存后续处理需要使用的值。
                    first_limit_time=first_limit_time, # 设置 first_limit_time，保存后续处理需要使用的值。
                    leader_code=str(rows[0].get("leader_code") or ""), # 设置 leader_code，保存后续处理需要使用的值。
                    leader_name=str(rows[0].get("leader_name") or ""), # 设置 leader_name，保存后续处理需要使用的值。
                    leader_first_time=str(rows[0].get("leader_first_time") or ""), # 设置 leader_first_time，保存后续处理需要使用的值。
                    leader_status=str(rows[0].get("leader_status") or ""), # 设置 leader_status，保存后续处理需要使用的值。
                    member_counts=member_counts, # 设置 member_counts，保存后续处理需要使用的值。
                    role_counts=role_counts, # 设置 role_counts，保存后续处理需要使用的值。
                    stocks=[_serialize_board_stock(row) for row in rows], # 设置 stocks，保存后续处理需要使用的值。
                )
            )

        theme_groups.sort( # 调用这行代码对应的处理能力，推进当前业务流程。
            key=lambda item: ( # 设置 key，保存后续处理需要使用的值。
                -item.theme_heat_score, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                -item.max_board, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                item.first_limit_time or "99:99", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                item.theme_label, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
        )

        uncertain_payloads.sort(key=_sort_board_stocks) # 调用这行代码对应的处理能力，推进当前业务流程。
        uncertain_stocks = [_serialize_board_stock(payload) for payload in uncertain_payloads] # 设置 uncertain_stocks，保存后续处理需要使用的值。
        battles, event_axis = _build_battles(theme_groups) # 调用这行代码对应的处理能力，推进当前业务流程。
        manual_board_rows = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(JiuyanActionBoard)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(JiuyanActionBoard.date == actual_date) # 调用这行代码对应的处理能力，推进当前业务流程。
            .order_by(JiuyanActionBoard.board_order) # 调用这行代码对应的处理能力，推进当前业务流程。
        ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
        manual_reason_map = _build_manual_board_reason_map(manual_board_rows) # 设置 manual_reason_map，保存后续处理需要使用的值。
        for theme in [*theme_groups, *event_axis]:  # 遍历数据集合，逐项执行同一套处理逻辑。
            manual_board_name, manual_board_reason = _match_manual_board_reason( # 调用这行代码对应的处理能力，推进当前业务流程。
                label=str(theme.theme_label or ""), # 设置 label，保存后续处理需要使用的值。
                reason_hint=str(theme.catalyst_summary or ""), # 设置 reason_hint，保存后续处理需要使用的值。
                manual_reason_map=manual_reason_map, # 设置 manual_reason_map，保存后续处理需要使用的值。
            )
            theme.manual_board_name = manual_board_name # 执行当前语句，完成该位置对应的数据处理或流程控制。
            theme.manual_board_reason = manual_board_reason # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for battle in battles:  # 遍历数据集合，逐项执行同一套处理逻辑。
            manual_board_name, manual_board_reason = _match_manual_board_reason( # 调用这行代码对应的处理能力，推进当前业务流程。
                label=str(battle.battle_label or battle.top_theme_label or ""), # 设置 label，保存后续处理需要使用的值。
                reason_hint=" ".join( # 设置 reason_hint，保存后续处理需要使用的值。
                    part # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    for part in (  # 遍历数据集合，逐项执行同一套处理逻辑。
                        str(battle.summary_sentence or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        str(battle.lead_summary or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        str(battle.diffusion_summary or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        str(battle.parallel_summary or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                    )
                    if part  # 判断 part，决定是否进入这个处理分支。
                ),
                manual_reason_map=manual_reason_map, # 设置 manual_reason_map，保存后续处理需要使用的值。
            )
            battle.manual_board_name = manual_board_name # 执行当前语句，完成该位置对应的数据处理或流程控制。
            battle.manual_board_reason = manual_board_reason # 执行当前语句，完成该位置对应的数据处理或流程控制。
        top_group = theme_groups[0] if theme_groups else None # 设置 top_group，保存后续处理需要使用的值。
        top_battle = battles[0] if battles else None # 设置 top_battle，保存后续处理需要使用的值。
        strong_theme_count = sum(1 for item in theme_groups if item.theme_heat_score >= 95 or (item.max_board >= 2 and item.core_stock_count >= 1)) # 设置 strong_theme_count，保存后续处理需要使用的值。
        day_topology = _day_topology(battles) # 设置 day_topology，保存后续处理需要使用的值。
        ranking_shape = _battle_ranking_shape(battles, day_topology=day_topology) # 设置 ranking_shape，保存后续处理需要使用的值。

        return StockThemeBoardResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
            requested_date=requested_date, # 设置 requested_date，保存后续处理需要使用的值。
            actual_date=actual_date, # 设置 actual_date，保存后续处理需要使用的值。
            mode=ANALYSIS_MODE_CLOSE, # 设置 mode，保存后续处理需要使用的值。
            summary=StockThemeBoardSummaryResponse( # 设置 summary，保存后续处理需要使用的值。
                theme_count=len(theme_groups), # 设置 theme_count，保存后续处理需要使用的值。
                strong_theme_count=strong_theme_count, # 设置 strong_theme_count，保存后续处理需要使用的值。
                emerging_theme_count=sum(1 for item in theme_groups if item.theme_status == "emerging"), # 调用这行代码对应的处理能力，推进当前业务流程。
                uncertain_stock_count=len(uncertain_stocks), # 设置 uncertain_stock_count，保存后续处理需要使用的值。
                total_stock_count=len(bundle), # 设置 total_stock_count，保存后续处理需要使用的值。
                battle_count=len(battles), # 设置 battle_count，保存后续处理需要使用的值。
                event_group_count=len(event_axis), # 设置 event_group_count，保存后续处理需要使用的值。
                day_topology=day_topology, # 设置 day_topology，保存后续处理需要使用的值。
                ranking_shape=ranking_shape, # 设置 ranking_shape，保存后续处理需要使用的值。
                top_battle_label=top_battle.battle_label if top_battle else "", # 设置 top_battle_label，保存后续处理需要使用的值。
                top_theme_label=(top_battle.top_theme_label if top_battle and top_battle.top_theme_label else (top_group.theme_label if top_group else "")), # 设置 top_theme_label，保存后续处理需要使用的值。
                top_leader_name=( # 设置 top_leader_name，保存后续处理需要使用的值。
                    top_battle.top_leader_name # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    if top_battle and top_battle.top_leader_name  # 判断 top_battle and top_battle.top_leader_name，决定是否进入这个处理分支。
                    else (top_group.leader_name if top_group else "")  # 处理上一个条件不成立时的备用逻辑。
                ),
                top_battle_sentence=(top_battle.summary_sentence if top_battle and top_battle.summary_sentence else ""), # 设置 top_battle_sentence，保存后续处理需要使用的值。
                highest_board=max((item.max_board for item in theme_groups), default=0), # 设置 highest_board，保存后续处理需要使用的值。
                manual_board_source="jiuyan_action" if manual_board_rows else "", # 设置 manual_board_source，保存后续处理需要使用的值。
                manual_board_count=len(manual_board_rows), # 设置 manual_board_count，保存后续处理需要使用的值。
                manual_board_top_labels=[str(row.name or "").strip() for row in manual_board_rows[:5] if str(row.name or "").strip()], # 设置 manual_board_top_labels，保存后续处理需要使用的值。
            ),
            battles=battles, # 设置 battles，保存后续处理需要使用的值。
            event_axis=event_axis, # 设置 event_axis，保存后续处理需要使用的值。
            themes=theme_groups, # 设置 themes，保存后续处理需要使用的值。
            uncertain_stocks=uncertain_stocks, # 设置 uncertain_stocks，保存后续处理需要使用的值。
        )
    finally:  # 无论成功还是失败都执行这里的收尾逻辑。
        if owns_session:  # 判断 owns_session，决定是否进入这个处理分支。
            session.close() # 调用这行代码对应的处理能力，推进当前业务流程。


def get_stock_theme_analysis(  # 定义 get_stock_theme_analysis 函数，把这段可复用处理逻辑集中封装。
    *,
    date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    code: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    mode: str = ANALYSIS_MODE_CLOSE, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    refresh: bool = False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    session: Session | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> StockThemeAnalysisResponse: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    requested_date, actual_date = resolve_date(date) # 调用这行代码对应的处理能力，推进当前业务流程。
    normalized_code = str(code or "").strip() # 设置 normalized_code，保存后续处理需要使用的值。
    normalized_mode = _normalize_analysis_mode(mode) # 设置 normalized_mode，保存后续处理需要使用的值。
    _ensure_cache_table() # 调用这行代码对应的处理能力，推进当前业务流程。
    owns_session = session is None # 设置 owns_session，保存后续处理需要使用的值。
    if owns_session:  # 判断 owns_session，决定是否进入这个处理分支。
        session = Session(engine) # 设置 session，保存后续处理需要使用的值。
    assert session is not None  # 执行测试断言，验证实际结果是否符合预期。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = None # 设置 payload，保存后续处理需要使用的值。
        if normalized_mode == ANALYSIS_MODE_EXTERNAL and not refresh:  # 判断 normalized_mode == ANALYSIS_MODE_EXTERNAL and not refresh，决定是否进入这个处理分支。
            cached = _cached_analysis(session, actual_date, normalized_code) # 设置 cached，保存后续处理需要使用的值。
            if cached is not None:  # 判断 cached is not None，决定是否进入这个处理分支。
                payload = cached # 设置 payload，保存后续处理需要使用的值。

        if payload is None:  # 判断 payload is None，决定是否进入这个处理分支。
            bundle = build_stock_theme_analysis_bundle( # 设置 bundle，保存后续处理需要使用的值。
                actual_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                session=session, # 设置 session，保存后续处理需要使用的值。
                use_cache=normalized_mode == ANALYSIS_MODE_EXTERNAL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                include_external_context=normalized_mode == ANALYSIS_MODE_EXTERNAL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                mode=normalized_mode, # 设置 mode，保存后续处理需要使用的值。
            )
            payload = bundle.get(normalized_code) # 设置 payload，保存后续处理需要使用的值。

        if payload is None:  # 判断 payload is None，决定是否进入这个处理分支。
            fried_row = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
                select(DailyFried).where(DailyFried.date == actual_date).where(DailyFried.code == normalized_code)  # 执行数据库查询，读取后续接口或计算需要的数据。
            ).first() # 调用这行代码对应的处理能力，推进当前业务流程。
            if fried_row is None:  # 判断 fried_row is None，决定是否进入这个处理分支。
                raise LookupError(f"未找到 {actual_date} {normalized_code} 的题材归因数据")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
            payload = _build_single_analysis( # 设置 payload，保存后续处理需要使用的值。
                trade_date=actual_date, # 设置 trade_date，保存后续处理需要使用的值。
                stock_payload=_stock_row_payload( # 设置 stock_payload，保存后续处理需要使用的值。
                    row=fried_row, # 设置 row，保存后续处理需要使用的值。
                    dragon_sectors=[], # 设置 dragon_sectors，保存后续处理需要使用的值。
                    sector_names=set(), # 设置 sector_names，保存后续处理需要使用的值。
                    jiuyan_context=_load_jiuyan_context_by_code(actual_date, session).get(normalized_code), # 设置 jiuyan_context，保存后续处理需要使用的值。
                ),
            )
            catalyst_score = 0 # 设置 catalyst_score，保存后续处理需要使用的值。
            linked: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if normalized_mode == ANALYSIS_MODE_EXTERNAL:  # 判断 normalized_mode == ANALYSIS_MODE_EXTERNAL，决定是否进入这个处理分支。
                catalyst_score, linked = _catalyst_alignment( # 调用这行代码对应的处理能力，推进当前业务流程。
                    analysis=payload, # 设置 analysis，保存后续处理需要使用的值。
                    external_context=_load_external_context(actual_date), # 设置 external_context，保存后续处理需要使用的值。
                )
            payload["timing_role"] = "isolated" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            payload["leader_status"] = "no_clear_leader" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            payload["leader_code"] = normalized_code # 执行当前语句，完成该位置对应的数据处理或流程控制。
            payload["leader_name"] = str(payload.get("name") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
            payload["leader_first_time"] = str(payload.get("first_time") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
            payload["peer_context"] = _build_peer_context( # 调用这行代码对应的处理能力，推进当前业务流程。
                group_size=1, # 设置 group_size，保存后续处理需要使用的值。
                leader_name=str(payload.get("name") or ""), # 设置 leader_name，保存后续处理需要使用的值。
                leader_first_time=str(payload.get("first_time") or ""), # 设置 leader_first_time，保存后续处理需要使用的值。
                current_first_time=str(payload.get("first_time") or ""), # 设置 current_first_time，保存后续处理需要使用的值。
                timing_role="isolated", # 设置 timing_role，保存后续处理需要使用的值。
            )
            payload.update( # 调用这行代码对应的处理能力，推进当前业务流程。
                {
                    "requested_date": requested_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "actual_date": actual_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "version": THEME_ANALYSIS_VERSION, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "mode": normalized_mode, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "updated_at": _now_str(), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "catalyst_alignment_score": catalyst_score, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "linked_external_catalysts": linked, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "theme_alignment_score": _theme_alignment_score( # 调用这行代码对应的处理能力，推进当前业务流程。
                        company_evidence_score=int(payload.get("company_evidence_score") or 0), # 设置 company_evidence_score，保存后续处理需要使用的值。
                        market_confirmation_score=int(payload.get("market_confirmation_score") or 0), # 设置 market_confirmation_score，保存后续处理需要使用的值。
                        catalyst_alignment_score=catalyst_score, # 设置 catalyst_alignment_score，保存后续处理需要使用的值。
                        mode=normalized_mode, # 设置 mode，保存后续处理需要使用的值。
                    ),
                    "core_eligible": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            )
            payload["theme_note"] = _build_theme_note(payload) # 调用这行代码对应的处理能力，推进当前业务流程。

        return StockThemeAnalysisResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
            requested_date=requested_date, # 设置 requested_date，保存后续处理需要使用的值。
            actual_date=actual_date, # 设置 actual_date，保存后续处理需要使用的值。
            mode=normalized_mode, # 设置 mode，保存后续处理需要使用的值。
            code=normalized_code, # 设置 code，保存后续处理需要使用的值。
            name=str(payload.get("name") or ""), # 设置 name，保存后续处理需要使用的值。
            version=THEME_ANALYSIS_VERSION, # 设置 version，保存后续处理需要使用的值。
            theme_status=str(payload.get("theme_status") or ""), # 设置 theme_status，保存后续处理需要使用的值。
            primary_theme_key=str(payload.get("primary_theme_key") or ""), # 设置 primary_theme_key，保存后续处理需要使用的值。
            primary_theme_label=str(payload.get("primary_theme_label") or ""), # 设置 primary_theme_label，保存后续处理需要使用的值。
            parent_theme_key=str(payload.get("parent_theme_key") or ""), # 设置 parent_theme_key，保存后续处理需要使用的值。
            parent_theme_label=str(payload.get("parent_theme_label") or ""), # 设置 parent_theme_label，保存后续处理需要使用的值。
            confidence=_clamp_ratio(payload.get("confidence", 0.0)), # 设置 confidence，保存后续处理需要使用的值。
            timing_role=str(payload.get("timing_role") or ""), # 设置 timing_role，保存后续处理需要使用的值。
            leader_status=str(payload.get("leader_status") or ""), # 设置 leader_status，保存后续处理需要使用的值。
            leader_code=str(payload.get("leader_code") or ""), # 设置 leader_code，保存后续处理需要使用的值。
            leader_name=str(payload.get("leader_name") or ""), # 设置 leader_name，保存后续处理需要使用的值。
            leader_first_time=str(payload.get("leader_first_time") or ""), # 设置 leader_first_time，保存后续处理需要使用的值。
            core_eligible=bool(payload.get("core_eligible")), # 设置 core_eligible，保存后续处理需要使用的值。
            company_evidence_score=int(payload.get("company_evidence_score") or 0), # 设置 company_evidence_score，保存后续处理需要使用的值。
            market_confirmation_score=int(payload.get("market_confirmation_score") or 0), # 设置 market_confirmation_score，保存后续处理需要使用的值。
            catalyst_alignment_score=int(payload.get("catalyst_alignment_score") or 0), # 设置 catalyst_alignment_score，保存后续处理需要使用的值。
            theme_alignment_score=int(payload.get("theme_alignment_score") or 0), # 设置 theme_alignment_score，保存后续处理需要使用的值。
            theme_note=str(payload.get("theme_note") or ""), # 设置 theme_note，保存后续处理需要使用的值。
            peer_context=list(payload.get("peer_context") or []), # 设置 peer_context，保存后续处理需要使用的值。
            primary_theme=_serialize_tag( # 设置 primary_theme，保存后续处理需要使用的值。
                {
                    "key": payload.get("primary_theme_key"), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "label": payload.get("primary_theme_label"), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "score": payload.get("theme_alignment_score"), # 调用这行代码对应的处理能力，推进当前业务流程。
                }
            ),
            secondary_themes=[_serialize_tag(item) for item in list(payload.get("secondary_themes") or [])], # 设置 secondary_themes，保存后续处理需要使用的值。
            background_themes=[_serialize_tag(item) for item in list(payload.get("background_themes") or [])], # 设置 background_themes，保存后续处理需要使用的值。
            driver_evidence=[_serialize_evidence(item) for item in list(payload.get("driver_evidence_cards") or [])], # 设置 driver_evidence，保存后续处理需要使用的值。
            linked_external_catalysts=[ # 设置 linked_external_catalysts，保存后续处理需要使用的值。
                StockThemeCatalystResponse( # 调用这行代码对应的处理能力，推进当前业务流程。
                    theme_key=str(item.get("theme_key") or ""), # 设置 theme_key，保存后续处理需要使用的值。
                    theme_label=str(item.get("theme_label") or ""), # 设置 theme_label，保存后续处理需要使用的值。
                    direction=str(item.get("direction") or ""), # 设置 direction，保存后续处理需要使用的值。
                    us_driver=str(item.get("us_driver") or ""), # 设置 us_driver，保存后续处理需要使用的值。
                )
                for item in list(payload.get("linked_external_catalysts") or [])  # 遍历数据集合，逐项执行同一套处理逻辑。
            ],
            updated_at=str(payload.get("updated_at") or ""), # 设置 updated_at，保存后续处理需要使用的值。
        )
    finally:  # 无论成功还是失败都执行这里的收尾逻辑。
        if owns_session:  # 判断 owns_session，决定是否进入这个处理分支。
            session.close() # 调用这行代码对应的处理能力，推进当前业务流程。
